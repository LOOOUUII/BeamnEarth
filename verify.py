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
                    Image.open(io.BytesIO(z.read(v[1:]))).verify()
        items = [
            json.loads(line)
            for line in z.read(root + "main/items.level.json").splitlines()
        ]
        assert info["defaultSpawnPointName"] in [i["name"] for i in items]
        roads = sectors = triangles = 0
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
        assert roads and sectors and triangles
        print(report)


if __name__ == "__main__":
    verify(sys.argv[1] if len(sys.argv) > 1 else "BeamEarth.zip")
