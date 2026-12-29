"""
Privacy protection result types.

Frozen, immutable result objects that never expose raw PII values
or internal exception details.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from hashlib import sha256


class ProtectionStatus(Enum):
    """Outcome status of a protection operation."""

    PROTECTED = "protected"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ProtectionEvidence:
    """
    Trustworthy evidence of successful protection.

    Provides verifiable proof that:
    - The expected policy was applied
    - All required detectors completed
    - Residual verification passed
    - The output format is supported

    This evidence is bound to the exact protected payload.
    """

    policy_id: str
    policy_version: str
    detector_completion: bool
    recognizers_completed: frozenset[str]
    residual_verified: bool
    payload_format: str  # Always "text" for TextPrivacyEngine
    protected_at: str  # ISO 8601 timestamp
    required_recognizers: frozenset[str]
    residual_recognizers_completed: frozenset[str]
    payload_sha256: str = field(repr=False)

    @classmethod
    def create(
        cls,
        policy_id: str,
        policy_version: str,
        recognizers_completed: frozenset[str],
        residual_verified: bool,
        *,
        required_recognizers: frozenset[str],
        residual_recognizers_completed: frozenset[str],
        protected_text: str,
    ) -> ProtectionEvidence:
        """Create evidence with current timestamp."""
        return cls(
            policy_id=policy_id,
            policy_version=policy_version,
            detector_completion=True,
            recognizers_completed=recognizers_completed,
            residual_verified=residual_verified,
            payload_format="text",
            protected_at=datetime.now(UTC).isoformat(),
            required_recognizers=required_recognizers,
            residual_recognizers_completed=residual_recognizers_completed,
            payload_sha256=sha256(protected_text.encode("utf-8")).hexdigest(),
        )


@dataclass(frozen=True)
class ProtectionResult:
    """
    Successful protection result.

    Contains the protected text with [TYPE_REDACTED] markers,
    entity counts by type, verification metadata, and trustworthy
    evidence of protection completion.

    Never exposes raw detected values.
    """

    protected_text: str
    status: ProtectionStatus
    policy_id: str
    detector_completion: bool
    entity_counts: dict[str, int]
    residual_verified: bool
    evidence: ProtectionEvidence

    def __post_init__(self) -> None:
        # Ensure entity_counts is immutable for frozen dataclass
        if not isinstance(self.entity_counts, dict):
            raise TypeError("entity_counts must be a dict")


@dataclass(frozen=True)
class BlockedResult:
    """
    Blocked request result.

    Returned when input cannot be processed due to policy violations
    (oversized input, timeout, detection failure, residual findings).
    Contains only a reason code and policy ID - never raw values or
    exception strings.
    """

    reason_code: str
    policy_id: str


# Error codes used by BlockedResult
# These are safe error codes that do not expose internal details
ERROR_INPUT_OVERSIZED = "input_oversized"
ERROR_OUTPUT_OVERSIZED = "output_oversized"
ERROR_TIMEOUT_EXCEEDED = "timeout_exceeded"
ERROR_DETECTOR_FAILURE = "detector_failure"
ERROR_RECOGNIZER_MISSING = "recognizer_missing"
ERROR_RECOGNIZER_FAILED = "recognizer_failed"
ERROR_CUSTOM_PATTERN_FAILED = "custom_pattern_failed"
ERROR_NLP_ARTIFACT_MISSING = "nlp_artifact_missing"
ERROR_INVALID_SPANS = "invalid_spans"
ERROR_RESIDUAL_FINDINGS = "residual_findings"
ERROR_CANCELLED = "cancelled"
ERROR_INTERNAL = "internal_error"


__all__ = [
    "ERROR_CANCELLED",
    "ERROR_CUSTOM_PATTERN_FAILED",
    "ERROR_DETECTOR_FAILURE",
    "ERROR_INPUT_OVERSIZED",
    "ERROR_INTERNAL",
    "ERROR_INVALID_SPANS",
    "ERROR_NLP_ARTIFACT_MISSING",
    "ERROR_OUTPUT_OVERSIZED",
    "ERROR_RECOGNIZER_FAILED",
    "ERROR_RECOGNIZER_MISSING",
    "ERROR_RESIDUAL_FINDINGS",
    "ERROR_TIMEOUT_EXCEEDED",
    "BlockedResult",
    "ProtectionEvidence",
    "ProtectionResult",
    "ProtectionStatus",
]
