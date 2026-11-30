"""
moth.py - the large death's-head hawkmoth for the dense wreath (an original design).

Wings: draft 2's outlines, smoothed and without markings (the outline round the moth in
the single-colour layout does the work the markings used to).
Body: skull thorax with the wide-grin face (from draft 2), head, antennae, and an abdomen
with four stripes.

Shapes are in sketch units and scaled by `s`; cut and strip widths stay fixed in mm.
"""
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from printlib import drop_specks, make_printable, smooth, stroke, sym
import wreath_moth as wm
from wreath import K

SINGLE_SCALE = 1.2 * K         # moth on the single-colour wreath


def S(pts, s):
    return [(x * s, y * s) for x, y in pts]


def wings():
    """Right-hand front and rear wings (sketch units): draft 2's outlines, smoothed."""
    return smooth(Polygon(wm.FOREWING)), smooth(Polygon(wm.HINDWING))


# ------------------------------------------------------------------ body
def wide_face(s):
    """Wide grin; features scale with the moth, grin strips stay 1.3 mm."""
    eyes = [wm._brow_eye(x * s, 0.8 * s, 2.35 * s, 2.2 * s, 1.9 * s, 3.0 * s) for x in (-2.8, 2.8)]
    nose = Polygon(S([(-0.9, -1.5), (0.9, -1.5), (0, -2.9)], s))
    mouth = wm._grin(9.4 * s, 2.0 * s, -4.4 * s, 1.5 * min(s, 1.6), 4)
    return unary_union(eyes + [nose, mouth])


ABDOMEN = [(0, -6.5), (5.2, -7.5), (5.9, -14), (5.1, -22), (3.1, -29), (0, -32.5)]   # right half
STRIPES_Y = (-11.0, -15.4, -19.8, -24.2)


def abdomen_and_stripes(s):
    """The abdomen with its stripes cut, and the stripe shapes."""
    abdomen = sym(Polygon(S(ABDOMEN, s)))
    stripes = sym(unary_union([box(0.8, y * s - 0.6, 4.5 * s, y * s + 0.6) for y in STRIPES_Y]))
    return abdomen.difference(make_printable(abdomen, stripes)), stripes


def moth(s=SINGLE_SCALE):
    """The whole moth at scale s, as one shape with its cut-outs."""
    fw_r, hw_r = wings()
    fw = affinity.scale(fw_r, s, s, origin=(0, 0))
    hw = affinity.scale(hw_r, s, s, origin=(0, 0))
    # a 1.2 mm line round the front wing separates it from the rear wing (not near the body)
    fw_line = fw.buffer(1.2).difference(fw).difference(box(0, -6 * s, 10.5 * s, 8 * s))
    wings_r = unary_union([hw.difference(fw_line), fw])

    thorax = affinity.scale(wm.skull_thorax(), s, s, origin=(0, 0))
    head = affinity.scale(Point(0, 8.9 * s).buffer(1, quad_segs=24), 4.8 * s, 3.2 * s, origin=(0, 8.9 * s))
    antenna = stroke(S([(1.6, 11.2), (3.4, 15.0), (5.6, 18.4)], s), 1.6).union(
        Point(5.8 * s, 18.8 * s).buffer(1.05 * s ** 0.7))
    abdomen, stripes = abdomen_and_stripes(s)
    body = unary_union([head, sym(antenna), abdomen])
    skull = thorax.difference(make_printable(thorax, wide_face(s)))
    under = thorax.buffer(-0.5)
    m = unary_union([sym(wings_r).difference(under), body.difference(under), skull])
    # fill sub-1 mm notches where the wing roots meet the body
    m = unary_union([m, m.buffer(0.5, quad_segs=8).buffer(-0.5, quad_segs=8).difference(m)
                     .intersection(box(-14 * s, -8 * s, 14 * s, 8 * s))]).buffer(0)
    return drop_specks(m)
