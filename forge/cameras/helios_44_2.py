"""
KMZ Helios 44-2, 58 mm f/2 with M42 thread, black, with the green scale for depth of field and yellow
distances. Focused at 2.6 m, the preset ring between f/2.8 and f/4.

Measured from a studio photo of one lens lying on its side (rings, scales, name, front) and from photos of
two more copies that show the barrel, the back scale, the mount and the front. The serial number is made up.

Heights are counted from the flange toward the front. Angles are counted from the red triangle, in degrees,
and grow to the right for someone who looks at the scales the right way up.
"""

from kit import *
from kit import _soften
from parts import *

ZONES = {
    "barrel": "enamel-deep#242027",
    "knurl": "enamel-deep#332629",
    "lip": "enamel-deep",
    "silver": "aluminium#f2f2f0",
    "markbare": "steel#85827d",
    "face": "matte-black~0.84#100b11",
    "cone": "lens-black#0b0b0d",
    "ridges": "satin-black#5c5c62",
    "namering": "matte-black~0.50#0c0b10",
    "void": "void",
    "thread": "enamel-deep#12151c",
    "tail": "matte-black~0.73#0c0b10",
    "rear": "cell#6a646a",
    "reardisc": "cell#806a58",
    "inkdepth": "ink-green#40d158",
    "inkindex": "ink-red#e0392c",
    "inkdistance": "ink-yellow#e6d994",
    "inkstop": "ink-white#efece4",
    "inkfront": "ink-white#ffffff",
    "inkmakerlens": "ink-white#ffffff",
    "inkmodellens": "ink-white#ffffff",
}

FACTORY = "black"
ROLES = {
    "metal": ["knurl"],
    "base": ["barrel", "lip"],
    "ink": ["inkstop", "inkdistance"],
    "barrel-ink": ["inkfront", "inkmakerlens", "inkmodellens"],
}
# With silver grips the barrel stays black, and so its figures stay light
FINISHES = {"two-tone": {"inkstop": ZONES["inkstop"], "inkdistance": ZONES["inkdistance"]}}

OUT = 1.36
"""How far the lens has moved out of its mount to focus at 2.6 m."""

ALONE = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Stands the lens on its mount with the index toward the viewer."""

AT = np.array([0, 6.5, 0])
"""The middle of the flange. The lens rests on the tube around its rear glass."""


def build(m):
    fixed, moving = Lay(m, 0), Lay(m, OUT)
    mount(fixed)
    tail(moving)
    grip(moving)
    distance_ring(moving)
    depth_ring(moving)
    preset_ring(moving)
    aperture_ring(moving)
    front(moving)


# -- Shapes ------------------------------------------------------------------


class Lay:
    """Places parts that are drawn around +Z with the index at the top."""

    def __init__(self, m, out):
        self.m, self.hero, self.at = m, m.hero, AT + [0, out, 0]

    def turn(self, profile, zone, **options):
        self.m.turn(profile, zone, at=self.at, axis="y", **options)

    def on(self, mesh, zone, shade="point"):
        self.m.mesh(place(mesh, at=self.at, matrix=ALONE), zone, shade=shade)

    def mark(self, shape, radius, z, angle, zone, slope=0.0):
        self.on(around(shape, radius, z, slope=slope, at_angle=90 + angle), zone)

    def stud(self, mesh, radius, z, angle, zone):
        """Something that stands on the barrel and points away from the axis."""
        t = math.radians(90 + angle)
        out = np.array([math.cos(t), math.sin(t), 0])
        self.on(place(mesh, at=out * radius + [0, 0, z], matrix=np.column_stack([[-out[1], out[0], 0], [0, 0, 1.0], out])), zone)


def faceted(quads, smooth=30):
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def ringed(columns, rows, smooth=30):
    """
    A ring whose radius changes along its circumference. columns are (angle, radius) all the way round,
    rows give for every radius the points (r, z) of the outline, from the foot up.
    """
    grid = []
    for a, r in columns:
        t = math.radians(90 + a)
        grid.append([(q * math.cos(t), q * math.sin(t), z) for q, z in rows(r)])
    grid = np.array(grid).transpose(1, 0, 2)
    a, b, c, d = grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]
    return faceted(np.stack([a, b, d, c], 2).reshape(-1, 4, 3), smooth)


def ribs(start, end, count, radius, deep, land=0.5):
    """Straight ribs between two angles, each with a flat top, as columns for ringed."""
    pitch, out = (end - start) / count, []
    for i in range(count):
        a = start + i * pitch
        out += [(a, radius), (a + land * pitch, radius), (a + (land + 0.16) * pitch, radius - deep), (a + 0.9 * pitch, radius - deep)]
    return out


def written(text, tall, stroke, width=0.9, spacing=0.3, slant=0.0):
    """A figure as it is cut into the ring. What follows the comma is a little smaller."""
    if "," not in text:
        return engraved(text, tall - stroke, stroke, width=width, spacing=spacing, slant=slant)
    first, rest = text.split(",")
    one = engraved(first, tall - stroke, stroke, width=width, spacing=spacing, align="left")
    two = engraved(rest, (tall - stroke) * 0.84, stroke, width=width, spacing=spacing, align="left")
    comma = sg.LineString([(0.0, 0.0), (-0.13, -0.42)]).buffer(stroke * 0.55, 3)
    x = one.bounds[2] + 0.36
    comma = shapely.affinity.translate(comma, x, -tall / 2 + stroke * 0.5)
    two = shapely.affinity.translate(two, x + 0.3 - two.bounds[0], -(tall - stroke) * 0.08)
    whole = shapely.ops.unary_union([one, comma, two])
    return shapely.affinity.translate(whole, -(whole.bounds[0] + whole.bounds[2]) / 2, 0)


def row(items, radius):
    """
    Shapes at their angles on a ring, as one flat shape to be laid around it. In one piece the
    scale stays complete on the rack, where single small figures are left out.
    """
    return shapely.ops.unary_union([shapely.affinity.translate(shape, math.radians(a) * radius, 0) for shape, a in items])


# -- The mount ---------------------------------------------------------------


def mount(lay):
    """M42 thread, the flange with its saw teeth and the dark sleeve behind it. This part does not move."""
    crests = []
    for i in range(4):
        z = -4.35 + i
        crests += [(20.95, z), (20.95, z + 0.2), (20.45, z + 0.5), (20.45, z + 0.62)]
    if not lay.hero:
        crests = [(20.95, -4.35), (20.95, -0.7)]
    lay.turn([(18.6, 0.6), (18.6, -4.7), (18.75, -4.85), (20.5, -4.85), *crests, (20.3, -0.35), (20.3, 0), (22.7, 0), (23.0, 0.12)], "thread", bevel=0, marks=0.4)
    lay.turn([(22.9, 0.1), (23.4, 0.45), (23.4, 5.1), (23.0, 5.3)], "knurl", bevel=0, teeth=(141, 0.55, 0.3, 5.3, "v"), segments=128)
    lay.turn([(23.15, 5.24), (22.6, 5.28), (22.6, 16.0)], "tail", bevel=0)


def tail(lay):
    """The tube around the rear glass, which moves with the lens."""
    steps = [q for i in range(5) for q in ((14.15 - 0.34 * i, -7.25 + 0.5 * i), (13.95 - 0.34 * i, -6.8 + 0.5 * i))] if lay.hero else [(14.1, -7.2)]
    lay.turn([(12.0, -4.7), *steps[::-1], (14.2, -7.7), (14.3, -7.8)], "tail", bevel=0, marks=0.2)
    lay.turn([(14.3, -7.8), (14.75, -7.8), (14.95, -7.55), (14.95, 0.0)], "tail", bevel=0, marks=0.2)
    lay.turn([(14.9, -1.0), (18.8, -1.0)], "void", bevel=0)
    for a in (35, 215):
        t = math.radians(a)
        lay.on(place(flat(sg.box(-0.85, -0.42, 0.85, 0.42), print=False), at=(14.55 * math.cos(t), 14.55 * math.sin(t), -7.83), matrix=rotation(90 - a) @ np.diag([1.0, -1, -1])), "void")
    for radius, z, zone in ((12.5, -4.95, "rear"), (8.4, -5.85, "reardisc")):
        dome = [(radius * math.cos(q), 1.6 * radius / 12.5 * math.sin(q)) for q in np.linspace(0, math.pi / 2, 8)]
        lay.on(place(lathe(dome, bevel=0, smooth=180, segments=64), at=(0, 0, z), axis="-z"), zone)


# -- The barrel --------------------------------------------------------------

PANEL = 13.9
"""Where the middle of a smooth panel of the grip lies. There are twelve."""


def grip(lay):
    """The ring one focuses with: smooth panels with ribbed hollows between them."""
    radius, columns = 30.9, []
    for i in range(12):
        a = PANEL + 30 * i
        columns += [(a + q, radius) for q in np.linspace(-7.6, 7.6, 6)]
        if lay.hero:
            hollow = ribs(a + 7.75, a + 22.25, 14, 0, 0.3)
        else:
            hollow = [(a + q, 0) for q in (8.2, 15, 21.8)]
        columns += [(q, radius - 0.5 - 0.45 * (1 - ((q - a - 15) / 7.25) ** 2) + r) for q, r in hollow]
    columns.append((columns[0][0] + 360, radius))
    edge = 0.13
    rows = lambda r: [(29.2, 10.34), (r - edge, 10.34), (r, 10.34 + edge), (r, 14.9 - edge), (r - edge, 14.9), (28.6, 14.9)]
    lay.on(ringed(columns, rows), "knurl", shade="atlas")
    # Its back, with a step
    lay.turn([(22.2, 13.3), (23.7, 13.3)], "void", bevel=0)
    lay.turn([(23.6, 13.4), (24.1, 11.2), (25.6, 11.2), (25.75, 10.34), (29.6, 10.34)], "barrel", bevel=0.08, marks=0.5)
    lay.turn([(28.7, 14.8), (28.7, 17.3)], "void", bevel=0)
    if lay.hero:
        lay.on(worn(radius), "markbare")
    for a in (-16.1, 103.9, 223.9):
        lay.mark(disc2d(0.98), radius, 12.7, a, "void")
        lay.stud(screw(0.72, height=0.1, turn=25, width=0.3), radius - 0.02, 12.7, a, "knurl")
        lay.stud(place(flat(sg.box(-0.68, -0.1, 0.68, 0.1), print=False), at=(0, 0, 0.09), matrix=rotation(25)), radius - 0.02, 12.7, a, "void")


def worn(radius):
    """Thin lines of bare metal along the edges of the panels, broken up as wear is."""
    rng, pieces = np.random.default_rng(44), []

    def line(a, z, wide):
        """A strip along points on the ring, with gaps where the paint has held."""
        t = np.radians(90 + a)
        p = np.column_stack([np.cos(t) * (radius + 0.02), np.sin(t) * (radius + 0.02), z])
        n = np.column_stack([np.cos(t), np.sin(t), np.zeros(len(t))])
        side = np.cross(n, np.gradient(p, axis=0))
        side *= (wide * rng.uniform(0.3, 1.0, len(t)) / 2 / np.linalg.norm(side, axis=1))[:, None]
        v = np.concatenate([p - side, p + side])
        k = np.arange(len(t) - 1)
        k = k[np.interp(k / 3, np.arange(len(t) // 3 + 2), rng.uniform(0, 1, len(t) // 3 + 2)) < 0.62]
        f = np.concatenate([np.stack([k, k + 1, k + len(t)], 1), np.stack([k + 1, k + len(t) + 1, k + len(t)], 1)])
        if len(f):
            wrong = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), np.tile(n, (2, 1))[f].mean(1)) < 0
            f[wrong] = f[wrong][:, ::-1]
            pieces.append((v, np.tile(n, (2, 1)), f))

    for i in range(12):
        a = PANEL + 30 * i
        for side in (-7.53, 7.53):
            line(np.full(22, a + side), np.linspace(10.45, 14.8, 22), 0.1)
        for z in (10.5, 14.74):
            line(np.linspace(a - 7.5, a + 7.5, 40), np.full(40, z), 0.08)
    return merge(pieces)


# Distances in metres with their angles
NEAR = [("1,5", -34.6), ("1,7", -25.2), ("2", -14.4), ("3", 5.4), ("4", 14.8), ("6", 24.1), ("10", 31.9)]
CLOSE = [("1,3", -46.8), ("1,1", -65.6), ("1", -78.0), ("0,9", -91.3), ("0,8", -110.8), ("0,7", -137.3), ("0,65", -154.8), ("0,6", -175.8), ("0,55", -201.3), ("0,5", -233.3)]


def distance_ring(lay):
    radius = 31.05
    lay.turn([(28.6, 17.1), (30.75, 17.1), (31.05, 17.4), (31.05, 27.9), (30.8, 28.35), (30.3, 28.4), (29.9, 28.4), (29.9, 27.6)], "barrel", bevel=0.05, marks=0.35, segments=160)
    figures = [(written(text, 2.2, 0.33), a) for text, a in NEAR + CLOSE] + [(disc2d(0.24), -2.5)]
    t = np.linspace(0, 2 * math.pi, 49)
    endless = sg.LineString(np.column_stack([1.9 * np.cos(t), 0.86 * np.sin(2 * t)])).buffer(0.165)
    lay.mark(row([*figures, (endless, 42.7)], radius), radius, 25.75, 0, "inkdistance")


# Stops with the angle of the figure and the angle at which its line ends
DEPTH = [("2", 5.6, 3.15), ("4", 10.8, 6.3), ("8", 16.2, 12.45), ("11", 22.3, 17.2), ("16", 29.2, 24.9)]


def depth_ring(lay):
    """The fixed ring with the index and the scale for depth of field."""
    radius = 29.8
    lay.turn([(29.8, 27.4), (29.8, 34.75), (29.65, 34.9), (29.2, 34.9)], "barrel", bevel=0.04, marks=0.3, segments=160)
    lay.turn([(29.25, 34.88), (29.25, 35.7), (28.7, 35.8), (28.7, 37.7)], "tail", bevel=0.04, marks=0.2)
    arc = math.radians(1) * radius
    lay.mark(row([(written(text, 2.3, 0.34), side * a) for text, a, _ in DEPTH for side in (-1, 1)], radius), radius, 32.9, 0, "inkdepth")
    for _, figure, line in DEPTH:
        for side in (-1, 1):
            bend = (side * line * arc, 29.7)
            start = (side * (figure - 0.9) * arc, 31.2)
            path = sg.LineString([(bend[0], 28.3), bend, start]).buffer(0.17, 3, join_style="mitre", cap_style="flat")
            lay.mark(path, radius, 0, 0, "inkdepth")
    for a in (4.45, 8.75):
        for side in (-1, 1):
            lay.mark(sg.box(-0.15, 28.3, 0.15, 29.6), radius, 0, side * a, "inkdepth")
    triangle = sg.Polygon([(-1.12, 33.95), (1.12, 33.95), (0, 31.55)])
    index = triangle.exterior.buffer(0.17, 3, join_style="mitre").union(sg.box(-0.17, 28.3, 0.17, 31.5))
    lay.mark(index, radius, 0, 0, "inkindex")
    lay.mark(engraved("Made in USSR", 1.95, 0.27, width=0.95, spacing=0.3), radius, 32.3, 180, "inkstop")


DOT = 27.5
"""Where the red dot of the preset ring stands, between 2.8 and 4."""


def preset_ring(lay):
    radius = 30.0
    lay.turn([(28.6, 37.6), (29.7, 37.6), (30.0, 37.75), (30.0, 40.95), (29.85, 41.1)], "knurl", bevel=0, teeth=(227, 0.24, 37.6, 41.1, "flat"))
    lay.turn([(29.86, 41.05), (29.05, 41.85), (28.0, 41.85), (27.8, 41.7), (27.8, 42.6)], "barrel", bevel=0.05, marks=0.4)
    lay.mark(disc2d(0.4), 29.5, 41.4, DOT, "inkindex", slope=45)


STOPS = [("16", -23.6), ("11", -16.4), ("8", -9.9), ("5,6", 0.1), ("4", 15.0), ("2,8", 36.2), ("2", 63.0)]


def aperture_ring(lay):
    """The ring that opens and closes the iris: figures on a smooth band, fine ribs all round otherwise."""
    radius, first, last = 28.5, -36.0, 74.0
    columns = [(a, radius) for a in np.linspace(first, last, 38)]
    if lay.hero:
        columns += ribs(last, first + 360, 150, radius - 0.03, 0.24)
    else:
        columns += [(a, radius - 0.12) for a in np.linspace(last + 1, first + 359, 40)]
    columns.append((first + 360, radius))
    rows = lambda r: [(28.15, 42.5), (r - 0.12, 42.5), (r, 42.62), (r, 45.35), (radius - 0.1, 45.45), (27.85, 46.1)]
    lay.on(ringed(columns, rows), "barrel", shade="atlas")
    lay.turn([(27.86, 46.09), (27.68, 46.05), (27.68, 45.8), (27.5, 45.8)], "void", bevel=0)
    lay.turn([(27.66, 45.9), (27.66, 46.15), (27.0, 46.62), (26.8, 46.62), (26.8, 46.3)], "silver", bevel=0.04, marks=0.1)
    lay.mark(row([(written(text, 2.2, 0.3), a) for text, a in STOPS], radius), radius, 44.0, 0, "inkstop")


# -- The front ---------------------------------------------------------------

# Words on the ring around the glass, as (parts with their zones, angle of the middle, degrees from the middle of
# the first letter to the middle of the last). They run clockwise as seen from the front
NAME = [
    ([("HELIOS", "inkmakerlens"), ("-44-2", "inkmodellens")], -102.2, 64.2),
    ([("2/58", "inkfront")], 172.5, 19.7),
    ([("7051846", "inkmodellens")], 72.6, 35.6),
]


def front(lay):
    m = lay.m
    # The ring with the thread for a filter and the sloping face behind it
    lay.turn([(26.85, 46.4), (26.95, 46.5), (26.95, 50.45), (26.75, 50.75), (26.55, 50.85)], "lip", bevel=0.08, marks=0.3, segments=160)
    lay.turn([(26.56, 50.85), (25.2, 50.85), (24.95, 50.6)], "face", bevel=0.05, marks=0.1)
    threads = [q for i in range(3) for q in ((24.95, 50.55 - 0.55 * i), (24.6, 50.3 - 0.55 * i))] if lay.hero else [(24.95, 50.55)]
    lay.turn([*threads, (24.75, 48.9), (24.6, 48.75)], "lip", bevel=0, marks=0.2)
    lay.turn([(24.8, 48.95), (22.25, 47.6), (22.2, 47.45)], "face", bevel=0.05, marks=0)
    # Fine steps that keep stray light away, down to the ring with the name
    top, foot, count = (22.2, 47.5), (18.85, 38.9), 14
    drop = (np.array(foot) - top) / count
    walls, treads = [], []
    for i in range(count if lay.hero else 0):
        r, z = np.array(top) + drop * i
        treads.append(lathe([(r + 0.02, z), (r - 0.24, z - 0.05)], segments=128, bevel=0))
        walls.append(lathe([(r - 0.24, z - 0.05), (r + drop[0], z + drop[1])], segments=96, bevel=0))
    if lay.hero:
        for mesh, zone in ((merge(treads), "ridges"), (merge(walls), "cone")):
            lay.on(mesh, zone)
    else:
        lay.turn([top, foot], "cone", bevel=0, marks=0)
    lay.turn([foot, (18.0, 36.0), (17.75, 36.0), (17.7, 35.45)], "cone", bevel=0, marks=0)
    outer, inner = (17.8, 35.45), (15.35, 33.35)
    lay.turn([outer, inner, (15.25, 32.9)], "namering", bevel=0.04, marks=0)
    slope = math.atan2(outer[1] - inner[1], outer[0] - inner[0])
    for parts, a, degrees in NAME:
        words(lay, parts, a, degrees, slope, 16.6, inner[1] + (16.6 - inner[0]) * math.tan(slope))
    prism(lay, slope, 16.5, inner[1] + (16.5 - inner[0]) * math.tan(slope))
    at = lay.at + [0, 32.95, 0]
    m.lens(Glass(at=tuple(float(x) for x in at), radius=15.3, axis="y", bulge=2.9, depth=24, iris=6.9, blades=8, coats=("#a8a2ba", "#c08c68", "#66707c"), strength=1.2))


def words(lay, parts, a, degrees, slope, r, z):
    """Lettering around the glass, set so that its first and last letters stand where they should."""
    tall, stroke = 2.05, 0.32
    letters = [engraved(c, tall - stroke, stroke, width=1.3, slant=16) for text, _ in parts for c in text]
    wide = np.array([s.bounds[2] - s.bounds[0] for s in letters])
    # One gap for all, so that the row gets its length
    gap = (math.radians(degrees) * r - (wide[:-1] / 2 + wide[1:] / 2).sum()) / (len(letters) - 1)
    x = np.concatenate([[0], np.cumsum(wide[:-1] / 2 + wide[1:] / 2 + gap)])
    x -= x[-1] / 2
    row = [shapely.affinity.translate(s, q - (s.bounds[0] + s.bounds[2]) / 2, 0) for s, q in zip(letters, x)]
    for text, zone in parts:
        shape = shapely.affinity.scale(shapely.ops.unary_union(row[: len(text)]), 1, math.cos(slope), origin=(0, 0))
        row = row[len(text) :]
        lay.on(ring_text(shape, r, z, at_angle=90 + a, tilt=math.degrees(slope)), zone)


def prism(lay, slope, r, z):
    """The emblem of the works: a prism with the light that bends in it."""
    body = sg.Polygon([(-2.0, -0.8), (2.0, -0.8), (2.3, 0.35), (1.9, 0.75), (-1.9, 0.75), (-2.3, 0.35)]).buffer(-0.1).buffer(0.1, 4)
    t = np.linspace(-1, 1, 15)
    ray = sg.LineString(np.column_stack([1.75 * t, 0.35 - 0.95 * t**2]))
    shape = body.exterior.buffer(0.11, 4).union(ray.buffer(0.09, 4))
    shape = shapely.affinity.scale(shape, 1, math.cos(slope), origin=(0, 0))
    lay.on(ring_text(shape, r, z, at_angle=90 - 16.4, tilt=math.degrees(slope)), "inkmakerlens")
