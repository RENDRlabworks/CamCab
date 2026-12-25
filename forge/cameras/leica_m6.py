"""
Leica M6 "classic" (1984), black chrome, with the Summicron-M 50 mm f/2 of the same years, the one
with the focusing tab. Set to infinity and f/5.6.

Measured from six photos of one camera (front from both sides, back from both sides, above and below)
and from six photos of the lens. The strap bumpers come from a second camera.
"""

from kit import *
from kit import _divide, _outward, _soften
from parts import *

ZONES = {
    "plate": "black-chrome#464446",
    "foot": "black-chrome#3d3b3d",
    "control": "black-chrome#414045",
    "tip": "plastic-smooth#2b2732",
    "skin": "creased@1.3*0.72~0.98#1a1823",
    # Smooth field in the covering that carries the country
    "field": "matte-black#141416",
    "door": "satin-black~0.76#0f0b11",
    "disc": "satin-black~0.71#140c14",
    "eye": "window-frame#4b3e37",
    "insert": "plastic-grey#3a3a40",
    "black": "matte-black#211f25",
    "gloss": "gloss-black",
    "void": "void",
    "lug": "chrome-clean#ada9aa",
    "nickel": "nickel#c5c2c1",
    "button": "aluminium#e4e5e7",
    "reddot": "enamel-red",
    "counter": "dial-white",
    "window": "window#343440",
    "mask": "window-frame#2f2625",
    "sky": "window-eye#f2f1fa",
    "strip": "window-eye#c3d6e0",
    "frost": "frosted#62626b",
    "ribbed": "frosted-coarse#707078",
    "barrel": "matte-black#302e33",
    "inner": "lens-black#38373c",
    "flange": "chrome-bright#a5a5a6",
    # The badge and the names, left out when the body stands in for another camera
    "markmaker": "enamel-red#b81526",
    "markmakerscript": "enamel-white",
    "inkmaker": "ink-white#dcd9d2",
    "inkmakertop": "ink-white#a9a8a6",
    "inkmodel": "ink-white#dcd9d2",
    "inkmakerlens": "ink-white",
    "inkmodelserial": "ink-black",
    "ink": "ink-white",
    "inkflash": "ink-yellow#d18d2f",
    "inklens": "ink-white",
    "inkfeet": "ink-yellow#e39a2c",
    "inkblack": "ink-black",
}

FACTORY = "black"
BLACK = "black-chrome"
ROLES = {
    "metal": ["plate", "control"],
    "base": ["foot", "door"],
    "ink": ["ink", "inkmaker", "inkmakertop", "inkmodel"],
    "skin": ["skin", "field"],
    "barrel": ["barrel"],
    "barrel-ink": ["inklens", "inkmakerlens"],
}

W, BACK, FRONT, FACE = 138.0, -16.6, 16.0, 17.0
MID, DEPTH = (FRONT + BACK) / 2, FRONT - BACK
SEAM, DECK, TOP = 54.0, 72.0, 77.1
LENS, MOUNT = (9.55, 33.5), 16.6
HOUSE = (-8.4, 59.3)
SLOPE, SLOPE_Y = 31.5, 71.35
"""The rewind side of the top plate falls away by this angle, from this height at the housing."""

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def build(m):
    shell(m)
    windows(m)
    names(m)
    front_controls(m)
    winding(m)
    speeds(m)
    shoe(m)
    rewind(m)
    back(m)
    underneath(m)
    lens(m)


# -- Engraved figures --------------------------------------------------------

# Two hands of Leitz's engravers: squared figures on the focusing scale and the film dial, round ones on
# the aperture ring and the speed dial. Each stroke is a list of points and how far its corners are rounded,
# in shares of the height. "o" closes a stroke.
SQUARE = {
    "0": (0.6, [([(0.3, 0), (0.6, 0), (0.6, 1), (0, 1), (0, 0), (0.3, 0)], 0.17)]),
    "1": (0.21, [([(0, 1), (0.21, 1), (0.21, 0)], 0.05)]),
    "2": (0.6, [([(0, 0.76), (0, 1), (0.6, 1), (0.6, 0.58), (0, 0.13), (0, 0), (0.6, 0)], 0.17)]),
    "3": (0.56, [([(0, 1), (0.56, 1), (0.56, 0), (0, 0)], 0.14), ([(0.1, 0.51), (0.52, 0.51)], 0)]),
    "4": (0.6, [([(0.06, 1), (0.0, 0.34), (0.6, 0.34)], 0.08), ([(0.36, 0.55), (0.36, 0)], 0)]),
    "5": (0.6, [([(0.54, 1), (0, 1), (0, 0.6), (0.6, 0.6), (0.6, 0), (0, 0)], 0.15)]),
    "6": (0.6, [([(0.34, 1), (0, 0.5), (0, 0), (0.6, 0), (0.6, 0.6), (0.05, 0.6)], 0.16)]),
    "7": (0.6, [([(0, 1), (0.6, 1), (0.14, 0)], 0.05)]),
    "8": (0.6, [([(0.3, 0), (0.6, 0), (0.6, 0.52), (0, 0.52), (0, 0), (0.3, 0)], 0.15), ([(0.3, 0.52), (0.57, 0.52), (0.57, 1), (0.03, 1), (0.03, 0.52), (0.3, 0.52)], 0.15)]),
    "9": (0.6, [([(0.26, 0), (0.6, 0.5), (0.6, 1), (0, 1), (0, 0.4), (0.55, 0.4)], 0.16)]),
    "∞": (1.16, [([(0.58, 0.51), (0.42, 0.72), (0, 0.72), (0, 0.3), (0.42, 0.3), (0.74, 0.72), (1.16, 0.72), (1.16, 0.3), (0.74, 0.3), (0.58, 0.51)], 0.13)]),
    "f": (0.36, [([(0.36, 1), (0.16, 1), (0.16, 0)], 0.12), ([(0, 0.7), (0.36, 0.7)], 0)]),
    "e": (0.56, [([(0.02, 0.36), (0.56, 0.36), (0.56, 0.7), (0, 0.7), (0, 0), (0.56, 0), (0.56, 0.17)], 0.13)]),
    "t": (0.46, [([(0.16, 1), (0.16, 0), (0.46, 0), (0.46, 0.14)], 0.14), ([(0, 0.7), (0.42, 0.7)], 0)]),
    "m": (1.0, [([(0, 0), (0, 1), (0.5, 1), (0.5, 0)], 0.12), ([(0.4, 1), (1.0, 1), (1.0, 0)], 0.12)]),
    "E": (0.58, [([(0.58, 1), (0, 1), (0, 0), (0.58, 0)], 0.05), ([(0, 0.51), (0.48, 0.51)], 0)]),
    ".": (0.0, [([(0, 0), (0, 0.01)], 0)]),
}


def _curve(cx, cy, rx, ry, a0, a1, steps=14):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, steps)]


ROUND = {
    "0": (0.54, [([(0.27, 0), *_curve(0.27, 0.27, 0.27, 0.27, -90, 0), *_curve(0.27, 0.73, 0.27, 0.27, 0, 180), *_curve(0.27, 0.27, 0.27, 0.27, 180, 270)], 0)]),
    "1": (0.24, [([(0, 0.8), (0.24, 1), (0.24, 0)], 0)]),
    "2": (0.54, [([*_curve(0.27, 0.73, 0.27, 0.27, 165, -28), (0, 0), (0.54, 0)], 0)]),
    "3": (0.53, [([*_curve(0.26, 0.755, 0.235, 0.245, 155, -90), *_curve(0.26, 0.255, 0.27, 0.255, 90, -155)], 0)]),
    "4": (0.56, [([(0.33, 1), (0, 0.2), (0.56, 0.2)], 0), ([(0.42, 0.45), (0.42, 0)], 0)]),
    "5": (0.54, [([(0.48, 1), (0, 1), (0, 0.5), *_curve(0.265, 0.33, 0.275, 0.29, 118, -148, 18)], 0)]),
    "6": (0.54, [([*_curve(0.28, 0.72, 0.28, 0.28, 25, 180), (0, 0.29), *_curve(0.27, 0.29, 0.27, 0.29, 180, 540, 26)], 0)]),
    "8": (0.54, [(_curve(0.27, 0.765, 0.215, 0.235, 0, 360, 24), 0), (_curve(0.27, 0.265, 0.27, 0.265, 0, 360, 26), 0)]),
    ".": (0.0, [([(0, 0), (0, 0.01)], 0)]),
    "B": (0.56, [([(0, 0.52), (0, 1), (0.3, 1), *_curve(0.3, 0.76, 0.24, 0.24, 90, -90), (0, 0.52), (0, 0), (0.3, 0), *_curve(0.3, 0.26, 0.26, 0.26, -90, 90)], 0)]),
}


def cut(text, height, stroke, glyphs=SQUARE, *, width=1.0, gap=0.2, align="center"):
    """Figures of the given height over all, centred on y = 0. gap is the space between them in mm."""
    tall = height - stroke
    x, out = 0.0, []
    for ch in text:
        wide, strokes = glyphs[ch]
        for points, r in strokes:
            line = np.array(points, float) * [width, 1]
            line = rounded(line, r, steps=4) if r else line
            out.append(sg.LineString(line * tall + [x, -tall / 2]).buffer(stroke / 2, 4))
        x += wide * width * tall + stroke + gap
    total = x - gap - stroke
    return shapely.affinity.translate(shapely.ops.unary_union(out), {"center": -total / 2, "left": 0, "right": -total}[align])


# -- Body ------------------------------------------------------------------


def stadium(width, depth, z, y0, y1):
    seen = Plane(origin=(0, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(seen * RectangleRounded(width, depth, depth / 2 - 0.02), amount=y1 - y0)


def skirt(shape, side="back", lift=0.04):
    """Lays a flat shape drawn in (x, y) on the back or the front of the body, round the ends as well."""
    v, _, f = flat(shape, print=False)
    v, f = _divide(v, f, 1.2)
    x, r, flat_to = v[:, 0], DEPTH / 2, W / 2 - DEPTH / 2
    over = np.clip(np.abs(x) - flat_to, 0, r * 0.999)
    depth = np.sqrt(r * r - over * over)
    s = -1 if side == "back" else 1
    n = np.column_stack([np.sign(x) * over / r, np.zeros(len(x)), s * depth / r])
    return _outward(np.column_stack([x, v[:, 1], MID + s * depth]) + n * lift, n, f)


def slanted(y, reach=60):
    """Everything above the slope of the rewind side, which passes through height y at the edge of the housing."""
    return Pos(59.4, y, 0) * Rot(0, 0, -SLOPE) * Pos(0, reach / 2, 0) * Box(2 * reach, reach, 80)


KEY = (53.25, 0.3)
SOCKET = (-55.2, 0.2)


def key_well():
    """The recess for the key, as (x, z) around its middle: round, with room for a thumbnail."""
    return disc2d(10.35).union(slot2d(7.4, 7.0, 1.8, at=(-8.3, -2.9)))


def shell(m):
    base = stadium(W, DEPTH, MID, 0, 5.7)
    base = fillet(edges_at(base, 0), 0.95)
    base = fillet(edges_at(base, 5.7), 0.16)
    below = Plane(origin=(KEY[0], -1, KEY[1]), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    ring = list(key_well().simplify(0.01 if m.hero else 0.3).exterior.coords)[:-1]
    base -= extrude(below * make_face(Polyline(*[(px, pz) for px, pz in ring], close=True)), amount=-3.6)
    base -= Pos(SOCKET[0], 0, SOCKET[1]) * Rot(90, 0, 0) * Cylinder(4.5, 20)
    m.add(base, "foot")
    tongue = stadium(W + 0.5, DEPTH + 0.5, MID, 0.8, 16) & Pos(-W / 2, 5.2, MID) * Rot(0, 90, 0) * Cylinder(7.6, 14)
    m.add(tongue, "door")
    m.turn([(2.4, 0), (2.4, 1.5), (2.1, 1.8), (0, 1.8)], "nickel", at=(0.4 - W / 2, 7.4, MID), axis="-x", bevel=0.1)

    # Covering, a hair below the metal around it
    m.add(stadium(W - 0.3, DEPTH - 0.3, MID, 5.6, SEAM + 0.1), "skin")

    m.add(top_plate(), "plate")

    for side in (-1, 1):
        bumper(m, side)
        lug(m, side)


def bumper(m, side):
    """Pads glued to the ends of the top plate, where the rings of a strap would scratch it."""
    top = 67.6 if side < 0 else 64.3
    reach = Pos(0, 0, MID) * extrude(Plane(origin=(0, 50, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * RectangleRounded(W + 2.0, DEPTH + 2.0, DEPTH / 2 + 0.98), amount=25)
    front = lambda y: 6.7 - (y - 54.7) * 0.075
    pad = face_side([(54.7, 0.2), (54.7, front(54.7)), (top, front(top)), (top, 0.6)], side)
    pad = (reach & pad) - stadium(W - 1.0, DEPTH - 1.0, MID, 50, 75)
    outer = [e for e in pad.edges() if max(abs(e.bounding_box().max.X), abs(e.bounding_box().min.X)) > 67.6]
    m.add(soft(pad, outer, 0.4) if m.hero else pad, "tip")


def face_side(points, side):
    """A prism across one end of the body from an outline given as (y, z)."""
    seen = Plane(origin=(side * 60, 0, 0), x_dir=(0, 0, 1), z_dir=(1, 0, 0))
    # On this plane the first axis is z and the second -y
    outline = Polyline(*[(z, -y) for y, z in points], close=True)
    return extrude(seen * make_face(outline), amount=side * 14)


def lug(m, side):
    """Strap lug: a small dome on a round foot, square to the curved end of the body, cut flat in front and behind and drilled."""
    t = math.radians(20.9)
    out = (side * math.cos(t), 0, math.sin(t))
    foot = Location(Plane(origin=(side * (52.7 + 17.85 * math.cos(t)), 48.7, MID + 17.85 * math.sin(t)), x_dir=(0, 1, 0), z_dir=out))
    ball = Sphere(3.97) & Pos(0, 0, 2.5) * Box(9, 2.7, 5)
    ball -= Pos(0, 0, 1.86) * Rot(90, 0, 0) * Cylinder(1.5, 9)
    ball = soft(ball, [e for e in ball.edges() if abs(e.length - 2 * math.pi * 1.5) < 0.2], 0.42)
    disc = Pos(0, 0, -1.6) * Cylinder(4.02, 3.2)
    disc = soft(disc, [e for e in disc.edges() if e.center().Z > -0.1], 0.2)
    m.add(foot * ball, "lug", fine=0.7 if m.hero else 1.6)
    m.add(foot * disc, "lug", fine=0.7 if m.hero else 1.6)


RF = (-27.95, 63.8, -17.8, 70.9)
FROST = (10.35, 61.8, 28.0, 75.1)
FINDER = (34.2, 59.0, 57.0, 75.0)


def top_plate():
    seen = lambda y: Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    x0, x1 = HOUSE
    # The wind side, and the rewind side that slopes away
    low = stadium(W, DEPTH, MID, SEAM, DECK)
    low = soft(low, edges_at(low, DECK), 0.55)
    low -= slanted(SLOPE_Y) & block(56, 90, 50, 95, -40, 40)
    low = soft(low, [e for e in low.edges() if e.bounding_box().max.X > 66 and e.bounding_box().min.Y > 60 and e.bounding_box().max.Y - e.bounding_box().min.Y > 3], 0.4)

    # The proud panel of the wind side fades into the round end
    fade = Spline((-45.0, -FACE), (-54.0, -16.35), (-60.5, -13.9), tangents=((-1, 0), (-0.75, 0.66)))
    edge = Wire([Line((x0 + 2, -5.0), (x0 + 2, -FACE)), Line((x0 + 2, -FACE), (-45.0, -FACE)), fade, Line((-60.5, -13.9), (-60.5, -5.0)), Line((-60.5, -5.0), (x0 + 2, -5.0))])
    panel = extrude(seen(60.4) * Face(edge), amount=DECK - 60.4, dir=(0, 1, 0))
    panel = soft(panel, [e for e in panel.edges() if e.bounding_box().max.Z > 16.9 and e.bounding_box().max.X < x0 + 1.9 or (e.bounding_box().min.Z > 16.9 and e.bounding_box().max.Y - e.bounding_box().min.Y < 1)], 0.5)

    # The housing of the finder: a front whose lower edge drops beside the mount, and what lies behind it
    drop = Spline((11.0, 60.4), (20.0, 59.0), (29.0, 57.3), tangents=((1, 0), (1, 0)))
    front = Wire([Line((x0, TOP), (x0, 60.4)), Line((x0, 60.4), (11.0, 60.4)), drop, Line((29.0, 57.3), (x1, 57.3)), Line((x1, 57.3), (x1, TOP)), Line((x1, TOP), (x0, TOP))])
    front = extrude(Plane(origin=(0, 0, -2)) * Face(front), amount=FACE + 2)
    front = soft(front, [e for e in front.edges() if e.bounding_box().min.X > x1 - 0.1 and e.bounding_box().max.Z - e.bounding_box().min.Z > 5], 1.2)
    behind = Pos((x0 + x1) / 2, 15) * Rectangle(x1 - x0, 30)
    behind &= Pos(0, -MID) * RectangleRounded(W - 0.02, DEPTH - 0.02, DEPTH / 2 - 0.05)
    house = front + extrude(seen(58) * behind, amount=TOP - 58)
    house -= Pos(63.0, 70, 0.4) * Rot(90, 0, 0) * Cylinder(9.1, 40) & slanted(SLOPE_Y)
    house = soft(house, [e for e in house.edges() if e.bounding_box().max.Y - e.bounding_box().min.Y > 4 and e.bounding_box().min.X > x1 - 0.6 and abs(e.center().Z) < 11], 1.1)
    house = soft(house, edges_at(house, TOP), 0.6)
    house = soft(house, [e for e in house.edges() if e.bounding_box().min.Z > FACE - 0.05 and e.bounding_box().max.Y < 76.4], 0.35)

    top = low + house + panel
    # Notch for the accessory shoe
    top -= extrude(seen(DECK) * Polygon((-9.4, 20), (-9.4, -1.9), (9.0, -1.9), (12.75, 1.9), (12.75, 20), align=None), amount=9)
    top = soft(top, [e for e in edges_at(top, TOP) if e.bounding_box().max.X < 12.8 and e.bounding_box().max.Z < 2], 0.25)

    # Windows: a shallow pocket for the frame and a hole to look into
    for (a, b, c, d), r, depth, (e, f, g, h) in (
        (RF, 0.75, 0.9, (-27.2, 64.5, -18.4, 70.4)),
        (FROST, 1.2, 1.3, (10.8, 62.6, 27.4, 74.4)),
        (FINDER, 1.2, 0.8, (34.6, 59.4, 56.6, 74.6)),
    ):
        top -= Pos((a + c) / 2, (b + d) / 2, FACE - depth) * extrude(RectangleRounded(c - a, d - b, r), amount=3)
        if a != FROST[0]:
            top -= block(e, g, f, h, -3, FACE)
    # The badge sits in a shallow round recess
    top -= Pos(1.34, 68.75, FACE) * Cylinder(5.13, 1.0)
    # Holes behind the eyepiece and in the flash socket
    top -= Pos(46.3, 67.3, BACK) * Cylinder(6.2, 22) + Pos(1.7, 65.43, BACK) * Cylinder(3.0, 10)
    return top


# -- Windows ---------------------------------------------------------------


def ring2d(outer, inner, gap=0.07, radius=0.7, corner=0.25):
    """What lies between the edge of a window and its glass. Both are (left, bottom, right, top)."""
    (a, b, c, d), (e, f, g, h) = outer, inner
    edge = slot2d(c - a - 2 * gap, d - b - 2 * gap, radius, ((a + c) / 2, (b + d) / 2))
    return edge.difference(slot2d(g - e, h - f, corner, ((e + g) / 2, (f + h) / 2)))


def windows(m):
    # Rangefinder window: a black insert with a small glass, and the edge of a prism low in it
    x0, y0, x1, y1 = glass = (-26.75, 64.9, -18.7, 70.0)
    m.mesh(place(slab(ring2d(RF, glass), 0.72, edge=0.2, steps=3), at=(0, 0, FACE - 0.88)), "black", shade="point")
    m.mesh(place(flat(sg.box(x0 - 0.1, y0 - 0.1, x1 + 0.1, y1 + 0.1), print=False), at=(0, 0, 16.2)), "window")
    m.mesh(sheet([[(px, py, 16.24) for px in np.linspace(x0 + 0.5, x1 - 0.8, 6)] for py in (65.1, 65.65, 66.15)]), "frost", shade="point")

    # The window that lights the frame lines, of clear plastic with upright ribs. One side of each is steep
    x0, y0, x1, y1 = pane = (11.0, 63.1, 27.35, 74.0)
    m.mesh(place(slab(ring2d(FROST, pane, radius=1.1), 1.18, edge=0.25, steps=3), at=(0, 0, FACE - 1.28)), "gloss", shade="point")
    if m.hero:
        pitch, up = 1.39, np.linspace(y0, y1, 9)
        for i in range(math.ceil((x1 - x0) / pitch)):
            a, b, d, c = (min(x0 + i * pitch + d, x1) for d in (0, 0.09, pitch - 0.1, pitch))
            m.mesh(sheet([[(px, py, pz) for py in up] for px, pz in ((a, 15.7), (b, 16.2))]), "sky", shade="point")
            m.mesh(sheet([[(px, py, pz) for py in up] for px, pz in ((b, 16.2), ((b + d) / 2, 15.98), (d, 15.74))]), "ribbed", shade="point")
            m.mesh(sheet([[(px, py, pz) for py in up] for px, pz in ((d, 15.74), (c, 15.7))]), "window", shade="point")
    else:
        m.mesh(place(flat(sg.box(*pane), print=False), at=(0, 0, 16.0)), "frost")

    # The finder: flush glass, the eyepiece at the far end, a half mirror and the edge of a prism that catches the sky
    x0, y0, x1, y1 = FINDER
    m.mesh(place(slab(ring2d(FINDER, (x0 + 0.3, y0 + 0.3, x1 - 0.3, y1 - 0.3), radius=1.1, corner=0.95), 0.6, edge=0.1), at=(0, 0, FACE - 0.78)), "void", shade="point")
    left, low, right, high = x0 + 0.46, y0 + 0.46, x1 - 0.46, y1 - 0.46
    across, up_down, deep = (np.linspace(a, b, n if m.hero else 3) for a, b, n in ((left, right, 16), (low, high, 11), (16.6, 0.0, 12)))
    m.mesh(sheet([[(px, py, 0.0) for px in across] for py in up_down]), "window", shade="point")
    for px, up in ((left, 1.0), (right, -1.0)):
        m.mesh(sheet([[(px, py, pz) for py in up_down] for pz in deep], up=(up, 0, 0)), "window", shade="point")
    for py, up in ((low, 1.0), (high, -1.0)):
        m.mesh(sheet([[(px, py, pz) for px in across] for pz in deep], up=(0, up, 0)), "window", shade="point")
    span = [x0 + 0.32, x0 + 0.5, x0 + 0.8, x0 + 3, (x0 + x1) / 2, x1 - 3, x1 - 0.8, x1 - 0.5, x1 - 0.32]
    m.mesh(sheet([[(px, py, pz) for px in span] for py, pz in ((59.35, 16.74), (59.8, 16.7), (60.7, 16.5), (62.05, 16.2))]), "strip", shade="point")
    m.mesh(sheet([[(px, py, 13.2) for px in (41.5, 43.0, 44.5, 46.0, 47.5)] for py in (68.2, 70.0, 72.0, 74.5)]), "mask", shade="point")
    # The eyepiece as the front lens shows it, pulled out like a cushion at top and bottom
    line = [(u, 2.72 - 0.62 * (u / 2.9) ** 2) for u in np.linspace(-2.9, 2.9, 13)]
    image = sg.Polygon([*line, *[(u, -v) for u, v in reversed(line)]]).buffer(-0.25).buffer(0.25)
    m.mesh(place(flat(image, print=False), at=(44.6, 66.1, 0.6)), "sky")


def sheet(rows, up=(0, 0, 1.0)):
    """A thin surface through rows of points, seen from the side `up` points to."""
    grid = np.array(rows, float)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    normal[normal @ np.array(up) < 0] *= -1
    return _soften(quads, normal, 40)


# -- Names on the front ------------------------------------------------------


def names(m):
    def trace(lines, width, zone, smooth=False):
        shape = shapely.ops.unary_union([brush(line, width, smooth=smooth) for line in lines])
        m.mesh(label(shape, (0, 0, FACE)), zone, shade="point")

    trace(
        [
            [(-48.5, 69.8), (-48.5, 67.1), (-45.65, 67.1)],
            [(-42.0, 69.7), (-44.55, 69.7), (-44.55, 67.07), (-42.0, 67.07)],
            [(-44.55, 68.4), (-42.4, 68.4)],
            [(-40.05, 69.65), (-40.05, 67.0)],
            _curve(-36.55, 68.3, 1.6, 1.45, 33, 327, 40),
            [(-34.06, 66.95), (-32.4, 69.6), (-30.75, 66.95)],
            [(-33.6, 67.46), (-31.3, 67.46)],
        ],
        0.63,
        "inkmaker",
    )
    trace([[(-37.77, 62.45), (-37.77, 64.65), (-36.05, 62.55), (-34.55, 64.65), (-34.55, 62.45)]], 0.5, "inkmodel")
    six = [(-30.5, 64.26), (-31.1, 64.6), (-31.85, 64.66), (-32.55, 64.35), (-33.0, 63.56), (-33.06, 63.0), *_curve(-31.85, 63.1, 1.22, 0.72, 190, 540, 30)]
    trace([six], 0.5, "inkmodel")

    # The red dot with its raised script
    m.mesh(place(slab(disc2d(5.0, segments=40), 0.62, edge=0.1, steps=2), at=(1.34, 68.75, FACE - 0.45)), "markmaker")
    strokes = [
        ([(-1.32, 70.31), (-1.37, 69.64), (-1.51, 68.98), (-1.73, 68.31)], 0.6),
        ([(-1.01, 69.64), (-0.23, 70.09), (0.04, 70.7), (-0.12, 71.14), (-0.51, 71.26), (-1.01, 71.03), (-1.4, 70.42)], 0.33),
        ([(-2.32, 69.64), (-1.6, 69.45)], 0.26),
        ([(-1.96, 68.29), (-2.57, 68.29), (-3.07, 68.18), (-3.23, 67.98), (-3.01, 67.76), (-2.51, 67.69), (-2.01, 67.87), (-1.68, 68.09)], 0.32),
        ([(-1.68, 68.09), (-1.12, 67.92), (-0.46, 67.7), (0.43, 67.53), (1.43, 67.48), (2.43, 67.53)], 0.42),
        ([(1.43, 67.48), (2.43, 67.53), (3.43, 67.68), (4.54, 67.87), (5.66, 68.0)], 0.31),
        ([(-0.01, 68.56), (0.6, 68.98), (0.79, 69.26), (0.6, 69.51), (0.1, 69.56), (-0.34, 69.31), (-0.59, 68.87), (-0.53, 68.48), (-0.18, 68.26), (0.38, 68.29), (0.93, 68.53), (1.38, 68.87)], 0.32),
        ([(0.05, 69.5), (-0.34, 69.31), (-0.56, 68.87), (-0.5, 68.48), (-0.1, 68.3)], 0.48),
        ([(1.77, 69.64), (1.54, 68.64)], 0.6),
        ([(1.27, 69.48), (1.75, 69.6)], 0.26),
        ([(1.6, 68.35), (1.66, 68.29), (2.21, 68.48), (2.77, 68.98)], 0.3),
        ([(1.78, 70.02), (1.86, 70.04)], 0.3),
        ([(3.27, 70.31), (2.93, 68.64)], 0.66),
        ([(2.49, 69.46), (3.6, 69.48)], 0.28),
        ([(2.88, 68.4), (3.1, 68.29), (3.54, 68.42), (3.99, 68.64)], 0.3),
        ([(4.04, 69.53), (5.3, 69.59)], 0.28),
        ([(5.16, 69.42), (4.1, 68.48)], 0.46),
        ([(3.99, 68.53), (4.88, 68.26), (5.6, 68.48)], 0.28),
    ]
    script = shapely.ops.unary_union([brush([(px + 0.06, py) for px, py in line], width) for line, width in strokes])
    m.mesh(place(slab(script, 0.24, edge=0.08, steps=1) if m.hero else flat(script), at=(0, 0, FACE + (0.15 if m.hero else 0.39))), "markmakerscript", shade="point")


# -- Front -----------------------------------------------------------------


def front_controls(m):
    z = FRONT - 0.15

    # Lever that frees the film for rewinding
    x, y = -36.03, 52.83
    arm = slot2d(4.05, 8.6, 0.55, at=(x + 0.08, 55.2)).union(sg.Point(x, y).buffer(2.8, 32))
    m.mesh(place(slab(arm, 1.35, edge=0.22, steps=3), at=(0, 0, z + 0.2)), "control")
    m.mesh(place(slab(disc2d(3.1, (x, y)), 0.3, edge=0.1), at=(0, 0, z)), "black")
    m.mesh(label(disc2d(2.32, (x, y), inner=1.9), (0, 0, z + 1.55), lift=0.01), "void", shade="point")
    m.mesh(place(screw(2.02, height=0.32, turn=105, dome=0.25, width=0.125), at=(x, y, z + 1.55)), "control", shade="point")
    m.turn([(1.52, 0), (1.52, 0.85), (1.35, 1.05), (0, 1.1)], "control", at=(x, 57.4, z + 1.55), bevel=0.1, marks=0.6)
    r = brush([(-0.58, -0.91), (-0.58, 0.91), (0.08, 0.91), (0.44, 0.82), (0.58, 0.48), (0.44, 0.14), (0.08, 0.03), (-0.58, 0.03)], 0.25, smooth=False).union(brush([(0.0, 0.03), (0.58, -0.91)], 0.25))
    m.mesh(label(r, (-29.15, 55.8, FRONT)), "ink", shade="point")

    # Lens release in its guard
    x, y = -20.87, 33.45
    m.turn([(5.45, -0.2), (5.45, 1.05), (5.2, 1.4), (4.9, 1.55), (4.35, 1.5), (4.1, 1.15), (4.05, 0.0)], "control", at=(x, y, z), bevel=0.15)
    m.turn([(4.06, 0.3), (0, 0.3)], "void", at=(x, y, z), bevel=0)
    m.turn([(3.9, 0.2), (3.9, 1.0), (3.75, 1.15), (3.45, 1.15), (3.4, 0.7)], "button", at=(x, y, z), bevel=0.06, marks=0.3)
    m.turn([(3.3, 0.4), (3.3, 2.25), (2.87, 2.72), (0, 2.75)], "button", at=(x, y, z), bevel=0.08, marks=0.35)
    m.mesh(place(slab(disc2d(1.5), 0.1, edge=0.05), at=(x, y, z + 2.7)), "reddot", shade="point")

    # Battery cover with a disc of the covering. The plating has gone from the tips of its knurl
    x, y = -33.2, 23.5
    m.turn([(8.75, -0.3), (8.75, 1.75), (8.4, 2.05)], "control", at=(x, y, z), bevel=0, teeth=(112, 0.34, -1, 3, "v"), marks=0)
    m.turn([(8.42, 1.6), (8.42, 2.05), (7.1, 2.05), (6.3, 2.14), (5.72, 2.27), (5.64, 2.27), (5.48, 2.14)], "control", at=(x, y, z), bevel=0.04, marks=0)
    m.mesh(place(flat(disc2d(5.5), print=False), at=(x, y, z + 2.17)), "skin")
    if m.hero:
        m.mesh(place(worn([(8.77, 0.9), (8.77, 1.76), (8.42, 2.07)], 112, 0.3), at=(x, y, z)), "nickel", shade="point")

    # Lever that shows the frame lines, where the 50 mm lens puts it
    x, y = 41.6, 33.5
    m.turn([(5.3, 0), (5.3, 0.4), (5.05, 0.65)], "control", at=(x, y, z), bevel=0.12)
    lean = lambda s: shapely.affinity.translate(shapely.affinity.rotate(s, -15.5, origin=(0, 0)), x, y)
    arm = sg.Point(0, 0).buffer(3.8, 32).union(sg.box(-3.55, 0, 2.6, 16.5).buffer(-0.7).buffer(0.7, 8))
    pocket = slot2d(5.3, 9.8, 0.75, (-0.47, 11.05))
    m.mesh(place(slab(lean(arm.difference(pocket)), 1.5, edge=0.25, steps=3), at=(0, 0, z + 0.65)), "control")
    m.mesh(place(flat(lean(pocket.buffer(0.1)), print=False), at=(0, 0, z + 1.6)), "void", shade="point")
    pad = slot2d(5.08, 9.58, 0.65, (-0.47, 11.05))
    m.mesh(place(slab(lean(pad), 0.75, edge=0.22, steps=2), at=(0, 0, z + 1.55)), "control", shade="point")
    # A rectangle pressed into the pad
    m.mesh(label(lean(slot2d(3.1, 6.7, 0.25, (-0.47, 10.9)).difference(slot2d(2.72, 6.34, 0.2, (-0.4, 10.97)))), (0, 0, z + 2.3), lift=0.012), "black", shade="point")
    m.mesh(label(lean(sg.Point(-0.47, 5.0).buffer(0.42, 12)), (0, 0, z + 2.15)), "void", shade="point")
    m.turn([(4.25, 0.6), (4.25, 3.3), (4.05, 3.52), (0, 3.55)], "control", at=(x, y, z), bevel=0.08, marks=0.4)


def worn(profile, count, half):
    """Bright strips along the tips of a knurl, half as wide as the given angle in degrees to each side."""
    turn = np.radians(np.arange(count) * 360 / count)
    corner = lambda q, side: np.stack([q[0] * np.cos(turn + side), q[0] * np.sin(turn + side), np.full(count, float(q[1]))], 1)
    h = math.radians(half)
    quads = np.concatenate([np.stack([corner(a, -h), corner(a, h), corner(b, h), corner(b, -h)], 1) for a, b in zip(profile, profile[1:])])
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    return _soften(quads, normal / np.linalg.norm(normal, axis=1)[:, None], 20)


# -- Top -------------------------------------------------------------------


def winding(m):
    # Frame counter in its dished ring
    x, z = -58.75, 4.75
    m.turn([(6.05, 0), (6.05, 0.55), (5.8, 0.75), (5.5, 0.72), (3.85, 0.42), (3.7, 0.2)], "gloss", at=(x, DECK, z), axis="y", bevel=0.08)
    m.mesh(place(flat(disc2d(3.8), print=False), at=(x, DECK + 0.12, z), axis="y"), "counter")
    if m.hero:
        window = sg.Point(0, 0).buffer(3.72, 32)
        on = lambda shape: m.mesh(label(shapely.affinity.translate(shape, 0, -8.1).intersection(window), (x, DECK + 0.13, z), "y"), "inkblack", shade="point")
        # The figures sit on a disc whose middle lies further back
        on(disc2d(10.0, inner=9.75, segments=64))
        on(ticks(9, 8.75, 9.8, 0.2, start=65, sweep=50, skip=(4,)))
        on(sg.box(-0.13, 8.3, 0.13, 9.8))
        for text, a in (("0", 91), ("40", 65)):
            on(shapely.affinity.rotate(shapely.affinity.translate(cut(text, 1.75, 0.24, width=0.85), 0, 7.2), a - 90, origin=(0, 0)))
        on(brush([(-0.42, 11.3), (0, 10.35), (0.1, 11.3)], 0.16, smooth=False))

    # Wind lever: a blade that turns with the hub, and a hinged tip of plastic over its end
    x, z = -44.0, 4.8
    m.turn([(8.4, 0), (8.4, 1.3), (8.2, 1.5), (7.5, 1.5)], "gloss", at=(x, DECK, z), axis="y", bevel=0.1)
    m.turn([(7.6, 1.4), (7.6, 1.9)], "void", at=(x, DECK, z), axis="y", bevel=0)
    blade = sg.Polygon([(-36.1, 4.3), (-32.65, -6.9), (-30.0, -16.05), (-33.2, -15.95), (-35.2, -15.3), (-37.1, -13.8), (-49.0, -2.8), (-51, 2)])
    blade = blade.union(sg.Point(x, z).buffer(8.05, 48)).buffer(0.4, 8).buffer(-0.4, 8)
    m.mesh(place(slab(blade, 1.55, edge=0.2, steps=3), at=(0, 73.78, 0), matrix=UP), "door")
    lever_tip(m)
    if m.hero:
        # A screw of the top plate below the lever
        m.mesh(place(flat(disc2d(1.5, inner=1.36), print=False), at=(-32.6, DECK + 0.012, -13.4), axis="y"), "void", shade="point")
        m.mesh(place(screw(1.36, height=0.03, turn=8, width=0.3), at=(-32.6, DECK, -13.4), axis="y"), "plate", shade="point")
    m.turn([(7.8, 3.3), (7.8, 4.0), (7.9, 4.2), (7.9, 4.6), (7.65, 4.85), (7.35, 4.85), (6.3, 4.1), (4.4, 2.95), (3.9, 2.85), (3.8, 2.4)], "gloss", at=(x, DECK, z), axis="y", bevel=0.14, marks=0.4)
    m.turn([(3.67, 2.4), (3.67, 5.65), (3.4, 5.97), (1.7, 5.97), (1.45, 5.7)], "button", at=(x, DECK, z), axis="y", bevel=0.1, marks=0.6)
    thread = [(1.45 if i % 2 else 1.2, 5.7 - i * 0.3) for i in range(9)]
    m.turn([*thread, (1.2, 3.0), (0, 3.0)], "nickel", at=(x, DECK, z), axis="y", bevel=0, segments=32)


def lever_tip(m):
    """The hinged tip: a wedge of black plastic whose top leans toward the back. The blade runs through it and shows along its rear face."""
    corners = [(-31.45, -6.4), (-29.6, -16.2), (-9.5, -17.65), (-10.15, -12.6)]
    solid = plan(sg.Polygon(corners), 72.15, 80)
    lean = Plane(origin=(-20, 76.973, -12), x_dir=(1, -0.0117, 0), z_dir=(0.0117, 1, -0.065))
    solid -= lean * Pos(0, 0, 10) * Box(60, 60, 20)
    # Beside the hub it rides on the blade
    solid -= block(-40, -27, 70, 73.7, -20, 0)
    solid = soft(solid, [e for e in solid.edges() if e.bounding_box().max.Y - e.bounding_box().min.Y > 2.4], 0.45)
    solid = soft(solid, [e for e in solid.edges() if e.bounding_box().min.Y > 75 and e.length > 15 and e.center().Z > -13], 0.8)
    solid = soft(solid, [e for e in solid.edges() if e.bounding_box().min.Y > 75.5 and e.length > 3.5 and e.center().Z < -10], 0.32)
    solid -= plan(along(-14.7, -34, -3, 3.35), 73.7, 75.42) + plan(along(-13.6, -40, -3, 4.6), 72, 73.02)
    m.add(solid, "tip")
    m.mesh(place(slab(along(-14.95, -30.8, 0.06, 0.6), 1.55, edge=0.1), at=(0, 73.78, 0), matrix=UP), "door", shade="point")
    m.mesh(place(slab(along(-13.8, -27.0, 0.12, 1.5), 0.62, edge=0.08), at=(0, 73.05, 0), matrix=UP), "tip", shade="point")


def along(x0, x1, inside, reach):
    """A strip along the rear face of the lever's tip, from that far inside it toward the front."""
    edge = lambda x: -16.2 + (x + 29.6) / 20.1 * -1.45 + inside
    return sg.Polygon([(x0, edge(x0)), (x0, edge(x0) + reach), (x1, edge(x1) + reach), (x1, edge(x1))])


def speeds(m):
    x, z = -17.9, 0.65
    m.turn([(8.1, 0), (8.1, 0.6)], "void", at=(x, DECK, z), axis="y", bevel=0)
    m.turn([(8.0, 0.45), (8.8, 0.45), (8.8, 4.62), (8.3, 5.1), (7.9, 5.1)], "control", at=(x, DECK, z), axis="y", bevel=0, marks=0, teeth=(42, 0.75, 0.0, 5.6, "v"))
    at, hole = TOP, (-18.95, -3.25)
    face = disc2d(8.02, (x, z), segments=84 if m.hero else 20).difference(disc2d(1.45, hole, segments=24 if m.hero else 8))
    m.mesh(place(flat(face, print=False), at=(0, at, 0), matrix=UP), "control")
    for i, text in enumerate(("30", "60", "125", "250", "500", "1000", "B", "1", "2", "4", "8", "15")):
        # Read from the rim to the middle. Angles run from the front toward the rewind side
        a = math.radians(i * 30)
        shape = cut(text, 1.85, 0.34, ROUND, width=0.92, gap=0.16, align="left")
        m.mesh(label(shape, (x + 7.55 * math.sin(a), at, z + 7.55 * math.cos(a)), "y", turn=i * 30 - 90), "inkflash" if text == "B" else "ink", shade="point")
    # The flash arrow between 30 and 60
    flash = brush([(0, 0), (1.25, 0.32), (1.05, -0.28), (2.2, 0.05)], 0.33, smooth=False).union(sg.Polygon([(1.95, -0.45), (2.95, 0.12), (1.9, 0.55)]).buffer(0.05))
    a = math.radians(17.0)
    m.mesh(label(flash, (x + 4.75 * math.sin(a), at, z + 4.75 * math.cos(a)), "y", turn=17.0 + 90), "inkflash", shade="point")
    m.turn([(1.45, 0.0), (1.45, -0.9), (0, -0.9)], "void", at=(hole[0], at, hole[1]), axis="y", bevel=0, segments=24)
    m.mesh(place(screw(1.3, height=0.25, cross=True, turn=20, width=0.3), at=(hole[0], at - 0.75, hole[1]), axis="y"), "gloss", shade="point")
    # Maker's line behind the finder, read from behind
    for text, x0, x1 in (("ERNST", 53.8, 46.6), ("LEITZ", 45.3, 39.1), ("WETZLAR", 37.8, 26.5), ("GMBH", 25.4, 19.0)):
        word = engraved(text, 1.62, 0.22, spacing=0.26)
        a, _, b, _ = word.bounds
        m.mesh(label(shapely.affinity.scale(word, (x0 - x1) / (b - a), 1.0, origin=(0, 0)), ((x0 + x1) / 2, TOP, -11.7), "y"), "inkmakertop", shade="point")


def shoe(m):
    """Accessory shoe, all black, with one silver contact in an insulated plate."""
    end = -16.3
    plate = sg.box(-1.4, -15.0, 4.6, -7.0).union(sg.Point(1.85, -6.95).buffer(3.85, 32))
    # The plate leaves a gap on the side of the finder
    gap = plate.buffer(0.1, 4).union(shapely.affinity.translate(plate, 0.5, 0)).union(sg.box(-1.5, end - 1, 5.1, -14)).simplify(0.02 if m.hero else 0.3)
    floor = plan(sg.box(-8.5, end, 9.6, 1.7).difference(gap), DECK, 73.97)
    floor = soft(floor, [e for e in edges_at(floor, 73.97) if e.bounding_box().max.Z < end + 0.05], 0.85)
    m.add(floor, "door")
    m.mesh(place(flat(gap.buffer(0.1), print=False), at=(0, 72.7, 0), matrix=UP), "void", shade="point")
    insert = plan(sg.box(-1.4, end, 4.6, -7.0).union(sg.Point(1.85, -6.95).buffer(3.85, 32 if m.hero else 4)), 72.1, 74.02)
    # Its rear end slopes down
    insert -= Plane(origin=(1.6, 74.02, -15.0), x_dir=(1, 0, 0), z_dir=(0, 0.62, -0.785)) * Pos(0, 0, 3) * Box(12, 12, 6)
    m.add(insert, "insert")
    keyhole = sg.Point(1.85, -7.15).buffer(2.0, 24).union(slot2d(2.55, 3.6, 0.45, (1.75, -9.0)))
    m.mesh(place(slab(keyhole, 0.3, edge=0.08), at=(0, 73.84, 0), matrix=UP), "nickel")

    # Rails, bent from sheet. Their outer walls lean out a little toward the floor
    near = [(8.35, 76.02), (8.35, 76.72), (11.6, 76.72), (11.85, 76.45), (12.3, DECK), (11.65, DECK), (11.2, 76.02)]
    far = [(-4.35, 76.02), (-4.35, 76.72), (-7.7, 76.72), (-7.95, 76.45), (-8.25, DECK), (-7.6, DECK), (-7.3, 76.02)]
    cut_corner = plan(sg.Polygon([(8.0, 0.77), (12.6, -3.44), (12.6, -14.7), (8.0, -14.7)]), 71, 78)
    for shape, limit in ((near, cut_corner), (far, block(-9, -4, 71, 78, -14.7, 0.5))):
        rail = face_on(sg.Polygon(shape), -15, 1) & limit
        rail = soft(rail, [e for e in rail.edges() if e.bounding_box().min.Y > 75.9 and e.length < 1], 0.3)
        rail = soft(rail, edges_at(rail, 76.72), 0.16)
        m.add(rail, "door")
    m.mesh(place(flat(sg.box(-7.65, 0.0, -4.5, 0.2), print=False), at=(0, 76.73, 0), matrix=UP), "button", shade="point")
    # Bowed springs under them press on the foot of a flash
    for x0, x1 in ((-7.4, -5.1), (8.45, 11.4)):
        z = np.linspace(-1.0, -14.5, 15)
        spring = np.array([[(x0, 74.05 + 1.0 * max(0, 1 - ((q + 6.5) / 6.0) ** 2), q) for q in z], [(x1, 74.05 + 1.0 * max(0, 1 - ((q + 6.5) / 6.0) ** 2), q) for q in z]])
        m.mesh(sheet(spring, up=(0, 1.0, 0)), "black", shade="point")
    # Stop at the front
    m.add(block(0.95, 2.65, 73.9, 75.4, 0.9, 2.0), "gloss")
    notch = sg.Polygon([(0.6, 0.5), (2.65, 0.5), (1.9, -1.6)]).union(sg.Polygon([(2.95, 0.5), (3.25, 0.5), (2.95, -1.9), (2.65, -1.9)]))
    m.mesh(place(flat(notch, print=False), at=(0, 73.985, 0), matrix=UP), "void", shade="point")
    # Serial number, cut into the rail and left black
    number = cut("1682403", 1.6, 0.25, width=1.0, gap=0.42)
    m.mesh(label(number, (10.05, 76.72, -8.1), "y", turn=90), "inkmodelserial", shade="point")


def rewind(m):
    """The folding crank. Its disc leans outward, with the arm laid in a slot from front to back."""
    a = math.radians(31.85)
    out, up = np.array([math.cos(a), -math.sin(a), 0]), np.array([math.sin(a), math.cos(a), 0])
    # x of the disc runs down the slope, y toward the back, z along its axis
    lie = np.column_stack([out, [0, 0, -1.0], up])
    foot = np.array([62.77, 71.31, 0.8])
    where = Location(Plane(origin=tuple(foot), x_dir=tuple(out), z_dir=tuple(up)))
    r, side, high = 8.9, 5.4, 5.89

    outline = Polyline((0, 0), (r, 0), (r, side), (r - 1.17, high), (0, high), close=True)
    disc = revolve(Plane.XZ * make_face(outline), axis=Axis.Z)
    disc = soft(disc, [e for e in disc.edges() if e.center().Z > side - 0.1], 0.14)
    slot = Pos(0, 0, high) * Box(4.3, 40, 3.8)
    mouth = Pos(0, 8.0, high - 2.4) * Box(4.3, 9.0, 8)
    m.add(where * (disc - slot - mouth), "control")
    # Arm, flush with the disc, hinged at the front, with the knob folded in at the back
    m.mesh(place(slab(slot2d(4.18, 14.5, 0.3, (0, 0.25)), 1.5, edge=0.1, steps=2), at=foot + up * (high - 1.52), matrix=lie), "control")
    hinge = lathe([(0, -2.08), (1.0, -2.08), (1.0, 2.08), (0, 2.08)], segments=32, bevel=0.1)
    m.mesh(place(hinge, at=foot + up * (high - 1.05) + np.array([0, 0, 1.0]) * 7.9, matrix=np.column_stack([up, [0, 0, 1.0], out])), "inner", shade="point")
    if m.hero:
        knob = foot + up * 0.2 - np.array([0, 0, 1.0]) * 6.6
        m.mesh(place(lathe([(2.05, 0.0), (2.05, 2.5), (1.85, 2.7)], bevel=0, segments=60, teeth=(20, 0.3, -1, 3.5, "round")), at=knob, matrix=lie), "gloss", shade="point")
        m.mesh(place(lathe([(1.9, 2.4), (1.9, 3.6), (1.6, 4.1), (0.9, 4.3), (0, 4.3)], bevel=0.2, segments=32), at=knob, matrix=lie), "gloss", shade="point")
    m.mesh(place(lathe([(7.4, -2.6), (7.4, 0.2)], bevel=0), at=foot, matrix=lie), "black")


# -- Back ------------------------------------------------------------------


def back(m):
    z, mid = BACK, -0.2
    # The hinged door: a painted frame around a panel of the covering
    seen = Plane(origin=(mid, 29.72, z + 0.4), x_dir=(-1, 0, 0), z_dir=(0, 0, -1))
    door = extrude(seen * (RectangleRounded(89.2, 45.95, 0.7) - Pos(0, -0.15) * RectangleRounded(78.3, 34.15, 1.3)), amount=1.35)
    outer = [e for e in door.edges() if e.bounding_box().max.Z < z - 0.93]
    rim = lambda e: e.bounding_box().min.Y > 52.3 or e.bounding_box().max.Y < 7.1 or abs(e.center().X - mid) > 44.2
    door = soft(door, [e for e in outer if rim(e)], 0.5)
    m.add(door, "door")
    # A dark joint runs round the panel
    m.add(extrude(seen * (Pos(0, -0.15) * RectangleRounded(77.95, 33.8, 1.15)), amount=1.2), "skin")
    m.mesh(place(flat(sg.box(-46.2, 6.3, 46.2, 53.4), print=False), at=(mid, 0, z - 0.01), axis="-z"), "void")
    for side in (-1, 1):
        m.mesh(place(slab(slot2d(1.9, 46.5, 0.8), 1.2, edge=0.8, steps=4), at=(side * 46.7, 29.8, z + 0.3), axis="-z"), "black")
        m.mesh(label(disc2d(1.75, inner=1.5), (mid + side * 41.7, 49.25, z - 0.95), "-z", lift=0.01), "void", shade="point")
        m.mesh(place(screw(1.55, height=0.1, turn=28 * side, dome=0.22, width=0.16), at=(mid + side * 41.7, 49.25, z - 0.95), axis="-z"), "door", shade="point")
    film_dial(m, -1.0, 29.45, z - 0.72)

    country(m)

    # Eyepiece: a black funnel leads down to the glass, and the finder shows behind it
    x, y = 46.3, 67.3
    m.turn([(8.8, 0), (8.8, 1.95), (8.62, 2.35), (8.2, 2.6), (7.75, 2.66), (7.7, 2.8), (6.42, 2.8)], "black", at=(x, y, z), axis="-z", bevel=0.05, marks=0.5)
    m.turn([(6.42, 2.8), (6.34, 2.76)], "control", at=(x, y, z), axis="-z", bevel=0)
    m.turn([(6.34, 2.76), (6.2, 2.4), (5.9, 1.3), (5.62, 0.6)], "black", at=(x, y, z), axis="-z", bevel=0.05)
    m.mesh(place(lathe([(5.64, 0.62), (5.64, -4.0), (3.2, -4.0), (0, -4.0)], segments=48, bevel=0), at=(x, y, z), axis="-z"), "eye")
    m.mesh(place(flat(slot2d(6.0, 4.4, 0.3), print=False), at=(x - 0.2, y + 0.2, z + 3.9), axis="-z"), "frost")

    # Flash socket
    x, y = 1.7, 65.43
    m.turn([(5.05, 0), (5.05, 0.85), (4.85, 1.08), (3.8, 1.15), (3.8, 0.7)], "control", at=(x, y, z), axis="-z", bevel=0.07)
    m.turn([(5.056, 0.9), (4.93, 1.03)], "button", at=(x, y, z), axis="-z", bevel=0)
    m.turn([(3.75, 0.6), (3.75, 1.2), (3.5, 1.55), (3.0, 1.8), (2.6, 1.8), (2.2, 1.6), (2.0, 1.2), (2.0, -3), (0, -3)], "nickel", at=(x, y, z), axis="-z", bevel=0.08, marks=0.4)
    m.turn([(1.98, 0.6), (1.98, -2.9), (1.3, -2.9)], "void", at=(x, y, z), axis="-z", bevel=0)
    m.turn([(1.42, -2.9), (1.42, 0.05), (1.3, 0.15), (0.95, 0.15), (0.9, 0.0), (0.55, 0.0), (0.45, -0.1), (0.45, -2), (0, -2)], "nickel", at=(x, y, z), axis="-z", bevel=0.04, segments=40)


def country(m):
    """The smooth field in the covering with the country pressed into it. It bends round the end of the body."""
    r, straight = DEPTH / 2 + 0.02, (W - DEPTH) / 2
    bend = lambda px: MID - math.sqrt(r * r - max(0, abs(px) - straight) ** 2)
    rows = np.linspace(14.0, 46.3, 6 if m.hero else 2)
    m.mesh(sheet([[(px, py, bend(px)) for px in np.linspace(-55.6, -51.0, 7 if m.hero else 3)] for py in rows], up=(0, 0, -1.0)), "field", shade="point")
    if not m.hero:
        return
    for text, y0, y1 in (("MADE", 45.0, 37.5), ("IN", 34.6, 31.9), ("GERMANY", 29.8, 15.2)):
        word = engraved(text, 1.95, 0.3, spacing=0.3)
        a, _, b, _ = word.bounds
        word = shapely.affinity.rotate(shapely.affinity.scale(word, (y0 - y1) / (b - a), 1.0, origin=(0, 0)), -90, origin=(0, 0))
        # Mirrored here, because skirt() looks through the camera from the front
        word = shapely.affinity.translate(shapely.affinity.scale(word, -1, 1, origin=(0, 0)), -53.3, (y0 + y1) / 2)
        m.mesh(skirt(word, lift=0.05), "skin", shade="point")


def film_dial(m, x, y, z):
    """Film speed, set to 100 ISO, 21 degrees."""
    top = 2.25

    def on(shape, height=top, zone="inklens"):
        # Drawn as seen from behind, around the middle of the dial
        m.mesh(label(shape, (x, y, z - height), "-z"), zone, shade="point")

    m.turn([(15.05, 0), (15.05, 1.35), (14.25, top), (8.13, top), (8.03, top - 0.35)], "disc", at=(x, y, z), axis="-z", bevel=0.12, marks=0.3)
    m.turn([(8.1, top - 0.35), (7.8, top - 0.35)], "void", at=(x, y, z), axis="-z", bevel=0)
    m.turn([(7.93, top - 0.4), (7.93, top), (6.6, top), (5.4, top), (4.5, top), (4.0, top), (3.98, top - 0.3), (3.6, top - 0.85), (0, top - 0.85)], "disc", at=(x, y, z), axis="-z", bevel=0.06, marks=0.3)
    # Twelve flutes to turn it by
    for i in range(12):
        a = math.radians(i * 30 + 8)
        wedge = sg.Polygon([(1.42, -0.27), (3.72, -0.86), (3.72, 0.86), (1.42, 0.27)])
        m.mesh(place(slab(shapely.affinity.rotate(wedge, i * 30 + 8, origin=(0, 0)), 0.36, edge=0.22, steps=1), at=(x, y, z - top + 0.85), axis="-z"), "disc", shade="point")
    m.turn([(1.4, top - 0.9), (1.4, top - 0.2), (0, top - 0.15)], "disc", at=(x, y, z), axis="-z", bevel=0.05)

    # Ticks, 13.8 degrees for three DIN
    marks = []
    for i in range(-15, 16):
        long = 9.8 if i % 3 == 0 else 8.78
        for start in (90, 270):
            marks.append(shapely.affinity.rotate(sg.LineString([(8.22, 0), (long, 0)]).buffer(0.13, cap_style=2), start + i * 4.6, origin=(0, 0)))
    on(shapely.ops.unary_union(marks))
    for turn in (13.8, 193.8):
        arrow = sg.Polygon([(-0.98, 5.35), (0.98, 5.35), (0, 7.15)])
        on(shapely.affinity.rotate(arrow.buffer(0.1).difference(arrow.buffer(-0.2)), turn, origin=(0, 0)))
    speeds = [("9", 10.05, 33.9), ("12", 8.65, 36.6), ("15", 6.65, 38.65), ("18", 4.4, 40.2), ("21", 2.1, 41.2), ("24", -0.5, 41.6), ("27", -3.3, 41.2), ("30", -5.7, 40.3), ("33", -8.3, 38.65), ("36", -10.3, 36.4), ("39", -11.7, 34.05)]
    for text, px, py in speeds:
        # Centres are of the figures with their small ring
        word = cut(text, 1.75, 0.23, width=0.68, gap=0.13)
        a, _, b, _ = word.bounds
        ring = sg.Point(b + 0.42, 0.62).buffer(0.31, 8).difference(sg.Point(b + 0.42, 0.62).buffer(0.13, 6))
        both = word.union(ring)
        a, low, b, high = both.bounds
        on(shapely.affinity.translate(both, -(px - x) - (a + b) / 2, py - y - (low + high) / 2))
    for text, px, py in [("6400", 10.35, 25.0), ("3200", 9.2, 22.55), ("1600", 7.4, 20.3), ("800", 4.4, 18.85), ("400", 1.4, 17.8), ("200", -1.5, 17.4), ("100", -4.15, 17.85), ("50", -6.5, 18.7), ("25", -8.7, 20.35), ("12", -10.5, 22.3), ("6", -11.55, 24.6)]:
        on(shapely.affinity.translate(cut(text, 1.75, 0.23, width=0.68, gap=0.13), -(px - x), py - y))
    iso = shapely.ops.unary_union(
        [
            brush([(-1.88, -0.92), (-1.88, 0.92)], 0.2, smooth=False),
            brush([(-0.1, 0.55), (-0.22, 0.86), (-0.6, 0.93), (-1.0, 0.86), (-1.18, 0.55), (-1.05, 0.2), (-0.62, 0.03), (-0.2, -0.12), (-0.04, -0.48), (-0.2, -0.84), (-0.62, -0.93), (-1.05, -0.84), (-1.22, -0.5)], 0.2),
            slot2d(1.75, 2.05, 0.62, at=(1.2, 0)).difference(slot2d(1.35, 1.65, 0.45, at=(1.2, 0))),
        ]
    )
    for px in (10.5, -11.9):
        on(shapely.affinity.translate(iso, -(px - x), 29.35 - y))


# -- Base plate ------------------------------------------------------------


def underneath(m):
    """The key that locks the base plate, below the film, and the tripod socket at the other end."""
    thread = [(3.0 if i % 2 else 3.35, -1.3 - i * 0.42) for i in range(15 if m.hero else 1)]
    m.turn([(4.55, -0.9), (4.4, 0.02), (4.25, -0.05), (3.9, -1.0), *thread, (3.0, -7.6), (0, -7.6)], "foot", at=(SOCKET[0], 0, SOCKET[1]), axis="-y", bevel=0, segments=48)

    x, z = KEY
    # The dished floor of the well
    m.turn([(10.6, -2.0), (9.0, -2.9), (0, -3.3)], "control", at=(x, 0, z), axis="-y", bevel=0)
    m.turn([(6.68, -2.6), (6.68, -0.2), (6.5, 0.0), (0, 0.0)], "control", at=(x, 0, z), axis="-y", bevel=0.05, marks=0.4)
    r = 9.05
    arc = lambda a0, a1, radius: [(radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 24)]
    handle = sg.Polygon([*arc(10, -61.5, r), (4.3, -9.1), (-4.8, -9.1), (-7.4, -7.7), (-9.6, -5.6), (-10.6, -4.0), (-10.65, -2.3), (-9.15, -2.3), (-9.15, 1.2), *arc(170, 370, 6.86)])
    m.mesh(place(slab(handle, 1.5, edge=0.25, steps=3), at=(x, 1.55, z), axis="-y"), "control")


# -- Lens ------------------------------------------------------------------


def ribbed(profile, radius, depth, arcs, pitch, duty=0.6):
    """
    A turned ring with straight grooves cut into parts of it, all the way through its ends. arcs are (from, to)
    in degrees, pitch is the angle from rib to rib. The grooves go no deeper than radius - depth.
    """
    around, sink = [], []
    a = 0.0
    arcs = sorted(arcs)
    for a0, a1 in arcs:
        around += list(np.arange(a, a0 - 1e-6, 3.0)) if a0 > a else []
        sink += [0.0] * (len(around) - len(sink))
        count = max(int(round((a1 - a0) / pitch)), 1)
        step = (a1 - a0) / count
        for i in range(count):
            t = a0 + i * step
            gap = (1 - duty) * step
            around += [t, t + gap * 0.18, t + gap * 0.82, t + gap]
            sink += [0.0, 1.0, 1.0, 0.0]
        a = a1
    rest = list(np.arange(a, 360, 3.0)) + [360.0]
    around += rest
    sink += [0.0] * len(rest)
    around, sink = np.radians(np.array(around)), np.array(sink)
    rings = []
    for r, z in rounded(profile, 0.12):
        rr = np.where(sink > 0, np.minimum(r, radius - depth * sink), r)
        rings.append(np.stack([rr * np.cos(around), rr * np.sin(around), np.full_like(around, z)], 1))
    grid = np.array(rings)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], 32)


def lens(m):
    """Summicron-M 50 mm f/2. Heights are measured from its flange, angles from the index at the top."""
    x, y = LENS

    def turn(profile, zone="barrel", teeth=None, **options):
        teeth = teeth and (*teeth[:2], teeth[2] + MOUNT, teeth[3] + MOUNT, *teeth[4:])
        m.turn([(r, h + MOUNT) for r, h in profile], zone, at=(x, y, 0), teeth=teeth, **options)

    def on(mesh, zone="inklens"):
        m.mesh(place(mesh, at=(x, y, MOUNT)), zone, shade="point")

    def write(items, radius, height, zone="inklens", tall=2.1, stroke=0.3, glyphs=SQUARE, **style):
        for a, text in items:
            on(around(cut(text, tall, stroke, glyphs, **style), radius, height, at_angle=90 + a), zone)

    # Bayonet of the body, then the flange of the lens
    turn([(26.4, -1.0), (26.4, -0.3), (26.15, -0.06), (24.0, -0.05)], "flange", bevel=0.08)
    turn([(25.92, -0.05), (25.92, 0.8), (25.8, 0.9), (25.0, 0.9)], "flange", bevel=0.05)

    # Fixed ring with the scale for depth of field, ribbed at both sides
    fixed = [(25.0, 0.95), (25.9, 0.95), (26.05, 1.1), (26.05, 9.42), (24.56, 9.7), (24.5, 9.3), (24.5, 7.0)]
    if m.hero:
        mesh = ribbed(fixed, 26.05, 0.42, [(163.6, 230.2), (315.5, 360.0), (0.0, 17.3)], 3.0, duty=0.65)
        m.mesh(place(mesh, at=(x, y, MOUNT)), "barrel", shade="point", turned=(np.array([x, y, 0.0]), np.array([0, 0, 1.0]), 0.3))
    else:
        turn(fixed)
    write([(-27.0, "16"), (-19.1, "11"), (-12.9, "8"), (-7.0, "4"), (0, "2"), (7.0, "4"), (12.9, "8"), (19.3, "11"), (27.1, "16")], 26.05, 6.05)
    write([(-43.9, "50")], 26.05, 6.87, "inkflash", tall=3.4, stroke=0.34, gap=1.0)
    k = 26.05 * math.pi / 180
    fan = [((-24.7, 7.62), (-15.0, 9.4)), ((-17.2, 7.62), (-10.3, 9.4)), ((-11.0, 7.62), (-7.0, 9.4)), ((-6.4, 7.62), (-3.7, 9.4))]
    lines = [brush([(s * p[0] * k, p[1] - 8.4), (s * q[0] * k, q[1] - 8.4)], 0.3, smooth=False) for p, q in fan for s in (1, -1)]
    lines += [brush([(s * -2.3 * k, 1.0), (s * -3.85 * k, -0.25), (s * -2.2 * k, -0.78)], 0.3, smooth=False) for s in (1, -1)]
    lines.append(sg.Polygon([(-0.72, -0.42), (0.72, -0.42), (0.08, 1.0), (-0.08, 1.0)]).buffer(0.14))
    on(around(shapely.ops.unary_union(lines).intersection(sg.box(-20, -2, 20, 1.0)), 26.05, 8.4))
    write([(210.0, "E"), (215.4, "3"), (219.75, "9")], 26.05, 3.97, tall=1.95, stroke=0.27)
    made = engraved("LENS MADE IN GERMANY", 1.4, 0.17, spacing=0.36, width=0.95)
    a, _, b, _ = made.bounds
    made = shapely.affinity.translate(shapely.affinity.scale(made, 57.8 * k / (b - a), 1.0, origin=((a + b) / 2, 0)), -(a + b) / 2, 0)
    on(around(made, 26.05, 3.75, at_angle=90 + 169.5), "inkblack")
    a = math.radians(90 + 61.6)
    outward, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    dot = np.array([x, y, MOUNT + 4.05]) + outward * 25.9
    m.mesh(place(lathe([(2.0, 0.17), (1.7, 0.19), (0, 0.19)], segments=36, bevel=0), at=dot, matrix=np.column_stack([side, [0, 0, 1.0], outward])), "void", shade="point")
    m.mesh(place(lathe([(1.68, -0.4), (1.68, 0.35), (1.5, 1.0), (1.0, 1.5), (0.45, 1.72), (0, 1.76)], segments=36, bevel=0.35, smooth=60), at=dot, matrix=np.column_stack([side, [0, 0, 1.0], outward])), "reddot", shade="point")

    # Focusing ring with its tab
    turn([(24.12, 7.2), (24.12, 16.9), (22.42, 17.66), (22.36, 17.2), (22.36, 15.0)], bevel=0.07, marks=0.3)
    turn([(24.55, 8.2), (24.05, 8.2)], "void", bevel=0)
    write([(-97.6, "2.5"), (-79.5, "3"), (-66.9, "3.5"), (-45.2, "5"), (-37.1, "6"), (-21.7, "10"), (-8.5, "25"), (0.1, "∞")], 24.12, 14.77, "inkfeet", stroke=0.3, gap=0.17)
    write([(16.2, "f"), (20.2, "e"), (24.5, "e"), (28.5, "t")], 24.12, 14.77, "inkfeet", stroke=0.27)
    write([(-107.5, "0.7"), (-92.4, "0.8"), (-71.6, "1"), (-58.8, "1.2"), (-46.3, "1.5"), (-34.1, "2"), (-21.9, "3"), (-13.4, "5"), (-6.5, "10"), (0.1, "∞"), (18.6, "m")], 24.12, 12.15, stroke=0.3, gap=0.17)
    on(around(shapely.affinity.rotate(cut("22", 1.25, 0.22, gap=0.2), 90, origin=(0, 0)), 24.12, 12.0, at_angle=90 + 27.0))
    tab(m)

    # Waist, aperture ring and the front tube with its groove
    turn([(21.98, 14.0), (21.98, 22.6)], bevel=0, marks=0.3)
    turn([(21.3, 22.5), (22.95, 22.5), (23.07, 22.62), (23.07, 27.7), (22.4, 27.85)], bevel=0.05, marks=0.2, teeth=(110, 0.62, 21.6, 28.4, "flat"))
    turn([(22.4, 27.6), (22.4, 31.15), (21.56, 31.5), (21.5, 31.2), (21.5, 29.0)], bevel=0.07, marks=0.3)
    write([(-48.9 + 16.4 * i, text) for i, text in enumerate(("2", "2.8", "4", "5.6", "8", "11", "16"))], 22.4, 29.7, tall=2.05, stroke=0.29, glyphs=ROUND, gap=0.2)
    for a in (-60.5, 61.0, 183.0):
        a = math.radians(90 + a)
        outward, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        spot = np.array([x, y, MOUNT + 25.1]) + outward * 22.5
        m.mesh(place(screw(0.8, height=0.25, turn=-35, width=0.25), at=spot, matrix=np.column_stack([side, [0, 0, 1.0], outward])), "gloss", shade="point")
    rim = [(21.13, 29.0), (21.13, 37.05), (20.6, 37.1), (20.6, 37.55), (21.15, 37.62), (20.98, 38.72), (21.19, 38.8), (21.19, 41.85), (21.05, 42.0), (19.85, 42.0), (19.75, 41.3), (19.6, 41.2)]
    turn(rim, bevel=0.05, marks=0.3)
    on(around(disc2d(0.62), 21.13, 33.35), "nickel")
    thread = []
    for i in range(8 if m.hero else 1):
        thread += [(19.62, 41.2 - i * 0.47), (19.3, 40.96 - i * 0.47)]
    turn([*thread, (19.3, 37.4)], "inner", bevel=0, segments=80)
    turn([(19.32, 37.4), (15.5, 37.4), (15.35, 37.3), (15.1, 36.4), (14.7, 36.2)], "inner", bevel=0.03, marks=0.3)

    # Name ring. Every letter stands where it was measured, clockwise from the top
    name = [(-58.35, "S"), (-49.65, "U"), (-39.75, "M"), (-30.35, "M"), (-22.45, "I"), (-15.05, "C"), (-6.75, "R"), (2.05, "O"), (10.3, "N"), (19.4, "-"), (29.5, "M"), (-138.4, "L"), (-129.7, "E"), (-123.1, "I"), (-116.0, "T"), (-107.3, "Z")]
    for zone, items in (("inkmakerlens", name), ("inklens", [(44.3, "1"), (50.2, ":"), (56.4, "2"), (63.5, "/"), (71.15, "5"), (78.25, "0")]), ("inkmakerlens", zip((128.5, 135.6, 142.5, 150.0, 157.0, 164.3, 171.4), "3274608"))):
        for a, ch in items:
            on(ring_text(engraved(ch, 1.82, 0.27, width=0.98), 17.75, 37.4, at_angle=90 - a), zone)
    for a in (-9.2, 170.8):
        notch = shapely.affinity.rotate(sg.box(15.2, -0.55, 17.5, 0.55), a, origin=(0, 0))
        m.mesh(label(notch, (x, y, MOUNT + 37.4)), "void", shade="point")
    m.lens(Glass(at=(x, y, MOUNT + 36.3), radius=14.75, bulge=2.5, depth=32, iris=10.8, blades=8, coats=("#7c5340", "#744631", "#96664f"), strength=0.9))


def tab(m):
    """Finger rest of the focusing ring: a curved plate with two horns and a scoop between them."""
    x, y = LENS
    middle = 90 + 125.8
    half = [(23.7, 48.2), (24.4, 48.2), (25.3, 47.3), (25.95, 45.6), (26.0, 43.0), (26.0, 38.0), (26.0, 33.0), (26.0, 28.0), (26.15, 24.5), (26.7, 22.3), (28.2, 20.0), (30.4, 17.4), (32.0, 16.0), (32.5, 15.2), (32.4, 14.3), (31.4, 13.3), (29.2, 11.2), (27.8, 8.6), (27.0, 5.5), (26.75, 2.6)]
    ring = [*half, (26.7, 0.0), *[(r, -a) for r, a in reversed(half)]]
    inner = [(23.7, a) for a in np.linspace(-44, 44, 24)]
    shape = sg.Polygon([(r * math.cos(math.radians(middle + a)), r * math.sin(math.radians(middle + a))) for r, a in [*ring, *inner]])
    shape = shape.buffer(-0.5, 8).buffer(0.5, 8)
    m.mesh(place(slab(shape, 4.65, edge=0.7, steps=5), at=(x, y, MOUNT + 11.35)), "tip")
