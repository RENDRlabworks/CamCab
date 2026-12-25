"""
Voigtländer Bessa R (Cosina, 2000), silver, with the Color-Skopar 50 mm f/2.5 set to infinity and f/8.

Measured from six photos of one camera (front from both sides, back from both sides, above and below)
that were solved together, from a close view of the mount and one of the top of a second camera, and
from two photos of the lens.
"""

from kit import *
from kit import _outward, _soften
from parts import *

ZONES = {
    "plate": "aluminium#e4e5e9",
    "foot": "aluminium#dfe0e6",
    "control": "aluminium#d7d9e3",
    "steel": "chrome-clean#e1e1e8",
    "skin": "leather@0.42*0.26#2f2f35",
    # Smooth edge of the covering, and what lies behind it
    "trim": "satin-black#1b1b1e",
    "front": "satin-black#38383c",
    "door": "satin-black~0.92#0d0b11",
    "lever": "plastic-smooth#3d3a44",
    "rubber": "rubber#37353b",
    "black": "matte-black#424046",
    # The skirt of the dial: its silver collar throws light under it, so it must not darken the deck
    "markdial": "matte-black",
    "gloss": "gloss-black#413e46",
    "void": "void",
    "nickel": "nickel#d9d5cc",
    "mount": "chrome-bright",
    "contact": "nickel#e6dccb",
    "window": "window#0b1a38",
    "mask": "window-frame#15171f",
    "prism": "window#4a4238",
    "sky": "window-eye#e6edf7",
    "eye": "window-eye#a7b4b5",
    "pane": "window#3a3c40",
    "frost": "frosted#b0aeb0",
    "red": "enamel-red",
    "barrel": "chrome-clean",
    "tube": "lens-black#3d3c41",
    "ink": "ink-black#2a2a2e",
    "inkmaker": "ink-black#2a2a2e",
    "inkmodel": "ink-black#202024",
    "inkdial": "ink-white",
    "inkred": "ink-red#e0343c",
    # Pressed into the base plate, seen only as a faint shadow
    "stamp": "ink-grey#aeaeb4",
    "inkmodelserial": "ink-grey#a2a2a8",
    "inklens": "ink-black",
    "inkfeet": "ink-red#741323",
    "inkmakerlens": "ink-white",
    "inkname": "ink-white",
}

FACTORY = "chrome"
BLACK = "enamel-new"
ROLES = {
    "metal": ["plate", "control"],
    "base": ["foot"],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": ["barrel"],
    "barrel-ink": ["inklens"],
}

FRONT, BACK = 16.7, -13.4
SEAM, DECK, TOP = 55.2, 66.6, 77.0
SLOPE = (-16.6, -6.1)
"""Where the high part starts on the deck, and where its slope reaches the top."""
FALL, FALLING = 53.4, 0.725
"""The top falls away from here toward the rewind end, by this much per millimetre."""
FACE = 16.85
LENS, MOUNT = (8.8, 30.4), 17.9
DIAL, BUTTON, HUB, CRANK = (-23.0, 3.3), (-39.7, 9.8), (-50.85, 2.5), (48.9, 0.45)

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def build(m):
    shell(m)
    front(m)
    windows(m)
    names(m)
    self_timer(m)
    winding(m)
    speeds(m)
    shoe(m)
    selector(m)
    rewind(m)
    back(m)
    eyecup(m)
    underneath(m)
    lens(m)


# -- Body ------------------------------------------------------------------


def ground(y0, y1, front=FRONT, back=BACK, grow=0.0):
    """The body between two heights: straight sides, the corners cut off at a slant, every bend rounded."""
    half = [(57.2, front, 12.0), (66.3, front - 5.3, 4.2), (67.7, front - 8.3, 4.2), (67.7, -5.0, 4.0), (65.6, -8.3, 4.0), (57.2, back, 11.0)]
    ring = half + [(-x, z, r) for x, z, r in reversed(half)]
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    face = make_face(Polyline(*[(x, -z) for x, z, _ in ring], close=True))
    for x, z, r in ring:
        bend = min(face.vertices(), key=lambda v: math.hypot(v.X - x, v.Y + z))
        face = fillet(bend, r)
    if grow:
        face = offset(face, grow)
    return extrude(seen * face, amount=y1 - y0)


def shell(m):
    m.add(top_plate(), "plate")
    m.add(base_plate(), "foot")

    # Covering: a moulded skin with a smooth edge above and below, over a black core
    core = ground(7.0, SEAM + 0.3, 16.05, -13.9, grow=-0.55)
    m.add(core, "trim")
    for y0, y1, zone, grow in ((7.6, SEAM + 0.2, "trim", -0.35), (10.4, 52.8, "skin", -0.3)):
        skin = ground(y0, y1, 16.3, -13.9, grow=grow) - ground(y0 - 1, y1 + 1, 15.9, -13.9, grow=-0.7)
        skin &= block(-70, 0, 0, 60, 2.9, 30) + block(0, 70, 0, 60, 2.3, 30)
        skin -= block(-20.0, 37.5, 0, 60, 14, 20)
        m.add(skin, zone)

    # Strap lugs: balls on a short stem, square to the slanted corners, drilled across
    for side in (-1, 1):
        out = np.array([side * 0.5, 0, 0.866])
        foot = Plane(origin=(side * 62.0, 49.5, 13.4), x_dir=(0, 1, 0), z_dir=tuple(out))
        ball = Pos(0, 0, 2.6) * Sphere(2.75) & Pos(0, 0, 2.6) * Box(4.9, 8, 8)
        ball += Pos(0, 0, 0.4) * Cylinder(2.0, 2.6)
        ball -= Pos(0, 0, 3.0) * Rot(90, 0, 0) * Cylinder(1.15, 9)
        ball = soft(ball, [e for e in ball.edges() if abs(e.length - 2 * math.pi * 1.15) < 1.2], 0.3)
        m.add(Location(foot) * ball, "nickel", fine=0.7 if m.hero else 1.6)
        ring = Location(foot) * Pos(0, 0, -0.35) * Cylinder(3.0, 0.9)
        m.add(ring, "nickel")


def top_plate():
    side = [(-80, SEAM), (-80, DECK), (SLOPE[0], DECK), (SLOPE[1], TOP), (FALL, TOP), (80, TOP - (80 - FALL) * FALLING), (80, SEAM)]
    top = ground(SEAM, TOP + 2) & face_on(sg.Polygon(side), -20, 20)
    low = face_on(sg.Polygon([(-80, 53.15), (31.3, 53.15), (33.6, SEAM), (33.6, SEAM + 3), (-80, SEAM + 3)]), -20, -1.9)
    top += ground(53.0, SEAM + 3) & low

    crease = lambda e, x, y: abs(e.center().X - x) < 0.05 and abs(e.center().Y - y) < 0.05 and e.bounding_box().max.Z - e.bounding_box().min.Z > 5
    top = soft(top, [e for e in top.edges() if crease(e, SLOPE[1], TOP) or crease(e, FALL, TOP)], 1.6)
    top = soft(top, [e for e in top.edges() if crease(e, SLOPE[0], DECK)], 0.5)
    rim = lambda e: e.bounding_box().min.Y > SEAM + 1 and (e.bounding_box().max.Y - e.bounding_box().min.Y > 0.3 or e.center().Y > DECK - 0.05) and not (abs(e.center().Z) < 9 and e.bounding_box().max.Z - e.bounding_box().min.Z > 20)
    top = soft(top, [e for e in top.edges() if rim(e)], 1.55)

    # The front steps back at the rewind end, all the way round to the side
    step = ground(60.9, 80, FRONT + 3) - ground(60.8, 81, FRONT, grow=-0.7)
    step &= block(52.7, 90, 60.9, 90, -1.9, 30)
    top -= step
    top = soft(top, [e for e in top.edges() if e.bounding_box().max.X > 52.6 and e.center().Z > 0 and (abs(e.center().Y - 60.9) < 0.02 or abs(e.center().X - 52.7) < 0.02)], 0.3)
    # Notch at the end, so that a nail gets under the crank
    notch = block(65.7, 71, 64.6, 80, -1.75, 4.05)
    notch = soft(notch, [e for e in notch.edges() if abs(e.center().X - 65.7) < 0.01 and abs(e.center().Y - 72) < 1], 1.4)
    top -= notch

    # Dished well around the rewind crank
    well = revolve(Plane.XZ * make_face(Polyline((0, 74.0), (5.2, 74.0), (6.9, 74.6), (7.9, 75.6), (8.35, 76.5), (8.9, TOP), (8.9, 80), (0, 80), close=True)), axis=Axis.Z)
    top -= Pos(49.7, 0, 0.5) * Rot(-90, 0, 0) * well

    # Windows: a bevelled pocket each, and a hole to look into behind the finder
    for (a, b, c, d), r, depth in ((RANGE, 0.55, 0.75), (FROST, 1.2, 0.6), (FINDER, 1.3, 0.95)):
        pocket = Pos((a + c) / 2, (b + d) / 2, FRONT - depth) * extrude(RectangleRounded(c - a, d - b, r), amount=4)
        bevel = Pos((a + c) / 2, (b + d) / 2, FRONT - 0.35) * extrude(RectangleRounded(c - a, d - b, r), amount=0.36, taper=-45)
        top -= pocket + bevel
    top -= block(21.2, 42.1, 59.5, 74.0, 0.5, FRONT)
    # Hole behind the eyepiece
    top -= block(24.6, 38.6, 61.6, 72.6, BACK - 1, -9.0)
    return top


def base_plate():
    base = ground(0, 7.7, 16.55, -15.2)
    base = soft(base, edges_at(base, 0), 1.7)
    # One end stands back under the latch, the other has an ear that carries the hinge
    base -= block(65.8, 70, -1, 9, -20, 8.0) + block(-70, -64.9, 3.3, 9, -2.3, 3.0)
    ear = Pos(-66.9, 1.8, 0.4) * Rot(90, 0, 0) * Cylinder(2.3, 3.0)
    base += soft(ear, edges_at(ear, 0.3), 0.6)
    base -= Pos(9.0, 0, 8.8) * Rot(90, 0, 0) * Cylinder(4.15, 13)
    base -= Pos(27.7, 0, 3.8) * Rot(90, 0, 0) * Cylinder(7.85, 2.4)
    # Trough of the rewind button, running out toward the back
    trough = plan(sg.Polygon([(-42.3, -12.6), (-39.0, -4.2), (-37.6, -3.1), (-34.6, -3.1), (-33.2, -4.2), (-31.4, -12.6)]).buffer(-0.6).buffer(0.6), -1, 3.2)
    trough &= Pos(-37, 0.0, -12.6) * Rot(-17, 0, 0) * Pos(0, -5, 5) * Box(30, 10, 30)
    base -= trough
    base -= Pos(-34.7, 1, -6.1) * Rot(90, 0, 0) * Cylinder(2.3, 9)
    return base


# -- Front -----------------------------------------------------------------


def front(m):
    # Black plate between the coverings. It reaches down over the base plate
    x0, x1, y0, y1, r = -20.0, 37.5, 0.95, SEAM - 0.05, 8.6
    plate = sg.box(x0, y0 + r, x1, y1).union(slot2d(x1 - x0, 2 * r + 4, r, ((x0 + x1) / 2, y0 + r + 2)))
    # Hollow beside the mount, where a finger finds the lens
    arc = lambda r, a0, a1, n=24: [(LENS[0] + r * math.cos(math.radians(a)), LENS[1] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
    hollow = sg.Polygon([*arc(28.0, 204, 270), *arc(20.0, 272, 202)]).buffer(-1.7, 8).buffer(1.7, 8)
    m.mesh(place(slab(plate.difference(hollow), 1.6, edge=0.22, steps=3), at=(0, 0, FACE - 1.6)), "front")
    m.mesh(place(flat(hollow.buffer(0.2), print=False), at=(0, 0, FACE - 0.85)), "front")

    for x in (-9.0, 27.0):
        cross(m, x, 52.85, FACE, "z", 1.55, 42, "gloss")

    # Screw mount
    x, y = LENS
    m.turn([(24.0, FACE - 1), (24.0, MOUNT - 0.25), (23.75, MOUNT), (19.0, MOUNT)], "mount", at=(x, y, 0), bevel=0.05, marks=0.6)


RANGE = (-7.6, 64.9, -1.7, 68.75)
FROST = (0.05, 59.55, 17.95, 73.35)
FINDER = (20.9, 59.2, 42.4, 74.6)


def windows(m):
    # Rangefinder window: brown glass with the edge of a mirror behind it
    a, b, c, d = RANGE
    m.mesh(place(flat(sg.box(a - 0.1, b - 0.1, c + 0.1, d + 0.1), print=False), at=(0, 0, FRONT - 0.72)), "prism")

    # The window that lights the frame lines, of clear plastic with fine upright ribs
    a, b, c, d = FROST
    z = FRONT - 0.5
    if m.hero:
        count = 40
        xs = np.linspace(a - 0.05, c + 0.05, count * 2 + 1)
        up = np.linspace(b - 0.05, d + 0.05, 9)
        m.mesh(sheet([[(px, py, z + (0.03 if i % 2 else -0.03)) for py in up] for i, px in enumerate(xs)]), "frost", shade="point")
    else:
        m.mesh(place(flat(sg.box(a, b, c, d), print=False), at=(0, 0, z)), "frost")

    # The finder: a deep box with the eyepiece at its far end
    x0, y0, x1, y1 = 21.25, 59.55, 42.05, 73.95
    n = lambda k: k if m.hero else 3
    across, up_down, deep = np.linspace(x0, x1, n(16)), np.linspace(y0, y1, n(11)), np.linspace(FRONT - 0.9, 0.6, n(12))
    m.mesh(sheet([[(px, py, 0.6) for px in across] for py in up_down]), "window", shade="point")
    for px, up in ((x0, 1.0), (x1, -1.0)):
        m.mesh(sheet([[(px, py, pz) for py in up_down] for pz in deep], up=(up, 0, 0)), "window", shade="point")
    for py, up in ((y0, 1.0), (y1, -1.0)):
        m.mesh(sheet([[(px, py, pz) for px in across] for pz in deep], up=(0, up, 0)), "window", shade="point")
    # Black tunnel around the picture of the eyepiece
    frame = slot2d(16.5, 12.4, 2.6, (32.6, 66.3)).difference(slot2d(8.1, 6.0, 0.35, (31.95, 67.05)))
    m.mesh(place(flat(frame, print=False), at=(0, 0, 3.4)), "mask")
    m.mesh(place(flat(slot2d(8.2, 6.1, 0.35, (31.95, 67.05)), print=False), at=(0, 0, 3.35)), "sky")
    if m.hero:
        streak = [(0.0, 60.0), (0.32, 63.0), (0.42, 65.6), (0.3, 68.4), (0.0, 71.2)]
        m.mesh(place(flat(sg.Polygon([(21.9 + u, v) for u, v in streak] + [(21.85 + u * 0.35, v) for u, v in reversed(streak)]), print=False), at=(0, 0, 4.0)), "sky", shade="point")


def sheet(rows, up=(0, 0, 1.0), smooth=40):
    """A thin surface through rows of points, seen from the side `up` points to."""
    grid = np.array(rows, float)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    normal[normal @ np.array(up) < 0] *= -1
    return _soften(quads, normal, smooth)


def names(m):
    """BESSA-R in thick and thin strokes on the front, the maker's script on top and three lines on the back."""
    thick, thin = 0.72, 0.4
    low, tall = 57.93, 2.78
    y = lambda v: low + thin / 2 + v * (tall - thin)
    half = lambda x, r, a0, a1, cy, n=10: [(x + r * math.cos(math.radians(a)), y(cy) + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]
    r = (tall - thin) / 4
    strokes = []
    stem = lambda x: strokes.append(sg.box(x, low, x + thick, low + tall))
    line = lambda *points: strokes.append(brush(list(points), thin, smooth=False))
    # B
    stem(-52.85)
    for cy, x in ((0.75, -51.25), (0.25, -50.98)):
        line((-52.4, y(cy + 0.25)), (x, y(cy + 0.25)), *half(x, r, 90, -90, cy), (-52.4, y(cy - 0.25)))
    # E
    stem(-49.2)
    for v, x1 in ((0, -46.75), (0.52, -47.15), (1, -46.75)):
        line((-48.8, y(v)), (x1, y(v)))
    # S twice
    for x in (-44.7, -41.4):
        s = [(1.02, 0.80), (0.72, 0.95), (0.1, 1.0), (-0.62, 0.9), (-0.86, 0.72), (-0.66, 0.56), (0.0, 0.47), (0.76, 0.38), (1.0, 0.22), (0.72, 0.06), (0.05, 0.0), (-0.7, 0.06), (-1.08, 0.23)]
        strokes.append(brush([(x + u * 1.13, y(v)) for u, v in s], 0.5))
    # A
    line((-39.5, y(0)), (-38.0, y(1)))
    strokes.append(sg.Polygon([(-38.4, low + tall), (-37.72, low + tall), (-36.45, low), (-37.25, low)]))
    line((-39.0, y(0.24)), (-37.1, y(0.24)))
    line((-36.15, y(0.36)), (-35.2, y(0.36)))
    # R
    stem(-34.4)
    line((-34.0, y(1)), (-33.0, y(1)), *half(-33.0, r * 1.06, 90, -90, 0.735), (-34.0, y(0.47)))
    strokes.append(sg.Polygon([(-33.45, y(0.47)), (-32.7, y(0.47)), (-31.75, low), (-32.55, low)]))
    m.mesh(label(shapely.ops.unary_union(strokes), (0, 0, FRONT)), "inkmodel", shade="point")

    script(m)

    text = lambda word, at, height, width, zone: _fit(m, word, at, height, width, zone)
    text("VOIGTLÄNDER", (11.55, 67.05), 1.75, 19.5, "inkmaker")
    text("GERMANY", (11.55, 63.75), 1.75, 13.6, "ink")
    text("Since 1756", (11.6, 60.65), 1.72, 13.9, "ink")


def _fit(m, word, at, height, width, zone):
    """A word on the back of the top plate, from its left edge, as wide as in the photo."""
    shape = lettering(word, height, font="Arimo", spacing=0.2, align="left", wght=440)
    a, _, b, _ = shape.bounds
    shape = shapely.affinity.scale(shape, width / (b - a), 1.0, origin=(0, 0))
    m.mesh(label(shapely.affinity.translate(shape, -a, 0), (at[0], at[1], BACK), "-z"), zone, shade="point")


def cross(m, x, y, z, facing, radius, turn=0.0, head="steel"):
    """A cross head screw, let into the plate."""
    lift = {"z": (0, 0, 1), "-z": (0, 0, -1), "-y": (0, -1, 0)}[facing]
    m.mesh(label(disc2d(radius + 0.16, inner=radius), (x, y, z), facing, lift=0.01), "void", shade="point")
    m.mesh(place(screw(radius, height=0.07, slot=False, dome=0.07), at=(x, y, z), axis=facing), head, shade="point")
    if m.hero:
        bar = sg.box(-radius * 0.6, -radius * 0.13, radius * 0.6, radius * 0.13)
        plus = bar.union(shapely.affinity.rotate(bar, 90)).union(shapely.affinity.rotate(sg.box(-radius * 0.18, -radius * 0.18, radius * 0.18, radius * 0.18), 45))
        at = [a + 0.15 * b for a, b in zip((x, y, z), lift)]
        m.mesh(label(plus, at, facing, turn=turn), "void", shade="point")


def script(m):
    """The maker's name as it was written in the thirties, traced as (x, z) on the top."""
    strokes = SCRIPT
    shape = shapely.ops.unary_union([brush(points, width, smooth=len(points) > 2) for width, points in strokes])
    # Mirrored, since it is read from behind
    v, n, f = flat(shape)
    if len(f):
        m.mesh(place((v, n, f), at=(0, TOP + 0.02, 0), matrix=UP), "inkmaker", shade="point")


# Width of each stroke and its points
SCRIPT = [
    (0.62, [(38.37, 11.84), (38.37, 12.16), (37.91, 12.58), (37.56, 11.91), (37.13, 11.02), (36.83, 10.34), (36.62, 9.68)]),
    (0.17, [(36.62, 9.68), (36.45, 9.26), (36.68, 8.77), (37.13, 8.60), (37.41, 8.83), (37.28, 9.30), (36.91, 9.83), (36.42, 10.62), (35.87, 11.67), (35.72, 12.28), (35.81, 12.75), (36.07, 12.86), (36.33, 12.61), (36.35, 12.15), (36.13, 11.83), (35.66, 11.96), (35.01, 12.38), (34.07, 12.81), (32.86, 12.86), (31.35, 12.85)]),
    (0.5, [(34.90, 10.95), (35.21, 10.27), (35.02, 9.70), (34.44, 9.63)]),
    (0.17, [(34.44, 9.63), (33.89, 10.07), (33.60, 10.80), (33.66, 11.46), (34.13, 11.67), (34.68, 11.42), (35.05, 10.86)]),
    (0.17, [(33.68, 11.19), (33.37, 11.03), (32.83, 11.34)]),
    (0.58, [(32.31, 11.50), (32.95, 9.64)]),
    (0.17, [(32.94, 9.70), (32.28, 10.31), (31.41, 10.81)]),
    (0.46, [(32.29, 12.26), (32.36, 12.00)]),
    (0.5, [(30.79, 11.22), (31.17, 10.53), (31.25, 9.94), (30.92, 9.70)]),
    (0.17, [(30.92, 9.70), (30.33, 10.13), (29.70, 11.07), (29.53, 11.67), (30.05, 11.71), (30.67, 11.36)]),
    (0.58, [(29.25, 11.52), (29.59, 10.44), (29.89, 9.30)]),
    (0.17, [(29.89, 9.30), (30.25, 8.84), (30.68, 8.83), (30.71, 9.15), (30.06, 9.65), (28.88, 10.38), (28.24, 10.75)]),
    (0.56, [(27.32, 12.44), (27.83, 11.20), (28.23, 9.62)]),
    (0.17, [(28.82, 11.49), (27.91, 11.51), (26.90, 11.87)]),
    (0.17, [(28.22, 9.70), (27.54, 10.49), (26.86, 11.11)]),
    (0.17, [(26.86, 11.11), (25.96, 11.57), (25.26, 12.32), (25.25, 12.65), (25.68, 12.60), (26.19, 11.85)]),
    (0.52, [(26.13, 11.98), (26.57, 10.78), (26.72, 9.80)]),
    (0.17, [(26.72, 9.80), (26.03, 10.34), (25.08, 11.18)]),
    (0.5, [(24.65, 11.39), (25.02, 10.63), (25.09, 10.07), (24.82, 9.86)]),
    (0.17, [(24.82, 9.86), (24.17, 10.48), (23.61, 11.44), (23.73, 11.78), (24.26, 11.71), (24.75, 11.29)]),
    (0.58, [(23.17, 11.69), (23.60, 10.67), (23.93, 9.76)]),
    (0.17, [(23.92, 9.80), (23.10, 10.67), (22.12, 11.58)]),
    (0.42, [(24.08, 12.48), (24.16, 12.18)]),
    (0.42, [(23.18, 12.49), (23.27, 12.19)]),
    (0.6, [(21.72, 11.74), (22.04, 10.79), (22.32, 9.76)]),
    (0.17, [(22.32, 9.82), (21.57, 10.78), (20.93, 11.58)]),
    (0.6, [(20.64, 11.76), (20.87, 10.82), (21.10, 9.85)]),
    (0.17, [(21.10, 9.85), (20.41, 10.51), (19.56, 11.19)]),
    (0.5, [(19.11, 11.38), (19.57, 10.58), (19.64, 10.02), (19.37, 9.80)]),
    (0.17, [(19.37, 9.80), (18.79, 10.32), (18.18, 11.37), (18.49, 11.71), (19.09, 11.38)]),
    (0.6, [(17.48, 12.55), (17.93, 11.22), (18.39, 9.80)]),
    (0.17, [(18.39, 9.84), (17.67, 10.26), (16.68, 10.77)]),
    (0.52, [(16.70, 11.35), (17.05, 10.59), (17.17, 10.00), (16.81, 9.76)]),
    (0.17, [(16.91, 10.58), (16.06, 11.04), (15.62, 11.57), (15.84, 11.84), (16.36, 11.70), (16.75, 11.26)]),
    (0.17, [(16.81, 9.76), (16.00, 10.33), (15.09, 11.15)]),
    (0.62, [(14.61, 11.49), (14.88, 10.64), (15.14, 9.70)]),
    (0.34, [(15.09, 11.15), (14.33, 11.51), (13.68, 11.80)]),
    (0.3, [(13.96, 11.70), (13.50, 11.64), (13.28, 11.36), (13.52, 11.03), (13.89, 11.04)]),
    (0.17, [(30.08, 12.90), (26.18, 12.99), (21.47, 13.00), (16.58, 12.97), (15.48, 12.92), (14.39, 12.50), (13.49, 11.96), (13.23, 11.49), (13.38, 11.18)]),
]


def self_timer(m):
    x, y, z = -28.55, 16.0, 16.0
    lever = sg.Polygon([(-32.35, 17.5), (-31.35, 30.9), (-25.05, 30.9), (-24.75, 17.5)]).buffer(-0.7).buffer(0.7, 6)
    grip = sg.box(-40, 22.0, -10, 40)
    m.mesh(place(slab(lever, 1.3, edge=0.2, steps=2), at=(0, 0, z)), "control")
    # Four furrows, cut through its upper end
    pad = lever.intersection(grip).buffer(-0.12)
    furrows = [sg.box(u - 0.42, 22.9, u + 0.42, 40) for u in (-30.55, -29.05, -27.55, -26.05)]
    m.mesh(place(slab(pad.difference(shapely.ops.unary_union(furrows)), 1.0, edge=0.38, steps=3), at=(0, 0, z + 1.2)), "control", shade="point")
    m.mesh(label(sg.box(-32.0, 21.85, -24.95, 22.05), (0, 0, z + 1.3), lift=0.01), "void", shade="point")
    m.turn([(5.3, 0), (5.3, 1.9), (4.7, 2.55), (3.55, 2.7), (3.45, 2.45), (3.3, 2.45), (3.25, 2.7), (0, 2.72)], "control", at=(x, y, z), bevel=0.08, marks=0.5)
    m.mesh(label(disc2d(3.45, inner=3.3), (x, y, z + 2.48), lift=0.01), "void", shade="point")
    for dx, dy in ((0.25, 1.7), (-0.25, -1.7)):
        m.mesh(label(disc2d(0.36, segments=10), (x + dx, y + dy, z + 2.72), lift=0.012), "void", shade="point")


# -- Top -------------------------------------------------------------------


def winding(m):
    x, z = HUB
    m.turn([(7.6, 0), (7.6, 1.2), (7.3, 1.45), (6.6, 1.45)], "control", at=(x, DECK, z), axis="y", bevel=0.1)
    m.turn([(6.7, 1.2), (6.7, 2.4)], "void", at=(x, DECK, z), axis="y", bevel=0)
    blade = sg.Polygon([(-43.9, 5.0), (-36.0, -5.4), (-35.0, -14.7), (-39.6, -14.8), (-42.4, -14.4), (-45.2, -13.4), (-48.2, -11.7), (-51.0, -9.4), (-53.6, -6.6), (-55.8, -3.4), (-57.4, 0.4)])
    blade = blade.union(sg.Point(x, z).buffer(7.25, 40)).buffer(1.5, 6).buffer(-1.5, 6)
    m.mesh(place(slab(blade, 1.95, edge=0.2, steps=3), at=(0, DECK + 2.15, 0), matrix=UP), "control")
    m.turn([(7.25, 4.05), (7.25, 5.0), (6.9, 5.55), (6.3, 5.8), (5.3, 6.0), (4.95, 6.6), (4.6, 6.95), (0, 7.05)], "control", at=(x, DECK, z), axis="y", bevel=0.12, marks=0.6)

    # Black tip of the lever, along the edge of the deck, cut off at a slant toward the arm
    tip = sg.Polygon([(-18.1, -12.6), (-18.3, -11.4), (-19.6, -10.4), (-26.9, -8.9), (-33.9, -7.6), (-36.1, -5.6), (-39.0, -13.7), (-39.5, -15.1), (-37.1, -14.95), (-30.0, -14.95), (-23.5, -14.65), (-18.8, -14.1), (-18.2, -13.4)])
    solid = plan(tip, DECK + 2.0, 78)
    lean = Plane(origin=(-28, 75.35, -12.5), x_dir=(1, -0.01, 0), z_dir=(0.01, 1, -0.1))
    solid -= Location(lean) * Pos(0, 0, 10) * Box(80, 80, 20)
    end = Plane(origin=(-35.6, 75.15, -11.2), x_dir=(0.416, 0, 0.909), z_dir=(-0.787, 0.5, 0.36))
    solid -= Location(end) * Pos(0, 0, 10) * Box(80, 80, 20)
    solid = soft(solid, [e for e in solid.edges() if e.bounding_box().min.Y > 74 and e.bounding_box().max.X - e.bounding_box().min.X > 3], 0.8)
    solid = soft(solid, [e for e in solid.edges() if e.bounding_box().max.Y - e.bounding_box().min.Y > 3 and e.center().X > -30], 0.5)
    m.add(solid, "lever")

    # Window of the frame counter, bent round the hub
    arc = lambda r, a0, a1: [(x + r * math.sin(math.radians(a)), z + r * math.cos(math.radians(a))) for a in np.linspace(a0, a1, 14)]
    counter = sg.Polygon([*arc(10.75, -19, 19), *arc(7.7, 19, -19)]).buffer(-0.4).buffer(0.4, 4)
    m.mesh(place(flat(counter, print=False), at=(0, DECK + 0.03, 0), matrix=UP), "gloss")

    # Shutter button on its collar
    x, z = BUTTON
    m.turn([(6.15, 0), (6.1, 4.7), (5.85, 5.0), (5.2, 5.0)], "control", at=(x, DECK, z), axis="y", bevel=0.12, marks=0.6)
    m.turn([(5.2, 4.6), (5.15, 7.0), (4.8, 7.45), (4.2, 7.6), (2.0, 7.35), (1.7, 7.35)], "gloss", at=(x, DECK, z), axis="y", bevel=0.2, marks=0.2)
    thread = [(1.65 if i % 2 else 1.35, 7.35 - i * 0.35) for i in range(9)]
    m.turn([*thread, (0, 4.4)], "gloss", at=(x, DECK, z), axis="y", bevel=0, segments=32)


def speeds(m):
    x, z = DIAL
    m.turn([(10.55, 0), (10.55, 3.4), (10.3, 3.6), (9.5, 3.6)], "control", at=(x, DECK, z), axis="y", bevel=0.1, marks=0.6)
    m.turn([(9.9, 3.4), (9.9, 4.2)], "void", at=(x, DECK, z), axis="y", bevel=0)
    m.turn([(10.9, 3.9), (11.55, 4.1), (11.55, 8.9), (10.9, 9.7), (10.2, 9.85), (9.95, 9.75)], "markdial", at=(x, DECK, z), axis="y", bevel=0.05, marks=0, teeth=(40, 0.75, 3.0, 9.72, "flat"))
    at = DECK + 9.85
    face = disc2d(10.0, segments=84 if m.hero else 20)
    m.mesh(place(flat(face, print=False), at=(x, at, z), matrix=UP), "black")

    def on(shape, a, r, zone="inkdial", turn=0.0):
        b = math.radians(a)
        m.mesh(label(shape, (x + r * math.sin(b), at, z + r * math.cos(b)), "y", turn=turn), zone, shade="point")

    # Read from the rim to the middle. Angles run from the front toward the rewind side
    step = 26.8
    for i, text in enumerate(("15", "30", "60", "125", "250", "500", "1000", "2000", "B")):
        a = 90 + (i - 3) * step
        shape = lettering(text, 1.75, font="Arimo", align="left", spacing=0.02, wght=520, stretch=0.95)
        on(shape, a, 9.5, "inkred" if text == "125" else "inkdial", turn=a - 90)
    for i, text in enumerate(("1", "2", "4", "8")):
        a = 262.4 + i * step
        on(lettering(text, 1.75, font="Arimo", align="left", wght=520), a, 9.5, turn=a - 90)
    # Film speed, set under a window
    on(sg.Polygon([(-0.62, -0.55), (0.62, 0.0), (-0.62, 0.55)]), 249.6, 9.0, turn=249.6 - 90)
    on(slot2d(3.2, 2.4, 0.25), 249.6, 6.9, "void", turn=249.6)
    at += 0.02
    on(lettering("100", 1.2, font="Arimo", wght=400, stretch=0.9), 249.6, 6.85, turn=249.6)
    on(lettering("ISO", 1.6, font="Arimo", wght=520), 249.6, 4.3, turn=249.6)

    m.turn([(2.45, 9.85), (2.4, 10.1), (2.0, 10.25), (0, 10.3)], "control", at=(x, DECK, z), axis="y", bevel=0.05, marks=0.5)
    for a, r in ((-52, 1.45), (128, 1.45)):
        b = math.radians(a)
        m.mesh(label(disc2d(0.34, segments=10), (x + r * math.sin(b), DECK + 10.28, z + r * math.cos(b)), "y"), "void", shade="point")

    # Index on the edge of the high part
    m.mesh(place(slab(slot2d(3.4, 1.15, 0.45, (-10.4, 3.4)), 0.7, edge=0.15), at=(0, 75.0, 0), matrix=UP), "gloss")


def shoe(m):
    """Accessory shoe: two bright rails on a black floor with one contact."""
    floor = plan(sg.box(-8.2, -12.2, 9.5, 4.7), TOP - 0.3, TOP + 0.65)
    floor = soft(floor, [e for e in edges_at(floor, TOP + 0.65) if e.center().Z < -12], 0.4)
    m.add(floor, "gloss")
    at = TOP + 0.65
    x, z = 0.6, -5.1
    ring = disc2d(4.2, (x, z)).union(sg.box(x - 3.9, -12.1, x + 3.9, z)).difference(disc2d(4.0, (x, z)).union(sg.box(x - 3.7, -13, x + 3.7, z)))
    ring = ring.union(sg.box(x - 0.1, -12.1, x + 0.1, z - 2.4)).union(disc2d(2.75, (x, z), inner=2.3))
    m.mesh(place(flat(ring, print=False), at=(0, at + 0.012, 0), matrix=UP), "void", shade="point")
    m.turn([(2.3, 0), (2.25, 0.15), (0, 0.2)], "contact", at=(x, at, z), axis="y", bevel=0.05, marks=0.4)
    # Rails, bent from sheet
    near = [(7.15, 79.8), (7.15, 80.4), (10.3, 80.4), (10.35, TOP - 0.2), (9.75, TOP - 0.2), (9.7, 79.8)]
    for shape in (near, [(1.25 - u, v) for u, v in near]):
        rail = face_on(sg.Polygon(shape), -11.2, 4.7)
        rail = soft(rail, [e for e in edges_at(rail, 80.4) if abs(e.center().X - 0.625) > 9], 0.5)
        rail = soft(rail, edges_at(rail, 80.4), 0.12)
        m.add(rail, "plate")
        # Springs under them
        a, b = sorted((shape[0][0], shape[5][0]))
        q = np.linspace(4.0, -10.6, 13)
        bow = lambda t: 78.1 + 1.0 * max(0.0, 1 - ((t + 3.3) / 7.0) ** 2)
        m.mesh(sheet([[(px, bow(t), t) for t in q] for px in (a + 0.2, b - 0.05)], up=(0, 1.0, 0)), "steel", shade="point")
    # Stop at the front
    stop = face_on(sg.Polygon([(-1.9, TOP - 0.1), (3.3, TOP - 0.1), (2.55, 79.0), (-0.95, 79.0)]).buffer(-0.2).buffer(0.2, 3), 4.75, 5.5)
    m.add(stop, "plate")


def selector(m):
    """Knob that picks the frame lines, with a ribbed finger."""
    x, z = 17.7, 0.05
    m.turn([(5.35, 0), (5.45, 0.2), (5.45, 1.6), (5.0, 2.0), (0, 2.05)], "control", at=(x, TOP, z), axis="y", bevel=0.12, marks=0.7)
    a = math.radians(39)
    lie = np.column_stack([[math.cos(a), 0, math.sin(a)], [-math.sin(a), 0, math.cos(a)], [0, 1.0, 0]])
    m.mesh(place(slab(sg.Polygon([(3.0, -2.0), (8.0, -1.65), (8.4, -1.25), (8.4, 1.25), (8.0, 1.65), (3.0, 2.0)]), 1.25, edge=0.2, steps=2), at=(x, TOP + 0.3, z), matrix=lie), "control")
    if m.hero:
        rib = shapely.ops.unary_union([sg.box(5.0, u - 0.27, 8.3, u + 0.27) for u in (-1.2, -0.4, 0.4, 1.2)])
        m.mesh(place(slab(rib, 0.5, edge=0.25, steps=2), at=(x, TOP + 1.5, z), matrix=lie), "control", shade="point")
    m.mesh(label(disc2d(0.42, segments=12), (20.5, TOP + 2.05, -3.75), "y"), "ink", shade="point")
    for px, text in ((22.7, "75"), (18.35, "35"), (13.8, "50")):
        m.mesh(label(disc2d(0.5, segments=14), (px, TOP, -6.85), "y"), "ink", shade="point")
        m.mesh(label(lettering(text, 1.75, font="Arimo", wght=400, stretch=0.92), (px, TOP, -9.0), "y"), "ink", shade="point")
    m.mesh(label(lettering("90", 1.75, font="Arimo", wght=400, stretch=0.92), (18.2, TOP, -11.65), "y"), "ink", shade="point")


def rewind(m):
    """The crank lies folded down the slope of the top, its finger reaching over the end."""
    x, z = CRANK
    m.turn([(6.4, 73.95), (6.4, 75.5), (6.2, 75.75), (5.2, 75.8), (5.0, 75.4), (4.6, 74.6), (0, 74.6)], "mount", at=(x, 0, z), axis="y", bevel=0.08, marks=0.5)
    m.turn([(2.65, 74.5), (2.65, 77.15), (2.4, 77.45), (0, 77.5)], "steel", at=(x, 0, z), axis="y", bevel=0.1, marks=0.6)
    m.mesh(label(sg.box(-2.15, -0.16, 2.15, 0.16), (x, 77.5, z - 0.25), "y", turn=-12), "void", shade="point")
    m.mesh(label(disc2d(0.5, segments=16), (x + 0.05, 77.5, z + 0.95), "y", lift=0.02), "red", shade="point")

    # Fork around the knob with its raised ends, then the arm down the slope to a round finger plate
    fork = sg.Point(x, z).buffer(5.6, 32).intersection(sg.box(x - 2.1, z - 8, x + 8, z + 8)).difference(sg.Point(x, z).buffer(2.95, 24)).difference(sg.box(x - 7, z - 2.95, x, z + 2.95))
    m.mesh(place(slab(fork, 0.85, edge=0.2, steps=2), at=(0, 76.2, 0), matrix=UP), "control")
    for px, pz, w, h in ((52.85, 0.85, 1.5, 2.2), (47.4, 5.35, 1.7, 2.0), (47.6, -3.95, 1.8, 1.5)):
        m.mesh(place(slab(slot2d(w, h, 0.25, (px, pz)), 0.85, edge=0.2, steps=2), at=(0, 76.95, 0), matrix=UP), "control", shade="point")
    a, b = np.array([53.0, 77.45, 1.0]), np.array([61.9, 71.05, 0.85])
    long = np.linalg.norm(b - a)
    out = (b - a) / long
    side = np.array([0, 0, 1.0])
    lie = np.column_stack([out, side, np.cross(side, out)])
    arm = sg.Polygon([(-0.4, -2.7), (2.0, -2.0), (long, -1.8), (long, 1.8), (2.0, 2.0), (-0.4, 2.7)]).buffer(-0.5, 6).buffer(0.5, 6)
    m.mesh(place(slab(arm, 0.8, edge=0.15, steps=2), at=a - 0.8 * lie[:, 2], matrix=lie), "control")
    m.mesh(place(slab(slot2d(4.7, 4.9, 2.3, (62.8, 0.8)), 0.75, edge=0.3, steps=3), at=(0, 70.55, 0), matrix=UP), "control")


# -- Back ------------------------------------------------------------------


NOTCH = [(75, 1.95), (34.4, 1.95), (32.0, 4.2), (-75, 4.2), (-75, 53.0), (31.4, 53.0), (33.7, 54.85), (75, 54.85)]
DOOR = -15.35
THUMB = (-53.9, -14.0, 4.7)
"""From side to side and the lower edge of the part of the door that is shaped for the thumb."""


def back(m):
    door = ground(1.0, 56, 16.3, DOOR, grow=0.05) & face_on(sg.Polygon(NOTCH), -20, 20)
    door &= block(-70, 70, 0, 60, -20, -0.9)
    door -= ground(0, 60, 10, DOOR + 1.6, grow=-1.6)
    outer = lambda e: e.bounding_box().max.Z < DOOR + 6.5 and (e.bounding_box().min.Y > 52.9 or e.bounding_box().max.Y < 4.3)
    door = soft(door, [e for e in door.edges() if outer(e) and e.bounding_box().min.Z < DOOR + 0.9], 0.45)
    # Its flat middle is laid over it in two pieces: one with the window over the film cassette, one shaped for the thumb
    middle = sg.Polygon(NOTCH).buffer(-0.5, join_style="mitre").intersection(sg.box(THUMB[0], 0, -THUMB[0], 60))
    middle = middle.union(sg.box(THUMB[0], 40, THUMB[1], 53.5))
    door -= face_on(middle, DOOR - 1, DOOR + 2.3)
    m.add(door, "door")
    pane = slot2d(4.7, 20.4, at=(50.75, 30.7))
    m.mesh(_behind(middle.intersection(sg.box(THUMB[1], 0, 60, 60)).difference(pane), DOOR), "door")
    rim = np.array(pane.exterior.coords)[::-1]
    m.mesh(_loft([np.column_stack([rim, np.full(len(rim), z)]) for z in (DOOR, DOOR + 0.9)], smooth=50), "door")
    m.mesh(_behind(pane, DOOR + 0.9), "pane")
    thumb(m)

    # Hinge at one end, with its drop shaped cap on the top plate
    x, z = -66.9, 0.4
    m.turn([(2.1, 3.3), (2.1, SEAM + 0.1), (0, SEAM + 0.1)], "door", at=(x, 0, z), axis="y", bevel=0.05, marks=0.2)
    for y in (51.2, 47.2, 44.3, 9.6, 6.6):
        m.turn([(2.12, y - 0.09), (2.12, y + 0.09)], "void", at=(x, 0, z), axis="y", bevel=0)
    drop = [(2.2, SEAM - 0.05), (2.2, 56.4), (2.05, 57.8), (1.7, 59.2), (1.15, 60.4), (0.55, 61.2), (0, 61.5)]
    m.turn(drop, "plate", at=(x, 0, z), axis="y", bevel=0.05, marks=0)

    # Flash socket at the other end
    x, y, z = 67.6, 60.2, 3.3
    m.turn([(4.35, 0), (4.35, 0.7), (4.0, 1.0), (3.5, 1.0), (3.4, 0.4)], "steel", at=(x, y, z), axis="x", bevel=0.1, marks=0.4)
    m.turn([(3.4, 0.35), (2.7, 0.35)], "void", at=(x, y, z), axis="x", bevel=0)
    m.turn([(2.75, 0.2), (2.75, 1.7), (2.5, 1.9), (2.1, 1.9), (2.0, 1.6), (2.0, -1.0)], "steel", at=(x, y, z), axis="x", bevel=0.08, marks=0.4)
    m.turn([(2.0, 0.2), (1.3, 0.2)], "void", at=(x, y, z), axis="x", bevel=0)
    m.turn([(1.3, -0.5), (1.3, 1.4), (1.1, 1.55), (0.7, 1.55), (0.6, 0.4), (0, 0.4)], "nickel", at=(x, y, z), axis="x", bevel=0.05, segments=28)

    cross(m, -16.6, 57.85, BACK, "-z", 1.25, 38)


def _behind(shape, z):
    """A flat shape drawn in (x, y) that faces the back of the camera."""
    v, n, f = flat(shape, print=False)
    return _outward(np.column_stack([v[:, :2], np.full(len(v), z)]), np.tile([0.0, 0, -1.0], (len(v), 1)), f)


def thumb(m):
    """A hollow for the thumb: a curved step on one side, and a slanted edge above that narrows toward the hinge."""
    edge = np.array([(-33.4, 53.0), (-35.3, 51.6), (-36.5, 49.6), (-36.9, 47.0), (-36.5, 43.0), (-36.7, 38.3), (-38.9, 32.4), (-43.0, 27.4), (-46.5, 23.0), (-48.5, 17.0), (-49.0, 4.0)])[::-1]
    # Rounded off by drawing it finely and taking the middle of its neighbours
    fine_y = np.linspace(4.0, 53.0, 200)
    fine_x = np.interp(fine_y, edge[:, 1], edge[:, 0])
    for _ in range(30):
        fine_x[1:-1] = (fine_x[:-2] + 2 * fine_x[1:-1] + fine_x[2:]) / 4
    ease = lambda t: (lambda c: c * c * (3 - 2 * c))(min(max(t, 0.0), 1.0))
    ledge = lambda x: min(49.5 + max(-37.0 - x, 0.0) * 0.176, 52.3)
    x0, x1, y0 = THUMB
    top = 52.55
    fine = m.hero
    near = np.array([-8.0, -6.0, -4.5, -3.3, -2.4, -1.7, -1.1, -0.6, -0.2, 0.0, 0.2, 0.6, 1.0, 1.4, 1.8, 2.3, 2.9, 3.6, 5.0, 7.5, 11.0]) if fine else np.array([-4.0, -1.0, 0.0, 1.5, 4.0])

    def depth(d, y):
        """How far the surface lies behind the plane of the door, d being the distance past the step."""
        swell = 0.9 * math.exp(min(d, 0.0) / 3.6)
        if d <= 0:
            return -swell
        fall = 0.62 * d if d < 1.4 else 0.868 + 0.62 * (min(d, 3.4) - 1.4) - 0.155 * (min(d, 3.4) - 1.4) ** 2
        return fall - swell

    rows = []
    spans = [("low", y) for y in np.linspace(y0, 45, 24 if fine else 5)]
    spans += [("up", t) for t in (0.3, 0.6, 0.85, 0.97)] + [("over", t) for t in (0.0, 0.05, 0.2, 0.45, 0.72, 1.0)] if fine else [("over", 0.0), ("over", 1.0)]
    for kind, t in spans:
        row = []
        height = lambda x: t if kind == "low" else 45 + (ledge(x) - 45) * t if kind == "up" else ledge(x) + (top - ledge(x)) * t
        count = 8 if fine else 3
        for column in range(count + len(near) + (5 if fine else 2)):
            x = -37.0
            for _ in range(5):
                y = height(x)
                xe = float(np.interp(y, fine_y, fine_x))
                tight = min(1.0, (xe - x0 - 0.8) / -near[0])
                offsets = np.where(near < 0, near * tight, near)
                line = [*np.linspace(x0, xe + offsets[0], count + 1)[:-1], *(xe + offsets), *np.linspace(xe + offsets[-1], x1, 6 if fine else 3)[1:]]
                x = float(line[column])
            y = height(x)
            d = xe - x
            strong = ease((y - 21) / 17)
            deep = depth(d, y) * strong * ease((x1 - x) / 7) * (ease((x - x0) / 11) if d > 0 else 1.0)
            if y > ledge(x) and d > 0:
                deep += (y - ledge(x)) * 0.36 * ease(d / 1.0)
            row.append((x, y, DOOR + min(deep, 1.9)))
        rows.append(row)
    last = rows[-1]
    for up, back in ((0.14, 0.05), (0.32, 0.19), (0.45, 0.5)):
        rows.append([(x, top + up, z + back) for x, _, z in last])
    rows.append([(x, 53.0, DOOR + 2.3) for x, _, _ in last])
    m.mesh(sheet(rows, up=(0, 0.25, -1.0), smooth=60), "door", shade="point")


def eyecup(m):
    """Rubber cup around the eyepiece, with a stepped funnel and the tab that holds it."""
    cx, cy = 31.6, 68.2

    def ring(w, h, r, z, dx=0.0, dy=0.0, n=7):
        out = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for a in np.radians(np.linspace(a0, a0 + 90, n if m.hero else 3)):
                out.append((cx + dx + sx * (w / 2 - r) + r * math.cos(a), cy + dy + sy * (h / 2 - r) + r * math.sin(a), z))
        return [*out, out[0]]

    outside = [ring(33.6, 21.2, 5.0, BACK + 0.15, dy=-0.55), ring(33.4, 21.5, 4.7, -14.8, dy=-0.45), ring(32.4, 21.9, 4.2, -16.8, dy=-0.25), ring(31.5, 22.2, 3.5, -18.6), ring(30.7, 21.7, 3.6, -19.7), ring(29.6, 20.8, 3.5, -20.25), ring(28.2, 19.7, 3.3, -20.35), ring(24.9, 17.5, 3.0, -20.1, dx=-0.1, dy=-0.2)]
    m.mesh(_loft(outside), "rubber")
    m.mesh(_loft([ring(24.9, 17.5, 3.0, -20.1, dx=-0.1, dy=-0.2), ring(19.5, 14.3, 2.5, -18.9, dx=-0.6, dy=-0.6)]), "rubber")
    # Its front, seen above the top plate
    m.mesh(place(flat(slot2d(33.6, 21.2, 5.0, (cx, cy - 0.55)).intersection(sg.box(0, 74.0, 60, 90)), print=False), at=(0, 0, BACK + 0.12)), "rubber")
    steps, w, h, z = [], 19.0, 13.9, -18.5
    steps.append(ring(w + 0.5, h + 0.4, 2.5, -18.9, dx=-0.6, dy=-0.6))
    for i in range(7):
        t = i / 6
        steps += [ring(w, h, 2.3 - i * 0.22, z, dx=-0.55 + 0.45 * t, dy=-0.6 - 0.6 * t), ring(w, h, 2.3 - i * 0.22, z + 0.62, dx=-0.55 + 0.45 * t, dy=-0.6 - 0.6 * t)]
        w, h, z = w - 1.1, h - 0.76, z + 0.62
    steps.append(ring(11.4, 8.7, 0.8, z, dx=-0.1, dy=-1.2))
    m.mesh(_loft(steps, smooth=20), "rubber")
    deep = [ring(11.4, 8.7, 0.6, z, dx=-0.1, dy=-1.2), ring(11.4, 8.7, 0.6, -9.2, dx=-0.1, dy=-1.2)]
    m.mesh(_loft(deep, smooth=20), "mask")
    m.mesh(_behind(slot2d(12.4, 9.6, 0.4, (cx - 0.1, cy - 1.2)), -9.4), "mask")
    m.mesh(_behind(slot2d(8.6, 6.7, 1.0, (cx - 0.2, cy - 1.7)), -9.45), "eye")

    tab = sg.Polygon([(20.9, 58.5), (20.9, 53.55), (31.5, 53.55), (33.8, 55.75), (35.5, 55.75), (35.5, 58.5)]).buffer(-0.4).buffer(0.4, 4)
    v, n, f = slab(tab, 2.2, edge=0.35, steps=3)
    flip = np.array([1.0, 1.0, -1.0])
    m.mesh(_outward(v * flip + [0, 0, BACK + 0.1], n * flip, f), "rubber")
    moon = sg.Point(28.0, 56.35).buffer(0.95, 16).intersection(sg.box(26, 55, 30, 56.2))
    m.mesh(_behind(moon, BACK - 2.13), "void", shade="point")


def _loft(rings, smooth=50):
    """Skin over closed outlines that have the same number of points, seen from outside the cup or from within the funnel."""
    grid = np.array(rings, float)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], -normal[good] / size[good][:, None], smooth)


# -- Base ------------------------------------------------------------------


def underneath(m):
    thread = [(2.65 if i % 2 else 3.2, -0.9 - i * 0.6) for i in range(9 if m.hero else 1)]
    m.turn([(6.0, -5.95), (0, -5.95)], "void", at=(9.0, 0, 8.8), axis="-y", bevel=0, segments=32)
    m.turn([(4.15, 0.05), (4.0, 0.15), (3.6, 0.0), (3.3, -0.5), *thread, (2.7, -6.0)], "nickel", at=(9.0, 0, 8.8), axis="-y", bevel=0, segments=48)

    # Battery cover with a slot worn by coins
    x, z = 27.7, 3.8
    m.turn([(7.85, -1.1), (7.6, -1.1)], "void", at=(x, 0, z), axis="-y", bevel=0)
    m.turn([(7.62, -1.2), (7.62, -0.1), (7.45, 0.05), (6.75, 0.08), (6.65, 0.0), (0, 0.0)], "foot", at=(x, 0, z), axis="-y", bevel=0.04, marks=0.3)
    slot = sg.Polygon([(-5.3, 0.35), (-3.0, 0.9), (0.0, 1.05), (3.0, 0.8), (5.4, 0.1), (3.2, -0.15), (0.0, -0.1), (-3.0, 0.1)])
    m.mesh(label(slot, (x, 0, z - 0.6), "-y"), "stamp", shade="point")

    for px, pz, turn in ((-63.3, 0.4, 25), (-3.9, 4.7, 20), (33.6, -7.1, 30), (59.8, -1.2, 20)):
        cross(m, px, 0, pz, "-y", 1.25, turn)
    # Pressed dots
    for px, pz in ((-46.1, 12.4), (-46.4, -11.5), (50.4, 13.0), (50.7, -10.4)):
        m.mesh(place(lathe([(0.95, 0.0), (0.75, 0.16), (0.4, 0.3), (0, 0.34)], segments=20, bevel=0), at=(px, 0, pz), axis="-y"), "foot", shade="point")

    m.turn([(1.95, -4.0), (1.95, 0.1), (1.7, 0.35), (0, 0.35)], "gloss", at=(-34.7, 0, -6.1), axis="-y", bevel=0.1)

    def under(shape, width, middle, zone):
        a, _, b, _ = shape.bounds
        shape = shapely.affinity.scale(shape, width / (b - a), 1.0, origin=((a + b) / 2, 0))
        m.mesh(label(shape, (middle[0], 0, middle[1]), "-y", turn=180), zone, shade="point")

    under(lettering("COSINA CO., LTD", 1.7, font="Arimo", wght=420, spacing=0.12), 21.8, (-16.4, -2.75), "inkmaker")
    under(engraved("00138427", 1.6, 0.16, spacing=0.8), 15.9, (-19.3, -7.9), "inkmodelserial")
    under(lettering("MADE IN JAPAN", 1.7, font="Arimo", wght=420, spacing=0.35), 21.0, (9.0, -7.6), "stamp")


# -- Lens ------------------------------------------------------------------


def lens(m):
    """Color-Skopar 50 mm f/2.5. Heights are measured from its flange, angles from the index at the top."""
    x, y = LENS

    def turn(profile, zone="barrel", teeth=None, **options):
        teeth = teeth and (*teeth[:2], teeth[2] + MOUNT, teeth[3] + MOUNT, *teeth[4:])
        m.turn([(r, h + MOUNT) for r, h in profile], zone, at=(x, y, 0), teeth=teeth, **options)

    def on(mesh, zone="inklens"):
        m.mesh(place(mesh, at=(x, y, MOUNT)), zone, shade="point")

    def write(items, radius, height, tall, zone="inklens", slope=0.0, stretch=0.77):
        for a, text in items:
            on(around(lettering(text, tall, font="Arimo", wght=520, stretch=stretch, spacing=0.12), radius, height, slope=slope, at_angle=90 + a), zone)

    # Ring with the scale for depth of field
    turn([(25.6, 0.0), (26.9, 0.1), (27.6, 0.7), (27.7, 1.6), (27.7, 4.7), (26.46, 8.62), (26.1, 8.75), (25.6, 8.4)], bevel=0.12, marks=0.35)
    lean = math.degrees(math.atan2(1.24, 3.92))
    for a, text in ((34.9, "22"), (25.0, "16"), (15.0, "11"), (10.0, "8"), (5.0, "4")):
        write([(-a, text), (a, text)], 27.4, 5.8, 1.9, slope=lean)
    k = 27.0 * math.pi / 180
    fan = [((35.4, 7.1), (17.2, 8.3)), ((25.2, 6.95), (12.8, 8.35)), ((15.1, 6.9), (8.7, 8.3)), ((10.2, 6.9), (6.4, 8.25)), ((5.1, 6.85), (3.1, 8.2))]
    lines = [brush([(s * p[0] * k, p[1] - 7.6), (s * q[0] * k, q[1] - 7.6)], 0.2, smooth=False) for p, q in fan for s in (1, -1)]
    on(around(shapely.ops.unary_union(lines), 26.78, 7.6, slope=lean))
    on(around(disc2d(0.66), 26.78, 7.62, slope=lean))

    # Focusing ring
    turn([(25.75, 8.3), (25.75, 16.7)], bevel=0, marks=0.45)
    write([(-72.0, "3"), (-60.2, "3.5"), (-52.0, "4"), (-40.7, "5"), (-33.4, "6"), (-27.5, "7"), (-19.1, "10"), (-12.4, "15"), (18.8, "f"), (22.6, "t")], 25.75, 13.8, 1.85, "inkfeet")
    write([(-73.8, "0.9"), (-65.0, "1"), (-52.8, "1.2"), (-41.4, "1.5"), (-30.5, "2"), (-20.4, "3"), (-11.4, "5"), (20.3, "m")], 25.75, 11.0, 1.85)
    eight = [brush([(s * 1.05 + 1.0 * math.cos(t), 0.72 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 33)], 0.26, smooth=False) for s in (-1, 1)]
    on(around(shapely.ops.unary_union(eight), 25.75, 12.35, at_angle=90))

    # Aperture ring: a fine knurl, a step and the scale on a cone
    turn([(25.7, 16.6), (27.0, 16.75), (27.4, 17.0), (27.4, 19.6), (27.1, 19.85)], bevel=0.05, marks=0.2, teeth=(160, 0.42, 16.0, 19.75, "flat"))
    turn([(27.15, 19.82), (24.85, 20.12), (24.7, 20.25), (23.95, 23.4), (23.7, 23.45)], bevel=0.05, marks=0.35)
    cone = math.degrees(math.atan2(0.75, 3.15))
    write([(-71.5, "2.5"), (-57.9, "2.8"), (-38.8, "4"), (-19.3, "5.6"), (0.0, "8"), (15.7, "11"), (29.8, "16"), (41.2, "22")], 24.33, 21.85, 2.15, slope=cone)
    on(around(brush([(-0.35, -0.6), (0.3, -0.6), (0.3, 0.75)], 0.2, smooth=False), 24.33, 21.9, slope=cone, at_angle=90 - 65.3))
    # Its wing
    tab = sg.Polygon([(23.0, -15.0), (29.3, -6.2), (29.3, 6.2), (23.0, 15.0)]).buffer(-1.0).buffer(1.0, 5)
    m.mesh(place(slab(shapely.affinity.rotate(tab, 90 + 85.7, origin=(0, 0)), 2.75, edge=0.35, steps=3), at=(x, y, MOUNT + 17.05)), "barrel")

    # Front tube
    turn([(23.6, 23.2), (23.6, 25.85), (23.35, 25.95), (23.35, 26.55), (23.1, 26.65), (22.3, 26.8), (22.3, 30.4), (21.9, 30.9), (20.6, 31.0), (19.9, 30.8), (19.75, 30.5)], bevel=0.1, marks=0.4)
    on(around(disc2d(0.62), 23.6, 24.6))
    thread = []
    for i in range(6 if m.hero else 1):
        thread += [(19.75, 30.5 - i * 0.42), (19.4, 30.29 - i * 0.42)]
    turn([*thread, (19.4, 27.95), (18.9, 27.8), (12.2, 27.75), (11.7, 27.5), (11.0, 26.4)], "tube", bevel=0.04, segments=80, marks=0.3)

    def name(text, first, pitch, zone):
        """Letters set clockwise at even steps, each turned to the middle."""
        for i, ch in enumerate(text):
            shape = lettering(ch, 1.65, font="Arimo", wght=640, stretch=1.08)
            shape = shapely.affinity.translate(shape, -(shape.bounds[0] + shape.bounds[2]) / 2, 0)
            on(ring_text(shape, 15.1, 27.78, at_angle=90 - first - i * pitch), zone)

    name("COLOR-SKOPAR", 53.5, 10.2, "inkmakerlens")
    name("50mm", 230, 12.2, "inkname")
    name("VOIGTLÄNDER", -72, 10.0, "inkmakerlens")
    m.lens(Glass(at=(x, y, MOUNT + 26.5), radius=11.1, bulge=1.9, depth=24, iris=8.0, blades=10, coats=("#5b4a6e", "#6a5c4a", "#3c3f58"), strength=1.0))
