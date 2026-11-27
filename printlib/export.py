"""Export a 2D design: watertight STL extrusion and SVG outline (both in millimetres)."""
import numpy as np
import trimesh
import manifold3d as mf


def to_stl(shape, path, t):
    """Extrude a single polygon to thickness t and save as STL. manifold3d gives a
    guaranteed watertight mesh (earcut-based extrusion can leave seams)."""
    loops = [np.array(shape.exterior.coords[:-1])] + [np.array(r.coords[:-1]) for r in shape.interiors]
    m = mf.CrossSection(loops, mf.FillRule.EvenOdd).extrude(t).to_mesh()
    mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts)
    mesh.export(path)
    return mesh


def to_svg(shape, path):
    """Save the outline as an SVG sized in mm (for Inkscape, SolidWorks, laser cutters...)."""
    minx, miny, maxx, maxy = shape.bounds
    w, h = maxx - minx, maxy - miny

    def ring_d(coords):
        pts = [(x - minx, maxy - y) for x, y in coords]
        return "M " + " L ".join(f"{x:.3f},{y:.3f}" for x, y in pts) + " Z"

    d = " ".join([ring_d(shape.exterior.coords)] + [ring_d(r.coords) for r in shape.interiors])
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}mm" height="{h:.3f}mm" '
                f'viewBox="0 0 {w:.3f} {h:.3f}">\n'
                f'  <path d="{d}" fill="black" fill-rule="evenodd"/>\n</svg>\n')
