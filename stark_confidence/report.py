import json
from pathlib import Path

from .data import MODEL, MODEL_REVISION, document, write_json


def report(root, records, summary, nodes):
    root = Path(root)
    results = root / "results"
    counts = summary["counts"]
    candidate_count = json.loads((results / "retrieval-timing.json").read_text())["candidate_count"]
    scope = (
        "all 129,375 candidate entities"
        if candidate_count == 129375
        else f"a smoke subset of {candidate_count} candidates; these are not benchmark results"
    )
    lines = [
        "# Confidence transfer on STaRK-Prime",
        "",
        "This experiment asks whether confidence fitted to synthetic retrieval queries transfers "
        "to the released human-written queries. It uses a text-only BGE-small retriever over "
        f"{scope}. It does not reproduce the paper’s retriever scores.",
        "",
        f"Training: {counts['train']} synthetic queries. Validation: {counts['val']}. "
        f"Synthetic test: {counts['test']}. Human evaluation: {counts['human']}.",
        "",
        "| Query set | Hit@1 | Hit@5 | Recall@20 | MRR@20 |",
        "|---|---:|---:|---:|---:|",
    ]
    for split in ["test", "human"]:
        r = summary["retrieval"][split]
        lines.append(
            f"| {split} | {r['hit1']:.4f} | {r['hit5']:.4f} | "
            f"{r['recall20']:.4f} | {r['mrr20']:.4f} |"
        )
    lines += [
        "",
        "| Confidence method | Test Brier | Human Brier | Test AURC | Human AURC |",
        "|---|---:|---:|---:|---:|",
    ]
    for method, r in summary["methods"].items():

        def brier(split):
            return f"{r[split]['brier']:.4f}" if "brier" in r[split] else "not a probability"

        lines.append(
            f"| {method} | {brier('test')} | {brier('human')} | "
            f"{r['test']['aurc']:.4f} | {r['human']['aurc']:.4f} |"
        )
    lines += [
        "",
        "Lower Brier and AURC are better. Raw cosine is used only to rank confidence. "
        "Tied confidence groups are accepted together; AURC uses right-endpoint step "
        "integration. A constant confidence therefore has AURC equal to the error rate.",
        "",
        "## Transfer estimates",
        "",
    ]
    for method, r in summary["methods"].items():
        estimates = []
        for metric, interval in r["human_minus_synthetic"].items():
            low, high = interval["ci95"]
            estimates.append(
                f"{metric}: {interval['estimate']:+.4f} (95% interval {low:+.4f} to {high:+.4f})"
            )
        lines.append(f"- {method}: " + "; ".join(estimates) + ".")
    lines += [
        "",
        f"Intervals use {summary['bootstrap_resamples']:,} independent query bootstrap resamples per set, conditional "
        "on the fitted model. They exclude training uncertainty. These curated human queries "
        "are a small, entity-anchored sample, not production traffic.",
        "",
        "## Validation-selected abstention",
        "",
        "| Method | Validation error target | Threshold | Test accepted/error | Human accepted/error |",
        "|---|---:|---:|---|---|",
    ]
    for method, r in summary["methods"].items():
        for target, threshold in summary["thresholds"][method].items():
            entries = []
            for split in ["test", "human"]:
                o = r[split]["operating_points"][target]
                error = f"{o['error_rate']:.4f}" if o["error_rate"] is not None else "undefined"
                entries.append(f"{o['accepted']}/{counts[split]}, error {error}")
            t = f"{threshold:.6f}" if threshold is not None else "none qualified"
            lines.append(f"| {method} | {target} | {t} | {entries[0]} | {entries[1]} |")
    lines += [
        "",
        "Thresholds were fixed using validation queries only. Their targets describe "
        "empirical validation errors, not guaranteed test risks. Zero accepted queries "
        "have undefined error.",
        "",
        "## Limits and reproduction",
        "",
        "The baseline omits explicit graph edges and truncates inputs to 512 tokens. "
        "Gold labels may be incomplete or noisy. Brier differences can partly reflect "
        "different correctness rates; read them with the retrieval table and curves. "
        "This study does not establish novelty, production reliability or clinical correctness.",
        "",
        f"Model: `{MODEL}` at `{MODEL_REVISION}`. Run "
        "`uv sync --locked` then `uv run python -m stark_confidence reproduce`. "
        "The protocol, source notes, per-query outputs, fitted coefficients and bootstrap "
        "deltas are included. Codex implemented and ran the experiment.",
        "",
    ]
    for name in ["documents", "queries"]:
        path = root / f"cache/full/{name}.progress.json"
        if path.exists():
            state = json.loads(path.read_text())
            lines += [
                f"{name.capitalize()}: {state['completed']} encoded in "
                f"{state['seconds']:.1f}s; {state['truncated']} "
                f"({state['truncated'] / state['total']:.2%}) exceeded 512 tokens.",
                "",
            ]
    (root / "REPORT.md").write_text("\n".join(lines))
    confidences = [
        json.loads(line) for line in (results / "confidence.jsonl").read_text().splitlines()
    ]
    by_key = {(r["query_set"], r["query_id"]): r for r in confidences}
    method = (
        "score_margin_logistic" if "score_margin_logistic" in summary["methods"] else "raw_cosine"
    )
    mistakes = [r for r in records if r["split"] == "human" and r["hit1"] == 0]
    mistakes.sort(
        key=lambda r: (
            -by_key[(r["query_set"], r["query_id"])]["confidence"][method],
            r["query_id"],
        )
    )
    cases = []
    for r in mistakes[:5]:
        predicted = r["ranked_ids"][0]
        cases.append(
            {
                "query_id": r["query_id"],
                "query": r["query"],
                "gold_ids": r["answer_ids"],
                "predicted_id": predicted,
                "predicted_name": nodes[predicted]["name"],
                "predicted_type": nodes[predicted]["type"],
                "confidence": by_key[(r["query_set"], r["query_id"])]["confidence"][method],
                "confidence_method": method,
                "predicted_document": document(nodes[predicted]),
                "gold_examples": [
                    {
                        "id": g,
                        "name": nodes[g]["name"],
                        "type": nodes[g]["type"],
                        "document": document(nodes[g]),
                    }
                    for g in r["answer_ids"][:3]
                ],
            }
        )
    write_json(results / "human-error-cases.json", cases)
    return cases
