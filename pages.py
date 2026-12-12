"""Compile a standalone GitHub Pages site with the regional road graph."""

import json, shutil, sys, re
from pathlib import Path
from roads import graph, ll, features, bounds


def publish(repo):
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError(repo)
    dest = Path("docs")
    dest.mkdir(exist_ok=True)
    for name in [
        "app.js",
        "index.html",
        "leaflet.css",
        "leaflet.js",
        "LICENSE",
        "cloud.js",
        "places.json",
    ]:
        shutil.copyfile(Path("web") / name, dest / name)
    shutil.copytree("web/view", dest / "view", dirs_exist_ok=True)
    (dest / ".nojekyll").touch()
    (dest / "index.html").write_text(
        (dest / "index.html")
        .read_text()
        .replace(
            '<script src="app.js">',
            '<script src="cloud.js?v=4"></script><script src="app.js?v=4">',
        )
    )
    ids = {node: i for i, node in enumerate(graph)}
    nodes = [
        [
            round(a, 7),
            round(b, 7),
            [
                [ids[v], round(t["weight"], 4), round(t["meters"], 4)]
                for v, t in graph[u].items()
            ],
        ]
        for u, (a, b) in zip(graph, zip(*ll(*zip(*graph))))
    ]
    region = [
        bounds,
        [
            [k, p, t.get("highway")]
            for k, p, t in features
            if k not in ("tree", "sign", "rail")
        ],
    ]
    for key, value in [
        ("region", region),
        (
            "cloud",
            dict(
                repo=repo, nodes=nodes, demo=json.loads(Path("route.json").read_text())
            ),
        ),
    ]:
        (dest / (key + ".json")).write_text(json.dumps(value, separators=(",", ":")))
    shutil.copyfile("data/CREDITS.md", dest / "CREDITS.md")
    shutil.copyfile("data/region.gz", dest / "region.gz")


if __name__ == "__main__":
    publish(sys.argv[1])
