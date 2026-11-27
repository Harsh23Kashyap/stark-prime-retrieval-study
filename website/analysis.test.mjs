import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  calibrationBins,
  selectionCurve,
  thresholdStats,
  recallChanges,
} from "./analysis.mjs";

test("selection includes tied scores together and matches threshold replay", () => {
  const rows = [
    { confidence: 0.8, correct: true },
    { confidence: 0.8, correct: false },
    { confidence: 0.2, correct: true },
    { confidence: 0, correct: false },
  ];
  const points = selectionCurve(rows);
  assert.deepEqual(
    points.map((point) => point.accepted),
    [2, 3, 4],
  );
  for (const point of points) {
    assert.deepEqual(thresholdStats(rows, point.threshold), {
      accepted: point.accepted,
      correct: point.correct,
      coverage: point.coverage,
      accuracy: point.accuracy,
    });
  }
  assert.equal(thresholdStats(rows, 0.81).accuracy, null);
  assert.equal(thresholdStats(rows, 0).accepted, 4);
});

test("calibration bins include 0, internal boundaries, and 1 exactly once", () => {
  const rows = [
    { confidence: 0, correct: false },
    { confidence: 0.1, correct: true },
    { confidence: 1, correct: true },
  ];
  const bins = calibrationBins(rows);
  assert.equal(bins[0].count, 1);
  assert.equal(bins[1].confidence, 0.1);
  assert.equal(bins[9].accuracy, 1);
  assert.equal(bins[2].accuracy, null);
  assert.equal(
    bins.reduce((sum, bin) => sum + bin.count, 0),
    3,
  );
});

test("diagnostic plots agree with saved study summaries for every method", () => {
  const data = JSON.parse(
    readFileSync(new URL("./dist/research-data.json", import.meta.url)),
  );
  for (const method of data.methods) {
    const rows = data.cases.map((item) => item.methods[method.id]);
    const bins = calibrationBins(rows);
    const ece =
      bins.reduce(
        (sum, bin) =>
          sum +
          bin.count * Math.abs((bin.accuracy ?? 0) - (bin.confidence ?? 0)),
        0,
      ) / rows.length;
    assert.ok(
      Math.abs(ece - data.summary[method.id].confidence.human.ece10) < 1e-12,
    );
    const curve = selectionCurve(rows);
    assert.equal(
      curve.at(-1).accuracy,
      data.summary[method.id].retrieval.human.hit1,
    );
    const changes = recallChanges(data.cases, method.id);
    const gain =
      changes.reduce((sum, row) => sum + row.change, 0) / changes.length;
    assert.ok(
      Math.abs(
        gain -
          (data.summary[method.id].retrieval.human.recall20 -
            data.summary.dense.retrieval.human.recall20),
      ) < 1e-12,
    );
  }
  const changes = recallChanges(data.cases, "rrf_full");
  assert.equal(changes.filter((row) => row.change > 0).length, 18);
  assert.equal(changes.filter((row) => row.change < 0).length, 9);
});
