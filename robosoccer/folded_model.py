"""Folded 3D model of the scoop (slide version) -> folded_model.stl (+ folded_preview.png).
Same numbers as flat_pattern.py. Sharp corners (no bend radius) and no screw holes: for checking fit, not for cutting.
x = across the bot, y = back(0) -> front, z = up. Back plate outside face at y = 0.
"""
import math, os
import numpy as np
from flat_pattern import T, W, PLATE_H, DEPTH, ARM, SLOPE

def prism(poly2d, axes, lo, hi):
    """Extrude a convex 2D polygon. axes = (i, j) for poly coords, extrusion along the remaining axis from lo to hi."""
    k = 3 - sum(axes)
    def pt(p, e):
        v = [0.0] * 3; v[axes[0]], v[axes[1]], v[k] = p[0], p[1], e; return np.array(v)
    bot = [pt(p, lo) for p in poly2d]; top = [pt(p, hi) for p in poly2d]
    n = len(poly2d)
    tris = [(bot[0], bot[i], bot[i + 1]) for i in range(1, n - 1)]
    tris += [(top[0], top[i], top[i + 1]) for i in range(1, n - 1)]
    for i in range(n):
        j = (i + 1) % n
        tris += [(bot[i], bot[j], top[j]), (bot[i], top[j], top[i])]
    c = np.mean(bot + top, axis=0)
    out = []
    for a, b, d in tris:  # orient every face outward (works because the solid is convex)
        nrm = np.cross(b - a, d - a)
        if np.dot(nrm, a - c) < 0: b, d, nrm = d, b, -nrm
        out.append((nrm / np.linalg.norm(nrm), a, b, d))
    return out

rect = lambda u0, u1, v0, v1: [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
under = lambda y: PLATE_H - y * math.tan(SLOPE) - T / math.cos(SLOPE)   # z of the ramp's underside
yf = DEPTH - T / math.sin(SLOPE)                                         # where the underside meets the floor
ramp = [(0, PLATE_H), (DEPTH, 0), (yf, 0), (T, under(T))]                # (y, z) section of the slide
wall = [(T, 0), (T, under(T)), (yf, 0)]                                  # triangle closing the side, under the ramp

parts = prism(rect(0, W, 0, PLATE_H), (0, 2), 0, T)              # back plate
for x0 in (0, W - ARM):
    parts += prism(ramp, (1, 2), x0, x0 + ARM)                    # ramp / slide
for x0 in (0, ARM - T, W - ARM, W - T):
    parts += prism(wall, (1, 2), x0, x0 + T)                      # side walls

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "folded_model.stl"), "w") as f:
        f.write("solid scoop\n")
        for n, *vs in parts:
            f.write(f"facet normal {n[0]} {n[1]} {n[2]}\nouter loop\n")
            f.writelines(f"vertex {v[0]} {v[1]} {v[2]}\n" for v in vs)
            f.write("endloop\nendfacet\n")
        f.write("endsolid scoop\n")
    print(f"{len(parts)} triangles written")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(12, 5))
    for i, (el, az) in enumerate([(25, -60), (20, 60)]):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection([vs for _, *vs in parts], facecolor="silver", edgecolor="k", lw=0.2))
        ax.set(xlim=(0, W), ylim=(0, DEPTH), zlim=(0, PLATE_H), xlabel="x mm", ylabel="y mm (front)", zlabel="z mm")
        ax.set_box_aspect((W, DEPTH, PLATE_H)); ax.view_init(el, az)
    plt.tight_layout(); plt.savefig(os.path.join(here, "folded_preview.png"), dpi=110)
