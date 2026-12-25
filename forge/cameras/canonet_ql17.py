"""
Canon Canonet QL17 G-III (1972), silver.

Measured from studio photos of two silver bodies. The first one is shown from the front,
the back, above and underneath and from near the lens, and those five views were solved
together with one common set of dimensions. The second one gives another front view.
"""

import parts
from kit import *
from kit import _outward, _soften, tessellate
from nanocct.BRepFilletAPI import BRepFilletAPI_MakeFillet
from scipy.spatial import HalfspaceIntersection
from parts import *

ZONES = {
    "cover": "chrome-clean#dbdce1",
    "base": "chrome-clean#d4d5df",
    "skin": "bark@0.52*0.45#2e2d33",
    "trim": "chrome-clean#dedfe3",
    "bright": "chrome-bright#f4f3f9",
    "steel": "nickel#cdcac4",
    "ring": "silver-paint#f7f5f9",
    "focus": "plastic-grey#cdccd6",
    "shutter": "matte-black#0a0a0c",
    "nameplate": "lens-black#36363b",
    "void": "void",
    "frosted": "frosted#78797a",
    "beige": "plastic#cfc4a8",
    "mask": "gloss-black",
    "glassblack": "gloss-black",
    "plastic": "plastic-smooth#2e2b34",
    "blue": "chrome-bright#bfe0ff",
    "grey": "window#121315",
    "cushion": "window#303034",
    "cell": "cell#6f6e6a",
    "eye": "window#a9a8ad",
    "eyegold": "window-gold#d6c09a",
    "lamp": "window-blue#1c2350",
    "yellow": "ink-yellow#ffce58",
    "red": "enamel-red",
    "brown": "plastic#5d2f1c",
    "ink": "ink-black",
    "inkscale": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "markmodel": "chrome-clean",
    "markmodelred": "enamel-red",
    "markmodelblack": "enamel-new",
    "inkcream": "ink-white#ebe5d6",
    "inkblue": "ink-blue#3f6db0",
    "inkgreen": "ink-green#3fa04a",
    "inkorange": "ink-orange#eda044",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
}

FACTORY = "chrome"
SILVER = "chrome-clean"
BLACK = "enamel-new"
ROLES = {
    "metal": ["cover"],
    "base": ["base"],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": [],
    "barrel-ink": ["inkmakerlens", "inkmodellens"],
}

CX, CY = 7.11, 30.03  # the lens axis
FRONT, BACK = 16.1, -14.1  # the faces of the metal cover
DOOR = -16.2  # the back door and the base reach further behind
SIDE = 60.35  # half the length
DECK, LOW = 74.8, 72.95  # the top plate, and the part of it under the wind lever
HUB = (-43.5, 0.0)  # the axis of the wind lever, in (x, z)
KNOB = (43.1, -0.25)  # the axis of the rewind knob


def build(m):
    shell(m)
    cover(m)
    windows(m)
    names(m)
    door(m)
    hinge(m)
    for side in (-1, 1):
        strap_lug(m, side)
    sync_socket(m)
    shoe(m)
    rewind(m)
    wind_side(m)
    lever(m)
    behind(m)
    eyepiece(m)
    underside(m)
    lens(m)


# -- Helpers ---------------------------------------------------------------


def _hero():
    import kit

    return not kit._shelf


def soft(part, edges, radius):
    """Rounds edges. In the small version only what still shows there."""
    return parts.soft(part, edges, radius) if _hero() or radius > 0.9 else part


def storey(y0, y1, *, front=FRONT, back=BACK, side=SIDE, grow=0.0):
    """One storey of the body as a solid: a rounded rectangle seen from above, tighter in front than behind."""
    front, back, side = front + grow, back - grow, side + grow
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    shape = Pos(0, -(front + back) / 2) * Rectangle(2 * side, front - back)
    shape = fillet(shape.vertices().sort_by(Axis.Y)[:2], 6.0 + grow)
    shape = fillet(shape.vertices().sort_by(Axis.Y)[-2:], 8.2 + grow)
    return extrude(seen * shape, amount=y1 - y0)


def rim(part, y, radius):
    """Rounds the whole rim at one height. radius(z) says how much, so that the front can stay crisper than the ends."""
    make = BRepFilletAPI_MakeFillet(part.wrapped)
    make.Add(edges_at(part, y)[0].wrapped)
    count = make.NbEdges(1)
    line = [Edge(make.Edge(1, i + 1)) for i in range(count)]
    for i, e in enumerate(line):
        p, q = e @ 0, e @ 1
        after = line[(i + 1) % count]
        if min((p - after @ 0).length, (p - after @ 1).length) < 1e-4:
            p, q = q, p
        make.SetRadius(radius(p.Z), radius(q.Z), 1, i + 1)
    make.Build()
    return Solid(make.Shape())


def walls(rings, smooth=40):
    """A skin through a stack of closed outlines that all have the same number of points."""
    rings = [np.asarray(r, float) for r in rings]
    quads = np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(rings, rings[1:])])
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    middle = quads.mean(1)
    if np.einsum("ij,ij->", normal, middle - middle.mean(0)) < 0:
        normal = -normal  # the outlines ran the other way round
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def lay(shape, at, right, up, lift=LIFT):
    """Print on a face that slopes. right and up are the directions of the lettering."""
    right, up = (np.asarray(q, float) / np.linalg.norm(q) for q in (right, up))
    out = np.cross(right, up)
    v, _, f = flat(shape)
    turn = np.column_stack([right, up, out])
    return _outward(v @ turn.T + np.asarray(at, float) + out * lift, np.tile(out, (len(v), 1)), f)


def bar(shape, z0, z1, edge=0.1):
    """A flat outline given length along the third direction, with both ends closed."""
    half = slab(shape, (z1 - z0) / 2, edge=edge)
    return place(merge([half, place(half, matrix=np.diag([1.0, 1.0, -1.0]))]), at=(0, 0, (z0 + z1) / 2))


def polar(points, at=(0.0, 0.0)):
    """Points given as (angle in degrees, radius)."""
    return [(at[0] + r * math.cos(math.radians(a)), at[1] + r * math.sin(math.radians(a))) for a, r in points]


def sector(a0, a1, r0, r1, count=16):
    """A piece of a ring as a flat shape."""
    turn = np.linspace(a0, a1, count)
    return sg.Polygon([*polar((a, r0) for a in turn), *polar((a, r1) for a in turn[::-1])])


def fitted(text, high, wide, stroke, spacing=0.14):
    """Engraved lettering whose whole height and width, cut included, are the measured ones."""
    make = lambda k: engraved(text, high - stroke, stroke, spacing=spacing, width=k)
    span = lambda s: s.bounds[2] - s.bounds[0]
    a, b = span(make(0.5)), span(make(1.0))
    shape = make(0.5 + 0.5 * (wide - a) / (b - a)) if b - a > 1e-6 else make(1.0)
    x0, _, x1, _ = shape.bounds
    return shapely.affinity.translate(shape, -(x0 + x1) / 2, 0)


def printed(text, high, wide, font, **style):
    """Printed lettering in a given height and width, about its middle."""
    shape = lettering(text, high, font, **style)
    x0, y0, x1, y1 = shape.bounds
    shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return shapely.affinity.scale(shape, wide / (x1 - x0), 1, origin=(0, 0))


def traced(text):
    """An outline taken from a photo, in hundredths of a millimetre. Lines with a minus are holes in the shape before."""
    rings = [(line[0], [tuple(int(n) / 100 for n in q.split(",")) for q in line[1:].split()]) for line in text.split("\n") if line]
    shapes = []
    for kind, ring in rings:
        if kind == "+":
            shapes.append((ring, []))
        else:
            shapes[-1][1].append(ring)
    return sg.MultiPolygon([sg.Polygon(*s) for s in shapes]).buffer(0)


#: Lays an outline drawn in (x, z) flat, its thickness going up
UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])


def lying(shape, y0, y1, edge=0.1):
    """A flat outline drawn in (x, z), given thickness from y0 up to y1. Its underside stays open."""
    return place(slab(shape, y1 - y0, edge=edge), at=(0, y0, 0), matrix=UP)


# -- Body ------------------------------------------------------------------

#: Where the base plate ends and the lip of the door begins, seen from below, in (x, z)
SEAM = [(-70, -1.2), (-58.8, -1.4), (-57.1, -1.75), (-56.3, -2.6), (-55.9, -4.2), (-55.5, -6.4), (-54.4, -8.2), (-52.9, -9.3), (-51.0, -9.8), (-30.2, -10.1), (47.3, -10.4), (49.9, -10.1), (51.8, -9.3), (53.2, -7.9), (54.0, -6.0), (54.2, -3.6), (54.3, -0.7), (54.6, 0.0), (55.3, 0.4), (58.7, 0.9), (70, 0.95)]


def shell(m):
    """The covering in front, the base plate and the dark inside that shows in the seams."""
    upright = Rot(90, 0, 0)
    m.add(storey(0.9, 54.2, front=14.9, back=-15.0, side=59.0) + storey(54.0, 56, front=14.9, back=-13.9, side=59.0) - Pos(0, 3.4, -3.8) * (upright * Cylinder(4.7, 6.9)), "void")
    m.add(storey(5.6, 55.2, front=15.5, back=-9, side=59.65) - block(0, 80, 0, 60, -20, 0.85) - block(-80, 0, 0, 60, -20, 2.9), "skin")
    ahead = sg.Polygon([*SEAM, (70, 40), (-70, 40)]).buffer(-0.09, join_style=2)
    plate = rim(storey(0, 5.7, front=15.95, back=DOOR), 0, lambda z: 1.9)
    plate = soft(plate, edges_at(plate, 5.7), 0.25)
    # The bed of the battery cover, the tripod socket and the low place round the rewind button
    plate -= block(CELL[0], CELL[1], -1, 4, CELL[2], CELL[3]) + Pos(0, 2.5, -3.8) * (upright * Cylinder(4.72, 7))
    low = block(-30.6, -19.1, -1, 0.85, -9.2, -1.6)
    low = soft(low, [e for e in low.edges() if e.length < 2 and abs(e.center().Z + 1.6) < 0.1], 2.4)
    plate -= low
    near = lambda c: -31 < c.X < -18.8 and -9.6 < c.Z < -1.4
    plate = soft(plate, [e for e in edges_at(plate, 0) if near(e.center())], 0.4)
    m.add(plate & plan(ahead, -1, 7), "base")


def shoulder(z):
    """How round the upper edge of the cover is: crisp in front, softer behind, softest at the ends."""
    return 0.8 if z > FRONT - 0.1 else 2.5 if z < BACK + 0.1 else 3.4


def cover(m):
    """The top cover. Under the wind lever it lies lower, and the step between the two leans."""
    low = rim(storey(51.0, LOW), LOW, shoulder)
    high = rim(storey(51.0, DECK), DECK, shoulder)
    foot = sg.Polygon([(-28.7, 40), (-28.7, -5.5), (-8.8, -20), (90, -20), (90, 40)])
    step = hull([(x, y, z) for y in (71.0, DECK) for x, z in foot.buffer(-(y - LOW) * 0.65, join_style=2).exterior.coords[:-1]])
    step = soft(step, [e for e in step.edges() if abs(e.center().X + 28.5) < 1.6 and abs(e.center().Z + 5.0) < 1.6 and e.length < 6], 1.6)
    step = soft(step, [e for e in edges_at(step, DECK) if e.center().X < -8 and -19 < e.center().Z < 39], 0.45)
    part = low + (high & step)
    part -= block(-80, 80, 50, 55.0, -40, 7.4) + block(0, 80, 50, 55.0, 7, 11.4)
    # The field with the maker's name lies a hair lower
    field_ = sg.Polygon([(-80, 59.3), (-16.6, 59.3), (-15.3, 59.6), (-14.4, 60.5), (-8.8, 74.3), (-8.3, 80), (-80, 80)])
    part -= face_on(field_, 9, 20) - storey(50, 76, front=FIELD)
    crest = lambda c: abs(c.Z - FRONT) < 0.02 and (abs(c.Y - 59.35) < 0.4 and c.X < -14.5 or -16 < c.X < -8 and 59.2 < c.Y < 73.9)
    part = soft(part, [e for e in part.edges() if crest(e.center())], 0.3)
    # Pockets behind the windows, for the rewind knob, the shoe and the hub of the wind lever
    part -= face_on(FROSTED, 14.4, 18) + block(-4, 15, 61.5, 70.5, 5.4, 14.6)
    part -= block(*FINDER, 15.0, 18) + block(13.8, 52.5, 57.25, 72.58, -2.4, 15.05)
    part -= Pos(KNOB[0], 74.1, KNOB[1]) * (Rot(90, 0, 0) * Cylinder(11.1, 1.8))
    part -= block(-7.9, 13.7, 74.0, 76, -11.7, 5.2)
    part -= Pos(HUB[0], 72.6, HUB[1]) * (Rot(90, 0, 0) * Cylinder(9.0, 1.6))
    part -= block(26.0, 38.6, 61.2, 70.4, -15, -13.0)
    for x0, x1, y0, y1 in ((-16.75, -11.67, 63.96, 67.4), (-34.25, -32.0, 61.2, 63.8)):
        part -= block(x0, x1, y0, y1, -15, -12.4)
    m.add(part, "cover")


#: The field with the maker's name lies a little deeper than the rest of the front
FIELD = FRONT - 0.34
#: The frosted window that lights the frame lines, and the opening of the finder
FROSTED = sg.Polygon([(-6.87, 72.58), (16.92, 72.58), (16.92, 59.42), (-12.08, 59.42)])
FINDER = (22.08, 47.9, 57.25, 72.58)


def windows(m):
    x0, x1, y0, y1 = FINDER
    m.mesh(place(slab(FROSTED.difference(FROSTED.buffer(-0.14, join_style=2)), 0.9, edge=0), at=(0, 0, 15.1)), "mask", shade="point")
    hole = sg.box(3.7, 62.6, 11.25, 69.15)
    m.mesh(place(flat(FROSTED.difference(hole), print=False), at=(0, 0, 15.14)), "frosted")
    # Behind its hole lies the rangefinder
    m.mesh(place(well(17.0, 8.8, 9.0), at=(5.1, 66, 14.55)), "eye")
    m.mesh(place(slab(hole.buffer(0.35).difference(hole), 0.5, edge=0), at=(0, 0, 14.2)), "mask", shade="point")
    m.mesh(label(sg.box(1.4, 62.6, 2.2, 69.2), (0, 0, 5.6)), "cushion", shade="point")
    m.mesh(label(sg.box(4.7, 63.3, 9.0, 67.0), (0, 0, 5.6)), "cushion", shade="point")
    # The glass of the finder is painted black from behind around its opening
    clear = slot2d(17.7, 12.1, 0.3, at=(33.15, 66.25))
    m.mesh(place(flat(sg.box(x0, y0, x1, y1).difference(clear), print=False), at=(0, 0, 15.9)), "glassblack")
    m.mesh(place(well(38.5, 15.2, 17.2), at=(33.1, 64.9, 15.0)), "grey")
    # What stands at the back of it: the frame lines, a mirror, the lens of the finder and the eye behind it
    back = lambda points, z, zone: m.mesh(place(flat(points if hasattr(points, "area") else sg.Polygon(points), print=False), at=(0, 0, z)), zone)
    back(sg.box(14.0, 57.4, 52.2, 72.4), -2.1, "grey")
    back(sg.box(14.0, 57.4, 52.2, 60.25), 5.0, "grey")
    if not m.hero:
        back(slot2d(6.6, 4.4, 0.7, at=(32.6, 65.9)), -1.3, "blue")
        return
    back([(24.4, 63.55), (28.9, 63.5), (29.2, 63.2), (36.1, 63.3), (36.0, 61.6), (35.6, 60.5), (31.0, 60.1), (26.7, 60.2), (25.3, 61.4)], -1.7, "cushion")
    back([(24.2, 67.6), (25.2, 68.4), (26.9, 68.7), (28.45, 68.7), (28.5, 63.65), (24.4, 63.65), (24.0, 65.5)], -1.7, "frosted")
    back(slot2d(6.6, 4.4, 0.7, at=(32.6, 65.9)), -1.3, "blue")
    m.mesh(place(flat(sg.Polygon([(19.55, 64.2), (21.35, 64.5), (21.35, 68.4), (22.5, 68.5), (22.5, 63.05), (19.75, 61.25)])), at=(0, 0, -1.4)), "yellow")


def names(m):
    """The maker's name, the badge, the index of the lens and the lettering of the top plate."""
    m.mesh(label(traced(CANON), (0, 0, FIELD)), "inkmaker", shade="point")
    plate = sg.box(-47.2, 40.55, -25.1, 46.3)
    m.mesh(place(slab(plate, 1.1, edge=0.35, steps=1), at=(0, 0, 15.3)), "markmodel", shade="point")
    m.mesh(label(traced(BADGE), (0, 0, 16.4)), "markmodelred", shade="point")
    m.mesh(label(traced(QL), (0, 0, 16.4)), "markmodelblack", shade="point")
    m.mesh(label(brush([(-11.0, 56.2), (-9.3, 53.9)], 0.42, smooth=False), (0, 0, FRONT)), "ink", shade="point")
    m.mesh(label(traced(NAME), (0, DECK, 0), "y"), "inkmodel", shade="point")
    film = shapely.ops.unary_union([disc2d(1.1, inner=0.87, segments=16), sg.box(-3.4, -0.1, -1.0, 0.1), sg.box(1.0, -0.1, 3.0, 0.1), sg.box(-1.0, -0.06, 1.0, 0.06)])
    m.mesh(label(film, (18.9, DECK, -10.8), "y"), "ink", shade="point")


# -- Back door -------------------------------------------------------------


def door(m):
    """The back door comes round the end where it opens. The covering is let into it."""
    lip = [(-70, -1.4), *SEAM[1:-3], (55.0, 0.0), (56.5, 0.1), (58.6, -0.35), (60.0, -0.9), (70, -0.94)]
    behind_ = plan(sg.Polygon([*lip, (70, -40), (-70, -40)]).buffer(-0.09, join_style=2), -1, 60)
    metal = rim(storey(0, 54.6, back=DOOR), 0, lambda z: 2.2)
    metal = soft(metal, edges_at(metal, 54.6), 0.55) & behind_
    metal -= block(-80, 0, 5.0, 60, -2.45, 20) + block(0, 80, 0.9, 60, -0.94, 20) + block(-80, 80, 0.9, 60, 1.0, 20)
    # Where the covering lies
    field_ = face_on(sg.box(-40, 10.35, -3.9, 50.65).union(sg.box(-40, 10.35, -20, 50.65)).buffer(-1.3).buffer(1.3, 8), -80, 80)
    field_ = Rot(0, -90, 0) * field_
    left = block(-80, 0, 10.35, 50.65, -40, -2.4)
    recess = (field_ + left) - storey(5, 56, back=DOOR, grow=-0.6)
    m.add(metal - recess, "base")
    skin = storey(10.4, 50.6, back=DOOR, grow=-0.13) & (field_ + left)
    m.add(skin, "skin")
    # The light trap between the door and the body
    m.add(block(58.5, 59.75, 1.5, 54, -0.35, 0.4), "plastic")
    # A smooth label below, with the maker and the place in white
    x0, x1, y0, y1 = -34.7, 6.2, 18.2, 23.3
    m.mesh(place(slab(slot2d(x1 - x0, y1 - y0, 0.2), 0.14, edge=0.05), at=((x0 + x1) / 2, (y0 + y1) / 2, DOOR + 0.12), axis="-z"), "nameplate")
    at = lambda x, y: (x, y, DOOR - 0.02)
    m.mesh(label(printed("CANON INC.", 1.5, 11.9, "Arimo", wght=700), at(4.64 - 5.95, 20.7 + 0.75), "-z"), "inkmakerlens", shade="point")
    m.mesh(label(printed("MADE IN TAIWAN R.O.C.", 1.43, 19.8, "Arimo", wght=700), at(4.64 - 9.9, 18.64 + 0.72), "-z"), "inkcream", shade="point")


def hinge(m):
    """Five pieces of tube on one pin at the left end."""
    joints = [6.3, 13.5, 25.0, 36.0, 47.0, 55.0]
    for a, b in zip(joints, joints[1:]):
        m.turn([(1.3, a + 0.06), (1.95, a + 0.06), (1.95, b - 0.06), (1.3, b - 0.06)], "trim", at=(-58.95, 0, 0.25), axis="y", bevel=0.12, marks=0.1, segments=40)
    m.turn([(1.5, 6.0), (1.5, 55.6), (0, 55.6)], "void", at=(-58.95, 0, 0.25), axis="y", bevel=0, segments=16)
    m.add(block(-60.6, -58, 5.6, 6.2, -2.4, 2.8), "void")
    m.mesh(place(screw(1.4, height=0.3, cross=True, turn=12, dome=0.35), at=(-SIDE, 57.7, -2.1), axis="-x"), "trim", shade="point")


def strap_lug(m, side):
    """A wedge with a cross hole at its round end, carrying a double split ring."""
    tip = (65.1, 59.5)
    outline = sg.Point(*tip).buffer(2.5, 16).union(sg.box(59.2, 55.6, 60.4, 62.9)).convex_hull.difference(sg.Point(64.9, 59.5).buffer(1.75, 10))
    if side < 0:
        outline = shapely.affinity.scale(outline, -1, 1, origin=(0, 0))
    m.mesh(bar(outline, 9.1, 12.4, edge=0.4), "trim")
    if not m.hero:
        m.mesh(place(torus(8.0, 1.0, segments=24, sides=6), at=(side * 64.9, 50.6, 10.75), matrix=rotation(90 + 4 * side, (0, 1, 0))), "bright", shade="point")
        return
    for shift in (-0.6, 0.6):
        m.mesh(place(torus(8.0, 0.6), at=(side * 64.9 + shift, 50.45, 10.75), matrix=rotation(90, (0, 1, 0))), "bright", shade="point")


def sync_socket(m):
    """The flash socket on the right end, sitting on a cream plastic disc."""
    at = (SIDE, 65.2, 2.95)
    m.turn([(4.1, -0.4), (4.1, 1.2), (3.8, 1.5), (0, 1.5)], "beige", at=at, axis="x", bevel=0.2, marks=0)
    at = (SIDE, 65.8, -2.1)
    m.turn([(3.55, -0.4), (3.55, 1.6), (3.3, 1.85), (2.95, 1.85), (2.8, 1.6), (2.8, 0.6)], "bright", at=at, axis="x", bevel=0.1, shade="point")
    m.turn([(2.85, 0.7), (1.4, 0.7)], "brown", at=at, axis="x", bevel=0, marks=0)
    m.turn([(1.5, 0.6), (1.5, 1.55), (1.0, 1.6), (0.95, 0.6)], "bright", at=at, axis="x", bevel=0.05, shade="point")
    m.turn([(1.0, 0.75), (0, 0.75)], "void", at=at, axis="x", bevel=0)


# -- Top plate -------------------------------------------------------------


def shoe(m):
    """The accessory shoe: two bent rails with leaf springs on a steel floor, and the contacts of a system flash."""
    m.mesh(lying(sg.box(-7.4, -11.6, 12.4, 4.2).difference(INSERT), 73.6, 75.1, 0.08), "trim")
    for side in (-1, 1):
        x = lambda q: q if side < 0 else 4.97 - q
        turn = np.radians(np.linspace(180, 90, 7))
        line = [(-7.08, 73.8), *[(-6.43 + 0.65 * math.cos(t), 76.88 + 0.65 * math.sin(t)) for t in turn], (-4.12, 77.53)]
        rail = sg.LineString([(x(a), b) for a, b in line]).buffer(0.47, cap_style=2, join_style=2)
        m.mesh(bar(rail, -11.55, 4.25, edge=0.12), "trim")
        if m.hero:
            # A leaf spring under the lip bows out of it
            bow = [(x(-4.5 + 1.2 * math.sin(math.pi * k)), z) for z, k in zip(np.linspace(3.6, -8.2, 14), np.linspace(0, 1, 14))]
            m.mesh(lying(sg.Polygon([(x(-5.2), 3.6), *bow, (x(-5.2), -8.2)]).buffer(0), 76.25, 76.5, 0.05), "bright", shade="point")
        a, b = sorted((x(-4.6), x(0.0) if side < 0 else x(-1.2)))
        m.add(block(a, b, 73.8, 76.3 if side < 0 else 75.6, 4.35, 4.95), "trim", shade="point")
    m.mesh(lying(INSERT.buffer(-0.06), 73.8, 75.15, 0.1), "plastic", shade="point")
    m.turn([(3.0, 75.0), (3.0, 75.3), (2.75, 75.35), (2.6, 75.0)], "plastic", at=(2.9, 0, -5.3), axis="y", bevel=0.05, shade="point")
    m.turn([(2.6, 75.17), (2.1, 75.17)], "void", at=(2.9, 0, -5.3), axis="y", bevel=0)
    m.turn([(2.1, 75.1), (2.1, 75.4), (0, 75.45)], "steel", at=(2.9, 0, -5.3), axis="y", bevel=0.08, shade="point")
    m.turn([(0.9, 75.1), (0.9, 75.35), (0, 75.45)], "steel", at=(4.5, 0, -10.1), axis="y", bevel=0.08, shade="point")


#: The black plastic round the contacts, in (x, z)
INSERT = sg.box(-1, -12.1, 7, -5.2).union(sg.Point(3, -5.5).buffer(3.98, 16))


def rewind(m):
    """
    The rewind knob: a low drum milled down on both sides to a ridge for the fingers. The
    crank lies in that ridge, with its fluted grip in a niche at one end.
    """
    x, z = KNOB
    along = np.array([0.87, 0, 0.49]) / math.hypot(0.87, 0.49)
    aside = np.array([-along[2], 0, along[0]])
    lying_ = np.column_stack([along, aside, [0, 1.0, 0]])  # along the crank, across it, up
    here = Plane(origin=(x, 0, z), x_dir=tuple(along), z_dir=(0, 1, 0))  # its second axis is minus `aside`
    box = lambda a0, a1, s0, s1, y0, y1: here * (Pos((a0 + a1) / 2, -(s0 + s1) / 2, (y0 + y1) / 2) * Box(a1 - a0, s1 - s0, y1 - y0))
    m.turn([(11.05, 73.25), (9.0, 73.25)], "void", at=(x, 0, z), axis="y", bevel=0)
    top = 79.8
    drum = Pos(x, 73.3, z) * (Rot(-90, 0, 0) * Cylinder(10.2, top - 73.3, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    for s, low, bend in ((1, 76.0, 2.0), (-1, 76.4, 2.2)):
        curve = [(5.1 + 5.9 * k, low + (top - low) * (1 - k) ** bend) for k in np.linspace(0, 1, 9)]
        point = lambda q, h: tuple(np.array([x, h, z]) - along * 14 + aside * s * q)
        edge = [Edge.make_spline([Vector(*point(q, h)) for q, h in curve]), *Polyline(point(*curve[-1]), point(11, 90), point(5.1, 90), point(*curve[0])).edges()]
        drum -= Solid.extrude(Face(Wire(edge)), Vector(*(along * 28)))
    drum = soft(drum, [e for e in drum.edges() if e.center().Y > 75.6], 0.6)
    drum -= box(-12, 12, -2.35, 2.95, 78.9, 82) + box(4.4, 12, -2.35, 2.95, 76.3, 80) + box(-12, -6.5, -2.35, 2.95, 76.6, 80)
    m.add(drum, "trim")
    for a0, a1, floor in ((-9.9, -6.6, 76.65), (4.5, 9.9, 76.35)):
        m.mesh(place(flat(sg.box(a0, -2.33, a1, 2.93).intersection(disc2d(10.05)), print=False), at=(x, floor, z), matrix=lying_), "void", shade="point")
    # The crank from the side. At its far end it bends down over the rim
    side = [(9.8, 78.35), (9.95, 78.6), (9.95, 79.0), (9.75, 79.25), (9.4, 79.4), (-7.2, 79.88), (-8.3, 79.65), (-9.2, 79.05), (-9.85, 78.2), (-10.05, 77.45), (-9.4, 77.45), (-9.1, 77.95), (-8.5, 78.5), (-7.8, 78.9), (9.4, 78.3)]
    crank = bar(sg.Polygon(side), -2.05, 2.7, edge=0.1)
    m.mesh(place(crank, at=(x, 0, z), matrix=np.column_stack([along, [0, 1.0, 0], aside])), "trim")
    grip = tuple(np.array([x, 0, z]) + along * 7.3 + aside * 0.3)
    m.turn([(2.45, 76.4), (2.45, 78.4), (1.2, 78.5)], "plastic", at=grip, axis="y", bevel=0.1, teeth=(26, 0.25, 76.45, 78.35, "flat"))


def wind_side(m):
    """The wind lever turns round a double disc with the release in its middle."""
    at = (HUB[0], 0, HUB[1])
    m.turn([(8.95, 72.0), (6.0, 72.0)], "void", at=at, axis="y", bevel=0)
    m.turn([(8.4, 72.0), (8.4, 73.5), (8.75, 74.2), (9.3, 74.55), (9.75, 74.6), (9.95, 74.85), (9.95, 75.9), (9.75, 76.12), (9.45, 76.12)], "trim", at=at, axis="y", bevel=0.08, marks=0.3)
    m.turn([(9.45, 76.0), (9.45, 76.5)], "void", at=at, axis="y", bevel=0)
    m.turn([(9.3, 76.42), (9.95, 76.42), (9.95, 76.8), (9.5, 77.2), (6.95, 77.2)], "trim", at=at, axis="y", bevel=0.1, marks=0.6)
    m.turn([(7.0, 77.19), (6.9, 77.17), (5.1, 76.5), (5.0, 74.5)], "bright", at=at, axis="y", bevel=0.08, marks=0.3)
    m.turn([(5.1, 75.3), (4.2, 75.3)], "void", at=at, axis="y", bevel=0)
    at = (HUB[0], 0, HUB[1] + 0.1)
    m.turn([(4.4, 75), (4.28, 80.6), (4.0, 81.05), (3.3, 81.4), (2.55, 81.6)], "mask", at=at, axis="y", bevel=0.25, marks=0.1)
    thread = [(1.95, 81.62)]
    for i in range(7 if m.hero else 0):
        thread += [(1.55, 81.35 - 0.55 * i), (1.85, 81.08 - 0.55 * i)]
    m.turn([(2.55, 81.55), (2.5, 81.7), (2.0, 81.72), *thread, (1.6, 77.6)], "bright", at=at, axis="y", bevel=0, marks=0.2, smooth=20, shade="point")
    m.turn([(1.7, 77.7), (0, 77.7)], "void", at=at, axis="y", bevel=0)
    # Black plastic with the window of the frame counter between two bars
    base = sg.Polygon([(-37, -5.4), (-28.75, -5.4), (-28.75, 6.0), (-29.7, 7.0), (-37, 7.0)])
    m.mesh(lying(base, 72.5, 73.9, 0.25), "plastic")
    m.mesh(lying(sg.box(-37, 3.75, -28.8, 6.95).intersection(base.buffer(-0.1)), 73.4, 74.6, 0.35), "plastic")
    m.mesh(lying(sg.box(-37, -5.3, -28.8, -2.75), 73.4, 74.35, 0.3), "plastic")
    m.mesh(label(sg.box(28.95, -2.6, 36.5, 3.6), (0, 73.9, 0), "y"), "mask", shade="point")
    for a in (30.6, 31.3, 33.6):
        m.mesh(label(sg.box(a, -2.6, a + 0.12, 3.6), (0, 73.92, 0), "y"), "plastic", shade="point")


def lever(m):
    """The wind lever: a silver arm in a black plastic cover whose end is folded down behind the body."""
    x, z = HUB
    arc = [(x + 9.7 * math.cos(math.radians(a)), z + 9.7 * math.sin(math.radians(a))) for a in np.linspace(-105, -48, 9)]
    arm = sg.Polygon([*arc, (-34.5, -9.4), (-26.5, -11.0), (-26.5, -15.2), (-28.2, -15.4), (-33.0, -15.85), (-34.6, -15.7), (-36.0, -15.05), (-41.4, -11.9)]).buffer(0)
    m.mesh(bar_up(arm, 74.75, 75.95, 0.15), "trim")
    near = [(x + 10.2 * math.cos(math.radians(a)), z + 10.2 * math.sin(math.radians(a))) for a in np.linspace(-51, -36, 5)]
    front, rear = [(-27.9, -6.55), (-16.6, -12.0), (-10.5, -16.4)], [(-22.8, -18.2), (-29.5, -14.1)]
    cover_ = sg.Polygon([*near, *front, (-10.5, -17.5), *rear]).buffer(-0.4).buffer(0.4, 5)
    m.mesh(lying(cover_, 76.1, 77.5, 0.3), "plastic")
    under = cover_.intersection(sg.Polygon([(-28.3, -30), (-28.3, -9.2), (-30.5, -7.2), (-30.5, 0), (0, 0), (0, -30)])).buffer(-0.05)
    m.mesh(bar_up(under, 74.7, 76.4, 0.1), "plastic")
    skirt = cover_.intersection(sg.box(-26.5, -30, 0, 0)).buffer(-0.05)
    m.mesh(bar_up(skirt, 74.0, 76.4, 0.2), "plastic")
    # Its end is a rounded bar that hangs down behind the body, with a slope in front of it
    end = block(-22.4, -9.9, 70.3, 78.25, -19.6, -16.9)
    end = soft(end, end.edges(), 1.15)
    m.add(end, "plastic")
    slope = hull([(-10.4, 76.0, -17.4), (-10.6, 76.0, -16.6), (-15.2, 76.0, -12.75), (-18.8, 76.0, -12.2), (-13.0, 76.0, -17.4), (-10.6, 78.0, -17.4), (-10.75, 77.95, -16.8), (-15.2, 77.85, -12.85), (-18.6, 77.8, -12.3), (-13.0, 78.0, -17.4)])
    m.add(soft(slope, [e for e in slope.edges() if e.center().Y > 77 and e.center().Z > -17.2], 0.25), "nameplate")
    arc = [(-22.0 - 3.0 * math.sin(k), 74.2 - 3.0 + 3.0 * math.cos(k)) for k in np.linspace(math.pi / 2, 0, 7)]
    gusset = sg.Polygon([(-20.5, 71.2), *[(-22.0 - 3.0 * (1 - math.cos(k)), 71.2 + 3.0 * math.sin(k)) for k in np.linspace(0, math.pi / 2, 7)], (-20.5, 74.4)])
    m.mesh(bar(gusset, -19.0, -17.3, 0.3), "plastic", shade="point")


def bar_up(shape, y0, y1, edge=0.1):
    """A flat outline drawn in (x, z) with thickness from y0 to y1, rounded above and below."""
    return place(bar(shape, y0, y1, edge), matrix=UP)


# -- Back and underneath ---------------------------------------------------


def behind(m):
    """What the back of the top cover carries besides the eyepiece."""
    m.turn([(2.8, -0.2), (2.8, 0.75), (2.45, 1.05), (0, 1.1)], "trim", at=(-1.0, 66.95, BACK), axis="-z", bevel=0.12, marks=0.6)
    # The window of the quick loading signal, with its striped roller, and the one of the film speed
    m.mesh(label(sg.box(11.67, 63.96, 16.75, 67.4), (0, 0, -12.55), "-z"), "grey", shade="point")
    for a, b, zone in ((14.35, 15.25, "red"), (15.25, 16.2, "inkcream"), (16.2, 16.75, "red")):
        m.mesh(label(sg.box(a, 63.96, b, 67.4), (0, 0, -12.6), "-z"), zone, shade="point")
    m.mesh(label(sg.box(32.0, 61.2, 34.25, 63.8), (0, 0, -12.55), "-z"), "mask", shade="point")
    m.mesh(place(screw(1.25, height=0.3, cross=True, turn=25, dome=0.35), at=(-23.6, 57.5, BACK), axis="-z"), "trim", shade="point")


def eyepiece(m):
    """The black frame round the eyepiece, and beside it the battery check with its blue lamp."""
    frame = block(20.3, 43.67, 56.67, 74.2, -16.55, -13.0)
    frame = soft(frame, [e for e in frame.edges() if e.length < 4 and abs(e.center().Z + 14.77) < 0.1], 1.2)
    frame = soft(frame, [e for e in frame.edges() if abs(e.center().Z + 16.55) < 0.02], 0.45)
    mouth = [(22.5, 59.4), (42.17, 59.4), (42.17, 72.17), (22.5, 72.17)]
    small = [(27.2, 62.3), (37.4, 62.3), (37.4, 69.3), (27.2, 69.3)]
    grown = lambda k: [(a[0] + (a[0] - b[0]) * k, a[1] + (a[1] - b[1]) * k, -16.55 - 1.95 * k) for a, b in zip(mouth, small)]
    frame -= hull([*grown(0.1), *((x, y, -14.6) for x, y in small)])
    frame -= block(27.2, 37.4, 62.3, 69.3, -14.7, -12.0)
    m.add(frame, "plastic")
    hole = slot2d(9.6, 6.5, 1.3, at=(-32.3, 65.8))
    m.mesh(place(slab(slot2d(10.4, 7.2, 0.1, at=(-32.3, 65.8)).difference(hole), 0.8, edge=0.25), at=(0, 0, -13.95), axis="-z"), "plastic", shade="point")
    # The view through it: grey, the upper part amber
    m.mesh(place(flat(hole.buffer(0.3), print=False), at=(0, 0, -14.1), axis="-z"), "eye")
    m.mesh(place(flat(sg.Polygon([(-35.6, 69.35), (-27.3, 69.35), (-27.3, 68.7), (-35.6, 65.2)]).intersection(hole.buffer(0.3)), print=False), at=(0, 0, -14.14), axis="-z"), "eyegold")
    panel = sg.box(43.0, 57.1, 51.4, 74.5).union(sg.box(43.0, 66.0, 52.27, 74.5)).buffer(-0.8).buffer(0.8, 6)
    plate = face_on(panel, -16.1, -13.0)
    plate = soft(plate, [e for e in plate.edges() if abs(e.center().Z + 16.1) < 0.02], 0.4)
    plate -= Pos(48.4, 69.0, -16.1) * Cylinder(2.3, 3.0)
    plate -= Pos(47.95, 62.4, -17.6) * Sphere(3.6)
    plate -= Pos(47.95, 62.4, -16) * Cylinder(1.75, 4.4)
    m.add(plate, "plastic")
    m.turn([(2.3, 0), (0, 0)], "void", at=(48.4, 69.0, -14.4), axis="-z", bevel=0)
    m.turn([(1.65, -0.5), (1.65, 0.6), (1.4, 0.85), (0, 0.95)], "lamp", at=(48.4, 69.0, -14.9 + 0.45), axis="-z", bevel=0.1, marks=0, shade="point")
    m.turn([(1.55, 0), (1.55, 2.7), (1.2, 3.0), (0, 3.05)], "red", at=(47.95, 62.4, -13.5), axis="-z", bevel=0.2, marks=0, shade="point")
    m.turn([(1.9, 0), (0, 0)], "void", at=(47.95, 62.4, -13.75), axis="-z", bevel=0)
    m.mesh(label(printed("CHECK", 1.6, 5.8, "Arimo", wght=700), (48.17, 72.87, -16.1), "-z"), "inkcream", shade="point")


def underside(m):
    for x, z, turn in ((-55.2, 7.5, 20), (50.55, 0.1, 50)):
        m.turn([(1.75, 0.0), (1.75, 0.03)], "void", at=(x, 0, z), axis="-y", bevel=0)
        m.mesh(place(screw(1.6, height=0.35, cross=True, turn=turn, dome=0.25), at=(x, 0.3, z), axis="-y"), "trim", shade="point")
    thread = [(3.17, 0.0)]
    for i in range(6 if m.hero else 0):
        thread += [(2.75, -0.55 - 0.85 * i), (3.17, -0.98 - 0.85 * i)]
    m.turn([(4.8, -0.2), (4.8, 0.06), (4.65, 0.12), (3.4, 0.12), (3.17, 0.0)], "plastic", at=(0, 0, -3.8), axis="-y", bevel=0, marks=0.4)
    m.turn([*thread, (2.9, -5.6)], "bright", at=(0, 0, -3.8), axis="-y", bevel=0, marks=0.3, smooth=20)
    m.turn([(3.0, -5.6), (0, -5.6)], "plastic", at=(0, 0, -3.8), axis="-y", bevel=0)
    # The battery cover slides sideways out of its bed
    x0, x1, z0, z1 = CELL
    slab_ = sg.box(x0 + 0.05, z0 + 0.05, 28.1, z1 - 0.05).difference(sg.box(10.7, -6.5, 13.0, -0.1))
    m.mesh(place(bar(slab_, 0.35, 1.9, edge=0.08), matrix=UP), "plastic")
    m.mesh(label(sg.box(x0, z0, x1, z1), (0, 1.4, 0), "-y"), "void", shade="point")
    m.mesh(label(sg.box(28.8, z0, x1, z1), (0, 1.0, 0), "-y"), "plastic", shade="point")
    word = printed("OPEN", 1.75, 6.6, "Arimo", wght=500)
    arrow = shapely.ops.unary_union([brush([(14.9, -0.95), (17.1, -1.65)], 0.2, smooth=False), sg.Polygon([(16.7, -0.95), (17.8, -1.9), (16.4, -2.1)]), brush([(14.9, -0.95), (14.9, -1.6)], 0.2, smooth=False)])
    m.mesh(label(word, (22.5, 0.35, -1.75), "-y"), "void", shade="point")
    m.mesh(label(arrow, (0, 0.35, 0), "-y"), "void", shade="point")
    # The rewind button in its low place
    m.turn([(2.2, 0.0), (2.2, 0.04)], "void", at=(-23.4, 0.85, -4.1), axis="-y", bevel=0)
    m.turn([(1.95, -0.2), (1.95, 0.85), (1.7, 1.05), (0, 1.1)], "trim", at=(-23.4, 0.95, -4.1), axis="-y", bevel=0.15, marks=0.2, shade="point")


#: The bed of the battery cover, in (x, z)
CELL = (9.8, 30.1, -8.1, 1.03)


# -- Lens ------------------------------------------------------------------


def notched(lines, centres, wide, deep):
    """A ring with straight grooves across its rim, only at the given angles. lines: (r, z) going up."""
    turn, sink = [], []
    half = math.degrees(wide / 2 / lines[0][0])
    for c in centres:
        turn += [c - half, c - half + 0.02, c + half - 0.02, c + half]
        sink += [0.0, deep, deep, 0.0]
    taken = np.array(sorted(centres))
    for a in np.arange(0, 360, 4.0):
        if np.min(np.abs((taken - a + 180) % 360 - 180)) > half + 0.8:
            turn.append(a)
            sink.append(0.0)
    order = np.argsort(np.mod(turn, 360))
    turn, sink = np.radians(np.mod(turn, 360)[order]), np.array(sink)[order]
    return walls([np.column_stack([(r - sink) * np.cos(turn), (r - sink) * np.sin(turn), np.full(len(turn), z)]) for r, z in lines], 38)


def cut_ring(m, profile, zone, at, cuts):
    """A turned ring with windows milled through its wall. cuts: (from angle, to angle, z0, z1, inner radius)."""
    part = revolve(Face(Wire(Polyline(*[(r, 0, z) for r, z in profile], close=True).edges())), Axis.Z)
    for a0, a1, z0, z1, r in cuts:
        part -= extrude(solid2d(sector(a0, a1, r, 40), Plane(origin=(0, 0, z0))), amount=z1 - z0, dir=(0, 0, 1))
    v, n, f = tessellate(part, 0.016 if m.hero else 0.12, 0.09 if m.hero else 0.4, 0.2)
    m.mesh(place((v, n, f), at=at), zone, turned=(np.asarray(at, float), np.array([0, 0, 1.0]), 0.15))


def lens(m):
    at = (CX, CY, 0)
    barrel(m, at)
    scales(m, at)
    front_of_lens(m, at)
    fittings(m, at)


def barrel(m, at):
    m.turn([(27.6, 15.3), (28.1, 15.5), (28.1, 22.2), (26.6, 22.2), (26.5, 21.4)], "focus", at=at, bevel=0.35, marks=0.15, segments=None if m.hero else 64)
    m.turn([(26.55, 21.9), (26.4, 22.0), (26.4, 25.2)], "ring", at=at, bevel=0, marks=0.1)
    m.turn([(26.3, 25), (26.3, 40)], "void", at=at, bevel=0, segments=72)
    ribs_a = [-48.25 + 4.0382 * i for i in range(18)] + [131.0 + 4.0382 * i for i in range(18)]
    ribs_b = [-2.9 + 4.0 * i for i in range(14)] + [161.3 + 4.0 * i for i in range(14)]
    if m.hero:
        m.mesh(place(notched([(27.55, 25.0), (27.8, 25.15), (27.8, 28.2), (27.35, 28.68)], ribs_a, 0.6, 0.4), at=at), "ring", shade="point")
        m.mesh(place(notched([(26.7, 34.95), (26.9, 35.1), (26.9, 39.75), (26.7, 40.0), (25.2, 40.85)], ribs_b, 0.42, 0.45), at=at), "shutter", shade="point")
    else:
        m.turn([(27.8, 25.0), (27.8, 28.2), (27.3, 28.7)], "ring", at=at, segments=64)
        m.turn([(26.9, 34.95), (26.9, 39.9), (25.2, 40.85)], "shutter", at=at, segments=64)
    m.turn([(27.6, 25.0), (26.3, 25.0)], "ring", at=at, bevel=0)
    m.turn([(27.35, 28.68), (26.4, 28.7)], "ring", at=at, bevel=0)
    speed = [(26.0, 28.9), (27.05, 28.9), (27.15, 29.0), (27.15, 34.7), (27.05, 34.8), (26.0, 34.8)]
    if m.hero:
        cut_ring(m, speed, "ring", at, [(81.4, 96.2, 30.7, 33.0, 26.35), (174.5, 233.5, 31.8, 32.8, 26.35)])
    else:
        m.turn([(26.5, 28.9), (27.15, 28.9), (27.15, 34.8), (26.5, 34.8)], "ring", at=at, segments=48)
    # The film speed stands in the upper slit, the lower one leaves room for its catch
    m.mesh(place(around(sg.box(-3.3, 30.75, 3.3, 32.95), 26.42, 0, at_angle=89.4), at=at), "steel", shade="point")
    m.mesh(place(around(sg.box(-0.9, 30.72, 0.9, 32.98), 26.5, 0, at_angle=83.2), at=at), "void", shade="point")
    m.mesh(place(around(sg.box(-7.2, 31.85, 7.2, 32.75), 26.42, 0, at_angle=190.3), at=at), "steel", shade="point")


#: Where the figures stand, in degrees, and how wide they are
SPEEDS = [("B", 72.0, 1.6), ("4", 80.1, 1.32), ("8", 87.9, 1.2), ("15", 96.7, 2.0), ("30", 104.4, 2.3), ("60", 112.3, 2.36), ("125", 120.35, 2.76), ("250", 128.4, 2.82), ("500", 136.4, 2.85)]
STOPS = [("16", 30.0, 1.7), ("11", 36.9, 1.2), ("8", 43.9, 1.05), ("5.6", 50.5, 2.3), ("4", 57.6, 1.2), ("2.8", 64.7, 2.3), ("2", 71.8, 1.05), ("1.7", 78.9, 1.95), ("A", 88.6, 1.6), ("28", 98.65, 2.3), ("20", 108.8, 2.3), ("14", 118.5, 2.1)]
FEET = [("2.6", 76.9, 2.1), ("3.5", 87.7, 2.1), ("5", 101.2, 0.95), ("7", 107.6, 0.95), ("10", 114.0, 1.65), ("15", 118.9, 1.65), ("ft", 136.2, 1.5)]
METRES = [("0.8", 77.1, 2.1), ("1", 87.7, 0.5), ("1.5", 101.6, 1.75), ("2", 107.7, 0.95), ("3", 114.0, 0.95), ("5", 118.9, 0.95)]


def scales(m, at):
    def put(shape, radius, z, angle, zone):
        m.mesh(place(around(shape, radius, z, at_angle=angle), at=at), zone, shade="point")

    def row(items, radius, z, high, zone, stroke):
        for text, angle, wide in items:
            put(fitted(text, high, wide, stroke), radius, z, angle, zone(text) if callable(zone) else zone)

    dot = lambda r: sg.Point(0, 0).buffer(r, 6)
    row(SPEEDS, 26.9, 37.15, 2.2, lambda t: "inkblue" if t == "30" else "inkcream", 0.28)
    put(dot(0.22), 26.9, 37.55, 66.6, "inkcream")
    row(STOPS, 27.8, 26.47, 1.95, lambda t: "red" if t == "A" else "inkblue" if t in ("28", "20", "14") else "inkscale", 0.27)
    row(FEET, 28.1, 20.75, 1.65, "inkgreen", 0.24)
    row(METRES, 28.1, 17.95, 1.7, "inkscale", 0.24)
    put(fitted("m", 1.25, 1.55, 0.25), 28.1, 17.75, 136.2, "inkscale")
    put(dot(0.2), 28.1, 20.75, 122.4, "inkgreen")
    put(dot(0.2), 28.1, 17.95, 122.4, "inkscale")
    put(sg.box(-11.4, -0.08, 11.4, 0.08), 28.1, 19.45, 98.15, "inkorange")
    put(sized(engraved("∞", 1.4, 0.24), 2.5, 1.15), 28.1, 19.5, 126.1, "inkorange")
    # Film speed
    put(sg.box(-0.16, 33.1, 0.16, 34.5), 27.15, 0, 88.6, "inkscale")
    put(sg.box(-0.16, 28.95, 0.16, 30.7), 27.15, 0, 88.6, "inkscale")
    put(fitted("ASA", 1.9, 3.2, 0.26), 27.15, 31.85, 103.7, "inkscale")
    put(fitted("100", 1.3, 2.0, 0.2), 26.45, 32.0, 89.9, "inkscale")
    for a in (86.9, 93.3, 95.9):
        put(dot(0.16), 26.45, 31.9, a, "inkscale")
    # Three signs for the light: indoors, clouds and sun
    line = 0.24
    room = shapely.ops.unary_union([sg.box(-2.65, -1.12, 2.65, 1.12).boundary, *(sg.LineString([(x, -1.12), (x, 1.12)]) for x in (-1.25, 0.15)), sg.LineString([(-2.65, 0), (0.15, 0)])]).buffer(line / 2, 3)
    cloud = [(-2.4, -0.95), (-2.65, -0.35), (-2.35, 0.2), (-1.75, 0.35), (-1.45, 0.85), (-0.8, 1.0), (-0.3, 0.7), (0.1, 0.35), (0.75, 0.75), (1.6, 0.65), (2.3, 0.1), (2.6, -0.5), (2.3, -1.0), (0.5, -1.05), (-1.2, -1.05)]
    rays = [sg.LineString(polar([(a, 1.0), (a, 1.75 if k % 2 else 1.55)])) for k, a in enumerate(np.arange(22.5, 360, 45))]
    sun = shapely.ops.unary_union([sg.Point(0, 0).buffer(0.68, 8).exterior, *rays]).buffer(line / 2, 3)
    put(room, 26.9, 36.5, 225.0, "inkcream")
    put(sg.LinearRing(cloud).buffer(line / 2, 3), 26.9, 36.5, 240.9, "inkcream")
    put(sun, 26.9, 36.5, 257.5, "inkcream")
    for text, start, step, sign in (("MANUAL", 239.0, 6.2, 1),):
        for i, ch in enumerate(text[3:]):
            put(fitted(ch, 2.0, 1.3, 0.25), 26.4, 23.7, start + step * i, "inkscale")
    for i, ch in enumerate("SELF TIMER"):
        if ch != " ":
            put(fitted(ch, 1.7, 0.3 if ch == "I" else 1.0, 0.22), 26.4, 23.6, 349.2 + 2.55 * i, "inkscale")


#: The name ring: each letter at its own angle, and how wide it is cut
RING = [
    ("inkmakerlens", "CANON", (190.2, 183.65, 176.2, 168.65, 161.15)),
    ("inkmakerlens", "INC.", (148.95, 143.9, 136.2, 132.1)),
    ("inkmakerlens", "CANON", (43.4, 36.7, 29.35, 21.9, 14.3)),
    ("inkmakerlens", "LENS", (0.2, -5.8, -12.95, -20.25)),
    ("inkmodellens", "40mm", (-68.1, -74.15, -81.4, -90.0)),
    ("inkmodellens", "1:1.7", (-103.4, -109.0, -114.85, -117.65, -121.8)),
]
WIDE = {"C": 2.14, "A": 2.31, "N": 2.22, "O": 2.18, "L": 1.65, "E": 2.19, "S": 2.14, "I": 0.47, "4": 1.77, "0": 1.86, "m": 2.55, "1": 0.98, "7": 1.76}


def ring_letter(ch):
    """One letter of the name ring, 2.1 mm high. The points are round."""
    if ch in ":.":
        return shapely.ops.unary_union([sg.Point(0, y).buffer(0.26, 6) for y in ((-0.5, 0.44) if ch == ":" else (-0.8,))])
    if ch == "m":
        arch = lambda x: [(x, -0.815), (x, 0.145), *[(x + 0.525 - 0.525 * math.cos(k), -0.38 + 0.525 * math.sin(k)) for k in np.linspace(0, math.pi, 9)], (x + 1.05, -0.815)]
        return shapely.ops.unary_union([sg.LineString(arch(x)).buffer(0.225, 5) for x in (-1.05, 0.0)])
    return fitted(ch, 2.08, WIDE[ch], 0.45)


def front_of_lens(m, at):
    # The filter rim: satin outside, threaded inside
    m.turn([(24.7, 40.2), (25.0, 40.4), (25.0, 44.2), (24.9, 44.7), (24.0, 44.7), (23.85, 44.5)], "trim", at=at, bevel=0.15, marks=0.25, segments=None if m.hero else 64)
    thread = [(23.85, 44.5)]
    for i in range(4 if m.hero else 0):
        z = 44.35 - i * 0.75
        thread += [(23.45, z - 0.2), (23.95, z - 0.62)]
    m.turn([*thread, (23.5, 41.6), (22.85, 41.42), (22.6, 41.35)], "bright", at=at, bevel=0, marks=0.3, smooth=20, segments=None if m.hero else 64)
    for a in (152.0, 332.4):
        m.add(Pos(*at) * Rot(0, 0, a) * Pos(23.15, 0, 42.1) * Box(0.5, 0.7, 1.3), "void", shade="point")
    m.turn([(22.9, 41.3), (22.85, 41.4), (18.0, 41.4)], "nameplate", at=at, bevel=0, marks=0.05)
    steps = [(18.0, 41.4)]
    if m.hero:
        for r, z in zip((17.57, 17.1, 16.67, 16.26, 15.77), (41.23, 41.06, 40.89, 40.72, 40.55)):
            steps += [(r + 0.32, z - 0.1), (r + 0.05, z - 0.16), (r, z)]
        for i in range(5):
            r, z = 15.6 - 0.17 * i, 40.35 - 0.28 * i
            steps += [(r - 0.12, z - 0.02), (r - 0.13, z - 0.24)]
    m.turn([*steps, (14.3, 38.95)], "nameplate", at=at, bevel=0, marks=0.25, smooth=20)
    m.turn([(14.35, 38.96), (12.75, 38.5), (12.5, 38.35), (12.42, 38.1), (12.1, 34.5), (12.0, 34.1)], "shutter", at=at, bevel=0, marks=0.25, smooth=20)
    m.lens(Glass(at=(CX, CY, 34.3), radius=12.05, bulge=2.0, depth=36, iris=1.35, blades=5.5, coats=("#b08c62", "#7468b0", "#5a5f98"), strength=1.0))
    for zone, word, angles in RING:
        # One word is one piece, or the small version would lose its thinner letters
        middle = (angles[0] + angles[-1]) / 2
        letters = [shapely.affinity.translate(ring_letter(ch), math.radians(middle - a) * 20.23, 0) for ch, a in zip(word, angles)]
        m.mesh(place(ring_text(shapely.ops.unary_union(letters), 20.23, 41.4, at_angle=middle), at=at), zone, shade="point")
    meter_cell(m, at)


def meter_cell(m, at):
    """The window of the light meter in the name ring, with its fine rings."""
    x0, x1, y0, y1 = 3.67, 10.67, 46.4, 51.96
    arch = [(x, y1 - 0.012 * (x - 7.17) ** 2) for x in np.linspace(x0, x1, 9)]
    glass = sg.Polygon([(x0, y0), (x1, y0), *arch[::-1]]).buffer(-0.9).buffer(0.9, 6)
    frame = glass.buffer(0.75, 6).union(sg.box(x0 - 0.7, 45.4, x1 + 0.7, 47.5).buffer(-0.7).buffer(0.7, 6)).intersection(sg.Point(CX, CY).buffer(22.8, 90))
    m.mesh(place(slab(frame.difference(glass), 0.55, edge=0.15), at=(0, 0, 41.2)), "nameplate", shade="point")
    m.mesh(label(glass.buffer(0.05), (0, 0, 41.45)), "cell", shade="point")
    if not m.hero:
        return
    pieces = []
    for i in range(12):
        ring = disc2d(0.25 + 0.42 * (i + 1), (7.1, 49.0), inner=0.25 + 0.42 * i, segments=20).intersection(glass)
        if ring.is_empty:
            continue
        v, n, f = flat(ring, print=False)
        away = v[:, :2] - [7.1, 49.0]
        away /= np.maximum(np.linalg.norm(away, axis=1, keepdims=True), 1e-6)
        n = np.column_stack([-0.6 * away, np.ones(len(v))]) if i % 2 else np.column_stack([0.25 * away, np.ones(len(v))])
        pieces.append((v + [0, 0, 41.5], n / np.linalg.norm(n, axis=1, keepdims=True), f))
    m.mesh(merge(pieces), "cell", shade="point")


def focus_lever():
    """The satin block that turns the focus ring. Each face goes through four corners read from the photos."""
    front = [(36.56, 5.13, 23.73), (33.92, 2.35, 23.98), (30.4, 11.71, 24.71), (27.19, 8.58, 24.51)]
    rear = [(37.57, 5.9, 17.02), (33.55, 1.39, 16.79), (30.2, 13.7, 16.5), (24.58, 8.14, 17.5)]
    middle = np.mean(front + rear, axis=0)
    along = np.array([0.7, -0.714, 0])
    faces = [front, [front[0], front[1], rear[0], rear[1]], [front[0], front[2], rear[0], rear[2]], [front[1], front[3], rear[1], rear[3]]]
    planes = []
    for corners in faces:
        q = np.array(corners)
        n = np.linalg.svd(q - q.mean(0))[2][2]
        n = n if n @ (q.mean(0) - middle) > 0 else -n
        planes.append([*n, -n @ q.mean(0)])
    planes.append([0, 0, -1, 16.6])
    # It slopes back toward the ring, and ends inside it
    n = np.cross(np.array(front[2]) - front[3], [26.84 - 28.8, 11.31 - 10.15, 21.8 - 24.6])
    n /= np.linalg.norm(n) * (1 if n @ along < 0 else -1)
    planes.append([*n, -n @ np.mean(front[2:], axis=0)])
    planes.append([*-along, along @ (np.array([CX, CY, 0]) + 26.3 * along)])
    points = HalfspaceIntersection(np.array(planes), middle).intersections
    part = hull(points[np.unique(np.round(points, 4), axis=0, return_index=True)[1]])
    return soft(part, [e for e in part.edges() if math.hypot(e.center().X - CX, e.center().Y - CY) > 28.4], 0.6)


def fittings(m, at):
    """Everything that sticks out of the lens: the focus lever, the tabs, two screws."""
    ring = lambda a, r: (CX + r * math.cos(math.radians(a)), CY + r * math.sin(math.radians(a)))
    m.add(focus_lever(), "ring")
    m.mesh(place(slab(sector(-51.5, -35.8, 26.6, 29.2), 0.55, edge=0.1), at=(CX, CY, 22.25)), "ring", shade="point")
    m.mesh(lay(slot2d(1.8, 0.85, 0.4).difference(slot2d(1.5, 0.55, 0.27)), (34.96, 3.13, 19.25), (0.69, 0.72, 0), (0, 0, 1)), "plastic", shade="point")
    # The slot of the self timer in the shutter ring and the chrome tab that comes out of it
    m.mesh(place(around(sg.box(-3.45, -0.5, 3.45, 0.5), 26.9, 36.7, at_angle=335.4), at=at), "void", shade="point")
    out = lambda a, r, z: np.array([*ring(a, r), z])
    for a0, a1 in ((334.9, 344.3),):
        turn = np.linspace(a0, a1, 7)
        line = [(26.4, 36.9), (27.6, 36.95), (28.1, 36.75), (28.35, 36.3), (28.45, 33.8)]
        back_ = [(r - 0.45 if i > 2 else r - 0.1, z - (0.45 if i < 3 else 0.2)) for i, (r, z) in enumerate(line)]
        loop = [*line, *back_[::-1]]
        rings = [[out(a, r, z) for r, z in loop] for a in turn]
        v, n, f = walls(rings, 35)
        caps = []
        for k, sgn in ((0, -1), (-1, 1)):
            p = np.array(rings[k])
            q, _, g = flat(sg.Polygon(loop).buffer(0), print=False)
            near = np.argmin(((q[:, None, :2] - np.array(loop)[None]) ** 2).sum(2), 1)
            a = math.radians(turn[k])
            caps.append(_outward(p[near], np.tile([-sgn * math.sin(a), sgn * math.cos(a), 0], (len(q), 1)), g))
        m.mesh([(v, n, f), *caps], "bright", shade="point")
    # Stops for the thumb: the serrated tab of the self timer and the one of the film speed
    blade = [(26.0, 28.4), (28.4, 28.75), (29.0, 29.8), (29.0, 32.8), (28.4, 33.9), (26.0, 34.2)]
    tab = sg.Polygon(polar([(a, r) for r, a in blade], (0, 0)))
    m.mesh(place(slab(tab, 1.0, edge=0.2), at=(CX, CY, 22.9)), "trim", shade="point")
    letter = brush([(-1.6, -1.7), (-1.6, 1.5), (-0.2, 0.2), (1.6, 1.5), (1.6, -1.7)], 0.9, smooth=False)
    a = math.radians(208.0)
    turn = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
    m.mesh(place(slab(letter, 1.0, edge=0.25), at=(*ring(208.0, 26.9), 30.9), matrix=turn), "bright", shade="point")
    for angle, tilt in ((275.0, 50), (285.1, -50)):
        a = math.radians(angle)
        turn = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
        m.mesh(place(screw(1.3, height=0.18, turn=tilt), at=(*ring(angle, 26.36), 23.35), matrix=turn), "steel", shade="point")
    m.mesh(place(around(sg.box(-0.25, 22.3, 0.25, 24.4), 26.4, 0, at_angle=280.1), at=at), "inkscale", shade="point")
    m.mesh(place(around(sg.Point(0, 0).buffer(0.25, 5), 26.4, 22.5, at_angle=331.5), at=at), "red", shade="point")


def sized(shape, wide, high):
    """A shape scaled to a measured width and height, about its middle."""
    x0, y0, x1, y1 = shape.bounds
    shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return shapely.affinity.scale(shape, wide / (x1 - x0), high / (y1 - y0), origin=(0, 0))


# -- Outlines traced from the photos ---------------------------------------

CANON = """
+-4451,6818 -4379,6815 -4309,6797 -4236,6760 -4209,6739 -4184,6708 -4192,6691 -4239,6667 -4286,6633 -4301,6626 -4311,6627 -4314,6639 -4266,6712 -4264,6737 -4273,6756 -4288,6767 -4316,6779 -4348,6783 -4416,6772 -4469,6751 -4494,6733 -4534,6672 -4542,6646 -4546,6609 -4542,6554 -4510,6474 -4474,6438 -4421,6409 -4358,6400 -4306,6410 -4267,6429 -4224,6462 -4212,6458 -4214,6441 -4232,6420 -4278,6395 -4326,6378 -4386,6368 -4452,6365 -4498,6369 -4554,6386 -4626,6426 -4669,6465 -4696,6503 -4713,6549 -4717,6592 -4713,6644 -4698,6682 -4666,6731 -4628,6765 -4564,6798 -4518,6811
+-3798,6638 -3729,6378 -3732,6362 -3746,6354 -3841,6355 -3853,6364 -3870,6394 -3879,6398 -3896,6394 -3940,6369 -3964,6361 -3999,6356 -4044,6358 -4090,6372 -4134,6404 -4146,6421 -4158,6476 -4148,6511 -4136,6531 -4111,6553 -4081,6568 -4042,6578 -4006,6579 -3942,6569 -3919,6579 -3917,6599 -3923,6628 -3938,6654 -3984,6663 -4039,6654 -4052,6662 -4052,6671 -4042,6678 -3948,6706 -3906,6713 -3871,6711 -3831,6682 -3809,6659
--4034,6434 -4014,6408 -3994,6398 -3966,6394 -3939,6400 -3917,6416 -3900,6446 -3896,6478 -3905,6508 -3917,6520 -3950,6541 -3974,6544 -3994,6537 -4018,6521 -4032,6501 -4042,6461
+-3669,6492 -3670,6632 -3677,6642 -3714,6653 -3723,6662 -3706,6678 -3633,6707 -3602,6709 -3579,6703 -3544,6672 -3531,6665 -3409,6705 -3376,6702 -3352,6689 -3342,6678 -3334,6614 -3340,6374 -3346,6354 -3359,6348 -3412,6344 -3451,6346 -3464,6356 -3468,6389 -3462,6601 -3466,6620 -3484,6642 -3499,6645 -3526,6638 -3537,6618 -3541,6376 -3544,6361 -3551,6353 -3649,6349 -3667,6355 -3673,6366 -3675,6394
+-3252,6628 -3200,6676 -3179,6688 -3144,6698 -3106,6700 -3064,6695 -3040,6689 -3008,6672 -2972,6642 -2951,6611 -2932,6558 -2926,6526 -2928,6508 -2937,6471 -2953,6431 -2998,6382 -3029,6361 -3068,6346 -3122,6343 -3159,6348 -3181,6356 -3198,6370 -3222,6382 -3260,6419 -3283,6468 -3289,6492 -3283,6564 -3271,6597
--3178,6589 -3123,6408 -3112,6389 -3088,6377 -3068,6381 -3054,6388 -3045,6406 -3043,6428 -3098,6619 -3115,6654 -3142,6668 -3156,6666 -3174,6656 -3182,6636
+-2732,6336 -2832,6336 -2847,6346 -2851,6379 -2846,6612 -2850,6622 -2859,6630 -2901,6638 -2904,6653 -2856,6676 -2788,6698 -2758,6692 -2723,6666 -2706,6660 -2688,6663 -2606,6697 -2572,6699 -2545,6689 -2527,6666 -2518,6624 -2519,6361 -2525,6341 -2536,6333 -2609,6332 -2636,6334 -2649,6341 -2653,6384 -2647,6591 -2660,6621 -2684,6631 -2697,6628 -2707,6618 -2712,6592 -2715,6349
"""

BADGE = """
+-4102,4454 -4378,4448 -4392,4437 -4409,4410 -4434,4386 -4449,4363 -4449,4350 -4379,4261 -4189,4257 -4182,4264 -4180,4276 -4186,4324 -4201,4328 -4308,4331 -4318,4344 -4315,4384 -4306,4390 -4282,4392 -4101,4389 -4094,4376 -4090,4248 -4093,4201 -4101,4189 -4438,4185 -4451,4193 -4469,4216 -4568,4355 -4566,4371 -4456,4505 -4439,4519 -4118,4518 -4096,4510 -4095,4468
+-4044,4389 -3898,4390 -3885,4383 -3884,4349 -3892,4335 -4039,4333 -4051,4340 -4053,4376
+-3859,4520 -3462,4516 -3449,4511 -3447,4498 -3452,4465 -3459,4459 -3486,4456 -3496,4444 -3494,4276 -3486,4260 -3458,4254 -3447,4244 -3447,4207 -3459,4188 -3471,4183 -3512,4181 -3702,4191 -3851,4190 -3877,4196 -3881,4206 -3878,4246 -3864,4254 -3841,4255 -3834,4264 -3832,4275 -3833,4445 -3841,4454 -3878,4465 -3879,4506 -3872,4515
--3561,4264 -3559,4449 -3564,4455 -3578,4459 -3628,4456 -3635,4445 -3630,4265 -3608,4255 -3569,4256
--3706,4454 -3733,4459 -3754,4457 -3766,4453 -3770,4445 -3769,4281 -3764,4264 -3748,4255 -3706,4255 -3699,4262 -3698,4442
"""

QL = """
+-3281,4513 -2744,4516 -2708,4516 -2679,4510 -2652,4488 -2639,4455 -2638,4273 -2641,4241 -2648,4220 -2658,4208 -2676,4197 -2711,4191 -3251,4198 -3288,4206 -3306,4218 -3320,4252 -3320,4461 -3314,4482 -3301,4502
--3232,4292 -3147,4280 -3130,4246 -3112,4235 -2989,4235 -2983,4251 -2991,4264 -3069,4267 -3079,4276 -3074,4283 -3061,4286 -2992,4289 -2978,4296 -2966,4309 -2961,4323 -2957,4383 -2959,4423 -2966,4444 -2994,4458 -3086,4462 -3214,4459 -3249,4445 -3260,4434 -3263,4420 -3263,4346 -3258,4318 -3249,4304
--2849,4333 -2846,4442 -2850,4457 -2867,4466 -2911,4464 -2919,4453 -2921,4413 -2917,4312 -2911,4293 -2879,4286 -2746,4284 -2717,4284 -2704,4291 -2703,4307 -2714,4316 -2841,4320
+-3167,4319 -3201,4334 -3204,4341 -3201,4408 -3189,4424 -3158,4431 -3071,4430 -3041,4426 -3027,4413 -3022,4399 -3022,4347 -3026,4335 -3039,4323
"""

NAME = """
+-2874,1081 -2972,1064 -3019,1042 -3051,1022 -3090,986 -3106,961 -3123,918 -3125,869 -3114,826 -3096,803 -3069,788 -3041,778 -2999,774 -2954,777 -2913,788 -2857,812 -2811,839 -2799,839 -2792,832 -2793,819 -2800,809 -2847,778 -2939,737 -2984,726 -3042,721 -3116,728 -3151,737 -3192,756 -3222,781 -3250,819 -3261,859 -3263,881 -3256,932 -3236,976 -3217,999 -3198,1018 -3158,1044 -3110,1069 -3041,1095 -2928,1123 -2831,1136 -2754,1142 -2684,1141 -2671,1131 -2673,1098 -2687,1078 -2766,1001 -2812,966 -2839,952 -2888,950 -2898,954 -2901,962 -2895,978 -2820,1069 -2819,1077
+-2532,955 -2594,906 -2624,867 -2640,832 -2640,798 -2634,793 -2621,793 -2589,816 -2562,847 -2518,924 -2488,932 -2452,927 -2438,912 -2439,881 -2465,788 -2482,758 -2498,742 -2514,736 -2568,735 -2594,753 -2622,740 -2668,738 -2694,742 -2710,751 -2723,769 -2734,806 -2725,861 -2700,912 -2644,972 -2608,998 -2546,1019 -2488,1029 -2438,1031 -2398,1026 -2387,1019 -2385,989 -2396,977 -2466,973 -2506,965
+-2070,916 -2098,819 -2126,759 -2144,743 -2158,737 -2206,735 -2216,739 -2220,751 -2215,791 -2174,891 -2175,906 -2181,911 -2196,901 -2231,859 -2292,746 -2308,738 -2321,740 -2361,733 -2377,744 -2378,772 -2341,864 -2319,948 -2296,1007 -2276,1025 -2256,1030 -2212,1023 -2202,1011 -2200,981 -2192,969 -2166,997 -2136,1015 -2111,1021 -2094,1015 -2081,1002 -2075,988 -2068,944
+-1894,1033 -1831,1038 -1783,1024 -1754,1000 -1740,974 -1733,952 -1730,904 -1735,872 -1752,822 -1791,775 -1819,756 -1859,738 -1886,729 -1927,726 -1978,736 -1998,749 -2011,764 -2027,802 -2031,839 -2020,919 -1991,970 -1943,1011
--1926,839 -1932,789 -1926,783 -1912,780 -1901,784 -1880,806 -1863,834 -1840,891 -1827,934 -1827,964 -1836,977 -1848,974 -1864,961 -1895,914
+-1488,744 -1539,740 -1549,748 -1553,761 -1551,778 -1502,899 -1502,909 -1508,914 -1518,912 -1531,899 -1563,857 -1612,763 -1624,750 -1656,738 -1696,738 -1708,749 -1711,772 -1670,902 -1628,1016 -1611,1031 -1566,1035 -1544,1030 -1539,1021 -1531,966 -1501,1001 -1469,1021 -1451,1027 -1430,1024 -1408,990 -1400,939 -1415,856 -1452,771 -1466,754
+-1068,1027 -1044,1004 -1028,946 -1031,919 -1059,879 -1075,862 -1089,856 -1212,832 -1229,818 -1223,801 -1202,794 -1173,800 -1132,818 -1121,816 -1114,811 -1111,799 -1118,770 -1149,750 -1198,736 -1238,730 -1281,734 -1309,749 -1328,778 -1341,818 -1362,841 -1365,857 -1359,876 -1329,906 -1318,936 -1294,969 -1236,1017 -1186,1034 -1127,1043
--1182,883 -1141,918 -1126,942 -1120,969 -1127,982 -1144,976 -1174,949 -1201,907 -1206,884 -1202,879 -1194,879
+-993,1071 -896,1079 -886,1087 -871,1126 -862,1137 -848,1143 -811,1143 -781,1139 -769,1133 -754,1086 -748,1081 -726,1078 -662,1084 -607,1083 -594,1077 -584,1052 -593,1036 -614,1027 -654,1023 -756,1027 -771,1020 -779,1006 -836,830 -877,753 -907,738 -974,732 -987,748 -987,769 -957,851 -937,931 -908,1001 -912,1012 -929,1018 -993,1016 -1003,1021 -1007,1046 -1003,1062
+-105,798 -117,782 -133,773 -198,768 -215,756 -216,749 -209,745 -159,742 -144,735 -145,701 -161,691 -182,694 -294,687 -314,699 -329,736 -343,752 -406,754 -426,763 -439,774 -454,796 -462,839 -466,886 -464,948 -461,981 -449,1013 -419,1041 -371,1054 -176,1055 -141,1040 -118,1018 -101,979 -97,861
--189,852 -191,954 -196,972 -207,988 -218,996 -299,999 -343,989 -356,972 -361,938 -358,834 -347,812 -327,802 -298,797 -231,797 -199,808 -193,819
+58,822 71,807 94,802 219,804 235,794 235,772 227,762 211,757 29,757 -17,753 -34,756 -42,776 -46,814 -49,1021 -43,1041 -29,1051 14,1054 34,1048 41,1039 51,1011
+278,781 277,918 272,962 264,964 231,935 212,932 197,943 198,972 212,1001 256,1051 279,1058 348,1057 371,1039 377,1016 373,919 378,807 371,768 339,757 289,757
+586,760 511,754 498,759 493,768 495,791 531,847 626,969 634,988 624,996 429,997 417,1007 414,1018 424,1054 433,1063 448,1065 681,1068 731,1060 746,1041 753,991 742,941 616,779
"""
