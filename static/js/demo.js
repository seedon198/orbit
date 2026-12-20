// NASA Earth Observatory frames use YYYY + day of year in their file names.
// Keep the published image in pixel space. It has no georeferencing metadata.
document.addEventListener("DOMContentLoaded", () => {
  const frames = ["2000238", "2002232", "2004229", "2006227", "2008231",
    "2010238", "2012232", "2014231", "2016234", "2018233"];
  const map = MapModule.map;
  window.demoBounds = L.latLngBounds([[0, 0], [720, 720]]);
  function fit() {
    map.fitBounds(window.demoBounds, { padding: [12, 12], animate: false });
  }
  fit();
  map.setMaxBounds(window.demoBounds);
  map.on("resize", fit);
  document.getElementById("fit").addEventListener("click", fit);
  map.attributionControl.addAttribution("NASA Earth Observatory");
  AppState.currentOpacity = 1;
  AppState.setResults(frames.map(id => {
    const date = new Date(Date.UTC(Number(id.slice(0, 4)), 0, Number(id.slice(4))));
    const url = "./static/demo/" + id + ".jpg";
    return { id, acquired: date.toISOString().slice(0, 10), item_type: "Terra / MODIS",
      thumbnail_url: url, tile_url: url };
  }));
});
