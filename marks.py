"""
marks.py - abdomen marks for the spider ornaments.

Every mark is drawn in an "abdomen frame": millimetres at the medium spider size,
origin at the abdomen centre, +y = up as the ornament hangs. The abdomen is an
ellipse with rx=5.4, ry=6.3; its lower ~2 mm merges into the head.

Each function returns a list of shapely geometries to cut out (stencil holes).

Stencil rule: cuts are holes, so any solid region fully enclosed by a cut would
fall out. Detail inside a hole has to be a "bridge" of material that touches the
hole's edge - e.g. the ring of material around the bow's knot, or the gift ribbon.

make_printable() is applied after scaling to the final size, so every mark is
automatically adjusted for minimum material width and minimum hole width.
"""
import math

from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union
from shapely import affinity

MIN_MATERIAL = 1.2   # mm, narrowest strip of plastic allowed inside the abdomen
MIN_HOLE = 0.9       # mm, narrower hole slivers are trimmed (they'd bridge shut anyway)


def _stroke(pts, w):
    return LineString(pts).buffer(w / 2, quad_segs=12)


def _ellipse(cx, cy, rx, ry, rot=0):
    e = affinity.scale(Point(cx, cy).buffer(1, quad_segs=32), rx, ry, origin=(cx, cy))
    return affinity.rotate(e, rot, origin=(cx, cy)) if rot else e


def _mirror(g):
    return affinity.scale(g, xfact=-1, yfact=1, origin=(0, 0))


def _sym(g):
    """Union of a shape and its left/right mirror image."""
    return unary_union([g, _mirror(g)])


def _sym_poly(right_half):
    """Closed mirror-symmetric polygon from its right-hand outline (top to bottom, x >= 0)."""
    left = [(-x, y) for x, y in reversed(right_half) if x > 0]
    return Polygon(right_half + left)


def _vesica(cx, cy, length, width, angle_deg):
    """Pointed leaf shape, long axis along +y, rotated by angle_deg, centred at (cx, cy)."""
    h, a = length / 2, width / 2
    r = (h * h + a * a) / (2 * a)
    lens = Point(-(r - a), 0).buffer(r, quad_segs=48).intersection(Point(r - a, 0).buffer(r, quad_segs=48))
    return affinity.translate(affinity.rotate(lens, angle_deg, origin=(0, 0)), cx, cy)


def default_abdomen():
    return _ellipse(0, 0, 5.4, 6.3)


def _contacts(piece, solid):
    """Number of separate places where a thin piece joins the solid material."""
    touch = piece.buffer(0.08, quad_segs=4).intersection(solid)
    return len(getattr(touch, "geoms", [touch])) if not touch.is_empty else 0


def make_printable(abdomen, holes):
    """Widen plastic that would be thinner than MIN_MATERIAL and drop hole slivers under MIN_HOLE.

    A thin piece of plastic joined to the rest at TWO or more places is a bridge or a
    narrow margin (e.g. between two holes, or between a hole and the abdomen edge): the
    holes are pulled back to widen it. A thin piece joined at ONE place is just the tip of
    a wedge (like the notch between tree tiers) - every wedge narrows to a point, it prints
    as a slightly rounded tip, and widening it would only chew into the design, so it is left.
    """
    r = MIN_MATERIAL / 2
    holes = holes.intersection(abdomen)
    mat = abdomen.difference(holes)
    opened = mat.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)
    thin = mat.difference(opened)
    strips = [g for g in getattr(thin, "geoms", [thin])
              if g.area > 0.2 and _contacts(g, opened) != 1]
    if strips:
        holes = holes.difference(unary_union(strips).buffer(r * 0.9, quad_segs=8))
    h = MIN_HOLE / 2
    return holes.buffer(-h, quad_segs=8).buffer(h, quad_segs=8)


# ------------------------------------------------------------------ keepers
def snowflake():
    return [unary_union([_stroke([(-3.3 * math.cos(math.radians(a)), -3.3 * math.sin(math.radians(a))),
                                  (3.3 * math.cos(math.radians(a)), 3.3 * math.sin(math.radians(a)))], 1.25)
                         for a in (90, 150, 210)])]


def hourglass():
    return [Polygon([(-2.3, 3.4), (2.3, 3.4), (0.65, 0), (2.3, -3.4), (-2.3, -3.4), (-0.65, 0)])]


# ------------------------------------------------------------------ red fixed
def snowman():
    return [unary_union([Point(0, -1.9).buffer(2.25, quad_segs=32),
                         Point(0, 1.3).buffer(1.6, quad_segs=32),
                         Point(0, 3.45).buffer(1.1, quad_segs=32)])]


def snowman_wide():
    """Slightly squashed snowballs (wider than tall)."""
    return [unary_union([_ellipse(0, -2.0, 2.45, 2.0), _ellipse(0, 1.05, 1.75, 1.45), _ellipse(0, 3.25, 1.2, 1.0)])]


def snowman_tall():
    """Slightly stretched snowballs (taller than wide)."""
    return [unary_union([_ellipse(0, -1.95, 2.05, 2.35), _ellipse(0, 1.45, 1.45, 1.7), _ellipse(0, 3.85, 1.0, 1.2)])]

def crescent():
    """Horns-up crescent: mirror-symmetric. Blunter horns than rev 1."""
    return [Point(0, -0.3).buffer(3.6, quad_segs=48).difference(Point(0, 1.4).buffer(3.0, quad_segs=48))]


def tree():
    tiers = [Polygon([(-1.8, 1.9), (1.8, 1.9), (0, 4.6)]),
             Polygon([(-2.7, -0.3), (2.7, -0.3), (0, 3.0)]),
             Polygon([(-3.4, -2.6), (3.4, -2.6), (0, 1.0)])]
    trunk = box(-0.75, -4.0, 0.75, -2.5)
    return [unary_union(tiers + [trunk])]


def bat():
    # two broad scallops per wing instead of three small ones
    wing = Polygon([(0.6, 1.8), (1.9, 2.8), (3.3, 2.7), (4.3, 2.1),
                    (3.4, 0.5), (2.6, 1.1), (1.9, -0.4), (0.6, -1.0)])
    ear = Polygon([(0.0, 2.2), (0.95, 2.2), (0.85, 3.5)])
    body = _ellipse(0, 0.6, 1.05, 1.9)
    return [unary_union([_sym(wing), _sym(ear), body])]


# ------------------------------------------------------------------ second revisions
def star_bethlehem():
    """Christmas / nativity star: four tapered main rays (long one pointing down), short diagonals."""
    cy = 0.7

    def ray(angle, length, base_w):
        a = math.radians(angle)
        d = (math.cos(a), math.sin(a))
        n = (-d[1], d[0])
        return Polygon([(n[0] * base_w / 2, cy + n[1] * base_w / 2), (d[0] * length, cy + d[1] * length),
                        (-n[0] * base_w / 2, cy - n[1] * base_w / 2)])
    rays = [ray(90, 3.4, 2.2), ray(270, 4.6, 2.2), ray(0, 3.6, 2.2), ray(180, 3.6, 2.2)]
    rays += [ray(a, 2.5, 1.7) for a in (45, 135, 225, 315)]
    return [unary_union(rays + [Point(0, cy).buffer(1.15, quad_segs=24)])]

def star_shooting():
    """Tilted five-point star with a single tapering trail streaming down-left (one hole)."""
    cx, cy = 0.75, 1.45
    pts = []
    for k in range(10):
        r = 3.0 if k % 2 == 0 else 1.3
        a = math.radians(117 + k * 36)        # tilted so an inner notch faces 225 deg
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d = (math.cos(math.radians(225)), math.sin(math.radians(225)))
    n = (-d[1], d[0])
    p = lambda along, off: (cx + d[0] * along + n[0] * off, cy + d[1] * along + n[1] * off)
    trail = Polygon([p(0.5, 1.0), p(6.4, 0.65), p(6.4, -0.65), p(0.5, -1.0)])
    return [unary_union([Polygon(pts), trail])]

def star_twinkle():
    """Five-point star with a halo of sparkle dots between the points."""
    cx, cy = 0, 0.5
    pts = []
    for k in range(10):
        r = 3.2 if k % 2 == 0 else 1.3
        a = math.radians(90 + k * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    dots = [Point(cx + 3.55 * math.cos(math.radians(90 + 36 + 72 * k)),
                  cy + 3.55 * math.sin(math.radians(90 + 36 + 72 * k))).buffer(0.62, quad_segs=12)
            for k in range(5)]
    return [Polygon(pts)] + dots


def witch_hat():
    """Curved brim, a cone whose tip flops to one side, and a band across the cone."""
    brim = _ellipse(0, -2.0, 3.8, 0.85)
    cone = Polygon([(-2.3, -1.6), (-1.1, 1.6), (-0.4, 3.1), (0.6, 3.9), (1.6, 4.05), (2.5, 3.6),
                    (1.5, 3.25), (0.9, 2.6), (0.6, 1.6), (2.3, -1.6)])
    band = box(-4, -0.75, 4, 0.5)
    return [unary_union([brim, cone]).difference(band)]


def bow():
    """Bow-tie loops either side of a knot; tails flow down from the knot.
    Two short plastic bridges separate the loops from the knot."""
    loop = Polygon([(1.95, 0.75), (4.1, 2.5), (4.3, 0.75), (4.1, -1.0)]).buffer(0.35, quad_segs=8)
    knot = box(-0.75, -0.25, 0.75, 1.75)
    tail = Polygon([(0.15, -0.25), (0.75, -0.25), (2.3, -3.4), (1.55, -3.0), (1.05, -3.7)])
    return [_sym(loop), unary_union([knot, _sym(tail)])]

def gift():
    """Lid wider than the box, ribbon running through both, bow loops on top."""
    lid = box(-3.2, -0.2, 3.2, 1.2)
    base = box(-2.7, -3.9, 2.7, -1.4)
    ribbon = box(-0.6, -5, 0.6, 1.5)
    loops = _sym(_ellipse(1.35, 3.2, 1.25, 0.8, rot=25))
    return [unary_union([lid, base]).difference(ribbon), loops]

def holly():
    """Two spiky holly leaves fanning down from a berry cluster."""
    def spiky_leaf(cx, cy, ang):
        leaf = _vesica(0, 0, 5.0, 2.6, 0)
        bites = [Point(s * 1.25, y).buffer(0.55, quad_segs=12) for s in (1, -1) for y in (-1.15, 0.0, 1.15)]
        leaf = leaf.difference(unary_union(bites))
        return affinity.translate(affinity.rotate(leaf, ang, origin=(0, 0)), cx, cy)
    leaves = [spiky_leaf(-2.0, -1.0, 55), spiky_leaf(2.0, -1.0, -55)]
    berries = unary_union([Point(x, y).buffer(0.95, quad_segs=16) for x, y in ((0, 1.6), (-0.95, 2.9), (0.95, 2.9))])
    return leaves + [berries]


def cat_head():
    """Smaller head; ears lean outward so they break from the circle, and sit lower."""
    head = Point(0, -0.9).buffer(2.85, quad_segs=48)
    ear = Polygon([(0.35, 1.7), (1.75, 1.15), (2.45, 3.55)])
    return [unary_union([head, _sym(ear)])]


def skull():
    eyes = [Point(x, 1.8).buffer(1.2, quad_segs=24) for x in (-1.85, 1.85)]
    nose = Polygon([(-0.75, -0.4), (0.75, -0.4), (0, -1.7)])
    mouth = box(-2.4, -4.2, 2.4, -3.0).difference(box(-0.6, -5, 0.6, -2))
    return eyes + [nose, mouth]


def maple_leaf():
    outline = _sym_poly([(0, 4.6), (0.6, 3.2), (1.25, 3.55), (1.05, 1.85), (2.35, 2.35), (3.55, 2.45),
                         (2.85, 1.15), (3.2, 0.35), (1.95, -0.15), (2.55, -1.45), (1.3, -1.35),
                         (0.6, -2.1), (0.6, -4.0), (0, -4.0)])
    return [outline]


def acorn():
    """Cap and nut separated by a band of plastic, with a stem on the cap."""
    cap = _ellipse(0, 1.1, 3.1, 1.75).intersection(box(-4, 1.1, 4, 4))
    cap = unary_union([cap, box(-3.1, 0.75, 3.1, 1.1)])
    stem = box(-0.6, 2.6, 0.6, 4.0)
    nut = _ellipse(0, -0.45, 2.45, 3.5).intersection(box(-3, -5, 3, -0.45))
    return [unary_union([cap, stem]), nut]


MARKS = {
    "snowflake": snowflake, "hourglass": hourglass, "crescent": crescent, "star_twinkle": star_twinkle,
    "tree": tree, "snowman": snowman, "snowman_wide": snowman_wide, "snowman_tall": snowman_tall,
}

# Tried and set aside (too detailed for the space) - kept for possible larger designs later.
SHELVED = {
    "bat": bat, "star_bethlehem": star_bethlehem, "star_shooting": star_shooting,
    "witch_hat": witch_hat, "bow": bow, "gift": gift, "holly": holly, "cat_head": cat_head,
    "skull": skull, "maple_leaf": maple_leaf, "acorn": acorn,
}

# Marks with enough detail that they only go on medium and large ornaments.
NOT_SMALL = {"star_twinkle"} | set(SHELVED)
