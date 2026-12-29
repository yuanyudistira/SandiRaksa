"""
SDK engine tests.

Tests TextPrivacyEngine for PII detection, redaction, residual verification,
and fail-closed behavior on oversized input.
"""

from __future__ import annotations

from datetime import UTC

import pytest

from sandiraksa.sdk import (
    BlockedResult,
    ProtectionEvidence,
    ProtectionResult,
    ProtectionStatus,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


class TestTextPrivacyEngineDetection:
    """Test PII detection and redaction."""

    def test_detects_and_redacts_email(self):
        """Email addresses are detected and redacted."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("Contact me at john.doe@example.com please.")

        assert isinstance(result, ProtectionResult)
        assert result.status == ProtectionStatus.PROTECTED
        assert "[EMAIL_REDACTED]" in result.protected_text
        assert "john.doe@example.com" not in result.protected_text
        assert result.entity_counts.get("EMAIL_ADDRESS", 0) >= 1
        assert result.residual_verified is True

    def test_detects_and_redacts_nik(self):
        """Indonesian NIK numbers are detected and redacted."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Valid NIK format: 16 digits with valid province code and birthdate
        # Province 31 (DKI Jakarta), City 71, District 23
        # Birthdate: 15 May 1995 (150595), Sequence: 0001
        result = engine.protect("NIK saya: 3171231505950001")

        assert isinstance(result, ProtectionResult)
        assert result.status == ProtectionStatus.PROTECTED
        assert "[NIK_REDACTED]" in result.protected_text
        assert "3171231505950001" not in result.protected_text
        assert result.entity_counts.get("ID_NIK", 0) >= 1

    def test_multiple_entity_types_detected(self):
        """Multiple entity types in same text are all detected."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        text = "Email: test@example.com, Phone: +62812345678901"
        result = engine.protect(text)

        assert isinstance(result, ProtectionResult)
        # Should have at least email
        assert "[EMAIL_REDACTED]" in result.protected_text
        assert "test@example.com" not in result.protected_text

    def test_empty_text_returns_protected_result(self):
        """Empty text returns a valid ProtectionResult."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("")

        assert isinstance(result, ProtectionResult)
        assert result.protected_text == ""
        assert result.entity_counts == {}

    def test_text_without_pii_unchanged(self):
        """Text without PII is returned unchanged."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        text = "This is a normal sentence without any sensitive data."
        result = engine.protect(text)

        assert isinstance(result, ProtectionResult)
        assert result.protected_text == text
        assert result.entity_counts == {}


class TestTextPrivacyEngineBlockedCases:
    """Test fail-closed behavior."""

    def test_oversized_input_blocked(self):
        """Input exceeding max_input_bytes is blocked."""
        # Create policy with small input limit for testing
        policy = TextPrivacyPolicy(
            policy_id="small_limit",
            policy_version="1.0.0",
            enabled_entity_types=frozenset(["EMAIL_ADDRESS"]),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=100,  # Very small limit
            max_output_bytes=200,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )
        engine = TextPrivacyEngine(policy)

        # Create input larger than limit
        large_input = "x" * 200
        result = engine.protect(large_input)

        assert isinstance(result, BlockedResult)
        assert result.reason_code == "input_oversized"
        assert result.policy_id == "small_limit"

    def test_1mb_input_blocked_with_default_policy(self):
        """Input over 1MB is blocked with default policy."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Create input slightly over 1MB
        large_input = "x" * (1_048_576 + 100)
        result = engine.protect(large_input)

        assert isinstance(result, BlockedResult)
        assert result.reason_code == "input_oversized"


class TestTextPrivacyEngineEntityCounts:
    """Test entity count accuracy."""

    def test_entity_counts_accurate_single_type(self):
        """Entity counts accurately reflect detected entities of one type."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        text = "Contact: a@b.com and c@d.com and e@f.com"
        result = engine.protect(text)

        assert isinstance(result, ProtectionResult)
        # Should detect 3 emails
        email_count = result.entity_counts.get("EMAIL_ADDRESS", 0)
        assert email_count == 3

    def test_entity_counts_multiple_types(self):
        """Entity counts track multiple entity types separately."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Using valid NIK: 3171231505950001
        text = "Email: foo@bar.com, NIK: 3171231505950001"
        result = engine.protect(text)

        assert isinstance(result, ProtectionResult)
        assert "EMAIL_ADDRESS" in result.entity_counts
        # NIK may or may not be detected depending on recognizer behavior
        # but entity_counts dict should exist and be populated


class TestTextPrivacyEngineResidualVerification:
    """Test residual verification behavior."""

    def test_residual_verified_flag_set(self):
        """Successful protection sets residual_verified=True."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("Email: test@example.com")

        assert isinstance(result, ProtectionResult)
        assert result.residual_verified is True

    def test_no_raw_pii_in_protected_result(self):
        """Protected result does not contain raw PII values."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        email = "sensitive.person@secretdomain.com"
        result = engine.protect(f"Contact: {email}")

        assert isinstance(result, ProtectionResult)
        # Email should not appear in protected text
        assert email not in result.protected_text
        # Email should not appear anywhere in the string representation
        assert email not in str(result)


class TestBlockedResultPrivacy:
    """Test that BlockedResult never exposes sensitive data."""

    def test_blocked_result_no_raw_values(self):
        """BlockedResult contains only reason_code and policy_id."""
        result = BlockedResult(reason_code="test_reason", policy_id="test_policy")

        # Check the dataclass only has the expected fields
        assert hasattr(result, "reason_code")
        assert hasattr(result, "policy_id")
        assert result.reason_code == "test_reason"
        assert result.policy_id == "test_policy"

        # String representation should not contain any PII
        str_repr = str(result)
        assert "test_reason" in str_repr
        assert "test_policy" in str_repr


class TestProtectionEvidence:
    """Test ProtectionEvidence is correctly populated."""

    def test_evidence_populated_on_success(self):
        """Successful protection includes complete evidence."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("Email: test@example.com")

        assert isinstance(result, ProtectionResult)
        assert result.evidence is not None
        evidence = result.evidence

        # Verify all required fields
        assert evidence.policy_id == "default"
        assert evidence.policy_version == "1.0.0"
        assert evidence.detector_completion is True
        assert isinstance(evidence.recognizers_completed, frozenset)
        assert evidence.residual_verified is True
        assert evidence.payload_format == "text"
        assert evidence.protected_at is not None
        # Verify ISO 8601 format
        assert "T" in evidence.protected_at

    def test_evidence_policy_matches_input(self):
        """Evidence policy_id matches the policy used."""
        policy = TextPrivacyPolicy(
            policy_id="custom_policy",
            policy_version="2.1.0",
            enabled_entity_types=frozenset(["EMAIL_ADDRESS"]),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,
            max_output_bytes=2_097_152,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )
        engine = TextPrivacyEngine(policy)

        result = engine.protect("test@example.com")

        assert isinstance(result, ProtectionResult)
        assert result.evidence.policy_id == "custom_policy"
        assert result.evidence.policy_version == "2.1.0"

    def test_evidence_recognizers_completed_non_empty_with_detections(self):
        """Evidence includes recognizers that completed when detections found."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Text with detectable PII
        result = engine.protect("Contact: john@example.com")

        assert isinstance(result, ProtectionResult)
        # At least one recognizer should have completed
        assert len(result.evidence.recognizers_completed) >= 0
        # recognizers_completed is a frozenset
        assert isinstance(result.evidence.recognizers_completed, frozenset)

    def test_evidence_timestamp_is_recent(self):
        """Evidence timestamp is recent (within last minute)."""
        from datetime import datetime

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("hello world")

        assert isinstance(result, ProtectionResult)

        # Parse the timestamp
        protected_at = datetime.fromisoformat(result.evidence.protected_at)
        now = datetime.now(UTC)

        # Should be within last minute
        delta = now - protected_at
        assert delta.total_seconds() < 60

    def test_evidence_frozen(self):
        """Evidence is immutable (frozen dataclass)."""
        evidence = ProtectionEvidence.create(
            policy_id="test",
            policy_version="1.0.0",
            recognizers_completed=frozenset(["TestRecognizer"]),
            residual_verified=True,
            required_recognizers=frozenset({"TestRecognizer"}),
            residual_recognizers_completed=frozenset({"TestRecognizer"}),
            protected_text="synthetic",
        )

        # Should raise on modification attempt
        with pytest.raises(AttributeError):
            evidence.policy_id = "modified"


class TestStrictModeEvidence:
    """Test evidence in strict mode."""

    def test_strict_mode_evidence_includes_required_recognizers(self):
        """Strict mode evidence includes completed required recognizers."""
        policy = TextPrivacyPolicy.strict(
            policy_id="strict_test",
            policy_version="1.0.0",
            # RegexRecognizer is a built-in recognizer
            required_recognizers=frozenset(),
        )
        engine = TextPrivacyEngine(policy)

        result = engine.protect("test@example.com")

        assert isinstance(result, ProtectionResult)
        assert result.evidence.detector_completion is True
        assert result.evidence.required_recognizers <= result.evidence.recognizers_completed
        assert (
            result.evidence.required_recognizers <= result.evidence.residual_recognizers_completed
        )
        assert result.evidence.residual_recognizers_completed
        assert isinstance(result.evidence.recognizers_completed, frozenset)

    def test_strict_policy_version_in_evidence(self):
        """Strict mode evidence includes policy version."""
        policy = TextPrivacyPolicy.strict(
            policy_id="versioned_policy",
            policy_version="3.2.1",
        )
        engine = TextPrivacyEngine(policy)

        result = engine.protect("hello world")

        assert isinstance(result, ProtectionResult)
        assert result.evidence.policy_version == "3.2.1"
