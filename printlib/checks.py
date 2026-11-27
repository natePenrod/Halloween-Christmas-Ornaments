"""Printability checks: is it one piece, are there gaps that will close up, is anything too thin."""
from shapely.geometry import Polygon

from .rules import MIN_GAP


def pieces(shape):
    """How many separate parts the shape is in (must be 1 to print as one piece)."""
    return 1 if shape.geom_type == "Polygon" else len(shape.geoms)


def narrow_holes(shape, min_w=1.2):
    """Enclosed holes with no spot at least min_w wide - they will bridge shut when printed."""
    return [r for r in shape.interiors if Polygon(r).buffer(-min_w / 2).is_empty]


def narrow_gaps(shape, window=None, min_gap=MIN_GAP, min_area=0.6):
    """Gaps between neighbouring features narrower than min_gap (open or enclosed). Tiny
    wedges where a branch leaves a stem always close to a point, so pieces under min_area
    are ignored. Optionally restricted to `window`."""
    g = min_gap / 2
    closed = shape.buffer(g, quad_segs=8).buffer(-g, quad_segs=8)
    gaps = closed.difference(shape)
    if window is not None:
        gaps = gaps.intersection(window)
    parts = [gaps] if gaps.geom_type == "Polygon" else list(getattr(gaps, "geoms", []))
    return [x for x in parts if x.geom_type == "Polygon" and x.area > min_area]


def thin_regions(shape, window=None, min_material=1.2, min_area=0.35):
    """Plastic narrower than min_material. Sharp inside corners also show up in an opening
    test but print fine, so only pieces bigger than a corner sliver count."""
    r = min_material / 2
    opened = shape.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)
    thin = shape.difference(opened)
    if window is not None:
        thin = thin.intersection(window)
    parts = [thin] if thin.geom_type == "Polygon" else list(getattr(thin, "geoms", []))
    return [g for g in parts if g.area > min_area]


def check(shape, min_hole_w=1.2):
    """List of human-readable problems (empty list = OK)."""
    notes = []
    if shape.geom_type != "Polygon":
        notes.append(f"NOT ONE PIECE: {len(shape.geoms)} separate islands")
        return notes
    narrow = 0
    for ring in shape.interiors:
        hole = Polygon(ring)
        if hole.buffer(-min_hole_w / 2).is_empty:
            narrow += 1
    if narrow:
        notes.append(f"{narrow} enclosed gap(s) narrower than {min_hole_w} mm (may bridge shut)")
    # strands thinner than ~1.4 mm show up as material lost by an opening operation
    thin = shape.difference(shape.buffer(-0.7).buffer(0.7))
    if thin.area > 2.0:
        notes.append(f"~{thin.area:.1f} mm^2 of features under 1.4 mm wide (mostly corners/tips)")
    return notes


def report(name, shape, width=8):
    """Print size, piece count and narrow-gap count; return the piece count."""
    n = pieces(shape)
    narrow = 0
    if shape.geom_type == "Polygon":
        narrow = sum(1 for r in shape.interiors if Polygon(r).buffer(-0.5).is_empty)
    w = shape.bounds[2] - shape.bounds[0]
    h = shape.bounds[3] - shape.bounds[1]
    print(f"{name:{width}s} {w:5.1f} x {h:5.1f} mm  pieces={n}  gaps<1mm={narrow}")
    return n
