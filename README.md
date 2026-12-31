# Does retrieval confidence transfer to human queries?

[Interactive review](https://harsh23kashyap.github.io/stark-prime-retrieval-study/upgraded/)

A local confidence study on [STaRK](https://stark.stanford.edu/), introduced by Shirley Wu, Shiyu Zhao and colleagues, including Jure Leskovec (NeurIPS Datasets and Benchmarks, 2024).

The experiment uses the complete STaRK-Prime candidate corpus with a small text-only BGE retriever. Confidence models learn from synthetic training queries, thresholds come from validation queries, and evaluation compares synthetic test queries with the released human queries. This is an additional baseline and analysis, not a reproduction of the paper's model scores.

## Interactive explorer

**[Open the STaRK-Prime Failure Explorer](https://harsh23kashyap.github.io/stark-prime-retrieval-study/)** · [Inspect the regression in query 40](https://harsh23kashyap.github.io/stark-prime-retrieval-study/#q=40&left=dense&right=rrf_full)

The website compares all 98 human queries across five saved retrieval methods. It includes the actual top-20 rankings, gold labels, confidence predictions, source descriptions, verified graph context, and downloadable evidence. [Website source and build instructions](website/README.md).

## Result

The baseline retrieved a labelled top result for 279 of 2,801 synthetic test queries (9.96%) and 17 of 98 human queries (17.35%). For the predefined score+margin confidence model, 10-bin calibration error increased from 0.0077 to 0.1123. None of the methods found a validation threshold meeting the registered error targets with at least 30 accepted queries.

Read [FINDINGS.md](FINDINGS.md) for the short interpretation, [REPORT.md](REPORT.md) for all methods and intervals, and [CASES.md](CASES.md) for the error audit. The human queries were easier for this baseline, so confidence transfer must be interpreted separately from retrieval accuracy. The result is specific to this small text-only retriever.

## Run

Install [uv](https://docs.astral.sh/uv/), then from this folder:


For the commands below, first use the isolated research checkout described in the [reproduction guide](presentation/REPRODUCING.md). This branch also contains maintained website and publishing changes.

```sh
uv sync --locked
uv run python -m stark_confidence reproduce
```

The command downloads pinned public data and model weights, encodes documents and queries locally, retrieves top 20 candidates, fits confidence models, evaluates them and writes the results. Completed encoding batches and retrieval rows are reused. Inputs are fingerprinted; mismatches stop the run instead of silently reusing stale data. No embedding or language-model API calls are made.

```sh
uv run python -m stark_confidence reproduce --smoke
uv run pytest -q
```

Smoke mode uses only 512 candidates and 12 queries per split. It checks the pipeline, not benchmark quality. Its result files go under `smoke/`; its encoding cache is separate. Full rankings, confidence predictions, fitted model parameters, thresholds, bootstrap differences and figures go under `results/`.

The environment requires Python 3.11. PyTorch uses MPS for encoding when its check against CPU passes; CPU is the fallback. Retrieval uses exact float32 inner products. Network access is needed on the first run; cached assets support subsequent runs.

## Study design

See `PROTOCOL.md` for the decisions frozen before scoring, and `NOTES.md` for the paper review. The human release has 98 queries, not the 109 assumed in an early plan. Numeric IDs overlap across the synthetic and human sets, so caches use composite identities.

The document adapter preserves the upstream Prime text-only formatter and omits explicit edges. BGE inputs are truncated to 512 tokens. This makes a small local experiment practical but limits performance on relational queries and long descriptions. The corpus itself is never reduced using answer labels.

Raw cosine is a ranking signal, not a calibrated probability. Probability quality is assessed only for the constant and logistic confidence models. AURC accepts tied confidence groups together and integrates their right-endpoint risks. The threshold targets are empirical validation error targets, not guaranteed risks.

Bootstrap intervals describe query resampling conditional on the fitted model. They exclude training uncertainty and do not establish independent sampling of the human query set. All conclusions are specific to this model, representation and release. No clinical or production reliability claim is made.

## Attribution

`stark_confidence/data.py` adapts PrimeSKB's text formatter and cleaning routine from the pinned upstream MIT-licensed code. Its copyright and license are retained in `sources/upstream/LICENSE`. Data is CC-BY-4.0. BGE-small is MIT-licensed. Source URLs, revisions and downloaded-file hashes are saved with the results.

The repository and explorer are public; the outreach email remains an unsent local draft.

## Exploratory follow-up

[FOLLOWUP.md](FOLLOWUP.md) checks calibration-bin sensitivity and separates probability calibration from confidence ordering using an explicitly defined, error-rate-normalized AURC diagnostic. It was added after the original study. Run `uv run python -m stark_confidence.followup` using the saved confidence outputs. The original protocol and results are unchanged.

## Lexical and hybrid retrieval controls

[RETRIEVAL_CONTROLS.md](RETRIEVAL_CONTROLS.md) adds full-text and matched-context BM25 plus fixed rank fusion. The strongest recall point estimate is full-text fusion: human Recall@20 is 45.65%, versus 35.58% for the original dense baseline. BM25 has the highest observed top-1 accuracy, with wide uncertainty on the human comparisons. These controls and their later full-context addendum are exploratory. The confidence calibration shift remains. Reproduction commands and every paired comparison are in the report; raw outputs are under `results/retrieval-extension/`.

## Type-routing application

The interactive lab reorders twenty saved candidates using a frozen explicit-answer-type rule. On the already inspected 98 questions, first-answer correctness changes from 21 to 24, with three fixes and no regressions. All candidates remain. This is exploratory replay, not unseen-test evidence. See [extension findings](TYPE_ROUTING_FINDINGS.md) and [protocol](TYPE_ROUTING_PROTOCOL.md).

## Prospective routing pilot, 30 November 2026

The unchanged router was evaluated on 512 previously unused synthetic training queries selected before scoring. Typed fusion changes first-answer correctness from 75 to 79, with four fixes and no regressions. Its first-answer comparison against full-text BM25 and typed BM25 remains uncertain. The small number of changed outcomes and a post-hoc exact paired check are reported alongside the registered bootstrap interval.

The website now includes a review queue: inspect saved rankings and source excerpts, record a personal decision, and export a packet bound to the source revision. These decisions do not change study totals. The original 98 human questions remain an exploratory replay, and new human evaluation remains unrun.

See [the pilot findings](experiments/type-routing-v2/FINDINGS.md), [registered protocol](experiments/type-routing-v2/PROTOCOL.md), [run history](experiments/type-routing-v2/AMENDMENTS.md), and [reproduction and validation notes](experiments/type-routing-v2/README.md). All original scientific files and seals are preserved. This upgrade did not send outreach.
