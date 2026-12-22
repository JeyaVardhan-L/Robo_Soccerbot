"""Flat pattern for the robosoccer body (chassis), 1.5 mm GI sheet.
Base plate + front lip (scoop bolts to it) + 4 motor tabs folded up from the side edges (the L-clamps).
Motors: OG555 / JGB37-555, output shaft 7 mm off the body axis. Opposite motors are turned 180 deg
relative to each other so the SHAFTS share one axis while the BODIES sit 14 mm apart front-to-back;
that lets their 9 mm rear rods pass side by side.
Writes body_pattern.dxf / .svg. Change the numbers and re-run: python3 body_pattern.py
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from flat_pattern import T, setback, write_pattern, HOLE_Z, HOLE_D, HOLE_PITCH

SB = setback(math.pi / 2)        # 1.35 mm per 90 deg bend

# body (outside dims, mm)
W = 180.0                # width over the motor tabs
L = 150.0                # length, front face of lip to rear edge
LIP_H = 60.0             # front lip height, from plate underside
AXLES = (40.0, 120.0)    # wheel axes, measured from the lip's front face
GROUND = 10.0            # plate underside above floor

# wheels / motors
WHEEL_D = 70.0
OFFSET = 7.0             # shaft offset from motor body axis (datasheet "7")
MOTOR_D = 37.0
MOTOR_LEN = 83.0         # gearbox face -> rear end of body (92 incl. rear rod; 23.5 gearbox + 68.5 - 9 rod)
ROD_LEN, ROD_D = 9.0, 11.0
PCD, PCD_HOLE = 31.0, 3.2        # 6x M3 on PCD 31, at +-30, +-90, +-150 deg from the shaft direction
SHAFT_HOLE = 12.5                # clears the 12 mm gearbox boss
TAB_HALF = 22.0                  # tab half-width and margin above the motor axis
RELIEF_D = 4.0

shaft_z = WHEEL_D / 2 - GROUND           # shaft height above plate underside (= 25)
tab_h = shaft_z + TAB_HALF               # tab outside height (= 47)
Wf, Lf = W - 2 * SB, L - SB              # flat plate size
lip_f, tab_f = LIP_H - SB, tab_h - SB    # flat flange lengths
d = lambda z: z - SB                     # height above plate underside -> distance from bend line in flat

# motor body centre (y) per side: left body 7 mm ahead of the shaft, right 7 mm behind
tabs = {side: [a - SB + sgn * OFFSET for a in AXLES] for side, sgn in (("L", -1), ("R", 1))}

# tab span along y; a tab ending within 6 mm of the rear edge runs flush to it instead (no sliver, no relief)
span = lambda c: (c - TAB_HALF, Lf if Lf - (c + TAB_HALF) < 6 else c + TAB_HALF)
outline = [(0, -lip_f), (Wf, -lip_f), (Wf, 0)]
for c in tabs["R"]:
    lo, hi = span(c)
    outline += [(Wf, lo), (Wf + tab_f, lo), (Wf + tab_f, hi), (Wf, hi)]
outline += [(Wf, Lf), (0, Lf)]
for c in reversed(tabs["L"]):
    lo, hi = span(c)
    outline += [(0, hi), (-tab_f, hi), (-tab_f, lo), (0, lo)]
outline += [(0, 0)]
outline = [p for i, p in enumerate(outline) if p != outline[i - 1]]  # drop repeats where a tab is flush

bends = [((0, 0), (Wf, 0))]
holes = [(Wf / 2 + sx * HOLE_PITCH / 2, -d(z - GROUND), HOLE_D) for sx in (-1, 1) for z in HOLE_Z]  # lip, matches scoop
for side, x_edge, out in (("L", 0, -1), ("R", Wf, 1)):
    for c in tabs[side]:
        lo, hi = span(c)
        bends.append(((x_edge, lo), (x_edge, hi)))
        holes += [(x_edge, y, RELIEF_D) for y in (lo, hi) if y != Lf]
        sdir = 1 if side == "L" else -1          # direction body centre -> shaft, along y
        shaft_y = c + sdir * OFFSET
        assert any(abs(shaft_y - (a - SB)) < 1e-9 for a in AXLES), "shaft not on the axle line"
        holes.append((x_edge + out * d(shaft_z), shaft_y, SHAFT_HOLE))
        for ang in (30, 90, 150, 210, 270, 330):
            a = math.radians(ang)
            hy, hz = c + sdir * PCD / 2 * math.cos(a), shaft_z + PCD / 2 * math.sin(a)
            holes.append((x_edge + out * d(hz), hy, PCD_HOLE))

# self-checks
inside = W - 2 * T
rod_gap = inside - 2 * MOTOR_LEN - ROD_LEN       # rod tip to the opposite motor's rear face
assert rod_gap >= 1.5, f"rear rods hit the opposite motor: only {rod_gap:.1f} mm, widen W"
assert 2 * OFFSET - ROD_D > 1, "rear rods touch each other side by side"
assert d(shaft_z - PCD / 2) - PCD_HOLE / 2 > 2.5 * T + 1.5, "lowest motor screw hole too close to the bend"
assert shaft_z - MOTOR_D / 2 - T > 2, "motor body scrapes the base plate"
assert AXLES[1] - AXLES[0] - WHEEL_D >= 5, "front and rear wheels touch"
assert min(HOLE_Z) - GROUND - T - HOLE_D / 2 > 2.5 * T + 1.5, "lip holes too close to the lip bend"
front_motor_y = min(min(tabs["L"]), min(tabs["R"])) - MOTOR_D / 2
assert front_motor_y > 12, "front motors leave no room for the scoop's nuts behind the lip"

area = 0.5 * abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1])))

if __name__ == "__main__":
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    print(f"shaft height {shaft_z + GROUND:.1f} mm above floor, {shaft_z - T:.1f} mm above the plate top")
    print(f"rear rods: {rod_gap:.1f} mm from the opposite motor, {2*OFFSET - ROD_D:.1f} mm apart side by side")
    print(f"blank size: {max(xs) - min(xs):.1f} x {max(ys) - min(ys):.1f} mm")
    print(f"mass approx: {area/100 * T/10 * 7.85:.0f} g")
    write_pattern(os.path.join(os.path.dirname(os.path.abspath(__file__)), "body_pattern"), outline, bends, holes,
                  "Lip and 4 motor tabs 90 deg UP.")
