# Supported Entities

The SandiRaksa Privacy SDK detects these entity types.

## Entity Types

### Indonesian Identifiers

| Entity Type | Description | Format | Accuracy Target |
|-------------|-------------|--------|-----------------|
| `ID_NIK` | Nomor Induk Kependudukan | 16 digits with province/date validation | ≥95% F1 |
| `ID_NPWP` | Nomor Pokok Wajib Pajak | Tax ID format | ≥90% F1 |
| `ID_KK` | Nomor Kartu Keluarga | Family card number | ≥90% F1 |
| `ID_BPJS` | BPJS Kesehatan | Health insurance number | ≥85% F1 |
| `ID_PHONE` | Indonesian phone number | +62 / 08xx patterns | ≥90% F1 |

### International Patterns

| Entity Type | Description | Accuracy Target |
|-------------|-------------|-----------------|
| `EMAIL_ADDRESS` | Email addresses | ≥95% F1 |
| `PHONE_NUMBER` | General phone numbers | ≥90% F1 |
| `CREDIT_CARD` | Credit card numbers (Luhn validated) | ≥95% F1 |
| `IP_ADDRESS` | IPv4 addresses | ≥95% F1 |
| `URL` | Web URLs | ≥90% F1 |
| `IBAN_CODE` | International Bank Account Numbers | ≥90% F1 |

### Named Entities

| Entity Type | Description | Accuracy Target |
|-------------|-------------|-----------------|
| `PERSON` | Person names (contextual detection) | ≥80% F1 |
| `DATE_OF_BIRTH` | Birth dates (distinguished from other dates) | ≥80% F1 |

## Full Entity Set

The SDK's `FULL_CONTENT_ENTITIES` constant contains all detectable types:

```python
from sandiraksa.detection.shared_scan import FULL_CONTENT_ENTITIES

print(FULL_CONTENT_ENTITIES)
# {
#     'EMAIL_ADDRESS',
#     'PHONE_NUMBER',
#     'CREDIT_CARD',
#     'IP_ADDRESS',
#     'URL',
#     'IBAN_CODE',
#     'ID_NIK',
#     'ID_NPWP',
#     'ID_KK',
#     'ID_PHONE',
#     'ID_BPJS',
#     'PERSON',
#     'DATE_OF_BIRTH',
# }
```

## Recognizers

Each entity type is handled by one or more recognizers:

| Recognizer | Entity Types |
|------------|--------------|
| `regex` | EMAIL_ADDRESS, PHONE_NUMBER, CREDIT_CARD, IP_ADDRESS, URL, IBAN_CODE |
| `nik` | ID_NIK |
| `npwp` | ID_NPWP |
| `kk` | ID_KK |
| `id_phone` | ID_PHONE |
| `bpjs` | ID_BPJS |
| `date_of_birth` | DATE_OF_BIRTH |
| `id_person` | PERSON |

### Requiring Specific Recognizers

In strict mode, specify which recognizers must complete:

```python
from sandiraksa.sdk import TextPrivacyPolicy

policy = TextPrivacyPolicy.strict(
    policy_id="indonesian_complete",
    required_recognizers=frozenset({
        "nik",
        "npwp",
        "kk",
        "id_phone",
        "bpjs",
        "regex",
    }),
)
```

## Redaction Format

Detected entities are replaced with markers in this format:

```
[ENTITY_TYPE_REDACTED]
```

**Examples:**

| Original | Protected |
|----------|-----------|
| `budi@example.com` | `[EMAIL_ADDRESS_REDACTED]` |
| `3171234505880001` | `[ID_NIK_REDACTED]` |
| `081234567890` | `[ID_PHONE_REDACTED]` |
| `Budi Santoso` | `[PERSON_REDACTED]` |
| `14-Feb-1988` | `[DATE_OF_BIRTH_REDACTED]` |

## Entity Count Example

The `ProtectionResult.entity_counts` dictionary shows what was detected:

```python
result = engine.protect("""
Nama: Budi Santoso
Email: budi@example.com
NIK: 3171234505880001
Telepon: 081234567890
""")

if isinstance(result, ProtectionResult):
    print(result.entity_counts)
    # {
    #     'EMAIL_ADDRESS': 1,
    #     'ID_NIK': 1,
    #     'ID_PHONE': 1,
    # }
```

## Locales

The SDK supports two locales:

| Locale | Description |
|--------|-------------|
| `id_ID` | Indonesian (default) — optimized for Indonesian patterns |
| `en_US` | English — international patterns only |

```python
from sandiraksa.sdk import SUPPORTED_LOCALES

print(SUPPORTED_LOCALES)
# frozenset({'id_ID', 'en_US'})
```

## Custom Patterns

The SDK also applies user-defined custom patterns from the global configuration. These patterns are defined in the desktop application's Settings → Custom Patterns and apply to all SDK scans as well.

Custom pattern matches are assigned a confidence score of 0.95 and use the user-defined label as the entity type.

## Confidence Scoring

Each detection includes a confidence score between 0.0 and 1.0:

| Score Range | Meaning |
|-------------|---------|
| ≥0.9 | High confidence |
| 0.7-0.9 | Medium confidence |
| <0.7 | Low confidence |

The `min_confidence` policy setting filters detections below the threshold. Default is 0.5.

## Accuracy Benchmarks

Accuracy targets are measured against the [SandiYudha](https://github.com/yuanyudistira/sandiyudha) benchmark corpus using synthetic Indonesian PII data. F1 score is the harmonic mean of precision and recall.

Release gates require:
- NIK: F1 ≥ 95%
- Email: F1 ≥ 95%
- NPWP: F1 ≥ 90%

See the main repository's accuracy tests for current measurements.
