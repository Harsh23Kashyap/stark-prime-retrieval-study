import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

root = Path(__file__).resolve().parents[1]
out = root / "results/retrieval-extension"
summary = json.loads((out / "summary.json").read_text())
full = json.loads((out / "rrf_full-summary.json").read_text())
methods = {**summary["methods"], "rrf_full": full}
labels = {
    "dense": "Dense BGE",
    "bm25_span": "BM25 512-token span",
    "bm25_full": "BM25 full text",
    "rrf": "Fusion with span BM25",
    "rrf_full": "Fusion with full BM25",
}
order = ["dense", "bm25_span", "bm25_full", "rrf", "rrf_full"]
lines = [
    "# Stronger retrieval controls on STaRK-Prime",
    "",
    "This exploratory extension adds lexical and fixed rank-fusion controls to the original confidence study. "
    "All methods use the same 129,375 candidates and the original 2,000 training, 2,241 validation, "
    "2,801 synthetic test and 98 human queries. Confidence is fitted separately for each retriever using training labels only.",
    "",
    "| Retriever | Synthetic Hit@1 | Human Hit@1 | Synthetic Recall@20 | Human Recall@20 |",
    "|---|---:|---:|---:|---:|",
]
for name in order:
    r = methods[name]["retrieval"]
    lines.append(
        f"| {labels[name]} | {r['test']['hit1']:.2%} | {r['human']['hit1']:.2%} | "
        f"{r['test']['recall20']:.2%} | {r['human']['recall20']:.2%} |"
    )
lines += [
    "",
    "## What changed",
    "",
    "Full-text fusion raises human Recall@20 from 0.3558 to 0.4565 relative to dense retrieval: "
    "+0.1008, with an exploratory paired 95% interval of 0.0280 to 0.1774. On synthetic test "
    "queries, the difference is +0.0563 (0.0456 to 0.0673). The method combines existing ranks; "
    "it is not a new retrieval algorithm.",
    "",
    "Full-text BM25 has the highest observed top-1 accuracy. On the human set it gets 22 "
    "queries correct, versus 21 for full-text fusion and 17 for dense retrieval. The one-query "
    "difference between BM25 and fusion is not established as a systematic top-1 advantage: "
    "the paired fusion-minus-BM25 interval is -0.0816 to 0.0510.",
    "",
    "Full-text fusion versus full-text BM25 improves synthetic Recall@20 by 0.0511 "
    "(0.0402 to 0.0619). On human queries the difference is 0.0333 "
    "(-0.0043 to 0.0731), so improvement over BM25 alone remains uncertain there.",
    "",
    "The context control matters: full-text BM25 versus its 512-token span raises "
    "human Recall@20 by 0.0484 (0.0117 to 0.0969). The span control preserves the exact "
    "original source prefix with tokenizer offsets. It does not decode WordPieces "
    "and accidentally change lexical punctuation.",
    "",
    "## Does the confidence observation survive?",
    "",
    "| Retriever | Test ECE10 | Human ECE10 | Mean human predicted correctness | Human Hit@1 |",
    "|---|---:|---:|---:|---:|",
]
for name in order:
    c = methods[name]["confidence"]["score_margin_logistic"]
    lines.append(
        f"| {labels[name]} | {c['test']['ece10']:.4f} | {c['human']['ece10']:.4f} | "
        f"{c['human']['mean_confidence']:.2%} | {methods[name]['retrieval']['human']['hit1']:.2%} |"
    )
lines += [
    "",
    "The observed calibration error is higher on human queries for all five variants. "
    "For full-text fusion, mean predicted correctness is 11.96%, while observed correctness "
    "is 21.43%. The pattern therefore remains in these stronger controls, although this is "
    "not an independent confirmation: the controls were added after the original results "
    "and the same small human set is reused.",
    "",
    "None of the score+margin models found a validation threshold meeting 20% or 50% "
    "error with at least 30 accepted queries. Better candidate coverage has not produced "
    "a qualifying abstention operating point. Brier scores across retrievers also reflect "
    "different correctness rates; do not use them alone to rank retrieval quality.",
    "",
    "## Concrete changes on human queries",
    "",
    "Full-text fusion corrects five dense top-1 errors and regresses one (net +4). "
    "Examples include retrieving RBPMS instead of the function entity “transcription "
    "coactivator activity” for a gene question, and Bunazosin instead of an adrenergic "
    "receptor-activity entity for a drug question. Its regression returns a disease "
    "entity for a question asking for an associated protein. These examples motivate "
    "testing answer-type consistency; they do not prove the cause of all errors.",
    "",
    "## Reproduction and limits",
    "",
    "Run `uv run python -m stark_confidence.retrieval_extension`, then "
    "`uv run python -m stark_confidence.context_fusion`, then "
    "`uv run python scripts/report_retrieval_controls.py` after the original reproduction. "
    "The first command requires the original vector cache and rankings. Full-context "
    "fusion is documented separately because it was added after inspecting the first controls. "
    "The decoded-span pilot and its correction are recorded; final comparisons use "
    "exact source prefixes. No original study output was changed.",
    "",
    "All intervals use 2,000 paired query resamples, seed 91. They are exploratory, "
    "unadjusted for multiple comparisons, and conditional on these queries and models. "
    "The 98 human queries are curated and entity-anchored. All representations omit "
    "explicit graph traversal. There is no novelty, clinical or production-reliability claim.",
    "",
    "Methods: [BM25S](https://bm25s.github.io/), Lucene formulation with k1=1.5 and b=0.75, "
    "English stopwords and no stemming; [Cormack, Clarke and Büttcher, SIGIR 2009]"
    "(https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf), equal-weight RRF with constant 60 "
    "and depth 100 from each source. Fusion evaluates the union, not an unrestricted new search.",
    "",
]
text = "\n".join(lines)
(root / "RETRIEVAL_CONTROLS.md").write_text(text)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), layout="constrained")
x = np.arange(len(order))
short = ["Dense", "BM25\nspan", "BM25\nfull", "Fusion\nspan", "Fusion\nfull"]
for ax, split in zip(axes, ["test", "human"]):
    for offset, metric, label in [
        (-0.18, "hit1", "Top-1 accuracy"),
        (0.18, "recall20", "Recall@20"),
    ]:
        ax.bar(
            x + offset, [methods[m]["retrieval"][split][metric] for m in order], 0.36, label=label
        )
    ax.set_xticks(x, short)
    ax.set_ylim(0, 0.6)
    ax.set_ylabel("Fraction")
    ax.set_title("Synthetic test (n=2,801)" if split == "test" else "Human queries (n=98)")
    ax.legend(fontsize=9, loc="upper left")
fig.savefig(out / "retrieval-controls.png", dpi=180)
fig.savefig(out / "retrieval-controls.svg")
plt.close(fig)
print("Wrote RETRIEVAL_CONTROLS.md and comparison figures.")
