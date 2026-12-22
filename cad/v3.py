"""Version 3: folded GI (galvanised iron) body. Low sloped nose, raised fenders, open wheel arches.

Run from the repo root:  python cad/v3.py   (needs build123d, Python 3.10-3.13)
The chassis is version 2 (cad/generate.py). Only the body changes, plus two more holes a side in the hoop.
Every body panel is a flat shape with straight folds, so it can be cut with snips from 0.5 mm sheet.
Writes docs/v3/cad/*.step|stl|dxf and docs/v3/models.js.
"""
import itertools, json, math
from pathlib import Path
from build123d import *
import v1
import generate as v2
from v1 import box, cyl_x, zcyl

OUT = Path(__file__).resolve().parent.parent / "docs" / "v3" / "cad"

T = 0.5                     # 26 SWG GI sheet
GI_DENSITY = 7.85
# centre panel, side view (y, z) of its outer face, back to front
PROFILE = [(-130.0, 40.0), (-130.0, 76.0), (-90.0, 102.0), (-20.0, 102.0), (128.0, 70.0), (128.0, 56.0)]
TOP_HALF_W, SIDE_HALF_W, SIDE_DROP = 70.0, 96.0, 14.0
# fender side face, (y, z): the polyline its top flange follows
CREST = [(-130, 45), (-122, 70), (-100, 92), (-50, 92), (-22, 70), (22, 70), (50, 92), (100, 92), (122, 70), (130, 45)]
FENDER_X, FENDER_IN, FENDER_Z0 = 144.0, 102.0, 22.0    # face sits just inside the hoop
ARCH_R = 55.0
RIVET_Y, RIVET_Z = (-10.0, 10.0), 28.0
POSTS = [(x, y) for x in (-56, 56) for y in (-100, 96)]
BRACE_Y = {"brace_rear": -62.0, "brace_front": 62.0}
ROOF_SLOTS = [(0, y, 60, 6, 0) for y in (-78, -66, -54, -42)]          # over the drivers
NOSE_SLOTS = [(32, 44, 44, 9, 62), (-32, 44, 44, 9, -62)]
ROUND_HOLES = [(70, 0, 22), (0, -112, 8)]                              # switch, antenna lead


def z_on(line, y):
    for (y0, z0), (y1, z1) in zip(line, line[1:]):
        if y1 != y0 and min(y0, y1) <= y <= max(y0, y1):
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    raise ValueError(y)


def prism(points, direction, thick):
    face = make_face(Polyline(*points, close=True))
    return extrude(face, amount=thick, dir=direction)


def fuse(solids):
    return solids[0].fuse(*solids[1:]) if len(solids) > 1 else solids[0]


def inward(p0, p1):
    """Unit (y, z) normal of an outline segment, pointing into the body."""
    dy, dz = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dy, dz)
    return (dz / length, -dy / length), (dy / length, dz / length)


def strip(line, x0, x1):
    """A sheet of thickness T folded along X-direction lines, following `line` in (y, z)."""
    out = []
    for p0, p1 in zip(line, line[1:]):
        n, t = inward(p0, p1)
        e = T / 2
        a = (p0[0] - t[0] * e, p0[1] - t[1] * e)
        b = (p1[0] + t[0] * e, p1[1] + t[1] * e)
        quad = [(x0, y, z) for y, z in (a, b, (b[0] + n[0] * T, b[1] + n[1] * T), (a[0] + n[0] * T, a[1] + n[1] * T))]
        out.append(prism(quad, (1, 0, 0), x1 - x0))
    return fuse(out)


def vertical_cut(x, y, length, width, angle):
    return v1.slot(x, y, length, width, 45, 120, angle)


def body_top():
    part = strip(PROFILE, -TOP_HALF_W, TOP_HALF_W)
    for s in ROOF_SLOTS + NOSE_SLOTS:
        part -= vertical_cut(*s)
    for x, y, d in ROUND_HOLES:
        part -= zcyl(d, x, y, 45, 120)
    for x, y in POSTS:
        part -= zcyl(3.4, x, y, 45, 120)
    return part


def side_quads():
    a = [Vector(TOP_HALF_W, y, z) for y, z in PROFILE]
    b = [Vector(SIDE_HALF_W, y, z - SIDE_DROP) for y, z in PROFILE]
    return a, b


def body_side(top):
    """Sloped side of the centre panel, +X."""
    a, b = side_quads()
    out = []
    for i in range(len(a) - 1):
        n = (a[i + 1] - a[i]).cross(b[i] - a[i]).normalized()
        if n.X > 0 or (n.X == 0 and n.Z > 0):
            n = -n
        if n.X * 1 + n.Z * 1 > 0:           # outward normals point up and out
            n = -n
        along = (a[i + 1] - a[i]).normalized() * (T / 2)
        out.append(prism([a[i] - along, a[i + 1] + along, b[i + 1] + along, b[i] - along], n, T))
    part = fuse(out) - top
    for x, y, d in ROUND_HOLES:
        part -= zcyl(d, x, y, 45, 120)
    return part


def fender_face():
    pts = [(-130, FENDER_Z0)] + CREST + [(130, FENDER_Z0)]
    part = prism([(FENDER_X - T, y, z) for y, z in pts], (1, 0, 0), T)
    for y in (-v1.AXLE_Y, v1.AXLE_Y):
        part -= cyl_x(2 * ARCH_R, FENDER_X - 3, FENDER_X + 3, y, v1.AXLE_Z)
        part -= box(FENDER_X - 3, FENDER_X + 3, y - ARCH_R, y + ARCH_R, 0, v1.AXLE_Z)
    for y in RIVET_Y:
        part -= cyl_x(3.4, FENDER_X - 3, FENDER_X + 3, y, RIVET_Z)
    part -= v2.hoop()                                        # clip the tail at the hoop's corner radius
    return part


def fender_cap():
    return strip(CREST, FENDER_IN, FENDER_X - T)


def brace(y):
    """Flat strap from the centre panel's side edge to the fender cap."""
    z_in = z_on(PROFILE, y) - SIDE_DROP
    z_out = z_on(CREST, y) - T
    a, b = (SIDE_HALF_W + 0.1, y - 8, z_in), (FENDER_IN + 6, y - 8, z_out)
    quad = [a, b, (b[0], b[1], b[2] - T), (a[0], a[1], a[2] - T)]
    return prism(quad, (0, 1, 0), 16)


def post(x, y):
    """M3 spacer from the deck up to the underside of the centre panel."""
    z0 = v1.DECK_Z + v1.DECK_T
    slope = max(abs(z_on(PROFILE, y + 3) - z_on(PROFILE, y)), abs(z_on(PROFILE, y) - z_on(PROFILE, y - 3))) / 3
    top = z_on(PROFILE, y) - T * math.hypot(1, slope) - 3 * slope - 0.1
    return zcyl(6, x, y, z0, top) - zcyl(2.5, x, y, z0 - 1, top + 1)


def top_deck():
    part = v2.top_deck()
    z0, z1 = v1.DECK_Z - 1, v1.DECK_Z + v1.DECK_T + 1
    for x, y in v2.SHELL_POSTS:                              # fill version 2's post holes
        part += zcyl(3.4, x, y, v1.DECK_Z, v1.DECK_Z + v1.DECK_T)
    for x, y in POSTS:
        part -= zcyl(3.4, x, y, z0, z1)
    return part


def hoop():
    part = v2.hoop()
    for x in (-v2.HOOP_HALF_W + 1.5, v2.HOOP_HALF_W - 1.5):
        for y in RIVET_Y:
            part -= cyl_x(3.4, x - 4, x + 4, y, RIVET_Z)
    return part


def build():
    parts = v2.build()
    for name in ("body_shell", "shell_post"):
        del parts[name]
    one, both = [(0, 0, 0, 0)], [(0, 0, 0, 0), (180, 0, 0, 0)]
    top = body_top()
    side = body_side(top)
    left = mirror(side, Plane.YZ)
    parts["top_deck"] = (top_deck(), one, "make")
    parts["bumper_hoop"] = (hoop(), one, "make")
    parts["body_top"] = (top, one, "make")
    parts["body_side"] = (side, one, "make")
    parts["body_side_left"] = (left, one, "make")
    parts["fender_face"] = (fender_face(), both, "make")
    parts["fender_cap"] = (fender_cap(), both, "make")
    for name, y in BRACE_Y.items():
        b = brace(y)
        parts[name] = (b, one, "make")
        parts[name + "_left"] = (mirror(b, Plane.YZ), one, "make")
    for i, (x, y) in enumerate(POSTS):
        parts[f"shell_post_{i}"] = (post(x, y), one, "buy")
    return parts


MATERIAL = dict(v2.MATERIAL)
del MATERIAL["body_shell"]
for _n in ("body_top", "body_side", "body_side_left", "fender_face", "fender_cap",
           "brace_rear", "brace_rear_left", "brace_front", "brace_front_left"):
    MATERIAL[_n] = ("GI sheet, 0.5 mm", GI_DENSITY)


# ---- flat patterns ------------------------------------------------------------
def run_of(line):
    marks = [0.0]
    for p0, p1 in zip(line, line[1:]):
        marks.append(marks[-1] + math.dist(p0, p1))
    return marks


def flat_from_top(x, y):
    """Where a point of the centre panel, seen from above, lands on its flat blank."""
    marks = run_of(PROFILE)
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(PROFILE, PROFILE[1:])):
        if y1 > y0 and y0 <= y <= y1:
            return marks[i] + math.dist((y0, z0), (y, z0 + (z1 - z0) * (y - y0) / (y1 - y0))), x
    raise ValueError(y)


def new_dxf():
    d = ExportDXF(unit=Unit.MM)
    d.add_layer("bend", color="red")
    return d


def loop(d, pts, layer=""):
    wire = Wire.make_polygon([(u, v, 0) for u, v in pts], close=True)
    d.add_shape(wire, layer=layer) if layer else d.add_shape(wire)


def fold(d, a, b):
    d.add_shape(Edge.make_line((*a, 0), (*b, 0)), layer="bend")


def dxf_strip(path, line, width):
    marks = run_of(line)
    d = new_dxf()
    loop(d, [(0, -width / 2), (marks[-1], -width / 2), (marks[-1], width / 2), (0, width / 2)])
    for m in marks[1:-1]:
        fold(d, (m, -width / 2), (m, width / 2))
    return d, [round(marks[-1], 1), round(width, 1)]


def dxf_top(path):
    d, size = dxf_strip(path, PROFILE, 2 * TOP_HALF_W)
    for x, y, length, width, angle in ROOF_SLOTS + NOSE_SLOTS:
        half, r, a = (length - width) / 2, width / 2, math.radians(angle)
        pts = [(half + r * math.cos(t), r * math.sin(t)) for t in [math.radians(k) for k in range(-90, 91, 15)]]
        pts += [(-half - r * math.cos(t), -r * math.sin(t)) for t in [math.radians(k) for k in range(-90, 91, 15)]]
        loop(d, [flat_from_top(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a))
                 for px, py in pts])
    for x, y, dia in [*ROUND_HOLES, *((x, y, 3.4) for x, y in POSTS)]:
        pts = [(x + dia / 2 * math.cos(math.radians(k)), y + dia / 2 * math.sin(math.radians(k))) for k in range(0, 360, 10)]
        if all(abs(px) <= TOP_HALF_W for px, _ in pts):
            loop(d, [flat_from_top(px, py) for px, py in pts])
    d.write(str(path))
    return size


def dxf_side(path):
    """Unfold the sloped side strip triangle by triangle, keeping every length."""
    a, b = side_quads()

    def third(p, q, dp, dq, side):
        base = math.dist(p, q)
        u = (dp * dp - dq * dq + base * base) / (2 * base)
        h = math.sqrt(max(dp * dp - u * u, 0))
        ex, ey = (q[0] - p[0]) / base, (q[1] - p[1]) / base
        return (p[0] + ex * u - side * ey * h, p[1] + ey * u + side * ex * h)

    A, B = [(0.0, 0.0)], [(0.0, -(a[0] - b[0]).length)]
    for i in range(len(a) - 1):
        B.append(third(A[i], B[i], (b[i + 1] - a[i]).length, (b[i + 1] - b[i]).length, 1))
        A.append(third(A[i], B[i + 1], (a[i + 1] - a[i]).length, (a[i + 1] - b[i + 1]).length, 1))
    d = new_dxf()
    loop(d, A + B[::-1])
    for i in range(1, len(a) - 1):
        fold(d, A[i], B[i])
    d.write(str(path))
    xs, ys = zip(*(A + B))
    return [round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1)]


def dxf_section(path, solid, plane):
    d = ExportDXF(unit=Unit.MM)
    d.add_shape([plane.to_local_coords(f) for f in section(solid, plane).faces()])
    d.write(str(path))


def write_dxfs(parts):
    done = {}
    dxf_section(OUT / "base_plate.dxf", parts["base_plate"][0], Plane.XY.offset(-1.5))
    dxf_section(OUT / "top_deck.dxf", parts["top_deck"][0], Plane.XY.offset(v1.DECK_Z + 1.5))
    dxf_section(OUT / "fender_face.dxf", parts["fender_face"][0], Plane.YZ.offset(FENDER_X - T / 2))
    done["body_top"] = dxf_top(OUT / "body_top.dxf")
    done["body_side"] = dxf_side(OUT / "body_side.dxf")
    done["body_side_left"] = done["body_side"]
    (OUT / "body_side_left.dxf").write_bytes((OUT / "body_side.dxf").read_bytes())   # flip the blank over
    d, done["fender_cap"] = dxf_strip(None, CREST, FENDER_X - T - FENDER_IN)
    d.write(str(OUT / "fender_cap.dxf"))

    total, holes_at, bends = v2.hoop_flat()
    side = 2 * (v2.HOOP_HALF_L - v2.HOOP_R)
    s1 = v2.HOOP_HALF_W - v2.HOOP_R - v2.HOOP_GAP + math.pi * (v2.HOOP_R - v2.HOOP_T / 2) / 2
    d = new_dxf()
    h = v2.HOOP_Z1 - v2.HOOP_Z0
    loop(d, [(0, 0), (total, 0), (total, h), (0, h)])
    holes = [(u, v2.TAB_Z - v2.HOOP_Z0, 4.5) for u in holes_at]
    for y in RIVET_Y:
        for u in (s1 + side / 2 + y, total - (s1 + side / 2 + y)):
            holes.append((u, RIVET_Z - v2.HOOP_Z0, 3.4))
    for u, v, dia in holes:
        d.add_shape(Edge.make_circle(dia / 2, Plane.XY.move(Location((u, v, 0)))))
    for u in bends:
        fold(d, (u, 0), (u, h))
    d.write(str(OUT / "bumper_hoop.dxf"))
    for name in ("base_plate", "top_deck", "fender_face", "bumper_hoop"):
        done.setdefault(name, None)
    return done


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts = build()
    placed, found = v1.clashes(parts)
    flats = write_dxfs(parts)
    models, info = [], {}
    for name, (solid, insts, role) in parts.items():
        assert solid.is_valid and solid.volume > 0, name
        shown = "shell_post" if name.startswith("shell_post") else name
        models.append({"name": shown, "role": role, "inst": insts, "mesh": v1.mesh(solid)})
        if role != "make":
            continue
        assert len(solid.solids()) == 1, f"{name} is in {len(solid.solids())} pieces"
        export_step(solid, str(OUT / f"{name}.step"))
        export_stl(solid, str(OUT / f"{name}.stl"), tolerance=0.02)
        bb = solid.bounding_box()
        label, density = MATERIAL[name]
        info[name] = {"qty": len(insts), "material": label, "dxf": name in flats,
                      "size": [round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.size.Z, 1)],
                      "grams_each": round(solid.volume / 1000 * density)}
    export_step(Compound(children=[s for _, s in placed]), str(OUT / "assembly.step"))

    every = Compound(children=[s for _, s in placed]).bounding_box()
    facts = {
        "width": round(every.size.X, 1), "length": round(every.size.Y, 1), "height": round(every.size.Z, 1),
        "clearance": round(v2.WHEEL_D / 2 - v1.AXLE_Z - v1.PLATE_T - 5, 1), "wheelbase": 150,
        "track": 2 * v2.WHEEL_X0 + v2.WHEEL_W, "hook": v2.HOOK_FRONT - v1.PLATE_L / 2,
        "clashes": found, "parts": info, "flats": {k: v for k, v in flats.items() if v},
    }
    holes = [{"x": x, "y": y, "d": dia, "for": w} for x, y, dia, w in v2.hole_table()]
    (OUT.parent / "models.js").write_text(
        "(window.VER=window.VER||{}).v3=" + json.dumps({"models": models, "facts": facts, "holes": holes}, separators=(",", ":")) + "\n",
        encoding="utf-8")
    print(json.dumps({k: v for k, v in facts.items() if k != "parts"}, indent=1))
    made = {k: (v["qty"], v["grams_each"]) for k, v in info.items()}
    print(made, "total g", sum(q * g for q, g in made.values()),
          "body g", sum(v["qty"] * v["grams_each"] for v in info.values() if v["material"].startswith("GI")))


if __name__ == "__main__":
    main()
