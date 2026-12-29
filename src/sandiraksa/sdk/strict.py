"""
Strict mode detector validation.

Provides validation for strict SDK execution profile where all required
recognizers must complete successfully. Uses safe error codes only -
never exposes raw exception strings.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from sandiraksa.sdk.result import (
    ERROR_NLP_ARTIFACT_MISSING,
    ERROR_RECOGNIZER_MISSING,
    BlockedResult,
)

if TYPE_CHECKING:
    from sandiraksa.detection.engine import DetectionEngine, Recognizer


logger = logging.getLogger(__name__)


class StrictDetectorValidator:
    """
    Validates required recognizers in strict mode.

    Ensures that all recognizers specified as required are:
    1. Present in the engine registry
    2. Have their NLP artifacts loaded (if applicable)

    Returns safe error codes on failure, never raw exceptions.
    """

    def __init__(self, policy_id: str) -> None:
        """
        Initialize validator.

        Args:
            policy_id: Policy ID to include in BlockedResults.
        """
        self._policy_id = policy_id

    def validate_required_recognizers(
        self,
        engine: DetectionEngine,
        required_recognizers: frozenset[str],
    ) -> BlockedResult | None:
        """
        Validate that all required recognizers exist in the engine registry.

        Args:
            engine: Detection engine instance.
            required_recognizers: Set of required recognizer names.

        Returns:
            BlockedResult if validation fails, None if all recognizers present.
        """
        if not required_recognizers:
            return None

        registry = engine.registry
        available_recognizers = {r.name for r in registry.all()}

        missing = required_recognizers - available_recognizers
        if missing:
            # Log at debug level - no sensitive data
            logger.debug(
                "Strict mode: required recognizers not found: %d missing",
                len(missing),
            )
            return BlockedResult(
                reason_code=ERROR_RECOGNIZER_MISSING,
                policy_id=self._policy_id,
            )

        return None

    def validate_nlp_artifacts(
        self,
        engine: DetectionEngine,
        required_recognizers: frozenset[str],
    ) -> BlockedResult | None:
        """
        Validate that required NLP artifacts are loaded.

        Some recognizers (e.g., IndonesianPersonRecognizer) require NLP
        models to be loaded. This validates they are available.

        Args:
            engine: Detection engine instance.
            required_recognizers: Set of required recognizer names.

        Returns:
            BlockedResult if NLP artifacts missing, None if available.
        """
        if not required_recognizers:
            return None

        registry = engine.registry

        for name in required_recognizers:
            recognizer = registry.get(name)
            if recognizer is None:
                continue  # Already validated in validate_required_recognizers

            # Check for NLP artifact requirement
            if self._requires_nlp_model(recognizer) and not self._nlp_model_available(
                recognizer
            ):
                logger.debug("Strict mode: NLP artifact missing for recognizer")
                return BlockedResult(
                    reason_code=ERROR_NLP_ARTIFACT_MISSING,
                    policy_id=self._policy_id,
                )

        return None

    def _requires_nlp_model(self, recognizer: Recognizer) -> bool:
        """Check if recognizer requires NLP model."""
        # Recognizers that need NLP models have specific indicators
        # IndonesianPersonRecognizer uses spaCy NER
        return hasattr(recognizer, "_nlp") or hasattr(recognizer, "_model")

    def _nlp_model_available(self, recognizer: Recognizer) -> bool:
        """Check if recognizer's NLP model is loaded."""
        try:
            # Check for spaCy model
            if hasattr(recognizer, "_nlp"):
                nlp = getattr(recognizer, "_nlp", None)
                return nlp is not None

            # Check for generic model attribute
            if hasattr(recognizer, "_model"):
                model = getattr(recognizer, "_model", None)
                return model is not None

            return True
        except Exception:
            # Safe fallback - assume unavailable on error
            return False


def verify_all_recognizers_completed(
    recognizers_invoked: set[str],
    required_recognizers: frozenset[str],
) -> bool:
    """
    Verify that all required recognizers were invoked.

    Args:
        recognizers_invoked: Set of recognizer names that completed.
        required_recognizers: Set of recognizers that must complete.

    Returns:
        True if all required recognizers completed, False otherwise.
    """
    if not required_recognizers:
        return True

    return required_recognizers.issubset(recognizers_invoked)


__all__ = [
    "StrictDetectorValidator",
    "verify_all_recognizers_completed",
]
