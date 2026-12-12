"""Brandenburg LGB, ETRS89 / UTM 33N. No substitution of demo data."""

from pathlib import Path
import io, zipfile, math, concurrent.futures
import numpy as np
from PIL import Image
import requests
from germany import download
from pyproj import Transformer
import shapely as s

ROOT = "https://data.geobasis-bb.de/geobasis/daten/"
FOLDERS = {"dgm": "dgm/tif", "dop": "dop/rgb_jpg", "lod2": "3d_gebaeude/lod2_gml"}
CACHE = Path(".cache/lgb")


def get_tile(job):
    k, x, y = job
    name = f"{k}_33{x}-{y}.zip"
    path = CACHE / name
    if not path.exists():
        try:
            download(ROOT + FOLDERS[k] + "/" + name, path, 180_000_000)
        except requests.HTTPError as e:
            if k == "lod2" and e.response.status_code == 404:
                return None
            raise
    if not zipfile.is_zipfile(path):
        raise ValueError("Keine gültige LGB-Kachel: " + name)
    return path


def fetch(tiles):
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [(k, x, y) for x, y in tiles for k in FOLDERS]
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        return dict(zip(jobs, pool.map(get_tile, jobs)))


def read(path, ext):
    with zipfile.ZipFile(path) as z:
        return z.read(next(name for name in z.namelist() if name.lower().endswith(ext)))


def triangulate(rings):
    """Project a planar CityGML polygon on its dominant plane and preserve winding."""
    p = rings[0]
    n = np.cross(p[:-1] - p[0], p[1:] - p[0]).sum(0)
    axis = abs(n).argmax()
    if abs(n[axis]) < 1e-8:
        return []
    cols = [(axis + 1) % 3, (axis + 2) % 3]
    face = s.Polygon(p[:, cols], [h[:, cols] for h in rings[1:]])
    if not face.is_valid:
        face = face.buffer(0)
    out = []
    for tri in s.constrained_delaunay_triangles(face).geoms:
        q = np.array(s.orient_polygons(tri, exterior_cw=n[axis] < 0).exterior.coords)[
            :3
        ]
        v = np.empty((3, 3))
        v[:, cols] = q
        v[:, axis] = p[0, axis] - (q - p[0, cols]) @ n[cols] / n[axis]
        out.append(v)
    return out


class Region:
    def __init__(self, crs, offset, X, Y):
        from rasterio.io import MemoryFile
        from scipy.ndimage import map_coordinates

        self.offset = offset
        self.proj = Transformer.from_crs(crs, 25833, always_xy=True).transform
        self.back = Transformer.from_crs(25833, crs, always_xy=True).transform
        u, v = self.proj(X + offset[0], Y + offset[1])
        a, b, c, d = (
            math.floor(u.min() / 1000),
            math.floor(v.min() / 1000),
            math.ceil(u.max() / 1000),
            math.ceil(v.max() / 1000),
        )
        if not (250 < a < c < 510 and 5670 < b < 5950) or (c - a) * (d - b) > 24:
            raise ValueError("HQ: Brandenburg, maximal 24 km² Kachelfläche")
        tiles = [(i, j) for i in range(a, c) for j in range(b, d)]
        self.files = fetch(tiles)
        self.bbox = (a, b, c, d)
        self.ortho = Image.new("RGB", (1024 * (c - a), 1024 * (d - b)))
        dem = np.empty(((d - b) * 1000, (c - a) * 1000), np.float32)
        for i, j in tiles:
            x, y = i - a, d - 1 - j
            with MemoryFile(read(self.files["dgm", i, j], ".tif")) as f, f.open() as ds:
                if (
                    ds.shape != (1000, 1000)
                    or abs(ds.bounds.left - i * 1000) > 1
                    or abs(ds.bounds.bottom - j * 1000) > 1
                ):
                    raise ValueError("Falsches DGM-Raster")
                dem[y * 1000 : (y + 1) * 1000, x * 1000 : (x + 1) * 1000] = ds.read(
                    1, masked=True
                ).filled(np.nan)
            dop = self.files["dop", i, j]
            world = np.fromstring(read(dop, ".jgw").decode(), sep=" ")
            if not np.allclose(
                world,
                [0.2, 0, 0, -0.2, 1000 * i + 0.1, 1000 * (j + 1) - 0.1],
                atol=0.01,
                rtol=0,
            ):
                raise ValueError("DOP20-Georeferenzierung ungültig")
            with Image.open(io.BytesIO(read(dop, ".jpg"))) as im:
                if im.size != (5000, 5000):
                    raise ValueError("DOP20 erwartet")
                im.draft("RGB", (1024, 1024))
                self.ortho.paste(
                    im.resize((1024, 1024), Image.Resampling.LANCZOS),
                    (1024 * x, 1024 * y),
                )
        self.ortho = self.ortho.resize(
            tuple(min(4096, 2 ** math.ceil(math.log2(n))) for n in self.ortho.size),
            Image.Resampling.LANCZOS,
        )
        self.z = map_coordinates(
            dem, [d * 1000 - v - 0.5, u - a * 1000 - 0.5], order=1, mode="nearest"
        ).astype(float)
        if not np.isfinite(self.z).all():
            raise ValueError("DGM1 hat Datenlücken")
        self.base = self.z.mean()
        self.stats = dict(
            tiles=len(tiles),
            lod2Tiles=sum(
                k == "lod2" and p is not None for (k, i, j), p in self.files.items()
            ),
            atlas=list(self.ortho.size),
        )

    def uv(self, p):
        a, b, c, d = self.bbox
        u, v = self.proj(p[:, 0] + self.offset[0], p[:, 1] + self.offset[1])
        return np.column_stack([(u / 1000 - a) / (c - a), (v / 1000 - b) / (d - b)])

    def buildings(self, corridor):
        import xml.etree.ElementTree as ET

        seen = set()
        for (k, i, j), path in self.files.items():
            if k != "lod2" or path is None:
                continue
            for _, el in ET.iterparse(io.BytesIO(read(path, ".gml"))):
                if not el.tag.endswith("}Building"):
                    continue
                uid = el.get("{http://www.opengis.net/gml}id")
                if uid and uid in seen:
                    continue
                seen.add(uid)
                faces = []
                footprint = []
                for name, key in [
                    ("GroundSurface", "base"),
                    ("RoofSurface", "roof"),
                    ("WallSurface", "wall"),
                ]:
                    for surface in el.iterfind(".//{*}" + name):
                        for polygon in surface.iterfind(".//{*}Polygon"):
                            rings = []
                            for l in polygon.iterfind(".//{*}posList"):
                                coords = np.fromstring(l.text, sep=" ").reshape(-1, 3)
                                if len(coords) < 4:
                                    continue
                                coords[:, :2] = np.column_stack(
                                    self.back(*coords[:, :2].T)
                                )
                                rings.append(coords)
                            if not rings:
                                continue
                            if key == "base":
                                footprint.append(
                                    s.Polygon(
                                        rings[0][:, :2], [r[:, :2] for r in rings[1:]]
                                    ).buffer(0)
                                )
                            else:
                                faces.append((key, rings))
                el.clear()
                if not footprint or not faces:
                    continue
                g = s.union_all(footprint)
                if g.area > 1 and corridor.covers(g):
                    yield "building", g, dict(faces=faces, uid=uid)

    def building_mesh(self, m, g, t, floor):
        # Extend only wall bases to terrain. Preserve surveyed roof elevations.
        parts = []
        for key, rings in t["faces"]:
            for ring in rings:
                ring[:, :2] -= self.offset
                ring[:, 2] -= self.base
            if key == "wall":
                p = rings[0]
                z = floor(p[:, :2])
                low = p[:, 2] <= p[:, 2].min() + 0.15
                p[low, 2] = np.minimum(p[low, 2], z[low] - 0.35)
            triangles = triangulate(rings)
            if triangles:
                parts.append((key, triangles))
        walls = [tri for k, tri in parts if k == "wall"]
        if not walls or not any(k == "roof" for k, _ in parts):
            return False
        points = np.concatenate(walls).reshape(-1, 3)
        feet = points[points[:, 2] <= floor(points[:, :2]) + 0.05]
        if not len(feet) or not np.any(
            s.dwithin(g, s.points(feet[:, :2] + self.offset), 0.1)
        ):
            return False
        for key, triangles in parts:
            m.add(key, triangles)
        return True

    def credits(self, z, prefix):
        z.writestr(
            prefix + "LGB.txt",
            "GeoBasis-DE / LGB · Datenlizenz Deutschland – Namensnennung – Version 2.0\nhttps://www.govdata.de/dl-de/by-2-0\nDGM1, DOP20, LoD2: Ausschnitt, Reprojektion, Rasterung, Texturierung, Geländeanpassung, Triangulation durch BeamEarth.\n"
            + "\n".join(
                ROOT + FOLDERS[k] + "/" + path.name
                for (k, i, j), path in self.files.items()
                if path
            ),
        )
        z.write("assets/LICENSE.md", prefix + "ASSETS.md")
