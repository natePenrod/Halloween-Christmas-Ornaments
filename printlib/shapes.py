"""Small geometry helpers used to draw designs. All units are millimetres."""
import math

from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union
from shapely import affinity


def pol(r, deg):
    """Polar to cartesian: point at radius r, angle deg (0 = +x, counter-clockwise)."""
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a))


def stroke(pts, w):
    """A line through pts with width w and round ends."""
    return LineString(pts).buffer(w / 2, quad_segs=12)


def ellipse(cx, cy, rx, ry, rot=0):
    e = affinity.scale(Point(cx, cy).buffer(1, quad_segs=32), rx, ry, origin=(cx, cy))
    return affinity.rotate(e, rot, origin=(cx, cy)) if rot else e


def mirror(g):
    """Mirror left/right about the y axis."""
    return affinity.scale(g, xfact=-1, yfact=1, origin=(0, 0))


def sym(g):
    """Union of a shape and its left/right mirror image."""
    return unary_union([g, mirror(g)])


def sym_poly(right_half):
    """Closed mirror-symmetric polygon from its right-hand outline (top to bottom, x >= 0)."""
    left = [(-x, y) for x, y in reversed(right_half) if x > 0]
    return Polygon(right_half + left)


def place(g, x, y, ang):
    """Rotate about the origin by ang degrees, then move to (x, y)."""
    return affinity.translate(affinity.rotate(g, ang, origin=(0, 0)), x, y)


def rot_copies(geom, n=6, step=60):
    """n rotated copies about the origin, step degrees apart."""
    return [affinity.rotate(geom, k * step, origin=(0, 0)) for k in range(n)]


def hexagon(cx, cy, r, start_deg=90):
    """Regular hexagon with vertex radius r (start_deg = direction of the first vertex)."""
    return Polygon([(cx + x, cy + y) for x, y in (pol(r, start_deg + 60 * k) for k in range(6))])


def vesica(cx, cy, length, width, angle_deg):
    """Pointed leaf shape (two intersecting circles), long axis along +y, rotated, centred at (cx, cy)."""
    h, a = length / 2, width / 2
    r = (h * h + a * a) / (2 * a)
    lens = Point(-(r - a), 0).buffer(r, quad_segs=48).intersection(Point(r - a, 0).buffer(r, quad_segs=48))
    return affinity.translate(affinity.rotate(lens, angle_deg, origin=(0, 0)), cx, cy)


def arc(cx, cy, r, a0, a1, n=24):
    """Points along a circular arc from angle a0 to a1 (degrees)."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def smooth(poly, iterations=3):
    """Chaikin corner cutting: rounds a hand-placed outline into smooth curves.
    (Note: it pulls points inward, so outlines shrink slightly at sharp tips.)"""
    pts = list(poly.exterior.coords)[:-1]
    for _ in range(iterations):
        new = []
        for k in range(len(pts)):
            p, q = pts[k], pts[(k + 1) % len(pts)]
            new += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]),
                    (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
        pts = new
    return Polygon(pts)
