#!/usr/bin/env python3
"""
Strict protection example.

Demonstrates strict mode where all required recognizers must complete
successfully, or the protection is blocked.

Run: python examples/sdk/02_strict_protection.py
"""

from sandiraksa.sdk import (
    BlockedResult,
    ProtectionResult,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


def main() -> None:
    # 1. Create a strict policy with required recognizers
    # Note: Recognizer names are lowercase as registered in the engine
    policy = TextPrivacyPolicy.strict(
        policy_id="indonesian_pii_gateway",
        policy_version="1.0.0",
        required_recognizers=frozenset({
            "nik",
            "regex",
            "id_phone",
        }),
    )

    print("=== Strict Mode Policy ===")
    print(f"Policy ID: {policy.policy_id}")
    print(f"Strict mode: {policy.strict_mode}")
    print(f"Required recognizers: {sorted(policy.required_recognizers)}")
    print()

    # 2. Create the engine (validates required recognizers at construction)
    try:
        engine = TextPrivacyEngine(policy)
        print("Engine created successfully - all required recognizers available")
    except ValueError as e:
        print(f"Engine creation failed: {e}")
        return

    print()

    # 3. Sample text with Indonesian PII
    sample_text = """
    Pendaftaran Pasien Baru
    
    NIK: 3171234505880001
    Nama: Siti Rahayu
    Telepon: +62 812-3456-7890
    Email: siti.rahayu@example.com
    NPWP: 01.234.567.8-901.000
    """

    print("=== Input Text ===")
    print(sample_text)

    # 4. Protect with strict guarantees
    result = engine.protect(sample_text)

    # 5. Handle result
    if isinstance(result, ProtectionResult):
        print("=== Protected Text ===")
        print(result.protected_text)
        print()
        print("=== Entity Counts ===")
        for entity_type, count in sorted(result.entity_counts.items()):
            print(f"  {entity_type}: {count}")
        print()
        print("=== Strict Mode Verification ===")
        print(f"  All detectors completed: {result.detector_completion}")
        print(f"  Residual verified: {result.residual_verified}")
        print(f"  Recognizers that ran: {sorted(result.evidence.recognizers_completed)}")

    elif isinstance(result, BlockedResult):
        print("=== Protection Blocked (Strict Mode) ===")
        print(f"  Reason: {result.reason_code}")
        print()

        # In strict mode, common block reasons:
        if result.reason_code == "recognizer_missing":
            print("  A required recognizer was not available.")
        elif result.reason_code == "recognizer_failed":
            print("  A required recognizer failed during detection.")
        elif result.reason_code == "residual_findings":
            print("  PII was found in the output after redaction.")
        else:
            print(f"  See documentation for error code: {result.reason_code}")


if __name__ == "__main__":
    main()
