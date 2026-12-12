"""Shared near/far trees with alpha-tested branch cards and trunk collision."""

import numpy as np, collada as c, io, math
from collections import defaultdict
from mesh import root


def model(species):
    conifer = species == "fir"
    rng = np.random.default_rng(605 if conifer else 66)
    doc = c.Collada()
    doc.assetInfo.upaxis = "Z_UP"
    doc.assetInfo.unitname = "meter"
    doc.assetInfo.unitmeter = 1
    levels = []
    mats = {}
    for name in ("tree120", "tree10", "Colmesh-1"):
        parts = defaultdict(list)

        def quad(k, a, b, c1, d):
            for point, uv in zip(
                [a, b, c1, a, c1, d], [(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)]
            ):
                parts[k].append([*point, *uv])

        def tube(a, b, r, s, n):
            v = b - a
            t = np.cross(v, [0, 1, 0])
            t /= np.linalg.norm(t)
            q = np.cross(v, t)
            q /= np.linalg.norm(q)

            def unit(j):
                ang = j * math.tau / n
                return t * math.cos(ang) + q * math.sin(ang)

            for i in range(n):
                u, w = unit(i), unit(i + 1)
                quad("bark", a + r * u, a + r * w, b + s * w, b + s * u)

        near = name == "tree120"
        tube(
            np.array([0.0, 0.0, -0.65]),
            np.array([0.045, 0.0, 10 if near else 6]),
            0.205,
            0.07,
            8 if near else 5,
        )
        if name != "Colmesh-1":
            # Spiral whorls on firs, upward forks and irregular crowns on broadleaf trees.
            total = (34 if near else 10) if conifer else (25 if near else 9)
            for i in range(total):
                f = i / total
                a = i * 2.39996 + rng.uniform(-0.24, 0.24)
                d = np.array([math.cos(a), math.sin(a), 0])
                t = np.array([-d[1], d[0], 0])
                z = np.array([0.0, 0.0, 1.0])
                center = z * (2.1 + 7.7 * f if conifer else 2.7 + 6 * f)
                radius = (
                    2.05 * (1 - f) ** 0.65 if conifer else 1.94 * (1 - 0.63 * f**3)
                ) * rng.uniform(0.8, 1.04)
                end = center + d * radius + z * (0.35 if conifer else 1.65)
                if near:
                    tube(center, end, 0.055, 0.012, 3)
                for j in range(3 if near else 2):
                    u = (0.34 + j * 0.295) if near else (0.4 + j * 0.44)
                    base = center * (1 - u) + end * u
                    width = (0.72 if conifer else 1.0) * (0.8 if near else 1.25)
                    axis = (t if j % 2 == 0 else 0.7 * t + 0.7 * z) * width
                    delta = (d * 0.63 + z * (0.85 if conifer else 1.1)) * width
                    quad(
                        "needles" if conifer else "leaves",
                        base - axis - delta * 0.45,
                        base + axis - delta * 0.45,
                        base + axis + delta,
                        base - axis + delta,
                    )
        children = []
        for k, raw in parts.items():
            key = "be_" + k
            if key not in mats:
                fx = c.material.Effect(
                    key + "fx", [], "lambert", diffuse=(0.17, 0.31, 0.09)
                )
                mat = c.material.Material(key, key, fx)
                doc.effects.append(fx)
                doc.materials.append(mat)
                mats[key] = mat
            array = np.array(raw)
            p = array[:, :3].reshape(-1, 3, 3)
            normals = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            normals /= np.linalg.norm(normals, axis=1)[:, None]
            sources = []
            inputs = c.source.InputList()
            for typ, values, fields in [
                ("VERTEX", array[:, :3], "XYZ"),
                ("NORMAL", np.repeat(normals, 3, axis=0), "XYZ"),
                ("TEXCOORD", array[:, 3:], "ST"),
            ]:
                sid = name + k + typ
                sources.append(
                    c.source.FloatSource(sid, values.round(5).ravel(), tuple(fields))
                )
                inputs.addInput(0, typ, "#" + sid)
            geom = c.geometry.Geometry(doc, name + k, name + k, sources)
            geom.primitives.append(
                geom.createTriangleSet(np.arange(len(array)), inputs, key)
            )
            doc.geometries.append(geom)
            children.append(
                c.scene.GeometryNode(geom, [c.scene.MaterialNode(key, mats[key], [])])
            )
        levels.append(c.scene.Node(name, children=children))
    scene = c.scene.Scene("scene", levels)
    doc.scenes.append(scene)
    doc.scene = scene
    b = io.BytesIO()
    doc.write(b)
    return b.getvalue()


class Forest:
    def __init__(self):
        self.cells = defaultdict(list)
        self.instances = []

    def place(self, p, h, rng):
        x, y = np.floor(p / 6).astype(int)
        for i in range(x - 1, x + 2):
            for j in range(y - 1, y + 2):
                if any(np.linalg.norm(p - q) < 5.9 for q in self.cells[i, j]):
                    return False
        self.cells[x, y].append(p)
        species = rng.choice(["fir", "oak"])
        scale = rng.uniform(0.68, 0.94)
        a = rng.uniform(0, math.tau)
        c1, s1 = math.cos(a), math.sin(a)
        self.instances.append(
            {
                "class": "TSStatic",
                "name": "tree" + str(len(self.instances)),
                "shapeName": root + "art/" + species + ".dae",
                "position": [*p, h],
                "scale": [scale, scale, rng.uniform(0.78, 1.53)],
                "rotationMatrix": [c1, s1, 0, -s1, c1, 0, 0, 0, 1],
                "collisionType": "Collision Mesh",
                "decalType": "None",
                "forceDetail": -1,
            }
        )
        return True

    def write(self, z, prefix, items):
        for k in ["fir", "oak"]:
            z.writestr(prefix + "art/" + k + ".dae", model(k))
        items.extend(self.instances)
