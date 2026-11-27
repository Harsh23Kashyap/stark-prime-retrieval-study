export function thresholdStats(rows, threshold) {
  const accepted = rows.filter((row) => row.confidence >= threshold);
  const correct = accepted.filter((row) => row.correct).length;
  return {
    accepted: accepted.length,
    correct,
    coverage: accepted.length / rows.length,
    accuracy: accepted.length ? correct / accepted.length : null,
  };
}

export function selectionCurve(rows) {
  const sorted = [...rows].sort((a, b) => b.confidence - a.confidence);
  const points = [];
  let correct = 0;
  for (let index = 0; index < sorted.length; index++) {
    correct += Number(sorted[index].correct);
    // A threshold cannot split answers with the same confidence.
    if (sorted[index + 1]?.confidence === sorted[index].confidence) continue;
    points.push({
      threshold: sorted[index].confidence,
      accepted: index + 1,
      correct,
      coverage: (index + 1) / sorted.length,
      accuracy: correct / (index + 1),
    });
  }
  return points;
}

export function calibrationBins(rows, count = 10) {
  return Array.from({ length: count }, (_, index) => {
    const members = rows.filter(
      (row) =>
        Math.min(Math.floor(row.confidence * count), count - 1) === index,
    );
    return {
      lower: index / count,
      upper: (index + 1) / count,
      count: members.length,
      confidence: members.length
        ? members.reduce((sum, row) => sum + row.confidence, 0) / members.length
        : null,
      accuracy: members.length
        ? members.filter((row) => row.correct).length / members.length
        : null,
    };
  });
}

export function recallChanges(cases, method) {
  return cases
    .map((item) => ({
      id: item.id,
      query: item.query,
      change: item.methods[method].recall20 - item.methods.dense.recall20,
    }))
    .sort((a, b) => a.change - b.change || a.id - b.id);
}
