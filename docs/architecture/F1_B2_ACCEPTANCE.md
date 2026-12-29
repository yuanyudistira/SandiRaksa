# F1-B2 architecture acceptance

Independent review accepted R2 for the fixed synthetic loopback mission. The Product Owner approved integration in SDK-first order. Production use, external inference, real records and stable distribution remain outside this decision.

| Reviewed implementation | Mandatory checks |
| --- | --- |
| [SandiRaksa fb141e1c8e06ad3f216135ec763acc8e86fb743a](https://github.com/yuanyudistira/SandiRaksa/commit/fb141e1c8e06ad3f216135ec763acc8e86fb743a) | [SDK Acceptance 9/9](https://github.com/yuanyudistira/SandiRaksa/actions/runs/52616512585) |
| [SandiYudha 106f8ec1bd243704d20ccac4128a7bdd3485958c](https://github.com/yuanyudistira/sandiyudha/commit/106f8ec1bd243704d20ccac4128a7bdd3485958c) | [CI 4/4](https://github.com/yuanyudistira/sandiyudha/actions/runs/52616804307), [SDK Integration 5/5](https://github.com/yuanyudistira/sandiyudha/actions/runs/52616804343) |

Use the reviewed SandiRaksa source commit above for the development wheel, even after documentation and merge commits change the branch tip. Verify `sandiraksa-1.1.0.dev6-py3-none-any.whl` against SHA-256 `fccabb79e49496d3d93a1dd9f10bfb95d40cd96db5d38ab7cf6243e9fad8027b`.

## Accepted behavior

The host admits only its exact fixture. Strict detection completes before and after tokenization. A separate comparison checks original detected values outside validated markers, even if residual recognition misses them. Protection failures roll back new mappings and send zero HTTP requests.

Success requires one protected loopback request. The receiver echoes the approved issued email marker. The host checks the registered run and recipient before restoration and again before local delivery. Unauthorized restoration delivers no plaintext. Host events must confirm authorization, restoration, delivery and terminal cleanup before mission success. Repeated cleanup preserves terminal state. Cleanup failure after a callback can mean delivery occurred despite an unsuccessful mission. Never automatically retry that result.

## Deferred production controls

- Production credential and key custody and persistent encrypted mappings. Current keys and records are process-local. Python cannot guarantee memory erasure.
- Durable audit and restoration delivery tracking, including idempotent result delivery. Evidence currently lives in memory.
- Evaluation of case folding and Unicode equivalence in residual checks. Independent comparison currently uses exact values.
- Production authorization and network confinement. The trusted host controls the local sink and loopback destination. A compromised host remains outside the trust boundary.

F2 implementation awaits approval of its master specification.
