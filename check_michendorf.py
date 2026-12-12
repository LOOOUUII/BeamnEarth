"""Verify the A10 cloud export against the OSM data inside that ZIP."""

import json, sys, zipfile, tempfile, os
from pathlib import Path
from verify import verify
import shapely as s


def check(path):
    verify(path)
    with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(path) as z:
        config = json.loads(z.read("levels/beamearth/route.json"))
        report = json.loads(z.read("levels/beamearth/report.json"))
        region = Path(td) / "michendorf.gz"
        region.write_bytes(z.read("levels/beamearth/source/region.gz"))
        os.environ["BE_REGION"] = str(region)
        from roads import route, objects, ll

        track = route(config["points"])
        motorway = s.union_all(
            [
                g
                for k, g, t in objects
                if k == "road"
                and t.get("highway") == "motorway"
                and t.get("ref", "").replace(" ", "") == "A10"
            ]
        )
        covered = track.intersection(motorway.buffer(0.5)).length / track.length
        start, end = ll(*track.coords[0]), ll(*track.coords[-1])
        assert 13 < start[0] < end[0] < 13.06 and 52.28 < start[1] < 52.32
        assert abs(track.length - report["meters"]) < 1 and 2600 < track.length < 3200
        assert config["margin"] == 500 and covered > 0.995
        print("A10", round(100 * covered, 3), "%", start, end)


if __name__ == "__main__":
    check(sys.argv[1])
