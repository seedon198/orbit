import json

import pytest
import responses

import planet_client

# --- build_filter ---


def test_build_filter_includes_cloud_cover_for_psscene():
    f = planet_client.build_filter(
        geometry={"type": "Point", "coordinates": [0, 0]},
        date_from="2024-01-01T00:00:00Z",
        date_to="2024-12-31T23:59:59Z",
        cloud_max=0.20,
        item_type="PSScene",
    )
    assert f["type"] == "AndFilter"
    field_names = [c["field_name"] for c in f["config"]]
    assert "cloud_cover" in field_names


def test_build_filter_excludes_cloud_cover_for_skysat():
    f = planet_client.build_filter(
        geometry={"type": "Point", "coordinates": [0, 0]},
        date_from="2024-01-01T00:00:00Z",
        date_to="2024-12-31T23:59:59Z",
        cloud_max=0.20,
        item_type="SkySatCollect",
    )
    field_names = [c["field_name"] for c in f["config"]]
    assert "cloud_cover" not in field_names


def test_build_filter_excludes_cloud_cover_for_landsat():
    f = planet_client.build_filter(
        geometry={"type": "Point", "coordinates": [0, 0]},
        date_from="2024-01-01T00:00:00Z",
        date_to="2024-12-31T23:59:59Z",
        cloud_max=0.20,
        item_type="Landsat8L1T",
    )
    field_names = [c["field_name"] for c in f["config"]]
    assert "cloud_cover" not in field_names


def test_build_filter_always_includes_geometry_and_date():
    f = planet_client.build_filter(
        geometry={"type": "Point", "coordinates": [10, 20]},
        date_from="2024-06-01T00:00:00Z",
        date_to="2024-06-30T23:59:59Z",
        cloud_max=0.50,
        item_type="PSScene",
    )
    field_names = [c["field_name"] for c in f["config"]]
    assert "geometry" in field_names
    assert "acquired" in field_names


# --- sort_results ---


def test_sort_results_skysat_before_psscene():
    results = [
        {"item_type": "PSScene", "acquired": "2024-11-03T09:00:00Z", "gsd": 3.0},
        {"item_type": "SkySatCollect", "acquired": "2024-11-01T09:00:00Z", "gsd": 0.5},
    ]
    sorted_r = planet_client.sort_results(results)
    assert sorted_r[0]["item_type"] == "SkySatCollect"


def test_sort_results_most_recent_first_within_type():
    results = [
        {"item_type": "PSScene", "acquired": "2024-10-01T00:00:00Z", "gsd": 3.0},
        {"item_type": "PSScene", "acquired": "2024-11-15T00:00:00Z", "gsd": 3.0},
        {"item_type": "PSScene", "acquired": "2024-11-01T00:00:00Z", "gsd": 3.0},
    ]
    sorted_r = planet_client.sort_results(results)
    assert sorted_r[0]["acquired"] == "2024-11-15T00:00:00Z"
    assert sorted_r[1]["acquired"] == "2024-11-01T00:00:00Z"
    assert sorted_r[2]["acquired"] == "2024-10-01T00:00:00Z"


def test_sort_results_lower_gsd_first_within_same_type_and_date():
    results = [
        {"item_type": "PSScene", "acquired": "2024-11-01T00:00:00Z", "gsd": 5.0},
        {"item_type": "PSScene", "acquired": "2024-11-01T00:00:00Z", "gsd": 3.0},
    ]
    sorted_r = planet_client.sort_results(results)
    assert sorted_r[0]["gsd"] == 3.0


# --- search_all ---

CATALOG = "https://api.planet.com/data/v1/item-types"
SEARCH = "https://api.planet.com/data/v1/quick-search"
SCENE = {
    "id": "abc123",
    "properties": {
        "acquired": "2024-11-03T09:42:00Z",
        "cloud_cover": 0.02,
        "gsd": 0.5,
    },
}


def search(*sources):
    return planet_client.search_all(
        geometry={"type": "Point", "coordinates": [0, 0]},
        item_types=sources,
        date_from="2024-01-01T00:00:00Z",
        date_to="2024-12-31T23:59:59Z",
        cloud_max=0.20,
    )


def test_search_all_returns_formatted_results(planet_http):
    planet_http.get(CATALOG, json={"item_types": [{"id": "SkySatCollect"}]})
    planet_http.post(
        SEARCH,
        match=[
            responses.matchers.query_param_matcher(
                {"_page_size": "250", "_sort": "acquired desc"}
            )
        ],
        json={"features": [SCENE]},
    )
    results, warnings = search("SkySatCollect")
    assert not warnings
    assert len(results) == 1
    r = results[0]
    assert r["id"] == "abc123"
    assert r["item_type"] == "SkySatCollect"
    assert r["acquired"] == "2024-11-03T09:42:00Z"
    assert r["thumbnail_url"] == "/api/thumbnail/SkySatCollect/abc123"
    assert r["tile_url"] == "/api/tiles/SkySatCollect/abc123/{z}/{x}/{y}.png"


def test_search_warns_for_failed_unavailable_and_truncated_sources(planet_http):
    planet_http.get(
        CATALOG, json={"item_types": [{"id": "SkySatCollect"}, {"id": "PSScene"}]}
    )
    planet_http.post(SEARCH, status=403, body="private message")
    planet_http.post(
        SEARCH, json={"features": [SCENE], "_links": {"_next": "private link"}}
    )
    results, warnings = search("SkySatCollect", "PSScene", "Landsat8L1T")
    assert len(results) == 1
    assert results[0]["item_type"] == "PSScene"
    assert len(warnings) == 3
    assert "SkySatCollect search failed" in warnings[0]
    assert "newest 1 PSScene" in warnings[1]
    assert "Landsat8L1T is unavailable" in warnings[2]
    assert "private" not in json.dumps(warnings)


def test_search_empty_page_is_a_success_even_if_other_source_fails(planet_http):
    planet_http.get(
        CATALOG, json={"item_types": [{"id": "PSScene"}, {"id": "SkySatCollect"}]}
    )
    planet_http.post(SEARCH, json={"features": []})
    planet_http.post(SEARCH, status=500)
    results, warnings = search("PSScene", "SkySatCollect")
    assert results == []
    assert len(warnings) == 1
    assert "SkySatCollect" in warnings[0]


@pytest.mark.parametrize(
    "page",
    [
        {},
        {"features": [None]},
        {"features": [{"id": "../item", "properties": SCENE["properties"]}]},
        {"features": [{"id": "abc123", "properties": {"acquired": "invalid"}}]},
        {
            "features": [
                {
                    "id": "abc123",
                    "properties": {**SCENE["properties"], "gsd": "invalid"},
                }
            ]
        },
    ],
)
def test_malformed_page_raises_error(planet_http, page):
    planet_http.get(CATALOG, json={"item_types": [{"id": "PSScene"}]})
    planet_http.post(SEARCH, json=page)
    with pytest.raises(planet_client.PlanetError) as error:
        search("PSScene")
    assert error.value.status == 502


def test_thumbnail_and_tiles_use_basic_auth_and_timeouts(planet_http):
    match = [responses.matchers.request_kwargs_matcher({"timeout": (5, 20)})]
    planet_http.get(
        "https://tiles.planet.com/data/v1/item-types/SkySatCollect/items/abc123/thumb",
        body=b"preview",
        content_type="image/jpeg",
        match=match,
    )
    planet_http.get(
        "https://tiles0.planet.com/data/v1/SkySatCollect/abc123/10/512/512.png",
        body=b"tile",
        content_type="image/png",
        match=match,
    )
    assert planet_client.get_thumbnail("SkySatCollect", "abc123") == (
        b"preview",
        "image/jpeg",
    )
    assert planet_client.get_tile("SkySatCollect", "abc123", 10, 512, 512) == (
        b"tile",
        "image/png",
    )
    for call in planet_http.calls:
        assert call.request.headers["Authorization"].startswith("Basic ")
        assert "test-key" not in call.request.url
        assert "api_key" not in call.request.url
