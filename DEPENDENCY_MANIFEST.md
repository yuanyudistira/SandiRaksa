# SandiRaksa Dependency Manifest

This document records the exact versions and checksums of dependencies for reproducible SDK builds.

## SDK Package

| Field | Value |
|-------|-------|
| Package Name | `sandiraksa` |
| Version | `1.1.0.dev2` |
| Source Commit | (to be filled after build) |
| Wheel SHA-256 | (to be filled after build) |
| Python Requirement | `>=3.11` |

## NLP Model Artifact

| Field | Value |
|-------|-------|
| Model Name | `en_core_web_sm` |
| Provider | spaCy |
| Version | `3.7.x` (matches spacy version) |
| Download Command | `python -m spacy download en_core_web_sm` |

## Core Dependencies (Base Installation)

These are required for headless SDK operation:

| Package | Version Constraint | License |
|---------|-------------------|---------|
| presidio-analyzer | `>=2.2.0` | MIT |
| presidio-anonymizer | `>=2.2.0` | MIT |
| spacy | `>=3.7.0` | MIT |
| pydantic | `>=2.5.0` | MIT |
| cryptography | `>=42.0.0` | Apache-2.0/BSD |
| charset-normalizer | `>=3.3.0` | MIT |
| defusedxml | `>=0.7.1` | PSF |
| platformdirs | `>=4.0.0` | MIT |

## Optional Dependencies

### Desktop (`[desktop]` extra)

| Package | Version Constraint | License |
|---------|-------------------|---------|
| PySide6 | `>=6.6.0` | LGPL |
| keyring | `>=25.0.0` | MIT |

### Documents (`[documents]` extra)

| Package | Version Constraint | License |
|---------|-------------------|---------|
| openpyxl | `>=3.1.0` | MIT |
| python-docx | `>=1.1.0` | MIT |
| python-pptx | `>=0.6.23` | MIT |
| lxml | `>=5.0.0` | BSD |

## Build Procedure

```bash
# 1. Clone repository at specific commit
git clone https://github.com/yuanyudistira/sandiraksa.git
cd sandiraksa
git checkout <commit-sha>

# 2. Verify commit matches this manifest
git log -1 --format="%H"

# 3. Build wheel
pip install build
python -m build

# 4. Verify wheel SHA-256
sha256sum dist/sandiraksa-1.1.0.dev2-py3-none-any.whl

# 5. Install in target environment
pip install dist/sandiraksa-1.1.0.dev2-py3-none-any.whl

# 6. Download NLP model
python -m spacy download en_core_web_sm
```

## Verification

After installation, verify SDK functionality:

```python
from sandiraksa.sdk import TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.default()
engine = TextPrivacyEngine(policy)
result = engine.protect("test@example.com")
print(result)
```

## Untested Platforms

The following platforms are not yet tested in CI:

- macOS ARM64 (Apple Silicon)
- Linux ARM64
- Windows ARM64
- Python 3.14+ (future)

## Security Considerations

- Wheel should be installed from verified source, not PyPI (not published yet)
- SHA-256 checksum must match this manifest
- NLP model should be pre-downloaded in air-gapped environments
- Do not use `--no-verify` or skip checksum verification in production
