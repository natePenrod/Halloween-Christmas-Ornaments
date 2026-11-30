"""
build.py - preview the dense wreath with the large moth.

    python build.py single --out wreath_output

Draws the design and reports its size, piece count and any flagged spots (thin bridges,
narrow gaps or holes). Output: a preview PNG.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from printlib import geom_patch, report
from printlib.rules import THICKNESS
from checks import problems, summary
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


def preview_single(out):
    shape, every = build_single()
    print(f"single colour: outline bridges every {every} mm")
    report("single", shape, 14)
    print(f"{'single':14s} {summary(shape)}")
    fig, ax = plt.subplots(figsize=(8, 8.4))
    _show(ax, shape, INK, f"Single colour\n{summary(shape)}; {THICKNESS} mm thick")
    for p in problems(shape):
        ax.add_patch(geom_patch(p.buffer(0.8), "#e0261b"))
    fig.savefig(os.path.join(out, f"{NAME}_single_preview.png"), dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design", choices=["single"])
    ap.add_argument("--out", default="wreath_output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    preview_single(args.out)


if __name__ == "__main__":
    main()
