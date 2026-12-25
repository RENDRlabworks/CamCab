"""
Yashica T4 (1990), black, switched on: the cover over its Carl Zeiss Tessar 3,5/35 is open.

Measured from nine photos of two cameras: the front from both sides, the deck, the base and the
back. Their poses were solved together with the size of the body, so the numbers below are
millimetres on the camera. The print was read off the front photo, straightened.
"""

from scipy.interpolate import CloughTocher2DInterpolator, CubicSpline, PchipInterpolator, RBFInterpolator, RectBivariateSpline
from scipy.ndimage import gaussian_filter
from scipy.spatial import Delaunay

import kit
from kit import *
from kit import _divide, _outward, _soften
from parts import *

PAINT = "plastic-smooth~0.74#0e0b11"
"""Front, frame, deck and door are one and the same black paint."""

ZONES = {
    "shell": PAINT,
    "frame": "plastic-smooth~0.74#3a363e",
    "grip": "rubber#1f1f24",
    "panel": "chrome-bright#303032",
    "button": "plastic-smooth~0.86#120b13",
    "display": "gloss-black~0.64#1e141e",
    "well": "matte-black",
    "thread": "gloss-black#050506",
    "ring": "matte-black~0.85#0c0b10",
    "ridges": "anodised~0.72#0c0b0f",
    "screw": "gunmetal#303034",
    "void": "void~0.3",
    # Windows
    "finder": "frosted#65656d",
    "sensor": "frosted#4a4a50",
    "clear": "frosted#38383e",
    "focus": "frosted#42424a",
    "bead": "plastic-grey#86868f",
    "smoke": "window#1e1e22",
    "eye": "window-eye#868d94",
    "glassflash": "flash",
    "glasscover": "frosted#424246",
    "grey": "plastic-grey#8b8f92",
    "film": "window#1a1a20",
    "rim": "plastic-grey#1c1c21",
    "lcd": "lcd#a3a39f",
    "lcdwall": "dial-white#5c5c5e",
    "red": "ink-red#a80e20",
    # Print. The maker's and the model's names can be left out by the app
    "ink": "ink-white#c6c6cd",
    "inktop": "ink-white#c6c6cd",
    "inkmaker": "ink-white#c6c6cd",
    "inkmakerred": "ink-red#a91c2a",
    "inkmakertop": "ink-white#c6c6cd",
    "inkmakerlens": "ink-white#b3b3ba",
    "inkmakerlensred": "ink-red#a01a26",
    "inkmodel": "ink-red#a91c2a",
    "inkring": "ink-white#b3b3ba",
    "inkblind": PAINT,
    "inkmodelblind": PAINT,
}

FACTORY = "black"
SILVER, BLACK = "silver-paint", PAINT
ROLES = {
    "metal": ["frame"],
    "base": [],
    "ink": ["inktop", "inkmakertop"],
    "skin": ["shell"],
    "barrel": [],
    "barrel-ink": [],
}

OPEN = True
"""The round cover over the lens."""

DECK = 63.1
AXIS = (-5.7, 29.5)


def build(m):
    front_shell(m)
    windows(m)
    front_print(m)
    slider(m)
    frame(m)
    deck(m)
    strap_lug(m)
    latches(m)
    door(m)
    underneath(m)
    lens(m)
    core(m)


# -- Tools -----------------------------------------------------------------

UP = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]
"""Lays something drawn in (x, z) face up. The others are for (x, z) face down and (x, y) facing back."""
DOWN = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
REARWARD = [[1, 0, 0], [0, 1, 0], [0, 0, -1]]


def curve(*points):
    """A smooth line through (x, value) points that never overshoots. Beyond its ends it stays level."""
    x, y = np.array(sorted(points), float).T
    line = PchipInterpolator(x, y)
    return lambda q: line(np.clip(q, x[0], x[-1]))


def climb(*points):
    """A height that grows with the given slopes. points lists (x, slope)."""
    x = np.linspace(min(points)[0], max(points)[0], 500)
    slope = curve(*points)(x)
    y = np.r_[0, np.cumsum((slope[1:] + slope[:-1]) / 2 * np.diff(x))]
    return lambda q: np.interp(q, x, y)


def path(points, n, soft=True):
    """n points evenly spread along a line through the given ones."""
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return PchipInterpolator(s, p)(t) if soft else np.column_stack([np.interp(t, s, q) for q in p.T])


def oval(cx, cy, rx, ry, a0=0, a1=360, n=28):
    return [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n + 1))]


def few(n, least=2):
    """A number of steps, fewer of them on the rack."""
    return max(round(n / 3.5), least) if kit._shelf else n


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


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


def ring(shape):
    """The outline of a shape as points, anticlockwise."""
    return np.array(sg.polygon.orient(shape).exterior.coords)[:-1]


def cells(plate, step=3.5):
    """
    Triangles of a plate with points spread over it, so that it can follow a curved face. No point is
    added on its outline, so it closes without a gap against any neighbour that shares the outline.
    """
    step *= 2.4 if kit._shelf else 1
    out = []
    for p in shapely.get_parts(plate):
        if p.geom_type != "Polygon" or p.area < 1e-6:
            continue
        rings = [np.array(r.coords)[:-1] for r in (p.exterior, *p.interiors)]
        rings = [r[np.linalg.norm(r - np.roll(r, 1, 0), axis=1) > 1e-7] for r in rings]
        a, b = np.concatenate(rings), np.concatenate([np.roll(r, -1, 0) for r in rings])
        x0, y0, x1, y1 = p.bounds
        gx, gy = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step))
        g = np.column_stack([gx.ravel(), gy.ravel()])
        shapely.prepare(p)
        g = g[shapely.contains_xy(p, g[:, 0], g[:, 1])]
        clear = np.linalg.norm(g[:, None] - ((a + b) / 2)[None], axis=2) - np.linalg.norm(b - a, axis=1) * 0.55 - 0.05
        g = g[(clear > 0).all(1)] if len(g) else g
        points = np.concatenate([a, g])
        f = Delaunay(points).simplices
        middle = points[f].mean(1)
        f = f[shapely.contains_xy(p, middle[:, 0], middle[:, 1])]
        t = points[f]
        area = abs((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1]) - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1])).sum() / 2
        if abs(area - p.area) > 1e-5 * p.area:
            corners = shapely.get_coordinates(shapely.constrained_delaunay_triangles(p)).reshape(-1, 4, 2)[:, :3]
            points, f = np.unique(np.round(corners.reshape(-1, 2), 6), axis=0, return_inverse=True)
            f = f.reshape(-1, 3)
        v = np.column_stack([points, np.zeros(len(points))])
        out.append(_outward(v, np.tile([0.0, 0, 1], (len(v), 1)), f))
    return merge(out)


def rounded(points, n=90):
    """A smooth closed outline through the given points."""
    p = np.array([*points, points[0]], float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** 0.5)]
    p = CubicSpline(s, p, bc_type="periodic")(np.linspace(0, s[-1], few(n, 24) + 1)[:-1])
    return sg.Polygon(p).buffer(0)


def bend(mesh, height, matrix=None):
    """Lifts something drawn flat onto a gently curved face. height(u, v) is the shape of the face, matrix turns it to where it belongs."""
    if isinstance(mesh, list):
        return [bend(q, height, matrix) for q in mesh]
    v, n, f = mesh
    if not len(f):
        return mesh
    u, w, e = v[:, 0], v[:, 1], 1e-2
    lean = np.column_stack([height(u + e, w) - height(u - e, w), height(u, w + e) - height(u, w - e)]) / (2 * e)
    v = np.column_stack([u, w, v[:, 2] + height(u, w)])
    n = np.column_stack([n[:, :2] - lean * n[:, 2:], n[:, 2]])
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    return place((v, n, f), matrix=np.eye(3) if matrix is None else matrix)


def ribbon(points, rows, closed=False, lift=0.035):
    """Flat strips along a line, lit as if they were rounded. rows lists (distance to the right of the line, lean to the right in degrees)."""
    p = np.asarray(points, float)
    side = beside(p, 1, closed) - p
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    out, count = [], len(p)
    i = np.arange(count if closed else count - 1)
    j = (i + 1) % count
    f = np.concatenate([np.stack([i, j, i + count], 1), np.stack([j, j + count, i + count], 1)])
    for (a, lean_a), (b, lean_b) in zip(rows, rows[1:]):
        vs, ns = [], []
        for by, lean in ((a, lean_a), (b, lean_b)):
            t = math.radians(lean)
            vs.append(np.column_stack([beside(p, by, closed), np.full(count, lift)]))
            ns.append(np.column_stack([side * math.sin(t), np.full(count, math.cos(t))]))
        out.append(_outward(np.concatenate(vs), np.concatenate(ns), f))
    return merge(out)


def joint(m, points, on, zone="shell", gap=0.18, edge=0.16, closed=False, reach=3.0):
    """A fine joint drawn on a face: a dark line between two edges that catch the light. on() puts flat things onto the face."""
    if kit._shelf and gap < 0.25:
        return
    line = sg.LineString([*points, points[0]] if closed else points)
    p = shapely.get_coordinates(shapely.segmentize(line, reach))
    p = p[:-1] if closed else p
    m.mesh(on(ribbon(p, [(-gap / 2, 0), (gap / 2, 0)], closed)), "void", shade="point")
    if m.hero:
        for rows in ([(gap / 2, -30), (gap / 2 + edge, 0)], [(-gap / 2 - edge, 0), (-gap / 2, 30)]):
            m.mesh(on(ribbon(p, rows, closed)), zone, shade="point")


def sheet(points, away=(0, 30, 0), flip=False):
    """A smooth surface through a grid of points, [row][column]. away is a point behind it."""
    p = np.asarray(points, float)
    n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    if ((p - np.asarray(away, float)) * n).sum() < 0:
        n = -n
    rows, columns = p.shape[:2]
    a = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    f = np.concatenate([np.stack([a, a + 1, a + columns + 1], 1), np.stack([a, a + columns + 1, a + columns], 1)])
    return _outward(p.reshape(-1, 3), n.reshape(-1, 3), f)


def pad(shape, high, edge, steps=4, deep=0.6, step=3.5):
    """A raised plate with rounded edges, drawn flat: its top and its edges."""
    a = np.radians(np.linspace(0, 90, few(steps, 1) + 1))
    points = ring(shapely.segmentize(shape, 2.5) if not kit._shelf else shape.simplify(0.1))
    side = [(0.0, high - deep), *[(-edge * (1 - math.cos(t)), high - edge * (1 - math.sin(t))) for t in a]]
    top = cells(sg.Polygon(beside(points, -edge)).buffer(0), step)
    return merge([(top[0] + [0, 0, high], top[1], top[2]), moat(points, side, smooth=50)])


def fitted(text, width, height, stroke):
    """An engraved word drawn to an exact size, middle at the origin."""
    shape = engraved(text, height, stroke)
    x0, y0, x1, y1 = shape.bounds
    shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return shapely.affinity.scale(shape, (width - stroke) / (x1 - x0 - stroke), (height - stroke) / (y1 - y0 - stroke), origin=(0, 0))


def strokes(lines, width, cap="round"):
    style = dict(cap_style=cap, join_style="round" if cap == "round" else "mitre")
    return shapely.ops.unary_union([sg.LineString(l).buffer(width / 2, 5, **style) for l in lines])


def star(r, width):
    return strokes([[(-r * math.cos(t), -r * math.sin(t)), (r * math.cos(t), r * math.sin(t))] for t in np.radians([30, 90, 150])], width)


# -- Shape of the body -----------------------------------------------------

ACROSS = curve((-60, 17.4), (-48, 18.05), (-40, 18.25), (-30, 18.25), (-23.5, 18.35), (-14, 18.78), (-3, 18.99), (9, 18.76), (22, 18.0), (30, 17.27), (41, 15.93), (47, 15.05), (53, 14.0), (60, 12.7))
FALL = curve((-80, 0.62), (-34, 0.62), (-14, 1), (20, 1), (28, 0.86), (40, 0.66), (50, 0.36), (54, 0.22), (80, 0.2))


def front(x, y):
    """How far the front reaches forward. It swells in the middle and leans back toward the top."""
    return ACROSS(x) - FALL(x) * 4.43e-3 * np.maximum(y - 32.6, 0) ** 2 + 0.0012 * (y - 30) - 0.0008 * np.maximum(24 - y, 0) ** 2


RISE = curve((-60, DECK), (30, DECK), (36.5, 62.95), (46.3, 62.6), (49.4, 62.2), (56, 61.0))
"""Height of the deck over x: it sinks a little at the flash."""
SEAM = curve((-50, 7.4), (-44, 7.7), (-34, 8.2), (-24, 8.45), (-16, 8.4), (-6, 8.2), (2, 7.95), (6, 7.75), (12, 7.4), (18, 7.1), (24, 6.8), (29, 6.75), (36, 6.85), (44, 7.05), (48, 7.2), (50, 7.2))
"""Depth of the joint between front and deck, over x."""
REAR = curve((40, -8.4), (36, -8.4), (34, -8.5), (26, -8.8), (18, -9.2), (10, -9.8), (4, -10.2), (-6, -10.75), (-14, -11.1), (-36, -11.3), (-47, -11.2))
"""Depth of the joint between deck and door."""
FOOT = curve((40, -10.2), (34, -10.2), (16, -10.6), (0, -10.9), (-8, -11.2), (-24, -11.45), (-32, -11.5), (-44, -11.2), (-48, -11.0))
"""The same underneath."""

JOINT = curve((59.5, -34.9), (53, -33.15), (47.5, -31.65), (42.5, -30.4), (36, -28.9), (30, -27.8), (24, -26.8), (18, -26.05), (12, -25.5), (8, -25.3), (2, -25.5))
"""Where the grip ends and the front plate begins, x over height."""


def deck_height(x, z):
    """Around the release it lies a touch higher, behind a soft curved step."""
    inside = ease((SEAM(x) - z) / 2.5) * ease((z - REAR(x)) / 2.5) * ease((x + 46.5) / 5)
    return RISE(x) + 0.36 * ease((STEP(z) + 0.55 - x) / 1.1) * inside


STEP = curve((12, -18.0), (7, -19.5), (3, -21.5), (-1, -23.0), (-5.5, -24.3), (-10, -25.4), (-14, -26.2))


def wall_left(z, y):
    """The left end, from the deck down to the strap lug, as distance to the left."""
    a = np.clip((z + 12) / 18.6, 0, 1)
    top = lambda x, r, h: -x + r * np.sqrt(np.maximum(1 - (np.maximum(y - 51.6, 0) / h) ** 2, 0))
    fore = np.where(y > 51.6, top(-46.5, 10.6, 11.5), -LEFT_FORE(y))
    rear = np.where(y > 51.6, top(-46.5, 10.3, 11.4), -LEFT_REAR(y))
    return a * fore + (1 - a) * rear + LUG(y)


LEFT_FORE = curve((14.25, -57.25), (28.7, -57.4), (41.8, -57.3), (51.6, -57.1))
LEFT_REAR = curve((15.5, -56.95), (29.1, -57.15), (42.5, -57.0), (51.6, -56.8))
LUG = curve((1, 3.65), (2, 3.7), (6.7, 3.75), (7, 3.68), (8, 3.0), (9, 2.3), (10, 1.65), (11, 1.05), (12, 0.58), (13.3, 0.2), (15, 0.02), (16.5, 0))
"""How far the strap lug stands out, over height."""

CORNER = [(57.2, 7.2), (57.6, 3.0), (57.93, -1.7), (57.8, -5.0), (57.3, -8.0), (56.1, -10.95), (53.5, -13.05), (50.3, -14.3), (47.7, -15.05), (45.5, -15.35), (43.0, -15.55), (36.2, -15.7)]
"""The right end from above: from the front joint around the rear corner to the hinge."""
END = curve(*[(z, x) for x, z in CORNER[:5]])


def flank(s, y):
    """
    A point on the right end. s runs along CORNER from 0 to 1, y is the height. Beside the hinge its
    edge is the one of the door, so that only one thin line parts them.
    """
    s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float))
    p, last, (x, z) = _flank(s, y), _flank(np.ones(y.shape), y), hinge_edge(y)
    high = ease((y - 20) / 20)
    part = high * ease((s - 0.76) / 0.24) + (1 - high) * ease((s - 0.88) / 0.12)
    p[..., 0] += (x + 0.3 - last[..., 0]) * ease((s - 0.93) / 0.07)
    p[..., 2] += (z - last[..., 2]) * part
    return p


def hinge_edge(y):
    """x and z of the edge of the door at the hinge."""
    x, top = 35.3, float(RISE(35.3))
    y = np.clip(y, 0, top)
    into = np.minimum(np.where(y > 30, (top - y) / float(OVER(x)), y / float(UNDER(x))), 1)
    sweep = np.sqrt(1 - (1 - into) ** 2)
    start = np.where(y > 30, float(REAR(x)), float(FOOT(x)))
    return x + 0.75 * sweep, start + (back(np.full(y.shape, 36.05), y) - start) * sweep


def _flank(s, y):
    """The end rolls over into the deck and into the base, with a wider sweep to the side than to the rear."""
    s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float))
    way = path(CORNER, 121)
    along = np.gradient(way, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    t = np.linspace(0, 1, 121)
    x, z, nx, nz = (np.interp(s, t, q) for q in (*way.T, -along[:, 1], along[:, 0]))
    top, low = flank_top(x, nx), 5.0 - 1.8 * (1 - np.abs(nx))
    high = 7.6 - 1.6 * (1 - np.abs(nx))
    over = 1 - np.sqrt(np.maximum(1 - np.clip((y - top + high) / high, 0, 1) ** 2, 0))
    below = 1 - np.sqrt(np.maximum(1 - np.clip((low - y) / low, 0, 1) ** 2, 0))
    lean = LEAN * (np.clip(y, 5, 54.6) - 27) ** 2
    return np.stack([x - nx * (7.35 * over + 4.25 * below + lean), y, z - nz * (4.9 * over + 3.2 * below + lean)], -1)


LEAN = 0.00042
"""How much the right end curves in toward the deck and the base."""


def flank_top(x, nx):
    return RISE(x - nx * (7.35 + LEAN * 27.6**2))



BULGE = curve((40, -15.55), (36, -15.6), (20, -16.4), (5, -17.25), (-10, -17.95), (-25, -18.35), (-40, -18.25), (-48, -17.7), (-54, -16.7), (-60, -15.5))
"""Depth of the back over x, where it stands upright."""
BEND = climb((47, 0), (49, 0.015), (50, 0.035), (51, 0.08), (52, 0.12), (54, 0.17), (56, 0.22), (58, 0.27), (60, 0.33), (64, 0.37))
SHARE = [
    [10, 20, 38, 25, 10, 4, 4, 8, 25, 55, 80, 100],
    [10, 20, 38, 25, 10, 4, 4, 9, 28, 58, 83, 100],
    [10, 20, 38, 25, 11, 6, 7, 13, 35, 65, 88, 100],
    [10, 20, 38, 25, 13, 9, 12, 19, 42, 72, 94, 100],
    [10, 20, 39, 28, 17, 16, 22, 29, 50, 78, 97, 100],
    [10, 20, 40, 31, 23, 27, 36, 42, 60, 82, 100, 100],
    [10, 20, 40, 35, 32, 40, 50, 55, 68, 86, 100, 100],
    [10, 20, 40, 38, 39, 48, 58, 63, 74, 90, 100, 100],
]
"""
Its upper part bends forward: BEND over y at the hinge, and this many hundredths of it elsewhere, across at
x = -46, -41, -36, -31, -26, -20, -14, -8, 2, 12, 24, 40, up every 2 mm from y = 48 to 62.
"""
SHARE = RectBivariateSpline([-46, -41, -36, -31, -26, -20, -14, -8, 2, 12, 24, 40], np.arange(48, 63, 2), np.array(SHARE).T / 100, kx=2, ky=2)
RIDGE = path([(-14, 61.6), (-22, 60.6), (-29, 59.2), (-32, 58.4), (-35.1, 57.5), (-37.9, 56.4), (-40.2, 55.0), (-42.3, 53.2), (-44.1, 51.0), (-45.7, 48.2), (-46.7, 45.3), (-47.4, 42.3), (-48.1, 37), (-48.9, 32), (-49.7, 26)], 400)
"""The crest beside the hollow for the thumb, seen through the camera from the front."""
STEEP = curve((-49.7, 0.08), (-48.9, 0.12), (-48.1, 0.17), (-47.4, 0.23), (-46.7, 0.3), (-45.7, 0.34), (-44.1, 0.34), (-42.3, 0.28), (-41, 0.3), (-39, 0.5), (-36, 0.55), (-30, 0.45))
"""How steeply the back falls away behind the crest, over the x of the crest."""


def _back():
    """Beyond the crest, which stands up a little, the back falls away toward the corner."""
    x, y = np.arange(-66, 46.1, 0.3), np.arange(-8, 70.1, 0.3)
    u, v = np.meshgrid(x, y, indexing="ij")
    crest, here = sg.LineString(RIDGE), shapely.points(u, v)
    shapely.prepare(crest)
    far = shapely.distance(crest, here)
    beyond = np.where(shapely.contains_xy(sg.Polygon([*RIDGE, (-49.7, -10), (60, -10), (60, 61.6)]), u, v), -far, far)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(RIDGE, axis=0), axis=1))]
    main = BULGE(u) + BEND(v) * SHARE.ev(np.clip(u, -46, 40), np.clip(v, 48, 62))
    steep = STEEP(np.interp(shapely.line_locate_point(crest, here), along, RIDGE[:, 0])) * ease((v - 22) / 8) * ease((-22 - u) / 8)
    drop = steep * 0.55 * np.logaddexp(0, beyond / 0.55)
    room = np.maximum(-12.6 - main, 0.25)
    lip = 0.2 * steep * np.exp(-(((beyond + 0.9) / 0.8) ** 2))
    return RectBivariateSpline(x, y, gaussian_filter(main + drop / (1 + (drop / room) ** 4) ** 0.25 - lip, 0.6))


BACK = _back()
THUMB = [
    [26, 19, 4, 7, 28, 34, 11, -17, -13, 15, 45, 61, 64, 65],
    [21, 12, -9, -8, 12, 25, 9, -19, -19, 9, 40, 54, 56, 59],
    [13, 11, -13, -17, -1, 14, 8, -13, -14, 7, 32, 44, 47, 52],
    [12, 26, -1, -19, -8, 6, 5, -5, -5, 10, 27, 35, 40, 47],
    [22, 45, 17, -18, -10, 2, 5, 3, 5, 15, 26, 31, 35, 41],
    [45, 59, 29, -16, -13, -3, 5, 8, 11, 19, 28, 31, 32, 36],
    [74, 72, 36, -14, -17, -9, 3, 8, 11, 21, 27, 28, 29, 32],
    [106, 87, 42, -9, -18, -14, -1, 7, 12, 20, 21, 22, 24, 28],
    [134, 104, 44, -6, -16, -16, -4, 9, 17, 18, 15, 14, 19, 25],
    [126, 97, 35, -9, -15, -17, -5, 10, 20, 20, 15, 13, 18, 23],
    [60, 41, 7, -21, -20, -20, -8, 8, 21, 23, 20, 18, 20, 25],
    [-33, -36, -38, -40, -29, -25, -14, 8, 19, 24, 23, 22, 27, 32],
    [-128, -109, -85, -58, -38, -28, -22, 7, 18, 22, 24, 28, 38, 44],
    [-218, -176, -129, -75, -46, -28, -27, -4, 19, 21, 23, 33, 51, 57],
    [-304, -241, -165, -87, -47, -26, -16, -11, 11, 20, 18, 28, 51, 57],
    [-375, -293, -192, -105, -48, -13, 11, 3, 5, 11, 11, 10, 21, 33],
    [-420, -321, -212, -123, -43, 13, 33, 28, 9, 0, 14, 5, -7, 9],
    [-447, -338, -230, -126, -25, 38, 58, 62, 33, 24, 44, 48, 28, 22],
    [-467, -354, -241, -119, 4, 81, 102, 96, 74, 70, 79, 92, 79, 53],
    [-481, -358, -235, -106, 21, 106, 127, 118, 105, 99, 98, 104, 97, 74],
]
"""
The corner beside the thumb, in hundredths of a millimetre: how much further forward it lies than the plain
shape above. Every 2 mm, across from x = -58 to -32, up from y = 25 to 63. Worked out from the greys of both
photos of the back: what a glossy black surface shows depends on nothing but its slope.
"""
THUMB = RectBivariateSpline(np.arange(-58, -31, 2), np.arange(25, 64, 2), np.array(THUMB).T / 100)


def plain(x, y):
    """Depth of the back without the correction beside the thumb."""
    return BACK.ev(*np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)))


def thumb(x, y):
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return THUMB.ev(np.clip(x, -58, -32), np.clip(y, 25, 63)) * ease((-33 - x) / 5) * ease((y - 22) / 12)


def back(x, y):
    """Depth of the back."""
    return plain(x, y) + thumb(x, y)


def on_front(mesh):
    return bend(mesh, front)


def on_deck(mesh):
    return bend(mesh, deck_height, UP)


def on_door(mesh):
    return bend(mesh, lambda x, y: -back(x, y), REARWARD)


def on_left(mesh):
    """Drawn in (z, y)."""
    return bend(mesh, wall_left, [[0, 0, -1], [0, 1, 0], [1, 0, 0]])


def on_right(mesh):
    """Drawn in (z, y)."""
    return bend(mesh, lambda z, y: END(z) - LEAN * (y - 27) ** 2, [[0, 0, 1], [0, 1, 0], [1, 0, 0]])


def on_base(mesh):
    return bend(mesh, lambda x, z: -LUG_FOOT(x), DOWN)


class Grid:
    """A smooth surface through rows of points, of which patches go to different zones."""

    def __init__(self, points, away=(0, 30, 0), closed=False):
        p = self.p = np.asarray(points, float)
        if closed:
            q = np.concatenate([p[:, -2:-1], p, p[:, 1:2]], 1)
            across = np.gradient(q, axis=1)[:, 1:-1]
        else:
            across = np.gradient(p, axis=1)
        n = np.cross(across, np.gradient(p, axis=0))
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
        self.n = -n if ((p - np.asarray(away, float)) * n).sum() < 0 else n

    def patch(self, rows=slice(None), columns=slice(None)):
        p, n = self.p[rows][:, columns], self.n[rows][:, columns]
        r, c = p.shape[:2]
        a = (np.arange(r - 1)[:, None] * c + np.arange(c - 1)).ravel()
        f = np.concatenate([np.stack([a, a + 1, a + c + 1], 1), np.stack([a, a + c + 1, a + c], 1)])
        return _outward(p.reshape(-1, 3), n.reshape(-1, 3), f)

    def pick(self, triangles):
        """Single triangles, each given as three (row, column) pairs."""
        t = np.array(triangles).reshape(-1, 2)
        return _outward(self.p[t[:, 0], t[:, 1]], self.n[t[:, 0], t[:, 1]], np.arange(len(t)).reshape(-1, 3))


def crack(m, points, sides, zone="shell", gap=0.18, edge=0.16):
    """The same as joint() along points in space. sides lists (way along the surface, its normal) for either side. gap can be one width or a width for every point."""
    if kit._shelf and np.max(gap) < 0.25:
        return
    p = np.asarray(points, float)
    gap = np.broadcast_to(np.asarray(gap, float), len(p))[:, None]
    unit = lambda q: q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)
    i = np.arange(len(p) - 1)
    f = np.concatenate([np.stack([i, i + 1, i + len(p)], 1), np.stack([i + 1, i + 1 + len(p), i + len(p)], 1)])
    for way, normal in sides:
        way, normal = unit(np.broadcast_to(np.asarray(way, float), p.shape)), unit(np.broadcast_to(np.asarray(normal, float), p.shape))
        base = p + normal * 0.035
        m.mesh(_outward(np.concatenate([base, base + way * gap / 2]), np.concatenate([normal, normal]), f), "void", shade="point")
        if m.hero:
            lean = math.radians(30)
            ns = np.concatenate([normal * math.cos(lean) - way * math.sin(lean), normal])
            m.mesh(_outward(np.concatenate([base + way * gap / 2, base + way * (gap / 2 + edge)]), ns, f), zone, shade="point")


def coons(top, bottom, left, right, across, down):
    """A surface between four edges. top and bottom run from left to right, left and right from top to bottom."""
    t, b, l, r = path(top, across), path(bottom, across), path(left, down), path(right, down)
    u, v = np.linspace(0, 1, across)[None, :, None], np.linspace(0, 1, down)[:, None, None]
    corners = (1 - u) * (1 - v) * t[0] + u * (1 - v) * t[-1] + (1 - u) * v * b[0] + u * v * b[-1]
    return (1 - v) * t[None] + v * b[None] + (1 - u) * l[:, None] + u * r[:, None] - corners


# -- Front -----------------------------------------------------------------

CREASE_TOP = curve((-41.5, 58.3), (-39, 58.9), (-32, 59.6), (-24, 60.15), (-10, 60.4), (10, 60.35), (20, 60.25), (32, 60.0), (40, 59.8), (48.6, 59.5))
CREASE_LOW = curve((-40.2, 2.8), (-26, 2.4), (0, 3.0), (18, 3.7), (33, 4.1), (42, 5.1), (47.4, 6.0))
CREASE_RIGHT = curve((12.2, 53.4), (30, 53.3), (46, 52.7), (55.8, 52.3))
LAND = curve((-46, 12.3), (4, 12.4), (12, 12.1), (27, 11.8), (36, 11.35), (44, 11.05), (52, 11.4))
"""Where the slope would meet the level part of the base, over x. It runs out into it with a wide sweep."""
SWEEP = 2.2

PANEL = path([(-7.7, 60.8), (-7.3, 59.3), (-6.5, 57), (-5.7, 55), (-4.7, 53.6), (-3.4, 52.5), (-2, 52.03), (1, 51.95), (4, 51.9), (8, 51.65), (12, 51.0), (16, 50.15), (20, 49.3), (24, 48.6), (28, 48.05), (32, 47.7), (36, 47.5), (40, 47.4), (44, 47.4), (48, 47.55), (51.45, 47.9)], 46)
"""The lower edge of the glossy panel around the windows."""

CORNER_LAP = curve((0, 1.65), (0.25, 1.55), (0.5, 1.2), (0.75, 0.9), (1, 0.8))
"""How far the edge of the panel is rounded around its upper right corner."""

RIM = {}
"""The front joint, station by station, as front_shell() leaves it for the frame."""

SCOOP = [(-6.0, 29.6), 17.6, 14.95]
WELL = 14.2


def rim():
    """
    Stations around the front, clockwise from the upper left: crease, end of the slope behind it, how far
    the crease is rounded on either side, and where the slope swells. Marks say where the sides begin.
    """
    crease, end, soft, swell, at = [], [], [], [], {}

    def add(c, e, s, w):
        crease.append(c), end.append(e), soft.append(s), swell.append(w)

    grip, plate, panel, foot = (2.4, 1.7), (0.8, 0.9), (0.25, 1.65), (1.2, 1.3)
    mix = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    xs = np.concatenate([np.linspace(-41.5, -34.85, few(5)), np.linspace(-34.85, -7.7, few(11))[1:], np.linspace(-7.7, 48.6, few(21, 5))[1:]])
    for x in xs:
        way = x - 5.0 * float(ease((-35.5 - x) / 6)) + 0.8 * float(ease((x - 38) / 10.6))
        add((x, CREASE_TOP(x)), (way, RISE(way), SEAM(way)), grip if x < -34.9 else panel if x > -7.8 else mix(plate, (2.0, 1.6), float(ease((-8 - x) / 26.85))), (0.40, 0.85))
    at["grip end"] = int(np.argmin(abs(xs + 34.85)))
    at["panel"] = int(np.argmin(abs(xs + 7.7)))
    at["corner"] = len(crease) - 1
    n = few(8)
    side = lambda y: tuple(flank(0.0, y))
    high = float(flank_top(*flank_side(0.0)))
    for i, c in enumerate(oval(48.6, 55.8, 3.7, 3.7, 90, 0, n)):
        if i:
            t = i / n
            add(c, side(high - 7.6 * (1 - math.cos(t * math.pi / 2))), (0.25 + 0.55 * float(ease(t * 1.4 - 0.4)), float(CORNER_LAP(t))), (0.42 + 0.05 * t, 0.85 + 0.95 * t))
    at["right"] = len(crease) - 1
    for t in np.linspace(0, 1, few(14, 4))[1:]:
        y, h = 55.8 - 43.6 * t, high - 7.6 - (high - 12.6) * t
        add((CREASE_RIGHT(y), y), side(h), plate, (0.47, 1.8))
    at["low right"] = len(crease) - 1
    n, half = few(16, 6), few(8, 3)
    toe = side(0.0)
    turn = np.concatenate([path([side(y) for y in (5, 3.6, 2.4, 1.4, 0.65, 0.2, 0.03, 0)], half + 1), path([toe, (52.2, 0, 7.05), (51.4, 0, 7.7), (50.7, 0, 8.45), (50.0, 0, LAND(50) - SWEEP)], n - half + 1)[1:]])
    at["toe"] = len(crease) - 1 + half
    for i, (c, e) in enumerate(zip(oval(47.4, 12.2, 6, 6.2, 0, -90, n), turn)):
        if i:
            add(c, tuple(e), mix(plate, foot, i / n), (0.47, 1.8 - 0.9 * i / n))
    at["bottom"] = len(crease) - 1
    xs = np.concatenate([np.linspace(47.4, 28.5, few(6, 3)), np.linspace(28.5, 3, few(12, 4))[1:], np.linspace(3, -25.5, few(8, 3))[1:], np.linspace(-25.5, -40.2, few(5))[1:]])
    for x in xs[1:]:
        way = x + 2.6 * float(ease((x - 36) / 11.4)) - 4.8 * float(ease((-29 - x) / 11.2))
        add((x, CREASE_LOW(x)), (way, 0.0, LAND(way) - SWEEP), grip if x < -25.6 else foot, (0.5, 0.9))
    at["grip foot"] = at["bottom"] + int(np.argmin(abs(xs + 25.5)))
    at["low left"] = len(crease) - 1
    # Over the strap lug the stations are the ones of the lug, so that both close without a gap
    first, start = few(5, 3), (-45.0, 0.0, float(LAND(-45)) - SWEEP)
    levels = lug_levels()[::-1]
    count = len(levels) - 2
    turn = np.concatenate([path([start, (-46.3, 0, 9.3), (-47.5, 0, 8.5), (LUG_X(0), 0, LUG_Z(0))], first + 1), [(float(LUG_X(y)), y, float(LUG_Z(y))) for y in levels[1:count]]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(turn, axis=0), axis=1))]
    s /= s[-1]
    at["heel"] = len(crease) - 1 + first
    for t, e in zip(s[1:], turn[1:]):
        a = math.radians(270 - 90 * t)
        add((-40.2 + 8.3 * math.cos(a), 11 + 8.2 * math.sin(a)), tuple(e), grip, (0.5, 0.9 + 1.7 * t))
    at["left"] = len(crease) - 1
    low = levels[count - 1]
    for h in [*levels[count:], *np.linspace(17, 51.6, few(12, 3) + 1)[1:]]:
        add((-48.5, 11 + 40 * (h - low) / (51.6 - low)), (float(LEFT_FORE(h)), h, 6.7 - 0.1 * (h - 14) / 37.6), grip, (0.5, 2.6))
    at["high left"] = len(crease) - 1
    n = few(11, 4)
    for i, (c, e) in enumerate(zip(oval(-41.5, 51, 7, 7.3, 180, 90, n), oval(-46.5, 51.6, 10.6, 11.5, 180, 90, n))):
        if i:
            t = i / n
            add(c, (*e, 6.6 + 0.95 * t), grip, (0.5 - 0.1 * t, 2.6 - 1.75 * t))
    crease[-1], end[-1] = crease[0], end[0]
    # Underneath, the slope runs out into the level base without a seam
    end = np.array(end, float)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(end, axis=0), axis=1))]
    level = ease((far - far[at["toe"]] + 3) / 3) * ease((far[at["heel"]] + 3 - far) / 3)
    return np.array(crease, float), end, np.array(soft, float), np.array(swell, float), level, at


def front_shell(m):
    crease, end, soft, swell, level, at = rim()
    inner = beside(crease[:-1], soft[:-1, :1])
    inner = np.concatenate([inner, inner[:1]])
    lift = lambda q: np.column_stack([q, front(q[:, 0], q[:, 1])])
    a, c = lift(inner), lift(crease)
    turn = lambda p, q, r, t: (1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r
    way = np.column_stack([crease - inner, np.linalg.norm(crease - inner, axis=1)])
    ahead = (end - c) * [1, 0, 1]
    ahead *= SWEEP / np.maximum(np.linalg.norm(ahead, axis=1, keepdims=True), 1e-9)
    first, k = few(4, 1), 0.62

    def slope(stop, sweep):
        """Rows from the face over the rounded crease and down a swelling slope, which may run out level."""
        chord = stop - c
        along = chord / np.linalg.norm(chord, axis=1, keepdims=True)
        out = way - (way * along).sum(1, keepdims=True) * along
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        middle = c + chord * swell[:, :1] + out * swell[:, 1:]
        b = middle - c
        b = c + b / np.linalg.norm(b, axis=1, keepdims=True) * soft[:, 1:]
        lines = [turn(a, c, b, t) for t in np.linspace(0, 1, first + 1)] + [turn(b, middle, stop, t) for t in np.linspace(0, k, few(6) + 1)[1:]]
        foot = lines[-1]
        for t in np.linspace(0, 1, few(6) + 1)[1:]:
            lines.append(turn(foot, stop, end, t) if sweep else turn(b, middle, stop, k + (1 - k) * t))
        return np.array(lines)

    rows = slope(end, False) * (1 - level[:, None]) + slope(end - ahead, True) * level[:, None]
    grid = Grid(rows, closed=True)
    flat_ = level * (end[:, 1] < 1e-6)
    grid.n[-1] = grid.n[-1] * (1 - flat_[:, None]) + np.outer(flat_, [0, -1, 0])
    grid.n[-1] /= np.linalg.norm(grid.n[-1], axis=1, keepdims=True)
    grid.n[0] = lift_normals(inner)
    # At its upper right corner the joint of the panel comes over the rounded edge onto the face
    start, over, stop = at["panel"], at["corner"] + few(8) // 4, at["corner"] + few(8) // 4 + (first if m.hero else 0)
    glossy_, plain = [], []
    for c in range(over, stop):
        r = first - 1 - (c - over)
        for q in range(first):
            corners = (q, c), (q, c + 1), (q + 1, c + 1), (q + 1, c)
            if q != r:
                (glossy_ if q < r else plain).extend((corners[:3], (corners[0], *corners[2:])))
            else:
                glossy_.append((corners[0], corners[1], corners[3]))
                plain.append(corners[1:])
    strip = slice(0, first + 1)
    # The panel stays flat up to its joint
    calm = lambda q: (q[0], (lambda n: n / np.linalg.norm(n, axis=1, keepdims=True))(0.2 * q[1] + 0.8 * lift_normals(q[0][:, :2])), q[2])
    m.mesh([calm(grid.patch(strip, slice(start, over + 1))), *([calm(grid.pick(glossy_))] if glossy_ else [])], "panel", shade=narrow(m))
    m.mesh(grid.patch(strip, slice(0, start + 1)), "shell", shade=narrow(m))
    m.mesh([grid.patch(strip, slice(stop, None)), *([grid.pick(plain)] if plain else [])], "shell", shade=narrow(m))
    # The boss around the tripod thread takes the place of the slope below it
    v, n, f = grid.patch(slice(first, None))
    hidden = shapely.contains_xy(BOSS.buffer(0.2), v[:, 0], v[:, 2]) & (v[:, 1] < 4)
    m.mesh((v, n, f[~hidden[f].all(1)]), "shell")
    low = grid.p[1:, at["bottom"] : at["grip foot"]].reshape(-1, 3)
    low = low[np.unique(np.round(low[:, [0, 2]], 3), axis=0, return_index=True)[1]]
    RIM["under"] = CloughTocher2DInterpolator(low[:, [0, 2]], low[:, 1])
    around = np.concatenate([grid.p[first:, at["high left"] - 1 : -1], grid.p[first:, : at["panel"]]], 1).reshape(-1, 3)
    RIM.update(end=grid.p[-1], back=grid.p[-2] - grid.p[-1], normal=grid.n[-1], at=at, slope=slope_height(around))

    # The face, cut along the edge of the glossy panel
    whole = RIM["face"] = sg.Polygon(inner[:-1])
    tip = tuple(inner[stop])
    glossy = shapely.segmentize(sg.Polygon([*PANEL, tip, (tip[0], 70), (PANEL[0][0], 70)]), 1.6)
    scoop = sg.Polygon(oval(*SCOOP[0], *SCOOP[1:], n=64 if m.hero else 24)[:-1])
    m.mesh(on_front(cells(whole.difference(glossy).difference(scoop).difference(disc2d(3.05, SENSOR)), 2.6)), "shell")
    holes = shapely.ops.unary_union([FLASH, FINDER, disc2d(4.0, FOCUS)])
    m.mesh(on_front(cells(whole.intersection(glossy).difference(holes))), "panel")
    well_edge(m, scoop)

    # Joints: around the panel, between grip and front plate, and around the oval cap
    joint(m, [*PANEL[1:], tip], on_front, gap=0.22)
    if m.hero:
        r = np.r_[np.full(over - start, first), np.arange(first, -1, -1)]
        c = np.arange(start, stop + 1)
        way = [grid.p[np.maximum(r - 1, 0), c - (r == 0)] - grid.p[r, c], grid.p[r + 1, c] - grid.p[r, c]]
        crack(m, grid.p[r, c], [(q, grid.n[r, c]) for q in way], gap=0.18)
        column = lambda k, end_: (grid.p[:end_, k], [(grid.p[:end_, k + d] - grid.p[:end_, k], grid.n[:end_, k]) for d in (-1, 1)])
        crack(m, *column(start, first + 1), gap=0.2)
        crack(m, *column(at["grip end"], None))
        crack(m, *column(at["grip foot"], None))
    top, foot = inner[at["grip end"]], inner[at["grip foot"]]
    ys = np.linspace(top[1], foot[1], 40)
    joint(m, [tuple(top), *[(JOINT(y), y) for y in ys[1:-1]], tuple(foot)], on_front)
    joint(m, oval(-14.0, 52.75, 7.7, 6.0, n=56)[:-1], on_front, gap=0.2, closed=True, reach=10)
    grip(m)


def lift_normals(points):
    v = np.column_stack([points, np.zeros(len(points))])
    return on_front((v, np.tile([0.0, 0, 1], (len(v), 1)), np.zeros((1, 3), int)))[1]


def narrow(m):
    """Long narrow surfaces get too little room in the small light map of the rack version."""
    return "atlas" if m.hero else "point"


def well_edge(m, scoop):
    """The face sinks toward the round opening for the lens."""
    outer = ring(scoop)
    start = np.arctan2(outer[0][1] - AXIS[1], outer[0][0] - AXIS[0])
    turns = start + np.linspace(0, 2 * math.pi, len(outer) + 1)[:-1]
    round_ = np.column_stack([AXIS[0] + WELL * np.cos(turns), AXIS[1] + WELL * np.sin(turns)])
    rows = []
    for t in np.r_[0, 0.05, 0.1, np.linspace(0.15, 1, few(5) + 1)] if m.hero else np.linspace(0, 1, 4):
        q = outer * (1 - t) + round_ * t
        high = front(q[:, 0], q[:, 1])
        # A plain slope that starts with a soft edge
        fall = t * t / 0.3 if t < 0.15 else t - 0.075
        rows.append(np.column_stack([q, high + (18.0 - high) * fall / 0.925]))
    e = 0.25
    for a in np.radians(np.linspace(0, 90, few(4, 1) + 1))[1:]:
        k = (WELL + e * math.sin(a)) / WELL
        rows.append(np.column_stack([AXIS + (round_ - AXIS) * k, np.full(len(outer), 18.0 - e * (1 - math.cos(a)))]))
    rows = [np.concatenate([r, r[:1]]) for r in rows]
    grid = Grid(rows, away=(*AXIS, -400), closed=True)
    grid.n[0] = np.concatenate([lift_normals(outer), lift_normals(outer[:1])])
    m.mesh(grid.patch(), "shell")


GRIP = [(-30.6, 42.6), (-35, 42.2), (-38, 41.7), (-40.5, 41.05), (-42.5, 39.9), (-44, 38.3), (-45, 36.4), (-45.6, 34), (-45.75, 31), (-45.75, 24), (-45.6, 18), (-45.45, 14), (-45.05, 12), (-44.2, 10.2), (-42.8, 8.7), (-41, 7.65), (-38.8, 7.15), (-35, 7.0), (-26.35, 7.1), (-26.25, 8), (-26.45, 12), (-27.0, 18), (-27.75, 24), (-28.75, 30), (-29.8, 36), (-30.45, 40)]


def grip(m):
    """A dull pad for the fingers, a little proud of the shell, with a groove along the front plate."""
    turn = GRIP.index((-26.35, 7.1))
    shape = sg.Polygon([*path(GRIP[: turn + 1], 60 if m.hero else 24), *path([*GRIP[turn:], GRIP[0]], 14 if m.hero else 6)[1:-1]]).buffer(-0.35).buffer(0.35, 4)
    m.mesh(on_front(pad(shape, 0.5, 0.45)), "grip")
    joint(m, ring(shape.buffer(0.09)), on_front, gap=0.2, edge=0.12, closed=True)


# -- Windows ---------------------------------------------------------------

def turned_corners(points, turns):
    """An outline of which some corners are round. turns says how far before a corner the curve begins."""
    p, out = np.array(points, float), []
    for i, q in enumerate(p):
        if i not in turns:
            out.append(tuple(q))
            continue
        a, b = (q + (r - q) / np.linalg.norm(r - q) * turns[i] for r in (p[i - 1], p[(i + 1) % len(p)]))
        out += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * q + t * t * b) for t in np.linspace(0, 1, 10)]
    return sg.Polygon(out)


SENSOR = (8.86, 46.35)
FOCUS = (19.45, 55.45)
LAMP = (27.7, 50.55)
FLASH = turned_corners([(29.83, 60.08), (24.98, 49.45), (28, 49.15), (32, 48.75), (36, 48.45), (40, 48.3), (44, 48.3), (49.96, 48.62), (49.9, 59.08), (40, 59.55)], {0: 2.6, 1: 2.3, 7: 2.0, 8: 2.2})
FINDER = sg.Polygon([(-3.95, 55.8), (-3.88, 56.9), (-3.6, 57.6), (-3.0, 57.95), (-1.9, 58.08), (-0.4, 58.08), (0.7, 57.95), (1.3, 57.6), (1.58, 56.9), (1.65, 55.8), (1.58, 54.75), (1.3, 54.0), (0.7, 53.68), (-0.4, 53.55), (-1.9, 53.55), (-3.0, 53.68), (-3.6, 54.0), (-3.88, 54.75)])
REFLECTOR = (31.1, 48.75, 49.95, 58.75)
"""Left, right, bottom and top of the opening behind the clear cover of the flash."""


def shaft(shape, z0, z1, taper=0.0):
    """The wall of a hole, seen from inside. taper narrows it toward z1."""
    p = ring(shape)
    q = beside(p, -taper) if taper else p
    along = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    n = np.column_stack([-along[:, 1], along[:, 0], np.full(len(p), 0.0)])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    n[:, 2] = taper / max(abs(z0 - z1), 1e-6)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    i = np.arange(len(p))
    j = (i + 1) % len(p)
    v = np.concatenate([np.column_stack([p, np.full(len(p), z0)]), np.column_stack([q, np.full(len(p), z1)])])
    return _outward(v, np.concatenate([n, n]), np.concatenate([np.stack([i, j, i + len(p)], 1), np.stack([j, j + len(p), i + len(p)], 1)]))


def at_height(shape, h):
    """A flat shape at some height, not left out on the rack."""
    v, n, f = flat(shape, print=False)
    return v + [0, 0, h], n, f


def windows(m):
    """Every window is a small room behind the face, so that what is in it shifts when the camera is turned."""
    put = lambda mesh, zone: m.mesh(on_front(mesh), zone, shade="point")
    disc = lambda r, at, inner=0.0: disc2d(r, at, inner, segments=16 if m.hero else 6)

    # Finder: a pale, dusty pane
    put(at_height(FINDER, -0.05), "finder")

    # Autofocus behind a dusty pane, and the light sensor with a lens at the back of its room
    put(at_height(disc(4.0, FOCUS), -0.05), "focus")
    put([shaft(disc(3.05, SENSOR), 0, -2.6), at_height(disc(3.05, SENSOR, 1.3), -2.6)], "sensor")
    put(at_height(disc(1.3, SENSOR), -2.58), "clear")
    if m.hero:
        put(at_height(disc(3.05, SENSOR, 2.88), 0.03), "bead")
        put(at_height(disc(0.75, SENSOR), -2.55), "smoke")
    flash(m, put, disc)


def flash(m, put, disc):
    """One clear cover, a little dusty. The reflector behind it is a white trough with fine grooves along it and rounded ends."""
    x0, x1, y0, y1 = REFLECTOR
    level = lambda x, y: np.minimum(13.4, front(x, y) - 0.15)
    face = lambda mesh: (mesh[0], np.tile([0.13, 0, 0.99], (len(mesh[0]), 1)), mesh[2])
    clear = FLASH.buffer(0.01).intersection(RIM["face"].buffer(-0.02))
    room = sg.box(x0 + 0.2, y0 + 0.2, x1 - 0.2, y1 - 0.2).buffer(0.2, 4)
    window = sg.box(x0 - 1.45, y0 - 0.8, x1 + 1.5, y1 + 1.5)
    m.mesh(face(on_front(at_height(clear.difference(window), -0.05))), "glasscover", shade="point")
    behind = sg.box(x0 - 3.2, y0 - 1.9, x1 + 2.8, y1 + 1.4).intersection(RIM["face"].buffer(-0.12))
    m.mesh(face(bend(at_height(behind.difference(room), 0), level)), "glasscover", shade="point")
    # Its ends rise in a curve, and there it mirrors whoever stands in front of it
    cy, half, deep, ends = (y0 + y1) / 2, (y1 - y0) / 2, 4.0, 6.0
    out = ends * (1 - np.cos(np.linspace(0, math.pi / 2, few(9, 2) + 1)))
    xs = np.r_[x0 + out, np.linspace(x0 + ends, x1 - ends, few(4))[1:-1], (x1 - out)[::-1]]
    t = np.sin(np.linspace(-1, 1, 81 if m.hero else 7) * math.pi / 2) * 0.35 + np.linspace(-1, 1, 81 if m.hero else 7) * 0.65
    x, u = np.meshgrid(xs, t)
    bay = np.sqrt(np.maximum(1 - np.maximum(1 - np.minimum(x - x0, x1 - x) / ends, 0) ** 2, 0))
    trough = Grid(np.stack([x, cy + half * u, 13.38 - deep * bay * np.sqrt(np.maximum(1 - u**6, 0))], -1), away=((x0 + x1) / 2, cy, -40))
    if m.hero:
        trough.n[..., 1] += 0.07 * np.sin(np.arange(81) * math.pi / 2)[:, None]
        trough.n /= np.linalg.norm(trough.n, axis=2, keepdims=True)
    m.mesh(trough.patch(), "glassflash", shade="point")
    if not m.hero:
        return
    # A lamp in the corner
    put(at_height(disc(1.18, LAMP, 0.86), 0.0), "smoke")
    put(at_height(disc(0.87, LAMP), -0.02), "clear")
    put(at_height(disc(0.45, (LAMP[0] - 0.1, LAMP[1] - 0.12)), 0.02), "smoke")


# -- Print -----------------------------------------------------------------

LETTER_S = [(28.45, 35.36), (28.96, 35.35), (29.26, 35.27), (29.54, 35.14), (29.68, 35.03), (29.70, 34.72), (29.42, 34.93), (29.21, 35.06), (28.77, 35.16), (28.49, 35.14), (28.34, 35.09), (28.25, 35.01), (28.16, 34.84), (28.17, 34.61), (28.27, 34.4), (28.66, 34.17), (29.07, 34.04), (29.38, 33.88), (29.61, 33.7), (29.78, 33.43), (29.8, 32.94), (29.67, 32.7), (29.38, 32.42), (28.83, 32.29), (28.28, 32.34), (27.82, 32.57), (27.66, 32.7), (27.70, 33.06), (27.9, 32.84), (28.11, 32.66), (28.31, 32.56), (28.72, 32.5), (29.02, 32.56), (29.16, 32.66), (29.25, 32.84), (29.26, 33.14), (29.14, 33.35), (28.82, 33.56), (28.31, 33.75), (28.02, 33.9), (27.76, 34.12), (27.63, 34.4), (27.62, 34.79), (27.8, 35.09), (28.18, 35.31)]
LETTER_C = [(35.41, 35.45), (35.83, 35.44), (36.3, 35.29), (36.6, 35.13), (36.75, 34.98), (36.72, 34.62), (36.46, 34.93), (36.18, 35.13), (35.93, 35.21), (35.58, 35.21), (35.38, 35.17), (35.16, 35.04), (34.84, 34.62), (34.74, 34.34), (34.69, 34.02), (34.75, 33.5), (34.94, 33.06), (35.21, 32.77), (35.5, 32.65), (35.96, 32.63), (36.25, 32.76), (36.75, 33.26), (36.80, 32.94), (36.57, 32.71), (36.42, 32.61), (36.06, 32.45), (35.6, 32.37), (35.21, 32.39), (34.93, 32.49), (34.73, 32.57), (34.44, 32.82), (34.23, 33.1), (34.13, 33.3), (34.04, 33.56), (34.01, 33.95), (34.03, 34.24), (34.11, 34.54), (34.39, 34.94), (34.61, 35.14), (34.97, 35.36)]


def maker():
    """The maker's name, in its place on the front."""
    a = lambda x: sg.Polygon([(x, 35.4), (x + 0.3, 35.4), (x + 1.62, 32.35), (x + 0.8, 32.35), (x + 0.58, 32.84), (x - 0.54, 32.84), (x - 0.75, 32.35), (x - 1.1, 32.35)], [[(x + 0.02, 34.1), (x - 0.4, 33.16), (x + 0.44, 33.16)]])
    straight = [
        sg.Polygon([(22.08, 35.32), (22.9, 35.32), (24.12, 33.94), (25.1, 35.32), (25.68, 35.32), (24.33, 33.47), (24.33, 32.33), (23.5, 32.33), (23.5, 33.47)]),
        a(25.98),
        shapely.ops.unary_union([sg.box(30.09, 32.36, 30.84, 35.36), sg.box(31.9, 32.36, 32.66, 35.36), sg.box(30.5, 33.68, 32.2, 34.02)]),
        sg.box(32.93, 32.36, 33.75, 35.38),
        a(37.98),
    ]
    return shapely.ops.unary_union([*(s.buffer(-0.04).buffer(0.04, 3) for s in straight), *(sg.Polygon(s).buffer(0.03) for s in (LETTER_S, LETTER_C))])


def striped():
    """The model name in double lines, in its place on the front."""
    lines = [
        [(40.33, 36.34), (43.93, 36.34)],
        [(40.18, 35.68), (41.3, 35.68), (41.52, 35.63), (41.62, 35.47), (41.62, 35.24), (40.79, 32.3)],
        [(43.8, 35.67), (42.75, 35.67), (42.5, 35.61), (42.36, 35.42), (41.46, 32.3)],
        [(45.76, 36.45), (44.85, 35.55), (44.1, 34.72), (43.68, 34.15), (43.45, 33.65), (43.36, 33.14), (45.0, 33.14), (45.17, 33.09), (45.22, 32.93), (45.05, 32.3)],
        [(46.72, 36.45), (45.98, 35.74), (45.3, 35.07), (44.62, 34.36), (44.3, 33.86), (45.3, 33.86), (45.52, 33.93), (45.6, 34.1), (45.75, 34.8)],
        [(46.47, 34.8), (46.24, 33.84), (46.76, 33.8)],
        [(46.58, 33.12), (46.02, 33.12), (45.73, 32.3)],
    ]
    return strokes(lines, 0.36, cap="flat")


def group():
    """The sign and the name of the maker's group."""
    sign = sg.Polygon([(35.85, 12.87), (36.7, 12.87), (37.2, 13.41), (38.11, 13.41), (38.11, 12.6), (37.62, 12.0), (38.11, 11.46), (38.11, 10.62), (37.28, 10.62), (36.72, 11.15), (35.85, 11.15)], [[(36.62, 12.7), (35.98, 12.0), (36.62, 11.34)], [(36.88, 12.84), (37.55, 12.84), (37.55, 12.12)], [(36.88, 11.18), (37.55, 11.18), (37.55, 11.88)]])
    t, b, mid = 12.74, 11.38, 12.08
    word = [
        [(38.74, 12.92), (38.74, 11.2)],
        [(39.56, 12.92), (39.02, 12.02)],
        [(39.06, 12.14), (39.66, 11.2)],
        [(39.98, 12.92), (39.98, 12.3), (40.16, mid), (40.8, mid)],
        [(40.8, 12.92), (40.8, 11.52), (40.66, b), (39.9, b)],
        [(41.31, 12.6), (41.45, t), (42.02, t), (42.16, 12.6), (42.16, 11.52), (42.02, b), (41.45, b), (41.31, 11.52), (41.31, 12.6)],
        [(43.6, t), (42.88, t), (42.74, 12.6), (42.74, 11.52), (42.88, b), (43.6, b)],
        [(44.76, t), (44.02, t), (43.88, 12.6), (43.88, 11.52), (44.02, b), (44.76, b)],
        [(43.88, mid), (44.76, mid)],
        [(45.1, 11.2), (45.1, t), (45.8, t), (45.94, 12.6), (45.94, 12.22), (45.8, mid), (45.4, mid)],
        [(45.42, 12.2), (46.02, 11.2)],
        [(46.22, t), (47.0, t), (47.14, 12.6), (47.14, b), (46.34, b), (46.34, 12.06), (47.14, 12.06)],
    ]
    return sign.union(strokes(word, 0.34, cap="flat"))


def spelled(letters, y0, y1, stroke=0.3):
    """Letters cut with a round tool, each given with its left and right edge."""
    out = []
    for ch, x0, x1 in letters:
        cut = lambda k: engraved(ch, y1 - y0 - stroke, stroke, width=k)
        a, b = (cut(k).bounds[2] - cut(k).bounds[0] for k in (1, 2))
        shape = cut(1 + (x1 - x0 - a) / (b - a)) if b > a + 1e-6 else cut(1)
        left, _, right, _ = shape.bounds
        out.append(shapely.affinity.translate(shape, (x0 + x1 - left - right) / 2, (y0 + y1) / 2))
    return shapely.ops.unary_union(out)


def caption():
    """The two lines below the names, zone by zone."""
    carl = [("C", 23.22, 24.8), ("a", 25.11, 26.27), ("r", 26.54, 27.26), ("l", 27.46, 27.8)]
    zeiss = [("Z", 28.73, 30.26), ("e", 30.42, 31.71), ("i", 31.92, 32.24), ("s", 32.48, 33.8), ("s", 34.06, 35.42)]
    tessar = [("T", 23.3, 24.66), ("e", 24.72, 25.91), ("s", 26.13, 27.42), ("s", 27.65, 28.91), ("a", 29.12, 30.26), ("r", 30.56, 31.3)]
    speed = [("3", 32.65, 34.03), (",", 34.16, 34.52), ("5", 34.73, 36.11), ("/", 36.62, 37.68), ("3", 38.13, 39.52), ("5", 40.12, 41.4)]
    return {
        "inkmaker": [spelled(carl, 27.95, 29.58), spelled(zeiss, 27.95, 29.58), spelled(tessar, 25.42, 26.94)],
        "ink": [spelled(speed, 25.43, 26.98)],
        "inkmakerred": [spelled([("T", 37.48, 39.3)], 27.93, 29.82), shapely.affinity.translate(star(0.84, 0.3), 40.43, 28.88)],
    }


def front_print(m):
    def say(shape, zone):
        v, n, f = flat(shape)
        if len(f):
            v, f = _divide(v, f, 1.6)
            m.mesh(on_front((v + [0, 0, 0.03], np.tile([0.0, 0, 1], (len(v), 1)), f)), zone, shade="point")

    say(maker(), "inkmaker")
    say(striped(), "inkmodel")
    say(group(), "inkmaker")
    for zone, words in caption().items():
        for shape in words:
            say(shape, zone)


# -- Slider ----------------------------------------------------------------

SLOPE_AT = np.array([0, 61.66, 12.8])
SLOPE = np.array([[1, 0, 0], [0, 0.419, 0.908], [0, -0.908, 0.419]])
"""The slope above the front as a plane of its own, for things drawn in (x, distance up the slope)."""


def slope_height(points):
    """How far the slope stands out from that plane, from points on it."""
    q = (points - SLOPE_AT) @ SLOPE
    q = q[(abs(q[:, 1]) < 6) & (q[:, 0] < -14) & (q[:, 0] > -54)]
    q = q[np.unique(np.round(q[:, :2], 3), axis=0, return_index=True)[1]]
    fit = RBFInterpolator(q[:, :2], q[:, 2], kernel="cubic", smoothing=1e-3)
    return lambda x, s: fit(np.column_stack([np.ravel(x), np.ravel(s)])).reshape(np.shape(x))


def on_slope(mesh, height=None):
    if isinstance(mesh, list):
        return [on_slope(q, height) for q in mesh]
    return place(bend(mesh, height or RIM["slope"]), at=SLOPE_AT, matrix=SLOPE)


def slider(m):
    """The bar that opens the cover, in a slot across the slope, and the red mark it uncovers."""
    slope = RIM["slope"]
    x0, x1, half = -42.1, -21.9, 1.88
    slot = sg.box(x0 + 1.4, 1.4 - half, x1 - half, half - 1.4).buffer(1.4, 6).union(disc2d(half, (x1 - half, 0), segments=12))
    at = lambda x: float(slope(np.array([x]), np.array([0.0]))[0])
    # The bar is straight while the slope falls away at its end
    a, b = (-23.0, at(-23.0) + 0.02), (-41.0, at(-41.0) + 0.34)
    plane = lambda x, s: a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    m.mesh(on_slope(ribbon(ring(slot), [(0.05, 0), (-0.55, 0)], closed=True, lift=0.06)), "void", shade="point")
    bar = slot.buffer(-0.24).intersection(sg.box(x0, -3, x1 - 0.5, 3)).buffer(-0.6).buffer(0.6, 6)
    proud = lambda x, s: np.maximum(plane(x, s), slope(x, s) + 0.02)
    m.mesh(on_slope(pad(bar, 0.12, 0.24, deep=0.5, step=1.5), proud), "button", shade="point")
    # The raised part for the thumb folds down over the front edge
    corners = [(x, s, h) for lap, s, h in ((0.55, half - 0.2, 0.0), (0.3, half - 0.35, 0.72), (0.3, -0.75, 0.78), (0.42, -half - 0.12, 0.2), (0.42, -half - 0.12, -0.5), (0.55, half - 0.2, -0.5)) for x in (-33.75 - lap, -29.4 + lap)]
    corners = [(x, s, h + float(plane(x, s))) for x, s, h in corners]
    tile = hull([tuple(SLOPE_AT + SLOPE @ np.array(q)) for q in corners])
    m.add(soft(tile, tile.edges(), 0.22), "button")
    # A small flat field with the red mark
    field = sg.box(-46.0, -0.5, -42.5, 0.5).buffer(1.2, 6).union(sg.box(-44, -1.7, -42.35, 1.7)).intersection(sg.box(-50, -5, -42.35, 5))
    ends = (-42.4, at(-42.4) - 0.02), (-47.2, at(-47.2) + 0.5)
    level = lambda x, s: ends[0][1] + (ends[1][1] - ends[0][1]) * (x - ends[0][0]) / (ends[1][0] - ends[0][0])
    m.mesh(on_slope(pad(field, 0.03, 0.1, steps=2, deep=1.1), level), "shell", shade="point")
    m.mesh(on_slope(place(slab(disc2d(1.3, segments=20), 0.1, edge=0.04), at=(-43.95, 0, 0.03)), level), "red", shade="point")


# -- Frame -----------------------------------------------------------------

FORE_Z = curve((14, 6.7), (30, 6.6), (51.6, 6.6), (57, 6.89))
REAR_Z = curve((0, -11.0), (2.9, -10.8), (7.8, -11.6), (15.5, -12.2), (42, -12.3), (52, -12.2), (57, -12.0), (63.1, -11.2))
"""Where the frame begins and ends on the left, z over height."""
LATCH = sg.LineString([(0.75, 25.05), (0.75, 34.55)]).buffer(3.3, 12)
LEFT_SCREWS = ((3.48, 55.2, 1.83, 20), (-7.91, 29.26, 1.75, 52))


def scribe(m, surface, line, zone="frame", gap=0.14, edge=0.13):
    """A joint drawn on a surface given as a function of (u, v). line lists (u, v)."""
    if kit._shelf and gap < 0.25:
        return
    u, v = np.array(line, float).T
    e = 1e-3
    p = surface(u, v)
    n = np.cross(surface(u + e, v) - surface(u - e, v), surface(u, v + e) - surface(u, v - e))
    n *= np.where((n * (p - [0, 30, 0])).sum(1, keepdims=True) < 0, -1, 1)
    way = np.cross(n, np.gradient(p, axis=0))
    crack(m, p, [(way, n), (-way, n)], zone, gap, edge)


def frame(m):
    """The band between the front shell and the door, with the ends of the camera."""
    start = math.asin((57 - 51.6) / 11.5)
    across = lambda t: np.linspace(6.6 + 0.95 * t / (math.pi / 2), float(REAR_Z(51.6 + 11.5 * math.sin(t))), few(6) + 1)
    ys = np.linspace(17, 57, few(24, 5))[1:-1]
    front, rear = [(FORE_Z(y), y) for y in ys], [(REAR_Z(y), y) for y in ys]
    end = sg.Polygon([*((z, 17.0) for z in lug_row(17.0)), *front, *((z, 57.0) for z in across(start)), *rear[::-1]])
    holes = [LATCH, *(disc2d(r, (z, y), segments=16) for z, y, r, _ in LEFT_SCREWS)] if m.hero else [LATCH]
    m.mesh(on_left(cells(end.difference(shapely.ops.unary_union(holes)))), "frame")
    rows = []
    for t in np.linspace(start, math.pi / 2, few(18) + 1):
        y = 51.6 + 11.5 * math.sin(t)
        rows.append([(-float(wall_left(z, min(y, DECK - 1e-9))), y, z) for z in across(t)])
    corner = Grid(rows)
    corner.n[-1] = (0, 1, 0)
    m.mesh(corner.patch(), "frame")
    RIM["left"] = [(p[0], p[2]) for p in corner.p[-1]]
    right_end(m)
    if m.hero:
        # The joint in front, all around
        at = RIM["at"]
        stations = [*range(at["heel"], len(RIM["end"])), *range(1, at["toe"] + 1)]
        end, normal, back_ = (RIM[k][stations] for k in ("end", "normal", "back"))
        mine = np.column_stack([normal[:, :2], np.zeros(len(normal))])
        gap = 0.38 - 0.2 * ease(1 - end[:, 1] / 4)
        crack(m, end, [(back_, normal), (np.tile([0.0, 0, -1], (len(end), 1)), mine)], "frame", gap=gap)


def right_end(m):
    """The right end with its round rear corner, down to the hinge."""
    s = np.unique(np.round(np.concatenate([np.linspace(0, 0.3, few(7)), np.linspace(0.3, 0.72, few(17, 5)), np.linspace(0.72, 1, few(9))]), 5))
    top = flank_top(*flank_side(s))
    rows = []
    for t in np.radians(np.linspace(90, 0, few(10) + 1)):
        rows.append((top - (7.6 - 1.6 * (1 - np.abs(flank_side(s)[1]))) * (1 - math.sin(t))))
    low = 5.0 - 1.8 * (1 - np.abs(flank_side(s)[1]))
    high = rows[-1]
    rows += [high + (low - high) * t for t in np.linspace(0, 1, few(8))[1:]]
    rows += [low * (1 - math.sin(t)) for t in np.radians(np.linspace(0, 90, few(8) + 1))[1:]]
    grid = Grid([flank(s, np.maximum(y, 0)) for y in rows], away=(30, 30, 2))
    grid.n[0], grid.n[-1] = (0, 1, 0), (0, -1, 0)
    m.mesh(grid.patch(), "frame")
    RIM["top"], RIM["foot"] = ([(p[0], p[2]) for p in grid.p[i]] for i in (0, -1))
    edge, i = grid.p[:, -1], np.arange(len(rows) - 1)
    f = np.concatenate([np.stack([i, i + 1, i + len(rows)], 1), np.stack([i + 1, i + 1 + len(rows), i + len(rows)], 1)])
    m.mesh(_outward(np.concatenate([edge, edge - grid.n[:, -1] * 0.9]), np.tile([-1.0, 0, 0], (2 * len(rows), 1)), f), "frame", shade="point")
    if not m.hero:
        return
    # The corner behind is a piece of its own, with a joint across the deck and down the side
    line = []
    for y in np.linspace(float(RISE(50)) - 0.05, 44, 24):
        q = np.linspace(0.12, 0.7, 60)
        line.append((float(np.interp(8.4, -flank(q, np.minimum(y, flank_top(*flank_side(q)) - 0.02))[:, 2], q)), y))
    scribe(m, lambda q, y: flank(q, np.minimum(y, flank_top(*flank_side(q)))), line)
    joint(m, [(x, -8.4 - 0.1 * (x > 47)) for x in (35.3, 38, 42, 46, 49.3)], on_deck, "frame")
    where = lambda z: float(np.interp(-z, -path(CORNER, 121)[:60, 1], np.linspace(0, 1, 121)[:60]))
    joint_at = where(-1.65)
    # The door latch side: joints around the corner piece
    scribe(m, flank, [(joint_at, y) for y in np.linspace(43.8, 30.6, 6)])
    scribe(m, flank, [(q, 43.8) for q in np.linspace(joint_at, 0.985, 40)])
    scribe(m, flank, [(where(-1.6), y) for y in np.linspace(12.9, 7.7, 5)])
    scribe(m, flank, [(q, 7.7) for q in np.linspace(where(-1.6), where(-3.7), 5)])
    scribe(m, flank, [(where(-3.7 + 0.5 * t), 7.7 * (1 - t)) for t in np.linspace(0, 0.97, 12)])
    opener(m)


def flank_side(s):
    """x along CORNER and how much the wall there faces sideways."""
    way = path(CORNER, 121)
    along = np.gradient(way, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    t = np.linspace(0, 1, 121)
    return np.interp(s, t, way[:, 0]), np.interp(s, t, -along[:, 1])


def opener(m):
    """The raised pad that says how the door opens, with a dark slot beside it."""
    put = lambda mesh, zone: m.mesh(on_right(mesh), zone, shade="point")
    shape = sg.box(-1.1, 14.8, 3.8, 28.7).buffer(1.8, 6)
    slot = sg.box(-2.75, 15.8, -0.05, 28.4)
    put(pad(shape.intersection(sg.box(0, 0, 9, 60)), 0.42, 0.22, deep=0.7, step=2.0), "frame")
    put(at_height(shapely.segmentize(slot, 1.5), 0.08), "void")
    put(place(shaft(slot, 0.4, 0.05), at=(0, 0, 0)), "void")
    # The word stands in an oval with a groove around it
    line = ring(sg.box(1.95, 17.0, 2.55, 26.9).buffer(1.62, 8))
    put(ribbon(line, [(0.24, 35), (0.05, 0)], closed=True, lift=0.45), "frame")
    put(ribbon(line, [(0.05, 0), (-0.09, 0)], closed=True, lift=0.45), "void")
    turned = lambda q, z, y: shapely.affinity.affine_transform(q, [0, 1, 1, 0, z, y])
    arrow = sg.Polygon([(-0.95, 0.95), (0.95, 0.95), (0.95, -0.95)])
    for shape, y in ((stretched("OPEN", 7.6, 1.95, 0.42), 20.6), (arrow, 26.3)):
        put(place(slab(turned(shape, 2.25, y), 0.26, edge=0.1, steps=2), at=(0, 0, 0.4)), "inkblind")


# -- Deck ------------------------------------------------------------------

DISPLAY = [(8.2, 5.0), (4, 5.35), (-2, 5.7), (-9.6, 6.05), (-11.4, 5.4), (-12.3, 4.0), (-12.75, 2), (-12.9, -1), (-12.7, -4), (-12.3, -6.5), (-11.3, -8.3), (-9.6, -9.1), (-9, -8.95), (-4, -8.75), (0, -8.4), (6, -8.0), (8, -7.95), (10.4, -7.1), (12.6, -5.1), (13.4, -3.6), (13.7, -1.8), (13.5, -0.3), (12.6, 1.7), (11, 3.6)]
LCD = shapely.segmentize(sg.box(-9.1, -5.0, 3.85, 2.3).buffer(0.6, 5), 1.5)
RELEASE = (-34.4, -2.3)
PLATE = [(-28.6, 6.3), (-31, 6.35), (-36, 6.05), (-41, 5.7), (-44, 5.4), (-46.2, 4.9), (-47.7, 3.9), (-48.4, 2.3), (-48.55, 0), (-48.55, -3.5), (-48.4, -6.7), (-47.8, -8.4), (-46.4, -9.4), (-44, -9.75), (-40, -9.8), (-36, -9.8), (-33, -9.7), (-31.3, -9.3), (-30.1, -8.3), (-29.2, -6.9), (-28.3, -4.7), (-27.4, -1.9), (-26.7, 1), (-26.45, 3.5), (-26.9, 5.4)]
TIMER = sg.LineString([(-17.95, 4.5), (-19.0, 0.7)]).buffer(1.2, 10)
FLASH_BUTTON = (-19.4, -4.95)


def raised(shape, high, edge, on, hole=None):
    """A plate on the deck with a soft edge. high(u, v) is its height."""
    p = ring(shape)
    a = np.radians(np.linspace(0, 90, few(4, 1) + 1))
    top = sg.Polygon(beside(p, -edge)).buffer(0)
    top = cells(top.difference(hole) if hole else top, 2.5)
    lift = lambda mesh: (mesh[0] * [1, 1, 0] + np.column_stack([np.zeros((len(mesh[0]), 2)), mesh[0][:, 2] * high(mesh[0][:, 0], mesh[0][:, 1])]), mesh[1], mesh[2])
    side = moat(p, [(0, -0.4 if kit._shelf else -0.05), *((-edge * (1 - math.cos(t)), 0.3 + 0.7 * math.sin(t)) for t in a)], smooth=60)
    return lift, [on(lift((top[0] + [0, 0, 1], top[1], top[2]))), on(lift(side))]


def deck(m):
    """The top of the frame with the display, two small buttons, the release and the maker's name."""
    seg = 24 if m.hero else 8
    xs = np.linspace(-46.5, 35.3, few(50, 14))
    outline = [*((x, SEAM(x)) for x in np.linspace(-46.3, 49.2, few(60, 14))), *RIM["top"], (RIM["top"][-1][0], -8.42), *((x, REAR(x)) for x in xs[:0:-1]), *RIM["left"][::-1]]
    ring_hole = disc2d(2.8, FLASH_BUTTON, segments=seg)
    m.mesh(on_deck(cells(sg.Polygon(outline).buffer(0).difference(shapely.ops.unary_union([TIMER, ring_hole, disc2d(5.0, RELEASE), LCD])))), "frame")

    # The display: a glossy panel, a little proud in front, with the liquid crystal deep below it
    shape = rounded(DISPLAY)
    lift, plate = raised(shape, lambda x, z: 0.14 + 0.22 * np.clip((z + 9) / 14, 0, 1), 0.16, on_deck, LCD)
    m.mesh(plate, "display")
    m.mesh(on_deck(ribbon(ring(shape), [(0.17, 0), (-0.02, 0)], closed=True)), "void", shade="point")
    m.mesh(on_deck(shaft(LCD, 0.31, -3.4, 0.1)), "lcdwall", shade="point")
    m.mesh(on_deck(at_height(LCD, -3.4) if kit._shelf else sunk(cells(LCD, 1.1), -3.4)), "lcd", shade="point")

    # Self-timer: a small key in an oval well. Flash: a round button in a dark ring
    m.mesh(on_deck([shaft(TIMER, 0, -1.1), shaft(ring_hole, 0, -1.3)]), "well", shade="point")
    m.mesh(on_deck([at_height(TIMER, -1.1), at_height(ring_hole, -1.3)]), "void", shade="point")
    key = sg.LineString([(-18.2, 3.55), (-18.8, 1.45)]).buffer(1.02, 10)
    m.mesh(on_deck(pad(key, 0.15, 0.3, deep=1.2)), "button", shade="point")
    x, z = FLASH_BUTTON
    m.turn([(2.12, -1.2), (2.12, 0.05), (1.95, 0.24), (1.4, 0.3), (0, 0.32)], "button", at=(x, DECK + 0.05, z), axis="y", bevel=0.08, marks=0)

    # Release on its raised plate, which is thicker toward the front
    rise = lambda x, z: 0.34 + 0.44 * np.clip((z + 9.7) / 16, 0, 1)
    hole = disc2d(5.75, RELEASE, segments=seg)
    lift, plate = raised(rounded(PLATE), rise, 0.42, on_deck, hole)
    bowl = moat(ring(hole), [(0, 1), (-0.2, 0.9), (-0.42, 0.55), (-0.5, 0.3), (-0.5, -0.5)], smooth=60)
    m.mesh([*plate, on_deck(lift(bowl))], "frame")
    m.mesh(on_deck(at_height(disc2d(5.3, RELEASE, segments=seg), -0.2)), "void", shade="point")
    lean = math.radians(26)
    dome = [(4.88 * math.sin(t) / math.sin(lean), 11.1 * (math.cos(t) - math.cos(lean))) for t in np.linspace(lean, 0, 9)]
    m.turn([(4.95, -0.9), (4.95, -0.2), *dome], "button", at=(RELEASE[0], DECK + 0.03 + float(rise(0, RELEASE[1])), RELEASE[1]), axis="y", bevel=0.05, marks=0, smooth=40)
    deck_print(m)


def sunk(mesh, h):
    return mesh[0] + [0, 0, h], mesh[1], mesh[2]


def deck_print(m):
    def say(shape, zone, lift=0.03):
        v, n, f = flat(shape)
        if len(f):
            v, f = _divide(v, f, 1.6)
            m.mesh(on_deck((v + [0, 0, lift], np.tile([0.0, 0, 1], (len(v), 1)), f)), zone, shade="point")

    # The names are the ones from the front, a touch smaller, and read from behind the camera
    turned = lambda shape, k, x, z: shapely.affinity.affine_transform(shape, [-k, 0, 0, k, x, z])
    say(turned(maker(), 0.971, 65.22, -36.16), "inkmakertop")
    say(turned(striped(), 1.0, 65.61, -37.42), "inkmodel")
    x, z = -14.85, 1.45
    clock = strokes([oval(x, z, 1.45, 1.45, 90 + 38, 90 + 322, 30), [(x + 0.86, z + 1.02), (x - 0.2, z - 0.05)]], 0.36).union(disc2d(0.36, (x - 0.02, z + 1.5)))
    say(clock, "inktop")
    say(sg.Polygon([(-14.0, -5.0), (-14.93, -5.0), (-14.6, -6.63), (-15.74, -6.7), (-15.2, -8.07), (-16.0, -8.04), (-14.44, -9.67), (-13.74, -8.15), (-14.26, -8.15), (-14.5, -7.15), (-13.37, -7.07)]), "inktop")


# -- Left end --------------------------------------------------------------

FLARE_FORE = curve((17, 6.7), (14.25, 6.6), (13.27, 6.4), (11.36, 6.1), (10.17, 5.94), (9.05, 5.65), (7.65, 4.56), (6.7, 2.1), (3, 1.6), (0, 1.0))
FLARE_REAR = curve((17, -12.2), (15.45, -11.6), (12.43, -10.7), (10.42, -10.75), (8.7, -10.5), (7.6, -9.5), (6.7, -6.8), (3, -6.3), (0, -5.6))
"""Where the outer face of the strap lug ends in front and behind, z over height."""
HOLE = (-5.8, 2.0)
"""The opening for the strap, from back to front."""


LUG_X = curve((0, -48.5), (0.05, -49.2), (0.2, -49.8), (0.45, -50.35), (0.95, -51.1), (2.75, -52.8), (6.2, -55.4), (9.3, -56.6), (14.25, -57.25), (17, -57.3))
LUG_Z = curve((0, 7.95), (0.05, 7.72), (0.2, 7.6), (0.45, 7.5), (0.95, 7.38), (2.75, 7.1), (6.2, 6.95), (9.3, 6.85), (14.25, 6.7), (17, 6.7))
"""The joint between front shell and lug, x and z over height."""


def lug_levels():
    """The heights at which lug and front shell are cut."""
    return [17, 13.4, 11, 9, 6.7, 1.2, 0.3, 0] if kit._shelf else [17, 15.8, 14.6, 13.4, 12.5, 11.6, 10.7, 9.8, 8.9, 8.0, 7.3, 6.7, 5, 3, 1.2, 0.8, 0.45, 0.2, 0.05, 0]


def lug_row(y):
    """Depths at which the outer face of the lug is cut at some height, from back to front."""
    row = lambda a, b: [a, (a + HOLE[0]) / 2, HOLE[0], -1.9, HOLE[1], (b + HOLE[1]) / 2, b]
    a, b = float(FLARE_REAR(y)), float(FLARE_FORE(y))
    if y >= 6.7:
        return row(a, b)
    a0, b0 = float(FLARE_REAR(6.7)), float(FLARE_FORE(6.7))
    return [a + (z - a0) / (b0 - a0) * (b - a) for z in row(a0, b0)]


def lug_face(z, y):
    """How far out that face lies. It rolls over into the base."""
    return -float(wall_left(z, max(y, 1.2))) + 0.8 * (1 - math.sqrt(1 - max(1 - y / 1.2, 0) ** 2))


def raise_lug(mesh):
    """Under the bar the base ends higher, with a round corner in front of it and behind."""
    v, n, f = mesh
    low = LUG_FOOT(v[:, 0])
    y = np.where(v[:, 1] < 6.7, low + v[:, 1] * (6.7 - low) / 6.7, v[:, 1])
    return np.column_stack([v[:, 0], y, v[:, 2]]), n, f


def LUG_FOOT(x):
    u = np.clip((-57.1 - np.asarray(x, float)) / 1.9, 0, 1)
    return 1.9 * (1 - np.sqrt(1 - u * u))


def strap_lug(m):
    """The wall flares out at its foot into a bar for the strap. The strap goes in above the bar and out below."""
    ys = lug_levels()
    top, sill = ys.index(13.4), ys.index(6.7)
    face = Grid([[(lug_face(z, y), y, z) for z in lug_row(y)] for y in ys], away=(-40, 8, -2))
    # The upper corners of the opening are cut off
    back_, fore = HOLE
    for column, z in ((2, back_ + 0.8), (4, fore - 0.8)):
        face.p[top, column] = lug_face(z, 13.4), 13.4, z

    # Front and rear side, from the joints to the edges of that face: round at the bar, plain further up
    rear_x = curve((0, -45.0), (0.12, -45.8), (1.05, -48.4), (2.9, -50.8), (5.2, -53.1), (7.8, -55.0), (10.8, -56.3), (15.5, -56.9), (17, -56.95))
    round_fore, round_rear = curve((0, 1.15), (6.7, 1.15), (8, 1.3), (10.5, 1.9)), curve((0, 1.4), (6.7, 1.0), (8, 1.2), (10.5, 1.9))
    for front_side in (True, False):
        column = -1 if front_side else 0
        rows = []
        for i, y in enumerate(ys):
            x, _, z = face.p[i, column]
            x0, z0 = (float(LUG_X(y)), float(LUG_Z(y))) if front_side else (float(rear_x(y)), float(REAR_Z(y)))
            k = float((round_fore if front_side else round_rear)(y))
            turns = np.linspace(0, math.pi / 2, few(14, 5))
            rows.append([(x0 + (x - x0) * math.sin(t) ** k, y, z0 + (z - z0) * (1 - max(math.cos(t), 0) ** k)) for t in turns])
        side = Grid(rows, away=(-50, 8, -2))
        # It begins in a point
        side.n[0] = face.n[0, column]
        for i, y in enumerate(ys):
            soft = float(ease((17 - y) / 3))
            both = face.n[i, column] + side.n[i, -1]
            both /= np.linalg.norm(both)
            for grid, at in ((face, (i, column)), (side, (i, -1))):
                n = grid.n[at] * (1 - soft) + both * soft
                grid.n[at] = n / np.linalg.norm(n)
        m.mesh(raise_lug(side.patch()), "frame")
        RIM["lug front" if front_side else "lug rear"] = [(q[0], q[2]) for q in rows[-1]]
    m.mesh([raise_lug(q) for q in (face.patch(slice(0, top + 1)), face.patch(slice(sill, None)), face.patch(slice(top, sill + 1), slice(0, 3)), face.patch(slice(top, sill + 1), slice(4, None)))], "frame")

    # Inside of the opening: top of the bar, its inner side, the roof and both cheeks
    z0, z1 = HOLE
    deep = (z0, -1.9, z1)
    bar, foot = -58.55, -52.0
    roof = curve((13.4, lug_face(-1.9, 13.4) + 0.02), (11.5, -57.4), (8.5, -56.8), (5.2, -55.5), (2.2, -53.7), (0, foot))
    levels = [y for y in ys if y <= 13.4]
    over = [[(float(roof(y)) if y < 13.4 else lug_face(z, y), y, z) for z in ((z0 + 0.8, -1.9, z1 - 0.8) if y == 13.4 else deep)] for y in levels]
    m.mesh(sheet(over, away=(-40, 14, -2)), "frame")
    sill_line = [(-59.3, 6.68), (-58.75, 6.45), (bar, 5.9), (bar, float(LUG_FOOT(bar)))]
    m.mesh(sheet([[(lug_face(z, 6.7), 6.7, z) for z in deep], *([(x, y, z) for z in deep] for x, y in sill_line)], away=(-60, 0, -2)), "frame")
    for z, inner, turn in ((z0, z0 + 0.8, np.eye(3)), (z1, z1 - 0.8, REARWARD)):
        way = np.array(turn, float)[2]
        cheek = sg.Polygon([(lug_face(z, y), y) for y in levels[1:] if y >= 6.7] + sill_line + [(x, float(LUG_FOOT(x))) for x in np.arange(-58.4, -57, 0.2)] + [(float(roof(y)), y) for y in levels[:0:-1]]).buffer(0)
        v, n, f = flat(cheek, print=False)
        m.mesh((v + [0, 0, z], np.tile(way, (len(v), 1)), f if turn is not REARWARD else f[:, ::-1]), "frame")
        y = levels[1]
        corner = np.array([(lug_face(z, y), y, z), (float(roof(y)), y, z), (lug_face(inner, 13.4), 13.4, inner)])
        m.mesh(_outward(corner, np.tile(way * 0.8 - [0, 0.6, 0], (3, 1)), np.array([[0, 1, 2]])), "frame")


def latches(m):
    """The catch of the door on the left end, and two of the screws that hold the camera together."""
    for z, y, r, turn in LEFT_SCREWS if m.hero else ():
        m.mesh(on_left([shaft(disc2d(r, (z, y), segments=16), 0, -0.6), at_height(disc2d(r, (z, y), segments=16), -0.6)]), "void", shade="point")
        m.mesh(on_left(place(screw(r - 0.27, height=0.35, cross=True, slot=False, turn=turn, dome=0.16, width=0.3), at=(z, y, -0.5))), "screw", shade="point")
    m.mesh(on_left([shaft(LATCH, 0, -1.6), at_height(LATCH, -1.6)]), "void", shade="point")
    # The slider is dished, with three steps for the thumb
    y0, y1 = 26.35, 37.62
    half = lambda y: min(3.12, math.sqrt(max(3.3**2 - max(y - 34.55, 0) ** 2, 0.0)) - 0.16, math.sqrt(max(3.3**2 - max(29.4 - y, 0) ** 2, 0.0)) - 0.1)
    steps = [(34.55, 34.25), (32.5, 32.2), (30.4, 30.1)]
    marks = sorted({y0, y0 + 0.25, y0 + 0.7, y1 - 0.8, y1 - 0.3, y1 - 0.05, 28.6, 35.6, 36.4, *(q for a, b in steps for q in (a + 0.02, a, b, b - 0.02, b - 0.9))})
    floor = curve((y0, -0.12), (28, -0.24), (31, -0.36), (34, -0.3), (36.6, -0.12), (y1, -0.05))
    rows = []
    for y in marks:
        cut = -0.4 if any(b <= y <= a for a, b in steps) else 0.16 if any(b - 0.03 <= y < b for a, b in steps) else 0.0
        wide = max(half(y), 0.3)
        rows.append([(0.75 + wide * t, y, float(floor(y)) + cut - 0.3 * abs(t) ** 14) for t in (-1, -0.985, -0.93, -0.8, -0.4, 0, 0.4, 0.8, 0.93, 0.985, 1)])
    # The foot of the slider ends in a wall
    rows.insert(0, [(p[0], y0 - 0.02, -1.6) for p in rows[0]])
    m.mesh(on_left(Grid(rows, away=(0.75, 32, -50)).patch()), "button", shade="point")
    if m.hero:
        m.mesh(on_left(place(slab(sg.Polygon([(-0.55, 29.35), (2.25, 29.35), (0.85, 27.1)]).buffer(-0.2).buffer(0.2), 0.12, edge=0.05), at=(0, 0, -0.27))), "inkblind", shade="point")


# -- Door ------------------------------------------------------------------

VIEW = sg.box(-1.6, 54.25, 14.15, 54.95).buffer(4.7, 10)
"""The hollow around the finder."""
FILM = sg.LineString([(-39.95, 22.75), (-39.95, 35.35)]).buffer(2.85, 14)


OVER = curve((-46.5, 3.6), (-42, 3.4), (-38, 3.0), (-34, 2.6), (-30, 2.3), (-25, 2.1))
UNDER = curve((-44, 7.5), (2, 7.5), (23, 4.8), (34, 4.2))
BESIDE = curve((15.5, 6.0), (30, 4.6), (38, 5.2), (44, 6.8), (51.6, 8.4))
"""How far the door is rounded: along the deck and along the base over x, along its free end over y."""


def door_edge():
    """Stations along the joint of the door: the point, the way in, how wide the door rolls over there and how far it leans at the hinge."""
    out = []
    for x in np.r_[np.linspace(35.3, -20, few(22, 6)), np.linspace(-20, -46.5, few(22, 4))[1:]]:
        out.append((x, float(RISE(x)), float(REAR(x)), 0, -1, float(OVER(x)), 0.75 * float(ease((x - 34.2) / 1.1))))
    n = few(26, 5)
    for i, a in enumerate(np.radians(np.linspace(90, 180, n + 1))):
        if i:
            y = 51.6 + 11.5 * math.sin(a)
            x = -float(wall_left(float(REAR_Z(min(y, DECK))), min(y, DECK - 1e-9)))
            d = np.array([-math.cos(a) / 10.3, -math.sin(a) / 11.5])
            d /= np.linalg.norm(d)
            out.append((x, y, float(REAR_Z(min(y, 63.1))), *d, 3.6 + 4.8 * i / n, 0))
    for y in np.linspace(51.6, 15.5, few(24, 4))[1:]:
        out.append((float(LEFT_REAR(y)), y, float(REAR_Z(y)), 1, 0, float(BESIDE(y)), 0))
    turn = path([(-56.95, 15.5), (-56.3, 10.8), (-55.0, 7.8), (-53.1, 5.2), (-50.8, 2.9), (-48.4, 1.05), (-45.8, 0.12), (-44.0, 0.0)], few(16, 6))
    way = np.gradient(turn, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    for i, (q, t) in enumerate(zip(turn, way)):
        if i:
            out.append((*q, float(REAR_Z(q[1])) if q[1] > 1 else float(FOOT(q[0])), -t[1], t[0], 6.0 + 1.5 * i / (len(turn) - 1), 0))
    for x in np.linspace(-44, 35.3, few(30, 8))[1:]:
        out.append((x, 0.0, float(FOOT(x)), 0, 1, float(UNDER(x)), 0.75 * float(ease((x - 34.2) / 1.1))))
    return np.array(out, float)


def door(m):
    """The door with a round edge all the way around, except along the hinge."""
    x, y, z, dx, dy, wide, lean = door_edge().T
    joint_, inward = np.column_stack([x, y, z]), np.column_stack([dx, dy, np.zeros(len(x))])
    # It lies a little lower than the frame, behind a fine groove, so that the groove shows from behind but never from the front
    low, gap = (0.14 + 0.2 * abs(dx), 0.18 + 0.06 * abs(dx)) if m.hero else (np.zeros(len(x)), np.zeros(len(x)))
    rows, inner = [], None
    for down, back_ in ((0.12, 0), (0.04, 0.04)) if m.hero else ():
        rows.append(joint_ + inward * (low + down)[:, None] + np.outer(gap + back_, [0, 0, -1]) + np.outer(lean * 0, [1, 0, 0]))
    z0 = z - gap - (0.12 if m.hero else 0)
    for t in np.radians(np.linspace(0, 90, few(16, 4) + 1)):
        into = low + wide * (1 - math.cos(t))
        px, py = x + dx * into + lean * math.sin(t), y + dy * into
        # The corner beside the thumb stays full almost up to its edge
        full = np.sqrt(1 - (1 - np.minimum((into - low) / 1.3, 1)) ** 2)
        rows.append(np.column_stack([px, py, z0 + (plain(px, py) - z0) * math.sin(t) + thumb(px, py) * full]))
        inner = np.column_stack([px, py])
    grid = Grid(rows)
    v = np.column_stack([inner, np.zeros(len(inner))])
    grid.n[-1] = on_door((v, np.tile([0.0, 0, 1], (len(v), 1)), np.zeros((1, 3), int)))[1]
    m.mesh(grid.patch(), "shell")
    border = [(inner[0][0], q) for q in np.linspace(inner[-1][1], inner[0][1], few(40, 10))[1:-1]]
    plate = sg.Polygon([*inner, *border]).buffer(0).difference(VIEW)
    plate = plate.difference(FILM.buffer(0.2)) if m.hero else plate
    # The bend, and the hollow for the thumb, need a finer net
    crest = shapely.segmentize(sg.LineString(RIDGE[RIDGE[:, 1] > 36]).buffer(2.3, 4).simplify(0.02), 0.6)
    beyond = shapely.segmentize(sg.Polygon([*RIDGE, (-49.7, 20), (-70, 20), (-70, 70), (-14, 70)]).simplify(0.02), 0.8).difference(crest)
    bent = shapely.segmentize(sg.box(-70, 40, 60, 70), 1.5).difference(crest.union(beyond))
    rest = plate.difference(shapely.ops.unary_union([crest, beyond, bent]))
    for part, step in ((plate.intersection(crest), 0.42), (plate.intersection(beyond), 0.6), (plate.intersection(bent), 1.4), (rest, 3.0)) if m.hero else ((plate, 2.0),):
        m.mesh(on_door(cells(part, step)), "shell")
    # The end at the hinge, and the dark gap beside it
    edge = np.array([r[0] for r in rows] + [(p, q, float(back(p, q))) for p, q in border[::-1]] + [r[-1] for r in rows[::-1]])
    deep = edge + [0, 0, 2.2]
    i = np.arange(len(edge) - 1)
    f = np.concatenate([np.stack([i, i + 1, i + len(edge)], 1), np.stack([i + 1, i + 1 + len(edge), i + len(edge)], 1)])
    m.mesh(_outward(np.concatenate([edge, deep]), np.tile([1.0, 0, 0], (2 * len(edge), 1)), f), "well", shade="point")
    if m.hero:
        # The groove: the edge of the frame, its floor, and the edge of the door
        strip = lambda a, b, normal, zone: m.mesh(_outward(np.concatenate([a, b]), np.concatenate([normal, normal]), f_), zone, shade="point")
        i, k = np.arange(len(x) - 1), len(x)
        f_ = np.concatenate([np.stack([i, i + 1, i + k], 1), np.stack([i + 1, i + 1 + k, i + k], 1)])
        floor = joint_ + inward * 0.75
        strip(joint_, floor, np.tile([0.0, 0, -1], (k, 1)), "void")
        strip(floor, floor + np.outer(gap + 0.05, [0, 0, -1]), -inward, "void")
        strip(rows[0], rows[0] + inward * 0.6, np.tile([0.0, 0, 1], (k, 1)), "void")
    hinge(m)
    eyepiece(m)
    film_window(m)


def hinge(m):
    """A thin column between the door and the corner of the frame, with the joints of the hinge across it."""
    inside, r = 36.5, 1.25
    ys = np.array([2.4, 2.7, 3.4, 6.9, 15, 28, 40.5, 46, 49, 50.5, 51.5, 52.4, 53.2, 53.9, 54.5, 54.9]) if m.hero else np.array([2.4, 28, 48, 54.9])
    # Toward its upper end it narrows to a tip beside the door
    size = curve((2.4, 1.1), (3.4, r), (50, r), (51.5, 1.15), (52.8, 0.95), (53.8, 0.65), (54.5, 0.35), (54.9, 0.12))
    sink = curve((2.4, 0.9), (2.7, 0.35), (3.4, 0), (47, 0), (51, 0.05), (53.5, 0.12), (54.9, 0.3))
    turns = np.radians(np.linspace(0, 180, few(12, 5) + 1))
    round_ = lambda y, more=0.0: [(inside + float(size(y)) * (1 + math.cos(t)) + more * math.cos(t), y, -15.35 + float(BEND(y)) - (0.9 * float(size(y)) ** 0.6 - float(sink(y)) + more) * math.sin(t)) for t in turns]
    m.mesh(sheet([round_(y) for y in ys], away=(inside + r, 28, 0)), "frame")
    # Dark ground a little below the common edge of door and frame, from the deck around to the base
    into, top = 1 - np.cos(np.radians(np.linspace(0, 90, few(16, 6)))), float(RISE(35.3))
    level = np.r_[top - float(OVER(35.3)) * into, np.linspace(top - float(OVER(35.3)), float(UNDER(35.3)), few(16, 5))[1:-1], (float(UNDER(35.3)) * into)[::-1]]
    edge = np.column_stack([level, hinge_edge(level)[1]])
    way = np.gradient(edge, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    line = edge + 0.4 * np.column_stack([way[:, 1], -way[:, 0]])
    line[:, 0] = np.clip(line[:, 0], 0.08, top - 0.08)
    m.mesh(sheet([[(x, y, z) for x in (34.7, 37.2)] for y, z in line], away=(36, 30, 0)), "void", shade="point")
    flat_on = lambda shape, z: m.mesh(place(at_height(shape, 0), at=(0, 0, z), matrix=REARWARD), "void", shade="point")
    for y0, y1 in ((15.2, 40.7), (4.0, 11.0)):
        flat_on(sg.box(38.9, y0, 39.85, y1), -15.8)
    if m.hero:
        for y in (43.85, 40.6, 15.05, 6.9):
            band = [[(p[0], y + h, p[2]) for p in round_(y, 0.02)] for h in (-0.09, 0.09)]
            m.mesh(sheet(band, away=(inside + r, y, 0)), "void", shade="point")


def on_plate(mesh):
    """The plate of the finder stands upright, so the hollow around it is deep below and shallow above."""
    return bend(mesh, lambda x, y: 14.6 - 0.035 * x, REARWARD)


def eyepiece(m):
    """A hollow in the door with a glossy plate: the finder, and two small lamps beside it."""
    show = lambda mesh, zone, shade="point": m.mesh(on_plate(mesh), zone, shade=shade)
    p = ring(VIEW if m.hero else VIEW.simplify(0.15))
    # Its wall starts with a round edge and runs down to the level of the plate
    wall = [(0, 0), (0.1, 0.03), (0.24, 0.12), (0.4, 0.34), (0.55, 0.7), (0.68, 0.93), (0.85, 1)] if m.hero else [(0, 0), (0.6, 1)]
    rows = []
    for by, part in wall:
        q = beside(p, -by)
        rows.append(np.column_stack([q, back(p[:, 0], p[:, 1]) * (1 - part) - (14.55 - 0.035 * q[:, 0]) * part]))
    rows = [np.concatenate([r, r[:1]]) for r in rows]
    grid = Grid(rows, away=(6, 54.6, 40), closed=True)
    v = np.column_stack([p, np.zeros(len(p))])
    first = on_door((v, np.tile([0.0, 0, 1], (len(v), 1)), np.zeros((1, 3), int)))[1]
    grid.n[0] = np.concatenate([first, first[:1]])
    m.mesh(grid.patch(), "shell", shade="point")
    floor = sg.Polygon(beside(p, -wall[-1][0])).buffer(0)
    plate = sg.box(-1.0, 52.0, 13.95, 57.25).buffer(1.3, 6)
    window = sg.box(4.85, 52.1, 12.85, 57.6).buffer(0.25, 3)
    show(at_height(floor.difference(window), -0.05), "shell")
    show(ribbon(ring(plate), [(0.17, 0), (0, 0)], closed=True, lift=-0.03), "void")
    show([at_height(plate.buffer(-0.12).difference(window), 0.05), moat(ring(plate), [(0, -0.1), (-0.03, 0.02), (-0.12, 0.05)], smooth=50)], "panel")
    # The finder: a bright pane with the side of a prism in it
    show(shaft(window, 0.05, -0.35, 0.05), "sensor")
    x0, y0, x1, y1 = window.bounds
    side, foot = sg.box(x1 - 2.35, y0, x1, y1), sg.box(x0, y0, x1, y0 + 1.15)
    show(at_height(window.difference(side).difference(foot), -0.35), "eye")
    show(at_height(window.intersection(side), -0.35), "finder")
    show(at_height(window.intersection(foot).difference(side), -0.35), "bead")
    if m.hero:
        for y in (56.53, 53.0):
            show(at_height(disc2d(1.12, (-0.36, y), segments=16), 0.07), "film")


def film_window(m):
    """The oval pane that shows whether a film is loaded."""
    show = lambda mesh, zone: m.mesh(on_door(mesh), zone, shade="point")
    if m.hero:
        show(shaft(FILM.buffer(0.2), 0, -0.6), "void")
        show(at_height(FILM.buffer(0.2), -0.6), "void")
    p = ring(FILM.buffer(-0.02))
    inner = FILM.buffer(-0.6)
    show(moat(p, [(0, -0.5), (0, 0.0), (-0.06, 0.08), (-0.5, 0.08), (-0.6, -0.02), (-0.62, -0.3)], smooth=50), "rim")
    show(at_height(inner, -0.02 if m.hero else 0.06), "film")


# -- Lens ------------------------------------------------------------------


def lens(m):
    """The lens sits deep in its well. A flat ring carries the lettering, fine steps lead down to the glass."""
    at = (*AXIS, 0)
    m.turn([(WELL + 0.24, 17.8), (WELL + 0.24, 12.95), (13.95, 12.9), (13.7, 12.78), (13.55, 12.5), (13.5, 8.0)], "ring", at=at, bevel=0.06, marks=0.2)
    # Its outer edge is rounded far down
    edge = [(11.9 + 1.2 * math.cos(t), 13.0 + 2.05 * math.sin(t)) for t in np.linspace(0, math.pi / 2, few(12, 3) + 1)]
    m.turn([(13.1, 8.0), *edge, (9.8, 15.05)], "ring", at=at, bevel=0.0, marks=0.15)
    grooves = [(9.8, 15.05), (9.68, 15.05), (9.62, 14.8), (9.56, 15.02), (9.28, 15.02), (9.22, 14.78), (9.16, 15.0), (8.89, 15.0), (8.83, 14.76), (8.77, 14.96), (8.36, 14.93), (8.3, 14.3), (8.16, 14.3), (8.1, 14.88)]
    m.turn(grooves, "ridges", at=at, bevel=0.02, marks=0.1, shade="point")
    steps = [(8.1, 14.88)]
    for r in (7.72, 7.4, 7.08, 6.78) if m.hero else ():
        z = 14.88 - (8.1 - r) * 0.42
        steps += [(r + 0.05, z + 0.02), (r, z - 0.14), (r - 0.05, z - 0.02)]
    m.turn([*steps, (6.55, 14.2), (6.3, 13.5), (6.05, 12.75), (5.85, 12.4)], "ridges", at=at, bevel=0.02, marks=0.1, shade="point")
    m.lens(Glass(at=(*AXIS, 12.35), radius=5.9, bulge=1.3, depth=18, iris=4.4, blades=6, coats=("#5c4a5e", "#6e5038", "#6d6d78"), strength=0.8))
    # Letters on the ring, by the angles at which each word begins and ends
    r = 11.43
    for text, a0, a1, high, zone, feet in (("Tessar", 145, 107.5, 1.5, "inkmakerlens", 1), ("3,5/35", 99.5, 62.7, 1.5, "inkring", 1), ("T", 55.2, 47.7, 1.5, "inkmakerlensred", 1), ("Carl", 237.5, 260.5, 1.5, "inkmakerlens", -1), ("Zeiss", 267.8, 302, 1.5, "inkmakerlens", -1)):
        wide = math.radians(abs(a1 - a0)) * r
        m.mesh(place(ring_text(stretched(text, wide, high, 0.21), r, 15.05, at_angle=(a0 + a1) / 2, outward=feet > 0), at=at), zone, shade="point")
    m.mesh(place(ring_text(star(0.66, 0.2), r - 0.1, 15.05, at_angle=42.6), at=at), "inkmakerlensred", shade="point")


def stretched(text, width, height, stroke):
    """A word that fills a given width with strokes of an even thickness, middle at the origin."""
    cut = lambda k: engraved(text, height - stroke, stroke, width=k, spacing=0.2)
    a, b = (cut(k).bounds[2] - cut(k).bounds[0] for k in (1, 2))
    return cut(1 + (width - a) / (b - a)) if b > a + 1e-6 else cut(1)


# -- Underneath ------------------------------------------------------------

TRIPOD = (15.6, 10.1)
BOSS = sg.Point(15.6, -3.3).buffer(19.5, 48).intersection(sg.box(-20, 0, 50, 30))
REWIND = (-31.7, 7.0)


def underneath(m):
    """The level base with its screws, the tripod thread in a round boss, and the button that rewinds."""
    front = [(x, z) for x, y, z in RIM["end"] if y < 1e-6]
    rear = [(x, float(FOOT(x))) for x in np.linspace(-44, 35.3, few(24, 8))]
    whole = sg.Polygon([*front, *RIM["lug front"], *RIM["lug rear"][::-1], *rear, (RIM["foot"][-1][0], rear[-1][1]), *RIM["foot"][:0:-1]]).buffer(0)
    seg = 20 if m.hero else 8
    holes = [disc2d(3.5, TRIPOD, segments=seg), sg.box(-58.55, HOLE[0], -52.0, HOLE[1])]
    screws = ((23.7, 10.8, 1.9, 1.62, 40), (-13.0, 6.1, 1.65, 1.35, 12))
    if m.hero:
        holes += [disc2d(r, (x, z), segments=seg) for x, z, r, _, _ in screws] + [disc2d(1.4, REWIND, segments=seg)]
    plate = whole.union(BOSS).buffer(0)
    plate = plate.difference(shapely.ops.unary_union(holes))
    by_lug = sg.box(-70, -30, -54.6, 30)
    m.mesh([on_base(cells(plate.difference(by_lug))), on_base(cells(plate.intersection(by_lug), 0.7))], "frame")

    # The boss stands out from the slope
    a = [p for p in BOSS.exterior.coords[:-1] if p[1] > LAND(p[0]) - 1.6]
    a = np.array(sorted(a, reverse=True))
    out = (a - [15.6, -3.3]) / 19.5
    height = lambda by: np.nan_to_num(RIM["under"](a[:, 0] + out[:, 0] * by, a[:, 1] + out[:, 1] * by))
    # Its wall is hollow and runs out into the slope
    tall = np.maximum(height(0.3), 0.0)
    wide = np.minimum(np.minimum(1.5, 0.3 + 0.9 * tall), (17.2 - a[:, 1]) / np.maximum(out[:, 1], 0.1))
    edge = np.minimum(tall / 0.5, 1) * 0.26
    line = [(0 * edge, 0 * edge), (edge * 0.45, edge * 0.08), (edge * 0.85, edge * 0.42), (edge, edge)]
    foot = height(wide)
    for t in np.linspace(0, 1, few(7) + 1)[1:]:
        line.append(((1 - t) ** 2 * edge + 2 * t * (1 - t) * (edge + 0.05) + t * t * wide, (1 - t) ** 2 * edge + 2 * t * (1 - t) * (0.3 * edge + 0.7 * tall) + t * t * (foot + 0.03)))
    wall = Grid([np.column_stack([a[:, 0] + out[:, 0] * by, y, a[:, 1] + out[:, 1] * by]) for by, y in line], away=(15, 1.5, -3))
    x, z = wall.p[-1, :, 0], wall.p[-1, :, 2]
    lean = [np.nan_to_num(RIM["under"](x + dx, z + dz) - RIM["under"](x - dx, z - dz)) / 0.2 for dx, dz in ((0.1, 0), (0, 0.1))]
    wall.n[-1] = np.column_stack([lean[0], np.full(len(x), -1.0), lean[1]]) / np.sqrt(1 + lean[0] ** 2 + lean[1] ** 2)[:, None]
    m.mesh(wall.patch(), "shell", shade="point")

    # Tripod thread
    x, z = TRIPOD
    pitch, count = 0.9, 7
    thread = [(3.5, 0.0), (3.2, -0.35)]
    for i in range(count):
        thread += [(3.15, -0.4 - pitch * i), (2.65, -0.4 - pitch * (i + 0.42)), (2.65, -0.4 - pitch * (i + 0.55)), (3.15, -0.4 - pitch * (i + 0.95))]
    m.turn([*thread, (2.65, -7.2), (0, -7.2)] if m.hero else [(3.5, 0), (2.8, -4), (0, -4)], "thread", at=(x, 0, z), axis="-y", bevel=0.02, marks=0.3, shade="point")
    if not m.hero:
        return
    put = lambda mesh, zone: m.mesh(on_base(mesh), zone, shade="point")
    for x, z, r, head, turn in screws:
        put(shaft(disc2d(r, (x, z), segments=20), 0, -0.8), "well")
        put(at_height(disc2d(r, (x, z), segments=20), -0.8), "void")
        put(place(screw(head, height=0.35, cross=True, slot=False, turn=turn, dome=0.1, width=0.2), at=(x, z, -0.45)), "screw")

    # Rewind: a hole with a pale button deep in it, and the sign beside it
    put(shaft(disc2d(1.4, REWIND, segments=20), 0, -1.3), "well")
    put(at_height(disc2d(1.4, REWIND, segments=20), -1.3), "void")
    m.turn([(0.98, -1.4), (0.98, -0.95), (0.8, -0.78), (0, -0.74)], "grey", at=(REWIND[0], 0, REWIND[1]), axis="-y", bevel=0.05, marks=0, shade="point")
    foot = RIM["end"][RIM["at"]["grip foot"]]
    outline = [(-46.7, 7.88), (-44.8, 7.95), (-44.0, 7.75), (-43.64, 7.2), (-43.56, 6.2), (-43.3, 5.3), (-42.75, 4.5), (-42.0, 3.9), (-41.0, 3.5), (-39.5, 3.34), (-34.75, 3.2), (-30.5, 3.25), (-29.0, 3.5), (-27.9, 4.1), (-27.1, 5.0), (-26.67, 6.0), (-26.58, 8.63), (-25.74, 8.75)]
    joint(m, [(LUG_X(0), LUG_Z(0)), *outline], on_base, "frame", gap=0.14)
    joint(m, [(-25.74, 8.75), (foot[0], foot[2])], on_base, "frame")
    reel = strokes([oval(-39.75, 7.69, 0.72, 0.72)], 0.36).union(strokes([[*oval(-39.75, 7.69, 1.5, 1.45, 215, 20, 16), (-38.05, 7.4), (-38.0, 6.2), (-34.2, 6.2)]], 0.24))
    for x in (-36.1, -34.45):
        reel = reel.union(sg.Polygon([(x - 1.45, 7.65), (x, 8.62), (x, 6.72)]))
    put(slab(reel, 0.24, edge=0.1), "inkblind")

    # Joints: along the front shell, at the hinge and around the corner piece
    toe = RIM["end"][RIM["at"]["toe"]]
    joint(m, [(toe[0], toe[2]), (51.5, 7.08), (49.5, 7.22), (47, 7.27), (40, 7.22), (34, 7.2), (27, 7.3)], on_base, "frame", gap=0.12, edge=0.1)
    joint(m, [(39.2, -12.35), (40.0, -12.42), (48.0, -7.8), (51.6, -5.6), (53.5, -4.4)], on_base, "frame", gap=0.2)
    joint(m, oval(15.5, 5.36, 9.6, 9.6, 47, 148, 26), on_base, "frame", gap=0.05, edge=0.16)
    for x, z in ((-45.4, 5.0), (-45.4, -7.95), (46.4, 5.0), (46.4, -4.9)):
        m.turn([(0.95, 0), (0.7, 0.05), (0.45, 0.28), (0.2, 0.36), (0, 0.38)], "frame", at=(x, 0, z), axis="-y", bevel=0.03, marks=0, shade="point")
    say = lambda text, x0, x1, z, high, zone: put(place(slab(stretched(text, x1 - x0, high, 0.2), 0.06, edge=0.025), at=((x0 + x1) / 2, z, 0)), zone)
    say("JAPAN", -25.5, -16.3, -6.75, 1.7, "inkblind")
    say("318452", -8.6, 5.4, -6.6, 1.7, "inkmodelblind")


def core(m):
    """A dark body inside the shell, so that no joint lets light through. No side of it runs along a straight view."""
    low = [(-51.0, -2.5), (-49.0, 6.0), (49.0, 6.0), (55.0, -1.0), (49.0, -11.6), (-49.0, -11.6)]
    high = [(-46.0, -2.5), (-43.0, 5.0), (46.0, 5.0), (49.0, -1.0), (45.0, -8.0), (-43.0, -8.6)]
    for (y0, a), (y1, b) in (((1.2, low), (50.0, low)), ((50.0, low), (59.3, high))):
        lift = 0.6 if a is b else 0.0
        a, b = np.array(a), np.array(b) * (1 - 0.02 * lift)
        p = np.column_stack([a[:, 0], np.full(6, y0), a[:, 1]])
        q = np.column_stack([b[:, 0], np.full(6, y1), b[:, 1]])
        i = np.arange(6)
        j = (i + 1) % 6
        n = np.column_stack([a[:, 0], np.zeros(6), a[:, 1] * 6])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        m.mesh(_outward(np.concatenate([p, q]), np.concatenate([n, n]), np.concatenate([np.stack([i, j, i + 6], 1), np.stack([j, j + 6, i + 6], 1)])), "void", shade="point")
    # Lids, tilted a little
    for y, shape, up in ((59.2, high, 1), (1.3, low, -1)):
        v, n, f = flat(sg.Polygon(shape), print=False)
        height = y + 0.012 * v[:, 1]
        m.mesh(_outward(np.column_stack([v[:, 0], height, v[:, 1]]), np.tile([0.0, up, 0], (len(v), 1)), f), "void", shade="point")
