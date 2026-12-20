// Result cards and timeline both use indices in the original search response.
// Sorting only moves the cards. It never changes the selection or the timeline.
(function () {
  "use strict";

  const sources = ["SkySatCollect", "PSScene", "Sentinel2L1C", "Landsat8L1T"];
  let cards = [];
  let selected = null;

  function priority(result) {
    const index = sources.indexOf(result.item_type);
    return index < 0 ? sources.length : index;
  }

  function acquired(result) {
    const time = Date.parse(result.acquired);
    return Number.isFinite(time) ? new Date(time).toISOString() : "";
  }

  function sortCards() {
    const list = document.getElementById("results-list");
    const { results, sortMode } = window.AppState;
    const order = results.map((result, index) => ({
      index,
      rank: sortMode === "priority" ? priority(result) : 0,
      time: acquired(result),
    }));
    order.sort((a, b) => a.rank - b.rank || b.time.localeCompare(a.time));
    for (const entry of order) list.appendChild(cards[entry.index]);
    if (selected) selected.scrollIntoView({ block: "nearest" });
  }

  function span(className, text) {
    const el = document.createElement("span");
    el.className = className;
    el.textContent = text;
    return el;
  }

  function thumbnail(url) {
    const fallback = span("result-thumb-placeholder", "No preview");
    const prefix = window.MapModule.isDemo ? "./static/demo/" : "/api/thumbnail/";
    if (typeof url !== "string" || !url.startsWith(prefix)) return fallback;
    const img = document.createElement("img");
    img.className = "result-thumb";
    img.alt = "";
    img.loading = "lazy";
    img.addEventListener("error", () => img.replaceWith(fallback));
    img.src = url;
    return img;
  }

  function makeCard(result, index) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "result-card";
    card.classList.toggle("skysat", result.item_type === "SkySatCollect");
    card.dataset.index = index;
    card.setAttribute("aria-pressed", "false");

    const time = acquired(result);
    const dateText = time ? time.slice(0, 16).replace("T", " ") + "Z" : "Date unavailable";
    card.append(
      thumbnail(result.thumbnail_url),
      span("result-type", result.item_type),
      span("result-date", window.MapModule.isDemo ? time.slice(0, 10) : dateText)
    );
    if (!window.MapModule.isDemo) card.appendChild(metadata(result));
    card.addEventListener("click", function () {
      window.TimelineModule.stopPlay();
      selectResult(index);
    });
    return card;
  }

  function metadata(result) {
    const cloud = result.cloud_cover;
    const level = cloud == null ? "unknown" : cloud < 0.1 ? "low" : cloud < 0.3 ? "mid" : "high";
    const meta = span("result-meta", "");
    meta.append(
      span("result-cloud " + level, cloud == null ? "Cloud —" : "Cloud " + Math.round(cloud * 100) + "%"),
      span("result-gsd", result.gsd == null ? "GSD —" : result.gsd + " m GSD")
    );
    return meta;
  }

  function render(results, emptyText = "No imagery found for this area and date range.") {
    const list = document.getElementById("results-list");
    list.replaceChildren();
    selected = null;
    document.getElementById("results-count").textContent =
      results.length + (results.length === 1 ? " result" : " results");
    document.getElementById("sort-toggle").disabled = results.length < 2;
    cards = results.map(makeCard);
    if (!cards.length) {
      const empty = document.createElement("div");
      empty.id = "results-empty";
      empty.textContent = emptyText;
      list.appendChild(empty);
      return;
    }
    sortCards();
    list.scrollTop = 0;
  }

  function selectResult(index) {
    const result = window.AppState.results[index];
    if (!result) return;
    window.AppState.currentIndex = index;
    if (selected) {
      selected.classList.remove("selected");
      selected.setAttribute("aria-pressed", "false");
    }
    selected = cards[index];
    selected.classList.add("selected");
    selected.setAttribute("aria-pressed", "true");
    selected.querySelector(".result-tile-error")?.remove();
    selected.scrollIntoView({ block: "nearest" });
    window.MapModule.setTileLayer(result.tile_url, window.AppState.currentOpacity);
    window.TimelineModule.jumpToResult(result);
  }

  function onTileError() {
    if (selected && !selected.querySelector(".result-tile-error")) {
      selected.appendChild(span("result-tile-error", "Some tiles unavailable"));
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    const btn = document.getElementById("sort-toggle");
    btn.disabled = cards.length < 2;
    btn.addEventListener("click", function () {
      const state = window.AppState;
      state.sortMode = state.sortMode === "recent" ? "priority" : "recent";
      const label = btn.querySelector("[data-label]") || btn;
      label.textContent = state.sortMode === "recent" ? "Recent ▾" : "Priority ▾";
      sortCards();
    });
  });

  window.ResultsModule = { render, selectResult, onTileError, priority, acquired };
})();
