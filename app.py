from datetime import datetime

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request

import planet_client

load_dotenv()

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=256 * 1024,
    TRUSTED_HOSTS=["127.0.0.1", "localhost", "[::1]"],
)


@app.before_request
def protect_local_api():
    # Keep other sites from using the local browser as an authenticated proxy.
    if request.path.startswith("/api/") and request.headers.get("Sec-Fetch-Site") in (
        "cross-site",
        "same-site",
    ):
        return jsonify(error="Open Orbit locally to use the API."), 403


@app.after_request
def response_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if request.endpoint == "index":
        # Leaflet and flatpickr position controls using inline styles.
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https://tile.openstreetmap.org; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="Search body exceeds 256 KiB. Simplify the area."), 413


@app.errorhandler(planet_client.PlanetError)
def planet_error(error):
    return jsonify(error=error.public_message), error.status


@app.get("/")
def index():
    return render_template("index.html")


def _in_range(value, low, high):
    # bool is an int subclass, but isn't a valid coordinate or percentage.
    return type(value) in (int, float) and low <= value <= high


def _valid_point(point):
    return (
        isinstance(point, list)
        and len(point) == 2
        and _in_range(point[0], -180, 180)
        and _in_range(point[1], -90, 90)
    )


def _valid_geometry(geometry):
    if not isinstance(geometry, dict):
        return False
    coords = geometry.get("coordinates")
    if geometry.get("type") == "Point":
        return _valid_point(coords)
    if geometry.get("type") != "Polygon" or not isinstance(coords, list) or not coords:
        return False
    return all(
        isinstance(ring, list)
        and len(ring) >= 4
        and all(_valid_point(point) for point in ring)
        and ring[0] == ring[-1]
        and len(set(map(tuple, ring))) >= 3
        for ring in coords
    )


@app.post("/api/search")
def search():
    try:
        data = request.get_json(silent=True)
    except RecursionError:
        return jsonify(error="Request body is nested too deeply."), 400
    if not isinstance(data, dict):
        return jsonify(error="Request body must be a JSON object."), 400

    geometry = data.get("geometry")
    if not _valid_geometry(geometry):
        return jsonify(
            error="Draw a valid area within longitude ±180° and latitude ±90°."
        ), 400

    requested = data.get("item_types")
    if not isinstance(requested, list) or not requested:
        return jsonify(error="Select at least one imagery source."), 400
    # Orbit 1.0 used the hyphenated spelling in its API.
    sources = ["SkySatCollect" if t == "SkySat-Collect" else t for t in requested]
    if any(t not in planet_client.ITEM_TYPE_PRIORITY for t in sources):
        return jsonify(error="Unknown imagery source."), 400

    if not _in_range(data.get("cloud_max"), 0, 1):
        return jsonify(error="cloud_max must be a number between 0 and 1."), 400
    try:
        start = datetime.fromisoformat(data.get("date_from"))
        end = datetime.fromisoformat(data.get("date_to"))
    except (TypeError, ValueError):
        return jsonify(error="Provide ISO 8601 start and end timestamps."), 400
    if start.tzinfo is None or end.tzinfo is None:
        return jsonify(error="Include the time zone in both timestamps."), 400
    if start > end:
        return jsonify(error="Start date must be on or before end date."), 400

    results, warnings = planet_client.search_all(
        geometry={"type": geometry["type"], "coordinates": geometry["coordinates"]},
        item_types=list(dict.fromkeys(sources)),
        date_from=start.isoformat(),
        date_to=end.isoformat(),
        cloud_max=data["cloud_max"],
    )
    return jsonify(results=results, count=len(results), warnings=warnings)


@app.get("/api/thumbnail/<item_type>/<item_id>")
def thumbnail(item_type, item_id):
    data, content_type = planet_client.get_thumbnail(item_type, item_id)
    return Response(data, content_type=content_type)


@app.get("/api/tiles/<item_type>/<item_id>/<int:z>/<int:x>/<int:y>.png")
def tile(item_type, item_id, z, x, y):
    if z > 22 or x >= 2**z or y >= 2**z:
        return jsonify(error="Invalid tile coordinates."), 400
    data, content_type = planet_client.get_tile(item_type, item_id, z, x, y)
    return Response(data, content_type=content_type)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
