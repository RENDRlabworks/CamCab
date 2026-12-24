"""
Contax T2 (1990), champagne titanium, with its Carl Zeiss Sonnar 2.8/38 run out.

Measured from eight photos of two cameras: a three-quarter view, both sides of the front, the deck,
the base, both sides of the back and a close view of the lens. Their poses were solved together with
the size of the body, so the numbers below are millimetres on the camera.
"""

from scipy.interpolate import PchipInterpolator

import kit
from kit import *
from kit import _outward, _soften
from parts import *

TITANIUM = "aluminium#b7b1b0"
TITANIUM_SHADE = "aluminium#8f8988"
"""The same metal at the bottom of an engraving without paint."""

ZONES = {
    # Titanium plates, and the dials and rings made of it
    "metal": "aluminium#bcb6b3",
    "dial": "aluminium#aeabb1",
    "lens": TITANIUM,
    "polish": "chrome-bright#cbc8c7",
    "screw": "chrome-turned#bab6ae",
    "battery": "aluminium#d2c5c1",
    # Black parts
    "skin": "rubber#0f1014",
    "shell": "gunmetal#3d3c3e",
    "smooth": "plastic-smooth~0.61#0f0b11",
    "black": "matte-black",
    "strip": "chrome-bright#222524",
    "ring": "matte-black#19191c",
    "cone": "matte-black~0.62#0d1213",
    "bubble": "gloss-black#67676c",
    "release": "plastic-smooth#424246",
    "void": "void",
    # Windows
    "window": "window",
    "smoke": "window#3a3a3f",
    "bead": "window-eye#717176",
    "eye": "window-blue#3b3946",
    "haze": "window-eye#5a5a6c",
    "spot": "window-eye#c6d3e2",
    "mask": "window-frame",
    "flash": "flash#a9aaad",
    "lcd": "lcd#53554f",
    "lamp": "lamp-red#4a0d0f",
    # Print. The maker's and the model's names can be left out by the app
    "ink": "ink-black",
    "inkgreen": "ink-green",
    "inkwhite": "ink-white",
    "inkmaker": "ink-black",
    "inkmakerred": "ink-red",
    "inkmakerlens": "ink-white",
    "inkmakerlensred": "ink-red",
    "inkmodel": "ink-red",
    "inkring": "ink-black",
    "inkblind": TITANIUM_SHADE,
    "inkmakerblind": TITANIUM_SHADE,
    "inkmodelblind": TITANIUM_SHADE,
}

FACTORY = "chrome"
SILVER, BLACK = TITANIUM, "black-chrome"
ROLES = {
    "metal": ["metal", "dial"],
    "base": [],
    "ink": ["ink", "inkmaker"],
    "skin": ["skin"],
    "barrel": ["lens"],
    "barrel-ink": ["inkring"],
}

FRONT, BACK, DECK = 16.3, -16.4, 64.44
SEAM, LOW, REAR = 46.61, 5.87, 49.6
"""Heights of the joints: under the cover, above the base plate, and under the cover on the back."""
SLOPE = 59.85
"""Where the walls of the cover turn into the slope."""
JOINT = -29.06
"""Where the grip ends and the front plate begins."""
AXIS = (-8.16, 27.71)
DIAL = (-48.78, -6.8)


def build(m):
    cover(m)
    plates(m)
    corner_block(m)
    black_sides(m)
    grip(m)
    door(m)
    windows(m)
    deck(m)
    front_print(m)
    back(m)
    underneath(m)
    lens(m)


# -- Tools -----------------------------------------------------------------

UP = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
"""Lays something drawn in (x, z) face up. The others are for (x, z) face down, (x, y) facing back, (z, y) facing either end."""
DOWN = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
REARWARD = [[1, 0, 0], [0, 1, 0], [0, 0, -1]]
LEFT = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]
RIGHT = [[0, 0, 1], [0, 1, 0], [1, 0, 0]]


def curve(points):
    """A smooth line through (x, value) points that never overshoots."""
    x, y = np.array(points, float).T
    order = np.argsort(x)
    return PchipInterpolator(x[order], y[order], extrapolate=False)


def corner(cx, cz, r, a0, a1, n=14):
    """A round corner of the body seen from above, as (x, z, way out). Angles run from +x toward +z."""
    a = np.radians(np.linspace(a0, a1, (4 if kit._shelf else n) + 1))
    return [(cx + r * math.cos(t), cz + r * math.sin(t), math.cos(t), math.sin(t)) for t in a]


def front_right(n=14):
    """The corner beside the flash, a little longer than it is wide."""
    x, z, wide, deep = FRONT_RIGHT
    out = []
    for t in np.radians(np.linspace(90, 0, (4 if kit._shelf else n) + 1)):
        way = np.array([math.cos(t) / wide, math.sin(t) / deep])
        way /= np.linalg.norm(way)
        out.append((x + wide * math.cos(t), z + deep * math.sin(t), *way))
    return out


def sweep(path, profile, smooth=32.0):
    """A wall that follows an outline of the body. profile lists (y, distance out of the path) from the bottom up."""
    p = np.array([(o, y) for y, o in profile], float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([d[:, 1], -d[:, 0]], 1)
    limit = math.cos(math.radians(smooth))
    px, pz, nx, nz = np.array(path, float).T
    a = np.arange(len(px) - 1)
    f = np.concatenate([np.stack([a, a + 1, a + len(px)], 1), np.stack([a + 1, a + len(px) + 1, a + len(px)], 1)])
    out = []
    for i in range(len(d)):
        vs, ns = [], []
        for j, k in ((i, i - 1), (i + 1, i + 1)):
            normal = side[i] + side[k] if 0 <= k < len(side) and side[k] @ side[i] > limit else side[i]
            normal = normal / np.linalg.norm(normal)
            o, y = p[j]
            vs.append(np.stack([px + nx * o, np.full_like(px, y), pz + nz * o], 1))
            ns.append(np.stack([nx * normal[0], np.full_like(px, normal[1]), nz * normal[0]], 1))
        out.append(_outward(np.concatenate(vs), np.concatenate(ns), f))
    return merge(out)


def narrow(m):
    """Long narrow surfaces get too little room in the small light map of the rack version."""
    return "atlas" if m.hero else "point"


def dense(path, step=3.0):
    """More stations on the straight parts of an outline."""
    out = [path[0]]
    for a, b in zip(path, path[1:]):
        count = max(int(math.dist(a[:2], b[:2]) / step), 0)
        out += [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / (count + 1)) for i in range(1, count + 1)] + [b]
    return out


def wall(m, path, y0, y1, zone="metal", low=True, high=True, edge=0.07, depth=0.6, foot=None):
    """A wall along an outline of the body, with softened edges where it meets a joint. foot replaces its lower end."""
    e = 0 if kit._shelf else edge
    m.mesh(sweep(dense(path, 9.0) if m.hero else path, [*(foot or [(y0 + e * low, 0)]), (y1 - e * high, 0)]), zone, shade=narrow(m))
    if kit._shelf:
        return
    a, path = np.radians(np.linspace(0, 90, 4)), dense(path)
    if low and not foot:
        m.mesh(sweep(path, [(y0, -depth), *[(y0 + e - e * math.cos(t), -e + e * math.sin(t)) for t in a]]), zone, shade="point")
    if high:
        m.mesh(sweep(path, [*[(y1 - e + e * math.sin(t), -e + e * math.cos(t)) for t in a], (y1, -depth)]), zone, shade="point")


def beside(points, by, closed=True):
    """A line shifted to the right of the way it runs."""
    p = np.asarray(points, float)
    along = np.roll(p, -1, 0) - p
    unit = lambda e: e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
    after = unit(along)
    before = np.roll(after, 1, 0)
    if not closed:
        after[-1], before[0] = before[-1], after[0]
    mid = np.column_stack([after[:, 1], -after[:, 0]]) + np.column_stack([before[:, 1], -before[:, 0]])
    mid /= np.maximum((mid * mid).sum(1, keepdims=True) / 2, 0.35)
    return p + mid * by


def moat(points, profile, closed=True, smooth=40):
    """A strip along a line. profile lists (distance to the right of the line, height) and runs from there to the left."""
    rows = [np.column_stack([beside(points, by, closed), np.full(len(points), z)]) for by, z in profile]
    quads = []
    for a, b in zip(rows, rows[1:]):
        q = np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1)
        quads.append(q if closed else q[:-1])
    quads = np.concatenate(quads)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal[normal[:, 2] < -1e-9] *= -1
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-10
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def lip(edge=0.12, depth=0.6):
    """The profile of the edge of a plate."""
    if kit._shelf:
        return [(0, 0), (0, -depth)]
    return [(edge * (1 - math.sin(t)), -edge * (1 - math.cos(t))) for t in np.radians(np.linspace(0, 90, 4))] + [(0, -depth)]


def ring(shape):
    """The outline of a shape as points, anticlockwise."""
    return np.array(sg.polygon.orient(shape).exterior.coords)[:-1]


def filled(plate):
    """Triangles of a flat plate. A coarse middle keeps them from getting long and thin, which leaves streaks in the baked light."""
    middle = sg.Polygon() if kit._shelf else plate.buffer(-1.6, 2).simplify(0.25)
    pieces = [plate.difference(middle), middle] if middle.area > 4 else [plate]
    corners = np.concatenate([shapely.get_coordinates(shapely.constrained_delaunay_triangles(q)).reshape(-1, 4, 2)[:, :3] for q in pieces])
    points, f = np.unique(np.round(corners.reshape(-1, 2), 7), axis=0, return_inverse=True)
    v = np.column_stack([points, np.zeros(len(points))])
    return _outward(v, np.tile([0.0, 0, 1], (len(v), 1)), f.reshape(-1, 3))


def face(runs, holes=(), edge=0.07, depth=0.6):
    """
    A flat plate, drawn face up: the plate itself and its edges, for lay(). runs go clockwise around it:
    ("lip", points) has a softened edge, ("join", points) goes over into another surface. holes are shapes,
    or (shape, profile) for a mouth of another form.
    """
    e = 0 if kit._shelf else edge
    wide, edges, line = [], [], []
    for kind, points in runs:
        if kind == "lip":
            if not kit._shelf:
                points = shapely.get_coordinates(shapely.segmentize(sg.LineString(points), 3))
            edges.append(moat(points, lip(edge, depth), closed=False, smooth=50))
            line += list(beside(points, e, closed=False))
        else:
            line += [tuple(q) for q in points]
    plate = sg.Polygon(line).buffer(0)
    for hole in holes:
        shape, profile = hole if isinstance(hole, tuple) else (hole, lip(edge, depth))
        points = ring(shape if kit._shelf else shapely.segmentize(shape, 3))
        (wide if profile[0][0] > 0.5 else edges).append(moat(points, profile, smooth=50))
        plate = plate.difference(sg.Polygon(beside(points, profile[0][0])))
    return merge([filled(plate), *wide]), merge(edges)


def lay(m, made, zone, **where):
    """Puts a face in its place. Its narrow edges are too fine for the baked light."""
    plate, edges = made
    m.mesh(place(plate, **where), zone)
    if not kit._shelf:
        m.mesh(place(edges, **where), zone, shade="point")


def sheet(points, away=(0, 30, 0), drop=0):
    """A smooth surface through a grid of points, [row][column]. drop leaves out rows at both ends, used for the slope there only."""
    p = np.asarray(points, float)
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    if ((p - np.asarray(away, float)) * n).sum() < 0:
        n = -n
    if drop:
        p, n = p[drop:-drop], n[drop:-drop]
    rows, columns = p.shape[:2]
    a = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    f = np.concatenate([np.stack([a, a + 1, a + columns + 1], 1), np.stack([a, a + columns + 1, a + columns], 1)])
    return _outward(p.reshape(-1, 3), n.reshape(-1, 3), f)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def rounded_box(x0, x1, y0, y1, left, right):
    """A rectangle with one radius for the two corners on the left and one for those on the right."""
    points = []
    for cx, cy, r, a in ((x1 - right, y1 - right, right, 0), (x0 + left, y1 - left, left, 90), (x0 + left, y0 + left, left, 180), (x1 - right, y0 + right, right, 270)):
        points += [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.radians(np.linspace(a, a + 90, 4 if r < 1 else 6 if r < 3 else 13))]
    clean = [p for p, q in zip(points, points[1:] + points[:1]) if math.dist(p, q) > 0.01]
    return sg.Polygon(clean)


def stadium(x0, x1, y0, y1):
    r = min(x1 - x0, y1 - y0) / 2
    return rounded_box(x0, x1, y0, y1, r, r)


# -- Titanium --------------------------------------------------------------

FRONT_LEFT, FRONT_RIGHT, REAR_RIGHT = (-50.75, 8.1, 8.2), (53.2, 9.2, 5.8, 7.1), (51.0, -8.8, 7.6)
"""Corners of the body from above: middle x, z and radius, two radii for the one that is not round."""

FRONT_LOW = curve([(-60, SLOPE), (-32.5, SLOPE), (-29.5, 60.1), (-27, 60.9), (-25, 62.1), (-23.5, 63.0), (-21.5, 63.6), (-19.5, 63.88), (-17, 63.95), (26, 63.95), (28.5, 63.6), (31, 63.0), (33.2, 61.5), (35, 60.5), (37, 60.0), (40, SLOPE), (60, SLOPE)])
FRONT_HIGH = curve([(-60, 12.2), (-52, 12.2), (-45, 12.45), (-31.5, 12.6), (-28.1, 13.25), (-24.5, 14.3), (-20, 15.4), (-16, 15.85), (-10, 15.95), (20, 15.95), (28.5, 15.85), (30, 15.6), (32, 15.1), (34, 14.2), (36, 13.4), (38, 13.05), (44, 12.95), (60, 12.9)])
REAR_LOW = curve([(60, SLOPE), (32, SLOPE), (30, 59.96), (28, 60.6), (26, 61.8), (24, 63.0), (22.7, 63.7), (20, 63.95), (-8, 63.95), (-10.7, 63.7), (-12.9, 62.5), (-15, 61.1), (-17.1, 60.2), (-18.6, 59.96), (-21, SLOPE), (-40, SLOPE)])
REAR_HIGH = curve([(60, -14.2), (48, -14.2), (30, -14.3), (28, -14.45), (26, -14.8), (24, -15.3), (22, -15.75), (18, -16.05), (-10, -16.05), (-12, -15.85), (-14.5, -15.35), (-17, -14.95), (-20, -14.65), (-40, -14.65)])
"""The slope between walls and deck: height of its lower edge and depth of its upper one, over x. It fades out beside the windows."""


def slope(m):
    """Lower and upper edge of the slope all round the cover, and the way in from there. Marks say where the flat walls begin and end."""
    few = not m.hero
    low, high, inward, at = [], [], [], {}

    def add(a, b, way):
        low.append(a), high.append(b), inward.append((way[0], 0, way[1]))

    cx, cz, r = FRONT_LEFT
    for z in (2.4, 5.0):
        add((cx - r, SLOPE, z), (-56.46, DECK, z), (1, 0))
    for x, z, nx, nz in corner(cx, cz, r, 180, 90):
        a = math.atan2(nz, nx)
        add((x, SLOPE, z), (-52.1 + 4.36 * math.cos(a), DECK, 7.84 + 4.36 * math.sin(a)), (-nx, -nz))
    at["front"] = len(low) - 1
    xs = np.concatenate([np.linspace(cx, -33, 3 if few else 7), np.linspace(-33, -16, 9 if few else 40), np.linspace(-16, 25, 5), np.linspace(25, 41, 8 if few else 36), np.linspace(41, FRONT_RIGHT[0], 2 if few else 6)])
    for x in np.unique(np.round(xs, 4))[1:-1]:
        shift = -1.35 * float(ease((-43 - x) / 7.75)) - 1.4 * float(ease((x - 44) / 9.2))
        add((x, float(FRONT_LOW(x)), FRONT), (x + shift, DECK, float(FRONT_HIGH(x + shift))), (0, -1))
    at["front end"] = len(low)
    corners = front_right()
    for i, (x, z, nx, nz) in enumerate(corners):
        a = math.radians(90 - 90 * i / (len(corners) - 1))
        add((x, SLOPE, z), (51.8 + 5.2 * math.cos(a), DECK, 7.4 + 5.5 * math.sin(a)), (-nx, -nz))
    cx, cz, r = REAR_RIGHT
    add((58.85, SLOPE, 1.0), (57.0, DECK, 1.0), (-1, 0))
    for x, z, nx, nz in corner(cx, cz, r, 0, -90):
        a = math.atan2(nz, nx)
        add((x, SLOPE, z), (48.8 + 8.2 * math.cos(a), DECK, -6.0 + 8.2 * math.sin(a)), (-nx, -nz))
    at["rear"] = len(low) - 1
    xs = np.concatenate([np.linspace(cx, 33, 3 if few else 7), np.linspace(33, 19, 7 if few else 32), np.linspace(19, -8, 5), np.linspace(-8, -22, 8 if few else 34), np.linspace(-22, -38.25, 2 if few else 4)])
    for x in np.unique(np.round(xs, 4))[::-1][1:]:
        shift = -2.2 * float(ease((x - 38) / 13))
        add((x, float(REAR_LOW(x)), BACK), (x + shift, DECK, float(REAR_HIGH(x + shift))), (0, 1))
    return np.array(low), np.array(high), np.array(inward, float), at


BLOCK_EDGE = [(-38.25, -14.1), (-38.3, -7.0), (-38.6, -5.1), (-39.4, -3.3), (-40.6, -1.5), (-42.5, 0.5), (-44.86, 2.3), (-47.0, 3.3), (-49.0, 3.7), (-50.9, 3.5), (-53.07, 2.9), (-54.7, 2.45), (-55.91, 2.4)]
"""Where the deck ends around the focus dial, from above."""

STRIP = rounded_box(-24.73, 14.13, 48.6, 61.73, 6.5, 1.6)
FINDER = rounded_box(-3.23, 13.5, 49.27, 60.93, 0.9, 0.9)
SENSOR = rounded_box(17.2, 31.27, 48.6, 61.53, 1.4, 6.4)
FLASH = rounded_box(36.2, 53.1, 48.17, 57.0, 0.6, 0.6)
LAMP = (32.56, 50.05)
EYEPIECE = rounded_box(0.46, 10.36, 51.27, 58.8, 1.6, 1.6)
RELEASE = stadium(-40.2, -28.1, 3.32, 10.75)
TIMER = stadium(-33.33, -29.0, -9.33, -3.0)
COUNTER = stadium(40.9, 50.95, 5.75, 9.95)
SHIFT = (45.9, -5.06)
COVER_SCREW = (-18.9, 54.4)


def dish(wide, deep, rim, depth):
    """The profile of a hollow around a button, with an upright rim at its foot."""
    if kit._shelf:
        return [(wide, 0), (0, -deep), (-rim, -deep), (-rim, -depth)]
    hollow = [(wide * (1 - t), -deep * float(ease(t))) for t in np.linspace(0, 1, 8)]
    return [*hollow, (-0.06, -deep + 0.1), (-0.14, -deep + 0.14), (-rim + 0.1, -deep + 0.14), (-rim, -deep + 0.04), (-rim, -depth)]


def cover(m):
    low, high, inward, at = slope(m)
    length = np.linalg.norm(high - low, axis=1, keepdims=True)
    up = (high - low) / length
    cut = np.minimum(0.55, 0.42 * length)
    down = np.array([0.0, -1.0, 0.0])
    steps = np.linspace(0, 1, 2 if kit._shelf else 5)

    def turn(a, b, c):
        return [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c for t in steps]

    rows = turn(low + down * cut, low, low + up * cut) + turn(high - up * cut, high, high + inward * cut)
    m.mesh(sheet([low + down * 3, *rows, high + inward * 3], drop=1), "metal", shade=narrow(m))
    foot, brow = rows[0], rows[-1]

    # The deck, with the bay of the focus dial left open
    holes = [(RELEASE, dish(1.25, 0.5, 0.62, 2.4)), (TIMER, dish(0.85, 0.4, 0.45, 3.2)), (COUNTER, lip(0.1, 0.16)), (disc2d(7.62, SHIFT), lip(0.07, 2.0))]
    deck = face([("join", brow[:, [0, 2]]), ("lip", BLOCK_EDGE)], holes)
    lay(m, deck, "metal", at=(0, DECK, 0), matrix=UP)

    # Front wall with the windows, then around the right end to the joint of the back
    y0, y1 = SEAM + 0.07, foot[0][1]
    brow_of_wall = foot[at["front"] : at["front end"] + 1, :2]
    holes = [(STRIP, lip(0.06, 0.3)), (SENSOR, lip(0.06, 0.12)), (FLASH, lip(0.06, 0.3)), (disc2d(1.12, LAMP), lip(0.05, 0.6))]
    lay(m, face([("join", brow_of_wall), ("lip", [(brow_of_wall[-1][0], y0), (brow_of_wall[0][0], y0)])], holes), "metal", at=(0, 0, FRONT))
    x, z, r = FRONT_LEFT
    wall(m, [(x - r, 1.0, -1, 0), *corner(x, z, r, 180, 90)], y0, y1, high=False)
    wall(m, [*front_right(), (58.88, 1.7, 1, 0)], y0, y1, high=False)
    y0 = REAR + 0.07
    x, z, r = REAR_RIGHT
    wall(m, [(58.88, 1.7, 1, 0), (58.85, 1.0, 1, 0), *corner(x, z, r, 0, -90)], y0, y1, high=False)

    # Rear wall, cut away for the black part of the door
    top = foot[at["rear"] :, :2][::-1]
    edge = [(x, y0), (-17.15, y0 - 0.3), (-25.33, 56.14), (-26.33, 56.89), (-27.5, 57.5), (-28.75, 57.87), (-30.0, 58.07), (-38.25, 58.07), (-38.25, top[0][1])]
    holes = [(EYEPIECE, lip(0.1, 0.5)), (disc2d(1.5, COVER_SCREW), lip(0.12, 0.6))]
    lay(m, face([("lip", edge), ("join", top)], holes), "metal", at=(0, 0, BACK), matrix=REARWARD)

    # Dark behind the joints
    x, z, r = FRONT_LEFT
    round_front = [(x - r, -5.0, -1, 0), *corner(x, z, r, 180, 90, 8), *front_right(8), (58.88, 1.0, 1, 0)]
    around = [(58.88, 3.0, 1, 0), *corner(*REAR_RIGHT, 0, -90, 8)]
    if m.hero:
        for path, y in ((round_front, SEAM), (round_front, LOW), ([*around, (-18.4, BACK, 0, -1)], REAR), ([*around, (34.0, BACK, 0, -1)], LOW)):
            m.mesh(sweep(path, [(y - 0.8, -0.5), (y + 0.8, -0.5)]), "void")
    core(m)


def core(m):
    """A dark body inside the shell, so that no joint lets light through. No side of it runs along a straight view."""
    for y0, y1, front in ((1.8, SEAM, 10.4), (SEAM - 0.1, 57.6, 3.2)):
        around = [(-57.0, -3.0), (-50.0, front), (49.0, front), (57.2, -2.0), (50.0, -9.6), (-50.0, -9.6)]
        path = []
        for a, b in zip(around, around[1:] + around[:1]):
            out = np.array([a[1] - b[1], b[0] - a[0]]) / math.dist(a, b)
            path.append(sweep([(*a, *out), (*b, *out)], [(y0, 0), (y1, 0)]))
        m.mesh(merge(path), "void")


def plates(m):
    """The front plate and the base plate."""
    y0, y1 = LOW + 0.05, SEAM - 0.07
    x = FRONT_RIGHT[0]
    hole = disc2d(16.75, AXIS, segments=96 if m.hero else 40)
    plate = face([("lip", [(x, y0), (JOINT + 0.05, y0), (JOINT + 0.05, y1), (x, y1)]), ("join", [(x, y1 - 0.07), (x, y0 + 0.07)])], [(hole, lip(0.15, 5.0))])
    lay(m, plate, "metal", at=(0, 0, FRONT))
    wall(m, [*front_right(), (58.9, 2.45, 1, 0)], y0, y1)
    m.turn([(0, 11.0), (16.3, 11.0), (18.4, 15.7)], "void", at=(*AXIS, 0), bevel=0)

    # The base plate turns up into the walls with a wide round edge
    a = np.radians(np.linspace(0, 90, 9 if m.hero else 3))
    turn = [(2.1 * (1 - math.cos(t)), -2.1 * (1 - math.sin(t))) for t in a]
    wall(m, base_path(m), 0, LOW - 0.05, foot=turn)


# -- Black parts of the body -----------------------------------------------


def corner_block(m):
    """The black housing of the focus dial. It takes the corner of the cover, open to the end and the back."""
    inner = [(-38.35, -17.0), (-38.42, -7.0), *[(x - 0.1, z - 0.1) for x, z in BLOCK_EDGE[2:-1]], (-60.0, 2.3), (-60.0, -17.0)]
    around = sg.Polygon([(-59.05, 10), (-59.05, -6.6)] + [(-49.25 + 9.8 * math.cos(t), -6.6 + 9.8 * math.sin(t)) for t in np.radians(np.linspace(180, 270, 37 if m.hero else 5))] + [(-38, -16.4), (-38, 10)])
    whole = sg.Polygon(inner).buffer(0).intersection(around).buffer(0)
    well = disc2d(9.35, DIAL).union(sg.box(-70, -20, -42.7, -11)).union(sg.box(-70, -20, -49, -0.15))
    base = plan(whole, 57.95, 60.4)
    base = soft(base, [e for e in edges_at(base, 60.4) if e.center().X < -43 and (e.center().Z < -8 or e.center().X < -57)], 0.3)
    wall = plan(whole.difference(well), 60.3, 64.32)
    # The end leans in like the slope of the cover
    lean = Plane(origin=(0, 0, 10), x_dir=(1, 0, 0), z_dir=(0, 0, 1)) * Polygon((-59.0, SLOPE), (-56.42, 64.5), (-70, 64.5), (-70, SLOPE), align=None)
    part = (base + wall) - extrude(lean, amount=-40)
    lean = Plane(origin=(-70, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0)) * Polygon((-16.42, SLOPE), (-14.6, 64.5), (-20, 64.5), (-20, SLOPE), align=None)
    part -= extrude(lean, amount=-40)
    if m.hero:
        part = soft(part, [e for e in edges_at(part, 64.32) if e.length > 1], 0.12)
    m.add(part, "shell")
    m.mesh(place(slab(sg.box(-39.2, -7.2, -38.5, -6.5), 0.06, edge=0.02), at=(0, 64.32, 0), matrix=UP), "inkwhite")


def black_sides(m):
    """The strip with the latch on the left end and the smooth panel around the right end."""
    strip = block(-59.35, -56.0, 4.6, 59.0, -7.08, 0.75)
    strip = soft(strip, [e for e in strip.edges() if e.center().X < -59.3], 0.35)
    # The latch slides down in an oval recess
    seen = Plane(origin=(-59.35, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    oval = lambda y0, y1, by=0.0: seen * Pos(-3.05, (y0 + y1) / 2) * SlotOverall(y1 - y0 - 2 * by, 5.7 - 2 * by, rotation=90)
    strip -= extrude(oval(6.3, 21.6), amount=-1.5)
    m.add(strip, "shell")
    knob = extrude(oval(6.3, 21.6, 0.15), amount=1.4, dir=(1, 0, 0)) & block(-59.6, -57, 9.8, 17.0, -9, 3)
    ramp = extrude(oval(6.3, 21.6, 0.15), amount=1.4, dir=(1, 0, 0)) & block(-59.6, -57, 17.0, 22.0, -9, 3)
    ramp &= Pos(-57.2, 21.6, -3) * Rot(0, 0, 12) * Box(3, 20, 12)
    m.add([soft(knob, [e for e in knob.edges() if e.center().X < -59.3], 0.25), ramp], "shell")

    x, z, r = REAR_RIGHT
    bulge = curve([(LOW, 0.0), (10, 0.35), (20, 0.8), (29, 1.0), (38, 0.8), (45, 0.35), (REAR, 0.0)])
    ys = np.linspace(LOW + 0.35, REAR - 0.35, 25 if m.hero else 6)
    profile = [(LOW + 0.05, -0.8), (LOW + 0.05, -0.25), (LOW + 0.13, -0.08), *[(y, None) for y in ys], (REAR - 0.13, -0.08), (REAR - 0.05, -0.25), (REAR - 0.05, -0.8)]
    # It swells toward the back, and beside the hinge it rolls inward
    path = [(59.0, 2.05, 1, 0, 0.12), (58.95, 1.0, 1, 0, 0.14), (58.9, 0, 1, 0, 0.18)]
    path += [(*q, 0.18 + 0.77 * float(ease(i / 9))) for i, q in enumerate(corner(x, z, r, 0, -90, 14))]
    path += [(46.4 - 4.2 * math.sin(t), BACK + 4.2 * (1 - math.cos(t)), -math.sin(t), -math.cos(t), 0.95) for t in np.radians(np.linspace(0, 72, 11 if m.hero else 3))]
    out = lambda y, by, k: float(bulge(y)) * k if by is None else by
    grid = [[(px + nx * out(y, by, k), y, pz + nz * out(y, by, k)) for px, pz, nx, nz, k in path] for y, by in profile]
    m.mesh(sheet(grid), "smooth")
    end = [(59.0 + out(y, by, 0.12), y, 2.05) for y, by in profile]
    m.mesh(edge_on(end, (0, 0, 1), (-1, 0, 0)), "smooth", shade="point")
    # A screw at either end holds the cover
    for x, y, z, axis, turn in ((58.9, 48.5, -0.15, "x", 14), (-58.72, 48.98, 4.07, "-x", 40)):
        m.mesh(place(screw(1.17, height=0.5, cross=True, slot=False, turn=turn, dome=0.2, width=0.3), at=(x, y, z), axis=axis), "screw", shade="point")


def edge_on(line, facing, inward, deep=1.2):
    """Closes the end of a panel: a strip along the line, going in by deep."""
    a = np.array(line, float)
    b = a + np.array(inward, float) * deep
    n = len(a)
    v = np.concatenate([a, b])
    i = np.arange(n - 1)
    f = np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)])
    return _outward(v, np.tile(np.array(facing, float), (2 * n, 1)), f)


def grip(m):
    """Moulded rubber around the left end. It swells toward a ridge, with a hollow for the fingertips behind it."""
    fine = m.hero
    y0, y1 = LOW + 0.08, SEAM - 0.08
    rim = sg.LineString([(-26, 46.3), (-29.9, 45.7), (-33.5, 44.9), (-36.6, 43.5), (-39.2, 41.6), (-40.9, 39.0), (-41.55, 36.0), (-41.6, 32), (-41.6, 20), (-41.35, 15.8), (-41.0, 13.8), (-39.9, 11.6), (-37.9, 9.7), (-33.9, 8.4), (-29, 7.8), (-26, 7.7)])
    hollow = sg.Polygon(rim.coords)
    shapely.prepare(rim), shapely.prepare(hollow)
    swell = curve([(-60, 0.62), (-55, 0.8), (-52, 0.95), (-50, 1.25), (-48, 1.62), (-45, 2.15), (-43, 2.4), (-41.6, 2.5), (-20, 2.5)])
    shoulder = curve([(-60, 0.5), (-54, 0.45), (-50, 0.2), (-46, 0.05), (-20, 0.0)])

    x, z, r = FRONT_LEFT
    r += 0.05
    xs = np.concatenate([np.linspace(x, -43.4, 9 if fine else 2), np.linspace(-43.4, -37.4, 25 if fine else 4), np.linspace(-37.4, JOINT - 0.35, 9 if fine else 2), [JOINT - 0.16, JOINT - 0.06, JOINT - 0.05]])
    path = [(x - r, 0.95, -1, 0), (x - r, 1.1, -1, 0), (x - r, 1.4, -1, 0), (x - r, 4, -1, 0), *corner(x, z, r, 180, 90, 16), *[(a, FRONT, 0, 1) for a in np.unique(np.round(xs, 4))[1:]]]
    ys = np.concatenate([[y0, y0 + 0.05, y0 + 0.16, y0 + 0.34, y0 + 0.6, y0 + 1.0], np.linspace(7.4, 16, 17 if fine else 4), np.linspace(16, 35, 7 if fine else 2)[1:], np.linspace(35, y1 - 1.0, 27 if fine else 5)[1:], [y1 - 0.6, y1 - 0.34, y1 - 0.16, y1 - 0.05, y1]])
    grid = []
    for y in ys:
        near = min(y - y0, y1 - y)
        edge = 0.42 * (1 - math.sqrt(max(1 - (1 - min(near / 0.6, 1)) ** 2, 0)))
        row = []
        for i, (px, pz, nx, nz) in enumerate(path):
            most, least = float(swell(px)), float(shoulder(px))
            rise = least + (0.29 if y > 26 else 0.42) * max(near - 0.3, 0) * (1 + 6 * float(ease((-52 - px) / 5)))
            k = 0.12
            out = -k * math.log(math.exp(-most / k) + math.exp(-rise / k))
            if nz == 1:
                d = rim.distance(sg.Point(px, y)) * (1 if hollow.contains(sg.Point(px, y)) else -1)
                floor = -0.12 - 0.12 * float(ease((px + 38) / 8))
                out += (floor - out) * float(ease((d + 0.5) / 3.4))
            out -= edge
            if i < 3:
                out -= (0.5, 0.15, 0.02)[i]
            if px > JOINT - 0.1:
                out -= 0.35 if px > JOINT - 0.055 else 0.06
            row.append((px + nx * out, y, pz + nz * out))
        grid.append(row)
    m.mesh(sheet(grid), "skin")


# -- Back ------------------------------------------------------------------

SLANT = curve([(-0.2, -30.75), (0.5, -30.45), (0.74, -30.3), (3.9, -28.6), (6.85, -27.5), (12.4, -25.9), (19.4, -24.0), (26.85, -21.96), (33.9, -20.04), (39.07, -18.93), (45.0, -18.0), (49.3, -17.45)])
"""The slanted joint between the titanium and the black part of the door, x over height."""


FOOT, ROLL = 0.08, 2.1
"""The door ends level with the base plate and has the same round edge."""


def door(m):
    fine = m.hero
    top = 49.12
    e = 0.05
    slanted = [(float(SLANT(y)) + e, y) for y in np.linspace(FOOT + ROLL, top - 1.0, 24 if fine else 6)]
    left = slanted[-1][0]
    # A flat sheet, rounded over at the top and rolled under at the bottom
    notch = [(34.75, 48.72), (34.86, 48.45), (35.15, 48.35)]
    runs = [
        ("lip", slanted),
        ("join", [(left + 0.1, top - 1.0), (34.75, top - 1.0), (34.75, 48.72)]),
        ("lip", [*notch, (41.93, 48.35), (41.93, 6.72), (34.82, 6.72), (34.82, FOOT + ROLL)]),
    ]
    lay(m, face(runs, edge=0.1), "metal", at=(0, 0, BACK), matrix=REARWARD)
    for y in (42.4, 12.66):
        m.turn([(0.92, -0.2), (0.92, 0.06), (0.84, 0.24), (0.62, 0.42), (0.32, 0.52), (0, 0.55)], "metal", at=(28.84, y, BACK), axis="-z", bevel=0.03, shade="point")
    a = np.radians(np.linspace(0, 90, 7 if fine else 3))
    rows = [[(x, top - 1.0 + math.sin(t), BACK + 1.0 - math.cos(t)) for x in np.linspace(left, 34.75, 12 if fine else 3)] for t in a]
    m.mesh(sheet(rows, away=(8, 45, -14)), "metal")
    rows = []
    for t in a:
        y = FOOT + ROLL - ROLL * math.sin(t)
        rows.append([(x, y, BACK + ROLL - ROLL * math.cos(t)) for x in np.linspace(float(SLANT(y)) + e, 34.82, 12 if fine else 3)])
    rows += [[(x, y, z + by) for x, y, z in rows[-1]] for by in (0.5, 1.2)] + [[(x, y + 0.8, z + 1.21) for x, y, z in rows[-1]]]
    m.mesh(sheet(rows, away=(8, 12, 0)), "metal")
    # The two plates of the hinge
    for y0, y1 in ((48.72, 49.47), (5.98, 6.62)):
        m.mesh(place(slab(stadium(35.0, 41.7, y0, y1).union(sg.box(39, y0, 41.7, y1)), 0.7, edge=0.1), at=(0, 0, BACK + 0.72), matrix=REARWARD), "metal", shade="point")

    # The black part reaches around the corner. A pad for the thumb lies level with the titanium, the rest is lower
    crease = sg.LineString([(-10, 49.0), (-17, 49.0), (-34, 49.0), (-36.4, 48.95), (-38.3, 48.75), (-40.1, 48.35), (-41.7, 47.65), (-43.0, 46.75), (-44.2, 45.5), (-45.2, 43.9), (-46.0, 42.0), (-46.6, 40), (-47.2, 37.5), (-48, 33.5), (-48.6, 30), (-49.2, 24), (-49.6, 16)])
    pad = sg.Polygon([*crease.coords, (-49.6, -10), (-10, -10)])
    shapely.prepare(crease), shapely.prepare(pad)
    cx, cz, r = -49.35, -6.4, 10.0
    y0, y1 = FOOT, 57.72
    brow = curve([(48.9, -17.3), (49.4, -17.75), (56.0, -25.35), (56.75, -26.4), (57.3, -27.6), (57.72, -29.6)])
    ys = np.concatenate([y0 + ROLL - ROLL * np.sin(np.radians(np.linspace(90, 0, 8 if fine else 3))), np.linspace(y0 + ROLL, 26, 9 if fine else 3)[1:], np.linspace(26, 40.0, 26 if fine else 3)[1:], np.linspace(40.0, 51, 34 if fine else 4)[1:], np.linspace(51, y1 - 1.0, 5 if fine else 2)[1:], [y1 - 0.55, y1 - 0.26, y1 - 0.1, y1 - 0.02, y1]])
    grid = []
    for y in ys:
        start = (float(SLANT(y)) if y <= 48.9 else float(brow(y))) - 0.06
        under = max(y0 + ROLL - y, 0)
        roll = ROLL - math.sqrt(max(ROLL**2 - under**2, 0))
        if y > y1 - 1.0:
            t = (y - (y1 - 1.0)) / 1.0
            roll = 0.8 * (1 - math.sqrt(max(1 - t * t, 0)))
        middle = min(start - 1.6, -35.5)
        xs = np.concatenate([[start, start - 0.05, start - 0.4, start - 0.95, start - 1.15], np.linspace(start - 1.5, middle - 0.01, 7 if fine else 2), np.linspace(middle - 0.4, cx, 34 if fine else 5)])
        row = []
        for i, px in enumerate(xs):
            d = crease.distance(sg.Point(px, y)) * (-1 if pad.contains(sg.Point(px, y)) else 1)
            sink = 0.75 * float(ease((d + 0.7) / 2.2)) * float(ease((y - 24) / 14))
            bevel = (0.7, 0.36, 0.2, 0.04, 0.0)[i] if i < 5 else 0
            row.append((px, y, BACK + max(roll, 0) + sink + bevel))
        for ax, az, nx, nz in corner(cx, cz, r, 270, 180, 16)[1:]:
            sink = 0.75 * float(ease((y - 24) / 14)) * float(ease((ax + 58.5) / 9))
            row.append((ax - nx * (roll + sink), y, az - nz * (roll + sink)))
        row.append((cx - r + roll, y, -7.3 + 0.0))
        row.append((cx - r + roll + 0.9, y, -7.2))
        grid.append(row)
    m.mesh(sheet(grid, away=(-35, 30, 2)), "shell")
    m.add(plan(sg.Polygon([(-37, -13.8), (-34, -15.2), (-28, -15.2), (-25, -13.8)]), 0.9, 5.0), "void")
    # Its underside, up to the groove along the base plate
    inner = beside(np.array(HEEL[1:]), -1.5, closed=False)
    inner = [(float(SLANT(FOOT)) - 0.06, inner[0][1]), *[q for q in inner if q[0] < -31]]
    rim = [(float(SLANT(FOOT)) - 0.06, BACK + ROLL), *[(ax, az) for ax, az, *_ in corner(cx, cz, r - ROLL, 270, 180, 16)], (cx - r + ROLL, -7.3)]
    lay(m, face([("join", rim[::-1]), ("lip", inner)], edge=0.12, depth=1.0), "shell", at=(0, FOOT, 0), matrix=DOWN)


# -- Lettering -------------------------------------------------------------


def fitted(text, width, height, stroke):
    """An engraved word drawn to an exact size, middle at the origin."""
    shape = engraved(text, height, stroke)
    x0, y0, x1, y1 = shape.bounds
    shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return shapely.affinity.scale(shape, (width - stroke) / (x1 - x0 - stroke), (height - stroke) / (y1 - y0 - stroke), origin=(0, 0))


def glyph(text, width, height, stroke):
    """The same for a letter that is much wider or narrower than usual: the strokes keep their thickness."""
    narrow, wide = (engraved(text, height, stroke, width=k).bounds for k in (1, 2))
    a, b = narrow[2] - narrow[0], wide[2] - wide[0]
    shape = engraved(text, height, stroke, width=1 + (width - a) / (b - a))
    x0, y0, x1, y1 = shape.bounds
    return shapely.affinity.scale(shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2), 1, height / (y1 - y0), origin=(0, 0))


def strokes(lines, width):
    return shapely.ops.unary_union([sg.LineString(l).buffer(width / 2, 5) for l in lines])


def oval(cx, cy, rx, ry, a0, a1, n=28):
    return [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n + 1))]


def maker():
    """The name of the maker as engraved on the front, in its place there."""
    return strokes(
        [
            oval(30.72, 14.76, 1.76, 1.52, 42, 318),
            oval(34.75, 14.76, 1.75, 1.52, 0, 360),
            [(37.6, 13.25), (37.6, 16.25), (40.16, 13.25), (40.16, 16.25)],
            [(41.26, 16.25), (43.86, 16.25)],
            [(42.56, 16.25), (42.56, 13.25)],
            [(43.96, 13.25), (45.48, 16.25), (47.0, 13.25)],
            [(44.42, 14.14), (46.54, 14.14)],
            [(47.9, 16.25), (50.2, 13.25)],
            [(47.9, 13.25), (50.2, 16.25)],
        ],
        0.52,
    )


def star(r, width):
    return strokes([[(-r * math.cos(t), -r * math.sin(t)), (r * math.cos(t), r * math.sin(t))] for t in np.radians([8, 68, 128])], width)


def front_print(m):
    def say(shape, x, y, zone):
        m.mesh(label(shape, (x, y, FRONT)), zone, shade="point")

    say(maker(), 0, 0, "inkmaker")
    for text, x0, x1 in (("Carl", 18.4, 22.87), ("Zeiss", 23.8, 29.5), ("Sonnar", 30.8, 38.9), ("2.8/38", 40.0, 47.1)):
        say(fitted(text, x1 - x0, 1.86, 0.26), (x0 + x1) / 2, 11.1, "inkmaker")
    say(fitted("T", 1.35, 1.86, 0.26), 48.6, 11.1, "inkmakerred")
    say(star(0.82, 0.24), 50.2, 11.0, "inkmakerred")


# -- Windows ---------------------------------------------------------------


def windows(m):
    # A strip of black glass with the finder in it
    m.mesh(place(slab(STRIP.buffer(0.01).difference(FINDER), 0.6, edge=0.03), at=(0, 0, FRONT - 0.68)), "strip", shade=narrow(m))
    x0, y0, x1, y1 = FINDER.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def tunnel(near, far, z0, z1, zone):
        """Walls between two outlines of the same number of points, seen from inside."""
        a, b = (np.column_stack([ring(q), np.full(len(ring(q)), z)]) for q, z in ((near, z0), (far, z1)))
        quads = np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1)
        normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        inward = np.array([cx, cy, 0]) - quads.mean(1)
        normal[(normal[:, :2] * inward[:, :2]).sum(1) < 0] *= -1
        m.mesh(_soften(quads, normal, 40), zone)

    def inset(by, dy=0.0, r=0.9):
        return rounded_box(x0 + by, x1 - by, y0 + by + dy, y1 - by + dy, r, r)

    tunnel(inset(0), inset(0.02), FRONT - 0.06, FRONT - 0.9, "strip")
    tunnel(inset(0.02), inset(0.2), FRONT - 0.9, FRONT - 0.96, "bead")
    tunnel(inset(0.2), inset(0.75), FRONT - 0.96, FRONT - 4.6, "mask")
    tunnel(inset(0.75), inset(1.5), FRONT - 4.6, FRONT - 12.4, "eye")
    m.mesh(place(flat(inset(1.4), print=False), at=(0, 0, FRONT - 12.4)), "eye")
    m.mesh(place(flat(rounded_box(-2.27, 2.27, -1.62, 1.62, 0.12, 0.12)), at=(5.48, 55.0, FRONT - 12.3)), "spot")
    if m.hero:
        # The lens inside picks up the light in soft patches
        patch = sg.Polygon([(-0.03, 55.92), (0.1, 56.4), (0.5, 56.65), (3.2, 56.92), (3.24, 55.46), (3.4, 54.2), (3.78, 53.64), (7.5, 53.22), (7.55, 52.1), (7.3, 51.5), (6.6, 51.05), (5.66, 50.8), (3.73, 50.63), (2.3, 50.8), (1.22, 51.3), (0.45, 52.1), (0.09, 53.2), (-0.05, 54.6)])
        m.mesh(place(flat(patch.buffer(-0.2, 3).buffer(0.2, 3)), at=(0, 0, FRONT - 9)), "haze", shade="point")
        fold = sg.LineString([(0.9, 58.4), (0.95, 56.6), (1.15, 55.2), (1.55, 53.9), (2.2, 52.7), (3.0, 51.7), (3.9, 50.95), (4.8, 50.45)])
        side = rounded_box(-2.35, -1.6, 50.6, 59.2, 0.3, 0.3)
        for shape in (fold.buffer(0.42, 4).intersection(inset(0.6)), side):
            m.mesh(place(flat(shape), at=(0, 0, FRONT - 1.3)), "eye", shade="point")
        glints = [brush([(-1.28, 59.5), (-1.32, 56), (-1.2, 53)], 0.07), brush([(3.3, 50.42), (4.4, 50.32), (5.5, 50.2)], 0.12), brush([(9.8, 50.35), (11.2, 50.25), (12.2, 50.3), (12.75, 50.9)], 0.1)]
        m.mesh(place(flat(shapely.ops.unary_union(glints)), at=(0, 0, FRONT - 1.24)), "spot", shade="point")

    # Autofocus: smoked glass with a round lens behind it
    m.mesh(place(flat(SENSOR.buffer(0.3), print=False), at=(0, 0, FRONT - 5.2)), "smoke")
    pts = ring(SENSOR)
    a = np.column_stack([pts, np.full(len(pts), FRONT - 0.1)])
    b = np.column_stack([pts, np.full(len(pts), FRONT - 5.2)])
    quads = np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1)
    middle = np.array([24.2, 55.0, 0])
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    normal[((middle - quads.mean(1)) * normal)[:, :2].sum(1) < 0] *= -1
    m.mesh(_soften(quads, normal, 40), "smoke")
    dome = [(6.9 * math.sin(t), 6.9 * (math.cos(t) - math.cos(math.radians(41)))) for t in np.radians(np.linspace(41, 0, 10))]
    m.turn(dome, "bubble", at=(24.55, 54.4, FRONT - 4.7), bevel=0, shade="point", smooth=60)
    m.mesh(place(flat(sg.box(-1.18, -0.82, 1.18, 0.82)), at=(24.3, 54.87, FRONT - 2.85)), "bead", shade="point")
    flash(m)

    m.turn([(1.05, 0), (1.05, 0.25), (0.85, 0.45), (0.45, 0.58), (0, 0.62)], "lamp", at=(*LAMP, FRONT - 0.72), bevel=0.05, shade="point")
    m.mesh(place(flat(disc2d(1.2)), at=(*LAMP, FRONT - 0.6)), "void", shade="point")


def flash(m):
    """A ribbed cover over a bright reflector, with the end of the tube showing as a dark smear."""
    x0, y0, x1, y1 = FLASH.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    m.mesh(place(flat(FLASH.buffer(0.01), print=False), at=(0, 0, FRONT - 0.3)), "flash")
    if not m.hero:
        return

    def show(shape, zone, step):
        m.mesh(place(flat(shape), at=(0, 0, FRONT - 0.3 + 0.03 * step)), zone, shade="point")

    # Light gathers along the rim, most of it at the left end and the lower edge
    left = [(x0 + 0.3, y0 + 0.9), (x0 + 0.3, y1 - 0.75), (x0 + 0.95, y1 - 0.3), (x0 + 1.05, y1 - 1.6), (x0 + 0.92, y1 - 3.0), (x0 + 1.08, y1 - 4.4), (x0 + 0.95, y1 - 6.1), (x0 + 1.05, y0 + 0.75)]
    right = [(x1 - 0.25, y0 + 0.8), (x1 - 0.25, y1 - 0.6), (x1 - 0.72, y1 - 0.5), (x1 - 0.55, y1 - 3), (x1 - 0.8, y1 - 5.2), (x1 - 0.6, y0 + 0.8)]
    for shape in (sg.Polygon(left), sg.Polygon(right), stadium(x0 + 1.1, x1 - 0.35, y0 + 0.36, y0 + 0.66), stadium(x0 + 0.9, x1 - 0.7, y1 - 0.56, y1 - 0.44), stadium(x0 + 4.9, x1 - 0.8, 51.9, 52.2)):
        show(shape, "inkwhite", 1)
    for y in (y0 + 0.27, y1 - 0.24):
        show(sg.box(x0 + 0.6, y - 0.04, x1 - 0.5, y + 0.04), "bead", 1)
    # Ribs: height, thickness, start and end as shares of the width
    for y, wide, a, b in ((56.05, 0.1, 0, 0.3), (55.72, 0.09, 0.1, 1), (55.21, 0.17, 0, 1), (54.75, 0.09, 0.2, 0.9), (54.23, 0.2, 0, 1), (53.87, 0.09, 0.25, 1), (53.25, 0.2, 0.05, 1), (52.72, 0.1, 0, 0.7), (51.38, 0.18, 0, 1), (50.96, 0.09, 0.2, 1), (50.62, 0.15, 0.15, 1), (50.13, 0.1, 0, 1), (49.62, 0.17, 0.1, 0.95), (49.12, 0.1, 0, 1)):
        a, b = x0 + 1.05 + (x1 - x0 - 1.8) * a, x0 + 1.05 + (x1 - x0 - 1.8) * b
        show(sg.Polygon([(a, y), (a + 1.5, y + wide / 2), (b - 2, y + wide / 2), (b, y), (b - 2, y - wide / 2), (a + 1.5, y - wide / 2)]), "bead", 2)
    smear = [(40.3, 56.2), (41.5, 56.15), (41.0, 55.75), (40.9, 54.9), (40.95, 53.6), (40.85, 52.6), (41.1, 51.8), (41.65, 51.5), (41.2, 50.9), (41.35, 49.9), (41.1, 49.25), (40.6, 49.3), (40.75, 50.5), (40.35, 51.4), (40.45, 52.7), (39.9, 53.1), (39.7, 53.8), (40.05, 54.6), (40.3, 55.4)]
    show(sg.Polygon(smear), "bead", 3)
    for line, wide in (([(40.4, 56.0), (41.2, 55.95)], 0.22), ([(40.2, 54.95), (40.85, 54.85)], 0.16), ([(39.95, 54.0), (40.75, 53.85)], 0.3), ([(40.1, 53.3), (40.7, 53.25)], 0.12), ([(40.5, 51.62), (41.45, 51.55)], 0.16), ([(40.95, 50.9), (41.1, 50.35)], 0.12), ([(40.7, 49.65), (41.15, 49.6)], 0.14)):
        show(sg.LineString(line).buffer(wide / 2, 2), "smoke", 4)
    show(sg.Polygon([(x0 + 1.1, y1 - 3.2), (x0 + 2.1, y1 - 3.35), (x0 + 2.0, y1 - 4.4), (x0 + 1.1, y1 - 4.3)]), "bead", 2)


# -- Deck ------------------------------------------------------------------


def deck(m):
    def on_top(shape, zone, y=DECK, lift=0.03):
        """Print drawn in (x, z)."""
        v, n, f = place(flat(shape), at=(0, y + lift, 0), matrix=UP)
        m.mesh((v, n, f), zone, shade="point")

    def turned(shape, x, z, turn, zone, y=DECK):
        """A word that reads for the holder, turned by some degrees."""
        m.mesh(label(shape, (x, y, z), "y", turn=turn), zone, shade="point")

    # Name of the maker and the model
    k = 0.858
    name = shapely.affinity.scale(maker(), k, k, origin=(39.6, 14.76))
    m.mesh(label(shapely.affinity.translate(name, -39.6, -14.76), (12.74, DECK, -9.5), "y"), "inkmaker", shade="point")
    two = [(-3.27, -6.44), (-5.09, -6.44), (-5.64, -6.59), (-6.0, -6.91), (-6.25, -7.36), (-6.32, -7.86), (-6.23, -8.27), (-5.95, -8.64), (-5.55, -8.86), (-5.0, -9.05), (-4.5, -9.32), (-4.09, -9.59), (-3.86, -9.86), (-3.77, -10.09), (-6.0, -10.09)]
    inline = [(-3.27, -7.2), (-5.05, -7.2), (-5.39, -7.36), (-5.56, -7.68), (-5.48, -7.95), (-5.23, -8.12), (-4.77, -8.25), (-4.23, -8.52), (-3.68, -8.86), (-3.27, -9.32), (-3.0, -9.82), (-2.86, -10.32), (-2.82, -10.82), (-6.0, -10.82)]
    tee = [[(-2.59, -6.44), (1.36, -6.44)], [(-2.59, -7.2), (-0.92, -7.2), (-0.92, -10.82)], [(1.36, -7.2), (-0.23, -7.2), (-0.23, -10.82)]]
    on_top(shapely.ops.unary_union([sg.LineString(l).buffer(0.165, 4, cap_style=2, join_style=2) for l in [*tee, two, inline]]), "inkmodel")

    release(m)

    # Focus dial: a titanium cap on a black knurled wheel
    x, z = DIAL
    m.turn([(8.5, 60.62), (8.87, 60.62), (8.87, 63.7), (8.6, 63.98), (8.2, 64.0), (7.9, 63.6)], "shell", at=(x, 0, z), axis="y", bevel=0.12, teeth=(30, 0.7, 60.4, 64.3, "flat"))
    m.turn([(8.14, 63.9), (8.14, 64.33), (8.0, 64.48), (7.9, 64.5)], "dial", at=(x, 0, z), axis="y", bevel=0.03)
    m.turn([(7.9, 64.5), (0, 64.5)], "dial", at=(x, 0, z), axis="y", bevel=0)
    top = 64.5

    def around_dial(shape, px, pz, zone, way=None):
        """Marks run from the rim to the middle and stand upright for the holder when they are at the index. way is where they read to, if not to the middle."""
        way = math.degrees(math.atan2(z - pz, x - px)) if way is None else way
        turned(shape, px, pz, -way - 180, zone, top)

    around_dial(engraved("AF", 1.75, 0.25), -42.97, -6.42, "inkgreen", 180)
    around_dial(glyph("∞", 2.25, 1.35, 0.23), -43.85, -3.98, "ink", -159.3)
    for text, px, pz in (("5", -46.25, -1.2), ("2", -48.45, -0.6), ("1", -52.1, -1.35)):
        around_dial(engraved(text, 1.7, 0.25), px, pz, "ink")
    around_dial(fitted("0.7", 2.9, 1.85, 0.27), -53.64, -3.98, "ink", -32)
    around_dial(glyph("m", 1.95, 1.45, 0.25), -54.93, -6.14, "ink", -32)
    on_top(strokes([oval(x, z, 7.58, 7.58, 57, 149, 24)], 0.17), "ink", top)
    ox, oz = -43.68, -9.82
    slant = math.radians(149)
    u, w = np.array([math.cos(slant), math.sin(slant)]), np.array([-math.sin(slant), math.cos(slant)]) * 0.36
    c = np.array([ox, oz])
    gap = 14
    ang = math.degrees(slant)
    on_top(strokes([oval(ox, oz, 1.3, 1.3, ang + gap, ang + 360 - gap, 30)], 0.2), "ink", top)
    pill = [tuple(c + u * 1.3 + w), tuple(c - u * 0.62 + w), *[tuple(c - u * (0.62 + 0.36 * math.sin(t)) + w * math.cos(t)) for t in np.radians(np.linspace(20, 160, 7))], tuple(c - u * 0.62 - w), tuple(c + u * 1.3 - w)]
    on_top(strokes([pill], 0.18), "ink", top)

    # Exposure compensation: a black ring with six notches for the fingertip around a titanium cap
    x, z = SHIFT
    gear = []
    for i in range(6):
        for by, r in ((-17.5, 4.72), (-15.6, 5.05), (-12.6, 6.5), (-10, 6.72), (0, 6.8), (10, 6.72), (12.6, 6.5), (15.6, 5.05), (17.5, 4.72), (30, 4.66)):
            t = math.radians(-90 + 60 * i + by)
            gear.append((r * math.cos(t), r * math.sin(t)))
    m.mesh(place(slab(disc2d(7.52, segments=72).difference(sg.Polygon(gear)), 1.5, edge=0.14), at=(x, DECK + 0.26 - 1.5, z), matrix=UP), "shell")
    m.turn([(7.4, 62.6), (7.4, 63.72), (4.5, 63.72)], "shell", at=(x, 0, z), axis="y", bevel=0)
    m.turn([(4.45, 63.0), (4.45, 63.93), (4.38, 64.0), (0, 64.0)], "dial", at=(x - 0.1, 0, z), axis="y", bevel=0.03)
    marks = [[(43.72, -8.15), (45.15, -8.15)], [(46.25, -8.15), (47.7, -8.15)], [(46.98, -8.87), (46.98, -7.43)]]
    left = [(43.24, -7.72), (42.5, -6.56), (42.22, -5.44), (42.3, -4.28)]
    right = [(48.28, -7.69), (49.06, -6.56), (49.33, -5.44), (49.2, -4.26)]
    on_top(strokes([*marks, [left[-1], (41.8, -5.69)], [right[-1], (49.67, -5.63)]], 0.27).union(brush(left, 0.27)).union(brush(right, 0.27)), "ink", 64.0)
    on_top(sg.Point(45.78, -9.35).buffer(0.32), "black", 64.0)

    # Frame counter
    m.mesh(place(flat(COUNTER.buffer(0.2), print=False), at=(0, DECK - 0.24, 0), matrix=UP), "lcd")
    if m.hero:
        line = sg.LineString([*ring(COUNTER.buffer(-0.04)), ring(COUNTER.buffer(-0.04))[0]])
        m.mesh(place(flat(line.buffer(0.09, 2), print=False), at=(0, DECK - 0.2, 0), matrix=UP), "shell", shade="point")


def release(m):
    pill = stadium(-39.4, -28.9, 4.32, 9.76)
    m.mesh(place(slab(pill, 3.0, edge=0.55, steps=4), at=(0, DECK + 0.55 - 3.0, 0), matrix=UP), "release")
    m.mesh(place(flat(RELEASE, print=False), at=(0, DECK - 2.3, 0), matrix=UP), "void")

    # Self-timer: a small slide with ridges in an oval slot
    slot = stadium(-32.88, -29.45, -8.88, -3.45)
    m.mesh(place(flat(slot.buffer(0.2), print=False), at=(0, DECK - 1.6, 0), matrix=UP), "black")
    slide = stadium(-32.75, -29.58, -8.8, -3.5).intersection(sg.box(-34, -9, -28, -5.75)).buffer(0)
    m.mesh(place(slab(slide, 1.4, edge=0.3), at=(0, DECK - 1.45, 0), matrix=UP), "release", shade="point")
    for i in range(5):
        z = -8.42 + i * 0.58
        half = min(math.sqrt(max(1.585**2 - min(z + 7.21, 0) ** 2, 0.1)), 1.585) - 0.06
        x = -31.165
        m.mesh(place(slab(stadium(x - half, x + half, z - 0.17, z + 0.17), 0.45, edge=0.16), at=(0, DECK - 0.28, 0), matrix=UP), "release", shade="point")
    cx, cz = -25.98, -6.83
    icon = strokes([oval(cx, cz, 1.4, 1.4, 16.0 - 360, -127.5 + 0.0, 30)], 0.42)
    icon = strokes([oval(cx, cz, 1.4, 1.4, 127.0, 376.0, 30), [(cx, cz), (-24.83, -5.61)]], 0.42).union(sg.Point(-26.0, -5.26).buffer(0.44))
    m.mesh(place(flat(icon), at=(0, DECK + 0.03, 0), matrix=UP), "ink", shade="point")


# -- Back ------------------------------------------------------------------


def back(m):
    # Eyepiece: a black frame, and the glass at the end of a narrowing box
    x0, y0, x1, y1 = EYEPIECE.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    mouth = rounded_box(1.18, 9.57, 51.98, 58.05, 0.8, 0.8)
    m.mesh(place(slab(EYEPIECE.buffer(-0.05).difference(mouth), 0.7, edge=0.2), at=(0, 0, BACK + 0.62), matrix=REARWARD), "shell")
    steps = [(mouth, 0.6), (rounded_box(1.35, 9.4, 52.1, 57.9, 0.8, 0.8), 2.2), (rounded_box(1.9, 8.9, 52.5, 57.5, 0.8, 0.8), 2.3), (rounded_box(2.2, 8.6, 52.75, 57.25, 0.8, 0.8), 6.0)]
    for (a, za), (b, zb) in zip(steps, steps[1:]):
        p, q = (np.column_stack([ring(k), np.full(len(ring(k)), BACK + z)]) for k, z in ((a, za), (b, zb)))
        quads = np.stack([p, np.roll(p, -1, 0), np.roll(q, -1, 0), q], 1)
        normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
        normal /= np.linalg.norm(normal, axis=1, keepdims=True)
        way = np.array([cx, cy, -40.0]) - quads.mean(1)
        normal[(normal * way).sum(1) < 0] *= -1
        m.mesh(_soften(quads, normal, 40), "mask" if zb > 3 else "shell")
    m.mesh(place(flat(steps[-1][0], print=False), at=(0, 0, BACK + 6.0), matrix=REARWARD), "eye")
    m.mesh(place(flat(sg.box(3.6, 53.4, 7.2, 56.0)), at=(0, 0, BACK + 5.9), matrix=REARWARD), "spot", shade="point")

    m.mesh(place(screw(1.22, height=0.5, cross=True, slot=False, turn=8, dome=0.18, width=0.3), at=(*COVER_SCREW, BACK + 0.32), axis="-z"), "screw", shade="point")
    m.turn([(1.7, 0), (0, 0)], "void", at=(*COVER_SCREW, BACK + 0.4), axis="-z", bevel=0)

    # Window of the compensation dial on the slope
    u = np.array([0, DECK - SLOPE, -14.2 - BACK])
    u /= np.linalg.norm(u)
    turn = np.column_stack([[-1, 0, 0], u, np.cross([-1, 0, 0], u)])
    k = (61.99 - SLOPE) / (DECK - SLOPE)
    at = np.array([45.85, 61.99, BACK + k * (-14.2 - BACK)])
    normal = turn[:, 2]
    pill = stadium(-3.55, 3.55, -1.37, 1.37)
    m.mesh(place(slab(pill, 0.12, edge=0.05), at=at - normal * 0.09, matrix=turn), "black", shade="point")
    m.mesh(place(flat(pill.buffer(-0.1)), at=at + normal * 0.045, matrix=turn), "smoke", shade="point")
    print_on = lambda shape, zone: m.mesh(place(flat(shape), at=at + normal * 0.06, matrix=turn), zone, shade="point")
    print_on(shapely.affinity.translate(engraved("5", 1.7, 0.25), -1.05, 0), "bead")
    print_on(shapely.affinity.translate(engraved("0", 1.7, 0.27), 0.65, 0), "inkgreen")
    print_on(shapely.affinity.translate(strokes([[(-0.55, 0), (0.55, 0)], [(0, -0.5), (0, 0.5)]], 0.25), 3.0, 0).intersection(pill.buffer(-0.12)), "bead")

    # Film window in the black part of the door
    x, y = -41.92, 28.08
    frame = stadium(-2.63, 2.63, -9.02, 9.02)
    m.mesh(place(slab(frame.difference(frame.buffer(-0.28)), 0.5, edge=0.12), at=(x, y, BACK + 0.41), matrix=REARWARD), "shell")
    m.mesh(place(flat(frame.buffer(-0.2), print=False), at=(x, y, BACK - 0.02), matrix=REARWARD), "window")


# -- Underneath ------------------------------------------------------------

SCREWS = ((-50.7, 9.0, 12), (-48.4, -7.6, 58), (54.95, -4.7, 35))
BATTERY = (47.49, 5.37)
TRIPOD = (-23.77, -7.05)
REWIND = (46.7, -9.06)
HEEL = [(34.75, -12.95), (34.75, -11.55), (-49.0, -11.55), (-50.6, -11.25), (-52.0, -10.45), (-53.1, -9.35), (-53.75, -8.2), (-54.15, -6.75), (-54.6, -5.8), (-55.2, -5.15), (-56.0, -4.75), (-56.85, -4.6)]
"""The rear edge of the base plate from the hinge to the left end, along the door."""


def underneath(m):
    # The flat part. Around the battery cover it reaches out to the edge, over the rounding
    path = base_path(m)
    first = next(i for i, q in enumerate(path) if q[0] > 40)
    last = next(i for i, q in enumerate(path) if i > first and q[1] < -5)
    inner = lambda q: (q[0] - q[2] * 2.1, q[1] - q[3] * 2.1)
    outer = lambda q: (q[0] - q[2] * 0.4, q[1] - q[3] * 0.4)
    start, stop = (40.2, FRONT, 0, 1), (58.75, -1.9, 1, 0)
    land = [inner(start), *[outer(q) for q in (start, *path[first:last], stop)], inner(stop)]
    holes = [(disc2d(2.15, (x, z)), lip(0.18, 1.6)) for x, z, _ in SCREWS]
    holes += [(disc2d(1.38, (36.6, 12.3)), lip(0.05, 0.5)), (disc2d(4.0, TRIPOD), lip(0.25, 0.9)), (sg.Point(BATTERY).buffer(9.12, 24), lip(0.1, 1.6)), (disc2d(2.0, REWIND), lip(0.1, 1.6))]
    runs = [
        ("join", [inner(q) for q in (*path[:first], start)]),
        ("lip", land),
        ("join", [inner(q) for q in (stop, *path[last:])]),
        ("lip", [(34.75, -14.3), HEEL[1]]),
        ("join", HEEL[2:]),
        ("join", [(-56.85, -4.5), (-56.85, -3.3)]),
        ("lip", [(-56.85, -3.2), (-53.6, -3.2), (-53.6, 2.7), (-56.85, 2.7)]),
    ]
    lay(m, face(runs, holes, edge=0.12, depth=2.2), "metal", matrix=DOWN)

    # A groove follows the rear edge, and behind it a narrow ledge. Both go on around the corner and up the end
    line = shapely.get_coordinates(shapely.segmentize(sg.LineString(HEEL[1:]), 3.0 if m.hero else 30.0))
    a = np.radians(np.linspace(0, 90, 7 if m.hero else 3))[1:]
    p = np.concatenate([np.column_stack([line[:, 0], np.zeros(len(line)), line[:, 1]]), np.column_stack([-56.85 - 2.1 * np.sin(a), 2.1 * (1 - np.cos(a)), np.full(len(a), -4.6)]), [[-58.95, 3.4, -4.6], [-58.95, 4.75, -4.6]]])
    n = np.concatenate([np.tile([0.0, -1, 0], (len(line), 1)), np.column_stack([-np.sin(a), -np.cos(a), 0 * a]), [[-1.0, 0, 0], [-1.0, 0, 0]]])
    along = np.gradient(p, axis=0)
    away = np.cross(n, along / np.linalg.norm(along, axis=1, keepdims=True))
    away /= np.linalg.norm(away, axis=1, keepdims=True)
    away[:3] = (0, 0, -1)
    profile = [(0, 0), (0.07, -0.02), (0.14, -0.09), (0.2, -0.24), (0.28, -0.4), (0.38, -0.43), (0.46, -0.34), (0.54, -0.2), (0.66, -0.12), (0.9, -0.09), (1.2, -0.1), (1.32, -0.17), (1.38, -0.35), (1.39, -1.4)] if m.hero else [(0, 0), (1.35, -0.1), (1.36, -1.4)]
    m.mesh(sheet([p + away * out + n * up for out, up in profile]), "metal", shade="point")
    m.add(plan(sg.Polygon([(34.6, -14), (34.6, -9), (-50, -9), (-53.4, -5.5), (-55, -4.2), (-57.6, -4.0), (-58.4, -5.5), (-58.0, -8.3), (-55.6, -12.2), (-51, -14.6)]), 1.45, 1.8), "void")
    # The bit of end wall behind the strap opening, and the bridge over it
    turn = [(2.1 * (1 - math.cos(t)), -2.1 * (1 - math.sin(t))) for t in np.radians(np.linspace(0, 90, 9 if m.hero else 3))]
    x = FRONT_LEFT[0] - FRONT_LEFT[2]
    m.mesh(sweep([(x, -4.6, -1, 0), (x, -3.2, -1, 0)], [*turn, (LOW - 0.1, 0)]), "metal")
    m.mesh(sweep([(x, -3.2, -1, 0), (x, 2.7, -1, 0)], [(4.2, -0.8), (4.2, 0), (LOW - 0.1, 0)]), "metal")
    # Inside the opening: dark, with a bright bar for the strap
    m.add(plan(sg.Polygon([(-58.1, -6.6), (-56.0, -8.2), (-52.6, -8.2), (-54.5, -4.5), (-57.6, -4.5)]), 1.4, 5.0), "void")
    m.add(block(-58.6, -53.5, 4.25, 5.0, -3.3, 2.8), "void")
    m.add(block(-53.6, -53.4, 0.2, 5, -3.3, 2.8), "smooth")
    for z in (-3.3, 2.75):
        m.add(block(-58.4, -53.4, 0.6, 5, z, z + 0.1), "smooth")
    m.turn([(0.72, z) for z in np.linspace(-3.15, 2.72, 9)], "inkwhite", at=(-56.45, 1.7, 0), bevel=0, shade="point")

    for x, z, turn in SCREWS:
        m.mesh(place(screw(1.5, height=0.7, cross=True, slot=False, turn=turn, dome=0.22, width=0.3), at=(x, 0.62, z), axis="-y"), "screw", shade="point")
        m.turn([(2.3, 0), (0, 0)], "black", at=(x, 0.75, z), axis="-y", bevel=0)
    m.mesh(place(screw(1.34, height=0.4, cross=True, slot=False, turn=40, dome=0.1, width=0.3), at=(36.6, 0.36, 12.3), axis="-y"), "screw", shade="point")

    # Tripod socket: dark, with the turns of its thread
    thread = [(3.95, -0.6), (3.35, -0.95)]
    for i in range(7):
        thread += [(3.35, -1.0 - i * 1.1), (2.95, -1.5 - i * 1.1), (2.95, -1.6 - i * 1.1), (3.35, -2.05 - i * 1.1)]
    m.turn([*thread, (3.2, -9), (0, -9)], "smooth", at=(TRIPOD[0], 0, TRIPOD[1]), axis="-y", bevel=0)

    # Battery cover, a shade warmer than the camera, with a slot for a coin
    disc = sg.Point(0, 0).buffer(8.95, 32)
    way = math.degrees(math.atan2(10.6 + 0.8, 51.6 - 44.5))
    mid = ((44.5 + 51.6) / 2 - BATTERY[0], (10.6 - 0.8) / 2 - BATTERY[1])
    slot = shapely.affinity.translate(shapely.affinity.rotate(sg.box(-6.75, -0.76, 6.75, 0.76), way, origin=(0, 0)), *mid)
    m.mesh(place(slab(disc.difference(slot), 2.4, edge=0.3), at=(BATTERY[0], -0.53 + 2.4, BATTERY[1]), matrix=DOWN), "battery")
    m.mesh(place(flat(slot.buffer(0.3), print=False), at=(BATTERY[0], 1.0, BATTERY[1]), matrix=DOWN), "black")
    m.turn([(9.3, 0), (0, 0)], "void", at=(BATTERY[0], 1.55, BATTERY[1]), axis="-y", bevel=0)

    # Rewind button for a pencil point
    m.turn([(1.85, -1.0), (1.85, -0.5), (1.05, -0.45), (0.9, -0.3), (0.55, -0.35), (0.3, -0.7), (0, -0.75)], "release", at=(REWIND[0], 0, REWIND[1]), axis="-y", bevel=0.05, shade="point")
    say = lambda shape, x, z, zone: m.mesh(label(shape, (x, 0, z), "-y"), zone, shade="point")
    say(fitted("R", 1.75, 2.25, 0.36), 42.95, -9.0, "ink")
    # Pressed in without paint
    say(engraved("KYOCERA", 1.66, 0.17, width=0.92), -5.55, -7.47, "inkmakerblind")
    say(engraved("JAPAN", 1.66, 0.17), 5.05, -7.47, "inkblind")
    for i, digit in enumerate("208745"):
        say(engraved(digit, 1.75, 0.2), 12.4 + i * 2.2, -7.4, "inkmodelblind")


def base_path(m):
    """The base plate from above: from the strap opening around the front to the hinge."""
    x, z, r = FRONT_LEFT
    return [(x - r, 2.7, -1, 0), *corner(x, z, r, 180, 90), *front_right(), *corner(*REAR_RIGHT, 0, -90), (34.75, BACK, 0, -1)]


# -- Lens ------------------------------------------------------------------


def lens(m):
    at = (*AXIS, 0)

    def turn(profile, zone="lens", **options):
        m.turn(profile, zone, at=at, **options)

    turn([(16.2, 12.0), (16.2, 17.85), (16.05, 18.0)], bevel=0.08)
    turn([(16.05, 17.95), (16.32, 18.05), (16.32, 18.2), (16.15, 18.3)], "polish", bevel=0.03)
    # The aperture ring: smooth above and below, ribbed at the sides
    ribbed_ring(m, 16.22, 18.25, 24.32, [34 - 5.15 * i for i in range(21)] + [111.7 + 5.15 * i for i in range(21)])
    turn([(16.0, 24.1), (15.95, 24.6)], "void", bevel=0)
    turn([(16.0, 24.48), (16.28, 24.55), (16.28, 26.95), (16.38, 27.05), (16.38, 27.28)], bevel=0.05, smooth=60)
    turn([(16.38, 27.28), (16.33, 27.45), (16.2, 27.58), (15.95, 27.64), (15.2, 27.42), (15.2, 26.6)], "polish", bevel=0.05, smooth=40)
    turn([(15.22, 27.2), (14.68, 27.24), (14.62, 27.0), (14.4, 27.0)], "ring", bevel=0.03)
    name_ring(m)

    ridges = [(10.95, 27.38)]
    for i in range(6):
        r, z = 10.86 - i * 0.385, 27.4 - i * 0.05
        ridges += [(r, z), (r - 0.26, z - 0.03), (r - 0.29, z - 0.17), (r - 0.36, z - 0.19)]
    turn([*ridges, (8.52, 27.0), (8.5, 26.6)], "ring", bevel=0)
    turn([(8.55, 26.5), (8.35, 26.5), (8.33, 26.95), (8.15, 26.95), (6.5, 25.35), (6.5, 24.8)], "cone", bevel=0.05)
    m.lens(Glass(at=(*AXIS, 25.05), radius=6.5, bulge=1.1, depth=10, iris=4.8, blades=7, coats=("#54407c", "#6a3d4a", "#8d82a2"), strength=0.75))

    # Scale of the aperture ring
    for angle, text, wide, zone in ((99.0, "16", 1.63, "inkring"), (90.1, "11", 1.5, "inkring"), (81.9, "8", 0.94, "inkring"), (74.1, "5.6", 2.07, "inkring"), (66.4, "4", 0.9, "inkring"), (58.9, "2.8", 2.2, "inkgreen")):
        m.mesh(place(around(fitted(text, wide, 1.42, 0.2 if zone == "inkring" else 0.27), 16.22, 22.9, at_angle=angle), at=at), zone, shade="point")
    bolt = strokes([[(0.15, 0.75), (-0.28, 0.02), (0.28, 0.02), (-0.12, -0.72)]], 0.17).union(sg.Polygon([(-0.36, -0.3), (0.12, -0.3), (-0.2, -0.85)]))
    for angle, z in ((51.9, 22.9), (46.3, 22.9), (52.0, 21.1)):
        m.mesh(place(around(bolt, 16.22, z, at_angle=angle), at=at), "inkring", shade="point")
    m.mesh(place(around(sg.box(-0.18, -1.27, 0.18, 1.27), 16.28, 25.8, at_angle=90.2), at=at), "inkring", shade="point")
    m.mesh(place(around(sg.box(-0.18, -0.1, 0.18, 0.1), 16.38, 27.18, at_angle=90.2), at=at), "inkring", shade="point")


def ribbed_ring(m, r, z0, z1, grooves, wide=2.5, deep=0.2):
    """A ring with rounded grooves across it at the given angles. Between two of them the metal swells a little."""
    marks = np.array(sorted((g + 90) % 360 - 90 for g in grooves))
    share = (-0.5, -0.38, -0.26, -0.13, 0, 0.13, 0.26, 0.38, 0.5) if m.hero else (0,)
    smooth = [a for a in np.arange(-90, 270, 4.0 if m.hero else 12.0) if np.abs(marks - a).min() > 2.6]
    a = np.unique(np.round(np.concatenate([smooth, *[g + wide * np.array(share) for g in marks]]), 4))
    near = np.abs(marks[:, None] - a[None]).min(0)
    sink = np.where(near < wide / 2, deep * np.cos(math.pi * near / wide) ** 2, 0) if m.hero else np.zeros(len(a))
    sink += np.where(near < 2.6, 0.035 * (1 - near / 2.6) ** 2, 0)
    a, sink = np.radians(np.concatenate([[a[-1] - 360], a, [a[0] + 360, a[1] + 360]])), np.concatenate([[sink[-1]], sink, sink[:2]])
    grid = [np.column_stack([(r - by - sink) * np.cos(a), (r - by - sink) * np.sin(a), np.full(len(a), z)]) for z, by in ((z0, 0.6), (z0, 0.12), (z0 + 0.13, 0), (z0 + 0.2, 0), (z1 - 0.2, 0), (z1 - 0.13, 0), (z1, 0.12), (z1, 0.6))]
    p = np.array(grid)
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    p, n = p[:, 1:-1], n[:, 1:-1]
    if (n[3] * p[3] * (1, 1, 0)).sum() < 0:
        n = -n
    rows, columns = p.shape[:2]
    i = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    f = np.concatenate([np.stack([i, i + 1, i + columns + 1], 1), np.stack([i, i + columns + 1, i + columns], 1)])
    at = np.array([*AXIS, 0.0])
    m.mesh(place(_outward(p.reshape(-1, 3), n.reshape(-1, 3), f), at=at), "lens", shade="point", turned=(at, np.array([0, 0, 1.0]), 0.35))


def name_ring(m):
    """The black ring with the name of the lens. At the top it makes room for the eye of the light meter."""
    at = (*AXIS, 27.45)
    segments = 96 if m.hero else 32
    bay = [(1.85, 14.6), (1.85, 13.7), *[(1.85 * math.cos(t), 13.7 + 1.85 * math.sin(t)) for t in np.radians(np.linspace(0, -180, 17))], (-1.85, 13.7), (-1.85, 14.6)]
    bay = sg.Polygon(bay).buffer(0)
    whole = disc2d(14.45, segments=segments, inner=10.9)
    m.mesh(place(slab(whole.difference(bay), 0.8, edge=0.06), at=(at[0], at[1], at[2] - 0.8)), "ring")
    tab = disc2d(14.4, segments=segments).intersection(bay.buffer(-0.1)).buffer(0)
    eye = disc2d(13.75, segments=segments).intersection(sg.Polygon([(1.3, 15), (1.3, 13.55), *[(1.3 * math.cos(t), 13.55 + 1.3 * math.sin(t)) for t in np.radians(np.linspace(0, -180, 13))], (-1.3, 15)])).buffer(0)
    m.mesh(place(slab(tab.difference(eye), 0.8, edge=0.05), at=(at[0], at[1], at[2] - 0.84)), "ring", shade="point")
    m.mesh(place(flat(sg.box(-2, 11.6, 2, 14.4)), at=(at[0], at[1], at[2] - 0.75)), "void", shade="point")
    m.mesh(place(lathe([(0.95 * math.sin(t), 0.6 * math.cos(t)) for t in np.radians(np.linspace(90, 0, 6))], bevel=0, smooth=180, segments=24), at=(at[0] - 0.1, at[1] + 13.05, at[2] - 0.72)), "smooth", shade="point")

    def write(shape, angle, zone, outward=True):
        m.mesh(place(ring_text(shape, 12.63, 0, at_angle=angle, outward=outward), at=at), zone, shade="point")

    span = lambda a, b: math.radians(abs(b - a)) * 12.63
    write(fitted("Sonnar", span(152.8, 110), 1.83, 0.25), 131.4, "inkmakerlens")
    write(fitted("2.8/38", span(64.6, 30.5), 1.83, 0.25), 47.55, "inkwhite")
    write(fitted("T", span(26, 20), 1.83, 0.25), 23, "inkmakerlensred")
    write(star(0.88, 0.23), 15.9, "inkmakerlensred")
    write(fitted("Carl", span(239.9, 263.4), 1.83, 0.25), 251.65, "inkmakerlens", False)
    write(fitted("Zeiss", span(270.5, 300), 1.83, 0.25), 285.25, "inkmakerlens", False)
