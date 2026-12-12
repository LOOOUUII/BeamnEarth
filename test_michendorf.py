"""Public UI test. A route is drawn with touch events, never by setting editor state."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import os, json, urllib.parse, time

site = os.getenv("SITE", "http://127.0.0.1:8111/docs/")
# Eastbound A10 reference geometry via OSRM, © OpenStreetMap contributors.
reference = [
    [13.009, 52.30337],
    [13.01223, 52.30324],
    [13.01738, 52.30226],
    [13.0227, 52.30075],
    [13.02614, 52.29977],
    [13.03051, 52.29865],
    [13.03443, 52.29834],
    [13.03833, 52.29874],
    [13.04381, 52.30046],
    [13.04614, 52.30095],
    [13.0488, 52.30118],
]
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    p = b.new_page(**pw.devices["iPhone 13"])
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))

    p.on("dialog", lambda d: d.accept())
    p.goto(site)
    p.wait_for_function(
        "document.querySelector('#export').textContent.includes('GitHub')",
        timeout=12000,
    )
    assert p.inner_text("#km") == "0 Punkte"
    p.tap("#query")
    p.fill("#query", "Michendorf")
    p.tap('#results button:has-text("14552")', timeout=8000)
    p.wait_for_timeout(1200)
    p.tap("#free")
    coords = p.evaluate(
        "pts=>pts.map(([lng,lat])=>map.latLngToContainerPoint([lat,lng]))", reference
    )
    print(site, coords, flush=True)
    p.screenshot(path="/tmp/before.png")
    client = p.context.new_cdp_session(p)

    def touch(kind, point):
        client.send(
            "Input.dispatchTouchEvent",
            dict(type=kind, touchPoints=[point] if point else []),
        )

    touch("touchStart", coords[0])
    for a, c in zip(coords, coords[1:]):
        for i in range(1, 5):
            touch("touchMove", {k: a[k] + (c[k] - a[k]) * i / 4 for k in ("x", "y")})
    touch("touchEnd", None)
    p.wait_for_selector("#export:enabled", timeout=18000)
    print(p.inner_text("#note"), p.inner_text("#km"), errors, flush=True)
    p.screenshot(path="/tmp/after.png")
    assert "A 10" in p.inner_text("#note") and not errors
    with p.expect_popup() as new:
        p.tap("#export")
    tab = new.value
    query = urllib.parse.parse_qs(urllib.parse.urlparse(tab.url).query)
    if "return_to" in query:
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(query["return_to"][0]).query
        )
    title = query["title"][0]
    data = json.loads(query["body"][0])
    assert data["margin"] == 500 and all(
        12.99 < x < 13.06 and 52.29 < y < 52.31 for x, y in data["points"]
    )
    print(title, data, flush=True)
    if os.getenv("CAPTURE"):
        Path("/tmp/michendorf-job.json").write_text(
            json.dumps(dict(title=title, body=query["body"][0]))
        )
        tab.close()
        p.bring_to_front()
        p.wait_for_selector("#zip:visible", timeout=2100000)
        print(p.get_attribute("#zip", "href"), flush=True)
        with p.expect_download(timeout=90000) as download:
            p.tap("#zip")
        download.value.save_as("/tmp/Michendorf.zip")
    b.close()
