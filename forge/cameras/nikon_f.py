"""
Nikon F (1959), black paint with the plain pointed finder and worn edges, with the
Nikkor-S Auto 50 mm f/1.4.

Measured from a straight front photo and from studio photos of two black bodies seen from
every side. The serial number is made up. The lens is the one in nikkor_50_14.py.
"""

from cameras.nikkor_50_14 import LENS_ZONES, nikkor, ribbon, slit
from kit import *
from parts import *

ZONES = LENS_ZONES | {
    "paint": "enamel-deep",
    "front": "enamel-deep",
    "bottom": "enamel-deep",
    "door": "enamel-deep",
    "knob": "enamel-new",
    "dial": "matte-black",
    "skin": "dimpled",
    "silver": "aluminium",
    "bright": "chrome-bright",
    "turned": "chrome-turned",
    "eye": "window-blue#0c1840",
    "markworn": "brass#b0926f",
    "ivory": "enamel-white#e6dfcb",
    "ink": "ink-white#e9e2cf",
    "inkmaker": "ink-white#efe9d8",
    "inkmakertop": "ink-white#e9e2cf",
    "inkmodel": "ink-white#e9e2cf",
    "dialink": "ink-white",
    "inkred": "ink-red#d8323a",
    "inkgreen": "ink-green#3d9a57",
    "inkdim": "ink-grey#a9a69c",
    "inkdeep": "ink-red#8f2530",
}

FACTORY = "black"
ROLES = {
    "metal": ["paint", "front", "bottom", "door"],
    "base": ["front", "bottom"],
    "ink": ["ink", "inkmaker", "inkmakertop", "inkmodel"],
    "skin": ["skin"],
}
# The brass that shows through the paint
FINISHES = {name: {"markworn": "chrome"} for name in ("chrome", "two-tone", "tan", "oxblood", "forest", "navy")}

# Height of the seam under the top plate, and of its deck
SEAM, DECK = 62.35, 71.1
# Middle of the lens, the front of its housing and the plane the lens rests on
AX, AY, FACE, FLANGE = 12.35, 33.75, 28.1, 35.6

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""
UNDER = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
"""The same with its thickness going down, for the base."""
LIFT = 0.07
"""How far print lies above its ground, so that it never flickers."""


def build(m):
    shell(m)
    housing(m)
    prism(m)
    name_plate(m)
    hub(m)
    wind_lever(m)
    release(m)
    speed_dial(m)
    rewind(m)
    lettering_on_top(m)
    front_controls(m)
    ends(m)
    back(m)
    nikkor(m, (AX, AY, FLANGE))
    if m.hero:
        underneath(m)
        wear(m)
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

# Corners of one half of the body from above: (x, z) of the front, the end and the back
HALF = [(66.0, 14.9), (74.2, 7.0), (74.2, -9.0), (65.9, -17.6)]
# Direction the slanted faces look: at the front and at the back
FRONT_BEVEL = np.array([0.694, 0.0, 0.72])
BACK_BEVEL = np.array([0.72, 0.0, -0.694])


def octagon(grow, y0, y1, *, radius=0.45):
    """The body from above: a long box with its four corners cut off. grow makes it larger all round."""
    shape = sg.Polygon(HALF + [(-x, z) for x, z in reversed(HALF)]).buffer(grow, join_style="mitre")
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    drawn = Polygon(*[(x, -z) for x, z in list(shape.exterior.coords)[:-1]], align=None)
    return extrude(seen * (fillet(drawn.vertices(), radius) if radius else drawn), amount=y1 - y0, dir=(0, 1, 0))


def rounded_end(near, far, y0, y1, r):
    """A flat outline that ends in two round corners at x = far."""
    shape = Polygon((near, y0), (far, y0), (far, y1), (near, y1), align=None)
    return fillet([v for v in shape.vertices() if abs(v.X - far) < 0.01], r)


def on_bevel(side, corner, normal, reach, y0, y1, r):
    """
    A block standing on a slanted face, for cutting: it starts before the corner at (x, z), runs
    reach along the face and has round ends there. normal is that of the right side.
    """
    n = normal * [side, 1, 1]
    along = np.array([n[2], 0, -n[0]]) * np.sign(normal[2]) * side
    facing = np.cross(along, [0, 1.0, 0])
    x, z = corner
    at = np.array([side * x, 0, z]) - facing
    plane = Plane(origin=tuple(at), x_dir=tuple(along), z_dir=tuple(facing))
    return extrude(plane * rounded_end(-9, reach, y0, y1, r), amount=2)


def front_covering(gap):
    """The room for the covering on the front: along the front and round both slanted corners."""
    y0, y1 = 9.0 + gap, 56.6 - gap
    room = block(-66.1, 66.1, y0, y1, 13.9, 16)
    for side in (-1, 1):
        room += on_bevel(side, HALF[0], FRONT_BEVEL, 10.1 - gap, y0, y1, 1.5)
    # Open around the housing and around the two buttons beside it
    room -= extrude(Plane(origin=(0, 0, 10)) * trapezoid(0.35 + gap), amount=10)
    for x, y, r in ((-20.6, 49.4, 5.1), (47.2, 33.6, 6.3)):
        room -= Pos(x, y, 15) * Cylinder(r + gap, 10)
    return room


def back_covering(gap):
    """The room for the covering on the back: it runs round the slanted corners onto the ends."""
    y0, y1 = 9.0 + gap, 49.7 - gap
    room = block(-66.2, 66.2, y0, y1, -19, -16.6)
    for side in (-1, 1):
        room += on_bevel(side, HALF[3], BACK_BEVEL, 40, y0, y1, 0.01) & block(-74.6, 74.6, 0, 60, -40, -8.2)
        room += on_end(side, -10.5, -4.6 - gap, y0, y1, 2.2)
    return room


def on_end(side, z0, z1, y0, y1, r):
    """A block that cuts 1 mm into an end of the body, with round corners toward the front."""
    plane = Plane(origin=(side * 74.2 - 1, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    return extrude(plane * rounded_end(z0, z1, y0, y1, r), amount=-2)


def shell(m):
    # Base plate
    base = octagon(0, 0, 5.82)
    base = soft(base, edges_at(base, 0), 0.45)
    base = fine(m, base, edges_at(base, 5.82), 0.12)
    if m.hero:
        # Hollows for the film dial, the socket and the key
        for x, z, r, deep in ((*FILM, 7.62, 1.2), (*SOCKET, 5.5, 5), (57.9, KEY_Z, 8.6, 3)):
            base -= Pos(x, deep / 2 - 1, z) * Rot(90, 0, 0) * Cylinder(r, deep + 2)
        base -= plan(key_pocket(), -1, 3)
    m.add(base, "bottom")

    # Body: the front with its covering, and the band that runs all the way round under the top plate
    front = octagon(-0.12, 5.9, SEAM - 0.1) & block(-90, 90, 0, 90, 0.45, 40)
    band = octagon(-0.12, 55.0, SEAM - 0.1)
    whole = front + band
    whole = fine(m, whole, edges_at(whole, 55.0) + edges_at(whole, 5.9), 0.12)
    m.add(whole - front_covering(0), "paint")
    m.add(front_covering(0.12) & octagon(-0.2, 5, 60), "skin")

    # Top plate, with a step at the back under the eyepiece
    top = octagon(0, SEAM, DECK) + top_wings()
    top = soft(top, [e for e in edges_at(top, DECK) if e.length > 1], 0.4)
    top -= block(1.9, 24.1, 60, 65.45, -20, -15)
    m.add(fine(m, top, edges_at(top, SEAM), 0.12), "paint")
    m.add(block(1.98, 24.02, 60, 65.35, -17.48, -12), "paint")
    # Dark behind the seams, just below the coverings
    m.add(octagon(-0.32, 5.0, 66.0), "void")


def top_wings():
    """The top plate runs forward along both walls of the housing, in a curve."""
    x0, x1 = housing_sides(67)
    x0, x1 = x0 - 0.12, x1 + 0.12
    shape = Polygon((x0 - 6, -5), (x0 - 6, -14.9), (x0, -14.9), (x0, -21.8), (x1, -21.8), (x1, -14.9), (x1 + 6, -14.9), (x1 + 6, -5), align=None)
    shape = fillet([v for v in shape.vertices() if abs(v.Y + 14.9) < 0.01 and x0 - 1 < v.X < x1 + 1], 2.4)
    return extrude(Plane(origin=(0, SEAM, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * shape, amount=DECK - SEAM, dir=(0, 1, 0))


# -- Lens housing and mount --------------------------------------------------


def housing_sides(y):
    """Left and right wall of the housing at a height. It gets a little wider toward the base."""
    return -17.305 + 0.0247 * y, 42.05 - 0.0175 * y


def trapezoid(grow=0.0, low=3.9, high=DECK, corner=0.0):
    """The housing from the front, wider at the base. corner rounds the two lower corners."""
    (a, b), (c, d) = housing_sides(low), housing_sides(high)
    shape = Polygon((a - grow, low - grow), (b + grow, low - grow), (d + grow, high + grow), (c - grow, high + grow), align=None)
    return fillet([v for v in shape.vertices() if v.Y < low + 1], corner) if corner else shape


def housing(m):
    # The rear half belongs to the body, with the sleeves of the two buttons
    rear = trapezoid(-0.05, high=SEAM - 0.05, corner=0.8)
    for x, y, r in ((-21.2, 49.85, 4.3), (47.2, 33.6, 5.95)):
        rear += Pos(x, y) * Circle(r)
    walls = [v for v in rear.vertices() if 20 < v.Y < 60 and min(abs(v.X - housing_sides(v.Y)[0]), abs(v.X - housing_sides(v.Y)[1])) < 0.1]
    rear = extrude(Plane(origin=(0, 0, 12)) * fillet(walls, 1.8), amount=9.75)
    rear = fine(m, rear, [e for e in rear.edges() if e.bounding_box().min.Z > 21.7 and (e.center().X < -17.5 or e.center().X > 42.3)], 0.3)
    m.add(rear, "front")
    m.add(extrude(Plane(origin=(0, 0, 20)) * trapezoid(-0.5), amount=3), "void")

    front = extrude(Plane(origin=(0, 0, 21.95)) * trapezoid(corner=0.8), amount=FACE - 21.95)
    front = soft(front, [e for e in front.edges() if e.bounding_box().min.Z > FACE - 0.01], 0.35)
    front = fine(m, front, [e for e in front.edges() if e.bounding_box().max.Z < 21.96], 0.12)
    m.add(front, "front")
    for x, y, z, turn, axis in ((housing_sides(10)[0], 10.1, 24.6, 70, "-x"), (housing_sides(10)[1], 10.4, 24.1, -20, "x")):
        m.mesh(place(screw(1.15, height=0.2, turn=turn), at=(x, y, z), axis=axis), "bright", shade="point")
        m.mesh(place(slit(1.15, 0.2, turn), at=(x, y, z), axis=axis), "inkdark", shade="point")
    m.mesh(label(disc2d(1.2), (39.1, 50.1, FACE), lift=LIFT), "ink", shade="point")

    # Steel ring of the mount, which shows beside the lens
    m.turn([(28.1, FACE - 0.2), (28.1, FLANGE - 0.1), (28.0, FLANGE), (26.0, FLANGE)], "steel", at=(AX, AY, 0), bevel=0.12, marks=0.8)


# -- Finder ------------------------------------------------------------------


# The faces of the finder as planes, ax + by + cz = d with x from its middle. The first three are for the right side
ROOF, WALL, WALL_BEHIND = (0.5745, 0.8146, -0.0805, 78.86), (1, 0, 0.0195, 26.262), (1, 0, -0.1037, 24.291)
FACET, SLOPE, BAND, REAR, FLOOR = (0, 0.6825, 0.7309, 79.72), (0, 0.9438, -0.3306, 87.27), (0, -0.037, 1, 25.788), (0, 0, 1, -16.3), (0, 1, 0, 70.6)


def pyramid():
    """The pointed finder: a front facet, two roof slopes and a third one that falls to the eyepiece."""

    def meet(*planes):
        p = np.array(planes, float)
        return np.linalg.solve(p[:, :3], p[:, 3])

    half = [(ROOF, FACET, BAND), (ROOF, WALL, BAND), (ROOF, WALL, WALL_BEHIND), (ROOF, WALL_BEHIND, REAR), (ROOF, SLOPE, REAR), (FLOOR, WALL, BAND), (FLOOR, WALL, WALL_BEHIND), (FLOOR, WALL_BEHIND, REAR)]
    corners = [meet(ROOF, (-ROOF[0], *ROOF[1:]), FACET)] + [meet(*planes) * [s, 1, 1] for planes in half for s in (-1, 1)]
    return hull([p + [AX, 0, 0] for p in corners])


def finder_panel(shrink=0.0):
    """Where the covering lies on the finder, as an upright block."""
    half = [(23.62, 27.35), (23.2, 7.6), (20.95, -14.2), (12.1, -14.55)]
    outline_ = sg.Polygon([(AX, 15.65)] + [(AX + x, z) for x, z in half] + [(AX - x, z) for x, z in reversed(half)]).buffer(-shrink, join_style="mitre")
    shape = Polygon(*[(x, -z) for x, z in list(outline_.exterior.coords)[:-1]], align=None)
    seen = Plane(origin=(0, 72, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(seen * fillet(shape.vertices(), 1.3), amount=40, dir=(0, 1, 0))


def prism(m):
    plain = pyramid()
    ridges = [e for e in plain.edges() if e.bounding_box().max.Y > 78 and e.bounding_box().min.Y > 71]
    tip = plain.bounding_box().max.Y - 0.42
    frame = soft(plain, ridges, 0.35) & block(-60, 60, 60, tip, -60, 60)
    m.add(frame - (finder_panel() - Pos(0, -0.6, 0) * plain), "paint")
    m.add(finder_panel(0.12) & Pos(0, -0.12, 0) * soft(plain, ridges, 0.8 if m.hero else 0.35), "skin")
    if m.hero:
        slope = np.array([[1.0, 0, 0], [0, 0.7309, 0.6825], [0, -0.6825, 0.7309]])
        # Middle of the letter on the front facet
        at = np.array([AX, 85.5, (79.72 - 0.6825 * 85.5) / 0.7309]) + slope[:, 2] * LIFT
        m.mesh(place(flat(letter_f()), at=at, matrix=slope), "inkmodel", shade="point")


def letter_f():
    """The outlined F on the finder, traced from the front photo: across from the middle, up along the slope."""
    path = [(130, 47), (432, 54), (442, 62), (439, 190), (425, 202), (410, 195), (398, 150), (380, 118), (355, 100), (325, 92), (264, 89), (262, 175), (270, 181), (300, 179), (316, 165), (323, 132), (338, 119), (352, 130), (351, 240), (338, 252), (325, 242), (317, 217), (300, 207), (262, 206), (260, 284), (272, 292), (302, 294), (309, 306), (304, 319), (292, 322), (130, 331), (118, 320), (117, 303), (130, 293), (162, 289), (173, 280), (174, 92), (166, 78), (130, 73), (121, 61)]
    points = [(6 + x / 45 - AX, 10 - y / 45) for x, y in path]
    return sg.LineString(points + points[:1]).buffer(0.2, 4)


# The name in round ended strokes, traced from the front photo: x and y on the plate
def name_strokes():
    """Centre lines of the five letters on the name plate."""
    bow = lambda cx, cy, r, a, b, n=20: [(cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]
    return [
        [(-1.27, 69.8), (-1.27, 74.7), (3.62, 69.8), (3.62, 74.7)],
        [(7.0, 69.9), (7.0, 73.2)],
        [(10.42, 69.85), (10.42, 74.75)],
        [(13.5, 73.46), (10.65, 71.1)],
        [(11.5, 71.7), (13.8, 69.9)],
        bow(18.0, 71.77, 1.87, 0, 360, 40),
        [(22.69, 73.4), (22.69, 69.9)],
        [(22.69, 71.95), *bow(24.37, 71.95, 1.675, 180, 0), (26.04, 69.9)],
    ]


def pen_stroke(points, half, turns=20):
    """A round ended stroke as a mesh of even pieces, which stays clean where large letters would be cut into thin slivers."""
    p = np.array(points, float)
    v, f = [], []

    def put(corners, faces):
        n = sum(len(part) for part in v)
        v.append(corners)
        f.extend(np.array(faces) + n)

    def dot(at):
        q = 2 * math.pi * np.arange(turns) / turns
        put(np.vstack([at, at + half * np.column_stack([np.cos(q), np.sin(q)])]), [(0, 1 + i, 1 + (i + 1) % turns) for i in range(turns)])

    along = np.diff(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    if len(p) == 1:
        dot(p[0])
    sharp = [0] + [i for i in range(1, len(along)) if along[i - 1] @ along[i] < 0.9] + [len(along)]
    closed_ = len(p) > 3 and np.linalg.norm(p[0] - p[-1]) < 0.01
    for i, j in zip(sharp, sharp[1:] if len(p) > 1 else []):
        run, ways = p[i : j + 1], along[i:j]
        # Straight runs in a few steps, bends with one joint per point
        if len(run) == 2:
            steps = np.linspace(0, 1, max(int(np.linalg.norm(run[1] - run[0]) / (2.2 * half)), 1) + 1)[:, None]
            run, ways = run[0] + (run[1] - run[0]) * steps, np.repeat(ways, len(steps) - 1, axis=0)
        before = np.vstack([ways[-1] if closed_ else ways[0], ways])
        after = np.vstack([ways, ways[0] if closed_ else ways[-1]])
        mean = before + after
        mean /= np.linalg.norm(mean, axis=1, keepdims=True)
        side = half * np.column_stack([-mean[:, 1], mean[:, 0]]) / np.einsum("ij,ij->i", mean, after)[:, None]
        n = len(run)
        put(np.vstack([run + side, run - side]), [q for k in range(n - 1) for q in ((k, n + k, k + 1), (k + 1, n + k, n + k + 1))])
    for i in [] if closed_ or len(p) == 1 else sharp:
        dot(p[i])
    v = np.concatenate(v)
    return np.column_stack([v, np.zeros(len(v))]), np.tile([0.0, 0, 1], (len(v), 1)), np.array(f)


def name_plate(m):
    lean = math.atan2(0.4, 12.4)
    corners = [(-14.6, 66.0, 31.3), (39.1, 66.0, 31.3), (38.4, 78.4, 30.9), (-14.2, 78.4, 30.9)]
    plate = hull(corners + [(x, y, z - 2.6) for x, y, z in corners])
    plate = fine(m, plate, [e for e in plate.edges() if e.bounding_box().max.Z > 30.8], 0.18)
    m.add(plate, "paint")
    m.add(block(AX - 24, AX + 24, 66.8, 77.6, 26, 29.5), "void")
    tilt = np.array([[1.0, 0, 0], [0, math.cos(lean), math.sin(lean)], [0, -math.sin(lean), math.cos(lean)]])
    face = lambda y: 31.3 - (y - 66.0) * math.tan(lean)
    word = merge([pen_stroke(s, 0.65) for s in name_strokes()] + [pen_stroke([(7.0, 74.8)], 0.69)])
    m.mesh(place(word, at=(0, 72.0 - 72.0 * math.cos(lean), face(72.0) + 72.0 * math.sin(lean) + LIFT), matrix=tilt), "inkmaker", shade="point")
    for x, turn in ((-10.45, 60), (35.1, 25)):
        m.mesh(place(screw(1.5, height=0.15, turn=turn), at=(x, 69.4, face(69.4)), matrix=tilt), "bright", shade="point")
        m.mesh(place(slit(1.5, 0.15, turn), at=(x, 69.4, face(69.4)), matrix=tilt), "inkdark", shade="point")


# -- Top ---------------------------------------------------------------------


def seen_from_above(m, shape, x, y, z, zone, turn=0.0):
    m.mesh(label(shape, (x, y, z), "y", turn=turn, lift=LIFT), zone, shade="point")


def sector(r0, r1, a0, a1, step=6.0):
    """Part of a ring. Angles as in kit.label for a face that looks up: 0 toward -x, 90 toward the front."""
    t = np.radians(np.linspace(a0, a1, max(int(abs(a1 - a0) / step), 2) + 1))
    return sg.Polygon([(r1 * math.cos(q), r1 * math.sin(q)) for q in t] + [(r0 * math.cos(q), r0 * math.sin(q)) for q in t[::-1]])


def around_axis(x, z, r, degrees):
    """A place on a dial, seen from above: 0 toward -x, 90 toward the front."""
    t = math.radians(degrees)
    return x - r * math.cos(t), z + r * math.sin(t)


# Outlines on a dial that looks up are drawn with x to the left of the camera
OVER = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])


def hub(m):
    """The counter: a grooved hub on the axis of the lever, with two windows in its top."""
    x, z, top = -59.0, -1.6, 82.0

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(12.5, DECK - 0.1), (12.5, 71.3), (12.0, 71.35)], "black", bevel=0.05)
    grooved, y = [(10.3, 74.8)], 75.35
    while y < 78.6 and m.hero:
        grooved += [(10.4, y), (10.4, y + 0.5), (10.05, y + 0.56), (10.05, y + 0.76)]
        y += 0.82
    turn([*grooved, (10.4, 79.0), (10.4, 79.4)], "black", bevel=0, segments=112 if m.hero else None)
    turn([(10.4, 79.3), (9.5, 81.85), (9.3, top), (7.6, top), (7.5, top - 0.1), (7.5, 81.0)], "knob", bevel=0.1, marks=0.2)
    # The figures lie deeper than the grooved plate around them
    floor = 81.2
    turn([(7.55, floor), (0, floor)], "dial", bevel=0, marks=0.2)
    turn([(3.4, floor), (3.4, top - 0.12), (3.3, top), (0, top)], "black", bevel=0.05, marks=0.4)
    if m.hero:
        rings = []
        for i in range(6):
            r = 3.66 + i * 0.648
            for a0, a1 in ((138, 241), (-66, 42)):
                rings.append(slab(sector(r, r + 0.42, a0, a1, 7), 0.75, edge=0.06, steps=1))
        m.mesh(place(merge(rings), at=(x, top - 0.79, z), matrix=OVER), "black", shade="point")

    def mark(shape, r, a, zone, turn=0.0):
        px, pz = around_axis(x, z, r, a)
        seen_from_above(m, shape, px, floor, pz, zone, turn)

    # A new film stands three dots before the 0
    for a in (43, 50.8, 58.5):
        mark(disc2d(0.17), 7.0, a, "dialink")
    for a in (67, 107):
        mark(sg.box(-0.45, -0.17, 0.45, 0.17), 6.95, a, "inkred", a)
    mark(sg.box(-0.75, -0.1, 0.75, 0.1), 6.6, 122, "dialink", 122)
    mark(engraved("0", 1.55, 0.24, width=0.95), 5.1, 66, "dialink", -24)
    mark(engraved("5", 1.55, 0.24, width=0.95), 5.1, 109, "dialink", 19)
    mark(engraved("36", 1.72, 0.3, spacing=0.06, width=0.95), 5.1, 268, "ink")
    px, pz = around_axis(x, z, 6.75, 246)
    m.turn([(0.62, 0), (0.62, 1.15), (0.5, 1.3), (0, 1.33)], "ivory", at=(px, floor, pz), axis="y", bevel=0.06)
    px, pz = around_axis(x, z, 8.2, 90)
    seen_from_above(m, sg.Polygon([(-0.5, 0.62), (0.5, 0.62), (0.18, -0.62), (-0.18, -0.62)]), px, top, pz, "ivory")
    if m.hero:
        m.mesh(place(screw(0.75, height=0.1, turn=60), at=(-55.7, 77.2, z + 9.88), matrix=np.column_stack([[0.95, 0, -0.31], [0, 1.0, 0], [0.31, 0, 0.95]])), "black", shade="point")


def wind_lever(m):
    """The silver lever: a ring round the hub, a thin arm and a thicker tip."""
    x, z = -59.0, -1.6
    ring = sg.Point(x, z).buffer(12.2, 64)
    arm = sg.Polygon([(-33.8, -14.6), (-38.0, -13.6), (-43.0, -12.0), (-47.2, -9.0), (-50, -4), (-60, -8), (-66.5, -11.4), (-63.2, -13.5), (-59.0, -15.6), (-55.5, -16.9), (-48.2, -19.6), (-38.6, -22.0), (-36.0, -22.2)])
    whole = ring.union(arm).buffer(1.2, 10).buffer(-1.2, 10).difference(sg.Point(x, z).buffer(10.5, 64))
    m.mesh(place(closed(whole.simplify(0.02), 3.1, edge=0.45, steps=3), at=(0, 71.9, 0), matrix=UP), "silver")
    # The tip, traced from above: round at its end, with a curved step where it meets the arm
    outline_ = [(-23.0, -19.2), (-23.2, -18.3), (-24.2, -17.3), (-26.0, -16.4), (-28.2, -15.75), (-31.0, -15.5), (-34.1, -15.9), (-34.9, -17.0), (-36.2, -18.8), (-37.6, -20.5), (-38.9, -22.0), (-36.9, -22.25), (-34.0, -22.3), (-31.0, -22.05), (-28.2, -21.6), (-25.8, -20.95), (-23.9, -20.2)]
    curve = sg.Polygon(brush([*outline_, outline_[0]], 0.002).buffer(0.001).exterior).buffer(-0.35, 6).buffer(0.35, 6).simplify(0.015)
    m.mesh(place(closed(curve, 3.95, edge=0.4, steps=3), at=(0, 72.0, 0), matrix=UP), "silver")
    if m.hero:
        # Fine ribs on the end, where the thumb pushes
        path = sg.LineString([(-23.6, -20.0), (-23.05, -19.2), (-23.25, -18.3), (-24.2, -17.3), (-26.0, -16.4), (-28.2, -15.75), (-30.5, -15.5)])
        ribs_ = []
        for i in range(24):
            p = path.interpolate(i / 23, normalized=True)
            ribs_.append(place(lathe([(0.2, 0), (0.2, 3.1), (0, 3.2)], segments=6, bevel=0), at=(p.x, 72.5, p.y), axis="y"))
        m.mesh(merge(ribs_), "silver", shade="point")


def release(m):
    """The release with its collar, turned to A for normal use or to R to wind the film back."""
    x, z = -39.9, -8.2

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(6.3, DECK - 0.1), (6.3, 72.6), (5.9, 72.8), (5.9, 77.6)], "black", bevel=0.08)
    turn([(6.0, 77.4), (6.7, 77.45), (6.7, 79.8), (6.55, 79.95), (6.2, 79.95), (6.0, 79.8), (5.3, 77.3)], "knob", bevel=0, teeth=(60, 0.26, 77.45, 79.85, "v"))
    # Steel sleeve with the thread for a cable
    turn([(5.35, 77.2), (5.25, 77.3), (4.35, 77.3), (4.35, 77.6), (4.1, 77.75), (4.35, 77.95), (4.1, 78.15), (4.35, 78.35), (4.1, 78.55), (3.9, 78.65), (3.6, 78.65), (3.4, 78.4), (3.3, 76.0), (2.7, 76.0)], "turned", bevel=0.04, marks=0.7)
    turn([(2.92, 75.5), (2.92, 81.25), (2.7, 81.5), (0, 81.5)], "turned", bevel=0.1, marks=0.6)
    px, pz = around_axis(x, z, 1.6, 215)
    seen_from_above(m, disc2d(0.36), px, 81.5, pz, "inkred")
    px, pz = around_axis(x, z, 6.3, 129)
    seen_from_above(m, disc2d(0.27), px, 79.93, pz, "ink")
    for letter, lx, dx in (("A", -35.4, -34.6), ("R", -44.6, -46.0)):
        seen_from_above(m, engraved(letter, 1.9, 0.4), lx, DECK, 0.4, "ink")
        seen_from_above(m, disc2d(0.45), dx, DECK, -1.6, "ink")


# Shutter speeds with their place on the dial in degrees and their length in mm
SPEEDS = [("1", -7, 0.85), ("2", 20, 1.7), ("4", 47, 1.9), ("8", 74, 1.75), ("15", 100.5, 2.75), ("30", 127.5, 3.25), ("60", 154.5, 3.3), ("125", 181.5, 3.95), ("250", 208.5, 4.35), ("500", 235.5, 4.0), ("1000", 262, 4.65), ("T", -61, 2.0), ("B", -36, 1.9)]


def speed_dial(m):
    x, z = -23.3, -2.95

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(8.9, DECK - 0.1), (8.9, 73.1), (8.7, 73.3)], "black", bevel=0.06)
    turn([(8.55, 73.2), (8.55, 76.6)], "turned", bevel=0.05, marks=1.0)
    turn([(8.6, 76.35), (9.4, 76.45), (9.4, 78.3), (9.05, 78.36), (9.05, 78.44)], "silver", bevel=0, teeth=(84, 0.24, 76.45, 78.32, "v"))
    turn([(9.05, 78.42), (9.4, 78.5), (9.4, 80.2), (9.2, 80.42), (8.45, 80.42), (8.35, 80.3), (8.35, 80.1)], "silver", bevel=0, teeth=(84, 0.24, 78.5, 80.25, "v"))
    top = 80.3
    turn([(9.1, 76.6), (9.1, 80.37), (8.42, 80.37)], "silver", bevel=0)
    turn([(8.4, top), (0, top)], "dial", bevel=0, marks=0.35)
    turn([(1.95, top - 0.05), (1.95, top + 0.3), (1.6, top + 0.5), (0, top + 0.58)], "turned", bevel=0.12, marks=0.5)
    px, pz = around_axis(x, z, 1.2, 201)
    seen_from_above(m, disc2d(0.3), px, top + 0.52, pz, "inkdark")
    for text, a, length in SPEEDS:
        zone = "inkred" if text == "60" else "inkgreen" if text in ("125", "250", "500", "1000") else "ink"
        plain = engraved(text, 1.0, 0.001, spacing=0.0)
        glyphs = plain.bounds[2] - plain.bounds[0]
        gaps = len(text) - 1
        # Wider or narrower letters, so that the figure gets its length with strokes of the same width
        wide = max((length - 0.31 * len(text) - 0.1 * gaps) / (1.72 * max(glyphs, 0.2)), 0.6)
        shape = engraved(text, 1.72, 0.31, spacing=0.1 / 1.72, width=wide, align="left")
        shape = smaller_inward(shapely.affinity.translate(shape, -shape.bounds[0], 0))
        px, pz = around_axis(x, z, 8.05, a)
        seen_from_above(m, shape, px, top, pz, zone, a + 180)
    px, pz = around_axis(x, z, 7.9, -76)
    m.turn([(0.95, 0), (0.95, 2.1), (0.75, 2.3), (0, 2.35)], "bright", at=(px, top, pz), axis="y", bevel=0.1)
    for a, turned in ((95, 20), (-53, 75)):
        px, pz = around_axis(x, z, 4.0, a)
        m.mesh(place(screw(1.05, height=0.2, turn=turned), at=(px, top - 0.1, pz), axis="y"), "black", shade="point")


def smaller_inward(shape):
    """Long figures on the dial get a little lower toward its middle."""
    return shapely.transform(shape, lambda p: np.column_stack([p[:, 0], p[:, 1] * (1 - 0.035 * p[:, 0])]))


def lettering_on_top(m):
    word = engraved("Nikon", 3.2, 0.35, spacing=0.3, width=1.05)
    x0, _, x1, _ = word.bounds
    word = shapely.affinity.scale(word, 17.5 / (x1 - x0), 1)
    seen_from_above(m, word, -39.15, DECK, 10.3, "inkmakertop")
    # Small window for the flash setting, under glass
    seen_from_above(m, slot2d(5.0, 3.0, 0.55), -23.1, DECK - 0.02, 8.9, "dial")
    m.mesh(place(slab(slot2d(5.3, 3.3, 0.65).difference(slot2d(4.95, 2.95, 0.5)), 0.08, edge=0.03, steps=1), at=(-23.1, DECK, 8.9), axis="y"), "black", shade="point")
    seen_from_above(m, engraved("F", 1.35, 0.26), -22.1, DECK + 0.02, 8.9, "inkdim")
    seen_from_above(m, engraved("X", 1.35, 0.26), -24.3, DECK + 0.02, 8.9, "inkdeep")
    seen_from_above(m, disc2d(0.35), -12.95, DECK, -1.0, "ink")
    seen_from_above(m, engraved("6947215", 1.55, 0.27, spacing=0.22), 43.6, DECK, -15.3, "inkmodel")


def rewind(m):
    """The knob with its crank folded into a slot, on the raised plate that opens the back."""
    x, z = 58.2, -1.4

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(14.2, DECK - 0.1), (14.2, 71.95), (14.05, 72.1), (0, 72.1)], "black", bevel=0.06, marks=0.2)
    # The plate has two flats, and its sides draw in below them
    plate = Pos(x, 73.72, z) * Rot(90, 0, 0) * Cylinder(13.2, 3.36) & block(48.2, 67.3, 70, 80, -30, 30)
    for edge, foot, far in ((67.3, 66.2, 72), (48.2, 49.3, 44)):
        side = extrude(Plane(origin=(0, 0, -20)) * Polygon((edge, 74.75), (foot, 71.9), (far, 71.9), (far, 74.75), align=None), amount=40)
        plate -= side
    top = edges_at(plate, 75.4)
    if m.hero:
        plate = chamfer(top, 0.45)
    m.add(plate, "black")
    for x0, x1 in ((67.45, 69.7), (46.2, 48.1)):
        rail = sg.box(x0, -5.8, x1, 3.7).buffer(-0.3, 4).buffer(0.3, 4)
        m.mesh(place(slab(rail, 1.55, edge=0.55, steps=4), at=(0, 72.05, 0), matrix=UP), "turned")

    # Knob, open where the crank lies
    crown, floor = 80.2, 77.6
    turn([(7.6, 75.3), (7.6, 76.0), (8.6, 76.1)], "knob", bevel=0)
    low, high = z - 2.72, z + 1.42
    whole = sg.Point(x, z).buffer(9.1, 90)
    if m.hero:
        whole = flutes(whole, x, z, 9.1, 0.26, 84)
    slot = sg.box(x - 10, low, x + 10, high)
    for part in whole.difference(slot).geoms:
        m.mesh(place(closed(part, crown - 76.1, edge=0.16), at=(0, 76.1, 0), matrix=UP), "knob")
    m.mesh(place(closed(whole.intersection(slot), floor - 76.1, edge=0.1), at=(0, 76.1, 0), matrix=UP), "black")
    # The crank with its slanted end, and the stepped knuckle at the other
    mid, half = (low + high) / 2, 1.98
    bar = extrude(Plane(origin=(0, 0, mid - half)) * Polygon((x - 7.2, 78.5), (x + 8.9, 78.5), (x + 8.9, 78.75), (x + 6.3, crown + 0.02), (x - 7.2, crown + 0.02), align=None), amount=2 * half)
    bar &= Pos(x - 5.2, 79, mid) * Rot(90, 0, 0) * Cylinder(half, 6) + block(x - 5.2, x + 12, 70, 90, -20, 20)
    m.add(fine(m, bar, edges_at(bar, crown + 0.02), 0.08), "silver")
    if m.hero:
        for i in range(5):
            r = half + 0.3 + i * 0.4
            rib = sector(r, r + 0.3, 125, 235, 10)
            rib = shapely.affinity.translate(rib, x - 5.2, mid).intersection(sg.box(0, low + 0.08, 99, high - 0.08)).intersection(sg.Point(x, z).buffer(9.0))
            m.mesh(place(slab(rib, 2.35 - 0.5 * i, edge=0.1, steps=1), at=(0, floor, 0), matrix=UP), "silver", shade="point")
        m.mesh(place(lathe([(0.85, 0), (0.85, 0.05), (0, 0.05)], bevel=0), at=(58.9, 78.4, z + 9.08)), "void", shade="point", seen="hero")
    # The arrow follows the rim
    bend = lambda points: [(x + r * math.sin(math.radians(q)), z - r * math.cos(math.radians(q))) for r, q in points]
    shaft = sg.LineString(bend([(6.2, q) for q in np.linspace(-32, 14, 14)])).buffer(0.17, 4)
    arrow = shaft.union(sg.Polygon(bend([(6.15, 29.5), (5.42, 13.2), (6.1, 15.2), (6.92, 14.4)])).buffer(0.05))
    arrow = shapely.affinity.scale(shapely.affinity.translate(arrow, -x, -z), -1, 1, origin=(0, 0))
    seen_from_above(m, arrow, x, crown, z, "ink")
    # White cap on the shaft that turns while the film moves
    m.turn([(2.4, 72.0), (2.4, 73.1), (2.15, 73.4), (1.9, 73.4)], "turned", at=(57.9, 0, -14.4), axis="y", bevel=0.12, segments=40 if m.hero else None)
    m.turn([(1.95, 73.3), (1.95, 75.1), (1.7, 75.4), (0, 75.4)], "ivory", at=(57.9, 0, -14.4), axis="y", bevel=0.15, segments=40 if m.hero else None)
    seen_from_above(m, disc2d(1.05), 58.1, 75.4, -14.4, "black")


def flutes(shape, x, z, radius, depth, count):
    """Cuts the flutes of a knob into a flat outline."""
    turns = 2 * math.pi * np.arange(count) / count
    return shape.difference(shapely.ops.unary_union([sg.Point(x + radius * math.cos(t), z + radius * math.sin(t)).buffer(depth, 2) for t in turns])).buffer(0)


# -- Front and ends ------------------------------------------------------------


def front_controls(m):
    # Button for the depth of field, in its sleeve
    m.turn([(3.45, 21.0), (3.25, 21.2), (3.25, 24.65), (3.0, 24.9), (0, 24.9)], "turned", at=(-21.2, 49.85, 0), bevel=0.12, marks=1.0)
    # Lens release
    m.turn([(5.63, 21.6), (5.63, 25.7), (5.35, 26.0), (4.6, 26.0), (4.45, 25.7), (4.45, 24.0)], "silver", at=(47.2, 33.6, 0), bevel=0.12, marks=0.5)
    m.turn([(4.25, 24.0), (4.25, 26.9), (3.95, 27.2), (0, 27.2)], "turned", at=(47.2, 33.6, 0), bevel=0.15, marks=1.0)

    # Self timer
    x, y, z = -38.35, 19.1, 14.7
    m.turn([(6.65, z), (6.65, z + 0.9), (6.45, z + 1.1), (6.2, z + 1.1)], "black", at=(x, y, 0), bevel=0.1)
    m.turn([(6.2, z + 0.9), (6.2, z + 1.15), (5.95, z + 1.2)], "bright", at=(x, y, 0), bevel=0.03)
    m.turn([(6.0, z + 1.1), (6.0, z + 1.4), (5.0, z + 1.5), (5.0, z + 2.4)], "black", at=(x, y, 0), bevel=0.05)
    for a in (28, -8):
        t = math.radians(a)
        m.mesh(label(disc2d(0.3), (x + 6.32 * math.cos(t), y + 6.32 * math.sin(t), z + 1.12)), "ink", shade="point")
    arm = sg.Polygon([(x - 3.35, 20.0), (x - 2.95, 28.3), (x - 2.3, 36.2), (x + 2.3, 36.2), (x + 2.95, 28.3), (x + 3.35, 20.0)]).buffer(-0.7, 6).buffer(0.7, 6)
    m.mesh(place(closed(arm, 1.5, edge=0.2), at=(0, 0, z + 2.2)), "silver")
    if m.hero:
        for i in range(8):
            k = -0.86 + i * 1.72 / 7
            rib = sg.Polygon([(x + k * 2.55 - 0.13, 28.5), (x + k * 2.55 + 0.13, 28.5), (x + k * 2.1 + 0.12, 35.7), (x + k * 2.1 - 0.12, 35.7)])
            m.mesh(place(slab(rib, 0.28, edge=0.1, steps=1), at=(0, 0, z + 3.65)), "silver", shade="point")
    m.turn([(5.25, z + 2.2), (5.25, z + 3.9), (5.1, z + 4.05), (4.5, z + 4.1), (4.35, z + 4.35), (4.35, z + 4.75), (4.2, z + 4.85), (0, z + 4.85)], "silver", at=(x, y, 0), bevel=0.08, marks=0.6)
    for a in (22, 202):
        t = math.radians(a)
        m.mesh(label(disc2d(0.34), (x + 2.75 * math.cos(t), y + 2.75 * math.sin(t), z + 4.85)), "void", shade="point")
    m.mesh(label(sg.box(-0.09, -0.5, 0.09, 0.5), (x, y - 4.75, z + 4.08)), "inkdark", shade="point")
    m.turn([(2.3, z - 0.3), (2.3, z + 0.9), (2.0, z + 1.2), (0, z + 1.2)], "turned", at=(-37.6, 34.3, 0), bevel=0.15)

    # Knob that locks the mirror, on the left wall of the housing
    at = (housing_sides(21.5)[0], 21.5, 23.6)
    m.turn([(5.5, -0.2), (5.5, 1.7), (5.2, 2.0), (4.85, 2.0), (4.8, 1.75), (4.55, 1.75), (4.5, 2.1), (4.3, 2.3), (0, 2.3)], "bright", at=at, axis="-x", bevel=0.1, marks=0.8)
    if m.hero:
        # Its ridges run diagonally: drawn on a face that looks to the left, front of the camera to the left
        side = np.column_stack([[0, 0, -1.0], [0, 1.0, 0], [-1.0, 0, 0]])
        side[:, 0] = np.cross(side[:, 1], side[:, 2])
        for k in (-2.4, -0.8, 0.8, 2.4):
            ridge = shapely.affinity.rotate(slot2d(9, 1.0, 0.1, at=(0, k)), 38, origin=(0, 0)).intersection(sg.Point(0, 0).buffer(3.95, 24))
            m.mesh(place(slab(ridge, 1.5, edge=0.2), at=(at[0] - 2.2, at[1], at[2]), matrix=side), "silver", shade="point")


def ends(m):
    # Flash terminal on the right front corner
    out = FRONT_BEVEL
    turn_ = np.column_stack([np.cross([0, 1.0, 0], out), [0, 1.0, 0], out])
    at = np.array([70.95, 62.7, 11.21]) - out * 0.78
    rings = [(4.93, 0.9), (4.93, 1.35), (4.65, 1.55), (4.0, 1.55), (3.85, 1.3), (3.25, 1.55), (3.05, 1.55), (2.45, 1.1), (2.4, 0.4)]
    m.mesh(place(lathe([(5.05, -0.3), (5.05, 0.95), (4.8, 1.0)], bevel=0), at=at, matrix=turn_), "black", shade="point")
    m.mesh(place(lathe(rings, bevel=0, segments=64 if m.hero else 24), at=at, matrix=turn_), "turned", shade="point", turned=(at, out, 0.5))
    m.mesh(place(lathe([(2.45, 0.75), (0, 0.75)], bevel=0), at=at, matrix=turn_), "void", shade="point")
    if m.hero:
        m.mesh(place(lathe([(1.5, 0.7), (1.5, 1.1), (1.1, 1.1), (1.1, 0.7)], bevel=0), at=at, matrix=turn_), "bright", shade="point")
        m.mesh(place(lathe([(0.5, 0.7), (0.5, 1.05), (0, 1.1)], bevel=0), at=at, matrix=turn_), "bright", shade="point")

    for side in (-1, 1):
        x, y, z = side * 76.75, 62.35, 2.3
        eye = sg.Point(x, y).buffer(2.75, 28).union(sg.box(min(x, side * 74.1), y - 2.75, max(x, side * 74.1), y + 2.75))
        eye = eye.difference(sg.Point(x, y).buffer(1.62, 24))
        m.mesh(place(closed(eye, 2.7, edge=0.55 if m.hero else 0.3, steps=3 if m.hero else 1), at=(0, 0, z - 1.35)), "bright", shade="point")
        m.turn([(3.15, -0.1), (3.15, 0.35), (2.9, 0.6), (0, 0.6)], "bright", at=(side * 74.2, y, z), axis="x" if side > 0 else "-x", bevel=0.12)


# -- Back --------------------------------------------------------------------


def back(m):
    door = octagon(0.08, 6.05, 54.25) & block(-90, 90, 0, 60, -40, 0.15)
    door = soft(door, [e for e in edges_at(door, 54.25) if e.center().Z < 0.1], 1.1)
    door = fine(m, door, [e for e in edges_at(door, 6.05) if e.center().Z < 0.1], 0.35)
    m.add(door - back_covering(0), "door")
    m.add(back_covering(0.1) & octagon(-0.25, 5, 60), "skin")

    # Eyepiece
    x, y, z = 12.3, 74.55, -16.3
    frame = extrude(Plane(origin=(x, y, z - 4.9)) * RectangleRounded(24.0, 18.3, 1.5), amount=5.9)
    frame = fine(m, frame, edges_in(frame, z=(z - 4.95, z - 4.85)), 0.35)
    inner = hull([(x + s * 7.65, y + t * 5.2, z - 5.0) for s in (-1, 1) for t in (-1, 1)] + [(x + s * 7.0, y + t * 4.5, z - 3.4) for s in (-1, 1) for t in (-1, 1)])
    m.add(frame - inner, "door")
    m.mesh(place(flat(slot2d(14.0, 9.0, 0.3)), at=(x, y, z - 3.45), axis="-z"), "eye")

    # Knob that lets go of the finder
    m.turn([(4.55, 0), (4.55, 0.75), (4.3, 1.0), (3.45, 1.0), (3.1, 0.75), (2.3, 0.3), (2.1, 0.25)], "turned", at=(43.5, 62.2, -17.45), axis="-z", bevel=0.12, marks=0.6)
    m.turn([(2.1, -0.2), (2.1, 0.85), (1.85, 1.1), (0, 1.1)], "turned", at=(43.5, 62.2, -17.45), axis="-z", bevel=0.12, marks=0.9)
    for sx in (51.7, 0.3, -51.3):
        m.mesh(place(screw(1.1, height=0.12, slot=False, dome=0.4), at=(sx, 3.1, -17.6), axis="-z"), "bright", shade="point")
    for side in (-1, 1):
        m.mesh(place(screw(1.0, height=0.12, slot=False, dome=0.3), at=(side * 74.2, 3.0, -4.0), axis="x" if side > 0 else "-x"), "bright", shade="point")


# -- Base --------------------------------------------------------------------

# Places on the base plate: the reminder for the film in use, the tripod socket, and the height of the key
FILM, SOCKET, KEY_Z = (-58.8, -2.0), (4.0, 0.55), -2.0


def key_grip():
    """The silver half of the key that opens the back: a crescent with two feet."""
    turns = np.radians(np.linspace(125.3, 234.7, 24))
    left = [(60.55 + 11.25 * math.cos(q), KEY_Z + 11.25 * math.sin(q)) for q in turns]
    feet = [(55.1, KEY_Z - 9.1), (57.0, KEY_Z - 7.75), (59.05, KEY_Z - 7.75), (59.05, KEY_Z + 7.75), (57.0, KEY_Z + 7.75), (55.1, KEY_Z + 9.1)]
    grip = sg.Polygon(left + feet).buffer(-0.25, 4).buffer(0.25, 4).buffer(0.25, 4).buffer(-0.25, 4)
    return grip.difference(sg.Point(57.9, KEY_Z).buffer(5.12, 32))


def key_pocket():
    """Room around the key, wider at the left for a fingernail."""
    grip = key_grip().buffer(0.35, 4).intersection(sg.box(0, -40, 57.6, 40))
    return sg.MultiPolygon([grip, shapely.affinity.translate(grip, -1.7, 0)]).convex_hull.intersection(sg.box(0, -40, 57.6, 40)).simplify(0.06)


def underneath(m):
    def under(shape, x, z, zone, turn=0.0, y=0.0):
        m.mesh(label(shape, (x, y, z), "-y", turn=turn, lift=LIFT), zone, shade="point")

    def turned(profile, x, z, zone, y=0.0, **options):
        m.turn(profile, zone, at=(x, y, z), axis="-y", **options)

    # Reminder for the film: figures, a serrated ring and the name in the middle
    x, z = FILM
    turned([(7.5, -1.1), (7.5, -0.35), (7.35, -0.2), (0, -0.2)], x, z, "black", bevel=0.06, marks=0.2)
    turned([(5.07, -0.2), (5.07, 0.02), (3.56, 0.02), (3.56, -0.2)], x, z, "turned", bevel=0.04, marks=0.4)
    groove = [sector(3.6, 5.03, a, a + 2.4, 3) for a in np.arange(0, 360, 6.0)]
    under(sg.MultiPolygon(groove), x, z, "inkdark", y=0.02)
    under(engraved("ASA", 1.5, 0.36, spacing=0.3, width=1.15), x, z, "ink", -8, y=0.2)
    for text, a in (("E", 147), ("25", 102.5), ("50", 58), ("100", 15), ("200", -32.5), ("400", -75.7), ("800", -122), ("1600", -169.7)):
        q = math.radians(a)
        under(engraved(text, 1.6, 0.25, spacing=0.13, width=0.82), x + 6.2 * math.cos(q), z + 6.2 * math.sin(q), "ink", a + 90, y=0.2)
    under(sg.Polygon([(-51.2, -0.75), (-49.1, 0.3), (-49.1, -1.17)]), 0, 0, "inkred")
    under(sg.Polygon([(-51.2, -4.3), (-49.25, -5.2), (-49.1, -3.8)]), 0, 0, "ink")

    # Socket for a tripod
    x, z = SOCKET
    thread = [(3.0 + 0.24 * (i % 2), -0.9 - 0.3 * i) for i in range(11)]
    turned([(5.35, -1.5), (5.35, -0.15), (5.2, 0.0), (3.35, 0.0), (3.0, -0.35), *thread], x, z, "turned", bevel=0.05, marks=0.6)
    m.mesh(place(flat(disc2d(3.3)), at=(x, 4.0, z), axis="-y"), "void")

    # Key that opens the back
    lay = lambda shape, y, thick, zone: m.mesh(place(slab(shape, thick, edge=0.12), at=(0, y + thick, 0), matrix=UNDER), zone)
    disc = sg.Point(57.9, KEY_Z).buffer(8.0, 64)
    lay(key_grip(), 0.02, 1.4, "silver")
    lay(disc.intersection(sg.box(59.17, -40, 90, 40)).difference(sg.Point(57.9, KEY_Z).buffer(5.12, 48)), 0.05, 1.4, "knob")
    lay(sg.Point(57.9, KEY_Z).buffer(5.0, 48), 0.05, 1.4, "knob")
    m.mesh(place(flat(sg.Point(57.0, KEY_Z).buffer(10.6, 24)), at=(0, 2.6, 0), matrix=UNDER), "void")
    under(sg.Polygon([(63.8, -1.5), (63.8, -2.85), (65.8, -2.25)]), 0, 0, "ink", y=0.05)
    for points, barbs in (
        ([(49.35, 8.65), (48.0, 7.6), (46.8, 6.15), (45.75, 4.6)], [(45.75, 6.3), (45.6, 4.35), (47.4, 5.5)]),
        ([(61.1, 8.65), (63.8, 7.65), (65.5, 6.3), (66.75, 4.95)], [(66.1, 6.85), (66.9, 4.75), (65.1, 5.1)]),
    ):
        under(brush(points, 0.4).union(brush(barbs, 0.4, smooth=False)), 0, 0, "ink")
    for text, long, x, z in (("open", 6.35, 44.05, -2.75), ("close", 6.6, 69.1, -2.25)):
        word = lettering(text, 2.0, "Jost", slant=0.2, bold=0.09)
        x0, _, x1, _ = word.bounds
        under(shapely.affinity.scale(word, long / (x1 - x0), 1), x, z, "ink", 90)
    word = engraved("MADE IN JAPAN", 1.75, 0.36, spacing=0.26)
    x0, _, x1, _ = word.bounds
    under(shapely.affinity.scale(word, 18.2 / (x1 - x0), 1), 3.5, -14.8, "ink")


# -- Wear ----------------------------------------------------------------------


def uneven(s, seed):
    """Slow and quick ups and downs along an edge, about -0.7 to 0.7."""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(s))
    for size, share in ((11.0, 0.45), (3.1, 0.35), (1.1, 0.2)):
        knots = rng.uniform(-1, 1, int(s[-1] / size) + 3)
        out += share * np.interp(s / size, np.arange(len(knots)), knots)
    return out


def bare(m, path, first, second, r, *, amount=0.3, width=0.8, flare=0.5, seed=0, zone="markworn", step=0.55):
    """
    Bare metal along an edge that lost its paint. path runs along the edge as if it were sharp, first
    and second are the directions its two faces look (one for all points or one each) and r is how far
    the edge is rounded. amount says how much is gone on average, flare how much more at both ends.
    """
    path = np.array(path, float)
    cuts = np.linalg.norm(np.diff(path, axis=0), axis=1)
    along = np.concatenate([[0], np.cumsum(cuts)])
    s = np.linspace(0, along[-1], max(int(along[-1] / step), 4) + 1)

    def spread(values):
        values = np.broadcast_to(np.array(values, float), path.shape)
        out = np.column_stack([np.interp(s, along, values[:, k]) for k in range(3)])
        return out

    p = spread(path)
    a, b = (q / np.linalg.norm(q, axis=1, keepdims=True) for q in (spread(first), spread(second)))
    e = np.gradient(p, axis=0)
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    away = []
    for n, other in ((a, b), (b, a)):
        d = np.cross(e, n)
        away.append(d * -np.sign(np.einsum("ij,ij->i", d, other))[:, None])
    cos = np.einsum("ij,ij->i", a, b)[:, None]
    half = np.arccos(np.clip(cos, -1, 1)) / 2
    centre = p - r * (a + b) / (1 + cos)
    gone = amount - 0.14 + uneven(s, seed) + flare * (np.exp(-s / 1.4) + np.exp(-(s[-1] - s) / 1.4))
    crest = np.clip(gone / 0.3, 0, 1)
    v, n = [], []
    for part in (-1, -0.4, 0.4, 1):
        turn = part * crest[:, None] * half
        middle = (a + b) / np.linalg.norm(a + b, axis=1, keepdims=True)
        side = (b - a) / np.maximum(np.linalg.norm(b - a, axis=1, keepdims=True), 1e-9)
        out = middle * np.cos(turn) + side * np.sin(turn)
        point = centre + out * (r + 0.045)
        if abs(part) == 1:
            wide = 0.7 * width * np.clip(gone - 0.3, 0, 1.2) * (0.6 + 0.6 * np.abs(uneven(s, seed + 7 + int(part))) / 0.4)
            point = point + away[0 if part < 0 else 1] * wide[:, None]
        v.append(point), n.append(out)
    count = len(s)
    live = np.flatnonzero((gone[:-1] > 0.02) & (gone[1:] > 0.02))
    f = []
    for k in range(3):
        i, j = live + k * count, live + (k + 1) * count
        f += [np.stack([i, i + 1, j], 1), np.stack([i + 1, j + 1, j], 1)]
    if not len(live):
        return
    v, n, f = np.concatenate(v), np.concatenate(n), np.concatenate(f)
    turned = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f].mean(1)) < 0
    f[turned] = f[turned][:, ::-1]
    m.mesh((v, n, f), zone, shade="point")


def wear(m):
    """The brass that shows along the edges of the painted parts, and the bare steel on the back."""
    up, down = (0, 1, 0), (0, -1, 0)
    ring = HALF + [(-x, z) for x, z in reversed(HALF)]
    sides = []
    for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
        n = np.array([z1 - z0, 0, x0 - x1], float)
        n *= np.sign(n @ [x0 + x1, 0, z0 + z1 + 2.7])
        sides.append((np.array([x0, z0]), np.array([x1, z1]), n / np.linalg.norm(n)))
    at = lambda q, y: (q[0], y, q[1])
    for i, (a, b, n) in enumerate(sides):
        # Base plate: all round below, and the upright corners
        bare(m, [at(a, 0), at(b, 0)], n, down, 0.45, amount=0.44, width=0.6, seed=10 + i)
        before = sides[i - 1][2]
        bare(m, [at(a, 0.2), at(a, 5.8)], before, n, 0.45, amount=0.22, width=0.9, flare=0.45, seed=30 + i)
        bare(m, [at(a, 5.82), at(b, 5.82)], n, up, 0.12, amount=-0.12, width=0.4, flare=0.5, seed=50 + i)
        # Top plate: its upright corners, and the edge around the deck
        bare(m, [at(a, SEAM), at(a, DECK)], before, n, 0.45, amount=0.24, width=0.8, flare=0.5, seed=70 + i)
        bare(m, [at(a, 56.7), at(a, SEAM - 0.1)], before, n, 0.45, amount=-0.1, width=0.8, flare=0.6, seed=90 + i)
        if i == len(sides) - 1:
            # The front is broken by the housing
            for (p, q), seed in (((-66.0, -18.6), 110), ((43.4, 66.0), 111)):
                bare(m, [(p, DECK, 14.9), (q, DECK, 14.9)], n, up, 0.4, amount=0.26, width=0.6, seed=seed)
        else:
            bare(m, [at(a, DECK), at(b, DECK)], n, up, 0.4, amount=0.2, width=0.6, seed=120 + i)
    finder_wear(m)
    # Name plate and the lower corners of the housing
    plate = [(-14.6, 66.0, 31.3), (39.1, 66.0, 31.3), (38.4, 78.4, 30.9), (-14.2, 78.4, 30.9)]
    for i, side in enumerate((down, (1, 0.05, 0), up, (-1, 0.03, 0))):
        bare(m, [plate[i], plate[(i + 1) % 4]], (0, 0.03, 1), side, 0.18, amount=0.2 if i != 1 else 0.1, width=0.35, flare=0.4, seed=140 + i)
    x0, x1 = housing_sides(3.9)
    bare(m, [(x0 + 0.6, 3.9, FACE), (x1 - 0.6, 3.9, FACE)], (0, 0, 1), down, 0.35, amount=-0.12, width=0.5, flare=0.5, seed=150)
    for side, x, y0, y1 in ((-1, 0, 4.6, 66), (1, 1, 4.6, 66)):
        line = [(housing_sides(y)[x], y, FACE) for y in (y0, y1)]
        bare(m, line, (0, 0, 1), (side, 0, 0), 0.35, amount=-0.2, width=0.5, flare=0.6, seed=152 + side)
    # Rims of the counter, the rewind knob and the collar of the release
    for (x, z), r, y, amount, seed in (((-59.0, -1.6), 9.45, 82.0, 0.62, 160), ((-59.0, -1.6), 10.4, 79.42, 0.0, 161), ((58.2, -1.4), 8.98, 80.2, 0.5, 162), ((-39.9, -8.2), 6.7, 79.95, 0.0, 163)):
        t_ = np.linspace(0, 2 * math.pi, 90)
        out = np.column_stack([np.cos(t_), np.zeros(90), np.sin(t_)])
        slant = out * 0.93 + [0, 0.37, 0] if r == 9.45 else out
        bare(m, out * r + [x, y, z], slant, up, 0.15, amount=amount, width=0.35, flare=0, seed=seed, step=0.7)
    # Bare steel on the rails of the back, which stands out a little, and around the eyepiece
    for i in (2, 3, 4):
        a, b, n = sides[i]
        a, b = (q + 0.08 * (n + other)[[0, 2]] / (1 + n @ other) for q, other in ((a, sides[i - 1][2]), (b, sides[i + 1][2])))
        bare(m, [at(a, 6.05), at(b, 6.05)], n, down, 0.35, amount=0.3, width=0.3, flare=0.3, seed=170 + i, zone="markbare")
        s = np.linspace(0, 1, int(np.linalg.norm(b - a) / 0.6) + 2)
        far = np.minimum(s, 1 - s) * np.linalg.norm(b - a)
        for y, amount, wide in ((53.05, -0.12, 0.15), (49.86, 0.0, 0.2), (8.8, -0.05, 0.15)):
            gone = amount + uneven(s * np.linalg.norm(b - a), 180 + i + int(y)) + 0.35 * np.exp(-far / 2.5)
            line = np.column_stack([a[0] + s * (b[0] - a[0]), np.full(len(s), y), a[1] + s * (b[1] - a[1])]) + n * 0.02
            m.mesh(ribbon(line, np.tile(n, (len(s), 1)), wide * np.clip(0.5 + 1.6 * gone, 0.3, 1.6), gone > 0), "markbare", shade="point")
    path, out = [], []
    for cx, cy, a0 in ((22.8, 66.9, -90), (22.8, 82.2, 0), (1.8, 82.2, 90), (1.8, 66.9, 180)):
        for q in np.radians(np.linspace(a0, a0 + 90, 7)):
            out.append([math.cos(q), math.sin(q), 0])
            path.append([cx + 1.5 * out[-1][0], cy + 1.5 * out[-1][1], -21.2])
    bare(m, [*path, path[0]], (0, 0, -1), [*out, out[0]], 0.35, amount=0.62, width=0.45, flare=0, seed=190, zone="markbare")


def finder_wear(m):
    """The ridges of the finder, from the tip forward and round to the back."""
    face = lambda q, s=1: np.array([q[0] * s, q[1], q[2]], float)
    unit = lambda q: q / np.linalg.norm(q)

    def meet(*planes):
        p = np.array(planes, float)
        return np.linalg.solve(p[:, :3], p[:, 3])

    tip = meet(ROOF, (-ROOF[0], *ROOF[1:]), FACET)
    low, shoulder, middle, behind, top = (meet(*q) for q in ((ROOF, FACET, BAND), (ROOF, WALL, BAND), (ROOF, WALL, WALL_BEHIND), (ROOF, WALL_BEHIND, REAR), (ROOF, SLOPE, REAR)))
    for s in (-1, 1):
        put = lambda *points: [np.array(q) * [s, 1, 1] + [AX, 0, 0] for q in points]
        roof, wall, wall2 = (unit(face(q, s)) for q in (ROOF, WALL, WALL_BEHIND))
        facet, band, rear = (unit(face(q)) for q in (FACET, BAND, (0, 0, -1)))
        base = 200 + 20 * (s > 0)
        bare(m, put(tip, low), roof, facet, 0.35, amount=0.25, width=0.7, flare=0.5, seed=base)
        bare(m, put(low, shoulder), roof, band, 0.35, amount=0.2, width=0.6, flare=0.4, seed=base + 1)
        bare(m, put(shoulder, (shoulder[0], 72.0, 28.45)), band, wall, 0.35, amount=0.1, width=0.6, flare=0.4, seed=base + 2)
        bare(m, put(shoulder, middle), roof, wall, 0.35, amount=-0.05, width=0.5, flare=0.4, seed=base + 3)
        bare(m, put(middle, behind), roof, wall2, 0.35, amount=-0.1, width=0.5, flare=0.4, seed=base + 4)
        bare(m, put(behind, top), roof, rear, 0.35, amount=0.12, width=0.6, flare=0.5, seed=base + 5)
        bare(m, put(behind, (behind[0], 72.0, -16.3)), wall2, rear, 0.35, amount=0.05, width=0.6, flare=0.4, seed=base + 6)
    bare(m, [low * [-1, 1, 1] + [AX, 0, 0], low + [AX, 0, 0]], facet, band, 0.35, amount=0.2, width=0.45, flare=0.4, seed=240)
    slope = unit(face(SLOPE))
    bare(m, [top * [-1, 1, 1] + [AX, 0, 0], top + [AX, 0, 0]], slope, rear, 0.35, amount=0.05, width=0.5, flare=0.5, seed=241)
