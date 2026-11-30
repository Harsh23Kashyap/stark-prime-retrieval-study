# Prospective type-routing transfer check

Status at registration: **UNRUN**. Registered 30 November2026 before selecting or scoring the new cohort. This file is immutable after the registration commit; findings and amendments are separate.

## Question and contribution
Does the unchanged explicit-question-phrase router developed on the98 inspected human questions improve first-answer correctness on previously unused synthetic queries, and does any improvement survive comparison with full-text BM25 and the same router applied to BM25?

Answer-type prediction and filtering already exist in AF-Retriever (Boer, Roth and Kramer, arXiv:2505.09246v4, Section3.2 and Table5). This is a low-cost integration and transfer diagnostic, not a novel retrieval algorithm, a reproduction of AF-Retriever, or a state-of-the-art comparison. The bounded contribution is independently checked, prospective evidence about the existing local router and an inspectable review application. New human generalization remains unrun.

## Cohort fixed without reading its outcomes
Use the pinned STaRK release88269e23e90587f99476c5dd74e235a0877e69be. Eligible queries are official synthetic train IDs absent from results/query-selection.json and from all original ranked query keys. Rank eligible IDs by SHA256 of UTF-8 `stark-routing-v2:20261130:synthetic:<id>`, ascending, with ID as tie-breaker. Select the first512, then process in numeric ID order. Exclude exact normalized-query duplicates of any previously selected query (Unicode casefold and whitespace collapse), before hash selection. Save selected IDs and source hashes before retrieval. Do not choose by type, gold answer, difficulty or outcome. No replacement after scoring. If fewer than512 remain, stop and report feasibility instead of changing the rule.

This is held out from prior local selection/scoring, not an official benchmark test split or an unseen human evaluation. The underlying public corpus was previously downloaded and may be present in model pretraining. Related or templated queries may remain across splits; no independence claim follows from distinct IDs.

## Frozen methods and strongest available local controls
Preserve scripts/type_routing.py byte-for-byte. Evaluate five methods on all512 queries: dense BGE, full-text BM25, equal-weight RRF of dense+full BM25, stable typed BM25, and stable typed RRF. The last two use exactly the original infer_type/route functions and only their respective top20 saved pools. Same query text, candidate metadata and existing pretrained encoder; no new training. Report every method, not only the best.

Reuse the original129375 candidate IDs and cached normalized float32 document embeddings. Encode only the new questions with the pinned BGE revision and original instruction, CLS pooling, L2 normalization and512-token cap. New cache and model/device records live inside this experiment. Validate dimensions, finiteness, norm and original document hash. CPU/MPS check follows the original encoder; record selected device.

BM25S Lucene k1=1.5,b=0.75, lowercase, English stopwords, no stemming, upstream full text. Retrieve top100 from both full-corpus methods. Descending score and ascending candidate ID break ties. RRF constant60,depth100,equal weights,top20 output. Stable routing retains IDs,scores,and within-tier order. No explicit graph edges, new type rules, confidence fitting or threshold changes.

## Outcomes and analysis
Primary: paired Hit@1 delta typed RRF minus RRF on all512 queries. Report count correct, fixes, regressions, ties, type-rule coverage and exact abstention reasons. A favorable gain requires the primary95% paired query-bootstrap interval to lie above zero; otherwise report no established improvement. Do not substitute another method or subset as the primary result.

Strong-control comparisons: typed RRF minus full BM25; typed RRF minus typed BM25; typed BM25 minus BM25. These are secondary, descriptive and not multiplicity-adjusted. Report them regardless of sign. Also report Hit@5, Recall@20 and MRR@20 for every method. Routing must preserve per-query candidate membership and Recall@20 exactly. A routing label is not correctness or calibrated confidence.

Bootstrap:5000 paired query resamples, NumPy default_rng(20261130), percentile95% intervals; use the same draws for all method pairs and metrics. These condition on the fixed retrievers and ignore training/query-family dependence. Report latency and wall time as local observations, including separate corpus indexing/query encoding/retrieval/routing costs, not production savings. No user study or measured review-effort benefit is claimed.

## Integrity and validation
Before scoring: save the protocol hash, script and source hashes, baseline Git head, selected cohort and hashes of all tracked baseline research files. Seal the implementation in a separate pre-run commit. A failed attempt is preserved with its command, error and stage; corrections use an amendment and new run directory, never overwrite a primary output. Resume completed query/cache work only with identical fingerprints. Results must record their registration and implementation commits.

Independent validator: separate implementation recomputes routing via stable two-list partition and independently calculates metrics, fixes/regressions and bootstrap from raw saved ranks/gold IDs. Check source hashes, cohort membership/disjointness, all512 IDs exactly once per method, full candidate validity, score/ID tie order for component rankings, RRF recomputation, and all original protected-file hashes. The validator must fail on corrupted data.

## Application and publication boundary
The application replays saved results. A visitor selects a benchmark query, compares candidate orders, inspects evidence, records a local review decision and exports a provenance-bearing JSON receipt. Human manual decisions and override previews never enter scientific totals. Dataset labels are retrieval targets, not clinical truth. Source text and graph context do not establish a treatment recommendation. No clinical advice, affiliation, endorsement, or autonomous answer acceptance.

Original study, exploratory controls,98-query routing results and their failures/seals remain intact and discoverable. Further learned type extraction, unseen human questions, relational constraints and measured review utility are visibly **UNRUN** until separately registered and evaluated.
