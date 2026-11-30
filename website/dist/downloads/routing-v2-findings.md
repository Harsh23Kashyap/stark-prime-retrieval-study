# A small routing gain on unused synthetic questions

30 November 2026. Evaluated attempt 02, implementation `c7be3aa`, registered protocol `82895aa`. Independent validator passes all 512 cases and confirms 150 original tracked files remain byte-identical. Attempt 01 stopped at a cache-ignore preservation check before encoding or scoring; its log and amendment remain available.

The unchanged explicit-phrase router raises full-text fusion Hit@1 from 75/512 (14.65%) to 79/512 (15.43%). Four first answers improve, none regress, and 508 are unchanged. The registered paired query-bootstrap 95% interval for the gain is +0.20 to +1.56 percentage points, over 5,000 resamples. This meets the registered interval-based criterion for a favorable primary result in this cohort.

That evidence is narrow. Only four discordant pairs drive the primary change. A post-hoc two-sided exact sign check gives p=0.125; it was not the registered primary test and is reported as a fragility diagnostic. Neither the bootstrap nor that test accounts for query-family dependence, corpus or model-pretraining exposure. There is no new human-query, clinical, safety or production-utility claim.

| Method | Correct first answers /512 | Hit@5 | Mean Recall@20 | MRR@20 |
| --- | ---: | ---: | ---: | ---: |
| Dense BGE |54 (10.55%)|25.78%|29.52%|0.1779|
| Full-text BM25 |66 (12.89%)|28.91%|32.57%|0.2017|
| Full-text fusion |75 (14.65%)|32.03%|35.05%|0.2240|
| Typed BM25 |71 (13.87%)|29.69%|32.57%|0.2095|
| Typed fusion |79 (15.43%)|33.79%|35.05%|0.2324|

The router infers one supported type for 122/512 questions: 57 gene/protein, 35 disease, 23 drug, 7 pathway. It abstains on 390. Matching candidates move to the front within the same 20; their source scores and within-tier order are retained. Recall@20 is exactly unchanged for every routed query. Typed ordering does not produce newly calibrated probabilities.

## Strong controls

Typed fusion versus full-text BM25 has 35 fixes and 22 regressions, a net 13/512 (+2.54 percentage points), with a descriptive 95% interval of -0.39 to +5.47 points. Typed fusion versus typed BM25 has 31 fixes and 23 regressions, a net 8/512 (+1.56 points), interval -1.17 to +4.49 points. Both intervals cross zero. These comparisons do not establish that typed fusion beats the strongest equally informed lexical controls. Typed BM25 itself improves by 5/512 over its unrouted version. All secondary intervals are unadjusted.

## What is new and what is reused

The original study and all 98 human questions retain their original outputs and seals. This prospective cohort selected 512 of 4,162 official synthetic training queries absent from the prior local selection/ranking keys, with exact normalized-text overlap excluded. Selection used only a registered ID hash. These are previously unused local queries, not a new official test split or new human data; semantically related/template-derived questions may remain.

Reused: frozen BGE-small, full corpus, original text formatter, BM25 and equal-weight RRF, unchanged type inference and stable reorder. Newly evaluated: transfer of this existing local router to the frozen unused synthetic cohort. Application integration: an evidence review queue with explicit manual decisions and provenance exports. No algorithm novelty is claimed. AF-Retriever already uses target-type prediction (Boer, Roth and Kramer, https://arxiv.org/html/2505.09246v4, Section 3.2 and ablation Table 5); it is a substantially stronger system, not a matched local runtime comparison.

Local timing for this run: 4.42 seconds encoding/setup, 5.15 seconds full-text indexing, 1.33 seconds retrieval including routing. The routing portion totals 0.0072 seconds across 512 cases. These are process-local timings on this cached machine, not a production benchmark or end-to-end latency guarantee. No expensive original study was rerun.

## Evidence and limits

PROTOCOL.md remains unchanged and says UNRUN at registration. The dated evaluated state is this findings file and runs/02/results/summary.json, not a retroactive protocol edit. Raw component top 100 and all five top 20 methods are in runs/02/results/raw.json. The separate validator recomputes rank fusion, stable partition, candidate membership, cohort, metric means, paired intervals and win/loss counts. It rejects deliberate order, score and membership corruptions. It does not independently regenerate dense encodings or rebuild a second BM25 implementation; this limit is recorded in independent-validation.json.

Unrun next experiments: genuinely new human questions with independent intent labels; a frozen learned type extractor at matched information/cost; relational-constraint validation; and a blinded review-utility evaluation. Manual browser review decisions do not enter any scientific metric. Codex implemented and ran this local study and validator.
