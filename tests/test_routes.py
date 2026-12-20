import json

import pytest
import requests

import planet_client
from app import app

CATALOG = "https://api.planet.com/data/v1/item-types"
SEARCH = "https://api.planet.com/data/v1/quick-search"
PAYLOAD = {
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]],
    },
    "item_types": ["SkySatCollect"],
    "date_from": "2024-01-01T00:00:00Z",
    "date_to": "2024-12-31T23:59:59Z",
    "cloud_max": 0.20,
}


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_index_works_without_key_or_network(client, monkeypatch, planet_http):
    monkeypatch.delenv("PLANET_API_KEY")
    resp = client.get("/")
    assert resp.status_code == 200
    assert "default-src 'self'" in resp.headers["Content-Security-Policy"]
    assert b"/static/js/demo.js" not in resp.data
    assert not planet_http.calls


def test_demo_loads_without_key_or_network(client, monkeypatch, planet_http):
    monkeypatch.delenv("PLANET_API_KEY")
    resp = client.get("/?demo=1")
    assert resp.status_code == 200
    assert b"/static/js/demo.js" in resp.data
    with client.get("/static/js/demo.js") as script:
        assert script.status_code == 200
    with client.get("/static/demo/2000238.jpg") as image:
        assert image.content_type == "image/jpeg"
    assert not planet_http.calls


def test_search_normalizes_legacy_alias_and_queries_source_once(client, planet_http):
    planet_http.get(CATALOG, json={"item_types": [{"id": "SkySatCollect"}]})
    planet_http.post(
        SEARCH,
        json={
            "features": [
                {"id": "abc123", "properties": {"acquired": "2024-03-12T10:00:00Z"}}
            ]
        },
    )
    payload = {**PAYLOAD, "item_types": ["SkySat-Collect", "SkySatCollect"]}
    resp = client.post("/api/search", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 1
    assert data["results"][0]["id"] == "abc123"
    assert data["warnings"] == []
    assert len(planet_http.calls) == 2
    body = json.loads(planet_http.calls[1].request.body)
    assert body["item_types"] == ["SkySatCollect"]
    assert body["filter"]["config"][0]["config"] == payload["geometry"]


@pytest.mark.parametrize("key", ["", "your_planet_api_key_here", "🛰"])
def test_missing_key_returns_actionable_error_without_network(
    client, monkeypatch, planet_http, key
):
    monkeypatch.setenv("PLANET_API_KEY", key)
    resp = client.post("/api/search", json=PAYLOAD)
    assert resp.status_code == 503
    assert "PLANET_API_KEY" in resp.get_json()["error"]
    assert not planet_http.calls


def test_missing_source_returns_error(client, planet_http):
    planet_http.get(CATALOG, json={"item_types": [{"id": "PSScene"}]})
    resp = client.post("/api/search", json=PAYLOAD)
    assert resp.status_code == 400
    assert "available" in resp.get_json()["error"]


@pytest.mark.parametrize(
    ("upstream", "expected"),
    [(400, 400), (401, 403), (403, 403), (429, 429), (500, 502)],
)
def test_failed_search_is_distinct_from_no_scenes(
    client, planet_http, upstream, expected
):
    planet_http.get(CATALOG, json={"item_types": [{"id": "SkySatCollect"}]})
    planet_http.post(SEARCH, status=upstream, body="private message")
    resp = client.post("/api/search", json=PAYLOAD)
    assert resp.status_code == expected
    assert "error" in resp.get_json()
    assert b"private message" not in resp.data


def test_catalog_timeout_is_sanitized_and_can_be_retried(client, planet_http, caplog):
    planet_http.get(CATALOG, body=requests.Timeout("test-key"))
    resp = client.post("/api/search", json=PAYLOAD)
    assert resp.status_code == 504
    assert b"test-key" not in resp.data
    assert "test-key" not in caplog.text

    planet_http.get(CATALOG, json={"item_types": [{"id": "SkySatCollect"}]})
    planet_http.post(SEARCH, json={"features": []})
    retry = client.post("/api/search", json=PAYLOAD)
    assert retry.get_json() == {"count": 0, "results": [], "warnings": []}


@pytest.mark.parametrize(
    "body",
    ["null", "{}", "[]", "{", "", pytest.param("[" * 20_000, id="deeply nested")],
)
def test_invalid_body_returns_json(client, planet_http, body):
    resp = client.post("/api/search", data=body, content_type="application/json")
    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert not planet_http.calls


def test_oversized_body_returns_json(client, planet_http):
    resp = client.post("/api/search", json={"oversized": "a" * 262144})
    assert resp.status_code == 413
    assert "error" in resp.get_json()
    assert not planet_http.calls


@pytest.mark.parametrize(
    "fields",
    [
        {"geometry": None},
        {"geometry": {"type": "Point", "coordinates": [180, 91]}},
        {"geometry": {"type": "Point", "coordinates": [181, 90]}},
        {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[1, 2], [3, 4], [5, 6], [7, 8]]],
            }
        },
        {
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[0, 0], [0, 0], [1, 1], [0, 0]]],
            }
        },
        {"geometry": {"type": "Polygon", "coordinates": [None]}},
        {"item_types": []},
        {"item_types": "PSScene"},
        {"item_types": [{}]},
        {"item_types": ["unknown"]},
        {"date_from": "2025-01-01T00:00:00Z"},
        {"date_from": "2024-02-30T00:00:00Z"},
        {"date_to": "2024-03-01T12:00:00"},
        {"date_to": None},
        {"cloud_max": True},
        {"cloud_max": "50"},
        {"cloud_max": -0.01},
        {"cloud_max": 2},
    ],
)
def test_invalid_fields_cannot_reach_planet(client, planet_http, fields):
    resp = client.post("/api/search", json={**PAYLOAD, **fields})
    assert resp.status_code == 400
    assert "error" in resp.get_json()
    assert not planet_http.calls


@pytest.mark.parametrize(
    ("path", "upstream"),
    [
        (
            "/api/thumbnail/PSScene/abc123",
            "https://tiles.planet.com/data/v1/item-types/PSScene/items/abc123/thumb",
        ),
        (
            "/api/tiles/PSScene/abc123/10/512/512.png",
            "https://tiles0.planet.com/data/v1/PSScene/abc123/10/512/512.png",
        ),
    ],
)
def test_image_proxy(client, planet_http, path, upstream):
    planet_http.get(upstream, body=b"preview", content_type="image/png")
    resp = client.get(path)
    assert resp.status_code == 200
    assert resp.data == b"preview"
    assert resp.content_type == "image/png"
    assert resp.headers["Cache-Control"] == "no-store"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["Cross-Origin-Resource-Policy"] == "same-origin"


def test_image_proxy_rejects_html(client, planet_http):
    planet_http.get(
        "https://tiles.planet.com/data/v1/item-types/PSScene/items/abc123/thumb",
        body="private message",
        content_type="text/html",
    )
    resp = client.get("/api/thumbnail/PSScene/abc123")
    assert resp.status_code == 502
    assert b"private" not in resp.data


def test_tile_returns_404_when_missing(client, planet_http):
    planet_http.get(
        "https://tiles0.planet.com/data/v1/PSScene/abc123/10/0/0.png", status=404
    )
    resp = client.get("/api/tiles/PSScene/abc123/10/0/0.png")
    assert resp.status_code == 404


@pytest.mark.parametrize(
    "path",
    [
        "/api/thumbnail/PSScene/..",
        "/api/thumbnail/unknown/abc",
        "/api/tiles/PSScene/abc/23/0/0.png",
        "/api/tiles/PSScene/abc/1/2/0.png",
        "/api/tiles/PSScene/abc/1/0/2.png",
    ],
)
def test_invalid_image_reference_rejected_locally(client, planet_http, path):
    assert client.get(path).status_code == 400
    assert not planet_http.calls


def test_rejects_external_hosts_and_cross_site_fetches(client, planet_http):
    assert client.get("/", headers={"Host": "external.example"}).status_code == 400
    resp = client.get(
        "/api/thumbnail/PSScene/abc", headers={"Sec-Fetch-Site": "cross-site"}
    )
    assert resp.status_code == 403
    assert not planet_http.calls


@pytest.mark.parametrize("partial", [True, False])
def test_internal_error_text_never_reaches_client(
    client, monkeypatch, planet_http, partial
):
    def fake_search(item_type, *args):
        if item_type == "PSScene":
            return [], False
        raise planet_client.PlanetError("private diagnostic detail", 429)

    sources = ["SkySatCollect", "PSScene"] if partial else ["SkySatCollect"]
    planet_http.get(CATALOG, json={"item_types": [{"id": t} for t in sources]})
    monkeypatch.setattr(planet_client, "_search_item_type", fake_search)
    resp = client.post("/api/search", json={**PAYLOAD, "item_types": sources})
    assert resp.status_code == (200 if partial else 429)
    assert b"private diagnostic" not in resp.data
    assert b"rate limit" in resp.data
