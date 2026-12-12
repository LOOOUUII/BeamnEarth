"""Automatic regional imports in a job-local cache. No changes to the demo."""

import sys
import gzip, json, hashlib, subprocess, time, os, shutil, tempfile
from pathlib import Path
import requests
from shapely.geometry import box, shape, LineString
from pyproj import Geod

CACHE = Path(".cache")
BASE = "https://download.geofabrik.de/"


MIRROR = "https://ftp.gwdg.de/pub/misc/openstreetmap/download.geofabrik.de/germany-latest.osm.pbf"


def download(url, path, limit):
    for delay in (0, 3, 9):
        time.sleep(delay)
        try:
            return fetch(url, path, limit)
        except requests.RequestException:
            if delay == 9:
                raise
            print("Download unterbrochen, neuer Versuch", flush=True, file=sys.stderr)


def fetch(url, path, limit):
    if path.exists() and time.time() - path.stat().st_mtime < 86400:
        return
    with requests.get(
        url,
        stream=True,
        timeout=(15, 120),
        headers={"User-Agent": "BeamEarth/2 (github.com/LOOOUUII/BeamnEarth)"},
    ) as r:
        r.raise_for_status()
        with path.with_suffix(".part").open("wb") as f:
            for chunk in r.iter_content(1024**2):
                if f.tell() + len(chunk) > limit:
                    raise ValueError("Download zu groß")
                f.write(chunk)
        path.with_suffix(".part").replace(path)


def sources(index, area):
    rows = []
    for f in index["features"]:
        url = f["properties"].get("urls", {}).get("pbf", "")
        if not url.startswith(BASE + "europe/germany/") or not url.endswith(
            "-latest.osm.pbf"
        ):
            continue
        geom = shape(f["geometry"])
        if geom.intersects(area):
            rows.append((geom.area, url, geom))
    rows.sort(key=lambda t: t[0])
    for _, url, geom in rows:
        if geom.covers(area):
            return [url]
    result = []
    for _, url, geom in rows:
        if area.intersects(geom):
            result.append(url)
            area = area.difference(geom)
    if not result or len(result) > 6:
        raise ValueError("Kein passender deutscher Regionalauszug")
    return result


def region_for(config):
    pts = config["points"]
    if not 2 <= len(pts) <= 80 or any(
        not (5.8 <= x <= 15.1 and 47.2 <= y <= 55.1) for x, y in pts
    ):
        raise ValueError("Bitte eine Strecke in Deutschland wählen")
    line = LineString(pts)
    if Geod(ellps="WGS84").geometry_length(line) > 12500:
        raise ValueError("Maximal 12 km Fahrstrecke")
    demo = Path("data/region.gz")
    with gzip.open(demo, "rt") as f:
        bounds = json.load(f)[0]
    pad = config.get("margin", 500) + 250
    x, y, u, v = line.bounds
    if box(*bounds).covers(
        box(x - pad / 62000, y - pad / 110000, u + pad / 62000, v + pad / 110000)
    ):
        return demo

    pad = max(1500, pad + 700)
    area = box(x - pad / 62000, y - pad / 110000, u + pad / 62000, v + pad / 110000)
    CACHE.mkdir(exist_ok=True)
    out = CACHE / (hashlib.sha256(area.wkb).hexdigest() + ".gz")
    if out.exists() and time.time() - out.stat().st_mtime < 86400:
        return out
    if not shutil.which("osmium"):
        raise RuntimeError("Für Deutschland-Import osmium-tool installieren")
    index = CACHE / "index.json"
    try:
        download(BASE + "index-v1.json", index, 50_000_000)
        urls = sources(json.loads(index.read_bytes()), area)
        for url in urls:
            name = url.split("/")[-1].removesuffix("-latest.osm.pbf")
            if not name.replace("-", "").isalnum():
                raise ValueError("Ungültiger Regionsname")
            download(url, CACHE / (name + ".osm.pbf"), 6_000_000_000)
    except requests.RequestException:
        print(
            "Geofabrik nicht erreichbar. Nutze Deutschland-Auszug des GWDG-Spiegels.",
            file=sys.stderr,
            flush=True,
        )
        urls = [MIRROR]
    with tempfile.TemporaryDirectory(dir=CACHE) as td:
        clips = []
        for i, url in enumerate(urls):
            name = url.split("/")[-1].removesuffix("-latest.osm.pbf")
            if not name.replace("-", "").isalnum():
                raise ValueError("Ungültiger Regionsname")
            src = CACHE / (name + ".osm.pbf")
            download(url, src, 6_000_000_000)
            clip = Path(td) / f"{i}.osm.pbf"
            subprocess.run(
                [
                    "osmium",
                    "extract",
                    "-b",
                    ",".join(map(str, area.bounds)),
                    str(src),
                    "-o",
                    str(clip),
                ],
                check=True,
            )
            clips.append(clip)
        merged = clips[0]
        if len(clips) > 1:
            merged = Path(td) / "merged.osm.pbf"
            subprocess.run(["osmium", "merge", *clips, "-o", merged], check=True)
        from prepare import prepare

        tmp = Path(td) / "region.gz"
        prepare(str(merged), area.bounds, tmp)
        tmp.replace(out)
    return out


def activate(data):
    os.environ["BE_REGION"] = str(region_for(data))


if __name__ == "__main__":
    import sys

    activate(json.load(open(sys.argv[1])))
    print(os.environ["BE_REGION"])
