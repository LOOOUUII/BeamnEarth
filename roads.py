import os
import gzip, json, math, networkx as nx, numpy as np, shapely as s
from scipy.spatial import cKDTree
from pyproj import Transformer
from pathlib import Path
from PIL import Image
import requests

bounds, features = json.load(gzip.open(os.getenv("BE_REGION", "data/region.gz")))
west, south, east, north = bounds
crs = f"+proj=aeqd +lat_0={(south + north) / 2} +lon_0={(west + east) / 2} +datum=WGS84 +units=m"
xy = Transformer.from_crs(4326, crs, always_xy=True).transform
ll = Transformer.from_crs(crs, 4326, always_xy=True).transform
graph = nx.DiGraph()
objects = []


def directed(t):
    return t.get("oneway") in ("yes", "1", "true", "-1") or (
        "oneway" not in t
        and (t["highway"] == "motorway" or t.get("junction") == "roundabout")
    )


def num(v, d):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def cost(h):
    return {
        "motorway": 0.58,
        "motorway_link": 0.77,
        "trunk": 0.8,
        "primary": 0.9,
        "residential": 1.2,
        "service": 1.8,
    }.get(h, 1.0)


for kind, pts, tags in features:
    p = list(zip(*xy(*zip(*pts))))
    if kind == "road":
        dense = list(s.LineString(p).segmentize(20).coords)
        for a, b in zip(dense, dense[1:]):
            if a == b:
                continue
            graph.add_edge(
                a,
                b,
                weight=math.dist(a, b) * cost(tags["highway"]),
                meters=math.dist(a, b),
                highway=tags["highway"],
            )
            if not directed(tags):
                graph.add_edge(
                    b,
                    a,
                    weight=math.dist(a, b) * cost(tags["highway"]),
                    meters=math.dist(a, b),
                    highway=tags["highway"],
                )
    if len(p) < 2:
        g = s.Point(p[0])
    elif kind in ("wood", "building", "water") and len(p) > 3:
        g = s.Polygon(p).buffer(0)
    else:
        g = s.LineString(p)
    if not g.is_empty:
        objects.append((kind, g, tags))
nodes = list(graph)
tree = cKDTree(nodes)
index = s.STRtree([g for _, g, _ in objects])


def route(points):
    if not 2 <= len(points) <= 80:
        raise ValueError("2 bis 80 Punkte wählen")
    coords = list(zip(*xy(*zip(*points))))
    d, ids = tree.query(coords)
    # Compare local road headings with the stroke, especially on divided highways.
    for j, point in enumerate(coords):
        before = coords[max(0, j - 1)]
        after = coords[min(len(coords) - 1, j + 1)]
        heading = np.subtract(after, before)
        heading = heading / max(0.001, np.linalg.norm(heading))

        def score(i):
            node = nodes[i]
            options = []
            edges = (
                graph.out_edges(node, data=True)
                if j + 1 < len(coords)
                else graph.in_edges(node, data=True)
            )
            for a, b, meta in edges:
                direction = np.subtract(b, a) / meta["meters"]
                alignment = float(np.dot(heading, direction))
                # Prefer a matching motorway to a nearby ramp or opposite carriageway.
                penalty = 40 * max(0.0, 0.75 - alignment)
                if meta["highway"] != "motorway":
                    penalty += 10
                options.append(16 * cost(meta["highway"]) + penalty)
            return math.dist(node, point) + min(options, default=100.0)

        candidates = tree.query_ball_point(point, min(180, d[j] + 45))
        if candidates:
            ids[j] = min(candidates, key=score)
    if max(d) > 180:
        raise ValueError("Kein Straßenknoten im Umkreis von 180 m. Datengebiet prüfen.")
    path = [nodes[ids[0]]]
    for i in ids[1:]:
        try:
            path.extend(
                nx.shortest_path(graph, path[-1], nodes[i], weight="weight")[1:]
            )
        except nx.NetworkXNoPath as exc:
            raise ValueError(
                "Keine durchgehende Fahrtrichtung. Wegpunkte prüfen."
            ) from exc
    if len(path) < 2:
        raise ValueError("Punkte liegen zu nah beieinander")
    line = s.LineString(path)
    if line.length > 12000:
        raise ValueError("Maximal 12 km")
    return line


def elevation(X, Y):
    lon, lat = ll(X, Y)
    if Path("data/dem.tif").exists():
        import rasterio
        from rasterio.warp import reproject, Resampling

        with rasterio.open("data/dem.tif") as ds:
            out = np.empty_like(X, dtype=float)
            step = X[0, 1] - X[0, 0]
            reproject(
                rasterio.band(ds, 1),
                out,
                dst_transform=rasterio.transform.from_origin(
                    X.min() - step / 2, Y.max() + step / 2, step, step
                ),
                dst_crs=crs,
                dst_nodata=np.nan,
                resampling=Resampling.bilinear,
            )
            if not np.isfinite(out).all():
                raise ValueError("GeoTIFF deckt Gebiet nicht ab")
            return out[::-1].copy()
    u = (lon + 180) / 360 * 8192
    v = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) * 4096
    z = np.zeros_like(X, dtype=float)
    from scipy.ndimage import map_coordinates

    for x in range(int(u.min()), int(u.max()) + 1):
        for y in range(int(v.min()), int(v.max()) + 1):
            mask = (u.astype(int) == x) & (v.astype(int) == y)
            f = Path(f"data/{x}-{y}.png")
            if not f.exists():
                r = requests.get(
                    f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/13/{x}/{y}.png",
                    timeout=15,
                )
                r.raise_for_status()
                f.write_bytes(r.content)
            h = np.array(Image.open(f), float)[:, :, :3] @ [256, 1, 1 / 256] - 32768
            z[mask] = map_coordinates(
                h,
                [(v[mask] - y) * 256 - 0.5, (u[mask] - x) * 256 - 0.5],
                order=1,
                mode="nearest",
            )
    return z
