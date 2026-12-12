"""Build a portable regional road graph and scenery database from an OSM extract."""

import osmium, sys, gzip, json
from shapely.geometry import box, LineString


def prepare(path, bounds, output="data/region.gz"):
    region = box(*bounds)
    features = []
    for o in osmium.FileProcessor(path).with_locations():
        if not (o.is_way() or o.is_node()):
            continue
        t = o.tags
        if o.is_node():
            if t.get("natural") != "tree" and "traffic_sign" not in t:
                continue
            if (
                not bounds[0] <= o.lon <= bounds[2]
                or not bounds[1] <= o.lat <= bounds[3]
            ):
                continue
            features.append(
                [
                    "tree" if t.get("natural") == "tree" else "sign",
                    [[o.lon, o.lat]],
                    dict(t),
                ]
            )
            continue
        h = t.get("highway", "")
        if (
            h.removesuffix("_link")
            in "motorway trunk primary secondary tertiary residential unclassified living_street service".split()
            and t.get("access") not in ("private", "no")
            and t.get("motor_vehicle") != "no"
            and t.get("tunnel") != "yes"
        ):
            k = "road"
        elif t.get("building") and o.is_closed():
            k = "building"
        elif t.get("barrier") == "guard_rail":
            k = "rail"
        elif o.is_closed() and (
            t.get("natural") in ("wood", "water") or t.get("landuse") == "forest"
        ):
            k = "water" if t.get("natural") == "water" else "wood"
        else:
            continue
        p = [[n.lon, n.lat] for n in o.nodes if n.location.valid()]
        if len(p) < 2 or not region.intersects(LineString(p)):
            continue
        if t.get("oneway") == "-1":
            p.reverse()
        features.append(
            [
                k,
                p,
                {
                    a: t[a]
                    for a in "highway name ref lanes width oneway bridge height building:levels junction maxspeed destination destination:ref".split()
                    if a in t
                },
            ]
        )
    with gzip.open(output, "wt") as f:
        json.dump([bounds, features], f)


if __name__ == "__main__":
    prepare(sys.argv[1], list(map(float, sys.argv[2:])))
