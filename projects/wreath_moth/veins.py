"""
veins.py - leaf veins for the dense wreath: a midrib cut along each leaf, 1.1 mm wide.

Each vein keeps 70% of the full midrib, pulled back equally from the leaf tip and the leaf
base. Veins are hidden wherever another leaf lies on top. Occlusion is the same in every
clump (a clump's leaves are covered by its own later leaves and by the next clump), so the
pattern repeats evenly round the ring. Short leftover dashes, veins near the moth and veins
that would leave a too-thin spot are dropped, the same way in every clump.
"""
import math

from shapely import affinity
from shapely.ops import unary_union

from printlib import make_printable, stroke
from checks import problems
from wreath import N_CLUMPS, R_IN, R_OUT, clump_template, dense_wreath, holly_leaf, place

VEIN_W = 1.1          # mm at final size (draft 2's vein width; above the 1.0 mm cut minimum)
VEIN_FRAC = 0.7       # share of the full midrib kept
TIP_SHARE = 0.5       # share of the removed length taken off the tip end (the rest off the base)
MIN_VEIN_LEN = 8.0    # mm; shorter visible fragments are dropped (short dashes read as clutter)
MOTH_CLEARANCE = 3.5  # mm; whole veins this close to the moth are left out


def leaf_veins(k, n=N_CLUMPS):
    """Visible vein cuts at scale k, clump by clump in the same order every time."""
    tmpl = clump_template()
    rm = (R_OUT + R_IN) / 2
    clumps = []
    for i in range(n):
        th = i * 2 * math.pi / n
        cx, cy = rm * math.cos(th), rm * math.sin(th)
        base = math.degrees(th) + 90
        row = []
        for fan, L, W in tmpl:
            leaf = place(holly_leaf(L, W), cx, cy, base + fan)
            full = (L - 4.0) - 2.2
            cut = (1 - VEIN_FRAC) * full
            x1 = L - 4.0 - TIP_SHARE * cut
            x0 = x1 - VEIN_FRAC * full
            row.append((leaf, place(stroke([(x0, 0), (x1, 0)], VEIN_W / k), cx, cy, base + fan)))
        clumps.append(row)
    veins = []
    for i in range(n):
        nxt = unary_union([lf for lf, _ in clumps[(i + 1) % n]])
        for j, (leaf, vein) in enumerate(clumps[i]):
            over = unary_union([nxt] + [lf for lf, _ in clumps[i][j + 1:]])
            vis = vein.difference(over.buffer(0.5 / k))
            for p in getattr(vis, "geoms", [vis]):
                if p.area / (VEIN_W / k) * k >= min(MIN_VEIN_LEN, 0.7 * VEIN_FRAC * 14.0 * k):
                    veins.append(p)
    return [affinity.scale(v, k, k, origin=(0, 0)) for v in veins]


def veined_wreath(k, keep_clear=None):
    """The dense wreath with veins cut. Veins touching `keep_clear` are left out; any vein
    that leaves a flagged spot is dropped in every clump alike (matched by its position in
    the clump), so the pattern stays even round the ring."""
    w = dense_wreath(k)
    vs = leaf_veins(k)
    if keep_clear is not None:
        vs = [v for v in vs if v.distance(keep_clear) > 0]
    per = len(vs) // N_CLUMPS if len(vs) % N_CLUMPS == 0 else None
    for _ in range(4):
        cut = w.difference(make_printable(w, unary_union(vs).intersection(w)))
        probs = problems(cut)
        if not probs:
            return cut
        bad = {i for i, v in enumerate(vs) for p in probs if v.distance(p) < 1.0}
        if per:
            bad = {i for i in range(len(vs)) if any((i - b) % per == 0 for b in bad)}
        vs = [v for i, v in enumerate(vs) if i not in bad]
    return cut
