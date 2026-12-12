"""Geometry shared by roadside furniture and vegetation."""

import numpy as np
import shapely as s


def reserve_buildings(scenery, roadmask):
    # Retain the larger footprint if OSM contains duplicate or overlapping outlines.
    buildings = sorted(
        (g for k, g, t in scenery if k == "building"), key=lambda g: -g.area
    )
    tree = s.STRtree(buildings)
    keep = set()
    for g in buildings:
        if len(roadmask.query(g, predicate="intersects")):
            continue
        if any(
            id(buildings[j]) in keep and buildings[j].intersection(g).area > 1e-6
            for j in tree.query(g)
        ):
            continue
        keep.add(id(g))
    return keep


def post(m, key, base, height, radius=0.065, n=5):
    a = np.linspace(0, 2 * np.pi, n + 1)
    ring = base + np.column_stack(
        [np.cos(a) * radius, np.sin(a) * radius, np.zeros_like(a)]
    )
    m.strip(key, ring + [0, 0, height], ring)


def plant(m, pt, h, rng):
    height = rng.uniform(6, 14)
    p = np.array([*pt, h])
    post(m, "bark", p - [0, 0, 0.65], height * 0.63 + 0.65, 0.16, 5)
    a = np.linspace(0, 2 * np.pi, 8) + rng.uniform(0, 6)
    unit = np.column_stack([np.cos(a), np.sin(a), np.zeros_like(a)])
    scale = rng.uniform(0.8, 1.0, (len(a), 1))
    scale[-1] = scale[0]

    def ring(r, z):
        return p + unit * scale * r + [0, 0, z * height]

    if rng.random() < 0.54:
        for z, r in [(0.21, 2.1), (0.42, 1.7), (0.64, 1.2)]:
            m.strip("pine", ring(0, z + 0.36), ring(r, z))
    else:
        layers = [
            ring(0, 0.29),
            ring(2, 0.43),
            ring(2.35, 0.67),
            ring(1.6, 0.88),
            ring(0, 1),
        ]
        for a, b in zip(layers, layers[1:]):
            m.strip("leaf", b, a)


def exit_board(m, p, w, floor, blocked, roads, offset):
    # Blue German exit board perpendicular to the local ramp tangent.
    for j in range(0, len(p) - 1, 3):
        d = p[j + 1] - p[j]
        d = d / np.linalg.norm(d)
        right = np.array([d[1], -d[0]])
        center = p[j] + right * (w / 2 + 3.4)
        pt = s.Point(center + offset)
        if any(
            len(idx.query(pt, predicate="dwithin", distance=2.1))
            for idx in (blocked, roads)
        ):
            continue
        h = floor(center)[0] + 3.2
        for sign in (-1, 1):
            q = center + sign * right * 1.35
            base = floor(q)[0] - 0.45
            post(m, "fixture", np.array([*q, base]), h - base)

        def corner(x, z):
            return [*(center + x * right - 0.09 * d), h + z]

        a, b, c, e = corner(-2, -0.8), corner(2, -0.8), corner(2, 0.8), corner(-2, 0.8)
        m.add("exit", [[a, b, c], [a, c, e]])
        m.add("fixture", [[a, c, b], [a, e, c]])
        return True
    return False


def terrain_sampler(lo, step, height):
    """Match the two actual terrain triangles per cell, including their diagonal."""

    def sample(points):
        uv = (np.atleast_2d(points) - lo) / step
        ix, iy = np.floor(uv).astype(int).T
        ix = ix.clip(0, height.shape[1] - 2)
        iy = iy.clip(0, height.shape[0] - 2)
        x, y = uv.T - [ix, iy]
        z00, z11 = height[iy, ix], height[iy + 1, ix + 1]
        return (
            (1 - np.maximum(x, y)) * z00
            + np.minimum(x, y) * z11
            + np.maximum(x - y, 0) * height[iy, ix + 1]
            + np.maximum(y - x, 0) * height[iy + 1, ix]
        )

    return sample
