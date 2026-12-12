"""Reopen all generated assets independently of the generator."""

import io, json, zipfile, sys
import collada
import numpy as np
from PIL import Image


def verify(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        root = "levels/beamearth/"

        def read(name):
            return json.loads(z.read(root + name + ".json"))

        info = read("info")
        report = read("report")
        mats = read("art/main.materials")
        for m in mats.values():
            for k, v in m["Stages"][0].items():
                if k.endswith("Map"):
                    raw = z.read(v[1:])
                    if v.endswith(".dds"):
                        from dds import validate

                        validate(raw)
                    Image.open(io.BytesIO(raw)).verify()
        items = [
            json.loads(line)
            for line in z.read(root + "main/items.level.json").splitlines()
        ]
        assert info["defaultSpawnPointName"] in [i["name"] for i in items]
        roads = sectors = triangles = 0
        trees = 0
        seen = set()
        for obj in items:
            if obj["class"] == "DecalRoad":
                roads += 1
                nodes = np.array(obj["nodes"])
                assert (
                    len(nodes) > 1
                    and nodes.shape[1] == 4
                    and np.isfinite(nodes).all()
                    and nodes[:, 3].min() > 0
                )
                assert obj["material"] in mats
            if obj["class"] == "TSStatic":
                if obj["name"].startswith("tree"):
                    trees += 1
                    assert np.isfinite(obj["position"]).all() and min(obj["scale"]) > 0
                    if obj["shapeName"] not in seen:
                        seen.add(obj["shapeName"])
                        tree = collada.Collada(io.BytesIO(z.read(obj["shapeName"][1:])))
                        assert not tree.errors and {
                            node.id for node in tree.scene.nodes
                        } == {"tree120", "tree10", "Colmesh-1"}
                        for geom in tree.geometries:
                            for prim in geom.primitives:
                                assert (
                                    prim.material in mats
                                    and np.isfinite(prim.vertex).all()
                                )
                    continue
                sectors += 1
                mesh = collada.Collada(io.BytesIO(z.read(obj["shapeName"][1:])))
                assert not mesh.errors and mesh.assetInfo.upaxis == "Z_UP"
                for geom in mesh.geometries:
                    for prim in geom.primitives:
                        assert prim.material in mats and np.isfinite(prim.vertex).all()
                        assert prim.vertex_index.max() < len(prim.vertex)
                        assert np.isfinite(prim.normal).all()
                        assert prim.normal_index.max() < len(prim.normal)
                        assert np.isfinite(prim.texcoordset[0]).all()
                        assert prim.texcoord_indexset[0].max() < len(
                            prim.texcoordset[0]
                        )
                        triangles += len(prim)
        assert (roads, sectors, triangles) == tuple(
            report[k] for k in ("roads", "sectors", "triangles")
        )
        if report.get("hq"):
            assert report["trees"] == trees
            assert not any(read("quality")["checks"].values()), read("quality")[
                "checks"
            ]
        assert roads and sectors and triangles
        print(report)


if __name__ == "__main__":
    verify(sys.argv[1] if len(sys.argv) > 1 else "BeamEarth.zip")
