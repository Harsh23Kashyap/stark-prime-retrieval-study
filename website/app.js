import {
  calibrationBins,
  selectionCurve,
  thresholdStats,
  recallChanges,
} from "./analysis.mjs";

(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const escape = (value) =>
    String(value).replace(
      /[&<>"']/g,
      (char) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[char],
    );
  const percent = (value) => `${(value * 100).toFixed(2)}%`;
  const outcome = (left, right) =>
    left.correct
      ? right.correct
        ? "both_right"
        : "regressed"
      : right.correct
        ? "fixed"
        : "both_wrong";
  const outcomeNames = {
    fixed: "Right fixes left",
    regressed: "Right loses left",
    both_right: "Both correct",
    both_wrong: "Both incorrect",
  };
  const searchIndex = new Map();
  let detailKey;
  let data,
    detailsPromise,
    selectedId = 35,
    dialogRequest = 0,
    toastTimer,
    plotObserver;
  let left = "dense",
    right = "rrf_full";

  function toast(message) {
    $("toast").textContent = message;
    $("toast").style.display = "block";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      $("toast").style.display = "none";
    }, 3000);
  }

  function download(value, filename) {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(value, null, 2)], { type: "application/json" }),
    );
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function readHash() {
    const hash = new URLSearchParams(location.hash.slice(1));
    if (!hash.has("q")) return false;
    const candidate = Number(hash.get("q"));
    if (
      /^\d+$/.test(hash.get("q")) &&
      data.cases.some((item) => item.id === candidate)
    ) {
      selectedId = candidate;
    } else {
      toast(`Query not found. Showing query ${selectedId}.`);
    }
    const methods = new Set(data.methods.map((method) => method.id));
    if (methods.has(hash.get("left"))) left = hash.get("left");
    if (methods.has(hash.get("right"))) right = hash.get("right");
    $("left-method").value = left;
    $("right-method").value = right;
    updateHash();
    return true;
  }

  function updateHash() {
    history.replaceState(
      null,
      "",
      `#q=${selectedId}&left=${left}&right=${right}`,
    );
  }

  function selectQuery(id, scroll = false) {
    const restoreFocus = document.activeElement?.closest("[data-query]");
    selectedId = Number(id);
    updateHash();
    renderList();
    renderDetail();
    if (restoreFocus)
      $("query-list")
        .querySelector(`[data-query="${selectedId}"]`)
        ?.focus({ preventScroll: true });
    if (scroll)
      $("explorer").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderMap() {
    const colors = {
      fixed: "#a35413",
      regressed: "#9d443b",
      both_right: "#63785f",
      both_wrong: "#c7cbbd",
    };
    const tiles = data.cases
      .map((item, index) => {
        const state = outcome(item.methods.dense, item.methods.rrf_full);
        const x = (index % 14) * 36 + 2,
          y = Math.floor(index / 14) * 36 + 2;
        return `<a class="query-tile" href="#q=${item.id}&left=dense&right=rrf_full" aria-label="Query ${item.id}: ${outcomeNames[state]}"><title>Query ${item.id}: ${escape(item.query)}: ${outcomeNames[state]}</title><rect x="${x}" y="${y}" width="28" height="28" rx="3" fill="${colors[state]}"/><text x="${x + 14}" y="${y + 18}" text-anchor="middle" fill="${state === "both_wrong" ? "#354032" : "#fdfbf7"}" style="font-size:calc(10px * var(--font-scale))">${item.id}</text></a>`;
      })
      .join("");
    $("outcome-map").innerHTML =
      `<svg viewBox="0 0 500 248" role="group" aria-label="All 98 query outcomes, dense compared with full-text fusion">${tiles}</svg>`;
  }

  function filteredCases() {
    const search = $("search").value.trim().toLowerCase();
    const filter = $("outcome-filter").value;
    return data.cases.filter((item) => {
      const matchesOutcome =
        filter === "all" ||
        outcome(item.methods[left], item.methods[right]) === filter;
      if (!matchesOutcome || !search) return matchesOutcome;
      const text = `${searchIndex.get(`${item.id}:${left}`)} ${searchIndex.get(`${item.id}:${right}`)}`;
      return text.includes(search);
    });
  }

  function renderList() {
    const cases = filteredCases();
    $("query-count").textContent = `${cases.length} of 98 queries`;
    if (cases.length && !cases.some((item) => item.id === selectedId)) {
      selectedId = cases[0].id;
      updateHash();
      renderDetail();
    }
    if (!cases.length)
      $("query-detail").innerHTML =
        '<p class="empty-state">No queries match these filters. Reset the filters to continue.</p>';
    $("query-list").innerHTML = cases.length
      ? cases
          .map(
            (item) =>
              `<button class="query-row" data-query="${item.id}" aria-current="${item.id === selectedId}"><span class="row-meta"><span>Query ${item.id}</span><span>${outcomeNames[outcome(item.methods[left], item.methods[right])]}</span></span><span class="row-query">${escape(item.query)}</span></button>`,
          )
          .join("")
      : '<p class="empty-state">No queries match these filters. Try a different search or reset the filters.</p>';
  }

  function nodeButton(node) {
    return `<button class="node-link" data-node="${node.id}">${escape(node.name)} <svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="M5 19 19 5M5 5h14v14"/></svg></button>`;
  }

  function renderRanking(item, methodId) {
    const method = data.methods.find((method) => method.id === methodId);
    const result = item.methods[methodId];
    return `<section class="rank-column" aria-label="${escape(method.label)} ranking"><div class="rank-heading"><h4>${escape(method.label)}</h4><div class="rank-summary"><span class="${result.correct ? "yes" : "no"}">Top 1 ${result.correct ? "correct" : "incorrect"}</span><span>Recall@20 ${percent(result.recall20)}</span><span>Predicted correctness ${percent(result.confidence)}</span></div></div><ol class="rankings" role="list">${result.rankings.map((node, index) => `<li class="${node.correct ? "is-gold" : ""}"><span class="rank-number">${index + 1}</span><div>${nodeButton(node)}<small>${escape(node.type.replaceAll("_", " "))} · ID ${node.id}<br>Score ${Number(node.score).toPrecision(5)}${node.correct ? ' · <span class="correct-label">Gold answer</span>' : ""}</small></div></li>`).join("")}</ol></section>`;
  }

  function renderDetail() {
    if (!filteredCases().length) {
      $("query-status").textContent = "No queries match these filters.";
      $("query-detail").innerHTML =
        '<p class="empty-state">No queries match these filters. Reset the filters to continue.</p>';
      return;
    }
    const nextKey = `${selectedId}:${left}:${right}`;
    if (detailKey === nextKey && $("query-detail").querySelector(".rank-columns"))
      return;
    detailKey = nextKey;
    const item = data.cases.find((item) => item.id === selectedId);
    const state = outcome(item.methods[left], item.methods[right]);
    $("query-status").textContent = `Query ${item.id}. ${outcomeNames[state]}. ${data.methods.find(method => method.id === left).label} compared with ${data.methods.find(method => method.id === right).label}.`;
    $("query-detail").innerHTML =
      `<div class="query-meta"><span>Query ${item.id} · ${outcomeNames[state]}</span><div class="query-actions"><button data-action="copy">Copy link</button><button data-action="download">Download query</button></div></div><h3>${escape(item.query)}</h3><div class="gold">Gold answers: ${item.gold.map(nodeButton).join(" ")}</div><div class="rank-columns">${renderRanking(item, left)}${renderRanking(item, right)}</div><p class="footnote">Top 20 of 129,375 candidates per method. Confidence estimates top-1 correctness using a model fitted on synthetic training queries. Highlighted rows match released gold answers.</p>`;
  }

  function renderMetrics() {
    const split = $("split").value,
      metric = $("metric").value;
    const values = data.methods.map(
      (method) => data.summary[method.id].retrieval[split][metric],
    );
    const max = (Math.ceil((Math.max(...values) * 100) / 10) * 10) / 100;
    const best = Math.max(...values);
    $("metric-chart").innerHTML =
      data.methods
        .map(
          (method, index) =>
            `<div class="bar-row ${values[index] === best ? "highlight" : ""}"><span>${escape(method.label)}</span><div class="bar-track" aria-hidden="true"><div class="bar-fill" style="width:${(values[index] / max) * 100}%"></div></div><span class="bar-value">${percent(values[index])}</span></div>`,
        )
        .join("") +
      `<div class="axis" aria-hidden="true"><span>0%</span><span>${(max * 50).toFixed(0)}%</span><span>${(max * 100).toFixed(0)}%</span></div>`;
    const descriptions = {
      hit1: "Hit@1: the fraction of queries whose first result is a released gold answer.",
      recall20:
        "Recall@20: the mean fraction of each query’s gold answer entities present in the first 20 results.",
      mrr20:
        "MRR@20: the mean reciprocal rank of the first gold answer, with zero when none appears in the first 20.",
    };
    $("metric-description").textContent =
      `${descriptions[metric]} ${split === "human" ? "98 human queries" : "2,801 synthetic test queries"}. Values shown as percentages; accent marks the largest observed value, not statistical significance.`;
  }

  function chartSvg(
    title,
    content,
    width = 480,
    height = 300,
    interactive = false,
  ) {
    return `<svg viewBox="0 0 ${width} ${height}" role="${interactive ? "group" : "img"}" aria-label="${escape(title)}"><title>${escape(title)}</title>${content}</svg>`;
  }

  function renderDeltas() {
    const method = $("change-method").value;
    const label = data.methods.find((item) => item.id === method).label;
    const changes = recallChanges(data.cases, method);
    const gains = changes.filter((item) => item.change > 0).length;
    const losses = changes.filter((item) => item.change < 0).length;
    const x = (index) => 112 + index * 9.4;
    const y = (value) => 128 - value * 96;
    let drawing = [-1, -0.5, 0, 0.5, 1]
      .map(
        (value) =>
          `<line class="plot-grid" x1="104" y1="${y(value)}" x2="1040" y2="${y(value)}" stroke="#d6d6ca"/><text class="plot-label" x="92" y="${y(value) + 6}" text-anchor="end">${value > 0 ? "+" : ""}${value * 100}</text>`,
      )
      .join("");
    drawing += changes
      .map(
        (item, index) =>
          `<a href="#q=${item.id}&left=dense&right=${method}" aria-label="Query ${item.id}, recall change ${item.change > 0 ? "+" : ""}${(item.change * 100).toFixed(2)} percentage points"><title>Query ${item.id}: ${escape(item.query)}. Change ${(item.change * 100).toFixed(2)} pp</title><line class="${item.change > 0 ? "plot-accent" : item.change < 0 ? "plot-negative" : "plot-muted"}" x1="${x(index)}" y1="128" x2="${x(index)}" y2="${y(item.change)}" stroke="#63785f"/><circle class="${item.change > 0 ? "plot-accent" : item.change < 0 ? "plot-negative" : "plot-muted"}" cx="${x(index)}" cy="${y(item.change)}" r="4" fill="#63785f"/></a>`,
      )
      .join("");
    drawing +=
      '<text class="plot-label" x="104" y="260">Lower recall</text><text class="plot-label" x="1040" y="260" text-anchor="end">Higher recall</text><text class="plot-label" x="572" y="288" text-anchor="middle">98 human queries, sorted by change (percentage points)</text>';
    $("recall-deltas").innerHTML = chartSvg(
      `${label} compared with dense: per-query Recall@20 changes`,
      drawing,
      1100,
      308,
      true,
    );
    $("delta-summary").textContent =
      `${label} vs dense: ${gains} queries improve, ${losses} decline, ${changes.length - gains - losses} are unchanged. Mean change: ${((data.summary[method].retrieval.human.recall20 - data.summary.dense.retrieval.human.recall20) * 100).toFixed(2)} percentage points.`;
  }

  function confidenceRows() {
    return data.cases.map((item) => item.methods[$("confidence-method").value]);
  }

  function renderConfidence() {
    const method = $("confidence-method").value;
    const label = data.methods.find((item) => item.id === method).label;
    const summary = data.summary[method];
    const rows = confidenceRows();
    const values = rows.map((row) => row.confidence);
    const low = Math.min(...values),
      high = Math.max(...values);
    const upper = (Math.floor(high * 1000) + 1) / 10;
    $("threshold").max = upper;
    $("threshold").value = 0;
    $("threshold-range").textContent = `${upper.toFixed(1)}% cutoff`;
    $("confidence-range").textContent =
      `Saved confidence scores: ${percent(low)} to ${percent(high)}. A cutoff above ${percent(high)} keeps no answers.`;
    $("confidence-intro").textContent =
      `${label} predicts ${percent(summary.confidence.human.mean_confidence)} mean correctness on the human split. Its first answer is correct ${percent(summary.retrieval.human.hit1)} of the time. The model was fitted on synthetic queries.`;
    $("confidence-figures").innerHTML =
      `<div><span>Mean prediction</span><strong>${percent(summary.confidence.human.mean_confidence)}</strong></div><div><span>Observed accuracy</span><strong>${percent(summary.retrieval.human.hit1)}</strong></div><p>Calibration error (10 bins): <b>${summary.confidence.test.ece10.toFixed(4)}</b> synthetic test / <b>${summary.confidence.human.ece10.toFixed(4)}</b> human</p>`;
    renderCalibration();
    renderThreshold(true);
  }

  function renderCalibration() {
    const rows = confidenceRows();
    const bins = calibrationBins(rows).filter((bin) => bin.count);
    const fontScale = Number(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    );
    const plotWidth = Math.max(480, 152 + bins.length * 88 * fontScale);
    const groupWidth = (plotWidth - 152) / bins.length;
    $("calibration-chart").classList.toggle(
      "wide-calibration",
      plotWidth > 480,
    );
    let bars = [0, 0.25, 0.5, 0.75, 1]
      .map(
        (value) =>
          `<line class="plot-grid" x1="92" x2="${plotWidth - 44}" y1="${232 - value * 184}" y2="${232 - value * 184}" stroke="#d6d6ca"/><text class="plot-label" x="80" y="${238 - value * 184}" text-anchor="end">${Math.round(value * 100)}%</text>`,
      )
      .join("");
    bars += bins
      .map((bin, index) => {
        const center = 102 + groupWidth * (index + 0.5);
        const width = Math.min(32, groupWidth * 0.26);
        return `<g><title>Confidence ${bin.lower * 100} to ${bin.upper * 100}%: ${bin.count} queries, predicted ${percent(bin.confidence)}, observed ${percent(bin.accuracy)}</title><rect class="plot-neutral-fill" x="${center - width - 3}" y="${232 - bin.confidence * 184}" width="${width}" height="${bin.confidence * 184}" fill="#63785f"/><rect class="plot-accent" x="${center + 3}" y="${232 - bin.accuracy * 184}" width="${width}" height="${bin.accuracy * 184}" fill="#a35413"/><text class="plot-label" x="${center}" y="260" text-anchor="middle">${Math.round(bin.lower * 100)}–${Math.round(bin.upper * 100)}%</text><text class="plot-label" x="${center}" y="284" text-anchor="middle">n = ${bin.count}</text></g>`;
      })
      .join("");
    $("calibration-chart").innerHTML = chartSvg(
      "Mean predicted correctness and observed accuracy in occupied confidence bins",
      bars,
      plotWidth,
    );
    $("calibration-table").innerHTML =
      `<table><caption>Occupied confidence bins on the human split</caption><thead><tr><th scope="col">Score range</th><th scope="col">Queries</th><th scope="col">Mean prediction</th><th scope="col">Observed accuracy</th></tr></thead><tbody>${bins.map((bin) => `<tr><th scope="row">${Math.round(bin.lower * 100)}–${Math.round(bin.upper * 100)}%</th><td>${bin.count}</td><td>${percent(bin.confidence)}</td><td>${percent(bin.accuracy)}</td></tr>`).join("")}</tbody></table>`;
    $("calibration-caption").innerHTML =
      '<span class="chart-legend"><span><i class="swatch both_right"></i>Mean prediction</span><span><i class="swatch fixed"></i>Observed accuracy</span></span><span>Ten fixed bins of width 10 percentage points; empty bins omitted. Small groups can have unstable accuracy. Wider plots scroll horizontally.</span>';
    const plot = $("calibration-chart").querySelector("svg");
    if (plotWidth > 480) plot.style.minWidth = `${plotWidth}px`;
  }

  function renderThreshold(rebuild = false) {
    const rows = confidenceRows();
    const threshold = Number($("threshold").value) / 100;
    const stats = thresholdStats(rows, threshold);
    const baseline = thresholdStats(rows, 0).accuracy;
    $("threshold-value").textContent = `${(threshold * 100).toFixed(1)}%`;
    $("threshold-result").innerHTML =
      `<span><strong>${stats.accepted}</strong> / 98 kept<br><small>${percent(stats.coverage)} coverage</small></span><span>${stats.accuracy !== null ? `<strong>${percent(stats.accuracy)}</strong> accuracy<br><small>${stats.correct} correct / ${stats.accepted - stats.correct} incorrect</small>` : "No answers kept<br><small>Accuracy cannot be calculated</small>"}</span>`;
    $("threshold-context").textContent = !stats.accepted
      ? "Lower the cutoff to include answers. No saved confidence score reaches this value."
      : stats.accepted < 30
        ? `Only ${stats.accepted} answers remain. Accuracy from this small group is uncertain; the registered procedure required at least 30.`
        : `At this cutoff, ${stats.correct} of ${stats.accepted} accepted answers match the gold labels. Compare with ${percent(baseline)} accuracy when all answers are kept.`;
    const x = (value) => 92 + value * 344,
      y = (value) => 232 - value * 184;
    const marker = $("coverage-chart").querySelector(".plot-selected");
    if (!rebuild && marker) {
      marker.style.display = stats.accepted ? "" : "none";
      if (stats.accepted) {
        marker.classList.toggle(
          "marker-motion",
          $("threshold").dataset.inputMode === "pointer",
        );
        marker.style.transform = `translate(${x(stats.coverage)}px, ${y(stats.accuracy)}px)`;
      }
      return;
    }
    const points = selectionCurve(rows);
    let drawing = [0, 0.25, 0.5, 0.75, 1]
      .map(
        (value) =>
          `<line class="plot-grid" x1="92" x2="436" y1="${y(value)}" y2="${y(value)}" stroke="#d6d6ca"/><text class="plot-label" x="80" y="${y(value) + 6}" text-anchor="end">${value * 100}%</text><text class="plot-label" x="${x(value)}" y="260" text-anchor="middle">${value * 100}%</text>`,
      )
      .join("");
    drawing += `<line class="plot-baseline" x1="92" x2="436" y1="${y(baseline)}" y2="${y(baseline)}" stroke="#63785f" stroke-dasharray="5 5"/><polyline class="plot-line" points="${points.map((point) => `${x(point.coverage)},${y(point.accuracy)}`).join(" ")}" fill="none" stroke="#a35413" stroke-width="2"/>`;
    drawing += points
      .map(
        (point) =>
          `<circle class="plot-muted" cx="${x(point.coverage)}" cy="${y(point.accuracy)}" r="2" fill="#63785f"><title>${point.accepted} kept, ${percent(point.accuracy)} accuracy, cutoff ${percent(point.threshold)}</title></circle>`,
      )
      .join("");
    drawing += `<circle class="plot-selected" cx="0" cy="0" r="6" fill="#a35413" stroke="#fdfbf7" stroke-width="2" style="display:${stats.accepted ? "inline" : "none"};transform:translate(${x(stats.coverage)}px,${y(stats.accuracy ?? 0)}px)"/>`;
    drawing +=
      '<text class="plot-label" x="92" y="24">Accuracy (%)</text><text class="plot-label" x="264" y="292" text-anchor="middle">Coverage (%)</text>';
    $("coverage-chart").innerHTML = chartSvg(
      "Accuracy versus coverage on the 98 human queries",
      drawing,
    );
  }

  async function inspectNode(id) {
    const node = data.nodes[id];
    if (!node) return;
    const request = ++dialogRequest;
    $("node-content").innerHTML =
      `<h2 id="node-title">${escape(node.name)}</h2><p>${escape(node.type.replaceAll("_", " "))} · ID ${node.id}</p><p>Loading source description…</p>`;
    if (!$("node-dialog").open) $("node-dialog").showModal();
    try {
      detailsPromise ??= fetch("./node-data.json")
        .then((response) => {
          if (!response.ok) throw new Error("Could not load descriptions");
          return response.json();
        })
        .catch((error) => {
          detailsPromise = null;
          throw error;
        });
      const descriptions = await detailsPromise;
      if (request !== dialogRequest) return;
      const details = descriptions[id];
      const context = data.context[id];
      const neighbors = context
        ? `<h3>Verified graph context</h3><p>${context.shown} of ${context.total} unique neighbors shown${context.partial ? " · partial sample" : ""}. The dataset stores ${context.rawEdgeCount} directed edges touching this node.</p><ul class="neighbor-list">${context.neighbors.map((neighbor) => `<li><div>${nodeButton(neighbor)}<small>${escape(neighbor.type.replaceAll("_", " "))} · ID ${neighbor.id}</small></div><span>${escape(neighbor.relation)}<small>${neighbor.direction === "both" ? "Stored in both directions" : escape(neighbor.direction)}</small></span></li>`).join("")}</ul><p class="footnote">${escape(data.meta.graphNote)}</p>`
        : '<p class="footnote">Graph context was not exported for this entity. Descriptions are available for ranking entities; graph samples cover selected top-1 and featured entities.</p>';
      $("node-content").innerHTML =
        `<h2 id="node-title">${escape(node.name)}</h2><p>${escape(node.type.replaceAll("_", " "))} · ID ${node.id}${details?.source ? ` · Source: ${escape(details.source)}` : ""}</p><p>${escape(details?.excerpt ?? "No description was included in the released metadata.")}</p>${neighbors}`;
    } catch (error) {
      if (request === dialogRequest)
        $("node-content").insertAdjacentHTML(
          "beforeend",
          "<p>Could not load the description. Close this panel and try again.</p>",
        );
    }
  }

  function resetFilters() {
    $("search").value = "";
    $("outcome-filter").value = "all";
    renderList();
  }

  function attachEvents() {
    document.addEventListener("pointerdown", (event) => {
      if (event.target.id === "threshold")
        event.target.dataset.inputMode = "pointer";
    });
    document.addEventListener("keydown", (event) => {
      if (event.target.id === "threshold")
        event.target.dataset.inputMode = "keyboard";
    });
    document.addEventListener("ui-content-restored", observePlots);
    document.addEventListener("ui-font-scale", renderCalibration);
    document.addEventListener("change", (event) => {
      if ($("ui-content").isContentEditable) return;
      const id = event.target.id;
      if (["left-method", "right-method"].includes(id)) {
        left = $("left-method").value;
        right = $("right-method").value;
        updateHash();
        renderList();
        renderDetail();
      }
      if (id === "outcome-filter") {
        renderList();
        renderDetail();
      }
      if (["split", "metric"].includes(id)) renderMetrics();
      if (id === "change-method") renderDeltas();
      if (id === "confidence-method") renderConfidence();
    });
    document.addEventListener("input", (event) => {
      if ($("ui-content").isContentEditable) return;
      if (event.target.id === "search") {
        renderList();
        renderDetail();
      }
      if (event.target.id === "threshold") renderThreshold();
    });
    document.addEventListener("click", async (event) => {
      if ($("ui-content").isContentEditable) {
        if (event.target.closest("#ui-content a")) event.preventDefault();
        return;
      }
      if (event.target.closest("#reset-filters")) {
        resetFilters();
        renderDetail();
        return;
      }
      if (event.target.closest("#theme")) {
        const dark = document.documentElement.classList.toggle("dark");
        localStorage.setItem("stark-theme", dark ? "dark" : "light");
        $("theme").setAttribute(
          "aria-label",
          `Switch to ${dark ? "light" : "dark"} theme`,
        );
        return;
      }
      const node = event.target.closest("[data-node]");
      if (node) {
        event.preventDefault();
        inspectNode(Number(node.dataset.node));
        return;
      }
      const row = event.target.closest("[data-query]");
      if (row) {
        selectQuery(row.dataset.query);
        return;
      }
      const queryLink = event.target.closest('a[href^="#q="]');
      if (queryLink) {
        event.preventDefault();
        history.pushState(null, "", queryLink.getAttribute("href"));
        readHash();
        resetFilters();
        renderDetail();
        $("explorer").scrollIntoView({ block: "start" });
        return;
      }
      const action = event.target.closest("[data-action]")?.dataset.action;
      if (action === "download")
        download(
          {
            meta: data.meta,
            comparison: { left, right },
            query: data.cases.find((item) => item.id === selectedId),
          },
          `stark-prime-query-${selectedId}.json`,
        );
      if (action === "copy") {
        updateHash();
        try {
          await navigator.clipboard.writeText(location.href);
          toast("Query link copied");
        } catch {
          toast("Copy the query link from your address bar");
        }
      }
    });
    window.addEventListener("hashchange", () => {
      if (readHash()) {
        resetFilters();
        renderDetail();
        $("explorer").scrollIntoView({ block: "start" });
      }
    });
    $("close-dialog").addEventListener("click", () => {
      dialogRequest++;
      $("node-dialog").close();
    });
    $("node-dialog").addEventListener("click", (event) => {
      if (event.target === $("node-dialog")) {
        const bounds = $("node-dialog").getBoundingClientRect();
        if (
          event.clientX < bounds.left ||
          event.clientX > bounds.right ||
          event.clientY < bounds.top ||
          event.clientY > bounds.bottom
        )
          $("node-dialog").close();
      }
    });
  }

  if (localStorage.getItem("stark-theme") === "dark") {
    document.documentElement.classList.add("dark");
    $("theme").setAttribute("aria-label", "Switch to light theme");
  }

  function observePlots() {
    plotObserver?.disconnect();
    plotObserver = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          if (!entry.isIntersecting) continue;
          entry.target.classList.add("plot-entered");
          entry.target.querySelector(".plot-line")?.classList.add("draw-once");
          plotObserver.unobserve(entry.target);
        }
      },
      { threshold: 0.15 },
    );
    document
      .querySelectorAll(
        ".outcome-figure, #recall-deltas, #calibration-chart, #coverage-chart",
      )
      .forEach((el) => {
        if (!el.classList.contains("plot-entered")) plotObserver.observe(el);
      });
  }

  async function init() {
    try {
      const response = await fetch("./research-data.json");
      if (!response.ok)
        throw new Error(`Data request failed: ${response.status}`);
      data = await response.json();
      for (const item of data.cases) {
        for (const method of data.methods) {
          searchIndex.set(`${item.id}:${method.id}`, [item.id, item.query,
            ...item.gold.map(node => `${node.id} ${node.name}`),
            ...item.methods[method.id].rankings.map(node => `${node.id} ${node.name}`)
          ].join(" ").toLowerCase());
        }
      }
      const options = data.methods
        .map(
          (method) =>
            `<option value="${method.id}">${escape(method.label)}</option>`,
        )
        .join("");
      $("left-method").innerHTML = options;
      $("right-method").innerHTML = options;
      const deepLink = readHash();
      $("left-method").value = left;
      $("right-method").value = right;
      renderMap();
      renderList();
      renderDetail();
      renderMetrics();
      $("change-method").innerHTML = options;
      $("change-method").value = "rrf_full";
      $("confidence-method").innerHTML = options;
      $("confidence-method").value = "rrf_full";
      renderDeltas();
      renderConfidence();
      attachEvents();
      observePlots();
      $("provenance").innerHTML =
        `<p>Dataset: <a href="${data.meta.datasetUrl}">${escape(data.meta.dataRevision)}</a></p><p>Upstream STaRK code: ${escape(data.meta.codeRevision)}</p><p>Encoder: ${escape(data.meta.model)}<br>Revision: ${escape(data.meta.modelRevision)}</p><p>Local research baseline: ${escape(data.meta.sourceCommit)}</p><p>Export hash: ${escape(data.meta.outputHash)}<br>${escape(data.meta.outputHashScope)}</p><p>Graph artifacts: ${Object.entries(
          data.meta.graphHashes,
        )
          .map(([name, hash]) => `${escape(name)}<br>${escape(hash)}`)
          .join("<br>")}</p>`;
      if (deepLink) $("explorer").scrollIntoView({ block: "start" });
    } catch (error) {
      $("load-error").hidden = false;
      $("load-error").textContent =
        `The saved data could not be loaded. Reload this page or download the evidence below. ${error.message}`;
      $("query-detail").innerHTML =
        "<p>The explorer is unavailable until the data loads.</p>";
      $("query-count").textContent = "Data unavailable";
      $("outcome-map").innerHTML =
        '<p class="loading">Query map unavailable. The source data is linked below.</p>';
    }
  }
  init();
})();
