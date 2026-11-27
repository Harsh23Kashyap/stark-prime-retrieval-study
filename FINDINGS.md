# Does retrieval confidence transfer to human queries?

A local STaRK-Prime study, completed 27 November 2026.

BGE-small retrieved over all 129,375 candidates. Confidence models were fitted on 2,000 synthetic training queries. Thresholds used 2,241 validation queries. Evaluation used 2,801 synthetic test queries and all 98 human queries in the pinned release. The encoder was frozen; documents used the upstream text-only representation, without explicit graph edges.

| Measure | Synthetic test | Human queries |
|---|---:|---:|
| Top-1 accuracy | 9.96% (279/2,801) | 17.35% (17/98) |
| Recall@20 | 0.3069 | 0.3558 |
| Score+margin calibration error, 10 bins | 0.0077 | 0.1123 |
| Score+margin Brier score | 0.0876 | 0.1412 |
| Score+margin AURC | 0.8548 | 0.7056 |

The human queries were easier for this retriever, but its learned correctness probabilities did not track that change well. Mean predicted correctness for the score+margin model was 9.02% on human queries, compared with observed 17.35%. The increase in 10-bin calibration error was 0.1046, with a query-bootstrap 95% interval of 0.0427 to 0.1722. The Brier increase had a wide interval crossing zero, so it does not support a firm claim of worse Brier performance beyond these samples.

The learned probabilities had lower Brier scores than the constant baseline on both sets. Score-only and score+margin were close. Score-only calibration left the cosine ranking unchanged, so it had identical AURC to raw cosine. These are separate outcomes: ranking confidence can be useful while its probability estimates transfer poorly.

No method found a validation threshold accepting at least 30 queries with error at or below 20% or 50%. The system therefore has no qualifying operating point under the registered rule. We did not relax that rule after seeing the result.

The confidence intervals condition on the fitted models and assume query resampling. Only 98 curated human queries were available. The text-only baseline is weak, and 9,448 documents (7.30%) were truncated at 512 tokens. This is evidence about this baseline and release, not a general or clinical reliability claim.

Reproduce with `uv sync --locked` and `uv run python -m stark_confidence reproduce`. Full tables, curves, raw predictions and bootstrap samples are in `REPORT.md` and `results/`. `CASES.md` reviews the five highest-confidence human errors. Codex implemented and ran the study.
