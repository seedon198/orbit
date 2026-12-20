// Search controls, active request and shared state.
(function () {
  "use strict";

  let activeRequest = null;
  let toastTimer;
  window.AppState = {
    geometry: null,
    results: [],
    currentIndex: -1,
    sortMode: "recent",
    speed: 1,
    currentOpacity: 0.8,
  };

  window.showToast = function (message) {
    const toast = document.getElementById("toast");
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 4500);
  };

  function getSelectedSources() {
    const checked = document.querySelectorAll("#source-popover input:checked");
    return Array.from(checked, input => input.value);
  }

  function initSourceSelector() {
    const toggle = document.getElementById("source-toggle");
    const popover = document.getElementById("source-popover");
    const label = document.getElementById("source-label");
    const inputs = popover.querySelectorAll("input[type=checkbox]");

    function setOpen(open) {
      popover.classList.toggle("open", open);
      toggle.setAttribute("aria-expanded", open);
    }

    function updateLabel() {
      const count = getSelectedSources().length;
      if (count === inputs.length) label.textContent = "All sources";
      else if (!count) label.textContent = "None";
      else label.textContent = count + (count === 1 ? " source" : " sources");
    }

    setOpen(false);
    updateLabel();
    toggle.addEventListener("click", () => setOpen(!popover.classList.contains("open")));
    document.addEventListener("click", function (event) {
      if (!toggle.contains(event.target) && !popover.contains(event.target)) setOpen(false);
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && popover.classList.contains("open")) {
        setOpen(false);
        toggle.focus();
      }
    });
    popover.addEventListener("change", function () {
      updateLabel();
      filtersChanged();
    });
  }

  function initDateRange() {
    const now = new Date();
    const oneYearAgo = new Date(now);
    oneYearAgo.setUTCFullYear(now.getUTCFullYear() - 1);
    const options = { dateFormat: "Y-m-d", onChange: filtersChanged };
    flatpickr("#date-from", { ...options, defaultDate: oneYearAgo.toISOString().slice(0, 10) });
    flatpickr("#date-to", { ...options, defaultDate: now.toISOString().slice(0, 10) });
  }

  function initSliders() {
    const cloud = document.getElementById("cloud-slider");
    const opacity = document.getElementById("opacity-slider");
    function updateCloud() {
      document.getElementById("cloud-value").textContent = cloud.value + "%";
    }
    function updateOpacity() {
      const value = Number(opacity.value) / 100;
      document.getElementById("opacity-value").textContent = opacity.value + "%";
      window.AppState.currentOpacity = value;
      window.MapModule.setOpacity(value);
    }
    cloud.addEventListener("input", updateCloud);
    cloud.addEventListener("change", filtersChanged);
    opacity.addEventListener("input", updateOpacity);
    updateCloud();
    updateOpacity();
  }

  function setResults(results, warnings = [], emptyText) {
    window.AppState.results = results;
    window.AppState.currentIndex = -1;
    window.MapModule.setTileLayer(null);
    const warning = document.getElementById("results-warning");
    warning.textContent = warnings.join(" ");
    warning.hidden = !warnings.length;
    window.ResultsModule.render(results, emptyText);
    window.TimelineModule.init(results);
  }

  function setBusy(busy) {
    const btn = document.getElementById("search-btn");
    btn.disabled = busy;
    btn.setAttribute("aria-busy", busy);
    const label = btn.querySelector("[data-label]") || btn;
    label.textContent = busy ? "Searching…" : "Search";
  }

  function filtersChanged() {
    if (activeRequest) {
      activeRequest.abort();
      activeRequest = null;
      setBusy(false);
    }
    setResults([], [], window.AppState.geometry
      ? "Select Search to find scenes within these bounds."
      : "Draw an area on the map, then select Search to find imagery.");
  }

  function coordinates(point) {
    const lat = Math.abs(point.lat).toFixed(4) + (point.lat < 0 ? "°S" : "°N");
    const lon = Math.abs(point.lng).toFixed(4) + (point.lng < 0 ? "°W" : "°E");
    return lat + "  " + lon;
  }

  window.MapModule.onGeometryReady = function (geometry, bounds) {
    window.AppState.geometry = geometry;
    document.getElementById("area-details").hidden = !bounds;
    if (bounds) {
      document.getElementById("area-nw").textContent = coordinates(bounds.getNorthWest());
      document.getElementById("area-se").textContent = coordinates(bounds.getSouthEast());
    }
    filtersChanged();
  };

  async function doSearch() {
    const { geometry } = window.AppState;
    const sources = getSelectedSources();
    const dateFrom = document.getElementById("date-from").value;
    const dateTo = document.getElementById("date-to").value;
    if (!geometry) return window.showToast("Draw an area on the map first.");
    if (!sources.length) return window.showToast("Select at least one image source.");
    if (!dateFrom || !dateTo) return window.showToast("Set a date range.");
    if (dateFrom > dateTo) return window.showToast("The start date must be on or before the end date.");

    const request = new AbortController();
    activeRequest = request;
    setBusy(true);
    setResults([], [], "Searching for imagery…");
    let response, data;
    try {
      response = await fetch("/api/search", {
        method: "POST",
        signal: request.signal,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          geometry,
          item_types: sources,
          date_from: dateFrom + "T00:00:00Z",
          date_to: dateTo + "T23:59:59.999999Z",
          cloud_max: Number(document.getElementById("cloud-slider").value) / 100,
        }),
      });
      data = await response.json().catch(() => null);
      if (activeRequest !== request) return;
    } catch {
      if (activeRequest === request) {
        setResults([], [], "Could not load imagery. Check the server and try again.");
      }
      return;
    } finally {
      if (activeRequest === request) {
        activeRequest = null;
        setBusy(false);
      }
    }
    if (!response.ok || !Array.isArray(data?.results)) {
      setResults([], [], data?.error || "Search failed. Check the server and try again.");
      return;
    }
    setResults(data.results, data.warnings);
  }

  document.addEventListener("DOMContentLoaded", function () {
    initSourceSelector();
    initDateRange();
    initSliders();
    document.getElementById("search-btn").addEventListener("click", doSearch);
  });
})();
