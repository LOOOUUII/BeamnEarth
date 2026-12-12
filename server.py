from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, threading, uuid, tempfile
from pathlib import Path
from roads import route, ll, features, bounds
import sys, subprocess

lock = threading.Lock()
tmp = tempfile.TemporaryDirectory()
jobs = {}


class Handler(BaseHTTPRequestHandler):
    def send(self, b, mime="application/json", code=200):
        if not isinstance(b, bytes):
            b = json.dumps(b).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        path = self.path.split("?")[0][1:] or "index.html"
        if path in ("view", "view/"):
            path = "view/index.html"
        if (
            path.startswith("view/")
            and Path(path).parent == Path("view")
            and Path("web", path).is_file()
        ):
            import mimetypes

            return self.send(
                Path("web", path).read_bytes(),
                mimetypes.guess_type(path)[0] or "application/octet-stream",
            )
        if path in ["index.html", "leaflet.css", "leaflet.js", "app.js", "places.json"]:
            import mimetypes

            return self.send(
                Path("web", path).read_bytes(),
                mimetypes.guess_type(path)[0] + "; charset=utf-8",
            )
        if path == "region":
            return self.send(
                [
                    bounds,
                    [
                        [k, p, t.get("highway")]
                        for k, p, t in features
                        if k not in ("sign", "rail", "tree")
                    ],
                ]
            )
        if path == "demo":
            return self.send(json.load(open("route.json")))
        key = path.split("/")[0]
        if key in jobs:
            if path == key:
                return self.send(jobs[key])
            if jobs[key].get("result"):
                return self.send(Path(tmp.name, key).read_bytes(), "application/zip")
        self.send_error(404)

    def do_POST(self):
        try:
            if self.headers.get("Content-Type") != "application/json":
                raise ValueError("JSON erforderlich")
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 16384:
                raise ValueError("Datei zu groß")
            data = json.loads(self.rfile.read(size))
            if self.path == "/route":
                line = route(data["points"])
                return self.send(
                    dict(path=list(zip(*ll(*line.xy))), meters=line.length)
                )
            if self.path != "/build":
                raise ValueError("Unbekannter Pfad")
            if not lock.acquire(False):
                raise ValueError("Export läuft bereits")
            key = uuid.uuid4().hex
            jobs[key] = {"progress": 1}

            def run():
                try:
                    with subprocess.Popen(
                        [sys.executable, "worker.py", str(Path(tmp.name, key))],
                        stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE,
                        text=True,
                    ) as proc:
                        proc.stdin.write(json.dumps(data))
                        proc.stdin.close()
                        for line in proc.stdout:
                            jobs[key].update(json.loads(line))
                        if proc.wait():
                            raise ValueError(
                                "Import oder Export fehlgeschlagen. Region, Fahrtrichtung und Terminal prüfen."
                            )
                except Exception as e:
                    jobs[key]["error"] = str(e)
                finally:
                    lock.release()

            threading.Thread(target=run, daemon=True).start()
            self.send(key)
        except Exception as e:
            self.send(dict(error=str(e)), code=400)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
