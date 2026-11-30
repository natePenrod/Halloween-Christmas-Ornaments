"""
build.py - make the print files for the dense wreath with the large moth.

    python build.py single         # one colour, 1.5 mm plate
    python build.py two            # two colours, one filament change
    python build.py all --out wreath_output

Each design is checked first (one piece, no thin bridges, narrow gaps or holes, nothing
the slicer would cut loose). Outputs: STL + SVG + a preview PNG per design.

Two-colour printing: slice the _combined STL and add a pause / filament change at the first
layer above 1.5 mm (shown as 1.7 mm with 0.2 mm layers). Print the base in green, swap to
black, resume. The _base_green and _moth_black STLs are the same two parts, for slicers that
assign colour by body.
"""
import argparse
import os

import numpy as np
import shapely
import trimesh
import manifold3d as mf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from printlib import geom_patch, report, to_stl, to_svg
from printlib.rules import THICKNESS
from checks import floating_pieces, problems, summary
from layout import BASE_T, TOP_T, build_single, build_two

GREEN, INK = "#2f6b3a", "#1d1d1d"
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


def _section(g):
    cs = None
    for p in getattr(g, "geoms", [g]):
        loops = [np.array(p.exterior.coords[:-1])] + [np.array(r.coords[:-1]) for r in p.interiors]
        c = mf.CrossSection(loops, mf.FillRule.EvenOdd)
        cs = c if cs is None else cs + c
    return cs


def _save(man, path):
    m = man.to_mesh()
    mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts)
    mesh.export(path)
    print(os.path.basename(path), "watertight:", mesh.is_watertight)


def export_two(out):
    base, top = build_two()
    base = shapely.set_precision(base, 0.001).buffer(0)
    top = shapely.set_precision(top, 0.001).buffer(0)
    _check("green base", base)
    _check("black moth", top)
    b = _section(base).extrude(BASE_T)
    t = _section(top).extrude(TOP_T).translate([0, 0, BASE_T])
    # the joined mesh needs the moth inset a hair (0.01 mm) so the walls don't coincide
    t_in = _section(top.buffer(-0.01, join_style=2).intersection(base)).extrude(TOP_T).translate([0, 0, BASE_T])
    path = os.path.join(out, f"{NAME}_two_colour")
    _save(b + t_in, path + "_combined.stl")
    _save(b, path + "_base_green.stl")
    _save(t, path + "_moth_black.stl")
    to_svg(base, path + "_base_green.svg")
    to_svg(top if top.geom_type == "Polygon" else max(top.geoms, key=lambda g: g.area),
           path + "_moth_black.svg")

    fig, axs = plt.subplots(1, 3, figsize=(21, 8))
    _show(axs[0], base, GREEN, f"Layers 0 to {BASE_T} mm: green base")
    _show(axs[1], top, INK, f"{BASE_T} to {BASE_T + TOP_T} mm: black moth")
    _show(axs[2], base, GREEN, "")
    axs[2].add_patch(geom_patch(top, INK))
    bb = base.bounds
    axs[2].set_title(f"Finished: {bb[2] - bb[0]:.0f} x {bb[3] - bb[1]:.0f} mm, {BASE_T + TOP_T} mm thick",
                     fontsize=13)
    for a in axs:
        a.set_xlim(bb[0] - 3, bb[2] + 3)
        a.set_ylim(bb[1] - 3, bb[3] + 3)
    fig.tight_layout()
    fig.savefig(path + "_preview.png", dpi=90)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design", choices=["single", "two", "all"])
    ap.add_argument("--out", default="wreath_output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    if args.design in ("single", "all"):
        export_single(args.out)
    if args.design in ("two", "all"):
        export_two(args.out)


if __name__ == "__main__":
    main()
