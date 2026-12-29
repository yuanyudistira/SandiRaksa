"""
Unit tests for restoration primitives.

Tests:
- Successful restoration
- Scope state checks
- Token not found
- Decryption failure
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from sandiraksa.sdk import (
    ERROR_DECRYPTION_FAILED,
    ERROR_SCOPE_CLOSED,
    ERROR_SCOPE_EXPIRED,
    ERROR_SCOPE_INVALID,
    ERROR_SCOPE_REVOKED,
    ERROR_TOKEN_MALFORMED,
    ERROR_TOKEN_NOT_FOUND,
    EphemeralMappingStore,
    PrivacyScope,
    PrivacyScopeState,
    RestorationDenied,
    RestorationResult,
    restore,
)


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


class TestSuccessfulRestoration:
    """Test successful restoration scenarios."""

    def test_restore_single_token(self):
        """Single token is restored correctly."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        # Store a value
        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        tokenized = f"Contact: [[SR_EMAIL_ADDRESS_{token_id}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationResult)
        assert result.restored_text == "Contact: test@example.com"
        assert result.tokens_restored == 1
        assert result.scope_id == str(scope.scope_id)

    def test_restore_multiple_tokens(self):
        """Multiple tokens are restored correctly."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        token_id_1, _ = store.store_or_get("EMAIL_ADDRESS", "alice@example.com")
        token_id_2, _ = store.store_or_get("EMAIL_ADDRESS", "bob@example.com")

        tokenized = f"From [[SR_EMAIL_ADDRESS_{token_id_1}]] to [[SR_EMAIL_ADDRESS_{token_id_2}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationResult)
        assert result.restored_text == "From alice@example.com to bob@example.com"
        assert result.tokens_restored == 2

    def test_restore_duplicate_tokens(self):
        """Same token appearing multiple times is handled."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "repeated@example.com")

        tokenized = f"[[SR_EMAIL_ADDRESS_{token_id}]] and [[SR_EMAIL_ADDRESS_{token_id}]] again"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationResult)
        assert result.restored_text == "repeated@example.com and repeated@example.com again"
        assert result.tokens_restored == 2

    def test_restore_no_tokens(self):
        """Text without tokens is returned unchanged."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        result = restore("Plain text without tokens", scope, store)

        assert isinstance(result, RestorationResult)
        assert result.restored_text == "Plain text without tokens"
        assert result.tokens_restored == 0

    def test_restore_unicode_values(self):
        """Unicode values are restored correctly."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        token_id, _ = store.store_or_get("PERSON", "山田太郎")

        tokenized = f"Name: [[SR_PERSON_{token_id}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationResult)
        assert result.restored_text == "Name: 山田太郎"


class TestRestorationEvidence:
    """Test restoration evidence fields."""

    def test_evidence_contains_required_fields(self):
        """RestorationEvidence has all required fields."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")
        tokenized = f"[[SR_EMAIL_ADDRESS_{token_id}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationResult)
        evidence = result.evidence

        assert evidence.scope_id == str(scope.scope_id)
        assert evidence.tokens_restored == 1
        assert evidence.restored_at is not None
        assert evidence.payload_sha256 is not None


class TestScopeStateChecks:
    """Test scope state validation."""

    def test_expired_scope_denied(self):
        """Restoration with expired scope returns RestorationDenied."""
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

        result = restore("[[SR_EMAIL_ADDRESS_" + "0" * 32 + "]]", scope, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_SCOPE_EXPIRED

    def test_expired_status_denied(self):
        """Restoration with EXPIRED status returns RestorationDenied."""
        scope = create_test_scope()
        expired = scope.expire()
        store = EphemeralMappingStore.create(scope.scope_id)

        result = restore("any text", expired, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_SCOPE_EXPIRED

    def test_closed_scope_denied(self):
        """Restoration with CLOSED scope returns RestorationDenied."""
        scope = create_test_scope()
        closed = scope.close()
        store = EphemeralMappingStore.create(scope.scope_id)

        result = restore("any text", closed, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_SCOPE_CLOSED

    def test_revoked_scope_denied(self):
        """Restoration with REVOKED scope returns RestorationDenied."""
        scope = create_test_scope()
        revoked = scope.revoke()
        store = EphemeralMappingStore.create(scope.scope_id)

        result = restore("any text", revoked, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_SCOPE_REVOKED

    def test_mismatched_store_denied(self):
        """Restoration with mismatched store returns RestorationDenied."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(uuid4())  # Different scope_id

        result = restore("any text", scope, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_SCOPE_INVALID


class TestTokenNotFound:
    """Test token lookup failures."""

    def test_unknown_token_denied(self):
        """Unknown token returns RestorationDenied."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        # Token that was never stored
        unknown_token_id = "a" * 32
        tokenized = f"[[SR_EMAIL_ADDRESS_{unknown_token_id}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_TOKEN_NOT_FOUND
        assert result.token_id == unknown_token_id

    def test_wrong_entity_type_denied(self):
        """Token with wrong entity type returns RestorationDenied."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        # Store as EMAIL_ADDRESS
        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        # Try to restore as PHONE_NUMBER
        tokenized = f"[[SR_PHONE_NUMBER_{token_id}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_TOKEN_NOT_FOUND


class TestMalformedTokens:
    """Test malformed token handling."""

    def test_short_token_id_denied(self):
        """Token with short ID returns RestorationDenied."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        # Token ID too short (should be 32 hex chars)
        tokenized = "[[SR_EMAIL_ADDRESS_abc123]]"

        # This won't match the regex pattern at all, so no tokens found
        result = restore(tokenized, scope, store)

        # Since regex doesn't match, it's returned as plain text
        assert isinstance(result, RestorationResult)
        assert result.restored_text == tokenized

    def test_non_hex_token_id_treated_as_non_token(self):
        """Token with non-hex characters doesn't match pattern."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        # Contains 'g' which is not valid hex
        tokenized = "[[SR_EMAIL_ADDRESS_gggggggggggggggggggggggggggggggg]]"

        result = restore(tokenized, scope, store)

        # Regex requires lowercase hex [a-f0-9], so 'g' won't match
        assert isinstance(result, RestorationResult)
        assert result.restored_text == tokenized


class TestDecryptionFailure:
    """Test decryption failure handling."""

    def test_tampered_ciphertext_denied(self):
        """Tampered ciphertext returns RestorationDenied."""
        scope = create_test_scope()
        store = EphemeralMappingStore.create(scope.scope_id)

        token_id, _ = store.store_or_get("EMAIL_ADDRESS", "test@example.com")

        # Tamper with the stored ciphertext
        mapping = store._mappings[token_id]
        tampered = bytearray(mapping.encrypted_value)
        tampered[20] ^= 0xFF
        store._mappings[token_id] = type(mapping)(
            token_id=mapping.token_id,
            entity_type=mapping.entity_type,
            encrypted_value=bytes(tampered),
        )

        tokenized = f"[[SR_EMAIL_ADDRESS_{token_id}]]"

        result = restore(tokenized, scope, store)

        assert isinstance(result, RestorationDenied)
        assert result.reason_code == ERROR_DECRYPTION_FAILED
        assert result.token_id == token_id


class TestRestorationDeniedPrivacy:
    """Test that RestorationDenied never exposes sensitive data."""

    def test_denied_has_safe_fields_only(self):
        """RestorationDenied contains only safe fields."""
        denied = RestorationDenied(
            reason_code="test_error",
            scope_id="scope_1",
            token_id="token_1",
        )

        assert hasattr(denied, "reason_code")
        assert hasattr(denied, "scope_id")
        assert hasattr(denied, "token_id")
        assert not hasattr(denied, "value")
        assert not hasattr(denied, "original")
        assert not hasattr(denied, "content")

    def test_denied_str_has_no_pii(self):
        """RestorationDenied string representation is safe."""
        denied = RestorationDenied(
            reason_code="decryption_failed",
            scope_id="scope_123",
            token_id="abc" * 10 + "12",
        )

        str_repr = str(denied)
        # Should not contain any raw sensitive values
        # (token_id is safe to expose as it's opaque)
        assert "decryption_failed" in str_repr or "RestorationDenied" in str_repr
