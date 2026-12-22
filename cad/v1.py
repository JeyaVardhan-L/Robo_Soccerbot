"""Phase 1 chassis: base plate, motor face clamp, rear saddle and cap, top deck.

Run from the repo root:  python cad/v1.py   (version 1; needs build123d, Python 3.10-3.13)
Units are mm. X is across the robot, Y is forward, Z is up, plate top face is Z=0.
Writes docs/cad/*.step|stl|dxf and docs/models.js (meshes for the website viewer).
"""
import base64, itertools, json, math, struct
from pathlib import Path
from build123d import *

OUT = Path(__file__).resolve().parent.parent / "docs" / "v1" / "cad"

# ---- motor, from the OG-555129000-20K drawing --------------------------------
GEARBOX_D, GEARBOX_L = 37.0, 23.5
CAN_D, CAN_L = 36.0, 57.5
TERMINAL_L = 11.0                 # 68.5 overall behind the gearbox, minus 57.5
BOSS_D, BOSS_L = 12.0, 6.3
SHAFT_D, SHAFT_L, SHAFT_FLAT, FLAT_L = 6.0, 27.0, 5.5, 21.0
SHAFT_OFFSET = 7.0                # shaft above the gearbox centre
PCD, M3_DEPTH_MAX = 31.0, 3.5

# ---- layout -------------------------------------------------------------------
MOTOR_Z = 21.0                    # gearbox centre above the plate
AXLE_Z = MOTOR_Z + SHAFT_OFFSET
FACE_X = 98.0                     # gearbox face, each side
AXLE_Y = 75.0                     # wheelbase is 150
PLATE_W, PLATE_L, PLATE_T = 206.0, 250.0, 3.0
WHEEL_D, WHEEL_W, WHEEL_X0 = 100.0, 40.0, 106.0
DECK_Z, DECK_T = 50.0, 3.0

# ---- clamp --------------------------------------------------------------------
CLAMP_T, CLAMP_HALF_W, CLAMP_H = 5.0, 32.0, 42.0
FOOT_L, FOOT_T, GUSSET_T = 30.0, 5.0, 4.0
FOOT_SCREWS_X, FOOT_SCREW_Y = (-8.0, -22.0), 27.75

# ---- saddle -------------------------------------------------------------------
SADDLE_FROM_FACE, SADDLE_W = 65.0, 20.0
SADDLE_BORE, SADDLE_HALF_W, SADDLE_SCREW_Y = 36.4, 32.0, 26.5
CAP_GAP, CAP_WALL, CAP_FLANGE_T = 0.6, 4.0, 5.0

STANDOFFS = [(x, y) for x in (-90, 90) for y in (-117, 0, 117)]
HOOK_HOLES = [(x, 116) for x in (-55, -25, 25, 55)]


def cyl_x(d, x0, x1, y=0.0, z=0.0):
    """Cylinder along X from x0 to x1."""
    return Pos((x0 + x1) / 2, y, z) * Cylinder(d / 2, x1 - x0, rotation=(0, 90, 0))


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def zcyl(d, x, y, z0, z1):
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, z1 - z0)


def pcd_point(deg):
    a = math.radians(deg)
    return PCD / 2 * math.cos(a), MOTOR_Z + PCD / 2 * math.sin(a)


def motor():
    """Envelope only. Face at x=0, body toward -X, shaft toward +X."""
    body = cyl_x(GEARBOX_D, -GEARBOX_L, 0, z=MOTOR_Z)
    body += cyl_x(CAN_D, -GEARBOX_L - CAN_L, -GEARBOX_L, z=MOTOR_Z)
    end = -GEARBOX_L - CAN_L
    body += box(end - TERMINAL_L, end, -5.5, 5.5, MOTOR_Z - 5.5, MOTOR_Z + 5.5)
    body += cyl_x(BOSS_D, 0, BOSS_L, z=AXLE_Z)
    shaft = cyl_x(SHAFT_D, BOSS_L, BOSS_L + SHAFT_L, z=AXLE_Z)
    tip = BOSS_L + SHAFT_L
    shaft -= box(tip - FLAT_L, tip + 1, -4, 4, AXLE_Z - SHAFT_D / 2 + SHAFT_FLAT, AXLE_Z + 6)
    body += shaft
    for deg in (0, 60, 120, 180, 240, 300):          # tapped M3 holes
        y, z = pcd_point(deg)
        body -= cyl_x(3.0, -M3_DEPTH_MAX, 0.1, y, z)
    return body


def clamp():
    """L clamp on the gearbox face. Feet run inward beside the gearbox."""
    face = box(0, CLAMP_T, -CLAMP_HALF_W, CLAMP_HALF_W, 0, CLAMP_H)
    top = face.edges().filter_by(Axis.X).group_by(Axis.Z)[-1]
    part = fillet(top, 10)
    for side in (-1, 1):
        inner, outer = GEARBOX_D / 2 + 1.0, CLAMP_HALF_W
        ya, yb = sorted((side * inner, side * outer))
        part += box(-FOOT_L, 0, ya, yb, 0, FOOT_T)
        ga, gb = sorted((side * inner, side * (inner + GUSSET_T)))
        tri = Plane.XZ * make_face(Polyline((0, FOOT_T - 0.1), (-FOOT_L, FOOT_T - 0.1), (0, CLAMP_H - 9), close=True))
        part += extrude(tri, amount=(gb - ga) / 2, both=True).translate((0, (ga + gb) / 2, 0))
        for x in FOOT_SCREWS_X:
            part -= zcyl(4.5, x, side * FOOT_SCREW_Y, -1, FOOT_T + 1)
    part -= cyl_x(13.0, -1, CLAMP_T + 1, z=AXLE_Z)    # shaft boss
    for deg in (0, 60, 120, 180, 240, 300):
        y, z = pcd_point(deg)
        part -= cyl_x(3.4, -1, CLAMP_T + 1, y, z)
    for deg in (30, 150, 270):                        # relief for the gearbox's own screw heads
        y, z = pcd_point(deg)
        part -= cyl_x(7.0, -0.1, 2.0, y, z)
    return part


def saddle():
    """Cradle under the motor can. Centred on x=0."""
    h = SADDLE_W / 2
    part = box(-h, h, -SADDLE_HALF_W, SADDLE_HALF_W, 0, MOTOR_Z)
    part -= cyl_x(SADDLE_BORE, -h - 1, h + 1, z=MOTOR_Z)
    for side in (-1, 1):
        part -= zcyl(4.5, 0, side * SADDLE_SCREW_Y, -1, MOTOR_Z + 1)
    return part


def cap():
    h, z0, r = SADDLE_W / 2, MOTOR_Z + CAP_GAP, SADDLE_BORE / 2
    ring = cyl_x(2 * (r + CAP_WALL), -h, h, z=MOTOR_Z)
    ring += box(-h, h, -SADDLE_HALF_W, SADDLE_HALF_W, z0, z0 + CAP_FLANGE_T)
    ring -= box(-h - 1, h + 1, -40, 40, -40, z0)
    ring -= cyl_x(SADDLE_BORE, -h - 1, h + 1, z=MOTOR_Z)
    for side in (-1, 1):
        ring -= zcyl(4.5, 0, side * SADDLE_SCREW_Y, z0 - 1, z0 + CAP_FLANGE_T + 1)
    return ring


def rounded_plate(w, length, t, r, z0):
    sk = RectangleRounded(w, length, r)
    return extrude(sk, amount=t).translate((0, 0, z0))


def slot(cx, cy, length, width, z0, z1, angle=0):
    sk = SlotOverall(length, width)
    return extrude(sk, amount=z1 - z0).rotate(Axis.Z, angle).translate((cx, cy, z0))


def hole_table():
    """Every hole in the base plate: (x, y, diameter, what it is for)."""
    holes = []
    for sx, sy in itertools.product((-1, 1), (-1, 1)):
        for fx in FOOT_SCREWS_X:
            for s in (-1, 1):
                holes.append((sx * (FACE_X + fx), sy * AXLE_Y + s * FOOT_SCREW_Y, 4.3, "clamp"))
        for s in (-1, 1):
            holes.append((sx * (FACE_X - SADDLE_FROM_FACE), sy * AXLE_Y + s * SADDLE_SCREW_Y, 4.3, "saddle"))
    holes += [(x, y, 4.3, "deck standoff") for x, y in STANDOFFS]
    holes += [(x, y, 4.3, "front hook") for x, y in HOOK_HOLES]
    return holes


def base_plate():
    part = rounded_plate(PLATE_W, PLATE_L, PLATE_T, 12, -PLATE_T)
    for x, y, d, _ in hole_table():
        part -= zcyl(d, x, y, -PLATE_T - 1, 1)
    for x, y in itertools.product((-45, 45), (-28, 28)):     # battery strap slots
        part -= slot(x, y, 24, 4, -PLATE_T - 1, 1)
    for y in (-AXLE_Y, AXLE_Y):                              # weight relief
        part -= Pos(0, y, -PLATE_T - 1) * extrude(RectangleRounded(34, 44, 6), amount=PLATE_T + 2)
        for x in (-55.5, 55.5):
            part -= Pos(x, y, -PLATE_T - 1) * extrude(RectangleRounded(16, 30, 5), amount=PLATE_T + 2)
    return part


def top_deck():
    part = rounded_plate(200, 250, DECK_T, 12, DECK_Z)
    z0, z1 = DECK_Z - 1, DECK_Z + DECK_T + 1
    for x, y in STANDOFFS:
        part -= zcyl(4.3, x, y, z0, z1)
    for cx in (-48, 48):                 # driver boards: diagonal slots take 36 to 46 mm hole squares
        for sx, sy in itertools.product((-1, 1), (-1, 1)):
            part -= slot(cx + sx * 20.5, -55 + sy * 20.5, 10, 3.4, z0, z1, 45 * sx * sy)
    for x, y in itertools.product((-50, -10, 30), (30, 90)):  # Arduino and receiver, zip-tie slots
        part -= slot(x + 10, y, 14, 4, z0, z1)
    part -= zcyl(14, 0, 5, z0, z1)       # wire pass-through
    part -= zcyl(20, 70, 0, z0, z1)      # power switch
    return part


def wheel():
    body = cyl_x(WHEEL_D, WHEEL_X0, WHEEL_X0 + WHEEL_W, z=AXLE_Z)
    return body - cyl_x(12, WHEEL_X0 - 1, WHEEL_X0 + WHEEL_W + 1, z=AXLE_Z)


def build():
    """name -> (solid in local frame, instances as (rot_z_deg, x, y, z), role)."""
    corners = [(0 if sx > 0 else 180, sx, sy) for sx, sy in itertools.product((1, -1), (1, -1))]
    face = [(r, sx * FACE_X, sy * AXLE_Y, 0) for r, sx, sy in corners]
    rear = [(r, sx * (FACE_X - SADDLE_FROM_FACE), sy * AXLE_Y, 0) for r, sx, sy in corners]
    at_face_wheel = [(r, 0, sy * AXLE_Y, 0) for r, _, sy in corners]
    one = [(0, 0, 0, 0)]
    deck_post = zcyl(8, 0, 0, 0, DECK_Z) - zcyl(3.3, 0, 0, -1, DECK_Z + 1)
    driver = box(-25, 25, -25, 25, DECK_Z + DECK_T, DECK_Z + DECK_T + 43)
    return {
        "base_plate": (base_plate(), one, "make"),
        "motor_clamp": (clamp(), face, "make"),
        "saddle": (saddle(), rear, "make"),
        "saddle_cap": (cap(), rear, "make"),
        "top_deck": (top_deck(), one, "make"),
        "motor": (motor(), face, "buy"),
        "wheel": (wheel(), at_face_wheel, "buy"),
        "battery": (box(-67.5, 67.5, -22.5, 22.5, 0, 25), one, "buy"),
        "standoff": (deck_post, [(0, x, y, 0) for x, y in STANDOFFS], "buy"),
        "driver_board": (driver, [(0, -48, -55, 0), (0, 48, -55, 0)], "buy"),
    }


def place(solid, inst):
    rot, x, y, z = inst
    return solid.rotate(Axis.Z, rot).translate((x, y, z))


def clashes(parts):
    placed = [(f"{n}#{i}", place(s, inst)) for n, (s, insts, _) in parts.items() for i, inst in enumerate(insts)]
    found = []
    for (na, a), (nb, b) in itertools.combinations(placed, 2):
        ba, bb = a.bounding_box(), b.bounding_box()
        if (ba.max.X <= bb.min.X or bb.max.X <= ba.min.X or ba.max.Y <= bb.min.Y or bb.max.Y <= ba.min.Y
                or ba.max.Z <= bb.min.Z or bb.max.Z <= ba.min.Z):
            continue
        common = a & b
        vol = sum(s.volume for s in common.solids()) if common else 0
        if vol > 0.5:
            found.append((na, nb, round(vol, 1)))
    return placed, found


def mesh(solid):
    verts, tris = solid.tessellate(0.15, 0.25)
    flat = []
    for t in tris:
        for i in t:
            v = verts[i]
            flat += [round(v.X * 100), round(v.Y * 100), round(v.Z * 100)]
    return base64.b64encode(struct.pack(f"<{len(flat)}h", *flat)).decode()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = build()
    placed, found = clashes(parts)
    density = {"base_plate": 2.70, "motor_clamp": 2.70, "saddle": 1.27, "saddle_cap": 1.27, "top_deck": 1.20}
    material = {"base_plate": "Aluminium 6061, 3 mm", "motor_clamp": "Aluminium 6061",
                "saddle": "PETG, 100% infill", "saddle_cap": "PETG, 100% infill", "top_deck": "Polycarbonate, 3 mm"}
    models, info = [], {}
    for name, (solid, insts, role) in parts.items():
        assert solid.is_valid, name
        models.append({"name": name, "role": role, "inst": insts, "mesh": mesh(solid)})
        if role != "make":
            continue
        export_step(solid, str(OUT / f"{name}.step"))
        export_stl(solid, str(OUT / f"{name}.stl"), tolerance=0.02)
        bb = solid.bounding_box()
        info[name] = {"qty": len(insts), "material": material[name],
                      "size": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                      "grams_each": round(solid.volume / 1000 * density[name])}
    for name, z in (("base_plate", -PLATE_T / 2), ("top_deck", DECK_Z + DECK_T / 2)):
        dxf = ExportDXF(unit=Unit.MM)
        dxf.add_shape(section(parts[name][0], Plane.XY.offset(z)).moved(Location((0, 0, -z))))
        dxf.write(str(OUT / f"{name}.dxf"))
    export_step(Compound(children=[s for _, s in placed]), str(OUT / "assembly.step"))

    everything = Compound(children=[s for _, s in placed]).bounding_box()
    facts = {
        "width": round(everything.size.X, 1), "length": round(everything.size.Y, 1),
        "height": round(everything.size.Z, 1), "clearance": round(WHEEL_D / 2 - AXLE_Z - PLATE_T, 1),
        "wheelbase": 2 * AXLE_Y, "track": round(2 * (WHEEL_X0 + WHEEL_W / 2), 1),
        "terminal_gap": round(2 * (FACE_X - GEARBOX_L - CAN_L - TERMINAL_L), 1),
        "clashes": found, "parts": info,
    }
    holes = [{"x": x, "y": y, "d": d, "for": w} for x, y, d, w in hole_table()]
    (OUT.parent / "models.js").write_text(
        "(window.VER=window.VER||{}).v1=" + json.dumps({"models": models, "facts": facts, "holes": holes}, separators=(",", ":")) + "\n",
        encoding="utf-8")
    print(json.dumps(facts, indent=1))


if __name__ == "__main__":
    main()
