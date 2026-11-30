# Holly wreath with death's-head hawkmoth

`wreath_moth.py` is draft 2: a thin wreath with the moth in the centre or at the bottom.

The rest of this folder is draft 3. It has a dense holly ring about 196 mm across and a large moth spread over it. Two versions are built from it:

- **Single colour:** one 1.5 mm plate. A 1.2 mm cut outlines the moth where it crosses the leaves, and bridges about every 23 mm hold it on.
- **Two colour:** one print with one filament change. A green base 1.5 mm thick is made of the wreath plus the moth's filled silhouette. A black moth 0.8 mm tall prints on top of it.

## Files

| File | What it does |
|---|---|
| `wreath.py` | Makes the dense ring: 14 identical leaf clumps, evenly spaced, with a light clean-up pass. |
| `veins.py` | Cuts leaf veins 1.1 mm wide. They keep 70% of the full length and stay clear of the moth. |
| `moth.py` | Makes the moth. It starts from the wing curves in `assets/wing_curves.json` (editable Bezier points) and shapes them. |
| `layout.py` | Puts the moth on the wreath for the single-colour and two-colour versions. |
| `checks.py` | Runs the printability checks, including the floating-piece check (see below). |
| `build.py` | Writes the STL, SVG and preview files. |

## Building

From this folder, with `printlib` installed (`pip install -e .` from the repository root):

```
python build.py single --out wreath_output
python build.py two --out wreath_output
```

Each design is checked first. The build stops if anything is flagged.

## Two-colour printing

1. Slice `wreath_moth_two_colour_combined.stl`.
2. Add a pause or filament change at the first layer above 1.5 mm. With 0.2 mm layers, that is the 1.7 mm layer.
3. Print the base in green.
4. At the pause, swap to black and purge.
5. Resume. The moth's face, stripes and wing line are left open in the black, so the green shows through them.

The `_base_green` and `_moth_black` STLs are the same two parts, for slicers that assign colour by body. They can also be printed separately and glued together.

## The floating-piece check

Slicers drop plastic thinner than about one line width. When a blob hangs off the body by a neck that thin, the slicer cuts it loose. Test print 1 lost a wing-tip blob this way.

`checks.floating_pieces` catches this. It thins the shape at the widths a slicer drops, from 0.4 to 1.2 mm, and flags any part that comes away from the body.
