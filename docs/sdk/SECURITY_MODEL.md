# Security Model

The SandiRaksa Privacy SDK implements a **fail-closed** design: when in doubt, block rather than leak.

## Core Principles

### 1. Local Processing Only

All PII detection and redaction happens locally. The SDK:

- **Never** transmits text to external servers
- **Never** sends telemetry containing document content
- **Never** requires network connectivity

Your data stays on your machine or server.

### 2. Fail-Closed Design

If anything goes wrong during protection, the SDK returns a `BlockedResult` instead of potentially leaking PII:

| Condition | Behavior |
|-----------|----------|
| Detector crashes | `BlockedResult(ERROR_DETECTOR_FAILURE)` |
| Recognizer throws exception | `BlockedResult(ERROR_RECOGNIZER_FAILED)` |
| Output still contains PII | `BlockedResult(ERROR_RESIDUAL_FINDINGS)` |
| Input too large | `BlockedResult(ERROR_INPUT_OVERSIZED)` |
| Timeout exceeded | `BlockedResult(ERROR_TIMEOUT_EXCEEDED)` |

**Never use the original text if protection returns `BlockedResult`.**

```python
result = engine.protect(user_input)

if isinstance(result, ProtectionResult):
    # Safe to use
    send_to_external_service(result.protected_text)
else:
    # Protection failed - do NOT send original!
    return error_response("Unable to process safely")
```

### 3. No PII in Errors

Error responses never expose:

- Raw exception messages (could contain PII)
- Original input text
- Detected entity values
- Internal stack traces

Only safe error codes are returned:

```python
# BlockedResult contains only:
result.reason_code  # e.g., "detector_failure"
result.policy_id    # e.g., "default"
```

### 4. Residual Verification

After redaction, the SDK re-scans the output to verify no PII leaked through:

```
Input:  "Email: budi@example.com"
        ↓ Detection
        ↓ Redaction → "[EMAIL_ADDRESS_REDACTED]"
        ↓ Rescan ← No PII found
Output: "[EMAIL_ADDRESS_REDACTED]" ✓
```

If the rescan finds PII, the result is blocked:

```python
# If residual PII detected:
BlockedResult(reason_code="residual_findings", policy_id="...")
```

### 5. Protection Evidence

Successful protection includes cryptographic evidence:

```python
evidence = result.evidence

# SHA-256 hash of the protected output
evidence.payload_sha256  # "a1b2c3..."

# Which recognizers completed
evidence.recognizers_completed  # frozenset({"nik", "regex", ...})

# Timestamp
evidence.protected_at  # "2026-09-20T10:30:00+00:00"
```

This enables:
- Audit trails proving protection was applied
- Verification that the protected text wasn't modified after protection
- Compliance documentation

## Strict Mode Guarantees

Strict mode (`TextPrivacyPolicy.strict()`) provides stronger guarantees:

| Guarantee | Description |
|-----------|-------------|
| Required recognizer completion | All specified recognizers must run without error |
| No false-positive filtering | Every detection is preserved (no deny-list) |
| Mandatory residual verification | Any residual finding blocks the result |
| NLP artifact validation | Required NLP models must be loaded |

```python
policy = TextPrivacyPolicy.strict(
    policy_id="production",
    required_recognizers=frozenset({
        "nik",
        "regex",
    }),
)
```

If `nik` fails to load or throws during detection, the entire operation returns `BlockedResult(ERROR_RECOGNIZER_FAILED)`.

## Limitations

### Detection Coverage

The SDK cannot guarantee detection of all PII:

- **Novel patterns**: New formats not in the recognizer set
- **Obfuscated PII**: Intentionally obscured data (e.g., "b u d i @ e x a m p l e . c o m")
- **Context-dependent**: Some PII requires human judgment
- **Language coverage**: Optimized for Indonesian and English; other languages may have lower accuracy

**Mitigation**: Use the SDK as one layer in a defense-in-depth strategy.

### Accuracy Targets, Not Guarantees

Accuracy targets (e.g., NIK ≥95% F1) are measured against test corpora. Real-world accuracy depends on your data distribution.

**Mitigation**: Test with representative samples from your domain.

### Not a Replacement For

| The SDK is NOT | Use instead |
|----------------|-------------|
| Data classification | Manual review + classification tools |
| Access control | IAM, RBAC systems |
| Encryption at rest | Database encryption, file system encryption |
| DLP system | Enterprise DLP with policy management |
| Compliance certification | Audit by qualified assessors |

### Memory and Performance

- NLP models require ~200-300 MB memory
- First protection call loads models (cold start ~2-5 seconds)
- Large inputs may exceed timeout

**Mitigation**: Warm up on startup, respect size limits, monitor resource usage.

## Threat Model

### In Scope

| Threat | Mitigation |
|--------|------------|
| Accidental PII exposure to AI | Detection and redaction |
| PII in error messages | Safe error codes only |
| Partial protection (some PII missed by redaction) | Residual verification |
| Recognizer failure silently passing | Fail-closed, strict mode |

### Out of Scope

| Threat | Why |
|--------|-----|
| Malicious insider with machine access | Physical/OS security responsibility |
| Memory inspection attacks | Process-level security responsibility |
| Adversarial inputs designed to evade detection | Requires specialized adversarial ML |
| Covert channels in protected text | Statistical analysis outside SDK scope |

## Secure Deployment Checklist

1. **Use strict mode in production**
   ```python
   policy = TextPrivacyPolicy.strict(...)
   ```

2. **Never bypass BlockedResult**
   ```python
   # WRONG
   if isinstance(result, BlockedResult):
       send_anyway(original_text)  # DON'T DO THIS
   
   # RIGHT
   if isinstance(result, BlockedResult):
       return error_response()
   ```

3. **Log evidence, not content**
   ```python
   # Log the hash, not the text
   logger.info(f"Protected: {result.evidence.payload_sha256}")
   ```

4. **Validate required recognizers**
   ```python
   required = frozenset({"nik", "regex"})
   # Fails fast at engine creation if recognizers unavailable
   ```

5. **Set appropriate timeouts**
   ```python
   policy = TextPrivacyPolicy(
       deadline_seconds=10.0,  # Adjust for your use case
       ...
   )
   ```

6. **Monitor blocked requests**
   - High block rate may indicate: oversized inputs, timeout issues, or recognizer problems
   - Track `reason_code` distribution

## Security Reporting

Found a security issue? Please report responsibly:

- **Email**: infosecguru.id@gmail.com
- **GitHub Security Advisories**: Repository → Security → Advisories

Do not report security issues via public GitHub issues.

See [SECURITY.md](../../SECURITY.md) for the full disclosure policy.
