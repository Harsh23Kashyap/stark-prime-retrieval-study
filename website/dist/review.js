import { ordered, packet, readNotes, reviewKey } from "./review-model.mjs?v=8d2c3c818a92";

const $ = (id) => document.getElementById(id);
const escape = (text) =>
  String(text).replace(
    /[&<>"']/g,
    (c) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[c],
  );
const storageKey = "stark-review-v2";
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
let data,
  selected = "human:40",
  records = {},
  blockedStorage = false;
let visibleLimit = 50,
  step = 0,
  playing = false,
  timer,
  undo;
const animations = new Set();
const drafts = new Map(),
  evidenceRequests = new Map();

function status(text) {
  $("review-status").textContent = text;
}
function current() {
  return data?.cases.get(selected);
}
function stop() {
  playing = false;
  clearTimeout(timer);
  animations.forEach((a) => a.cancel());
  animations.clear();
  const globallyPaused =
    document.documentElement.classList.contains("motion-paused");
  $("review-play").textContent =
    reduced.matches
      ? "Reduced motion: use steps"
      : globallyPaused
        ? "Motion paused: use steps"
        : step === 3
          ? "Replay explanation"
          : step
            ? "Resume explanation"
            : "Play explanation";
}
function keepDraft() {
  if (!current()) return;
  drafts.set(selected, {
    decision: $("review-decision").value,
    note: $("review-note").value,
    candidateId: Number($("review-candidate").value),
    override: $("review-type").value,
  });
}
function persist() {
  if (blockedStorage) return;
  try {
    localStorage.setItem(storageKey, JSON.stringify({ schema: 1, records }));
    $("review-storage").textContent =
      "Saved reviews stay in this browser. Export a packet to keep a portable copy.";
  } catch {
    $("review-storage").textContent =
      "Saved for this tab only. Export your packet before closing.";
  }
}
function updateSaved() {
  const count = Object.keys(records).length;
  $("review-saved-count").textContent = count
    ? `${count} saved ${count === 1 ? "review" : "reviews"}, ready to export`
    : "Your review queue is empty. Save a decision to include it in the export.";
  $("review-export").disabled = count === 0;
  $("review-remove").disabled = !records[selected];
}
function filtered() {
  const term = $("review-search").value.trim().toLowerCase();
  const filter = $("review-filter").value;
  return [...data.cases.entries()].filter(([key, item]) => {
    if (
      item.source !== $("review-cohort").value ||
      !`${item.id} ${item.query}`.toLowerCase().includes(term)
    )
      return false;
    const changed = ordered(item.before, item.target).some(
      (c, i) => c.id !== item.before[i].id,
    );
    return (
      filter === "all" ||
      (filter === "abstain" && !item.target) ||
      (filter === "changed" && changed) ||
      (filter === "reviewed" && records[key]) ||
      (filter === "unreviewed" && !records[key])
    );
  });
}
function renderList() {
  if (!data) return;
  const rows = filtered();
  $("review-count").textContent =
    `${rows.length} matching queries${rows.length > visibleLimit ? `; first ${visibleLimit} shown` : ""}`;
  $("review-query-list").innerHTML = rows.length
    ? rows
        .slice(0, visibleLimit)
        .map(
          ([key, item]) =>
            `<button data-review-query="${key}" aria-pressed="${key === selected}"><span>${item.source === "human" ? "Human" : "Synthetic"} ${item.id}${records[key] ? " · reviewed" : ""}</span><strong>${escape(item.query)}</strong><small>${item.target ? escape(item.target) : "Rule abstains"}</small></button>`,
        )
        .join("")
    : '<p>No queries match.</p><button id="review-clear-filters">Clear filters</button>';
  $("review-more").hidden = rows.length <= visibleLimit;
}
function drawBraid(item, after) {
  const positions = new Map(after.map((c, i) => [c.id, i]));
  const showGold = $("review-gold").checked;
  const gold = new Set(item.goldIds);
  const label = (c) =>
    `${c.name.length > 25 ? c.name.slice(0, 24) + "…" : c.name}${showGold && gold.has(c.id) ? " *" : ""}`;
  const left = item.before.slice(0, 5),
    right = after.slice(0, 5);
  const paths = item.before
    .map((c, i) => {
      const j = positions.get(c.id);
      if (i >= 5 && j >= 5) return "";
      const y1 = i < 5 ? 64 + i * 48 : 310,
        y2 = j < 5 ? 64 + j * 48 : 310;
      return `<path d="M268 ${y1} C350 ${y1} 410 ${y2} 492 ${y2}" class="${i !== j ? "rank-moved" : "rank-held"}"/><circle cx="268" cy="${y1}" r="3"/><circle cx="492" cy="${y2}" r="3"/>`;
    })
    .join("");
  $("review-rank-braid").innerHTML =
    `<svg viewBox="0 0 760 336" role="img" aria-label="First five candidates in each order; a bottom endpoint represents ranks six to twenty. Full ranks are in the table below."><text x="0" y="24">Original fusion</text><text x="508" y="24">${$("review-type").value === "auto" ? "Frozen typed order" : "Manual preview"}</text>${paths}${left.map((c, i) => `<text x="0" y="${69 + i * 48}">${i + 1}. ${escape(label(c))}</text>`).join("")}${right.map((c, i) => `<text x="508" y="${69 + i * 48}">${i + 1}. ${escape(label(c))}</text>`).join("")}<text x="160" y="330">Ranks 6–20</text><text x="508" y="330">Ranks 6–20</text></svg><div class="review-mobile-ranks"><div><h4>Original first three</h4><ol>${left
      .slice(0, 3)
      .map(
        (c) =>
          `<li><strong>${escape(c.name)}</strong><span>${escape(c.type)}${showGold && gold.has(c.id) ? " · released gold" : ""}</span></li>`,
      )
      .join("")}</ol></div><div><h4>Reviewed first three</h4><ol>${right
      .slice(0, 3)
      .map(
        (c) =>
          `<li><strong>${escape(c.name)}</strong><span>${escape(c.type)}${showGold && gold.has(c.id) ? " · released gold" : ""}</span></li>`,
      )
      .join(
        "",
      )}</ol></div></div>${showGold ? '<p class="review-meta">* Member of the released gold answer set. Labels are benchmark targets, not clinical truth.</p>' : ""}`;
  $("review-rank-table").innerHTML = item.before
    .map((c, i) => {
      const cell = (e) =>
        `<strong>${escape(e.name)}</strong><span>${escape(e.type)} · ID ${e.id}</span><span>Source score ${e.score.toPrecision(5)}${showGold && gold.has(e.id) ? " · released gold" : ""}</span>`;
      return `<tr><th scope="row">${i + 1}</th><td>${cell(c)}</td><td>${cell(after[i])}</td></tr>`;
    })
    .join("");
}
function renderComparison() {
  const item = current();
  if (!item) return;
  const override = $("review-type").value;
  const target = override === "auto" ? item.target : override;
  const after = ordered(item.before, target);
  $("review-rule").textContent =
    override !== "auto"
      ? `Manual preview: ${target}. This choice is excluded from frozen results.`
      : item.target
        ? `Frozen rule matched “${item.reason}”: ${item.target}.`
        : `Rule abstains: ${item.reason}. The original order is retained.`;
  drawBraid(item, after);
  renderStep();
}
async function renderEvidence() {
  const item = current();
  const id = Number($("review-candidate").value);
  if (!item) return;
  const node = item.before.find((c) => c.id === id);
  $("review-entity-evidence").textContent =
    `Loading saved source description for ${node.name}`;
  const bucket = Math.floor(id / 1000);
  try {
    if (!evidenceRequests.has(bucket))
      evidenceRequests.set(
        bucket,
        fetch(`./review-nodes/${bucket}.json?v=fca083afe5d0`)
          .then((r) => {
            if (!r.ok) throw Error("Source description unavailable");
            return r.json();
          })
          .catch((error) => {
            evidenceRequests.delete(bucket);
            throw error;
          }),
      );
    const entities = await evidenceRequests.get(bucket);
    if (
      selected !== reviewKey(item.source, item.id) ||
      Number($("review-candidate").value) !== id
    )
      return;
    const evidence = entities[id];
    $("review-entity-evidence").innerHTML =
      `<h4>${escape(node.name)}</h4><p class="review-meta">${escape(node.type)} · ID ${id} · ${escape(evidence?.source || "Released metadata")}</p><p>${escape(evidence?.excerpt || "No description is available for this entity.")}</p><p class="review-meta">Excerpt from the pinned dataset; may be incomplete or outdated. Matching an entity type does not establish the query’s relational constraints.</p>`;
  } catch {
    if (selected !== reviewKey(item.source, item.id) || Number($("review-candidate").value) !== id) return;
    $("review-entity-evidence").innerHTML =
      '<p>Source description could not load.</p><button id="review-evidence-retry">Retry description</button>';
  }
}
function renderCase() {
  stop();
  step = 0;
  const item = current();
  if (!item) return;
  const draft = drafts.get(selected) || records[selected];
  $("review-case-label").textContent =
    `${item.source === "human" ? "Known human replay" : "Prospective synthetic cohort"} · query ${item.id}`;
  $("review-case-title").textContent = item.query;
  $("review-type").value = draft?.override || "auto";
  $("review-decision").value = draft?.decision || "";
  $("review-note").value = draft?.note || "";
  $("review-candidate").innerHTML = item.before
    .map(
      (c) => `<option value="${c.id}">${escape(c.name)} · ID ${c.id}</option>`,
    )
    .join("");
  $("review-candidate").value = String(
    draft?.candidateId || ordered(item.before, item.target)[0].id,
  );
  document
    .querySelectorAll("[data-review-query]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(b.dataset.reviewQuery === selected),
      ),
    );
  renderComparison();
  renderEvidence();
  updateSaved();
}
function renderStep() {
  const item = current();
  if (!item) return;
  const descriptions = [
    "Read the question as written. Candidate relevance requires every requested constraint, not only a related topic.",
    $("review-rule").textContent,
    "Compare stable candidate orders. Source scores and membership stay fixed; new probabilities are not computed.",
    "Choose a candidate to cite, record what still needs checking, and save your personal review decision.",
  ];
  $("review-step-description").textContent =
    `${step + 1} of 4: ${descriptions[step]}`;
  document
    .querySelectorAll("[data-review-step]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(Number(b.dataset.reviewStep) === step),
      ),
    );
  $("review-previous").disabled = step === 0;
  $("review-next").disabled = step === 3;
  const globallyPaused =
    document.documentElement.classList.contains("motion-paused");
  $("review-play").disabled = reduced.matches || globallyPaused;
  if (reduced.matches)
    $("review-play").textContent = "Reduced motion: use steps";
  else if (globallyPaused)
    $("review-play").textContent = "Motion paused: use steps";
  $("review-rank-braid").classList.toggle(
    "review-explaining",
    playing && !reduced.matches,
  );
}
function advance() {
  if (
    !playing ||
    document.documentElement.classList.contains("motion-paused")
  ) {
    stop();
    return;
  }
  step = Math.min(3, step + 1);
  renderStep();
  if (step === 2) {
    const paths = [
      ...document.querySelectorAll("#review-rank-braid .rank-moved"),
    ];
    const lengths = paths.map((path) => path.getTotalLength());
    paths.forEach((path, i) => {
      const animation = path.animate(
        [
          {
            strokeDasharray: `${lengths[i]} ${lengths[i]}`,
            strokeDashoffset: lengths[i],
          },
          {
            strokeDasharray: `${lengths[i]} ${lengths[i]}`,
            strokeDashoffset: 0,
          },
        ],
        { duration: 1000, easing: "cubic-bezier(.22,1,.36,1)" },
      );
      animations.add(animation);
      animation.finished
        .catch(() => {})
        .finally(() => animations.delete(animation));
    });
  }
  if (step === 3) {
    stop();
    return;
  }
  timer = setTimeout(advance, 2400);
}
async function load() {
  $("review-retry").hidden = true;
  document.querySelector(".review-workspace").inert = true;
  $("review-count").textContent = "Loading saved queries";
  $("review-rule").textContent = "Loading the saved rule and candidate pool";
  try {
    const response = await fetch("./review-data.json?v=f6bf74656c3e");
    if (!response.ok) throw Error("Saved queries unavailable");
    const loaded = await response.json();
    if (loaded.schema !== 1 || loaded.cases.length !== 610)
      throw Error("Study data is incomplete");
    data = {
      ...loaded,
      cases: new Map(loaded.cases.map((r) => [reviewKey(r.source, r.id), r])),
    };
    try {
      records = readNotes(localStorage.getItem(storageKey), data.cases);
    } catch {
      blockedStorage = true;
      $("review-storage").textContent =
        "Previous local notes could not be read. Their stored value is preserved; new reviews stay in this tab. Export your packet before closing.";
    }
    document.querySelector(".review-workspace").inert = false;
    renderList();
    renderCase();
  } catch {
    $("review-count").textContent =
      "Saved queries could not load. Retry or download the study below.";
    $("review-rule").textContent =
      "Candidate evidence is unavailable until saved queries load.";
    $("review-retry").hidden = false;
  }
}
document.addEventListener("click", (event) => {
  if (event.target.closest("[data-motion-toggle]")) {
    stop();
    renderStep();
  }
  const query = event.target.closest("[data-review-query]");
  const stepButton = event.target.closest("[data-review-step]");
  if (query) {
    keepDraft();
    selected = query.dataset.reviewQuery;
    renderCase();
  }
  if (stepButton) {
    stop();
    step = Number(stepButton.dataset.reviewStep);
    renderStep();
  }
  if (event.target.closest("#review-next")) {
    stop();
    step = Math.min(3, step + 1);
    renderStep();
  }
  if (event.target.closest("#review-previous")) {
    stop();
    step = Math.max(0, step - 1);
    renderStep();
  }
  if (event.target.closest("#review-play")) {
    if (playing) stop();
    else if (!reduced.matches && current()) {
      if (step === 3) step = 0;
      playing = true;
      $("review-play").textContent = "Pause explanation";
      renderStep();
      timer = setTimeout(advance, 2400);
    }
  }
  if (event.target.closest("#review-more")) {
    visibleLimit += 50;
    renderList();
  }
  if (event.target.closest("#review-clear-filters")) {
    $("review-search").value = "";
    $("review-filter").value = "all";
    visibleLimit = 50;
    renderList();
    $("review-search").focus();
  }
  if (event.target.closest("#review-retry")) load();
  if (event.target.closest("#review-evidence-retry")) renderEvidence();
  if (event.target.closest("#review-remove")) {
    undo = { key: selected, value: records[selected] };
    delete records[selected];
    drafts.delete(selected);
    persist();
    updateSaved();
    renderList();
    $("review-undo").hidden = false;
    status(`Removed review for query ${current().id}. Undo is available.`);
  }
  if (event.target.closest("#review-undo") && undo) {
    records[undo.key] = undo.value;
    persist();
    updateSaved();
    renderList();
    if (selected === undo.key) {
      drafts.delete(selected);
      renderCase();
    }
    undo = null;
    $("review-undo").hidden = true;
    status("Review restored.");
  }
  if (event.target.closest("#review-export") && data) {
    const result = packet(
      records,
      data.cases,
      data.provenance,
      new Date().toISOString(),
    );
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(result, null, 2)], { type: "application/json" }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = "stark-review-packet.json";
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    status(
      `Prepared a packet containing ${result.reviews.length} saved ${result.reviews.length === 1 ? "review" : "reviews"}. Check your browser downloads.`,
    );
  }
});
document.addEventListener("input", (event) => {
  if (event.target.id === "review-search") {
    visibleLimit = 50;
    renderList();
  }
  if (event.target.id === "review-note") keepDraft();
});
document.addEventListener("change", (event) => {
  const id = event.target.id;
  if (["review-cohort", "review-filter"].includes(id)) {
    visibleLimit = 50;
    if (id === "review-cohort" && data) {
      keepDraft();
      selected = [...data.cases.entries()].find(
        ([, item]) => item.source === event.target.value,
      )[0];
      renderCase();
    }
    renderList();
  }
  if (id === "review-type") {
    stop();
    keepDraft();
    renderComparison();
  }
  if (id === "review-gold") renderComparison();
  if (id === "review-candidate") {
    keepDraft();
    renderEvidence();
  }
  if (id === "review-decision") keepDraft();
});
document.addEventListener("submit", (event) => {
  if (event.target.id !== "review-form") return;
  event.preventDefault();
  if (!current() || !event.target.reportValidity()) return;
  keepDraft();
  records[selected] = {
    ...drafts.get(selected),
    sourceSha: current().sourceSha,
    saved: new Date().toISOString(),
  };
  persist();
  updateSaved();
  renderList();
  status(`Saved review for query ${current().id}.`);
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
reduced.addEventListener("change", () => {
  stop();
  renderStep();
});
const reviewObserver = new IntersectionObserver((entries) => {
  if (!entries[0].isIntersecting) stop();
});
reviewObserver.observe($("review-desk"));
document.addEventListener("ui-content-restored", () => {
  stop();
  reviewObserver.disconnect();
  reviewObserver.observe($("review-desk"));
  renderList();
  renderCase();
});
load();
