# Prospective routing pilot

This directory adds one registered transfer check and preserves the original study. Start with [FINDINGS.md](FINDINGS.md), then [PROTOCOL.md](PROTOCOL.md) for the pre-run decisions. The protocol retains its UNRUN registration state; the evaluated state and independent validation are separate dated artifacts.

Registration commit: `82895aa`. Cohort and initial implementation: `260b28d`. Corrected pre-scoring implementation: `c7be3aa`. Attempt 01 stopped at the preservation gate; [AMENDMENTS.md](AMENDMENTS.md) and `runs/01/results/first-run.log` retain that failure. The original 150 tracked research/configuration files in `baseline-seal.json` remain unchanged.

## Reproduce and validate

From the repository root, using the project's locked Python 3.11 environment:

```sh
uv sync --locked
PYTHONPATH=. .venv/bin/python experiments/type-routing-v2/run.py run
.venv/bin/python experiments/type-routing-v2/validate.py
node --test website/analysis.test.mjs website/review-model.test.mjs
python3 website/verify_review.py
python3 website/build.py
```

The science command requires the pinned original corpus and cached document vectors, as described in the original study. It encodes only the new cohort, uses its own query cache and refuses to overwrite completed primary results. The distributed completed run should be validated rather than rerun in place. For a genuinely new reproduction, use a separate checkout/run directory and preserve this run. Do not delete the original seals to make a command pass.

`validate.py` independently recomputes the cohort, rank-fusion algebra, stable routing, metrics, paired intervals and preservation hashes. Its deliberate corruption checks must fail on changed rank order, scores or membership. It does not independently regenerate embeddings or substitute a second BM25 implementation.

`website/export_review.py` rebuilds the application data and source excerpts when the licensed corpus is present. Its generated files are committed, so the ordinary website build and public export verifier need only Python's standard library. The website build does not rerun science.

## Application and evidence

The review queue combines the original 98 known human questions with the 512 prospective synthetic queries. A saved personal review cites a candidate, records an order/next action and a note, and exports the original and reviewed IDs with source hashes. Manual choices never enter scientific totals. A stale or malformed stored review is preserved as unsupported data rather than silently rewritten.

The new rank diagram connects candidate IDs between two orders; it does not invent biomedical graph relations. Narrow views use readable candidate lists and a focusable full-rank table. Source excerpts lead with substantive descriptions. The original exploratory routing and five-method explorer remain available.

Native QA reports and first failures are in `qa/`; their incomplete checks remain explicit. A development-only browser harness exists in the implementation chat's workspace and is excluded from the published application. No spoken screen-reader certification or measured review-time benefit follows from an axe pass.

Further genuinely new human evaluation, learned extraction, relational checks and review-utility studies remain unrun. Codex implemented and executed this work. No outreach email was sent by this upgrade.
