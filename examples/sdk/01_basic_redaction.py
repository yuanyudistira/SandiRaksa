#!/usr/bin/env python3
"""
Basic redaction example.

Demonstrates the simplest use of the SandiRaksa Privacy SDK:
create a policy, create an engine, protect text.

Run: python examples/sdk/01_basic_redaction.py
"""

from sandiraksa.sdk import (
    BlockedResult,
    ProtectionResult,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


def main() -> None:
    # 1. Create a default policy (best-effort mode)
    policy = TextPrivacyPolicy.default()
    print(f"Policy ID: {policy.policy_id}")
    print(f"Strict mode: {policy.strict_mode}")
    print()

    # 2. Create the engine
    engine = TextPrivacyEngine(policy)

    # 3. Sample text with synthetic PII
    sample_text = """
    Data Pasien:
    Nama: Budi Santoso
    Email: budi.santoso@example.com
    Telepon: 081234567890
    NIK: 3171234505880001
    
    Catatan: Pasien datang untuk kontrol rutin.
    """

    print("=== Input Text ===")
    print(sample_text)

    # 4. Protect the text
    result = engine.protect(sample_text)

    # 5. Handle the result
    if isinstance(result, ProtectionResult):
        print("=== Protected Text ===")
        print(result.protected_text)
        print()
        print("=== Entity Counts ===")
        for entity_type, count in sorted(result.entity_counts.items()):
            print(f"  {entity_type}: {count}")
        print()
        print("=== Protection Status ===")
        print(f"  Status: {result.status.value}")
        print(f"  Detector completed: {result.detector_completion}")
        print(f"  Residual verified: {result.residual_verified}")

    elif isinstance(result, BlockedResult):
        print("=== Protection Blocked ===")
        print(f"  Reason: {result.reason_code}")
        print(f"  Policy: {result.policy_id}")
        print()
        print("IMPORTANT: Do NOT use the original text when protection is blocked!")


if __name__ == "__main__":
    main()
