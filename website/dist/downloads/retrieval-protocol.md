# Exploratory retrieval controls

Fixed before running these new retrieval methods, after inspecting the original dense study and its human errors. This is exploratory, not a fresh held-out confirmatory study.

Question: do the original confidence-transfer observations survive a stronger lexical baseline, and does combining lexical and dense ranks help?

Use the original 129,375 candidates and 7,140 selected queries, with unchanged splits and labels. No query or candidate subset is selected using relevance labels.

Methods:
- Existing frozen BGE-small dense retrieval.
- BM25S Lucene formulation, k1=1.5, b=0.75, English stopwords, lowercase word tokenization, no stemming, on the complete upstream text-only documents.
- The same BM25 configuration on the BGE-visible document span: tokenize with the pinned BGE tokenizer including special tokens, truncate to 512 tokens, then use tokenizer offsets to retain the exact original text prefix ending at the last retained token. This matches the available text span while preserving punctuation; the lexical tokenizer still differs. Query text is unchanged and does not include BGE's retrieval instruction.
- Equal-weight reciprocal rank fusion of dense and span-matched BM25, using top 100 from each, score=sum(1/(60+rank)), missing terms zero. Use constant 60 and depth 100 without tuning. Candidate ID ascending resolves score ties. Fusion only reranks the two full-corpus retrievers' candidate union, so its candidate-stage limitation is explicit.

Recompute dense top 100 from cached vectors and require the first 20 IDs to match every saved dense ranking. No embeddings are retrained or regenerated.

Fit constant, score-only and score+margin confidence independently for each new retriever using only the original 2,000 training queries and the same standardized logistic C=1 setting. Score values are method-specific, not directly comparable. Use validation-only thresholds with the original 20%/50% empirical error targets and at least 30 accepted queries.

Report Hit@1, Hit@5, Recall@20, MRR@20; Brier, 10-bin ECE and mean predicted correctness for score+margin; threshold availability and evaluation operating points. Show all methods, not just a winner. Save per-query ranks, scores, confidence and coefficients.

Paired bootstrap: 2,000 resamples, seed 91, separately within synthetic test and human sets, preserving query pairing across methods. Compare BM25-full minus BM25-span, RRF minus dense, and RRF minus BM25-span on Hit@1 and Recall@20. Save per-query win/loss/tie counts. Intervals are exploratory and unadjusted, conditional on the released data and fitted models; do not treat the small human set or multiple comparisons as conclusive.

Do not change the original study files or thresholds. Explain if text length, rather than retrieval type, appears to account for a difference. No claim of a novel retrieval method or production reliability.

## Implementation correction

A first pilot reconstructed document spans by decoding WordPieces. Code review found that reconstruction can change punctuation and lexical token boundaries even for short documents. Before inspecting its comparison outputs, that run was archived under `results/retrieval-extension-decoded-pilot/`. The final control uses exact source-text prefixes selected by token offsets. Unchanged dense and full-text BM25 rankings were reused; span BM25 and fusion were rerun. This correction is about input equivalence, not outcome selection.
