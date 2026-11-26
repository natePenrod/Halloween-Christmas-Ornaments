"""
sample_tips.py - preview every snowflake tip style on each arm style at small /
medium / large size, with the frost spikes in place.

The check here is SEPARATION: gaps between neighbouring features that are narrower
than MIN_GAP will blur together visually and tend to fill in when printed. Those
gaps are shaded red. (The sharp V where a branch leaves the arm always closes to a
point; tiny wedges like that are ignored.)

Usage:  python sample_tips.py [--out catalog_output] [--clean]
"""
import argparse
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from shapely.geometry import box
from shapely import affinity

import catalog as C

MIN_GAP = 1.0          # mm; gaps narrower than this are flagged
ARMS = ["classic", "sparse", "feathered"]
SIZES = ["S", "M", "L"]


def arm_view(arm, tip, size):
    """Build a design and return (shape rotated so the bottom arm points up, crop window)."""
    row = ("T", size, "snowflake", arm, tip, 0.12, False, "relaxed", True)
    shape, p = C.build_design(row)
    shape = affinity.rotate(shape, 180, origin=(0, 0))
    r_out, tip_r = p["rings"][-1], p["tip_r"]
    win = box(-0.46 * tip_r, r_out * 0.80, 0.46 * tip_r, tip_r + 7.0)
    return shape, win


def narrow_gaps(shape, win):
    g = MIN_GAP / 2
    closed = shape.buffer(g, quad_segs=8).buffer(-g, quad_segs=8)
    gaps = closed.difference(shape).intersection(win)
    parts = [gaps] if gaps.geom_type == "Polygon" else list(getattr(gaps, "geoms", []))
    return [x for x in parts if x.geom_type == "Polygon" and x.area > 0.6]


def patch(g, color):
    polys = [g] if g.geom_type == "Polygon" else [x for x in g.geoms if x.geom_type == "Polygon"]
    verts, codes = [], []
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(ring.coords)
            verts += c
            codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), facecolor=color, edgecolor="none")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="catalog_output")
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--tips", nargs="*", help="only these tip styles")
    ap.add_argument("--name", default=None, help="output file name")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    tips = args.tips or C.TIP_STYLES
    fig, axes = plt.subplots(len(tips), len(ARMS), figsize=(len(ARMS) * 6.4, len(tips) * 2.7), squeeze=False)
    summary = {}
    for i, tip in enumerate(tips):
        for j, arm in enumerate(ARMS):
            ax = axes[i][j]
            x = 0.0
            flags = []
            for size in SIZES:
                shape, win = arm_view(arm, tip, size)
                gaps = narrow_gaps(shape, win)
                minx, miny, maxx, maxy = win.bounds
                dx, dy = x - minx, -miny
                ax.add_patch(patch(affinity.translate(shape.intersection(win), dx, dy), "#2b2b2b"))
                if not args.clean:
                    for gp in gaps:
                        ax.add_patch(patch(affinity.translate(gp, dx, dy), "#e0261b"))
                ax.text(x + (maxx - minx) / 2, -1.5, size + (" ⚠" if gaps else ""), ha="center", va="top",
                        fontsize=9, color="#b00" if gaps else "#333")
                if gaps:
                    flags.append(f"{size}:{len(gaps)}")
                x += (maxx - minx) + 4
            summary[(tip, arm)] = flags
            ax.set_xlim(-1, x - 3)
            ax.set_ylim(-5, 40)
            ax.set_aspect("equal")
            ax.axis("off")
            if i == 0:
                ax.set_title(f"{arm} arms", fontsize=13, fontweight="bold", pad=14)
            if j == 0:
                ax.text(-4, 16, tip.replace("_", " "), ha="right", va="center", fontsize=13, fontweight="bold")
    fig.suptitle("Snowflake tip sampler: each tip on each arm style, small / medium / large, with frost spikes"
                 + ("" if args.clean else f"   (red = gap narrower than {MIN_GAP} mm)"), fontsize=14)
    fig.tight_layout(rect=(0.04, 0, 1, 0.97))
    name = args.name or ("tip_sampler_clean.png" if args.clean else "tip_sampler.png")
    fig.savefig(os.path.join(args.out, name), dpi=110, facecolor="white")
    for (tip, arm), flags in summary.items():
        print(f"{tip:9s} {arm:10s}", "OK" if not flags else " ".join(flags))


if __name__ == "__main__":
    main()
