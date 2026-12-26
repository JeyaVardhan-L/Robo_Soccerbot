"""Front hooks for version 3: one shared mount and three hooks that bolt to it.

Run from the repo root:  python cad/hooks.py   (needs build123d; run after cad/v3.py)
The scoop is the team's own design, rebuilt from its STL and flat DXF. Funnel and wedge are new.
Every hook uses the same four M5 holes: x = -30 and 30, z = 5 and 25.
Writes docs/hooks/*.step|stl|dxf and docs/hooks/models.js.
"""
import itertools, json, math, shutil
from pathlib import Path
from build123d import *
import v1, v3
from v1 import box, zcyl

OUT = Path(__file__).resolve().parent.parent / "docs" / "hooks"

FACE_Y = 134.0                  # the hooks' back face sits flush with the front of the bumper hoop
HOLES = [(x, z) for x in (-30, 30) for z in (5, 25)]
HOLE_D = 5.5
PLATE_HOLES_X, PLATE_HOLE_Y = (-55, -25, 25, 55), 116.0      # already in the base plate
GI = 7.85
K = 0.4                         # bend allowance factor; inside radius taken as one thickness

MOUNT_T, MOUNT_W = 1.5, 130.0
MOUNT_Y0, MOUNT_Z0, MOUNT_Z1 = 108.0, -v1.PLATE_T - 1.5, 35.0
FUNNEL_T, FUNNEL_BACK, FUNNEL_MOUTH, FUNNEL_TIP = 1.0, 40.0, 70.0, 163.3   # half widths
FUNNEL_Z = (-20.0, 34.0)
WEDGE_T, WEDGE_HALF_W = 1.0, 140.0
WEDGE_TOP, WEDGE_BEND_Z, WEDGE_TIP_Z = 34.0, -2.0, -20.0
SCOOP_Z0 = -20.0


def bend_deduction(t, angle):
    """How much shorter the flat blank is than the two outside flange lengths, per bend."""
    r, a = t, math.radians(angle)
    return 2 * math.tan(a / 2) * (r + t) - a * (r + K * t)


def cyl_y(d, x, y, z, length=12):
    return Pos(x, y, z) * Cylinder(d / 2, length, rotation=(90, 0, 0))


def drill_face(part, y):
    for x, z in HOLES:
        part -= cyl_y(HOLE_D, x, y, z)
    return part


def mount():
    """L bracket: flange under the base plate, face that every hook bolts to."""
    w = MOUNT_W / 2
    part = box(-w, w, MOUNT_Y0, FACE_Y, MOUNT_Z0, MOUNT_Z0 + MOUNT_T)
    part += box(-w, w, FACE_Y - MOUNT_T, FACE_Y, MOUNT_Z0, MOUNT_Z1)
    for x in PLATE_HOLES_X:
        part -= zcyl(4.3, x, PLATE_HOLE_Y, MOUNT_Z0 - 2, MOUNT_Z0 + 4)
    return drill_face(part, FACE_Y)


def scoop():
    """280 wide, 100 long, 60 tall in 1.5 mm, with a 100 mm ball slot. Local frame as drawn."""
    t, slope_in = 1.5, [(97.08452405257735, 0), (1.5, 57.350714431546415)]
    part = box(0, 280, 0, t, 0, 60)
    for x0 in (0, 190):
        face = make_face(Polyline(*[(x0, y, z) for y, z in [(0, 60), (100, 0), *slope_in]], close=True))
        part += extrude(face, amount=90, dir=(1, 0, 0))
    for x0 in (0, 88.5, 190, 278.5):
        face = make_face(Polyline((x0, t, 0), (x0, slope_in[0][0], 0), (x0, t, slope_in[1][1]), close=True))
        part += extrude(face, amount=t, dir=(1, 0, 0))
    part = part.moved(Location((-140, FACE_Y, SCOOP_Z0)))
    return drill_face(part, FACE_Y + t / 2)


def funnel():
    """Short dribbling pocket: flat back, two walls flaring forward."""
    t, (z0, z1) = FUNNEL_T, FUNNEL_Z
    part = box(-FUNNEL_BACK, FUNNEL_BACK, FACE_Y, FACE_Y + t, z0, z1)
    for s in (-1, 1):
        a, b = (s * FUNNEL_BACK, FACE_Y), (s * FUNNEL_MOUTH, FUNNEL_TIP)
        length = math.dist(a, b)
        n = (-(b[1] - a[1]) / length * s, (b[0] - a[0]) / length * s)    # toward the pocket
        pts = [a, b, (b[0] + n[0] * t, b[1] + n[1] * t), (a[0] + n[0] * t, a[1] + n[1] * t)]
        part += extrude(make_face(Polyline(*[(x, y, z0) for x, y in pts], close=True)), amount=z1 - z0, dir=(0, 0, 1))
    return drill_face(part, FACE_Y + t / 2)


def wedge():
    """Full width clearing blade: one bend, 45 degrees to just above the floor."""
    t = WEDGE_T
    y0, y1 = FACE_Y, FACE_Y + t
    drop = WEDGE_BEND_Z - WEDGE_TIP_Z
    pts = [(y0, WEDGE_TOP), (y1, WEDGE_TOP), (y1, WEDGE_BEND_Z + 0.4), (y1 + drop, WEDGE_TIP_Z + 0.4),
           (y1 + drop - 0.7, WEDGE_TIP_Z - 0.3), (y0, WEDGE_BEND_Z)]
    face = make_face(Polyline(*[(-WEDGE_HALF_W, y, z) for y, z in pts], close=True))
    part = extrude(face, amount=2 * WEDGE_HALF_W, dir=(1, 0, 0))
    return drill_face(part, FACE_Y + t / 2)


# ---- dribbler: fixed jaw plus a sprung, powered roller ---------------------------
BALL_D = 66.0                                   # mm
BALL_Y, BALL_Z = 165.0, BALL_D / 2 - 22         # about half inside the jaw, ball on the floor
JAW_TIP = 164.0                                 # robot is 298 mm long; the limit is 300
SQUEEZE, ROLL_MID, ROLL_END = 2.0, 10.0, 12.2   # waisted roller, to keep the ball centred
_reach = (BALL_D / 2 + ROLL_MID - SQUEEZE) / math.sqrt(2)     # roller sits 45 degrees up the ball
ROLL_Y, ROLL_Z = BALL_Y - _reach, BALL_Z + _reach
PIVOT_Y, PIVOT_Z = 134.0, 20.0                  # below the roller, so a hard ball pushes it back
JAW_IN, JAW_T = 40.0, 1.5
WALL_Y0, JAW_TOP = 128.0, 28.0


def cyl_x(d, x0, x1, y, z):
    return v1.cyl_x(d, x0, x1, y, z)


def cradle():
    """Flange under the plate, bent up into a back wall, sides bent forward into the jaw."""
    z0, w = MOUNT_Z0, JAW_IN + JAW_T
    part = box(-MOUNT_W / 2, MOUNT_W / 2, MOUNT_Y0, WALL_Y0 + JAW_T, z0, z0 + JAW_T)
    part += box(-w, w, WALL_Y0, WALL_Y0 + JAW_T, z0, JAW_TOP)
    for side in (-1, 1):
        a, b = sorted((side * JAW_IN, side * w))
        part += box(a, b, WALL_Y0, JAW_TIP, z0, JAW_TOP)
        part -= cyl_x(3.2, a - 1, b + 1, PIVOT_Y, PIVOT_Z)
    for x in PLATE_HOLES_X:
        part -= zcyl(4.3, x, PLATE_HOLE_Y, z0 - 2, z0 + 4)
    return part


def arm(side):
    x0, x1 = sorted((side * (JAW_IN + JAW_T + 0.2), side * (JAW_IN + JAW_T + 0.2 + JAW_T)))
    dy, dz = ROLL_Y - PIVOT_Y, ROLL_Z - PIVOT_Z
    ang, length = math.atan2(dz, dy), math.hypot(dy, dz)
    bar = box(x0, x1, 0, length, -6, 6).rotate(Axis.X, math.degrees(ang)).moved(Location((0, PIVOT_Y, PIVOT_Z)))
    part = bar + cyl_x(12, x0, x1, PIVOT_Y, PIVOT_Z) + cyl_x(14, x0, x1, ROLL_Y, ROLL_Z)
    part -= cyl_x(3.2, x0 - 1, x1 + 1, PIVOT_Y, PIVOT_Z)
    part -= cyl_x(4.2 if side > 0 else 3.2, x0 - 1, x1 + 1, ROLL_Y, ROLL_Z)
    return part


def roller():
    half = JAW_IN - 0.5
    pts = [(-half, 0), (-half, ROLL_END), (0, ROLL_MID), (half, ROLL_END), (half, 0)]
    face = make_face(Polyline(*[(x, 0, r) for x, r in pts], close=True))
    part = revolve(face, axis=Axis.X).moved(Location((0, ROLL_Y, ROLL_Z)))
    part += cyl_x(3.0, -(JAW_IN + 3.2), -half, ROLL_Y, ROLL_Z)    # idle end axle
    return part + cyl_x(3.0, half, JAW_IN + 3.2, ROLL_Y, ROLL_Z)  # motor shaft


def dribbler_motor():
    """N20 gear motor envelope on the right arm."""
    x = JAW_IN + 2 * JAW_T + 0.2
    return box(x, x + 9, ROLL_Y - 5, ROLL_Y + 5, ROLL_Z - 6, ROLL_Z + 6) + cyl_x(12, x + 9, x + 34, ROLL_Y, ROLL_Z) \
        - cyl_x(3.0, x - 1, x + 3, ROLL_Y, ROLL_Z)


def ball():
    return Pos(0, BALL_Y, BALL_Z) * Sphere(BALL_D / 2)


def flat_cradle():
    """Cross shaped blank: flange below the wall, one jaw side out to each side."""
    bd = bend_deduction(JAW_T, 90)
    wall_w, wall_h = 2 * (JAW_IN + JAW_T), JAW_TOP - MOUNT_Z0
    flange = WALL_Y0 + JAW_T - MOUNT_Y0
    jaw = JAW_TIP - WALL_Y0
    u0, u1 = -wall_w / 2 + bd / 2, wall_w / 2 - bd / 2       # jaw bend lines
    v1_ = flange - bd / 2                                    # flange bend line
    top = flange + wall_h - bd
    out = jaw - bd / 2
    f = MOUNT_W / 2
    off = max(f, u1 + out)
    pts = [(-f, 0), (f, 0), (f, v1_), (u1 + out, v1_), (u1 + out, top), (u0 - out, top), (u0 - out, v1_), (-f, v1_)]
    pts = [(u + off, v) for u, v in pts]
    d = ExportDXF(unit=Unit.MM)
    d.add_layer("bend", color="red")
    d.add_shape(Wire.make_polygon([(u, v, 0) for u, v in pts], close=True))
    for a_, b_ in ((u1, f), (-f, u0)):          # slits that free the jaw sides from the flange
        d.add_shape(Edge.make_line((off + a_, v1_, 0), (off + b_, v1_, 0)))
    holes = [(off + x, PLATE_HOLE_Y - MOUNT_Y0, 4.3) for x in PLATE_HOLES_X]
    for side in (-1, 1):
        u = (u1 if side > 0 else u0) + side * (PIVOT_Y - WALL_Y0 - bd / 2)
        holes.append((off + u, top - (JAW_TOP - PIVOT_Z), 3.2))
    for u, v, dia in holes:
        d.add_shape(Edge.make_circle(dia / 2, Plane.XY.move(Location((u, v, 0)))))
    for a, b in [((off + u0, v1_), (off + u1, v1_)), ((off + u0, v1_), (off + u0, top)), ((off + u1, v1_), (off + u1, top))]:
        d.add_shape(Edge.make_line((*a, 0), (*b, 0)), layer="bend")
    d.write(str(OUT / "dribbler.dxf"))
    return [round(2 * off, 1), round(top, 1)]


def flat_arm(solid):
    plane = Plane.YZ.offset(JAW_IN + JAW_T + 0.2 + JAW_T / 2)
    d = ExportDXF(unit=Unit.MM)
    d.add_shape([plane.to_local_coords(f) for f in section(solid, plane).faces()])
    d.write(str(OUT / "dribbler_arm.dxf"))


# ---- flat blanks ---------------------------------------------------------------
def blank(path, width, height, holes, folds):
    d = ExportDXF(unit=Unit.MM)
    d.add_layer("bend", color="red")
    d.add_shape(Wire.make_polygon([(0, 0, 0), (width, 0, 0), (width, height, 0), (0, height, 0)], close=True))
    for u, v, dia in holes:
        d.add_shape(Edge.make_circle(dia / 2, Plane.XY.move(Location((u, v, 0)))))
    for a, b in folds:
        d.add_shape(Edge.make_line((*a, 0), (*b, 0)), layer="bend")
    d.write(str(path))
    return [round(width, 1), round(height, 1)]


def flat_mount():
    """u runs across, v from the free edge of the plate flange to the top of the face."""
    flange, face = FACE_Y - MOUNT_Y0, MOUNT_Z1 - MOUNT_Z0
    bd = bend_deduction(MOUNT_T, 90)
    total = flange + face - bd
    holes = [(MOUNT_W / 2 + x, PLATE_HOLE_Y - MOUNT_Y0, 4.3) for x in PLATE_HOLES_X]
    holes += [(MOUNT_W / 2 + x, total - (MOUNT_Z1 - z), HOLE_D) for x, z in HOLES]
    v = flange - bd / 2
    return blank(OUT / "mount.dxf", MOUNT_W, total, holes, [((0, v), (MOUNT_W, v))])


def flat_funnel():
    wing = math.dist((FUNNEL_BACK, FACE_Y), (FUNNEL_MOUTH, FUNNEL_TIP))
    angle = math.degrees(math.atan2(FUNNEL_TIP - FACE_Y, FUNNEL_MOUTH - FUNNEL_BACK))
    bd = bend_deduction(FUNNEL_T, angle)
    total = 2 * FUNNEL_BACK + 2 * wing - 2 * bd
    height = FUNNEL_Z[1] - FUNNEL_Z[0]
    holes = [(total / 2 + x, z - FUNNEL_Z[0], HOLE_D) for x, z in HOLES]
    folds = [((u, 0), (u, height)) for u in (wing - bd / 2, total - wing + bd / 2)]
    return blank(OUT / "funnel.dxf", total, height, holes, folds)


def flat_wedge():
    """v runs from the blade tip up to the top edge."""
    ramp = math.hypot(WEDGE_BEND_Z - WEDGE_TIP_Z, WEDGE_BEND_Z - WEDGE_TIP_Z)
    back = WEDGE_TOP - WEDGE_BEND_Z
    bd = bend_deduction(WEDGE_T, 45)
    total = ramp + back - bd
    holes = [(WEDGE_HALF_W + x, total - (WEDGE_TOP - z), HOLE_D) for x, z in HOLES]
    v = ramp - bd / 2
    return blank(OUT / "wedge.dxf", 2 * WEDGE_HALF_W, total, holes, [((0, v), (2 * WEDGE_HALF_W, v))])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bot = v3.build()
    base = mount()
    hooks = {"scoop": (scoop(), 1.5), "funnel": (funnel(), FUNNEL_T), "wedge": (wedge(), WEDGE_T)}
    flats = {"mount": flat_mount(), "funnel": flat_funnel(), "wedge": flat_wedge(), "scoop": [375.7, 170.5]}
    one = [(0, 0, 0, 0)]
    models, info = [], {}
    bot_box = Compound(children=[v1.place(s, i) for s, insts, _ in bot.values() for i in insts]).bounding_box()
    for name, (solid, t) in {"mount": (base, MOUNT_T), **hooks}.items():
        assert solid.is_valid and len(solid.solids()) == 1, name
        extra = {"hook_mount": (base, one, "make")}
        if name != "mount":
            extra["hook_" + name] = (solid, one, "make")
        placed, found = v1.clashes({**bot, **extra})
        if name == "scoop":                         # the main front belongs in the whole-robot file
            export_step(Compound(children=[s for _, s in placed]), str(OUT.parent / "v3" / "cad" / "assembly.step"))
        export_step(solid, str(OUT / f"{name}.step"))
        export_stl(solid, str(OUT / f"{name}.stl"), tolerance=0.02)
        models.append({"name": "hook_" + name, "role": "make", "inst": one, "mesh": v1.mesh(solid)})
        bb = solid.bounding_box()
        info[name] = {"thickness": t, "grams": round(solid.volume / 1000 * GI), "flat": flats[name],
                      "size": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                      "length": round(max(bb.max.Y, bot_box.max.Y) - bot_box.min.Y, 1),
                      "clearance": round(bb.min.Z + 22, 1), "clashes": found}
    # dribbler: its own mount, so it is checked and listed on its own
    jaw, right, left, roll, motor = cradle(), arm(1), arm(-1), roller(), dribbler_motor()
    assert all(x.is_valid and len(x.solids()) == 1 for x in (jaw, right, left, roll))
    extra = {"cradle": (jaw, one, "make"), "arm": (right, one, "make"), "arm_left": (left, one, "make"),
             "roller": (roll, one, "make"), "dmotor": (motor, one, "buy")}
    _, found = v1.clashes({**bot, **extra})
    flat = flat_cradle()
    flat_arm(right)
    for name, solid in (("dribbler", jaw), ("dribbler_arm", right), ("dribbler_arm_left", left), ("dribbler_roller", roll)):
        export_step(solid, str(OUT / f"{name}.step"))
        export_stl(solid, str(OUT / f"{name}.stl"), tolerance=0.02)
    for name, solid in (("dribbler", Compound(children=[jaw, right, left])), ("dribbler_roller", roll),
                        ("dribbler_motor", motor), ("dribbler_ball", ball())):
        models.append({"name": "hook_" + name, "role": "make", "inst": one, "mesh": v1.mesh(solid)})
    bb = Compound(children=[jaw, right, left, roll, motor]).bounding_box()
    sheet = sum(x.volume for x in (jaw, right, left)) / 1000 * GI
    info["dribbler"] = {"thickness": JAW_T, "grams": round(sheet + roll.volume / 1000 * 1.2 + 12), "flat": flat,
                        "size": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                        "length": round(max(bb.max.Y, bot_box.max.Y) - bot_box.min.Y, 1),
                        "clearance": round(bb.min.Z + 22, 1), "clashes": found,
                        "jaw_depth": JAW_TIP - WALL_Y0 - JAW_T, "roller_rpm_needed": round(2.6 / (math.pi * 2 * ROLL_MID / 1000) * 60, -2)}
    (OUT / "models.js").write_text(
        "window.HOOKS=" + json.dumps({"models": models, "info": info}, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
