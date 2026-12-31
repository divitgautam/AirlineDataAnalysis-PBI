"""Coastline behind the route map: trims Natural Earth 1:50m land (public domain, via npm world-atlas land-50m.json) to the map window.
Run once: python _build/make_land.py <land-50m.json>   ->  reference/land_window.json (rings of [lon, lat]). Coastlines only, no borders."""
import json
import sys
from pathlib import Path

WIN = (20, -5, 110, 45)      # lon/lat window, wider than the map so the clip edge is never visible
TOL = 0.06                   # degrees: about half a pixel on the map


def rings(topo):
    (sx, sy), (tx, ty) = topo["transform"]["scale"], topo["transform"]["translate"]
    arcs = []
    for a in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in a:
            x, y = x + dx, y + dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    for g in topo["objects"]["land"]["geometries"]:
        for poly in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]):
            for ring in poly:
                pts = []
                for i in ring:
                    seg = arcs[i] if i >= 0 else arcs[~i][::-1]
                    pts += seg[1:] if pts else seg
                yield pts


def clip(pts):
    """Sutherland-Hodgman against the window."""
    for axis, lim, keep in ((0, WIN[0], 1), (0, WIN[2], -1), (1, WIN[1], 1), (1, WIN[3], -1)):
        out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            inp, inq = (p[axis] - lim) * keep >= 0, (q[axis] - lim) * keep >= 0
            if inp: out.append(p)
            if inp != inq:
                t = (lim - p[axis]) / (q[axis] - p[axis])
                out.append(tuple(p[k] + t * (q[k] - p[k]) for k in (0, 1)))
        pts = out
        if not pts: return []
    return pts


def thin(pts):
    """Drop points closer than TOL to the last kept one."""
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > TOL * 2: out.append(p)
    return out


if __name__ == "__main__":
    kept = [thin(c) for c in map(clip, rings(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))) if len(c) > 3]
    kept = [[[round(x, 2), round(y, 2)] for x, y in r] for r in kept if len(r) > 3]
    inside = lambda lon, lat: sum(sum((a[1] > lat) != (b[1] > lat) and lon < (b[0] - a[0]) * (lat - a[1]) / (b[1] - a[1]) + a[0]
                                      for a, b in zip(r, r[1:] + r[:1])) for r in kept) % 2 == 1
    assert inside(77.2, 28.6) and inside(45, 24) and not inside(65, 15), "Delhi and Riyadh on land, Arabian Sea not"
    out = Path(__file__).resolve().parents[1] / "reference" / "land_window.json"
    out.write_text(json.dumps(kept, separators=(",", ":")), encoding="utf-8")
    print(len(kept), "rings,", sum(map(len, kept)), "points,", out.stat().st_size, "bytes")
