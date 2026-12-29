# API Reference

Complete public API documentation for the SandiRaksa Privacy SDK.

## Module: `sandiraksa.sdk`

The public SDK interface. Import all types from this module.

```python
from sandiraksa.sdk import (
    # Core types
    TextPrivacyEngine,
    TextPrivacyPolicy,
    ProtectionResult,
    BlockedResult,
    ProtectionEvidence,
    ProtectionStatus,
    
    # Validation
    PolicyValidationError,
    StrictDetectorValidator,
    
    # Constants
    SUPPORTED_LOCALES,
    
    # Error codes
    ERROR_INPUT_OVERSIZED,
    ERROR_OUTPUT_OVERSIZED,
    ERROR_TIMEOUT_EXCEEDED,
    ERROR_DETECTOR_FAILURE,
    ERROR_RECOGNIZER_MISSING,
    ERROR_RECOGNIZER_FAILED,
    ERROR_CUSTOM_PATTERN_FAILED,
    ERROR_NLP_ARTIFACT_MISSING,
    ERROR_INVALID_SPANS,
    ERROR_RESIDUAL_FINDINGS,
    ERROR_CANCELLED,
    ERROR_INTERNAL,
    
    # Helpers
    recalculate_remaining_time,
)
```

---

## TextPrivacyEngine

The main engine class for text privacy protection.

### Constructor

```python
TextPrivacyEngine(policy: TextPrivacyPolicy) -> None
```

**Parameters:**
- `policy`: Immutable policy configuration.

**Raises:**
- `PolicyValidationError`: If policy configuration is invalid.
- `ValueError`: In strict mode, if required recognizers are not available.

**Example:**

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)
```

### Methods

#### `protect(text: str) -> ProtectionResult | BlockedResult`

Protect text by detecting and redacting PII.

**Parameters:**
- `text`: Input text to protect.

**Returns:**
- `ProtectionResult` on success with protected text, entity counts, and evidence.
- `BlockedResult` on failure with reason code.

**Fail-closed conditions:**
- Oversized input (`> max_input_bytes`)
- Oversized output (`> max_output_bytes`)
- Detector failure
- Required recognizer failure (strict mode)
- Custom pattern failure (strict mode)
- Invalid spans from detection
- Residual findings after redaction
- Timeout exceeded
- Cancellation requested

**Example:**

```python
result = engine.protect("Email: test@example.com, NIK: 3171234505880001")

if isinstance(result, ProtectionResult):
    print(result.protected_text)
    # "Email: [EMAIL_ADDRESS_REDACTED], NIK: [ID_NIK_REDACTED]"
```

---

## TextPrivacyPolicy

Immutable policy configuration for text privacy protection.

### Factory Methods

#### `TextPrivacyPolicy.default() -> TextPrivacyPolicy`

Returns a sensible default policy for general use.

**Default configuration:**
- `policy_id`: `"default"`
- `policy_version`: `"1.0.0"`
- `locale`: `"id_ID"`
- `min_confidence`: `0.5`
- `max_input_bytes`: `1,048,576` (1 MB)
- `max_output_bytes`: `2,097,152` (2 MB)
- `deadline_seconds`: `30.0`
- `strict_mode`: `False`
- `enabled_entity_types`: All supported entities

**Example:**

```python
policy = TextPrivacyPolicy.default()
```

#### `TextPrivacyPolicy.strict(...) -> TextPrivacyPolicy`

Returns a strict mode policy for high-assurance scenarios.

**Parameters:**
- `policy_id` (str): Policy identifier. Default: `"strict"`
- `policy_version` (str): Policy version. Default: `"1.0.0"`
- `required_recognizers` (frozenset[str] | None): Recognizers that must complete.
- `cancellation_token` (Callable[[], bool] | None): Function to check for cancellation.

**Example:**

```python
policy = TextPrivacyPolicy.strict(
    policy_id="my_gateway",
    required_recognizers=frozenset({"nik", "regex"}),
)
```

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `policy_id` | `str` | Unique policy identifier |
| `policy_version` | `str` | Semver-like version string |
| `enabled_entity_types` | `frozenset[str]` | Entity types to detect |
| `locale` | `str` | Locale for detection (`id_ID` or `en_US`) |
| `min_confidence` | `float` | Minimum confidence threshold (0.0-1.0) |
| `max_input_bytes` | `int` | Maximum input size in bytes |
| `max_output_bytes` | `int` | Maximum output size in bytes |
| `deadline_seconds` | `float` | Timeout in seconds |
| `required_recognizers` | `frozenset[str]` | Recognizers required in strict mode |
| `strict_mode` | `bool` | Whether strict mode is enabled |
| `cancellation_token` | `Callable[[], bool] | None` | Cancellation check function |

### Methods

#### `is_cancelled() -> bool`

Check if cancellation has been requested via the cancellation token.

---

## ProtectionResult

Successful protection result. Frozen dataclass.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `protected_text` | `str` | Text with PII replaced by `[TYPE_REDACTED]` markers |
| `status` | `ProtectionStatus` | Always `PROTECTED` |
| `policy_id` | `str` | Policy that was applied |
| `detector_completion` | `bool` | Whether all detectors completed |
| `entity_counts` | `dict[str, int]` | Count of each entity type found |
| `residual_verified` | `bool` | Whether residual check passed |
| `evidence` | `ProtectionEvidence` | Cryptographic proof of protection |

**Example:**

```python
if isinstance(result, ProtectionResult):
    print(f"Protected: {result.protected_text}")
    print(f"Found: {result.entity_counts}")
    print(f"Evidence hash: {result.evidence.payload_sha256[:16]}...")
```

---

## BlockedResult

Blocked request result. Frozen dataclass.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `reason_code` | `str` | Error code (never raw exception strings) |
| `policy_id` | `str` | Policy that was applied |

**Example:**

```python
if isinstance(result, BlockedResult):
    print(f"Blocked: {result.reason_code}")
    # Handle based on error code
```

---

## ProtectionEvidence

Verifiable proof of successful protection. Frozen dataclass.

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `policy_id` | `str` | Policy that was applied |
| `policy_version` | `str` | Policy version |
| `detector_completion` | `bool` | Whether detectors completed |
| `recognizers_completed` | `frozenset[str]` | Names of recognizers that ran |
| `residual_verified` | `bool` | Whether residual check passed |
| `payload_format` | `str` | Always `"text"` |
| `protected_at` | `str` | ISO 8601 timestamp |
| `required_recognizers` | `frozenset[str]` | Required recognizers |
| `residual_recognizers_completed` | `frozenset[str]` | Recognizers that ran during residual scan |
| `payload_sha256` | `str` | SHA-256 hash of protected text |

**Example:**

```python
evidence = result.evidence
print(f"Protected at: {evidence.protected_at}")
print(f"Payload hash: {evidence.payload_sha256}")
print(f"Recognizers: {evidence.recognizers_completed}")
```

---

## ProtectionStatus

Enum indicating protection outcome.

| Value | Description |
|-------|-------------|
| `PROTECTED` | Protection succeeded |
| `BLOCKED` | Protection blocked (use `BlockedResult.reason_code` for details) |

---

## PolicyValidationError

Exception raised when policy configuration is invalid.

**Inherits from:** `ValueError`

**Example:**

```python
from sandiraksa.sdk import TextPrivacyPolicy, PolicyValidationError

try:
    # Invalid: empty entity types
    policy = TextPrivacyPolicy(
        policy_id="test",
        policy_version="1.0.0",
        enabled_entity_types=frozenset(),  # Error!
        locale="id_ID",
        min_confidence=0.5,
        max_input_bytes=1_048_576,
        max_output_bytes=2_097_152,
        deadline_seconds=30.0,
        required_recognizers=frozenset(),
        strict_mode=False,
        cancellation_token=None,
    )
except PolicyValidationError as e:
    print(f"Invalid policy: {e}")
```

---

## StrictDetectorValidator

Validates required recognizers in strict mode.

### Methods

#### `validate_required_recognizers(engine, required_recognizers) -> BlockedResult | None`

Check that all required recognizers exist in the engine registry.

#### `validate_nlp_artifacts(engine, required_recognizers) -> BlockedResult | None`

Check that required NLP artifacts are loaded.

---

## Error Codes

Safe error codes that never expose internal details.

| Code | Description |
|------|-------------|
| `ERROR_INPUT_OVERSIZED` | Input exceeds `max_input_bytes` |
| `ERROR_OUTPUT_OVERSIZED` | Output exceeds `max_output_bytes` |
| `ERROR_TIMEOUT_EXCEEDED` | Operation exceeded `deadline_seconds` |
| `ERROR_DETECTOR_FAILURE` | Detection engine failed |
| `ERROR_RECOGNIZER_MISSING` | Required recognizer not available |
| `ERROR_RECOGNIZER_FAILED` | Recognizer raised an exception |
| `ERROR_CUSTOM_PATTERN_FAILED` | Custom pattern processing failed |
| `ERROR_NLP_ARTIFACT_MISSING` | Required NLP model not loaded |
| `ERROR_INVALID_SPANS` | Detection returned invalid character spans |
| `ERROR_RESIDUAL_FINDINGS` | PII detected in output after redaction |
| `ERROR_CANCELLED` | Cancellation token returned True |
| `ERROR_INTERNAL` | Unexpected internal error |

---

## Constants

### SUPPORTED_LOCALES

```python
SUPPORTED_LOCALES = frozenset({"id_ID", "en_US"})
```

Locales supported by the SDK.

---

## Helper Functions

### `recalculate_remaining_time(started_at: float, deadline_seconds: float) -> float`

Calculate remaining time from a deadline.

**Parameters:**
- `started_at`: Unix timestamp when operation started (from `time.monotonic()`).
- `deadline_seconds`: Original deadline in seconds.

**Returns:**
- Remaining seconds, or 0 if deadline passed.

## Reversible text preview in 1.1.0.dev6

For synthetic local tests only. Import these names from sandiraksa.sdk.
Create PrivacyScope.create(principal_id=..., mission_id=..., run_id=..., policy_id=..., policy_version=..., ttl_seconds=60)
and EphemeralMappingStore.create(scope.scope_id). Construct ReversibleTextPrivacyEngine(policy, scope, store)
with a matching TextPrivacyPolicy.strict and explicit required_recognizers.
Store creation binds to the live scope. tokenize(text) returns TokenizedResult or TokenizationBlocked.
Check evidence against host policy, both recognizer sets, scope and exact UTF-8 digest.
Only an authorized host may call restore(tokenized_text, scope, store). Handle RestorationDenied
without returning any text. RestorationResult.diagnostics() exposes only a count.
Never serialize results, keys or records. Python code in the same process can read sensitive fields.

Close the scope in finally. Expiry is checked on access. Closing, expiry and revocation invalidate the
bound store and release key references without guaranteed memory erasure. TTL is at most 86400 seconds.
The store allows 10000 records, 64 KiB per value and 4 MiB aggregate authenticated data and ciphertext.
Tokenization caps input at 1 MiB and output at 2 MiB. Restoration caps both at 2 MiB.

PrivacyScope.create registers a process-local authority. EphemeralMappingStore.create
binds immediately to that live scope ID, including before engine initialization.
validate_issued_tokens(text, store) checks reserved syntax and issued token types.
A clean string can pass this check with no markers. Hosts requiring a specific
token must also check REVERSIBLE_TOKEN_PATTERN and the approved output contract.
