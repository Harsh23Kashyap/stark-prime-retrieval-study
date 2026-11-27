import numpy as np


def retrieval_metrics(ranked, gold):
    gold = set(gold)
    found = [i + 1 for i, node in enumerate(ranked[:20]) if int(node) in gold]
    return {
        "hit1": float(bool(found) and found[0] == 1),
        "hit5": float(bool(found) and found[0] <= 5),
        "recall20": len(found) / len(gold),
        "mrr20": 1 / found[0] if found else 0.0,
    }


def topk(scores, ids, k=20):
    scores, ids = np.asarray(scores), np.asarray(ids)
    if not np.isfinite(scores).all():
        raise ValueError("Non-finite retrieval scores")
    k = min(k, len(scores))
    cutoff = np.partition(scores, len(scores) - k)[len(scores) - k]
    indices = np.flatnonzero(scores >= cutoff)
    order = np.lexsort((ids[indices], -scores[indices]))[:k]
    return indices[order]


def calibration_bins(y, p, bins=10):
    y, p = np.asarray(y), np.asarray(p)
    indices = np.minimum((p * bins).astype(int), bins - 1)
    result = []
    for b in range(bins):
        mask = indices == b
        result.append(
            {
                "lower": b / bins,
                "upper": (b + 1) / bins,
                "count": int(mask.sum()),
                "confidence": float(p[mask].mean()) if mask.any() else None,
                "accuracy": float(y[mask].mean()) if mask.any() else None,
            }
        )
    return result


def ece(y, p):
    bins = calibration_bins(y, p)
    return sum(b["count"] * abs(b["accuracy"] - b["confidence"]) for b in bins if b["count"]) / len(
        y
    )


def risk_curve(y, confidence):
    """Accept tied confidence groups together; never use label order to resolve ties."""
    y, confidence = np.asarray(y), np.asarray(confidence)
    order = np.argsort(-confidence, kind="stable")
    score = confidence[order]
    endpoints = np.r_[np.flatnonzero(score[:-1] != score[1:]) + 1, len(score)]
    errors = np.cumsum(1 - y[order])[endpoints - 1]
    coverage = endpoints / len(y)
    risk = errors / endpoints
    area = np.sum(np.diff(np.r_[0.0, coverage]) * risk)
    return coverage, risk, float(area)


def choose_threshold(y, confidence, target, min_accepted=30):
    y, confidence = np.asarray(y), np.asarray(confidence)
    candidates = []
    for threshold in np.unique(confidence):
        accepted = confidence >= threshold
        if accepted.sum() >= min_accepted and (1 - y[accepted]).mean() <= target:
            candidates.append((int(accepted.sum()), float(threshold)))
    return min(candidates, key=lambda row: (-row[0], row[1]))[1] if candidates else None


def operating_point(y, confidence, threshold):
    if threshold is None:
        return {"accepted": 0, "coverage": 0.0, "error_rate": None}
    mask = np.asarray(confidence) >= threshold
    return {
        "accepted": int(mask.sum()),
        "coverage": float(mask.mean()),
        "error_rate": float((1 - np.asarray(y)[mask]).mean()) if mask.any() else None,
    }


def confidence_metrics(y, confidence, probability=False):
    _, _, area = risk_curve(y, confidence)
    result = {"aurc": area}
    if probability:
        result["brier"] = float(np.mean((confidence - y) ** 2))
        result["ece10"] = ece(y, confidence)
    return result
