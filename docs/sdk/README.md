# SandiRaksa Privacy SDK

**Embeddable privacy protection for software developers**

The SandiRaksa Privacy SDK enables developers to add local PII (Personally Identifiable Information) detection and redaction to their applications. It shares the same detection engine as the SandiRaksa Desktop application but runs headless—no GUI, no desktop dependencies.

> **Version:** 1.1.0.dev6 (development preview)
>
> **License:** MIT

## Key Features

- **100% Local Processing** — No data leaves your environment
- **Fail-Closed Design** — Check blocked results before any dispatch
- **Indonesian ID Support** — NIK, NPWP, No. KK, BPJS, Indonesian phone numbers
- **International Patterns** — Email, phone, credit card, IP address, URLs
- **Named Entity Recognition** — Person names with contextual detection
- **Date of Birth Detection** — Distinguishes birth dates from other dates
- **Protection Evidence** — Completion metadata and payload digest
- **Strict Mode** — Guarantees all required recognizers complete

## Documentation

| Guide | Description |
|-------|-------------|
| [Quickstart](QUICKSTART.md) | Get started in 5 minutes |
| [Installation](INSTALLATION.md) | Full installation guide |
| [API Reference](API_REFERENCE.md) | Complete public API documentation |
| [Privacy Policies](PRIVACY_POLICIES.md) | Default vs strict profiles, configuration |
| [Supported Entities](SUPPORTED_ENTITIES.md) | Entity types and recognizers |
| [Integration Guide](INTEGRATION_GUIDE.md) | Integration patterns and examples |
| [Security Model](SECURITY_MODEL.md) | Local processing, fail-closed design, limitations |
| [Troubleshooting](TROUBLESHOOTING.md) | Common issues and solutions |

## Quick Example

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy, ProtectionResult

policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)

result = engine.protect("Contact Budi at budi.santoso@example.com or 08123456789")

if isinstance(result, ProtectionResult):
    print(result.protected_text)
    # "Contact Budi at [EMAIL_ADDRESS_REDACTED] or [ID_PHONE_REDACTED]"
    print(result.entity_counts)
    # {"EMAIL_ADDRESS": 1, "ID_PHONE": 1}
```

## SDK vs Desktop

| Capability | Desktop | SDK |
|------------|---------|-----|
| PII detection | ✅ | ✅ |
| Text redaction | ✅ | ✅ |
| Document processing (Excel, Word, etc.) | ✅ | ❌ |
| Reversible tokenization | Desktop workflow | [Synthetic text preview](REVERSIBLE_PREVIEW.md) |
| Mapping storage | Desktop vault | Encrypted ephemeral mappings |
| GUI | ✅ | ❌ |
| Headless/server deployment | ❌ | ✅ |
| Fail-closed error handling | ❌ | ✅ |
| Protection evidence | ❌ | ✅ |

## Related Projects

- [SandiYudha](https://github.com/yuanyudistira/sandiyudha) — Governed synthetic integration
- [SandiRaksa Desktop](../README.md) — Full-featured desktop application

## Support

- **Issues:** [GitHub Issues](https://github.com/yuanyudistira/SandiRaksa/issues)
- **Email:** infosecguru.id@gmail.com
