from playwright.sync_api import sync_playwright
import os

with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--enable-unsafe-swiftshader"],
    )
    p = b.new_page(**pw.devices["iPhone 13"])
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda msg: print(msg.text[:240]) if msg.type == "error" else None)
    p.goto(os.getenv("SITE", "http://127.0.0.1:8112/view/"))
    p.wait_for_selector("#load", state="hidden", timeout=90000)
    for i in range(4):
        p.locator("button").nth(i).tap(timeout=60000)
        p.wait_for_timeout(650)
        p.screenshot(path="/tmp/view%d.jpg" % i, quality=90, timeout=90000)
        print(i, errors, flush=True)
    assert not errors
    b.close()
