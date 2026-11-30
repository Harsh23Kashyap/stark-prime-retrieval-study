import assert from "node:assert/strict";
import test from "node:test";
import { ordered, packet, readNotes } from "./review-model.mjs";

const item = {
  source: "human",
  id: 40,
  query: "Which protein?",
  target: "gene/protein",
  goldIds: [2],
  before: [
    { id: 1, type: "disease", score: 0.4 },
    { id: 2, type: "gene/protein", score: 0.3 },
    { id: 3, type: "gene/protein", score: 0.2 },
  ],
};
const cases = new Map([["human:40", item]]);
const record = {
  decision: "Inspect further",
  note: "Check the relation, not only the type.",
  override: "auto",
  candidateId: 2,
};

test("routing preserves source scores, stable tier order, and abstention identity", () => {
  assert.deepEqual(ordered(item.before, item.target), [
    item.before[1],
    item.before[2],
    item.before[0],
  ]);
  assert.deepEqual(ordered(item.before, null), item.before);
  assert.equal(item.before[0].id, 1);
});
test("saved notes reject stale query identity, unsupported choices, and invalid cited candidates", () => {
  const data = { schema: 1, records: { "human:40": record } };
  assert.deepEqual(readNotes(JSON.stringify(data), cases), data.records);
  for (const patch of [
    { candidateId: 999 },
    { decision: "Automatically accept" },
    { override: "unknown" },
    { note: "a".repeat(2001) },
  ]) {
    assert.throws(() =>
      readNotes(
        JSON.stringify({
          schema: 1,
          records: { "human:40": { ...record, ...patch } },
        }),
        cases,
      ),
    );
  }
  assert.throws(() =>
    readNotes(
      JSON.stringify({ schema: 1, records: { "human:41": record } }),
      cases,
    ),
  );
  assert.throws(() => readNotes("{broken", cases));
});
test("portable review packet distinguishes manual preview from frozen inference and retains provenance", () => {
  const source = { rawHash: "abc" };
  const result = packet(
    { "human:40": { ...record, override: "disease" } },
    cases,
    source,
    "2026-11-30T00:00:00Z",
  );
  assert.equal(result.schema, "stark-review-packet/v1");
  assert.deepEqual(result.provenance, source);
  assert.deepEqual(result.reviews[0].reviewedCandidateIds, [1, 2, 3]);
  assert.equal(result.reviews[0].inferredType, "gene/protein");
  assert.equal(result.reviews[0].effectiveType, "disease");
  assert.deepEqual(result.reviews[0].releasedGoldIds, [2]);
  assert.match(result.scope, /excluded from scientific metrics/);
  assert.equal(packet({}, cases, source, "now").reviews.length, 0);
});

test("a review tied to another raw source revision is preserved as unsupported data", () => {
  const versionedCases = new Map([
    ["human:40", { ...item, sourceSha: "current" }],
  ]);
  assert.throws(() =>
    readNotes(
      JSON.stringify({
        schema: 1,
        records: { "human:40": { ...record, sourceSha: "old" } },
      }),
      versionedCases,
    ),
  );
  assert.deepEqual(
    readNotes(
      JSON.stringify({
        schema: 1,
        records: { "human:40": { ...record, sourceSha: "current" } },
      }),
      versionedCases,
    )["human:40"].sourceSha,
    "current",
  );
});
