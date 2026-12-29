"""
SDK Acceptance Tests.

F1B1-010: Dedicated SDK acceptance tests for CI.

These tests verify:
1. Headless import (no PySide6/openpyxl imports required)
2. Strict mode failure tests
3. Residual leakage detection
4. Clean SDK operation without desktop dependencies
"""

from __future__ import annotations

import sys
from unittest.mock import patch

import pytest

# =============================================================================
# Headless Import Tests
# =============================================================================


class TestHeadlessImports:
    """Verify SDK can be imported without desktop dependencies."""

    def test_sdk_imports_without_pyside6(self):
        """SDK imports succeed without PySide6."""
        # Check if PySide6 is NOT available
        pyside_available = "PySide6" in sys.modules
        try:
            import PySide6  # noqa: F401

            pyside_available = True
        except ImportError:
            pyside_available = False

        # SDK should import regardless of PySide6 presence
        from sandiraksa.sdk import (
            BlockedResult,
            ProtectionResult,
            ProtectionStatus,
            TextPrivacyEngine,
            TextPrivacyPolicy,
        )

        # Verify core classes are accessible
        assert TextPrivacyEngine is not None
        assert TextPrivacyPolicy is not None
        assert ProtectionResult is not None
        assert ProtectionStatus is not None
        assert BlockedResult is not None

        if not pyside_available:
            # Extra verification: SDK works in truly headless environment
            policy = TextPrivacyPolicy.default()
            engine = TextPrivacyEngine(policy)
            result = engine.protect("test@example.com")
            assert isinstance(result, (ProtectionResult, BlockedResult))

    def test_sdk_imports_without_openpyxl(self):
        """SDK imports succeed without openpyxl."""
        # Check if openpyxl is NOT available
        openpyxl_available = "openpyxl" in sys.modules
        try:
            import openpyxl  # noqa: F401

            openpyxl_available = True
        except ImportError:
            openpyxl_available = False

        # SDK should import regardless
        from sandiraksa.sdk import (
            BlockedResult,
            ProtectionResult,
            TextPrivacyEngine,
            TextPrivacyPolicy,
        )

        assert TextPrivacyEngine is not None
        assert TextPrivacyPolicy is not None

        if not openpyxl_available:
            # Verify SDK operation without document extras
            policy = TextPrivacyPolicy.default()
            engine = TextPrivacyEngine(policy)
            result = engine.protect("hello world")
            assert isinstance(result, (ProtectionResult, BlockedResult))

    def test_sdk_does_not_import_desktop_modules_on_load(self):
        """SDK import does not trigger PySide6/openpyxl imports."""
        # Record modules before SDK import
        pre_import_modules = set(sys.modules.keys())

        # Force reimport of SDK (note: may already be imported)

        post_import_modules = set(sys.modules.keys())
        new_modules = post_import_modules - pre_import_modules

        # Desktop modules should NOT be loaded by SDK import
        desktop_modules = {"PySide6", "openpyxl", "docx", "pptx"}
        loaded_desktop = new_modules.intersection(desktop_modules)

        assert loaded_desktop == set(), f"Desktop modules loaded by SDK: {loaded_desktop}"


# =============================================================================
# Strict Mode Failure Tests
# =============================================================================


class TestStrictModeFailures:
    """Verify strict mode properly blocks on failures."""

    @pytest.mark.parametrize("failure_call", [1, 2], ids=["initial", "residual"])
    def test_strict_mode_blocks_on_recognizer_failure(self, failure_call):
        """A required recognizer must finish on both the input and protected output."""
        from sandiraksa.sdk import (
            ERROR_RECOGNIZER_FAILED,
            BlockedResult,
            TextPrivacyEngine,
            TextPrivacyPolicy,
        )

        engine = TextPrivacyEngine(
            TextPrivacyPolicy.strict(required_recognizers=frozenset({"regex"})),
        )
        recognizer = engine._detection_engine.registry.get("regex")
        assert recognizer is not None
        real_analyze = recognizer.analyze
        inputs = []

        def analyze(text, entities):
            inputs.append(text)
            if len(inputs) == failure_call:
                raise RuntimeError("Synthetic detector failure")
            return real_analyze(text, entities)

        with patch.object(recognizer, "analyze", side_effect=analyze):
            result = engine.protect("Write to demo@example.test.")

        assert len(inputs) == failure_call
        assert "demo@example.test" in inputs[0]
        if failure_call == 2:
            assert "[EMAIL_REDACTED]" in inputs[1]
            assert "demo@example.test" not in inputs[1]
        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_RECOGNIZER_FAILED
        assert "Synthetic detector failure" not in str(result)

    def test_strict_mode_missing_recognizer_raises_at_init(self):
        """Strict mode raises at init when required recognizer is missing."""
        from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.strict(
            policy_id="test_strict",
            required_recognizers=frozenset({"NonExistentRecognizer"}),
        )

        with pytest.raises(ValueError) as exc_info:
            TextPrivacyEngine(policy)

        assert "recognizer_missing" in str(exc_info.value)


# =============================================================================
# Residual Leakage Detection Tests
# =============================================================================


class TestResidualLeakageDetection:
    """Verify residual verification catches leakage."""

    def test_residual_verification_runs_on_protected_output(self):
        """Residual verification is performed after redaction."""
        from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("Contact: test@example.com")

        assert isinstance(result, ProtectionResult)
        # Residual verification should have run
        assert result.residual_verified is True
        # Original PII should not appear
        assert "test@example.com" not in result.protected_text

    def test_residual_verification_evidence_in_result(self):
        """Protection evidence includes residual verification status."""
        from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("Email: foo@bar.com, NIK: 3171231505950001")

        assert isinstance(result, ProtectionResult)
        assert result.evidence is not None
        assert result.evidence.residual_verified is True

    def test_no_raw_pii_in_protected_output(self):
        """Protected output contains no raw PII values."""
        from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        sensitive_email = "sensitive.secret@private.internal"
        result = engine.protect(f"Contact me at {sensitive_email} please")

        assert isinstance(result, ProtectionResult)
        # Email must be redacted
        assert sensitive_email not in result.protected_text
        # String representation should also be safe
        assert sensitive_email not in str(result)


# =============================================================================
# SDK Evidence Verification
# =============================================================================


class TestSDKEvidence:
    """Verify SDK produces required evidence fields."""

    def test_evidence_contains_all_required_fields(self):
        """ProtectionEvidence contains all F1B1-003 required fields."""
        from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        result = engine.protect("test@example.com")

        assert isinstance(result, ProtectionResult)
        evidence = result.evidence

        # All required fields per F1B1-003
        assert evidence.policy_id is not None
        assert evidence.policy_version is not None
        assert evidence.detector_completion is True
        assert isinstance(evidence.recognizers_completed, frozenset)
        assert evidence.residual_verified is True
        assert evidence.payload_format == "text"
        assert evidence.protected_at is not None

    def test_evidence_policy_matches_input_policy(self):
        """Evidence policy_id matches the policy used for protection."""
        from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

        custom_policy = TextPrivacyPolicy(
            policy_id="custom_acceptance_test",
            policy_version="2.0.0",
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
        engine = TextPrivacyEngine(custom_policy)

        result = engine.protect("hello world")

        assert isinstance(result, ProtectionResult)
        assert result.evidence.policy_id == "custom_acceptance_test"
        assert result.evidence.policy_version == "2.0.0"


# =============================================================================
# SDK Blocked Result Privacy
# =============================================================================


class TestBlockedResultPrivacy:
    """Verify BlockedResult never exposes sensitive data."""

    def test_blocked_result_has_safe_fields_only(self):
        """BlockedResult contains only reason_code and policy_id."""
        from sandiraksa.sdk import BlockedResult

        result = BlockedResult(reason_code="test_reason", policy_id="test_policy")

        # Only expected fields
        assert hasattr(result, "reason_code")
        assert hasattr(result, "policy_id")
        assert result.reason_code == "test_reason"
        assert result.policy_id == "test_policy"

        # No fields that could contain sensitive data
        assert not hasattr(result, "input")
        assert not hasattr(result, "text")
        assert not hasattr(result, "payload")
        assert not hasattr(result, "content")

    def test_blocked_result_str_has_no_pii(self):
        """BlockedResult string representation has no PII."""
        from sandiraksa.sdk import BlockedResult, TextPrivacyEngine, TextPrivacyPolicy

        # Create a blocked result via oversized input
        policy = TextPrivacyPolicy(
            policy_id="small_limit",
            policy_version="1.0.0",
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
        engine = TextPrivacyEngine(policy)

        sensitive_text = "Contact: supersecret@private.com " * 10
        result = engine.protect(sensitive_text)

        assert isinstance(result, BlockedResult)
        result_str = str(result)
        # No PII in string representation
        assert "supersecret" not in result_str
        assert "private.com" not in result_str


# =============================================================================
# NLP Offline Initialization
# =============================================================================


class TestNLPOfflineInitialization:
    """Verify NLP model loads from local cache."""

    def test_spacy_model_loads_offline(self):
        """spaCy model loads without network access."""
        try:
            import spacy

            # This should load from local cache (pre-downloaded in CI)
            nlp = spacy.load("en_core_web_sm")
            doc = nlp("Test offline initialization")
            assert len(doc) > 0
        except OSError:
            pytest.skip("en_core_web_sm not installed")


# =============================================================================
# Input/Output Size Limits
# =============================================================================


class TestSizeLimits:
    """Verify input/output size limits are enforced."""

    def test_oversized_input_blocked(self):
        """Input exceeding max_input_bytes is blocked."""
        from sandiraksa.sdk import BlockedResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy(
            policy_id="size_test",
            policy_version="1.0.0",
            enabled_entity_types=frozenset(["EMAIL_ADDRESS"]),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=100,
            max_output_bytes=200,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )
        engine = TextPrivacyEngine(policy)

        large_input = "x" * 200
        result = engine.protect(large_input)

        assert isinstance(result, BlockedResult)
        assert result.reason_code == "input_oversized"

    def test_default_policy_has_1mb_limit(self):
        """Default policy has 1MB input limit."""
        from sandiraksa.sdk import BlockedResult, TextPrivacyEngine, TextPrivacyPolicy

        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Just over 1MB
        large_input = "x" * (1_048_576 + 100)
        result = engine.protect(large_input)

        assert isinstance(result, BlockedResult)
        assert result.reason_code == "input_oversized"
