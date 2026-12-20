"""Planet Data and Tile Service requests. Credentials stay on the server."""

import os
import re
from datetime import datetime
from math import isfinite
from typing import ClassVar

import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "https://api.planet.com/data/v1"
PREVIEW_URL = "https://tiles.planet.com/data/v1"
TILE_URL = "https://tiles0.planet.com/data/v1"
ITEM_TYPE_PRIORITY = ["SkySatCollect", "PSScene", "Sentinel2L1C", "Landsat8L1T"]
CLOUD_COVER_TYPES = {"PSScene", "Sentinel2L1C"}
ITEM_ID = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,254}")
TIMEOUT = (5, 20)  # connection, read (seconds)


class PlanetError(Exception):
    """Internal details stay in the exception. Only return a fixed status message."""

    public_messages: ClassVar[dict[int, str]] = {
        400: "Check the selected sources, filters and area size.",
        403: "Planet denied access. Check your API key and account permissions.",
        404: "Planet image unavailable.",
        429: "Planet rate limit reached. Try again later.",
        502: "Could not load a valid response from Planet. Try again later.",
        503: "Set PLANET_API_KEY in .env and restart Orbit.",
        504: "Planet timed out. Try again later.",
    }

    @property
    def public_message(self):
        return self.public_messages.get(self.status, self.public_messages[502])

    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


class UnavailableSources(PlanetError):
    @property
    def public_message(self):
        return "No selected sources are available for this account."


def _request(method, url, **kwargs):
    key = os.getenv("PLANET_API_KEY", "").strip()
    if not key or key == "your_planet_api_key_here" or not key.isascii():
        raise PlanetError("Set PLANET_API_KEY in .env and restart Orbit.", 503)
    try:
        response = requests.request(
            method, url, auth=HTTPBasicAuth(key, ""), timeout=TIMEOUT, **kwargs
        )
    except requests.Timeout:
        raise PlanetError("Planet timed out. Try again later.", 504) from None
    except requests.RequestException:
        raise PlanetError("Could not reach Planet. Check your connection.") from None

    # Never return the upstream response body, URL or request exception.
    if response.status_code == 400:
        raise PlanetError(
            "Planet rejected the request. Check the filters or draw a smaller area.",
            400,
        )
    if response.status_code in (401, 403):
        raise PlanetError(
            "Planet denied access. Check your API key and account permissions.", 403
        )
    if response.status_code == 429:
        raise PlanetError("Planet rate limit reached. Try again later.", 429)
    if response.status_code == 404 and url.startswith((PREVIEW_URL, TILE_URL)):
        raise PlanetError("Planet image unavailable.", 404)
    if response.status_code != 200:
        raise PlanetError("Planet returned an unexpected response.")
    return response


def _json_list(response, field):
    try:
        body = response.json()
    except ValueError:
        raise PlanetError("Invalid JSON from Planet.") from None
    if not isinstance(body, dict) or not isinstance(body.get(field), list):
        raise PlanetError("Incomplete response from Planet.")
    return body


def get_available_item_types():
    """Look up catalog types only when the user submits a search."""
    response = _request("GET", f"{BASE_URL}/item-types")
    items = _json_list(response, "item_types")["item_types"]
    return [item["id"] for item in items if isinstance(item, dict) and "id" in item]


def build_filter(geometry, date_from, date_to, cloud_max, item_type):
    """Build a Planet AndFilter for a single item type search."""
    filters = [
        {
            "type": "GeometryFilter",
            "field_name": "geometry",
            "config": geometry,
        },
        {
            "type": "DateRangeFilter",
            "field_name": "acquired",
            "config": {"gte": date_from, "lte": date_to},
        },
    ]
    if item_type in CLOUD_COVER_TYPES:
        filters.append(
            {
                "type": "RangeFilter",
                "field_name": "cloud_cover",
                "config": {"lte": cloud_max},
            }
        )
    return {"type": "AndFilter", "config": filters}


def sort_results(results):
    """Sort by: item type priority → acquired desc → gsd asc."""
    priority = {t: i for i, t in enumerate(ITEM_TYPE_PRIORITY)}

    def sort_key(r):
        acquired = r.get("acquired") or ""
        try:
            ts = datetime.fromisoformat(acquired).timestamp()
        except (ValueError, TypeError, OverflowError, OSError):
            ts = 0.0
        return (
            priority.get(r.get("item_type"), 99),
            -ts,
            r.get("gsd") or 9999,
        )

    return sorted(results, key=sort_key)


def _scene(feature, item_type):
    if not isinstance(feature, dict):
        raise PlanetError("Invalid scene from Planet.")
    item_id = feature.get("id")
    props = feature.get("properties")
    if (
        not isinstance(item_id, str)
        or not ITEM_ID.fullmatch(item_id)
        or not isinstance(props, dict)
    ):
        raise PlanetError("Invalid scene metadata from Planet.")
    acquired = props.get("acquired")
    try:
        timestamp = datetime.fromisoformat(acquired)
    except (TypeError, ValueError):
        raise PlanetError("Invalid acquisition time from Planet.") from None
    if timestamp.tzinfo is None:
        raise PlanetError("Missing acquisition time zone from Planet.")
    for field in ("gsd", "cloud_cover"):
        value = props.get(field)
        if value is not None and not (
            type(value) is int or (isinstance(value, float) and isfinite(value))
        ):
            raise PlanetError("Invalid scene measurements from Planet.")
    return {
        "id": item_id,
        "item_type": item_type,
        "acquired": acquired,
        "cloud_cover": props.get("cloud_cover"),
        "gsd": props.get("gsd"),
        "thumbnail_url": f"/api/thumbnail/{item_type}/{item_id}",
        "tile_url": f"/api/tiles/{item_type}/{item_id}/{{z}}/{{x}}/{{y}}.png",
    }


def _search_item_type(item_type, geometry, date_from, date_to, cloud_max):
    payload = {
        "item_types": [item_type],
        "filter": build_filter(geometry, date_from, date_to, cloud_max, item_type),
    }
    response = _request(
        "POST",
        f"{BASE_URL}/quick-search",
        json=payload,
        params={"_page_size": 250, "_sort": "acquired desc"},
    )
    page = _json_list(response, "features")
    scenes = [_scene(feature, item_type) for feature in page["features"]]
    links = page.get("_links")
    return scenes, isinstance(links, dict) and bool(links.get("_next"))


def search_all(geometry, item_types, date_from, date_to, cloud_max):
    """Return sorted scenes and warnings, distinguishing failures from empty searches."""
    available = get_available_item_types()
    results = []
    warnings = []
    succeeded = False
    last_error = UnavailableSources("No matching catalog items.", 400)
    for item_type in item_types:
        if item_type not in available:
            warnings.append(f"{item_type} is unavailable for this account.")
            continue
        try:
            scenes, more = _search_item_type(
                item_type, geometry, date_from, date_to, cloud_max
            )
        except PlanetError as error:
            last_error = error
            warnings.append(f"{item_type} search failed. {error.public_message}")
            continue
        succeeded = True
        results.extend(scenes)
        if more:
            warnings.append(
                f"Showing the newest {len(scenes)} {item_type} scenes. Narrow the dates for more detail."
            )
    if not succeeded:
        raise last_error
    return sort_results(results), warnings


def _image(url, item_type, item_id):
    if item_type not in ITEM_TYPE_PRIORITY or not ITEM_ID.fullmatch(item_id):
        raise PlanetError("Invalid image identifier.", 400)
    response = _request("GET", url)
    content_type = (
        response.headers.get("Content-Type", "").partition(";")[0].strip().lower()
    )
    if content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise PlanetError("Unexpected image format from Planet.")
    return response.content, content_type


def get_thumbnail(item_type, item_id):
    url = f"{PREVIEW_URL}/item-types/{item_type}/items/{item_id}/thumb"
    return _image(url, item_type, item_id)


def get_tile(item_type, item_id, z, x, y):
    url = f"{TILE_URL}/{item_type}/{item_id}/{z}/{x}/{y}.png"
    return _image(url, item_type, item_id)
