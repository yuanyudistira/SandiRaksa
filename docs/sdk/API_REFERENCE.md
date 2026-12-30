# Public text API

Import from [sandiraksa.sdk](../../src/sandiraksa/sdk/__init__.py). All operations are synchronous. Handle initialization errors before accepting work.

| Operation | Success | Failure |
| --- | --- | --- |
| TextPrivacyEngine(policy).protect(text) | ProtectionResult with protected_text, status, entity_counts, policy_id, detector_completion, residual_verified and evidence | BlockedResult |
| ReversibleTextPrivacyEngine(policy, scope, store).tokenize(text) | TokenizedResult with tokenized_text, policy_id, scope_id, entity_counts, tokens_created and evidence | TokenizationBlocked |
| restore(tokenized_text, scope, store) | RestorationResult with restored_text, tokens_restored, scope_id and evidence | RestorationDenied |

Use isinstance against the expected success type. Failure objects expose reason_code. Do not rely on a common status property. See [error handling](TROUBLESHOOTING.md).

## Evidence fields

All three evidence types include payload_sha256 over the UTF-8 output of that operation. Restoration hashes plaintext. Keep digests private.

- ProtectionEvidence includes policy_id, policy_version, payload_format, protected_at, detector_completion, required_recognizers, recognizers_completed, residual_recognizers_completed and residual_verified.
- TokenizationEvidence includes policy and recognizer fields, residual_verified, scope_id, tokens_created, tokenized_at, protection_mode and payload_format. Its detector_completion property checks required set inclusion.
- RestorationEvidence includes scope_id, tokens_restored and restored_at alongside the digest. Authorization and delivery events belong to the host.

## Construction and lifecycle

Use TextPrivacyPolicy.default() or TextPrivacyPolicy.strict(policy_id, policy_version, required_recognizers, cancellation_token). All strict arguments are optional. See [policy defaults](PRIVACY_POLICIES.md).

PrivacyScope.create binds principal, mission, run and policy identifiers with a TTL. EphemeralMappingStore.create takes the scope UUID. Use is_usable() before use and close() during cleanup. REVERSIBLE_TOKEN_PATTERN checks syntax. validate_issued_tokens(text, store) checks issued markers, including the possibility of no markers. See the [complete example and limits](REVERSIBLE_PREVIEW.md).
