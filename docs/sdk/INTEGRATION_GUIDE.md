# Integration Guide

Patterns and examples for integrating the SandiRaksa Privacy SDK into your applications.

## Common Integration Patterns

### 1. AI Gateway / Proxy

Protect user messages before forwarding to external AI services.

```python
"""
AI Gateway integration pattern.

Intercepts user messages, protects PII, forwards to AI service,
returns response. This example uses a mock AI service.
"""

from sandiraksa.sdk import (
    TextPrivacyEngine,
    TextPrivacyPolicy,
    ProtectionResult,
    BlockedResult,
)


class AIGateway:
    """Proxy that protects PII before forwarding to AI."""

    def __init__(self):
        # Use strict mode for production
        policy = TextPrivacyPolicy.strict(
            policy_id="ai_gateway_v1",
            required_recognizers=frozenset({
                "regex",
                "nik",
                "id_phone",
            }),
        )
        self.engine = TextPrivacyEngine(policy)

    def process_message(self, user_message: str) -> dict:
        """Process a user message through the gateway."""
        # 1. Protect the message
        result = self.engine.protect(user_message)

        if isinstance(result, BlockedResult):
            return {
                "success": False,
                "error": "Unable to process message safely",
                "code": result.reason_code,
            }

        # 2. Forward protected message to AI (mock)
        ai_response = self._call_ai_service(result.protected_text)

        # 3. Return response with metadata
        return {
            "success": True,
            "response": ai_response,
            "entities_protected": result.entity_counts,
            "evidence_hash": result.evidence.payload_sha256[:16],
        }

    def _call_ai_service(self, protected_text: str) -> str:
        """Mock AI service call."""
        # In production, call your actual AI service here
        return f"AI received: {protected_text[:50]}..."


# Usage
gateway = AIGateway()
response = gateway.process_message(
    "My NIK is 3171234505880001 and email is budi@example.com"
)
print(response)
```

### 2. Batch Processing

Process multiple texts efficiently by reusing the engine instance.

```python
"""Batch processing pattern."""

from sandiraksa.sdk import (
    TextPrivacyEngine,
    TextPrivacyPolicy,
    ProtectionResult,
    BlockedResult,
)


def process_batch(texts: list[str]) -> list[dict]:
    """Process a batch of texts."""
    policy = TextPrivacyPolicy.default()
    engine = TextPrivacyEngine(policy)  # Reuse for all texts

    results = []
    for i, text in enumerate(texts):
        result = engine.protect(text)
        
        if isinstance(result, ProtectionResult):
            results.append({
                "index": i,
                "success": True,
                "protected_text": result.protected_text,
                "entity_counts": result.entity_counts,
            })
        else:
            results.append({
                "index": i,
                "success": False,
                "reason": result.reason_code,
            })
    
    return results


# Usage
texts = [
    "Contact: budi@example.com",
    "NIK: 3171234505880001",
    "Phone: 081234567890",
]
results = process_batch(texts)
for r in results:
    print(r)
```

### 3. Chat Application

Protect messages in a multi-role conversation format.

```python
"""Chat application pattern."""

from sandiraksa.sdk import (
    TextPrivacyEngine,
    TextPrivacyPolicy,
    ProtectionResult,
    BlockedResult,
)


class ChatProtector:
    """Protect PII in chat messages."""

    def __init__(self):
        self.policy = TextPrivacyPolicy.default()
        self.engine = TextPrivacyEngine(self.policy)

    def protect_conversation(
        self, messages: list[dict[str, str]]
    ) -> tuple[list[dict[str, str]], dict]:
        """
        Protect a conversation.
        
        Args:
            messages: List of {"role": "user"|"assistant", "content": "..."}
        
        Returns:
            (protected_messages, stats)
        """
        protected = []
        total_entities = {}
        blocked_count = 0

        for msg in messages:
            # Only protect user messages (assistant messages are already safe)
            if msg["role"] == "user":
                result = self.engine.protect(msg["content"])
                
                if isinstance(result, ProtectionResult):
                    protected.append({
                        "role": msg["role"],
                        "content": result.protected_text,
                    })
                    # Aggregate entity counts
                    for entity, count in result.entity_counts.items():
                        total_entities[entity] = total_entities.get(entity, 0) + count
                else:
                    blocked_count += 1
                    protected.append({
                        "role": msg["role"],
                        "content": "[MESSAGE BLOCKED]",
                    })
            else:
                protected.append(msg)

        stats = {
            "total_messages": len(messages),
            "user_messages": sum(1 for m in messages if m["role"] == "user"),
            "blocked_messages": blocked_count,
            "total_entities": total_entities,
        }

        return protected, stats


# Usage
protector = ChatProtector()
conversation = [
    {"role": "user", "content": "Hi, my name is Budi and my email is budi@example.com"},
    {"role": "assistant", "content": "Hello! How can I help you today?"},
    {"role": "user", "content": "My NIK is 3171234505880001"},
]

protected_conversation, stats = protector.protect_conversation(conversation)
print("Stats:", stats)
for msg in protected_conversation:
    print(f"{msg['role']}: {msg['content']}")
```

### 4. Web API Endpoint

FastAPI example for a protection service endpoint.

```python
"""FastAPI endpoint example."""

# Note: Requires FastAPI (pip install fastapi uvicorn)
# This is a code example - do not run without FastAPI installed

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from sandiraksa.sdk import (
    TextPrivacyEngine,
    TextPrivacyPolicy,
    ProtectionResult,
    BlockedResult,
)

app = FastAPI(title="Privacy Protection API")

# Initialize engine once at startup
policy = TextPrivacyPolicy.strict(
    policy_id="api_v1",
    required_recognizers=frozenset({"regex", "nik"}),
)
engine = TextPrivacyEngine(policy)


class ProtectRequest(BaseModel):
    text: str


class ProtectResponse(BaseModel):
    protected_text: str
    entity_counts: dict[str, int]
    evidence_hash: str


@app.post("/protect", response_model=ProtectResponse)
async def protect_text(request: ProtectRequest):
    """Protect PII in the provided text."""
    result = engine.protect(request.text)

    if isinstance(result, BlockedResult):
        raise HTTPException(
            status_code=422,
            detail=f"Protection blocked: {result.reason_code}",
        )

    return ProtectResponse(
        protected_text=result.protected_text,
        entity_counts=result.entity_counts,
        evidence_hash=result.evidence.payload_sha256,
    )
```

### 5. Logging and Audit

Capture protection evidence for compliance.

```python
"""Audit logging pattern."""

import json
from datetime import datetime

from sandiraksa.sdk import (
    TextPrivacyEngine,
    TextPrivacyPolicy,
    ProtectionResult,
    BlockedResult,
)


class AuditedProtector:
    """Protector with audit logging."""

    def __init__(self, audit_file: str = "audit.jsonl"):
        self.policy = TextPrivacyPolicy.strict(
            policy_id="audited_v1",
            required_recognizers=frozenset({"regex"}),
        )
        self.engine = TextPrivacyEngine(self.policy)
        self.audit_file = audit_file

    def protect(self, text: str, request_id: str) -> ProtectionResult | BlockedResult:
        """Protect text and log the operation."""
        result = self.engine.protect(text)

        # Build audit record (never log original text!)
        audit_record = {
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "policy_id": self.policy.policy_id,
            "input_length": len(text),
        }

        if isinstance(result, ProtectionResult):
            audit_record.update({
                "status": "protected",
                "output_length": len(result.protected_text),
                "entity_counts": result.entity_counts,
                "evidence": {
                    "protected_at": result.evidence.protected_at,
                    "payload_sha256": result.evidence.payload_sha256,
                    "recognizers_completed": list(result.evidence.recognizers_completed),
                },
            })
        else:
            audit_record.update({
                "status": "blocked",
                "reason_code": result.reason_code,
            })

        # Append to audit log
        with open(self.audit_file, "a") as f:
            f.write(json.dumps(audit_record) + "\n")

        return result


# Usage
protector = AuditedProtector()
result = protector.protect(
    "Email: test@example.com",
    request_id="req-12345",
)
```

## Error Handling Best Practices

### Always Check Result Type

```python
result = engine.protect(text)

# Never assume success
if isinstance(result, ProtectionResult):
    # Safe to use protected text
    use_protected_text(result.protected_text)
elif isinstance(result, BlockedResult):
    # Handle failure appropriately
    handle_protection_failure(result.reason_code)
```

### Error Code Handling

```python
from sandiraksa.sdk import (
    ERROR_INPUT_OVERSIZED,
    ERROR_TIMEOUT_EXCEEDED,
    ERROR_DETECTOR_FAILURE,
    ERROR_RESIDUAL_FINDINGS,
    BlockedResult,
)

def handle_blocked(result: BlockedResult) -> str:
    """Return user-friendly error message."""
    messages = {
        ERROR_INPUT_OVERSIZED: "Input too large. Maximum 1 MB.",
        ERROR_TIMEOUT_EXCEEDED: "Processing timed out. Try shorter text.",
        ERROR_DETECTOR_FAILURE: "Detection system error. Please retry.",
        ERROR_RESIDUAL_FINDINGS: "Could not fully protect the text.",
    }
    return messages.get(result.reason_code, "Protection failed.")
```

## Performance Tips

1. **Reuse Engine Instances**: Create one `TextPrivacyEngine` and reuse it for multiple `protect()` calls.

2. **Respect Size Limits**: The default 1 MB input limit exists for performance. Chunk larger texts if needed.

3. **Use Appropriate Policy**: Default policy is faster than strict mode due to less verification overhead.

4. **Warm Up on Startup**: The first `protect()` call loads NLP models. Call it once during application startup:
   ```python
   # Warm up during startup
   engine.protect("warmup")
   ```

## Thread Safety

- `TextPrivacyPolicy` is immutable and thread-safe.
- `TextPrivacyEngine` creates its own detection engine and can be shared across threads.
- For high-concurrency applications, consider one engine per thread or use a thread pool.

## Next Steps

- [Security Model](SECURITY_MODEL.md) — Understand the fail-closed design and limitations
- [API Reference](API_REFERENCE.md) — Complete API documentation
- [Troubleshooting](TROUBLESHOOTING.md) — Common issues and solutions
