"""
Make a design printable: widen plastic that is too thin, trim hole slivers, fill pinholes,
and strip the zero-size specks left where cut lines meet.
"""
from shapely.geometry import Polygon
from shapely.ops import unary_union

from .rules import MIN_MATERIAL, MIN_HOLE, PINHOLE_AREA


def _contacts(piece, solid):
    """Number of separate places where a thin piece joins the solid material."""
    touch = piece.buffer(0.08, quad_segs=4).intersection(solid)
    return len(getattr(touch, "geoms", [touch])) if not touch.is_empty else 0


def make_printable(region, holes, min_material=MIN_MATERIAL, min_hole=MIN_HOLE):
    """Return `holes` (cut-outs inside `region`) adjusted so the design prints.

    Wedge vs. bridge: a thin piece of plastic joined to the rest at TWO or more places is a
    bridge or a narrow margin (between two holes, or between a hole and the region's edge);
    the holes are pulled back to widen it to min_material. A thin piece joined at ONE place
    is just the tip of a wedge (like the notch between tree tiers). Every wedge narrows to a
    point and prints as a slightly rounded tip, and widening it would only chew into the
    design, so it is left alone. Finally, hole slivers narrower than min_hole are trimmed.

    Stencil rule (for the designer, not enforced here): anything fully enclosed by a cut
    falls out, so detail inside a hole needs a bridge of plastic touching its edge.
    """
    r = min_material / 2
    holes = holes.intersection(region)
    mat = region.difference(holes)
    opened = mat.buffer(-r, quad_segs=8).buffer(r, quad_segs=8)
    thin = mat.difference(opened)
    strips = [g for g in getattr(thin, "geoms", [thin])
              if g.area > 0.2 and _contacts(g, opened) != 1]
    if strips:
        holes = holes.difference(unary_union(strips).buffer(r * 0.9, quad_segs=8))
    h = min_hole / 2
    return holes.buffer(-h, quad_segs=8).buffer(h, quad_segs=8)


def fill_pinholes(shape, min_area=PINHOLE_AREA, small_area=0.0, min_width=1.0):
    """Fill holes that would close up on the printer anyway: holes under min_area, and
    (if small_area > 0) holes under small_area that are also narrower than min_width,
    e.g. a pocket where a wing tip meets a leaf. Non-polygons are returned unchanged."""
    if shape.geom_type != "Polygon":
        return shape
    keep = []
    for r in shape.interiors:
        h = Polygon(r)
        if h.area < min_area or (h.area < small_area and h.buffer(-min_width / 2).is_empty):
            continue
        keep.append(r)
    return Polygon(shape.exterior, keep)


def drop_specks(g, min_area=0.5):
    """Remove zero-size slivers (separate pieces under min_area) left where cut lines meet."""
    if g.geom_type == "Polygon":
        return g
    return unary_union([p for p in g.geoms if p.area >= min_area])


def solid_outline(g):
    """The outer silhouette of a shape with its holes filled."""
    polys = [g] if g.geom_type == "Polygon" else list(g.geoms)
    return unary_union([Polygon(p.exterior) for p in polys])
