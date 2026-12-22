"""3D check model: folded body + 4 motors + wheels + scoop -> body_assembly.stl (+ body_preview.png).
Sharp corners, no holes, motors as plain cylinders: for checking fit, not for cutting.
x = across (0..W), y = lip front face (0) -> rear, z = up from the floor.
"""
import math, os, sys
here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, here); sys.path.insert(0, os.path.join(here, ".."))
from body_pattern import (T, SB, W, L, LIP_H, GROUND, WHEEL_D, OFFSET, MOTOR_D, MOTOR_LEN, ROD_LEN, ROD_D,
                          shaft_z, tab_h, tabs, span)
from folded_model import prism, rect, parts as scoop_parts
from flat_pattern import W as SCOOP_W

WHEEL_W = 26.0          # ASSUMED wheel width
BOSS_OUT = 6.3 - T      # gearbox boss sticking out past the tab

def cyl(y, z, r, x0, x1, n=32):
    return prism([(y + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)],
                 (1, 2), x0, x1)

g, sz = GROUND, GROUND + shaft_z
body = prism(rect(0, W, 0, L), (0, 1), g, g + T)                 # base plate
body += prism(rect(0, W, g, g + LIP_H), (0, 2), 0, T)            # front lip
motors, wheels = [], []
for side, sdir in (("L", 1), ("R", -1)):
    for c in tabs[side]:
        lo, hi = span(c)
        yc, ys = c + SB, c + SB + sdir * OFFSET                  # flat -> folded y (lip outside face is y = 0)
        x_tab, x_in = (0, T) if side == "L" else (W - T, W - T)
        body += prism(rect(lo + SB, hi + SB, g, g + tab_h), (1, 2), x_tab, x_tab + T)
        inward = 1 if side == "L" else -1
        x_face = T if side == "L" else W - T
        a, b = sorted((x_face, x_face + inward * MOTOR_LEN))
        motors += cyl(yc, sz, MOTOR_D / 2, a, b)
        a, b = sorted((x_face + inward * MOTOR_LEN, x_face + inward * (MOTOR_LEN + ROD_LEN)))
        motors += cyl(yc, sz, ROD_D / 2, a, b)
        x_out = 0 if side == "L" else W
        a, b = sorted((x_out - inward * BOSS_OUT, x_out - inward * (BOSS_OUT + WHEEL_W)))
        wheels += cyl(ys, sz, WHEEL_D / 2, a, b, 48)

# scoop: its y runs forward, ours runs backward -> mirror y, centre on the body, flip winding
dx = (W - SCOOP_W) / 2
scoop = [((n[0], -n[1], n[2]), *[(v[0] + dx, -v[1], v[2]) for v in (a, c, b)]) for n, a, b, c in scoop_parts]

# numeric checks the asserts in body_pattern.py don't cover
front_wheel_y = min(c + SB + sdir * OFFSET for side, sdir in (("L", 1), ("R", -1)) for c in tabs[side]) - WHEEL_D / 2
assert front_wheel_y > 2, "front wheels hit the scoop"

if __name__ == "__main__":
    with open(os.path.join(here, "body_assembly.stl"), "w") as f:
        f.write("solid bot\n")
        for n, *vs in body + motors + wheels + scoop:
            f.write(f"facet normal {n[0]} {n[1]} {n[2]}\nouter loop\n")
            f.writelines(f"vertex {v[0]} {v[1]} {v[2]}\n" for v in vs)
            f.write("endloop\nendfacet\n")
        f.write("endsolid bot\n")
    print(f"front wheel {front_wheel_y:.1f} mm behind the scoop")

    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    fig = plt.figure(figsize=(15, 6))
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    for group, col in ((body, "silver"), (motors, "orange"), (wheels, "dimgray"), (scoop, "lightsteelblue")):
        ax.add_collection3d(Poly3DCollection([vs for _, *vs in group], facecolor=col, edgecolor="k", lw=0.1))
    ax.set(xlim=(-60, W + 60), ylim=(-110, L + 10), zlim=(0, 80), xlabel="x", ylabel="y (rear)", zlabel="z", title="3D view")
    ax.set_box_aspect((W + 120, L + 120, 80)); ax.view_init(35, -130)

    # top view of what sits inside the body: footprint (x, y) of every part
    ax = fig.add_subplot(1, 2, 2)
    for group, col in ((wheels, "dimgray"), (motors, "orange")):
        for _, *vs in group:
            ax.fill([v[0] for v in vs], [v[1] for v in vs], color=col, lw=0)
    ax.add_patch(plt.Rectangle((0, 0), W, L, fill=False, lw=1.5))
    for side, sdir in (("L", 1), ("R", -1)):
        for c in tabs[side]:
            ax.axhline(c + SB + sdir * OFFSET, color="r", ls="--", lw=0.8)
    ax.set(aspect="equal", xlim=(-40, W + 40), ylim=(L + 10, -10), xlabel="x mm", ylabel="y mm (front at top)",
           title="top view: bodies offset 14 mm, shafts on the red axle lines")
    plt.tight_layout(); plt.savefig(os.path.join(here, "body_preview.png"), dpi=110)
