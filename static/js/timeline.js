// One stop per UTC day. The slider, calendar and cards share the same selection.
(function () {
  "use strict";

  const byDay = new Map();
  const interval = 1500;
  let dates = [];
  let current = -1;
  let timer = null;
  let calendar = null;

  function day(result) {
    return window.ResultsModule.acquired(result).slice(0, 10);
  }

  function bestOfDay(a, b) {
    const { results } = window.AppState;
    const { priority } = window.ResultsModule;
    return priority(results[a]) - priority(results[b]) ||
      (results[a].cloud_cover ?? Infinity) - (results[b].cloud_cover ?? Infinity) ||
      Date.parse(results[b].acquired) - Date.parse(results[a].acquired);
  }

  function init(results) {
    stopPlay();
    byDay.clear();
    results.forEach(function (result, index) {
      const date = day(result);
      if (!date) return;
      if (!byDay.has(date)) byDay.set(date, []);
      byDay.get(date).push(index);
    });
    dates = Array.from(byDay.keys()).sort();
    for (const indices of byDay.values()) indices.sort(bestOfDay);
    buildSlider();
    initCalendar();
    document.getElementById("timeline-info").textContent =
      results.length + (results.length === 1 ? " image" : " images") +
      " across " + dates.length + (dates.length === 1 ? " date" : " dates");

    if (dates.length) jumpToDateIdx(dates.length - 1);
    else showPosition(-1);
  }

  function percentage(index) {
    return (index > 0 ? index * 100 / (dates.length - 1) : 0) + "%";
  }

  function buildSlider() {
    const track = document.getElementById("slider-track");
    track.querySelectorAll(".timeline-dot").forEach(dot => dot.remove());
    track.tabIndex = dates.length > 1 ? 0 : -1;
    track.setAttribute("aria-disabled", dates.length < 2);
    track.setAttribute("aria-valuemax", Math.max(0, dates.length - 1));
    document.getElementById("label-start").textContent = dates[0] || "";
    document.getElementById("label-end").textContent = dates.at(-1) || "";
    document.getElementById("btn-play").disabled = dates.length < 2;
    document.getElementById("calendar-btn").disabled = !dates.length;

    dates.forEach(function (date, index) {
      const dot = document.createElement("div");
      const best = window.AppState.results[byDay.get(date)[0]];
      dot.className = "timeline-dot " + (best.item_type === "SkySatCollect" ? "skysat" : "other");
      dot.style.left = percentage(index);
      dot.title = date;
      track.appendChild(dot);
    });
  }

  function showPosition(index) {
    current = index;
    const label = dates[index] || "";
    const track = document.getElementById("slider-track");
    track.setAttribute("aria-valuenow", Math.max(0, index));
    track.setAttribute("aria-valuetext", label || "No date");
    document.getElementById("slider-fill").style.width = percentage(index);
    document.getElementById("slider-handle").style.left = percentage(index);
    document.getElementById("label-current").textContent = label;
    document.getElementById("current-date-display").textContent = label;
    document.getElementById("btn-first").disabled = !dates.length || index === 0;
    document.getElementById("btn-last").disabled = !dates.length || index === dates.length - 1;
    if (calendar) calendar.setDate(label, false);
  }

  function jumpToDateIdx(index) {
    if (!dates.length) return;
    const date = dates[Math.max(0, Math.min(dates.length - 1, index))];
    window.ResultsModule.selectResult(byDay.get(date)[0]);
  }

  // Card selection updates the timeline without re-selecting the day's default.
  function jumpToResult(result) {
    showPosition(dates.indexOf(day(result)));
  }

  function initCalendar() {
    if (calendar) calendar.destroy();
    calendar = null;
    document.getElementById("calendar-input").value = "";
    if (!dates.length) return;
    calendar = flatpickr("#calendar-input", {
      positionElement: document.getElementById("calendar-btn"),
      enable: dates,
      dateFormat: "Y-m-d",
      onChange: function (_, date) {
        stopPlay();
        const index = dates.indexOf(date);
        if (index >= 0) jumpToDateIdx(index);
      },
    });
  }

  function setPlaying(playing) {
    const btn = document.getElementById("btn-play");
    btn.classList.toggle("playing", playing);
    btn.title = playing ? "Pause" : "Play";
    btn.setAttribute("aria-label", btn.title);
  }

  function stopPlay() {
    clearTimeout(timer);
    timer = null;
    setPlaying(false);
  }

  function scheduleNext() {
    clearTimeout(timer);
    timer = setTimeout(function () {
      jumpToDateIdx(current + 1);
      if (current === dates.length - 1) stopPlay();
      else scheduleNext();
    }, interval / window.AppState.speed);
  }

  function togglePlay() {
    if (timer !== null) return stopPlay();
    if (dates.length < 2) return;
    // Searches open on the newest date. Replay should start from the beginning.
    if (current < 0 || current === dates.length - 1) jumpToDateIdx(0);
    setPlaying(true);
    scheduleNext();
  }

  function initTrack() {
    const track = document.getElementById("slider-track");
    track.setAttribute("role", "slider");
    track.setAttribute("aria-label", "Imagery date");
    track.setAttribute("aria-valuemin", "0");
    track.style.touchAction = "none";

    function seek(event) {
      const rect = track.getBoundingClientRect();
      const fraction = (event.clientX - rect.left) / rect.width;
      const index = Math.max(0, Math.min(dates.length - 1, Math.round(fraction * (dates.length - 1))));
      if (current !== index) jumpToDateIdx(index);
    }

    track.addEventListener("pointerdown", function (event) {
      if (!dates.length || event.button !== 0 || !event.isPrimary) return;
      stopPlay();
      track.setPointerCapture(event.pointerId);
      seek(event);
    });
    track.addEventListener("pointermove", function (event) {
      if (track.hasPointerCapture(event.pointerId)) seek(event);
    });
    track.addEventListener("keydown", function (event) {
      const keys = {
        ArrowLeft: current - 1, ArrowDown: current - 1, Home: 0,
        ArrowRight: current + 1, ArrowUp: current + 1, End: dates.length - 1,
      };
      if (!Number.isInteger(keys[event.key])) return;
      event.preventDefault();
      stopPlay();
      jumpToDateIdx(keys[event.key]);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    initTrack();
    init([]);
    document.getElementById("btn-play").addEventListener("click", togglePlay);
    document.getElementById("btn-first").addEventListener("click", function () {
      stopPlay();
      jumpToDateIdx(0);
    });
    document.getElementById("btn-last").addEventListener("click", function () {
      stopPlay();
      jumpToDateIdx(dates.length - 1);
    });
    document.getElementById("calendar-btn").addEventListener("click", function () {
      stopPlay();
      if (calendar) calendar.open();
    });
    const speeds = document.querySelectorAll(".speed-btn");
    speeds.forEach(function (btn) {
      btn.setAttribute("aria-pressed", btn.classList.contains("active"));
      btn.addEventListener("click", function () {
        speeds.forEach(function (item) {
          item.classList.toggle("active", item === btn);
          item.setAttribute("aria-pressed", item === btn);
        });
        window.AppState.speed = Number(btn.dataset.speed);
        if (timer !== null) scheduleNext();
      });
    });
  });

  window.TimelineModule = { init, jumpToResult, stopPlay };
})();
