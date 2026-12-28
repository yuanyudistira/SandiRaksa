"""
Text privacy engine.

Headless SDK entry point for privacy protection. Fail-closed design
ensures no PII leakage on errors.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

from sandiraksa.clipboard.models import Finding
from sandiraksa.clipboard.normalize import normalize_findings
from sandiraksa.clipboard.treatment import protect_text
from sandiraksa.detection.shared_scan import build_context, build_engine, detect

from sandiraksa.sdk.policy import TextPrivacyPolicy
from sandiraksa.sdk.result import BlockedResult, ProtectionResult, ProtectionStatus

if TYPE_CHECKING:
    from sandiraksa.detection.engine import DetectionEngine
    from sandiraksa.detection.shared_scan import DetectionMatch


class _LeakageSeverity(str, Enum):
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


class _SDKRescanEngine:
    """
    Minimal rescan engine for SDK use.

    Re-scans protected output to ensure no sensitive data leaked through.
    Does not depend on the full protection module.
    """

    def __init__(
        self,
        detection_engine: "DetectionEngine",
        strict_mode: bool = True,
    ) -> None:
        self._engine = detection_engine
        self._strict_mode = strict_mode
        self._protected_values: set[str] = set()

    def set_protected_values(self, values: set[str]) -> None:
        """Set the values that were tokenized/redacted."""
        self._protected_values = values

    def rescan_text(
        self,
        text: str,
        enabled_entity_types: set[str],
        min_confidence: float,
    ) -> list[_LeakageFinding]:
        """
        Re-scan text for potential leakage.

        Args:
            text: Text to scan.
            enabled_entity_types: Entity types to check for.
            min_confidence: Minimum confidence threshold.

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
                        text=match.text,
                        entity_type=match.entity_type,
                    )
                )
        except Exception:
            # Rescan detection failure is treated as a finding
            findings.append(
                _LeakageFinding(
                    severity=_LeakageSeverity.CRITICAL,
                    text="",
                    entity_type=None,
                )
            )

        # 2. Check for original protected values (case-insensitive)
        for value in self._protected_values:
            if value and value.lower() in text.lower():
                findings.append(
                    _LeakageFinding(
                        severity=_LeakageSeverity.CRITICAL,
                        text=value,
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
    """

    def __init__(self, policy: TextPrivacyPolicy) -> None:
        """
        Initialize engine with the given policy.

        Args:
            policy: Immutable policy configuration.
        """
        self._policy = policy
        self._detection_engine = build_engine()
        self._rescan_engine = _SDKRescanEngine(
            detection_engine=self._detection_engine,
            strict_mode=True,
        )

    def protect(self, text: str) -> ProtectionResult | BlockedResult:
        """
        Protect text by detecting and redacting PII.

        Fail-closed: returns BlockedResult on:
        - Oversized input (> max_input_bytes)
        - Oversized output (> max_output_bytes)
        - Detector failure
        - Invalid spans from detection
        - Residual findings after redaction
        - Timeout exceeded

        Args:
            text: Input text to protect.

        Returns:
            ProtectionResult with protected_text and entity_counts on success,
            BlockedResult with reason_code on failure.
        """
        policy_id = self._policy.policy_id

        # 1. Check input size
        input_bytes = len(text.encode("utf-8"))
        if input_bytes > self._policy.max_input_bytes:
            return BlockedResult(reason_code="input_oversized", policy_id=policy_id)

        # 2. Run with timeout
        with _timeout_context(self._policy.deadline_seconds) as timeout_flag:
            try:
                # 3. Run detection
                context = build_context(
                    entities=set(self._policy.enabled_entity_types),
                    min_confidence=self._policy.min_confidence,
                )

                try:
                    matches = detect(self._detection_engine, context, text)
                except Exception:
                    return BlockedResult(
                        reason_code="detector_failure", policy_id=policy_id
                    )

                # Check timeout after detection
                if timeout_flag.is_set():
                    return BlockedResult(
                        reason_code="timeout_exceeded", policy_id=policy_id
                    )

                # 4. Validate spans
                if not self._validate_spans(matches, len(text)):
                    return BlockedResult(
                        reason_code="invalid_spans", policy_id=policy_id
                    )

                # 5. Convert to Findings, normalize overlaps, and apply treatment
                findings = self._matches_to_findings(matches)
                findings = normalize_findings(findings)
                protected_text = protect_text(text, findings)

                # Check timeout after treatment
                if timeout_flag.is_set():
                    return BlockedResult(
                        reason_code="timeout_exceeded", policy_id=policy_id
                    )

                # 6. Check output size
                output_bytes = len(protected_text.encode("utf-8"))
                if output_bytes > self._policy.max_output_bytes:
                    return BlockedResult(
                        reason_code="output_oversized", policy_id=policy_id
                    )

                # 7. Rescan for residual leakage
                original_values = {m.text for m in matches if m.text}
                self._rescan_engine.set_protected_values(original_values)

                leakages = self._rescan_engine.rescan_text(
                    protected_text,
                    enabled_entity_types=set(self._policy.enabled_entity_types),
                    min_confidence=self._policy.min_confidence,
                )
                has_residual = any(
                    l.severity == _LeakageSeverity.CRITICAL for l in leakages
                )

                # Check timeout after rescan
                if timeout_flag.is_set():
                    return BlockedResult(
                        reason_code="timeout_exceeded", policy_id=policy_id
                    )

                if has_residual:
                    return BlockedResult(
                        reason_code="residual_findings", policy_id=policy_id
                    )

                # 8. Build entity counts
                entity_counts: dict[str, int] = {}
                for m in matches:
                    entity_counts[m.entity_type] = (
                        entity_counts.get(m.entity_type, 0) + 1
                    )

                return ProtectionResult(
                    protected_text=protected_text,
                    status=ProtectionStatus.PROTECTED,
                    policy_id=policy_id,
                    detector_completion=True,
                    entity_counts=entity_counts,
                    residual_verified=True,
                )

            except Exception:
                # Fail-closed on any unexpected error
                return BlockedResult(
                    reason_code="internal_error", policy_id=policy_id
                )

    def _validate_spans(self, matches: list["DetectionMatch"], text_len: int) -> bool:
        """Validate that all detection spans are within bounds and non-negative."""
        for m in matches:
            if m.start < 0 or m.end < 0:
                return False
            if m.start > m.end:
                return False
            if m.end > text_len:
                return False
        return True

    def _matches_to_findings(self, matches: list["DetectionMatch"]) -> list[Finding]:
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


__all__ = ["TextPrivacyEngine"]
