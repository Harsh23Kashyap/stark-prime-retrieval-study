import { motionControls } from "./motion.js?v=e92fce4cb76c";
const $ = (id) => document.getElementById(id);
const escape = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const motion = motionControls();
let routing,
  loadPromise,
  selected = 40,
  override = "auto";
const typeNames = {
  "gene/protein": "gene / protein",
  drug: "drug",
  disease: "disease",
  pathway: "pathway",
};

async function load() {
  if (!loadPromise)
    loadPromise = fetch("./type-routing.json")
      .then((response) => {
        if (!response.ok) throw Error("Saved routing results unavailable");
        return response.json();
      })
      .then((data) => {
        routing = data;
        render();
        renderSearch();
        return data;
      })
      .catch(() => {
        $("routing-reason").textContent =
          "Saved results could not be loaded. Reload the page or download the results below.";
        loadPromise = null;
      });
  return loadPromise;
}

function renderSearch() {
  if (!routing) return;
  const term = $("routing-search-input").value.trim().toLowerCase();
  const rows = routing.rows.filter((row) =>
    `${row.id} ${row.query}`.toLowerCase().includes(term),
  );
  $("routing-search-count").textContent = `${rows.length} of 98 questions`;
  $("routing-query-options").innerHTML = rows.length
    ? rows
        .map(
          (row) =>
            `<button data-route-query="${row.id}"><span>Query ${row.id}</span><strong>${escape(row.query)}</strong><small>${row.target ? escape(typeNames[row.target]) : "Rule abstains"}</small></button>`,
        )
        .join("")
    : "<p>No matching questions. Clear the search to see all 98.</p>";
}

function ranking(title, items, movedFirst) {
  return `<section><div class="ranking-label"><h4>${title}</h4><span class="answer-state ${items[0].correct ? "answer-correct" : "answer-wrong"}">${items[0].correct ? "Gold answer first" : "First answer misses gold"}</span></div><ol class="route-ranks">${items
    .slice(0, 5)
    .map(
      (item, index) =>
        `<li data-route-entity="${item.id}"><span class="rank-number">${index + 1}</span><div><strong>${escape(item.name)}</strong><span>${escape(item.type)}${item.correct ? " · gold answer" : ""}</span></div>${movedFirst && index === 0 ? '<span class="route-order-tag">Moved</span>' : ""}</li>`,
    )
    .join("")}</ol></section>`;
}

function render() {
  if (!routing) return;
  const row = routing.rows.find((row) => row.id === selected);
  const target = override === "auto" ? row.target : override;
  const after = target
    ? [...row.before].sort(
        (a, b) => Number(a.type !== target) - Number(b.type !== target),
      )
    : row.before;
  $("routing-picker").innerHTML =
    `Query ${row.id}<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5"><path d="m6 9 6 6 6-6"/></svg>`;
  $("routing-question").textContent = row.query;
  const type = target ? typeNames[target] : "No supported type";
  const phrase =
    override === "auto"
      ? row.target
        ? `Rule matched “${row.reason}”.`
        : "The rule abstains; the original order is kept."
      : "Manual type override: this choice is not included in the reported experiment.";
  $("routing-reason").textContent = phrase;
  $("routing-flow").innerHTML =
    `<svg class="diagram-svg" viewBox="0 0 960 150" role="img" aria-label="${target ? `Question routed through ${escape(type)} to ${escape(after[0].name)}.` : `Rule abstains. Original first candidate: ${escape(after[0].name)}.`}"><path d="M190 76h104M610 76h96" class="routing-path"/><rect x="0" y="24" width="190" height="104" rx="12" class="flow-card"/><rect x="294" y="24" width="316" height="104" rx="12" class="flow-type"/><rect x="706" y="24" width="254" height="104" rx="12" class="flow-card"/><text x="20" y="57" fill="currentColor">Query ${row.id}</text><text x="20" y="91" fill="currentColor">20 saved candidates</text><text x="318" y="57" fill="currentColor">${override === "auto" ? "Frozen rule" : "Manual preview"}</text><text x="318" y="91" fill="currentColor">${escape(type)}</text><text x="726" y="57" fill="currentColor">First candidate</text><text x="726" y="91" fill="currentColor">${escape(after[0].name.length > 25 ? after[0].name.slice(0, 23) + "…" : after[0].name)}</text><circle cx="198" cy="76" r="5" class="routing-parcel" data-travel="88,0"/><circle cx="618" cy="76" r="5" class="routing-parcel" data-travel="80,0"/></svg>`;
  $("routing-rankings").innerHTML =
    ranking("Original full-text fusion", row.before, false) +
    ranking("Type-aware order", after, after[0].id !== row.before[0].id);
  document
    .querySelectorAll("[data-route-type]")
    .forEach((b) =>
      b.setAttribute("aria-pressed", String(b.dataset.routeType === override)),
    );
  document
    .querySelectorAll(".routing-shortcuts [data-route-query]")
    .forEach((b) =>
      b.setAttribute(
        "aria-pressed",
        String(Number(b.dataset.routeQuery) === selected),
      ),
    );
}

document.addEventListener("click", async (event) => {
  const query = event.target.closest("[data-route-query]");
  if (query) {
    await load();
    if (!routing) return;
    selected = Number(query.dataset.routeQuery);
    override = "auto";
    render();
    if ($("routing-search").matches(":popover-open")) {
      $("routing-search").hidePopover();
      $("routing-picker").focus();
    }
    if (event.detail) motion.replay($("routing-flow"));
  }
  const type = event.target.closest("[data-route-type]");
  if (type) {
    await load();
    if (!routing) return;
    override = type.dataset.routeType;
    render();
    if (event.detail) motion.replay($("routing-flow"));
  }
});
document.addEventListener("input", (event) => {
  if (event.target.id === "routing-search-input") renderSearch();
});
document.addEventListener("toggle", (event) => {
  if (event.target.id !== "routing-search") return;
  $("routing-picker").setAttribute(
    "aria-expanded",
    String(event.newState === "open"),
  );
  if (event.newState === "open") load();
}, true);
new IntersectionObserver(
  (entries, observer) => {
    if (entries.some((e) => e.isIntersecting)) {
      load();
      observer.disconnect();
    }
  },
  { rootMargin: "300px" },
).observe($("routing-lab"));
document.addEventListener("ui-content-restored", () => {
  render();
  renderSearch();
});

function adaptTextScale() {
  document.documentElement.classList.toggle("large-type", parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--font-scale")) >= 1.5);
}
adaptTextScale();
document.addEventListener("ui-font-scale", adaptTextScale);
new MutationObserver(adaptTextScale).observe(document.documentElement, {attributes:true, attributeFilter:["style"]});
