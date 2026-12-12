import json, sys, zipfile, math
from pathlib import Path
import numpy as np, shapely as s
from scipy.interpolate import RegularGridInterpolator
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from roads import route, index, objects, elevation, directed, num, bounds, ll
from mesh import Mesh, materials


def build(config, out, progress=print):
    line = route(config["points"])
    margin = int(config["margin"])
    if not 50 <= margin <= 1000:
        raise ValueError("Rand 50–1000 m")
    corridor = line.buffer(margin)
    if not s.box(*bounds).covers(s.transform(corridor, ll, interleaved=False)):
        raise ValueError("Korridor außerhalb des importierten Gebiets")
    offset = np.array(line.centroid.coords[0])
    lo = np.floor(np.array(corridor.bounds[:2]) - offset) - 12
    hi = np.ceil(np.array(corridor.bounds[2:]) - offset) + 12
    step = int(config.get("grid", 4))
    if step not in (2, 4, 8) or np.prod((hi - lo) / step) > 1400000:
        raise ValueError(
            "Raster zu groß. Kürzere Strecke oder gröberes Raster auswählen."
        )
    progress(10)
    X, Y = np.meshgrid(*[np.arange(a, b + step, step) for a, b in zip(lo, hi)])
    Z = gaussian_filter(elevation(X + offset[0], Y + offset[1]), 0.8)
    Z -= Z.mean()

    def ground():
        return RegularGridInterpolator(
            (X[0], Y[:, 0]), Z.T.copy(), bounds_error=False, fill_value=None
        )

    dem = ground()
    m = Mesh()
    items = []
    roads = []
    scenery = []
    skipped = 0
    progress(22)
    for i in index.query(corridor, predicate="intersects"):
        k, g, t = objects[i]
        if k != "road":
            if corridor.covers(g):
                scenery.append((k, g, t))
            continue
        for seg in s.get_parts(g.intersection(corridor)):
            if seg.length < 1:
                continue
            p = np.array(seg.segmentize(4).coords) - offset
            one = directed(t)
            freeway = t["highway"] == "motorway"
            lanes = int(
                np.clip(
                    num(
                        t.get("lanes"),
                        3 if freeway else 1 if one or t["highway"] == "service" else 2,
                    ),
                    1,
                    8,
                )
            )
            width = np.clip(
                num(t.get("width"), lanes * (3.75 if freeway else 3.15)), 3, 35
            )
            roads.append((p, float(width), lanes, one, t))
    # Propagate clearance along connected roads, never across unrelated crossings.
    import networkx as nx

    links = nx.Graph()
    deck = set()
    tangents = {}
    for p, w, n, one, t in roads:
        for a, b in zip(p, p[1:]):
            links.add_edge(tuple(a), tuple(b), weight=math.dist(a, b))
        if t.get("bridge", "no") != "no":
            deck.update(map(tuple, p))
        for a, b in ((p[0], p[1]), (p[-1], p[-2])):
            tangents.setdefault(tuple(a), []).append((b - a) / math.dist(a, b))
    distance = (
        nx.multi_source_dijkstra_path_length(links, deck, cutoff=190) if deck else {}
    )

    def clearance(p):
        u = np.array([distance.get(tuple(a), 190) for a in p]) / 190
        return 6.2 * (1 - 3 * u**2 + 2 * u**3)

    samples = np.concatenate(
        [np.column_stack((p, np.full(len(p), w / 2))) for p, w, *_ in roads]
    )
    near = cKDTree(samples[:, :2])
    d, j = near.query(np.stack([X, Y], 2))
    # Lower terrain beneath the ribbon and feather its shoulders.
    depth = np.clip((samples[j, 2] + step + 2 - d) / (step + 1), 0, 1)
    Z -= depth * 0.28
    floor = ground()
    grid = np.stack([X, Y, Z], 2)
    mask = s.contains_xy(corridor, X[:-1, :-1] + offset[0], Y[:-1, :-1] + offset[1])
    for a, b, c in [
        (grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:]),
        (grid[:-1, :-1], grid[1:, 1:], grid[1:, :-1]),
    ]:
        m.add("grass", np.stack([a[mask], b[mask], c[mask]], 1))
    progress(36)

    def ribbon(p, z, width, key):
        tangent = np.gradient(p, axis=0)
        for end in (0, -1):
            directions = tangents.get(tuple(p[end]), [])
            if len(directions) == 2 and np.dot(*directions) < -0.6:
                delta = directions[0] - directions[1]
                tangent[end] = delta * np.sign(np.dot(tangent[end], delta))
        normal = np.column_stack([-tangent[:, 1], tangent[:, 0]])
        normal /= np.maximum(np.linalg.norm(normal, axis=1)[:, None], 1e-8)

        def side(dist, h=0):
            return np.column_stack([p + normal * dist, z + h])

        m.strip(key, side(width / 2), side(-width / 2))
        return side

    for i, (p, w, n, one, t) in enumerate(roads):
        lift = clearance(p)
        z = dem(p) + 0.08 + lift
        side = ribbon(p, z, w, "asphalt")
        for sign in (-1, 1):
            edge = sign * w / 2
            m.strip(
                "concrete",
                side(edge),
                side(edge, -0.55 - lift * (t.get("bridge", "no") == "no")),
            )
            if t.get("bridge", "no") != "no":
                rail = edge + sign * 0.16
                m.strip("steel", side(rail, 0.52), side(rail, 0.86))
                m.strip("steel", side(rail, 0.86), side(rail, 0.52))
                m.strip("steel", side(rail - 0.09, 0.86), side(rail + 0.09, 0.86))
                for j in range(0, len(p) - 1, 2):
                    a = side(rail - 0.05)[j : j + 2].copy()
                    a[1] = a[0] + (a[1] - a[0]) * 0.05
                    m.strip("steel", a, a + [0, 0, 0.7])
            if t["highway"] not in ("residential", "service", "living_street"):
                m.strip(
                    "paint",
                    side(edge - 0.16 * sign + 0.065, 0.018),
                    side(edge - 0.16 * sign - 0.065, 0.018),
                )
        if n > 1 and t["highway"] not in ("service", "residential"):
            dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            for lane in range(1, n):
                mid = w * (lane / n - 0.5)
                a, b = side(mid + 0.075, 0.02), side(mid - 0.075, 0.02)
                period = 18 if t["highway"] == "motorway" else 9
                for start in np.arange(0, dist[-1], period):
                    end = min(start + period / 3, dist[-1])
                    u = np.r_[start, dist[(dist > start) & (dist < end)], end]
                    m.strip(
                        "paint",
                        *[
                            np.column_stack([np.interp(u, dist, col) for col in v.T])
                            for v in (a, b)
                        ],
                    )
        nodes = np.column_stack([p, z, np.full(len(p), w)]).round(4).tolist()
        items.append(
            dict(
                name=f"road{i}",
                material="be_nav",
                position=nodes[0][:3],
                overObjects=True,
                oneWay=one,
                autoLanes=True,
                autoJunction=t.get("bridge", "no") == "no",
                drivability=1,
                nodes=nodes,
                **{"class": "DecalRoad"},
            )
        )
    progress(55)
    rng = np.random.default_rng(42)
    footprints = [g for k, g, t in scenery if k in ("building", "water")]
    blocked = s.STRtree(footprints)
    roadmask = s.STRtree(
        [s.LineString(p + offset).buffer(w / 2 + 0.5) for p, w, *_ in roads]
    )

    def tree(pt):
        nonlocal skipped
        if len(blocked.query(pt, predicate="intersects")) or len(
            roadmask.query(pt, predicate="intersects")
        ):
            skipped += 1
            return
        p = np.array(pt.coords[0]) - offset
        h = floor(p)[0]
        a = np.arange(7) * math.pi / 3
        ring = np.column_stack(
            [np.cos(a) * 2 + p[0], np.sin(a) * 2 + p[1], np.full(7, h - 0.3)]
        )
        m.strip("pine", ring, np.tile([*p, h + rng.uniform(6, 13)], (7, 1)))

    for k, g, t in scenery:
        if k == "tree":
            tree(g)
        elif k == "wood":
            x, y, u, v = g.bounds
            for pt in rng.uniform(
                [x, y], [u, v], (min(3000, int((u - x) * (v - y) / 95)), 2)
            ):
                if g.contains(s.Point(pt)):
                    tree(s.Point(pt))
        elif k == "rail":
            p = np.array(g.segmentize(4).coords) - offset
            side = ribbon(p, dem(p) + 0.85, 0.16, "steel")
            for a in [-0.08, 0.08]:
                m.strip("steel", side(a), side(a, -0.32))
        elif k == "sign":
            x, y = np.array(g.coords[0]) - offset
            h = dem([x, y])[0]
            if len(roadmask.query(g, predicate="intersects")):
                skipped += 1
                continue
            for w, l, r, key in [(0.05, 0, 2.4, "steel"), (0.42, 1.9, 2.55, "blue")]:
                a = [[x - w, y, h + l], [x + w, y, h + l]]
                b = [[x - w, y, h + r], [x + w, y, h + r]]
                m.strip(key, a, b)
                m.strip(key, b, a)
        elif k in ("building", "water"):
            if k == "building" and len(roadmask.query(g, predicate="intersects")):
                skipped += 1
                continue
            for poly in s.get_parts(g):
                if poly.geom_type != "Polygon":
                    continue
                p = np.asarray(s.orient_polygons(poly).exterior.coords) - offset
                h = floor(p)
                top = (
                    float(
                        h.max()
                        + np.clip(
                            num(t.get("height"), 3 * num(t.get("building:levels"), 2)),
                            2,
                            180,
                        )
                    )
                    if k == "building"
                    else h.mean() + 0.1
                )
                if k == "building":
                    m.strip(
                        "wall",
                        np.column_stack([p, np.full(len(p), top)]),
                        np.column_stack([p, h - 1]),
                    )
                for tri in s.constrained_delaunay_triangles(poly).geoms:
                    m.add(
                        "roof" if k == "building" else "water",
                        np.column_stack(
                            [
                                np.array(s.orient_polygons(tri).exterior.coords)[:3]
                                - offset,
                                np.full(3, top),
                            ]
                        ),
                    )
    progress(70)
    prefix = "levels/beamearth/"
    start = np.array(line.coords[0]) - offset
    items.extend(
        [
            {"class": "ScatterSky", "name": "sky"},
            {
                "class": "SpawnSphere",
                "name": "spawns_default",
                "position": [*start, dem(start)[0] + clearance([start])[0] + 1.2],
                "radius": 1,
            },
        ]
    )
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=2) as z:
        count, chunks = m.write(z, prefix, items)
        progress(88)
        materials(z, prefix)
        info = dict(
            title="BeamEarth",
            authors="BeamEarth · © OpenStreetMap contributors",
            size=(hi - lo).tolist(),
            defaultSpawnPointName="spawns_default",
            spawnPoints=[dict(objectname="spawns_default", translationId="Start")],
        )
        stats = dict(
            meters=round(line.length),
            roads=len(roads),
            triangles=count,
            sectors=chunks,
            rejected=skipped,
        )
        for fn, obj in [("info", info), ("report", stats), ("route", config)]:
            z.writestr(prefix + fn + ".json", json.dumps(obj, allow_nan=False))
        z.writestr(
            prefix + "main/items.level.json",
            "".join(json.dumps(o, allow_nan=False) + "\n" for o in items),
        )
        z.write("data/CREDITS.md", prefix + "CREDITS.md")
        z.write("data/terrain.md", prefix + "terrain.md")
    progress(100)
    return stats


if __name__ == "__main__":
    print(
        build(
            json.load(open(sys.argv[1] if len(sys.argv) > 1 else "route.json")),
            "BeamEarth.zip",
        )
    )
