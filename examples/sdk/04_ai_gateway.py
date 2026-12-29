#!/usr/bin/env python3
"""
AI Gateway integration example.

Demonstrates a pattern for protecting user messages before sending
to an external AI service. Uses a mock AI service (no real external calls).

Run: python examples/sdk/04_ai_gateway.py
"""

from dataclasses import dataclass

from sandiraksa.sdk import (
    BlockedResult,
    ProtectionResult,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


@dataclass
class GatewayResponse:
    """Response from the AI gateway."""

    success: bool
    message: str
    entities_protected: dict[str, int] | None = None
    evidence_hash: str | None = None
    error_code: str | None = None


class MockAIService:
    """
    Mock AI service for demonstration.

    In production, replace this with calls to your actual AI provider.
    """

    def complete(self, prompt: str) -> str:
        """Return a mock AI response."""
        # This is a mock - no real AI call
        return f"[Mock AI Response] I received your message ({len(prompt)} chars). How can I help?"


class PrivacyAIGateway:
    """
    AI Gateway that protects PII before forwarding to AI services.

    This pattern intercepts user messages, redacts PII, forwards the
    protected message to an AI service, and returns the response.
    """

    def __init__(self) -> None:
        # Use strict mode for production gateways
        # Note: Recognizer names are lowercase as registered in the engine
        policy = TextPrivacyPolicy.strict(
            policy_id="ai_gateway_v1",
            policy_version="1.0.0",
            required_recognizers=frozenset({
                "regex",
                "nik",
                "id_phone",
            }),
        )
        self.engine = TextPrivacyEngine(policy)
        self.ai_service = MockAIService()

    def process(self, user_message: str) -> GatewayResponse:
        """
        Process a user message through the privacy gateway.

        1. Protect the message (detect and redact PII)
        2. If protected successfully, forward to AI service
        3. Return the AI response with protection metadata
        """
        # Step 1: Protect the message
        result = self.engine.protect(user_message)

        if isinstance(result, BlockedResult):
            # Protection failed - do NOT forward original message
            return GatewayResponse(
                success=False,
                message="Unable to process your message safely. Please try rephrasing.",
                error_code=result.reason_code,
            )

        # Step 2: Forward protected message to AI
        # The AI only sees redacted content like "[EMAIL_ADDRESS_REDACTED]"
        ai_response = self.ai_service.complete(result.protected_text)

        # Step 3: Return response with metadata
        return GatewayResponse(
            success=True,
            message=ai_response,
            entities_protected=result.entity_counts,
            evidence_hash=result.evidence.payload_sha256[:16] + "...",
        )


def main() -> None:
    gateway = PrivacyAIGateway()

    # Simulate user messages
    messages = [
        "Hello, my name is Budi and my email is budi@example.com",
        "My NIK is 3171234505880001 and phone is 081234567890",
        "What's the weather like today?",  # No PII
    ]

    print("=== AI Gateway Demo ===")
    print("(Using mock AI service - no real external calls)")
    print()

    for i, message in enumerate(messages, 1):
        print(f"--- Message {i} ---")
        print(f"User: {message}")

        response = gateway.process(message)

        if response.success:
            print(f"AI: {response.message}")
            if response.entities_protected:
                print(f"[Gateway] Entities protected: {response.entities_protected}")
                print(f"[Gateway] Evidence: {response.evidence_hash}")
            else:
                print("[Gateway] No PII detected")
        else:
            print(f"[Gateway Error] {response.message}")
            print(f"[Gateway] Error code: {response.error_code}")

        print()


if __name__ == "__main__":
    main()
