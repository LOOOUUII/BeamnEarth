from collections import defaultdict
from io import BytesIO
import numpy as np, collada as c
from PIL import Image
import json

palette = dict(
    grass=(106, 126, 69),
    asphalt=(66, 66, 68),
    paint=(235, 235, 221),
    steel=(162, 167, 168),
    wall=(200, 186, 164),
    roof=(137, 80, 61),
    pine=(43, 86, 52),
    water=(58, 104, 121),
    blue=(15, 79, 156),
    concrete=(147, 145, 139),
)
root = "/levels/beamearth/"


def materials(z, prefix):
    rng = np.random.default_rng(4)
    mats = {
        "be_nav": {
            "class": "Material",
            "name": "be_nav",
            "mapTo": "be_nav",
            "version": 1.5,
            "translucent": True,
            "translucentBlendOp": "LerpAlpha",
            "Stages": [{"baseColorFactor": [1, 1, 1, 0]}],
        }
    }
    for name, color in palette.items():
        key = "be_" + name
        noise = rng.normal(size=(512, 512))
        layer = dict(
            roughnessFactor=0.42 if name == "steel" else 0.91,
            metallicFactor=0.8 if name == "steel" else 0,
        )
        for field, img in [
            (
                "baseColorMap",
                np.array(color)
                + noise[:, :, None] * (12 if name in ("grass", "asphalt") else 4),
            ),
            (
                "normalMap",
                np.dstack(
                    [128 + 8 * g for g in np.gradient(noise)]
                    + [np.full_like(noise, 254)]
                ),
            ),
        ]:
            fn = "art/" + key + field + ".png"
            buf = BytesIO()
            Image.fromarray(img.clip(0, 255).astype("uint8")).save(
                buf, "PNG", compress_level=2
            )
            z.writestr(prefix + fn, buf.getvalue())
            layer[field] = root + fn
        mats[key] = dict(
            name=key, mapTo=key, version=1.5, Stages=[layer], **{"class": "Material"}
        )
    z.writestr(prefix + "art/main.materials.json", json.dumps(mats))


class Mesh:
    def __init__(self):
        self.parts = defaultdict(list)

    def add(self, key, tri):
        t = np.asarray(tri, float).reshape(-1, 3, 3)
        if len(t):
            self.parts[key].append(t)

    def strip(self, key, a, b):
        a, b = np.asarray(a), np.asarray(b)
        self.add(key, np.stack([a[:-1], b[:-1], b[1:]], 1))
        self.add(key, np.stack([a[:-1], b[1:], a[1:]], 1))

    def write(self, z, prefix, items):
        chunks = defaultdict(dict)
        count = 0
        for k, arrays in self.parts.items():
            t = np.concatenate(arrays)
            assert np.isfinite(t).all()
            t = t[
                np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
                > 1e-6
            ]
            count += len(t)
            cells = np.floor(t.mean(1)[:, :2] / 256).astype(int)
            order = np.lexsort(cells.T)
            for ids in np.split(
                order, np.where(np.any(np.diff(cells[order], axis=0), axis=1))[0] + 1
            ):
                if len(ids):
                    chunks[
                        (*cells[ids[0]], k not in ("paint", "pine", "blue", "water"))
                    ][k] = t[ids]
        for i, ((x, y, physical), parts) in enumerate(chunks.items()):
            origin = np.array([256 * x + 128, 256 * y + 128, 0.0])
            doc = c.Collada()
            doc.assetInfo.upaxis = "Z_UP"
            doc.assetInfo.unitname = "meter"
            doc.assetInfo.unitmeter = 1
            children = []
            far = []
            for k, t in parts.items():
                key = "be_" + k
                fx = c.material.Effect(
                    key + "fx",
                    [],
                    "lambert",
                    diffuse=tuple(v / 255 for v in palette[k]),
                )
                mat = c.material.Material(key, key, fx)
                doc.effects.append(fx)
                doc.materials.append(mat)
                n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
                n /= np.linalg.norm(n, axis=1)[:, None]
                p = t.reshape(-1, 3)
                uv = p[:, :2].copy()
                steep = np.repeat(abs(n[:, 2]) < 0.6, 3)
                uv[steep, 0] = p[steep, 0] + p[steep, 1]
                uv[steep, 1] = p[steep, 2]
                sources = []
                inputs = c.source.InputList()
                for typ, arr, fields in [
                    ("VERTEX", p - origin, "XYZ"),
                    ("NORMAL", np.repeat(n, 3, 0), "XYZ"),
                    ("TEXCOORD", uv / 4, "ST"),
                ]:
                    sid = key + typ
                    sources.append(
                        c.source.FloatSource(sid, arr.round(5).ravel(), tuple(fields))
                    )
                    inputs.addInput(0, typ, "#" + sid)
                geom = c.geometry.Geometry(doc, key + "geo", key + "2", sources)
                geom.primitives.append(
                    geom.createTriangleSet(np.arange(len(p)), inputs, key)
                )
                doc.geometries.append(geom)
                children.append(
                    c.scene.GeometryNode(geom, [c.scene.MaterialNode(key, mat, [])])
                )
                if k not in ("paint", "pine", "steel", "blue"):
                    far.append(
                        c.scene.GeometryNode(geom, [c.scene.MaterialNode(key, mat, [])])
                    )
            levels = [
                c.scene.Node(
                    "sector350" if len(far) < len(children) else "sector2",
                    children=children,
                )
            ]
            if far and len(far) < len(children):
                levels.append(c.scene.Node("sector2", children=far))
            scene = c.scene.Scene("scene", levels)
            doc.scenes.append(scene)
            doc.scene = scene
            buf = BytesIO()
            doc.write(buf)
            fn = f"art/sector{i}.dae"
            z.writestr(prefix + fn, buf.getvalue())
            items.append(
                dict(
                    name=f"sector{i}",
                    position=origin.tolist(),
                    shapeName=root + fn,
                    collisionType="Visible Mesh Final" if physical else "None",
                    decalType="Visible Mesh Final" if physical else "None",
                    forceDetail=-1,
                    **{"class": "TSStatic"},
                )
            )
        return count, len(chunks)
