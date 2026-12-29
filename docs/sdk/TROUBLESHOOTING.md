# Troubleshooting

Common issues and solutions for the SandiRaksa Privacy SDK.

## Installation Issues

### "No module named 'sandiraksa'"

**Cause**: Package not installed or wrong Python environment.

**Solution**:
```bash
# Ensure you're in the correct environment
which python  # or: where python (Windows)

# Install from repository root
cd /path/to/SandiRaksa
pip install -e ".[sdk-headless]"
```

### "ModuleNotFoundError: No module named 'spacy'"

**Cause**: Base dependencies not installed.

**Solution**:
```bash
pip install -e ".[sdk-headless]"
```

### spaCy model not found

**Error**:
```
OSError: [E050] Can't find model 'en_core_web_sm'
```

**Solution**:
```bash
python -m spacy download en_core_web_sm
```

### Import error for PySide6 or keyring

**Error**:
```
ModuleNotFoundError: No module named 'PySide6'
```

**Cause**: Your code is importing desktop modules, but you installed headless only.

**Solution**: The SDK doesn't require PySide6 or keyring. Check your imports:
```python
# Correct SDK import
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

# Wrong - this imports desktop modules
from sandiraksa.ui import ...  # Don't do this for headless
```

---

## Runtime Issues

### ERROR_INPUT_OVERSIZED

**Cause**: Input exceeds `max_input_bytes` (default: 1 MB).

**Solution**: Either chunk large inputs or increase the limit:
```python
policy = TextPrivacyPolicy(
    policy_id="large_input",
    policy_version="1.0.0",
    max_input_bytes=5_242_880,  # 5 MB
    max_output_bytes=10_485_760,  # 10 MB
    # ... other required fields
)
```

Or chunk the input:
```python
def protect_chunked(engine, text, chunk_size=500_000):
    """Protect large text in chunks."""
    results = []
    for i in range(0, len(text), chunk_size):
        chunk = text[i:i + chunk_size]
        result = engine.protect(chunk)
        if isinstance(result, BlockedResult):
            return result  # Fail on any chunk failure
        results.append(result.protected_text)
    return "\n".join(results)
```

### ERROR_TIMEOUT_EXCEEDED

**Cause**: Protection took longer than `deadline_seconds` (default: 30 seconds).

**Solutions**:
1. Use shorter text inputs
2. Increase the deadline:
   ```python
   policy = TextPrivacyPolicy(
       deadline_seconds=60.0,  # 1 minute
       # ...
   )
   ```
3. Check if the system is under heavy load

### ERROR_DETECTOR_FAILURE

**Cause**: The detection engine encountered an error.

**Solutions**:
1. Verify spaCy model is installed: `python -m spacy download en_core_web_sm`
2. Check available memory (NLP models need ~300 MB)
3. Try with a simpler input to isolate the issue

### ERROR_RECOGNIZER_MISSING (Strict Mode)

**Cause**: A required recognizer isn't available.

**Solution**: Check recognizer names match exactly:
```python
# Available recognizers (lowercase names as registered)
available = {
    "regex",
    "nik",
    "npwp",
    "kk",
    "id_phone",
    "bpjs",
    "date_of_birth",
    "id_person",
}

# Verify your required recognizers exist
required = frozenset({"nik", "regex"})
missing = required - available
if missing:
    print(f"Missing recognizers: {missing}")
```

### ERROR_RESIDUAL_FINDINGS

**Cause**: After redaction, the SDK's rescan still found PII in the output.

**Possible causes**:
1. Overlapping detections caused incomplete redaction
2. PII pattern similar to redaction marker
3. Detection found new entities on second pass

**Solutions**:
1. This is a safety feature—the SDK correctly blocked potentially unsafe output
2. Try breaking text into smaller segments
3. Report the issue if it's a false positive

### ERROR_NLP_ARTIFACT_MISSING (Strict Mode)

**Cause**: A required recognizer needs an NLP model that isn't loaded.

**Solution**:
```bash
python -m spacy download en_core_web_sm
```

---

## Detection Issues

### Entity not detected

**Possible causes**:
1. Confidence below threshold
2. Format not recognized
3. Entity type not enabled

**Solutions**:

1. Lower confidence threshold:
   ```python
   policy = TextPrivacyPolicy(
       min_confidence=0.3,  # Lower from default 0.5
       # ...
   )
   ```

2. Check format matches expected patterns:
   - NIK: 16 digits with valid province code
   - NPWP: Standard format with separators
   - Email: Standard email format

3. Verify entity type is enabled:
   ```python
   print(policy.enabled_entity_types)
   ```

### Too many false positives

**Cause**: Low confidence threshold or pattern matching non-PII.

**Solutions**:
1. Use default mode (not strict) which applies false-positive filtering
2. Increase confidence threshold:
   ```python
   policy = TextPrivacyPolicy(
       min_confidence=0.7,  # Higher threshold
       # ...
   )
   ```

### Person names not detected

**Cause**: Names require contextual signals like labels or patterns.

**Solution**: The SDK detects names based on context:
```python
# More likely to detect (has label)
"Nama: Budi Santoso"

# Less likely to detect (no context)
"Budi Santoso"
```

For better name detection, ensure text has contextual markers (labels, table headers, etc.).

---

## Performance Issues

### Slow first protection call

**Cause**: First call loads NLP models (~2-5 seconds).

**Solution**: Warm up during application startup:
```python
# During startup
engine = TextPrivacyEngine(policy)
engine.protect("warmup")  # Load models
print("Engine ready")
```

### High memory usage

**Cause**: spaCy NLP models require ~200-300 MB.

**Solutions**:
1. Reuse engine instances (don't create new ones per request)
2. If running multiple processes, they each load models—consider a service architecture
3. For very constrained environments, disable NER-based detection (reduces coverage)

### Slow for large batches

**Solution**: Reuse the engine for all items:
```python
# WRONG - creates new engine per item
for text in texts:
    engine = TextPrivacyEngine(policy)  # Slow!
    engine.protect(text)

# RIGHT - reuse engine
engine = TextPrivacyEngine(policy)
for text in texts:
    engine.protect(text)  # Fast after first call
```

---

## Policy Validation Errors

### "policy_id cannot be empty"

```python
# Wrong
policy = TextPrivacyPolicy(policy_id="", ...)

# Right
policy = TextPrivacyPolicy(policy_id="my_policy", ...)
```

### "policy_id must start with a letter"

```python
# Wrong
policy = TextPrivacyPolicy(policy_id="123policy", ...)

# Right
policy = TextPrivacyPolicy(policy_id="policy123", ...)
```

### "unsupported entity types"

```python
# Wrong - LOCATION is not a supported SDK entity
enabled = frozenset({"EMAIL_ADDRESS", "LOCATION"})

# Right - use only supported types
from sandiraksa.detection.shared_scan import FULL_CONTENT_ENTITIES
enabled = FULL_CONTENT_ENTITIES  # All supported types
```

### "locale must be one of: ['en_US', 'id_ID']"

```python
# Wrong
policy = TextPrivacyPolicy(locale="id", ...)

# Right
policy = TextPrivacyPolicy(locale="id_ID", ...)
```

---

## Getting Help

If you're still stuck:

1. **Check the logs**: Enable debug logging:
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

2. **Minimal reproduction**: Create the smallest code that shows the issue

3. **Open an issue**: [GitHub Issues](https://github.com/yuanyudistira/SandiRaksa/issues) with:
   - Python version
   - SDK version
   - Error message
   - Minimal code to reproduce (without real PII!)

4. **Email**: infosecguru.id@gmail.com
