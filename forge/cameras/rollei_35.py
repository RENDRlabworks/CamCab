"""
Rollei 35 (1966), satin chrome with black covering, its Tessar 3.5/40 pushed in.

Measured from seven photos of one camera: both sides of the front, both sides of the back, the deck,
the base and a close view of the lens. Their poses were solved together with the size of the body,
which is 97 mm wide, so the numbers below are millimetres on the camera. It stands on the disc of the
tripod socket, so the base cover begins 4.6 mm above the ground.
"""

import kit
from kit import *
from kit import _outward, _soften
from parts import *

ZONES = {
    # Metal
    "metal": "chrome",
    "base": "chrome",
    "bright": "chrome-turned",
    "lever": "chrome-clean",
    "polish": "chrome-bright",
    "nickel": "nickel",
    "centre": "chrome-turned",
    "shoe": "aluminium",
    # Black parts
    "skin": "dimpled@1.5",
    "strip": "satin-black",
    "tab": "plastic-smooth",
    "dial": "plastic-smooth",
    "rim": "anodised",
    "slate": "plastic-grey#5c6169",
    "barrel": "anodised",
    "cone": "matte-black",
    "eyecup": "plastic-smooth",
    "contact": "matte-black",
    "void": "void",
    # Windows
    "mask": "gloss-black",
    "mirror": "chrome-bright#b9c2c2",
    "sensor": "window#3c4043",
    "meter": "dial-white#7f8385",
    "pointer": "dial-white#dc7f72",
    "eye": "window-eye",
    "film": "dial-white",
    # Print. The maker's and the model's names can be left out by the app
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkframe": "ink-white",
    "dialink": "ink-white",
    "dialcream": "ink-white#ecd3bd",
    "inkring": "ink-white#efe6d3",
    "inkringred": "ink-red",
    "inkmakerlens": "ink-white#e6ded2",
    "inkmodellens": "ink-white#e6ded2",
}

FACTORY = "chrome"
BLACK = "satin-black"
ROLES = {
    "metal": ["metal"],
    "base": ["base"],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": ["barrel"],
    "barrel-ink": ["inkring", "inkmakerlens", "inkmodellens"],
}

FRONT, BACK, SIDE, CORNER = 15.81, -15.95, 48.5, 4.8
LOW, SEAM, TOP, DECK = 4.6, 12.15, 45.5, 64.13
"""Bottom of the base cover, its upper edge, lower edge of the top cover, and the deck."""
REAR = 47.15
"""On the back the top cover ends higher between the eyepiece and the far corner."""
AXIS = (-0.6, 27.32)
APERTURE, SPEED = (-31.28, 27.38), (30.03, 27.38)


def build(m):
    covers(m)
    coverings(m)
    front(m)
    aperture_dial(m)
    speed_dial(m)
    lens(m)
    deck(m)
    wind_lever(m)
    back(m)
    ends(m)
    underneath(m)


# -- Tools -----------------------------------------------------------------

UP = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
"""Lays something drawn in (x, z) face up. The others are for (x, z) face down, (x, y) facing back, (z, y) facing either end."""
DOWN = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
REARWARD = [[1, 0, 0], [0, 1, 0], [0, 0, -1]]
LEFT = [[0, 0, -1], [0, 1, 0], [1, 0, 0]]
RIGHT = [[0, 0, 1], [0, 1, 0], [1, 0, 0]]


def rays(angles):
    a = np.radians(angles)
    return np.cos(a), np.sin(a)


def bend(cx, cz, a0, a1, n=12):
    """A round corner of the body seen from above, as (x, z, way out). Angles run from +x toward +z."""
    c, s = rays(np.linspace(a0, a1, (4 if kit._shelf else n) + 1))
    return [(cx + CORNER * x, cz + CORNER * z, x, z) for x, z in zip(c, s)]


def straight(x0, x1, z, way, stops=()):
    """A flat of the body between two corners, cut where the covering changes its height."""
    step = 97 if kit._shelf else 9
    sign = 1 if x1 > x0 else -1
    knots = [x0, *stops, x1]
    out = []
    for a, b in zip(knots, knots[1:]):
        n = max(int(round(abs(b - a) / step)), 1)
        out += [(a + sign * abs(b - a) * i / n, z, 0, way) for i in range(n)]
    return [*out, (x1, z, 0, way)]


def sheet(path, sink, low, high):
    """An upright sheet along an outline of the body, `sink` below its surface. high is a height or gives one for every x."""
    p = np.array(path, float)
    x, z, nx, nz = p.T
    top = np.array([high(a, c) for a, c in zip(x, z)]) if callable(high) else np.full(len(p), high)
    x, z = x - nx * sink, z - nz * sink
    v = np.concatenate([np.column_stack([x, np.full(len(p), low), z]), np.column_stack([x, top, z])])
    n = np.tile(np.column_stack([nx, 0 * nx, nz]), (2, 1))
    a = np.arange(len(p) - 1)
    b = a + len(p)
    return _outward(v, n, np.concatenate([np.stack([a, a + 1, b + 1], 1), np.stack([a, b + 1, b], 1)]))


def arc(profile, a0, a1, step=3.0, smooth=35.0, caps=True):
    """Part of a turned ring between two angles, with flat ends. The profile is listed as for lathe()."""
    p = np.array(profile, float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.stack([d[:, 1], -d[:, 0]], 1)
    limit = math.cos(math.radians(smooth))
    count = max(int(round((a1 - a0) / (9.0 if kit._shelf else step))), 1)
    c, s = rays(np.linspace(a0, a1, count + 1))
    out = []
    for i in range(len(d)):
        rows = []
        for j, k in ((i, i - 1), (i + 1, i + 1)):
            n = side[i] + side[k] if 0 <= k < len(side) and side[k] @ side[i] > limit else side[i]
            n = n / np.linalg.norm(n)
            r, z = p[j]
            rows.append((np.column_stack([r * c, r * s, 0 * c + z]), np.column_stack([n[0] * c, n[0] * s, 0 * c + n[1]])))
        a = np.arange(count)
        b = a + count + 1
        f = np.concatenate([np.stack([a, a + 1, b + 1], 1), np.stack([a, b + 1, b], 1)])
        out.append(_outward(np.concatenate([rows[0][0], rows[1][0]]), np.concatenate([rows[0][1], rows[1][1]]), f))
    if caps:
        v, _, f = flat(sg.Polygon(p).buffer(0), print=False)
        for angle, way in ((a0, 1), (a1, -1)):
            t = math.radians(angle)
            flat_end = np.column_stack([v[:, 0] * math.cos(t), v[:, 0] * math.sin(t), v[:, 1]])
            out.append(_outward(flat_end, np.tile([way * math.sin(t), -way * math.cos(t), 0], (len(v), 1)), f))
    return merge(out)


def faces(quads, smooth=20.0):
    """Four-cornered faces, each a list of points that runs anticlockwise when seen from outside."""
    q = np.array(quads, float)
    n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    size = np.linalg.norm(n, axis=1)
    good = size > 1e-9
    return _soften(q[good], n[good] / size[good][:, None], smooth)


def fit(text, height, stroke, width, **style):
    """Engraved lettering set to a measured width."""
    shape = engraved(text, height, stroke, **style)
    x0, _, x1, _ = shape.bounds
    return shapely.affinity.scale(shape, width / (x1 - x0), 1, origin=((x0 + x1) / 2, 0))


def turned_away(shape, degrees=180):
    return shapely.affinity.rotate(shape, degrees, origin=(0, 0))


# -- Body ------------------------------------------------------------------

FINDER = slot2d(17.33, 10.48, 0.95, at=(34.21, 54.99))
EYE = (34.85, 55.25, 17.0, 9.9)
"""Middle and size of the opening of the eyepiece."""
METER = (-7.53, -9.48, 16.75, 5.7)
CELL = (-33.65, 56.63)


def covers(m):
    depth, middle = FRONT - BACK, (FRONT + BACK) / 2
    top = body(2 * SIDE, depth, TOP, DECK, CORNER, z=middle)
    top = soft(top, edges_at(top, DECK), 1.4)
    x, z, wide, deep = METER
    top -= face_on(sg.Polygon([(-23.05, 45.2), (-21.25, REAR), (17.75, REAR), (19.6, 45.2)]), -17, -12)
    top -= face_on(FINDER, 9.0, 17.0)
    top -= face_on(slot2d(EYE[2] + 1.4, EYE[3] + 1.4, 0.5, at=EYE[:2]), -17, 3.2)
    top -= plan(slot2d(wide + 0.3, deep + 0.3, 1.0, at=(x, z)), DECK - 1.2, DECK + 1)
    top -= Pos(CELL[0], CELL[1], FRONT - 0.4) * Cylinder(1.7, 2.4)
    if m.hero:
        top = soft(top, edges_in(top, x=(25, 43.5), y=(49, 61), z=(FRONT, FRONT)), 0.2)
        top = soft(top, edges_in(top, x=(-17, 2), y=(DECK, DECK), z=(-14, -5)), 0.12)
    m.add(top, "metal")

    base = body(2 * SIDE, depth, LOW, SEAM, CORNER, z=middle)
    m.add(soft(base, edges_at(base, LOW), 1.7), "base")
    m.add(body(2 * SIDE - 2.4, depth - 2.4, SEAM - 0.2, TOP + 0.2, CORNER - 1.2, z=middle), "void", shade="point")


JOINT = (6.3, 10.85)
"""On both ends the covering of the back stops here, and that of the front begins, with a smooth strip between them."""


def coverings(m):
    left, right, near, far = CORNER - SIDE, SIDE - CORNER, FRONT - CORNER, BACK + CORNER
    ahead = [(-SIDE, JOINT[1], -1, 0), *bend(left, near, 180, 90), *straight(left, right, FRONT, 1)[1:], *bend(right, near, 90, 0)[1:], (SIDE, JOINT[1], 1, 0)]
    m.mesh(sheet(ahead, 0.4, SEAM - 0.1, TOP + 0.1), "skin")

    def edge(x, z):
        """The upper edge of the covering on the back follows the top cover."""
        return REAR + 0.1 if z < BACK + 0.01 and -21.3 < x < 17.8 else TOP + 0.1

    behind = [(SIDE, JOINT[0], 1, 0), *bend(right, far, 0, -90), *straight(right, left, BACK, -1, (19.65, 17.75, -21.25, -23.1))[1:], *bend(left, far, -90, -180)[1:], (-SIDE, JOINT[0], -1, 0)]
    m.mesh(sheet(behind, 0.4, SEAM - 0.1, edge), "skin")
    for side in (-1, 1):
        m.mesh(sheet([(side * SIDE, z, side, 0) for z in (JOINT[0] - 0.2, JOINT[1] + 0.2)], 0.6, SEAM - 0.1, TOP + 0.1), "strip")


# -- Front -----------------------------------------------------------------


def rollei(height):
    """The name as Rollei wrote it, sized by the height of its l. Its lower left corner is at the origin."""
    line = 0.82
    swash = brush([(1.21, 1.3), (0.73, 1.67), (0.42, 2.35), (0.76, 3.17), (1.79, 3.59), (2.84, 3.59), (3.71, 3.05), (3.94, 2.35), (3.63, 1.69), (2.92, 1.32), (2.35, 1.3)], line)
    stem = slot2d(0.8, 2.5, 0.12, at=(2.02, 1.35))
    leg = sg.LineString([(2.75, 1.2), (3.5, 0.32)]).buffer(line / 2, cap_style=1)
    out = [swash, stem, leg]
    ring = shapely.affinity.scale(sg.Point(0, 0).buffer(1, 32), 1.24, 1.02)
    out.append(shapely.affinity.translate(shapely.affinity.scale(sg.Point(0, 0).buffer(1, 32), 1.65, 1.43).difference(shapely.affinity.scale(sg.Point(0, 0).buffer(1, 32), 0.82, 0.7)), 6.18, 1.31))
    for x in (8.57, 9.84):
        out.append(slot2d(0.8, 3.76, 0.14, at=(x, 1.88)))
    e = [(12.07 + ring.exterior.coords[0][0] * math.cos(a), 1.31 + 1.02 * math.sin(a)) for a in np.radians(np.linspace(4, 318, 30))]
    out.append(sg.LineString(e).buffer(0.4, cap_style=1))
    out.append(slot2d(2.3, 0.5, 0.08, at=(12.15, 1.4)))
    out.append(slot2d(0.8, 2.72, 0.14, at=(14.42, 1.36)))
    out.append(slot2d(0.8, 0.8, 0.28, at=(14.4, 3.34)))
    k = height / 3.76
    return shapely.affinity.scale(shapely.ops.unary_union(out), k, k, origin=(0, 0))


def thirty_five(height):
    """The round 35 beside it, with its lower left corner at the origin."""
    three = brush([(0.42, 2.68), (0.9, 3.29), (1.72, 3.43), (2.45, 3.06), (2.66, 2.5), (2.28, 1.95), (1.65, 1.79), (1.6, 1.78), (2.3, 1.68), (2.85, 1.18), (2.74, 0.56), (2.08, 0.18), (1.27, 0.2), (0.69, 0.6), (0.42, 0.93)], 0.82)
    five = [
        brush([(4.24, 3.25), (6.12, 3.25)], 0.72, smooth=False),
        brush([(4.24, 3.25), (4.05, 1.92)], 0.78, smooth=False),
        brush([(4.05, 1.92), (4.63, 2.12), (5.55, 2.08), (6.3, 1.5), (6.3, 0.8), (5.65, 0.22), (4.75, 0.2), (4.05, 0.78)], 0.82),
    ]
    k = height / 3.76
    return shapely.affinity.scale(shapely.ops.unary_union([three, *five]), k, k, origin=(0, 0))


def front(m):
    m.mesh(label(shapely.affinity.translate(rollei(3.85), -24.7, 54.56), (0, 0, FRONT)), "inkmaker", shade="point")
    m.mesh(label(shapely.affinity.translate(thirty_five(3.85), -7.32, 54.56), (0, 0, FRONT)), "inkmodel", shade="point")

    # Window of the light cell in its turned ring
    at = (*CELL, FRONT)
    m.turn([(3.39, -0.3), (3.39, 0.42), (3.16, 0.62), (1.72, 0.5), (1.5, 0.36), (1.5, -0.6)], "bright", at=at, bevel=0.05, marks=0.4)
    m.mesh(place(flat(disc2d(1.52), print=False), at=(*CELL, FRONT - 0.35)), "sensor", shade="point")
    finder_window(m)

    # Smooth plates that carry the index marks of the dials
    for x, y in (APERTURE, SPEED):
        plate = slot2d(6.7, 7.6, 0.7, at=(x - 0.1, 39.4))
        m.mesh(place(flat(plate.buffer(0.22), print=False), at=(0, 0, FRONT - 0.38)), "void", shade="point")
        m.mesh(place(slab(plate, 0.3, edge=0.2), at=(0, 0, FRONT - 0.4)), "tab")
        mark = sg.Polygon([(x - 1.38, 42.1), (x + 1.38, 42.1), (x, 39.4)]).buffer(0.03, join_style=1)
        m.mesh(label(mark.difference(mark.buffer(-0.31, join_style=2)), (0, 0, FRONT - 0.1)), "dialink", shade="point")


def finder_window(m):
    """The front of the finder: a black funnel, and at its end the mirror that shows the bright frame to the eye."""
    x, y = 34.21, 54.99
    rim = FRONT - 0.35
    outer, ledge = FINDER.buffer(-0.02), slot2d(16.2, 9.4, 0.75, at=(x, y + 0.05))
    m.mesh(place(slab(outer.difference(ledge), 0.5, edge=0.12), at=(0, 0, rim - 1.6)), "mask")
    m.add(face_on(FINDER.buffer(0.35).difference(FINDER.buffer(-0.06)), rim - 5.4, rim), "mask")
    m.add(face_on(FINDER.buffer(0.2).difference(ledge.buffer(-0.02)), rim - 5.4, rim - 1.6), "mask")
    # The opening bulges down a little and has round corners
    a = np.linspace(-1, 1, 17)
    x0, x1, low, high = 27.1, 41.55, 50.35, 59.75
    sill = [((x0 + x1) / 2 + t * (x1 - x0) / 2, low + 0.42 * t * t) for t in a]
    pane = sg.Polygon([*sill, (x1, high), (x0, high)]).buffer(-1.2, 8).buffer(1.2, 8)
    z = FRONT - 4.2
    m.mesh(place(slab(FINDER.buffer(-0.1).difference(pane), 0.4, edge=0.15), at=(0, 0, z - 0.4)), "mask")
    # The mirror is hollow like a spoon
    v, _, f = flat(pane.buffer(0.3), reach=1.6, print=False)
    v, f = kit._divide(v, f, 1.6 if m.hero else 6)
    dx, dy, r = v[:, 0] - (x0 + x1) / 2, v[:, 1] - (low + high) / 2, 58.0
    v = np.column_stack([v[:, :2], z - 0.75 + (dx * dx + dy * dy) / (2 * r)])
    n = np.column_stack([-dx / r, -dy / r, np.ones(len(v))])
    m.mesh(_outward(v, n / np.linalg.norm(n, axis=1, keepdims=True), f), "mirror", shade="point")
    if m.hero:
        # Seen from the front the lines of the bright frame are dark
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = 34.6 + sx * 4.0, 55.1 + sy * 2.5
                lines = sg.box(cx - 0.05, cy - 0.75, cx + 0.05, cy).union(sg.box(cx - 0.05, cy - 0.05, cx + 1.4, cy + 0.05))
                lines = shapely.affinity.scale(lines, -sx, sy, origin=(cx, cy))
                m.mesh(place(flat(lines), at=(0, 0, z - 0.35)), "ink", shade="point")


# -- Dials -----------------------------------------------------------------

RING = FRONT + 3.23
FACE = FRONT + 4.65


def dial(m, centre, slots):
    """What both dials share: the wall with figures, the toothed rim, the grey ring and the black middle."""
    at = (*centre, 0)
    wall = 12.42
    m.turn([(wall, FRONT - 0.5), (wall, FRONT + 2.78), (11.6, FRONT + 2.86), (11.0, FRONT + 2.9)], "rim", at=at, bevel=0.03, segments=120, marks=0.1)
    if m.hero:
        # Eighty ribs with open pockets between them
        count, half = 80, 0.17
        out = []
        for i in range(count):
            c, s = rays(360 * (i + 0.5) / count)
            along, across = np.array([c, s]), np.array([-s, c])
            section = [(11.0, 2.7), (12.44, 2.4), (12.44, 2.78), (12.25, 2.98), (11.0, 3.3)]
            ring = [[np.array([*(along * r + across * side * half), FRONT + z]) for r, z in section] for side in (-1, 1)]
            low, high = ring
            for k in range(1, 4):
                out.append([low[k], high[k], high[k + 1], low[k + 1]])
            out += [[low[0], low[1], low[3], low[4]], [high[4], high[3], high[1], high[0]], [low[1], low[2], low[3], low[3]], [high[3], high[3], high[2], high[1]]]
        m.mesh(place(faces(out), at=at), "rim", shade="point")
    else:
        m.turn([(wall, FRONT + 2.8), (11.0, FRONT + 3.25)], "rim", at=at)
    m.turn([(11.06, FRONT + 2.6), (11.06, RING - 0.05), (11.0, RING), (8.62, RING), (8.5, RING - 0.03)], "slate", at=at, bevel=0, marks=0, segments=96)
    m.turn([(8.52, RING - 0.03), (7.95, RING - 0.65)], "dial", at=at, bevel=0, marks=0, segments=96)
    middle(m, at)
    m.turn([(3.0, FACE - 0.1), (3.0, FACE + 0.27), (2.93, FACE + 0.32), (0, FACE + 0.36)], "centre", at=at, bevel=0, marks=0.7, segments=72)
    for angle in (slots, slots + 180):
        gap = shapely.affinity.rotate(sg.box(2.06, -0.4, 2.97, 0.4), angle, origin=(0, 0))
        m.mesh(place(flat(gap), at=(*centre, FACE + 0.375)), "void", shade="point")


def middle(m, at):
    """The black middle of a dial, which has five notches on either side to turn it by."""
    r, high, low = 7.94, FACE, RING - 0.7
    if not m.hero:
        m.turn([(r, low), (r, high), (0, high)], "dial", at=at, marks=0)
        return
    half, sharp, deep = 3.7, 5.35, 1.15
    marks = [side + 7.6 * k for side in (149, 329) for k in range(-2, 3)]
    ring, quads = [], []
    point = lambda a, q, z: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)), z)
    stops = sorted({round(a, 3) for a in np.arange(0, 360, 4.0) if all(abs((a - b + 180) % 360 - 180) > half + 0.6 for b in marks)} | {round((b + s * half) % 360, 3) for b in marks for s in (-1, 1)})
    for a, b in zip(stops, [*stops[1:], stops[0] + 360]):
        mid = (a + b) / 2
        notch = any(abs((mid - x + 180) % 360 - 180) < 0.5 and b - a > 2 * half - 0.1 and b - a < 2 * half + 0.1 for x in marks)
        ring.append((a, r))
        if notch:
            ring.append((mid, sharp))
            tip, one, two, valley = point(mid, sharp, high), point(a, r, high), point(b, r, high), point(mid, r, high - deep)
            quads += [[tip, one, valley, valley], [tip, valley, two, two]]
            quads += [[point(a, r, low), point(mid, r, low), valley, one], [point(mid, r, low), point(b, r, low), two, valley]]
        else:
            quads.append([point(a, r, low), point(b, r, low), point(b, r, high - 0.12), point(a, r, high - 0.12)])
            quads.append([point(a, r, high - 0.12), point(b, r, high - 0.12), point(b, r - 0.12, high), point(a, r - 0.12, high)])
    top = sg.Polygon([point(a, q if q == sharp else q - 0.12, 0)[:2] for a, q in ring])
    m.mesh(place(flat(top.difference(sg.Point(0, 0).buffer(2.9, 24)), print=False), at=(at[0], at[1], high)), "dial")
    m.mesh(place(faces(quads, smooth=9.0), at=at), "dial", shade="point")


def arrow():
    return sg.Polygon([(-1.42, 0), (1.42, 0), (0, 1.12)]).buffer(-0.08).buffer(0.08, 4)


def on_dial(m, centre, shape, radius, angle, zone, z):
    m.mesh(place(ring_text(shape, radius, z, at_angle=angle), at=(*centre, 0)), zone, shade="point")


def aperture_dial(m):
    c = APERTURE
    dial(m, c, 1)
    for angle, text in [(92, "3,5"), (76, "4"), (53, "5,6"), (31, "8"), (8.5, "11"), (-14, "16"), (-36, "22")]:
        m.mesh(place(around(engraved(text, 1.62, 0.25, spacing=0.17, width=0.8), 12.42, FRONT + 1.85, at_angle=angle), at=(*c, 0)), "dialcream", shade="point")
    numbers = [(100 - 22.5 * i, 15 + 3 * i) for i in range(7)] + [(280 - 22.5 * i, 25 * 2**i) for i in range(7)]
    for angle, value in numbers:
        on_dial(m, c, engraved(str(value), 1.24, 0.29, spacing=0.235, width=0.6), 9.83, angle, "dialink", RING)
    steps = [(100 - 7.5 * i, 0.5 if i % 3 == 0 else 0.27) for i in range(19)] + [(280 - 22.5 * i, 0.55) for i in range(7)]
    for angle, wide in steps:
        a = math.radians(angle)
        along, across, up = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0]) * wide / 2, np.array([0, 0, 1.0])
        r = [8.76, 8.56, 8.0]
        z = [RING + 0.03, RING + 0.03, RING - 0.56]
        p = [along * q + up * h for q, h in zip(r, z)]
        q = [[p[1] - across, p[0] - across, p[0] + across, p[1] + across], [p[2] - across, p[1] - across, p[1] + across, p[2] + across]]
        if m.hero:
            m.mesh(place(faces(q, 5), at=(*c, 0)), "dialink", shade="point")
    for angle, word in ((57.5, "DIN"), (237.5, "ASA")):
        on_dial(m, c, shapely.affinity.translate(arrow(), 0, -0.35), 6.8, angle, "dialcream", FACE)
        for k, letter in enumerate(word):
            on_dial(m, c, engraved(letter, 1.22, 0.27, width=0.8), 5.4, angle + 12 - 12 * k, "dialcream", FACE)
    # The steel tongue below, which frees the dial, and the smooth plate around it
    m.mesh(place(slab(slot2d(15.4, 6.4, 0.5, at=(-30.95, 14.8)), 0.3, edge=0.2), at=(0, 0, FRONT - 0.42)), "tab")
    m.mesh(place(arc([(13.2, FRONT - 0.3), (13.2, FRONT + 3.2), (13.05, FRONT + 3.38), (12.92, FRONT + 3.38), (12.8, FRONT + 3.25), (12.8, FRONT - 0.3)], 249.5, 293.5, step=3.7), at=(*c, 0)), "polish")


def speed_dial(m):
    c = SPEED
    dial(m, c, 109)
    for angle, text in [(91, "B"), (116.3, "2"), (141.7, "4"), (166.9, "8"), (191.5, "15"), (215.5, "30"), (239.7, "60"), (265, "125"), (290.8, "250"), (315.6, "500")]:
        m.mesh(place(around(engraved(text, 1.62, 0.25, spacing=0.17, width=0.8), 12.42, FRONT + 1.95, at_angle=angle), at=(*c, 0)), "dialcream", shade="point")
    word = dict(spacing=0.24, width=0.52)
    on_dial(m, c, engraved("COLOR", 1.27, 0.29, **word), 9.75, 156, "dialink", RING)
    on_dial(m, c, engraved("COLOR", 1.27, 0.29, **word), 9.7, 66.8, "dialink", RING)
    on_dial(m, c, engraved("COLOR", 1.27, 0.29, **word), 9.7, 251.5, "dialink", RING)
    on_dial(m, c, engraved("NEG.", 1.27, 0.29, **word), 9.7, 224, "dialink", RING)
    for angle, letter in ((343.4, "N"), (333.3, "E"), (322, "G.")):
        on_dial(m, c, engraved(letter, 1.27, 0.29, **word), 9.75, angle, "dialink", RING)
    # A light bulb and the sun
    bulb = sg.Point(0, 0.35).buffer(0.68, 12).union(sg.box(-0.6, -0.5, 0.6, 0.3)).buffer(0.1).buffer(-0.1)
    lamp = bulb.exterior.buffer(0.13).union(sg.box(-0.55, -1.2, 0.55, -0.62).exterior.buffer(0.12))
    on_dial(m, c, lamp, 9.7, 133.2, "dialink", RING)
    sun = sg.Point(0, 0).buffer(0.75, 16).difference(sg.Point(0, 0).buffer(0.47, 12))
    sun = shapely.ops.unary_union([sun, *(shapely.affinity.rotate(sg.LineString([(0.98, 0), (1.28, 0)]).buffer(0.13, 3), 22.5 + 45 * k, origin=(0, 0)) for k in range(8))])
    on_dial(m, c, sun, 9.62, 38.3, "dialink", RING)
    on_dial(m, c, shapely.affinity.translate(arrow(), 0, -0.35), 6.8, 57.5, "dialcream", FACE)


# -- Lens ------------------------------------------------------------------


def lens(m):
    at = (*AXIS, FRONT)
    m.turn([(17.12, -0.5), (17.12, 0.05), (17.0, 0.2), (16.6, 0.42), (16.5, 0.42)], "polish", at=at, bevel=0.04, marks=0.2, segments=128)
    m.turn([(16.52, 0.2), (16.52, 2.88), (16.35, 3.02), (15.6, 3.02)], "barrel", at=at, bevel=0.06, marks=0.2, segments=128)
    m.turn([(15.65, 2.9), (15.65, 6.3), (15.4, 6.45), (14.4, 6.45)], "barrel", at=at, bevel=0.06, marks=0.2, segments=128)
    # Two grips to focus by
    for a0, a1 in ((-32, 67), (148, 247)):
        grip = [(15.6, 3.3), (16.62, 3.42), (16.7, 3.6), (16.7, 6.86), (16.95, 7.0), (16.8, 7.5), (16.5, 7.74), (15.9, 7.88), (15.72, 7.74), (15.72, 6.3)]
        m.mesh(place(arc(grip, a0, a1), at=at), "barrel")
        if m.hero:
            v, n, f = diamonds(17.05, 4.05, 6.9, 110, 0.48, rows=3, flat_top=0.16)
            middle_ = v[f].mean(1)
            angle = np.degrees(np.arctan2(middle_[:, 1], middle_[:, 0]))
            keep = ((angle - a0 - 1.2) % 360) < a1 - a0 - 2.4
            used, index = np.unique(f[keep], return_inverse=True)
            m.mesh(place((v[used], n[used], index.reshape(-1, 3)), at=at), "barrel", shade="point")
    ring = dict(at=at, bevel=0.05, marks=0.3, segments=128)
    m.turn([(14.95, 5.7), (14.95, 7.9), (14.75, 8.05), (14.0, 8.08), (13.97, 7.7)], "barrel", teeth=(120, 0.42, 5.7, 8.0, "v"), **{**ring, "bevel": 0.03})
    ridges = [(13.98, 7.7), (13.84, 7.7), (13.8, 8.08)]
    for i in range(5):
        r, z = 13.8 - 0.18 * i, 8.08 + 0.05 * i
        ridges += [(r - 0.1, z + 0.02), (r - 0.13, z - 0.12), (r - 0.17, z - 0.12), (r - 0.18, z + 0.05)]
    m.turn([*ridges, (12.87, 8.0), (12.84, 8.0)], "barrel", at=at, bevel=0, smooth=20, marks=0.3, segments=128)
    m.turn([(12.86, 7.9), (12.86, 8.52), (12.78, 8.62), (12.58, 8.6), (12.5, 8.5), (12.5, 8.1)], "barrel", **ring)
    wall = [(12.5, 8.12)]
    for i in range(5):
        r, z = 12.38 - 0.1 * i, 8.1 - 0.4 * i
        wall += [(r, z), (r - 0.02, z - 0.28), (r - 0.09, z - 0.3)]
    m.turn([*wall, (11.86, 6.1)], "cone", at=at, bevel=0, smooth=20, marks=0.2, segments=128)
    # The ring with the name slopes toward the glass
    slope = 32.0
    foot = lambda r: 5.27 + (r - 10.5) * math.tan(math.radians(slope))
    m.turn([(11.9, foot(11.9)), (9.12, foot(9.12)), (9.02, foot(9.02) - 0.15), (9.02, 3.0), (8.4, 2.9)], "barrel", **{**ring, "marks": 0.15})
    steps = [(8.42, 2.8), (8.4, 3.2)]
    count = 9
    for i in range(count):
        r, z = 8.32 - (8.32 - 6.75) * i / count, 3.2 - 2.75 * i / count
        steps += [(r, z), (r - 0.09, z - 0.22), (r - 0.13, z - 0.3)]
    m.turn([*steps, (6.6, 0.4), (6.6, -0.4)], "cone", at=at, bevel=0, smooth=18, marks=0.2, segments=96)
    m.lens(Glass(at=(*AXIS, FRONT + 0.1), radius=6.64, bulge=0.75, depth=9, iris=0.45, blades=6, coats=("#5a3a78", "#6a4a58", "#b9b4bd"), strength=0.8))

    def name(items, zone, height):
        for angle, letter in items:
            shape = engraved(letter, height, 0.2, width=1.0)
            m.mesh(place(ring_text(shape, 10.5, foot(10.5), at_angle=angle, tilt=slope), at=at), zone, shade="point")

    tall = 1.55
    name([(190.5, "T"), (180.7, "e"), (171.2, "s"), (161.7, "s"), (151.2, "a"), (142.3, "r")], "inkmakerlens", tall)
    name([(11.3, "C"), (1, "a"), (-7.7, "r"), (-14, "l"), (-27.2, "Z"), (-36.7, "e"), (-44.8, "i"), (-51.8, "s"), (-60.6, "s")], "inkmakerlens", tall)
    name([(127.5, "1"), (121.8, ":"), (112, "3"), (105.3, ","), (99, "5"), (87, "f"), (78, "="), (67.5, "4"), (58, "0"), (45.6, "m"), (31.6, "m")], "inkmodellens", tall)
    name([(-73.6, "N"), (-84, "r"), *((-95 - 9.7 * k, d) for k, d in enumerate("4518392"))], "inkmodellens", tall)

    # Depth of field on the fixed ring, distances on the turning one, both on top and below
    small = dict(spacing=0.18, width=0.86)
    for turn, far, near in ((0, "6", "3"), (180, "20", "10")):
        for angle, text in ((94.2, "8"), (121, "8"), (82.2, "16"), (132.6, "16")):
            m.mesh(place(around(engraved(text, 1.33, 0.24, **small), 16.52, 1.88, at_angle=angle + turn), at=at), "inkring", shade="point")
        for angle in (73.5, 88.5, 97.5, 100.5, 114.4, 117.4, 126.5, 141.5):
            m.mesh(place(around(slot2d(0.24, 0.62, 0.1), 16.52, 1.88, at_angle=angle + turn), at=at), "inkring", shade="point")
        index = sg.Polygon([(-0.72, -0.68), (0.72, -0.68), (0, 0.76)])
        m.mesh(place(around(index.difference(index.buffer(-0.25, join_style=2)), 16.52, 1.88, at_angle=107.5 + turn), at=at), "inkring", shade="point")
        eight = shapely.affinity.rotate(engraved("8", 1.75, 0.27, width=1.05), 90, origin=(0, 0))
        m.mesh(place(around(eight, 15.65, 4.5, at_angle=107.5 + turn), at=at), "inkring", shade="point")
        m.mesh(place(around(engraved(far, 1.75, 0.27, **small), 15.65, 4.95, at_angle=93.2 + turn), at=at), "inkringred", shade="point")
        m.mesh(place(around(engraved(near, 1.75, 0.27, **small), 15.65, 4.95, at_angle=77.6 + turn), at=at), "inkring", shade="point")


# -- Deck ------------------------------------------------------------------


def deck(m):
    # Shutter release in its cup, with the thread for a cable
    at = (-22.05, DECK, 1.72)
    m.turn([(6.98, -0.2), (6.9, 0.3), (6.4, 2.72), (6.25, 2.93), (5.95, 2.93), (5.8, 2.75), (4.75, 0.8), (4.55, 0.7), (2.6, 0.7)], "bright", at=at, axis="y", bevel=0.08, marks=0.5, segments=96)
    m.turn([(2.62, 0.4), (2.62, 3.05), (2.4, 3.3), (1.62, 3.34), (1.5, 3.2), (1.42, 2.95)], "bright", at=at, axis="y", bevel=0.05, marks=0.5, segments=64)
    thread = [(1.42, 2.95)]
    for i in range(5):
        z = 2.85 - 0.5 * i
        thread += [(1.5, z), (1.24, z - 0.25)]
    m.turn([*thread, (1.24, 0.3)], "bright", at=at, axis="y", bevel=0, smooth=10, marks=0.2, segments=36)
    m.turn([(1.3, 0.35), (0, 0.35)], "void", at=at, axis="y", shade="point")

    # The button that lets the lens go in
    at = (-11.5, DECK, 8.85)
    m.turn([(4.4, -0.2), (4.34, 0.3), (4.0, 1.75), (3.86, 1.92), (3.6, 1.92), (3.5, 1.6)], "bright", at=at, axis="y", bevel=0.06, marks=0.5, segments=72)
    m.turn([(3.4, 1.0), (3.4, 2.62), (3.05, 3.02), (0, 3.1)], "bright", at=at, axis="y", bevel=0.06, marks=0.7, segments=72)
    for dx, dz in ((-1.05, 2.0), (1.05, -2.0)):
        m.mesh(place(flat(disc2d(0.33, at=(at[0] + dx, at[2] + dz), segments=12)), at=(0, DECK + 3.1, 0), matrix=UP), "void", shade="point")

    # The window over the needle, and the red pointer that has to meet it
    x, z, wide, deep = METER
    m.add(plan(slot2d(wide + 0.3, deep + 0.3, 1.0, at=(x, z)), DECK - 1.15, DECK - 0.5), "void", shade="point")
    m.mesh(place(slab(slot2d(wide - 0.16, deep - 0.16, 0.85, at=(x, z)), 0.3, edge=0.08), at=(0, DECK - 0.5, 0), matrix=UP), "mask", shade="point")
    pane = slot2d(wide - 0.8, deep - 0.8, 0.6, at=(x, z))
    m.mesh(place(flat(pane, print=False), at=(0, DECK - 0.185, 0), matrix=UP), "meter", shade="point")
    flag = sg.Polygon([(-4.1, -7.95), (-3.3, -9.6), (0.35, -9.6), (0.35, -6.95), (-2.4, -6.95)]).intersection(pane)
    m.mesh(place(flat(flag, print=False), at=(0, DECK - 0.17, 0), matrix=UP), "pointer", shade="point")
    m.mesh(place(flat(disc2d(0.42, at=(-1.35, -8.1), segments=12)), at=(0, DECK - 0.155, 0), matrix=UP), "sensor", shade="point")


def wind_lever(m):
    x, z = 30.7, 0.42
    at = (x, DECK, z)
    m.turn([(6.85, -0.2), (6.85, 1.3)], "nickel", at=at, axis="y", bevel=0, marks=0.4, segments=80)
    m.turn([(6.9, 2.0), (7.46, 2.12), (7.46, 2.82), (6.95, 3.56), (0, 3.62)], "bright", at=at, axis="y", bevel=0.07, marks=0.8, segments=112)
    for hx, hz in ((26.51, -0.55), (34.86, 1.13)):
        m.mesh(place(flat(disc2d(0.56, at=(hx, hz), segments=14)), at=(0, DECK + 3.63, 0), matrix=UP), "void", shade="point")

    # The blade lies across the deck and is bent down over the back edge
    hub = sg.Point(x, z).buffer(7.46, 40)
    blade = hub.union(sg.Polygon([(25.2, 5.55), (6.35, -14.3), (6.2, -15.3), (11.0, -15.3), (12.3, -15.05), (16.2, -13.0), (21.0, -10.5), (26.0, -8.55), (31.0, -7.05), (31.0, 0)]))
    m.mesh(place(slab(blade.buffer(0.02).simplify(0.01), 0.92, edge=0.16), at=(0, DECK + 1.1, 0), matrix=UP), "lever")
    # Bend: a quarter turn, then the neck on the back, then the plate for the thumb
    outer, inner = 1.5, 0.6
    cy, cz = DECK + 2.02 - outer, -15.3
    steps = np.radians(np.linspace(0, 90, 8 if m.hero else 4))
    quads = []
    for a, b in zip(steps, steps[1:]):
        p = lambda t, r, xx: (xx, cy + r * math.cos(t), cz - r * math.sin(t))
        quads += [[p(a, outer, 6.2), p(a, outer, 11.0), p(b, outer, 11.0), p(b, outer, 6.2)], [p(a, inner, 11.0), p(a, inner, 6.2), p(b, inner, 6.2), p(b, inner, 11.0)]]
        quads += [[p(a, inner, 6.2), p(a, outer, 6.2), p(b, outer, 6.2), p(b, inner, 6.2)], [p(a, outer, 11.0), p(a, inner, 11.0), p(b, inner, 11.0), p(b, outer, 11.0)]]
    m.mesh(faces(quads, 30), "lever")
    neck = sg.Polygon([(6.2, cy), (11.0, cy), (10.75, 62.0), (7.85, 58.0), (6.2, 57.9)])
    m.mesh(place(slab(neck, outer - inner, edge=0.16), at=(0, 0, cz - inner), matrix=REARWARD), "lever")
    thumb = sg.Polygon([(1.15, 57.6), (7.7, 57.6), (7.7, 63.55), (1.15, 63.55)]).buffer(-0.9).buffer(0.9, 8)
    thumb = thumb.union(sg.Polygon([(6.2, 57.6), (7.35, 57.6), (8.1, 58.4), (8.1, 60.5), (6.2, 60.5)]))
    solid = face_on(thumb, BACK - 2.05, BACK - 0.95)
    solid -= face_on(sg.box(6.7, 60.6, 9, 65), BACK - 3, BACK)
    m.add(soft(solid, edges_in(solid, z=(BACK - 2.05, BACK - 2.05)), 0.42), "lever")


# -- Back ------------------------------------------------------------------


def back(m):
    eyepiece(m)
    # Catch of the rewind gear, with its screw and ribs
    plate = sg.Point(20.55, 56.3).buffer(3.27, 24).union(sg.Polygon([(17.28, 56.3), (23.82, 56.3), (23.82, 45.5), (19.35, 45.5), (17.28, 47.45)]))
    m.mesh(place(slab(plate, 1.3, edge=0.18), at=(0, 0, BACK + 0.1), matrix=REARWARD), "lever")
    m.mesh(place(slab(plate.intersection(sg.box(15, 44, 25, 47.3)), 1.2, edge=0.0), at=(0, 0, BACK + 1.0), matrix=REARWARD), "lever")
    if m.hero:
        for k in range(5):
            m.mesh(place(slab(slot2d(0.4, 3.35, 0.18, at=(20.85 + 0.72 * (k - 2), 48.95)), 0.3, edge=0.14), at=(0, 0, BACK - 1.18), matrix=REARWARD), "lever", shade="point")
    slotted(m, (20.5, 56.3, BACK - 1.2), 2.88, 0.62, 117)
    slotted(m, (-4.15, 53.5, BACK), 2.75, 0.5, 6)

    y = 53.98
    m.mesh(label(fit("3158274", 1.38, 0.19, 8.55), (6.15, y, BACK), "-z"), "inkmodel", shade="point")
    m.mesh(label(engraved("R", 1.62, 0.2), (14.85, 59.9, BACK), "-z"), "ink", shade="point")
    # Drawn as seen from behind, so x runs the other way
    stem = brush([(-15.0, 52.45), (-14.15, 53.9), (-13.72, 55.2), (-13.72, 56.6)], 0.19)
    head = sg.Polygon([(-14.42, 56.52), (-13.05, 56.62), (-13.88, 58.5)])
    head = head.buffer(0.09, join_style=1).difference(head.buffer(-0.1, join_style=2))
    m.mesh(label(stem.union(head), (0, 0, BACK), "-z"), "ink", shade="point")

    y = 7.64
    for text, x0, x1 in (("MADE", 40.59, 34.82), ("IN", 33.45, 31.39), ("GERMANY", 30.22, 19.86), ("BY", 18.69, 15.94)):
        m.mesh(label(fit(text, 1.26, 0.2, x0 - x1), ((x0 + x1) / 2, y, BACK), "-z"), "ink", shade="point")
    m.mesh(label(rollei(1.92), (14.57, 6.9, BACK), "-z"), "inkmaker", shade="point")


def slotted(m, at, radius, height, angle):
    """A turned screw head on the back with a slot that is cut from either side but not through the middle."""
    x, y, z = at
    m.turn([(radius, -0.1), (radius, height - 0.14), (radius - 0.16, height), (0, height + 0.03)], "centre", at=at, axis="-z", bevel=0.02, marks=0.7, segments=64)
    for a in (angle, angle + 180):
        c, s = rays(a)
        gap = shapely.affinity.rotate(sg.box(radius - 0.72, -0.33, radius - 0.03, 0.33), a, origin=(0, 0))
        m.mesh(place(flat(gap), at=(x, y, z - height - 0.035), matrix=REARWARD), "void", shade="point")


def eyepiece(m):
    x0, x1, y0, y1 = 24.2, 45.1, 46.0, 62.95
    x, y, wide, high = EYE
    frame = block(x0, x1, y0, y1, BACK - 1.15, BACK + 0.4)
    frame = soft(frame, edges_in(frame, z=(BACK - 1.15, BACK + 0.4), y=(y1, y1)) + edges_in(frame, x=(x0, x0), y=(y1, y1)) + edges_in(frame, x=(x1, x1), y=(y1, y1)), 0.9)
    frame = soft(frame, edges_in(frame, z=(BACK - 1.15, BACK - 1.15)), 0.35)
    opening = slot2d(wide, high, 0.25, at=(x, y))
    frame -= face_on(opening, BACK - 3, BACK + 2)
    inside = edges_in(frame, x=(x - wide / 2 - 0.1, x + wide / 2 + 0.1), y=(y - high / 2 - 0.1, y + high / 2 + 0.1), z=(BACK - 1.15, BACK - 1.15))
    if m.hero:
        try:
            frame = chamfer(inside, 0.5)
        except Exception:
            pass
    m.add(frame, "eyecup")
    # Looking in: a dark tunnel that lets the light in at its far end, and the bright frame floating before it
    m.mesh(place(well(wide + 0.2, high + 0.2, 17.5), at=(x, y, BACK + 0.3), matrix=np.diag([-1.0, 1, -1])), "mask")
    far = BACK + 16.5
    light = slot2d(15.4, 8.2, 1.5, at=(34.2, 55.6))
    m.mesh(place(flat(light, print=False), at=(0, 0, far), matrix=REARWARD), "eye", shade="point")
    if m.hero:
        near = BACK + 5.0
        for sx in (-1, 1):
            for sy in (-1, 1):
                cx, cy = 35.0 + sx * 5.2, 56.4 + sy * 4.2
                lines = sg.box(cx - 0.1, cy, cx + 0.1, cy + 2.1).union(sg.box(cx, cy - 0.1, cx + 3.2, cy + 0.1))
                lines = shapely.affinity.scale(lines, -sx, -sy, origin=(cx, cy))
                m.mesh(place(flat(lines), at=(0, 0, near), matrix=REARWARD), "inkframe", shade="point")


# -- Ends ------------------------------------------------------------------


def ends(m):
    # Flush pins that hold the covers together
    for side, y, z in ((-1, 59.6, -4.4), (1, 59.5, 2.6), (-1, 8.8, -1.6), (1, 8.4, 1.2)):
        m.turn([(1.12, -0.2), (1.12, 0.02), (0.95, 0.1), (0, 0.16)], "bright", at=(side * SIDE, y, z), axis="x" if side > 0 else "-x", bevel=0.02, marks=0.3, segments=28)
        m.mesh(place(flat(disc2d(1.24, inner=1.1, segments=20)), at=(side * (SIDE + 0.015), y, z), matrix=RIGHT if side > 0 else LEFT), "void", shade="point")

    # The bracket for the wrist strap: a thick plate with two round ends and a hook-shaped mouth
    upper, lower = (-1.7, 42.3), (-1.7, 30.6)
    shape = slot2d(6.2, 18.3, 2.4, at=(0.9, 36.45)).union(sg.Point(*upper).buffer(3.05, 20)).union(sg.Point(*lower).buffer(3.05, 20))
    mouth = shapely.ops.unary_union([sg.Point(-1.0, 36.5).buffer(1.9, 16), sg.box(-6, 35.1, -1.0, 37.9), sg.Point(-0.3, 34.5).buffer(1.0, 12)])
    shape = shape.difference(mouth).buffer(-0.35).buffer(0.7).buffer(-0.35)
    m.mesh(place(slab(shape, 2.2, edge=0.55, steps=4), at=(-SIDE, 0, 0), matrix=LEFT), "lever")
    m.mesh(place(slab(shape.buffer(0.45), 0.6, edge=0), at=(-SIDE + 0.45, 0, 0), matrix=LEFT), "void", shade="point")
    for z, y in (upper, lower):
        m.turn([(1.25, 0), (1.25, 0.08), (1.05, 0.2), (0, 0.32)], "bright", at=(-SIDE - 2.15, y, z), axis="-x", bevel=0.03, marks=0.3, segments=28)


# -- Base ------------------------------------------------------------------

SOCKET = (-2.1, -1.95)


def underneath(m):
    cover_plate(m)
    socket(m)
    crank(m)
    lock(m)
    shoe(m)


def cover_plate(m):
    """The steel cover over the gears, with a hole for the wheel that the crank would hit."""
    outline = brush_outline([(-20.4, 3.4), (-20.0, 5.6), (-18.6, 7.8), (-16.6, 8.9), (-14.6, 9.1), (-0.8, 9.1), (1.9, 8.5), (4.2, 7.0), (6.0, 5.55), (7.2, 5.2), (22.7, 5.2), (22.7, -3.3), (8.0, -3.3), (0, -9.0), (-13.2, -4.0), (-18.6, -1.2)])
    wheel = sg.Point(-15.2, 4.6).buffer(4.25, 32)
    m.mesh(place(slab(outline.difference(wheel), 2.4, edge=0.5, steps=4), at=(0, LOW + 0.1, 0), matrix=DOWN), "nickel")
    m.mesh(place(flat(wheel, print=False), at=(0, LOW + 0.1, 0), matrix=DOWN), "void", shade="point")
    m.turn([(3.4, 0.2), (3.4, 1.5), (3.0, 1.75), (1.2, 1.75), (1.2, 2.4), (0, 2.4)], "contact", at=(-15.2, LOW, 4.6), axis="-y", teeth=(18, 0.7, 0.2, 1.6, "scallop"), marks=0)
    m.mesh(place(slab(sg.box(8.5, -11.2, 23.4, -3.0), 0.5, edge=0.1), at=(0, LOW + 0.05, 0), matrix=DOWN), "nickel")
    rivet(m, 11.75, 0.75, 2.3, 1.36)


def brush_outline(points):
    return sg.Polygon(points).buffer(-0.35, 6).buffer(0.35, 6)


def rivet(m, x, z, y, radius):
    m.turn([(radius, 0), (radius - 0.06, 0.04), (0, 0.05)], "centre", at=(x, y, z), axis="-y", bevel=0, marks=0.2, segments=30)
    m.mesh(place(flat(disc2d(radius + 0.1, at=(x, z), inner=radius - 0.02, segments=20)), at=(0, y - 0.012, 0), matrix=DOWN), "void", shade="point")


def socket(m):
    """The big disc with the tripod thread, and the window of the frame counter in it."""
    x, z = SOCKET
    at = (x, LOW, z)
    window = sg.Polygon([*(np.array(rays(a)) * 8.55 for a in np.linspace(237, 301.5, 14)), *(np.array(rays(a)) * 6.55 for a in np.linspace(301.5, 237, 14))])
    m.turn([(11.05, -0.2), (11.05, 3.3), (10.9, 3.6), (10.05, 4.5), (9.95, 4.58)], "bright", at=at, axis="-y", bevel=0.05, marks=0.5, segments=112)
    face = sg.Point(0, 0).buffer(9.97, 40).difference(sg.Point(0, 0).buffer(6.3, 32)).difference(window)
    m.mesh(place(slab(face, 0.5, edge=0.05), at=(x, 0.52, z), matrix=DOWN), "nickel")
    m.mesh(place(flat(window.buffer(0.2), print=False), at=(x, 0.95, z), matrix=DOWN), "film", shade="point")
    for angle, text in ((262, "36"), (281, "34")):
        shape = engraved(text, 1.05, 0.14)
        t = math.radians(angle)
        m.mesh(place(flat(turned_away(shape, angle + 90)), at=(x + 7.6 * math.cos(t), 0.93, z + 7.6 * math.sin(t)), matrix=DOWN), "ink", shade="point")
        t = math.radians(angle + 9)
        m.mesh(place(flat(disc2d(0.2, segments=8)), at=(x + 7.6 * math.cos(t), 0.93, z + 7.6 * math.sin(t)), matrix=DOWN), "ink", shade="point")
    m.turn([(6.28, 3.8), (6.28, 4.5), (6.2, 4.58), (3.75, 4.58), (3.3, 4.1)], "bright", at=at, axis="-y", bevel=0.04, marks=0.5, segments=72)
    thread = [(3.3, 4.1)]
    for i in range(3):
        d = 3.9 - 1.27 * i
        thread += [(3.25, d), (2.75, d - 0.5), (2.75, d - 0.65), (3.25, d - 1.15)]
    m.turn(thread, "nickel", at=at, axis="-y", bevel=0, smooth=12, marks=0.2, segments=48)
    m.turn([(3.3, 0.2), (0, 0.2)], "void", at=at, axis="-y", shade="point")


def crank(m):
    """The folded crank over the rewind spindle."""
    x, z = -33.0, -1.75
    at = (x, LOW, z)
    m.turn([(10.75, -0.2), (10.6, 0.1), (10.15, 0.95), (9.95, 1.0), (9.8, 0.7)], "bright", at=at, axis="-y", bevel=0.05, marks=0.5, segments=96)
    m.turn([(9.85, 0.4), (9.85, 1.2), (9.6, 1.4), (4.0, 1.4)], "contact", at=at, axis="-y", bevel=0.06, marks=0.1, segments=96)
    m.turn([(3.7, 0.9), (3.7, 1.85), (3.55, 1.95), (0, 1.97)], "centre", at=(-34.5, LOW, -1.5), axis="-y", bevel=0.03, marks=0.2, segments=56)
    for angle in (68, 292):
        gap = shapely.affinity.rotate(sg.box(1.7, -1.05, 3.66, 1.05), angle, origin=(0, 0))
        m.mesh(place(flat(gap, print=False), at=(-34.5, LOW - 1.99, -1.5), matrix=DOWN), "void", shade="point")
    # The arm is a fork around the spindle, with a pressed field and the pin of the knob
    outer = [(-37.4, 4.5), (-32.2, 6.35), (-31.2, 6.65), (-15.4, 6.7), (-13.6, 6.1), (-12.7, 4.6), (-12.75, 3.2), (-13.8, 1.7), (-16.6, 0.0), (-25.0, -5.3), (-28.0, -7.3), (-32.5, -9.3), (-33.9, -6.4)]
    inner = [(-32.4, -5.7), (-30.7, -5.0), (-29.6, -3.0), (-31.6, -1.6), (-31.8, -0.4), (-30.9, 0.7), (-33.8, 2.3), (-36.7, 2.0)]
    arm = sg.Polygon([*outer, *inner]).buffer(-0.25).buffer(0.5, 6).buffer(-0.25, 6)
    field = sg.Polygon([(-29.2, 4.4), (-21.2, 4.4), (-19.6, 0.8), (-20.6, -0.6), (-26.6, -4.0), (-27.8, -2.6)]).buffer(-0.8).buffer(0.8, 8)
    y = LOW - 2.2
    m.mesh(place(slab(arm.difference(field), 1.0, edge=0.2), at=(0, y, 0), matrix=DOWN), "lever")
    m.mesh(place(slab(field.buffer(0.05), 0.75, edge=0.05), at=(0, y, 0), matrix=DOWN), "lever")
    m.turn([(0.95, 0), (0.95, 0.1), (0.8, 0.16), (0.5, 0.16), (0.45, 0.02)], "bright", at=(-16.4, y - 1.0, 3.2), axis="-y", bevel=0.02, segments=24)
    m.mesh(place(flat(disc2d(0.46, at=(-16.4, 3.2), segments=12)), at=(0, y - 1.03, 0), matrix=DOWN), "void", shade="point")


def lock(m):
    """The latch of the back beside the socket."""
    shape = sg.Polygon([(8.0, -8.5), (9.3, -5.6), (10.8, -3.6), (19.3, -3.3), (20.5, -4.6), (21.0, -7.0), (20.9, -8.8), (20.2, -11.8), (11.0, -11.9), (9.6, -10.5)]).buffer(-0.6).buffer(0.6, 6)
    m.mesh(place(slab(shape, 2.85, edge=0.4, steps=3), at=(0, 3.9, 0), matrix=DOWN), "lever")
    m.mesh(place(slab(sg.Point(11.7, -7.9).buffer(2.3, 28), 0.1, edge=0.05), at=(0, 1.08, 0), matrix=DOWN), "contact", shade="point")
    if m.hero:
        for k in range(7):
            m.mesh(place(slab(slot2d(3.6, 0.5, 0.22, at=(17.95, -8.0 + 0.95 * (k - 3))), 0.32, edge=0.2), at=(0, 1.1, 0), matrix=DOWN), "lever", shade="point")


def shoe(m):
    """The accessory shoe. Flashes slide in from the back and stand on the ribbed floor."""
    z0, z1, floor, low = -10.8, 9.7, 3.4, 0.55
    m.add(block(23.4, 43.8, floor + 0.1, LOW + 0.3, z0, z1), "shoe")
    if m.hero:
        x0, x1 = 28.0, 39.4
        count = 24
        pitch = (x1 - x0) / count
        quads = []
        for i in range(count):
            a, b = x0 + pitch * i, x0 + pitch * (i + 1)
            c, d = a + pitch * 0.3, a + pitch * 0.62
            line = [(a, floor), (c, floor), (c + 0.03, floor + 0.12), (d, floor + 0.12), (d + 0.03, floor), (b, floor)]
            for (xa, ya), (xb, yb) in zip(line, line[1:]):
                quads.append([(xa, ya, z1), (xa, ya, z0), (xb, yb, z0), (xb, yb, z1)])
        m.mesh(faces(quads, 5), "shoe", shade="point")
    for side, wall, lip in ((-1, 23.2, 26.95), (1, 43.95, 39.45)):
        line = [(wall, LOW + 0.2), (wall, low + 0.9), (wall - side * 0.28, low + 0.28), (wall - side * 0.95, low), (lip, low), (lip, low + 0.8), (wall - side * 0.95, low + 0.82), (wall - side * 0.8, low + 0.95), (wall - side * 0.8, LOW + 0.2)]
        rail = extrude(solid2d(sg.Polygon(line), Plane(origin=(0, 0, z0))), amount=z1 - z0 - 0.4, dir=(0, 0, 1))
        m.add(soft(rail, edges_in(rail, y=(low, low), x=(lip, lip)), 0.15), "shoe")
        m.turn([(0.36, 0), (0.3, 0.04)], "void", at=(lip - side * -1.2, low - 0.0, 6.3), axis="-y", shade="point", segments=12)
    m.mesh(place(slab(sg.box(-5.0, 1.6, 7.7, 2.9), 0.25, edge=0.05), at=(27.35, 0, 0), matrix=RIGHT), "nickel", shade="point")
    # The contact, a black key with a steel middle
    key = sg.Point(34.1, -0.75).buffer(3.5, 32).union(sg.box(32.05, -10.9, 36.15, -3.0))
    m.mesh(place(slab(key, 0.45, edge=0.1), at=(0, floor + 0.05, 0), matrix=DOWN), "contact")
    m.turn([(1.9, 0), (1.9, 0.12), (1.75, 0.25), (0, 0.3)], "centre", at=(34.15, floor - 0.4, -0.75), axis="-y", bevel=0.03, marks=0.3, segments=40)
    for x in (29.85, 38.2):
        rivet(m, x, -9.2, floor, 1.27)
    m.turn([(1.0, 0), (1.0, 2.0), (0.8, 2.3), (0, 2.35)], "shoe", at=(34.0, floor, 8.0), axis="-y", bevel=0.05, marks=0.2, segments=28)
