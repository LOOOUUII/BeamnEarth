"""Small reproducible failure cases for Brandenburg HQ checks."""

import unittest
import numpy as np
from PIL import Image
import shapely as s
import collada, io
from mesh import Mesh
from forest import Forest, model
from bb import triangulate
from dds import encode, validate
from quality import audit


class HQTests(unittest.TestCase):
    def test_broken_scene(self):
        shapes = [s.box(0, 0, 3, 3), s.box(2, 2, 4, 4)]
        scenery = [("building", g, {}) for g in shapes]
        forest = Forest()
        forest.instances = [
            dict(position=[1.0, 1.0, 1.0]),
            dict(position=[1.0, 2.0, 0.0]),
        ]

        def road(name, nodes, ground):
            return {
                "name": name,
                "class": "DecalRoad",
                "nodes": nodes,
                "autoJunction": ground,
            }

        items = [
            road("bridge", [[-2, 0, 2], [2, 0, 2]], False),
            road("below", [[0, -2, 0], [0, 1, 0], [0, 2, 1]], True),
        ]
        result = audit(
            items,
            forest,
            {id(g) for g in shapes},
            scenery,
            s.STRtree([s.box(0, 0, 3, 5)]),
            s.STRtree(shapes),
            np.zeros(2),
            lambda p: np.zeros(len(p)),
            Mesh(),
        )
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(
            {w["type"] for w in result["warnings"]}, {"grade", "clearance"}
        )

    def test_vertical_wall(self):
        wall = np.array(
            [[0, 0, 0], [0, 4, 0], [0, 4, 2], [0, 2, 3], [0, 0, 2], [0, 0, 0]], float
        )
        faces = triangulate([wall])
        self.assertAlmostEqual(
            sum(np.cross(t[1] - t[0], t[2] - t[0])[0] / 2 for t in faces), 10
        )

    def test_mips(self):
        for mode, normal in [("RGB", False), ("RGBA", False), ("RGB", True)]:
            data = encode(Image.new(mode, (128, 64)), normal)
            validate(data)
            with self.assertRaises(AssertionError):
                validate(data[:-1])

    def test_lod(self):
        for species in ["fir", "oak"]:
            doc = collada.Collada(io.BytesIO(model(species)))

            def triangles(node):
                return sum(len(g.geometry.primitives[0]) for g in node.children)

            near, far, hull = map(triangles, doc.scene.nodes)
            self.assertGreater(near, far)
            self.assertGreater(far, hull)
            self.assertEqual(hull, 10)


if __name__ == "__main__":
    unittest.main()
