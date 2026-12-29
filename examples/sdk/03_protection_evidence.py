#!/usr/bin/env python3
"""
Protection evidence example.

Demonstrates how to use ProtectionEvidence for audit trails
and verification of protection completion.

Run: python examples/sdk/03_protection_evidence.py
"""

import hashlib
import json

from sandiraksa.sdk import (
    BlockedResult,
    ProtectionResult,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


def main() -> None:
    # 1. Create engine with strict policy for evidence integrity
    # Note: Recognizer names are lowercase as registered in the engine
    policy = TextPrivacyPolicy.strict(
        policy_id="audit_example",
        required_recognizers=frozenset({"regex"}),
    )
    engine = TextPrivacyEngine(policy)

    # 2. Sample text
    sample_text = "Contact: audit.test@example.com, Phone: 081234567890"

    print("=== Input ===")
    print(f"Text: {sample_text}")
    print()

    # 3. Protect
    result = engine.protect(sample_text)

    if isinstance(result, BlockedResult):
        print(f"Protection blocked: {result.reason_code}")
        return

    # 4. Examine the evidence
    evidence = result.evidence

    print("=== Protection Evidence ===")
    print(f"Policy ID: {evidence.policy_id}")
    print(f"Policy Version: {evidence.policy_version}")
    print(f"Protected At: {evidence.protected_at}")
    print(f"Payload Format: {evidence.payload_format}")
    print()

    print("=== Detector Information ===")
    print(f"Detector Completed: {evidence.detector_completion}")
    print(f"Recognizers Completed: {sorted(evidence.recognizers_completed)}")
    print(f"Required Recognizers: {sorted(evidence.required_recognizers)}")
    print(f"Residual Verified: {evidence.residual_verified}")
    print(f"Residual Recognizers: {sorted(evidence.residual_recognizers_completed)}")
    print()

    print("=== Payload Verification ===")
    print(f"Evidence Hash: {evidence.payload_sha256}")

    # Verify the hash matches the protected text
    computed_hash = hashlib.sha256(result.protected_text.encode("utf-8")).hexdigest()
    print(f"Computed Hash: {computed_hash}")
    print(f"Hash Match: {evidence.payload_sha256 == computed_hash}")
    print()

    # 5. Build an audit record (safe to log - no PII)
    audit_record = {
        "timestamp": evidence.protected_at,
        "policy": {
            "id": evidence.policy_id,
            "version": evidence.policy_version,
        },
        "protection": {
            "input_length": len(sample_text),
            "output_length": len(result.protected_text),
            "entity_counts": result.entity_counts,
            "payload_hash": evidence.payload_sha256,
        },
        "verification": {
            "detector_completed": evidence.detector_completion,
            "residual_verified": evidence.residual_verified,
            "recognizers_completed": list(evidence.recognizers_completed),
        },
    }

    print("=== Audit Record (Safe to Log) ===")
    print(json.dumps(audit_record, indent=2))


if __name__ == "__main__":
    main()
