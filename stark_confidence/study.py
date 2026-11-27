import hashlib
import json
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .data import write_json
from .metrics import (
    calibration_bins,
    choose_threshold,
    confidence_metrics,
    operating_point,
    retrieval_metrics,
    risk_curve,
    topk,
)

PROBABILITIES = ["constant", "score_logistic", "score_margin_logistic"]


def select_queries(rows):
    train = [r for r in rows if r["split"] == "train"]
    rng = np.random.default_rng(42)
    selected = set(rng.choice(len(train), min(2000, len(train)), replace=False).tolist())
    train_keys = {(r["query_set"], r["query_id"]) for i, r in enumerate(train) if i in selected}
    return [
        r for r in rows if r["split"] != "train" or (r["query_set"], r["query_id"]) in train_keys
    ]


def retrieve(root, docs, queries, ids, rows, batch_size=32):
    path = Path(root) / "results/rankings.jsonl"
    done = []
    cache = Path(root) / "cache/full/manifest.json"
    signature = hashlib.sha256(json.dumps(rows, sort_keys=True).encode())
    if cache.exists():
        signature.update(cache.read_bytes())
    signature.update(Path(__file__).with_name("metrics.py").read_bytes())
    signature.update(str(tuple(docs.shape)).encode())
    fingerprint = signature.hexdigest()
    stamp = path.with_suffix(".fingerprint")
    if path.exists() and (not stamp.exists() or stamp.read_text() != fingerprint):
        raise ValueError(
            "Retrieval inputs changed; archive results/rankings.jsonl before rerunning"
        )
    stamp.write_text(fingerprint)
    if path.exists():
        with path.open() as source:
            for line in source:
                try:
                    done.append(json.loads(line))
                except json.JSONDecodeError:
                    break
        assert [(r["query_set"], r["query_id"]) for r in done] == [
            (r["query_set"], r["query_id"]) for r in rows[: len(done)]
        ]
        # A crash can leave one partial final line; retain only complete records.
        with path.open("w") as out:
            for row in done:
                out.write(json.dumps(row) + "\n")
    before = time.monotonic()
    with path.open("a") as out:
        for start in range(len(done), len(rows), batch_size):
            scores = np.asarray(queries[start : start + batch_size]) @ np.asarray(docs).T
            for offset, score in enumerate(scores):
                row = rows[start + offset]
                indices = topk(score, ids)
                values = score[indices]
                result = {
                    **row,
                    "ranked_ids": ids[indices].tolist(),
                    "scores": values.astype(float).tolist(),
                    "score": float(values[0]),
                    "margin": float(values[0] - values[1]),
                    **retrieval_metrics(ids[indices], row["answer_ids"]),
                }
                done.append(result)
                out.write(json.dumps(result, allow_nan=False) + "\n")
            out.flush()
            print(f"Retrieval: {len(done)}/{len(rows)}", flush=True)
    write_json(
        Path(root) / "results/retrieval-timing.json",
        {
            "this_invocation_seconds": time.monotonic() - before,
            "query_count": len(rows),
            "candidate_count": len(ids),
            "batch_size": batch_size,
        },
    )
    return done


def fit_confidence(records):
    train = [r for r in records if r["split"] == "train"]
    assert train and all(r["query_set"] == "synthetic" for r in train)
    x = np.array([[r["score"], r["margin"]] for r in records])
    mask = np.array([r["split"] == "train" for r in records])
    y = np.array([r["hit1"] for r in records])
    methods = {"constant": np.full(len(records), y[mask].mean()), "raw_cosine": x[:, 0]}
    models = {}
    for name, columns in [("score_logistic", 1), ("score_margin_logistic", 2)]:
        if len(np.unique(y[mask])) < 2:
            models[name] = {"available": False, "reason": "Training labels have only one class"}
            continue
        model = make_pipeline(StandardScaler(), LogisticRegression(C=1, random_state=42))
        model.fit(x[mask, :columns], y[mask])
        methods[name] = model.predict_proba(x[:, :columns])[:, 1]
        scale, lr = model.steps[0][1], model.steps[1][1]
        models[name] = {
            "available": True,
            "mean": scale.mean_.tolist(),
            "scale": scale.scale_.tolist(),
            "coefficient": lr.coef_.tolist(),
            "intercept": lr.intercept_.tolist(),
            "classes": lr.classes_.tolist(),
        }
    return y, methods, models


def bootstrap(y_synthetic, c_synthetic, y_human, c_human, probability, n=2000):
    rng = np.random.default_rng(42)
    samples = []
    for _ in range(n):
        a = rng.integers(0, len(y_synthetic), len(y_synthetic))
        b = rng.integers(0, len(y_human), len(y_human))
        first = confidence_metrics(y_synthetic[a], c_synthetic[a], probability)
        second = confidence_metrics(y_human[b], c_human[b], probability)
        samples.append({k: second[k] - first[k] for k in first})
    intervals = {
        k: np.quantile([s[k] for s in samples], [0.025, 0.975]).tolist() for k in samples[0]
    }
    return intervals, samples


def analyze(root, records, resamples=2000):
    root = Path(root)
    y, confidence, models = fit_confidence(records)
    mask = {
        s: np.array([r["split"] == s for r in records]) for s in ["train", "val", "test", "human"]
    }
    thresholds = {}
    for name, values in confidence.items():
        thresholds[name] = {
            str(target): choose_threshold(y[mask["val"]], values[mask["val"]], target)
            for target in [0.2, 0.5]
        }
    summary = {
        "counts": {s: int(m.sum()) for s, m in mask.items()},
        "methods": {},
        "retrieval": {},
        "thresholds": thresholds,
        "models": models,
        "bootstrap_resamples": resamples,
    }
    bootstrap_rows = []
    for split in ["val", "test", "human"]:
        m = mask[split]
        summary["retrieval"][split] = {
            metric: float(np.mean([r[metric] for r in records if r["split"] == split]))
            for metric in ["hit1", "hit5", "recall20", "mrr20"]
        }
    for name, values in confidence.items():
        probability = name in PROBABILITIES
        results = {}
        for split in ["val", "test", "human"]:
            m = mask[split]
            metrics = confidence_metrics(y[m], values[m], probability)
            coverage, risk, _ = risk_curve(y[m], values[m])
            results[split] = {
                **metrics,
                "curve": {"coverage": coverage.tolist(), "risk": risk.tolist()},
                "operating_points": {
                    t: operating_point(y[m], values[m], cutoff)
                    for t, cutoff in thresholds[name].items()
                },
            }
            if probability:
                results[split]["calibration_bins"] = calibration_bins(y[m], values[m])
        intervals, samples = bootstrap(
            y[mask["test"]],
            values[mask["test"]],
            y[mask["human"]],
            values[mask["human"]],
            probability,
            n=resamples,
        )
        results["human_minus_synthetic"] = {
            k: {"estimate": results["human"][k] - results["test"][k], "ci95": bounds}
            for k, bounds in intervals.items()
        }
        bootstrap_rows.extend(
            {"method": name, "replicate": i, **sample} for i, sample in enumerate(samples)
        )
        summary["methods"][name] = results
    write_json(root / "results/summary.json", summary)
    with (root / "results/confidence.jsonl").open("w") as out:
        for i, row in enumerate(records):
            out.write(
                json.dumps(
                    {
                        "query_set": row["query_set"],
                        "query_id": row["query_id"],
                        "split": row["split"],
                        "correct": row["hit1"],
                        "score": row["score"],
                        "margin": row["margin"],
                        "confidence": {
                            name: float(values[i]) for name, values in confidence.items()
                        },
                    }
                )
                + "\n"
            )
    with (root / "results/bootstrap.jsonl").open("w") as out:
        for row in bootstrap_rows:
            out.write(json.dumps(row) + "\n")
    plot(root, summary)
    return summary


def plot(root, summary):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    labels = {
        "constant": "Constant",
        "raw_cosine": "Cosine",
        "score_logistic": "Score calibration",
        "score_margin_logistic": "Score + margin",
    }
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, split in zip(axes, ["test", "human"]):
        ax.plot([0, 1], [0, 1], color="gray", linestyle="--", linewidth=1)
        for name in PROBABILITIES:
            if name not in summary["methods"]:
                continue
            bins = [b for b in summary["methods"][name][split]["calibration_bins"] if b["count"]]
            ax.plot(
                [b["confidence"] for b in bins],
                [b["accuracy"] for b in bins],
                "o-",
                label=labels[name],
            )
        ax.set(
            xlabel="Mean predicted correctness",
            ylabel="Observed Hit@1",
            title=f"{split} (n={summary['counts'][split]})",
            xlim=(0, 1),
            ylim=(0, 1),
        )
        ax.legend(fontsize=7)
    fig.savefig(root / "results/reliability.png", dpi=180)
    fig.savefig(root / "results/reliability.svg")
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, split in zip(axes, ["test", "human"]):
        for name, result in summary["methods"].items():
            curve = result[split]["curve"]
            accuracy = 1 - np.array(curve["risk"])
            if len(curve["coverage"]) == 1:
                ax.plot(curve["coverage"], accuracy, "o", label=labels[name])
            else:
                ax.step(curve["coverage"], accuracy, where="pre", label=labels[name])
        ax.set(
            xlabel="Coverage",
            ylabel="Accuracy among accepted queries",
            title=f"{'Synthetic test' if split == 'test' else 'Human'} (n={summary['counts'][split]:,})",
            xlim=(0, 1),
            ylim=(0, 1),
        )
        ax.legend(fontsize=7)
    fig.savefig(root / "results/coverage.png", dpi=180)
    fig.savefig(root / "results/coverage.svg")
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, metric in zip(axes, ["brier", "aurc"]):
        names = [name for name in summary["methods"] if metric in summary["methods"][name]["test"]]
        positions = np.arange(len(names))
        for shift, split in [(-0.18, "test"), (0.18, "human")]:
            ax.bar(
                positions + shift,
                [summary["methods"][name][split][metric] for name in names],
                width=0.36,
                label=split,
            )
        ax.set_xticks(positions, [labels[n].replace(" ", "\n") for n in names], fontsize=8)
        ax.set(
            ylabel=f"{'Brier score' if metric == 'brier' else 'AURC'} (lower is better)",
            title="Synthetic and human queries",
        )
        maximum = max(
            summary["methods"][name][split][metric] for name in names for split in ["test", "human"]
        )
        ax.set_ylim(0, maximum * 1.3 if metric == "brier" else 1.05)
        ax.legend(fontsize=8)
    fig.savefig(root / "results/query-shift.png", dpi=180)
    fig.savefig(root / "results/query-shift.svg")
    plt.close(fig)
