"""
SDK strict mode tests.

Tests for F1B1-002 regression scenarios:
1. Required recognizer missing
2. Individual recognizer failure
3. Custom pattern processing failure
4. Required NLP artifact missing
5. Unsupported policy/entity type
6. Invalid detection span
11. Privacy deadline exceeded
12. Cancellation before model dispatch
"""

from __future__ import annotations

import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from sandiraksa.sdk import (
    BlockedResult,
    ERROR_CANCELLED,
    ERROR_CUSTOM_PATTERN_FAILED,
    ERROR_INVALID_SPANS,
    ERROR_RECOGNIZER_FAILED,
    ERROR_RECOGNIZER_MISSING,
    ERROR_TIMEOUT_EXCEEDED,
    PolicyValidationError,
    ProtectionResult,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


class TestScenario1RequiredRecognizerMissing:
    """Scenario 1: Required recognizer missing from registry."""

    def test_required_recognizer_not_in_registry_raises_at_init(self):
        """Engine initialization fails when required recognizer is missing."""
        policy = TextPrivacyPolicy.strict(
            policy_id="test_strict",
            required_recognizers=frozenset({"NonExistentRecognizer"}),
        )

        with pytest.raises(ValueError) as exc_info:
            TextPrivacyEngine(policy)

        # Error message should use safe error code
        assert "recognizer_missing" in str(exc_info.value)

    def test_multiple_required_recognizers_one_missing(self):
        """Fails when any of multiple required recognizers is missing."""
        # RegexRecognizer exists, but FakeRecognizer doesn't
        policy = TextPrivacyPolicy.strict(
            policy_id="test_strict",
            required_recognizers=frozenset({"RegexRecognizer", "FakeRecognizer"}),
        )

        with pytest.raises(ValueError) as exc_info:
            TextPrivacyEngine(policy)

        assert "recognizer_missing" in str(exc_info.value)


class TestScenario2RecognizerFailure:
    """Scenario 2: Individual recognizer fails during analyze()."""

    def test_recognizer_failure_in_strict_mode_blocks(self):
        """Strict mode blocks when a recognizer throws exception."""
        policy = TextPrivacyPolicy.strict(
            policy_id="test_strict",
            required_recognizers=frozenset(),  # No specific requirements
        )
        engine = TextPrivacyEngine(policy)

        # Mock a recognizer to throw
        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
        ) as mock_get:
            mock_recognizer = MagicMock()
            mock_recognizer.name = "FailingRecognizer"
            mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]
            mock_recognizer.analyze.side_effect = RuntimeError("Simulated failure")
            mock_get.return_value = [mock_recognizer]

            result = engine.protect("test@example.com")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_RECOGNIZER_FAILED
        # Verify no raw exception message in result
        assert "Simulated failure" not in str(result)

    def test_recognizer_failure_in_best_effort_continues(self):
        """Best-effort mode continues when a recognizer fails."""
        policy = TextPrivacyPolicy.default()  # Non-strict
        engine = TextPrivacyEngine(policy)

        # Mock a recognizer to throw, but have another succeed
        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
        ) as mock_get:
            failing_recognizer = MagicMock()
            failing_recognizer.name = "FailingRecognizer"
            failing_recognizer.supported_entities = ["EMAIL_ADDRESS"]
            failing_recognizer.analyze.side_effect = RuntimeError("Simulated failure")

            working_recognizer = MagicMock()
            working_recognizer.name = "WorkingRecognizer"
            working_recognizer.supported_entities = ["EMAIL_ADDRESS"]
            working_recognizer.analyze.return_value = []

            mock_get.return_value = [failing_recognizer, working_recognizer]

            result = engine.protect("hello world")

        # Should succeed in best-effort mode
        assert isinstance(result, ProtectionResult)


class TestScenario3CustomPatternFailure:
    """Scenario 3: Custom pattern processing fails."""

    def test_custom_pattern_failure_in_strict_mode_blocks(self):
        """Strict mode blocks when custom pattern processing fails."""
        policy = TextPrivacyPolicy.strict(policy_id="test_strict")
        engine = TextPrivacyEngine(policy)

        # Mock custom pattern module to fail when imported inside _detect_with_tracking
        with patch.dict(
            "sys.modules",
            {"sandiraksa.detection.custom_patterns": MagicMock()},
        ):
            # Get the mocked module and make find_custom_matches raise
            import sys

            sys.modules[
                "sandiraksa.detection.custom_patterns"
            ].find_custom_matches = MagicMock(
                side_effect=RuntimeError("Pattern error")
            )

            # Also mock normal detection to succeed with empty results
            with patch.object(
                engine._detection_engine.registry,
                "get_for_entities",
                return_value=[],
            ):
                result = engine.protect("test text")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_CUSTOM_PATTERN_FAILED
        # Verify no raw exception message
        assert "Pattern error" not in str(result)


class TestScenario4NLPArtifactMissing:
    """Scenario 4: Required NLP artifact missing."""

    def test_nlp_artifact_missing_at_init_raises(self):
        """Engine init fails when required recognizer's NLP model is unavailable."""
        # Create a mock recognizer that claims to have NLP but it's None
        mock_recognizer = MagicMock()
        mock_recognizer.name = "IndonesianPersonRecognizer"
        mock_recognizer.supported_entities = ["PERSON"]
        mock_recognizer._nlp = None  # NLP model is missing

        with patch(
            "sandiraksa.sdk.engine.build_engine"
        ) as mock_build:
            mock_engine = MagicMock()
            mock_engine.registry.all.return_value = [mock_recognizer]
            mock_engine.registry.get.return_value = mock_recognizer
            mock_build.return_value = mock_engine

            policy = TextPrivacyPolicy.strict(
                policy_id="test_strict",
                required_recognizers=frozenset({"IndonesianPersonRecognizer"}),
            )

            with pytest.raises(ValueError) as exc_info:
                TextPrivacyEngine(policy)

            assert "nlp_artifact_missing" in str(exc_info.value)


class TestScenario5UnsupportedEntityType:
    """Scenario 5: Unsupported policy or entity type."""

    def test_unsupported_entity_type_in_policy_raises(self):
        """Policy construction fails with unsupported entity types."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="test",
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"UNSUPPORTED_ENTITY"}),
                locale="id_ID",
                min_confidence=0.5,
                max_input_bytes=1024,
                max_output_bytes=2048,
                deadline_seconds=10.0,
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "unsupported entity types" in str(exc_info.value)

    def test_invalid_locale_raises(self):
        """Policy construction fails with unsupported locale."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="test",
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
                locale="unsupported_locale",
                min_confidence=0.5,
                max_input_bytes=1024,
                max_output_bytes=2048,
                deadline_seconds=10.0,
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "locale" in str(exc_info.value)

    def test_invalid_confidence_threshold_raises(self):
        """Policy construction fails with invalid confidence threshold."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="test",
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
                locale="id_ID",
                min_confidence=1.5,  # Invalid: > 1.0
                max_input_bytes=1024,
                max_output_bytes=2048,
                deadline_seconds=10.0,
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "min_confidence" in str(exc_info.value)

    def test_invalid_policy_id_format_raises(self):
        """Policy construction fails with invalid policy_id format."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="123-invalid",  # Must start with letter
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
                locale="id_ID",
                min_confidence=0.5,
                max_input_bytes=1024,
                max_output_bytes=2048,
                deadline_seconds=10.0,
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "policy_id" in str(exc_info.value)

    def test_negative_size_limit_raises(self):
        """Policy construction fails with non-positive size limits."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="test",
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
                locale="id_ID",
                min_confidence=0.5,
                max_input_bytes=-1,  # Invalid
                max_output_bytes=2048,
                deadline_seconds=10.0,
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "max_input_bytes" in str(exc_info.value)


class TestScenario6InvalidSpan:
    """Scenario 6: Invalid detection span."""

    def test_negative_span_start_blocks(self):
        """Detection with negative start index blocks."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        # Create a mock recognizer that returns invalid spans
        mock_recognizer = MagicMock()
        mock_recognizer.name = "MockRecognizer"
        mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]

        # Create a result with negative start
        from sandiraksa.detection.context import DetectionResult

        mock_recognizer.analyze.return_value = [
            DetectionResult(
                entity_type="EMAIL_ADDRESS",
                text="test@example.com",
                start=-1,  # Invalid
                end=16,
                score=0.95,
            )
        ]

        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
            return_value=[mock_recognizer],
        ):
            result = engine.protect("test@example.com in text")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_INVALID_SPANS

    def test_span_beyond_text_length_blocks(self):
        """Detection with end beyond text length blocks."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        from sandiraksa.detection.context import DetectionResult

        mock_recognizer = MagicMock()
        mock_recognizer.name = "MockRecognizer"
        mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]
        mock_recognizer.analyze.return_value = [
            DetectionResult(
                entity_type="EMAIL_ADDRESS",
                text="test@example.com",
                start=0,
                end=1000,  # Beyond text length
                score=0.95,
            )
        ]

        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
            return_value=[mock_recognizer],
        ):
            result = engine.protect("short text")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_INVALID_SPANS

    def test_empty_span_blocks(self):
        """Detection with empty span (start == end) blocks."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        from sandiraksa.detection.context import DetectionResult

        mock_recognizer = MagicMock()
        mock_recognizer.name = "MockRecognizer"
        mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]
        mock_recognizer.analyze.return_value = [
            DetectionResult(
                entity_type="EMAIL_ADDRESS",
                text="",
                start=5,
                end=5,  # Empty span
                score=0.95,
            )
        ]

        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
            return_value=[mock_recognizer],
        ):
            result = engine.protect("test text here")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_INVALID_SPANS

    def test_reversed_span_blocks(self):
        """Detection with start > end blocks."""
        policy = TextPrivacyPolicy.default()
        engine = TextPrivacyEngine(policy)

        from sandiraksa.detection.context import DetectionResult

        mock_recognizer = MagicMock()
        mock_recognizer.name = "MockRecognizer"
        mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]
        mock_recognizer.analyze.return_value = [
            DetectionResult(
                entity_type="EMAIL_ADDRESS",
                text="test@example.com",
                start=10,
                end=5,  # Reversed
                score=0.95,
            )
        ]

        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
            return_value=[mock_recognizer],
        ):
            result = engine.protect("test@example.com in text")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_INVALID_SPANS


class TestScenario11DeadlineExceeded:
    """Scenario 11: Privacy deadline exceeded."""

    def test_timeout_during_detection_blocks(self):
        """Protection blocks when detection takes longer than deadline."""
        policy = TextPrivacyPolicy(
            policy_id="test_timeout",
            policy_version="1.0.0",
            enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,
            max_output_bytes=2_097_152,
            deadline_seconds=0.01,  # 10ms deadline - very short
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )
        engine = TextPrivacyEngine(policy)

        # Mock detection to be slow
        def slow_detect(*args, **kwargs):
            time.sleep(0.1)  # 100ms - longer than deadline
            return []

        with patch("sandiraksa.sdk.engine.detect", side_effect=slow_detect):
            result = engine.protect("test@example.com")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_TIMEOUT_EXCEEDED

    def test_non_positive_deadline_raises(self):
        """Policy with non-positive deadline raises validation error."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="test",
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
                locale="id_ID",
                min_confidence=0.5,
                max_input_bytes=1024,
                max_output_bytes=2048,
                deadline_seconds=0,  # Invalid
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "deadline_seconds" in str(exc_info.value)

    def test_infinite_deadline_raises(self):
        """Policy with infinite deadline raises validation error."""
        with pytest.raises(PolicyValidationError) as exc_info:
            TextPrivacyPolicy(
                policy_id="test",
                policy_version="1.0.0",
                enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
                locale="id_ID",
                min_confidence=0.5,
                max_input_bytes=1024,
                max_output_bytes=2048,
                deadline_seconds=float("inf"),  # Invalid
                required_recognizers=frozenset(),
                strict_mode=False,
                cancellation_token=None,
            )

        assert "deadline_seconds" in str(exc_info.value)


class TestScenario12Cancellation:
    """Scenario 12: Cancellation before model dispatch."""

    def test_cancellation_before_protect_blocks(self):
        """Protection blocks immediately if already cancelled."""
        cancelled = threading.Event()
        cancelled.set()  # Pre-cancelled

        policy = TextPrivacyPolicy(
            policy_id="test_cancel",
            policy_version="1.0.0",
            enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,
            max_output_bytes=2_097_152,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=cancelled.is_set,
        )
        engine = TextPrivacyEngine(policy)

        result = engine.protect("test@example.com")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_CANCELLED

    def test_cancellation_during_processing_blocks(self):
        """Protection blocks if cancelled during processing."""
        cancelled = threading.Event()

        policy = TextPrivacyPolicy(
            policy_id="test_cancel",
            policy_version="1.0.0",
            enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,
            max_output_bytes=2_097_152,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=cancelled.is_set,
        )
        engine = TextPrivacyEngine(policy)

        # Create a mock recognizer that sets cancelled flag during analyze
        from sandiraksa.detection.context import DetectionResult

        def analyze_and_cancel(text, entities):
            cancelled.set()
            return []

        mock_recognizer = MagicMock()
        mock_recognizer.name = "MockRecognizer"
        mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]
        mock_recognizer.analyze.side_effect = analyze_and_cancel

        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
            return_value=[mock_recognizer],
        ):
            result = engine.protect("test@example.com")

        assert isinstance(result, BlockedResult)
        assert result.reason_code == ERROR_CANCELLED

    def test_cancellation_token_exception_does_not_cancel(self):
        """Cancellation token exception doesn't falsely cancel."""

        def broken_token():
            raise RuntimeError("Token check failed")

        policy = TextPrivacyPolicy(
            policy_id="test_cancel",
            policy_version="1.0.0",
            enabled_entity_types=frozenset({"EMAIL_ADDRESS"}),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,
            max_output_bytes=2_097_152,
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=broken_token,
        )
        engine = TextPrivacyEngine(policy)

        # Should not block due to token exception - continues processing
        result = engine.protect("hello world without pii")

        assert isinstance(result, ProtectionResult)


class TestNoRawExceptionsInLogs:
    """Verify no raw exception strings leak into results or logs."""

    def test_blocked_result_has_no_exception_message(self):
        """BlockedResult never contains exception messages."""
        policy = TextPrivacyPolicy.strict(policy_id="test")
        engine = TextPrivacyEngine(policy)

        with patch.object(
            engine._detection_engine.registry,
            "get_for_entities",
        ) as mock_get:
            mock_recognizer = MagicMock()
            mock_recognizer.name = "FailingRecognizer"
            mock_recognizer.supported_entities = ["EMAIL_ADDRESS"]
            mock_recognizer.analyze.side_effect = RuntimeError(
                "Sensitive error: database password123"
            )
            mock_get.return_value = [mock_recognizer]

            result = engine.protect("test@example.com")

        assert isinstance(result, BlockedResult)
        # Should not contain the sensitive error message
        result_str = str(result)
        assert "password123" not in result_str
        assert "Sensitive error" not in result_str
        # Should have safe error code
        assert result.reason_code == ERROR_RECOGNIZER_FAILED
