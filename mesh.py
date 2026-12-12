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
    leaf=(80, 118, 50),
    bark=(98, 72, 48),
    fixture=(135, 141, 145),
    exit=(14, 73, 157),
    pine=(43, 86, 52),
    water=(58, 104, 121),
    blue=(15, 79, 156),
    concrete=(147, 145, 139),
)
root = "/levels/beamearth/"


def materials(z, prefix, region=None):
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
    colors = palette.copy()
    if region:
        colors.update(needles=(55, 90, 35), leaves=(63, 83, 28))
    for name, color in colors.items():
        key = "be_" + name
        from scipy.ndimage import gaussian_filter

        size = 1024 if name in ("asphalt", "grass") else 256
        grain = rng.normal(size=(size, size))

        def octave(radius):
            band = gaussian_filter(grain, radius, mode="wrap")
            return band / max(1e-8, band.std())

        noise = 0.62 * grain + 0.36 * octave(1.6) + 0.28 * octave(7) + 0.25 * octave(26)
        strength = {
            "asphalt": 14,
            "grass": 19,
            "leaf": 18,
            "pine": 16,
            "concrete": 9,
            "bark": 12,
        }.get(name, 4)
        rgb = np.array(color) + noise[:, :, None] * strength
        if name == "asphalt":
            rgb[grain > 1.8] += 18
            rgb[grain < -1.85] -= 13
        if name == "exit":
            from PIL import ImageDraw, ImageFont

            face = Image.new("RGB", (512, 204), color)
            pen = ImageDraw.Draw(face)
            pen.rounded_rectangle((8, 8, 503, 195), radius=15, outline="white", width=6)
            pen.text(
                (30, 52), "Ausfahrt", font=ImageFont.load_default(size=76), fill="white"
            )
            pen.line((367, 150, 463, 54), fill="white", width=15)
            pen.line((390, 54, 463, 54, 463, 127), fill="white", width=15)
            rgb = np.asarray(face)
        rough = 0.42 if name in ("steel", "fixture") else 0.88
        layer = dict(
            roughnessFactor=rough,
            metallicFactor=0.8 if name in ("steel", "fixture") else 0,
        )
        images = {"baseColorMap": rgb}
        if strength > 4:
            dx, dy = [
                (np.roll(noise, -1, axis=i) - np.roll(noise, 1, axis=i))
                * strength
                / 115
                for i in (1, 0)
            ]
            normal = np.dstack([-dx, dy, np.ones_like(dx)])
            images["normalMap"] = 127.5 * (
                1 + normal / np.linalg.norm(normal, axis=2)[:, :, None]
            )
            images["roughnessMap"] = 220 + 15 * noise
        if region:
            from dds import encode, textures

            for field, image in textures(name, images, region).items():
                fn = "art/" + key + field + ".dds"
                z.writestr(prefix + fn, encode(image, field == "normalMap"))
                layer[field] = root + fn
            images = {}
        for field, img in images.items():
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
        if name in ("leaves", "needles"):
            mats[key].update(doubleSided=True, alphaTest=True, alphaRef=76)
    z.writestr(prefix + "art/main.materials.json", json.dumps(mats))


class Mesh:
    def __init__(self, region=None):
        self.region = region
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
        self.vertices = 0
        self.collision_faces = 0
        for k, arrays in self.parts.items():
            t = np.concatenate(arrays)
            assert np.isfinite(t).all()
            t = t[
                np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1)
                > 1e-6
            ]
            count += len(t)
            cells = np.floor(t.mean(1)[:, :2] / 256).astype(int)
            if k == "exit":
                cells[1::2] = cells[::2]
            order = np.lexsort(cells.T)
            for ids in np.split(
                order, np.where(np.any(np.diff(cells[order], axis=0), axis=1))[0] + 1
            ):
                if len(ids):
                    chunks[
                        (
                            *cells[ids[0]],
                            k
                            not in (
                                "paint",
                                "pine",
                                "blue",
                                "water",
                                "leaf",
                                "bark",
                                "fixture",
                                "exit",
                            ),
                        )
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
                if k == "grass" and self.region:
                    uv = self.region.uv(p) * 4
                if k == "exit":
                    uv = np.tile(
                        [[0, 0], [4, 0], [4, 4], [0, 0], [4, 4], [0, 4]],
                        (len(t) // 2, 1),
                    )
                if physical:
                    self.collision_faces += len(t)
                normals = np.repeat(n, 3, axis=0)
                if k in ("grass", "asphalt", "leaf", "pine"):
                    # Smooth connected faces without merging hard edges on structures.
                    positions, idx = np.unique(p, axis=0, return_inverse=True)
                    averaged = np.zeros_like(positions)
                    np.add.at(averaged, idx, normals)
                    lengths = np.linalg.norm(averaged, axis=1)
                    ok = lengths[idx] > 1e-6
                    normals[ok] = averaged[idx[ok]] / lengths[idx[ok], None]
                vertices, indices = np.unique(
                    np.column_stack([p - origin, normals, uv / 4]).round(5),
                    axis=0,
                    return_inverse=True,
                )
                self.vertices += len(vertices)
                sources = []
                inputs = c.source.InputList()
                for typ, arr, fields in [
                    ("VERTEX", vertices[:, :3], "XYZ"),
                    ("NORMAL", vertices[:, 3:6], "XYZ"),
                    ("TEXCOORD", vertices[:, 6:], "ST"),
                ]:
                    sid = key + typ
                    sources.append(
                        c.source.FloatSource(sid, arr.ravel(), tuple(fields))
                    )
                    inputs.addInput(0, typ, "#" + sid)
                geom = c.geometry.Geometry(doc, key + "geo", key + "2", sources)
                geom.primitives.append(
                    geom.createTriangleSet(indices.ravel(), inputs, key)
                )
                doc.geometries.append(geom)
                children.append(
                    c.scene.GeometryNode(geom, [c.scene.MaterialNode(key, mat, [])])
                )
                if k not in (
                    "paint",
                    "pine",
                    "blue",
                    "leaf",
                    "bark",
                    "fixture",
                    "exit",
                ):
                    far.append(
                        c.scene.GeometryNode(geom, [c.scene.MaterialNode(key, mat, [])])
                    )
            levels = [
                c.scene.Node(
                    "sector240" if len(far) < len(children) else "sector2",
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
