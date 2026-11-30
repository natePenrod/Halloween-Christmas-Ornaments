"""
build.py - preview the dense holly wreath.

    python build.py wreath --out wreath_output

Draws the ring and reports its size, piece count and any flagged spots (thin bridges,
narrow gaps or holes). Output: a preview PNG.
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from printlib import geom_patch, report
from checks import problems, summary
from wreath import dense_wreath

INK = "#1d1d1d"
NAME = "wreath_moth"


def preview_wreath(out):
    shape = dense_wreath()
    report("wreath", shape, 14)
    print(f"{'wreath':14s} {summary(shape)}")
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.add_patch(geom_patch(shape, INK))
    for p in problems(shape):
        ax.add_patch(geom_patch(p.buffer(0.8), "#e0261b"))
    b = shape.bounds
    ax.set_xlim(b[0] - 3, b[2] + 3)
    ax.set_ylim(b[1] - 3, b[3] + 3)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"Dense wreath: 14 even clumps\n{summary(shape)}", fontsize=13)
    fig.savefig(os.path.join(out, f"{NAME}_wreath_preview.png"), dpi=110, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design", choices=["wreath"])
    ap.add_argument("--out", default="wreath_output")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    preview_wreath(args.out)


if __name__ == "__main__":
    main()
