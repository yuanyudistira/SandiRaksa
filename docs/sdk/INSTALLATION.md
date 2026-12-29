# Installation Guide

This guide covers all installation options for the SandiRaksa Privacy SDK.

## Requirements

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | 3.11+ | Package declares `>=3.11`; tested on 3.11 and 3.12 |
| Operating System | Windows, macOS, Linux | Cross-platform |
| Memory | 512 MB+ | spaCy NLP model requires memory for loading |

## Installation Options

### Option 1: Source Installation (Recommended for SDK)

```bash
# Clone the repository
git clone https://github.com/yuanyudistira/SandiRaksa.git
cd SandiRaksa

# Install with headless SDK profile (minimal dependencies)
pip install -e ".[sdk-headless]"
```

### Option 2: Full Development Installation

For development or if you need document processing alongside SDK:

```bash
pip install -e ".[dev,documents]"
```

### Option 3: Using uv (Faster)

```bash
# Install uv if not already installed
pip install uv

# Clone and install
git clone https://github.com/yuanyudistira/SandiRaksa.git
cd SandiRaksa
uv sync
```

## NLP Model Setup

The SDK requires a spaCy language model for Named Entity Recognition:

```bash
# Download the English model (required)
python -m spacy download en_core_web_sm
```

**Verify the model is installed:**

```python
import spacy
nlp = spacy.load("en_core_web_sm")
print("Model loaded successfully")
```

## Dependency Groups

The package defines several optional dependency groups in `pyproject.toml`:

| Group | Contents | Use Case |
|-------|----------|----------|
| (base) | presidio-analyzer, presidio-anonymizer, spacy, pydantic, cryptography | Required for SDK |
| `sdk-headless` | Base dependencies only | Headless/server deployment |
| `desktop` | PySide6, keyring | Desktop GUI application |
| `documents` | openpyxl, python-docx, python-pptx, lxml | Document processing |
| `dev` | pytest, ruff, mypy, hypothesis | Development and testing |
| `build` | Nuitka | Building executables |

**Example installations:**

```bash
# Headless SDK only (server/CI)
pip install -e ".[sdk-headless]"

# SDK with document support
pip install -e ".[sdk-headless,documents]"

# Full desktop application
pip install -e ".[desktop,documents]"

# Development environment
pip install -e ".[dev]"
```

## Verifying Installation

Run this script to verify your installation:

```python
#!/usr/bin/env python3
"""Verify SandiRaksa SDK installation."""

def main():
    # 1. Check imports
    print("Checking imports...")
    from sandiraksa.sdk import (
        TextPrivacyEngine,
        TextPrivacyPolicy,
        ProtectionResult,
        BlockedResult,
    )
    print("  ✓ SDK imports successful")

    # 2. Check spaCy model
    print("Checking spaCy model...")
    import spacy
    try:
        nlp = spacy.load("en_core_web_sm")
        print("  ✓ spaCy model loaded")
    except OSError:
        print("  ✗ spaCy model not found. Run: python -m spacy download en_core_web_sm")
        return False

    # 3. Test protection
    print("Testing protection...")
    policy = TextPrivacyPolicy.default()
    engine = TextPrivacyEngine(policy)
    result = engine.protect("Test email: test@example.com")

    if isinstance(result, ProtectionResult):
        print(f"  ✓ Protection successful: {result.entity_counts}")
    else:
        print(f"  ✗ Protection blocked: {result.reason_code}")
        return False

    print("\nInstallation verified successfully!")
    return True

if __name__ == "__main__":
    main()
```

## Headless vs Desktop

| Feature | Headless (`sdk-headless`) | Desktop (`desktop`) |
|---------|---------------------------|---------------------|
| GUI | ❌ | ✅ |
| PySide6 | ❌ | ✅ |
| Keyring (OS keychain) | ❌ | ✅ |
| Document processing | Optional (`documents`) | ✅ |
| Memory footprint | Smaller | Larger |
| Server deployment | ✅ | ❌ |

## Troubleshooting

### "No module named 'sandiraksa'"

Ensure you installed in editable mode with the correct path:

```bash
cd /path/to/SandiRaksa
pip install -e ".[sdk-headless]"
```

### spaCy model not found

```bash
python -m spacy download en_core_web_sm
```

### Import errors for PySide6 or keyring

You're running headless SDK—these are not needed. If you see these errors, check that your code doesn't import desktop modules.

### Memory issues during detection

The spaCy model requires ~200-300 MB of memory. For constrained environments, consider:
- Using the smaller `en_core_web_sm` model (default)
- Running one engine instance per process
- Reusing the engine instance across multiple `protect()` calls

## Building a Wheel

To build a distributable wheel:

```bash
pip install build
python -m build --wheel

# Output: dist/sandiraksa-1.1.0.dev3-py3-none-any.whl
```

See [BUILD.md](../../BUILD.md) for full build instructions including SDK wheel builds.
