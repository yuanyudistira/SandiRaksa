# SandiRaksa — Privacy Protection Framework for AI Systems

SandiRaksa helps people review documents before sharing them and lets applications protect text before model calls. Detection includes Indonesian identifiers and contextual names. A successful scan can still miss sensitive information.

## Capability maturity

| Area | Status | Boundary |
| --- | --- | --- |
| Desktop privacy protection | Implemented | Local file review, project tokenization and restoration, clipboard redaction on supported backends |
| Headless Privacy SDK | Development preview, 1.1.0.dev6 | Python strings, irreversible redaction and scoped reversible tokenization with controlled restoration |
| Enterprise privacy gateway | Proposed | Mandatory HTTP wrapper or middleware, LibreChat routing and native LiteLLM integration require implementation |
| Agentic AI privacy integration | Experimental | SandiYudha exercises a fixed synthetic loopback mission with host authorization |

Implemented means code exists. Preview interfaces may change. Experimental evidence applies only to the specified fixture. Proposed designs await approval. Planned evaluation work appears in the [roadmap](docs/architecture/README.md#roadmap). None of these labels certifies production readiness or healthcare compliance.

## Choose a workflow

- **Desktop.** Follow the [Indonesian desktop guide](docs/README.md) for CSV, XLSX, DOCX, PPTX and TXT. Inspect the exported copy before sharing. Keep originals and project keys secure.
- **Python.** Start with the [SDK quickstart](docs/sdk/QUICKSTART.md) and [developer guide](docs/sdk/README.md). Use synthetic data for evaluation. The caller owns every network and logging decision.
- **Architecture.** Review the [system diagram](docs/architecture/README.md), [recognizer inventory](docs/sdk/SUPPORTED_ENTITIES.md), [security boundaries](docs/sdk/SECURITY_MODEL.md), [benchmark methodology](docs/architecture/BENCHMARKS.md) and [enterprise proposal](docs/architecture/GATEWAY.md).

## Develop from source

Use Python 3.11+ in a fresh virtual environment. For the desktop application, run the following from the repository root after [model provisioning](docs/sdk/INSTALLATION.md).

```sh
python -m pip install -e ".[desktop,documents,dev]"
python -m sandiraksa
```

See [build instructions](BUILD.md), [contributing](CONTRIBUTING.md), [private disclosure](SECURITY.md), [changelog](CHANGELOG.md), [license](LICENSE) and [architecture review materials](docs/architecture/REVIEW.md).
