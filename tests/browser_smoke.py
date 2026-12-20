"""Exercise the live viewer against a running Orbit server, with no external calls."""

import base64
import os
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

URL = os.getenv("ORBIT_URL", "http://127.0.0.1:5000").rstrip("/") + "/"
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8"
    "/x8AAwMCAO+jRZkAAAAASUVORK5CYII="
)


def scene(item_id, source, date, cloud):
    return {
        "id": item_id,
        "item_type": source,
        "acquired": date + "Z",
        "cloud_cover": cloud,
        "thumbnail_url": f"/api/thumbnail/{source}/{item_id}",
        "tile_url": f"/api/tiles/{source}/{item_id}/{{z}}/{{x}}/{{y}}.png",
    }


SCENES = [
    scene("a", "SkySatCollect", "2025-05-04T12:00:00", 0.20),
    scene("b", "PSScene", "2025-07-04T12:00:00", 0.20),
    scene("c", "PSScene", "2025-06-04T12:00:00", 0.10),
    scene("d", "PSScene", "2025-06-04T12:01:00", 0.20),
]


def draw_area(page, mode):
    page.locator(f"[data-mode={mode}]").click()
    bounds = page.locator("#map").bounding_box()
    x = bounds["x"] + bounds["width"] * 0.4
    y = bounds["y"] + bounds["height"] * 0.4
    page.mouse.move(x, y)
    if mode == "marker":
        page.once("dialog", lambda dialog: dialog.accept("300"))
        page.mouse.click(x, y)
    elif mode == "polygon":
        for dx, dy in [(0, 0), (100, 100), (0, 120), (0, 0)]:
            page.mouse.move(x + dx, y + dy, steps=5)
            page.mouse.click(x + dx, y + dy)
            # Leaflet.draw debounces consecutive vertex clicks.
            page.wait_for_timeout(120)
    else:
        page.mouse.down()
        page.mouse.move(x + 100, y + 100, steps=8)
        page.mouse.up()
    expect(page.locator(".draw-btn.active")).to_have_count(0)
    ring = page.evaluate("AppState.geometry.coordinates[0]")
    assert len(ring) >= 4 and ring[0] == ring[-1]


def check_viewer(page):
    errors = []
    searches = []
    pending = []
    warning = "Unavailable source <strong>ignored</strong>."

    def mock(route):
        target = urlsplit(route.request.url)
        if target.hostname == "tile.openstreetmap.org":
            route.fulfill(body=PNG, content_type="image/png")
        elif target.netloc != urlsplit(URL).netloc:
            errors.append(f"Unexpected remote request to {target.netloc}")
            route.abort()
        elif target.path == "/api/search":
            searches.append(route.request.post_data_json)
            if len(searches) == 1:
                route.fulfill(json={"results": SCENES, "warnings": [warning]})
            elif len(searches) == 2:
                route.fulfill(status=400, json={"error": "Sample search error."})
            else:
                pending.append(route)
        elif target.path.startswith("/api/"):
            route.fulfill(body=PNG, content_type="image/png")
        else:
            route.continue_()

    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", mock)
    page.goto(URL)
    page.evaluate("document.fonts.ready")
    clear = page.locator("[data-mode=clear]")
    for mode in ["polygon", "circle", "marker", "rectangle"]:
        draw_area(page, mode)
        if mode != "rectangle":
            clear.click()
            assert page.evaluate("AppState.geometry") is None

    search = page.locator("#search-btn")
    search.click()
    cards = page.locator(".result-card")
    selected = page.locator(".result-card.selected")
    expect(cards).to_have_count(4)
    assert searches[0]["item_types"] == ["SkySatCollect", "PSScene"]
    assert searches[0]["geometry"]["type"] == "Polygon"
    assert searches[0]["date_to"].endswith("T23:59:59.999999Z")
    expect(page.locator("#results-warning")).to_have_text(warning)
    expect(page.locator("#results-warning strong")).to_have_count(0)
    expect(cards.first).to_have_attribute("data-index", "1")
    page.locator("#sort-toggle").click()
    expect(cards.first).to_have_attribute("data-index", "0")
    expect(selected).to_have_attribute("data-index", "1")

    # Pick the cloudier June image manually. Preserve it across a re-sort,
    # but prefer the clearer scene when revisiting June via the timeline.
    page.locator('.result-card[data-index="3"]').click()
    page.locator("#sort-toggle").click()
    expect(selected).to_have_attribute("data-index", "3")
    track = page.locator("#slider-track")
    track.press("ArrowRight")
    expect(selected).to_have_attribute("data-index", "1")
    track.press("ArrowLeft")
    expect(selected).to_have_attribute("data-index", "2")

    page.locator("#btn-last").click()
    play = page.locator("#btn-play")
    play.click()
    expect(selected).to_have_attribute("data-index", "0")
    page.locator('[data-speed="4"]').click()
    expect(selected).to_have_attribute("data-index", "1")
    expect(play).to_have_attribute("aria-label", "Play")

    search.click()
    expect(page.locator("#results-empty")).to_have_text("Sample search error.")
    expect(page.locator("#results-warning")).to_be_hidden()
    expect(play).to_be_disabled()

    # A late response must not restore a cleared search.
    with page.expect_request("**/api/search"):
        search.click()
    clear.click()
    expect(search).to_be_enabled()
    pending[0].fulfill(json={"results": SCENES})
    expect(cards).to_have_count(0)
    assert not errors, errors


def check_demo(page, url):
    errors = []

    def local_assets_only(route):
        target = urlsplit(route.request.url)
        if target.netloc != urlsplit(url).netloc or "/api/" in target.path:
            errors.append(route.request.url)
            route.abort()
        else:
            route.continue_()

    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/*", local_assets_only)
    page.goto(url)
    expect(page.locator(".result-card")).to_have_count(10)
    expect(page.locator("#current-date-display")).to_have_text("2018-08-21")
    page.locator("#btn-first").click()
    expect(page.locator("#current-date-display")).to_have_text("2000-08-25")
    for _ in range(10):
        expect(page.locator(".leaflet-image-layer")).to_have_js_property(
            "naturalWidth", 720
        )
        page.locator("#slider-track").press("ArrowRight")
    expect(page.locator("#current-date-display")).to_have_text("2018-08-21")
    page.locator("#calendar-btn").click()
    expect(page.locator(".flatpickr-calendar.open")).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert not errors, errors


if __name__ == "__main__":
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=os.getenv("ORBIT_CHANNEL"))
        check_viewer(browser.new_page(viewport={"width": 1440, "height": 900}))
        check_demo(
            browser.new_page(viewport={"width": 390, "height": 844}), URL + "?demo=1"
        )
        if demo_url := os.getenv("PAGES_URL"):
            check_demo(browser.new_page(), demo_url)
        browser.close()
    print("Viewer and replay checks passed.")
