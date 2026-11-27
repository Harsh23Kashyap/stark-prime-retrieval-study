# Full-context fusion control

Added after inspecting the first lexical controls. Full-text BM25 and span-matched BM25 differ, so comparing full-text BM25 with span-matched fusion can confound context length with fusion. Add the symmetric full-text fusion control using the existing dense and full-text BM25 top 100 lists. Keep RRF constant 60, equal weights and depth 100 unchanged. Do not tune weights or choose a winner from human labels.

Evaluate and fit confidence with the original splits. Compare full-text fusion against dense and full-text BM25 with paired 2,000-resample query bootstrap intervals, seed 91. Preserve both fusion variants. This additional comparison is exploratory and unadjusted, not an independent confirmation.
