"""
SandiRaksa Headless Privacy SDK.

Public interface for text privacy protection without desktop/GUI dependencies.

Usage:
    from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

    policy = TextPrivacyPolicy.default()
    engine = TextPrivacyEngine(policy)
    result = engine.protect("My email is john@example.com")

    if isinstance(result, ProtectionResult):
        print(result.protected_text)  # "My email is [EMAIL_REDACTED]"
        print(result.entity_counts)   # {"EMAIL_ADDRESS": 1}
        print(result.evidence)        # ProtectionEvidence with verification data

Strict mode:
    from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

    policy = TextPrivacyPolicy.strict(
        policy_id="my_policy",
        required_recognizers=frozenset({"NIKRecognizer", "RegexRecognizer"}),
    )
    engine = TextPrivacyEngine(policy)
    result = engine.protect("NIK: 3171231505950001")

    # In strict mode, all required recognizers must complete
    # or a BlockedResult is returned
"""

from sandiraksa.sdk.engine import TextPrivacyEngine, recalculate_remaining_time
from sandiraksa.sdk.policy import (
    SUPPORTED_LOCALES,
    PolicyValidationError,
    TextPrivacyPolicy,
)
from sandiraksa.sdk.result import (
    ERROR_CANCELLED,
    ERROR_CUSTOM_PATTERN_FAILED,
    ERROR_DETECTOR_FAILURE,
    ERROR_INPUT_OVERSIZED,
    ERROR_INTERNAL,
    ERROR_INVALID_SPANS,
    ERROR_NLP_ARTIFACT_MISSING,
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
from sandiraksa.sdk.strict import StrictDetectorValidator

__all__ = [
    "ERROR_CANCELLED",
    "ERROR_CUSTOM_PATTERN_FAILED",
    "ERROR_DETECTOR_FAILURE",
    # Error codes
    "ERROR_INPUT_OVERSIZED",
    "ERROR_INTERNAL",
    "ERROR_INVALID_SPANS",
    "ERROR_NLP_ARTIFACT_MISSING",
    "ERROR_OUTPUT_OVERSIZED",
    "ERROR_RECOGNIZER_FAILED",
    "ERROR_RECOGNIZER_MISSING",
    "ERROR_RESIDUAL_FINDINGS",
    "ERROR_TIMEOUT_EXCEEDED",
    "SUPPORTED_LOCALES",
    "BlockedResult",
    # Validation
    "PolicyValidationError",
    "ProtectionEvidence",
    "ProtectionResult",
    "ProtectionStatus",
    "StrictDetectorValidator",
    # Core types
    "TextPrivacyEngine",
    "TextPrivacyPolicy",
    # Helpers
    "recalculate_remaining_time",
]
