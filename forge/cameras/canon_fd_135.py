"""
Canon Lens FD 135 mm f/2.5 S.C. (1973), black with a silver breech ring, set to infinity and f/2.5, with its
hood pushed in and the iris open.

Measured from eight studio photos of two copies: four sides, the front twice and the back twice. Their cameras
were solved together, so rings, figures, pins and levers stand where the photos have them. The serial number
on the barrel and the date code on the back are made up.

Heights are counted from the lower edge of the silver ring toward the front glass. Angles are counted from the
index line, in degrees, and grow to the right for someone who looks at the scales the right way up.
"""

from kit import *
from kit import _outward, _soften
from parts import *

ZONES = {
    "breech": "silver-paint#e2e6e9",
    "line": "silver-paint#9a9ca2",
    "barrel": "lens-black#24231f",
    "stops": "lens-black#24231f",
    "sleeve": "satin-black#2a2d29",
    "hood": "chrome-bright#525452",
    "grip": "chrome-bright#454641",
    "recess": "lens-black~0.82#0b100b",
    "thread": "black-chrome#313231",
    "nameplate": "black-chrome#3f4140",
    "plate": "satin-black#2a2a2a",
    "tube": "lens-black",
    "bore": "black-chrome#0c0c0b",
    "pin": "steel",
    "lever": "nickel",
    "strip": "silver-paint#ffffff",
    "screw": "steel#55565a",
    "red": "enamel-red#8e1a2c",
    "void": "void",
    "inkrearwall": "void#050404",
    "inkrearouter": "void#45292d",
    "inkrearmiddle": "void#7d686f",
    "inkrearinner": "void#a998a3",
    "inkwhite": "ink-white#eceae4",
    "inkorange": "ink-orange#fba648",
    "inkgreen": "ink-green#6fbf78",
    "inkred": "ink-red#a8324e",
    "inkfront": "ink-white#e6e6e4",
    "inkcode": "ink-white#c2cad0",
    "inkmakerlens": "ink-white#e6e6e4",
    "inkmodellens": "ink-white#e6e6e4",
    "inkmodelserial": "ink-white#eceae4",
    "inkshade": "void",
    "inkecho": "ink-white#50493f",
    "inkmakerecho": "ink-white#50493f",
    "inkmodelecho": "ink-white#50493f",
}

FACTORY = "black"
ROLES = {
    "metal": ["stops"],
    "base": ["barrel", "sleeve", "hood"],
    "ink": ["inkwhite", "inkmodelserial"],
    "barrel-ink": ["inkfront", "inkmakerlens", "inkmodellens"],
}

AT = np.array([0, 7.6, 0])
"""The lower edge of the silver ring. The lens stands on the tall lever of its aperture."""

UP = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Stands up what was drawn around +Z, with the index toward the viewer."""


def build(m):
    breech(m)
    band(m)
    aperture_ring(m)
    depth_sleeve(m)
    focus_ring(m)
    distances(m)
    grip(m)
    hood(m)
    name_ring(m)
    back(m)
    levers(m)
    rear_glass(m)


# -- Placing -----------------------------------------------------------------


def turn(m, profile, zone, **options):
    m.turn(profile, zone, at=AT, axis="y", **options)


def on(m, mesh, zone, **options):
    m.mesh(place(mesh, at=AT, matrix=UP), zone, **{"shade": "point", **options})


def stud(m, mesh, angle, radius, height, zone):
    """Something that stands on the barrel and points away from the axis."""
    t = math.radians(90 + angle)
    out = np.array([math.cos(t), math.sin(t), 0])
    on(m, place(mesh, at=out * radius + [0, 0, height], matrix=np.column_stack([[-out[1], out[0], 0], [0, 0, 1.0], out])), zone)


def under(m, mesh, height, zone, **options):
    """Something on the side of the mount. It is drawn face up, in the x and z of the standing lens."""
    on(m, place(mesh, at=(0, 0, height), axis="-z"), zone, **options)


def seat(angle, radius):
    """A point of the back in x and z."""
    return radius * math.sin(math.radians(angle)), radius * math.cos(math.radians(angle))


def arc(a0, a1, radius, step=3.0):
    return [seat(a, radius) for a in np.linspace(a0, a1, max(int(abs(a1 - a0) / step), 1) + 1)]


def sector(a0, a1, r0, r1, step=3.0):
    return sg.Polygon([*arc(a0, a1, r1, step), *arc(a1, a0, r0, step)])


# -- Lettering ---------------------------------------------------------------


def figure(text, high, wide, stroke):
    """One engraved sign. Height and width are measured over all, with the cut, and it sits about its middle."""
    span = lambda s: (s.bounds[2] - s.bounds[0], s.bounds[3] - s.bounds[1])
    tall = (high - stroke) ** 2 / (span(engraved(text, high - stroke, stroke))[1] - stroke)
    base = span(engraved(text, tall, stroke))[0] - stroke
    shape = engraved(text, tall, stroke, width=(wide - stroke) / base if base > 0.05 else 1.0)
    x0, y0, x1, y1 = shape.bounds
    return shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)


def row(items, radius, reading=1):
    """
    Signs around a ring as one flat shape. items are (angle, height above the middle of the row, shape);
    reading is -1 on the inside of a ring, where words run against the angle.
    """
    return shapely.ops.unary_union([shapely.affinity.translate(s, reading * math.radians(a) * radius, dy) for a, dy, s in items])


def written(m, items, radius, height, zone, *, slope=0.0, inside=False):
    shape = row(items, radius, -1 if inside else 1)
    on(m, around(shape, radius, height, at_angle=90, slope=slope, inside=inside), zone)


# -- Silver ring -------------------------------------------------------------


def openings(grow=0.0):
    """The hole in the silver ring with its three wide places for the bayonet of the camera."""
    hole = shapely.ops.unary_union([sg.Point(0, 0).buffer(25.6 + grow, 40), *(sector(a0, a1, 20, 26.9 + grow) for a0, a1 in ((-37.6, 40.6), (96.3, 150.1), (214.3, 268.5)))])
    return hole.buffer(-0.6, 5).buffer(1.2, 5).buffer(-0.6, 5) if grow == 0 else hole


def breech(m):
    fine = m.hero
    foot, top = [(29.45, 0.65), (31.2, 0.65), (31.56, 2.5), (31.72, 3.6)], [(31.72, 10.3), (31.5, 10.42), (30.4, 10.42)]
    if fine:
        turn(m, [*foot, (31.72, 3.72)], "breech", bevel=0.06, marks=0.15, shade="point")
        lines = [(31.72, 3.72, False), (31.72, 3.95, True), (31.72, 10.05, True), *((r, z, False) for r, z in top)]
        on(m, grooved(31.72, 220, lines, 0.26, half=0.34), "breech")
    else:
        turn(m, [*foot, *top], "breech")
    hole = openings()
    disc = sg.Point(0, 0).buffer(29.45, 48 if fine else 12)
    under(m, slab(disc.difference(hole if fine else hole.simplify(0.25)), 0.3, edge=0.07 if fine else 0, steps=1), 0.95, "breech", shade="atlas")
    if not fine:
        return
    turn(m, [(29.36, 0.635), (29.54, 0.635)], "line", bevel=0)
    under(m, slab(sg.Point(0, 0).buffer(28.6, 40).difference(hole.buffer(0.04)), 1.9, edge=0), 2.9, "recess")
    dome = [(0.92 * math.cos(t), 0.14 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5)]
    stud(m, lathe(dome, segments=20, bevel=0, smooth=180), -27.9, 31.49, 2.25, "red")
    for angle, way in ((-120.0, 20), (-93.6, 65)):
        stud(m, lathe([(1.12, 0), (1.12, 0.02), (0, 0.02)], segments=24, bevel=0), angle, 31.7, 8.9, "void")
        stud(m, screw(0.95, height=0.12, cross=True, turn=way, dome=0.05), angle, 31.7, 8.9, "pin")


def band(m):
    """The black band above the silver ring, with the serial number at the back."""
    turn(m, [(31.1, 10.2), (31.1, 11.1)], "void", bevel=0, segments=96)
    turn(m, [(31.0, 11.0), (32.24, 11.02), (32.32, 11.12), (32.8, 15.85), (32.7, 15.97), (32.2, 16.0)], "barrel", bevel=0.05, marks=0.1)
    digits = [(180 + (i - 2) * 3.46, 0, figure(ch, 2.85, 1.05 if ch == "1" else 1.85, 0.4)) for i, ch in enumerate("41827")]
    written(m, digits, 32.53, 13.25, "inkmodelserial", slope=-5.9)


# -- Aperture ring -----------------------------------------------------------

STOPS = 32.78
WINDOW = (-41.3, 57.0)


def grooved(radius, count, lines, depth, window=None, half=0.31):
    """
    A ring with pointed grooves cut along it, all round or but for a smooth window. lines are (r, z, cut) upward;
    where the ring gets narrower than the bottom of the grooves, they run out in a point.
    """
    pitch, angles, sink = 360 / count, [], []
    k0, k1 = 0, count - 1
    if window:
        k0, k1 = math.ceil((window[1] - 360) / pitch + half), math.floor(window[0] / pitch - half)
    for k in range(k0, k1 + 1):
        for t, cut in ((-half, 0.0), (0.0, 1.0), (half, 0.0)):
            angles.append((k + t) * pitch)
            sink.append(cut * depth)
    for a in np.linspace((k1 + half) * pitch, (k0 - half) * pitch + 360, 34 if window else 2)[1:-1]:
        angles.append(a)
        sink.append(0.0)
    t, sink = np.radians(np.array(angles) + 90), np.array(sink)
    grid = []
    for r, z, cut in lines:
        rr = np.minimum(r, radius - sink) if cut else np.full(len(t), r)
        grid.append(np.column_stack([rr * np.cos(t), rr * np.sin(t), np.full(len(t), z)]))
    quads = np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(grid, grid[1:])])
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], 28)


def aperture_ring(m):
    if m.hero:
        bevel = [(STOPS - 0.78 * t, 21.2 + 0.56 * t, True) for t in (0.0, 0.16, 0.32, 0.48, 0.64, 1.0)]
        on(m, grooved(STOPS, 230, [(32.3, 15.98, False), (STOPS - 0.04, 16.0, False), (STOPS, 16.06, False), (STOPS, 16.2, True), (STOPS, 16.35, True), *bevel, (31.0, 21.8, True)], 0.5, WINDOW, 0.36), "stops")
    else:
        turn(m, [(32.4, 16.0), (STOPS, 16.05), (STOPS, 21.2), (32.0, 21.76), (30.8, 21.8)], "stops")
    turn(m, [(31.4, 21.78), (30.2, 21.7)], "void", bevel=0, segments=96)

    ink, tall = lambda ch: figure(ch, 2.63, 0.62 if ch == "1" else 1.04, 0.36), 18.0
    dot = sg.box(-0.2, -1.31, 0.2, -0.91)
    stops = [(-1.2, "2"), (1.5, "5"), (8.3, "4"), (13.1, "5"), (15.8, "6"), (20.3, "8"), (25.2, "1"), (27.0, "1"), (31.1, "1"), (32.9, "6"), (37.2, "2"), (39.6, "2")]
    written(m, [*((a, 0, ink(ch)) for a, ch in stops), (0.15, 0, dot), (14.45, 0, dot)], STOPS, tall, "inkwhite")
    ring = shapely.affinity.scale(sg.Point(0, 0).buffer(1.0, 8), 1.15, 1.0)
    ring = ring.difference(ring.buffer(-0.36))
    focal = [(-32.0, "1", 2.75, 1.1), (-28.6, "3", 2.75, 2.05), (-24.4, "5", 2.75, 2.1), (-19.4, "m", 2.05, 2.92), (-13.9, "m", 2.05, 2.92)]
    written(m, [(47.4, -0.06, ring), *((a, (h - 2.75) / 2 + 0.02, figure(ch, h, w, 0.34)) for a, ch, h, w in focal)], STOPS, tall, "inkgreen")


# -- Scales ------------------------------------------------------------------

SLEEVE = 30.35
BARREL = 32.25


def depth_sleeve(m):
    turn(m, [(SLEEVE, 21.5), (SLEEVE, 26.8)], "sleeve", bevel=0, marks=0.1)
    index = sg.box(-0.28, 21.5 - 24, 0.28, 26.7 - 24)
    written(m, [(0, 0, index)], SLEEVE, 24, "inkorange")
    if not m.hero:
        return
    ink = lambda ch: figure(ch, 2.0, {"1": 0.5, "4": 0.96}.get(ch, 0.88), 0.32)
    figures = [(-13.1, "1"), (-11.75, "6"), (-9.0, "1"), (-7.7, "1"), (-5.1, "8"), (-2.2, "4"), (1.95, "4"), (5.1, "8"), (7.3, "1"), (8.7, "1"), (11.1, "1"), (12.5, "6")]
    lines = []
    for top, low in ((-7.7, -11.5), (-5.35, -7.7), (-3.65, -4.7), (-1.95, -1.95), (2.1, 2.1), (4.1, 4.95), (5.95, 7.9), (8.25, 11.75)):
        x0, x1 = math.radians(top) * SLEEVE, math.radians(low) * SLEEVE
        lines.append((0, 0, sg.LineString([(x0, 26.7 - 23.15), (x0, 25.62 - 23.15), (x1, 24.66 - 23.15)]).buffer(0.15, cap_style="flat", join_style="mitre")))
    written(m, [*((a, -0.08, ink(ch)) for a, ch in figures), *lines], SLEEVE, 23.15, "inkwhite")
    written(m, [(6.5, 0, sg.Point(0, 0).buffer(0.27, 6))], SLEEVE, 24.54, "inkred")


def focus_ring(m):
    """Barrel with the distances, its lip and the three little screws in it."""
    turn(m, [(SLEEVE - 0.1, 26.55), (BARREL, 26.55), (BARREL, 38.02), (33.0, 38.1), (33.95, 39.5), (33.95, 43.25), (33.2, 43.3)], "barrel", bevel=0.05, marks=0.1)
    if not m.hero:
        return
    hole = sg.Point(0, 0).buffer(1.05, 10)
    head = sg.Point(0, 0).buffer(0.86, 10)
    for angle, way in ((-60.4, 80), (60.2, 20), (180.0, 60)):
        slot = shapely.affinity.rotate(sg.box(-1, -0.16, 1, 0.16), way, origin=(0, 0))
        stud(m, flat(hole, print=False), angle, 33.98, 41.1, "void")
        stud(m, flat(head.difference(slot), print=False), angle, 34.0, 41.1, "screw")


def distances(m):
    wide = lambda ch: 1.02 if ch == "1" else 1.78
    ink = lambda ch: figure(ch, 2.81, wide(ch), 0.42)
    feet = [(-13.0, "1"), (-9.6, "0"), (-6.2, "0"), (-19.7, "5"), (-16.1, "0"), (-32.1, "3"), (-28.3, "0"), (-47.8, "2"), (-44.2, "0"), (-64.4, "1"), (-61.2, "5"), (-80.8, "1"), (-77.5, "2"), (-98.0, "1"), (-94.8, "0"), (-123.0, "8"), (-143.5, "7"), (-171.5, "6"), (147.1, "5")]
    metres = [(-10.8, "3"), (-7.0, "0"), (-20.2, "1"), (-17.0, "5"), (-29.5, "1"), (-26.2, "0"), (-39.7, "7"), (-56.6, "5"), (-71.9, "4"), (-97.7, "3"), (-121.9, "2"), (-117.1, "5"), (-154.5, "2"), (171.2, "1"), (175.7, "7"), (140.9, "1"), (145.2, "5")]
    dot = sg.Point(0, -1.18).buffer(0.25, 5)
    written(m, [*((a, 0, ink(ch)) for a, ch in feet), (8.6, -0.2, figure("f", 2.62, 1.2, 0.42)), (11.2, -0.32, figure("t", 2.38, 1.2, 0.42))], BARREL, 32.865, "inkwhite")
    endless = figure("∞", 1.96, 4.05, 0.42)
    points = [(-119.6, 0, dot), (173.2, 0, dot), (142.8, 0, dot)]
    written(m, [*((a, 0, ink(ch)) for a, ch in metres), *points, (0.1, -0.085, endless), (9.9, -0.42, figure("m", 2.05, 2.93, 0.42))], BARREL, 29.375, "inkorange")


# -- Grip and hood -----------------------------------------------------------


def pyramids(radius, z0, z1, count, rows, high, tip):
    """
    Rubber with rows of moulded pyramids, each exactly behind the next. tip is the width of the rounded end, as a
    part of the whole. The shading curves over from the four sides into the end, so the end mirrors what lies
    straight ahead: the dark of the studio in the middle of the barrel, its lights towards the edges.
    """
    dz = (z1 - z0) / rows
    column = np.arange(count) * 2 * math.pi / count

    def corner(j, u, v, r):
        a = column + u * 2 * math.pi / count
        return np.column_stack([r * np.cos(a), r * np.sin(a), np.full(count, z0 + (j + v) * dz)])

    square = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])
    mid = column + math.pi / count
    out = np.column_stack([np.cos(mid), np.sin(mid), np.zeros(count)])
    round_ = np.column_stack([-np.sin(mid), np.cos(mid), np.zeros(count)])
    steep = high / (0.5 * (1 - tip) * dz)
    unit = lambda n: n / np.linalg.norm(n, axis=-1, keepdims=True)
    # The side towards each edge of the square, then the ridges between two sides
    sides = [unit(out + steep * (round_ * x + [0, 0, y])) for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0))]
    ridges = [unit(sides[k - 1] + sides[k]) for k in range(4)]
    faces, normals = [], []
    bend = 0.5
    for j in range(rows):
        low = [corner(j, u, v, radius - high) for u, v in square]
        half = [corner(j, *(0.5 + (q - 0.5) * (tip + bend * (1 - tip))), radius - high * bend) for q in square]
        top = [corner(j, *(0.5 + (q - 0.5) * tip), radius) for q in square]
        for k in range(4):
            n = (k + 1) % 4
            flat_ = sides[k]
            edge = lambda i, part: unit(flat_ * (1 - part) + ridges[i] * part)
            faces.append(np.stack([low[k], low[n], half[n], half[k]], 1))
            normals.append(np.stack([edge(k, 0.25), edge(n, 0.25), edge(n, 0.45), edge(k, 0.45)], 1))
            faces.append(np.stack([half[k], half[n], top[n], top[k]], 1))
            normals.append(np.stack([edge(k, 0.45), edge(n, 0.45), unit(out * 1.6 + ridges[n]), unit(out * 1.6 + ridges[k])], 1))
        faces.append(np.stack(top, 1))
        normals.append(np.stack([unit(out * 1.6 + ridges[k]) for k in range(4)], 1))
    v, n = np.concatenate(faces).reshape(-1, 3), np.concatenate(normals).reshape(-1, 3)
    f = (np.arange(len(v) // 4)[:, None] * 4 + np.array([[0, 1, 2, 0, 2, 3]])).reshape(-1, 3)
    return v, n, f


def spikes(radius, z0, z1, count, rows, high):
    """The same rubber for the rack: every pyramid is four triangles that share their corners."""
    dz, step = (z1 - z0) / rows, 2 * math.pi / count
    u, w = np.meshgrid(np.arange(count), np.arange(rows), indexing="ij")
    u, w = u.ravel(), w.ravel()
    at = lambda du, dw, r: np.column_stack([r * np.cos((u + du) * step), r * np.sin((u + du) * step), z0 + (w + dw) * dz])
    tip, low = at(0.5, 0.5, radius), [at(*c, radius - high) for c in ((0, 0), (1, 0), (1, 1), (0, 1))]
    sides = np.concatenate([np.stack([low[k], low[(k + 1) % 4], tip], 1) for k in range(4)])
    normal = np.cross(sides[:, 1] - sides[:, 0], sides[:, 2] - sides[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    return sides.reshape(-1, 3), np.repeat(normal, 3, 0), np.arange(len(sides) * 3).reshape(-1, 3)


def grip(m):
    if m.hero:
        on(m, pyramids(34.42, 43.32, 78.78, 102, 19, 0.62, 0.2), "grip")
        turn(m, [(33.3, 43.28), (33.8, 43.32)], "grip", bevel=0, segments=102)
        turn(m, [(33.8, 78.78), (33.3, 78.85)], "grip", bevel=0, segments=102)
    else:
        on(m, spikes(34.42, 43.32, 78.78, 102, 19, 0.62), "grip")
    turn(m, [(33.35, 43.1), (33.35, 79.4)], "void", bevel=0, segments=64)


def hood(m):
    """Collar, the gap the hood slides in, and the hood with its three grooves."""
    turn(m, [(33.2, 79.2), (33.97, 79.22), (33.97, 81.4), (32.9, 82.81), (31.8, 82.85)], "hood", bevel=0.08, marks=0.1)
    turn(m, [(31.9, 82.7), (31.9, 85.1)], "recess", bevel=0)
    wall = [(31.8, 84.86), (32.7, 84.9)]
    for i in range(3 if m.hero else 0):
        z = 86.62 + 1.355 * i
        wall += [(32.72, z), (32.42, z + 0.38), (32.42, z + 0.65), (32.72, z + 0.95)]
    turn(m, [*wall, (32.75, 91.0), (31.3, 92.33), (31.1, 91.6)], "hood", bevel=0.06, marks=0.1)
    turn(m, [(31.1, 91.65), (31.1, 87.0), (29.65, 87.0), (29.65, 91.8)], "void", bevel=0, segments=96)
    rim = [(29.65, 91.7), (29.65, 92.2), (29.5, 92.36), (28.75, 92.36), (28.55, 92.2)]
    for i in range(5 if m.hero else 0):
        z = 92.1 - 0.75 * i
        rim += [(29.0, z - 0.4), (28.5, z - 0.75)]
    turn(m, [*rim, (28.5, 88.3)], "thread", bevel=0.03, marks=0.1)


# -- Name ring and front glass -----------------------------------------------

LOW, HIGH = (26.5, 83.4), (27.55, 88.5)
STEEP = math.degrees(math.atan2(HIGH[0] - LOW[0], HIGH[1] - LOW[1]))


def way_up(slant):
    """Radius and height on the steep name ring, measured from the glass."""
    t = slant / math.dist(LOW, HIGH)
    return LOW[0] + (HIGH[0] - LOW[0]) * t, LOW[1] + (HIGH[1] - LOW[1]) * t


WIDE = {"C": 1.8, "A": 1.94, "N": 2.1, "O": 1.87, "L": 1.3, "E": 1.75, "S": 1.85, "F": 1.6, "D": 1.9, "1": 0.95, "3": 1.7, "5": 1.7, "2": 1.7, "m": 2.3, "M": 2.3, "I": 0.35, "J": 1.3, "P": 1.83}


def on_glass(radius):
    """Height of the front glass."""
    return 83.72 + 7.9 * (1 - (radius / 26.45) ** 2)


LEAN = math.radians(8)
STEP, TALL, SLICE = 0.2, 0.55, 0.37
"""
The slats that stand on the glass and carry what its rim mirrors: how far they lean toward the middle, their
distance, their height, and the part of it that shows between two of them from 28 degrees beside the axis.
"""


def slat(radius, a, up):
    """Points on a slat at the angles a and the heights up."""
    out = radius - up * math.sin(LEAN)
    return np.column_stack([out * np.cos(a), out * np.sin(a), on_glass(radius) + up * math.cos(LEAN)])


def blind(m):
    """
    At its far rim the glass mirrors the black name ring instead of the sky. The app does not know that, so thin
    black slats stand on the rim there. They face the middle and lean toward it, which hides them from anyone who
    looks from outside or straight into the lens.
    """
    for i in range(-4, 25):
        low, top = slat(25.7 - i * STEP, np.zeros(2), np.array([0.0, TALL]))
        turn(m, [(top[0], top[2]), (low[0], low[2])], "inkshade", bevel=0, marks=0, segments=72, shade="point")


def mirrored(angle, dy, shape, radius, count=12):
    """The faint mirror image of a letter in the rim of the glass, head down, cut into the same slats."""
    tall = 2.8 / count
    shape, parts = shapely.affinity.translate(shape, 0, dy), []
    for i in range(count):
        # Every slat also carries the start of the next one, so that no gaps show from straighter ahead
        y1 = -1.4 + (i + 1) * tall
        piece = shape.intersection(sg.box(-9, y1 - TALL / SLICE * tall, 9, y1))
        if piece.area < 0.01:
            continue
        v, _, f = flat(piece, print=False)
        a = math.radians(90 + angle) - v[:, 0] / radius
        n = np.column_stack([-np.cos(a) * math.cos(LEAN), -np.sin(a) * math.cos(LEAN), np.full(len(a), -math.sin(LEAN))])
        parts.append(_outward(slat(25.66 - i * STEP, a, TALL - (y1 - v[:, 1]) * SLICE / tall), n, f))
    return merge(parts)


ECHO = {"inkfront": "inkecho", "inkmakerlens": "inkmakerecho", "inkmodellens": "inkmodelecho"}


def name_ring(m):
    turn(m, [(28.6, 88.5), HIGH, (26.35, 82.7)], "nameplate", bevel=0, marks=0.1)
    m.lens(Glass(at=(0, AT[1] + 83.7, 0), radius=26.45, axis="y", bulge=7.9, depth=12, iris=30.0, blades=8, coats=("#0e0c0a", "#554533", "#d8b38a"), strength=8.0))
    # The large pale disc that the first element mirrors is 42 mm wide and lies right behind it. The app draws
    # that disc 0.62 times as wide as the glass, so the inside is laid out for a wider one than the dome
    m.glass[-1].radius = 31.0
    radius, height = way_up(2.65)
    point = sg.Point(0, 0).buffer(0.24, 5)

    def sign(angle, ch):
        if ch == "m":
            return angle, -0.42, figure(ch, 1.96, WIDE[ch], 0.35)
        return angle, 0, figure(ch, 2.8, WIDE[ch], 0.35)

    words = {
        "inkmakerlens": [*zip((32.5, 28.3, 23.3, 18.4, 13.6), "CANON"), *zip((4.3, -0.1, -4.6, -9.3), "LENS"), *zip((217.9, 212.8, 208.6, 203.8, 198.9), "CANON")],
        "inkmodellens": [(-19.6, "F"), (-23.8, "D"), (-32.8, "1"), (-36.4, "3"), (-40.1, "5"), (-44.9, "m"), (-50.5, "m"), (-59.3, "1"), (-67.0, "2"), (-73.0, "5"), (-81.0, "S"), (-87.6, "C")],
        "inkfront": [*zip((177, 173, 168.5, 164), "LENS"), *zip((153.7, 148, 143.9, 139), "MADE"), *zip((131, 127.6), "IN"), *zip((118.3, 114.2, 109.8, 105.3, 100.6), "JAPAN")],
    }
    dots = {"inkmodellens": [(-62.9, -0.62, point), (-62.9, 0.62, point), (-70.0, -1.16, point), (-84.2, -1.16, point), (-90.8, -1.16, point)]}
    for zone, letters in words.items():
        written(m, [*(sign(a, ch) for a, ch in letters), *dots.get(zone, [])], radius, height, zone, slope=-STEEP, inside=True)
    if m.hero:
        blind(m)
        for zone, letters in words.items():
            on(m, merge([mirrored(*sign(a, ch), radius) for a, ch in letters]), ECHO[zone])
        r, h = way_up(4.6)
        written(m, [(68.2, 0, sg.box(-0.5, -0.6, 0.5, 0.6)), (-112.5, 0, sg.box(-0.5, -0.6, 0.5, 0.6))], r, h, "void", slope=-STEEP, inside=True)


# -- Back --------------------------------------------------------------------

PLATE = -1.43
SLOTS = ((113.0, 196.6, 18.3, 20.2), (-113.0, -54.0, 19.9, 21.5))


def slot(a0, a1, r0, r1):
    """A slot along an arc, with round ends."""
    half, middle = (r1 - r0) / 2, (r0 + r1) / 2
    end = math.degrees(half / middle)
    return sg.LineString(arc(a0 + end, a1 - end, middle, 2.0)).buffer(half, 6)


def back(m):
    """The black plate with its slots, the tube it closes, and the well around it with screws and a pin."""
    ring = sg.Point(0, 0).buffer(23.15, 48 if m.hero else 10).difference(sg.Point(0, 0).buffer(16.6, 40 if m.hero else 8))
    if m.hero:
        ring = ring.difference(shapely.ops.unary_union([slot(*s) for s in SLOTS]))
    under(m, slab(ring, 1.3, edge=0.1 if m.hero else 0, steps=1), PLATE + 1.3, "plate", shade="atlas")
    turn(m, [(23.05, -1.2), (23.35, -1.2)], "void", bevel=0, segments=96)
    turn(m, [(23.25, -1.1), (23.27, -1.3), (23.5, -1.3), (23.64, -1.12), (23.64, 0.9), (23.5, 1.0), (23.5, 1.9), (23.64, 2.0), (23.64, 4.6)], "tube", bevel=0.04, marks=0.1)
    turn(m, [(23.6, 4.5), (28.4, 4.5), (28.4, 2.7)], "recess", bevel=0)

    # Ribs keep stray light off the walls of the bore
    ribs = []
    for i in range(13 if m.hero else 0):
        z = 8.1 - 0.7 * i
        ribs += [(16.95, z), (16.68, z - 0.35)]
    turn(m, [(13.9, 10.9), (14.6, 10.5), (14.85, 9.6), (15.75, 9.45), (15.95, 8.6), (16.95, 8.4), *ribs, (16.62, -1.2), (16.62, PLATE + 0.02)], "bore", bevel=0, marks=0.1, segments=88)
    if not m.hero:
        return
    for a, r, way in ((-65.0, 25.05, 30), (36.5, 25.05, 10), (178.0, 25.05, 50)):
        x, y = seat(a, r)
        under(m, place(flat(sg.Point(0, 0).buffer(1.4, 10), print=False), at=(x, y, 0)), 4.47, "void")
        under(m, place(screw(1.2, height=0.12, cross=True, turn=way), at=(x, y, 0)), 4.45, "screw")
    x, y = seat(1.5, 25.0)
    under(m, place(lathe([(0.92, 0), (0.92, 1.8), (0, 1.95)], segments=24, bevel=0.12), at=(x, y, 0)), 4.5, "pin")
    stud(m, screw(0.85, height=0.06, turn=50), 0.0, 23.62, 0.05, "screw")
    code = lettering("N603", 2.3, "ArchivoNarrow", wght=700)
    x0, y0, x1, y1 = code.bounds
    code = shapely.affinity.scale(shapely.affinity.translate(code, -(x0 + x1) / 2, -(y0 + y1) / 2), 5.6 / (x1 - x0), 2.3 / (y1 - y0), origin=(0, 0))
    on(m, place(flat(code), at=(0, 19.05, PLATE - 0.04), axis="-z"), "inkcode")


def bent(a0, a1, r0, r1, low, high):
    """A strip bent around the axis on edge. low and high are its heights at a0 and a1, as pairs."""
    count = max(int(math.ceil(abs(a1 - a0) / 2.5)), 1)
    ring = lambda r, h: np.array([[r * math.cos(t), r * math.sin(t), z] for t, z in zip(np.radians(90 + np.linspace(a0, a1, count + 1)), np.linspace(*h, count + 1))])
    a, b, c, d = ring(r1, low), ring(r1, high), ring(r0, high), ring(r0, low)
    quads = [np.stack([p[:-1], p[1:], q[1:], q[:-1]], 1) for p, q in ((a, b), (b, c), (c, d), (d, a))]
    quads += [np.stack([a[0], b[0], c[0], d[0]])[None], np.stack([a[-1], d[-1], c[-1], b[-1]])[None]]
    quads = np.concatenate(quads)
    # high may lie below low, which turns the strip inside out
    if np.einsum("ij,ij->", np.cross(quads[:, 0], quads[:, 1]), quads[:, 2]) + np.einsum("ij,ij->", np.cross(quads[:, 0], quads[:, 2]), quads[:, 3]) < 0:
        quads = quads[:, ::-1]
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], 30)


def levers(m):
    """What couples the lens to the camera: two pins and two levers, each on a strip that slides in its slot."""
    flat_ = lambda h: (h, h)
    steps = [(171.7, 186.8, (0.6, 0.6), (-1.85, -4.65)), (186.8, 195.7, (0.6, 0.6), (-7.6, -7.55))]
    for a0, a1, low, high in steps:
        on(m, bent(a0, a1, 19.08, 20.0, low, high), "lever")
    on(m, bent(-62.2, -55.3, 20.1, 21.08, flat_(0.6), flat_(-2.92)), "pin")
    for a, r, size in ((-133.0, 21.0, 1.9), (78.4, 20.95, 1.32)):
        x, y = seat(a, r)
        under(m, place(lathe([(size, 0), (size, 1.5), (0, 1.52)], segments=36 if m.hero else 10, bevel=0.14), at=(x, y, 0)), PLATE, "pin")
    if not m.hero:
        return
    under(m, flat(sector(111, 172, 19.0, 20.1), print=False), -0.5, "strip")
    under(m, flat(sector(-115, -62, 20.1, 21.3), print=False), -0.5, "strip")
    turn(m, [(17.5, 0.7), (22.9, 0.7)], "void", bevel=0, segments=96)


def rear_glass(m):
    """
    The last glass mirrors the open end of the lens three times, each time deeper. Every disc lies as deep
    as its mirror image, so the three shift against each other when the lens turns. Mirror images do not shade
    each other, which is why they are in zones for print. The notch is that of the ring that holds the glass.
    """
    options = dict(bevel=0, marks=0, segments=72 if m.hero else 24)
    if not m.hero:
        turn(m, [(0, 12.0), (14.2, 12.0)], "inkrearouter", **options)
        return
    turn(m, [(13.6, 18.6), (14.2, 18.6), (14.2, 10.6)], "inkrearwall", **options)
    turn(m, [(11.3, 21.6), (17, 21.6), (17, 18.7)], "inkrearouter", **options)
    turn(m, [(9.0, 25.4), (17, 25.4), (17, 21.7)], "inkrearmiddle", **options)
    turn(m, [(0, 25.4), (9.0, 25.4)], "inkrearinner", **options)
    for r0, r1, height, zone in ((11.55, 13.7, 18.58, "inkrearwall"), (9.6, 11.35, 21.58, "inkrearouter"), (7.45, 9.05, 25.35, "inkrearmiddle")):
        under(m, flat(sector(-171.5, -160.0, r0, r1), print=False), height, zone)
