"""
Text privacy engine.

Headless SDK entry point for privacy protection. Fail-closed design
ensures no PII leakage on errors.
"""

from __future__ import annotations

import logging
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from sandiraksa.clipboard.models import Finding
from sandiraksa.clipboard.normalize import normalize_findings
from sandiraksa.clipboard.treatment import protect_text
from sandiraksa.detection.shared_scan import build_context, build_engine, detect
from sandiraksa.sdk.result import (
    ERROR_CANCELLED,
    ERROR_CUSTOM_PATTERN_FAILED,
    ERROR_DETECTOR_FAILURE,
    ERROR_INPUT_OVERSIZED,
    ERROR_INTERNAL,
    ERROR_INVALID_SPANS,
    ERROR_OUTPUT_OVERSIZED,
    ERROR_RECOGNIZER_FAILED,
    ERROR_RECOGNIZER_MISSING,
    ERROR_RESIDUAL_FINDINGS,
    ERROR_TIMEOUT_EXCEEDED,
    BlockedResult,
    ProtectionEvidence,
    ProtectionResult,
    ProtectionStatus,
)
from sandiraksa.sdk.strict import StrictDetectorValidator, verify_all_recognizers_completed

if TYPE_CHECKING:
    from sandiraksa.detection.engine import DetectionEngine
    from sandiraksa.detection.shared_scan import DetectionMatch
    from sandiraksa.sdk.policy import TextPrivacyPolicy


logger = logging.getLogger(__name__)


class _LeakageSeverity(StrEnum):
    """Severity of detected leakage (SDK-internal)."""

    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


@dataclass
class _LeakageFinding:
    """A potential leakage found during re-scan (SDK-internal)."""

    severity: _LeakageSeverity
    text: str
    entity_type: str | None = None


@contextmanager
def _timeout_context(seconds: float):
    """
    Context manager for deadline enforcement.

    Uses threading.Timer for cross-platform compatibility since
    signal.alarm is Unix-only.
    """
    timeout_occurred = threading.Event()
    timer = None

    def _timeout_handler():
        timeout_occurred.set()

    if seconds > 0:
        timer = threading.Timer(seconds, _timeout_handler)
        timer.start()

    try:
        yield timeout_occurred
    finally:
        if timer is not None:
            timer.cancel()


def recalculate_remaining_time(started_at: float, deadline_seconds: float) -> float:
    """
    Calculate remaining time from deadline.

    Args:
        started_at: Unix timestamp when operation started.
        deadline_seconds: Original deadline in seconds.

    Returns:
        Remaining seconds, or 0 if deadline passed.
    """
    elapsed = time.monotonic() - started_at
    remaining = deadline_seconds - elapsed
    return max(0.0, remaining)


class _SDKRescanEngine:
    """
    Minimal rescan engine for SDK use.

    Re-scans protected output to ensure no sensitive data leaked through.
    Does not depend on the full protection module.
    """

    def __init__(
        self,
        detection_engine: DetectionEngine,
        strict_mode: bool = True,
    ) -> None:
        self._engine = detection_engine
        self._strict_mode = strict_mode
        # Do NOT retain raw values between calls for security
        # Values are set per-call and cleared after use

    def rescan_text(
        self,
        text: str,
        enabled_entity_types: set[str],
        min_confidence: float,
        protected_values: set[str],
    ) -> list[_LeakageFinding]:
        """
        Re-scan text for potential leakage.

        Args:
            text: Text to scan.
            enabled_entity_types: Entity types to check for.
            min_confidence: Minimum confidence threshold.
            protected_values: Original values that were redacted (passed per-call,
                not stored in engine state).

        Returns:
            List of leakage findings.
        """
        findings: list[_LeakageFinding] = []

        # 1. Check for residual PII using detection engine
        context = build_context(
            entities=enabled_entity_types,
            min_confidence=min_confidence,
        )

        try:
            matches = detect(self._engine, context, text)

            for match in matches:
                # Skip if it looks like a redaction marker
                if self._is_redaction_marker(match.text):
                    continue

                severity = (
                    _LeakageSeverity.CRITICAL
                    if self._strict_mode
                    else self._determine_severity(match.score)
                )
                findings.append(
                    _LeakageFinding(
                        severity=severity,
                        text="[REDACTED]",  # Don't store actual text
                        entity_type=match.entity_type,
                    )
                )
        except Exception:
            # Rescan detection failure is treated as a finding
            # Log error code only, no exception message
            logger.debug("Rescan detection failed")
            findings.append(
                _LeakageFinding(
                    severity=_LeakageSeverity.CRITICAL,
                    text="",
                    entity_type=None,
                )
            )

        # 2. Check for original protected values (case-insensitive)
        for value in protected_values:
            if value and value.lower() in text.lower():
                findings.append(
                    _LeakageFinding(
                        severity=_LeakageSeverity.CRITICAL,
                        text="[REDACTED]",  # Don't expose the value
                        entity_type=None,
                    )
                )

        return findings

    def _is_redaction_marker(self, text: str) -> bool:
        """Check if text is a redaction marker like [TYPE_REDACTED]."""
        return text.startswith("[") and text.endswith("_REDACTED]")

    def _determine_severity(self, score: float) -> _LeakageSeverity:
        """Determine severity based on detection score."""
        if score >= 0.9:
            return _LeakageSeverity.CRITICAL
        elif score >= 0.7:
            return _LeakageSeverity.WARNING
        else:
            return _LeakageSeverity.INFO


class TextPrivacyEngine:
    """
    Headless text privacy protection engine.

    Provides detect-and-redact functionality reusing SandiRaksa's
    detection and treatment subsystems. Fail-closed design returns
    BlockedResult on any error condition.

    Supports two execution profiles:
    - Default (best-effort): Desktop-compatible mode that attempts recovery
    - Strict: SDK mode that blocks on any detector failure or incomplete
              recognizer execution
    """

    def __init__(self, policy: TextPrivacyPolicy) -> None:
        """
        Initialize engine with the given policy.

        Args:
            policy: Immutable policy configuration.

        Raises:
            PolicyValidationError: If policy configuration is invalid.
        """
        self._policy = policy
        self._detection_engine = build_engine()
        self._rescan_engine = _SDKRescanEngine(
            detection_engine=self._detection_engine,
            strict_mode=policy.strict_mode,
        )

        # Strict mode: validate required recognizers exist at initialization
        if policy.strict_mode and policy.required_recognizers:
            validator = StrictDetectorValidator(policy.policy_id)
            blocked = validator.validate_required_recognizers(
                self._detection_engine,
                policy.required_recognizers,
            )
            if blocked:
                raise ValueError(f"Required recognizer not available: {blocked.reason_code}")

            # Validate NLP artifacts
            blocked = validator.validate_nlp_artifacts(
                self._detection_engine,
                policy.required_recognizers,
            )
            if blocked:
                raise ValueError(f"Required NLP artifact not available: {blocked.reason_code}")

    def protect(self, text: str) -> ProtectionResult | BlockedResult:
        """
        Protect text by detecting and redacting PII.

        Fail-closed: returns BlockedResult on:
        - Oversized input (> max_input_bytes)
        - Oversized output (> max_output_bytes)
        - Detector failure
        - Required recognizer failure (strict mode)
        - Custom pattern failure (strict mode)
        - Invalid spans from detection
        - Residual findings after redaction
        - Timeout exceeded
        - Cancellation requested

        Args:
            text: Input text to protect.

        Returns:
            ProtectionResult with protected_text, entity_counts, and evidence
            on success, BlockedResult with reason_code on failure.
        """
        policy_id = self._policy.policy_id
        # Note: started_at reserved for future remaining time calculation

        # 0. Check for cancellation
        if self._policy.is_cancelled():
            return BlockedResult(reason_code=ERROR_CANCELLED, policy_id=policy_id)

        # 1. Check input size
        input_bytes = len(text.encode("utf-8"))
        if input_bytes > self._policy.max_input_bytes:
            return BlockedResult(reason_code=ERROR_INPUT_OVERSIZED, policy_id=policy_id)

        # 2. Run with timeout
        with _timeout_context(self._policy.deadline_seconds) as timeout_flag:
            try:
                # 3. Run detection with recognizer tracking
                context = build_context(
                    entities=set(self._policy.enabled_entity_types),
                    min_confidence=self._policy.min_confidence,
                )

                recognizers_completed: set[str] = set()

                try:
                    matches = self._detect_with_tracking(
                        context,
                        text,
                        recognizers_completed,
                    )
                except _RecognizerMissingError:
                    return BlockedResult(reason_code=ERROR_RECOGNIZER_MISSING, policy_id=policy_id)
                except _CustomPatternError:
                    return BlockedResult(
                        reason_code=ERROR_CUSTOM_PATTERN_FAILED, policy_id=policy_id
                    )
                except _RecognizerError:
                    return BlockedResult(reason_code=ERROR_RECOGNIZER_FAILED, policy_id=policy_id)
                except Exception:
                    # Log error code only, no raw exception
                    logger.debug("Detection failed")
                    return BlockedResult(reason_code=ERROR_DETECTOR_FAILURE, policy_id=policy_id)

                # Check timeout after detection
                if timeout_flag.is_set():
                    return BlockedResult(reason_code=ERROR_TIMEOUT_EXCEEDED, policy_id=policy_id)

                # Check cancellation
                if self._policy.is_cancelled():
                    return BlockedResult(reason_code=ERROR_CANCELLED, policy_id=policy_id)

                # 4. Validate spans
                validation_result = self._validate_spans(matches, len(text))
                if validation_result is not None:
                    return BlockedResult(reason_code=validation_result, policy_id=policy_id)

                # 5. Convert to Findings, normalize overlaps, and apply treatment
                findings = self._matches_to_findings(matches)
                findings = normalize_findings(findings)
                protected_text = protect_text(text, findings)

                # Check timeout after treatment
                if timeout_flag.is_set():
                    return BlockedResult(reason_code=ERROR_TIMEOUT_EXCEEDED, policy_id=policy_id)

                # Check cancellation
                if self._policy.is_cancelled():
                    return BlockedResult(reason_code=ERROR_CANCELLED, policy_id=policy_id)

                # 6. Check output size
                output_bytes = len(protected_text.encode("utf-8"))
                if output_bytes > self._policy.max_output_bytes:
                    return BlockedResult(reason_code=ERROR_OUTPUT_OVERSIZED, policy_id=policy_id)

                # 7. Rescan for residual leakage (strict mode)
                # Pass values per-call, don't store in engine state
                original_values = {m.text for m in matches if m.text}

                residual_completed: set[str] = set()
                if self._policy.strict_mode:
                    try:
                        residual_matches = self._detect_with_tracking(
                            context,
                            protected_text,
                            residual_completed,
                        )
                    except _RecognizerMissingError:
                        return BlockedResult(
                            reason_code=ERROR_RECOGNIZER_MISSING, policy_id=policy_id
                        )
                    except _RecognizerError:
                        return BlockedResult(
                            reason_code=ERROR_RECOGNIZER_FAILED, policy_id=policy_id
                        )
                    except _CustomPatternError:
                        return BlockedResult(
                            reason_code=ERROR_CUSTOM_PATTERN_FAILED, policy_id=policy_id
                        )
                    if self._validate_spans(residual_matches, len(protected_text)):
                        return BlockedResult(reason_code=ERROR_INVALID_SPANS, policy_id=policy_id)
                    folded_output = protected_text.casefold()
                    has_residual = bool(residual_matches) or any(
                        value.casefold() in folded_output for value in original_values
                    )
                else:
                    leakages = self._rescan_engine.rescan_text(
                        protected_text,
                        enabled_entity_types=set(self._policy.enabled_entity_types),
                        min_confidence=self._policy.min_confidence,
                        protected_values=original_values,
                    )
                    has_residual = any(
                        finding.severity == _LeakageSeverity.CRITICAL for finding in leakages
                    )

                # Check timeout after rescan
                if timeout_flag.is_set():
                    return BlockedResult(reason_code=ERROR_TIMEOUT_EXCEEDED, policy_id=policy_id)

                if self._policy.is_cancelled():
                    return BlockedResult(reason_code=ERROR_CANCELLED, policy_id=policy_id)

                if has_residual:
                    return BlockedResult(reason_code=ERROR_RESIDUAL_FINDINGS, policy_id=policy_id)

                # 8. Build entity counts
                entity_counts: dict[str, int] = {}
                for m in matches:
                    entity_counts[m.entity_type] = entity_counts.get(m.entity_type, 0) + 1

                # 9. Create protection evidence
                evidence = ProtectionEvidence.create(
                    policy_id=policy_id,
                    policy_version=self._policy.policy_version,
                    recognizers_completed=frozenset(recognizers_completed),
                    residual_verified=True,
                    required_recognizers=self._policy.required_recognizers,
                    residual_recognizers_completed=frozenset(residual_completed),
                    protected_text=protected_text,
                )

                return ProtectionResult(
                    protected_text=protected_text,
                    status=ProtectionStatus.PROTECTED,
                    policy_id=policy_id,
                    detector_completion=True,
                    entity_counts=entity_counts,
                    residual_verified=True,
                    evidence=evidence,
                )

            except Exception:
                # Fail-closed on any unexpected error
                # Log error code only, no raw exception string
                logger.debug("Protection failed with internal error")
                return BlockedResult(reason_code=ERROR_INTERNAL, policy_id=policy_id)

    def _detect_with_tracking(
        self,
        context,
        text: str,
        recognizers_completed: set[str],
    ) -> list[DetectionMatch]:
        """
        Run detection with recognizer tracking for strict mode.

        Args:
            context: Detection context.
            text: Text to analyze.
            recognizers_completed: Set to populate with completed recognizer names.

        Returns:
            List of detection matches.

        Raises:
            _RecognizerError: If a recognizer fails in strict mode.
            _CustomPatternError: If custom pattern processing fails in strict mode.
        """
        from sandiraksa.detection.shared_scan import DetectionMatch

        if not self._policy.strict_mode and not text.strip():
            return []

        # Run recognizers through engine
        matches: list[DetectionMatch] = []

        # Get recognizers for enabled entities
        entities = list(self._policy.enabled_entity_types)
        recognizers = self._detection_engine.registry.get_for_entities(entities)

        if self._policy.strict_mode and not self._policy.required_recognizers.issubset(
            recognizer.name for recognizer in recognizers
        ):
            raise _RecognizerMissingError()

        for recognizer in recognizers:
            try:
                recognizer_entities = [e for e in entities if e in recognizer.supported_entities]
                if not recognizer_entities:
                    continue

                results = recognizer.analyze(text, recognizer_entities)

                for result in results:
                    matches.append(
                        DetectionMatch(
                            entity_type=result.entity_type,
                            text=result.text,
                            start=result.start,
                            end=result.end,
                            score=result.score,
                        )
                    )

                # Track successful completion
                recognizers_completed.add(recognizer.name)

            except Exception:
                if self._policy.strict_mode:
                    # In strict mode, recognizer failure blocks
                    logger.debug("Recognizer failed in strict mode")
                    raise _RecognizerError() from None
                else:
                    # In best-effort mode, log and continue
                    logger.debug("Recognizer failed, continuing in best-effort mode")
                    continue

        if self._policy.strict_mode:
            if not verify_all_recognizers_completed(
                recognizers_completed,
                self._policy.required_recognizers,
            ):
                raise _RecognizerError()

            # Desktop filters can suppress matches and recover from errors. Strict
            # scans keep every detector hit and process custom patterns without a deny-list.
            try:
                from sandiraksa.detection.custom_patterns import find_custom_matches

                matches.extend(
                    DetectionMatch(cm.label, cm.value, cm.start, cm.end, 0.95)
                    for cm in find_custom_matches(text, strict=True)
                )
            except Exception:
                raise _CustomPatternError() from None
            return matches

        # Apply post-filtering (deny-list, person filter)
        from sandiraksa.detection.context import DetectionResult as DR

        temp_results = [
            DR(
                entity_type=m.entity_type,
                text=m.text,
                start=m.start,
                end=m.end,
                score=m.score,
            )
            for m in matches
        ]
        filtered = self._detection_engine._filter_false_positives(temp_results, text)
        matches = [
            DetectionMatch(
                entity_type=r.entity_type,
                text=r.text,
                start=r.start,
                end=r.end,
                score=r.score,
            )
            for r in filtered
        ]

        # Chain custom patterns
        try:
            from sandiraksa.detection.custom_patterns import find_custom_matches
            from sandiraksa.detection.deny_list import is_denied

            for cm in find_custom_matches(text):
                try:
                    if is_denied(cm.value):
                        continue
                except Exception:  # noqa: S110
                    pass  # Deny-list failure is non-fatal

                matches.append(DetectionMatch(cm.label, cm.value, cm.start, cm.end, 0.95))

        except ImportError:
            # Custom patterns module not available - OK in minimal install
            pass
        except Exception:
            logger.debug("Custom pattern processing failed, continuing")

        return matches

    def _validate_spans(self, matches: list[DetectionMatch], text_len: int) -> str | None:
        """
        Validate that all detection spans are valid.

        Args:
            matches: List of detection matches.
            text_len: Length of the input text.

        Returns:
            Error code if validation fails, None if valid.
        """
        for m in matches:
            # Check for negative values
            if m.start < 0 or m.end < 0:
                return ERROR_INVALID_SPANS

            # Check for empty spans (start == end is invalid)
            if m.start >= m.end:
                return ERROR_INVALID_SPANS

            # Check bounds
            if m.end > text_len:
                return ERROR_INVALID_SPANS

        return None

    def _matches_to_findings(self, matches: list[DetectionMatch]) -> list[Finding]:
        """Convert DetectionMatch objects to Finding objects for treatment."""
        return [
            Finding(
                entity_type=m.entity_type,
                start=m.start,
                end=m.end,
                score=m.score,
                severity="medium",
                text=m.text,
            )
            for m in matches
        ]


class _RecognizerMissingError(Exception):
    """A required recognizer is unavailable for this scan."""


class _RecognizerError(Exception):
    """Internal: recognizer failure in strict mode."""

    pass


class _CustomPatternError(Exception):
    """Internal: custom pattern failure in strict mode."""

    pass


__all__ = ["TextPrivacyEngine", "recalculate_remaining_time"]
