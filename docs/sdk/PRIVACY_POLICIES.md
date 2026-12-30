# Text privacy policies

[TextPrivacyPolicy](../../src/sandiraksa/sdk/policy.py) is a frozen configuration. Both factories use version 1.0.0, id_ID, all [registered entities](SUPPORTED_ENTITIES.md), min_confidence 0.5, 1 MiB input, 2 MiB output and a 30 second deadline. Sizes count UTF-8 bytes. en_US is also accepted. Locale selection does not install language models.

| Behavior | default() | strict() |
| --- | --- | --- |
| Recognizer exception | Can continue with partial coverage | Blocks on propagated scan failures |
| Filtering | Applies false-positive filters including deny-list handling | Skips that post-filter |
| Custom patterns | Best effort, can skip denied values | Reloads configuration and blocks on propagated load or compile errors |
| Redaction rescan | Blocks critical findings, including scores at least 0.9, surfaced rescan errors and lowercased original matches | Requires tracked second pass, blocks any residual match or casefolded detected original |
| Completion evidence | Residual names are empty | Required names checked on both passes |

Both required sets start empty. Pass explicit registry names to strict(). Unavailable requirements can raise ValueError at construction. A successful call with zero findings counts as completed. An absent custom pattern file means no patterns even in strict mode. The host must verify mandatory configuration separately.

The tracked scan appends recognizer results without a universal min_confidence cutoff. Do not treat this field as a uniform gate. Policy validation checks entity membership, identifiers, locale and limits. It does not authenticate policy content.

Choose protect for redaction or tokenize for reversible treatment. Tokenization forces strict scanning and compares exact originals outside authenticated markers. There is no per-entity allow, block, redact or tokenize action table. Disabling an entity can leave its values untouched. Deadlines and cancellation are cooperative. A raising cancellation callback is treated as no cancellation by is_cancelled(), so enforce host deadlines independently.
