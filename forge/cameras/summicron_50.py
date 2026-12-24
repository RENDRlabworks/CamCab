"""
Leitz Summicron 50 mm f/2 for the Leica M (1956), the rigid one in chrome, with the lock at infinity.
It stands on its mount with the front glass up and the scale for depth of field towards the viewer.
Set to infinity and f/16, with the iris open so that one can look into the glass.

Measured from four photos that show one lens from all sides, which fix every ring to about a tenth of
a millimetre, and from photos of its front, of the lock and of the mount.

Heights are measured from the lower edge of the fixed ring. Angles run around the lens from the index
of the depth of field scale, to the right as seen from outside.
"""

from kit import *
from kit import _outward, _soften
from parts import *

ZONES = {
    "barrel": "aluminium#e2e5ea",
    "focus": "aluminium#f9f8f9",
    "mount": "aluminium#e6e8ec",
    "rim": "chrome-clean#d9dce0",
    "thread": "chrome-clean#c4c7cc",
    "catch": "chrome-bright#f2f2f7",
    "flange": "chrome-turned",
    "ledge": "aluminium#e2e4e8",
    "brass": "brass#a08468",
    "screw": "steel",
    "bead": "enamel-red#c3121c",
    "namering": "lens-black#2c2c30",
    "inner": "lens-black",
    "rear": "matte-black",
    "backglass": "window#4c393b",
    "backrim": "window#2a1d1f",
    "seam": "void",
    "ink": "ink-black",
    "inkfeet": "ink-red#a5343c",
    "inkname": "ink-white#dcdce0",
    "inkmakerlens": "ink-white#dcdce0",
    "inkmodel": "ink-white#dcdce0",
}

FACTORY = "chrome"
ROLES = {
    "metal": [],
    "base": [],
    "ink": [],
    "skin": [],
    "barrel": ["barrel", "focus", "mount", "rim", "thread"],
    "barrel-ink": ["ink"],
}
FINISHES = {"black": {"inkfeet": "ink-red"}}

MOUNT = 7.6
"""How high the fixed ring stands when the lens rests on the brass ring of its rangefinder cam."""

STAND = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Stands a mesh up that was made around +Z with the index at +Y."""

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""

CONE = (25.45, 0.57, math.radians(29.2))
"""The sloping part of the fixed ring: radius and height of its foot, and its angle."""


def build(m):
    fixed_ring(m)
    focusing_ring(m)
    lock(m)
    aperture_ring(m)
    front(m)
    mount(m)


# -- Helpers -----------------------------------------------------------------


def turn(m, profile, zone, **options):
    m.turn([(r, h + MOUNT) for r, h in profile], zone, axis="y", **options)


def on(m, mesh, zone):
    """Puts something on the lens that was laid around +Z."""
    m.mesh(place(mesh, at=(0, MOUNT, 0), matrix=STAND), zone, shade="point")


def spot(angle, radius, height):
    """A point on the lens, and the direction that points away from its axis there."""
    a = math.radians(angle)
    away = np.array([math.sin(a), 0, math.cos(a)])
    return away * radius + [0, height + MOUNT, 0], away


def flutes(a0, a1, count, shape):
    """
    Angles and depths of straight flutes side by side. shape lists (place, depth) across one flute,
    from the crest on its left to just before the next crest.
    """
    step = (a1 - a0) / count
    return [(a0 + step * (i + t), deep) for i in range(count) for t, deep in shape] + [(a1, shape[0][1])]


# Cut with a round tool, which leaves a sharp crest
ROUND_FLUTE = [(-0.035, 0.0), (0.035, 0.0), (0.18, 0.55), (0.37, 0.94), (0.63, 0.94), (0.82, 0.55)]
# Cut with a pointed tool
DEEP_FLUTE = [(0.0, 0.0), (0.14, 0.41), (0.28, 0.74), (0.4, 0.95), (0.6, 0.95), (0.72, 0.74), (0.86, 0.41)]


def carved(m, profile, limits, zone, *, bevel=0.0, marks=0.2):
    """
    A turned ring of which parts are cut away. limits lists (angle, radius) once around the lens: nowhere
    does the ring reach further out than that.
    """
    limits = np.array(sorted(limits))
    limits = np.vstack([limits, limits[0] + [360, 0]])
    a = np.radians(90 + limits[:, 0])
    rings = []
    for r, h in rounded(profile, bevel) if bevel else np.array(profile, float):
        rr = np.minimum(r, limits[:, 1])
        rings.append(np.stack([rr * np.cos(a), rr * np.sin(a), np.full_like(a, h)], 1))
    grid = np.array(rings)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    mesh = place(_soften(quads[good], normal[good] / size[good][:, None], 34), at=(0, MOUNT, 0), matrix=STAND)
    m.mesh(mesh, zone, shade="point", turned=(np.zeros(3), np.array([0, 1.0, 0]), marks))


# -- Engraving ---------------------------------------------------------------


def _arc(cx, cy, rx, ry, a0, a1, steps=12):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in np.linspace(a0, a1, steps)]


def _loop(x0, x1, r=0.36):
    """A squared ring with round corners, one half of the sign for infinity."""
    ry = r * 1.0
    rx = r * 0.36
    return [*_arc(x1 - rx, 1 - ry, rx, ry, 90, 0, 6), *_arc(x1 - rx, ry, rx, ry, 0, -90, 6), *_arc(x0 + rx, ry, rx, ry, 270, 180, 6), *_arc(x0 + rx, 1 - ry, rx, ry, 180, 90, 6), (x1 - rx, 1.0)]


FIGURES = {
    "0": [[(0.5, 0), *_arc(0.5, 0.27, 0.5, 0.27, -90, 0, 7), *_arc(0.5, 0.73, 0.5, 0.27, 0, 180), *_arc(0.5, 0.27, 0.5, 0.27, 180, 270, 7)]],
    "1": [[(0, 0.77), (1, 1), (1, 0)]],
    "2": [[*_arc(0.5, 0.73, 0.5, 0.27, 165, -28), (0, 0), (1, 0)]],
    "3": [[*_arc(0.47, 0.755, 0.45, 0.245, 155, -90), *_arc(0.47, 0.255, 0.53, 0.255, 90, -155)]],
    "4": [[(0.6, 1), (0, 0.21), (1, 0.21)], [(0.76, 0.46), (0.76, 0)]],
    "5": [[(0.88, 1), (0.06, 1), (0.03, 0.52), *_arc(0.48, 0.325, 0.52, 0.3, 122, -150, 16)]],
    "6": [[*_arc(0.54, 0.71, 0.48, 0.29, 28, 180), (0, 0.29), *_arc(0.5, 0.29, 0.5, 0.29, 180, 540, 22)]],
    "7": [[(0, 1), (1, 1), (0.3, 0)]],
    "8": [_arc(0.5, 0.765, 0.42, 0.235, 0, 360, 20), _arc(0.5, 0.265, 0.5, 0.265, 0, 360, 22)],
    "9": [[*_arc(0.46, 0.29, 0.48, 0.29, 208, 360), (1, 0.71), *_arc(0.5, 0.71, 0.5, 0.29, 0, 360, 22)]],
    "∞": [_loop(0, 0.475), _loop(0.525, 1)],
    "f": [[(0.95, 1), *_arc(0.86, 0.82, 0.42, 0.17, 105, 180, 6), (0.4, 0)], [(0, 0.67), (0.95, 0.67)]],
    "e": [[(0.02, 0.5), (1, 0.5), *_arc(0.5, 0.5, 0.5, 0.5, 0, 312, 20)]],
    "t": [[(0.5, 1), (0.5, 0.2), *_arc(0.82, 0.18, 0.32, 0.18, 180, 285, 6)], [(0, 0.78), (1, 0.78)]],
    "m": [[(0, 1), (0, 0)], [*_arc(0.25, 0.62, 0.25, 0.38, 180, 0, 9), (0.5, 0)], [*_arc(0.75, 0.62, 0.25, 0.38, 180, 0, 9), (1, 0)]],
    "'": [[(1, 1), (0, 0)]],
    ".": [[(0, 0), (0, 0.001)]],
}
"""Strokes of the figures, each drawn in a square that is stretched to the size they were measured."""


def sign(ch, wide, tall, stroke):
    """One engraved sign that fills wide by tall millimetres, centred on the origin."""
    if ch not in FIGURES:
        plain = engraved(ch, tall - stroke, stroke)
        natural = plain.bounds[2] - plain.bounds[0] - stroke
        return engraved(ch, tall - stroke, stroke, width=(wide - stroke) / natural if natural > 0.01 else 1.0)
    size = [max(wide - stroke, 0.001), max(tall - stroke, 0.001)]
    lines = [sg.LineString((np.array(line, float) - 0.5) * size) for line in FIGURES[ch]]
    return shapely.ops.unary_union([line.buffer(stroke / 2, 4) for line in lines])


def scale(m, items, radius, height, zone, *, slope=0.0):
    """Lays signs around a ring in one go. items are (angle, shift up, shape)."""
    k = math.radians(1) * radius
    drawn = shapely.ops.unary_union([shapely.affinity.translate(shape, a * k, up) for a, up, shape in items])
    on(m, around(drawn, radius, height, slope=math.degrees(slope)), zone)


# -- Rings -------------------------------------------------------------------


def fixed_ring(m):
    """The ring that is screwed to the mount, with the index, the depth of field scale and the red bead."""
    r0, h0, lean = CONE
    turn(m, [(25.2, -0.3), (25.5, 0.0), (25.5, 0.42), (r0, h0), (23.8, 3.57), (23.66, 3.61), (23.66, 3.71), (23.74, 3.77), (23.7, 6.24), (23.58, 6.4), (23.12, 6.4), (23.08, 5.6)], "mount", bevel=0.03, marks=0.25, segments=128)
    turn(m, [(23.12, 5.8), (22.8, 5.8)], "seam", bevel=0)

    # Lines on the upright part
    k = math.radians(1) * 23.72
    lines = [sg.box(a * k - 0.085, 4.48, a * k + 0.085, 6.33) for a in (6.55, 12.92, 17.97, 26.0)]
    lines += [sg.box(a * k - 0.085, 5.27, a * k + 0.085, 6.33) for a in (3.23, 9.03)]
    lines += [shapely.affinity.scale(line, -1, 1, origin=(0, 0)) for line in lines]
    lines.append(sg.box(-0.19, 3.74, 0.19, 6.26))
    on(m, around(shapely.affinity.translate(shapely.ops.unary_union(lines), 0, -5.0), 23.72, 5.0), "ink")

    # Figures on the slope, and the foot of the index
    at = lambda h: r0 - (h - h0) * math.tan(lean)
    up = lambda h, middle: (h - middle) / math.cos(lean)
    middle = 2.6
    figures = [
        *[(-27.6, "1", 0.55), (-25.14, "6", 1.0), (-19.36, "1", 0.55), (-17.23, "1", 0.55), (-13.04, "8", 1.0), (-6.66, "4", 0.97)],
        *[(6.49, "4", 0.97), (12.79, "8", 1.0), (16.52, "1", 0.55), (18.62, "1", 0.55), (24.31, "1", 0.55), (26.92, "6", 1.0)],
    ]
    items = [(a, 0, sign(ch, wide, 1.68, 0.25)) for a, ch, wide in figures]
    foot = [(0.19, 3.66), (0.19, 2.94), (0.25, 2.7), (0.42, 2.44), (0.66, 2.19), (0.66, 2.01)]
    foot = sg.Polygon([(x, up(h, middle)) for x, h in foot] + [(-x, up(h, middle)) for x, h in reversed(foot)]).buffer(0.06, 3)
    items.append((0, 0, foot))
    scale(m, items, at(middle), middle, "ink", slope=lean)

    made = [
        *[(144.2, "L", 1.1), (147.2, "E", 1.3), (151.0, "N", 1.28), (155.1, "S", 1.24)],
        *[(162.5, "M", 1.58), (167.35, "A", 1.46), (171.85, "D", 1.3), (176.2, "E", 1.3)],
        *[(182.05, "I", 0.2), (185.55, "N", 1.26), (192.97, "G", 1.22), (197.8, "E", 1.26), (202.35, "R", 1.22)],
        *[(207.2, "M", 1.48), (211.95, "A", 1.46), (216.35, "N", 1.24), (220.7, "Y", 1.14)],
    ]
    middle = 1.99
    scale(m, [(a, 0, sign(ch, wide, 1.66, 0.2)) for a, ch, wide in made], at(middle), middle, "ink", slope=lean)

    # The red bead, by which the lens is set on the camera in the dark
    foot, away = spot(61.05, at(2.17), 2.17)
    out = away * math.cos(lean) + np.array([0, math.sin(lean), 0])
    side = np.cross([0, 1.0, 0], away)
    frame = np.column_stack([side, np.cross(out, side), out])
    m.mesh(place(lathe([(1.66, -0.6), (1.66, 0.12), (1.58, 0.48), (1.3, 0.84), (0.85, 1.09), (0.4, 1.19), (0, 1.21)], segments=36, bevel=0.1, smooth=60), at=foot, matrix=frame), "bead", shade="point")
    m.mesh(place(lathe([(1.82, -0.5), (1.82, 0.03), (1.6, 0.04)], segments=36, bevel=0), at=foot, matrix=frame), "seam", shade="point", seen="hero")


LANDS, FIRST, LAND, HOLLOW = 11, 3.74, 13.3, 19.427


def focusing_ring(m):
    """Silver ring with eleven plain lands, fluted hollows between them and the distances below."""
    limits = []
    for i in range(LANDS):
        middle = FIRST + i * 360 / LANDS
        for t in np.linspace(-0.5, 0.5, 5 if m.hero else 2):
            limits.append((middle + t * LAND, 30.0))
        a0 = middle + LAND / 2 + 0.03
        if m.hero:
            cuts = flutes(a0, a0 + HOLLOW - 0.06, 9, DEEP_FLUTE)
        else:
            cuts = [(a0, 0.5), (a0 + HOLLOW / 2, 0.5), (a0 + HOLLOW - 0.06, 0.5)]
        for a, deep in cuts:
            t = (a - a0) / HOLLOW * 2 - 1
            limits.append((a, 22.35 - 0.5 * (1 - t * t) - 0.42 * deep))
    face = 22.8
    foot = [(face, h) for h in (12.89, 13.15, 13.8, 15.2, 18.2, 20.5)] if m.hero else []
    chamfer = [(22.75, 21.4), (22.4, 21.56), (22.1, 21.71), (21.8, 21.85), (21.5, 22.0), (21.2, 22.14), (20.9, 22.29), (20.6, 22.44)]
    carved(m, [(21.2, 12.75), (face, 12.75), *foot, (face, 21.32), *chamfer, (20.54, 22.4), (20.52, 21.3)], limits, "focus")
    if m.hero:
        # The dark joint that runs around the foot of the flutes
        dark = [(a, min(r, face) + 0.02) for a, r in limits]
        carved(m, [(30.0, 12.7), (30.0, 12.84)], dark, "seam", marks=0)
    turn(m, [(22.95, 6.25), (22.9, 12.65), (22.82, 12.75), (21.0, 12.77)], "focus", bevel=0.03, marks=0.25, segments=128)
    turn(m, [(20.54, 21.7), (20.1, 21.7)], "seam", bevel=0)

    red = [
        *[(-135.2, "3", 1.22), (-129.5, "4", 1.26), (-106.7, "4", 1.28), (-83.5, "5", 1.26)],
        *[(-68.25, "6", 1.26), (-49.9, "8", 1.24), (-41.6, "1", 0.69), (-37.95, "0", 1.27)],
        *[(-27.65, "1", 0.69), (-23.95, "5", 1.22), (-16.35, "2", 1.32), (-12.2, "5", 1.22)],
    ]
    items = [(a, 0, sign(ch, wide, 2.13, 0.29)) for a, ch, wide in red]
    items += [(a, 0.81, sign("'", 0.47, 0.77, 0.24)) for a in (-132.4, -127.2, -126.0)]
    items += [(2.04, 0, sign("∞", 2.78, 1.16, 0.28))]
    items += [(29.25, 0.04, sign("f", 0.93, 2.19, 0.26)), (32.89, -0.23, sign("e", 1.22, 1.5, 0.25)), (37.35, -0.23, sign("e", 1.22, 1.5, 0.25)), (41.1, 0.0, sign("t", 0.87, 1.93, 0.26))]
    scale(m, items, 22.92, 11.07, "inkfeet")

    black = [
        *[(-133.45, "1", 0.75), (-112.1, "1", 0.73), (-106.45, "2", 1.34), (-88.15, "1", 0.73), (-82.55, "5", 1.3)],
        *[(-62.05, "2", 1.34), (-39.95, "3", 1.3), (-22.85, "5", 1.29), (-12.55, "1", 0.74), (-8.9, "0", 1.28)],
    ]
    items = [(a, 0, sign(ch, wide, 2.21, 0.33)) for a, ch, wide in black]
    items += [(a, -0.89, sign(".", 0.42, 0.42, 0.42)) for a in (-109.4, -85.4)]
    items += [(1.99, 0, sign("∞", 2.86, 1.24, 0.33)), (31.45, -0.2, sign("m", 2.29, 1.76, 0.3))]
    small = shapely.ops.unary_union([shapely.affinity.translate(sign("1", 0.47, 1.28, 0.24), -0.36, 0), shapely.affinity.translate(sign("9", 0.77, 1.28, 0.24), 0.36, 0)])
    items.append((40.4, -0.12, shapely.affinity.rotate(small, 90, origin=(0, 0))))
    scale(m, items, 22.945, 8.22, "ink")


def lock(m):
    """The catch that holds the focusing ring at infinity: a sprung stud on an arm of that ring."""
    angle, reach = 132.4, 26.0
    foot, _ = spot(angle, reach, 0)
    x, z = foot[0], foot[2]

    def stud(profile, zone="catch", **options):
        m.turn([(r, h + MOUNT) for r, h in profile], zone, at=(x, 0, z), axis="y", **options)

    tip = lambda a: (22.92 * math.sin(math.radians(a)), 22.92 * math.cos(math.radians(a)))
    arm = shapely.ops.unary_union([sg.Point(x, z).buffer(2.95, 24), sg.Polygon([tip(116.3), tip(124), tip(140), tip(148.1)]), sg.Point(*tip(116.3)).buffer(0.05), sg.Point(*tip(148.1)).buffer(0.05)]).convex_hull
    arm = arm.difference(sg.Point(0, 0).buffer(22.6, 90))
    m.mesh(place(slab(arm, 0.96, edge=0.12, steps=2), at=(0, 6.9 + MOUNT, 0), matrix=UP), "catch")
    low = arm.buffer(-0.02)
    m.mesh(place(flat(low, print=False), at=(0, 6.9 + MOUNT, 0), matrix=UP @ np.diag([1.0, 1, -1])), "catch", seen="hero")

    stud([(1.4, 5.35), (2.05, 5.49), (2.2, 5.9), (2.2, 6.6), (1.7, 6.6)], bevel=0.12, segments=36)
    stud([(1.75, 6.5), (1.75, 6.95)], "seam", bevel=0, segments=24)
    stud([(2.42, 7.8), (2.35, 9.82), (2.45, 9.92)], bevel=0, segments=36)
    stud([(2.5, 9.82), (2.82, 10.22), (2.82, 12.44), (2.66, 12.58), (1.9, 12.58)], bevel=0.04, segments=36, teeth=(24, 0.24, 9.87 + MOUNT, 12.74 + MOUNT, "round"))
    stud([(2.0, 12.54), (2.0, 13.85)], "seam", bevel=0, segments=30)
    cap = [(1.9, 13.81), (2.86, 13.81), (2.92, 13.89), (2.92, 14.28), (2.8, 14.35), (2.43, 14.4), (2.43, 15.27), (2.3, 15.32), (1.81, 15.37), (1.81, 15.75), (1.7, 15.81)]
    cap += [(1.16, 15.86), (1.16, 16.28), (1.05, 16.35), (0.67, 16.38), (0.67, 16.57), (0.5, 16.64), (0, 16.64)]
    stud(cap, bevel=0.05, segments=48, marks=0.6)


GRIP = 21.88


def aperture_ring(m):
    """Tube with the aperture ring: a pair of fluted grips on the far sides, each with a notch."""
    turn(m, [(20.14, 18.0), (20.14, 28.7)], "barrel", bevel=0, marks=0.25, segments=128)

    # Half of the ring, from the middle of the figures. The other half is its mirror image
    plain = 20.7
    half = [(a, plain) for a in np.arange(0, 57.3, 4.0 if m.hero else 12.0)]
    ramp = np.linspace(57.25, 76.1, 9 if m.hero else 4)
    half += [(a, plain / math.cos(math.radians(a - 57.25))) for a in ramp]
    if m.hero:
        for a0, a1, count in ((76.15, 87.5, 6), (92.25, 114.3, 11)):
            half += [(a, GRIP - 0.22 * deep) for a, deep in flutes(a0 + 0.1, a1 - 0.1, count, ROUND_FLUTE)]
        # The notch between them, cut like a V
        half += [(89.87 + t * 2.3, GRIP - (1 - abs(t)) * 1.12) for t in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)]
    else:
        half += [(76.3, 21.78), (87.4, 21.78), (92.0, 20.88), (92.4, 21.78), (103.0, 21.78), (114.2, 21.78)]
    back = np.linspace(114.4, 133.25, 9 if m.hero else 4)
    half += [(a, plain / math.cos(math.radians(133.25 - a))) for a in back]
    half += [(a, plain) for a in np.arange(136, 180, 4.0 if m.hero else 12.0)]
    limits = [(-47.5 + a, r) for a, r in half] + [(-47.5 - a, r) for a, r in half if a > 0]
    edge = [(19.98, 28.55), (20.66, 28.55), (20.98, 28.81), (21.28, 29.03), (21.58, 29.25), (21.88, 29.47), (21.88, 32.2), (21.68, 32.38), (21.48, 32.57), (21.28, 32.75), (21.08, 32.93), (20.83, 33.14), (20.74, 33.22), (20.38, 33.23)]
    carved(m, edge, limits, "barrel")
    turn(m, [(20.44, 33.1), (20.44, 33.6)], "seam", bevel=0)

    stops = [(1.84, "16"), (-14.65, "11"), (-31.1, "8"), (-47.55, "5.6"), (-63.95, "4"), (-80.4, "2.8"), (-96.95, "2")]
    parts = {"16": [(-2.3, "1", 0.56), (1.4, "6", 1.12)], "11": [(-1.75, "1", 0.57), (1.2, "1", 0.57)], "8": [(0, "8", 1.16)], "5.6": [(-2.5, "5", 1.12), (2.62, "6", 1.12)], "4": [(0.05, "4", 1.12)], "2.8": [(-2.55, "2", 1.14), (2.6, "8", 1.16)], "2": [(0.05, "2", 1.12)]}
    items = []
    for a, text in stops:
        items.append((a, 1.91, sg.box(-0.12, -0.55, 0.12, 0.58)))
        items += [(a + shift, 0, sign(ch, wide, 1.99, 0.245)) for shift, ch, wide in parts[text]]
        if "." in text:
            items.append((a, -0.85, sign(".", 0.3, 0.3, 0.3)))
    scale(m, items, plain, 30.63, "ink")

    # Set screws in the tube
    for a, tilt in ((11.9, 90), (131.9, 20), (251.9, 45)):
        at, away = spot(a, 20.14, 27.45)
        frame = np.column_stack([np.cross([0, 1.0, 0], away), [0, 1.0, 0], away])
        m.mesh(place(flat(disc2d(0.68, segments=10), print=False), at=at + away * 0.03, matrix=frame), "seam", shade="point", seen="hero")
        m.mesh(place(screw(0.5, height=0.09, turn=tilt, width=0.5), at=at + away * 0.03, matrix=frame), "screw", shade="point", seen="hero")


KNURLS = 163


def front(m):
    """The tube in front of the aperture ring, with two fluted rims, the filter thread and the name ring."""
    turn(m, [(20.51, 33.33), (20.51, 35.62), (20.42, 35.71), (19.98, 35.71)], "barrel", bevel=0.02, marks=0.25, segments=128)
    turn(m, [(20.18, 35.6), (20.18, 38.9)], "seam", bevel=0)
    on(m, around(disc2d(0.61, segments=12), 20.51, 34.21, at_angle=90 + 1.75), "ink")

    if m.hero:
        cuts = lambda r: [(a, r - 0.25 * deep) for a, deep in flutes(0, 360, KNURLS, ROUND_FLUTE)[:-1]]
    else:
        cuts = lambda r: [(a, r - 0.12) for a in np.arange(0, 360, 9.0)]
    carved(m, [(19.98, 36.05), (20.82, 36.05), (20.91, 36.14), (20.91, 38.13), (20.82, 38.22), (20.72, 38.3), (20.62, 38.36), (20.2, 38.38)], cuts(20.91), "rim")
    carved(m, [(20.25, 38.36), (20.4, 38.57), (20.55, 38.78), (20.7, 39.0), (20.79, 39.12), (20.88, 39.23), (20.88, 42.25), (20.78, 42.34), (20.68, 42.38), (20.2, 42.38), (19.78, 42.38), (19.71, 42.33), (19.7, 42.2)], cuts(20.88), "rim")

    # Smooth wall, a ledge and the thread for filters
    thread = []
    for i in range(4 if m.hero else 1):
        thread += [(19.46, 41.42 - i * 0.5), (19.2, 41.17 - i * 0.5)]
    turn(m, [(19.7, 42.25), (19.69, 41.84), (19.24, 41.66), *thread, (19.4, 39.4), (19.4, 39.0)], "thread", bevel=0, segments=96)

    # Name ring, dished towards the glass
    lean = math.atan2(39.54 - 38.47, 19.12 - 16.42)
    turn(m, [(19.5, 39.12), (19.18, 39.1)], "seam", bevel=0, segments=96)
    turn(m, [(19.18, 39.0), (19.18, 39.5), (19.12, 39.54), (16.42, 38.47), (16.34, 38.38), (16.3, 37.2)], "namering", bevel=0.02, marks=0.2, segments=112)
    turn(m, [(16.32, 37.46), (15.85, 37.42), (15.7, 37.55), (15.56, 37.5), (15.5, 37.2)], "inner", bevel=0.02, marks=0.3, segments=96)
    middle = 17.67
    height = 38.47 + (middle - 16.42) * math.tan(lean)

    def around_glass(items, zone):
        """items are (angle, shift outward, shape). They read clockwise from the front."""
        drawn = [shapely.affinity.translate(shape, -math.radians(a) * middle, out) for a, out, shape in items]
        on(m, ring_text(shapely.ops.unary_union(drawn), middle, height, at_angle=90, tilt=math.degrees(lean)), zone)

    letter = lambda a, ch, wide: (a, 0, sign(ch, wide, 1.8, 0.23))
    maker = [
        *[(122.7, "L", 1.04), (115.8, "E", 1.26), (109.5, "I", 0.23), (102.6, "T", 1.02), (95.0, "Z", 1.28)],
        *[(79.8, "W", 1.72), (69.3, "E", 1.26), (60.9, "T", 1.04), (52.9, "Z", 1.28), (43.9, "L", 1.06), (36.0, "A", 1.48), (26.3, "R", 1.22)],
        *[(-72.4, "S", 1.28), (-82.4, "U", 1.3), (-92.9, "M", 1.54), (-104.7, "M", 1.54), (-114.1, "I", 0.23), (-121.5, "C", 1.31), (-131.0, "R", 1.22), (-140.9, "O", 1.31), (-149.9, "N", 1.28)],
    ]
    around_glass([letter(*item) for item in maker], "inkmakerlens")
    serial = zip((5.0, -1.9, -9.4, -17.2, -24.5, -32.1, -39.4), "2086417")
    around_glass([letter(a, ch, 0.57 if ch == "1" else 1.09) for a, ch in serial], "inkmodel")
    speed = [letter(*item) for item in ((-170.55, "1", 0.57), (176.8, "2", 1.09), (161.3, "5", 1.11), (153.0, "0", 1.09))]
    speed += [(-176.7, up, disc2d(0.15, segments=6)) for up in (0.18, -0.7)]
    speed.append((169.7, -0.1, brush([(-0.3, -1.08), (0.3, 1.08)], 0.23, smooth=False)))
    around_glass(speed, "inkname")
    pit = sg.box(-0.72, -1.1, 0.72, 0.45).union(sg.Point(0, 0.45).buffer(0.72, 10))
    around_glass([(a, -0.08, pit) for a in (141.0, -56.8)], "seam")

    m.lens(Glass(at=(0, MOUNT + 37.15, 0), radius=16.4, axis="y", bulge=3.38, depth=38, iris=11.6, blades=10, coats=("#a07a7e", "#a88272", "#5c4640"), strength=1.3))


# -- Mount -------------------------------------------------------------------


def mount(m):
    """What the camera sees: flange, bayonet, the brass ring of the rangefinder and the last glass."""
    turn(m, [(20.12, -4.76), (20.3, -4.7), (20.3, -1.15), (20.9, -1.1), (21.0, -1.0), (21.0, -0.36), (24.0, -0.32), (25.1, -0.3), (25.4, -0.12)], "flange", bevel=0.05, marks=0.8, segments=112)
    turn(m, [(20.12, -5.12), (20.12, -4.76)], "seam", bevel=0, segments=112)
    turn(m, [(19.45, -3.6), (19.5, -3.7), (19.5, -6.6), (19.55, -6.66), (20.3, -6.66), (20.4, -6.56), (20.4, -5.18), (20.12, -5.12)], "flange", bevel=0.03, marks=0.6, segments=96)
    turn(m, [(18.0, -3.62), (18.6, -3.6), (19.45, -3.6)], "ledge", bevel=0, marks=0.6, segments=96)
    turn(m, [(17.4, -3.5), (18.05, -3.5)], "rear", bevel=0, segments=96)

    # Four lugs, each with a slanted start
    for a0, a1 in ((12.0, 31.0), (-88.0, -60.0), (-172.5, -151.5), (94.0, 131.0)):
        outer = [(21.7, a) for a in np.linspace(a0, a1 - 2.5, 14)] + [(20.35, a1 + 2.0)]
        inner = [(20.2, a) for a in np.linspace(a1 + 2.0, a0, 10)]
        ring = sg.Polygon([(r * math.sin(math.radians(a)), r * math.cos(math.radians(a))) for r, a in [*outer, *inner]])
        m.mesh(place(slab(ring, 1.12, edge=0.08, steps=1), at=(0, MOUNT - 5.52, 0), matrix=UP @ np.diag([1.0, 1, -1])), "flange")
        m.mesh(place(flat(ring, print=False), at=(0, MOUNT - 5.52, 0), matrix=UP), "flange", seen="hero")
    # Where the pin of the camera drops in
    at, _ = spot(80.5, 23.35, -0.33)
    m.turn([(1.45, 0), (1.45, 0.02), (1.3, 0.02)], "seam", at=at, axis="-y", bevel=0, segments=28, seen="hero")
    m.turn([(1.28, 0), (1.28, 0.03), (0.8, 0.03), (0.75, 0.01), (0, 0.01)], "flange", at=at, axis="-y", bevel=0, segments=28, seen="hero")

    wall = [(17.1, -7.45), (17.18, -7.6), (17.62, -7.6), (17.72, -7.5), (17.72, -6.7)]
    turn(m, wall, "brass", bevel=0.03, marks=0.5, segments=96)
    turn(m, [(17.72, -6.7), (17.5, -6.6), (17.5, -6.1), (17.72, -6.0)], "inner", bevel=0, segments=96)
    turn(m, [(17.72, -6.0), (17.72, -5.4)], "brass", bevel=0, segments=96)
    turn(m, [(17.72, -5.4), (17.5, -5.3), (17.5, -3.5)], "inner", bevel=0, segments=96)

    def inside(profile, zone, **options):
        # Seen from below, so the way along the profile turns round
        m.turn([(r, -(h + MOUNT)) for r, h in profile], zone, axis="-y", **options)

    thread = []
    for i in range(6 if m.hero else 1):
        thread += [(14.2, -2.4 + i * 0.5), (13.9, -2.15 + i * 0.5)]
    inside([(17.1, -7.45), (17.05, -2.7), (16.9, -2.6), (14.3, -2.6), *thread, (13.9, 0.7), (12.2, 0.7), (12.1, 0.9), (12.1, 2.0), (11.4, 2.1), (11.3, 2.7), (10.6, 2.8), (10.5, 3.2)], "rear", bevel=0.03, marks=0.4, segments=96)
    inside([(10.55, 3.1), (9.0, 2.75), (8.3, 2.63)], "backrim", bevel=0, segments=64, smooth=60)
    inside([(8.3, 2.63), (7.0, 2.42), (4.5, 2.15), (2.0, 2.02), (0, 2.0)], "backglass", bevel=0, segments=64, smooth=60)
