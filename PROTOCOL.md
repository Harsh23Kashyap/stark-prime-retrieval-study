# Frozen experiment protocol

Recorded before encoding or test-set scoring on 27 November 2026.

Question: does synthetic-query calibration transfer to human-written STaRK-Prime queries?

Use the full 129,375-candidate universe, pinned official Prime data, and BAAI/bge-small-en-v1.5. The data release has 11,204 synthetic queries and 98 human queries. Earlier planning used 109 human queries from an older description; the pinned CSV and camera-ready paper agree on 98.

The document representation matches the upstream text-only Prime formatter. No explicit edges are included. Query instructions, CLS pooling and normalization follow BGE's model card. Truncate at 512 tokens and report the observed rate. This is a new local baseline, not a reproduction of the paper's ada-002 or graph baselines.

Training uses 2,000 official training queries sampled with NumPy default_rng(42), preserving their original order. Validation and synthetic test use their complete official splits. Human queries are evaluation-only. Composite keys (query_set, query_id) separate overlapping numeric IDs. No gold labels are used to choose candidates or encode text.

Confidence methods: training-prevalence constant; raw top cosine (ranking signal, not probability); standardized logistic regression on top cosine; standardized logistic regression on top cosine and top-one minus top-two cosine. Logistic C=1, seed=42, no class weights, default solver. Fit only training data. If training has one class, calibrated models are unavailable. Report all methods.

Metrics: Hit@1, Hit@5, Recall@20, MRR@20. Confidence metrics: Brier and 10 equal-width bins for probability methods, plus tie-group-aware area under the risk-coverage curve for every method. Tied confidence groups are accepted together. AURC uses right-endpoint step integration over attained coverages; the constant baseline's AURC equals its error rate. This convention must be stated in reports.

Thresholds: on validation only, find each method's largest-coverage threshold meeting empirical error <=0.20 or <=0.50, accepting at least 30 queries. If impossible, record no qualifying threshold. Apply thresholds unchanged on both evaluation sets. Empty accepted sets have null error, never zero error. This is not a finite-sample risk guarantee.

Bootstrap: 2,000 independent query resamples of the synthetic and human sets per method, seed 42, percentile 95% intervals for human-minus-synthetic Brier, ECE and AURC. Samples within a method use the same query draws for all metrics. These intervals condition on the fitted model and do not include calibration-training uncertainty. Human queries may not be independent because of their collection process; intervals are descriptive.

Success means complete candidate coverage, reproducible artifacts, passing checks and accurate reporting. Positive transfer, better calibration or useful abstention is not required. Do not claim novelty, clinical safety, or production reliability. No model/threshold selection on evaluation data.

Planned outputs: per-query rankings and labels, confidence probabilities/features, thresholds, fitted-model parameters, all bootstrap deltas, three figures, runtime/truncation logs, report, README, five highest-confidence incorrect human examples (ranked by score+margin calibrated probability; use raw cosine if unavailable), and an unsent email draft.
