"""
Nikkor-S Auto 50 mm f/1.4 for the Nikon F (1962), focused at infinity and set to f/4.

Measured from studio photos of two copies: heights and radii from their outlines, the scales
from the barrel laid out flat, the mount from a photo of the back. The serial number is made up.

The lens itself is the function nikkor, which the Nikon F uses as well. Heights are counted from
the plane of the mount toward the front. Angles are counted from the index, in degrees, and
grow to the right for someone who looks at the scales the right way up.
"""

from kit import *
from kit import _soften
from parts import *

LENS_ZONES = {
    "lens": "satin-black~0.70#0d0b0b",
    "lenscone": "enamel-deep#404142",
    "lenssilver": "chrome#dedde1",
    "steel": "steel#cbc9c4",
    "black": "satin-black",
    "inner": "lens-black~0.45#0d0b0f",
    "void": "void",
    "markbare": "steel",
    "inklens": "ink-white#e0d7ca",
    "inkfront": "ink-white#e9e4d6",
    "inkmakerlens": "ink-white#e9e4d6",
    "inkmodellens": "ink-white#e9e4d6",
    "inkyellow": "ink-yellow#d3bb30",
    "inkblue": "ink-blue#4a90c4",
    "inkpink": "ink-red#d97f98",
    "inkleaf": "ink-green#5b9f79",
    "inkdark": "ink-black",
}

ZONES = LENS_ZONES | {
    "mount": "chrome-bright",
    "lever": "gunmetal#8f9094",
    "inkrearwall": "void~0.2#4b374e",
    "inkrearring": "void~0.2#5a465c",
    "inkrearcone": "void~0.2#756068",
    "inkreardisc": "void~0.2#bd968b",
    "inkreardisc1": "void~0.2#b69189",
    "inkreardisc2": "void~0.2#af8b87",
    "inkreardisc3": "void~0.2#a88585",
    "inkreardisc4": "void~0.2#a07f83",
    "inkreardisc5": "void~0.2#987881",
    "inkrearshine": "void~0.2#bf9f97",
    "inkreargleam": "void~0.2#cbada6",
    "inkrearglint": "void~0.2#dfcdcc",
}

FACTORY = "two-tone"
BLACK = "satin-black"
ROLES = {
    "metal": ["lenssilver"],
    "base": ["lens", "lenscone"],
    "ink": ["inklens", "inkdark"],
}

ALONE = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Stands the lens on its mount with the index toward the viewer."""


def build(m):
    # It stands on the higher part of the collar around the rear glass
    at = (0, 8.9, 0)
    nikkor(m, at, "y")
    mount(m, at)


# -- Shapes ------------------------------------------------------------------


def closed(shape, thick, **options):
    """A slab that can be seen from behind as well."""
    v, n, f = flat(shape, print=False)
    return merge([slab(shape, thick, **options), (v, -n, f[:, ::-1])])


def slit(radius, height, turn):
    """The dark bottom of the slot in a screw."""
    bar = sg.box(-radius * 0.93, -radius * 0.12, radius * 0.93, radius * 0.12)
    return place(flat(shapely.affinity.rotate(bar, turn, origin=(0, 0))), at=(0, 0, height * 0.25 + 0.02))


def curved(r0, r1, z0, z1, a0, a1, step=3.0):
    """A block bent around the axis, from radius r0 to r1 and from a0 to a1 degrees."""
    count = max(int(math.ceil((a1 - a0) / step)), 1)
    t = np.radians(np.linspace(a0, a1, count + 1) + 90)
    at = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    quads = []
    for a, b in zip(t, t[1:]):
        quads.append([at(r1, a, z0), at(r1, b, z0), at(r1, b, z1), at(r1, a, z1)])
        quads.append([at(r0, b, z0), at(r0, a, z0), at(r0, a, z1), at(r0, b, z1)])
        quads.append([at(r0, a, z1), at(r1, a, z1), at(r1, b, z1), at(r0, b, z1)])
        quads.append([at(r1, a, z0), at(r0, a, z0), at(r0, b, z0), at(r1, b, z0)])
    quads.append([at(r0, t[0], z0), at(r1, t[0], z0), at(r1, t[0], z1), at(r0, t[0], z1)])
    quads.append([at(r1, t[-1], z0), at(r0, t[-1], z0), at(r0, t[-1], z1), at(r1, t[-1], z1)])
    return faceted(np.array(quads))


def faceted(quads, smooth=32):
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def milled(columns, foot, top, slope, inner, end):
    """
    A ring whose radius changes along its circumference, such as a grip. columns are (angle, radius).
    Its side stands between foot and top and goes over into a cone that rises by slope for every
    millimetre toward the axis, until radius end. Where the side is cut deeper it reaches higher.
    """
    widest = max(r for _, r in columns)
    rows = []
    for a, r in columns:
        t = math.radians(90 + a)
        profile = [(inner, foot), (r, foot), (r, top + (widest - r) * slope), (end, top + (widest - end) * slope)]
        rows.append([(q * math.cos(t), q * math.sin(t), z) for q, z in profile])
    grid = np.array(rows).transpose(1, 0, 2)
    a, b, c, d = grid[:-1, :-1], grid[:-1, 1:], grid[1:, :-1], grid[1:, 1:]
    return faceted(np.stack([a, b, d, c], 2).reshape(-1, 4, 3))


HALF = 7.35
"""Half the angle of a smooth facet between two ribbed parts of a grip."""


def facet(centre, radius, middle, a0=-HALF, a1=HALF, steps=8):
    """A shallow hollow in a grip, deepest at its centre."""
    return [(centre + q, middle + (radius - middle) * (q / HALF) ** 2) for q in np.linspace(a0, a1, steps + 1)]


RIBS, DEEP = 11, 0.24


def ribbed(start, radius, hero=True):
    """The ribbed part that follows a facet."""
    wide = 30 - 2 * HALF
    if not hero:
        return [(start + wide / 2, radius)]
    pitch, out = wide / RIBS, []
    for i in range(RIBS):
        a = start + i * pitch
        out += [(a + 0.02, radius), (a + 0.56 * pitch, radius), (a + 0.78 * pitch, radius - DEEP)]
    return out


def ribbon(points, normals, width, keep=None):
    """A narrow strip along a line on a surface: the bare metal of a worn edge."""
    p, n = np.array(points, float), np.array(normals, float)
    along = np.gradient(p, axis=0)
    side = np.cross(n, along)
    side *= np.asarray(width).reshape(-1, 1) / 2 / np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    v = np.concatenate([p - side, p + side]) + np.tile(n, (2, 1)) * 0.03
    k = np.arange(len(p) - 1)
    if keep is not None:
        k = k[np.asarray(keep)[:-1] & np.asarray(keep)[1:]]
    f = np.concatenate([np.stack([k, k + 1, k + len(p)], 1), np.stack([k + 1, k + len(p) + 1, k + len(p)], 1)])
    out = np.tile(n, (2, 1))
    if len(f):
        wrong = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), out[f].mean(1)) < 0
        f[wrong] = f[wrong][:, ::-1]
    return v, out, f


def fitted(text, tall, stroke, long, spacing=0.2):
    """A figure or word with a given height and length over all, in strokes of one width."""
    draw = lambda wide: engraved(text, tall - stroke, stroke, spacing=spacing, width=wide)
    size = lambda shape: shape.bounds[2] - shape.bounds[0]
    a, b = size(draw(0.6)), size(draw(1.2))
    shape = draw(float(np.clip(0.6 + 0.6 * (long - a) / max(b - a, 1e-6), 0.4, 2.2)))
    x0, _, x1, _ = shape.bounds
    return shapely.affinity.translate(shape, -(x0 + x1) / 2, 0)


def stop(text, long):
    """An f number. What follows the point is smaller."""
    tall, small, stroke = 2.97, 2.47, 0.32
    if "." not in text:
        return fitted(text, tall, stroke, long)
    first, rest = text.split(".")
    one = engraved(first, tall - stroke, stroke, width=0.95 if first != "1" else 1.1, align="left")
    two = shapely.affinity.translate(engraved(rest, small - stroke, stroke, width=0.95, align="left"), 0, -(tall - small) / 2)
    dot = sg.Point(0, 0).buffer(stroke * 0.56, 4)
    one = shapely.affinity.translate(one, -one.bounds[0], 0)
    two = shapely.affinity.translate(two, long - two.bounds[2], 0)
    dot = shapely.affinity.translate(dot, (one.bounds[2] + two.bounds[0]) / 2, -tall / 2 + stroke * 0.56)
    return shapely.affinity.translate(shapely.ops.unary_union([one, two, dot]), -long / 2, 0)


# -- The lens ------------------------------------------------------------------

# Angle and length of each figure. The lens is set to infinity
FEET = [("feet", -22.7, 5.5), ("30", 8.3, 2.76), ("15", 17.4, 2.3), ("10", 26.6, 2.32), ("7", 37.3, 1.26), ("5", 54.7, 1.34), ("4", 69.6, 1.5), ("3.5", 80.9, 2.9), ("3", 96.2, 1.32), ("2.5", 119.7, 3.05), ("2", 153.9, 1.28)]
METRES = [("10", 7.8, 2.32), ("5", 15.7, 1.32), ("3", 27.0, 1.3), ("2", 40.8, 1.3), ("1.7", 48.8, 2.58), ("1.5", 56.1, 2.5), ("1.2", 71.1, 2.55), ("1", 87.0, 0.8), ("0.8", 112.2, 3.0), ("0.7", 132.1, 2.97), ("0.6", 157.7, 3.0)]
# The stops with their colours, which return in the lines for the depth of field
STOPS = [("16", -30.0, 3.08, "inkblue"), ("11", -22.6, 2.47, "inkyellow"), ("8", -15.0, 1.6, "inkpink"), ("5.6", -7.9, 3.24, "inklens"), ("4", -0.2, 2.03, "inkleaf"), ("2.8", 7.1, 3.39, "inklens"), ("2", 14.4, 1.4, "inklens"), ("1.4", 22.5, 3.1, "inklens")]
DEPTH = [(4.0, "inkleaf"), (8.0, "inkpink"), (11.0, "inkyellow"), (16.0, "inkblue")]
# Words on the ring around the glass, as (text, angle, degrees they cover, zone). They run clockwise from the front
NAME = [
    ("NIKKOR-S", 55.4, 54.1, "inkmakerlens"),
    ("Auto", 8.3, 20.5, "inkmodellens"),
    ("1:1.4", -23.0, 21.9, "inkfront"),
    ("f=50mm", -61.7, 39.5, "inkfront"),
    ("Nippon", -111.2, 33.7, "inkmakerlens"),
    ("Kogaku", -151.3, 33.6, "inkmakerlens"),
    ("Japan", 167.6, 31.2, "inkfront"),
    ("No.", 134.1, 14.9, "inkmodellens"),
    ("572816", 108.5, 34.0, "inkmodellens"),
]


def nikkor(m, at=(0, 0, 0), axis="z"):
    """The lens on a mount whose plane goes through at: with axis "z" on a camera, with "y" on its own."""
    lay = Lay(m, np.array(at, float), axis)
    aperture_ring(lay)
    prong(lay)
    scale_ring(lay)
    focus_ring(lay)
    front(lay)


class Lay:
    """Places parts of the lens, which are drawn around +Z with the index at the top."""

    def __init__(self, m, at, axis):
        self.m, self.at, self.axis = m, at, axis
        self.way = ALONE if axis == "y" else np.eye(3)

    def turn(self, profile, zone, **options):
        self.m.turn(profile, zone, at=self.at, axis=self.axis, **options)

    def on(self, mesh, zone, shade="point", marks=0.0):
        turned = (np.asarray(self.at, float), self.way @ [0, 0, 1.0], marks) if marks else None
        self.m.mesh(place(mesh, at=self.at, matrix=self.way), zone, shade=shade, turned=turned)

    def mark(self, shape, radius, z, angle, zone):
        self.on(around(shape, radius, z, at_angle=90 + angle), zone)

    def stud(self, mesh, radius, z, angle, zone):
        """Something that stands on the barrel and points away from the axis."""
        t = math.radians(90 + angle)
        out = np.array([math.cos(t), math.sin(t), 0])
        self.on(place(mesh, at=out * radius + [0, 0, z], matrix=np.column_stack([[-out[1], out[0], 0], [0, 0, 1.0], out])), zone)

    def screw(self, size, radius, z, angle, turn, zone="steel", height=0.12):
        self.stud(screw(size, height=height, turn=turn), radius, z, angle, zone)
        self.stud(slit(size, height, turn), radius, z, angle, "inkdark")


def aperture_ring(lay):
    m = lay.m
    # Skirt, the band with the grips and the ring with the figures
    lay.turn([(29.9, 2.6), (29.9, -0.5), (30.1, -0.7), (31.65, -0.7), (31.8, -0.55), (31.8, 3.95), (32.1, 4.02), (32.1, 8.38), (31.9, 8.5)], "lens", bevel=0.08, marks=0.25)
    lay.turn([(31.8, 8.4), (32.0, 8.55), (32.0, 12.6), (31.85, 12.72), (31.0, 12.75)], "lens", bevel=0.06, marks=0.25)
    lay.turn([(31.0, 12.8), (31.85, 12.85), (31.85, 14.4)], "black", bevel=0.04)
    # Seven ribbed parts with hollows between them, all round but under the figures
    radius, middle = 33.45, 32.15
    columns = facet(94.6, radius, 32.0, a0=0, steps=5)
    for i in range(7):
        start = 94.6 + 30 * i + HALF
        columns += ribbed(start, radius, m.hero)
        columns += facet(94.6 + 30 * (i + 1), radius, 32.0 if i == 6 else middle, a1=0 if i == 6 else HALF, steps=5 if i == 6 else 8)
    lay.on(milled(columns, 5.2, 7.8, 0.83, 31.9, 31.9), "lens", shade="atlas")
    if m.hero:
        for i in range(7):
            worn_edges(lay, 94.6 + 30 * i, radius, middle, 5.2, 7.8, 0.83, seed=60 + i, first=i > 0, last=True)
    for text, a, long, zone in STOPS:
        lay.mark(stop(text, long), 32.0, 10.42, a, zone)
    lay.screw(1.38, 31.95, 10.1, 153.3, 17, height=0.5)


def prong(lay):
    """The coupling to the light meter: a plate with two ears and a slot for its pin, under 5.6."""
    a = -7.6
    turn = rotation(a)
    ears = sg.Polygon([(-6.6, 31.0), (-6.6, 31.95), (-1.6, 36.7), (1.6, 36.7), (6.6, 31.95), (6.6, 31.0)])
    ears = ears.difference(sg.Point(0, 33.75).buffer(1.15, 8).union(sg.box(-1.15, 33.75, 1.15, 40)))
    lay.on(place(closed(ears.buffer(-0.12, 3).buffer(0.12, 3), 0.82, edge=0.08, steps=1), at=(0, 0, 2.82), matrix=turn), "steel")
    lay.on(curved(31.6, 32.68, -0.7, 3.62, a - 11.65, a + 11.65), "steel")
    lay.mark(sg.box(-6.75, -0.2, 6.75, 0.2), 31.8, 3.82, a, "void")
    for q, turned in ((-7.9, -25), (8.0, 12)):
        lay.screw(1.2, 32.66, 0.92, a + q, turned)


def scale_ring(lay):
    """The silver ring with the index, the depth of field and the knurled edge that holds the lens."""
    m = lay.m
    lay.turn([(31.2, 18.4), (31.2, 25.3)], "lenssilver", bevel=0, marks=0.3)
    radius, count = 33.17, 264
    pitch = 360 / count
    columns = [(q, radius) for q in np.linspace(0, 360, 49)]
    if m.hero:
        columns = [c for i in range(count) for c in ((i * pitch, radius), ((i + 0.5) * pitch, radius), ((i + 0.75) * pitch, radius - 0.17))] + [(360, radius)]
    lay.on(milled(columns, 14.3, 18.0, 0.33, 31.0, 31.42), "lenssilver", shade="atlas")
    # Smooth half moon with the dot for the stop
    moon = sg.Point(0, -1.6).buffer(4.4, 32).intersection(sg.box(-5, 0, 5, 3))
    lay.mark(moon, radius + 0.05, 14.36, 0, "lenssilver")
    lay.mark(disc2d(0.62), radius + 0.1, 15.15, 0, "inkdark")
    for a, turned in ((61, 40), (-63.5, 80), (180, 88)):
        lay.mark(disc2d(1.0), 31.2, 20.2, a, "void")
        lay.screw(0.88, 31.24, 20.2, a, turned, height=0.08)

    for a, zone in DEPTH:
        for s in (-1, 1):
            lay.mark(sg.box(-0.13, -1.75, 0.13, 1.75), 31.2, 23.05, s * a, zone)
    lay.mark(disc2d(0.2), 31.2, 21.35, -6.0, "inkpink")
    lay.mark(sg.Polygon([(-0.17, 3.7), (-0.17, 0.05), (-0.56, -0.5), (0, -1.55), (0.56, -0.5), (0.17, 0.05), (0.17, 3.7)]), 31.2, 21.2, 0, "inkdark")


def focus_ring(lay):
    m = lay.m
    # Distances, on a band behind the grip
    radius = 32.27
    lay.turn([(31.0, 24.9), (32.15, 24.9), (32.27, 25.02), (32.27, 32.5)], "lens", bevel=0.05, marks=0.25)
    for text, a, long in FEET:
        lay.mark(word_feet() if text == "feet" else fitted(text, 2.16, 0.34, long, 0.17), radius, 29.35, a, "inkyellow")
    for text, a, long in METRES:
        lay.mark(fitted(text, 2.16, 0.34, long, 0.17), radius, 26.74, a, "inklens")
    metre = engraved("m", 2.4, 0.34, width=1.06)
    lay.mark(shapely.affinity.translate(metre, 0, -1.08 + 0.17 + 1.2), radius, 26.74, -20.4, "inklens")
    t = np.linspace(0, 2 * math.pi, 49)
    endless = sg.LineString(np.column_stack([1.53 * np.cos(t), 0.63 * np.sin(2 * t)])).buffer(0.16)
    lay.mark(endless, radius, 26.45, -0.2, "inklens")
    made = engraved("LENS MADE IN JAPAN", 1.2, 0.28, spacing=0.42, width=1.12, align="left")
    lay.mark(shapely.affinity.translate(made, -made.bounds[2] / 2, 0), radius, 26.4, 240.5 + math.degrees(made.bounds[2] / 2 / radius), "inklens")

    # Grip: twelve hollows with ribs between them, one of them behind the index at infinity
    radius, middle = 33.6, 32.82
    columns = []
    for i in range(12):
        columns += facet(30 * i, radius, middle, steps=8 if m.hero else 4) + ribbed(30 * i + HALF, radius, m.hero)
    columns += facet(360, radius, middle, a1=-HALF, steps=1)
    lay.on(milled(columns, 32.32, 37.45, 1.25, 31.5, 32.55), "lens", shade="atlas")
    if m.hero:
        for i in range(12):
            worn_edges(lay, 30 * i, radius, middle, 32.32, 37.45, 1.25, seed=i)
    for a, turned in ((60, 65), (180, 55), (300, 110)):
        lay.screw(0.9, middle, 35.45, a, turned, "black")
    # The cone in front of it
    lay.turn([(32.56, 38.74), (32.4, 38.8), (32.52, 38.9), (32.5, 39.05), (28.95, 43.1), (28.75, 43.24), (28.35, 43.25), (28.25, 42.8)], "lenscone", bevel=0, marks=0.2)


def word_feet():
    word = engraved("feet", 1.78, 0.34, spacing=0.2, width=1.1)
    x0, _, x1, _ = word.bounds
    return shapely.affinity.scale(shapely.affinity.translate(word, -(x0 + x1) / 2, 0), 5.5 / (x1 - x0), 1, origin=(0, 0))


def worn_edges(lay, centre, radius, middle, foot, top, slope, *, seed, first=True, last=True):
    """The bare metal around a hollow of a grip and on the ends of the ribs beside it."""
    rng = np.random.default_rng(seed)

    def rough(n, share):
        """Which points along an edge have lost their paint."""
        knots = rng.uniform(0, 1, n // 2 + 3)
        return np.interp(np.arange(n) / 2, np.arange(len(knots)), knots) < share

    def edge(columns, height, lean, wide, share):
        """A worn edge that runs along the ring, at height(radius)."""
        t = np.radians([90 + a for a, _ in columns])
        r = np.array([q for _, q in columns])
        normal = np.column_stack([np.cos(t) * math.cos(lean), np.sin(t) * math.cos(lean), np.full(len(t), math.sin(lean))])
        points = np.column_stack([np.cos(t) * r, np.sin(t) * r, height(r)])
        pieces.append(ribbon(points, normal, wide * rng.uniform(0.6, 1.4, len(t)), rough(len(t), share)))

    def fine(columns, step=0.35):
        """The same line with more points, so that the wear can start and stop anywhere."""
        a, r = np.array(columns).T
        q = np.unique(np.concatenate([a, np.arange(a[0], a[-1], step)]))
        return list(zip(q, np.interp(q, a, r)))

    pieces, lean = [], math.atan2(1, slope)
    over = lambda r: top + (radius - r) * slope
    under = lambda r: np.full(len(r), foot + 0.05)
    if first:
        hollow = fine(facet(centre, radius, middle, steps=16))
        edge(hollow, over, lean, 0.11, 0.8)
        edge(hollow, under, -0.6, 0.06, 0.3)
        for a in (-HALF, HALF):
            t = math.radians(90 + centre + a)
            z = np.linspace(foot + 0.1, top, 26)
            out = np.array([math.cos(t), math.sin(t), 0])
            pieces.append(ribbon(out * radius + z[:, None] * [0, 0, 1], np.tile(out, (26, 1)), 0.12 * rng.uniform(0.6, 1.4, 26), rough(26, 0.72)))
    if last:
        ribs = fine([*ribbed(centre + HALF, radius), (centre + 30 - HALF, radius)])
        edge(ribs, over, lean, 0.1, 0.7)
        edge(ribs, under, -0.6, 0.11, 0.5)
    lay.on(merge([p for p in pieces if len(p[2])]), "markbare")


def front(lay):
    """The silver rim with its thread, the ring with the name and the glass."""
    m = lay.m
    flare = [(28.1 - 1.1 * math.sin(q), 44.0 + 1.3 * (1 - math.cos(q))) for q in np.linspace(0.1, math.pi / 2, 6)]
    lay.turn([(28.4, 42.9), (27.95, 42.95), (28.02, 43.35), (28.1, 43.45), (28.1, 43.95), *flare, (26.95, 47.2), (26.85, 47.34), (26.25, 47.35), (26.08, 47.1)], "lenssilver", bevel=0, marks=0.25)
    turns = [(26.08, 47.1)] + [(25.84 + 0.24 * (i % 2), 46.95 - 0.35 * i) for i in range(9)] if m.hero else [(26.0, 47.1)]
    lay.turn([*turns, (25.9, 43.95), (25.4, 43.85)], "lenssilver", bevel=0, marks=0.25)
    lay.turn([(25.6, 43.95), (22.95, 43.9), (22.8, 43.75)], "black", bevel=0.06, marks=0.1)
    lay.turn([(22.8, 43.85), (22.8, 42.75), (22.2, 42.7)], "inner", bevel=0.04)
    outer, inner = (22.3, 42.72), (18.82, 39.17)
    lay.turn([outer, inner, (18.72, 38.6)], "black", bevel=0.05, marks=0.08)
    slope = math.atan2(outer[1] - inner[1], outer[0] - inner[0])
    r = 20.42
    z = inner[1] + (r - inner[0]) * math.tan(slope)
    for text, a, degrees, zone in NAME:
        shape = fitted(text, 2.62, 0.4, math.radians(degrees) * r, 0.3)
        # The ring is seen at a slant, so its letters are drawn lower and then laid along it
        shape = shapely.affinity.scale(shape, 1, math.cos(slope), origin=(0, 0))
        lay.on(ring_text(shape, r, z, at_angle=90 + a, tilt=math.degrees(slope)), zone)
    # The rim of the glass, the dome in front of it
    depth = np.array([0, 0, 38.9])
    m.lens(Glass(at=tuple(float(x) for x in lay.at + lay.way @ depth), radius=18.72, axis=lay.axis, bulge=3.4, depth=26, iris=14.2, blades=6, coats=("#c4956a", "#b48762", "#a88d72"), strength=1.0))


# -- The back, only on the lens alone ------------------------------------------

GLINT = (105, 257)
"""Where the lamp is mirrored in the rear glass, in degrees."""


def rear_glass(lay):
    """
    The last glass, as the recess that one sees in it: a violet wall, and behind the hole at its end the light that
    falls through the lens. These mirror images lie as deep as they look, so they shift when the lens turns.
    """
    hero = lay.m.hero
    around = dict(bevel=0, smooth=180, marks=0, shade="point", segments=96 if hero else 24)
    rim, hole, end = (17.35, -6.35), (14.1, 0.5), (15.1, 4.2)
    wall = lambda t, inside=0.0: (rim[0] + (hole[0] - rim[0]) * t - inside, rim[1] + (hole[1] - rim[1]) * t)
    lay.turn([wall(t) for t in np.linspace(1, 0, 5 if hero else 2)], "inkrearwall", **around)
    lay.turn([end, (14.6, 2.35), hole], "inkrearcone", **around)
    steps = [(0, end[0], "inkreardisc")]
    if hero:
        edges = (end[0], 13.2, 11.6, 10, 8.2, 6, 0)
        steps = [(r0, r1, "inkreardisc" + (str(i) if i else "")) for i, (r1, r0) in enumerate(zip(edges, edges[1:]))]
    for r0, r1, zone in steps:
        lay.turn([(r, end[1]) for r in np.linspace(r0, r1, 3)], zone, **around)
    if not hero:
        return
    # The threads of the barrel show as fine rings close to the rim
    for depth in (0.45, 0.75, 1.1, 1.55, 2.2):
        t = depth / (hole[1] - rim[1])
        lay.turn([wall(t + 0.018, 0.02), wall(t, 0.02)], "inkrearring", **around)
    # A lamp is mirrored in the edge of a glass further in, as a sickle
    for wide, high, zone in ((2.0, 1.6, "inkrearshine"), (1.1, 1.55, "inkreargleam"), (0.45, 1.5, "inkrearglint")):
        t = np.linspace(0, 1, 25)
        a, inner = np.radians(GLINT[0] + (GLINT[1] - GLINT[0]) * t + 90), 10.28 - wide * np.sin(math.pi * t) ** 1.5
        at = lambda r, k: (r * math.cos(a[k]), r * math.sin(a[k]), high)
        lay.on(faceted(np.array([[at(10.3, k), at(inner[k], k), at(inner[k + 1], k + 1), at(10.3, k + 1)] for k in range(24)])), zone)


FLANGE, PLATE = 0.35, 0.35
"""How far the flange of the bayonet stands out, and how far the plate with the screws lies back."""


def mount(m, at):
    """The back as measured in the photo of it: the plate, the bayonet, and a black ring with a collar around the glass."""
    lay = Lay(m, np.array(at, float), "y")
    # Polished flange, a turned band around it and the plate with the screws, each lower than the one before.
    # Dark gaps between them, which are seen from the near side only
    lay.turn([(21.9, -FLANGE), (23.55, -FLANGE), (23.6, 0.05 - FLANGE)], "mount", bevel=0, marks=0.2)
    lay.turn([(23.6, 0.05 - FLANGE), (23.6, 0)], "inner", bevel=0)
    lay.turn([(23.6, 0), (25.15, 0), (25.2, 0.05)], "mount", bevel=0, marks=1)
    lay.turn([(25.2, 0.05), (25.2, PLATE)], "inner", bevel=0)
    lay.turn([(25.2, PLATE), (27.84, PLATE), (27.9, PLATE + 0.06), (27.96, PLATE), (28.7, PLATE), (28.75, PLATE + 0.05), (28.75, 1.8)], "mount", bevel=0, marks=0.42)
    lay.turn([(28.7, 1.6), (30.0, 1.6)], "inner", bevel=0)
    # Bayonet with its three lugs
    lay.turn([(21.5, -4.2), (21.55, -4.5), (21.84, -4.55), (21.92, -4.4), (21.92, 0.05)], "mount", bevel=0.05, marks=0.6)
    for a0, a1 in ((180, 235), (62, 119.5), (-69, -5)):
        lay.on(curved(21.7, 23.4, -4.6, -3.1, a0, a1), "mount", shade="atlas", marks=0.6)
    # The cell of the rear glass, and the collar around it. It leaves a gap at the lever, and is higher on one side
    lay.turn([(17.3, -5.9), (17.38, -6.5), (17.48, -6.6), (17.75, -6.6), (17.85, -6.5), (17.85, -4.1)], "black", bevel=0.04, marks=0.1)
    step = 3 if m.hero else 15
    lay.on(curved(18.65, 19.15, -7.5, -4.1, -119.5, 48.5, step), "black", shade="atlas")
    lay.on(curved(18.65, 19.15, -8.9, -4.1, -178.5, -119.5, step), "black", shade="atlas")
    rear_glass(lay)
    # Black ring with a fine line in it
    line = [(17.8, -4.15), (19.25, -4.15), (19.3, -4.0), (19.4, -4.0), (19.45, -4.25)]
    if not m.hero:
        lay.turn(line + [(21.55, -4.25)], "black", bevel=0, marks=0.1)
        return
    # It is cut out for the lever of the aperture, which has a small foot beside it
    lay.turn(line + [(19.45, -3.1)], "black", bevel=0, marks=0.1)
    lay.on(curved(19.45, 21.55, -4.25, -3.1, 96, 430), "black", shade="atlas")
    lay.on(curved(20.95, 21.55, -4.25, -3.1, 70, 96), "black", shade="atlas")
    lay.on(curved(19.4, 21.0, -3.2, -3.1, 69, 97), "void")
    lay.on(curved(20.0, 20.95, -5.4, -3.2, 73.2, 83.2), "lever", shade="atlas")
    lay.on(curved(19.45, 20.25, -4.9, -3.2, 84.0, 89.0), "lever", shade="atlas")
    down = lambda mesh, x, y, z: place(mesh, at=(x, y, z), axis="-z")
    for a, turned in ((0, -9), (60, -15), (120, -58), (180, 38), (240, 69)):
        t = math.radians(90 + a)
        for mesh, high, zone in ((screw(1.8, height=0.12, turn=turned), 0, "steel"), (slit(1.8, 0.12, turned), 0, "inkdark"), (flat(disc2d(1.97, inner=1.72)), 0.03, "inkdark")):
            lay.on(down(mesh, 26.5 * math.cos(t), 26.5 * math.sin(t), PLATE - high), zone)
    # The slot that takes the pin of the camera, open toward the skirt
    lay.on(down(flat(slot2d(3.8, 1.75, 0.85)), 26.8, -0.3, PLATE - 0.04), "void")
