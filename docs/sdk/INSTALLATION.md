# Install the development preview

From the repository root in a clean Python 3.11+ virtual environment run the following. SDK acceptance CI exercises Python 3.12 and 3.13.

```sh
python -m pip install -e .
python -m pip install pytest pytest-cov
python -m pip install spacy==3.8.21 "https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl#sha256=1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85"
python -m pytest tests/unit/test_sdk_*.py tests/sdk
```

The sdk-headless extra adds nothing to the base requirements. Desktop and documents extras are separate. Provision the model before offline acceptance checks. The shared text registry does not require a running Presidio service.

For accepted synthetic reproduction use the exact [F1-B2 wheel and digest](../architecture/F1_B2_ACCEPTANCE.md). A build from another commit can have the same package version and different bytes. See [build instructions](../../BUILD.md) and [quickstart](QUICKSTART.md).
