"""
sample_marks.py - preview every abdomen mark on the H-style spider at three
ornament sizes (small / medium / large), drawn at true relative scale.

Each size is checked for printability (one piece, no holes that would close up,
no material narrower than ~1.2 mm inside the spider). Flags appear under each size.

Usage:  python sample_marks.py [--out ornament_output]
"""
import argparse
import math
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch
from matplotlib.path import Path
from shapely.geometry import Polygon, box
from shapely import affinity

import spider_snowflake as ss
import marks as marklib

SIZES = [("S", 0.78), ("M", 1.0), ("L", 1.3)]  # ornament scale vs. the current ~84 mm H
H_SPEC = dict(spider="eight", ornate=True, spikes=False, long=True)


def params_for(f):
    p = dict(ss.BASE)
    p["tip_r"] = ss.BASE["tip_r"] * f
    p["rings"] = tuple(r * f for r in ss.BASE["rings"])
    return p


def window(f):
    return box(-12.5 * f, -10.5 * f, 12.5 * f, 13.8 * f)


def thin_regions(shape, f):
    """Material strips narrower than ~1.2 mm inside the spider. Sharp inside corners
    (e.g. between snowflake arms) also show up in an opening test but print fine,
    so only pieces bigger than a corner sliver count."""
    opened = shape.buffer(-0.6, quad_segs=8).buffer(0.6, quad_segs=8)
    thin = shape.difference(opened).intersection(box(-7 * f, -1 * f, 7 * f, 13.5 * f))
    parts = [thin] if thin.geom_type == "Polygon" else list(getattr(thin, "geoms", []))
    return [g for g in parts if g.area > 0.35]


def assess(shape, f):
    """Return (flags, thin geometries) for the spider region."""
    flags = []
    if shape.geom_type != "Polygon":
        return ["islands!"], []
    win = window(f)
    narrow = [Polygon(r) for r in shape.interiors
              if Polygon(r).intersects(win) and Polygon(r).buffer(-0.5).is_empty]
    if narrow:
        flags.append(f"{len(narrow)} tiny hole(s)")
    thin = thin_regions(shape, f)
    if thin:
        flags.append(f"{len(thin)} thin spot(s)")
    return flags, thin + [g.buffer(0.6) for g in narrow]


def geom_patch(g, color):
    polys = [g] if g.geom_type == "Polygon" else [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]
    verts, codes = [], []
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(ring.coords)
            verts += c
            codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), facecolor=color, edgecolor="none")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="ornament_output")
    ap.add_argument("--clean", action="store_true", help="no red problem overlay")
    ap.add_argument("--marks", nargs="*", help="only these marks (default: all)")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    names = args.marks or list(marklib.MARKS)
    cols = 4
    rows = math.ceil(len(names) / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 4.6, rows * 2.75), squeeze=False)
    for ax, name in zip(axes.ravel(), names):
        x = 0.0
        notes = []
        for label, f in SIZES:
            if label == "S" and name in marklib.NOT_SMALL:
                w = 25 * f
                ax.text(x + w / 2, 2, "medium /\nlarge\nonly", ha="center", va="center", fontsize=8, color="#888")
                ax.text(x + w / 2, -10.5 * 1.3 - 1.5, label, ha="center", va="top", fontsize=9, color="#999")
                x += w + 3
                continue
            shape = ss.build(dict(H_SPEC, sc=0.9 * f, mark=name), params_for(f))
            flags, bad = assess(shape, f)
            win = window(f)
            crop = shape.intersection(win)
            w = win.bounds[2] - win.bounds[0]
            dx = x - win.bounds[0]
            ax.add_patch(geom_patch(affinity.translate(crop, dx, 0), "#2b2b2b"))
            for g in ([] if args.clean else bad):  # highlight problem spots in red
                ax.add_patch(geom_patch(affinity.translate(g.buffer(0.35), dx, 0), "#e0261b"))
            ax.text(x + w / 2, -10.5 * 1.3 - 1.5, label + ("" if not flags else " ⚠"),
                    ha="center", va="top", fontsize=9, color="#b00" if flags else "#333")
            if flags:
                notes.append(f"{label}: " + ", ".join(flags))
            x += w + 3
        ax.set_xlim(-1, x - 2)
        ax.set_ylim(-10.5 * 1.3 - 5, 13.8 * 1.3 + 1)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(name.replace("_", " "), fontsize=12, fontweight="bold")
        if notes:
            ax.text((x - 3) / 2, -10.5 * 1.3 - 4.5, "; ".join(notes), ha="center", va="top",
                    fontsize=7, color="#b00")
        print(f"{name:15s}", "OK" if not notes else "; ".join(notes))
    for ax in axes.ravel()[len(names):]:
        ax.axis("off")
    fig.suptitle("Abdomen mark sampler: small / medium / large ornament size at true relative scale. "
                 "Red = material too thin (<1.2 mm) or a hole that may close up",
                 fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.98))
    out = os.path.join(args.out, "mark_sampler_clean.png" if args.clean else "mark_sampler.png")
    fig.savefig(out, dpi=120, facecolor="white")
    print("wrote", out)


if __name__ == "__main__":
    main()
