# Exploratory type-routing extension

Frozen 28 November 2026 before evaluating the reranker. The initial study and its 98 human questions have already been inspected, so this is exploratory and not a clean held-out evaluation. No model training, graph traversal or new retrieval calls.

Question: can a transparent requested-entity-type rule improve the first answer of the saved full-text fusion top-20 rankings without discarding candidates?

Method: infer an answer type only from explicit question phrases, using the ordered rules in scripts/type_routing.py. Supported dataset categories: gene/protein, drug, disease and pathway. Do not infer from gold answers or inspect correctness while deciding the type. If there is no explicit supported type or conflicting explicit types, leave the ranking unchanged. If inferred, stably move matching candidate types ahead of other candidates within the same twenty saved results. Preserve every candidate, scores and within-type order. No confidence calibration or safety claim is added.

Evaluate all 98 questions against the same saved gold IDs. Save inferred type, matching text, before/after rankings and first-answer correctness, fixes, regressions and unchanged cases. Recall@20 must remain identical per query because membership does not change. Report type-inference coverage, first-answer counts and conditional subset counts; show regressions and abstentions. Do not tune rules after scoring without a dated exploratory amendment.

Application: a biomedical search-routing demo that lets readers inspect the proposed answer type and the resulting order of actual saved candidates. It is not a clinical tool; benchmark correctness means membership in the released gold labels. A manual override may be offered for exploration, clearly separated from the frozen-rule results.

Success is an honest answer, including a negative result. Follow-up: evaluate frozen routing on genuinely unseen questions and compare with stronger learned or model-assisted type extraction, using a separately agreed protocol.
