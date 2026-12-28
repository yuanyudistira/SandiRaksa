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
"""

from sandiraksa.sdk.engine import TextPrivacyEngine
from sandiraksa.sdk.policy import TextPrivacyPolicy
from sandiraksa.sdk.result import BlockedResult, ProtectionResult, ProtectionStatus

__all__ = [
    "TextPrivacyEngine",
    "TextPrivacyPolicy",
    "ProtectionResult",
    "ProtectionStatus",
    "BlockedResult",
]
