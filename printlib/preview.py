"""Matplotlib helpers for preview sheets and samplers."""
from matplotlib.patches import PathPatch
from matplotlib.path import Path

INK = "#2b2b2b"      # colour used for printed plastic in previews
PROBLEM = "#e0261b"  # colour used to highlight printability problems


def geom_patch(g, color=INK):
    """A matplotlib patch for a shapely Polygon / MultiPolygon (holes drawn as holes)."""
    polys = [g] if g.geom_type == "Polygon" else [x for x in getattr(g, "geoms", []) if x.geom_type == "Polygon"]
    verts, codes = [], []
    for poly in polys:
        for ring in [poly.exterior] + list(poly.interiors):
            c = list(ring.coords)
            verts += c
            codes += [Path.MOVETO] + [Path.LINETO] * (len(c) - 2) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), facecolor=color, edgecolor="none")


def draw_shape(ax, shape, title=None, margin=4, fontsize=13):
    """Draw a whole shape filling the axes, titled with its size in mm."""
    ax.add_patch(geom_patch(shape))
    ax.set_xlim(shape.bounds[0] - margin, shape.bounds[2] + margin)
    ax.set_ylim(shape.bounds[1] - margin, shape.bounds[3] + margin)
    ax.set_aspect("equal")
    ax.axis("off")
    if title is not None:
        w = shape.bounds[2] - shape.bounds[0]
        h = shape.bounds[3] - shape.bounds[1]
        ax.set_title(f"{title}  ({w:.0f} x {h:.0f} mm)", fontsize=fontsize)
