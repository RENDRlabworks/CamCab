"""
Carl Zeiss Planar 50 mm f/1.7 T* for Contax/Yashica (1975), focused at infinity and set to f/16.

Measured from studio photos of two copies: the cameras of six pictures were solved together
with the radius and height of every ring, the scale comes from the largest diameter of 61 mm.
The lettering was traced from the barrel and the name ring laid out flat. The serial number is
made up. 1 m, 3 ft and 0.8 m lie outside the photos and follow from the law of the scale.

Heights are counted from the end of the tube around the rear glass. Angles are counted from the
index, in degrees, and grow to the right for someone who looks at the scales the right way up.
"""

import functools

import kit
from kit import *
from kit import _soften
from parts import *

ZONES = {
    "rim": "satin-black~0.67#13131b",
    "thread": "black-chrome#24232d",
    "nameplate": "anodised#1f2130",
    "steps": "lens-black~0.7#0e0e10",
    "dark": "void~0.45#0b0b0f",
    "scale": "satin-black~0.6#0f0f13",
    "depth": "satin-black~0.50#100b11",
    "stops": "satin-black~0.6#0f0f13",
    "grip": "satin-black~0.48#0d0b10",
    "mount": "anodised#36343f",
    "tube": "lens-black#424045",
    "guard": "lens-black~0.80#272527",
    "screw": "anodised#2d2931",
    "lever": "gunmetal~0.90#0e0c0a",
    "inkrearwall": "void~0.2#2a2e3b",
    "inkrearcone": "void~0.2#56505f",
    "inkreardisc": "void~0.2#e4d5f3",
    "inkscale": "ink-white#dfe0e4",
    "inkindex": "ink-white#ccd3e2",
    "inkstops": "ink-white#dfe0e4",
    "inkfeet": "ink-orange#d8935c",
    "inkred": "ink-red#a8505a",
    "inkmakerlens": "ink-white#dcdde2",
    "inkmakerstar": "ink-red#ea3d36",
    "inkmakerplanar": "ink-white#c9cad2",  # as thin as the figures after it, so in their tone
    "inkmodellens": "ink-white#c9cad2",
}

FACTORY = "black"
# In chrome the rim and the ring for the stops are plated. The scales keep their colours on black
ROLES = {
    "metal": ["rim", "stops"],
    "ink": ["inkstops"],
    "barrel-ink": ["inkmakerlens", "inkmakerplanar", "inkmodellens"],
}

UPRIGHT = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Stands what is drawn around +Z on the table, with its top toward the viewer."""
STAND = (0, 2.12, 0)
"""The lens rests on the lever of its aperture, which is longer than the tube."""


def build(m):
    front(m)
    focus_ring(m)
    depth_ring(m)
    aperture_ring(m)
    mount(m)


# -- Shapes ------------------------------------------------------------------


def on(m, mesh, zone, shade="point", seen="both"):
    m.mesh(place(mesh, at=STAND, matrix=UPRIGHT), zone, shade=shade, seen=seen)


def ring(m, profile, zone, **options):
    """A turned part, as (radius, height) from the lower outer edge up and over the top."""
    m.turn(profile, zone, at=STAND, axis="y", **{"bevel": 0, **options})


def at(angle, radius, height):
    """A place on the lens, in the frame that UPRIGHT turns."""
    t = math.radians(90 + angle)
    return np.array([radius * math.cos(t), radius * math.sin(t), height])


def faceted(quads, smooth=32):
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def curved(r0, r1, z0, z1, a0, a1, step=4.0):
    """A block bent around the axis, from radius r0 to r1 and from a0 to a1 degrees."""
    turns = np.linspace(a0, a1, max(int(math.ceil((a1 - a0) / step)), 1) + 1)
    quads = []
    for a, b in zip(turns, turns[1:]):
        quads.append([at(a, r1, z0), at(b, r1, z0), at(b, r1, z1), at(a, r1, z1)])
        quads.append([at(b, r0, z0), at(a, r0, z0), at(a, r0, z1), at(b, r0, z1)])
        quads.append([at(a, r0, z1), at(a, r1, z1), at(b, r1, z1), at(b, r0, z1)])
        quads.append([at(a, r1, z0), at(a, r0, z0), at(b, r0, z0), at(b, r1, z0)])
    quads.append([at(a0, r0, z0), at(a0, r1, z0), at(a0, r1, z1), at(a0, r0, z1)])
    quads.append([at(a1, r1, z0), at(a1, r0, z0), at(a1, r0, z1), at(a1, r1, z1)])
    return faceted(np.array(quads))


def waffle(floor, top, z0, z1, count, rows, start):
    """
    The rubber of a grip: square pyramids with hollow edges, in straight rows around the ring.
    Their sides rise steeply from the groove and then lean toward a sharp point. start is the
    angle of one groove.
    """
    wide, high = 2 * math.pi / count, (z1 - z0) / rows
    # Half the width of a pyramid at its foot, at its shoulder and at the middle of the shoulder
    foot, shoulder, waist = 0.43, 0.395, 0.33
    deep = top - floor

    def level(half, middle, rise):
        """Eight points around the centre of a pyramid, with those between the corners pulled in"""
        h, q = half, middle
        return [(u, v, rise) for u, v in ((-h, -h), (0, -q), (h, -h), (q, 0), (h, h), (0, q), (-h, h), (-q, 0))]

    peak = (0, 0, 1.0)
    if kit._shelf:
        corner = [(-0.5, -0.5, 0), (0.5, -0.5, 0), (0.5, 0.5, 0), (-0.5, 0.5, 0)]
        cell = [[corner[i], corner[(i + 1) % 4], peak, peak] for i in range(4)]
    else:
        # The floor of the grooves, the steep foot and the sides above it
        edge, low, mid = level(0.5, 0.5, 0.0), level(foot, foot, 0.0), level(shoulder, waist, 0.34)
        cell = []
        for i in range(8):
            k = (i + 1) % 8
            cell += [[edge[i], edge[k], low[k], low[i]], [low[i], low[k], mid[k], mid[i]], [mid[i], mid[k], peak, peak]]
    cell = np.array(cell, float)
    first, quads = math.radians(90 + start) + wide / 2, []
    for j in range(rows):
        for i in range(count):
            t = first + (i + cell[..., 0]) * wide
            r = floor + deep * cell[..., 2]
            quads.append(np.stack([r * np.cos(t), r * np.sin(t), z0 + (j + 0.5 + cell[..., 1]) * high], -1))
    quads = np.concatenate(quads)
    # Every pyramid is cut by itself, so the edges between its sides stay sharp
    normal = np.cross(quads[:, 1] - quads[:, 0], quads[:, 2] - quads[:, 0])
    v, n, f = _soften(quads, normal / np.linalg.norm(normal, axis=1, keepdims=True), 20)
    # The sides end in a point, which leaves every second of their triangles empty
    full = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) > 1e-7
    used, f = np.unique(f[full], return_inverse=True)
    return v[used], n[used], f.reshape(-1, 3)


# -- Lettering ------------------------------------------------------------------

# The engraver's letters of this lens, in a box one wide and one high. A third number rounds
# that corner, as a share of the height. An alternative list is used for the narrow figures.
LETTERS = {
    "C": [[(1, 0.84), (0.9, 1, 0.24), (0, 1, 0.5), (0, 0, 0.5), (0.9, 0, 0.24), (1, 0.13)]],
    "J": [[(1, 1), (1, 0, 0.32), (0, 0, 0.32), (0, 0.27)]],
    "L": [[(0, 1), (0, 0), (1, 0)]],
    "P": [[(0, 0), (0, 1), (1, 1, 0.31), (1, 0.4, 0.31), (0, 0.4)]],
    "T": [[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]],
    "Z": [[(0, 1), (0.98, 1), (0, 0), (1, 0)]],
    "a": [[(0.04, 0.53), (0.08, 0.7, 0.16), (0.82, 0.7, 0.24), (0.82, 0, 0.05), (1, 0)], [(0.82, 0.36), (0, 0.36, 0.18), (0, 0, 0.18), (0.82, 0, 0.18), (0.82, 0.24)]],
    "d": [[(1, 1), (1, 0)], [(1, 0.35), (1, 0.7, 0.3), (0, 0.7, 0.3), (0, 0, 0.3), (1, 0, 0.3), (1, 0.35)]],
    "e": [[(0, 0.36), (1, 0.36), (1, 0.7, 0.33), (0, 0.7, 0.33), (0, 0, 0.33), (0.86, 0, 0.2), (0.96, 0.12)]],
    "f": [[(1, 1), (0.36, 1, 0.24), (0.36, 0)], [(0, 0.62), (1, 0.62)]],
    "i": [[(0, 0), (0, 0.67)], [(0, 0.97), (0, 0.98)]],
    "l": [[(0, 1), (0.15, 0.12, 0.1), (1, 0)]],
    "m": [[(0, 0), (0, 0.7)], [(0, 0.48), (0, 0.7, 0.2), (0.5, 0.7, 0.22), (0.5, 0)], [(0.5, 0.48), (0.5, 0.7, 0.2), (1, 0.7, 0.22), (1, 0)]],
    "n": [[(0, 0), (0, 0.7)], [(0, 0.46), (0.08, 0.7, 0.24), (1, 0.7, 0.3), (1, 0)]],
    "p": [[(0, 0.7), (0, -0.3)], [(0, 0.35), (0, 0.7, 0.3), (1, 0.7, 0.3), (1, 0, 0.3), (0, 0, 0.3), (0, 0.35)]],
    "r": [[(0, 0), (0, 0.7)], [(0, 0.48), (0.2, 0.7, 0.2), (0.86, 0.7, 0.08), (1, 0.6)]],
    "s": [[(1, 0.56), (0.92, 0.7, 0.14), (0, 0.7, 0.17), (0, 0.36, 0.17), (1, 0.36, 0.18), (1, 0, 0.18), (0.08, 0, 0.12), (0, 0.13)]],
    "t": [[(0.36, 0.9), (0.36, 0, 0.18), (1, 0)], [(0, 0.62), (1, 0.62)]],
    "*": [[(0.5, 0), (0.5, 1)], [(0, 0.24), (1, 0.76)], [(0, 0.76), (1, 0.24)]],
    ",": [[(1, 0.02), (0, -0.2)]],
    "/": [[(0, 0), (1, 1)]],
    "0": [[(0.5, 0), (1, 0, 0.44), (1, 1, 0.44), (0, 1, 0.44), (0, 0, 0.44), (0.5, 0)]],
    "1": [[(0, 0.74), (1, 1), (1, 0)]],
    "2": [[(0.02, 0.72), (0.02, 1, 0.3), (0.96, 1, 0.3), (0.96, 0.56, 0.3), (0, 0), (1, 0)]],
    "3": [[(0, 0.8), (0.04, 1, 0.25), (0.92, 1, 0.25), (0.92, 0.54, 0.23), (0.36, 0.54)], [(0.36, 0.54), (1, 0.54, 0.27), (1, 0, 0.27), (0, 0, 0.27), (0, 0.2)]],
    "4": [[(0.68, 1), (0, 0.18), (1, 0.18)], [(0.76, 0.42), (0.76, 0)]],
    "5": [[(0.92, 1), (0.06, 1), (0.04, 0.5), (0.24, 0.62, 0.12), (1, 0.62, 0.31), (1, 0, 0.31), (0.06, 0, 0.26), (0, 0.17)]],
    "6": [[(0.95, 0.84), (0.84, 1, 0.22), (0, 1, 0.5), (0, 0, 0.29), (1, 0, 0.29), (1, 0.57, 0.28), (0, 0.57, 0.28), (0, 0.3)]],
    "7": [[(0, 0.86), (0, 1), (1, 1), (0.28, 0)]],
    "8": [[(0.5, 0.54), (0.95, 0.54, 0.23), (0.95, 1, 0.23), (0.05, 1, 0.23), (0.05, 0.54, 0.23), (0.5, 0.54)], [(0.5, 0.54), (1, 0.54, 0.27), (1, 0, 0.27), (0, 0, 0.27), (0, 0.54, 0.27), (0.5, 0.54)]],
}


def rounded_line(points, steps):
    """A line whose corners are rounded by the third number of a point, where the sides allow it."""
    p = [np.array(q[:2], float) for q in points]
    out = [p[0]]
    for i in range(1, len(p) - 1):
        radius = points[i][2] if len(points[i]) > 2 else 0
        a, b = p[i - 1] - p[i], p[i + 1] - p[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        half = math.acos(float(np.clip(a @ b / (la * lb), -1, 1))) / 2
        # A side between two round corners is shared by them
        free = [l * (0.5 if 0 < k < len(p) - 1 and len(points[k]) > 2 else 1.0) for l, k in ((la, i - 1), (lb, i + 1))]
        cut = min(radius / math.tan(half), *free) if radius else 0
        if cut < 1e-6:
            out.append(p[i])
            continue
        radius = cut * math.tan(half)
        middle = p[i] + (a / la + b / lb) / np.linalg.norm(a / la + b / lb) * radius / math.sin(half)
        q0, q1 = p[i] + a / la * cut - middle, p[i] + b / lb * cut - middle
        t0, turn = math.atan2(q0[1], q0[0]), math.atan2(q0[0] * q1[1] - q0[1] * q1[0], q0 @ q1)
        n = max(int(math.ceil(abs(turn) / (math.pi / 2) * steps)), 1)
        out += [middle + radius * np.array([math.cos(t0 + turn * k / n), math.sin(t0 + turn * k / n)]) for k in range(n + 1)]
    return [*out, p[-1]]


@functools.lru_cache(maxsize=None)
def letter(ch, wide, tall, stroke, steps):
    """One letter, wide and tall over the middle of its strokes, standing on y = 0."""
    lines = [rounded_line([(q[0] * wide, q[1] * tall, *[r * tall for r in q[2:]]) for q in line], steps) for line in LETTERS[ch]]
    return shapely.ops.unary_union([sg.LineString(line).buffer(stroke / 2, max(steps // 2, 1)) for line in lines])


def line_of(letters, tall, stroke, steps):
    """
    A line of letters as (letter, from, to) in millimetres, measured over their outer edges.
    They are joined into one shape, so that the version for the rack keeps them all.
    """
    parts = []
    for ch, a, b in letters:
        if ch == "∞":
            t, half = np.linspace(0, 2 * math.pi, 12 * steps + 1), (b - a - stroke) / 2
            parts.append(sg.LineString(np.column_stack([(a + b) / 2 + half * np.sin(t), tall / 2 + tall * 0.305 * np.sin(2 * t)])).buffer(stroke / 2, 2))
        else:
            parts.append(shapely.affinity.translate(letter(ch, max(b - a - stroke, 0.001), tall, stroke, steps), a + stroke / 2, 0))
    return shapely.ops.unary_union(parts)


def print_row(m, letters, radius, foot, tall, stroke, zone):
    """Figures around the barrel. letters are (figure, from, to) in degrees; foot is the height of the line they stand on."""
    mm = math.radians(radius)
    shape = line_of([(ch, a * mm, b * mm) for ch, a, b in letters], tall, stroke, 4 if m.hero else 1)
    on(m, around(shape, radius, foot), zone)


# -- The front ------------------------------------------------------------------

NAMES = [
    # Where the word begins, then each letter with its edges in mm along the circle through the middle of the letters
    ("inkmakerlens", 194.6, 0.36, [("C", 0.91, 3.09), ("a", 3.84, 5.77), ("r", 6.61, 7.61), ("l", 8.43, 8.97), ("Z", 11.39, 13.57), ("e", 14.21, 16.16), ("i", 16.93, 17.29), ("s", 17.97, 19.92), ("s", 20.31, 22.27)]),
    ("inkmakerplanar", 76.6, 0.31, [("P", 1.33, 3.49), ("l", 4.28, 4.76), ("a", 5.48, 7.47), ("n", 8.21, 10.1), ("a", 10.96, 12.88), ("r", 13.73, 14.67)]),
    ("inkmodellens", 38.6, 0.31, [("1", 1.15, 2.08), (",", 3.17, 3.67), ("7", 4.35, 6.24), ("/", 6.78, 8.03), ("5", 8.58, 10.36), ("0", 11.01, 12.97)]),
    ("inkmodellens", 300.6, 0.31, [("6", 0.23, 2.02), ("2", 2.64, 4.61), ("5", 5.3, 7.08), ("0", 7.75, 9.7), ("4", 10.3, 12.2), ("1", 13.2, 14.2), ("7", 15.2, 17.1)]),
    ("inkmakerstar", 342.6, 0.32, [("T", 1.19, 3.04), ("*", 3.76, 5.81)]),
]
NAME_RADIUS, NAME_FOOT, NAME_TALL = 24.0, 23.1, 1.7
# The name ring slopes toward the glass. After it nine steps lead down to the glass
OUTER, INNER = (26.32, 41.06), (21.58, 39.38)
SLOPE = math.degrees(math.atan2(OUTER[1] - INNER[1], OUTER[0] - INNER[0]))
STEPS = 9


def front(m):
    # The rim with its flat front and a narrow chamfer
    ring(m, [(28.0, 40.0), (28.87, 40.0), (28.87, 44.28), (28.69, 44.66), (27.46, 44.66), (27.17, 44.3), (27.17, 43.5)], "rim", marks=0.35, smooth=20, segments=128 if m.hero else None)
    # Thread of the filter
    turns = [(27.17 - 0.14 * (i % 2), 43.5 - 0.375 * i) for i in range(9)] if m.hero else [(27.17, 43.5)]
    ring(m, [*turns, (27.17, 40.4), (26.3, 40.4)], "thread", marks=0.2, segments=112 if m.hero else None)
    ring(m, [(26.32, 40.3), (OUTER[0], OUTER[1] - 0.06), (OUTER[0] - 0.08, OUTER[1] - 0.02), INNER], "nameplate", marks=0.25, segments=112 if m.hero else None)
    tilt = math.radians(SLOPE)
    height = INNER[1] + (NAME_RADIUS - INNER[0]) * math.tan(tilt)
    zones = {}
    for zone, start, stroke, letters in NAMES:
        shape = line_of(letters, NAME_TALL, stroke, 6 if m.hero else 1)
        # Every word starts at its own angle; the letters run clockwise
        shape = shapely.affinity.translate(shape, -math.radians(start) * NAME_RADIUS, NAME_FOOT - NAME_RADIUS)
        zones.setdefault(zone, []).append(shape)
    for zone, shapes in zones.items():
        on(m, ring_text(shapely.ops.unary_union(shapes), NAME_RADIUS, height + (0 if m.hero else 0.12), tilt=SLOPE), zone)
    # Each step falls steeply and runs out flat toward the edge of the next one
    edges = [INNER] + [(20.87 - 0.632 * i, 38.76 - 0.379 * i) for i in range(STEPS - 1)] + [(15.74, 35.4)]
    if m.hero:
        profile = []
        for (r0, z0), (r1, z1) in zip(edges, edges[1:]):
            deep, wide = z0 - z1, r0 - r1
            profile += [(r0, z0), (r0 - 0.05, z0 - deep * 0.75), (r0 - wide * 0.17, z1 - 0.06), (r0 - wide * 0.45, z1 - 0.05), (r1 + 0.05, z1 + 0.0)]
    else:
        profile = [INNER, edges[-1]]
    ring(m, [*profile, (15.7, 35.36), (15.62, 34.5)], "steps", marks=0.1, smooth=48, segments=112 if m.hero else None)
    m.lens(Glass(at=(0, 34.75 + STAND[1], 0), radius=15.66, axis="y", bulge=3.3, depth=52, iris=11.5, blades=6, coats=("#45309a", "#dcae8c", "#1e1c20"), strength=0.95))


# -- The barrel ------------------------------------------------------------------

BAND = 29.84
FEET = [("4", -68.1, -65.9), ("6", -44.54, -42.43), ("1", -27.5, -26.57), ("0", -25.36, -23.27), ("2", -12.43, -10.31), ("5", -9.45, -7.38), ("3", -93.37, -91.23),
        ("2", -116.82, -114.7), (",", -114.3, -113.45), ("5", -112.7, -110.6), ("2", -148.98, -146.82), ("t", -165.9, -164.76), ("f", -168.0, -166.84)]
METRES = [("1", -71.26, -70.3), (",", -69.45, -68.6), ("2", -67.85, -65.73), ("1", -56.42, -55.42), (",", -54.5, -53.64), ("5", -52.96, -50.86), ("2", -40.53, -38.37), ("3", -26.87, -24.73),
          ("5", -16.3, -14.17), ("1", -9.55, -8.58), ("0", -7.48, -5.37), ("1", -84.0, -83.0), ("0", -110.65, -108.5), (",", -108.2, -107.3), ("8", -106.5, -104.35),
          ("0", -128.55, -126.4), (",", -126.1, -125.2), ("7", -124.4, -122.25), ("0", -154.02, -151.86), (",", -151.53, -150.66), ("6", -149.85, -147.69)]
DEPTH = [("1", -28.76, -27.83), ("6", -26.94, -24.9), ("8", -14.51, -12.44), ("4", -7.86, -5.7), ("4", 5.74, 7.92), ("8", 12.47, 14.56), ("1", 25.71, 26.66), ("6", 27.35, 29.4)]
MADE = [("L", -199.46, -197.78), ("e", -197.06, -195.34), ("n", -194.62, -192.84), ("s", -192.17, -190.44), ("m", -188.38, -185.25), ("a", -184.49, -182.47), ("d", -182.13, -180.36), ("e", -179.83, -178.05),
        ("i", -175.7, -175.17), ("n", -174.45, -172.63), ("J", -170.47, -168.6), ("a", -168.07, -166.05), ("p", -165.43, -163.56), ("a", -162.98, -160.92), ("n", -160.29, -158.42)]
STOPS = [("1", -53.9, -52.89), (",", -52.22, -51.36), ("7", -50.42, -48.28), ("2", -42.72, -40.5), (",", -39.98, -39.11), ("8", -38.42, -36.21), ("4", -32.54, -30.33), ("5", -26.68, -24.52), (",", -23.99, -23.18), ("6", -22.35, -20.25),
         ("8", -16.44, -14.27), ("1", -9.13, -8.2), ("1", -7.17, -6.23), ("1", -1.12, -0.2), ("6", 0.87, 2.96)]
# Lines for the depth of field stand 1.7 degrees from the index for every stop
SHORT, LONG = [-27.27, -13.45, -6.79, 13.5, 27.2], [-18.8, -9.55, -2.87, 2.87, 9.58, 18.79]


def focus_ring(m):
    # The dark gap behind the rim
    ring(m, [(28.05, 39.0), (28.05, 40.1)], "dark")
    ring(m, [(29.62, 37.96), (29.68, 37.99), (29.69, 38.86), (29.65, 38.95), (29.3, 39.12), (27.9, 39.14)], "scale", marks=0.3, segments=128 if m.hero else None)
    grip(m, 28.93, 37.97, 100, 5, -0.4)
    ring(m, [(29.74, 21.5), (29.74, 23.2)], "scale")
    ring(m, [(29.7, 22.345), (BAND - 0.02, 22.345), (BAND, 22.365), (BAND, 28.89), (BAND - 0.04, 28.93), (29.5, 28.94)], "scale", marks=0.3, segments=128 if m.hero else None)
    print_row(m, FEET, BAND, 25.93, 1.64, 0.29, "inkfeet")
    print_row(m, [*METRES, ("∞", -1.77, 2.46), ("m", -168.38, -164.39)], BAND, 22.99, 1.64, 0.29, "inkscale")


def grip(m, low, high, count, rows, start):
    floor, top = 29.6, 30.5
    on(m, waffle(floor, top, low, high, count, rows, start), "grip")
    ring(m, [(floor - 0.2, low), (floor - 0.2, high)], "dark")


def depth_ring(m):
    # It draws in below the lines and disappears behind the aperture ring
    under = [(28.6, 17.2), (28.72, 17.75), (28.95, 18.28), (29.18, 18.62), (29.42, 18.98), (29.6, 19.36), (29.72, 19.8), (29.8, 20.5)]
    ring(m, [*under, (BAND, 21.6), (BAND, 22.285), (BAND - 0.02, 22.305), (29.7, 22.305)], "depth", marks=0.3, smooth=40, segments=128 if m.hero else None)
    print_row(m, DEPTH, BAND - 0.02, 19.44, 1.53, 0.27, "inkscale")
    print_row(m, MADE, BAND - 0.02, 19.68, 1.31, 0.24, "inkscale")
    mm = math.radians(BAND)
    tick = lambda a, low: sg.LineString([(a * mm, low + 0.13), (a * mm, 22.12)]).buffer(0.138, 2).union(sg.box(a * mm - 0.138, 22.0, a * mm + 0.138, 22.27))
    on(m, around(shapely.ops.unary_union([tick(a, 21.57) for a in SHORT] + [tick(a, 21.02) for a in LONG]), BAND), "inkscale")
    on(m, around(tick(6.8, 21.57), BAND), "inkred")
    # The index follows the curve of the ring down into the shade
    line = [(BAND, 22.27), (BAND, 21.6), *under[:1:-1], (28.83, 18.05)]
    half = math.degrees(0.25 / BAND)
    quads = [[at(-half, r1 + 0.03, z1), at(half, r1 + 0.03, z1), at(half, r0 + 0.03, z0), at(-half, r0 + 0.03, z0)] for (r0, z0), (r1, z1) in zip(line, line[1:])]
    on(m, faceted(np.array(quads), 60), "inkindex")


def aperture_ring(m):
    radius = 29.96
    ring(m, [(29.3, 17.3), (28.4, 17.3)], "dark")
    ring(m, [(29.6, 14.66), (radius - 0.03, 14.67), (radius, 14.71), (radius, 17.96), (radius - 0.04, 18.03), (29.74, 18.15), (29.12, 18.17), (29.05, 18.1), (29.0, 17.2)], "stops", marks=0.3, segments=128 if m.hero else None)
    grip(m, 9.62, 14.68, 118, 3, 0.75)
    ring(m, [(28.62, 8.62), (29.55, 8.62), (29.66, 8.72), (29.86, 9.1), (29.86, 9.58), (29.8, 9.63), (29.5, 9.64)], "stops", marks=0.3, segments=112 if m.hero else None)
    print_row(m, STOPS, radius, 15.37, 1.63, 0.29, "inkstops")


# -- The back ------------------------------------------------------------------


def sector(a0, a1, r0, r1, ramp=(0, 0)):
    """Part of a ring as a flat shape. ramp says over how many degrees its ends run out to the inner radius."""
    turns = np.radians(90 + np.linspace(a0, a1, max(int((a1 - a0) / 3), 2) + 1))
    inside = [(r0 * math.cos(t), r0 * math.sin(t)) for t in np.radians(90 + np.linspace(a1 + ramp[1], a0 - ramp[0], len(turns)))]
    return sg.Polygon([(r1 * math.cos(t), r1 * math.sin(t)) for t in turns] + inside)


def dots(places, size, segments=6):
    return shapely.ops.unary_union([sg.Point(radius * math.cos(math.radians(90 + a)), radius * math.sin(math.radians(90 + a))).buffer(size, segments) for a, radius in places])


def under(m, shape, height, zone, thick=0.0, edge=0.06, **options):
    """A flat shape that faces the table at this height, seen as if from the front, and how thick it is."""
    shape = shapely.affinity.scale(shape, 1, -1, origin=(0, 0))
    mesh = slab(shape, thick, edge=edge, steps=1) if thick else flat(shape, print=False)
    mesh = place(place(mesh, at=(0, 0, height + thick), matrix=np.diag([1.0, -1, -1])), at=STAND, matrix=UPRIGHT)
    m.mesh(mesh, zone, shade="point" if not thick else "atlas", turned=(np.zeros(3), np.array([0.0, 1, 0]), 0.5) if thick else None, **options)


def screws(m, places, height, hole, head):
    """Screws with a cross, sunk into round holes."""
    under(m, dots(places, hole + 0.1), height + 0.5, "dark", seen="hero")
    under(m, dots(places, head, 8), height + 0.22, "screw", thick=0.2, edge=0.08, seen="hero")
    for i, (a, radius) in enumerate(places):
        arm = sg.box(-head * 0.6, -head * 0.15, head * 0.6, head * 0.15)
        cross = shapely.affinity.rotate(arm.union(shapely.affinity.rotate(arm, 90, origin=(0, 0))), 12 + 31 * i, origin=(0, 0))
        t = math.radians(90 + a)
        under(m, shapely.affinity.translate(cross, radius * math.cos(t), radius * math.sin(t)), height + 0.19, "dark", seen="hero")


def tab(m, start, radius, foot, tip, zone, wide=4.35, slant=2.45, thick=0.55):
    """A lever: a plate across the radius that reaches down to the tip, straight on one side and slanted on the other."""
    tall = foot - tip
    shape = sg.Polygon([(0, 0), (wide, 0), (wide, tall - slant), (wide / 2 + 0.12, tall - 0.13), (wide / 2 - 0.1, tall), (0.12, tall), (0, tall - 0.12)])
    t = math.radians(90 + start + math.degrees(wide / 2 / radius))
    out, along = np.array([math.cos(t), math.sin(t), 0]), np.array([-math.sin(t), math.cos(t), 0])
    shape = shapely.affinity.translate(shape, -wide / 2, 0)
    for way in (1, -1):
        # Two halves, one facing out and one facing the axis
        half = slab(shapely.affinity.scale(shape, -way, 1, origin=(0, 0)), thick / 2, edge=0.09, steps=1)
        on(m, place(half, at=out * radius + [0, 0, foot], matrix=np.column_stack([-along * way, [0, 0, -1], out * way])), zone, shade="atlas")


FLANGE_SCREWS = [(69.4, 26.1), (160.3, 26.1), (249.8, 26.1), (339.4, 26.1)]
FACE_SCREWS = [(117.3, 20.5), (233.2, 20.5)]


def mount(m):
    sides = 96 if m.hero else None
    # Black plate behind a dark gap, with a groove around the neck of the bayonet
    ring(m, [(27.6, 8.7), (28.7, 8.7)], "dark", segments=sides)
    plate = disc2d(28.06, inner=24.25, segments=24 if m.hero else 6)
    if m.hero:
        plate = plate.difference(dots(FLANGE_SCREWS, 1.62, 7))
    under(m, plate, 8.0, "mount", thick=0.6, edge=0.03)
    ring(m, [(22.28, 4.0), (22.28, 6.0), (23.74, 6.0), (23.8, 6.06), (23.8, 8.4), (24.3, 8.4)], "mount", marks=0.4, segments=sides)
    # The bayonet: three claws, and a slot in which the lever of the aperture moves
    claws = shapely.ops.unary_union([sector(100.5, 140.4, 21, 23.55, (4, 0)), sector(222.0, 262.0, 21, 23.55, (0, 5)), sector(345.5, 394.0, 21, 23.55, (0, 4))])
    face = disc2d(22.28, inner=18.45, segments=24 if m.hero else 5).union(claws)
    face = face.difference(shapely.ops.unary_union([sector(168.0, 205.0, 18, 21.1), sector(204.0, 251.0, 18, 19.3), sector(250.0, 279.0, 18, 20.2), sector(-8.0, 19.5, 18, 22.0)]))
    if m.hero:
        face = face.difference(dots(FACE_SCREWS, 1.27, 6))
        screws(m, FLANGE_SCREWS, 8.0, 1.62, 1.42)
        screws(m, FACE_SCREWS, 2.67, 1.27, 1.1)
    under(m, face, 2.67, "mount", thick=1.4, edge=0.08)
    on(m, place(flat(claws.difference(disc2d(22.2)), print=False), at=(0, 0, 4.07)), "mount")
    ring(m, [(16.4, 5.6), (22.2, 5.6)], "dark", segments=sides)
    on(m, curved(18.6, 20.1, 3.1, 5.5, 251.0, 261.0, 5), "mount")
    under(m, sector(-9.0, 20.5, 18.2, 22.1), 3.5, "mount")
    # The wall that shields the rear glass. Where the lever moves it is thinner and stands out further
    shield = [(83, 17.37, 18.41, 0.0), (197, 17.37, 18.41, 0.0), (197, 18.08, 18.68, -1.58), (204, 18.08, 18.68, -1.45), (240, 17.5, 18.45, 0.0), (250, 17.37, 18.41, 0.25), (443, 17.37, 18.41, 0.25), (443, 17.37, 18.41, 0.0)]
    line = []
    for p, q in zip(shield, shield[1:]):
        n = max(int(math.ceil((q[0] - p[0]) / (4 if m.hero else 18))), 1)
        line += [tuple(np.array(p) + (np.array(q) - p) * k / n) for k in range(n)]
    line.append(shield[-1])
    quads, foot, soft = [], 5.6, 0.07
    for (a, r0, r1, z), (b, s0, s1, y) in zip(line, line[1:]):
        for (p0, p1), (q0, q1) in (((r1, foot), (r1, z + soft)), ((r1, z + soft), (r1 - soft, z)), ((r1 - soft, z), (r0 + soft, z)), ((r0 + soft, z), (r0, z + soft)), ((r0, z + soft), (r0, foot))):
            k = lambda v: s1 - (r1 - v) if v > (r0 + r1) / 2 else s0 + (v - r0)
            h = lambda v: v if v == foot else y + (v - z)
            quads.append([at(b, k(p0), h(p1)), at(a, p0, p1), at(a, q0, q1), at(b, k(q0), h(q1))])
    on(m, faceted(np.array(quads)), "guard", shade="atlas")
    ring(m, [(16.51, 2.2), (17.42, 2.2)], "dark")
    ring(m, [(13.98, 1.75), (16.45, 0.55), (16.51, 0.6), (16.51, 2.2)], "tube", marks=0.2, segments=sides)
    tab(m, 170.9, 20.5, 5.5, -STAND[1], "lever")
    tab(m, 6.4, 21.6, 3.5, 1.3, "mount", slant=1.6)
    # The last glass mirrors the open lens. The mirror images lie as deep as they look, so they shift when the lens turns
    around_ = dict(marks=0, segments=72 if m.hero else 20, shade="point")
    under(m, disc2d(9.7, segments=16 if m.hero else 5), 18.7, "inkreardisc")
    ring(m, [(9.6, 18.7), (13.6, 10.1)], "inkrearcone", **around_)
    ring(m, [(13.6, 10.1), (14.2, 10.1), (14.0, 1.7)], "inkrearwall", **around_)
