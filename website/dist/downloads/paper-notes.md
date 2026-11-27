# Paper notes

Read on 27 November 2026, before interpreting this experiment's results. These are source notes and design implications, not measured findings from our implementation.

## Sources and coverage

| Source | Read coverage | Local extraction |
|---|---|---|
| [STaRK camera-ready paper](https://proceedings.neurips.cc/paper_files/paper/2024/file/e607b1419e9ae7cd5cb5b5bb60c2ad5c-Paper-Datasets_and_Benchmarks_Track.pdf) | All 25 PDF pages, including references, checklist, appendices and prompts; all 1,571 newline-delimited extracted lines | `sources/stark.txt` |
| [STaRK supplement](https://proceedings.neurips.cc/paper_files/paper/2024/file/e607b1419e9ae7cd5cb5b5bb60c2ad5c-Supplemental-Datasets_and_Benchmarks_Track.pdf) | All 7 PDF pages and 405 extracted lines | `sources/stark-supplement.txt` |

The paper was read in untruncated windows 1–250, 251–500, 501–760, 761–1010, 1011–1270 and 1271–1571. The supplement was read in one untruncated window. `pdftotext -layout` extracted both. Reader's Python converter incorrectly produced an empty-text placeholder because its PDF extraction dependency was absent; that placeholder was not used as evidence.

SHA256 of `sources/stark.pdf`: `16c2f0ef8d642304302f502fc26b88ebde4f4f1abcd4688a7e00b97113060bd4`.

SHA256 of `sources/stark-supplement.pdf`: `de8d0fa9352dfd70e4b62470dbc41e5d9b8724f7133761c0c19eed27c195374e`.

## What the paper establishes

STaRK retrieves entity sets satisfying textual and relational constraints. Synthetic queries start from relation templates and entity properties; several LLMs generate and filter them. Human writers inspect entities and relations, write queries, and manually validate answers. Human queries therefore provide a different construction process, not a random sample of production traffic (Sections 2.1–2.6, Appendix C).

Prime has 129,375 entities, 18 relation types, 8,100,498 relations and 11,204 synthetic queries. Some entity types have little text and depend on relations. The paper's Table 3 lists 98 Prime human queries. An independent read of the CSV at dataset revision `88269e23e90587f99476c5dd74e235a0877e69be` also found 98 rows, IDs 0–97. The earlier 109-query assumption came from another version and is not the count for this pinned release (pages 4–5).

Published baselines include BM25, small and larger dense models, multivector models and LLM rerankers. Metrics include Hit@1, Hit@5, Recall@20 and full-ranking MRR. Reranking is costly and often incomplete; better human-set accuracy is not equivalent to better confidence calibration (Section 3).

## Supplement caveats

The datasheet explicitly allows missing or false synthetic answers because labels were LLM-filtered. It also warns that query diversity may not represent broader users and source facts can be incomplete or outdated. Dataset labels are therefore the evaluation target, not clinical truth. The release declares CC-BY-4.0 for data and MIT for code (supplement pages 1–3, 6). This is a retrieval benchmark experiment, not medical advice.

## Implications for this project

- Keep all candidate entities and all relevant IDs for each query. Top-1 correctness means membership in the gold set, not matching one arbitrarily selected answer.
- Use the official synthetic split membership. Fit confidence only on the designated training sample, choose thresholds on validation, and evaluate the human set once with fixed parameters.
- Use the official text-only document representation as the agreed baseline. Its omission of explicit relation traversal is a material limitation on this benchmark. Short model context also truncates source documents; measure and report that rate.
- BGE-small is our own local retriever. Its scores are not expected to reproduce the paper's embeddings, models, graph representation or latency. Name our reciprocal-rank metric MRR@20 because we retain only 20 results.
- Treat a raw similarity as a ranking feature, not a probability. Compare the fitted confidence models with the training prevalence baseline and use intervals on the small human set.
- A shift in Brier score can reflect a different correctness rate as well as changed confidence behavior. Interpret it alongside retrieval accuracy and risk–coverage curves.
- Human-written queries here are entity-anchored and curated. A synthetic-to-human transfer result does not establish production reliability, user representativeness or guaranteed error control.
- Calibration and abstention are our experimental additions. This source review does not establish novelty; it is not a complete related-work search.

## Source inconsistencies to preserve

The paper's introductory human-query total and later total differ. Some Table 7 entries also appear inconsistent: its Amazon BM25 MRR is lower than Hit@1, which cannot hold under the stated standard definitions on the same queries. Treat these as apparent source discrepancies, not evidence that our implementation should be changed to match them. Use pinned files and independently checked metric code for this study.
