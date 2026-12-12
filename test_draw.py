"""Real pointer inputs and optional external OSRM preview."""

from playwright.sync_api import sync_playwright
import os, json
from pathlib import Path

with sync_playwright() as pw:
    for engine in ("chromium", "webkit"):
        browser = (
            pw.webkit.launch()
            if engine == "webkit"
            else pw.chromium.launch(
                executable_path="/usr/bin/chromium", args=["--no-sandbox"]
            )
        )
        p = browser.new_page(**pw.devices["iPhone 13"])
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(os.getenv("SITE", "http://127.0.0.1:8111/docs/"))
        p.wait_for_function(
            "document.querySelector('#export').textContent.includes('GitHub')"
        )
        p.tap("#demo")
        p.wait_for_selector("#export:enabled")
        path = p.evaluate("line.getLatLngs().map(p=>map.latLngToContainerPoint(p))")
        p.tap("#clear")
        p.tap("#free")
        p.mouse.move(path[0]["x"], path[0]["y"])
        p.mouse.down()
        for pt in path[1:]:
            p.mouse.move(pt["x"], pt["y"])
        p.mouse.up()
        print(engine, p.inner_text("#note"), p.evaluate("points.length"), errors)
        p.wait_for_selector("#export:enabled", timeout=4000)
        assert 2 <= p.evaluate("points.length") <= 32
        if os.getenv("ONLINE"):
            p.tap("#clear")
            p.tap("#germany")
            p.evaluate(
                "async pts=>{points=pts;await update(true)}",
                json.loads(Path("hamburg.json").read_text())["points"],
            )
            print(p.inner_text("#km"), p.inner_text("#note"))
            assert p.is_enabled("#export")
        assert not errors, errors
        browser.close()
