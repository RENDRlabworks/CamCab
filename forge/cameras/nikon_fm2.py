"""
Nikon FM2 (1982), silver chrome, with the Nikkor 50 mm f/1.4 AI-S.

Measured from studio photos of two bodies seen from every side, a straight front view and a
straight top view, and from a studio photo of the lens. The serial numbers are made up.
"""

from kit import *
from parts import *

ZONES = {
    "chrome": "chrome#e1e4e8",
    "front": "chrome#e3e7e9",
    "bottom": "chrome#b7bbbd",
    "black": "plastic-smooth~0.83#111716",
    "door": "satin-black~0.76#101713",
    "satin": "satin-black~0.68#0f1516",
    "dial": "matte-black",
    "skin": "leatherette#182020",
    "bright": "chrome-bright#aaadad",
    "turned": "chrome-turned#d2d6d9",
    "steel": "steel#d3d4d3",
    "gold": "brass",
    "cream": "enamel-white#efe6d2",
    "window": "window",
    "eye": "window-blue",
    "void": "void",
    "counter": "matte-black",
    "lens": "satin-black~0.71#120b12",
    "rubber": "rubber~0.66#0f0b11",
    "silver": "aluminium#e3e0e6",
    "inner": "lens-black#1d191f",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkcut": "ink-black#9b9da0",
    "dialink": "ink-white",
    "inkred": "ink-red#e2391f",
    "lensink": "ink-white",
    "lensdark": "ink-black",
    "inkorange": "ink-orange#ee6a2c",
    "inkyellow": "ink-yellow#e6b51c",
    "inkblue": "ink-blue#2c6fc4",
    "inkgreen": "ink-green#b9bd22",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
}

FACTORY = "chrome"
ROLES = {
    "metal": ["chrome", "front", "bottom"],
    "base": ["bottom"],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": ["lens"],
    "barrel-ink": ["lensink", "inkmakerlens", "inkmodellens"],
}

# Half the width and half the depth of the top plate, and its height
W, D, DECK = 70.8, 15.7, 67.5
# Middle of the lens, and the plane its mount rests on
AX, AY, FLANGE = 11.1, 32.4, 34.2
# Front of the lens housing
FACE = 27.7

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def build(m):
    shell(m)
    housing(m)
    prism(m)
    shoe(m)
    shutter_dial(m)
    release(m)
    wind_lever(m)
    counter(m)
    rewind(m)
    front_controls(m)
    lettering_on_body(m)
    back(m)
    if m.hero:
        underneath(m)
    lens(m)
    mend(m)


def mend(m):
    """Gives the few points that lost their direction where roundings meet the direction of their faces."""
    for part in m.parts:
        lost = ~(np.linalg.norm(part.n, axis=1) > 1e-6)
        if lost.any():
            face = np.cross(part.v[part.f[:, 1]] - part.v[part.f[:, 0]], part.v[part.f[:, 2]] - part.v[part.f[:, 0]])
            total = np.zeros_like(part.v)
            for k in range(3):
                np.add.at(total, part.f[:, k], face)
            size = np.linalg.norm(total, axis=1, keepdims=True)
            part.n[lost] = np.where(size > 1e-9, total / np.maximum(size, 1e-9), [0.0, 1.0, 0.0])[lost]


def fine(m, part, edges, radius):
    """Small roundings that cannot be seen from across the room are left out on the rack."""
    return soft(part, edges, radius) if m.hero else part


def closed(shape, thick, **options):
    """A slab that can be seen from behind as well."""
    v, n, f = flat(shape, print=False)
    return merge([slab(shape, thick, **options), (v, -n, f[:, ::-1])])


# -- Body ------------------------------------------------------------------

BEND = 10.5  # how round the body goes from the front to its ends
END = 71.0  # where the covering of the door stops, short of the lock
SEAM = 0.0  # the door meets the body here


def octagon(grow, y0, y1, *, radius=6.0, front=9.1, rear=8.4):
    """The body from above: a long box with its four corners cut off. grow makes it larger all round."""
    w, d = W + grow, D + grow
    points = [(w, front), (61.1, d), (-61.1, d), (-w, front), (-w, -rear), (-61.0, -d), (61.0, -d), (w, -rear)]
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    shape = Polygon(*[(x, -z) for x, z in points], align=None)
    return extrude(seen * fillet(shape.vertices(), radius), amount=y1 - y0, dir=(0, 1, 0))


def shell(m):
    base_plate(m)
    m.add(octagon(-0.1, 4.7, 7.7, radius=BEND), "door")
    m.add(octagon(0, 7.6, 53.3, radius=BEND) - block(-90, 90, 0, 60, -40, SEAM - 0.3), "skin")
    m.add(octagon(-0.1, 53.2, 55.7, radius=BEND), "door")
    top = octagon(0, 55.55, DECK, radius=7.0)
    top = soft(top, edges_at(top, DECK), 0.8)
    m.add(fine(m, top, edges_at(top, 55.55), 0.15), "chrome")
    # The top plate runs up into the prism at the back without a seam
    m.add(block(AX - 20.7, AX + 20.7, 66.6, DECK, -D, -D + 2), "chrome")
    # Seams in the black strip below the top plate
    for x in (-45.4, 45.9):
        m.add(block(x - 0.15, x + 0.15, 53.3, 55.6, D - 0.5, D - 0.1), "void", shade="point")
    for side in (-1, 1):
        m.mesh(place(screw(1.15, height=0.3, cross=True, turn=25 * side, dome=0.25), at=(side * W, 57.3, -5.7), axis="x" if side > 0 else "-x"), "bright", shade="point")
        strap_eye(m, side)


def strap_eye(m, side):
    """A polished knob on the slanted corner. The hole for the ring runs along the corner."""
    out = np.array([side * 0.62, 0, 0.785])
    along = np.array([side * -0.785, 0, 0.62])
    at = np.array([side * 66.9, 55.6, 12.7]) + out * 1.5
    r = 3.7
    arc = [(r * math.sin(a), -r * math.cos(a)) for a in np.linspace(math.asin(1.55 / r), math.pi - math.asin(1.55 / r), 15 if m.hero else 6)]
    deep = arc[-1][1] - 0.35
    turn = np.column_stack([out, np.cross(along, out), along])
    m.mesh(place(lathe([(1.25, -deep), *arc, (1.25, deep), (1.25, -deep)], segments=44 if m.hero else 12, bevel=0.2), at=at, matrix=turn), "bright", shade="point")
    foot = np.column_stack([along, np.cross(out, along), out])
    m.mesh(place(lathe([(4.3, 0), (4.3, 1.0), (3.95, 1.35), (3.0, 1.45)], segments=36 if m.hero else 14, bevel=0.1), at=at - out * 3.0, matrix=foot), "bright", shade="point")


# -- Lens housing and mount --------------------------------------------------


def housing_outline(shrink=0.0):
    """The silver casting around the mount as seen from the front, measured from the lens axis."""
    side = [(24.0, 34.0), (25.8, 33.2), (26.7, 31.3), (28.0, 24.6), (28.8, 19.6), (29.9, 15.2), (30.5, 11.6), (31.3, 5.6), (31.65, -0.4), (31.5, -6.4), (30.9, -12.2), (29.9, -17.4), (28.6, -22.0), (27.2, -26.2), (25.6, -28.2), (22.8, -29.1), (18.0, -30.1), (10.6, -31.4), (0, -32.2)]
    shape = sg.Polygon(side + [(-x, y) for x, y in side[-2::-1]])
    return shapely.affinity.translate(shape.buffer(-shrink) if shrink else shape, AX, AY)


def smooth_face(shape, z0, z1, keep=0.35, lean=0.0):
    """
    Extrudes an outline whose long curves should shade as curves: drawn with splines between
    its corners. With lean its walls draw in toward the front by that many degrees.
    """
    points = np.array(shape.exterior.coords)[:-1]
    step = np.diff(np.vstack([points[-1], points, points[0]]), axis=0)
    turn = np.degrees(np.abs((np.arctan2(step[1:, 1], step[1:, 0]) - np.arctan2(step[:-1, 1], step[:-1, 0]) + np.pi) % (2 * np.pi) - np.pi))
    corners = [i for i in range(len(points)) if turn[i] > keep * 100]
    if len(corners) < 2:
        edge = Wire([Spline(*[tuple(p) for p in points], periodic=True)])
    else:
        lines = []
        for a, b in zip(corners, corners[1:] + [corners[0] + len(points)]):
            run = [tuple(points[i % len(points)]) for i in range(a, b + 1)]
            lines.append(Line(run[0], run[1]) if len(run) == 2 else Spline(*run))
        edge = Wire(lines)
    face = Plane(origin=(0, 0, z0)) * Face(edge)
    if lean:
        try:
            return extrude(face, amount=z1 - z0, dir=(0, 0, 1), taper=lean)
        except Exception:
            pass
    return extrude(face, amount=z1 - z0, dir=(0, 0, 1))


def housing(m):
    outline = housing_outline()
    # Black chassis behind the casting, a little larger all round
    chassis = smooth_face(housing_outline(-0.5), D - 3, 23.6) & block(-60, 60, 0.25, 66.3, 0, 30)
    m.add(fine(m, chassis, [e for e in chassis.edges() if e.bounding_box().min.Z > 23.5 and e.length > 5], 0.4), "door")
    def casting(outline, face):
        whole = front = smooth_face(outline, 22.9, face, lean=9.5)
        # Its lower corners slope away, which leaves a round boss around the mount
        for side in (-1, 1):
            a = math.radians(-90 + side * 40.0)
            n = np.array([math.cos(a), math.sin(a)])
            p = np.array([AX, AY]) + n * 30.9
            tilt = math.radians(13)
            cut = Plane(origin=(p[0], p[1], face), x_dir=(-n[1], n[0], 0), z_dir=(n[0] * math.sin(tilt), n[1] * math.sin(tilt), math.cos(tilt)))
            front -= cut * Pos(0, 0, 10) * Box(80, 60, 20)
        return front + (Pos(AX, AY, 25) * Cylinder(33.4, 2 * (face - 25)) & whole)

    front = casting(outline, FACE)
    # Only its face is bare metal, the flanks are painted black like the chassis
    m.add(casting(housing_outline(-0.18), FACE - 0.7), "door")
    rim = [e for e in front.edges() if e.bounding_box().min.Z > 23.2 and (e.center() - Vector(AX, AY, e.center().Z)).length > 5 and e.length > 3]
    front = soft(front, [e for e in rim if e.bounding_box().max.Y < 1.5], 1.4)
    rim = [e for e in front.edges() if e.bounding_box().min.Z > FACE - 0.01 and e.bounding_box().max.Y > 20 and (e.center() - Vector(AX, AY, FACE)).length > 5]
    m.add(soft(front, rim, 0.5), "front")
    m.mesh(place(screw(1.3, height=0.35, cross=True, turn=20, dome=0.25), at=(AX, 63.95, FACE)), "bright", shade="point")
    m.mesh(label(disc2d(1.02), (AX + 26.8, 49.36, FACE)), "ink", shade="point")
    # Tab that folds under the chassis, with its screw
    tab = sg.Point(AX, 23.2).buffer(2.75, 24).union(sg.box(AX - 2.75, 23.2, AX + 2.75, 24.6))
    m.mesh(place(slab(tab, 0.5, edge=0.1), at=(0, -0.05, 0), matrix=UP), "front")
    m.mesh(place(screw(1.25, height=0.3, cross=True, turn=10, dome=0.15), at=(AX, -0.05, 23.2), axis="-y"), "bright", shade="point")

    # Black ring that couples to the aperture ring, then the steel mount
    m.turn([(30.65, FACE - 0.2), (30.65, 31.9), (30.4, 32.15), (28.0, 32.15)], "door", at=(AX, AY, 0), bevel=0.12)
    a = math.radians(57)
    tab = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
    m.mesh(place(slab(slot2d(4.6, 3.4, 0.4), 2.1, edge=0.2), at=(AX + 29.9 * math.cos(a), AY + 29.9 * math.sin(a), 30.2), matrix=tab), "door")
    m.turn([(29.15, 31.6), (29.15, 32.5), (28.9, 32.7), (28.9, 33.3), (29.15, 33.5), (29.15, FLANGE), (22.2, FLANGE), (22.2, 31.0)], "steel", at=(AX, AY, 0), bevel=0.08, marks=0.6)


# -- Prism -------------------------------------------------------------------


def slope(dx, z):
    """Height of the two roof slopes, dx to the side of the middle."""
    return (66.4 + 0.058 * z - 0.703 * dx) / 0.709


def roof():
    """The prism cover: an upright front frame, two slopes of 45 degrees and a ridge that falls to the back."""
    rear = -D - 0.02
    ridge = [(4.4, 19.5), (5.2, 16.9), (7.2, 4.5), (12.5, rear)]
    half = [(23.0, 66.0, 33.6), (21.58, slope(21.58, 33.6), 33.6), (10.8, slope(10.8, 33.6), 33.6), (20.85, 66.0, rear), (19.77, slope(19.77, rear), rear)]
    half += [(x, slope(x, z), z) for x, z in ridge]
    return hull([(AX + s * x, h, z) for x, h, z in half for s in (-1, 1)])


def panel(shrink=0.0):
    """Where the covering lies on the roof, seen from above in (x, z)."""
    half = [(5.1, 15.9), (12.3, 30.6), (19.5, 30.8), (19.9, 18.8), (19.35, 7.8), (18.5, -4.1), (17.6, -13.5), (12.3, -13.9)]
    shape = sg.Polygon([(AX + x, z) for x, z in half] + [(AX - x, z) for x, z in reversed(half)])
    return shape.buffer(-0.9 - shrink, 6).buffer(0.9, 6)


def prism(m):
    plain = roof()
    # The front edge is rolled over so far that hardly anything of the upright step stays flat
    ahead = [e for e in plain.edges() if e.bounding_box().min.Z > 33.5 and e.bounding_box().max.Y > 66.2]
    cover = soft(plain, ahead, 1.8)
    cover = soft(cover, [e for e in cover.edges() if e.bounding_box().min.Z < -D and e.bounding_box().max.Z > 25 and e.bounding_box().max.Y > 66.2 and e.length > 30], 0.95)
    m.add(cover - (plan(panel(), 60, 100) - Pos(0, -0.55, 0) * plain), "front")
    m.add(plan(panel(0.1), 62, 100) & Pos(0, -0.18, 0) * plain, "skin")
    nose(m)
    for side in (-1, 1):
        x = AX + side * (32.0 - 0.1585 * 69.5 + 0.0436 * 30.5)
        m.mesh(place(screw(1.25, height=0.4, cross=True, turn=15 * side, dome=0.2), at=(x, 69.5, 30.5), axis="x" if side > 0 else "-x"), "bright", shade="point")


def across(points, half):
    """A profile drawn in (z, y) from the side, spread as wide as half to both sides of the prism."""
    side = Plane(origin=(AX - half, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    return extrude(side * Polygon(*points, align=None), amount=2 * half, dir=(1, 0, 0))


def nose(m):
    """The plate with the name, the lip below it and the small window for the figures on the lens."""
    corners = sg.box(AX - 20.6, 10, AX + 20.6, 39.5)
    corners = corners.buffer(-3.0, 16).buffer(3.0, 16).union(sg.box(AX - 20.6, 10, AX + 20.6, 30))
    plate = across([(28, 70.55), (39.5, 70.55), (38.3, 82.0), (33.6, 83.7), (28, 85.7)], 21) & plan(corners, 60, 95)
    for s in (-1, 1):
        n = np.array([s * 0.674, 0.738, 0.1085])
        n /= np.linalg.norm(n)
        cut = Plane(origin=(AX + s * 10.6, 83.7, 33.6), z_dir=tuple(n))
        plate -= cut * Pos(0, 0, 15) * Box(90, 90, 30)
    plate = fine(m, plate, [e for e in plate.edges() if e.bounding_box().min.Y > 70.6 and e.length > 4 and e.bounding_box().max.Z > 36], 0.3)
    m.add(plate, "front")

    lip = across([(32.6, 66.1), (37.1, 66.1), (39.3, 70.45), (32.6, 70.45)], 21.1)
    lip = fine(m, lip, [e for e in lip.edges() if e.length > 3 and e.bounding_box().max.Z > 36.8], 0.22)
    lip = lip - Pos(AX, AY, 35) * Cylinder(34.9, 20) - block(AX - 2.0, AX + 2.0, 64, 68.0, 34.5, 45)
    m.add(lip, "front")
    for s in (-1, 1):
        x0, x1 = sorted((AX + s * 19.8, AX + s * 23.2))
        end = block(x0, x1, 64.2, 66.6, 32.2, 33.4)
        m.add(fine(m, end, [e for e in end.edges() if e.bounding_box().max.Z > 33.2], 0.25), "front")
    m.add(block(AX - 21.0, AX + 21.0, 64.2, 66.3, 27.5, 32.6) - Pos(AX, AY, 35) * Cylinder(33.0, 30), "door")
    m.add(block(AX - 2.1, AX + 2.1, 65.6, 68.0, 33.0, 37.4), "door", shade="point")
    m.mesh(place(flat(slot2d(2.2, 1.1, 0.3)), at=(AX, 66.7, 37.45)), "window")

    lean = math.atan2(1.2, 11.45)
    face = np.array([[1.0, 0, 0], [0, math.cos(lean), math.sin(lean)], [0, -math.sin(lean), math.cos(lean)]])
    y = 75.0
    m.mesh(place(flat(nikon()), at=(AX + 0.7, y, 39.5 - (y - 70.55) * math.tan(lean) + 0.035), matrix=face), "inkmaker", shade="point")


def nikon():
    """The name on the prism, traced from the front photo: in pixels of an enlargement, about the middle of the word."""
    n = sg.Polygon([(80, 88), (142, 88), (251, 236), (251, 88), (291, 88), (289, 280), (224, 280), (117, 134), (114, 280), (76, 280)])
    i = sg.box(360, 88, 404, 122).union(sg.box(360, 146, 402, 280))
    k = sg.box(472, 88, 509, 280).union(sg.Polygon([(505, 205), (574, 146), (625, 146), (551, 205), (637, 280), (583, 280)]))
    circle = sg.Point(0, 0).buffer(1, 40)
    place_ = lambda x, y, rx, ry: shapely.affinity.translate(shapely.affinity.scale(circle, rx, ry), x, y)
    o = place_(746, 214, 94.5, 72).difference(place_(745, 214, 55, 47))
    arch = place_(985, 212, 65, 70).difference(place_(975, 214, 41, 47)).intersection(sg.box(925, 100, 1100, 214))
    ar = sg.box(888, 146, 926, 280).union(arch).union(sg.box(1014, 205, 1050, 280))
    word = shapely.ops.unary_union([n, i, k, o, ar])
    return shapely.affinity.affine_transform(word, [1 / 36.8, 0, 0, -1 / 36.8, -565 / 36.8, 184 / 36.8])


def shoe(m):
    """Accessory shoe bent from sheet, on a black foot, with the middle contact and the one for the ready light."""
    x, top, under, floor, low = AX, 90.5, 89.45, 87.15, 86.3
    foot = [(8.3, 86.35, 3.3), (8.6, 85.4, 3.2), (9.9, 86.35, -12.4), (12.55, 79.95, -14.35), (6.0, 80.0, 3.0)]
    foot = hull([(x + s * a, y, z) for s in (-1, 1) for a, y, z in foot])
    m.add(fine(m, foot, [e for e in foot.edges() if e.bounding_box().max.Z < -12 and e.length > 5], 0.25), "door")
    m.add(block(x - 9.0, x + 9.0, low, floor - 0.05, -12.0, 3.4), "steel")
    for s in (-1, 1):
        wall = sg.box(0, low, 10.3, top).buffer(-1.45, 6).buffer(1.45, 6).union(sg.box(0, low, 6, top))
        hollow = sg.box(-1, floor, 9.25, under).buffer(-0.45, 4).buffer(0.45, 4).union(sg.box(-1, floor, 4, under))
        rail = wall.difference(hollow).difference(sg.box(-1, floor + 0.2, 6.35, 95)).difference(sg.box(-1, low - 1, 4.2, floor + 0.2))
        rail = shapely.affinity.translate(shapely.affinity.scale(rail, s, 1, origin=(0, 0)), x, 0)
        m.mesh(place(closed(rail, 15.8, edge=0.18), at=(0, 0, -11.8)), "chrome")
        # Bright tab folded down behind each rail
        tab = block(min(x + s * 4.35, x + s * 9.7), max(x + s * 4.35, x + s * 9.7), low - 0.75, floor + 0.02, -12.75, -9.0)
        m.add(fine(m, tab, [e for e in tab.edges() if e.bounding_box().max.Z < -12.7 and e.bounding_box().min.Y > floor - 0.1], 0.45), "steel")
    # Floor plate with its front edge folded down, and the insulator with the contacts
    sheet = block(x - 6.6, x + 6.6, floor - 1.1, floor + 0.28, -9.6, 4.15)
    m.add(soft(sheet, [e for e in edges_at(sheet, floor + 0.28) if e.bounding_box().min.Z > 4], 0.4), "steel")
    m.add(block(x - 6.4, x + 6.4, low - 0.6, floor - 0.6, 3.0, 4.05), "door")
    core = sg.box(x - 4.25, -12.6, x + 4.25, -4.0).union(sg.Point(x, -4.0).buffer(4.25, 28))
    m.mesh(place(slab(core, 1.4, edge=0.08), at=(0, floor - 1.05, 0), matrix=UP), "door")
    for dx, z, r in ((0.0, -5.0, 2.3), (2.45, -10.5, 1.15)):
        m.turn([(r, 0), (r, 0.1), (0, 0.16)], "turned", at=(x + dx, floor + 0.34, z), axis="y", bevel=0.03, marks=0.8)


# -- Top ---------------------------------------------------------------------


def seen_from_above(m, shape, x, y, z, zone, turn=0.0):
    m.mesh(label(shape, (x, y, z), "y", turn=turn), zone, shade="point")


def tapered(shape, end=0.72):
    """Figures on the shutter dial get smaller toward its middle. The word reads from the rim inward."""
    if shape.is_empty:
        return shape
    x0, _, x1, _ = shape.bounds
    return shapely.transform(shape, lambda p: np.column_stack([p[:, 0], p[:, 1] * (1 - (1 - end) * (p[:, 0] - x0) / max(4.4, x1 - x0))]))


def shutter_dial(m):
    x, z, y = -26.2, 1.6, DECK
    face = 11.4
    m.turn([(12.35, 0), (12.35, 1.2), (11.9, 1.8), (11.2, 2.8), (11.1, 3.0), (11.1, 6.7)], "satin", at=(x, y, z), axis="y", bevel=0.15)
    m.turn([(10.9, 6.4), (11.85, 6.42), (12.0, 6.6), (12.0, 10.95), (11.9, 11.2), (11.55, 11.55), (11.4, 11.6), (10.75, 11.6), (10.6, 11.3), (10.45, 11.3)], "satin", at=(x, y, z), axis="y", bevel=0, teeth=(33, 0.95, 6.4, 11.6, "scallop"))
    top = y + face
    m.turn([(10.5, face - 0.3), (10.4, face), (0, face)], "dial", at=(x, y, z), axis="y", bevel=0.1, marks=0.35)
    m.turn([(2.55, 0), (2.55, 0.42), (2.3, 0.56), (0, 0.56)], "turned", at=(x, top, z), axis="y", bevel=0.08, marks=1.0)
    for s in (-1, 1):
        seen_from_above(m, disc2d(0.42), x + s * 1.1, top + 0.56, z + s * 1.05, "void")

    speeds = ["B", "1", "2", "4", "8", "15", "30", "60", "125", "250", "500", "1000", "2000", "4000", "X200"]
    for i, text in enumerate(speeds):
        a = 88 + i * 18.68
        shape = tapered(lettering(text, 1.78, "Barlow-Medium", align="left", stretch=1.0, bold=0.1, spacing=0.03))
        t = math.radians(a)
        px, pz = x - 9.65 * math.cos(t), z + 9.65 * math.sin(t)
        seen_from_above(m, shape, px, top, pz, "inkred" if text in ("125", "X200") else "dialink", a + 180)
    # Film speed window
    asa = lettering("ASA/ISO", 1.6, "BarlowCondensed-Medium", bold=0.09, spacing=0.05)
    t = math.radians(70)
    seen_from_above(m, asa, x - 6.55 * math.cos(t), top, z + 6.55 * math.sin(t), "dialink", 60)
    r0, r1, a0, a1 = 4.9, 9.05, 8.5, 60.5
    arc = lambda r, a, b: [(r * math.cos(math.radians(k)), r * math.sin(math.radians(k))) for k in np.linspace(a, b, 14)]
    pane_ = sg.Polygon(arc(r1, a0, a1) + arc(r0, a1, a0)).buffer(-0.5).buffer(0.5)
    seen_from_above(m, pane_.difference(pane_.buffer(-0.09)), x, top, z, "inkcut")
    for text, a, zone in (("200", 51, "dialink"), ("400", 33, "inkred"), ("800", 16, "dialink")):
        t = math.radians(a)
        shape = tapered(lettering(text, 1.75, "Barlow-Medium", bold=0.06), 0.85)
        shape = shapely.affinity.rotate(shape, 180, origin=(0, 0))
        seen_from_above(m, shape, x - 6.75 * math.cos(t), top, z + 6.75 * math.sin(t), zone, a + 180)
    for a in (11, 21.5, 27, 39, 44.5, 56):
        t = math.radians(a)
        seen_from_above(m, disc2d(0.2), x - 8.6 * math.cos(t), top, z + 8.6 * math.sin(t), "dialink")
    t = math.radians(33.5)
    seen_from_above(m, sg.Polygon([(-0.1, -0.5), (-0.1, 0.5), (-1.1, 0)]), x - 10.35 * math.cos(t), top, z + 10.35 * math.sin(t), "inkred", 33.5)

    for a in (76, -100):
        t = math.radians(a)
        m.mesh(place(screw(0.85, height=0.15, cross=True, turn=10), at=(x + 11.02 * math.cos(t), y + 5.0, z + 11.02 * math.sin(t)), matrix=np.column_stack([[-math.sin(t), 0, math.cos(t)], [0, -1.0, 0], [math.cos(t), 0, math.sin(t)]])), "satin", shade="point")
    seen_from_above(m, sg.box(-0.68, -0.42, 0.68, 0.42), -12.4, DECK, 1.3, "ink")


def release(m):
    x, z, y = -43.6, 10.45, DECK
    m.turn([(5.7, 0), (5.7, 0.9), (6.85, 2.7), (6.85, 7.6), (6.45, 8.05), (5.3, 8.05), (4.75, 7.6), (4.75, 6.4)], "satin", at=(x, y, z), axis="y", bevel=0.22)
    m.turn([(4.5, 6.0), (4.5, 9.3), (4.25, 9.65), (1.75, 9.65), (1.45, 9.3), (1.3, 7.6), (0, 7.6)], "turned", at=(x, y, z), axis="y", bevel=0.12, marks=1.0)
    m.turn([(1.02, 7.0), (0.95, 8.6), (0, 8.7)], "steel", at=(x, y, z), axis="y", bevel=0.05)


def lever_outline():
    """The wind lever from above in (x, z), traced from the top photo: the metal arm and its black tip."""
    outer = [(-61.6, -6.4), (-58.2, -9.8), (-54.2, -13.2), (-50.2, -15.3), (-48.6, -15.6)]
    inner = [(-41.4, -8.4), (-44.1, -5.8), (-46.4, -2.5), (-47.3, 1.5)]
    arm = sg.Point(-55.8, 0.35).buffer(8.5, 48).union(sg.Polygon([(-55.8, 0.35), *outer, *inner]).buffer(0))
    tip = [(-41.3, -8.3), (-38.4, -9.2), (-34.9, -9.8), (-30.5, -10.9), (-26.9, -12.0), (-24.4, -13.0), (-23.3, -14.4), (-23.3, -16.6), (-23.9, -18.3), (-25.4, -18.75), (-28.5, -18.6), (-34.9, -17.7), (-41.5, -16.9), (-48.7, -15.5)]
    return arm.buffer(0.5, 6).buffer(-0.5, 6), sg.Polygon(tip).buffer(-0.6, 6).buffer(0.6, 6)


def loft(loops):
    """A smooth skin over closed outlines of equally many points, closed at both ends."""
    p = np.array(loops)
    rows, wide = p.shape[:2]
    v = p.reshape(-1, 3)
    i, j = (k.ravel() for k in np.meshgrid(np.arange(rows - 1), np.arange(wide), indexing="ij"))
    a, b = i * wide + j, i * wide + (j + 1) % wide
    f = np.concatenate([np.stack([a, b, a + wide], 1), np.stack([b, b + wide, a + wide], 1)])
    for row in (0, rows - 1):
        o = row * wide
        f = np.concatenate([f, np.stack([np.full(wide - 2, o), o + np.arange(1, wide - 1), o + np.arange(2, wide)], 1)])
    cross = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    turned = np.einsum("ij,ij->i", cross, v[f].mean(1) - v.mean(0)) < 0
    f[turned] = f[turned][:, ::-1]
    cross[turned] *= -1
    n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], cross)
    size = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.where(size > 1e-9, n, v - v.mean(0))
    return v, n / np.linalg.norm(n, axis=1, keepdims=True), f


def lever_tip(fine=True):
    """The moulded tip: a wedge with its ridge at the back, falling toward the front and toward the arm."""
    slices, corner, around_ = (16, 5, 44) if fine else (6, 2, 14)
    x = [-48.9, -46.0, -41.3, -38.4, -34.9, -30.5, -26.9, -23.2]
    front = [-14.9, -12.7, -8.2, -9.1, -9.8, -10.9, -12.0, -13.4]
    rear = [-15.9, -16.1, -16.9, -17.4, -17.8, -18.4, -18.7, -18.6]
    lip = [73.2, 73.5, 74.1, 74.5, 75.0, 75.3, 75.5, 75.6]
    ridge = [73.4, 74.6, 76.6, 77.8, 77.8, 77.7, 77.6, 77.5]
    loops = []
    end = [(1.4 * math.sin(t), 1.4 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, corner)]
    stations = [(q, 0.0) for q in np.linspace(x[0], x[-1] - 1.4, slices)] + [(x[-1] - 1.4 + a, b) for a, b in end[1:]]
    for at, inset in stations:
        f, r, low, high = (float(np.interp(at, x, q)) for q in (front, rear, lip, ridge))
        crest = min(r + 2.3, (f + r) / 2)
        shape = sg.Polygon([(f, 69.5), (f, low), (crest, high), (r + 0.25, high - 1.3), (r, 69.5)])
        round_ = min(0.9, (f - r) * 0.3)
        shape = shape.buffer(-round_ - inset, 8).buffer(round_, 8)
        ring = shape.exterior
        start = ring.project(sg.Point(f, 69.5))
        points = [ring.interpolate((start + ring.length * k / around_) % ring.length) for k in range(around_)]
        loops.append([(at, q.y, q.x) for q in points])
    return loft(loops)


def wind_lever(m):
    x, z, y = -55.8, 0.35, DECK
    arm, tip = lever_outline()
    m.turn([(8.9, 0), (8.9, 1.5), (8.5, 1.9), (7.9, 2.0), (7.9, 3.3)], "satin", at=(x, y, z), axis="y", bevel=0.12)
    m.mesh(place(slab(arm, 1.85, edge=0.3, steps=3), at=(0, y + 3.1, 0), matrix=UP), "satin")
    m.mesh(lever_tip(m.hero), "black")
    m.turn([(8.35, 4.8), (8.35, 5.9)], "satin", at=(x, y, z), axis="y", bevel=0)
    m.turn([(8.5, 5.8), (8.6, 6.05), (8.45, 6.45), (7.6, 7.1), (7.3, 7.15), (7.2, 6.8)], "bright", at=(x, y, z), axis="y", bevel=0.12)
    cap = Pos(x, y + 6.5, z) * Rot(-90, 0, 0) * Cylinder(7.22, 0.9)
    m.add(fine(m, cap, edges_at(cap, y + 6.95), 0.2), "skin")
    # Catch for multiple exposures
    tab = sg.Polygon([(-60.4, 7.6), (-62.6, 10.3), (-63.3, 10.3), (-65.8, 7.9), (-65.8, 7.2), (-63.9, 3.0), (-61.0, 3.0)]).buffer(-0.3).buffer(0.3)
    m.mesh(place(slab(tab, 2.6, edge=0.4, steps=3), at=(0, y + 0.1, 0), matrix=UP), "black")
    for k in (-1, 0, 1):
        ridge = shapely.affinity.rotate(sg.box(-0.22, -1.6, 0.22, 1.6), -40, origin=(0, 0))
        m.mesh(place(slab(ridge, 0.4, edge=0.12, steps=1), at=(-63.1 + k * 0.82, y + 2.6, 7.4 - k * 0.7), matrix=UP), "black", shade="point")


def counter(m):
    """The window with the number of the picture. A new film stands at S."""
    x, z, y = -55.6, 11.8, DECK
    m.mesh(place(flat(slot2d(8.0, 4.0, 0.25)), at=(x, y + 0.02, z), axis="y"), "counter")
    rim = slot2d(8.5, 4.5, 0.45).difference(slot2d(7.9, 3.9, 0.25))
    m.mesh(place(slab(rim, 0.14, edge=0.05), at=(x, y - 0.02, z), axis="y"), "chrome", shade="point")
    seen_from_above(m, lettering("S", 1.55, "Barlow-Medium", bold=0.12), -55.4, y + 0.03, 11.35, "dialink")
    seen_from_above(m, disc2d(0.24), -53.8, y + 0.03, 11.6, "dialink")
    seen_from_above(m, lettering("0", 1.5, "Barlow-Medium", bold=0.08), -52.35, y + 0.03, 11.1, "inkred", 8)
    seen_from_above(m, sg.Polygon([(-0.5, 0.5), (0.5, 0.5), (0.32, -0.45), (-0.32, -0.45)]), -55.6, y + 0.04, 13.25, "dialink")


def rewind(m):
    """The rewind knob with its crank folded into the cap, and the lock that keeps the back from opening."""
    x, z, y = 53.2, -0.7, DECK
    m.turn([(12.9, 0), (12.9, 1.4), (12.6, 1.65), (10.95, 2.4), (10.5, 2.5), (10.45, 3.4), (10.15, 3.65), (9.1, 3.65)], "satin", at=(x, y, z), axis="y", bevel=0.14)
    m.turn([(9.0, 3.5), (9.0, 4.2), (9.45, 4.3), (9.6, 4.45), (9.6, 5.98), (9.5, 6.08), (9.6, 6.18), (9.6, 7.95), (9.9, 8.1), (10.05, 8.25), (10.05, 8.5), (9.8, 8.6), (9.8, 8.9)], "satin", at=(x, y, z), axis="y", bevel=0.05)

    # Everything on the cap is drawn along the crank: s from the tipped end to the other, h up from the deck
    a = math.radians(26.9)
    along = np.array([-math.cos(a), 0, math.sin(a)])
    axes = np.column_stack([along, np.array([0, 1.0, 0]), np.cross(along, [0, 1.0, 0])])

    def fold(outline, wide, zone, r=0.0, **options):
        part = extrude(Plane.XY * Polygon(*outline, align=None), amount=wide / 2, both=True)
        part = fine(m, part, part.edges(), r) if r else part
        steps = (0.03, 0.2, 0.2) if m.hero else (0.2, 0.6, 1.2)
        m.mesh(place(tessellate(part, *steps), at=(x, y, z), matrix=axes), zone, **options)

    cap = revolve(Plane.XY * Polygon((0, 8.6), (9.98, 8.6), (9.98, 9.1), (7.9, 10.02), (0, 10.02), align=None), Axis.Y)
    cap = soft(cap, [e for e in cap.edges() if e.bounding_box().min.Y > 9], 0.12)
    cap -= Pos(0.4, 10.3, 0) * Box(24, 2.4, 5.55)
    m.mesh(place(tessellate(cap, *((0.03, 0.18, 0.2) if m.hero else (0.2, 0.6, 1.2))), at=(x, y, z), matrix=axes), "satin")
    fold([(9.3, 8.75), (6.35, 10.22), (-3.75, 10.22), (-6.05, 11.9), (-7.25, 10.95), (-6.9, 10.35), (-6.0, 10.75), (-4.3, 9.4), (-3.6, 9.15), (9.3, 8.6)], 5.25, "chrome", 0.12)
    lean = math.atan2(1.68, 2.3)
    flat_ = np.column_stack([along * math.cos(lean) + [0, -math.sin(lean), 0], axes[:, 2], along * math.sin(lean) + [0, math.cos(lean), 0]])
    rivet = np.array([x, y + 11.06, z]) - along * 4.9
    m.mesh(place(lathe([(0.95, 0), (0.95, 0.03), (0.78, 0.03)], bevel=0), at=rivet, matrix=flat_), "void", shade="point", seen="hero")
    m.mesh(place(lathe([(0.78, 0), (0.78, 0.09), (0.65, 0.14), (0, 0.16)], bevel=0.03), at=rivet, matrix=flat_), "bright", shade="point")
    # The ribbed handle hangs over the rim
    ribs_ = [(1.95 * math.cos(t), 1.55 * math.sin(t)) for t in np.linspace(0, math.pi, 8)]
    grip = shapely.ops.unary_union([sg.Point(p).buffer(0.42, 5) for p in ribs_] + [sg.Polygon(ribs_), sg.box(-2.2, -0.5, 2.2, 0.2)])
    m.mesh(place(closed(grip, 5.3, edge=0.12), at=np.array([x, y + 5.3, z]) - along * 9.0, matrix=np.column_stack([axes[:, 2], -along, [0, 1.0, 0]])), "chrome", shade="point")
    arrow = brush([(-5.35, 2.2), (-4.2, 4.0), (-2.7, 5.1), (-1.0, 5.55), (0.1, 5.65)], 0.42).union(sg.Polygon([(-0.45, 6.5), (1.2, 5.55), (-0.3, 4.95), (0.05, 5.65)]))
    seen_from_above(m, arrow, x, y + 10.03, z, "cream")

    tab = hull([(px, y - 0.05, pz) for px, pz in ((61.0, 1.95), (67.1, 1.6), (67.1, -2.9), (61.0, -3.3))] + [(px, y + 4.85, pz) for px, pz in ((62.6, 1.55), (65.75, 1.25), (65.75, -2.5), (62.6, -2.8))])
    m.add(soft(tab, [e for e in tab.edges() if e.bounding_box().max.Y > y + 1], 0.45), "satin")
    pointer = brush([(0, 1.35), (0, -0.2)], 0.75, smooth=False).union(sg.Polygon([(-0.85, -0.1), (0.85, -0.1), (0, -1.35)]))
    seen_from_above(m, pointer.difference(pointer.buffer(-0.13)), 64.2, y + 4.87, -0.62, "inkcut")
    # Where the film lies in the body
    plane = disc2d(0.92, inner=0.68).union(sg.box(-2.15, -0.12, -0.9, 0.12)).union(sg.box(0.9, -0.12, 2.15, 0.12))
    seen_from_above(m, plane, 37.9, DECK, -12.8, "ink")


# -- Front -------------------------------------------------------------------


def front_controls(m):
    z = D - 0.35

    # Self-timer: the arm with its cream line, and a leather covered boss
    x, y = -27.5, 16.55
    arm = sg.Polygon([(-34.1, 30.4), (-33.4, 31.2), (-29.0, 31.2), (-28.4, 30.6), (-27.9, 23.3), (-26.4, 21.4), (-24.0, 19.6), (-31.6, 12.6), (-33.4, 16.0), (-34.2, 19.0)])
    arm = arm.union(sg.Point(x, y).buffer(5.1, 32)).buffer(0.4).buffer(-0.4)
    m.mesh(place(slab(arm, 2.9, edge=0.5, steps=3), at=(0, 0, z)), "black")
    m.mesh(place(slab(slot2d(4.3, 9.2, 0.5, at=(-31.1, 26.2)), 1.7, edge=0.6, steps=3), at=(0, 0, z + 2.5)), "black")
    m.mesh(place(slab(slot2d(1.3, 7.6, 0.3, at=(-31.25, 26.0)), 0.22, edge=0.08), at=(0, 0, z + 4.15)), "cream", shade="point")
    m.turn([(4.6, 2.5), (4.3, 4.3), (3.75, 4.85), (3.2, 4.85), (3.05, 4.5), (0, 4.5)], "black", at=(x, y, z), bevel=0.2)
    pad = Pos(x, y, z + 4.55) * Cylinder(3.0, 0.4)
    m.add(fine(m, pad, [e for e in pad.edges() if e.bounding_box().min.Z > z + 4.7], 0.12), "skin")

    # Depth of field and mirror lever, close to the housing
    grip = slot2d(5.5, 6.6, 0.4, at=(-24.1, 40.9))
    m.mesh(place(slab(grip, 4.6, edge=0.4, steps=2), at=(0, 0, z)), "black")
    for i in range(4):
        m.mesh(place(slab(slot2d(0.62, 6.2, 0.2, at=(-26.2 + i * 1.0, 40.9)), 0.5, edge=0.18, steps=2), at=(0, 0, z + 4.5)), "black", shade="point")
    m.mesh(place(slab(slot2d(3.1, 10.0, 0.5, at=(-23.0, 33.2)), 3.4, edge=0.4, steps=2), at=(0, 0, z)), "black")

    # Lens release: a chrome tube in a tall black post that is flat toward the housing
    x, y = 46.5, 32.1
    post = sg.Point(x, y).buffer(5.2, 32).union(sg.box(40.0, y - 5.2, x, y + 5.2))
    m.mesh(place(slab(post, 24.1 - z, edge=0.45, steps=3), at=(0, 0, z)), "door")
    m.turn([(3.75, 23.7), (3.75, 25.9), (3.5, 26.3), (3.2, 26.3), (3.05, 26.0), (3.05, 24.6)], "bright", at=(x, y, 0), bevel=0.12)
    m.turn([(3.08, 25.0), (2.4, 24.5), (0, 24.1)], "door", at=(x, y, 0), bevel=0.15)

    # Cap over the flash socket
    x, y = 51.86, 58.85
    m.turn([(4.35, D - 0.2), (4.35, D + 0.9)], "bright", at=(x, y, 0), bevel=0)
    m.turn([(4.4, D + 0.7), (4.75, D + 0.75), (4.85, D + 0.9), (4.85, D + 3.35), (4.75, D + 3.6), (4.2, D + 4.28), (3.85, D + 4.3)], "satin", at=(x, y, 0), bevel=0, teeth=(30, 0.4, D + 0.7, D + 3.7, "round"))
    pad = Pos(x, y, D + 4.0) * Cylinder(3.9, 0.6)
    m.add(fine(m, pad, [e for e in pad.edges() if e.bounding_box().min.Z > D + 4.2], 0.2), "skin")


def lettering_on_body(m):
    """FM2 in outline letters, traced from the front photo in pixels of an enlargement."""
    f = [(95, 102), (315, 102), (312, 199), (290, 200), (272, 164), (238, 142), (190, 139), (190, 207), (214, 205), (226, 184), (246, 178), (246, 275), (228, 275), (212, 246), (190, 240), (190, 312), (216, 320), (216, 352), (98, 352), (98, 318), (128, 312), (128, 142), (97, 140)]
    em = [(348, 102), (484, 102), (520, 236), (556, 102), (686, 102), (686, 138), (652, 143), (652, 312), (686, 318), (686, 352), (564, 352), (564, 318), (594, 312), (594, 142), (532, 352), (488, 352), (424, 142), (418, 312), (450, 318), (450, 352), (348, 352), (348, 318), (383, 312), (383, 143), (348, 138)]
    two = [(736, 198), (736, 122), (742, 107), (756, 101), (900, 101), (918, 108), (926, 124), (926, 226), (916, 246), (894, 258), (812, 282), (797, 296), (795, 316), (930, 316), (930, 352), (736, 352), (736, 268), (745, 247), (768, 233), (858, 212), (867, 200), (867, 140), (802, 140), (802, 198)]
    lines = [sg.LineString([((px - 513) / 52.9, (227 - py) / 52.9) for px, py in [*one, one[0]]]).buffer(0.15, 3) for one in (f, em, two)]
    m.mesh(label(shapely.ops.unary_union(lines), (-43.1, 60.35, D)), "inkmodel", shade="point")


# -- Back --------------------------------------------------------------------


def roll(y0, y1, low, high, step=None, rows=9, bends=9):
    """A rounded rail around the back of the door, from one end to the other. It stands out between low and high."""
    corner, path = BEND, []

    def bend(p, a, b):
        """The rounded corner at p between the directions to a and b."""
        u, w = (np.array(q, float) - p for q in (a, b))
        u, w = u / np.linalg.norm(u), w / np.linalg.norm(w)
        half = math.acos(np.clip(u @ w, -1, 1)) / 2
        mid = p + (u + w) / np.linalg.norm(u + w) * corner / math.sin(half)
        first, last = p + u * corner / math.tan(half) - mid, p + w * corner / math.tan(half) - mid
        turn = math.pi - 2 * half
        return [(mid + (first * math.sin(turn * (1 - t)) + last * math.sin(turn * t)) / math.sin(turn), (first * math.sin(turn * (1 - t)) + last * math.sin(turn * t)) / math.sin(turn) / corner) for t in np.linspace(0, 1, bends)]

    marks = [np.array(q, float) for q in ((W, SEAM - 0.9), (W, -8.4), (61.0, -D), (-61.0, -D), (-W, -8.4), (-W, SEAM - 0.9))]
    path.append((marks[0], np.array([1.0, 0])))
    for i in range(1, 5):
        path += bend(marks[i], marks[i - 1], marks[i + 1])
        if i == 2 and step:
            path += [(np.array([x, -D]), np.array([0, -1.0])) for x in (step[1] + 0.8, step[1], step[0], step[0] - 0.8)]
    path.append((marks[5], np.array([-1.0, 0])))
    points = np.array([q for q, _ in path])
    normals = np.array([n for _, n in path])
    drop = np.zeros(len(path))
    if step:
        drop[(points[:, 0] > step[0] - 0.01) & (points[:, 0] < step[1] + 0.01) & (points[:, 1] < -D + 0.01)] = step[2]
    v, n = [], []
    for t in np.linspace(0, math.pi, rows):
        c, k = -math.cos(t), math.sin(t)
        out = low + (high - low) * k**0.55
        y = y0 + (y1 - drop - y0) * (0.5 + 0.5 * np.sign(c) * abs(c) ** 0.8)
        v.append(np.column_stack([points[:, 0] + normals[:, 0] * out, y * np.ones(len(points)), points[:, 1] + normals[:, 1] * out]))
        n.append(np.column_stack([normals[:, 0] * k, np.full(len(points), c), normals[:, 1] * k]))
    wide = len(points)
    a = (np.arange(rows - 1)[:, None] * wide + np.arange(wide - 1)[None]).ravel()
    f = np.concatenate([np.stack([a, a + 1, a + wide], 1), np.stack([a + 1, a + wide + 1, a + wide], 1)])
    v, n = np.concatenate(v), np.concatenate(n)
    n = n / np.linalg.norm(n, axis=1, keepdims=True)
    turned = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f].mean(1)) < 0
    f[turned] = f[turned][:, ::-1]
    return v, n, f


def back(m):
    """The door with its covering, the holder for the end of the film box, the eyepiece and the serial number."""
    behind = block(-90, 90, -1, 60, -60, SEAM - 0.4)
    door = (octagon(0.95, 4.95, 52.0, radius=BEND) & behind)
    m.add(door, "door")
    # Its top and bottom edges are rolled outward. The upper one steps down below the eyepiece
    detail = dict(rows=9, bends=9) if m.hero else dict(rows=5, bends=3)
    m.mesh(roll(50.35, 54.75, 0.75, 1.85, step=(-9.6, 32.8, 1.0), **detail), "door")
    m.mesh(roll(4.95, 7.75, 0.7, 1.55, **detail), "door")
    m.add(block(-9.2, 32.4, 53.0, 55.4, -D - 0.7, -10), "door")
    # The covering ends short of the lock, with round corners. Beyond it the door is bare and folds out into a thin lip
    field = extrude(Plane.XY.offset(-60) * Pos((END - 90) / 2, 29.1) * RectangleRounded(END + 90, 43.4, 2.2), amount=60 + SEAM - 5.2)
    m.add(octagon(1.15, 7.4, 50.8, radius=BEND) & (block(-90, 0, 0, 60, -60, SEAM - 2.6) + (field & block(-1, 90, 0, 60, -60, 0))), "skin")
    bare = (octagon(1.45, 6.2, 52.6, radius=BEND) - octagon(0.2, 6.0, 53.0, radius=BEND)) & block(END - 0.1, 90, 0, 60, -60, SEAM - 0.3)
    bare -= field
    m.add(fine(m, bare, [e for e in bare.edges() if e.length > 30 and e.bounding_box().max.X < W + 1], 0.3), "door")
    lip = block(W - 1.0, W + 1.8, 5.2, 55.0, SEAM - 1.2, SEAM - 0.2)
    lip = fine(m, lip, [e for e in lip.edges() if e.length < 1.2 and e.bounding_box().min.X > W + 1], 1.9)
    m.add(fine(m, lip, [e for e in lip.edges() if e.bounding_box().max.X > W + 0.5 and e.bounding_box().max.Z - e.bounding_box().min.Z < 0.01], 0.25), "door")
    # The hinge at the other end: a long middle part between two short ones
    for y0, y1 in ((3.6, 11.9), (12.25, 42.9), (43.25, 54.2)):
        m.turn([(0, y0), (1.55, y0), (1.75, y0 + 0.2), (1.75, y1 - 0.2), (1.55, y1), (0, y1)], "door", at=(-W - 0.75, 0, SEAM - 1.0), axis="y", bevel=0.12)

    # Holder for the end of the film box
    z = -(D + 1.35)
    m.add(block(-14.4, 35.9, 7.4, 43.4, z, -14), "door")
    plate = block(-10.3, 33.1, 7.8, 43.0, z - 1.55, z + 0.5)
    window = block(-4.6, 27.1, 10.8, 39.8, z - 5, z - 0.35)
    plate = fine(m, plate, [e for e in plate.edges() if e.bounding_box().max.Z < z - 1.5], 0.45) - window
    m.add(fine(m, plate, [e for e in plate.edges() if e.bounding_box().max.Z < z - 1.5 and -5 < e.center().X < 27.5 and 10 < e.center().Y < 40.2], 0.5), "door")
    m.add(block(-4.7, 27.2, 10.7, 39.9, z - 0.42, z), "dial")

    # Eyepiece: a stepped chrome collar and a black ring around the glass
    x, y = 11.33, 65.23
    m.turn([(11.45, D - 0.4), (11.45, D + 0.5), (11.25, D + 0.85), (10.65, D + 1.45), (10.5, D + 1.5), (10.4, D + 1.75), (10.4, D + 3.35), (10.1, D + 3.5), (9.2, D + 3.5)], "turned", at=(x, y, 0), axis="-z", bevel=0.08)
    m.turn([(9.9, D + 3.4), (10.3, D + 3.6), (10.4, D + 3.75), (10.4, D + 4.35), (10.15, D + 4.65), (9.4, D + 4.65), (8.9, D + 4.2), (7.65, D + 3.0), (7.6, D + 2.6)], "door", at=(x, y, 0), axis="-z", bevel=0.12)
    m.mesh(place(lathe([(7.65, 0), (6, 0.24), (4, 0.44), (2, 0.56), (0, 0.6)], bevel=0, smooth=90), at=(x, y, -D - 2.5), axis="-z"), "eye")
    m.mesh(place(screw(1.3, height=0.3, cross=True, turn=20, dome=0.2), at=(-10.78, 58.5, -D), axis="-z"), "bright", shade="point")
    m.mesh(label(engraved("7318264", 1.5, 0.24, spacing=0.27), (-39.9, 59.6, -D), "-z"), "inkmodel", shade="point")


# -- Underneath --------------------------------------------------------------


def base_plate(m):
    base = octagon(0.2, 0, 4.85, radius=9.0)
    base = soft(base, edges_at(base, 0), 0.9)
    if not m.hero:
        return m.add(base, "bottom")
    base = fine(m, base, edges_at(base, 4.85), 0.15)
    down = lambda x, z, r, deep: Pos(x, deep / 2, z) * Rot(90, 0, 0) * Cylinder(r, deep)
    base -= down(-55.36, 0, 5.5, 3.2)
    base -= down(53.2, 0.6, 7.0, 1.4)
    base -= down(11.13, 7.18, 3.4, 4.6)
    # Scoop around the rewind button, running out toward the back
    scoop = hull([(-42.4, -0.1, -6.0), (-34.6, -0.1, -6.0), (-44.8, -0.1, -14.4), (-32.2, -0.1, -14.4), (-41.6, 3.0, -6.6), (-35.4, 3.0, -6.6), (-42.3, 3.0, -11.4), (-34.5, 3.0, -11.4)])
    m.add(base - scoop, "bottom")


def underneath(m):
    def under(shape, x, z, zone, turn=0.0, y=0.0):
        m.mesh(label(shape, (x, y, z), "-y", turn=turn), zone, shade="point")

    def turned(profile, x, z, zone, y=0.0, **options):
        m.turn(profile, zone, at=(x, y, z), axis="-y", **options)

    for x, z, turn in ((-67.16, -0.1, 10), (11.27, -12.1, 25), (67.62, 0.5, -15)):
        under(disc2d(1.75, inner=1.6), x, z, "inkcut")
        m.mesh(place(screw(1.55, height=0.12, cross=True, turn=turn), at=(x, 0.02, z), axis="-y"), "steel", shade="point")
    # Socket for a tripod
    turned([(4.7, -0.1), (4.7, 0.1), (3.5, 0.1), (3.15, -0.3), (3.15, -0.9), (3.4, -1.1), (3.1, -1.4), (3.4, -1.7), (3.1, -2.0), (3.4, -2.3), (3.1, -2.6), (3.1, -4.4)], 11.13, 7.18, "steel", bevel=0)
    m.mesh(place(flat(disc2d(3.3)), at=(11.13, 4.4, 7.18), axis="-y"), "void")
    # Battery cover with its coin slot
    x, z = 31.6, 4.7
    under(disc2d(8.65, inner=8.47), x, z, "ink")
    leaf = sg.Point(0, 12.76).buffer(13.76, 64).intersection(sg.Point(0, -12.76).buffer(13.76, 64))
    under(leaf, x - 0.7, z - 0.9, "inkcut", -49)
    under(shapely.affinity.translate(shapely.affinity.scale(leaf, 0.9, 0.45), 0, -0.3), x - 0.7, z - 0.9, "steel", -49, -0.02)
    under(disc2d(0.42), 27.75, 1.35, "ink")
    # Contacts for the motor
    x, z = 53.2, 0.6
    turned([(7.4, -0.05), (7.4, 0.12), (7.0, 0.14), (6.0, -1.1), (0, -1.1)], x, z, "door", bevel=0.06)
    for dx in (-2.15, 2.15):
        for dz in (-2.15, 2.15):
            turned([(1.25, -1.2), (1.25, -0.4), (0.9, -0.15), (0, -0.12)], x + dx, z + dz, "gold", bevel=0.05)
    # Coupling for the motor, sunk in its hole
    x, z = -55.36, 0.0
    under(disc2d(8.25, inner=8.1), x, z, "inkcut")
    turned([(5.5, 0.03), (5.35, 0.03), (5.35, -3.0)], x, z, "bottom", bevel=0)
    m.mesh(place(flat(disc2d(5.5)), at=(x, 3.1, z), axis="-y"), "void")
    turned([(4.9, -2.9), (4.9, -0.9), (4.7, -0.7), (2.9, -0.7), (2.7, -1.0), (2.7, -2.0), (0, -2.0)], x, z, "steel", bevel=0.08, marks=0.8)
    under(sg.box(-4.95, -0.9, 4.95, 0.9), x, z, "void", -4, 0.66)
    # Hole for the pin of the motor
    under(disc2d(1.95), -50.0, 12.1, "steel", y=-0.01)
    under(disc2d(1.45), -50.0, 12.1, "void", y=-0.03)
    # Rewind button in its scoop
    turned([(2.1, -3.0), (2.1, -0.15), (1.9, 0.05), (0, 0.05)], -38.4, -9.0, "bright", bevel=0.1)
    text = engraved("MADE IN JAPAN", 1.7, 0.2, spacing=0.3)
    x0, _, x1, _ = text.bounds
    under(shapely.affinity.scale(text, 18.7 / (x1 - x0), 1), 29.7, -11.7, "inkcut")


# -- Lens --------------------------------------------------------------------


# The stops with their colour, 5.6 is set
STOPS = [("16", -23.1, "inkorange"), ("11", -15.7, "inkblue"), ("8", -7.8, "lensink"), ("5.6", 0, "inkgreen"), ("4", 7.5, "lensink"), ("2.8", 15.1, "lensink"), ("2", 22.8, "lensink"), ("1.4", 30.8, "lensink")]
FEET = [("ft", -20.9), ("20", 7.8), ("10", 15.2), ("7", 22.3), ("5", 31.5), ("4", 39.9), ("3", 54.7), ("2.5", 67.5), ("2", 88), ("1.5", 127)]
METRES = [("m", -21.3), ("5", 9.4), ("3", 15.7), ("2", 23.7), ("1.5", 31.7), ("1.2", 40.3), ("1", 49.3), ("0.8", 63.5), ("0.7", 74.4), ("0.6", 89.7), ("0.5", 113), ("0.45", 129.7)]


def curved(r0, r1, z0, z1, a0, a1, step=3.0):
    """A block bent around the lens axis, from radius r0 to r1 and from angle a0 to a1 in degrees."""
    count = max(int(math.ceil((a1 - a0) / step)), 1)
    t = np.radians(np.linspace(a0, a1, count + 1))
    v, n, f = [], [], []

    def face(points, normals):
        k = sum(len(q) for q in v)
        v.append(np.array(points)), n.append(np.array(normals)), f.append(np.array([[0, 1, 2], [0, 2, 3]]) + k)

    at = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    out = lambda a: (math.cos(a), math.sin(a), 0.0)
    for a, b in zip(t, t[1:]):
        face([at(r1, a, z0), at(r1, b, z0), at(r1, b, z1), at(r1, a, z1)], [out(a), out(b), out(b), out(a)])
        for z, up in ((z0, -1.0), (z1, 1.0)):
            face([at(r0, a, z), at(r1, a, z), at(r1, b, z), at(r0, b, z)], [(0, 0, up)] * 4)
    for a, side in ((t[0], -1), (t[-1], 1)):
        face([at(r0, a, z0), at(r1, a, z0), at(r1, a, z1), at(r0, a, z1)], [(-side * math.sin(a), side * math.cos(a), 0.0)] * 4)
    v, n, f = np.concatenate(v), np.concatenate(n), np.concatenate(f)
    turned = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f].mean(1)) < 0
    f[turned] = f[turned][:, ::-1]
    return v, n, f


def studs(radius, height, items):
    """Raised blocks with slanted sides on a barrel. items are (angle, z0, z1, width at the foot, width at the top, slant of the ends)."""
    v, n, f = [], [], []
    for a, z0, z1, foot, top, end in items:
        a = math.radians(a)
        ring = lambda r, half, lo, hi: [(r, a - half / r, lo), (r, a + half / r, lo), (r, a + half / r, hi), (r, a - half / r, hi)]
        p = np.array([(r * math.cos(t), r * math.sin(t), z) for r, t, z in ring(radius, foot / 2, z0, z1) + ring(radius + height, top / 2, z0 + end, z1 - end)])
        for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            c = p[list(q)]
            u = np.cross(c[1] - c[0], c[2] - c[0])
            if np.linalg.norm(u) < 1e-9:
                continue
            u = u / np.linalg.norm(u)
            f.append(np.array([[0, 1, 2], [0, 2, 3]]) + 4 * len(v))
            v.append(c), n.append(np.tile(u, (4, 1)))
    return np.concatenate(v), np.concatenate(n), np.concatenate(f)


def lens(m):
    at = (AX, AY, FLANGE)

    def turn(profile, zone="lens", **options):
        m.turn(profile, zone, at=at, **options)

    def on(mesh, zone="lensink"):
        m.mesh(place(mesh, at=at), zone, shade="point")

    # Aperture ring: plain rear band with small figures, three rows of pyramids, large figures
    turn([(29.6, 0.05), (30.3, 0.1), (30.55, 0.4), (30.55, 7.5), (31.0, 8.0), (31.0, 11.35), (30.8, 11.5), (30.0, 11.5)], bevel=0.12)
    on(curved(30.3, 30.95, 2.75, 7.7, 71.6, 108.4), "lens")
    if m.hero:
        columns = [110.4 + i * 3.75 for i in range(86)]
        on(studs(30.5, 0.72, [(a, z - 0.76, z + 0.76, 1.95, 0.3, 0.62) for a in columns for z in (6.65, 5.1, 3.55)]), "lens")
    for text, a, zone in STOPS:
        on(around(engraved(text, 2.42, 0.36, spacing=0.17), 31.0, 9.7, at_angle=90 + a), zone)
        on(around(engraved(text, 1.5, 0.23, spacing=0.17), 30.55, 1.35, at_angle=90 + a), "inkorange" if text == "16" else "lensink")
    # Ridge at the back of the ring that sets the meter of the camera
    on(curved(29.0, 31.0, -1.75, 0.15, 12, 82), "lens")

    # Prong that couples to older meters, held by two screws
    ears = sg.Point(0, 30.8).buffer(6.85, 32).intersection(sg.box(-9, 30.95, 9, 40)).difference(sg.box(-1.12, 31.4, 1.12, 40))
    for s in (-1, 1):
        ears = ears.difference(slot2d(1.9, 4.0, 0.9, at=(s * 3.75, 31.2)))
        t = math.radians(90 + s * 7.75)
        o = np.array([math.cos(t), math.sin(t), 0])
        screwed = np.column_stack([[-o[1], o[0], 0], [0, 0, 1.0], o])
        m.mesh(place(screw(1.25, height=0.3, cross=True, turn=15 + 20 * s, dome=0.15), at=np.array(at) + o * 31.62 + [0, 0, 5.05], matrix=screwed), "bright", shade="point")
    m.mesh(place(closed(ears.buffer(-0.15).buffer(0.15) if m.hero else ears.simplify(0.4), 0.95, edge=0.2), at=(AX, AY, FLANGE + 1.95)), "steel")
    on(curved(30.8, 31.7, 2.3, 6.65, 78.0, 102.0, 2.0), "steel")

    # Silver ring with the index and the depth of field
    turn([(30.0, 11.6), (30.85, 11.75), (30.85, 15.4), (30.45, 16.1), (30.0, 16.2)], "silver", bevel=0.1, marks=0.3)
    if m.hero:
        lines = [around(sg.box(-0.055, -1.75, 0.055, 1.75), 30.85, 13.6, at_angle=a) for a in np.arange(122, 418.1, 1.55)]
        on(merge(lines), "inkcut")
    on(around(disc2d(0.76), 30.85, 13.3, at_angle=90), "lensdark")
    for a, zone in ((8.9, "inkorange"), (6.6, "inkblue"), (3.2, "inkgreen")):
        for s in (-1, 1):
            short = zone == "inkgreen" and s < 0
            on(around(sg.box(-0.14, -0.8 if short else -1.2, 0.14, 0.8 if short else 1.2), 30.85, 14.4 if short else 14.0, at_angle=90 + s * a), zone)
    on(around(disc2d(0.36), 30.85, 12.6, at_angle=87), "inkred")

    # Focus ring with both scales, then the rubber grip and the front
    turn([(29.8, 16.25), (30.3, 16.35), (30.3, 24.5)], bevel=0.08)
    for scale, z, size, zone in ((FEET, 20.9, 2.0, "inkyellow"), (METRES, 18.35, 2.07, "lensink")):
        for text, a in scale:
            on(around(engraved(text, size, 0.3, spacing=0.18), 30.3, z, at_angle=90 + a), zone)
    endless = engraved("∞", 2.1, 0.24)
    x0, y0, x1, y1 = endless.bounds
    on(around(shapely.affinity.scale(endless, 3.3 / (x1 - x0), 1.75 / (y1 - y0)), 30.3, 18.35, at_angle=90.4))
    turn([(30.4, 24.4), (30.75, 24.45), (30.75, 34.45), (30.4, 34.5)], "rubber", bevel=0)
    if m.hero:
        on(studs(30.7, 0.78, [(90 + i * 5.625, z0, z1, 2.75, 0.92, 0.82) for i in range(64) for z0, z1 in ((24.48, 29.4), (29.5, 34.42))]), "rubber")
    turn([(30.4, 34.45), (30.9, 34.55), (30.9, 35.45), (28.9, 36.35), (28.45, 36.35), (28.3, 36.0)], bevel=0.12)
    turn([(28.2, 36.2), (28.58, 36.45), (28.5, 37.0), (27.65, 37.35), (27.32, 39.75), (27.05, 40.0), (26.7, 40.0), (26.35, 39.7)], bevel=0.1, marks=0.2)
    front_ring(m, at)


def front_ring(m, at):
    """Filter thread, the ring with the name, the steps down to the glass, and the glass."""

    def turn(profile, zone="lens", **options):
        m.turn(profile, zone, at=at, **options)

    thread, z = [(26.4, 39.75)], 39.4
    while z > 37.9 and m.hero:
        thread += [(25.95, z - 0.18), (26.35, z - 0.38)]
        z -= 0.4
    turn([*thread, (26.0, 37.55), (25.9, 37.45), (24.15, 37.4)], bevel=0, segments=112 if m.hero else None)
    turn([(24.2, 37.3), (24.05, 37.45), (20.9, 36.65), (20.8, 36.4)], bevel=0.08, marks=0.12)
    steps = [(20.85, 36.5)]
    for i in range(6 if m.hero else 0):
        r, h = 20.75 - i * 0.36, 36.2 - i * 0.36
        steps += [(r - 0.05, h), (r - 0.36, h - 0.06)]
    turn([*steps, (18.5, 34.1), (18.45, 33.2)], "inner", bevel=0, segments=112 if m.hero else None)
    tilt = math.degrees(math.atan2(0.8, 3.15))
    r, h = 22.3, 37.02
    words = [("Nikon", 206, 0.36, "inkmakerlens"), ("NIKKOR", 98, 0.42, "inkmakerlens"), ("50mm", 54, 0.34, "inkmodellens"), ("1:1.4", 17.5, 0.42, "inkmodellens"), ("5281946", 321, 0.5, "inkmodellens")]
    for text, a, gap, zone in words:
        m.mesh(place(ring_text(engraved(text, 1.8, 0.27, spacing=gap), r, h, at_angle=a, tilt=tilt), at=at), zone, shade="point")
    m.lens(Glass(at=(AX, AY, FLANGE + 34.12), radius=18.5, bulge=2.4, depth=30, iris=14.6, blades=7, coats=("#a5663e", "#7d4a5e", "#9c8a7e"), strength=1.0))
