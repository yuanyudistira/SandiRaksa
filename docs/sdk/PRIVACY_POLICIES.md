# Privacy Policies

The SandiRaksa Privacy SDK provides two execution profiles through policy configuration: **default** (best-effort) and **strict**. This guide explains when to use each.

## Default Policy (Best-Effort)

Use `TextPrivacyPolicy.default()` for general-purpose protection where some detection failures are acceptable.

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)
```

### Characteristics

| Aspect | Behavior |
|--------|----------|
| Recognizer failures | Logged and skipped; other recognizers continue |
| Custom pattern errors | Skipped; detection continues |
| False-positive filtering | Applied (deny-list, person filter) |
| Residual verification | Critical leakages block; warnings logged |
| Required recognizers | None by default |

### Configuration

```python
# Default values
policy = TextPrivacyPolicy(
    policy_id="default",
    policy_version="1.0.0",
    enabled_entity_types=frozenset({...}),  # All supported types
    locale="id_ID",
    min_confidence=0.5,
    max_input_bytes=1_048_576,    # 1 MB
    max_output_bytes=2_097_152,   # 2 MB
    deadline_seconds=30.0,
    required_recognizers=frozenset(),
    strict_mode=False,
    cancellation_token=None,
)
```

### When to Use

- Interactive applications where partial protection is better than no protection
- Development and testing
- Scenarios where availability is more important than completeness

---

## Strict Policy

Use `TextPrivacyPolicy.strict()` for high-assurance scenarios where incomplete protection must be blocked.

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.strict(
    policy_id="production_gateway",
    required_recognizers=frozenset({"nik", "regex"}),
)
engine = TextPrivacyEngine(policy)
```

### Characteristics

| Aspect | Behavior |
|--------|----------|
| Recognizer failures | Returns `BlockedResult` immediately |
| Custom pattern errors | Returns `BlockedResult` immediately |
| False-positive filtering | Disabled (all detections preserved) |
| Residual verification | Enforced; any residual returns `BlockedResult` |
| Required recognizers | Must all complete successfully |

### Configuration

```python
policy = TextPrivacyPolicy.strict(
    policy_id="my_policy",           # Required: unique identifier
    policy_version="1.0.0",          # Optional: version string
    required_recognizers=frozenset({ # Optional: must-complete recognizers
        "nik",
        "npwp",
        "regex",
    }),
    cancellation_token=lambda: False,  # Optional: cancellation check
)
```

### When to Use

- Production AI gateways
- Compliance-sensitive applications
- Scenarios where incomplete protection is unacceptable
- Audit requirements for protection evidence

---

## Available Recognizers

Specify these names in `required_recognizers`:

| Recognizer Name | Detects |
|-----------------|---------|
| `regex` | EMAIL_ADDRESS, PHONE_NUMBER, CREDIT_CARD, IP_ADDRESS, URL, IBAN_CODE |
| `nik` | ID_NIK (Indonesian national ID) |
| `npwp` | ID_NPWP (Indonesian tax ID) |
| `kk` | ID_KK (Indonesian family card) |
| `id_phone` | ID_PHONE (Indonesian phone numbers) |
| `bpjs` | ID_BPJS (Indonesian health insurance) |
| `date_of_birth` | DATE_OF_BIRTH |
| `id_person` | PERSON (names with contextual detection) |

**Example: Requiring Indonesian ID recognizers**

```python
policy = TextPrivacyPolicy.strict(
    policy_id="indonesian_pii",
    required_recognizers=frozenset({
        "nik",
        "npwp",
        "kk",
        "id_phone",
    }),
)
```

---

## Policy Validation

Policies are validated at construction time. Invalid configurations raise `PolicyValidationError`:

```python
from sandiraksa.sdk import TextPrivacyPolicy, PolicyValidationError

try:
    policy = TextPrivacyPolicy(
        policy_id="",  # Empty: invalid!
        # ...
    )
except PolicyValidationError as e:
    print(f"Invalid: {e}")
```

### Validation Rules

| Field | Rule |
|-------|------|
| `policy_id` | Non-empty, alphanumeric with `_` or `-`, max 64 chars, starts with letter |
| `policy_version` | Semver-like format (e.g., `1.0`, `1.0.0`, `1.0.0-alpha`) |
| `locale` | Must be `id_ID` or `en_US` |
| `min_confidence` | Between 0.0 and 1.0 |
| `enabled_entity_types` | Non-empty, all types must be supported |
| `max_input_bytes` | Positive integer |
| `max_output_bytes` | Positive integer |
| `deadline_seconds` | Positive, finite number |

---

## Cancellation Tokens

For long-running operations, provide a cancellation token:

```python
import threading

cancel_event = threading.Event()

policy = TextPrivacyPolicy.strict(
    policy_id="cancellable",
    cancellation_token=cancel_event.is_set,
)
engine = TextPrivacyEngine(policy)

# In another thread:
# cancel_event.set()

result = engine.protect(long_text)
if isinstance(result, BlockedResult) and result.reason_code == "cancelled":
    print("Operation was cancelled")
```

---

## Customizing Entity Types

By default, all supported entity types are enabled. To detect only specific types:

```python
from sandiraksa.sdk import TextPrivacyPolicy

policy = TextPrivacyPolicy(
    policy_id="email_only",
    policy_version="1.0.0",
    enabled_entity_types=frozenset({"EMAIL_ADDRESS", "PHONE_NUMBER"}),
    locale="id_ID",
    min_confidence=0.5,
    max_input_bytes=1_048_576,
    max_output_bytes=2_097_152,
    deadline_seconds=30.0,
    required_recognizers=frozenset(),
    strict_mode=False,
    cancellation_token=None,
)
```

---

## Policy Comparison

| Feature | Default | Strict |
|---------|---------|--------|
| Error tolerance | High | Zero |
| Required recognizers | None | Configurable |
| Residual enforcement | Warnings only | Blocking |
| False-positive filtering | Yes | No |
| Use case | Interactive, dev | Production, compliance |
| Risk on failure | Partial protection | No output |
