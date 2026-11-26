"""
catalog.py - the spider-web snowflake ornament catalog (18 designs, 3 sizes).

Each row of CATALOG describes one ornament. Every ornament keeps perfect six-fold
symmetry in its snowflake and mirror symmetry in its spider; designs differ from one
another in size, ring count, arm style, tip style, web sag, ice beads, leg pose and
abdomen mark. Strand widths, the hanging loop and spider details stay at fixed real
sizes, so large ornaments come out lacier and small ones bolder.

Outputs (in --out):  <id>.stl, <id>.svg, catalog_sheet.png (true relative scale)
Requires:  pip install numpy shapely trimesh matplotlib manifold3d
Usage:     python catalog.py [--out catalog_output] [--only S1 M3 ...]
"""
import argparse
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapely import affinity

import spider_snowflake as ss
from spider_snowflake import stroke, hexagon, pol, SPOKES

THICKNESS = 1.5

# ---------------------------------------------------------------- size classes
# f = scale of the layout vs. the original 'H' ornament (tip radius 42 mm)
# f  = overall layout scale (spoke tip radius = 42 mm * f)
# sf = spider scale (fixed-width legs need a big enough spider to read as legs)
# r_out = outer web ring radius in mm; the first ring is sized to the spider
SIZES = {
    "S": dict(f=0.82, sf=0.90, rings=2, r_out=20.5),
    "M": dict(f=1.00, sf=1.00, rings=3, r_out=29.0),
    "L": dict(f=1.30, sf=1.30, rings=3, r_out=39.0),
}

# ---------------------------------------------------------------- leg poses
POSES = {
    "relaxed": ((-80, -46, 34, 67), (-0.40, -0.22, 0.22, 0.40), 0.40),   # the original H
    "crouched": ((-78, -45, 35, 69), (-0.47, -0.27, 0.27, 0.47), 0.40),  # sharper knees
}

# ---------------------------------------------------------------- the catalog
#   id     size mark            arm         tip       sag   beads  pose
CATALOG = [
    # id   size mark            arm          tip        sag   beads  pose        frost spikes
    ("S1", "S", "snowflake",    "classic",   "bead",     0.12, False, "relaxed",  True),
    ("S2", "S", "hourglass",    "sparse",    "diamond",  0.08, True,  "relaxed",  False),
    ("S3", "S", "crescent",     "feathered", "vee",      0.15, True,  "relaxed",  True),
    ("S4", "S", "tree",         "classic",   "hex_ring", 0.10, False, "relaxed",  False),
    ("S5", "S", "snowman_wide", "sparse",    "vee",      0.14, False, "relaxed",  True),
    ("S6", "S", "snowflake",    "feathered", "diamond",  0.12, True,  "relaxed",  False),
    ("M1", "M", "snowflake",    "feathered", "bead",     0.12, True,  "relaxed",  False),
    ("M2", "M", "hourglass",    "classic",   "diamond",  0.16, False, "crouched", True),
    ("M3", "M", "crescent",     "sparse",    "hex_ring", 0.10, True,  "relaxed",  False),
    ("M4", "M", "star_twinkle", "classic",   "vee",      0.12, True,  "crouched", True),
    ("M5", "M", "tree",         "feathered", "hex_ring", 0.08, False, "relaxed",  False),
    ("M6", "M", "snowman_wide", "sparse",    "bead",     0.14, False, "crouched", True),
    ("L1", "L", "hourglass",    "sparse",    "hex_ring", 0.10, False, "crouched", True),
    ("L2", "L", "crescent",     "feathered", "vee",      0.14, True,  "relaxed",  False),
    ("L3", "L", "star_twinkle", "classic",   "diamond",  0.12, False, "relaxed",  True),
    ("L4", "L", "tree",         "feathered", "bead",     0.16, True,  "crouched", False),
    ("L5", "L", "snowman_wide", "classic",   "vee",      0.10, True,  "relaxed",  True),
    ("L6", "L", "star_twinkle", "sparse",    "bead",     0.12, False, "crouched", False),
]

BRANCH_W = 1.6
COS60, SIN60 = 0.5, math.sqrt(3) / 2


# ---------------------------------------------------------------- web geometry
def ring_radii(sf, n, r_out):
    """First ring sized for the spider (legs cross it and land on ring 2); the rest evenly spaced."""
    r1 = 18.0 * sf
    return tuple(r1 + (r_out - r1) * k / (n - 1) for k in range(n))


def vee(r, length, w=BRANCH_W):
    """A pair of side branches leaving the arm (along +y) at 60 deg."""
    return [stroke([(0, r), (s * length * SIN60, r + length * COS60)], w) for s in (1, -1)]


def feathered_vee(r, length, next_base=None):
    """Side branches that carry their own small twig, like a dendrite crystal. The twig sits
    far enough out along the branch to stay clear of the arm, and if another branch sits
    above (base at next_base), the twig is shortened to keep a clear gap to it."""
    parts = vee(r, length)
    bx, by = length * 0.72 * SIN60, r + length * 0.72 * COS60
    twig = 0.22 * length
    if next_base is not None:
        # height of the upper branch's centre line at this x, minus the clearance needed
        # (gap + half widths of twig and branch), measured perpendicular to that branch
        y_branch = next_base + bx * COS60 / SIN60
        clear = (1.0 + 0.75 + BRANCH_W / 2) / SIN60
        twig = min(twig, max(1.0, y_branch - clear - by))
    for s in (1, -1):
        parts.append(stroke([(s * bx, by), (s * bx, by + twig)], 1.5))   # parallel to the main arm
    return parts


# Where each tip feature starts, measured down from the arm tip (mm) - i.e. the tip
# feature's own "base" position along the arm, used as the last of the evenly spaced features.
HEX_RING_SHIFT = 0.0   # ring centre relative to the arm tip; outer point lands ~1.6 mm past the tip,
                        # in line with the other tips (was +2.6, which made the arm ~4 mm longer)
HEX_RING_INNER = 1.27   # inner vertex radius: 1.5 mm walls (matches the twigs), ~2.2 mm hole
TIP_BASE = {"hex": 2.9, "bead": 2.3, "diamond": 0.8 + 2.2 * 1.2, "vee": 1.6, "fork": 2.0,
            "hex_ring": 3.0 - HEX_RING_SHIFT, "trident": 2.2, "star6": 1.5}


NEST_GAP = 1.0   # clearance between the cradling V and the tip feature it holds


def nest_vee(tip_style, tip, span):
    """Base position and branch length for a V that cradles the tip feature: as high up the
    arm as it can sit while keeping NEST_GAP clear of the tip shape, with branches reaching
    about level with the tip shape's centre."""
    shape = unary_union(tip_feature(tip_style, tip))
    cy = shape.centroid.y
    lo = shape.bounds[1]
    b = lo
    while b > tip - span:
        length = min(max(2.0 * (cy - b), 2.4), 0.45 * span)
        if unary_union(vee(b, length)).distance(shape) >= NEST_GAP:
            return b, length
        b -= 0.1
    return b, 2.4


def arm_branches(style, r0, tip, large=False, tip_style="vee"):
    """Side branches for one arm along +y. Every feature along the arm - outer ring, each
    branch, and the tip feature - is evenly spaced, so the arm reads as one rhythm.
    Branch lengths taper toward the tip."""
    t_base = tip - TIP_BASE[tip_style]
    span = t_base - r0
    parts = []
    if style == "classic":           # two branches, long then shorter
        d = span / 3
        parts += vee(r0 + d, 0.55 * span) + vee(r0 + 2 * d, 0.36 * span)
    elif style == "sparse":          # one long branch at the midpoint
        d = span / 2
        parts += vee(r0 + d, 0.50 * span)
    elif style == "feathered":       # twigged main branch, then a top V that cradles the tip feature
        top_b, top_len = nest_vee(tip_style, tip, span)
        d_min = (1.0 + BRANCH_W) / SIN60 + 0.1   # parallel branches keep a 1 mm gap
        main = min(r0 + (top_b - r0) / 2, top_b - d_min)
        parts += feathered_vee(main, 0.60 * span, next_base=top_b)
        parts += vee(top_b, top_len)
    return parts


def tip_feature(style, tip):
    if style == "hex":
        return [hexagon(0, tip - 0.6, 2.3)]
    if style == "bead":
        return [Point(0, tip - 0.4).buffer(1.9, quad_segs=24)]
    if style == "diamond":
        k = DIAMOND_SCALE   # scaled about its centre (tip - 0.8)
        return [Polygon([(0, tip - 0.8 + 2.2 * k), (1.6 * k, tip - 0.8), (0, tip - 0.8 - 2.2 * k), (-1.6 * k, tip - 0.8)])]
    if style == "vee":
        return vee(tip - 1.6, 2.6)
    if style == "fork":
        return [stroke([(0, tip - 2.0), (s * 1.6, tip + 0.6)], 1.5) for s in (1, -1)]
    if style == "hex_ring":   # hollow hexagon forming the end of the arm
        c = tip + HEX_RING_SHIFT
        return [hexagon(0, c, 3.0).difference(hexagon(0, c, HEX_RING_INNER))]
    if style == "trident":    # arm continues past two angled side prongs
        base = tip - 2.2
        side = [stroke([(0, base), (s * 2.6 * math.sin(math.radians(35)),
                                    base + 2.6 * math.cos(math.radians(35)))], 1.5) for s in (1, -1)]
        return side + [stroke([(0, tip), (0, tip + 1.4)], 1.6)]
    if style == "star6":      # small solid six-point star, like a tiny crystal
        pts = [pol(2.7 if k % 2 == 0 else 1.25, 90 + k * 30) for k in range(12)]
        return [affinity.translate(Polygon(pts), 0, tip + 0.4)]
    raise ValueError(style)


DIAMOND_SCALE = 1.2   # 1.0 = original diamond
TIP_STYLES = ["hex", "bead", "diamond", "vee", "fork", "hex_ring", "trident", "star6"]


def frost_spikes(p, curves):
    """Short spikes pointing out from the middle of each outer-ring strand, capped with a tiny hexagon."""
    return ss.build_frost_spikes(p, curves)


# Small nudges (degrees) to each leg's landing angle, tried in order until the design has
# no gaps that would close up. Front-pair, second, third, back-pair; mirrored for the left.
LEG_NUDGES = [(0, 0, 0, 0), (0, -4, 4, 0), (4, 0, 0, 0), (4, -4, 4, 0), (0, -7, 7, 0),
              (4, -7, 7, -3), (6, -5, 5, 3), (-3, -5, 5, 3), (6, -9, 9, 0), (8, -6, 6, -4)]


def fill_pinholes(shape, min_area=0.3):
    """Holes this small would close up on the printer anyway - make them solid."""
    keep = [r for r in shape.interiors if Polygon(r).area >= min_area]
    return Polygon(shape.exterior, keep)


def narrow_holes(shape, min_w=1.2):
    return [r for r in shape.interiors if Polygon(r).buffer(-min_w / 2).is_empty]


def build_design(row):
    """Build a design, nudging the leg landing angles if needed to avoid narrow gaps."""
    pose = POSES[row[7]]
    # on small ornaments the two middle legs can crowd each other; soften their knees if needed
    for mid in (1.0,):  # softening the middle knees made them read as a crossbar; not used
        bends = (pose[1][0], pose[1][1] * mid, pose[1][2] * mid, pose[1][3])
        for nudge in LEG_NUDGES:
            tips = tuple(t + d for t, d in zip(pose[0], nudge))
            shape, p = _build(row, (tips, bends, pose[2]))
            if not narrow_holes(shape):
                return shape, p
    return shape, p  # best effort; check() will report what's left


def _build(row, pose):
    did, size, mark, arm, tip_style, sag, beads = row[:7]
    spikes = row[8] if len(row) > 8 else False
    sz = SIZES[size]
    f = sz["f"]
    p = dict(ss.BASE)
    p["tip_r"] = 42.0 * f
    p["rings"] = ring_radii(sz["sf"], sz["rings"], sz["r_out"])
    p["sag"] = sag
    if tip_style == "hex_ring":   # arm stops at the ring's inner edge so it doesn't poke into the hole
        p["spoke_end"] = p["tip_r"] + HEX_RING_SHIFT - HEX_RING_INNER - ss.BASE["spoke_w"] / 2

    web, curves = ss.build_web(p)
    parts = list(web)
    r0, tip = p["rings"][-1], p["tip_r"]
    arm_geom = unary_union(arm_branches(arm, r0, tip, tip_style=tip_style))
    tip_geom = unary_union(tip_feature(tip_style, tip))
    # the top arm carries the hanging loop instead of a tip feature
    parts.append(arm_geom)
    for k in range(1, 6):
        parts.append(affinity.rotate(unary_union([arm_geom, tip_geom]), k * 60, origin=(0, 0)))
    if spikes:
        parts += frost_spikes(p, curves)
    if beads:
        parts += [Point(pol(r, a)).buffer(1.5, quad_segs=12) for r in p["rings"][1:] for a in SPOKES]

    spider, cuts = ss.spider_eight(p, curves, long=True, sc=0.9 * sz["sf"], mark=mark, pose=pose)
    loop, loop_hole = ss.build_loop(p, False)
    shape = unary_union(parts + [spider, loop]).difference(unary_union(cuts + [loop_hole]))
    shape = shape.buffer(0).simplify(0.01)
    if shape.geom_type == "Polygon":
        shape = fill_pinholes(shape)
    return shape, p


def draw(ax, shape, x0, label):
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    g = affinity.translate(shape, x0, 0)
    verts, codes = [], []
    for ring in [g.exterior] + list(g.interiors):
        c = list(ring.coords)
        verts += c
        codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor="#2b2b2b", edgecolor="none"))
    minx, miny, maxx, maxy = g.bounds
    ax.text((minx + maxx) / 2, miny - 4, label, ha="center", va="top", fontsize=9)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="catalog_output")
    ap.add_argument("--only", nargs="*", help="design ids to build (default: all)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    rows = [r for r in CATALOG if not args.only or r[0] in args.only]
    built = []
    for row in rows:
        shape, p = build_design(row)
        notes = ss.check(shape, p)
        if shape.geom_type != "Polygon":
            raise SystemExit(f"{row[0]}: not one piece")
        name = "_".join([row[0], row[2], row[3], row[4]])
        mesh = ss.to_stl(shape, os.path.join(args.out, name + ".stl"), THICKNESS)
        ss.to_svg(shape, os.path.join(args.out, name + ".svg"))
        w, h = shape.bounds[2] - shape.bounds[0], shape.bounds[3] - shape.bounds[1]
        print(f"{name:40s} {w:5.1f} x {h:5.1f} mm  watertight={mesh.is_watertight}  "
              + ("OK" if not notes else "; ".join(notes)))
        built.append((row, shape, w, h))

    # contact sheet: one row per size, true relative scale
    fig, ax = plt.subplots(figsize=(22, 15))
    y = 0
    for size in ("L", "M", "S"):
        group = [b for b in built if b[0][1] == size]
        if not group:
            continue
        hmax = max(b[3] for b in group)
        x = 0
        for row, shape, w, h in group:
            cx = (shape.bounds[0] + shape.bounds[2]) / 2
            shifted = affinity.translate(shape, -cx, y - shape.bounds[1])
            label = f"{row[0]}  {row[2].replace('_', ' ')}\n{row[3]} / {row[4]}  ({w:.0f}×{h:.0f} mm)"
            draw(ax, shifted, x + w / 2, label)
            x += w + 12
        y -= hmax + 22
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.axis("off")
    fig.suptitle("Spider-web snowflake ornament catalog (true relative scale, 1.5 mm thick)", fontsize=16)
    fig.tight_layout()
    fig.savefig(os.path.join(args.out, "catalog_sheet.png"), dpi=110, facecolor="white")
    plt.close(fig)

    # one larger sheet per size, for judging detail
    for size in ("S", "M", "L"):
        group = [b for b in built if b[0][1] == size]
        if not group:
            continue
        fig, ax = plt.subplots(figsize=(22, 6.2))
        x = 0
        for row, shape, w, h in group:
            cx = (shape.bounds[0] + shape.bounds[2]) / 2
            shifted = affinity.translate(shape, -cx, -shape.bounds[1])
            label = (f"{row[0]}  {row[2].replace('_', ' ')}\n{row[3]} / {row[4].replace('_', ' ')}"
                     + (" / frost" if len(row) > 8 and row[8] else ""))
            draw(ax, shifted, x + w / 2, label)
            x += w + 8
        ax.set_aspect("equal")
        ax.autoscale_view()
        ax.axis("off")
        fig.tight_layout()
        fig.savefig(os.path.join(args.out, f"catalog_{size}.png"), dpi=120, facecolor="white")
        plt.close(fig)


if __name__ == "__main__":
    main()
