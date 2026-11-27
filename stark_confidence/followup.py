"""Exploratory diagnostics added after the registered study was completed."""

import json
from pathlib import Path

import numpy as np

from .data import write_json
from .metrics import calibration_bins, risk_curve


def ranking_gain(y, confidence):
    y = np.asarray(y)
    error = float(1 - y.mean())
    ideal = np.sort(y)[::-1]
    oracle = float(np.mean(np.cumsum(1 - ideal) / np.arange(1, len(y) + 1)))
    area = risk_curve(y, confidence)[2]
    denominator = error - oracle
    return (error - area) / denominator if denominator > 1e-12 else None


def bin_error(y, probabilities, bins):
    return sum(
        b["count"] * abs(b["accuracy"] - b["confidence"])
        for b in calibration_bins(y, probabilities, bins)
        if b["count"]
    ) / len(y)


def main():
    root = Path.cwd()
    rows = [
        json.loads(line) for line in (root / "results/confidence.jsonl").read_text().splitlines()
    ]
    data = {}
    for split in ["test", "human"]:
        subset = [r for r in rows if r["split"] == split]
        data[split] = {
            "y": np.array([r["correct"] for r in subset]),
            "raw": np.array([r["confidence"]["raw_cosine"] for r in subset]),
            "margin": np.array([r["confidence"]["score_margin_logistic"] for r in subset]),
        }
    result = {
        "status": "Exploratory; added after seeing the original evaluation results.",
        "definition": "(error rate - observed AURC)/(error rate - label-oracle AURC)",
        "interpretation": "0=random-order expectation, 1=perfect label order; negative=worse than random.",
        "oracle": "Per-query acceptance in perfect correctness order; diagnostic only.",
        "resamples": 2000,
        "seed": 73,
        "sets": {},
    }
    for split, d in data.items():
        y = d["y"]
        result["sets"][split] = {
            "n": len(y),
            "accuracy": float(y.mean()),
            "mean_predicted_correctness": float(d["margin"].mean()),
            "raw_ranking_gain": ranking_gain(y, d["raw"]),
            "margin_ranking_gain": ranking_gain(y, d["margin"]),
            "ece_sensitivity": {str(b): bin_error(y, d["margin"], b) for b in [5, 10, 15, 20]},
        }
    samples = []
    rng = np.random.default_rng(73)
    for replicate in range(2000):
        draws = {}
        for split, d in data.items():
            indices = rng.integers(0, len(d["y"]), len(d["y"]))
            y, raw, margin = d["y"][indices], d["raw"][indices], d["margin"][indices]
            a, b = ranking_gain(y, raw), ranking_gain(y, margin)
            draws[split] = {
                "raw_gain": a,
                "margin_gain": b,
                "margin_minus_raw": b - a if a is not None and b is not None else None,
                "ece": {str(k): bin_error(y, margin, k) for k in [5, 10, 15, 20]},
            }
        samples.append({"replicate": replicate, **draws})
    for split in data:
        result["sets"][split]["margin_minus_raw_ci95"] = np.quantile(
            [
                r[split]["margin_minus_raw"]
                for r in samples
                if r[split]["margin_minus_raw"] is not None
            ],
            [0.025, 0.975],
        ).tolist()
    result["human_minus_synthetic"] = {
        "margin_gain_ci95": np.quantile(
            [
                r["human"]["margin_gain"] - r["test"]["margin_gain"]
                for r in samples
                if r["human"]["margin_gain"] is not None and r["test"]["margin_gain"] is not None
            ],
            [0.025, 0.975],
        ).tolist(),
        "ece_ci95_by_bins": {
            str(k): np.quantile(
                [r["human"]["ece"][str(k)] - r["test"]["ece"][str(k)] for r in samples],
                [0.025, 0.975],
            ).tolist()
            for k in [5, 10, 15, 20]
        },
    }
    write_json(root / "results/followup-summary.json", result)
    with (root / "results/followup-bootstrap.jsonl").open("w") as out:
        for sample in samples:
            out.write(json.dumps(sample) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
