from pathlib import Path
import unittest, json
import numpy as np
import shapely as s
from scenery import reserve_buildings, terrain_sampler, plant
from germany import region_for, sources
from roads import cost, route, graph
from mesh import Mesh


class UpdateTests(unittest.TestCase):
    def test_contiguous(self):
        road = route(json.loads(Path("route.json").read_text())["points"])
        edges = [graph[a][b] for a, b in zip(road.coords, list(road.coords)[1:])]
        self.assertTrue(all(e["highway"] == "motorway" for e in edges))
        self.assertLess(cost("motorway") * 1.35, cost("primary"))
        self.assertAlmostEqual(sum(e["meters"] for e in edges), road.length)

    def test_footprints(self):
        large = s.box(0, 0, 10, 10)
        small = s.box(4, 4, 12, 8)
        adjacent = s.box(0, 10, 10, 15)
        road = s.box(0, -10, 5, -4)
        scenery = [("building", g, {}) for g in [small, large, adjacent, road]]
        self.assertEqual(
            reserve_buildings(scenery, s.STRtree([road])), {id(large), id(adjacent)}
        )

    def test_floor(self):
        height = terrain_sampler([0, 0], 1, np.array([[0, 1], [3, 8]]))
        np.testing.assert_allclose(
            height([[0.5, 0.5], [0.75, 0.25], [0.25, 0.75]]), [4, 2.5, 3.5]
        )
        m = Mesh()
        plant(m, np.array([0, 0]), 4, np.random.default_rng(42))
        self.assertLess(np.concatenate(m.parts["bark"])[:, :, 2].min(), 4)
        self.assertLessEqual(
            np.linalg.norm(
                np.concatenate(m.parts.get("pine", m.parts.get("leaf")))[:, :, :2],
                axis=2,
            ).max(),
            2.35,
        )

    def test_demo_cache(self):
        self.assertEqual(
            region_for(json.loads(Path("route.json").read_text())),
            Path("data/region.gz"),
        )
        with self.assertRaises(ValueError):
            region_for(dict(points=[[9, 53], [10, 54]]))

    def test_border(self):
        def f(x, name):
            return dict(
                properties=dict(
                    urls=dict(
                        pbf="https://download.geofabrik.de/europe/germany/"
                        + name
                        + "-latest.osm.pbf"
                    )
                ),
                geometry=s.geometry.mapping(s.box(x, 0, x + 1, 1)),
            )

        mock = dict(features=[f(0, "first"), f(1, "second")])
        self.assertEqual(len(sources(mock, s.box(0.5, 0.2, 1.5, 0.7))), 2)


if __name__ == "__main__":
    unittest.main()
