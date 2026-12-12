"""Test demo exit, place search and A10 point routing on iPhone WebKit."""

import os
from playwright.sync_api import sync_playwright

if __name__ == "__main__":
    with sync_playwright() as pw:
        b = pw.webkit.launch()
        p = b.new_page(**pw.devices["iPhone 13"])
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(os.getenv("SITE", "http://127.0.0.1:8111/docs/"))
        p.wait_for_function(
            "document.querySelector('#export').textContent.includes('GitHub')"
        )
        assert p.inner_text("#km") == "0 Punkte"
        p.tap("#demo")
        p.wait_for_selector("#export:enabled")
        p.tap("#germany")
        assert p.inner_text("#km") == "0 Punkte"
        p.fill("#query", "14552")
        p.tap('#results button:has-text("Michendorf")')
        p.tap("#draw")
        for x, y in p.evaluate(
            "()=>[[13.009,52.30337],[13.0488,52.30118]].map(([x,y])=>{let q=map.latLngToContainerPoint([y,x]);return [q.x,q.y]})"
        ):
            p.touchscreen.tap(x, y)
        p.wait_for_selector("#export:enabled", timeout=20000)
        print(p.inner_text("#km"), p.inner_text("#note"))
        assert "A 10" in p.inner_text("#note")
        p.fill("#query", "Hamburg")
        p.tap('#results button:has-text("Hamburg")')
        assert (
            p.inner_text("#km") == "0 Punkte"
            and p.evaluate("map.getCenter().lat") > 53
            and not errors
        )
        b.close()
