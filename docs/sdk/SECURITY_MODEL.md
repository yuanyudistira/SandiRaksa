# Security model

Assume a trusted Python process, protected configuration and a host that controls all I/O. Treat prompts, retrieved text, tool data and model responses as untrusted. A compromised host can read plaintext and call restoration directly.

| Threat | Implemented control | Remaining exposure |
| --- | --- | --- |
| Raw text forwarded on failure | Blocked SDK results with reason codes | Only the caller can stop dispatch and retries |
| Sensitive spans survive treatment | Strict tracked rescan and detected-original comparison | Reusing recognizers repeats blind spots. Unseen values, fragments and Unicode variants can survive |
| Mapping disclosure or substitution | Scope-bound in-memory AES-256-GCM records and keyed lookup in the [store](../../src/sandiraksa/sdk/protected_store.py) | Process memory contains keys. Equality leaks within scope. No guaranteed Python memory erasure |
| Forged or replayed marker | Issuance checks, usable scope and authenticated records | An issued marker can be replayed or placed in hostile prose. Authorize exact content and recipient |
| Payload changed after scanning | [Evidence](API_REFERENCE.md) binds output bytes by SHA-256 | An unkeyed digest cannot authenticate a caller, policy file, destination or delivery |
| Configuration loss | Strict mode surfaces some load failures | Missing files can mean empty rules. Default mode can suppress errors |

## Data handling

Irreversible redaction produces labels without a recovery map. Context can still identify a person. Originals, clipboard history, desktop exports and backups remain the operator's responsibility. Desktop project vaults are separate from the SDK. Neither path controls other applications or outbound traffic.

Use one active scope and one store per run. Tokenization rolls back new mappings on failure. Expiry is evaluated on access. Closing, revoking or expiring invalidates bound resources. Release result references as well. See [limits and cleanup](REVERSIBLE_PREVIEW.md).

Keep plaintext, protected strings, tokens, mappings, hashes and exception text out of logs and traces. Use allowlisted reason codes and aggregate metrics. Reject untrusted policy or pattern changes. Bound CPU and memory externally. No complete PHI coverage, compliance determination or leakage guarantee follows from a passing result.
