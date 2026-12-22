"""Flat pattern for the robosoccer front scoop (slide version), 1.5 mm GI sheet.
Back plate stands vertical; from its TOP edge each arm folds forward and down as a ramp (slide)
to the floor; triangular side walls fold down from the ramp edges to close the sides.
Writes flat_pattern.dxf (laser shop / CAD) and flat_pattern.svg (print 1:1 as a template).
Change the numbers below and re-run: python3 flat_pattern.py
"""
import math, os

T, R, K = 1.5, 1.5, 0.4               # thickness, inside bend radius, k-factor (GI, hand/vice bend)

W = 280.0            # overall width (outside)
PLATE_H = 60.0       # back plate height = ramp height at the back (outside)
DEPTH = 100.0        # ramp reach front-to-back, measured on the floor (outside)
ARM = 90.0           # ramp width -> 100 mm notch for the 70 mm ball (min ~97, or inner walls overlap flat)
GAP = 2.0            # slot between back plate and wall flaps so they don't fight during bending
RELIEF_D = 4.0       # bend relief hole dia at the 4 corners where bends meet
HOLE_D = 5.5         # M5 clearance
HOLE_PITCH = 60.0    # horizontal spacing of the 4 mounting holes (centred in the notch)
HOLE_Z = (25.0, 45.0)  # mounting hole heights above the floor: must match the body's front lip (body/body_pattern.py)

SLOPE = math.atan2(PLATE_H, DEPTH)            # ramp angle to the floor (~31 deg)
FOLD = math.pi - (math.pi / 2 - SLOPE)        # plate->ramp bend angle (~121 deg, leaves ~59 deg inside)
def setback(theta):                            # subtract from each outside leg next to a bend of angle theta
    return math.tan(theta / 2) * (R + T) - theta * (R + K * T) / 2

ph = PLATE_H - setback(FOLD)                            # flat plate height
lr = math.hypot(PLATE_H, DEPTH) - setback(FOLD)         # flat ramp length
hf = lr - GAP                                           # edge each side wall hangs from
a, b = hf * math.sin(SLOPE), hf * math.cos(SLOPE)       # wall legs: back (vertical) and floor
along = a * a / hf                                      # wall apex position from the back end
out = a * b / hf - setback(math.pi / 2)                 # wall apex distance from the fold line
xl, xr = ARM, W - ARM

outline = [
    (0, -ph), (W, -ph), (W, 0), (W, GAP), (W + out, GAP + along), (W, lr),
    (xr, lr), (xr - out, GAP + along), (xr, GAP), (xr, 0), (xl, 0), (xl, GAP),
    (xl + out, GAP + along), (xl, lr), (0, lr), (-out, GAP + along), (0, GAP),
]
bends = [((0, 0), (xl, 0)), ((xr, 0), (W, 0))] + [((x, GAP), (x, lr)) for x in (0, xl, xr, W)]
mount = [(W / 2 + sx * HOLE_PITCH / 2, y, HOLE_D) for sx in (-1, 1) for y in (z - ph for z in HOLE_Z)]
holes = mount + [(x, GAP / 2, RELIEF_D) for x in (0, xl, xr, W)]

# self-checks
assert (xr - out) - (xl + out) > 1, "inner wall flaps overlap in the notch: make ARM smaller"
assert ph - max(HOLE_Z) - HOLE_D / 2 > 2.5 * T + R, "mounting holes too close to the bend"
assert min(HOLE_Z) >= 2 * HOLE_D, "mounting holes too close to the bottom edge (tear-out)"
assert (xr - xl) / 2 - HOLE_PITCH / 2 > 12, "no spanner room between holes and inner walls"
area = 0.5 * abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1])))
area -= sum(math.pi * (h[2] / 2) ** 2 for h in mount)

def write_pattern(base, outline, bends, holes, note):
    """Write base.dxf (CUT + BEND layers) and base.svg (1:1 print template, 10 mm margin)."""
    line = lambda p, q, layer: f"0\nLINE\n8\n{layer}\n10\n{p[0]}\n20\n{p[1]}\n11\n{q[0]}\n21\n{q[1]}\n"
    dxf = "0\nSECTION\n2\nENTITIES\n"
    dxf += "".join(line(p, q, "CUT") for p, q in zip(outline, outline[1:] + outline[:1]))
    dxf += "".join(line(p, q, "BEND") for p, q in bends)
    dxf += "".join(f"0\nCIRCLE\n8\nCUT\n10\n{x}\n20\n{y}\n40\n{dia/2}\n" for x, y, dia in holes)
    open(base + ".dxf", "w").write(dxf + "0\nENDSEC\n0\nEOF\n")
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    x0, y0 = min(xs) - 10, max(ys) + 10
    vw, vh = max(xs) - min(xs) + 20, max(ys) - min(ys) + 30
    P = lambda p: (p[0] - x0, y0 + 10 - p[1])
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.1f}mm" height="{vh:.1f}mm" viewBox="0 0 {vw:.1f} {vh:.1f}">',
           f'<polygon points="{" ".join("%.2f,%.2f" % P(p) for p in outline)}" fill="none" stroke="black" stroke-width="0.3"/>']
    svg += ['<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="red" stroke-width="0.3" stroke-dasharray="3,2"/>' % (*P(p), *P(q))
            for p, q in bends]
    svg += ['<circle cx="%.2f" cy="%.2f" r="%s" fill="none" stroke="black" stroke-width="0.3"/>' % (*P((x, y)), dia / 2)
            for x, y, dia in holes]
    svg += [f'<text x="5" y="6" font-size="4">BLACK = cut. RED = bend, all toward the same face. {note} Print at 100%.</text>', "</svg>"]
    open(base + ".svg", "w").write("\n".join(svg))

if __name__ == "__main__":
    print(f"ramp angle {math.degrees(SLOPE):.1f} deg; plate->ramp fold leaves {180 - math.degrees(FOLD):.1f} deg inside")
    print(f"flat: plate {ph:.1f} mm, ramp {lr:.1f} mm, wall flap {out:.1f} mm out at {GAP + along:.1f} mm")
    print(f"blank size: {W + 2*out:.1f} x {ph + lr:.1f} mm, notch {xr-xl:.0f} mm")
    print(f"mass approx: {area/100 * T/10 * 7.85:.0f} g")

    here = os.path.dirname(os.path.abspath(__file__))

    write_pattern(os.path.join(here, "flat_pattern"), outline, bends, holes,
                  f"plate/ramp to {180 - math.degrees(FOLD):.0f} deg inside, side walls 90 deg.")
