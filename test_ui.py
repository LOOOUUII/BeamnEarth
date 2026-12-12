from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for mobile in [False, True]:
        p = b.new_page(
            viewport=dict(width=390, height=844)
            if mobile
            else dict(width=1360, height=850),
            has_touch=mobile,
        )
        p.on("pageerror", lambda e: print(e))
        p.goto("http://127.0.0.1:8080")
        p.click("#demo")
        p.wait_for_selector("#export:enabled")
        p.wait_for_selector("#export:enabled", timeout=15000)
        print(p.inner_text("body"))
        p.screenshot(path="/tmp/ui" + str(mobile) + ".png")
        coords = p.evaluate("points.map(p=>map.latLngToContainerPoint(rev(p)))")
        p.click("#clear")
        for pt in coords:
            (p.touchscreen.tap if mobile else p.mouse.click)(pt["x"], pt["y"])
        p.wait_for_selector("#export:enabled", timeout=4000)
        p.click("#undo")
        assert p.is_disabled("#export")
        p.click("#demo")
        if not mobile:
            p.select_option("#grid", "8")
            p.click("#export")
            p.wait_for_selector("#zip:visible", timeout=90000)
            with p.expect_download() as download:
                p.click("#zip")
            print(download.value.path())
        p.close()
