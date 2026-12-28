"""
Text privacy policy configuration.

Frozen, immutable policy objects that configure TextPrivacyEngine behavior.
"""

from __future__ import annotations

from dataclasses import dataclass

from sandiraksa.detection.shared_scan import FULL_CONTENT_ENTITIES


@dataclass(frozen=True)
class TextPrivacyPolicy:
    """
    Immutable policy configuration for text privacy protection.

    Specifies which entity types to detect, confidence thresholds,
    size limits, and timeout parameters.
    """

    policy_id: str
    enabled_entity_types: frozenset[str]
    locale: str
    min_confidence: float
    max_input_bytes: int
    max_output_bytes: int
    deadline_seconds: float

    @classmethod
    def default(cls) -> "TextPrivacyPolicy":
        """
        Return a sensible default policy.

        Uses FULL_CONTENT_ENTITIES from the detection subsystem,
        1MB input limit, 30 second deadline.
        """
        return cls(
            policy_id="default",
            enabled_entity_types=frozenset(FULL_CONTENT_ENTITIES),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,  # 1 MB
            max_output_bytes=2_097_152,  # 2 MB (redaction labels can expand)
            deadline_seconds=30.0,
        )


__all__ = ["TextPrivacyPolicy"]
