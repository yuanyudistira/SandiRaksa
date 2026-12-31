# SANDIRAKSA — DESKTOP PERFORMANCE & RELIABILITY IMPLEMENTATION DIRECTIVE

**Repository:** `yuanyudistira/sandiraksa`
**Product Owner:** Yuan Yudistira

## 1. Authoritative technical specification

Read the following technical design in full:

`docs/architecture/SandiRaksa_Desktop_Performance_Technical_Design_v1.0.md`

Document ID: `SR-TD-PERF-001`
Revision: 1.0

This document is the authoritative implementation specification for the SandiRaksa Desktop Performance and Reliability program.

Follow its architecture decisions, implementation contracts, security controls, benchmark methodology and acceptance criteria.

## 2. Primary objective

Make the installed Windows application launch quickly, remain responsive during document processing and operate reliably without weakening existing privacy or security controls.

Preserve PySide6, existing GUI functionality, detection accuracy, tokenization, encrypted project storage, restoration and Clipboard Privacy Guard.

Do not introduce another frontend framework or rewrite the existing privacy engine.

## 3. Execution sequence

Execute the complete program defined in the technical design:

- P0 — Startup profiling and baseline measurement.
- P1 — PyInstaller one-folder packaging and installer optimization.
- P2 — GUI-first startup and supervised worker architecture.
- P3 — Document processing efficiency and native stability.
- P4 — Windows operational qualification and distribution readiness.

Measure before optimizing.

Implement the lowest-risk performance improvements first.

Use profiling evidence to determine whether additional process isolation or refactoring is necessary.

Do not undertake unnecessary architectural changes merely to complete a proposed workstream.

## 4. Product Owner development authorization

By issuing this directive, I authorize:

- Routine implementation and refactoring within the technical design.
- Creation and publication of feature branches and pull requests.
- Synthetic-data testing and performance benchmarking.
- Native Windows testing in an approved test environment.
- Candidate package and installer builds.
- Documentation and verification evidence.
- Non-destructive local repository synchronization.

Standing conditional merge authorization applies when:

- The exact candidate receives independent architecture acceptance.
- All blocking findings are resolved.
- All mandatory CI and native qualification requirements pass.
- Accepted implementation remains unchanged.
- Existing privacy and security controls are preserved.
- Post-merge verification is completed.

Do not request redundant merge authorization when these conditions are demonstrably satisfied.

Public release publication, production deployment and Microsoft Intune rollout remain subject to separate Product Owner authorization.

## 5. SandiYudha compatibility boundary

SandiYudha OA9 development is running independently.

Preserve the accepted SandiRaksa headless SDK version `1.1.0.dev6`, dependency pins and wheel provenance.

Do not modify SandiYudha, introduce desktop dependencies into its SDK path or require an SDK upgrade for desktop startup optimization.

Any necessary shared-core or SDK changes must receive separate architecture review and compatibility qualification.

Do not publish changed SDK artifacts under an existing immutable version.

## 6. Security constraints

All inherited privacy and security requirements remain mandatory.

In particular:

- Never disable antivirus, EDR or SmartScreen to improve startup performance.
- Never reduce required PII detection coverage to meet performance targets.
- Never present incomplete protection as successful.
- Never expose sensitive data in diagnostics, logs, IPC credentials or benchmark evidence.
- Never silently fall back to weaker detection.
- Never modify original documents or invalidate existing token mappings.
- Never automatically replay uncertain protection or restoration operations.
- Do not re-enable garbage collection in the GUI process until the historical Windows heap corruption issue has been adequately investigated and remediated.

Treat worker process isolation as a reliability and least-privilege mechanism, not as proof of a complete security sandbox.

## 7. Development strategy

Use focused, independently reviewable pull requests.

Continue independent engineering work in parallel where practical.

Do not interrupt the entire development program for routine decisions already covered by the technical design.

Batch outstanding architecture decisions and qualification evidence into consolidated review packages.

Keep accepted functionality integrated into a runnable main branch.

Do not force-push, hard-reset or overwrite local changes.

## 8. Required final deliverables

Provide:

- Updated source code.
- Startup benchmark report and raw sanitized measurements.
- Windows one-folder build.
- Windows installer candidate.
- Portable package where applicable.
- Native GUI and frozen executable test evidence.
- Security regression and detection parity reports.
- Memory and process lifecycle evidence.
- Installation, upgrade, rollback and uninstall runbook.
- SHA256 checksums and SBOM.
- SDK compatibility evidence.
- Updated architecture documentation and README.
- Exact accepted and merged commit SHAs.

Maintain consolidated implementation status in:

`docs/reviews/DESKTOP_PERFORMANCE_STATUS.md`

## 9. Definition of Done

The installed SandiRaksa application must open quickly to a usable main window, maintain responsive GUI interactions and preserve existing document privacy protection and restoration capabilities.

Normal startup must not require compilation, dependency installation, runtime package extraction or NLP model downloads.

The final implementation must be independently reviewed, integrated into main, installable and verifiable on Windows.

Do not claim performance improvement or production readiness without measured evidence.

Begin execution according to the technical design.