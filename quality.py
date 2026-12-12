"""Measure geometry before packaging. Warnings are preserved, not certified away."""

import numpy as np
import shapely as s
from scipy.spatial import cKDTree


def audit(items, forest, accepted, scenery, roadmask, blocked, offset, floor, m):
    buildings = [g for k, g, t in scenery if k == "building" and id(g) in accepted]
    index = s.STRtree(buildings)
    conflicts = sum(
        g.intersection(buildings[j]).area > 1e-6
        for i, g in enumerate(buildings)
        for j in index.query(g)
        if j > i
    )
    # Check every building's actual wall contact with the final triangulated terrain.
    floats = 0
    walls = m.parts.get("wall", [])
    if walls:
        points = np.concatenate(walls).reshape(-1, 3)
        base = points[points[:, 2] <= floor(points[:, :2]) + 0.05]
        contacts = s.STRtree(s.points(base[:, :2] + offset))
        floats = sum(
            not len(contacts.query(g, predicate="dwithin", distance=0.1))
            for g in buildings
        )
    else:
        floats = len(buildings)
    positions = np.array([i["position"] for i in forest.instances]).reshape(-1, 3)
    pts = s.points(positions[:, :2] + offset)
    overlaps = len(cKDTree(positions[:, :2]).query_pairs(5.8))

    def hit(idx):
        return len(set(idx.query(pts, predicate="dwithin", distance=2.6)[0]))

    bad = dict(
        overlappingBuildings=int(conflicts),
        floatingBuildings=floats,
        treesOverRoad=hit(roadmask),
        treesOverStructures=hit(blocked),
        overlappingTrees=overlaps,
        floatingTrees=int(sum(positions[:, 2] - floor(positions[:, :2]) > 0.1)),
    )
    roads = [o for o in items if o["class"] == "DecalRoad"]
    nodes = [np.asarray(o["nodes"])[:, :3] for o in roads]
    lines = [s.LineString(p[:, :2]) for p in nodes]
    index = s.STRtree(lines)

    def height(i, pt):
        p = nodes[i]
        return np.interp(
            lines[i].project(pt),
            np.r_[0, np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))],
            p[:, 2],
        )

    warnings = []
    bridges = 0
    checks = 0
    for i, road in enumerate(roads):
        p = nodes[i]
        d = np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)
        slope = np.diff(p[:, 2]) / np.maximum(d, 0.05)
        if abs(slope).max() > 0.12 or abs(np.diff(slope)).max(initial=0) > 0.035:
            warnings.append(
                dict(road=road["name"], type="grade", peak=float(abs(slope).max()))
            )
        if road["autoJunction"]:
            continue
        bridges += 1
        for j in index.query(lines[i], predicate="crosses"):
            if not roads[j]["autoJunction"]:
                continue
            for point in s.get_parts(lines[i].intersection(lines[j])):
                if point.geom_type != "Point":
                    continue
                gap = height(i, point) - height(j, point) - 0.6
                checks += 1
                if gap < 4.5:
                    warnings.append(
                        dict(
                            road=road["name"],
                            type="clearance",
                            under=roads[j]["name"],
                            meters=gap,
                        )
                    )
    return dict(checks=bad, bridges=bridges, bridgeCrossings=checks, warnings=warnings)
