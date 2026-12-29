"""
Text privacy policy configuration.

Frozen, immutable policy objects that configure TextPrivacyEngine behavior.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from sandiraksa.detection.shared_scan import FULL_CONTENT_ENTITIES

# Valid locales supported by the SDK
SUPPORTED_LOCALES = frozenset({"id_ID", "en_US"})

# Policy ID must be alphanumeric with optional underscores/hyphens
_POLICY_ID_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$")


class PolicyValidationError(ValueError):
    """Raised when policy configuration is invalid."""

    pass


@dataclass(frozen=True)
class TextPrivacyPolicy:
    """
    Immutable policy configuration for text privacy protection.

    Specifies which entity types to detect, confidence thresholds,
    size limits, and timeout parameters.

    In strict mode, required_recognizers must all complete successfully
    or the protection operation is blocked.
    """

    policy_id: str
    policy_version: str
    enabled_entity_types: frozenset[str]
    locale: str
    min_confidence: float
    max_input_bytes: int
    max_output_bytes: int
    deadline_seconds: float
    required_recognizers: frozenset[str]
    strict_mode: bool
    cancellation_token: Callable[[], bool] | None

    def __post_init__(self) -> None:
        """Validate all policy parameters at construction time."""
        self._validate_policy_id()
        self._validate_policy_version()
        self._validate_locale()
        self._validate_confidence()
        self._validate_entity_types()
        self._validate_limits()
        self._validate_deadline()

    def _validate_policy_id(self) -> None:
        """Validate policy_id format."""
        if not self.policy_id:
            raise PolicyValidationError("policy_id cannot be empty")
        if not _POLICY_ID_PATTERN.match(self.policy_id):
            raise PolicyValidationError(
                "policy_id must start with a letter and contain only "
                "alphanumeric characters, underscores, or hyphens (max 64 chars)"
            )

    def _validate_policy_version(self) -> None:
        """Validate policy_version format."""
        if not self.policy_version:
            raise PolicyValidationError("policy_version cannot be empty")
        # Simple semver-like check
        if not re.match(r"^\d+\.\d+(\.\d+)?(-[a-zA-Z0-9]+)?$", self.policy_version):
            raise PolicyValidationError(
                "policy_version must be semver-like (e.g., '1.0', '1.0.0', '1.0.0-alpha')"
            )

    def _validate_locale(self) -> None:
        """Validate locale is supported."""
        if self.locale not in SUPPORTED_LOCALES:
            raise PolicyValidationError(
                f"locale must be one of: {sorted(SUPPORTED_LOCALES)}"
            )

    def _validate_confidence(self) -> None:
        """Validate min_confidence is in valid range."""
        if not isinstance(self.min_confidence, (int, float)):
            raise PolicyValidationError("min_confidence must be a number")
        if not 0.0 <= self.min_confidence <= 1.0:
            raise PolicyValidationError(
                "min_confidence must be between 0.0 and 1.0"
            )

    def _validate_entity_types(self) -> None:
        """Validate enabled_entity_types against supported types."""
        if not self.enabled_entity_types:
            raise PolicyValidationError("enabled_entity_types cannot be empty")
        unsupported = self.enabled_entity_types - FULL_CONTENT_ENTITIES
        if unsupported:
            raise PolicyValidationError(
                f"unsupported entity types: {sorted(unsupported)}. "
                f"Supported types: {sorted(FULL_CONTENT_ENTITIES)}"
            )

    def _validate_limits(self) -> None:
        """Validate size limits are positive."""
        if self.max_input_bytes <= 0:
            raise PolicyValidationError("max_input_bytes must be positive")
        if self.max_output_bytes <= 0:
            raise PolicyValidationError("max_output_bytes must be positive")

    def _validate_deadline(self) -> None:
        """Validate deadline is positive and finite."""
        if not isinstance(self.deadline_seconds, (int, float)):
            raise PolicyValidationError("deadline_seconds must be a number")
        if self.deadline_seconds <= 0:
            raise PolicyValidationError("deadline_seconds must be positive")
        if self.deadline_seconds == float("inf"):
            raise PolicyValidationError("deadline_seconds must be finite")

    def is_cancelled(self) -> bool:
        """Check if cancellation has been requested."""
        if self.cancellation_token is None:
            return False
        try:
            return self.cancellation_token()
        except Exception:
            # Safe fallback - don't cancel on error
            return False

    @classmethod
    def default(cls) -> TextPrivacyPolicy:
        """
        Return a sensible default policy.

        Uses FULL_CONTENT_ENTITIES from the detection subsystem,
        1MB input limit, 30 second deadline.
        """
        return cls(
            policy_id="default",
            policy_version="1.0.0",
            enabled_entity_types=frozenset(FULL_CONTENT_ENTITIES),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,  # 1 MB
            max_output_bytes=2_097_152,  # 2 MB (redaction labels can expand)
            deadline_seconds=30.0,
            required_recognizers=frozenset(),
            strict_mode=False,
            cancellation_token=None,
        )

    @classmethod
    def strict(
        cls,
        policy_id: str = "strict",
        policy_version: str = "1.0.0",
        required_recognizers: frozenset[str] | None = None,
        cancellation_token: Callable[[], bool] | None = None,
    ) -> TextPrivacyPolicy:
        """
        Return a strict mode policy.

        Strict mode requires all required_recognizers to complete successfully.
        Empty findings do NOT count as successful detector completion in strict mode.
        """
        return cls(
            policy_id=policy_id,
            policy_version=policy_version,
            enabled_entity_types=frozenset(FULL_CONTENT_ENTITIES),
            locale="id_ID",
            min_confidence=0.5,
            max_input_bytes=1_048_576,  # 1 MB
            max_output_bytes=2_097_152,  # 2 MB
            deadline_seconds=30.0,
            required_recognizers=required_recognizers or frozenset(),
            strict_mode=True,
            cancellation_token=cancellation_token,
        )


__all__ = ["SUPPORTED_LOCALES", "PolicyValidationError", "TextPrivacyPolicy"]
