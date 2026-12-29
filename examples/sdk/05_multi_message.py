#!/usr/bin/env python3
"""
Multi-message conversation example.

Demonstrates protecting a chat conversation with multiple message roles,
only protecting user messages (assistant messages are assumed safe).

Run: python examples/sdk/05_multi_message.py
"""

from sandiraksa.sdk import (
    BlockedResult,
    ProtectionResult,
    TextPrivacyEngine,
    TextPrivacyPolicy,
)


def protect_conversation(
    messages: list[dict[str, str]],
) -> tuple[list[dict[str, str]], dict]:
    """
    Protect PII in a conversation.

    Only user messages are protected. Assistant messages pass through unchanged.

    Args:
        messages: List of {"role": "user"|"assistant"|"system", "content": "..."}

    Returns:
        (protected_messages, stats)
    """
    policy = TextPrivacyPolicy.default()
    engine = TextPrivacyEngine(policy)

    protected_messages: list[dict[str, str]] = []
    total_entities: dict[str, int] = {}
    protected_count = 0
    blocked_count = 0

    for msg in messages:
        role = msg["role"]
        content = msg["content"]

        # Only protect user messages
        if role == "user":
            result = engine.protect(content)

            if isinstance(result, ProtectionResult):
                protected_messages.append({
                    "role": role,
                    "content": result.protected_text,
                })
                protected_count += 1

                # Aggregate entity counts
                for entity_type, count in result.entity_counts.items():
                    total_entities[entity_type] = total_entities.get(entity_type, 0) + count

            elif isinstance(result, BlockedResult):
                # Replace blocked messages with placeholder
                protected_messages.append({
                    "role": role,
                    "content": "[MESSAGE BLOCKED FOR SAFETY]",
                })
                blocked_count += 1
        else:
            # System and assistant messages pass through unchanged
            protected_messages.append(msg)

    stats = {
        "total_messages": len(messages),
        "user_messages": sum(1 for m in messages if m["role"] == "user"),
        "protected_successfully": protected_count,
        "blocked": blocked_count,
        "total_entities": total_entities,
    }

    return protected_messages, stats


def main() -> None:
    # Sample conversation with PII in user messages
    conversation = [
        {
            "role": "system",
            "content": "You are a helpful assistant.",
        },
        {
            "role": "user",
            "content": "Hi! My name is Budi Santoso and my email is budi@example.com",
        },
        {
            "role": "assistant",
            "content": "Hello! I'm happy to help. What can I do for you today?",
        },
        {
            "role": "user",
            "content": "I need help with my account. My NIK is 3171234505880001",
        },
        {
            "role": "assistant",
            "content": "I understand you need account help. Let me look into that.",
        },
        {
            "role": "user",
            "content": "You can reach me at 081234567890 or budi.santoso@example.org",
        },
    ]

    print("=== Original Conversation ===")
    for msg in conversation:
        prefix = "🔵" if msg["role"] == "user" else "🟢" if msg["role"] == "assistant" else "⚙️"
        print(f"{prefix} [{msg['role']}]: {msg['content']}")
    print()

    # Protect the conversation
    protected, stats = protect_conversation(conversation)

    print("=== Protected Conversation ===")
    for msg in protected:
        prefix = "🔵" if msg["role"] == "user" else "🟢" if msg["role"] == "assistant" else "⚙️"
        print(f"{prefix} [{msg['role']}]: {msg['content']}")
    print()

    print("=== Protection Statistics ===")
    print(f"Total messages: {stats['total_messages']}")
    print(f"User messages: {stats['user_messages']}")
    print(f"Protected successfully: {stats['protected_successfully']}")
    print(f"Blocked: {stats['blocked']}")
    print()

    if stats["total_entities"]:
        print("=== Entities Protected ===")
        for entity_type, count in sorted(stats["total_entities"].items()):
            print(f"  {entity_type}: {count}")


if __name__ == "__main__":
    main()
