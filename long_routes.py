"""Measure terrain cost on the main A9 leg, without building a BeamNG level."""

from math import ceil
import requests
from shapely.geometry import LineString
from shapely.ops import substring
from pyproj import Transformer


def analyze():
    url = "https://router.project-osrm.org/route/v1/driving/11.617,48.22;11.568,48.643?geometries=geojson&overview=full&steps=true"
    r = requests.get(
        url,
        timeout=30,
        headers={"User-Agent": "BeamEarth/2 (github.com/LOOOUUII/BeamnEarth)"},
    )
    r.raise_for_status()
    steps = r.json()["routes"][0]["legs"][0]["steps"]
    leg = max((v for v in steps if v.get("ref") == "A 9"), key=lambda v: v["distance"])
    proj = Transformer.from_crs(4326, 32632, always_xy=True)
    line = LineString(proj.itransform(leg["geometry"]["coordinates"]))
    assert line.length >= 50000
    for km in (20, 35, 50):
        seg = substring(line, 0, km * 1000)
        strip = seg.buffer(500)
        print(km, "km", round(strip.area / 1e6, 2), "km²")
        for grid in (4, 8):
            cells = lambda g: ceil(g.envelope.area / grid**2)
            chunks = [
                substring(seg, x, min(x + 2000, seg.length)).buffer(500)
                for x in range(0, km * 1000, 2000)
            ]
            print(
                grid,
                "m · full cells",
                cells(strip),
                "· mesh triangles approx.",
                round(2 * strip.area / grid**2),
                "· peak 2 km chunk cells",
                max(map(cells, chunks)),
            )


if __name__ == "__main__":
    analyze()
