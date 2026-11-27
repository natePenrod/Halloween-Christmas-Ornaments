"""
wreath_moth.py - holly wreath ornament garnished with a death's-head hawkmoth.

Two variants:
  center : moth spread across the middle of the wreath, forewing tips tucked into the leaves
  bottom : traditional wreath with the moth at the bottom in place of the bow

Same printing rules as the spider ornaments: one flat piece, 1.5 mm thick, plastic
at least 1.2 mm wide, cut gaps at least 1.0 mm wide.

Outputs (in --out): wreath_<variant>.stl / .svg and wreath_preview.png
Requires: pip install numpy shapely trimesh matplotlib manifold3d
"""
import argparse
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union, nearest_points
from shapely import affinity

import spider_snowflake as ss
from marks import make_printable

THICKNESS = 1.5
GAP = 1.0          # width of the cut lines that outline overlapping leaves / the moth


def drop_specks(g, min_area=0.5):
    """Remove zero-size slivers left where cut lines meet."""
    if g.geom_type == "Polygon":
        return g
    return unary_union([p for p in g.geoms if p.area >= min_area])


def fill_pinholes(shape, min_area=0.3, small_area=4.0):
    """Holes that would close up on the printer anyway - pinholes, and small pockets
    narrower than 1 mm (e.g. where a wing tip meets a leaf) - are made solid."""
    if shape.geom_type != "Polygon":
        return shape
    keep = []
    for r in shape.interiors:
        h = Polygon(r)
        if h.area < min_area or (h.area < small_area and h.buffer(-0.5).is_empty):
            continue
        keep.append(r)
    return Polygon(shape.exterior, keep)


def stroke(pts, w):
    return LineString(pts).buffer(w / 2, quad_segs=12)


def mirror(g):
    return affinity.scale(g, xfact=-1, yfact=1, origin=(0, 0))


def sym(g):
    return unary_union([g, mirror(g)])


def place(g, x, y, ang):
    return affinity.translate(affinity.rotate(g, ang, origin=(0, 0)), x, y)


# ---------------------------------------------------------------- holly
def holly_leaf(length=22.0, width=10.0, spines=4):
    """Holly leaf along +x from (0,0) to (length,0): spine tips with concave scallops between."""
    upper = [(0.0, 0.0)]
    tips = [(k + 1) / (spines + 1) for k in range(spines)]
    for k, t in enumerate(tips):
        hw = width / 2 * math.sin(math.pi * t) ** 0.7
        prev_t = 0.0 if k == 0 else tips[k - 1]
        mid = (prev_t + t) / 2
        hw_mid = width / 2 * math.sin(math.pi * mid) ** 0.7 * 0.62
        upper.append((mid * length, hw_mid))
        upper.append((t * length, hw * 1.12))          # spine tip pokes out a little
    upper.append(((tips[-1] + 1) / 2 * length, width / 2 * math.sin(math.pi * (tips[-1] + 1) / 2) ** 0.7 * 0.62))
    upper.append((length, 0.0))
    lower = [(x, -y) for x, y in reversed(upper[1:-1])]
    leaf = Polygon(upper + lower).buffer(0)
    vein = stroke([(2.2, 0), (length - 4.0, 0)], 1.1)
    return leaf, vein


def wreath(R, n=28, tilt=34.0, leaf_len=22.0, leaf_w=10.0, band_w=3.0, row_off=3.2, berries=True,
           outlines=False, veins=False):
    """Dense ring of holly leaves over a hidden band. Leaves alternate between an outer and an
    inner row and lie along the ring. Each new leaf lies 'on top': a GAP-wide cut outlines it
    where it covers earlier leaves, but never across the band, so every leaf stays anchored."""
    base_leaf, base_vein = holly_leaf(leaf_len, leaf_w)
    centred_leaf = affinity.translate(base_leaf, -leaf_len / 2, 0)
    centred_vein = affinity.translate(base_vein, -leaf_len / 2, 0)
    band = Point(0, 0).buffer(R + band_w / 2, quad_segs=64).difference(Point(0, 0).buffer(R - band_w / 2, quad_segs=64))
    leaves = Polygon()
    for i in range(n):
        th = 360.0 * i / n
        outer = i % 2 == 0
        r = R + (row_off if outer else -row_off)
        cx, cy = r * math.cos(math.radians(th)), r * math.sin(math.radians(th))
        ang = th + 90.0 + (tilt if outer else -tilt)
        leaf = place(centred_leaf, cx, cy, ang)
        vein = place(centred_vein, cx, cy, ang)
        # outline cut all the way round, except where it crosses the (narrow) band underneath
        if outlines:
            outline = leaf.buffer(GAP, quad_segs=8).difference(leaf).difference(band)
            leaves = unary_union([leaves, band]).difference(outline)
        else:
            leaves = unary_union([leaves, band])
        # each new leaf covers the veins of the ones beneath it
        leaves = unary_union([leaves, leaf.difference(make_printable(leaf, vein)) if veins else leaf])
    acc = leaves
    if berries:
        clusters = []
        for i in range(n // 4):
            th = math.radians(360.0 * (4 * i + 1.5) / n)
            cx, cy = R * math.cos(th), R * math.sin(th)
            dots = [Point(cx + 2.35 * math.cos(th + math.radians(a)), cy + 2.35 * math.sin(th + math.radians(a)))
                    .buffer(2.3, quad_segs=24) for a in (0, 120, 240)]
            cl = unary_union(dots)
            # bridge toward the ring centre keeps the cluster attached
            inward = Point(cx - 3.8 * math.cos(th), cy - 3.8 * math.sin(th)).buffer(1.6)
            outline = cl.buffer(GAP).difference(cl).difference(inward).difference(band)
            acc = acc.difference(outline)
            clusters.append(cl)
        acc = unary_union([acc] + clusters)
    return acc.buffer(0)


def smooth(poly, iterations=3):
    """Chaikin corner cutting: rounds a hand-placed outline into smooth curves."""
    pts = list(poly.exterior.coords)[:-1]
    for _ in range(iterations):
        new = []
        for k in range(len(pts)):
            p, q = pts[k], pts[(k + 1) % len(pts)]
            new += [(0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]),
                    (0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1])]
        pts = new
    return Polygon(pts)


# ---------------------------------------------------------------- death's-head hawkmoth
# Drawn head-up, thorax centred on the origin, millimetres at scale 1.
FOREWING = [(6.0, 4.5), (16, 9.5), (28, 14.5), (38, 18.5), (44.5, 20.8), (43.2, 16.2), (40.5, 10.8),
            (37.2, 5.6), (33, 0.6), (28, -2.4), (18, -2.9), (8, -2.2)]
HINDWING = [(3.0, -2.0), (7.0, -2.0), (18, -3.4), (27, -5.4), (31.2, -9.6), (29.4, -14.6), (22.4, -17.6),
            (14, -17.2), (8.2, -12.2), (4.5, -9.0), (2.5, -7.0)]   # root runs into the body


def skull_thorax():
    """Thorax shaped as a skull: rounded cranium, narrower jaw."""
    cranium = affinity.scale(Point(0, 1.2).buffer(1, quad_segs=32), 7.6, 6.6, origin=(0, 1.2))
    jaw = box(-5.0, -8.0, 5.0, -2.0).buffer(0.9, quad_segs=8)   # deep enough for the grin
    return unary_union([cranium, jaw])


def _arc(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def _grin(width, depth, y, h, teeth):
    """A smile-shaped slot (corners turned up), split into `teeth` openings by radial
    1.3 mm strips of plastic."""
    half = width / 2
    r = (half * half + depth * depth) / (2 * depth)   # circle through both corners and the low middle
    cy = y - depth + r
    a = math.degrees(math.asin(half / r))
    slot = LineString(_arc(0, cy, r, 270 - a, 270 + a)).buffer(h / 2, cap_style=1)
    strips = []
    for k in range(1, teeth):
        t = math.radians(270 - a + 2 * a * k / teeth)
        d = (math.cos(t), math.sin(t))
        strips.append(LineString([(d[0] * (r - 3), cy + d[1] * (r - 3)),
                                  (d[0] * (r + 3), cy + d[1] * (r + 3))]).buffer(0.65))
    return slot.difference(unary_union(strips)) if strips else slot


def _brow_eye(x, y, rx, ry, brow_in, brow_out):
    """Eye socket with a slanted brow: everything above the line from (inner, brow_in) to (outer, brow_out) is removed."""
    eye = affinity.scale(Point(x, y).buffer(1, quad_segs=32), rx, ry, origin=(x, y))
    s = 1 if x > 0 else -1
    inner, outer = x - s * (rx + 1), x + s * (rx + 1)
    brow = Polygon([(inner, brow_in), (outer, brow_out), (outer, y + 10), (inner, y + 10)])
    return eye.difference(brow)


SKULL_FACES = ["round_grin", "slant_grin", "wide_grin"]


def skull_cuts(face="slant_grin"):
    if face == "round_grin":
        eyes = [Point(x, 1.2).buffer(2.15, quad_segs=24) for x in (-2.75, 2.75)]
        nose = Polygon([(-0.95, -1.4), (0.95, -1.4), (0, -3.1)])
        mouth = _grin(7.2, 1.3, -4.6, 1.4, 3)
    elif face == "slant_grin":     # heavy brows slanting down toward the middle
        eyes = [_brow_eye(x, 0.9, 2.45, 2.25, 1.5, 3.4) for x in (-2.85, 2.85)]
        nose = Polygon([(-1.0, -1.6), (1.0, -1.6), (0, -3.2)])
        mouth = _grin(8.0, 1.6, -4.7, 1.4, 3)
    elif face == "wide_grin":      # sockets set a little lower, broad toothy grin
        eyes = [_brow_eye(x, 0.8, 2.35, 2.2, 1.9, 3.0) for x in (-2.8, 2.8)]
        nose = Polygon([(-0.9, -1.5), (0.9, -1.5), (0, -2.9)])
        mouth = _grin(9.4, 2.0, -4.4, 1.5, 4)
    else:
        raise ValueError(face)
    return unary_union(eyes + [nose, mouth])


def moth(scale=1.0, face="slant_grin", skull_outline=False):
    fw = smooth(Polygon(FOREWING))
    hw = smooth(Polygon(HINDWING))
    fw_shape = fw
    fw_cuts = unary_union([
        stroke([(36.6, 16.4), (35.0, 10.6), (31.4, 4.6), (25.6, 1.0)], 1.2),   # band along the outer margin
        stroke([(13.5, 6.6), (25.5, 10.9)], 1.2),                             # streak near the leading edge
        Point(21.0, 5.2).buffer(1.15, quad_segs=12),                           # small spot
    ])
    hw_cuts = unary_union([
        stroke([(11.5, -6.2), (19.5, -7.2), (25.8, -10.6)], 1.2),              # two dark bands
        stroke([(11.5, -11.0), (18.5, -13.4), (24.6, -14.2)], 1.2),
    ])
    fw = fw.difference(make_printable(fw, fw_cuts))
    hw = hw.difference(make_printable(hw, hw_cuts))
    # forewing lies over the hindwing: outline it, but keep it joined at the root
    fw_outline = fw_shape.buffer(GAP).difference(fw_shape).difference(box(0, -6, 10.5, 8))
    wings_r = unary_union([hw.difference(fw_outline), fw])

    thorax = skull_thorax()
    head = affinity.scale(Point(0, 8.9).buffer(1, quad_segs=24), 4.8, 3.2, origin=(0, 8.9))   # overlaps the skull: no pinched neck
    antenna = stroke([(1.6, 11.2), (3.4, 15.0), (5.6, 18.4)], 1.3).union(Point(5.8, 18.8).buffer(1.05))
    abdomen = Polygon([(0, -6.5), (5.2, -7.5), (5.9, -14), (5.1, -22), (3.1, -29), (0, -32.5)])
    abdomen = sym(abdomen)
    bands = []
    for y in (-11.0, -15.4, -19.8, -24.2):
        bands.append(box(0.8, y - 0.6, 6.0, y + 0.6))   # right half of each band; centre bridge = dorsal stripe
    bands = sym(unary_union(bands))
    abdomen = abdomen.difference(make_printable(abdomen, bands))

    body = unary_union([head, sym(antenna), abdomen])
    # outline the skull so it reads against wings and body; bridges at wing roots, neck and waist
    skull = thorax
    skull_line = skull.buffer(GAP).difference(skull)
    bridges = unary_union([box(5.0, -7.5, 9.5, 3.8), box(-9.5, -7.5, -5.0, 3.8),     # fore + hind wing roots
                           box(-1.6, 6.0, 1.6, 9.5),                                 # neck
                           box(-2.2, -9.5, 2.2, -6.0)])                              # waist
    skull_line = skull_line.difference(bridges)
    if not skull_outline:          # let the skull flow into the head, wings and abdomen
        skull_line = Polygon()
    skull = skull.difference(make_printable(skull, skull_cuts(face)))
    # the skull sits on top: clear wings and body from under it so its cut-outs stay open
    under = thorax.buffer(-0.5)   # inside the skull's edge, so the parts still join
    m = unary_union([sym(wings_r).difference(skull_line).difference(under),
                     body.difference(skull_line).difference(under), skull])
    return affinity.scale(drop_specks(m.buffer(0)), scale, scale, origin=(0, 0))


# ---------------------------------------------------------------- variants
def hanging_loop(R):
    """Loop above the top of the wreath, joined to the band by a neck through the leaves."""
    cy = R + 16.0
    ring = Point(0, cy).buffer(4.6, quad_segs=24).difference(Point(0, cy).buffer(2.4, quad_segs=24))
    neck = box(-1.8, R, 1.8, cy - 3.0)
    return unary_union([ring, neck])


def solid_outline(g):
    """The outer silhouette of a shape with its holes filled."""
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return unary_union([Polygon(p.exterior) for p in polys])


def variant_center(face="slant_grin", veins=False):
    R = 59.0
    w = wreath(R, veins=veins)
    m = moth(scale=1.2, face=face)
    w = w.difference(solid_outline(m))   # wing tips tuck over the leaves without filling the wing cut-outs
    return fill_pinholes(drop_specks(unary_union([w, m, hanging_loop(R)]).buffer(0)))


def variant_bottom(face="slant_grin", veins=False):
    R = 50.0
    w = unary_union([wreath(R, veins=veins), hanging_loop(R)])
    m = affinity.translate(moth(scale=1.0, face=face), 0, -R - 3.0)
    # moth sits on top of the wreath: outline it, with bridges where the wings cross the band
    silhouette = solid_outline(m)
    band = Point(0, 0).buffer(R + 1.5).difference(Point(0, 0).buffer(R - 1.5))
    # clear the wreath from under the moth (so its cut-outs stay open) plus a GAP-wide outline,
    # except where the band passes under the wings - those bridges hold the moth on
    clear = silhouette.buffer(GAP)
    bridges = clear.difference(silhouette).intersection(band).buffer(0.6)
    w = w.difference(clear.difference(bridges))
    # leaves that pass behind the moth can lose their link to the band; tie each visible
    # leftover to the moth with a short bridge across the outline cut
    parts = sorted(getattr(w, "geoms", [w]), key=lambda g: -g.area)
    keep = [parts[0]]
    ties = []
    for frag in parts[1:]:
        if frag.area < 4.0:
            continue
        a_pt, b_pt = nearest_points(frag, m)
        ties.append(stroke([a_pt.coords[0], b_pt.coords[0]], 1.6))
        keep.append(frag)
    return fill_pinholes(drop_specks(unary_union(keep + ties + [m]).buffer(0)))


VARIANTS = {"center": variant_center, "bottom": variant_bottom}


def report(name, shape):
    pieces = 1 if shape.geom_type == "Polygon" else len(shape.geoms)
    narrow = 0
    if shape.geom_type == "Polygon":
        narrow = sum(1 for r in shape.interiors if Polygon(r).buffer(-0.5).is_empty)
    w = shape.bounds[2] - shape.bounds[0]
    h = shape.bounds[3] - shape.bounds[1]
    print(f"{name:8s} {w:5.1f} x {h:5.1f} mm  pieces={pieces}  gaps<1mm={narrow}")
    return pieces


def draw(ax, shape, title):
    polys = [shape] if shape.geom_type == "Polygon" else list(shape.geoms)
    verts, codes = [], []
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(ring.coords)
            verts += c
            codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), facecolor="#2b2b2b", edgecolor="none"))
    ax.set_xlim(shape.bounds[0] - 4, shape.bounds[2] + 4)
    ax.set_ylim(shape.bounds[1] - 4, shape.bounds[3] + 4)
    ax.set_aspect("equal")
    ax.axis("off")
    w = shape.bounds[2] - shape.bounds[0]
    h = shape.bounds[3] - shape.bounds[1]
    ax.set_title(f"{title}  ({w:.0f} x {h:.0f} mm)", fontsize=13)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="wreath_output")
    ap.add_argument("--face", default="slant_grin", choices=SKULL_FACES)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(18, 19))
    for row, (name, fn) in enumerate(VARIANTS.items()):
        for col, veins in enumerate((False, True)):
            shape = fn(face=args.face, veins=veins)
            tag = f"{name}_{'veins' if veins else 'silhouette'}"
            pieces = report(tag, shape)
            if pieces == 1:
                shape = shape.simplify(0.01)
                ss.to_stl(shape, os.path.join(args.out, f"wreath_{tag}.stl"), THICKNESS)
                ss.to_svg(shape, os.path.join(args.out, f"wreath_{tag}.svg"))
            draw(axes[row][col], shape, f"moth {name}, leaves: {'silhouette + veins' if veins else 'silhouette'}")
    fig.tight_layout()
    fig.savefig(os.path.join(args.out, "wreath_preview.png"), dpi=100, facecolor="white")


if __name__ == "__main__":
    main()
