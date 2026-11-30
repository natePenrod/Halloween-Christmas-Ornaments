"""
checks.py - printability checks used while designing the wreath and moth.

problems(shape) gathers the spots that would print badly:
  * thin bridges - plastic under 1.2 mm wide joined to the body at both ends (a thin wedge
    tip is fine, a thin strip holding two parts together is not)
  * narrow gaps  - cut gaps under 1.0 mm between neighbouring features (printlib)
  * narrow holes - enclosed cut-outs under 1.0 mm wide that would fill in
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


def problems(shape):
    """All flagged spots (empty list = prints cleanly)."""
    gaps = narrow_gaps(shape)
    found = [thin_bridges(shape), unary_union(gaps) if gaps else Polygon(), narrow_holes(shape)]
    return [g for g in found if not g.is_empty]


def summary(shape):
    """One-line description: size, piece count and whether anything is flagged."""
    b = shape.bounds
    n = pieces(shape)
    txt = f"{b[2] - b[0]:.0f} x {b[3] - b[1]:.0f} mm"
    txt += f"; {n} pieces!" if n > 1 else "; one piece"
    txt += "; flagged spots in red" if problems(shape) else "; no printability flags"
    return txt
