"""
printlib - shared tools for flat, printable cut-out designs.

    from printlib import stroke, make_printable, check, to_stl
"""
from .rules import THICKNESS, MIN_MATERIAL, MIN_GAP, MIN_HOLE, PINHOLE_AREA
from .shapes import (pol, stroke, ellipse, mirror, sym, sym_poly, place, rot_copies,
                     hexagon, vesica, arc, smooth)
from .cleanup import make_printable, fill_pinholes, drop_specks, solid_outline
from .checks import pieces, narrow_holes, narrow_gaps, thin_regions, check, report
from .export import to_stl, to_svg
from .preview import geom_patch, draw_shape, INK, PROBLEM
