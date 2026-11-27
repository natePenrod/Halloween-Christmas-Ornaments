"""
Printing rules shared by every design. These come from test prints on a QIDI X-Max 3
with a 0.4 mm nozzle (PETG, also fine in PLA/ABS). Change them here and every project
that uses printlib follows.
"""

THICKNESS = 1.5      # mm, default plate thickness for flat cut-out ornaments (springy, hangs flat)
MIN_MATERIAL = 1.2   # mm, narrowest strip of plastic allowed (three nozzle widths)
MIN_GAP = 1.0        # mm, narrowest cut gap between neighbouring features before they blur / fill in
MIN_HOLE = 0.9       # mm, hole slivers narrower than this are trimmed by make_printable (they'd bridge shut)
PINHOLE_AREA = 0.3   # mm^2, holes smaller than this are filled solid
