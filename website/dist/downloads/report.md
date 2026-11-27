# Confidence transfer on STaRK-Prime

This experiment asks whether confidence fitted to synthetic retrieval queries transfers to the released human-written queries. It uses a text-only BGE-small retriever over all 129,375 candidate entities. It does not reproduce the paper’s retriever scores.

Training: 2000 synthetic queries. Validation: 2241. Synthetic test: 2801. Human evaluation: 98.

| Query set | Hit@1 | Hit@5 | Recall@20 | MRR@20 |
|---|---:|---:|---:|---:|
| test | 0.0996 | 0.2563 | 0.3069 | 0.1720 |
| human | 0.1735 | 0.3163 | 0.3558 | 0.2450 |

| Confidence method | Test Brier | Human Brier | Test AURC | Human AURC |
|---|---:|---:|---:|---:|
| constant | 0.0897 | 0.1490 | 0.9004 | 0.8265 |
| raw_cosine | not a probability | not a probability | 0.8555 | 0.7141 |
| score_logistic | 0.0877 | 0.1412 | 0.8555 | 0.7141 |
| score_margin_logistic | 0.0876 | 0.1412 | 0.8548 | 0.7056 |

Lower Brier and AURC are better. Raw cosine is used only to rank confidence. Tied confidence groups are accepted together; AURC uses right-endpoint step integration. A constant confidence therefore has AURC equal to the error rate.

## Transfer estimates

- constant: aurc: -0.0739 (95% interval -0.1532 to -0.0030); brier: +0.0593 (95% interval +0.0024 to +0.1230); ece10: +0.0739 (95% interval +0.0035 to +0.1462).
- raw_cosine: aurc: -0.1414 (95% interval -0.2824 to -0.0213).
- score_logistic: aurc: -0.1414 (95% interval -0.2824 to -0.0213); brier: +0.0535 (95% interval -0.0007 to +0.1140); ece10: +0.1000 (95% interval +0.0373 to +0.1724).
- score_margin_logistic: aurc: -0.1492 (95% interval -0.2916 to -0.0249); brier: +0.0536 (95% interval -0.0010 to +0.1143); ece10: +0.1046 (95% interval +0.0427 to +0.1722).

Intervals use 2,000 independent query bootstrap resamples per set, conditional on the fitted model. They exclude training uncertainty. These curated human queries are a small, entity-anchored sample, not production traffic.

## Validation-selected abstention

| Method | Validation error target | Threshold | Test accepted/error | Human accepted/error |
|---|---:|---:|---|---|
| constant | 0.2 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| constant | 0.5 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| raw_cosine | 0.2 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| raw_cosine | 0.5 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| score_logistic | 0.2 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| score_logistic | 0.5 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| score_margin_logistic | 0.2 | none qualified | 0/2801, error undefined | 0/98, error undefined |
| score_margin_logistic | 0.5 | none qualified | 0/2801, error undefined | 0/98, error undefined |

Thresholds were fixed using validation queries only. Their targets describe empirical validation errors, not guaranteed test risks. Zero accepted queries have undefined error.

## Limits and reproduction

The baseline omits explicit graph edges and truncates inputs to 512 tokens. Gold labels may be incomplete or noisy. Brier differences can partly reflect different correctness rates; read them with the retrieval table and curves. This study does not establish novelty, production reliability or clinical correctness.

Model: `BAAI/bge-small-en-v1.5` at `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`. Run `uv sync --locked` then `uv run python -m stark_confidence reproduce`. The protocol, source notes, per-query outputs, fitted coefficients and bootstrap deltas are included. Codex implemented and ran the experiment.

Documents: 129375 encoded in 653.6s; 9448 (7.30%) exceeded 512 tokens.

Queries: 7140 encoded in 13.1s; 0 (0.00%) exceeded 512 tokens.
