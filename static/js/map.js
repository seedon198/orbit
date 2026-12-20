// map.js — Leaflet map initialisation, draw controls, tile overlay management
// Depends on Leaflet and Leaflet.draw.
// Exposes: window.MapModule

(function () {
  "use strict";

  const earthRadius = 6371000;

  // Approximate a geodesic circle with a closed GeoJSON ring.
  function circleToPolygon(lat, lng, radiusMeters, numPoints = 64) {
    const coords = [];
    const d = radiusMeters / earthRadius; // angular distance in radians
    const lat1 = (lat * Math.PI) / 180;
    const lng1 = (lng * Math.PI) / 180;
    for (let i = 0; i < numPoints; i++) {
      const angle = (2 * Math.PI * i) / numPoints;
      const lat2 = Math.asin(
        Math.sin(lat1) * Math.cos(d) +
          Math.cos(lat1) * Math.sin(d) * Math.cos(angle)
      );
      const lng2 =
        lng1 +
        Math.atan2(
          Math.sin(angle) * Math.sin(d) * Math.cos(lat1),
          Math.cos(d) - Math.sin(lat1) * Math.sin(lat2)
        );
      coords.push([(lng2 * 180) / Math.PI, (lat2 * 180) / Math.PI]);
    }
    coords.push(coords[0]); // close ring
    return { type: "Polygon", coordinates: [coords] };
  }

  const isDemo = document.documentElement.classList.contains("demo");
  const outline = { color: "#ff5a1f", weight: 2, fillOpacity: 0.12 };
  let map, drawnLayer, tileLayer, drawHandler;

  function init() {
    const options = isDemo
      ? { crs: L.CRS.Simple, minZoom: -4, maxZoom: 3, zoomSnap: 0.1 }
      : { minZoom: 2, maxZoom: 22, maxBounds: [[-85.06, -180], [85.06, 180]] };
    map = L.map("map", { ...options, zoomControl: false });
    if (!isDemo) {
      map.setView([20, 0], 3);
      L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        className: "basemap",
        attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
        maxNativeZoom: 19,
        maxZoom: 22,
        noWrap: true,
      }).addTo(map);
      map.on(L.Draw.Event.CREATED, onDraw);
      map.on(L.Draw.Event.DRAWSTOP, function () {
        drawHandler = null;
        highlightMode("pan");
      });
      document.querySelectorAll(".draw-btn").forEach(function (btn) {
        btn.addEventListener("click", function () {
          if (btn.dataset.mode === "clear") clearDraw();
          else setDrawMode(btn.classList.contains("active") ? "pan" : btn.dataset.mode);
        });
      });
      highlightMode("pan");
    }
    L.control.zoom({ position: "topleft" }).addTo(map);
  }

  function highlightMode(mode) {
    document.querySelectorAll(".draw-btn").forEach(function (btn) {
      const active = btn.dataset.mode === mode;
      btn.classList.toggle("active", active);
      if (btn.dataset.mode !== "clear") btn.setAttribute("aria-pressed", active);
    });
  }

  function setDrawMode(mode) {
    if (drawHandler) drawHandler.disable();
    if (mode === "pan" || isDemo) return;

    const options = { shapeOptions: { ...outline } };
    if (mode === "polygon") {
      drawHandler = new L.Draw.Polygon(map, { ...options, allowIntersection: false });
    } else if (mode === "rectangle") {
      drawHandler = new L.Draw.Rectangle(map, options);
    } else if (mode === "circle") {
      drawHandler = new L.Draw.Circle(map, options);
    } else if (mode === "marker") {
      drawHandler = new L.Draw.Marker(map, {
        icon: L.divIcon({
          className: "orbit-point",
          iconSize: [18, 18],
          html: '<svg viewBox="0 0 18 18"><circle cx="9" cy="9" r="7" fill="#ff5a1f" stroke="#ede9e1" stroke-width="2"/></svg>',
        }),
      });
    } else return;

    drawHandler.enable();
    highlightMode(mode);
  }

  function clearDraw() {
    setDrawMode("pan");
    if (drawnLayer) map.removeLayer(drawnLayer);
    drawnLayer = null;
    window.MapModule.onGeometryReady(null);
  }

  function onDraw(event) {
    let layer = event.layer;
    if (event.layerType === "marker") {
      const input = window.prompt("Search radius in meters", "1000");
      if (input === null) return;
      const radius = Number(input);
      if (!Number.isFinite(radius) || radius <= 0) {
        window.showToast("Enter a positive radius in meters.");
        return;
      }
      layer = L.circle(layer.getLatLng(), { ...outline, radius });
    }

    let geometry;
    if (layer instanceof L.Circle) {
      const center = layer.getLatLng();
      // A ring enclosing a pole would wrap around the map.
      const toPole = (90 - Math.abs(center.lat)) * Math.PI / 180 * earthRadius;
      if (layer.getRadius() >= toPole) {
        window.showToast("Choose a smaller radius that excludes the poles.");
        return;
      }
      geometry = circleToPolygon(center.lat, center.lng, layer.getRadius());
    } else {
      geometry = layer.toGeoJSON(false).geometry;
    }
    const ring = geometry.coordinates[0];
    if (ring.some(([lon, lat]) => !Number.isFinite(lon) || !Number.isFinite(lat) ||
      Math.abs(lon) > 180 || Math.abs(lat) > 90)) {
      window.showToast("Draw an area inside the map, on one side of the date line.");
      return;
    }

    // Keep the previous area and results if the new drawing was cancelled.
    if (drawnLayer) map.removeLayer(drawnLayer);
    drawnLayer = layer.setStyle(outline).addTo(map);
    window.MapModule.onGeometryReady(geometry);
  }

  function setTileLayer(tileUrl, opacity = 0.8) {
    if (tileLayer) map.removeLayer(tileLayer);
    tileLayer = null;
    if (typeof tileUrl !== "string") return;

    if (isDemo && tileUrl.startsWith("./static/demo/")) {
      tileLayer = L.imageOverlay(tileUrl, window.demoBounds, { opacity });
    } else if (!isDemo && tileUrl.startsWith("/api/tiles/")) {
      tileLayer = L.tileLayer(tileUrl, { opacity, maxZoom: 22, noWrap: true, attribution: "© Planet" });
    } else return;

    const layer = tileLayer;
    layer.once("tileerror error", function () {
      if (tileLayer === layer) window.ResultsModule.onTileError();
    });
    layer.addTo(map);
  }

  function setOpacity(value) {
    if (tileLayer) tileLayer.setOpacity(value);
  }

  window.MapModule = {
    get map() { return map; },
    isDemo,
    init,
    setDrawMode,
    clearDraw,
    setTileLayer,
    setOpacity,
    onGeometryReady: null,
  };
  document.addEventListener("DOMContentLoaded", init);
})();
