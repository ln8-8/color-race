"""Cuts the outlines for a 3D map out of Natural Earth (public domain) and writes them small.
  python map_make.py ne_10m_admin_0_countries.geojson assets/map_channel.json LON0 LON1 LAT0 LAT1 LAT_SCALE"""
import json
import math
import sys


def thin(p, e):
    """Douglas-Peucker."""
    keep, todo = {0, len(p) - 1}, [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        (x0, y0), (x1, y1) = p[a], p[b]
        L, best, at = math.hypot(x1 - x0, y1 - y0), 0, None
        for i in range(a + 1, b):
            x, y = p[i]
            d = abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L if L > 1e-9 else math.hypot(x - x0, y - y0)
            if d > best:
                best, at = d, i
        if best > e:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [p[i] for i in sorted(keep)]


def clip(p, box):
    for ax, lim, up in ((0, box[0], 1), (0, box[1], 0), (1, box[2], 1), (1, box[3], 0)):
        q, ok = [], lambda v: v[ax] >= lim if up else v[ax] <= lim       # noqa: B023,E731
        for a, b in zip(p, p[1:] + p[:1]):
            if ok(a) != ok(b):
                u = (lim - a[ax]) / (b[ax] - a[ax])
                q.append((a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])))
            if ok(b):
                q.append(b)
        p = q
        if not p:
            return p
    return p


if __name__ == "__main__":
    box, ref, out = tuple(map(float, sys.argv[3:7])), math.cos(math.radians(float(sys.argv[7]))), {}
    for f in json.load(open(sys.argv[1]))["features"]:
        g, cc = f["geometry"], f["properties"]["ISO_A2_EH"].lower()
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            p = clip([(x, y) for x, y, *_ in poly[0][:-1]], box)
            if len(p) < 4:
                continue
            p = [(x * ref, y) for x, y in p]
            area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
            p = thin(p + p[:1], .022)[:-1]
            if area > .03 and len(p) > 3:
                out.setdefault(cc, []).append([[round(x, 3), round(y, 3)] for x, y in p])
    json.dump(out, open(sys.argv[2], "w"))
    print({k: (len(v), sum(map(len, v))) for k, v in out.items()})
