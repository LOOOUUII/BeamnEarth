import os
import json, urllib.parse, unittest, copy
from cloud_export import validate
from playwright.sync_api import sync_playwright

repo = "LOOOUUII/BeamnEarth"
owner = repo.split("/")[0]


class Tests(unittest.TestCase):
    def test_auth(self):
        e = dict(
            action="opened",
            sender=dict(login=owner),
            repository=dict(full_name=repo),
            issue=dict(
                user=dict(login=owner),
                title="BeamEarth " + "f" * 32 + " 0%",
                body=json.dumps(dict(points=[[1, 2], [3, 4]], margin=500, grid=4)),
            ),
        )
        validate(e, repo)
        for key in ["actor", "body", "title", "sender", "action"]:
            x = copy.deepcopy(e)
            if key == "actor":
                x["issue"]["user"]["login"] = "other"
            elif key == "sender":
                x["sender"]["login"] = "other"
            elif key == "action":
                x["action"] = "edited"
            else:
                x["issue"][key] = "$(echo unsafe)"
            with self.assertRaises((PermissionError, ValueError)):
                validate(x, repo)

    def test_touch(self):
        with sync_playwright() as pw:
            browser = (
                pw.webkit.launch()
                if os.getenv("WEBKIT")
                else pw.chromium.launch(
                    executable_path="/usr/bin/chromium", args=["--no-sandbox"]
                )
            )
            p = browser.new_page(**pw.devices["iPhone 13"])
            errors = []
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.on("dialog", lambda d: d.accept())
            p.add_init_script("window.open=url=>window.submitted=url")
            issues = []
            p.route("https://api.github.com/**", lambda r: r.fulfill(json=issues))
            p.goto("http://127.0.0.1:8111/docs/")
            p.wait_for_function(
                "document.querySelector('#export').textContent.includes('GitHub')",
                timeout=10000,
            )
            p.tap("#demo")
            p.wait_for_selector("#export:enabled")
            self.assertEqual(p.inner_text("#km"), "2,93 km")
            coords = p.evaluate("points.map(p=>map.latLngToContainerPoint(rev(p)))")
            p.tap("#clear")
            for pt in coords:
                p.touchscreen.tap(pt["x"], pt["y"])
            p.tap("#export", timeout=4000)
            q = urllib.parse.parse_qs(
                urllib.parse.urlparse(p.evaluate("window.submitted")).query
            )
            self.assertEqual(len(json.loads(q["body"][0])["points"]), 2)
            title = q["title"][0][:-2]
            issues.append(dict(title=title + "55%", number=42, user=dict(login=owner)))
            p.reload()
            p.wait_for_function(
                "document.querySelector('progress').value===55", timeout=10000
            )
            issues[0]["title"] = title + "100%"
            p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            p.wait_for_selector("#zip:visible", timeout=4000)
            self.assertTrue(
                p.get_attribute("#zip", "href").endswith("/map-42/BeamEarth.zip")
            )
            self.assertEqual(errors, [])
            p.screenshot(path="/tmp/mobile.png")
            browser.close()


if __name__ == "__main__":
    unittest.main()
