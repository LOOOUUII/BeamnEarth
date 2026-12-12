import json, tempfile, unittest, os
from pathlib import Path
import numpy as np
from roads import route, directed, crs, elevation
from build import build
from verify import verify
import rasterio


class Checks(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path("route.json").read_text())

    def test_demo(self):
        self.assertAlmostEqual(route(self.config["points"]).length, 2930, delta=2)
        self.assertTrue(directed(dict(highway="motorway")))
        self.assertFalse(directed(dict(highway="motorway", oneway="no")))

    def test_limits(self):
        for points in [[], [[0, 0], [1, 1]], self.config["points"][:1] * 2]:
            with self.assertRaises(ValueError):
                route(points)
        for data in [dict(margin=-1), dict(grid=1), dict(margin=5000)]:
            with self.assertRaises(ValueError):
                build(self.config | data, None)

    def test_tiff(self):
        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as td:
            try:
                os.chdir(td)
                Path("data").mkdir()
                with rasterio.open(
                    "data/dem.tif",
                    "w",
                    driver="GTiff",
                    width=4,
                    height=4,
                    count=1,
                    dtype="float32",
                    crs=crs,
                    transform=rasterio.transform.from_origin(-0.5, 3.5, 1, 1),
                ) as ds:
                    ds.write(np.arange(16, dtype="float32").reshape(4, 4), 1)
                X, Y = np.meshgrid(np.arange(4), np.arange(4))
                np.testing.assert_allclose(
                    elevation(X, Y), np.arange(16).reshape(4, 4)[::-1]
                )
                with self.assertRaises(ValueError):
                    elevation(X + 100, Y)
            finally:
                os.chdir(cwd)

    def test_small(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "test.zip"
            events = []
            stats = build(
                dict(
                    points=[[8.88453, 53.03804], [8.88708, 53.03839]],
                    margin=100,
                    grid=2,
                ),
                path,
                events.append,
            )
            verify(path)
            self.assertEqual(events, sorted(events))
            self.assertEqual(events[-1], 100)
            self.assertGreater(stats["roads"], 0)


if __name__ == "__main__":
    unittest.main()
