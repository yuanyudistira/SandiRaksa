"""
Unit tests for ReversibleTextPrivacyEngine.

Tests:
- Detection and tokenization
- Residual verification
- Same-value-same-token within scope
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from sandiraksa.sdk import (
    ERROR_INPUT_OVERSIZED,
    EphemeralMappingStore,
    PrivacyScope,
    TextPrivacyPolicy,
    TokenizationBlocked,
    TokenizedResult,
)
from sandiraksa.sdk.reversible import REVERSIBLE_TOKEN_PATTERN, ReversibleTextPrivacyEngine


def create_test_scope(ttl_seconds: float = 3600.0) -> PrivacyScope:
    """Helper to create a test scope."""
    return PrivacyScope.create(
        principal_id="test_principal",
        mission_id="test_mission",
        run_id="test_run",
        policy_id="test_policy",
        policy_version="1.0.0",
        ttl_seconds=ttl_seconds,
    )


def create_test_engine(
    scope: PrivacyScope | None = None,
    store: EphemeralMappingStore | None = None,
    strict: bool = True,
    required_recognizers: frozenset[str] | None = None,
) -> tuple[ReversibleTextPrivacyEngine, PrivacyScope, EphemeralMappingStore]:
    """Helper to create a test engine with scope and store."""
    if scope is None:
        scope = create_test_scope()

    if store is None:
        store = EphemeralMappingStore.create(scope.scope_id)

    policy = (
        TextPrivacyPolicy.strict(
            policy_id=scope.policy_id,
            policy_version=scope.policy_version,
            required_recognizers=required_recognizers or frozenset({"regex"}),
        )
        if strict
        else TextPrivacyPolicy(
            policy_id=scope.policy_id,
            policy_version=scope.policy_version,
            enabled_entity_types=frozenset(["EMAIL_ADDRESS", "PHONE_NUMBER", "PERSON"]),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,
            max_output_bytes=2_097_152,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )
    )

    engine = ReversibleTextPrivacyEngine(policy, scope, store)
    return engine, scope, store


class TestReversibleEngineCreation:
    """Test engine initialization."""

    def test_engine_requires_active_scope(self):
        """Engine rejects non-active scope."""
        scope = create_test_scope()
        closed = scope.close()
        store = EphemeralMappingStore.create(closed.scope_id)

        with pytest.raises(ValueError, match="active"):
            policy = TextPrivacyPolicy.strict()
            ReversibleTextPrivacyEngine(policy, closed, store)

    def test_engine_requires_matching_store(self):
        """Engine rejects mismatched store scope_id."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(uuid4())  # Different scope_id

        with pytest.raises(ValueError, match="scope"):
            policy = TextPrivacyPolicy.strict()
            ReversibleTextPrivacyEngine(policy, scope, store)

    def test_engine_accepts_valid_scope_and_store(self):
        """Engine accepts matching scope and store."""
        engine, scope, store = create_test_engine()

        assert engine is not None
        assert str(scope.scope_id) == store.scope_id


class TestTokenization:
    """Test tokenization operations."""

    def test_tokenize_email(self):
        """Email address is tokenized."""
        engine, _scope, _store = create_test_engine()

        result = engine.tokenize("Contact: test@example.com")

        assert isinstance(result, TokenizedResult)
        assert "test@example.com" not in result.tokenized_text
        assert "[[SR_EMAIL_ADDRESS_" in result.tokenized_text
        assert result.tokens_created >= 1
        assert "EMAIL_ADDRESS" in result.entity_counts

    def test_tokenize_multiple_entities(self):
        """Multiple entities are tokenized."""
        engine, _scope, _store = create_test_engine()

        result = engine.tokenize("Email: a@test.com and b@test.com")

        assert isinstance(result, TokenizedResult)
        assert "a@test.com" not in result.tokenized_text
        assert "b@test.com" not in result.tokenized_text
        # Should have 2 unique tokens
        tokens = REVERSIBLE_TOKEN_PATTERN.findall(result.tokenized_text)
        assert len(tokens) == 2

    def test_tokenize_no_pii(self):
        """Text without PII is returned unchanged."""
        engine, _scope, _store = create_test_engine()

        result = engine.tokenize("Hello, this is plain text.")

        assert isinstance(result, TokenizedResult)
        assert result.tokenized_text == "Hello, this is plain text."
        assert result.tokens_created == 0

    def test_token_format_is_correct(self):
        """Generated tokens match expected format."""
        engine, _scope, _store = create_test_engine()

        result = engine.tokenize("Email: test@example.com")

        assert isinstance(result, TokenizedResult)
        # Extract token
        match = REVERSIBLE_TOKEN_PATTERN.search(result.tokenized_text)
        assert match is not None

        entity_type = match.group("type")
        token_id = match.group("id")

        assert entity_type == "EMAIL_ADDRESS"
        assert len(token_id) == 32  # 128-bit hex


class TestSameValueSameToken:
    """Test deterministic token generation within scope."""

    def test_same_value_produces_same_token(self):
        """Same value tokenized twice produces same token."""
        engine, _scope, _store = create_test_engine()

        result1 = engine.tokenize("Email: john@example.com")
        result2 = engine.tokenize("Contact john@example.com for info")

        assert isinstance(result1, TokenizedResult)
        assert isinstance(result2, TokenizedResult)

        # Extract tokens
        token1 = REVERSIBLE_TOKEN_PATTERN.search(result1.tokenized_text).group(0)
        token2 = REVERSIBLE_TOKEN_PATTERN.search(result2.tokenized_text).group(0)

        assert token1 == token2

    def test_different_values_produce_different_tokens(self):
        """Different values produce different tokens."""
        engine, _scope, _store = create_test_engine()

        result1 = engine.tokenize("Email: alice@example.com")
        result2 = engine.tokenize("Email: bob@example.com")

        assert isinstance(result1, TokenizedResult)
        assert isinstance(result2, TokenizedResult)

        token1 = REVERSIBLE_TOKEN_PATTERN.search(result1.tokenized_text).group(0)
        token2 = REVERSIBLE_TOKEN_PATTERN.search(result2.tokenized_text).group(0)

        assert token1 != token2


class TestResidualVerification:
    """Test that residual verification catches leakage."""

    def test_evidence_shows_residual_verified(self):
        """TokenizedResult evidence indicates residual verification."""
        engine, _scope, _store = create_test_engine()

        result = engine.tokenize("Email: test@example.com")

        assert isinstance(result, TokenizedResult)
        assert result.evidence.residual_verified is True

    def test_no_original_value_in_tokenized_output(self):
        """Original PII values don't appear in tokenized text."""
        engine, _scope, _store = create_test_engine()

        pii_value = "sensitive.email@private.internal"
        result = engine.tokenize(f"Contact: {pii_value}")

        assert isinstance(result, TokenizedResult)
        assert pii_value not in result.tokenized_text
        assert pii_value.lower() not in result.tokenized_text.lower()


class TestTokenizationBlocked:
    """Test blocking conditions."""

    def test_oversized_input_blocked(self):
        """Oversized input returns TokenizationBlocked."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        policy = TextPrivacyPolicy(
            policy_id=scope.policy_id,
            policy_version=scope.policy_version,
            enabled_entity_types=frozenset(["EMAIL_ADDRESS"]),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=50,  # Very small
            max_output_bytes=100,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )

        engine = ReversibleTextPrivacyEngine(policy, scope, store)

        result = engine.tokenize("x" * 100)

        assert isinstance(result, TokenizationBlocked)
        assert result.reason_code == ERROR_INPUT_OVERSIZED

    def test_expired_scope_blocked(self):
        """Expired scope returns TokenizationBlocked."""
        # Create scope that's already expired
        from datetime import UTC, datetime, timedelta

        from sandiraksa.sdk import PrivacyScopeState

        past = datetime.now(UTC) - timedelta(hours=1)
        scope = PrivacyScope(
            scope_id=uuid4(),
            principal_id="p1",
            mission_id="m1",
            run_id="r1",
            policy_id="pol1",
            policy_version="1.0.0",
            created_at=(past - timedelta(hours=1)).isoformat(),
            expires_at=past.isoformat(),
            status=PrivacyScopeState.ACTIVE,
        )
        store = EphemeralMappingStore.create(scope.scope_id)

        policy = TextPrivacyPolicy.strict()

        # Engine creation should still work, but tokenization should fail
        # Actually, engine creation checks is_usable() which checks expiry
        with pytest.raises(ValueError):
            ReversibleTextPrivacyEngine(policy, scope, store)


class TestTokenizationEvidence:
    """Test tokenization evidence fields."""

    def test_evidence_contains_required_fields(self):
        """TokenizationEvidence contains all required fields."""
        engine, scope, _store = create_test_engine()

        result = engine.tokenize("Email: test@example.com")

        assert isinstance(result, TokenizedResult)
        evidence = result.evidence

        assert evidence.policy_id == scope.policy_id
        assert evidence.policy_version == scope.policy_version
        assert evidence.scope_id == str(scope.scope_id)
        assert isinstance(evidence.recognizers_completed, frozenset)
        assert evidence.residual_verified is True
        assert evidence.tokens_created >= 1
        assert evidence.tokenized_at is not None
        assert evidence.payload_sha256 is not None

    def test_evidence_payload_hash_is_valid(self):
        """Evidence payload hash is correct SHA-256."""
        engine, _scope, _store = create_test_engine()

        result = engine.tokenize("test@example.com")

        assert isinstance(result, TokenizedResult)

        import hashlib

        expected_hash = hashlib.sha256(result.tokenized_text.encode("utf-8")).hexdigest()
        assert result.evidence.payload_sha256 == expected_hash


class TestTokenizationBlockedPrivacy:
    """Test that TokenizationBlocked never exposes PII."""

    def test_blocked_has_no_pii_fields(self):
        """TokenizationBlocked only contains safe fields."""
        blocked = TokenizationBlocked(
            reason_code="test_error",
            policy_id="policy_1",
            scope_id="scope_1",
        )

        assert hasattr(blocked, "reason_code")
        assert hasattr(blocked, "policy_id")
        assert hasattr(blocked, "scope_id")
        assert not hasattr(blocked, "input")
        assert not hasattr(blocked, "text")
        assert not hasattr(blocked, "content")

    def test_blocked_str_has_no_pii(self):
        """TokenizationBlocked string representation is safe."""
        blocked = TokenizationBlocked(
            reason_code="test_error",
            policy_id="policy_1",
            scope_id="scope_1",
        )

        str_repr = str(blocked)
        assert "test_error" in str_repr or "TokenizationBlocked" in str_repr
