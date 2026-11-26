"""
spider_snowflake.py - Halloween/Christmas crossover ornament generator.

A six-fold snowflake whose inner rings form a spider web, with a centered
spider. Generates several variants, each as:
  - <name>.stl  : flat extrusion, ready to slice (prints flat, no supports)
  - <name>.svg  : 2D outline in mm (for Inkscape / SolidWorks / laser etc.)
plus contact_sheet.png comparing all variants.

Requires (cross-platform):  pip install numpy shapely trimesh matplotlib manifold3d
Usage:  python spider_snowflake.py [--out OUTPUT_DIR]

All dimensions are millimetres. Spoke "points" are at 90 deg + k*60, so the
top point carries the hanging loop.
"""
import argparse
import math
import os

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely import affinity
import trimesh
import manifold3d as mf
import matplotlib
matplotlib.use("Agg")
import marks as marklib
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path

# ---------------------------------------------------------------- parameters
BASE = dict(
    tip_r=42.0,              # centre to spoke tip
    rings=(18.0, 23.5, 29.0),  # web ring radii, measured at the spokes
    sag=0.12,                # how far ring strands sag toward the hub (0 = straight hexagon)
    spoke_w=2.0,
    ring_w=1.6,
    branch_w=1.6,
    leg_w=1.8,
    knee_r=1.35,             # knee joint dot radius
    thickness=1.5,
    loop_outer=4.0,          # hanging loop outer radius
    loop_inner=2.0,          # hanging loop hole radius (4 mm hole)
    min_hole_w=1.2,          # warn about enclosed gaps narrower than this
)
SPOKES = [90 + 60 * k for k in range(6)]


# ---------------------------------------------------------------- helpers
def pol(r, deg):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a))


def stroke(pts, w):
    return LineString(pts).buffer(w / 2, quad_segs=12)


def ring_curve(rv, sag, n=28):
    """Hexagonal ring whose edges sag inward like real web strands."""
    pts = []
    for a0 in SPOKES:
        p0, p2 = np.array(pol(rv, a0)), np.array(pol(rv, a0 + 60))
        c = (p0 + p2) / 2 * (1 - sag)
        for t in np.linspace(0, 1, n, endpoint=False):
            pts.append(tuple((1 - t) ** 2 * p0 + 2 * (1 - t) * t * c + t ** 2 * p2))
    pts.append(pts[0])
    return LineString(pts)


def hit(curve, deg):
    """Point where a ray from the centre at `deg` crosses `curve`."""
    inter = LineString([(0, 0), pol(200, deg)]).intersection(curve)
    pts = [inter] if inter.geom_type == "Point" else list(inter.geoms)
    return min(pts, key=lambda p: p.distance(Point(0, 0))).coords[0]


def rot_copies(geom, n=6, step=60):
    return [affinity.rotate(geom, k * step, origin=(0, 0)) for k in range(n)]


def mirror_x(geom):
    return affinity.scale(geom, xfact=-1, yfact=1, origin=(0, 0))


def hexagon(cx, cy, r, start_deg=90):
    return Polygon([(cx + x, cy + y) for x, y in (pol(r, start_deg + 60 * k) for k in range(6))])


# ---------------------------------------------------------------- web + snowflake
def build_web(p):
    parts = []
    curves = [ring_curve(r, p["sag"]) for r in p["rings"]]
    for c in curves:
        parts.append(c.buffer(p["ring_w"] / 2, quad_segs=12))
    # spokes start at the first ring: the hub belongs to the spider
    # p["spoke_end"] lets a tip style stop the arm short of the tip (the top arm always
    # runs to the tip, because it carries the hanging loop)
    for a in SPOKES:
        end = p["tip_r"] if a == 90 else p.get("spoke_end", p["tip_r"])
        parts.append(stroke([pol(p["rings"][0], a), pol(end, a)], p["spoke_w"]))
    return parts, curves


def build_arm_branches(p, ornate):
    """Snowflake side branches on one arm (pointing along +y), then rotated x6."""
    bw = p["branch_w"]
    tip = p["tip_r"]
    outer = p["rings"][-1]

    def vee(r, length, w=bw):
        return [stroke([(0, r), (s * length * math.sin(math.radians(60)),
                                 r + length * math.cos(math.radians(60)))], w) for s in (1, -1)]

    body = vee(outer + 3.0, 6.0) + vee(outer + 7.5, 4.5)      # main side branches
    if ornate:
        end = [hexagon(0, tip - 0.8, 2.3)]                      # ice-crystal tip
    else:
        end = vee(tip - 1.5, 2.5)
    regular = unary_union(body + end)
    top = unary_union(body)  # the top arm carries the hanging loop instead of a tip feature
    return [top] + [affinity.rotate(regular, k * 60, origin=(0, 0)) for k in range(1, 6)]


def build_beads(p):
    """Ornate only: frozen dew drops where rings cross spokes."""
    return [Point(pol(r, a)).buffer(1.5, quad_segs=12) for r in p["rings"][1:] for a in SPOKES]


def build_frost_spikes(p, curves):
    """Ornate only: little spikes pointing out from the outer ring's mid-strands."""
    outer = curves[-1]
    parts = []
    for a in SPOKES:
        m = a + 30
        start = hit(outer, m)
        r0 = math.hypot(*start)
        parts.append(stroke([start, pol(r0 + 4.2, m)], 1.5))
        parts.append(affinity.rotate(hexagon(*pol(r0 + 4.6, m), 1.4, start_deg=0), 0))
    return parts


def build_loop(p, ornate):
    top = p["tip_r"]
    cy = top + p["loop_outer"] - 1.0
    ring = Point(0, cy).buffer(p["loop_outer"], quad_segs=24)
    gusset = Polygon([(-1.6, top - 1.8), (1.6, top - 1.8), (1.5, cy), (-1.5, cy)])
    hole = Point(0, cy).buffer(p["loop_inner"], quad_segs=24)
    return unary_union([ring, gusset]), hole


# ---------------------------------------------------------------- spiders
def spider_six(p, curves, pinwheel=False, long=False):
    """Radially symmetric 6-leg spider. Legs sit between the spokes."""
    ring1 = curves[1] if long else curves[0]   # long legs cross ring 1 and land on ring 2
    kr = 1.45 if long else 1.0                    # knee distance multiplier
    body = Point(0, 0).buffer(6.2, quad_segs=24)
    legs = []
    a = 120.0  # one leg between the 90 and 150 spokes; rotated x6
    if not pinwheel:
        tip = hit(ring1, a)
        knee = pol(10.8 * kr, a)
        legs.append(stroke([pol(5.0, a), knee], p["leg_w"] + 0.3))
        legs.append(stroke([knee, tip], p["leg_w"]))
        legs.append(Point(knee).buffer(p["knee_r"], quad_segs=12))
    else:
        tip = hit(ring1, a - 6)
        knee = pol(11.5 * kr, a + 18)
        legs.append(stroke([pol(5.0, a), knee], p["leg_w"] + 0.3))
        legs.append(stroke([knee, tip], p["leg_w"]))
        legs.append(Point(knee).buffer(p["knee_r"], quad_segs=12))
    solid = unary_union([body] + rot_copies(unary_union(legs)))
    # snowflake cut-out on the back, aligned to the spokes
    cut = unary_union([stroke([pol(-3.6, s), pol(3.6, s)], 1.3) for s in (90, 150, 210)])
    return solid, [cut]


def spider_eight(p, curves, long=False, sc=0.9, mark="snowflake", pose=None):
    """Top-down 8-leg spider, mirror-symmetric, hanging head-down like an orb weaver."""
    ring1 = curves[1] if long else curves[0]
    # sc = overall spider scale (0.9 = medium); leg tips always snap to a ring
    ceph = affinity.scale(Point(0, -3.2).buffer(1, quad_segs=24), 4.3, 4.9, origin=(0, -3.2))
    abdo = affinity.scale(Point(0, 6.2).buffer(1, quad_segs=24), 6.0, 7.0, origin=(0, 6.2))
    # (attach point, knee, tip angle) for the right-hand legs; head points to -y
    leg_defs = [
        ((2.6, -6.6), (8.5, -12.5), -72),   # front pair reaches forward
        ((3.8, -4.6), (12.0, -6.5), -32),
        ((4.0, -2.2), (11.5, 3.0), 20),
        ((3.0, -0.4), (9.0, 9.5), 58),     # back pair trails behind
    ]
    tips_, bends_, knee_at = pose if pose else (LONG_TIPS, LONG_BEND, KNEE_AT)
    if long:
        # (attach, bend, tip angle): knee sits `bend` x leg-length off the straight
        # attach->tip line. Positive bends the knee toward the head (-y side of the leg).
        leg_defs = [
            ((2.6, -6.6), bends_[0], tips_[0]),
            ((3.8, -4.6), bends_[1], tips_[1]),
            ((4.0, -2.2), bends_[2], tips_[2]),
            ((3.0, -0.4), bends_[3], tips_[3]),
        ]
    legs = []
    for attach, knee, tip_deg in leg_defs:
        attach = (attach[0] * sc, attach[1] * sc)
        tip = hit(ring1, tip_deg)
        if long:
            a, t = np.array(attach), np.array(tip)
            d = t - a
            n = np.array([d[1], -d[0]]) / np.linalg.norm(d)   # perpendicular, rotated clockwise
            if n[1] > 0:
                n = -n                                         # make + point toward the head (-y)
            knee = tuple(a + knee_at * d + knee * np.linalg.norm(d) * n)
        else:
            knee = (knee[0] * sc, knee[1] * sc)
        legs.append(stroke([attach, knee], p["leg_w"] + 0.3))
        legs.append(stroke([knee, tip], p["leg_w"]))
        legs.append(Point(knee).buffer(p["knee_r"], quad_segs=12))
    right = unary_union(legs)
    ceph = affinity.scale(ceph, sc, sc, origin=(0, 0))
    # abdomen + mark come from marks.py, designed at medium size and scaled with the spider
    f = sc / 0.9

    def place(g):
        return affinity.translate(affinity.scale(g, f, f, origin=(0, 0)), 0, 6.2 * sc)

    abdo = place(marklib.default_abdomen())
    cuts = unary_union([place(g) for g in marklib.MARKS[mark]()]) if mark else Polygon()
    mark_cuts = [] if cuts.is_empty else [marklib.make_printable(abdo, cuts)]
    # short hooked fangs below the eyes
    fy = -8.1 * sc + 0.9  # fang root, just under the eyes
    fang = stroke([(FANG_X, fy), (FANG_X - 0.05, fy - FANG_LEN * 0.7),
                   (FANG_X - FANG_HOOK, fy - FANG_LEN)], FANG_W)
    fangs = [fang, mirror_x(fang)] if FANGS else []
    solid = unary_union([ceph, abdo, right, mirror_x(right)] + fangs)
    solid = solid.buffer(0.25).buffer(-0.25)  # close pinholes where body parts meet
    eyes = [Point(x * sc, -6.0 * sc).buffer(0.75, quad_segs=12) for x in (-1.4, 1.4)]
    return solid, eyes + mark_cuts


# long-leg shape for the 8-leg spider (right side; mirrored for the left)
LONG_TIPS = (-80, -46, 34, 67)       # where each leg lands on ring 2 (degrees)
LONG_BEND = (-0.40, -0.22, 0.22, 0.40)  # how far each knee pops out sideways
FANGS = True
FANG_X = 1.35                        # fang offset from the centre line
FANG_LEN = 1.8                       # fang length below the root
FANG_HOOK = 0.3                      # how far the tip curls inward
FANG_W = 1.25                        # fang width (keep >= ~1.2 for a 0.4 mm nozzle)
KNEE_AT = 0.40                       # knee position along the leg (0 = body, 1 = tip)


# ---------------------------------------------------------------- assembly
VARIANTS = [
    ("A_six_leg_classic",   dict(spider="six",      ornate=False)),
    ("B_six_leg_ornate",    dict(spider="six",      ornate=True)),
    ("C_six_leg_pinwheel",  dict(spider="pinwheel", ornate=False)),
    ("D_eight_leg_classic", dict(spider="eight",    ornate=False)),
    ("E_eight_leg_ornate",  dict(spider="eight",    ornate=True)),
    # round 2: no frost spikes / long legs that cross the first ring
    ("F_eight_leg_ornate_nospikes", dict(spider="eight", ornate=True, spikes=False)),
    ("G_eight_leg_long",            dict(spider="eight", ornate=False, long=True)),
    ("H_eight_leg_long_ornate",     dict(spider="eight", ornate=True, spikes=False, long=True)),
    ("I_pinwheel_long",             dict(spider="pinwheel", ornate=False, long=True)),
    ("J_six_leg_ornate_nospikes",   dict(spider="six", ornate=True, spikes=False)),
]


def build(spec, p=BASE):
    web, curves = build_web(p)
    parts = list(web)
    parts += build_arm_branches(p, spec["ornate"])
    if spec["ornate"]:
        parts += build_beads(p)
        if spec.get("spikes", True):
            parts += build_frost_spikes(p, curves)
    if spec["spider"] == "eight":
        spider, cuts = spider_eight(p, curves, long=spec.get("long", False),
                                    sc=spec.get("sc", 0.9), mark=spec.get("mark", "snowflake"))
    else:
        spider, cuts = spider_six(p, curves, pinwheel=(spec["spider"] == "pinwheel"),
                                  long=spec.get("long", False))
    loop, loop_hole = build_loop(p, spec["ornate"])
    shape = unary_union(parts + [spider, loop])
    shape = shape.difference(unary_union(cuts + [loop_hole]))
    return shape.buffer(0).simplify(0.01)


def check(shape, p=BASE):
    notes = []
    if shape.geom_type != "Polygon":
        notes.append(f"NOT ONE PIECE: {len(shape.geoms)} separate islands")
        return notes
    narrow = 0
    for ring in shape.interiors:
        hole = Polygon(ring)
        if hole.buffer(-p["min_hole_w"] / 2).is_empty:
            narrow += 1
    if narrow:
        notes.append(f"{narrow} enclosed gap(s) narrower than {p['min_hole_w']} mm (may bridge shut)")
    # strands thinner than ~1.4 mm show up as material lost by an opening operation
    thin = shape.difference(shape.buffer(-0.7).buffer(0.7))
    if thin.area > 2.0:
        notes.append(f"~{thin.area:.1f} mm^2 of features under 1.4 mm wide (mostly corners/tips)")
    return notes


def to_stl(shape, path, t):
    # manifold3d gives a guaranteed watertight extrusion (earcut can leave seams)
    loops = [np.array(shape.exterior.coords[:-1])] + [np.array(r.coords[:-1]) for r in shape.interiors]
    m = mf.CrossSection(loops, mf.FillRule.EvenOdd).extrude(t).to_mesh()
    mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts)
    mesh.export(path)
    return mesh


def to_svg(shape, path):
    minx, miny, maxx, maxy = shape.bounds
    w, h = maxx - minx, maxy - miny

    def ring_d(coords):
        pts = [(x - minx, maxy - y) for x, y in coords]
        return "M " + " L ".join(f"{x:.3f},{y:.3f}" for x, y in pts) + " Z"

    d = " ".join([ring_d(shape.exterior.coords)] + [ring_d(r.coords) for r in shape.interiors])
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" '
                f'viewBox="0 0 {w:.3f} {h:.3f}">\n'
                f'  <path d="{d}" fill="black" fill-rule="evenodd"/>\n</svg>\n')


def draw(ax, shape, title):
    verts, codes = [], []
    for ring in [shape.exterior] + list(shape.interiors):
        c = list(ring.coords)
        verts += c
        codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor="#2b2b2b", edgecolor="none"))
    minx, miny, maxx, maxy = shape.bounds
    ax.set_xlim(-50, 50)
    ax.set_ylim(-48, 52)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{title}\n{maxx - minx:.0f} x {maxy - miny:.0f} mm", fontsize=11)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ornament_output")
    ap.add_argument("--variants", nargs="*", help="variant letters to build, e.g. D E F (default: all)")
    ap.add_argument("--sheet", default="contact_sheet.png")
    args = ap.parse_args()
    chosen = [v for v in VARIANTS if not args.variants or v[0].split("_")[0] in args.variants]
    os.makedirs(args.out, exist_ok=True)

    rows = math.ceil(len(chosen) / 3)
    fig, axes = plt.subplots(rows, 3, figsize=(15, 5.6 * rows + 0.4), squeeze=False)
    axes = axes.ravel()
    for i, (name, spec) in enumerate(chosen):
        shape = build(spec)
        notes = check(shape)
        print(f"{name}: " + ("OK" if not notes else "; ".join(notes)))
        if shape.geom_type != "Polygon":
            shape = max(shape.geoms, key=lambda g: g.area)
        mesh = to_stl(shape, os.path.join(args.out, name + ".stl"), BASE["thickness"])
        print(f"   watertight={mesh.is_watertight}  faces={len(mesh.faces)}  "
              f"volume={mesh.volume / 1000:.2f} cm^3")
        to_svg(shape, os.path.join(args.out, name + ".svg"))
        draw(axes[i], shape, name.replace("_", " "))
    for ax in axes[len(chosen):]:
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(args.out, args.sheet), dpi=130, facecolor="white")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
