# Data and software credits

## Aral Sea replay

The ten unmodified 720 × 720 JPEGs under `static/demo/` come from [NASA Earth Observatory’s World of Change collection](https://science.nasa.gov/earth/earth-observatory/world-of-change/aral-sea/all-images/). Orbit samples every other August from 2000 through 2018. The instrument is MODIS aboard Terra. NASA’s [accompanying article](https://science.nasa.gov/earth/earth-observatory/world-of-change/aral-sea/) explains the shoreline reference.

Each filename contains the observation year and three-digit day of year. For example, `2000238.jpg` comes from [aralsea_tmo_2000238.jpg](https://assets.science.nasa.gov/content/dam/science/esd/eo/woc/images/aral/aralsea_tmo_2000238.jpg). The viewer calculates calendar dates in UTC. See [NASA media guidelines](https://www.nasa.gov/nasa-brand-center/images-and-media/) for reuse.

## Maps and commercial imagery

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License. Orbit applies a greyscale filter to the basemap. Follow the [tile usage policy](https://operations.osmfoundation.org/policies/tiles/). The browser tests mock these tiles.

Live imagery comes from [Planet](https://www.planet.com/). Your account and applicable terms govern what you can access and share. The software license grants no additional imagery rights. The demo includes no Planet scenes.

## Included browser assets

| Asset | Upstream | License |
| --- | --- | --- |
| Leaflet 1.9.4 | [leaflet](https://www.npmjs.com/package/leaflet/v/1.9.4) | [BSD-2-Clause](../static/vendor/leaflet/LICENSE) |
| Leaflet.draw 1.0.4 | [leaflet-draw](https://www.npmjs.com/package/leaflet-draw/v/1.0.4) | [MIT](../static/vendor/leaflet-draw/LICENSE) |
| flatpickr 4.6.13 | [flatpickr](https://www.npmjs.com/package/flatpickr/v/4.6.13) | [MIT](../static/vendor/flatpickr/LICENSE.md) |
| Archivo | [Omnibus-Type](https://github.com/Omnibus-Type/Archivo) | [SIL OFL](../static/fonts/archivo-OFL.txt) |
| IBM Plex Mono | [IBM](https://github.com/IBM/plex) | [SIL OFL](../static/fonts/ibm-plex-mono-OFL.txt) |

The font files match [ExoSeeker’s Latin font set](https://github.com/seedon198/exoseeker/tree/main/src/exoseeker/static/fonts). Orbit’s [banner](brand/orbit.svg), [social preview](brand/social.png) and [mark](../static/orbit.svg) follow the [HexGuard design system](https://github.com/HexGuard-Security/hexguard-brand).
