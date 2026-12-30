# Proposed enterprise privacy gateway

**Design proposal only.** This repository provides neither a standalone HTTP gateway nor native LiteLLM or LibreChat integration. The local [SDK host pattern](../sdk/INTEGRATION_GUIDE.md) is the starting point.

```mermaid
flowchart LR
  C[LibreChat or application] -->|Authenticated request| G[Mandatory SandiRaksa Privacy Gateway]
  G -->|Verified protected request| P[LiteLLM + Presidio]
  P -->|Allowlisted route| L[Approved LLM]
  L --> P
  P -->|Response| G
  G -->|Inspected response| C
  G -->|Approved arguments| T[Authorized tool]
  T -->|Untrusted result| G
```

## LibreChat and application boundary

Configure the application to use only the gateway endpoint. Disable user-selected endpoints, direct provider credentials and alternate agent routes. Prefer a standalone wrapper where clients cannot share trusted Python middleware. Middleware must own every outbound path in a trusted service. A UI setting alone cannot enforce this.

Authenticate users and workloads, bind tenant and run identity server-side, and authorize model, tool, purpose and destination separately. Use TLS and authenticated service identities. Deny direct client egress to LiteLLM and providers with network policy and firewall rules. Restrict LiteLLM ingress to the gateway and provider credentials to the routing service. Constrain proxy, fallback and tool egress too. Test denied paths independently.

## Gateway decision

1. Verify an approved, signed and versioned policy bundle including custom patterns, expected recognizers and model routes. Restrict writes, reject rollback and verify effective settings on each worker. Refuse traffic on missing rules, drift or unhealthy dependencies.
2. Validate schema and byte budgets. Inspect system instructions, history, user content, retrieved passages, tool arguments and results. Reject unsupported attachments, encodings and unknown fields. Never silently drop an inspection requirement.
3. Apply strict SDK protection. Check expected policy, completion on both passes, residual status and exact payload binding before serialization. Bind the assembled envelope and destination in the trusted host. Default to irreversible redaction. Keep restoration disabled pending separate approval.
4. Deny the entire operation on exceptions, cancellation, timeout, residual findings, invalid evidence or service failure. Return a generic error. Never retry through an unprotected route.

## LiteLLM and Presidio boundary

Require an additional Presidio inspection stage at the routing layer before provider dispatch and on return. Define entity mappings, languages, marker handling and rejection rules explicitly. Test transformations after templating. The SDK does not configure this stage. A second detector can still share blind spots.

Return responses through the gateway. Inspect generated text and tool calls before release or execution. Inspect results again before the next prompt or persistence. Buffer bounded messages and disable streaming until cross-chunk inspection is demonstrated. Reject unsafe output without returning partial content.

## Operations and acceptance

Allowlist metadata such as random correlation IDs, policy version, decision, reason code, counts and latency. Exclude content, headers, tokens, payload digests and identifying labels from proxy logs, traces, caches and errors. Enforce tenant isolation, restricted audit access and retention limits.

Budget for both SDK passes, additional inspection and buffering. Measure p50/p95/p99 latency, throughput, memory and block rates under concurrency. Set timeouts, queue bounds, quotas and backpressure. Shed load by denying requests. Require fault tests for policy tampering, direct egress, unavailable scanners, cross-tenant access, tool recursion and split identifiers before rollout. These controls and measurements remain outstanding.
