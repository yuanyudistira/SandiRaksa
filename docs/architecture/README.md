# System architecture

```mermaid
flowchart TD
  F[File adapters] --> W[Desktop scan worker]
  C[Clipboard backend] --> P[Clipboard pipeline]
  R[Shared recognizer registry] --> W
  R --> P
  R --> S[SDK tracked scan]
  W --> D[Review and protect copy]
  D --> V[Project vault and local storage]
  V --> L[Desktop restore]
  P --> B[Clipboard redaction]
  H[Trusted host text] --> S
  S --> I[Irreversible labels]
  S --> T[Scoped tokens]
  T <--> M[Ephemeral mapping store]
  I --> Q[Residual checks]
  T --> Q
  Q --> E[Result and evidence or block]
  E --> A[Host authorization and dispatch]
  A --> U[Approved issued marker only]
  U --> X[SDK restore]
  M --> X
  X --> Y[Host reauthorizes local delivery]
```

The lower restoration path applies only to tokenized text. The diagram shows the host checks required by the synthetic integration. SDK return values alone cannot enforce them.

## Detection path

Desktop startup can preload a shared Microsoft Presidio analyzer. The Presidio engine and adapter support separate analyzer-backed paths. Installing Presidio and spaCy or loading the model in CI does not activate those paths in the SDK.

File scanning, clipboard and SDK construct a plain DetectionEngine via [build_engine](../../src/sandiraksa/detection/shared_scan.py). Desktop callers select content contexts. The SDK iterates the registry directly in [engine.py](../../src/sandiraksa/sdk/engine.py), tracks successful calls and adds custom matches separately. The regex class lives in presidio_engine.py but executes compiled patterns locally. See [registered IDs](../sdk/SUPPORTED_ENTITIES.md).

```mermaid
flowchart LR
  A[Enabled entities] --> B[Select recognizers]
  B --> C[Analyze and record completions]
  C --> D[Default filtering or strict checks]
  D --> E[Custom patterns]
  E --> F[Validate spans and resolve overlaps]
  F --> G[Replace matches]
  G --> H[Rescan and compare detected originals]
  H --> I{Policy passed?}
  I -->|Yes| J[Return text and evidence]
  I -->|No| K[Withhold output]
```

Blocking errors can terminate earlier. [Policy details](../sdk/PRIVACY_POLICIES.md) explain tolerated failures. Desktop project mappings use a separate vault and key manager. Clipboard protection creates no SDK scope. A headless caller supplies strings and owns parsing, storage, transport and downstream access.

## Roadmap

1. Planned evaluation work for review includes a versioned annotated corpus, published per-entity results and tests for Unicode variants and configuration drift.
2. Proposed enterprise work needs [gateway design approval](GATEWAY.md), isolation tests, operational budgets and bypass testing before external inference.
3. Broader agent missions remain gated on F2 specification approval. Durable audit, key custody and idempotent delivery are deferred. See the historical [F1-B1](F1_B1_ACCEPTANCE.md) and [F1-B2](F1_B2_ACCEPTANCE.md) decisions for their precise scope.

These are review priorities without release dates.
