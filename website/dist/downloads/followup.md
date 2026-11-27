# Follow-up: probability estimates versus confidence ordering

This analysis was added after the registered study was complete. It is exploratory. The retriever, fitted confidence models, query sets and original abstention thresholds are unchanged. It uses saved predictions, makes no model calls and does not establish novelty.

## Is the calibration result sensitive to the bin count?

For the predefined score+margin model:

| Equal-width bins | Synthetic test ECE | Human ECE | Human minus synthetic, bootstrap 95% interval |
|---|---:|---:|---|
| 5 | 0.0014 | 0.0833 | 0.0102 to 0.1557 |
| 10 | 0.0077 | 0.1123 | 0.0434 to 0.1755 |
| 15 | 0.0071 | 0.0963 | 0.0281 to 0.1641 |
| 20 | 0.0077 | 0.1123 | 0.0484 to 0.1760 |

The direction holds across all four checked settings. The magnitude is bin-sensitive. These are exploratory, unadjusted intervals from 2,000 query bootstrap resamples with seed 73, conditional on the already-fitted model. They are not four independent confirmations. The human set remains small and curated.

## How much does confidence help order queries?

Different error rates make raw AURC comparisons hard to interpret. As an additional diagnostic, define:

`ranking gain = (error rate - observed AURC) / (error rate - oracle AURC)`

The random-order expectation is the error rate. The oracle orders correct queries first, uses per-query acceptance, and is computed from evaluation labels only as a reference. Gain 0 means random-order expected AURC, 1 means the ideal label order, and a negative value is worse than random. This is our explicitly defined diagnostic, not a new deployed method or a claim of a standard metric. Constant/all-correct/all-incorrect edge cases are tested; the latter two return undefined gain.

| Confidence ordering | Synthetic test gain | Human gain |
|---|---:|---:|
| Raw cosine | 0.1956 | 0.3752 |
| Score+margin | 0.1984 | 0.4035 |

These values are positions between random-order and oracle AURC, not percentage improvements in retrieval accuracy. The human-minus-synthetic score+margin gain interval is -0.0248 to 0.4719, so the difference is not established. Adding margin to cosine has a paired gain-difference interval of -0.0115 to 0.0154 on synthetic queries and -0.0681 to 0.1455 on human queries. The point improvements do not establish an advantage over cosine alone.

The useful distinction is that a confidence score can help order queries while its probability estimates are poorly calibrated on another query set. Here, mean predicted correctness decreases from 9.82% on synthetic test queries to 9.02% on human queries, while observed correctness rises from 9.96% to 17.35%.

## Concrete question for the authors

Would relation-consistency checks be a sensible next confidence signal on STaRK, or should this result first be tested against a stronger graph-aware retrieval baseline?

This asks about the experiment's next control, rather than claiming a finished solution. A sensible follow-up would hold evaluation sets fixed and test one named baseline or relation feature before expanding the study.

Run `uv run python -m stark_confidence.followup` after the original reproduction. Exact values and every bootstrap replicate are in `results/followup-summary.json` and `results/followup-bootstrap.jsonl`. No publication or outreach has been sent.
