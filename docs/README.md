# Orbit field guide

[Replay](https://seedon198.github.io/orbit/) · [Gallery](gallery.md) · [API and architecture](api.md) · [Data credits](credits.md) · [Release history](../CHANGELOG.md)

## Installation

Install Python 3.11–3.14. Clone [Orbit](https://github.com/seedon198/orbit) or extract the source archive from a release, then open a terminal in the repository root.

On macOS or Linux, run these commands.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

On Windows, use PowerShell. Calling the virtual environment’s Python directly avoids changing execution policy.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Open [the local replay](http://127.0.0.1:5000/?demo=1). Use **Ctrl+C** in the terminal to stop Orbit. If port 5000 is in use, run `python -m flask --app app run --port 5050` with the virtual environment active and use [port 5050](http://127.0.0.1:5050/?demo=1).

## First replay

The [online demo](https://seedon198.github.io/orbit/) and local replay share ten Terra MODIS images. A good first comparison is the South Aral Sea.

1. Press **First date** to show August 2000. Locate the water east of the long island.
2. Choose **2014-08-19** in the scene list. Follow the same stretch of shoreline using the yellow 1960 outline as a reference.
3. Press **Last date** for August 2018. Press **Play** to restart from 2000. Speed buttons change the delay between frames.
4. Zoom in and pan across the selected image. **Fit image** restores the full frame.

These are published illustrations in pixel coordinates. Their scale bars and outlines are part of the original images. They cannot supply a search polygon or precise area measurements. Read [NASA’s account of the water diversions and changing lake levels](https://science.nasa.gov/earth/earth-observatory/world-of-change/aral-sea/).

## Set up live search

Use your own [Planet credentials](https://docs.planet.com/develop/authentication/). In the repository root, copy `.env.example` to `.env` once, replace the placeholder, and restart the server. An existing environment variable takes precedence over the file. Keep the key out of shell history, issue reports and screenshots.

The local [search screen](http://127.0.0.1:5000/) starts in pan mode. Basemap requests begin when you open this screen. Search submits your drawn geometry to Planet. The public demo has no key field and no Planet backend.

| Tool | Gesture |
| --- | --- |
| Polygon | Click each corner, then click the first point to close the shape. |
| Rectangle | Drag from one corner to the opposite corner. |
| Circle | Drag from the centre to the edge. |
| Point | Click the centre and enter a positive radius in metres. |
| Clear | Remove the current area, imagery and results. |

A new drawing replaces the previous area. Changing search filters clears old results. For a region crossing 180° longitude, search each side separately. Circles become polygons with 64 edges.

### Sources

Orbit checks the catalog at search time. [Planet item types](https://docs.planet.com/develop/apis/data/items/) and access can vary. Search permissions and [tile access](https://docs.planet.com/develop/apis/tiles/) can differ.

| Viewer | Planet identifier | Max cloud filter |
| --- | --- | --- |
| SkySat | `SkySatCollect` | No |
| PlanetScope | `PSScene` | Yes |
| Sentinel-2 (legacy) | `Sentinel2L1C` | Yes, when available |
| Landsat 8 (legacy) | `Landsat8L1T` | No |

The legacy entries are kept for compatibility. They are off by default and may be absent from the catalog. Set **Max cloud** to 100% to remove the upper restriction on known cloud fractions. A scene’s cloud fraction describes the whole scene, so your selected area can still be obscured.

## Reading results

- **Recent** orders cards by acquisition time. **Priority** orders sources as listed above, then newest first. Reordering preserves the chosen scene.
- **GSD** means ground sample distance in metres per pixel. Smaller values indicate finer sampling. A dash means the metadata is missing. The preview can be downsampled.
- **Timeline** starts on the latest UTC day. On each day the first source in the table wins, followed by the lowest cloud fraction, then the newest acquisition. A missing fraction ranks after known values. Select a card to override this choice.
- **Controls** support dragging, arrow keys, Home, End and the calendar. Playback advances one acquisition day at a time. One second of playback has no fixed relationship to elapsed calendar time.

## Troubleshooting

| Symptom | Next check |
| --- | --- |
| Key missing or access denied | Restart after editing `.env`. Check account permissions and any existing environment variable. |
| No matching scenes | Expand the dates, increase the cloud limit, or switch sources. Check warnings for partial searches. |
| Some dates missing | A source may have more than 250 matches. Search a narrower window. |
| Preview appears but tiles fail | Check scene coverage, account permissions and zoom level. A match can overlap only part of the view. |
| Rate limited or timeout | Pause playback and wait before retrying a smaller search. |
| Blank map | Check access to tile.openstreetmap.org. The local replay works without a basemap. |

For additional help, use [Discussions](https://github.com/seedon198/orbit/discussions). Keep private coordinates and credentials out of public posts.
