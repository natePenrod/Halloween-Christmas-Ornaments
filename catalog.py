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
    "S": dict(f=0.78, sf=0.90, rings=2, r_out=22.0),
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
    ("S1", "S", "snowflake",    "classic",   "hex",     0.12, False, "relaxed"),
    ("S2", "S", "hourglass",    "double",    "bead",    0.08, True,  "relaxed"),
    ("S3", "S", "crescent",     "sparse",    "diamond", 0.15, False, "relaxed"),
    ("S4", "S", "tree",         "feathered", "vee",     0.10, False, "relaxed"),
    ("S5", "S", "snowman_wide", "classic",   "fork",    0.14, True,  "relaxed"),
    ("S6", "S", "snowflake",    "double",    "diamond", 0.12, False, "relaxed"),
    ("M1", "M", "snowflake",    "feathered", "hex",     0.12, True,  "relaxed"),
    ("M2", "M", "hourglass",    "sparse",    "fork",    0.16, False, "crouched"),
    ("M3", "M", "crescent",     "classic",   "bead",    0.10, True,  "relaxed"),
    ("M4", "M", "star_twinkle", "double",    "vee",     0.12, False, "relaxed"),
    ("M5", "M", "tree",         "sparse",    "hex",     0.08, True,  "crouched"),
    ("M6", "M", "snowman_wide", "feathered", "diamond", 0.14, False, "crouched"),
    ("L1", "L", "hourglass",    "feathered", "vee",     0.10, True,  "crouched"),
    ("L2", "L", "crescent",     "double",    "hex",     0.14, False, "crouched"),
    ("L3", "L", "star_twinkle", "classic",   "diamond", 0.12, True,  "relaxed"),
    ("L4", "L", "tree",         "double",    "fork",    0.16, True,  "relaxed"),
    ("L5", "L", "snowman_wide", "sparse",    "bead",    0.10, True,  "relaxed"),
    ("L6", "L", "star_twinkle", "feathered", "fork",    0.12, False, "crouched"),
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


def feathered_vee(r, length):
    """Side branches that carry their own small twigs, like a dendrite crystal."""
    parts = vee(r, length)
    for s in (1, -1):
        bx, by = s * length * 0.55 * SIN60, r + length * 0.55 * COS60
        twig = 0.32 * length
        # twig points outward along the arm direction (parallel to the main arm)
        parts.append(stroke([(bx, by), (bx, by + twig)], 1.5))
    return parts


def arm_branches(style, r0, tip, large):
    """Side branches between the outer ring (r0) and the tip, for one arm along +y."""
    span = tip - r0
    parts = []
    if style == "classic":
        parts += vee(r0 + 0.22 * span, 0.46 * span) + vee(r0 + 0.58 * span, 0.32 * span)
        if large:
            parts += vee(r0 + 0.84 * span, 0.16 * span + 0.8)
    elif style == "double":
        n = 4 if large else 3
        for k in range(n):
            parts += vee(r0 + span * (0.2 + 0.62 * k / (n - 1)), 0.26 * span)
    elif style == "sparse":
        parts += vee(r0 + 0.5 * span, 0.42 * span)
        if large:
            parts += vee(r0 + 0.2 * span, 0.18 * span + 1.0)
    elif style == "feathered":
        parts += feathered_vee(r0 + 0.24 * span, 0.55 * span)
        parts += vee(r0 + 0.70 * span, 0.24 * span)
    return parts


def tip_feature(style, tip):
    if style == "hex":
        return [hexagon(0, tip - 0.6, 2.3)]
    if style == "bead":
        return [Point(0, tip - 0.4).buffer(1.9, quad_segs=24)]
    if style == "diamond":
        return [Polygon([(0, tip + 1.4), (1.6, tip - 0.8), (0, tip - 3.0), (-1.6, tip - 0.8)])]
    if style == "vee":
        return vee(tip - 1.6, 2.6)
    if style == "fork":
        return [stroke([(0, tip - 2.0), (s * 1.6, tip + 0.6)], 1.5) for s in (1, -1)]
    raise ValueError(style)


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
    did, size, mark, arm, tip_style, sag, beads, _ = row
    sz = SIZES[size]
    f = sz["f"]
    p = dict(ss.BASE)
    p["tip_r"] = 42.0 * f
    p["rings"] = ring_radii(sz["sf"], sz["rings"], sz["r_out"])
    p["sag"] = sag

    web, curves = ss.build_web(p)
    parts = list(web)
    r0, tip = p["rings"][-1], p["tip_r"]
    arm_geom = unary_union(arm_branches(arm, r0, tip, large=False))  # extra large-size branch crowded the arms
    tip_geom = unary_union(tip_feature(tip_style, tip))
    # the top arm carries the hanging loop instead of a tip feature
    parts.append(arm_geom)
    for k in range(1, 6):
        parts.append(affinity.rotate(unary_union([arm_geom, tip_geom]), k * 60, origin=(0, 0)))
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
            label = f"{row[0]}  {row[2].replace('_', ' ')}\n{row[3]} / {row[4]} / {row[7]}"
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
