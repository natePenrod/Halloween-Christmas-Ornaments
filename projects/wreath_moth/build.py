"""
build.py - make the print files for the dense wreath with the large moth.

    python build.py single --out wreath_output

Each design is checked first (one piece, no thin bridges, narrow gaps or holes, nothing
the slicer would cut loose). Outputs: STL + SVG + a preview PNG.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from printlib import geom_patch, report, to_stl, to_svg
from printlib.rules import THICKNESS
from checks import floating_pieces, problems, summary
from layout import build_single

INK = "#1d1d1d"
NAME = "wreath_moth"


def _show(ax, shape, color, title):
    ax.add_patch(geom_patch(shape, color))
    b = shape.bounds
    ax.set_xlim(b[0] - 3, b[2] + 3)
    ax.set_ylim(b[1] - 3, b[3] + 3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=13)


def _check(name, shape):
    report(name, shape, 14)
    print(f"{name:14s} {summary(shape)}; floating pieces: {len(floating_pieces(shape))}")
    for p in problems(shape):
        print(f"  flagged spot at x={p.centroid.x:.1f}, y={p.centroid.y:.1f} mm")
    if shape.geom_type != "Polygon" or problems(shape):
        raise SystemExit(f"{name}: not printable, see the report above")


def export_single(out):
    shape, every = build_single()
    print(f"single colour: outline bridges every {every} mm")
    _check("single", shape)
    base = os.path.join(out, f"{NAME}_single")
    mesh = to_stl(shape, base + ".stl", THICKNESS)
    if not mesh.is_watertight:
        # near-duplicate points can leave the mesh open; drop them (moves nothing over 0.001 mm)
        snapped = shape.simplify(0.001)
        if snapped.geom_type == "Polygon" and not problems(snapped):
            shape = snapped
            mesh = to_stl(shape, base + ".stl", THICKNESS)
    to_svg(shape, base + ".svg")
    print("single watertight:", mesh.is_watertight)
    fig, ax = plt.subplots(figsize=(8, 8.4))
    _show(ax, shape, INK, f"Single colour\n{summary(shape)}; {THICKNESS} mm thick")
    fig.savefig(base + "_preview.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design", choices=["single"])
    ap.add_argument("--out", default="wreath_output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    export_single(args.out)


if __name__ == "__main__":
    main()
