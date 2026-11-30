export const decisions = [
  "Keep original",
  "Use typed order",
  "Inspect further",
];
export const types = ["gene/protein", "drug", "disease", "pathway"];

export function ordered(candidates, target) {
  return target
    ? candidates
        .filter((c) => c.type === target)
        .concat(candidates.filter((c) => c.type !== target))
    : [...candidates];
}

export function reviewKey(source, id) {
  return `${source}:${id}`;
}

export function readNotes(raw, known) {
  if (!raw) return {};
  const value = JSON.parse(raw);
  if (value.schema !== 1 || !value.records || Array.isArray(value.records))
    throw Error("Unsupported local review data");
  for (const [key, record] of Object.entries(value.records)) {
    const item = known.get(key);
    if (
      !item ||
      !decisions.includes(record.decision) ||
      typeof record.note !== "string" ||
      record.note.length > 2000 ||
      !["auto", ...types].includes(record.override) ||
      !item.before.some((c) => c.id === record.candidateId) ||
      (item.sourceSha && record.sourceSha !== item.sourceSha)
    )
      throw Error("Local review data does not match this study");
  }
  return value.records;
}

export function packet(records, cases, provenance, timestamp) {
  return {
    schema: "stark-review-packet/v1",
    created: timestamp,
    scope:
      "Personal benchmark review decisions; excluded from scientific metrics and not clinical advice",
    provenance,
    reviews: Object.entries(records).map(([key, record]) => {
      const item = cases.get(key);
      if (!item) throw Error("Unknown query in review packet");
      const target = record.override === "auto" ? item.target : record.override;
      return {
        key,
        cohort: item.source,
        queryId: item.id,
        query: item.query,
        ...record,
        inferredType: item.target,
        effectiveType: target,
        originalCandidateIds: item.before.map((c) => c.id),
        reviewedCandidateIds: ordered(item.before, target).map((c) => c.id),
        releasedGoldIds: item.goldIds,
      };
    }),
  };
}
