# Detection benchmark methodology

| Evidence | Interpretation |
| --- | --- |
| [Registered patterns](../sdk/SUPPORTED_ENTITIES.md) | Supported candidates and configured rule scores |
| [Gate definitions](../../tests/accuracy/gates.py) | Target F1 of 0.95 for ID_NIK and EMAIL_ADDRESS and 0.90 for ID_NPWP, among others |
| [SDK acceptance](F1_B2_ACCEPTANCE.md) | Fixture behavior and failure handling |
| [Performance tests](../../tests/performance) | Workload-specific timing checks |

No version-matched comparative precision, recall or F1 report was established for this SDK. Gate definitions include entities outside the shared registry. They do not establish release enforcement or superiority over Microsoft Presidio.

## Proposed reproducible evaluation

1. Freeze commit, dependencies, model, registry, policies, custom rules, corpus seed and test split. Start with the [synthetic generator](../../tests/accuracy/corpus). Hold out templates and include negative examples, ambiguous numbers, unlabeled names, Unicode and clinical layouts.
2. Annotate entity type and character spans. Compare typed predictions one-to-one with gold spans. Report exact matches separately from the [metrics module](../../tests/accuracy/metrics.py) default overlap strategy. Partial overlap can leave identifying text.
3. Count true positives, false positives and false negatives per type. Precision = TP / (TP + FP), recall = TP / (TP + FN), F1 = 2TP / (2TP + FP + FN). Mark undefined ratios. Publish support, micro and macro scores, uncertainty and failure counts.
4. Measure residual exposed spans and blocked messages separately from detection. Include timeouts and failures in the report. For comparison, use identical inputs, entity mappings and scoring for an explicitly configured Presidio baseline. Disclose unsupported categories.
5. Record hardware, cold and warm latency, input sizes and concurrency. Publish aggregate results with reproducible settings and no sensitive examples.
