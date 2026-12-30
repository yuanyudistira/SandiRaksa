# Troubleshooting blocked operations

Stop delivery first. Diagnose with synthetic input and allowlisted metadata only.

| Symptom | Check |
| --- | --- |
| PolicyValidationError or constructor ValueError | Validate policy fields, registry names, matching scope policy and usable store. Class names are invalid requirements |
| custom_pattern_failed | Check configuration directory ownership, file permissions, schema and expressions. Verify the required file exists even on success |
| recognizer_missing, recognizer_failed or detector_failure | Compare deployed registry with the pinned release. Check [installation](INSTALLATION.md) and offline artifacts |
| input_oversized or output_oversized | Count UTF-8 bytes including replacement expansion. Arbitrary splitting can hide cross-boundary entities |
| timeout_exceeded or cancelled | Check host deadline and cancellation state before any new attempt |
| invalid_spans or residual_findings | Quarantine the operation. Reproduce with synthetic overlaps and repeated originals |
| Token or scope denial | Verify the active run, store binding and exact issued marker. Never restore through another scope |

For unexpected failures, deny the operation and follow [private reporting](../../SECURITY.md). Never retry with raw text or a weaker policy.
