# Integrating a trusted host

Use the [strict example](QUICKSTART.md) at a boundary where the application can still prevent transmission. Protect every text field after final templating. Preserve message roles and ordering. Reject the whole batch on one failure. Recheck final serialized fields against the approved outputs. Per-string hashes do not cover the envelope, message order or recipient.

For agent loops, repeat inspection on retrieval, tool arguments, tool results, model responses and new memory writes. Keep restoration outside the model's tools. The [sample scripts](../../examples/sdk) illustrate local calls and may print fixtures. The AI gateway script is a simulation. See the [enterprise proposal](../architecture/GATEWAY.md) for required enforcement.

## Existing SandiYudha integration

The [F1-B2 record](../architecture/F1_B2_ACCEPTANCE.md) pins both repositories and the accepted wheel. The external [synthetic mission test](https://github.com/yuanyudistira/sandiyudha/blob/106f8ec1bd243704d20ccac4128a7bdd3485958c/tests/integration/test_reversible_mission.py) covers a fixed fixture. SandiYudha owns orchestration.

1. Admit only the approved fixture and create a run-bound scope. Verify strict tokenization evidence. Protection failure sends zero requests.
2. Send one protected loopback request on success. Accept only the expected issued email marker echoed by the receiver.
3. MissionService checks ownership, active run, policy, capability, purpose, sink, cancellation and deadline. Restore locally and reauthorize immediately before delivery. Denial must deliver no plaintext.
4. Record authorization, restoration, delivery and terminal cleanup. Cleanup failure after a callback leaves delivery uncertain. Never retry automatically.

This acceptance covers neither real records nor external inference. The [local SDK exercise](REVERSIBLE_PREVIEW.md) tests primitives without reproducing the host.
