"""
layout.py - put the moth on the wreath, for one-colour and two-colour printing.

Single colour: one 1.5 mm plate. With no wing markings the moth would merge into the
leaves, so a 1.2 mm cut outlines it wherever it crosses the wreath, broken by short
bridges that hold the moth on.

Two colour (one filament change): a green base, 1.5 mm, made of the wreath plus the moth's
filled silhouette, then a black moth 0.8 mm tall printed on top. Every layer is one colour,
so the printer needs only one pause to swap filament. The moth's face, stripes and wing line
are open in the black layer, so the green shows through them.
"""
from shapely.ops import unary_union

from printlib import drop_specks, solid_outline
import wreath_moth as wm
from checks import problems
from moth import SINGLE_SCALE, TWO_SCALE, moth
from veins import MOTH_CLEARANCE, veined_wreath
from wreath import K, LOOP_R

OUTLINE_GAP = 1.2
BRIDGE_W = 3.0
BRIDGE_SPACINGS = (24.0, 23.0, 25.0, 22.0, 26.0, 23.5, 24.5, 22.5, 25.5)   # mm, tried in order
BASE_T, TOP_T = 1.5, 0.8    # two-colour layer heights (mm)


def single_colour(m, w, bridge_every, gap=OUTLINE_GAP, bridge_w=BRIDGE_W):
    """Wreath w and moth m as one piece, with a bridged outline round the moth."""
    sil = solid_outline(m)
    w = w.difference(sil)
    line = sil.buffer(gap).difference(sil)
    ext = max(getattr(sil, "geoms", [sil]), key=lambda p: p.area).exterior
    n = int(ext.length / bridge_every)
    bridges = unary_union([ext.interpolate(i / n, normalized=True).buffer(bridge_w / 2 + gap)
                           for i in range(n)])
    w = w.difference(line.difference(bridges))
    out = unary_union([w, m, wm.hanging_loop(LOOP_R)]).buffer(0)
    parts = sorted(getattr(out, "geoms", [out]), key=lambda g: -g.area)
    if len(parts) > 1:                     # drop leaf slivers the outline cut free
        out = unary_union([p for p in parts if p.area > 25])
    # fill sub-1 mm notches where the wing edge meets the leaves (only close to the moth)
    ring = sil.buffer(3).difference(sil.buffer(-0.01))
    notches = out.buffer(0.5, quad_segs=8).buffer(-0.5, quad_segs=8).difference(out).intersection(ring)
    return wm.fill_pinholes(drop_specks(unary_union([out, notches]).buffer(0)))


def build_single():
    """The single-colour plate. Tries bridge spacings until nothing is flagged, otherwise
    returns the one with the fewest flagged spots. Returns (shape, bridge spacing used)."""
    m = moth(SINGLE_SCALE)
    w = veined_wreath(K, keep_clear=solid_outline(m).buffer(MOTH_CLEARANCE))
    tried = []
    for every in BRIDGE_SPACINGS:
        shape = single_colour(m, w, every)
        n = len(problems(shape)) + 100 * (shape.geom_type != "Polygon")
        if n == 0:
            return shape, every
        tried.append((n, every, shape))
    n, every, shape = min(tried, key=lambda t: t[0])
    return shape, every


def build_two():
    """The two-colour layers: (green base, black moth top), both one piece."""
    m = moth(TWO_SCALE)
    sil = solid_outline(m)
    w = veined_wreath(K, keep_clear=sil.buffer(MOTH_CLEARANCE))
    base = unary_union([w, wm.hanging_loop(LOOP_R), sil]).buffer(0)
    # fill narrow notches where the moth's silhouette meets the wreath's edge
    for r in (0.8, 1.0, 1.2):
        if not problems(base):
            break
        closed = base.buffer(r, quad_segs=8).buffer(-r, quad_segs=8)
        base = unary_union([base, closed.difference(base).intersection(sil.buffer(3.0))]).buffer(0)
    return base, m
