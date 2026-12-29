# Quickstart

Get started with the SandiRaksa Privacy SDK in 5 minutes.

## Prerequisites

- Python 3.11 or higher
- pip or uv package manager

## Installation

```bash
# Clone the repository
git clone https://github.com/yuanyudistira/SandiRaksa.git
cd SandiRaksa

# Install with headless SDK profile (minimal dependencies)
pip install -e ".[sdk-headless]"

# Download the required spaCy model
python -m spacy download en_core_web_sm
```

## Basic Usage

### 1. Create a Policy and Engine

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

# Use default policy (best-effort mode)
policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)
```

### 2. Protect Text

```python
from sandiraksa.sdk import ProtectionResult, BlockedResult

text = "Nama: Budi Santoso, NIK: 3171234505880001, Email: budi@example.com"
result = engine.protect(text)

if isinstance(result, ProtectionResult):
    print("Protected text:", result.protected_text)
    print("Entities found:", result.entity_counts)
else:
    # BlockedResult - protection failed safely
    print("Protection blocked:", result.reason_code)
```

**Output:**

```
Protected text: Nama: Budi Santoso, NIK: [ID_NIK_REDACTED], Email: [EMAIL_ADDRESS_REDACTED]
Entities found: {'ID_NIK': 1, 'EMAIL_ADDRESS': 1}
```

### 3. Handle Results

Always check whether you received a `ProtectionResult` or `BlockedResult`:

```python
from sandiraksa.sdk import ProtectionResult, BlockedResult

result = engine.protect(user_input)

if isinstance(result, ProtectionResult):
    # Safe to use the protected text
    send_to_ai_service(result.protected_text)
elif isinstance(result, BlockedResult):
    # Protection failed - do NOT use original text
    log_error(f"Protection blocked: {result.reason_code}")
    return error_response("Unable to process request")
```

## Strict Mode

For high-assurance scenarios, use strict mode to guarantee all required recognizers complete:

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.strict(
    policy_id="my_gateway",
    required_recognizers=frozenset({"nik", "regex"}),
)
engine = TextPrivacyEngine(policy)

result = engine.protect("NIK: 3171234505880001")
```

In strict mode:
- All required recognizers must complete successfully
- Any recognizer failure returns `BlockedResult`
- Residual verification is enforced

## Next Steps

- [Full Installation Guide](INSTALLATION.md) — Dependencies, NLP models, and optional extras
- [API Reference](API_REFERENCE.md) — Complete public API documentation
- [Privacy Policies](PRIVACY_POLICIES.md) — Understand default vs strict profiles
- [Integration Guide](INTEGRATION_GUIDE.md) — AI gateway and other integration patterns
