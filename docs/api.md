# Local API and data flow

![Orbit requests basemap tiles from OpenStreetMap in the browser and contacts Planet through Flask](brand/flow.svg)

Run [Orbit locally](README.md#installation) before using these routes. Flask serves one trusted user on `127.0.0.1:5000`. It has no login or per-user authorization. Keep it off shared networks.

- `GET /` renders the search viewer. Leaflet requests tiles directly from OpenStreetMap. The server waits for a search before contacting Planet.
- `GET /?demo=1` loads the bundled NASA frames. The [Pages build](../scripts/build_demo.py) renders this view with local assets and links to the repository in place of live controls.
- `POST /api/search` checks the input, looks up available item types and sends one [Planet quick search](https://docs.planet.com/develop/apis/data/item-search/) per available source. The browser receives scene metadata and local preview URLs.

## Search example

The following request uses your configured Planet account. It asks for PlanetScope imagery over a small rectangle near Cannes.

```sh
curl --json '{
  "geometry": {
    "type": "Polygon",
    "coordinates": [[[7.00,43.55],[7.03,43.55],[7.03,43.57],[7.00,43.57],[7.00,43.55]]]
  },
  "item_types": ["PSScene"],
  "date_from": "2025-08-01T00:00:00Z",
  "date_to": "2025-08-31T23:59:59.999999Z",
  "cloud_max": 0.2
}' http://127.0.0.1:5000/api/search
```

Send JSON with all five fields. Maximum body size is 256 KiB.

| Field | Meaning |
| --- | --- |
| `geometry` | GeoJSON Point or Polygon. Positions are longitude then latitude in degrees. Close each ring and include at least three distinct vertices. |
| `item_types` | Nonempty list of [source identifiers](README.md#sources). Duplicate entries collapse. The old `SkySat-Collect` spelling maps to `SkySatCollect`. |
| `date_from`, `date_to` | Inclusive ISO 8601 timestamps with a timezone. The start must precede or equal the end. |
| `cloud_max` | Fraction from 0 to 1. Only applicable sources receive this filter. |

### Response

This illustrative response uses a fictitious scene ID.

```json
{
  "count": 1,
  "results": [{
    "id": "sample",
    "item_type": "PSScene",
    "acquired": "2025-08-10T09:30:00Z",
    "cloud_cover": 0.06,
    "gsd": 3.1,
    "thumbnail_url": "/api/thumbnail/PSScene/sample",
    "tile_url": "/api/tiles/PSScene/sample/{z}/{x}/{y}.png"
  }],
  "warnings": []
}
```

The server sorts by source priority, newest acquisition and smaller GSD. The viewer initially sorts by recency across all sources. The count covers only returned scenes. Check `warnings` for unavailable sources, partial failures or more than one page of results. The client currently fetches the first 250 matches per source.

### Image routes

Use the returned local URLs for thumbnails and XYZ tiles. Replace the tile placeholders with integer coordinates at zoom 0–22. The server authenticates to Planet using HTTP Basic over HTTPS and returns PNG, JPEG or WebP. It sets `Cache-Control: no-store` on API responses.

### Errors

An error response from the search handler contains an `error` string. A successful search with zero matches returns HTTP 200 and an empty list.

| HTTP status | Cause |
| --- | --- |
| 400 / 413 | Invalid search or tile parameters, Planet rejection, or oversized request |
| 403 | Planet denied access or the browser initiated a cross-site API request |
| 404 | Unavailable image or unknown route |
| 429 | Upstream rate limit |
| 502 / 504 | Provider failure, invalid response or timeout |
| 503 | Missing or unusable local API key |

The client uses a five-second connection timeout and a twenty-second read timeout per request. Several sources can take longer in total.
