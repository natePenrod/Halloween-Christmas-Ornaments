"""
checks.py - printability checks used while designing the wreath and moth.

problems(shape) gathers the spots that would print badly:
  * thin bridges - plastic under 1.2 mm wide joined to the body at both ends (a thin wedge
    tip is fine, a thin strip holding two parts together is not)
  * narrow gaps  - cut gaps under 1.0 mm between neighbouring features (printlib)
  * narrow holes - enclosed cut-outs under 1.0 mm wide that would fill in
  * floating pieces - parts the slicer would cut loose, see floating_pieces()
"""
from shapely.geometry import Polygon
from shapely.ops import unary_union

from printlib import narrow_gaps, pieces
from printlib.rules import MIN_GAP, MIN_MATERIAL


def thin_bridges(shape, min_w=MIN_MATERIAL):
    """Plastic thinner than min_w that joins the body in 2+ places (wedge tips excluded)."""
    opened = shape.buffer(-min_w / 2, join_style=1).buffer(min_w / 2, join_style=1)
    thin = shape.difference(opened)
    bad = []
    for p in getattr(thin, "geoms", [thin]):
        if p.area < 0.05:
            continue
        touch = p.buffer(0.08).intersection(opened)
        if not touch.is_empty and len(getattr(touch, "geoms", [touch])) >= 2:
            bad.append(p)
    return unary_union(bad) if bad else Polygon()


def narrow_holes(shape, min_gap=MIN_GAP):
    """Enclosed cut-outs narrower than min_gap (they would fill in)."""
    bad = [Polygon(h) for p in getattr(shape, "geoms", [shape]) for h in p.interiors
           if Polygon(h).buffer(-min_gap / 2).is_empty]
    return unary_union(bad) if bad else Polygon()


# Slicers drop plastic thinner than a line width or two. Where a larger blob hangs off the
# body by a neck that thin, the slicer cuts the blob loose and it prints as a separate
# piece (test print 1: a wing-tip blob on a ~0.5 mm neck). Thinning the shape at these
# half-widths (0.4 - 1.2 mm necks) and looking for parts that come away finds them.
SLICER_RADII = (0.2, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6)


def floating_pieces(shape, radii=SLICER_RADII, min_area=0.05):
    """Parts that separate from the main body when necks under 2*r wide are removed."""
    bad = []
    for r in radii:
        o = shape.buffer(-r, join_style=1).buffer(r, join_style=1)
        parts = sorted(getattr(o, "geoms", [o]), key=lambda g: -g.area)
        bad += [p for p in parts[1:] if p.area > min_area]
    return bad


def problems(shape):
    """All flagged spots (empty list = prints cleanly)."""
    gaps = narrow_gaps(shape)
    found = [thin_bridges(shape), unary_union(gaps) if gaps else Polygon(), narrow_holes(shape)]
    return [g for g in found if not g.is_empty] + floating_pieces(shape)


def summary(shape):
    """One-line description: size, piece count and whether anything is flagged."""
    b = shape.bounds
    n = pieces(shape)
    txt = f"{b[2] - b[0]:.0f} x {b[3] - b[1]:.0f} mm"
    txt += f"; {n} pieces!" if n > 1 else "; one piece"
    txt += "; flagged spots in red" if problems(shape) else "; no printability flags"
    return txt
