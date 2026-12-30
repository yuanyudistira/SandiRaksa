# Architecture review packet

Documentation-only review of main at f10aee6603b29a872f095dad5259c6aa8de9d824. Independent acceptance is pending. Historical acceptance records retain their original scope.

## Gap assessment, inventory and traceability

Source paths below are relative to [src/sandiraksa](../../src/sandiraksa) unless otherwise indicated. Test paths are relative to [tests](../../tests).

| Baseline gap | Source and checks | Updated guidance |
| --- | --- | --- |
| Desktop and SDK framing obscured proposed and experimental work | ui/scan_worker.py, clipboard/engine_factory.py, security/vault.py, integration/test_clipboard_controller_flow.py | [Maturity matrix](../../README.md), [system diagrams and roadmap](README.md), [desktop guide](../README.md) |
| PERSON described as NER, card checksum and entity claims exceeded registration | app/application.py, detection/shared_scan.py, detection/presidio_engine.py, detection/recognizers/id_person.py, unit/test_person_recognizer.py | [Registered entities](../sdk/SUPPORTED_ENTITIES.md) |
| Generic fail-closed language and production recommendations hid default behavior | sdk/policy.py, sdk/engine.py, sdk/strict.py, detection/custom_patterns.py, unit/test_sdk_strict.py | [Policy comparison](../sdk/PRIVACY_POLICIES.md), [troubleshooting](../sdk/TROUBLESHOOTING.md), [disclosure](../../SECURITY.md) |
| Inaccurate email marker and evidence described as proof | clipboard/treatment.py, sdk/result.py, unit/test_sdk_engine.py, sdk/test_sdk_acceptance.py | [Quickstart](../sdk/QUICKSTART.md), [API reference](../sdk/API_REFERENCE.md), [changelog](../../CHANGELOG.md) |
| Existing reversible guide needed equal visibility and host boundaries | sdk/scope.py, sdk/protected_store.py, sdk/reversible.py, sdk/restoration.py and corresponding sdk tests | [SDK index](../sdk/README.md), [retained fixture](../sdk/REVERSIBLE_PREVIEW.md), [security model](../sdk/SECURITY_MODEL.md) |
| SandiYudha misidentified as an accuracy corpus, simulated gateway ambiguous | [Accepted mission](F1_B2_ACCEPTANCE.md), [simulation](../../examples/sdk/04_ai_gateway.py), sdk/test_reversible_acceptance.py | [Host integration](../sdk/INTEGRATION_GUIDE.md), [LibreChat and LiteLLM proposal](GATEWAY.md) |
| F1 goals mixed with accuracy assertions | accuracy/gates.py, accuracy/metrics.py, performance/test_benchmarks.py | [Evaluation protocol](BENCHMARKS.md) |
| Stale wheel versions, placeholders, invalid test paths and broken download links | [Package metadata](../../pyproject.toml), [SDK workflow](../../.github/workflows/sdk-acceptance.yml), unit/test_sdk_imports.py | [Installation](../sdk/INSTALLATION.md), [manifest](../../DEPENDENCY_MANIFEST.md), [build](../../BUILD.md), [contributing](../../CONTRIBUTING.md), [desktop landing page](../index.html) |

## Verification report

- Linux, Python 3.12.14, base package installed from the baseline, pytest and pytest-cov, spaCy 3.8.21 and the workflow-pinned en_core_web_sm 3.8.0. No repository dependency changes.
- Ran `python -m pytest tests/unit/test_sdk_*.py tests/sdk -q`. All 175 cases passed with zero skips. Counted progress markers and checked process exit because tests/conftest.py hard-exits before the usual summary. An initial temporary home failed configuration directory ownership checks. Repeated with a user-owned configuration root without weakening checks.
- Executed both SDK Markdown Python blocks and all five examples/sdk scripts on synthetic inputs. Verified eight runtime registry names and 13 enabled entities against the guide. The examples print fixture data or hashes. Do not copy their logging into a service.
- Checked repository Markdown and desktop landing page links, local anchors and external HTTP responses. Reviewed added lines for credentials, private endpoints and patient data. Reviewed maturity, evidence and policy wording across the overview, architecture, security and unreleased notes.
- The SDK workflow has path filters that exclude documentation-only changes. It defines headless Windows and Ubuntu checks, wheel installation, lint, dependency checks and desktop regression. General CI tolerates some failures. Local validation did not rerun the full platform matrix, desktop UI, external mission or comparative benchmarks.

## Remaining gaps and review decision

The SDK module docstring still illustrates class names as requirements and omits a result import. Source examples and package descriptions are outside this documentation-only change. Use the tested quickstart. Pattern integrity, independent residual detection, entity-specific treatment and healthcare evaluation remain open. Reviewers should confirm the separation of SDK checks from host authorization and the proposed gateway controls before merge. This review grants no deployment approval.

## Git diff summary

21 documentation files changed, including four new architecture pages. The refresh consolidates duplicate examples and tables. No runtime, test, workflow, dependency or version files changed. Reproduce the summary with `git diff --stat f10aee6603b29a872f095dad5259c6aa8de9d824 HEAD`.
