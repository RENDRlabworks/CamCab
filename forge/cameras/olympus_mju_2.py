"""
Olympus mju-II, called Stylus Epic in America (1997), black, with its cover open.

Measured from eight studio photos of two copies whose viewpoints were solved together: two of
the front, two from above, two of the base and two of the back. The shell has no flat face, so
it is drawn as surfaces that run from line to line: creases, edges and seams as they were traced.
"""

import kit
from kit import *
from kit import _divide, _outward
from parts import *

GLOSS_BLACK = "gloss-black~0.6"
SHELL = "plastic-smooth~0.55#08080a"
SKIN = ["front", "cover", "top", "door", "end", "panel", "hinge", "under"]

ZONES = {
    "front": "gloss-black~0.4#0b0d0f",
    "cover": "gloss-black~0.35#0b0d0f",
    "top": "plastic-smooth~0.46#0c0f14",
    "door": "plastic-smooth~0.45#0c1011",
    "end": "plastic-smooth~0.55#404142",
    "panel": "gloss-black~0.45#0b0e0e",
    "hinge": SHELL,
    "under": "plastic-smooth~0.60#252929",
    "gloss": "gloss-black~0.45#0e1012",
    "seam": "void",
    "dark": "matte-black~0.75#0b0c10",
    "hollow": "void",
    "button": "chrome-bright",
    "clear": "plastic-grey#d2d4d8",
    "flash": "flash#c6c8ca",
    "shade": "plastic-grey#5c5e63",
    "rib": "plastic-grey#aeb0b4",
    "red": "lamp-red#6d1420",
    "glow": "lamp-red#b8222e",
    "spot": "gloss-black~0.6#1c1d20",
    "bead": "gloss-black#1a1b1e",
    "white": "enamel-white#e6e6ea",
    "barrel": "plastic~0.45#0b0f0f",
    "funnel": "lens-black~0.45#050506",
    "lcd": "lcd",
    "eye": "window-eye#606067",
    "eyeside": "window-eye#2b2b30",
    "pin": "steel",
    "grey": "plastic-grey#45464b",
    "ink": "ink-white#d2d3d8",
    "inkmaker": "ink-white#d2d3d8",
    "inkmodel": "ink-white#d2d3d8",
    "inkred": "ink-red",
    "inklens": "ink-black",
    "inkmakerlens": "ink-black",
    "inkbase": "ink-grey#4c4d52",
    "inkmakerbase": "ink-grey#4c4d52",
    "inkmodelserial": "ink-grey#8d8e92",
}

FACTORY = "black"
SILVER = "silver-paint"
ROLES = {
    "metal": [],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": SKIN,
    "barrel": [],
    "barrel-ink": ["inklens", "inkmakerlens"],
}
SHELLS = {"tan": "#8f5729", "oxblood": "#6b1f28", "forest": "#23493a", "navy": "#223f6d"}
FINISHES = {
    "chrome": {z: SILVER for z in SKIN} | {"under": "plastic-grey"},
    "two-tone": {z: SILVER for z in ("front", "cover")} | {z: SHELL for z in SKIN if z not in ("front", "cover")} | {"ink": "ink-white", "inkmaker": "ink-black", "inkmodel": "ink-black"},
    **{name: {z: "plastic-smooth" + colour for z in SKIN} | {z: "ink-white" for z in ("ink", "inkmaker", "inkmodel")} for name, colour in SHELLS.items()},
}


def build(m):
    right_front(m)
    cover(m)
    recess(m)
    windows(m)
    lens(m)
    top(m)
    door(m)
    hinge_end(m)
    underneath(m)
    print_(m)
    # Nothing shines through the gaps
    m.add(block(-47, 46, 3, 50, -9, 0) + block(-45, 40, 9, 43, -1, 6), "hollow")


# -- Surfaces --------------------------------------------------------------


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def mix(a, b, t):
    return a + (b - a) * t


def along(rows):
    """
    A table as a smooth curve: the first column is the place, the others are what holds there.
    Beyond its ends it runs on straight.
    """
    rows = np.array(sorted(map(tuple, rows)), float)
    x, v = rows[:, 0], rows[:, 1:]
    gap = np.diff(x)
    rise = np.diff(v, axis=0) / gap[:, None]
    lean = np.empty_like(v)
    lean[0], lean[-1] = rise[0], rise[-1]
    lean[1:-1] = (gap[1:, None] * rise[:-1] + gap[:-1, None] * rise[1:]) / (gap[:-1] + gap[1:])[:, None]

    def at(q):
        q = np.asarray(q, float)
        k = np.clip(np.searchsorted(x, q, side="right") - 1, 0, len(gap) - 1)
        t = np.clip((q - x[k]) / gap[k], 0, 1)[..., None]
        h = gap[k][..., None]
        y = (1 + 2 * t) * (1 - t) ** 2 * v[k] + t * (1 - t) ** 2 * h * lean[k] + t * t * (3 - 2 * t) * v[k + 1] + t * t * (t - 1) * h * lean[k + 1]
        y = y + np.minimum(q - x[0], 0)[..., None] * lean[0] + np.maximum(q - x[-1], 0)[..., None] * lean[-1]
        return y[..., 0] if v.shape[1] == 1 else y

    return at


def strung(keys, reach=9):
    """Stations as a curve over 0 to 1, evenly by the way from one to the next. reach: how many columns are places."""
    keys = np.array(keys, float)
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(keys[:, :reach], axis=0), axis=1))])
    return along(np.column_stack([way / way[-1], keys]))


class Face:
    """
    A front with two creases that run across it: a slope above the upper one, a slope below
    the lower one and a bulge between them. All of it changes from left to right.
    """

    def __init__(self, upper, lower, bulge, up, low):
        self.upper, self.lower, self.bulge, self.up, self.low = (along(r) for r in (upper, lower, bulge, up, low))

    def z(self, x, y, part=None):
        x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
        u, l = self.upper(x), self.lower(x)
        yu, zu, yl, zl = u[..., 0], u[..., 1], l[..., 0], l[..., 1]
        t = (y - yl) / (yu - yl)
        middle = zl + (zu - zl) * t + 4 * self.bulge(x) * t * (1 - t)
        above, below = zu - self.up(x) * (y - yu), zl - self.low(x) * (yl - y)
        if part is None:
            return np.where(y > yu, above, np.where(y < yl, below, middle))
        return {1: above, 0: middle, -1: below}[part]

    def soft(self, reach):
        """The same with creases that are rounded over some way to either side."""
        bend = lambda t: (t + np.sqrt(t * t + reach * reach)) / 2

        def z(x, y):
            x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
            u, l = self.upper(x), self.lower(x)
            over, under = bend(y - u[..., 0]), bend(l[..., 0] - y)
            t = (y - over + under - l[..., 0]) / (u[..., 0] - l[..., 0])
            return l[..., 1] + (u[..., 1] - l[..., 1]) * t + 4 * self.bulge(x) * t * (1 - t) - self.up(x) * over - self.low(x) * under

        return z


def tilt(z, x, y, h=0.03):
    """The normals of a surface given as z over x and y."""
    return unit(np.stack([z(x - h, y) - z(x + h, y), z(x, y - h) - z(x, y + h), np.full(np.shape(x), 2 * h)], -1))


def rounded_path(corners, radii, steps, ends=0.48):
    """
    A line in space with round corners, as points and the direction it takes there. ends is the
    share of the first and the last leg that a corner may take.
    """
    p = np.asarray(corners, float)
    leg = np.diff(p, axis=0)
    size = np.maximum(np.linalg.norm(leg, axis=1), 1e-9)
    way = leg / size[:, None]
    points, ways = [p[0]], [way[0]]
    for i in range(1, len(p) - 1):
        a, b = way[i - 1], way[i]
        angle = max(math.acos(min(max(float(a @ b), -1.0), 1.0)), 1e-4)
        half = math.tan(angle / 2)
        before, after = (ends if i == 1 else 0.48), (ends if i == len(p) - 2 else 0.48)
        reach = max(min(radii[i - 1] * half, before * size[i - 1], after * size[i]), 0.02)
        side = b - a * (a @ b)
        side = side / max(np.linalg.norm(side), 1e-12)
        r = reach / half
        for t in np.linspace(0, angle, steps + 1):
            points.append(p[i] - a * reach + r * (math.sin(t) * a + (1 - math.cos(t)) * side))
            ways.append(math.cos(t) * a + math.sin(t) * side)
    points.append(p[-1])
    ways.append(way[-1])
    return np.array(points), np.array(ways)


def band(stations, steps=5, first=None, ends=0.48):
    """
    A surface through a row of lines with round corners, each given as (corners, radii). The
    outside is on the left when walking along the row with the lines pointing ahead. first
    gives the normals of the edge from which it grows.
    """
    lines = [rounded_path(c, r, steps, ends) for c, r in stations]
    p, ahead = (np.array([line[i] for line in lines]) for i in (0, 1))
    n = unit(np.cross(np.gradient(p, axis=0), ahead))
    if first is not None:
        n[:, 0] = first
    return p, n


def net(p, n):
    """Triangles between rows of points."""
    rows, wide = p.shape[:2]
    i = np.arange(rows * wide).reshape(rows, wide)
    a, b, c, d = (k.ravel() for k in (i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]))
    f = np.concatenate([np.column_stack([a, b, c]), np.column_stack([a, c, d])])
    v = p.reshape(-1, 3)
    size = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
    return _outward(v, n.reshape(-1, 3), f[size > 1e-6])


def front(face, left, right, top, bottom, *, flip=1, across=44, rows=(8, 18, 9), steps=5, crease=0.35):
    """
    One of the pieces of the front: its face between two lines, and the edges that roll over at
    the top and at the bottom. top and bottom give stations: where the edge begins (x, y), its
    first corner (x, y), its second (x, y, z), its end (x, y, z) and the two radii. flip draws it
    as if seen in a mirror.
    Returns the face, the two edges, and the lines on the left and right along which it is cut.
    """
    height = lambda x, y, part=None: face.z(flip * np.asarray(x, float), y, part)
    dense = np.linspace(0, 1, 600)
    s = np.linspace(0, 1, across + 1)
    over, under = top(dense), bottom(dense)

    def running_on(line):
        x, y = line[:, 0], line[:, 1]
        head, tail = (float(np.clip((y[b] - y[a]) / (x[b] - x[a]), -1, 1)) for a, b in ((0, 25), (-25, -1)))
        return lambda q: np.interp(q, x, y) + np.minimum(q - x[0], 0) * head + np.maximum(q - x[-1], 0) * tail

    first, last = running_on(over), running_on(under)
    up, low = (lambda x, c=c: c(flip * np.asarray(x, float))[..., 0] for c in (face.upper, face.lower))
    lines = [(1, lambda x, t=t: mix(first(x), up(x) + crease, t)) for t in np.linspace(0, 1, rows[0] + 1)]
    lines += [(0, lambda x, t=t: mix(up(x) - crease, low(x) + crease, t)) for t in np.linspace(0, 1, rows[1] + 1)]
    lines += [(-1, lambda x, t=t: mix(low(x) - crease, last(x), t)) for t in np.linspace(0, 1, rows[2] + 1)]

    def meet(limit, line):
        x = 0.0
        for _ in range(90):
            x = 0.6 * x + 0.4 * float(limit(float(line(x))))
        return x

    grid, lean, hems = [], [], []
    for k, (part, line) in enumerate(lines):
        if k in (0, len(lines) - 1):
            way, hem = (top, over) if k == 0 else (bottom, under)
            hems.append(way(np.interp(mix(hem[0, 0], hem[-1, 0], s), hem[:, 0], dense)))
            x, y = hems[-1][:, 0], hems[-1][:, 1]
        else:
            x0, x1 = meet(left, line), meet(right, line)
            x = mix(x0, x1, s)
            y = line(x)
        grid.append(np.stack([x, y, height(x, y, part)], -1))
        lean.append(tilt(lambda a, b: height(a, b, part), x, y))
    grid, lean = np.array(grid), np.array(lean)

    def edge(rows_, normals):
        lines_ = [(((r[0], r[1], float(height(r[0], r[1]))), (r[2], r[3], float(height(r[2], r[3]))), r[4:7], r[7:10]), r[10:12]) for r in rows_]
        return band(lines_, steps, normals)

    rims = [edge(hems[0], lean[0]), edge(hems[1][::-1], lean[-1][::-1])]
    cuts = []
    for column, a, b in ((0, 0, -1), (-1, -1, 0)):
        cuts.append(tuple(np.concatenate([rims[0][i][a][::-1][:-1], g[:, column], rims[1][i][b][1:]]) for i, g in ((0, grid), (1, lean))))
    mirror = np.array([flip, 1.0, 1.0])
    turned = lambda pair: (pair[0] * mirror, pair[1] * mirror)
    return turned((grid, lean)), [turned(r) for r in rims], [turned(c) for c in cuts]


def wall(points, normals, toward, depth, radius=0.3, steps=3):
    """The cut edge of a sheet: it rolls over a little and goes straight in."""
    keep = np.concatenate([[True], np.linalg.norm(np.diff(points, axis=0), axis=1) > 0.02])
    p, n = points[keep], normals[keep]
    out = unit(np.cross(np.gradient(p, axis=0), n))
    if (out @ np.asarray(toward, float)).sum() < 0:
        out = -out
    rows, lean = [], []
    for a in np.linspace(0, math.pi / 2, steps + 1):
        rows.append(p + radius * (math.sin(a) * out + (math.cos(a) - 1) * n))
        lean.append(math.cos(a) * n + math.sin(a) * out)
    deep = np.broadcast_to(np.asarray(depth, float), (len(points),))[keep][:, None]
    rows += [rows[-1], rows[-1] - n * deep]
    lean += [out, out]
    return net(np.array(rows), np.array(lean))


def seam(m, points, normals, width=0.22, zone="seam", lift=0.035, **options):
    """A dark joint that follows a line on the surface."""
    p, n = np.asarray(points, float), unit(np.broadcast_to(np.asarray(normals, float), np.shape(points)))
    side = unit(np.cross(np.gradient(p, axis=0), n)) * width / 2
    m.mesh(net(np.array([p + n * lift - side, p + n * lift + side]), np.array([n, n])), zone, shade="point", **options)


def cast(mesh, points, ways):
    """Where lines through some points, along the given directions, first meet a mesh: the points and the normals there."""
    v, n, f = mesh
    a, e1, e2 = v[f[:, 0]], v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]
    out, lean = [], []
    for q, d in zip(np.asarray(points, float), -unit(np.asarray(ways, float))):
        e = q - 4 * d
        h = np.cross(d, e2)
        det = (e1 * h).sum(1)
        det = np.where(np.abs(det) < 1e-9, 1e-9, det)
        u = ((e - a) * h).sum(1) / det
        k = np.cross(e - a, e1)
        w = (k @ d) / det
        t = (e2 * k).sum(1) / det
        ok = np.where((u > -1e-6) & (w > -1e-6) & (u + w < 1 + 1e-6) & (t > 0) & (t < 8))[0]
        if len(ok):
            i = ok[np.argmin(t[ok])]
            out.append(e + d * t[i])
            lean.append(n[f[i, 0]] * (1 - u[i] - w[i]) + n[f[i, 1]] * u[i] + n[f[i, 2]] * w[i])
    return np.array(out), unit(np.array(lean))


def drape(shape, z, lift=LIFT, reach=1.5, print=True):
    """A flat shape laid on a surface given as z over x and y."""
    v, _, f = flat(shape, print=print)
    if not len(f):
        return v, v.copy(), f
    v, f = _divide(v, f, reach)
    x, y = v[:, 0], v[:, 1]
    n = tilt(z, x, y)
    return _outward(np.column_stack([x, y, z(x, y)]) + n * lift, n, f)


def tiles(shape, xs, rows, z, lift=0.0):
    """
    A flat shape cut into a grid and laid on a surface given as z over x and y. rows gives the
    heights of the grid at some x, so that its lines can follow a crease.
    """
    heights = [rows(x) for x in xs]
    whole = shapely.prepared.prep(shape)
    points, faces, known = [], [], {}

    def number(q):
        key = (round(float(q[0]), 4), round(float(q[1]), 4))
        if key not in known:
            known[key] = len(points)
            points.append(key)
        return known[key]

    for a, b, low, high in zip(xs, xs[1:], heights, heights[1:]):
        for i in range(len(low) - 1):
            corners = [(a, low[i]), (b, high[i]), (b, high[i + 1]), (a, low[i + 1])]
            cell = sg.Polygon(corners)
            if whole.contains(cell):
                k = [number(q) for q in corners]
                faces += [(k[0], k[1], k[2]), (k[0], k[2], k[3])]
            elif whole.intersects(cell):
                v, _, f = flat(cell.intersection(shape), print=False)
                k = [number(q) for q in v]
                faces += [tuple(k[j] for j in t) for t in f if len({k[j] for j in t}) == 3]
    x, y = np.array(points).T
    n = tilt(z, x, y)
    return _outward(np.column_stack([x, y, z(x, y)]) + n * lift, n, np.array(faces))


def fit(shape, x0, x1, y0, y1):
    """Moves and stretches a shape into a box."""
    a, b, c, d = shape.bounds
    return shapely.affinity.affine_transform(shape, [(x1 - x0) / (c - a), 0, 0, (y1 - y0) / (d - b), x0 - a * (x1 - x0) / (c - a), y0 - b * (y1 - y0) / (d - b)])


def curve(points, closed=False, steps=6):
    """A smooth line through some points."""
    p = [points[-1], *points, points[0], points[1]] if closed else [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3) for k in range(len(b))))
    return out if closed else [*out, points[-1]]


def stroke(points, steps=6):
    """A line drawn with a pen whose width changes: (x, y, width)."""
    discs = [sg.Point(x, y).buffer(max(w, 0.02) / 2, 6) for x, y, w in curve(points, steps=steps)]
    return shapely.unary_union([sg.MultiPolygon([a, b]).convex_hull for a, b in zip(discs, discs[1:])])


def on_back(shape, lift=LIFT, z=None, print=True):
    """A shape drawn in x and y, on the flat of the door."""
    v, _, f = flat(shape, print=print)
    return _outward(np.column_stack([v[:, 0], v[:, 1], np.full(len(v), (BACK if z is None else z) - lift)]), np.tile([0.0, 0, -1], (len(v), 1)), f)


def on_base(shape, lift=LIFT, print=True):
    """A shape drawn in x and z, on the base."""
    v, _, f = flat(shape, print=print)
    return _outward(np.column_stack([v[:, 0], np.full(len(v), BASE - lift), v[:, 1]]), np.tile([0.0, -1, 0], (len(v), 1)), f)


def line2d(points, width=0.2):
    return sg.LineString(points).buffer(width / 2, 3)


def ring2d(shape, width=0.2):
    return shape.buffer(width / 2, 6).difference(shape.buffer(-width / 2, 6))


def soften(points, radius):
    """A polygon with round corners."""
    return sg.Polygon(points).buffer(-radius, 8).buffer(2 * radius, 8).buffer(-radius, 8)


def few(m, n, least=3):
    return n if m.hero else max(int(round(n * 0.34)), least)


# -- Measured lines --------------------------------------------------------

BACK, BASE = -17.7, 0.35

COVER = Face(
    [(-48, 50.6, 16.3), (-41.5, 49.9, 16.7), (-34.4, 48.9, 17.4), (-26.9, 47.7, 18.0), (-19.3, 46.3, 18.3), (-3, 42.8, 16.7)],
    [(-47.2, 6.0, 16.8), (-38.2, 7.2, 17.2), (-29.4, 8.5, 17.9), (-21, 9.9, 18.5), (-13.1, 11.4, 18.8), (-3, 13.4, 17.4)],
    [(-48, 4.8), (-39, 4.55), (-19, 2.1), (-14, 2.0), (-3, 1.4)],
    [(-48, 0.59), (0, 0.59)],
    [(-48, 0.58), (0, 0.58)],
)
RIGHT = Face(
    [(1.7, 48.3, 14.6), (11, 46.5, 15.6), (21.1, 44.6, 14.6), (31.5, 42.6, 13.1), (41.2, 41.3, 11.2), (49.3, 40.7, 9.4)],
    [(16.8, 12.1, 16.1), (25.4, 14, 15), (35.1, 16, 13.1), (43.6, 17.8, 10.8), (49.4, 19, 8.5)],
    [(11, 1.5), (26, 1.6), (49, 1.9)],
    [(1.7, 0.52), (11, 0.52), (30, 0.55), (49.5, 0.64)],
    [(13, 0.54), (50, 0.48)],
)
PANEL = Face(
    [(-20, 43.4, 16.4), (1, 43, 14.3), (20, 42.4, 12.2)],
    [(-9, 10.6, 15.35), (4.3, 10.6, 14.05), (14, 10.6, 12.9)],
    [(-20, 1.2), (20, 1.2)],
    [(-20, 0.58), (1, 0.54), (20, 0.54)],
    [(-9, 0.5), (14, 0.5)],
)
GLOSS = PANEL.soft(1.5)

COVER_INNER = along(
    [(59, -26.6), (56.2, -25.4), (54.2, -24.1), (51.9, -22.5), (48.5, -20.3), (46.3, -19.2), (44.1, -17.1), (42.1, -14.6), (39.9, -11.3), (37.1, -7.7), (34.6, -5.3), (32.4, -3.6), (30.1, -2.9), (27.2, -2.7)]
    + [(23.7, -2.9), (20, -4.2), (17.9, -6.0), (15.8, -8.6), (12.9, -11.2), (11.6, -12.7), (10, -13.7), (7.4, -15.1), (5, -15.8), (3.2, -16.1), (0.4, -16.4)]
)
COVER_OUTER = along([(59, -45.7), (56.5, -46.2), (53.4, -46.9), (50, -48.2), (45, -48.9), (40.5, -49.3), (29.5, -49.4), (18.1, -48.6), (10, -47.5), (6.1, -47.1), (1.4, -46.4)])
RIGHT_EDGE = along(
    [(59.4, 1.7), (58.6, 2.0), (56.7, 3.5), (54.6, 4.6), (52.7, 5.5), (51.2, 6.9), (49.7, 8.0), (48.4, 9.2), (46.5, 11.0), (43.5, 13.7), (40.8, 17.4), (37, 21.8), (33.8, 24.4), (30.3, 25.9), (26.4, 26.1), (23, 25.1)]
    + [(19.4, 22.8), (16.3, 20.3), (14.1, 17.5), (12.1, 16.4), (9.8, 14.9), (8, 13.9), (5.3, 13.2), (3, 13.0), (0.4, 13.2)]
)

# Where the front ends at the top: height and depth
RIDGE = along([(1.9, 59.4, 4.4), (7.4, 59.3, 3.4), (13, 59.25, 2.4), (18.6, 59.2, 1.2), (23.9, 59.1, 0.1), (28.7, 58.95, -0.9), (33.1, 58.75, -1.8), (37.1, 58.45, -3.0), (40.8, 58.0, -4.3), (44.2, 57.45, -5.4), (47.4, 56.7, -6.45)])

RIGHT_END = along([(53.1, 48.7), (49.5, 49.6), (46, 49.65), (43, 49.5), (40.7, 49.3), (36, 49.5), (31, 49.8), (26, 49.8), (21, 49.5), (18.7, 49.55), (15, 49.9), (11.5, 50.4), (8.5, 50.4), (6.0, 50.1), (4.8, 49.6)])
# The facet at the end, by the height of its front edge: its soft rear edge, and the seam behind it
FACET = along(
    [
        (56.2, 47.2, 56.1, -1.2, 47.5, 56.7, -6.5, 1.0),
        (55.5, 48.4, 55.6, -1.2, 48.7, 56.1, -6.85, 1.5),
        (54.5, 49.7, 54.8, -1.35, 50.2, 55.1, -7.2, 2.0),
        (53.0, 51.2, 53.85, -1.5, 51.6, 53.5, -7.42, 2.4),
        (51.0, 52.35, 51.7, -1.7, 52.65, 51.5, -7.42, 2.4),
        (48.5, 53.05, 49.0, -1.8, 53.2, 49.0, -7.2, 2.2),
        (45.5, 53.4, 45.9, -1.85, 53.5, 45.7, -7.0, 2.0),
        (40.9, 53.75, 40.8, -1.9, 53.8, 40.8, -7.0, 2.0),
        (30.0, 54.05, 30.0, -1.9, 54.15, 30.0, -7.0, 2.0),
        (21.0, 54.1, 21.0, -1.9, 54.2, 21.0, -7.05, 2.0),
        (14.0, 53.9, 13.9, -1.9, 54.05, 14.0, -7.1, 2.0),
        (10.5, 53.55, 10.2, -2.0, 53.7, 10.2, -7.15, 2.2),
        (7.5, 52.8, 7.1, -2.1, 53.0, 7.1, -7.2, 2.4),
        (5.0, 51.7, 4.6, -2.25, 51.9, 4.6, -7.3, 2.5),
        (3.2, 50.4, 2.8, -2.4, 50.6, 2.8, -7.35, 2.5),
        (1.8, 49.1, 1.55, -2.6, 49.3, 1.55, -7.45, 2.5),
        (0.9, 48.0, 0.75, -2.9, 48.2, 0.75, -7.6, 2.0),
        (0.35, 47.0, BASE, -3.0, 47.0, BASE, -7.7, 1.5),
    ]
)


def bowed(p):
    """Neither end of the back is quite straight: one leans in towards the top, the other bulges over the hinge."""
    x, y = p[..., 0], p[..., 1]
    lean = np.where(y > 22, 0.8 * ((y - 22) / 25.6) ** 2, 0.25 * (np.minimum(22 - y, 12) / 12) ** 2)
    rise = np.minimum(np.clip((52 - y) / 9, 0, 1), np.clip((y - 2) / 20, 0, 1))
    bulge = 0.95 * rise * rise * (3 - 2 * rise)
    return np.stack([x - lean * np.clip((x - 44.8) / 9.4, 0, 1) - bulge * np.clip((-47.5 - x) / 5, 0, 1), y, p[..., 2]], -1)


def rolled(face, x, y, z, corner):
    """A station of an edge that rolls over the top: the slope of the face, a wide corner, and back to the seam at y, z."""
    s = float(face.up(x))
    c = 1 / math.hypot(1, s)
    return (x, corner - 4.2 * c, x, corner - 2.2 * c, x, corner + 0.05, float(face.z(x, corner)) - 2.2, x, y, z, 6.5, 6.5)


# -- The front -------------------------------------------------------------


def right_front(m):
    over = [(4.6, 54.6, 3.65, 56.5, 2.1, 58.95, 7.0, 1.7, 59.4, 4.4, 6.5, 6.5)]
    over += [rolled(RIGHT, x, *RIDGE(x), RIDGE(x)[0] - 0.35 - 0.6 * max(x - 37, 0) / 6.6) for x in (7.4, 13, 18.6, 23.9, 28.7, 33.1, 37.1, 40.8, 43.6)]
    over += [(49.45, 50.6, 48.6, 53.2, 46.9, 55.85, 0.1, 47.4, 56.7, -6.45, 6.5, 6)]
    under = [
        (13.05, 4.4, 13.0, 1.9, 13.1, 0.6, 8.4, 13.2, BASE, 6.9, 4, 3),
        (16.5, 4.9, 16.2, 2.2, 16, 0.6, 8.0, 16, BASE, 6.5, 4, 3),
        (22, 5.9, 22, 3.4, 22, 0.8, 7.2, 22, BASE, 5.9, 4, 3),
        (28, 6.5, 28, 4.2, 28, 1.0, 6.4, 28.3, BASE, 5.25, 4, 3),
        (34, 7, 34, 4.5, 34, 1.1, 5.2, 34.5, BASE, 4.2, 4, 3),
        (40, 7.1, 40, 4.6, 40, 1.2, 3.8, 40, BASE, 2.8, 4, 3),
        (45, 7.0, 44.2, 4.6, 43.4, 1.2, 2.3, 42.6, BASE, 1.3, 4, 3),
        (50.1, 6.0, 48.8, 3.6, 46.8, 1.1, 0.5, 44.8, BASE, -0.4, 4, 3),
    ]
    face, rims, cuts = front(RIGHT, RIGHT_EDGE, RIGHT_END, strung(over), strung(under), across=few(m, 46, 14), rows=(8, 20, 7) if m.hero else (3, 6, 3), steps=few(m, 6, 2))
    m.mesh([net(*face), *(net(*r) for r in rims)], "front")
    m.mesh(wall(*cuts[0], (-1, 0, 0), 5.0, steps=few(m, 3, 1)), "front")
    # The facet at the end grows from the edge where the face stops. At its upper corner all lines
    # meet, and behind it follows the edge of the door.
    edge, lit = cuts[1]
    more = 5 if m.hero else 2
    edge, lit = (np.concatenate([mix(c[0], c[1], np.linspace(0, 1, more + 1)[:-1, None]), c[1:]]) for c in (edge, lit))
    bend = rims[0][0].shape[1] - 2 + more
    way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(edge[: bend + 1], axis=0), axis=1))])
    first = np.array(door_stations()[0])
    behind = bowed(rounded_path(first[:15].reshape(5, 3), first[15:], 8, 0.95)[0])
    behind = behind[::-1][np.argmax(behind[::-1][:, 1] > BASE + 0.01) :]
    lines, soft_ = [], []
    for k, e in enumerate(edge[1:], 1):
        t = 1 - way[k] / way[-1] if k < bend else 0.0
        r = FACET(mix(float(edge[bend][1]), 56.2, t) if t else float(e[1]))
        rear = r[3:6].copy()
        if BASE + 0.05 < rear[1] < 47:
            rear[0], rear[2] = float(np.interp(rear[1], behind[:, 1], behind[:, 0])) + 0.04, -7.12
        middle = mix(r[0:3], (e + rear) / 2 + np.array([0.15, 0.35, 0]) * (1 - t), min(max((t - 0.15) / 0.5, 0), 1))
        if rear[1] < 47:
            middle[0] = min(middle[0], rear[0] - 0.02) if rear[1] > 14 else rear[0] - 0.12
        # The crease is sharp along the side and melts away in both corners
        soft_.append(max(min(2.2 * t, 1), min(max((7 - float(e[1])) / 5, 0), 1)))
        lines.append(((e, middle, rear), (r[6] * (1 - 0.6 * t),)))
    p, n = band(lines, few(m, 6, 2))
    n = n * np.sign((n[:, :1] * lit[1:, None]).sum(-1, keepdims=True).mean() or 1)
    n[:, 0] = unit(mix(n[:, 0], unit(lit[1:]), np.array(soft_)[:, None]))
    for _ in range(6 if m.hero else 0):  # the upper corner is one soft bend
        n[1 : bend + 6, 1:] = unit(n[: bend + 5, 1:] + 2 * n[1 : bend + 6, 1:] + n[2 : bend + 7, 1:])
    p, n = np.concatenate([np.broadcast_to(edge[0], p[:1].shape), p]), np.concatenate([n[:1], n])
    m.mesh(net(p, n), "front")
    seam(m, rims[0][0][:, -1], rims[0][1][:, -1], 0.2)
    seam(m, p[1:, -1], n[1:, -1], 0.3)


def cover(m):
    top_ = [
        (24.55, 55.3, 25.6, 57.0, 26.5, 58.95, 9.0, 26.6, 59.0, 6.2, 6.5, 6.5),
        (30, 55.3, 30, 57.0, 30, 58.95, 9.2, 30, 59.0, 6.4, 6.5, 6.5),
        (36, 55.35, 36, 57.05, 36, 58.95, 9.05, 36, 59.0, 6.6, 6.5, 6.5),
        (42, 55.4, 42, 57.1, 42, 58.95, 8.8, 42, 59.0, 6.9, 6.5, 6.5),
        (46.45, 55.4, 46.1, 57.1, 45.8, 58.95, 8.7, 45.7, 59.0, 7.1, 6.5, 6.5),
    ]
    low = [
        (15.75, 3.7, 16.3, 1.6, 16.4, 0.3, 12.7, 16.4, 0.05, 10.4, 1.6, 1.6),
        (22, 3.6, 22, 1.6, 22, 0.3, 12.4, 22, 0.05, 10.4, 1.6, 1.6),
        (34, 3.6, 34, 1.6, 34, 0.3, 12.3, 34, 0.05, 10.4, 1.6, 1.6),
        (42, 3.6, 42, 1.6, 42, 0.3, 12.2, 42, 0.05, 10.4, 1.6, 1.6),
        (46.7, 3.6, 46.4, 1.6, 46.2, 0.3, 12.1, 46.0, 0.05, 10.4, 1.6, 1.6),
    ]
    face, rims, cuts = front(
        COVER, lambda y: -COVER_INNER(y), lambda y: -COVER_OUTER(y), strung(top_), strung(low), flip=-1,
        across=few(m, 40, 12), rows=(7, 24, 6) if m.hero else (3, 7, 2), steps=few(m, 6, 2),
    )
    m.mesh([net(*face), *(net(*r) for r in rims)], "cover")
    back = rims[0][0][:, -1]
    if back[0, 0] < back[-1, 0]:
        back = back[::-1]
    back = np.concatenate([back, [(-46.05, 58.75, 8.0), (-46.12, 58.3, 9.15)]])  # and round the corner
    step = np.array([back + [0, -0.02, 0.0], np.column_stack([back[:, 0] + 0.02, [min(ROOF(x)[0], y) - 0.12 for x, y, _ in back], back[:, 2] - 0.05])])
    m.mesh(net(step, np.tile([0.0, 0, -1], (*step.shape[:2], 1))), "seam", shade="point")
    inner, outer = cuts
    m.mesh(wall(*inner, (1, 0, 0), 4.5, 0.35, steps=few(m, 3, 1)), "cover")
    # Its side goes straight back from the outer edge to the gap before the end of the body
    keep = np.concatenate([[True], np.linalg.norm(np.diff(outer[0], axis=0), axis=1) > 0.02])
    p, n = (c[keep] for c in outer)
    out = unit(np.cross(np.gradient(p, axis=0), n))
    out = out if out[:, 0].sum() < 0 else -out
    x, z = GAP(p[:, 1]).T
    deep = np.column_stack([x, np.clip(p[:, 1], 0.9, 58.3), np.minimum(z, p[:, 2] - 0.3)])
    rows, lean = [], []
    for a in np.linspace(0, math.pi / 2, few(m, 4, 1) + 1):
        rows.append(p + 0.45 * (math.sin(a) * out + (math.cos(a) - 1) * n))
        lean.append(math.cos(a) * n + math.sin(a) * out)
    side = unit(np.cross(np.gradient(rows[-1], axis=0), deep - rows[-1]))
    side = np.where(side[:, :1] > 0, -side, side)
    m.mesh(net(np.array([*rows, rows[-1], deep]), np.array([*lean, side, side])), "cover")


def recess(m):
    """The panel behind the sliding cover, with a round hole for the lens."""
    level = PANEL.soft(0.5)
    sheet = sg.box(-27.5, 2.6, 27.5, 56.4).difference(disc2d(HOLE, AXIS, segments=96 if m.hero else 32))
    if m.hero:
        # The pane sits in a groove
        sheet = sheet.difference(PANE.buffer(0.34))
    # Below, the front beside it is less deep than this panel
    sheet = sheet.difference(sg.box(15.5, 0, 30, 8.5))

    def rows(x):
        bend = float(PANEL.upper(x)[0])
        if not m.hero:
            return [2.6, 10.6, 24, bend, 56.4]
        return [2.6, 5, 7.5, 9.6, 10.1, 10.4, 10.8, 11.1, 11.6, 14, 17, 20, 23, 26, 29, 32, 35, 38, 40.4, *(bend + np.array([-1.0, -0.5, -0.2, 0.2, 0.5, 1.0])), 46, 49, 52, 54.4, 56.4]

    m.mesh(tiles(sheet, np.linspace(-27.5, 27.5, few(m, 29, 9)), rows, level), "panel")
    if m.hero:
        for y in (27.05, 25.5):
            m.mesh(drape(sg.box(-3.4, y - 0.09, -1.15, y + 0.09), level, 0.05, reach=0.6, print=False), "seam", shade="point", seen="hero")
    xs = np.linspace(-27.5, 27.5, few(m, 30, 8))
    over, low = [], []
    for x in xs:
        z = lambda y: float(PANEL.z(x, y))
        foot = min(x, 15.5)
        over.append((((x, 56.4, z(56.4)), (x, 58.75, z(58.75)), (x, 58.75, z(58.75) - 2.4)), (1.2,)))
        low.append((((foot, 2.6, float(PANEL.z(foot, 2.6))), (foot, BASE, float(PANEL.z(foot, BASE))), (foot, BASE, 7.5)), (1.4,)))
    for rows, sign in ((over, 1), (low, -1)):
        p, n = band(rows, few(m, 4, 2))
        m.mesh(net(p, sign * n), "panel")


# -- Windows ---------------------------------------------------------------

FLASH = soften([(-17.75, 55.95), (0.25, 55.9), (1.5, 50.9), (-18.75, 50.8), (-19.1, 51.5)], 0.35)
PANE = soften(
    [(-17.6, 56.2), (2.3, 56.35), (2.7, 55.4), (5.4, 50.5), (8.8, 45.0), (11.7, 43.3), (12.2, 42.6), (11.8, 41.7), (10.7, 41.35), (8, 41.0), (4.6, 39.7), (1.6, 37.55), (0.2, 36.65), (-1.5, 36.35)]
    + [(-4.7, 36.35), (-6.4, 36.75), (-7.6, 37.3), (-10.4, 39.8), (-14.7, 43.4), (-18.7, 46.7), (-19.15, 48), (-19.15, 51.3), (-18.2, 55.2)],
    0.4,
)
SPOT = soften([(8.05, 44.2), (9.05, 44.6), (10.9, 43.35), (11.2, 42.15), (10.6, 41.75), (9.05, 41.7), (8.05, 42.5)], 0.25)
LAMP, BEAD = (-15.45, 48.6), (1.05, 41.95)


def windows(m):
    level = lambda x, y: GLOSS(x, y) + 0.12
    fine = 1.5 if m.hero else 6.0
    m.mesh(drape(PANE.buffer(0.8 if m.hero else 0.32).difference(PANE.buffer(-0.3)), GLOSS, -0.4 if m.hero else 0.03, fine, print=False), "seam", shade="point")

    def rows(x):
        bend = float(PANEL.upper(x)[0])
        if not m.hero:
            return [36, bend - 2, bend, bend + 2, 57]
        return [36, 37, 38, 39, *(bend + np.array([-3, -2.2, -1.6, -1.1, -0.7, -0.35, 0, 0.35, 0.7, 1.1, 1.6, 2.2, 3, 4])), 48.6, 50.3, 52, 53.8, 55.4, 57]

    m.mesh(tiles(PANE.difference(FLASH), np.linspace(-19.4, 12.4, few(m, 33, 9)), rows, level), "gloss")
    if m.hero:
        # The edge of the pane catches the light
        m.mesh(drape(PANE.difference(PANE.buffer(-0.13)), level, 0.02, print=False), "grey", shade="point", seen="hero")
        m.mesh(drape(PANE.buffer(0.42).difference(PANE.buffer(0.34)), PANEL.soft(0.5), 0.02, print=False), "grey", shade="point", seen="hero")

    # Flash: a clear cover with fine ribs over a bright trough
    lay = lambda shape, lift, zone, **o: m.mesh(drape(shape, level, lift, fine, print=False), zone, shade="point", **o)
    lay(FLASH.difference(FLASH.buffer(-0.2)), 0.05, "clear")
    bright = FLASH.buffer(-0.1, 6)
    v, _, f = flat(bright, print=False)
    v, f = _divide(v, f, 0.4 if m.hero else 1.5)
    # A trough behind ribbed plastic: curved from top to bottom, and closed by a slanted wall at either end
    ease = lambda t: np.clip(t, 0, 1) * (2 - np.clip(t, 0, 1))

    def trough(x, y):
        deep = 1 - np.clip((y - 53.35) / 2.6, -1, 1) ** 2
        return level(x, y) - 0.04 - 1.7 * deep * ease((x + 17.6 + 0.2 * (55.9 - y)) / 2.2) * ease((0.35 + 0.25 * (55.9 - y) - x) / 1.6)

    x, y = v[:, 0], v[:, 1]
    dx, dy = (trough(x + 0.05, y) - trough(x - 0.05, y)) / 0.1, (trough(x, y + 0.05) - trough(x, y - 0.05)) / 0.1
    m.mesh(_outward(np.column_stack([x, y, trough(x, y)]), unit(np.column_stack([-dx, -dy, np.ones(len(v))])), f), "flash", shade="point")
    if m.hero:
        # The tube across the middle and the holder at its end
        m.turn([(0, -0.3), (0.42, -0.3), (0.42, 14.2), (0, 14.2)], "clear", at=(-15.2, 53.5, float(level(-8, 53.5)) - 0.95), axis="x", bevel=0, marks=0, segments=14, shade="point", seen="hero")
        lay(sg.Polygon([(-15.9, 54.1), (-15.1, 54.0), (-15.1, 53.0), (-16.0, 52.9)]), -0.3, "shade", seen="hero")
        # The ribs of the cover
        thin = [sg.box(x - 0.035, 51.2, x + 0.035, 55.5) for x in np.arange(-16.4, 0.5, 0.5)]
        lay(shapely.unary_union(thin).intersection(bright), 0.03, "rib", seen="hero")

    # The lamp against red eyes, and the two eyes of the autofocus
    lay(disc2d(1.05, LAMP, segments=40 if m.hero else 16), 0.04, "red")
    if m.hero:
        # A red cap over a small bulb, brighter towards the middle
        lay(disc2d(0.82, (LAMP[0] + 0.08, LAMP[1]), segments=32), 0.05, "glow", seen="hero")
        lay(disc2d(0.42, (LAMP[0] + 0.22, LAMP[1] + 0.12), segments=24), 0.06, "inkred", seen="hero")
    lay(SPOT, 0.03, "spot")
    z = float(level(*BEAD))
    dome = [(1.78, 0.0), (1.74, 0.1), (1.6, 0.22), (1.3, 0.36), (0.9, 0.47), (0.45, 0.53), (0, 0.55)]
    m.turn(dome, "bead", at=(*BEAD, z), bevel=0.0, marks=0, shade="point")
    lay(ring2d(sg.Point(BEAD).buffer(1.85, 24), 0.16), 0.03, "seam")
    if m.hero:
        # What stands behind it: a dark wall in the upper right corner and the cell itself
        cap = lambda x, y: z + 0.56 - 0.17 * ((x - BEAD[0]) ** 2 + (y - BEAD[1]) ** 2)
        wedge = sg.Point(BEAD).buffer(1.55, 24).intersection(sg.Polygon([(0.75, 42.4), (0.85, 44.2), (3.0, 44.2), (3.0, 41.3), (2.3, 42.0), (1.5, 42.5)]))
        m.mesh(drape(wedge, cap, 0.03, reach=0.5, print=False), "dark", shade="point")
        m.mesh(drape(sg.box(0.55, 41.05, 1.25, 41.75), cap, 0.03, reach=0.4, print=False), "dark", shade="point")


# -- Lens ------------------------------------------------------------------

AXIS = (12.2, 27.2, 14.6)
HOLE = 13.3


def lens(m):
    m.turn([(13.65, -8), (13.65, -1.5), (13.3, -1.1), (12.95, -1.25), (12.75, -0.6), (12.35, 0.1), (11.75, 0.15), (11.45, -0.05), (11.4, -0.3)], "barrel", at=AXIS, bevel=0.1, marks=0)
    m.mesh(place(flat(disc2d(11.42, inner=8.5, segments=96 if m.hero else 32), print=False), at=(*AXIS[:2], AXIS[2] - 0.1)), "white")
    steps = [(8.55, 0.0), (8.4, -0.05), (7.95, -1.25), (7.75, -1.3), (7.2, -2.45), (7.0, -2.5), (6.45, -3.55), (6.3, -3.6)]
    m.turn([(8.6, -0.6), *steps], "funnel", at=AXIS, bevel=0.04, marks=0)
    m.lens(Glass(at=(*AXIS[:2], AXIS[2] - 4.4), radius=9.2, bulge=1.2, depth=3.9, iris=6.8, coats=("#28161a", "#25111d", "#7a726a"), strength=3.0))

    if not m.hero:
        return
    at = lambda angle: {"at_angle": angle}
    words = fit(lettering("OLYMPUS LENS 35mm 1:2.8", 1.35, "Archivo", wght=500, wdth=112, spacing=0.22), -12.9, 12.9, 0.05, 1.47)
    first = words.intersection(sg.box(-20, -1, -3.4, 3))
    middle = (168 + 10) / 2
    for shape, zone in ((first, "inkmakerlens"), (words.difference(first), "inklens")):
        m.mesh(place(ring_text(shape, 9.3, 0.0, **at(middle)), at=(*AXIS[:2], AXIS[2] - 0.1)), zone, shade="point")
    words = fit(lettering("LARGE APERTURE LENS", 1.35, "Archivo", wght=500, wdth=112, spacing=0.26), -11.6, 11.6, -1.47, -0.05)
    m.mesh(place(ring_text(words, 9.2, 0.0, outward=False, **at((207 + 332) / 2)), at=(*AXIS[:2], AXIS[2] - 0.1)), "inklens", shade="point")


# -- Top -------------------------------------------------------------------

# Along the top cover: x, then y and z of its front edge, of its shoulder and of its rear edge
ROOF = along(
    [
        (-51.0, 58.2, 7.2, 57.0, -1.0, 56.05, -8.95),
        (-44, 58.3, 6.6, 57.05, -1.0, 56.0, -9.0),
        (-26, 58.4, 6.0, 57.05, -1.2, 56.0, -9.25),
        (-14, 58.4, 5.0, 57.0, -2.4, 55.95, -9.5),
        (-10.8, 58.5, 4.8, 56.65, -6.2, 55.7, -9.8),
        (-7, 58.6, 4.5, 56.55, -8.6, 53.5, -12.1),
        (-3, 58.7, 4.3, 56.65, -9.2, 50.0, -14.3),
        (1.7, 59.3, 4.3, 56.72, -9.35, 47.6, -14.8),
        (7.4, 59.3, 3.4, 56.75, -9.4, 46.8, -14.8),
        (13, 59.25, 2.4, 56.8, -9.45, 46.7, -14.7),
        (18.6, 59.2, 1.2, 56.82, -9.48, 46.8, -14.6),
        (22.5, 59.13, 0.4, 56.85, -9.48, 47.6, -14.5),
        (28.7, 58.95, -0.9, 56.88, -9.52, 48.05, -14.5),
        (33.1, 58.75, -1.8, 56.9, -9.55, 47.9, -14.4),
        (37.1, 58.45, -3.0, 56.9, -9.62, 47.75, -14.2),
        (40.8, 58.0, -4.3, 56.8, -9.74, 47.7, -13.8),
        (44.2, 57.45, -5.4, 56.45, -9.85, 47.6, -13.2),
        (47.4, 56.7, -6.45, 55.6, -9.85, 47.45, -12.2),
        (49.6, 55.6, -7.1, 54.3, -9.7, 47.5, -11.45),
        (51.1, 54.15, -7.4, 52.7, -9.3, 47.55, -10.7),
        (52.4, 52.1, -7.45, 50.7, -8.7, 47.6, -9.55),
        (53.05, 50.0, -7.3, 49.0, -7.95, 47.6, -8.4),
        (53.4, 47.62, -7.05, 47.6, -7.1, 47.55, -7.15),
    ]
)
HUMP = (-2.2, 3.9, 17.6, 23.3)  # the finder stands out of the roof: where its flanks begin and end
EYE = (5.6, 16.3, 47.35, 54.0)


def roof(x):
    """A line over the top cover from the front to the rear, at x."""
    y0, z0, y1, z1, y2, z2 = ROOF(float(x))
    a, b, c, d = HUMP
    out = min(max(min((x - a) / (b - a), (d - x) / (d - c)), 0.0), 1.0)
    inside = np.array([mix(y1, y2, 0.55), mix(z1, z2, 0.55)])
    ridge = mix(inside, np.array([55.75, -14.35]), out)
    foot = mix(np.array([y2, z2]), np.array([y2, -14.75]), out)
    return [(x, y0, z0), (x, y1, z1), (x, *ridge), (x, *foot)], (mix(1.3, 5.0, min(max((float(x) - 30) / 16, 0), 1)), mix(6.0, 0.45, out))


def deck(x, z):
    """How high the top cover is at some place."""
    p, _ = rounded_path(*roof(x), 5)
    return float(np.interp(-z, -p[:, 2], p[:, 1]))


def top(m):
    xs = [*np.linspace(TURN, -14, few(m, 11, 4)), *np.linspace(-12.5, -3, few(m, 8, 3))]
    a, b, c, d = HUMP
    xs += [a, b, *np.linspace(b, c, few(m, 7, 2))[1:-1], c, d, *np.linspace(24, 47, few(m, 14, 5)), *np.linspace(48.2, 53.4, few(m, 11, 4))]
    xs = sorted(set(round(float(x), 4) for x in xs))
    groups, start = [], 0
    for k, x in enumerate(xs):  # hard edges on either side of the finder
        if x in HUMP:
            groups.append(xs[start : k + 1])
            start = k
    groups.append(xs[start:])
    front_edge, rear_edge = [], []
    for g in groups:
        p, n = band([roof(x) for x in g], few(m, 5, 2))
        n = np.where((n @ np.array([0.02, 1.0, -0.6]))[..., None] < 0, -n, n)
        m.mesh(net(p, n), "top")
        front_edge.append((p[:, 0], n[:, 0]))
        rear_edge.append((p[:, -1], n[:, -1]))
    p, n = (np.concatenate([r[i] for r in rear_edge]) for i in (0, 1))
    keep = np.concatenate([[True], np.linalg.norm(np.diff(p, axis=0), axis=1) > 0.02])
    seam(m, p[keep], unit(n[keep] + [0, 0.4, -0.6]), 0.55, lift=0.05)
    # The step behind the windows
    step = np.linspace(-26.5, 1.7, 12)
    line = np.array([(x, 58.62, mix(6.0, 4.35, (x + 26.5) / 28.2)) for x in step])
    seam(m, line, (0, 1, 0.3), 0.55, lift=0.12)

    # Eyepiece
    x0, x1, y0, y1 = EYE
    mouth = soften([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.75)
    lay = lambda shape, lift, zone, **o: m.mesh(on_back(shape, lift, -14.72, print=False), zone, shade="point", **o)
    lay(mouth.buffer(0.25), 0.02, "seam")
    lay(mouth, 0.05, "gloss")
    # The picture in it: seen from behind, a dark wall on the left and the bright field beside it
    lay(sg.box(x0 + 0.4, y0 + 0.75, x1 - 1.1, y1 - 0.45), 0.08, "eyeside")
    lay(soften([(x0 + 0.4, y0 + 0.95), (x1 - 3.7, y0 + 0.95), (x1 - 3.7, y1 - 0.5), (x0 + 0.4, y1 - 0.5)], 0.4), 0.11, "eye")
    if m.hero:
        lay(line2d([(x1 - 1.6, y1 - 1.2), (x1 - 1.75, y0 + 2.6)], 0.16), 0.12, "clear", seen="hero")
        lay(line2d([(x1 - 1.0, y0 + 0.62), (x0 + 0.5, y0 + 0.62)], 0.12), 0.12, "clear", seen="hero")
        lay(sg.box(x0 + 0.5, y0 + 2.3, x1 - 4.0, y0 + 2.48), 0.13, "eyeside", seen="hero")
    button(m)


def button(m):
    """The release: a bright oval, gently domed."""
    (cx, cz), a, b, turn_ = (-34.3, -1.15), 11.05, 3.95, math.radians(3.6)
    base = deck(cx, cz)
    rings = [(1.0, -1.2), (1.0, 0.18), (0.992, 0.34), (0.97, 0.45), (0.93, 0.6), (0.8, 1.02), (0.6, 1.46), (0.35, 1.78), (0.0, 1.9)]
    t = np.linspace(0, 2 * math.pi, 97 if m.hero else 25)
    lay = lambda u, w: (cx + u * math.cos(turn_) + w * math.sin(turn_), cz - u * math.sin(turn_) * -1 + w * math.cos(turn_))
    rows = []
    for r, h in rings:
        # The rim follows the slope of the deck
        u, w = (a - (1 - r) * b * 1.0) * np.cos(t) if r > 0.9 else a * r * np.cos(t), b * r * np.sin(t)
        x, z = lay(u, w)
        rows.append(np.stack([x, base + h + (z - cz) * 0.14, z], -1))
    p = np.array(rows)
    n = np.zeros_like(p)
    along_, down = np.gradient(p, axis=1), np.gradient(p, axis=0)
    along_[:, 0] = along_[:, -1] = p[:, 1] - p[:, -2]
    n = unit(np.cross(along_, down))
    n = np.where(n[..., 1:2] < 0, -n, n)
    n[-1] = (0, 1, 0)
    m.mesh(net(p, n), "button", shade="point")
    # The gap round it
    ring = np.array([[(*lay((a + g) * math.cos(q), (b + g) * math.sin(q)),) for q in t] for g in (-0.1, 0.32)])
    lift = np.array([[(x, base + (z - cz) * 0.14 + 0.05, z) for x, z in r] for r in ring])
    m.mesh(net(lift, np.tile([0.0, 1, 0], (*lift.shape[:2], 1))), "seam", shade="point")


# -- Door ------------------------------------------------------------------


def door_stations():
    """
    The back, station by station from the end with the latch to the hinge: the seam of the top,
    the upper corner, the lower corner, the seam of the base, and the two radii.
    """
    seams = [(54.2, 47.55, -7.05), (53.75, 47.6, -8.5), (52.9, 47.6, -9.8), (51.2, 47.5, -11.1), (48.4, 47.45, -12.0), (45.8, 47.6, -12.9), (43, 47.65, -13.5)]
    feet = [(47.0, -7.7), (47.0, -7.95), (46.9, -8.15), (46.5, -8.35), (45.8, -8.5), (44.3, -8.75), (42.3, -9.05)]
    out = []

    def station(s, x, y, z, lower, foot_x, foot_z, upper, r, shift=0.0, high=None, low=0.0):
        """The lower corner turns in two bends: high and low are where the slope between them begins and ends."""
        out.append((*s, x, y, z, lower[0], BASE + (0.586 * r if high is None else high), lower[1], lower[0] - shift, BASE + low, lower[1] + 0.586 * r, foot_x, BASE, foot_z, upper, r, r))

    for a, s, (fx, fz) in zip((0, 14, 28, 42, 57, 73, 90), seams, feet):
        # The end is a little fuller than an ellipse is slim
        c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
        x, z = 44.8 + 9.4 * c ** (2 / 1.65), -7.0 - 10.7 * d ** (2 / 1.65)
        t = (a / 90) ** 1.5
        station(s, x, 47.9, z, (x, z), fx, fz, 3, mix(9, 6, t), 3.7 * c, mix(10.1, 3.5, t), mix(1.55, 0, t))
        out[-1] = (*out[-1][:11], z + 3.5 * d, *out[-1][12:])
    foot = along([(-46.9, -10.95), (-43, -11.3), (-14.6, -10.8), (11.2, -10.4), (40, -9.35)])
    # x, seam (y, z), upper corner (y, z), depth of the lower corner, radii
    rows = [
        (40, 47.72, -13.9, 47.9, BACK, BACK, 3, 6),
        (36, 47.8, -14.25, 48.0, BACK, BACK, 3, 6),
        (31, 48.0, -14.45, 48.2, BACK, BACK, 3, 6),
        (26, 48.0, -14.5, 48.2, BACK, BACK, 3, 6),
        (22.5, 47.6, -14.5, 47.8, BACK, BACK, 3, 6),
        (18.6, 46.8, -14.6, 47.0, BACK, BACK, 3, 6),
        (13, 46.7, -14.7, 46.9, BACK, BACK, 3, 6),
        (7.4, 46.8, -14.8, 47.0, BACK, BACK, 3, 6),
        (1.7, 47.6, -14.8, 47.3, BACK, BACK, 3.4, 6),
        (-3, 50.0, -14.3, 48.0, BACK, BACK, 5, 6),
        (-7, 53.5, -12.1, 45.6, BACK, BACK, 8, 6),
        (-10.8, 55.7, -9.8, 43.2, BACK, BACK, 11, 6),
        (-14, 55.95, -9.5, 42.6, BACK, BACK, 12, 6),
        (-20, 56.0, -9.35, 42.3, BACK, BACK, 12, 6),
        (-26, 56.0, -9.25, 42.6, BACK, BACK, 9, 6),
        (-29, 56.0, -9.2, 43.2, -18.1, BACK, 5, 6),
        (-32.5, 56.0, -9.15, 44.2, -19.6, -17.9, 2.4, 6),
        (-36, 56.0, -9.1, 45.1, -20.5, -19.7, 1.6, 6),
        (-39, 56.0, -9.05, 45.8, -20.4, -21.5, 1.5, 6),
        (-42, 56.0, -9.0, 46.7, -19.2, -21.5, 1.6, 6),
        (-45.3, 56.0, -9.0, 48.2, -16.7, -20.0, 1.8, 6),
        (-48.2, 56.0, -8.95, 51.2, -13.5, -17.6, 1.8, 6),
    ]
    for x, y0, z0, y1, z1, z2, r0, r1 in rows:
        station((x, y0, z0), x, y1, z1, (x, z2), x, float(foot(x)), r0, r1)
    station((-49.8, 56.1, -8.9), -50.1, 54.2, -10.8, (-50.2, -15.2), -48.0, -10.9, 1.4, 5)
    station((-51.1, 54.8, -8.85), -51.5, 52.9, -9.9, (-52.0, -12.2), -49.8, -10.5, 1.0, 3)
    station((-52.3, 51.5, -8.8), -52.5, 50.0, -9.0, (-52.7, -9.6), -50.6, -9.7, 0.6, 1.2)
    return out


def door(m):
    keys = door_stations()
    way = strung(keys, 15)
    u = np.linspace(0, 1, few(m, 110, 34))
    p, n = band([((r[0:3], r[3:6], r[6:9], r[9:12], r[12:15]), r[15:18]) for r in way(u)], few(m, 5, 2), ends=0.95)
    p, n = bowed(p), -n
    skin = net(p, n)
    m.mesh(skin, "door")
    seam(m, p[:, -1], n[:, -1], 0.4)
    # The end with the latch
    flank = lambda y, z: cast(skin, np.column_stack([np.full(len(y), 54.5), y, z]), np.tile([1.0, 0, 0], (len(y), 1)))

    def on_flank(shape, lift, zone, **o):
        v, _, f = flat(shape, print=False)
        v, f = _divide(v, f, 1.0 if m.hero else 4.0)
        at, n = flank(v[:, 1], v[:, 0])
        m.mesh(_outward(at + n * lift, n, f), zone, shade="point", **o)

    on_flank(soften([(-11.4, 27.9), (-7.1, 28.7), (-7.1, 17.6), (-10.5, 17.4), (-12.2, 19.0), (-12.5, 24.8)], 0.5), 0.05, "seam")
    if m.hero:
        on_flank(soften([(-9.3, 22.6), (-12.3, 24.4), (-12.1, 20.8), (-10.2, 20.0)], 0.4), 0.1, "door", seen="hero")
        x = float(flank(np.array([26.0]), np.array([-8.6]))[0][0, 0])
        latch = block(x - 0.8, x + 0.3, 24.4, 27.2, -9.9, -8.0)
        m.add(soft(latch, latch.edges(), 0.25), "hinge", seen="hero")
    m.add(block(49.0, 52.2, 45.5, 48.4, -9.0, -6.6), "dark")
    back_panel(m)


def back_panel(m):
    top_line = [(30.6, 32.3), (30.0, 33.35), (24, 33.75), (18.9, 33.8), (12, 33.6), (6.0, 33.2), (-0.5, 33.15), (-10.15, 33.85), (-19.2, 35.15), (-25.0, 36.25)]
    low_line = [(-25.8, 35.4), (-26.6, 27.5), (-27.5, 20.0), (-26.7, 18.8), (-21.8, 18.6), (-6.9, 19.45), (4.2, 20.75), (12.5, 21.3), (18.9, 21.5), (28.0, 21.1), (29.3, 21.8), (30.0, 26.2)]
    edge = sg.Polygon(top_line + low_line).buffer(-0.35, 6).buffer(0.35, 6)
    lay = lambda shape, zone, lift=0.03, **o: m.mesh(on_back(shape, lift, print=False), zone, shade="point", **o)
    lay(ring2d(edge, 0.2), "seam")
    lay(line2d([(6.0, 33.2), (5.1, 28), (4.2, 20.75)], 0.12), "seam", 0.035, seen="hero")
    film = sg.Polygon([(-19.3, 34.9), (-24.6, 35.85), (-25.4, 35.2), (-26.2, 27.5), (-27.1, 20.1), (-26.5, 19.2), (-21.5, 19.0), (-20.6, 27)])
    lay(film, "under", 0.035)
    lay(ring2d(film, 0.18), "seam", 0.05)
    # Display
    lay(sg.box(7.0, 23.95, 27.8, 32.5), "gloss", 0.035)
    lay(sg.box(7.45, 24.35, 27.4, 32.1), "lcd", 0.06)
    # Buttons
    for x in (23.4, 11.35):
        oval = shapely.affinity.scale(sg.Point(x, 18.75).buffer(1, 24), 4.15, 1.2)
        lay(oval, "hinge", 0.04)
        lay(ring2d(oval, 0.2), "seam", 0.05)
    lay(disc2d(1.15, (-0.8, 18.0)), "hollow", 0.04)
    lay(ring2d(sg.Point(-0.8, 18.0).buffer(1.15, 16), 0.14), "seam", 0.05, seen="hero")


# -- The end with the hinge ------------------------------------------------

# Down the end over the batteries: the height, x and z of its front edge, and how far it reaches out
END = along(
    [
        (48.0, -47.1, 9.1, -54.3),
        (45.0, -47.5, 9.6, -54.9),
        (41.0, -48.0, 10.3, -55.2),
        (35.0, -48.55, 11.1, -55.25),
        (27.0, -48.85, 11.8, -55.1),
        (20.0, -49.2, 12.7, -54.8),
        (14.0, -49.1, 13.2, -54.4),
        (9.0, -48.7, 13.3, -54.0),
        (6.0, -48.3, 13.1, -53.6),
        (4.0, -48.0, 12.8, -53.2),
        (2.4, -47.6, 12.3, -52.7),
        (1.2, -47.3, 11.8, -51.9),
        (0.6, -47.1, 11.4, -51.0),
        (0.35, -47.0, 11.2, -49.9),
    ]
)
# Where the side of the cover ends, by height
GAP = along([(59.4, -46.1, 9.2), (54, -46.7, 10.5), (48, -47.5, 11.2), (42.6, -48.3, 11.9), (37, -48.8, 12.3), (31.6, -49.1, 12.9), (26, -49.3, 13.4), (20.8, -49.4, 14.0), (15.6, -49.3, 14.6), (10.4, -48.9, 14.8), (5, -48.2, 14.5), (1, -47.4, 13.0)])
TURN = -42.0  # where the top begins to belong to the end


def end_row(y):
    x0, z0, x = END(float(y))
    return (x0, y, z0, x + 0.28, y, 9.9, x, y, -0.7, x + 0.02, y, -5.7, 6, 8)


def end_path(y, steps=5):
    r = np.array(end_row(y))
    return rounded_path(r[:12].reshape(4, 3), r[12:], steps)


def end_at(y, z):
    p, _ = end_path(y)
    return float(np.interp(-z, -p[:, 2], p[:, 0]))


def end_stations():
    """From the top cover round the corner and down to the base."""
    out = []
    for x in (TURN, -45.0, -47.5, -49.3):
        line, radii = roof(x)
        out.append([*np.array(line).ravel(), *radii])
    out[1][:3] = (-45.0, 58.32, 6.8)
    out[2][:3] = (-45.8, 58.3, 7.1)
    out[3][:3] = (-46.0, 58.2, 7.4)
    return out + [
        [-46.1, 58.0, 7.5, -50.75, 57.15, 3.0, -51.2, 56.5, -4.5, -49.8, 56.05, -8.95, 2, 3],
        [-46.2, 57.5, 7.7, -51.25, 56.5, 4.5, -51.6, 55.9, -4.0, -50.35, 55.65, -8.9, 3, 4],
        [-46.5, 55.4, 8.1, -52.1, 54.4, 6.6, -52.3, 54.0, -3.0, -51.2, 54.0, -8.85, 5, 6],
        [-46.9, 51.8, 8.7, -53.3, 51.0, 8.8, -53.5, 50.8, -1.8, -52.7, 50.6, -8.4, 6, 7],
        [-47.1, 49.4, 9.0, -54.1, 49.0, 9.3, -54.2, 48.9, -1.2, -53.35, 48.5, -8.3, 6, 7],
        *(list(end_row(y)) for y in (47.0, 44, 40, 35, 30, 25, 20, 16, 12, 9, 7, 5.5, 4.2, 3.2, 2.4, 1.7, 1.2, 0.85, 0.6, 0.45, 0.35)),
    ]


def hinge_end(m):
    way = strung(end_stations(), 12)
    keys = np.concatenate([np.linspace(0, 1, 160)])
    rows = way(np.linspace(0, 1, 400))
    # As many lines as the bends need
    turn_ = np.concatenate([[0], np.linalg.norm(np.diff(unit(np.gradient(rows[:, 6:9], axis=0)), axis=0), axis=1)])
    size = np.concatenate([[0], np.linalg.norm(np.diff(rows[:, 6:9], axis=0), axis=1)])
    load = np.cumsum(turn_ * 9 + size * 0.35)
    keys = np.interp(np.linspace(0, load[-1], few(m, 56, 16)), load, np.linspace(0, 1, 400))
    p, n = band([((r[0:3], r[3:6], r[6:9], r[9:12]), r[12:14]) for r in way(keys)], few(m, 5, 2))
    n = np.where(((p - np.array([-35.0, 28, 0])) * n).sum(-1, keepdims=True) < 0, -n, n)
    sheet = net(p, n)
    m.mesh(sheet, "end")
    # A dark channel between the cover and the end
    rows = []
    for y in np.linspace(58.2, 0.9, few(m, 24, 8)):
        (x0, z0), (x1, z1) = GAP(y), END(y)[:2] if y < 48 else np.array([np.interp(y, [48, 51.8, 55.4, 58.2], [-47.1, -46.9, -46.5, -46.0]), np.interp(y, [48, 51.8, 55.4, 58.2], [9.1, 8.7, 8.1, 7.4])])
        rows.append([(x0 + 0.05, y, z0), (x0 + 2.6, y, z0 - 0.4), (x1 + 2.6, y, z1 - 0.6), (x1 + 0.02, y, z1)])
    p = np.array(rows)
    m.mesh(net(p, np.tile(unit(np.array([-0.9, 0, 0.4])), (*p.shape[:2], 1))), "dark")
    lid = np.array([[p[0, 0], p[0, 3]], [p[0, 1], p[0, 2]]])
    m.mesh(net(lid, np.tile([0.0, 1, 0], (2, 2, 1))), "dark", shade="point")
    # The outline of the battery door
    for line, wide in ((DOOR_LINE, 0.27), (JOINT_LINE, 0.25), (TAB_LINE, 0.3)):
        line = np.array(curve(line, steps=12 if m.hero else 2))
        seam(m, *cast(sheet, line[:, :3], line[:, 3:]), wide, lift=0.07)

    # Hinge
    for y0, y1, r in ((46.7, 43.1, 1.2), (42.95, 35.1, 0.95), (34.95, 30.7, 1.32), (26.2, 19.1, 1.32), (18.95, 6.6, 0.95), (6.45, 2.4, 1.2)):
        m.turn([(r, 0), (r, y0 - y1), (0, y0 - y1)], "hinge", at=(HINGE[0], y1, HINGE[1]), axis="y", bevel=0.12, marks=0)
    m.turn([(1.2, 0), (1.12, 0.5), (0.85, 0.95), (0.45, 1.2), (0, 1.28)], "hinge", at=(HINGE[0], 46.65, HINGE[1]), axis="y", bevel=0, marks=0)
    m.turn([(0.48, 0), (0.48, 6), (0, 6)], "pin", at=(HINGE[0] + 0.4, 25.8, HINGE[1]), axis="y")
    m.turn([(0.7, 0), (0.7, 19.5), (0, 19.5)], "dark", at=(HINGE[0], 2.6, HINGE[1]), axis="y", marks=0)
    m.turn([(0.7, 0), (0.7, 13.5), (0, 13.5)], "dark", at=(HINGE[0], 32.0, HINGE[1]), axis="y", marks=0)
    p = np.array([((-50.8, y, -8.4), (-51.9, y, -6.5), (end_at(max(y, 2), -5.0) + 0.8, y, -4.9), (end_at(max(y, 2), -5.7) + 0.01, y, -5.68)) for y in np.linspace(48.0, 1.5, 14)])
    m.mesh(net(p, np.tile(unit(np.array([-0.5, 0, -0.9])), (*p.shape[:2], 1))), "dark", shade="point")
    for box in ((-52.62, -49, 4.5, 48.4, -9.55, -5.6), (-52.6, -49, 48.4, 50.1, -8.6, -5.3), (-52.0, -49, 50.0, 51.6, -8.8, -5.3), (-52.72, -48, 2.3, 4.6, -9.63, -5.2), (-46.05, -43.4, 56.0, 58.8, 6.95, 9.15), (-50.0, -45, 0.45, 2.3, -10.4, -5.4)):
        m.add(block(*box), "dark")
    # The corner that holds the lowest knuckle: the skin runs on from the end to the back
    last = np.array(door_stations()[-1])
    back, _ = rounded_path(last[:15].reshape(5, 3), last[15:], 8, 0.95)
    ys = np.array([2.36, 2.1, 1.8, 1.5, 1.2, 0.95, 0.75, 0.55, 0.42, BASE + 0.01])
    back = back[::-1][np.argmax(back[::-1][:, 1] > BASE + 1e-3) - 1 :]
    side = np.array([[(end_at(y, -5.7), y, -5.7), (float(np.interp(y, back[:, 1], back[:, 0])), y, float(np.interp(y, back[:, 1], back[:, 2])))] for y in ys])
    out = unit(np.cross(np.gradient(side, axis=0), side[:, 1:] - side[:, :1]))
    out = np.where((out * (-1, -0.5, 0)).sum(-1, keepdims=True) < 0, -out, out)
    m.mesh(net(side, out), "end")
    rim = np.array([side[-1, 0], side[-1, 1], *((x, BASE + 0.01, z) for x, z in ((-49.8, -10.5), (-48, -10.9), (-45, -11.15)))])
    foot = np.array([rim, np.tile([(-45.0, BASE + 0.01, -5.0)], (len(rim), 1))])
    m.mesh(net(foot, np.tile([0.0, -1, 0], (2, len(rim), 1))), "under", shade="point")
    lid = np.array([side[0], [(-47.0, 2.36, -5.7), (-47.0, 2.36, side[0, 1, 2])]])
    m.mesh(net(lid, np.tile([0.0, 1, 0], (2, 2, 1))), "dark", shade="point")


# Lines on this end, as points and the way each one faces: the front of the battery door, its upper edge, and where it goes under the base
DOOR_LINE = [
    (-48.0, 54.5, 7.9, -0.25, 0.3, 0.92),
    (-48.09, 51.48, 8.76, 0.0, 0.18, 0.98),
    (-48.52, 46.35, 9.46, 0.05, 0.12, 0.99),
    (-49.1, 39.01, 10.47, -0.1, 0.13, 0.99),
    (-49.36, 32.64, 11.14, -0.22, 0.09, 0.97),
    (-49.52, 28.55, 11.45, -0.28, 0.09, 0.96),
    (-49.74, 24.37, 11.82, -0.36, 0.11, 0.93),
    (-49.96, 18.45, 12.39, -0.49, 0.07, 0.87),
    (-49.89, 15.14, 12.63, -0.54, 0.03, 0.84),
    (-49.8, 11.09, 12.69, -0.56, -0.04, 0.83),
    (-49.53, 7.55, 12.56, -0.55, -0.11, 0.83),
    (-49.54, 5.74, 12.28, -0.53, -0.15, 0.84),
    (-49.91, 4.62, 11.82, -0.51, -0.18, 0.84),
    (-50.78, 3.46, 10.98, -0.55, -0.22, 0.81),
    (-51.28, 2.76, 10.33, -0.67, -0.29, 0.68),
    (-51.32, 1.62, 9.64, -0.69, -0.51, 0.5),
    (-50.67, 0.64, 8.94, -0.34, -0.93, 0.14),
    (-49.95, 0.37, 8.75, -0.05, -1, 0.05),
]
JOINT_LINE = [
    (-48.0, 54.5, 7.9, -0.25, 0.3, 0.92),
    (-48.7, 54.2, 7.9, -0.26, 0.33, 0.9),
    (-50.2, 51.6, 8.8, -0.2, 0.25, 0.94),
    (-51.84, 48.27, 9.28, -0.28, 0.21, 0.94),
    (-53.1, 46.6, 8.9, -0.6, 0.16, 0.78),
    (-54.1, 45.8, 7.8, -0.85, 0.15, 0.5),
    (-54.6, 45.6, 6.0, -0.97, 0.15, 0.1),
    (-54.6, 45.8, 3.0, -0.98, 0.15, 0.03),
    (-54.6, 46.2, 0.0, -0.98, 0.15, 0.03),
    (-54.6, 46.4, -3.0, -0.98, 0.15, 0.02),
    (-54.6, 46.4, -6.0, -0.98, 0.15, 0.0),
]
TAB_LINE = [(-50.0, 0.37, -3.5, -0.1, -1, 0), (-50.64, 0.5, -3.55, -0.24, -0.97, 0), (-51.7, 0.93, -3.2, -0.72, -0.7, 0), (-52.31, 1.6, -3.0, -0.76, -0.64, 0), (-52.8, 2.5, -2.95, -0.92, -0.35, 0), (-53.2, 4.0, -3.4, -0.98, -0.2, 0), (-53.4, 5.0, -4.6, -0.98, -0.18, 0), (-53.5, 5.4, -6.1, -0.98, -0.15, 0)]
HINGE = (-53.15, -7.35)


# -- Base ------------------------------------------------------------------

SERIAL = "3604715"
PLATE = sg.Polygon(
    [tuple(q) for q in end_path(BASE)[0][::-1, [0, 2]]]
    + [(-16.4, 10.4), (-16.4, 9.6), (13.2, 9.0), (13.2, 6.9), (16, 6.5), (22, 5.9), (28.3, 5.25), (34.5, 4.2), (40, 2.8), (42.6, 1.3), (44.8, -0.4), (46.0, -1.7), (46.7, -3.0), (47.0, -5.5), (47.0, -7.95), (46.5, -8.35), (44.3, -8.75), (42.3, -9.05)]
    + [(40, -9.35), (11.2, -10.4), (-14.6, -10.8), (-43, -11.3), (-46.9, -10.95), (-48.2, -10.9), (-49.8, -10.5), (-50.4, -9.7)]
).difference(sg.Point(-38.7, 3.5).buffer(3.32, 24))


def underneath(m):
    m.mesh(on_base(PLATE, 0.0, print=False), "under")
    # Whatever is open at its rim is dark inside
    m.mesh(on_base(sg.Polygon([(-50.9, 9.0), (-46.5, 12.0), (-17, 12.0), (-15.5, 9.9), (13.0, 9.1), (13.6, 7.5), (16, 7.1), (22, 6.3), (28, 5.6), (34, 4.5), (40, 3.1), (44, 0.1), (46.5, -7.6), (40, -10.2), (-46, -12.2), (-51.4, -9.6)]), -0.75, print=False), "dark", shade="point")
    lay = lambda shape, zone, lift=0.03, **o: m.mesh(on_base(shape, lift, print=False), zone, shade="point", **o)
    lay(line2d([(47.0, -7.6), (47.0, -5.5), (46.7, -3.0), (46.0, -1.7), (44.8, -0.4), (42.6, 1.3), (40, 2.8), (34.5, 4.2), (28.3, 5.25), (22, 5.9), (16, 6.5), (6, 7.1), (-11, 8.2), (-28.6, 8.7), (-45.4, 9.0)], 0.16), "seam")
    # Tripod socket
    m.turn([(3.35, 0), (3.35, 0.05), (3.1, 0.05), (2.9, -0.6), (2.9, -6), (0, -6)], "dark", at=(-38.7, BASE, 3.5), axis="-y", bevel=0.05, marks=0)
    if m.hero:
        for k in range(5):
            m.mesh(place(torus(2.86, 0.24, 40, 6), at=(-38.7, BASE + 0.55 + k * 0.9, 3.5), axis="-y"), "grey", shade="point")
    # The release of the battery door
    lay(line2d(curve([(-49.95, 8.75), (-49.2, 8.45), (-47.44, 8.05), (-44.7, 7.45), (-43.65, 6.95), (-43.3, 6.0), (-43.25, 3.4), (-43.4, -1.6), (-43.6, -2.7), (-44.3, -3.25), (-47.0, -3.65), (-49.95, -3.5)]), 0.36), "seam")
    if m.hero:
        ribs_ = shapely.unary_union([sg.box(x - 0.17, -3.1, x + 0.17, 6.9) for x in np.arange(-48.8, -43.6, 0.72)])
        word = shapely.affinity.translate(shapely.affinity.rotate(lettering("OPEN", 1.75, "Archivo", wght=620, wdth=96), 90, origin=(0, 0)), -46.0, 0.6)
        ribs_ = ribs_.difference(sg.box(-47.1, -2.4, -44.9, 3.6)).union(word)
        m.mesh(place(slab(ribs_, 0.25, edge=0.08, steps=1), at=(0, BASE, 0), matrix=np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])), "under")
    # Lines pressed into the plate
    lay(line2d([(-20.1, 6.7), (-27.4, 6.2), (-40.1, -6.0), (-42.4, -7.0), (-50.0, -6.6)], 0.13), "seam", seen="hero")
    lay(line2d([(-43.0, -11.2), (-43.0, -3.6)], 0.16), "seam", seen="hero")
    for z in (-7.95, -1.0):
        lay(ring2d(sg.Point(40.1, z).buffer(0.95, 16), 0.13), "seam", seen="hero")
    lay(ring2d(sg.box(14.7, -8.15, 33.5, -4.0), 0.16), "seam", seen="hero")


# -- Print -----------------------------------------------------------------


def oval(cx, cy, a, b, k=2.35):
    """Something between an ellipse and a rectangle."""
    t = np.linspace(0, 2 * math.pi, 65)[:-1]
    c, s = np.cos(t), np.sin(t)
    return sg.Polygon(np.column_stack([cx + a * np.sign(c) * np.abs(c) ** (2 / k), cy + b * np.sign(s) * np.abs(s) ** (2 / k)]))


def maker():
    """The maker's name as it is drawn on this camera: wide and heavy."""
    letters = [
        oval(-39.2, 29.4, 2.4, 1.78).difference(oval(-39.12, 29.4, 0.92, 1.05, 2.2)),
        sg.Polygon([(-36.4, 31.2), (-34.95, 31.22), (-34.95, 28.72), (-33.22, 28.75), (-33.2, 28.0), (-36.32, 27.95)]),
        sg.Polygon([(-34.22, 31.25), (-32.6, 31.25), (-32.12, 30.12), (-31.6, 31.25), (-30.3, 31.25), (-31.52, 29.2), (-31.52, 28.02), (-32.86, 28.0), (-32.86, 29.2)]),
        sg.Polygon([(-30.0, 31.27), (-28.3, 31.27), (-27.58, 29.35), (-26.85, 31.27), (-25.36, 31.27), (-25.36, 28.05), (-26.5, 28.05), (-26.5, 29.7), (-27.12, 28.05), (-28.1, 28.05), (-28.73, 29.65), (-28.73, 28.05), (-29.9, 28.05)]),
        sg.Polygon([(-24.95, 31.3), (-22.4, 31.35), *curve([(-22.4, 31.35), (-21.35, 31.05), (-20.9, 30.35), (-21.3, 29.55), (-22.3, 29.25)])[1:], (-23.5, 29.25), (-23.5, 28.1), (-24.85, 28.1)]).difference(sg.Polygon([(-23.5, 30.58), (-22.6, 30.58), (-22.32, 30.3), (-22.55, 30.0), (-23.5, 30.0)])),
        sg.Polygon([(-20.6, 31.4), (-19.2, 31.42), (-19.2, 29.4), *curve([(-19.2, 29.4), (-19.0, 28.9), (-18.58, 28.75), (-18.15, 28.92), (-17.95, 29.45)]), (-17.93, 31.42), (-16.5, 31.45), (-16.5, 29.7), *curve([(-16.5, 29.7), (-16.75, 28.75), (-17.4, 28.2), (-18.6, 28.05), (-19.7, 28.25), (-20.35, 28.8), (-20.57, 29.6)])]),
    ]
    s = [(-12.25, 30.62), (-12.5, 31.12), (-13.2, 31.5), (-14.15, 31.62), (-15.1, 31.48), (-15.82, 31.1), (-16.06, 30.6), (-15.9, 30.1), (-15.35, 29.8), (-14.5, 29.6), (-13.7, 29.42), (-13.45, 29.2), (-13.6, 28.95), (-14.2, 28.82), (-14.68, 28.93), (-14.9, 29.17)]
    s2 = [(-16.15, 29.17), (-15.95, 28.7), (-15.25, 28.28), (-14.15, 28.1), (-13.0, 28.22), (-12.22, 28.62), (-11.96, 29.2), (-12.15, 29.72), (-12.75, 30.0), (-13.7, 30.2), (-14.45, 30.38), (-14.68, 30.6), (-14.5, 30.82), (-14.1, 30.9), (-13.75, 30.82), (-13.58, 30.62)]
    letters.append(sg.Polygon(curve(s, steps=4) + curve(s2, steps=4)))
    return letters


def model():
    """The model's name: a mu written with a pen, its sound in brackets and a two."""
    a = stroke([(-33.05, 26.0, 0.32), (-33.5, 25.35, 0.46), (-34.1, 24.4, 0.46), (-34.45, 23.8, 0.26), (-34.9, 23.1, 0.26), (-35.35, 22.4, 0.46), (-35.6, 22.05, 0.6)])
    b = stroke([(-34.0, 24.3, 0.42), (-34.0, 23.75, 0.38), (-33.6, 23.45, 0.24), (-32.9, 23.5, 0.18), (-32.3, 23.95, 0.16), (-31.8, 24.5, 0.18)])
    c = stroke([(-30.55, 26.0, 0.34), (-31.1, 25.1, 0.48), (-31.65, 24.2, 0.46), (-31.7, 23.65, 0.36), (-31.25, 23.42, 0.22), (-30.7, 23.62, 0.17), (-30.2, 24.02, 0.12)])
    out = [shapely.unary_union([a, b, c])]
    serif = dict(font="Rokkitt", wght=420)
    out.append(fit(lettering("[", 2.6, **serif), -29.5, -28.92, 23.42, 26.0))
    out.append(fit(lettering("mju", 2.0, **serif), -28.75, -23.9, 23.32, 26.02))
    out += [oval(-23.42, 25.05, 0.16, 0.16, 2), oval(-23.42, 24.15, 0.16, 0.16, 2)]
    out.append(fit(lettering("]", 2.6, **serif), -22.95, -22.32, 23.45, 26.05))
    out.append(sg.box(-21.75, 24.82, -20.6, 24.98))
    two = [sg.box(-20.15, 26.0, -17.9, 26.15), sg.box(-20.2, 23.55, -17.85, 23.7), sg.box(-19.75, 23.6, -19.22, 26.1), sg.box(-18.8, 23.6, -18.27, 26.1)]
    out.append(shapely.unary_union(two))
    return out


DOTS = (
    (15.1, (1.1, 1.6, 2.2, 2.65, 3.1, 3.55, 4.05)),
    (14.63, (0.75, 1.15, 1.63, 2.2, 2.67, 3.1, 3.55, 4.0)),
    (14.15, (0.7, 1.15, 1.63, 2.2, 2.67)),
    (13.68, (0.3, 0.72, 1.15, 1.63, 2.22, 2.69, 3.13, 3.6)),
    (13.22, (-0.1, 0.3, 1.18, 1.65, 2.22, 2.69, 3.13, 3.6)),
    (12.75, (-0.2, 0.22, 1.18, 1.65, 2.22, 2.69)),
    (12.28, (-0.62, -0.15, 1.2, 1.67, 2.25, 2.7)),
    (11.82, (-1.07, -0.65, 1.2, 1.67, 2.25, 2.72)),
)


def print_(m):
    plain = COVER.z
    whole = lambda shapes: shapes if m.hero else [shapely.unary_union(shapes)]
    big = {"print": m.hero}
    for shape in whole(maker()):
        m.mesh(drape(shape, plain, **big), "inkmaker", shade="point")
    for shape in whole(model()):
        m.mesh(drape(shape, plain, **big), "inkmodel", shade="point")

    # On the panel under the lens
    word = fit(lettering("MULTI", 1.8, "Archivo", wght=700, wdth=112), -8.9, -1.75, 11.6, 13.45)
    m.mesh(drape(word, PANEL.z, **big), "inkred", shade="point")
    if m.hero:
        dots = [sg.Point(x, y).buffer(0.155, 5) for y, row in DOTS for x in row]
        m.mesh(drape(sg.MultiPolygon(dots), PANEL.z), "inkred", shade="point")
    else:
        far = sg.Polygon([(-1.2, 11.7), (1.0, 15.25), (4.2, 15.25), (4.2, 14.5), (2.8, 14.5), (2.8, 11.7), (1.0, 11.7), (1.0, 13.5), (0.4, 13.5), (-0.5, 11.7)])
        m.mesh(drape(far, PANEL.z, **big), "inkred", shade="point")
    word = fit(lettering("ALL-WEATHER", 1.25, "Archivo", wght=620, wdth=122), -9.6, 3.8, 8.0, 9.25)
    m.mesh(drape(word, PANEL.z, **big), "ink", shade="point")

    # On the back
    mirrored = lambda shape, x0, x1, y0, y1: shapely.affinity.scale(fit(shape, -x0, -x1, y0, y1), -1, 1, origin=(0, 0))
    m.mesh(on_back(mirrored(lettering("ULTRA COMPACT", 1.9, "Archivo", wght=620, wdth=104), 2.8, -17.1, 27.4, 29.3), print=m.hero), "ink", shade="point")
    m.mesh(on_back(mirrored(lettering("35mm CAMERA", 1.75, "Archivo", wght=620, wdth=104), 2.0, -16.15, 24.4, 26.2), print=m.hero), "ink", shade="point")
    if not m.hero:
        return
    lay = lambda shape, zone="ink": m.mesh(on_back(shape), zone, shade="point")
    # A flash of lightning that ends in an arrow head, as it is seen from behind
    bolt = lambda x, y, h: sg.Polygon([(x + a * h, y + b * h) for a, b in ((-0.16, 0.5), (0.1, 0.5), (0.02, 0.13), (0.24, 0.13), (0.1, -0.2), (0.27, -0.17), (0.07, -0.52), (-0.17, -0.27), (-0.03, -0.24), (0.06, -0.02), (-0.2, -0.02))])
    lay(shapely.affinity.scale(bolt(23.1, 13.85, 3.0), -1, 1))
    ring = sg.Point(12.0, 13.3).buffer(1.75, 24).difference(sg.Point(12.0, 13.3).buffer(1.45, 24)).difference(sg.Polygon([(12, 13.3), (10.9, 16), (13.1, 16)]))
    lay(shapely.unary_union([ring, sg.Point(12.0, 15.05).buffer(0.38, 12), line2d([(12.0, 13.3), (13.0, 14.35)], 0.42), sg.Point(12.0, 13.3).buffer(0.3, 12)]))
    lay(shapely.affinity.scale(bolt(8.35, 14.6, 1.5), -1, 1))
    lay(sg.box(7.6, 11.6, 9.0, 13.75).buffer(0.12, 4).difference(sg.Point(8.3, 13.1).buffer(0.28, 12)))
    for x in (-3.4, -4.5):
        lay(ring2d(sg.Polygon([(x, 17.6), (x, 16.1), (x - 1.0, 16.85)]), 0.14), "seam")
    lay(ring2d(sg.Point(-7.3, 17.05).buffer(1.2, 16), 0.16), "seam")
    lay(line2d([(-6.3, 16.0), (-8.6, 16.0)], 0.16), "seam")

    # On the base
    low = lambda shape, zone: m.mesh(on_base(shape), zone, shade="point")
    logo = shapely.unary_union(maker())
    low(fit(logo, -25.9, -11.8, -1.85, 0.0), "inkmakerbase")
    low(fit(lettering("TOKYO JAPAN", 1.8, "Archivo", wght=560, wdth=106), -9.75, 5.55, -1.8, -0.05), "inkbase")
    low(fit(lettering("ASSEMBLED IN CHINA", 1.8, "Archivo", wght=560, wdth=106), -23.1, 2.4, -5.25, -3.45), "inkbase")
    low(fit(lettering("PARTS MADE IN JAPAN", 1.8, "Archivo", wght=560, wdth=106), -23.2, 2.8, -7.95, -6.15), "inkbase")
    low(ring2d(soften([(-36.3, -9.75), (-27.3, -9.75), (-27.3, -2.65), (-36.3, -2.65)], 0.5), 0.09), "ink")
    arc = lambda x: sg.Point(x, -6.35).buffer(2.4, 32).difference(sg.Point(x, -6.35).buffer(1.65, 32)).intersection(sg.box(x - 4, -10, x, 0))
    low(arc(-33.0).union(arc(-28.75)).union(sg.box(-31.0, -6.72, -29.0, -5.98)), "ink")
    low(fit(lettering(SERIAL, 1.5, "Archivo", wght=480, wdth=100, spacing=0.9), 16.2, 32.0, -6.9, -5.3), "inkmodelserial")
