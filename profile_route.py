"""Estimate a moving sector working set, without simulating engine behaviour."""

import zipfile, json, sys
import numpy as np
from roads import route
from shapely import line_interpolate_point, get_coordinates

with zipfile.ZipFile(sys.argv[1] if len(sys.argv) > 1 else "BeamEarth.zip") as z:
    root = "levels/beamearth/"
    line = route(json.loads(z.read(root + "route.json"))["points"])
    centers = []
    sizes = []
    for item in map(json.loads, z.read(root + "main/items.level.json").splitlines()):
        if item["class"] == "TSStatic":
            centers.append(item["position"][:2])
            sizes.append(z.getinfo(item["shapeName"][1:]).file_size)
    pos = (
        get_coordinates(line_interpolate_point(line, np.arange(0, line.length, 25)))
        - line.centroid.coords[0]
    )
    for radius in (500, 1000, 1500):
        active = (
            np.linalg.norm(pos[:, None] - centers, axis=2) <= radius + np.sqrt(2) * 128
        )
        incoming = active[1:] & ~active[:-1]
        print(
            radius,
            "m: peak objects",
            active.sum(axis=1).max(),
            "/",
            len(centers),
            "peak XML MiB",
            round((active @ sizes).max() / 2**20, 2),
            "max new objects/25 m",
            incoming.sum(axis=1).max(initial=0),
        )
