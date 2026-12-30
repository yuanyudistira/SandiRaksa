# SandiRaksa dependency manifest

[Package metadata](pyproject.toml) defines dependency ranges for 1.1.0.dev6 and Python 3.11+. This inventory is not a lockfile. The [accepted synthetic build](docs/architecture/F1_B2_ACCEPTANCE.md) records the reviewed source and wheel SHA-256. Compare that digest only with the corresponding artifact.

See [SDK installation](docs/sdk/INSTALLATION.md) for the CI model pin and checksum, [build instructions](BUILD.md) for local wheels and [verification](docs/sdk/QUICKSTART.md) for a synthetic test.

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
