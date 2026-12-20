<h1 align="center">
  <img src="docs/brand/orbit.svg" width="100%" alt="Orbit by HexGuard Security">
</h1>

<p align="center">
  <a href="https://seedon198.github.io/orbit/"><b>Try the replay</b></a> &nbsp; · &nbsp;
  <a href="docs/README.md">Documentation</a> &nbsp; · &nbsp;
  <a href="docs/gallery.md">Screenshots</a> &nbsp; · &nbsp;
  <a href="docs/api.md">Local API</a> &nbsp; · &nbsp;
  <a href="https://github.com/seedon198/orbit/releases">Releases</a> &nbsp; · &nbsp;
  <a href="https://github.com/seedon198/orbit/discussions">Discussions</a> &nbsp; · &nbsp;
  <a href="SECURITY.md">Security</a>
</p>

Orbit is a local satellite imagery viewer from HexGuard Security. Draw an area on a map, search Planet’s catalog, and play acquisitions in date order. Select a different scene from the same day or fade the imagery over the basemap to check what changed.

[![Orbit showing the Aral Sea in August 2018 with ten Terra MODIS observations on the timeline](docs/screenshots/replay.png)](https://seedon198.github.io/orbit/)

**Watch a shoreline move.** [Open the Aral Sea replay](https://seedon198.github.io/orbit/) and press **Play**. Compare the eastern basin in 2000, 2014 and 2018. The yellow line marks the approximate 1960 shoreline. The ten images come from [NASA Earth Observatory](https://science.nasa.gov/earth/earth-observatory/world-of-change/aral-sea/). You can try the viewer without a Planet account.

## Run Orbit locally

Use Python 3.11–3.14 and a modern browser. On macOS or Linux, run the following in a terminal.

```sh
git clone https://github.com/seedon198/orbit.git
cd orbit
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open the [local replay](http://127.0.0.1:5000/?demo=1). All demo assets ship with the checkout. See [installation](docs/README.md#installation) for Windows and alternate ports.

### Search Planet

1. Stop Orbit with **Ctrl+C**. Copy `.env.example` to `.env`, set `PLANET_API_KEY` to your [Planet API key](https://docs.planet.com/develop/authentication/), and restart with `python app.py`.
2. Open [Planet search](http://127.0.0.1:5000/). Zoom in, select the rectangle tool, and drag across a small area. You can also draw a polygon or circle, or place a point and enter a radius.
3. Choose sources, dates and a cloud limit. Select **Search**. Orbit opens the newest acquisition day. Click a card to inspect a specific scene.
4. Focus the timeline and use **←** and **→** to move between days. Adjust opacity to compare the overlay with the map.

[![A rectangle drawn near the French Riviera on the Planet search screen](docs/screenshots/live.png)](docs/gallery.md)

*Area selection near Cannes. Basemap © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).*

## What the timeline shows

Each dot represents one UTC day with imagery. Days are equally spaced even when acquisitions are months apart. For multiple scenes on one day, Orbit prefers the higher-priority source, then lower reported cloud cover, then the latest acquisition. [Read the selection rules](docs/README.md#reading-results).

Orbit requests up to **250 recent scenes per source**. A warning tells you when more pages exist or a source fails. Account permissions determine which previews and tiles you can see. Orbit displays visual previews for inspection. It does not measure change or download full-resolution analytical products.

## Where data goes

The Flask server keeps the Planet key on your machine and authenticates requests to Planet. Planet receives search geometry, filters and image requests. In search mode your browser requests basemap tiles from OpenStreetMap, which reveals the area in view. Keep Orbit on loopback. [Security and reporting](SECURITY.md) · [API and data flow](docs/api.md)

## Get involved

Ask a question in [Discussions](https://github.com/seedon198/orbit/discussions), [report a reproducible problem](https://github.com/seedon198/orbit/issues/new/choose), or pick an [open issue](https://github.com/seedon198/orbit/issues). The [contributor guide](CONTRIBUTING.md) covers offline tests and browser checks.

Orbit’s code is available under the [MIT license](LICENSE). See [credits](docs/credits.md) for imagery, mapping, fonts and third-party libraries. To cite a result, record the Orbit [version](CITATION.cff), source, acquisition date and scene identifier.
