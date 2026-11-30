"""
moth.py - the large death's-head hawkmoth for the dense wreath (an original design).

Wings: the starting front and rear wing outlines are smooth closed curves drawn through
the points in assets/wing_curves.json (right-hand side, joined to the body); the shaping
below poses and reshapes them.
  * front wing: lifted 14 degrees as a whole, 18% shorter (span kept)
  * rear wing: tilted, slid down the abdomen, and its hidden top edge raised under the
    front wing so the gap between the wings opens only towards the tips. Its visible top
    edge is one curve aimed back at the upper abdomen; its lower edge swells outward a
    little, easing in and out so there is no kink.
Body: skull thorax with the wide-grin face (from draft 2), head, antennae, and an abdomen
with four enclosed stripes and rounded lower corners.

Shapes are in sketch units and scaled by `s`; cut and strip widths stay fixed in mm.
"""
import json
import math
import os

from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from printlib import drop_specks, make_printable, smooth, stroke, sym
import wreath_moth as wm
from wreath import K

HERE = os.path.dirname(os.path.abspath(__file__))
WING_CURVES = os.path.join(HERE, "assets", "wing_curves.json")

SINGLE_SCALE = 1.2 * K * 1.2   # moth on the single-colour wreath (+20% from the first test print)
TWO_SCALE = 1.95 * 1.2         # moth on the two-colour wreath

LIFT = 14.0                    # front wing raised about its root (degrees)
FW_LEN = 0.82                  # front wing length factor (18% shorter)
REAR_TILT = 3.0 - 10.0         # rear wing tilt (degrees): 3 down from the outline, spread 10 more
REAR_DROP = 2.0                # rear wing slid down the abdomen
REAR_CLOSED = 0.3              # share of the rear wing's length kept tucked under the front wing
REAR_TOP_BULGE = 2.5           # how far the rear wing's visible top edge bows up
REAR_TOP_AIM = (0.0, -13.0)    # the top edge leaves the corner heading away from this point
BOTTOM_BULGE = 1.0             # rear wing's lower edge swells outward by this much
BOTTOM_EASE = 2.0              # sin^2 profile: eases in and out with no slope change
ABDOMEN_ROUND = {4: 2.6, 3: 3.0}   # abdomen profile corner -> rounding length


def S(pts, s):
    return [(x * s, y * s) for x, y in pts]


# ------------------------------------------------------------------ wing outlines
def _bezier_outline(segments, n=24):
    """Closed outline through cubic Bezier segments. Each segment is [start, handle 1,
    handle 2]; it ends where the next segment starts (the last one wraps to the first)."""
    pts = []
    for i, (p0, c1, c2) in enumerate(segments):
        p3 = segments[(i + 1) % len(segments)][0]
        for k in range(n):
            t = k / n
            a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3
            pts.append((a * p0[0] + b * c1[0] + c * c2[0] + d * p3[0],
                        a * p0[1] + b * c1[1] + c * c2[1] + d * p3[1]))
    return Polygon(pts).buffer(0)


def load_wings(path=WING_CURVES):
    """Right-hand front and rear wing outlines (sketch units), joined to the body."""
    with open(path) as f:
        data = json.load(f)
    return _bezier_outline(data["front"]), _bezier_outline(data["rear"])


FRONT0, REAR0 = load_wings()


# ------------------------------------------------------------------ rear wing shaping
def _span(g, x):
    c = g.intersection(LineString([(x, -60), (x, 60)]))
    return None if c.is_empty else (c.bounds[1], c.bounds[3])


def close_gap(fw, hw, closed, bulge, aim, x_start=7.0, tuck=0.8):
    """Keep the rear wing's own outline. Over the inner `closed` share of its length, raise
    its hidden top edge to just under the front wing. From there its visible top edge is one
    convex curve to the wing's outermost point: it leaves the corner heading straight away
    from `aim` (so the edge points back at it) and arrives at the tip vertically. The corner
    stays crisp, so the rear wing reads as passing under the front one, not merging with it."""
    x0, x1 = hw.bounds[0], hw.bounds[2]
    xe = x0 + (x1 - x0) * closed
    top, bot = [], []
    x = x_start
    while x <= xe:
        f, h = _span(fw, x), _span(hw, x)
        if h is not None and f is not None:
            top.append((x, max(h[1], f[0] + tuck)))
            bot.append((x, h[1] - 0.5))
        x += 0.25
    fill = Polygon(top + bot[::-1]).buffer(0)
    mid = hw.centroid.y
    ex, ey = top[-1]                               # hidden point just inside the front wing
    upper = unary_union([hw.intersection(box(xe - 1.0, mid, x1 + 1, 60)),
                         Point(ex, ey).buffer(0.05)]).convex_hull
    out = unary_union([hw, fill, upper]).buffer(0)

    tx, ty = max(hw.exterior.coords, key=lambda p: p[0])
    dx, dy = ex - aim[0], ey - aim[1]
    d, L = math.hypot(dx, dy), math.hypot(tx - ex, ty - ey)
    c1 = (ex + 0.45 * L * dx / d, ey + 0.45 * L * dy / d)
    c2 = (tx, ty + 0.9 * bulge + 0.35 * (ey - ty))
    pts = [((1 - u) ** 3 * ex + 3 * (1 - u) ** 2 * u * c1[0] + 3 * (1 - u) * u * u * c2[0] + u ** 3 * tx,
            (1 - u) ** 3 * ey + 3 * (1 - u) ** 2 * u * c1[1] + 3 * (1 - u) * u * u * c2[1] + u ** 3 * ty)
           for u in (i / 60 for i in range(61))]
    cap = Polygon(pts).buffer(0)                   # only the area between the curve and its chord
    out = unary_union([out, cap]).buffer(0)
    return out.buffer(0.4, quad_segs=16).buffer(-0.4, quad_segs=16)


def round_bottom(hw, bulge, ease, x_from=8.0, r=2.0):
    """Make the rear wing's lower edge convex (hull of its lower half), then swell it outward
    by `bulge`: most in the middle, nothing at the ends, with a sin^ease profile."""
    mid = hw.centroid.y
    lower = hw.intersection(box(x_from, -60, hw.bounds[2] + 1, mid)).convex_hull
    out = unary_union([hw, lower]).buffer(0)
    out = max(getattr(out, "geoms", [out]), key=lambda g: g.area)
    xa, xb = x_from, out.bounds[2] - 1.5
    low, high = [], []
    x = xa
    while x <= xb:
        c = out.intersection(LineString([(x, -60), (x, 60)]))
        if not c.is_empty:
            y = c.bounds[1]
            low.append((x, y - bulge * math.sin(math.pi * (x - xa) / (xb - xa)) ** ease))
            high.append((x, y + 1.0))
        x += 0.25
    out = unary_union([out, Polygon(low + high[::-1]).buffer(0)]).buffer(0)
    out = max(getattr(out, "geoms", [out]), key=lambda g: g.area)
    out = smooth(Polygon(out.exterior), 3)
    return out.buffer(-r, quad_segs=16).buffer(r, quad_segs=16)


def wings():
    """Right-hand front and rear wings in their final pose (sketch units)."""
    # shorten the front wing along its length, then lift it; rescale so the span is kept
    root = (2.0, 0.5)
    lifted = affinity.rotate(FRONT0, LIFT, origin=root)
    k = (FRONT0.bounds[2] - root[0]) / (lifted.bounds[2] - root[0])
    fw = affinity.scale(affinity.scale(FRONT0, FW_LEN, 1.0, origin=root), k, k, origin=root)
    fw = affinity.rotate(fw, LIFT, origin=root)

    hw = affinity.rotate(REAR0, REAR_TILT, origin=(2.0, -6.5))
    hw = affinity.translate(hw, 0, -REAR_DROP)
    hw = close_gap(fw, hw, REAR_CLOSED, REAR_TOP_BULGE, REAR_TOP_AIM)
    hw = round_bottom(hw, BOTTOM_BULGE, BOTTOM_EASE)
    return fw, hw


# ------------------------------------------------------------------ body
def wide_face(s):
    """Wide grin; features scale with the moth, grin strips stay 1.3 mm."""
    eyes = [wm._brow_eye(x * s, 0.8 * s, 2.35 * s, 2.2 * s, 1.9 * s, 3.0 * s) for x in (-2.8, 2.8)]
    nose = Polygon(S([(-0.9, -1.5), (0.9, -1.5), (0, -2.9)], s))
    mouth = wm._grin(9.4 * s, 2.0 * s, -4.4 * s, 1.5 * min(s, 1.6), 4)
    return unary_union(eyes + [nose, mouth])


ABDOMEN = [(0, -6.5), (5.2, -7.5), (5.9, -14), (5.1, -22), (3.1, -29), (0, -32.5)]   # right half
STRIPES_Y = (-11.0, -15.4, -19.8, -24.2)


def round_corners(pts, rounding, n=16):
    """Replace chosen corners of an open profile with a quadratic curve tangent to both edges."""
    out = []
    for i, p in enumerate(pts):
        d = rounding.get(i)
        if not d or i == 0 or i == len(pts) - 1:
            out.append(p)
            continue

        def towards(q):
            L = math.dist(p, q)
            t = min(d, 0.48 * L) / L
            return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
        u, v = towards(pts[i - 1]), towards(pts[i + 1])
        for j in range(n + 1):
            t = j / n
            out.append(((1 - t) ** 2 * u[0] + 2 * t * (1 - t) * p[0] + t * t * v[0],
                        (1 - t) ** 2 * u[1] + 2 * t * (1 - t) * p[1] + t * t * v[1]))
    return out


def abdomen_and_stripes(s):
    """The abdomen with its stripes cut, and the stripe shapes."""
    abdomen = sym(Polygon(S(round_corners(ABDOMEN, ABDOMEN_ROUND), s)))

    def half_width(y):
        return abdomen.intersection(LineString([(0, y), (60, y)])).bounds[2]

    def stripe_end(y):   # keep every stripe enclosed: stop it 2 mm short of the abdomen's side
        return min(4.5 * s, min(half_width(y), half_width(y - 0.6), half_width(y + 0.6)) - 2.0)
    stripes = sym(unary_union([box(0.8, y * s - 0.6, stripe_end(y * s), y * s + 0.6) for y in STRIPES_Y]))
    return abdomen.difference(make_printable(abdomen, stripes)), stripes


def moth(s=SINGLE_SCALE):
    """The whole moth at scale s, as one shape with its cut-outs."""
    fw_r, hw_r = wings()
    fw = affinity.scale(fw_r, s, s, origin=(0, 0))
    hw = affinity.scale(hw_r, s, s, origin=(0, 0))
    # a 1.2 mm line round the front wing separates it from the rear wing (not near the body)
    fw_line = fw.buffer(1.2).difference(fw).difference(box(0, -8 * s, 13 * s, 9 * s))
    wings_r = unary_union([hw.difference(fw_line), fw])

    thorax = affinity.scale(wm.skull_thorax(), s, s, origin=(0, 0))
    head = affinity.scale(Point(0, 8.9 * s).buffer(1, quad_segs=24), 4.8 * s, 3.2 * s, origin=(0, 8.9 * s))
    antenna = stroke(S([(1.6, 11.2), (3.4, 15.0), (5.6, 18.4)], s), 1.6).union(
        Point(5.8 * s, 18.8 * s).buffer(1.05 * s ** 0.7))
    abdomen, stripes = abdomen_and_stripes(s)
    body = unary_union([head, sym(antenna), abdomen])
    skull = thorax.difference(make_printable(thorax, wide_face(s)))
    under = thorax.buffer(-0.5)
    m = unary_union([sym(wings_r).difference(under), body.difference(under), skull])
    # fill sub-1 mm notches where the wing roots meet the body
    m = unary_union([m, m.buffer(0.5, quad_segs=8).buffer(-0.5, quad_segs=8).difference(m)
                     .intersection(box(-16 * s, -9 * s, 16 * s, 9 * s))]).buffer(0)
    m = m.difference(make_printable(abdomen, stripes))   # keep stripe cuts clean where the wing roots overlap
    # drop small slivers of hole left between the wing roots and the thorax
    near = box(-16 * s, -9 * s, 16 * s, 12 * s)
    polys = [Polygon(g.exterior, [h for h in g.interiors
                                  if not (Polygon(h).within(near) and Polygon(h).area < 6 * s * s
                                          and not Polygon(h).intersects(thorax.buffer(-1.0)))])
             for g in getattr(m, "geoms", [m])]
    return drop_specks(unary_union(polys))
