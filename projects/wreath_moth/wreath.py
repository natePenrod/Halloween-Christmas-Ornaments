"""
wreath.py - the dense holly ring used by the large-moth designs (draft 3 onward).

14 identical clumps of 8 holly leaves sit exactly evenly round a solid band, so the
pattern closes with no seam where it wraps round. A light clean-up pass then fills tiny
notches and rounds off small spurs where leaves overlap, keeping the main holly points.

Sizes are in sketch units (ring 140 mm across) and scaled by K to the final ~196 mm.
"""
import math
import random

from shapely import affinity
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

R_OUT, R_IN = 70.0, 41.0       # ring radii before scaling
N_CLUMPS = 14
K = 1.34                       # final scale: ~196 mm across the leaves
LOOP_R = (R_OUT - 9) * K       # the hanging loop's neck starts on the hidden band
DESPUR = dict(notch=0.6, spur_r=0.8, spur_area=0.6)   # the "light" clean-up pass


def annulus(ro, ri, n=360):
    return Point(0, 0).buffer(ro, n // 4).difference(Point(0, 0).buffer(ri, n // 4))


def _leaf_arcs(L, W, n_sp, spike, bite):
    tips = [(0.0, 0.0)]
    for i in range(1, n_sp + 1):
        t = i / (n_sp + 0.6)
        tips.append((t * L, W / 2 * math.sin(math.pi * (0.15 + 0.8 * t)) ** 0.6 + spike * 0.5))
    tips.append((L, 0.0))
    arcs = []
    for (x0, y0), (x1, y1) in zip(tips, tips[1:]):
        arc = []
        for k in range(9):
            f = k / 8
            x = x0 + (x1 - x0) * f
            y = y0 + (y1 - y0) * f - bite * W * math.sin(math.pi * f)
            arc.append((x, max(y, 0.35 * W / 2 * math.sin(math.pi * min(x / L, 1)))))
        arcs.append(arc)
    return arcs


def holly_leaf(L, W, n_sp=3, spike=1.0, bite=0.18):
    """Holly leaf along +x from 0..L: spine cusps joined by concave arcs."""
    arcs = _leaf_arcs(L, W, n_sp, spike, bite)
    top = [p for a in arcs for p in a[:-1]] + [(L, 0.0)]
    bot = [(x, -y) for x, y in reversed(top[1:-1])]
    return Polygon(top + bot).buffer(0)


def place(poly, x, y, ang_deg):
    return affinity.translate(affinity.rotate(poly, ang_deg, origin=(0, 0)), x, y)


def make_template(rng):
    """One clump: (fan angle, length, width) for 8 leaves, 5 pointing out and 3 in."""
    return [(fan + rng.uniform(-4, 4), rng.uniform(19, 21), rng.uniform(9.5, 10.5))
            for fan in (-60, -30, 0, 30, 60, 150, 180, 210)]


def clump_template():
    return make_template(random.Random(5))


def _fill_small_holes(shape, min_area):
    return unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > min_area])
                        for p in getattr(shape, "geoms", [shape])])


def even_clumps(templates, n=N_CLUMPS):
    """n clumps exactly evenly spaced; clump i uses template i % len(templates), so any
    variation repeats cleanly round the ring (n must divide evenly)."""
    assert n % len(templates) == 0
    rm = (R_OUT + R_IN) / 2
    shapes = [annulus(R_OUT - 9, R_IN + 7)]
    for i in range(n):
        th = i * 2 * math.pi / n
        cx, cy = rm * math.cos(th), rm * math.sin(th)
        for fan, L, W in templates[i % len(templates)]:
            shapes.append(place(holly_leaf(L, W), cx, cy, math.degrees(th) + 90 + fan))
    out = _fill_small_holes(unary_union(shapes), 4)
    return unary_union([p for p in getattr(out, "geoms", [out]) if p.area > 2])


def despur(shape, notch=1.0, spur_r=1.6, spur_area=3.0):
    """Fill notches narrower than 2*notch, drop protrusions thinner than 2*spur_r unless
    they are bigger than spur_area (the main holly points), and fill pinholes left behind."""
    s = shape.buffer(notch, join_style=1).buffer(-notch, join_style=1)
    core = s.buffer(-spur_r, join_style=1).buffer(spur_r, join_style=1)
    prot = s.difference(core)
    keep = [p for p in getattr(prot, "geoms", [prot]) if p.area >= spur_area]
    return _fill_small_holes(unary_union([core] + keep).buffer(0), 8)


def dense_wreath(k=K):
    """The finished ring at scale k (no veins, no loop)."""
    w = even_clumps([clump_template()])
    return despur(affinity.scale(w, k, k, origin=(0, 0)), **DESPUR)
