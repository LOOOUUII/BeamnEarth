"""Package a mobile subset of the actual BeamNG DAE and DDS files."""

import gzip, sys, io, json, zipfile
from pathlib import Path
import numpy as np
from PIL import Image
import collada

P = "levels/beamearth/"
D = Path("web/view")


def package(filename):
    z = zipfile.ZipFile(filename)
    items = [json.loads(l) for l in z.read(P + "main/items.level.json").splitlines()]
    meta = {"meshes": [], "trees": {}, "materials": {}}
    stream = io.BytesIO()

    def append(a):
        start = stream.tell()
        stream.write(a.tobytes())
        return [start, a.size]

    def include(path, pos, kind=None):
        doc = collada.Collada(io.BytesIO(z.read(path)))
        for g in doc.geometries:
            if kind and g.id.startswith("Colmesh"):
                continue
            for t in g.primitives:
                k = t.material
                v = t.vertex + pos
                idx = t.vertex_index
                desc = dict(k=k, tree=kind, lod=1 if g.id.startswith("tree10") else 0)
                desc["p"] = append(v.astype("<f4"))
                desc["n"] = append(
                    (t.normal * 127).round().astype("i1").reshape(-1).copy()
                )
                stream.write(b"\0" * (-stream.tell() % 4))
                desc["uv"] = append(t.texcoordset[0].astype("<f4"))
                desc["i"] = append(idx.astype("<u4"))
                meta["meshes"].append(desc)

    for obj in items:
        if obj["class"] != "TSStatic":
            continue
        pos = np.asarray(obj["position"])
        path = obj["shapeName"][1:]
        if obj["name"].startswith("tree"):
            if abs(pos[0]) > 650 or abs(pos[1] + 70) > 650:
                continue
            k = Path(path).stem
            if k not in meta["trees"]:
                include(path, np.zeros(3), k)
                meta["trees"][k] = []
            meta["trees"][k].append(
                [
                    *pos.round(3),
                    *np.round(obj["scale"], 3),
                    round(
                        np.arctan2(obj["rotationMatrix"][1], obj["rotationMatrix"][0]),
                        3,
                    ),
                ]
            )
        elif abs(pos[0]) < 700 and abs(pos[1] + 70) < 700:
            include(path, pos)
    mats = json.loads(z.read(P + "art/main.materials.json"))
    for k in sorted({m["k"] for m in meta["meshes"]}):
        layer = mats[k]["Stages"][0]
        maps = {}
        for field in ("baseColorMap", "normalMap", "roughnessMap"):
            if field not in layer:
                continue
            if field != "baseColorMap" and k not in (
                "be_asphalt",
                "be_roof",
                "be_wall",
                "be_bark",
            ):
                continue
            image = Image.open(io.BytesIO(z.read(layer[field][1:])))
            alpha = k in ("be_leaves", "be_needles")
            image = image.convert("RGBA" if alpha else "RGB")
            if field == "normalMap":
                xy = np.array(image, dtype=float)[:, :, :2] / 127.5 - 1
                xy[:, :, 1] *= -1
                rgb = np.dstack([xy, np.sqrt((1 - (xy**2).sum(2)).clip(0, 1))])
                image = Image.fromarray(((rgb + 1) * 127.5).astype("uint8"))
            image.thumbnail((2048, 2048) if k == "be_grass" else (1024, 1024))
            name = k + field + ".webp"
            image.save(D / name, quality=88)
            maps[field] = name
        meta["materials"][k] = maps
    (D / "scene.bin.gz").write_bytes(
        gzip.compress(stream.getvalue(), compresslevel=5, mtime=0)
    )
    (D / "scene.json").write_text(json.dumps(meta, separators=(",", ":")))
    print(
        len(meta["meshes"]),
        stream.tell(),
        {k: len(v) for k, v in meta["trees"].items()},
    )


if __name__ == "__main__":
    package(sys.argv[1])
