# Reversible text preview

Use the [accepted development wheel](../architecture/F1_B2_ACCEPTANCE.md) and provision the offline NLP model before execution. The SDK operates on local strings. Desktop projects, documents, GUI and persistent vaults are separate. This preview supports synthetic testing only.

## Exercise the public SDK

This local fixture models an approved host decision using a fixed test flag. The flag is a test input only. A deployed caller must never authorize itself. The example exercises both denial and success without printing sensitive data or making network requests.

```python
from sandiraksa.sdk import (
    EphemeralMappingStore, PrivacyScope, REVERSIBLE_TOKEN_PATTERN,
    RestorationResult, ReversibleTextPrivacyEngine, TextPrivacyPolicy,
    TokenizedResult, restore, validate_issued_tokens,
)

def synthetic_round_trip(allow_fixture):
    policy = TextPrivacyPolicy.strict(
        policy_id="preview", policy_version="1.0.0",
        required_recognizers=frozenset({"regex"}),
    )
    scope = PrivacyScope.create(
        principal_id="synthetic", mission_id="fixture", run_id="local-test",
        policy_id=policy.policy_id, policy_version=policy.policy_version,
        ttl_seconds=60,
    )
    try:
        store = EphemeralMappingStore.create(scope.scope_id, max_mappings=4)
        engine = ReversibleTextPrivacyEngine(policy, scope, store)
        original = "synthetic.person@test.local"
        result = engine.tokenize(original)
        if not isinstance(result, TokenizedResult):
            return False
        marker = result.tokenized_text
        if not REVERSIBLE_TOKEN_PATTERN.fullmatch(marker):
            return False
        if not validate_issued_tokens(marker, store):
            return False
        if not allow_fixture or not scope.is_usable():
            return False
        restored = restore(marker, scope, store)
        return isinstance(restored, RestorationResult) and restored.restored_text == original
    finally:
        if scope.is_active():
            scope.close()

assert not synthetic_round_trip(False)
assert synthetic_round_trip(True)
```

## Host responsibilities

Create a fresh scope per run. Match its policy and bind one store. Treat TokenizationBlocked and RestorationDenied as terminal failures. Check evidence against the expected mode, scope, policy, both recognizer sets, residual verification, format and exact payload digest before any dispatch. Token syntax alone cannot prove provenance. A string without markers may also pass validate_issued_tokens.

The SDK restore function supplies a primitive. Only the host may authorize its use. In the [governed synthetic example](https://github.com/yuanyudistira/sandiyudha/blob/106f8ec1bd243704d20ccac4128a7bdd3485958c/tests/integration/test_reversible_mission.py), MissionService checks active run ownership, policy, capability, purpose, sink, cancellation and deadline. It accepts only the exact issued email marker and rechecks authorization immediately before delivery. Never expose lookup or restoration as an agent tool.

## Limits and cleanup

The maximum finite TTL is 86,400 seconds. Expiry is checked on access. Close an active scope in finally. Revocation, expiry and closure invalidate retained stores and engines. Release references to results as well. Use only metadata such as RestorationResult.diagnostics() for diagnostics. Avoid generic serialization, payload logging and exception text.

The in-memory store supports up to 10,000 mappings, 64 KiB per original and 4 MiB aggregate including authenticated metadata and ciphertext. Tokenization accepts up to 1 MiB and emits up to 2 MiB. Restoration caps both directions at 2 MiB. Policy limits can be smaller. Repeated exact typed values share a marker within a scope, revealing equality. See the [security limitations](../architecture/F1_B2_ACCEPTANCE.md#deferred-production-controls).
