# Changelog

## [1.1.0](https://github.com/seedon198/orbit/releases/tag/v1.1.0) · 2026-12-20

### Added

- HexGuard viewer, responsive scene list, custom Orbit mark and illustrated documentation.
- Key-free Aral Sea replay with ten NASA Terra MODIS images and a static GitHub Pages build.
- Keyboard and touch timeline navigation, offline API tests and browser checks.

### Fixed

- Sorting keeps the chosen scene selected. Playback from the last day restarts at the first day. Changing filters discards stale responses.
- Planet searches distinguish empty results, partial results and upstream failures. A warning indicates additional result pages.
- Corrected SkySat collection identifiers and image service URLs. Credentials stay out of tile query strings and error messages.
- Removed startup Planet calls and debug mode. Added request validation, timeouts and loopback host checks.

### Compatibility

Use Python 3.11–3.14. Legacy Sentinel-2 and Landsat options start unchecked. The search endpoint accepts the former SkySat spelling. The original v1.0.0 tag and commit history are preserved.

## [1.0.0](https://github.com/seedon198/orbit/tree/v1.0.0)

Original local Flask viewer with Leaflet drawing tools, Planet search, image overlays and a playback timeline.
