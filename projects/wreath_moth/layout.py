"""
layout.py - put the moth on the wreath.

Single colour: one 1.5 mm plate. With no wing markings the moth would merge into the
leaves, so a 1.2 mm cut outlines it wherever it crosses the wreath, broken by short
bridges that hold the moth on.
"""
from shapely.ops import unary_union

from printlib import drop_specks, solid_outline
import wreath_moth as wm
from moth import SINGLE_SCALE, moth
from wreath import K, LOOP_R, dense_wreath

OUTLINE_GAP = 1.2
BRIDGE_W = 3.0
BRIDGE_EVERY = 23.0          # mm between the bridges that hold the moth on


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
    """The single-colour plate. Returns (shape, bridge spacing used)."""
    m = moth(SINGLE_SCALE)
    w = dense_wreath(K)
    return single_colour(m, w, BRIDGE_EVERY), BRIDGE_EVERY
