# Exploratory application: answer-type routing

The original full-text fusion run returned a correct first answer for 21 of 98 human questions. A frozen, transparent type rule changes that to 24 of 98 on the same saved rankings: three fixes, no regressions and 95 unchanged first-answer outcomes. This is an exploratory follow-up on questions already inspected, not an unseen-test improvement claim.

The rule finds an explicit supported answer-type question phrase for 52 questions: 19 gene/protein, 12 drug, 12 disease and nine pathway. It abstains on the remaining 46. Matching candidate types move to the front in their existing relative order; every other candidate is retained, also in its original relative order. No retrieval scores are changed. Candidate membership, and therefore Recall@20, is identical for every question.

The fixes are query 40 (disease entity to HPS5), query 49 (disease entity to Sultamicillin) and query 58 (molecular-function entity to SLFN14). Correctness means membership in released gold IDs, not medical or clinical truth. A requested type does not establish that an entity is the right answer: most questions remain incorrect.

Application: an inspectable search-routing layer that steers a saved candidate pool toward the type requested by a question. The browser workbench shows both top-five orders, the matched phrase or abstention, and optional manual type changes. Manual changes do not enter the reported frozen-rule totals. The page does not perform live retrieval, model inference or graph traversal.

Method limits: known human questions and selected failure cases informed the choice of problem; only four types and explicit English phrases; no independent intent labels; saved top-20 pool only; no validation of newly ordered confidence estimates. The three fixes do not establish a statistically reliable gain or production utility. A real next test must freeze the rule and evaluate new questions, including ambiguous or misleading type phrases.

Artifacts: TYPE_ROUTING_PROTOCOL.md, scripts/type_routing.py, results/type-routing.json, tests/test_type_routing.py and the interactive website. All new charts derive from the saved per-question output. Original retrieval/calibration results are preserved separately.
