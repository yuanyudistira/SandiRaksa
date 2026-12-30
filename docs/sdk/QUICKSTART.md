# Strict redaction quickstart

After [installation](INSTALLATION.md), run this synthetic check locally. It requires the email recognizer and verifies both passes before accepting the exact output.

```python
from hashlib import sha256
from sandiraksa.sdk import ProtectionResult, TextPrivacyEngine, TextPrivacyPolicy

policy = TextPrivacyPolicy.strict(required_recognizers=frozenset({"regex"}))
result = TextPrivacyEngine(policy).protect("trial@example.org")
if not isinstance(result, ProtectionResult):
    raise RuntimeError(result.reason_code)
e = result.evidence
if not (
    e.policy_id == policy.policy_id and e.policy_version == policy.policy_version
    and e.detector_completion and e.residual_verified and e.payload_format == "text"
    and e.required_recognizers == policy.required_recognizers
    and e.required_recognizers <= e.recognizers_completed
    and e.required_recognizers <= e.residual_recognizers_completed
    and e.payload_sha256 == sha256(result.protected_text.encode("utf-8")).hexdigest()
    and result.protected_text == "[EMAIL_REDACTED]"
):
    raise RuntimeError("unexpected protection result")
```

Requiring regex alone demonstrates the fixture. Define the full required set for each workflow. No text is transmitted. For reversible treatment see the [round trip](REVERSIBLE_PREVIEW.md).
