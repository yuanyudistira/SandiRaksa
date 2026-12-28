"""
Privacy protection result types.

Frozen, immutable result objects that never expose raw PII values
or internal exception details.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ProtectionStatus(Enum):
    """Outcome status of a protection operation."""

    PROTECTED = "protected"
    BLOCKED = "blocked"


@dataclass(frozen=True)
class ProtectionResult:
    """
    Successful protection result.

    Contains the protected text with [TYPE_REDACTED] markers,
    entity counts by type, and verification metadata.
    Never exposes raw detected values.
    """

    protected_text: str
    status: ProtectionStatus
    policy_id: str
    detector_completion: bool
    entity_counts: dict[str, int]
    residual_verified: bool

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


__all__ = ["ProtectionStatus", "ProtectionResult", "BlockedResult"]
