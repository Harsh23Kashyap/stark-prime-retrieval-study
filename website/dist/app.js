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
  let data,
    detailsPromise,
    selectedId = 35,
    dialogRequest = 0,
    toastTimer;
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
    if (data.cases.some((item) => item.id === candidate))
      selectedId = candidate;
    const methods = new Set(data.methods.map((method) => method.id));
    if (methods.has(hash.get("left"))) left = hash.get("left");
    if (methods.has(hash.get("right"))) right = hash.get("right");
    $("left-method").value = left;
    $("right-method").value = right;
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
    selectedId = Number(id);
    updateHash();
    renderList();
    renderDetail();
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
        return `<a class="query-tile" href="#q=${item.id}&left=dense&right=rrf_full" aria-label="Query ${item.id}: ${outcomeNames[state]}"><title>Query ${item.id}: ${escape(item.query)} — ${outcomeNames[state]}</title><rect x="${x}" y="${y}" width="28" height="28" rx="3" fill="${colors[state]}"/><text x="${x + 14}" y="${y + 18}" text-anchor="middle" fill="${state === "both_wrong" ? "#354032" : "#fdfbf7"}" style="font-size:calc(10px * var(--font-scale))">${item.id}</text></a>`;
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
      const text = [
        item.id,
        item.query,
        ...item.gold.map((node) => `${node.id} ${node.name}`),
        ...[left, right].flatMap((method) =>
          item.methods[method].rankings.map(
            (node) => `${node.id} ${node.name}`,
          ),
        ),
      ]
        .join(" ")
        .toLowerCase();
      return matchesOutcome && (!search || text.includes(search));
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
    return `<button class="node-link" data-node="${node.id}">${escape(node.name)} <span aria-hidden="true">↗</span></button>`;
  }

  function renderRanking(item, methodId) {
    const method = data.methods.find((method) => method.id === methodId);
    const result = item.methods[methodId];
    return `<section class="rank-column" aria-label="${escape(method.label)} ranking"><div class="rank-heading"><h4>${escape(method.label)}</h4><div class="rank-summary"><span class="${result.correct ? "yes" : "no"}">Top 1 ${result.correct ? "correct" : "incorrect"}</span><span>Recall@20 ${percent(result.recall20)}</span><span>Predicted correctness ${percent(result.confidence)}</span></div></div><ol class="rankings">${result.rankings.map((node, index) => `<li class="${node.correct ? "is-gold" : ""}"><span class="rank-number">${index + 1}</span><div>${nodeButton(node)}<small>${escape(node.type.replaceAll("_", " "))} · ID ${node.id}<br>Score ${Number(node.score).toPrecision(5)}${node.correct ? ' · <span class="correct-label">Gold answer</span>' : ""}</small></div></li>`).join("")}</ol></section>`;
  }

  function renderDetail() {
    if (!filteredCases().length) {
      $("query-detail").innerHTML =
        '<p class="empty-state">No queries match these filters. Reset the filters to continue.</p>';
      return;
    }
    const item = data.cases.find((item) => item.id === selectedId);
    const state = outcome(item.methods[left], item.methods[right]);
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

  function renderThreshold() {
    const threshold = Number($("threshold").value) / 100;
    const accepted = data.cases.filter(
      (item) => item.methods.rrf_full.confidence >= threshold,
    );
    const correct = accepted.filter(
      (item) => item.methods.rrf_full.correct,
    ).length;
    $("threshold-value").textContent = `${Math.round(threshold * 100)}%`;
    $("threshold-result").innerHTML =
      `<span><strong>${accepted.length}</strong> / 98 accepted</span><span>${accepted.length ? `<strong>${percent(correct / accepted.length)}</strong> accuracy · ${correct} correct` : "No accepted answers; accuracy undefined"}</span>`;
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
    document.addEventListener("change", (event) => {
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
    });
    document.addEventListener("input", (event) => {
      if (event.target.id === "search") {
        renderList();
        renderDetail();
      }
      if (event.target.id === "threshold") renderThreshold();
    });
    document.addEventListener("click", async (event) => {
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
      if (document.getElementById("ui-content").isContentEditable) return;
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

  async function init() {
    try {
      const response = await fetch("./research-data.json");
      if (!response.ok)
        throw new Error(`Data request failed: ${response.status}`);
      data = await response.json();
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
      renderThreshold();
      attachEvents();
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
