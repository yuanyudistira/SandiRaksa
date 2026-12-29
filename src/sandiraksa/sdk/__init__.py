"""
SandiRaksa Headless Privacy SDK.

Public interface for text privacy protection without desktop/GUI dependencies.

Usage (Irreversible Redaction):
    from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

    policy = TextPrivacyPolicy.default()
    engine = TextPrivacyEngine(policy)
    result = engine.protect("My email is john@example.com")

    if isinstance(result, ProtectionResult):
        print(result.protected_text)  # "My email is [EMAIL_REDACTED]"
        print(result.entity_counts)   # {"EMAIL_ADDRESS": 1}
        print(result.evidence)        # ProtectionEvidence with verification data

Usage (Reversible Tokenization):
    from sandiraksa.sdk import (
        ReversibleTextPrivacyEngine,
        TextPrivacyPolicy,
        PrivacyScope,
        EphemeralMappingStore,
        TokenizedResult,
        validate_issued_tokens,
    )

    policy = TextPrivacyPolicy.strict(policy_id="mission_policy")
    scope = PrivacyScope.create(
        principal_id="user_123",
        mission_id="mission_456",
        run_id="run_789",
        policy_id=policy.policy_id,
        policy_version=policy.policy_version,
    )
    store = EphemeralMappingStore.create(scope.scope_id)

    try:
        engine = ReversibleTextPrivacyEngine(policy, scope, store)
        result = engine.tokenize("Contact: synthetic@example.com")
        if isinstance(result, TokenizedResult):
            assert validate_issued_tokens(result.tokenized_text, store)
            # The host separately checks evidence and authorizes any restoration.
    finally:
        scope.close()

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
from sandiraksa.sdk.protected_store import (
    DEFAULT_MAX_MAPPINGS,
    ERROR_DECRYPTION_FAILED,
    ERROR_MAPPING_CAPACITY_EXCEEDED,
    ERROR_TOKEN_NOT_FOUND,
    EphemeralMappingStore,
)
from sandiraksa.sdk.restoration import (
    ERROR_SCOPE_CLOSED,
    ERROR_SCOPE_EXPIRED,
    ERROR_SCOPE_INVALID,
    ERROR_SCOPE_REVOKED,
    ERROR_TOKEN_MALFORMED,
    RestorationDenied,
    RestorationEvidence,
    RestorationResult,
    restore,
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
from sandiraksa.sdk.reversible import (
    REVERSIBLE_TOKEN_PATTERN,
    ReversibleTextPrivacyEngine,
    TokenizationBlocked,
    TokenizationEvidence,
    TokenizedResult,
    validate_issued_tokens,
)
from sandiraksa.sdk.scope import (
    InvalidScopeTransitionError,
    PrivacyScope,
    PrivacyScopeState,
)
from sandiraksa.sdk.strict import StrictDetectorValidator

__all__ = [
    "DEFAULT_MAX_MAPPINGS",
    "ERROR_CANCELLED",
    "ERROR_CUSTOM_PATTERN_FAILED",
    "ERROR_DECRYPTION_FAILED",
    "ERROR_DETECTOR_FAILURE",
    # Error codes - Original
    "ERROR_INPUT_OVERSIZED",
    "ERROR_INTERNAL",
    "ERROR_INVALID_SPANS",
    "ERROR_MAPPING_CAPACITY_EXCEEDED",
    "ERROR_NLP_ARTIFACT_MISSING",
    "ERROR_OUTPUT_OVERSIZED",
    "ERROR_RECOGNIZER_FAILED",
    "ERROR_RECOGNIZER_MISSING",
    "ERROR_RESIDUAL_FINDINGS",
    "ERROR_SCOPE_CLOSED",
    "ERROR_SCOPE_EXPIRED",
    # Error codes - Reversible/Restoration
    "ERROR_SCOPE_INVALID",
    "ERROR_SCOPE_REVOKED",
    "ERROR_TIMEOUT_EXCEEDED",
    "ERROR_TOKEN_MALFORMED",
    "ERROR_TOKEN_NOT_FOUND",
    # Token pattern
    "REVERSIBLE_TOKEN_PATTERN",
    "SUPPORTED_LOCALES",
    "BlockedResult",
    # Protected store
    "EphemeralMappingStore",
    "InvalidScopeTransitionError",
    # Validation
    "PolicyValidationError",
    # Scope management
    "PrivacyScope",
    "PrivacyScopeState",
    "ProtectionEvidence",
    "ProtectionResult",
    "ProtectionStatus",
    "RestorationDenied",
    "RestorationEvidence",
    "RestorationResult",
    # Core types - Reversible
    "ReversibleTextPrivacyEngine",
    "StrictDetectorValidator",
    # Core types - Irreversible
    "TextPrivacyEngine",
    "TextPrivacyPolicy",
    "TokenizationBlocked",
    "TokenizationEvidence",
    "TokenizedResult",
    # Helpers
    "recalculate_remaining_time",
    # Restoration
    "restore",
    "validate_issued_tokens",
]
