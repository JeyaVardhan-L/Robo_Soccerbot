"""Version 2: guarded chassis with a one-piece bumper hoop, frame channels and a bent body shell.

Run from the repo root:  python cad/generate.py   (needs build123d, Python 3.10-3.13)
Motor, clamp, saddle and cap are unchanged from version 1 (cad/v1.py).
Writes docs/v2/cad/*.step|stl|dxf and docs/v2/models.js.
"""
import itertools, json, math
from pathlib import Path
from build123d import *
import v1
from v1 import box, cyl_x, zcyl

OUT = Path(__file__).resolve().parent.parent / "docs" / "v2" / "cad"

WHEEL_X0, WHEEL_W, WHEEL_D = 106.0, 30.0, v1.WHEEL_D
HOOP_HALF_W, HOOP_HALF_L = 147.0, 134.0     # outer faces
HOOP_T, HOOP_R = 3.0, 10.0                  # bar thickness, outer bend radius
HOOP_Z0, HOOP_Z1 = -6.0, 34.0               # 40 x 3 flat bar on edge
HOOP_GAP = 75.0                             # front opening, each side of centre
TAB_Z = 6.0                                 # screws through hoop and tabs
HOOK_FRONT = 166.0                          # 300 mm overall with the hoop's back at -134
SHELL_T = 1.0
SHELL_Y = 128.0
# shell half section (x, z) of the outer skin, from the bottom edge to the centre line
SHELL = [(147.0, 40.0), (147.0, 74.0), (130.0, 94.0), (100.0, 104.0), (0.0, 104.0)]
SHELL_POSTS = [(x, y) for x in (-88, 88) for y in (-100, 100)]
CHANNEL_SCREWS = [(x, y) for x in (-91, 91) for y in (-28, 28)]
STANDOFFS = [(x, y) for x in (-90, 90) for y in (-117, 117)]
TONGUES = {"side": [(84, -10), (84, 10)], "front": [(84, 112)], "rear": [(60, -112)]}


def new_holes():
    holes = [(x, y, 4.3, "frame channel") for x, y in CHANNEL_SCREWS]
    for s in (-1, 1):
        holes += [(s * x, y, 4.3, "side outrigger") for x, y in TONGUES["side"]]
        holes += [(s * x, y, 4.3, "bumper") for x, y in TONGUES["front"] + TONGUES["rear"]]
    return holes


def hole_table():
    keep = [h for h in v1.hole_table() if h[3] != "deck standoff"]
    return keep + [(x, y, 4.3, "deck standoff") for x, y in STANDOFFS] + new_holes()


def base_plate():
    part = v1.rounded_plate(v1.PLATE_W, v1.PLATE_L, v1.PLATE_T, 12, -v1.PLATE_T)
    for x, y, d, _ in hole_table():
        part -= zcyl(d, x, y, -5, 1)
    for x, y in itertools.product((-45, 45), (-28, 28)):
        part -= v1.slot(x, y, 24, 4, -5, 1)
    for y in (-v1.AXLE_Y, v1.AXLE_Y):
        part -= Pos(0, y, -5) * extrude(RectangleRounded(34, 44, 6), amount=6)
        for x in (-55.5, 55.5):
            part -= Pos(x, y, -5) * extrude(RectangleRounded(16, 30, 5), amount=6)
    return part


def top_deck():
    part = v1.rounded_plate(202, 250, v1.DECK_T, 12, v1.DECK_Z)
    z0, z1 = v1.DECK_Z - 1, v1.DECK_Z + v1.DECK_T + 1
    for x, y in STANDOFFS + CHANNEL_SCREWS:
        part -= zcyl(4.3, x, y, z0, z1)
    for x, y in SHELL_POSTS:
        part -= zcyl(3.4, x, y, z0, z1)
    for cx in (-48, 48):
        for sx, sy in itertools.product((-1, 1), (-1, 1)):
            part -= v1.slot(cx + sx * 20.5, -55 + sy * 20.5, 10, 3.4, z0, z1, 45 * sx * sy)
    for x, y in itertools.product((-50, -10, 30), (30, 90)):
        part -= v1.slot(x + 10, y, 14, 4, z0, z1)
    return part - zcyl(14, 0, 5, z0, z1) - zcyl(20, 70, 0, z0, z1)


def channel():
    """Frame channel, +X side. Ties plate to deck in the gap between the clamps."""
    part = box(98, 101, -40, 40, 0, v1.DECK_Z)
    part += box(84, 98, -40, 40, 0, 3) + box(84, 98, -40, 40, v1.DECK_Z - 3, v1.DECK_Z)
    for y in (-28, 28):
        part -= zcyl(4.5, 91, y, -1, v1.DECK_Z + 1)
    for y in (-14, 14):                                   # weight relief
        part -= box(97, 102, y - 10, y + 10, 10, v1.DECK_Z - 10)
    return part


def outrigger():
    """Under the plate, +X side, out to the hoop, between the two wheels."""
    face = HOOP_HALF_W - HOOP_T
    part = box(76, face, -18, 18, -v1.PLATE_T - 5, -v1.PLATE_T)
    part += box(face - 4, face, -18, 18, -v1.PLATE_T - 5, 14)
    for x, y in TONGUES["side"]:
        part -= zcyl(4.5, x, y, -12, 0)
    for y in (-10, 10):
        part -= cyl_x(4.5, face - 6, face + 1, y, TAB_Z)
    return part


def cyl_y(d, x, y, z):
    return Pos(x, y, z) * Cylinder(d / 2, 10, rotation=(90, 0, 0))


def bumper_bracket(x, y_hole):
    """Flat tongue under the plate with a tab up the inside of the hoop."""
    d = 1 if y_hole > 0 else -1
    face = d * (HOOP_HALF_L - HOOP_T)
    y_in = y_hole - d * 8
    part = box(x - 12, x + 12, *sorted((y_in, face)), -v1.PLATE_T - 5, -v1.PLATE_T)
    part += box(x - 12, x + 12, *sorted((face - d * 4, face)), -v1.PLATE_T - 5, 14)
    part -= zcyl(4.5, x, y_hole, -12, 0)
    return part - cyl_y(4.5, x, face - d * 2, TAB_Z)


def hoop():
    """One flat bar bent into a U with two short returns across the front corners."""
    h = HOOP_Z1 - HOOP_Z0
    outer = extrude(RectangleRounded(2 * HOOP_HALF_W, 2 * HOOP_HALF_L, HOOP_R), amount=h)
    inner = extrude(RectangleRounded(2 * (HOOP_HALF_W - HOOP_T), 2 * (HOOP_HALF_L - HOOP_T), HOOP_R - HOOP_T), amount=h)
    part = (outer - inner).moved(Location((0, 0, HOOP_Z0)))
    part -= box(-HOOP_GAP, HOOP_GAP, 100, HOOP_HALF_L + 1, HOOP_Z0 - 1, HOOP_Z1 + 1)
    for x in (-HOOP_HALF_W + 1.5, HOOP_HALF_W - 1.5):
        for y in (-10, 10):
            part -= cyl_x(4.5, x - 4, x + 4, y, TAB_Z)
    for tongues, d in ((TONGUES["front"], 1), (TONGUES["rear"], -1)):
        for x, _ in tongues:
            for s in (-1, 1):
                part -= cyl_y(4.5, s * x, d * (HOOP_HALF_L - 1.5), TAB_Z)
    return part


def hoop_flat():
    """Flat blank: length, hole positions along it, and the middle of each bend."""
    r = HOOP_R - HOOP_T / 2
    arc = math.pi * r / 2
    ret = HOOP_HALF_W - HOOP_R - HOOP_GAP              # front return
    side, rear = 2 * (HOOP_HALF_L - HOOP_R), 2 * (HOOP_HALF_W - HOOP_R)
    total = 2 * ret + 2 * side + rear + 4 * arc
    s1 = ret + arc                                     # start of the right side
    s2 = s1 + side + arc                               # start of the rear
    mid_rear = s2 + rear / 2
    holes = []
    front_x, rear_x = TONGUES["front"][0][0], TONGUES["rear"][0][0]
    for u in (HOOP_HALF_W - HOOP_R - front_x,):        # front bracket, mirrored below
        holes += [ret - u, total - (ret - u)]
    for y in (-10, 10):
        holes += [s1 + side / 2 + y, total - (s1 + side / 2 + y)]
    holes += [mid_rear - rear_x, mid_rear + rear_x]
    bends = [ret + arc / 2, s1 + side + arc / 2]
    bends += [total - b for b in bends]
    return total, sorted(holes), sorted(bends)


def shell_outline():
    return SHELL + [(-x, z) for x, z in reversed(SHELL[:-1])]


def shell():
    outer = shell_outline()
    skin = []
    for (x0, z0), (x1, z1) in zip(outer, outer[1:]):
        a, b = Vector(x0, 0, z0), Vector(x1, 0, z1)
        t = (b - a).normalized()
        n = Vector(t.Z, 0, -t.X)                      # into the body
        if (n.X * -(a.X + b.X) / 2 + n.Z * (60 - (a.Z + b.Z) / 2)) < 0:
            n = -n
        e = t * (SHELL_T * 0.5)                       # small overlap so the bends fuse
        pts = [a - e, b + e, b + e + n * SHELL_T, a - e + n * SHELL_T]
        face = make_face(Polyline(*pts, close=True))
        skin.append(extrude(face, amount=SHELL_Y, both=True, dir=(0, 1, 0)))
    part = skin[0].fuse(*skin[1:])
    part &= box(-HOOP_HALF_W, HOOP_HALF_W, -SHELL_Y, SHELL_Y, SHELL[0][1], SHELL[-1][1])
    part -= zcyl(22, 70, 0, 90, 115)                  # reach the power switch
    for x, y in SHELL_POSTS:
        part -= zcyl(3.4, x, y, 90, 115)
    for y in range(-80, 41, 20):                      # cooling slots over the drivers
        part -= v1.slot(0, y, 70, 6, 95, 110)
    return part


def shell_flat():
    """Distances along the section where each bend of the flat pattern falls."""
    pts = shell_outline()
    run, marks = 0.0, [0.0]
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        run += ((x1 - x0) ** 2 + (z1 - z0) ** 2) ** 0.5
        marks.append(run)
    return marks


def motor_detail():
    part = v1.motor()
    for deg in (30, 150, 270):
        y, z = v1.pcd_point(deg)
        part += cyl_x(5.5, 0, 1.6, y, z)
    for x in (-v1.GEARBOX_L, -v1.GEARBOX_L - v1.CAN_L + 8):
        part -= cyl_x(40, x - 0.8, x + 0.8, z=v1.MOTOR_Z) - cyl_x(34.8, x - 1, x + 1, z=v1.MOTOR_Z)
    return part


def tyre():
    body = cyl_x(WHEEL_D, WHEEL_X0, WHEEL_X0 + WHEEL_W, z=v1.AXLE_Z)
    body = fillet(body.edges(), 7)
    body -= cyl_x(70, 90, 160, z=v1.AXLE_Z)
    for i in range(-2, 3):                            # tread grooves
        x = WHEEL_X0 + WHEEL_W / 2 + i * 5
        body -= cyl_x(WHEEL_D + 2, x - 0.8, x + 0.8, z=v1.AXLE_Z) - cyl_x(WHEEL_D - 4, x - 1, x + 1, z=v1.AXLE_Z)
    return body


def rim():
    z, x0, x1 = v1.AXLE_Z, WHEEL_X0, WHEEL_X0 + WHEEL_W
    part = cyl_x(70, x0 + 1, x1 - 1, z=z) - cyl_x(60, x0, x1, z=z)
    part += cyl_x(62, x0 + 11, x0 + 17, z=z) + cyl_x(20, x0 + 1, x1 - 4, z=z)
    for k in range(5):                                # spoke windows
        part -= Pos(0, 0, z) * Rot(72 * k, 0, 0) * cyl_x(17, x0, x1, 21, 0)
    return part - cyl_x(6.1, x0 - 1, x1 + 1, z=z)


def driver():
    z = v1.DECK_Z + v1.DECK_T
    part = box(-25, 25, -25, 25, z, z + 6)
    part += box(-21, 21, -16, 16, z + 6, z + 14)
    for i in range(9):
        part += box(-21 + i * 5, -19 + i * 5, -16, 16, z + 14, z + 43)
    return part


def build():
    corners = [(0 if sx > 0 else 180, sx, sy) for sx, sy in itertools.product((1, -1), (1, -1))]
    face = [(r, sx * v1.FACE_X, sy * v1.AXLE_Y, 0) for r, sx, sy in corners]
    rear = [(r, sx * (v1.FACE_X - v1.SADDLE_FROM_FACE), sy * v1.AXLE_Y, 0) for r, sx, sy in corners]
    wheels = [(r, 0, sy * v1.AXLE_Y, 0) for r, _, sy in corners]
    one, both = [(0, 0, 0, 0)], [(0, 0, 0, 0), (180, 0, 0, 0)]
    z = v1.DECK_Z + v1.DECK_T
    fb = bumper_bracket(84, 112)
    rb = bumper_bracket(60, -112)
    post = zcyl(8, 0, 0, 0, v1.DECK_Z) - zcyl(3.3, 0, 0, -1, v1.DECK_Z + 1)
    return {
        "base_plate": (base_plate(), one, "make"),
        "motor_clamp": (v1.clamp(), face, "make"),
        "saddle": (v1.saddle(), rear, "make"),
        "saddle_cap": (v1.cap(), rear, "make"),
        "top_deck": (top_deck(), one, "make"),
        "frame_channel": (channel(), both, "make"),
        "outrigger": (outrigger(), both, "make"),
        "bumper_hoop": (hoop(), one, "make"),
        "front_bracket": (fb, one, "make"),
        "front_bracket_left": (mirror(fb, Plane.YZ), one, "make"),
        "rear_bracket": (rb, one, "make"),
        "rear_bracket_left": (mirror(rb, Plane.YZ), one, "make"),
        "body_shell": (shell(), one, "make"),
        "motor": (motor_detail(), face, "buy"),
        "tyre": (tyre(), wheels, "buy"),
        "rim": (rim(), wheels, "buy"),
        "battery": (fillet(box(-67.5, 67.5, -22.5, 22.5, 0, 25).edges(), 4), one, "buy"),
        "standoff": (post, [(0, x, y, 0) for x, y in STANDOFFS], "buy"),
        "driver_board": (driver(), [(0, -48, -55, 0), (0, 48, -55, 0)], "buy"),
        "arduino": (box(-34, 34, 33, 87, z, z + 14), one, "buy"),
        "receiver": (box(42, 82, 45, 68, z, z + 12), one, "buy"),
        "switch": (zcyl(18, 70, 0, z, z + 30), one, "buy"),
        "shell_post": (zcyl(6, 0, 0, z, SHELL[-1][1] - SHELL_T) - zcyl(2.5, 0, 0, z - 1, SHELL[-1][1]),
                       [(0, x, y, 0) for x, y in SHELL_POSTS], "buy"),
    }


MATERIAL = {   # name: (label, density g/cm3)
    "base_plate": ("Aluminium 6061, 3 mm", 2.70), "motor_clamp": ("Aluminium 6061", 2.70),
    "saddle": ("PETG, 100% infill", 1.27), "saddle_cap": ("PETG, 100% infill", 1.27),
    "top_deck": ("Polycarbonate, 3 mm", 1.20), "frame_channel": ("Aluminium, 3 mm", 2.70),
    "outrigger": ("Aluminium, 5 mm bar", 2.70), "bumper_hoop": ("Aluminium 5052 flat bar, 40 x 3 mm, bent", 2.68),
    "front_bracket": ("Aluminium, 5 mm", 2.70),
    "front_bracket_left": ("Aluminium, 5 mm", 2.70), "rear_bracket": ("Aluminium, 5 mm", 2.70),
    "rear_bracket_left": ("Aluminium, 5 mm", 2.70), "body_shell": ("Polycarbonate, 1 mm, bent", 1.20),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = build()
    placed, found = v1.clashes(parts)
    models, info = [], {}
    for name, (solid, insts, role) in parts.items():
        assert solid.is_valid, name
        models.append({"name": name, "role": role, "inst": insts, "mesh": v1.mesh(solid)})
        if role != "make":
            continue
        export_step(solid, str(OUT / f"{name}.step"))
        export_stl(solid, str(OUT / f"{name}.stl"), tolerance=0.02)
        bb = solid.bounding_box()
        label, density = MATERIAL[name]
        info[name] = {"qty": len(insts), "material": label, "dxf": False,
                      "size": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                      "grams_each": round(solid.volume / 1000 * density)}

    def dxf_of(name, plane):
        d = ExportDXF(unit=Unit.MM)
        d.add_shape([plane.to_local_coords(f) for f in section(parts[name][0], plane).faces()])
        d.write(str(OUT / f"{name}.dxf"))
        info[name]["dxf"] = True

    dxf_of("base_plate", Plane.XY.offset(-1.5))
    dxf_of("top_deck", Plane.XY.offset(v1.DECK_Z + 1.5))
    total, holes_at, bends = hoop_flat()
    d = ExportDXF(unit=Unit.MM)
    d.add_layer("bend", color="red")
    h, zh = HOOP_Z1 - HOOP_Z0, TAB_Z - HOOP_Z0
    d.add_shape(Wire.make_polygon([(0, 0), (total, 0), (total, h), (0, h)], close=True))
    for u in holes_at:
        d.add_shape(Edge.make_circle(2.25, Plane.XY.offset(0).move(Location((u, zh, 0)))))
    for u in bends:
        d.add_shape(Edge.make_line((u, 0), (u, h)), layer="bend")
    d.write(str(OUT / "bumper_hoop.dxf"))
    info["bumper_hoop"]["dxf"] = True
    marks, width = shell_flat(), 2 * SHELL_Y
    d = ExportDXF(unit=Unit.MM)
    d.add_layer("bend", color="red")
    d.add_shape(Wire.make_polygon([(0, 0), (marks[-1], 0), (marks[-1], width), (0, width)], close=True))
    for m in marks[1:-1]:
        d.add_shape(Edge.make_line((m, 0), (m, width)), layer="bend")
    d.write(str(OUT / "body_shell.dxf"))
    info["body_shell"]["dxf"] = True
    export_step(Compound(children=[s for _, s in placed]), str(OUT / "assembly.step"))

    every = Compound(children=[s for _, s in placed]).bounding_box()
    facts = {
        "width": round(every.size.X, 1), "length": round(every.size.Y, 1), "height": round(every.size.Z, 1),
        "clearance": round(WHEEL_D / 2 - v1.AXLE_Z - v1.PLATE_T - 5, 1), "wheelbase": 150,
        "track": 2 * WHEEL_X0 + WHEEL_W, "hook": HOOK_FRONT - v1.PLATE_L / 2,
        "shellFlat": [round(marks[-1], 1), width], "hoopFlat": [round(total, 1), h], "clashes": found, "parts": info,
    }
    holes = [{"x": x, "y": y, "d": dia, "for": w} for x, y, dia, w in hole_table()]
    (OUT.parent / "models.js").write_text(
        "(window.VER=window.VER||{}).v2=" + json.dumps({"models": models, "facts": facts, "holes": holes}, separators=(",", ":")) + "\n",
        encoding="utf-8")
    print(json.dumps({k: v for k, v in facts.items() if k != "parts"}, indent=1))
    print({k: (v["qty"], v["grams_each"]) for k, v in info.items()},
          "total g", sum(v["qty"] * v["grams_each"] for v in info.values()))


if __name__ == "__main__":
    main()
