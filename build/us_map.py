"""The outline map on the front page: python3 -I build/us_map.py  ->  app/static/us-states.json

Source: us-atlas 3.0.1 (ISC licence), the US Census Bureau's 2017 state boundaries (public domain), already projected
onto a 975 x 610 sheet with Alaska and Hawaii moved in. Coordinates keep one decimal, so an outline
stays smooth when the page zooms in on one state. See data/map/SOURCES.md.
"""
import json, urllib.request
from itertools import accumulate
from pathlib import Path

URL = "https://cdn.jsdelivr.net/npm/us-atlas@3.0.1/states-albers-10m.json"
OUT = Path(__file__).resolve().parents[1] / "app/static/us-states.json"
IDS = dict(zip(
    "01 02 04 05 06 08 09 10 11 12 13 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 44 45 46 47 48 49 50 51 53 54 55 56".split(),
    "al ak az ar ca co ct de dc fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh ok or pa ri sc sd tn tx ut vt va wa wv wi wy".split()))


def decode(topo):
    """Every arc as points with one decimal; an arc is stored as steps from the point before."""
    (kx, ky), (dx, dy) = topo["transform"]["scale"], topo["transform"]["translate"]
    return [[(round(x * kx + dx, 1), round(y * ky + dy, 1)) for x, y in accumulate(arc, lambda a, b: (a[0] + b[0], a[1] + b[1]))] for arc in topo["arcs"]]


def ring(arcs, ids):
    """One closed outline: arcs joined end to end, ~i meaning arc i backwards, repeated points dropped."""
    points = [p for i in ids for p in (arcs[i] if i >= 0 else arcs[~i][::-1])]
    return [p for i, p in enumerate(points) if not i or p != points[i - 1]]


def path(arcs, shape):
    polygons = [shape["arcs"]] if shape["type"] == "Polygon" else shape["arcs"]
    rings = [ring(arcs, r) for polygon in polygons for r in polygon]
    return "".join("M" + "L".join(f"{x:g},{y:g}" for x, y in r[:-1]) + "Z" for r in rings if len(r) > 3)


assert ring([[(0, 0), (1, 0), (1, 0), (1, 1)], [(0, 0), (1, 1)]], [0, ~1]) == [(0, 0), (1, 0), (1, 1), (0, 0)]

if __name__ == "__main__":
    topo = json.load(urllib.request.urlopen(URL, timeout=60))
    arcs = decode(topo)
    states = [{"id": "us-" + IDS[s["id"]], "name": s["properties"]["name"], "d": path(arcs, s)} for s in topo["objects"]["states"]["geometries"] if s["id"] in IDS]
    assert len(states) == 51 and all(s["d"] for s in states)
    OUT.write_text(json.dumps(sorted(states, key=lambda s: s["name"]), separators=(",", ":")) + "\n")
    print(len(states), "states,", OUT.stat().st_size, "bytes")
