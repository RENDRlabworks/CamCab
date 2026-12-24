"""
Mamiya C330 Professional (1969), black, with the Mamiya-Sekor 80 mm f/2.8 pair. The hood is shut and the bellows is closed.

Measured from eight studio photos of one copy whose cameras were solved together, so nearly every
point here is known from two sides: shop-1-1 and 1-2 (front), 1-3 and 1-4 (back), 1-5 (hood),
1-6 (base), 1-7 (lenses) and 1-9 (front without the lenses). The two lens axes are 50 mm apart.
"""

import kit
from kit import *
from kit import _divide, _soften
from parts import *
from build123d import Cylinder, Pos, Rot

# Names of the maker and of the model live in zones of their own, so the app can hide them:
# "inkmaker*" and "markmaker*" say who made it, "inkmodel*" and "markmodel*" which model it is.
ZONES = {
    "black": "satin-black#16161b",
    "gloss": "enamel-new#353838",
    "crinkle": "plastic*1.8~0.89#0d0b0b",
    "skin": "leather@1.1*1.4#414140",
    "panel": "pebbled@0.8*1.3~0.45#0c0b0d",
    "disc": "pebbled@0.55*0.9#3c3c3e",
    "knob": "plastic-smooth~0.88#0f0b0c",
    "matte": "matte-black",
    "void": "void",
    "chrome": "chrome#f9f9f9",
    "bright": "chrome-bright",
    "turned": "chrome-turned#f0efed",
    "nickel": "nickel#aaa295",
    "silver": "silver-paint",
    "brass": "brass#8a6f45",
    "white": "enamel-white",
    "blue": "enamel-new#1f2fc0",
    "ink": "ink-white",
    "inkblack": "ink-black",
    "inkmaker": "ink-white",
    "inkmodel": "ink-white",
    "markmaker": "enamel-white",
    "markmodel": "enamel-white",
    "barrel": "enamel-deep",
    "ring": "gloss-black~0.73#0b0d11",
    "lensink": "ink-white#e9e2cf",
    "red": "enamel-red",
    "pink": "ink-red#c8536a",
    "inkcyan": "ink-white#5cb6c8",
    "dialink": "ink-white",
    "paper": "enamel-white#9e9ea0",
    "plate": "chrome",
    "markmakerside": "chrome",
    "markmodelside": "chrome",
    "markmakerbadge": "satin-black#0e0e10",
    "inkmakerbadge": "ink-white",  # has no role, because the plate under it stays black in every finish
    "inkmakerlens": "ink-white#e9e2cf",
    "inkmodellens": "ink-white#e9e2cf",
}

FACTORY = "black"
ROLES = {
    "metal": ["black", "gloss"],
    "base": ["crinkle"],
    "ink": ["ink", "inkmaker", "inkmodel", "markmaker", "markmodel"],
    "skin": ["skin", "panel", "disc"],
    "barrel": ["barrel", "ring"],
    "barrel-ink": ["lensink", "inkmakerlens", "inkmodellens"],
}

TAKE, VIEW = (0.0, 67.0), (0.0, 117.0)
SIDE = 47.0  # leather of the sides, measured from the middle
RIM = 46.2  # paint around it


def build(m):
    m.turn = plain_corners(m.turn, m.hero)
    shell(m)
    door(m)
    hood(m)
    lid(m)
    name_plate(m)
    front(m)
    base(m)
    underside(m)
    lens_board(m)
    flash_socket(m)
    taking_lens(m)
    viewing_lens(m)
    focus_knobs(m)
    spool_knobs(m)
    film_dial(m)
    scale_frame(m)
    accessory_shoe(m)
    strap_eyes(m)
    gear_cover(m)
    crank_side(m)
    crank(m)
    lens_lock(m)
    release(m)


# -- Shapes ----------------------------------------------------------------


def plain_corners(turn, hero):
    """
    Cuts the corners of turned parts once where the rounding is finer than an eighth of a millimetre.
    That looks the same from any distance and takes a third of the triangles.
    """

    def one(profile, zone, *where, bevel=0.15, **options):
        if hero and 0 < bevel <= 0.12 and "teeth" not in options:
            p = [np.array(q[:2], float) for q in profile]
            line = [p[0]]
            for a, b, c in zip(p, p[1:], p[2:]):
                u, v = b - a, c - b
                long, next_ = np.linalg.norm(u), np.linalg.norm(v)
                cut = min(0.6 * bevel, 0.4 * long, 0.4 * next_)
                line += [b] if u @ v > 0.97 * long * next_ else [b - u / long * cut, b + v / next_ * cut]
            profile, bevel = [tuple(q) for q in [*line, p[-1]]], 0
        return turn(profile, zone, *where, bevel=bevel, **options)

    return one


def bead(z, r, steps=4):
    """Layers for pressed() that round an edge with radius r and end at height z. Fine edges are sharp on the rack."""
    if kit._shelf and r <= 0.3:
        return [(z, 0.3 * r)]
    return [(z - r + r * math.sin(a), r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, (steps if not kit._shelf else 1) + 1)]


def _unit(e):
    return e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)


def _quads(quads, smooth):
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-10
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def pressed(shape, layers, *, cap=True, smooth=45, levels=()):
    """
    A flat outline given height along +Z. layers are (height, how far inside the outline) from
    the foot up, and the last one is closed with a flat face. levels are heights in the picture
    where the outline needs corners, because it will be bent there.
    """
    shape = shape.simplify(0.1 if kit._shelf else 0.008)
    out = []
    for poly in getattr(shape, "geoms", [shape]):
        if poly.is_empty or poly.area < 1e-6:
            continue
        ends = []
        for ring, hole in [(poly.exterior, False), *((i, True) for i in poly.interiors)]:
            p = np.array(sg.polygon.orient(sg.Polygon(ring)).exterior.coords)[:-1]
            p = _crossed(p[::-1] if hole else p, levels)
            loops = _layers(p, layers)
            out.append(_quads(np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])]), smooth))
            ends.append(loops[-1][:, :2])
        if cap:
            v, n, f = even(sg.Polygon(ends[0], ends[1:]))
            out.append((v + [0, 0, layers[-1][0]], n, f))
    return merge(out)


def _crossed(p, levels):
    """Adds a corner wherever a closed line crosses one of the levels."""
    out = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        cuts = [(q - a[1]) / (b[1] - a[1]) for q in levels if min(a[1], b[1]) + 1e-6 < q < max(a[1], b[1]) - 1e-6]
        out += [a, *(a + (b - a) * t for t in sorted(cuts))]
    return np.array(out)


def _layers(p, layers):
    """Copies of a closed line, each at its own height and moved inward. Both may differ from point to point."""
    nb, na = (np.column_stack([u[:, 1], -u[:, 0]]) for u in (_unit(p - np.roll(p, 1, 0)), _unit(np.roll(p, -1, 0) - p)))
    mid = nb + na
    mid /= np.maximum((mid * mid).sum(1, keepdims=True) / 2, 0.35)
    row = lambda a: np.broadcast_to(np.asarray(a, float), len(p))[:, None]
    return [np.hstack([p - mid * row(i), row(z)]) for z, i in layers]


def rolled(p, layers, *, smooth=50, cap=True):
    """Like pressed(), for one closed line whose layers change along the way."""
    p = np.array(p, float)
    loops = _layers(p, layers)
    out = [_quads(np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])]), smooth)]
    if cap:
        v, n, f = even(sg.Polygon(loops[-1][:, :2]))
        out.append((v + [0, 0, float(loops[-1][:, 2].mean())], n, f))
    return merge(out)


def even(shape):
    """Triangles of a flat shape without long slivers, which would flicker along curved letters and rings."""
    shape = shape if shape.is_valid else shape.buffer(0)
    corners = np.array([sg.polygon.orient(t).exterior.coords[:3] for t in shapely.constrained_delaunay_triangles(shape).geoms])[..., :2]
    points, index = np.unique(corners.reshape(-1, 2).round(6), axis=0, return_inverse=True)
    return np.column_stack([points, np.zeros(len(points))]), np.tile([0.0, 0, 1], (len(points), 1)), index.reshape(-1, 3)


def arc(z, y, r, start, end, steps=12):
    """Points on a circle, in degrees."""
    return [(z + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in np.linspace(start, end, (steps if not kit._shelf else 3) + 1)]


def curve(points, steps=5):
    """A smooth line through some points."""
    steps = steps if not kit._shelf else max(1, steps // 3)
    out, p = [], [points[0], *points, points[-1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3) for k in range(len(b))))
    return [*out, tuple(points[-1])]


def knurl(m, profile, zone, teeth, segments=None, **options):
    """
    A turned part with teeth in one band only, cut straight through like a cog. The profile has
    to touch the largest radius at both ends of the band.
    """
    count, depth, z0, z1, kind = teeth
    if not m.hero:
        return m.turn(profile, zone, **options)
    r = max(q[0] for q in profile)
    first = next(i for i, q in enumerate(profile) if q[0] == r)
    last = max(i for i, q in enumerate(profile) if q[0] == r)
    below, above = [*profile[:first], (r - depth * 0.6, z0)], [(r - depth, z1), *profile[last + 1 :]]
    for part in (below, above):
        if len(part) > 1:
            m.turn(part, zone, segments=segments, **options)
    band = cog(count, r, depth, kind).difference(sg.Point(0, 0).buffer(r - depth * 1.3, 8))
    mesh = pressed(band, [(z0, 0), (z1 - 0.08, 0), (z1, 0.08)], smooth=50 if kind == "round" else 30)
    m.mesh(place(mesh, at=options["at"], axis=options.get("axis", "z")), zone, shade="point" if r < 3 else "atlas")


def move(shape, x, y, turn=0.0):
    return shapely.affinity.translate(shapely.affinity.rotate(shape, turn, origin=(0, 0)), x, y)


def mirrored(shape):
    return shapely.affinity.scale(shape, -1, 1, origin=(0, 0))


def beside(m, mesh, s, x, zone, **options):
    """
    Puts a mesh drawn in (z, y) with its front toward +Z on one of the sides, x away from the
    middle. s is -1 for the crank and 1 for the film speed dial. There it comes out mirrored.
    """
    v, n, f = mesh if not isinstance(mesh, list) else merge(mesh)
    turn = lambda a: np.column_stack([s * a[:, 2], a[:, 1], a[:, 0]])
    v, n = turn(np.asarray(v)) + [s * x, 0, 0], turn(np.asarray(n))
    f = np.asarray(f)
    m.mesh((v, n, f if s < 0 else f[:, ::-1]), zone, **options)


def sheet(shape, s, x0, x1):
    """A solid cut from sheet for one of the sides, drawn in (z, y), from x0 to x1 away from the middle."""
    seen = Plane(origin=(s * x0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    return extrude(solid2d(shape, seen), amount=x1 - x0, dir=(s, 0, 0))


def upright(m, mesh, y, zone, **options):
    """Puts a mesh drawn in (x, -z) on a level at height y, facing up."""
    m.mesh(place(mesh, at=(0, y, 0), matrix=[[1, 0, 0], [0, 0, 1], [0, -1, 0]]), zone, **options)


class Bent:
    """A line in (z, y) that a surface as wide as the camera follows. It runs from the front to the back over the top."""

    def __init__(self, points):
        self.p = np.array(points, float)
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))]
        if self.p[0, 0] > 0:  # count from the middle of the camera
            self.s -= np.interp(0, -self.p[:, 0], self.s)
        way = np.gradient(self.p, self.s, axis=0)
        self.out = np.column_stack([way[:, 1], -way[:, 0]]) / np.linalg.norm(way, axis=1, keepdims=True)

    def at(self, z, below=False):
        """How far along the line a depth is. below looks on the part that goes down at the back."""
        k = np.argmax(self.p[:, 1])
        if below:
            return float(np.interp(-z, -self.p[k:, 1], self.s[k:]))
        return float(np.interp(-z, -self.p[:, 0], self.s))

    def bend(self, mesh):
        """Puts a mesh drawn in (x, along the line) on the surface, its front outward."""
        v, n, f = mesh
        at = lambda a: np.column_stack([np.interp(v[:, 1], self.s, a[:, 0]), np.interp(v[:, 1], self.s, a[:, 1])])
        foot, out = at(self.p), _unit(at(self.out))
        put = np.column_stack([v[:, 0], foot[:, 1] + v[:, 2] * out[:, 1], foot[:, 0] + v[:, 2] * out[:, 0]])
        turned = np.column_stack([n[:, 0], n[:, 1] * out[:, 0] + n[:, 2] * out[:, 1], -n[:, 1] * out[:, 1] + n[:, 2] * out[:, 0]])
        return put, turned, f

    def lay(self, shape, layers):
        """A patch, drawn in (x, along the line), with height like in pressed(). One layer is just its face."""
        low, high = shape.bounds[1], shape.bounds[3]
        levels = self.s[(self.s > low + 0.05) & (self.s < high - 0.05)]
        height, inside = layers[-1]
        face = shape.buffer(-inside, join_style=2) if inside else shape
        cuts = [low - 1, *levels, high + 1]
        out = []
        for a, b in zip(cuts, cuts[1:]):
            part = face.intersection(sg.box(-99, a, 99, b))
            out += [even(g) for g in getattr(part, "geoms", [part]) if g.geom_type == "Polygon" and g.area > 1e-6]
        v, n, f = merge(out)
        out = [(v + [0, 0, height], n, f)]
        if len(layers) > 1:
            out.append(pressed(shape, layers, cap=False, levels=levels))
        return self.bend(merge(out))


def strip(path, half, radius=0.3, depth=1.0, steps=6, hole=None):
    """
    Sheet bent along a line in (z, y), as wide as the camera: x runs from -half to half. Its long
    edges are rounded and then go down by depth. Walk along the line with the outside on the left.
    radius and depth may change along the way. hole = (x0, x1, first, last) leaves out the faces
    between two points of the line.
    """
    p = np.array(path, float)
    n = len(p)
    half, radius, depth = (np.broadcast_to(np.asarray(q, float), n) for q in (half, radius, depth))
    way = np.gradient(p, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))], axis=0)
    way = _unit(way)
    out = np.column_stack([-way[:, 1], way[:, 0]])
    rows = []
    angles = np.linspace(0, math.pi / 2, (steps if not kit._shelf else 2) + 1)
    for side in (-1, 1):
        half_rows = [(half - radius + radius * math.sin(a), radius * (1 - math.cos(a))) for a in angles] + [(half, np.maximum(depth, radius))]
        for x, down in half_rows[::side]:
            q = p - out * down[:, None]
            rows.append(np.column_stack([side * x, q[:, 1], q[:, 0]]))
        if side < 0 and hole:
            rows += [np.column_stack([np.full(n, x), p[:, 1], p[:, 0]]) for x in hole[:2]]
    grid = np.array(rows)
    faces = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2)
    keep = np.ones(faces.shape[:2], bool)
    if hole:
        keep[len(angles) + 1, hole[2] : hole[3]] = False
    return _quads(faces[keep], 40)


def between(line, axis, *values):
    """The same line with extra points where it passes the given depths (axis 0) or heights (axis 1), and where those are."""
    line = [tuple(map(float, q)) for q in line]
    for value in values:
        for i, (a, b) in enumerate(zip(line, line[1:])):
            if (a[axis] - value) * (b[axis] - value) < 0:
                t = (value - a[axis]) / (b[axis] - a[axis])
                line.insert(i + 1, (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
                break
    return line, [next(i for i, q in enumerate(line) if abs(q[axis] - value) < 1e-6) for value in values]


def trays(rects, *, cap=True, smooth=40, steps=4, cuts=1):
    """
    Rounded rectangles (x0, y0, x1, y1, radius, height) joined one after the other, from the outside
    in. The last one is closed. cuts divides the straight sides, for parts that are bent afterward.
    """
    if kit._shelf:
        steps, cuts = 1, min(cuts, 2)
    loops = []
    for x0, y0, x1, y1, r, z in rects:
        r = max(r, 1e-3)
        ends = []
        for cx, cy, start in ((x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            t = np.radians(start + np.linspace(0, 90, steps + 1))
            ends.append(np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)]))
        ring = []
        for a, b in zip(ends, ends[1:] + ends[:1]):
            ring += [a] + [a[-1:] + (b[:1] - a[-1:]) * k / cuts for k in range(1, cuts)]
        ring = np.concatenate(ring)
        loops.append(np.column_stack([ring, np.full(len(ring), z)]))
    out = [_quads(np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])]), smooth)]
    if cap:
        v, n, f = even(sg.Polygon(loops[-1][:, :2]))
        out.append((v + [0, 0, rects[-1][5]], n, f))
    return merge(out)


def drawn(outline, stations, *, cap=True, smooth=40):
    """An outline carried along +Z: stations are (z, scale). For ribbed parts that get narrower."""
    p = np.array(sg.polygon.orient(outline).exterior.coords)[:-1]
    loops = [np.column_stack([p * k, np.full(len(p), z)]) for z, k in stations]
    out = [_quads(np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])]), smooth)]
    if cap:
        v, n, f = even(sg.Polygon(loops[-1][:, :2]))
        out.append((v + [0, 0, stations[-1][0]], n, f))
    return merge(out)


def curl(mesh, radius, angle):
    """Wraps a mesh around a barrel along +Z: its up becomes +Z, its front looks outward."""
    v, n, f = mesh
    a = math.radians(angle) + v[:, 0] / radius
    c, s = np.cos(a), np.sin(a)
    r = radius + v[:, 2]
    return np.column_stack([r * c, r * s, v[:, 1]]), np.column_stack([n[:, 2] * c - n[:, 0] * s, n[:, 2] * s + n[:, 0] * c, n[:, 1]]), f


def aside(m, mesh, s, at, zone, **options):
    """
    Puts a mesh on one of the sides, drawn the way someone sees it who looks at that side: x to
    their right, +Z toward them. s is 1 for the side with the dial, at is (away from the middle, y, z).
    """
    m.mesh(place(mesh, at=(s * at[0], at[1], at[2]), axis="x" if s > 0 else "-x"), zone, **options)


def frame(half, back, front, r, steps=5):
    """Corner points of a rounded rectangle in (x, z), always the same number of them."""
    steps = 2 if kit._shelf else steps
    out = []
    for cx, cz, start in ((half - r, front - r, 0), (-half + r, front - r, 90), (-half + r, back + r, 180), (half - r, back + r, 270)):
        out += [(cx + r * math.cos(math.radians(start + a)), cz + r * math.sin(math.radians(start + a))) for a in np.linspace(0, 90, steps + 1)]
    return out


def loft(rings, smooth=30):
    """
    A skin over outlines in (x, z) that lie above each other: (points, height), from the foot up or
    inward. The height may be a function of (x, z).
    """
    high = lambda p, y: [y(*q) for q in p] if callable(y) else np.full(len(p), y)
    loops = [np.column_stack([np.array(p)[:, 0], high(p, y), np.array(p)[:, 1]]) for p, y in rings]
    return _quads(np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])])[:, ::-1], smooth)


def disc(radius, at=(0.0, 0.0), inner=0.0, segments=48):
    """A flat disc or ring, with few corners on the small version."""
    return disc2d(radius, at, inner, segments if not kit._shelf else 5 if radius < 12 else 8)


def cog(count, radius, depth, kind="v"):
    """Outline of a toothed wheel."""
    shapes = {"v": [(0, 1), (0.5, 0)], "flat": [(-0.3, 1), (0.22, 1), (0.34, 0), (0.58, 0)], "round": [(-0.3, 0.72), (-0.12, 1), (0.12, 1), (0.3, 0.72), (0.5, 0)], "scoop": [(-0.17, 1), (0.17, 1), (0.23, 0.6), (0.33, 0.18), (0.5, 0), (0.67, 0.18), (0.77, 0.6)]}
    points = [(2 * math.pi * (i + t) / count, radius - depth * (1 - h)) for i in range(count) for t, h in shapes[kind]]
    return sg.Polygon([(r * math.cos(a), r * math.sin(a)) for a, r in points])


# -- Body ------------------------------------------------------------------

# Edge of a side panel in (z, y), counterclockwise from the rear foot:
# depth, height, how round the edge is, distance to the leather
SIDES = [
    (-41.5, 5.4, 3.5, 3.4), (-38.0, 4.75, 3.5, 3.4), (-34.0, 4.8, 3.5, 3.4), (-30.0, 5.2, 3.5, 3.4), (-26.5, 6.3, 3.3, 3.3), (-23.5, 8.4, 2.9, 3.0), (-21.0, 11.4, 2.4, 2.6), (-18.8, 13.6, 2.0, 2.1), (-16.5, 14.6, 1.8, 1.9),
    (0.0, 14.7, 1.8, 1.8), (22.0, 14.7, 1.8, 1.8), (30.0, 14.4, 1.2, 1.2), (38.0, 14.2, 0.6, 0.9), (42.4, 14.2, 0.5, 0.9),
    (45.4, 24.4, 0.5, 0.9), (47.0, 25.1, 0.5, 0.9), (47.4, 27.0, 0.5, 0.9), (47.3, 31.8, 0.5, 0.9), (46.6, 33.9, 0.5, 0.9), (44.9, 35.3, 0.5, 0.9), (41.0, 36.7, 0.5, 0.9), (33.5, 39.7, 0.5, 0.9), (27.3, 42.6, 0.5, 0.9), (25.3, 44.2, 0.5, 1.2), (24.5, 46.4, 0.5, 1.8),
    (24.3, 60.0, 0.5, 1.9), (24.3, 100.0, 0.5, 1.9), (24.3, 134.5, 0.6, 1.9), (24.0, 137.4, 1.0, 2.0), (22.9, 139.6, 2.0, 2.6), (20.9, 140.9, 3.0, 3.1), (18.0, 141.3, 3.2, 3.2),
    (0.0, 141.4, 3.2, 3.2), (-25.0, 141.4, 3.2, 3.2), (-42.0, 141.2, 3.3, 3.2), (-45.6, 140.4, 3.5, 3.3), (-48.2, 138.4, 3.6, 3.4), (-49.6, 135.4, 3.6, 3.5), (-50.2, 131.0, 3.6, 3.6),
    (-50.8, 115.0, 3.6, 3.6), (-51.3, 95.0, 3.6, 3.6), (-51.6, 70.0, 3.6, 3.6), (-51.7, 48.0, 3.6, 3.6), (-51.5, 33.0, 3.6, 3.6), (-50.8, 23.0, 3.6, 3.6), (-49.4, 15.8, 3.6, 3.6), (-47.2, 10.4, 3.6, 3.6), (-44.6, 7.2, 3.6, 3.5),
]


LABEL = sg.box(0.3, 92.9, 18.6, 96.7)  # plate with the words, in (z, y)
COUNTER = sg.box(-7.3, 121.8, 0.9, 130.4)


def shell(m):
    core = sg.Polygon([(-34, 5.5), (-24, 9.5), (-18, 15.2), (23.9, 15.2), (23.9, 140.9), (-46.4, 140.9), (-48.2, 132), (-49.0, 100), (-49.4, 45), (-48.4, 24), (-44.6, 13), (-39.5, 7.0)])
    m.add(sheet(core, -1, 41.6, -41.6), "matte")
    q = np.array(SIDES)
    line, r, skin = q[:, :2], q[:, 2], q[:, 3]
    front = (q[:, 0] > 23) & (q[:, 1] > 14)  # here a lip stands around the leather
    back = np.where(front, 0.9, 0.0)
    angles = np.linspace(0, math.pi / 2, 7 if m.hero else 2)
    inside = np.where(front, 40.0, 41.3)
    layers = [(inside, back + 4.0), (inside, back), (np.where(front, 45.3, RIM - r), back), (np.where(front, 45.4, RIM - r), 0.0 * back)]
    layers += [(RIM - r + r * math.sin(a), r * (1 - math.cos(a))) for a in angles]
    panel = rolled(line, layers)
    hide = _layers(line, [(0, skin)])[0][:, :2]
    hide = sg.Polygon(hide).buffer(-0.5, 4).buffer(0.5, 4)
    # Openings on the side of the crank: the plate with the words, the counter, the pin of the film spool
    gaps = [LABEL.buffer(0.15), COUNTER.buffer(0.15), sg.Point(-34.4, 41.2).buffer(7.0, 10)]
    for s in (-1, 1):
        beside(m, panel, s, 0, "black")
        cut = hide.difference(shapely.ops.unary_union(gaps)) if s < 0 and m.hero else hide
        beside(m, pressed(cut, [(RIM - 0.05, 0), *bead(SIDE, 0.2, 2)]), s, 0, "skin")
        # The rail below the leather, and the plate that faces forward between the panel and the chrome
        m.add(block(*sorted((s * 38.4, s * 45.0)), 14.8, 18.0, -17.0, 22.6), "black")
        m.add(block(*sorted((s * 38.6, s * 45.2)), 42.0, 140.6, 18.0, 24.0), "black")
        foot = sg.Polygon([(18.0, 14.9), (41.8, 14.9), (44.7, 24.7), (46.3, 26.0), (46.5, 31.6), (44.4, 34.6), (33.0, 39.2), (26.6, 42.0), (24.0, 44.6), (18.0, 44.6)])
        beside(m, pressed(foot, [(39.75, 0), (45.05, 0)]), s, 0, "black")
    # Smooth bar above the door, with the recess for the catch of the hood
    bar = block(-40.8, 40.8, 135.6, 141.75, -49.9, -40)
    bar -= block(-10.0, 9.7, 120, 150, -60, -47.3)
    m.add(soft(bar, edges_in(bar, y=(135, 136), z=(-50, -49.8)), 0.4), "black")


DOOR = [(-47.0, 132.9), (-48.5, 132.75), (-49.55, 132.0), (-50.0, 130.6), (-50.15, 128.0), (-50.6, 115.0), (-51.1, 95.0), (-51.45, 75.0), (-51.5, 55.0), (-51.3, 40.0), (-50.7, 27.0), (-49.6, 18.5), (-47.8, 12.4), (-45.2, 8.2), (-42.0, 5.6), (-38.5, 4.3), (-35.0, 3.7)]


def door(m):
    line, (low, high) = between(curve(DOOR, 4 if m.hero else 2), 1, 108.0, 127.4)
    # The opening for the latch
    n = len(line) - 1
    m.mesh(strip(line[::-1], 38.6, 1.5, 6.0, hole=(-12.0, 11.0, n - low, n - high)), "black")
    bend = Bent(line)
    down = lambda y: bend.at(y, below=True)
    skin = sg.box(-35.0, down(129.6), 35.0, bend.s[-1] - 0.6).buffer(-0.8, 4).buffer(0.8, 4)
    latch = sg.Polygon([(-13.4, down(131)), (12.4, down(131)), (10.1, down(107.9)), (-11.1, down(107.9))]).buffer(-1.0, 4).buffer(1.0, 4)
    skin = skin.difference(latch).difference(shapely.affinity.translate(disc(13.55), -0.15, down(66.2)))
    m.mesh(bend.lay(skin, [(-0.05, 0), *bead(0.7, 0.2, 2)]), "skin")
    door_latch(m)
    film_window(m)


def door_latch(m):
    """Fluted wheel in a recess at the top of the door, with an arrow pressed into the paint above it."""
    up = _unit(np.array([[0, 19.4, 0.61]]))[0]
    turn = np.column_stack([[-1.0, 0, 0], up, np.cross([-1.0, 0, 0], up)])
    put = lambda mesh, zone, **o: m.mesh(place(mesh, at=(-0.5, 117.7, -50.47), matrix=turn), zone, **o)
    opening = sg.Polygon([(-10.5, 8.6), (10.5, 8.6), (9.0, -8.1), (-9.0, -8.1)]).buffer(-0.7, 4).buffer(0.7, 4)
    ring = sg.box(-11.5, -9.7, 11.5, 9.7).difference(opening)
    put(pressed(ring, [(-4.0, 0.0), *((z, i) for z, i in bead(0.0, 0.7, 3))]), "black")
    put(place(flat(opening.buffer(0.3), print=False), at=(0, 0, -3.9)), "matte")
    put(pressed(sg.box(-9.6, -6.6, 7.0, 8.2).buffer(-0.3).buffer(0.3), [(-3.9, 0), *bead(-2.0, 0.3, 1)]), "black", seen="hero")
    # Seventeen flutes with sharp ridges between them, and a cap in the middle
    flutes = 26
    a = np.pi * np.arange(2 * flutes) / flutes
    edge = np.where(np.arange(2 * flutes) % 2 == 0, 1.0, -1.0)
    loops = [np.column_stack([r * np.cos(a), r * np.sin(a), np.full(len(a), z) + edge * k]) for r, z, k in ((6.35, -2.3, 0), (6.5, -0.35, 0), (6.3, -0.1, 0.11), (2.75, 0.0, 0.05))]
    loops[0][:, :2] *= (1 + 0.012 * edge)[:, None]
    loops[1][:, :2] *= (1 + 0.012 * edge)[:, None]
    wheel = _quads(np.concatenate([np.stack([p, np.roll(p, -1, 0), np.roll(q, -1, 0), q], 1) for p, q in zip(loops, loops[1:])]), 5)
    centre = (-0.05, -0.6, 0)
    if m.hero:
        put(place(wheel, at=centre), "chrome", shade="point")
        put(place(lathe([(2.8, 0.03), (2.68, -0.1), (2.6, -0.1), (2.55, 0.05), (2.45, 0.1), (0, 0.12)], segments=48, bevel=0.03), at=centre), "chrome", shade="point")
        put(place(flat(disc(0.52, at=(-4.0, 0.35), segments=8), print=False), at=(centre[0], centre[1], 0.14)), "red", shade="point")
        arrow = sg.Polygon([(-3.9, -0.75), (0.1, -0.75), (0.1, -1.4), (3.9, 0), (0.1, 1.4), (0.1, 0.75), (-3.9, 0.75)])
        put(place(pressed(arrow, [(-0.05, 0), (0.1, 0.02), (0.28, 0.28)]), at=(0, 11.6, 0)), "black", shade="point")
    else:
        put(place(lathe([(6.4, -1.0), (6.4, -0.1), (0, 0)], segments=14, bevel=0), at=centre), "chrome")


def film_window(m):
    """The round plate on the door that shows which film the pressure plate is set for."""
    x, y = -0.15, 66.2
    at = (x, y, -51.45)
    ring = [(13.75, 0.2), (13.75, 0.95), (13.5, 1.2), (13.0, 1.3), (12.75, 1.25), (12.5, 1.3), (11.9, 1.2), (11.45, 0.85), (11.4, 0.2)]
    m.turn(ring if m.hero else ring[1::3], "black", at=at, axis="-z", bevel=0.05, marks=0.1, segments=96 if m.hero else 18)
    put = lambda shape, z, zone, **o: m.mesh(place(flat(shape, print=False), at=(x, y, -51.45 - z), axis="-z"), zone, **o)
    mask = sg.Polygon([(-7.4, 14), (7.4, 14), (6.95, 8.8), (6.1, 0.1), (-6.1, 0.1), (-6.95, 8.8)]).buffer(-0.15).buffer(0.15).intersection(disc(11.42))
    hole = sg.box(-4.3, 3.9, 4.3, 9).intersection(sg.Point(0, -3.4).buffer(11.9, 24)).buffer(-0.3, 3).buffer(0.3, 3)
    put(disc(11.42, segments=36), 0.55, "white")
    if not m.hero:
        put(mask.difference(hole).simplify(0.15), 0.62, "inkblack")
        return
    put(mask.difference(hole), 0.6, "inkblack", shade="point")
    put(sg.box(3.45, 3.9, 4.3, 8.0), 0.585, "void", shade="point")
    put(shapely.affinity.translate(lettering("120", 2.35, "Jost", wght=420, spacing=0.75), -0.15, 6.6), 0.585, "inkcyan", shade="point")
    words = fitted([("MADE", -7.05, -2.35), ("IN", -1.0, 0.75), ("JAPAN", 2.1, 7.35)], 1.6, "BarlowCondensed-Medium", spacing=0.22)
    put(move(words, 0, -6.05), 0.585, "inkblack", shade="point")


# -- Hood ------------------------------------------------------------------


def hood(m):
    """The foot with crinkle paint and the smooth walls that stand on it."""
    foot = sg.box(-40.7, -24.5, 40.7, 49.0).buffer(-2.4, 6).buffer(2.4, 6).difference(sg.box(-10.0, 47.3, 9.7, 60))
    upright(m, pressed(foot, [(141.8, 0.25), (142.05, 0), (153.4, 0), (153.65, 0.25)]), 0, "crinkle")
    # The walls lean inward at the front, and get lower toward the back
    top = lambda x, z: float(np.interp(z, [-46, -43, -34.5, -15, 5, 22], [163.0, 163.5, 163.9, 164.8, 165.2, 165.7]))
    n = 5
    rings = [(frame(39.8, -47.4, 25.0, 2.6, n), 153.6), (frame(39.8, -47.0, 24.7, 2.6, n), 157.0), (frame(39.8, -45.8, 24.1, 2.6, n), 161.0), (frame(39.8, -44.6, 23.2, 2.6, n), lambda x, z: top(x, z) - 0.35), (frame(39.45, -44.2, 22.7, 2.4, n), top), (frame(38.6, -43.4, 21.7, 2.0, n), top), (frame(38.55, -43.4, 21.6, 2.0, n), 155.0)]
    m.mesh(loft(rings), "black")
    m.add(block(-38.4, 38.4, 153.0, 161.0, -45.5, 20.6), "void")
    # Catch at the back: a plate that slides sideways, its smooth foot in front of the bar, and the knob
    plate = block(-5.8, 9.75, 142.35, 155.1, -48.45, -47)
    m.add(soft(plate, [e for e in plate.edges() if e.center().Z < -48.4], 0.3), "crinkle")
    foot = block(-4.7, 10.3, 136.5, 142.2, -50.35, -47)
    m.add(soft(foot, [e for e in foot.edges() if e.center().Z < -50.3], 0.4), "black")
    o = dict(at=(0.1, 145.3, -48.4), axis="-z")
    knurl(m, [(3.7, 0), (3.9, 0.15), (3.9, 2.95), (3.75, 3.05)], "knob", (44, 0.28, 0.2, 2.9, "v"), 44, **o)
    m.turn([(3.85, 3.0), (3.8, 3.25), (3.6, 3.35), (2.72, 3.35), (2.68, 3.2), (2.6, 3.2), (2.55, 3.35), (2.4, 3.42), (0, 3.42)], "chrome", bevel=0.05, segments=48 if m.hero else 10, **o)


# Line of the lid in (z, y) from its front edge over the top and down at the back
LID = [(19.5, 160.5), (19.5, 162.2), (19.1, 163.7), (18.0, 165.3), (16.2, 166.5), (13.5, 167.3), (8.0, 167.9), (0.0, 168.2), (-10.0, 168.35), (-19.0, 168.3), (-29.0, 167.8), (-38.0, 166.9), (-43.0, 166.1), (-45.8, 165.3), (-47.6, 164.0), (-48.5, 162.2), (-48.8, 160.0), (-48.8, 155.0)]


def lid(m):
    line, (near, far) = between(curve(LID, 4 if m.hero else 2), 0, 13.2, -40.5)
    z = np.array([q[0] for q in line])
    height = np.array([q[1] for q in line])
    low = (z < -40.6) & (height < 165)
    n = len(line) - 1
    half = 26.95
    m.mesh(strip(line[::-1], 38.0, np.where(low, 1.2, 2.6)[::-1], 7.0, hole=(-half, half, n - far, n - near)), "gloss")
    top = Bent(line)
    at = top.at
    box = lambda x0, z0, x1, z1: sg.box(x0, at(z0), x1, at(z1))
    # Two frames, one in the other, with a gap around each
    rows = [(0, 0, 0), (0, 0, 1.5), (0.12, -0.12, 1.4), (0.2, -0.9, 1.4), (0.85, -0.9, 1.2), (0.95, -0.15, 1.2), (1.2, 0.12, 1.1), (1.7, 0.25, 0.9), (3.7, 0.25, 1.4), (4.1, 0.1, 1.3), (4.25, -0.9, 1.3), (4.95, -0.9, 1.1), (5.05, -0.05, 1.1), (5.3, 0.2, 1.0), (5.7, 0.3, 0.9), (6.5, 0.3, 0.6), (6.65, 0.1, 0.5), (6.7, -0.4, 0.5)]
    if not m.hero:
        rows = [rows[k] for k in (0, 1, 3, 5, 7, 8, 10, 12, 14, 16)]
    m.mesh(top.bend(trays([(-half + d, at(13.2) + d, half - d, at(-40.5) - d, r, h) for d, h, r in rows], cap=False, cuts=7)), "gloss")
    skin = lambda shape: m.mesh(top.lay(shape, [(-0.1, 0), *bead(0.7, 0.2, 2)]), "skin")
    m.mesh(top.lay(sg.box(-20.3, at(6.4), 20.3, at(-33.7)).buffer(-0.3).buffer(0.3), [(-0.4, 0), *bead(0.5, 0.2, 2)]), "skin")
    # Strips of leather along both sides, and the patch that goes over the back edge
    for s in (-1, 1):
        x0, x1 = sorted((s * 28.6, s * 34.5))
        skin(box(x0, 16.4, x1, -44.0).buffer(-0.4).buffer(0.4))
    skin(sg.box(-19.9, at(-41.0), 19.9, at(157.0, below=True)).buffer(-1.2, 5).buffer(1.2, 5))
    for x in (-28.0, 28.0):
        if m.hero:
            m.mesh(top.lay(sg.box(x - 0.22, at(-40.5), x + 0.22, top.s[-1] - 0.1), [(0.03, 0)]), "void", shade="point")
        # Pins that lift the magnifier
        m.turn([(1.6, -0.2), (1.6, 0.35), (0.95, 0.5), (0.9, 2.6), (1.65, 2.75), (1.65, 3.55), (1.5, 3.7), (0, 3.75)], "black", at=(math.copysign(27.5, x), 168.45, -19.1), axis="y", bevel=0.08)
    emblem(m)


def emblem(m):
    """Bow tie with the letters M and S in front of a spindle, white lines on a small black plate."""
    bow = [(-8.6, 3.1), *curve([(-8.6, 3.1), (-4.5, 2.05), (0, 1.75), (4.5, 2.05), (8.6, 3.1)], 4)[1:], *curve([(8.6, -3.1), (4.5, -2.05), (0, -1.75), (-4.5, -2.05), (-8.6, -3.1)], 4)]
    bow = sg.Polygon(bow)
    half = curve([(0, 5.8), (1.05, 4.1), (1.75, 2.1), (1.95, 0), (1.75, -2.1), (1.05, -4.1), (0, -5.8)], 4)
    star = sg.Polygon([*half, *[(-x, y) for x, y in half[::-1]]]).buffer(0)
    whole = bow.union(star)
    y = 168.86
    put = lambda mesh, zone, **o: upright(m, place(mesh, at=(0, 18.05, 0)), y, zone, shade="point", **o)
    put(pressed(whole.buffer(0.1), [(-0.3, 0), (0.1, 0), (0.15, 0.05)]), "markmakerbadge", seen="hero")
    lines = bow.difference(bow.buffer(-0.38, join_style=2)).union(star.difference(star.buffer(-0.38, join_style=2)).difference(bow))
    words = move(engraved("S", 2.5, 0.38), -6.2, 0.0).union(move(engraved("M", 2.5, 0.38, width=1.15), 6.0, 0.0))
    put(place(even(lines.union(words).simplify(0.005)) if m.hero else flat(lines.simplify(0.09), print=False), at=(0, 0, 0.19)), "inkmakerbadge")


# -- Front -----------------------------------------------------------------

LEAN = math.radians(22.0)  # the housing of the mirror leans back
SLOPE = math.atan(0.4154)  # the plate at the foot leans forward


def leaning(m, mesh, at, angle, zone, **options):
    """Puts a mesh drawn in (x, up) on a front that leans back by an angle."""
    c, s = math.cos(angle), math.sin(angle)
    m.mesh(place(mesh, at=at, matrix=[[1, 0, 0], [0, c, s], [0, -s, c]]), zone, **options)


def name_plate(m):
    """The housing of the mirror with the name on it. Between two chamfers its cross-section stands out a little."""
    inner = [(37.75, 147.0), (37.85, 149.4), (37.55, 150.8), (33.6, 160.6), (32.9, 161.7), (31.6, 162.1), (28.0, 162.0), (25.6, 161.6), (25.6, 150.0), (30.0, 146.4)]
    outer = [(37.7, 146.2), (37.1, 147.6), (36.5, 149.1), (32.6, 158.6), (32.0, 159.6), (30.8, 160.1), (28.0, 160.2), (25.7, 160.3), (25.7, 150.0), (30.0, 146.2)]
    loops = [np.column_stack([np.full(len(p), x), np.array(p)[:, 1], np.array(p)[:, 0]]) for p, x in ((outer, -37.6), (inner, -34.9), (inner, 34.9), (outer, 37.6))]
    m.mesh(_quads(np.concatenate([np.stack([a, b, np.roll(b, -1, 0), np.roll(a, -1, 0)], 1) for a, b in zip(loops, loops[1:])]), 50), "crinkle")
    # Foot of the raised letters, their height and the place of the baseline up the slope
    at = (0, 152.6 - 0.41, 38.0 - 1.02)
    for zone, letters in (("markmaker", MAMIYA), ("markmodel", C330)):
        shape = shapely.ops.unary_union([letter(kind, x0, x1) for kind, x0, x1 in letters])
        face = even(shape.simplify(0.008)) if m.hero else flat(shape.simplify(0.09), print=False)
        leaning(m, place(face, at=(0, 0, 1.1)), at, LEAN, zone)
        if m.hero:
            leaning(m, pressed(shape, [(0, 0), (1.1, 0)], cap=False), at, LEAN, zone + "side")


# Letters of the name with where each begins and ends
MAMIYA = (("M", -29.75, -23.4), ("A", -22.4, -16.8), ("M", -15.85, -9.55), ("I", -8.15, -6.95), ("Y", -6.05, -0.8), ("A", -1.3, 4.25))
C330 = (("C", 8.0, 13.6), ("3", 14.9, 19.5), ("3", 20.2, 24.8), ("0", 25.5, 29.9))


def letter(kind, x0, x1):
    """The broad letters of the name plate, 5.2 high, standing 0.35 above y = 0."""
    w, h = x1 - x0, 5.2
    box = lambda a, b, c, d: sg.box(a, b, c, d)
    if kind == "I":
        shape = box(0, 0, w, h)
    elif kind == "M":
        half = [(0, 0), (1.2, 0), (1.2, 3.55), (2.3, 0.0), (w / 2, 0), (w / 2, 1.65), (1.62, h), (0, h)]
        shape = sg.Polygon(half).union(shapely.affinity.scale(sg.Polygon(half), -1, 1, origin=(w / 2, 0)))
    elif kind == "A":
        shape = sg.Polygon([(0, 0), (1.25, 0), (w / 2, 4.15), (w - 1.25, 0), (w, 0), (w / 2 + 0.78, h), (w / 2 - 0.78, h)])
        shape = shape.union(sg.Polygon([(1.2, 0.95), (w - 1.2, 0.95), (w - 1.55, 1.9), (1.55, 1.9)]))
    elif kind == "Y":
        shape = sg.Polygon([(w / 2 - 0.58, 0), (w / 2 + 0.58, 0), (w / 2 + 0.58, 2.1), (w, h), (w - 1.35, h), (w / 2, 3.1), (1.35, h), (0, h), (w / 2 - 0.58, 2.1)])
    else:
        line = {
            "C": [(5.05, 3.95), (4.6, 4.45), (3.9, 4.68), (2.9, 4.72), (1.6, 4.45), (0.75, 3.7), (0.55, 2.6), (0.75, 1.5), (1.6, 0.75), (2.9, 0.48), (3.9, 0.52), (4.6, 0.75), (5.05, 1.25)],
            "3": [(0.55, 3.9), (1.0, 4.45), (1.9, 4.7), (2.8, 4.65), (3.6, 4.3), (3.85, 3.7), (3.55, 3.05), (2.7, 2.72), (1.95, 2.7)],
            "0": [(0.55, 2.6), (0.72, 3.7), (1.35, 4.5), (2.2, 4.72), (3.05, 4.5), (3.68, 3.7), (3.85, 2.6), (3.68, 1.5), (3.05, 0.7), (2.2, 0.48), (1.35, 0.7), (0.72, 1.5), (0.55, 2.6)],
        }[kind]
        lines = [line] + ([[(x, h - y) for x, y in line]] if kind == "3" else [])
        reach = (x1 - x0) / {"C": 5.6, "3": 4.6, "0": 4.4}[kind]
        shape = shapely.ops.unary_union([sg.LineString([(x * reach, y) for x, y in curve(q, 4)]).buffer(0.52, 4) for q in lines])
    r = 0.22
    shape = shape.buffer(-r, 3).buffer(2 * r, 3).buffer(-r, 3)
    return shapely.affinity.translate(shape, x0, 0.35)


# Front edge of the chrome plates beside the lenses in (z, y), from the top to the bottom
PLATE = [(26.4, 156.4), (27.6, 159.2), (32.1, 160.0), (34.0, 159.4), (34.9, 158.2), (37.9, 146.3), (38.0, 140.0), (38.35, 134.0), (38.3, 120.0), (39.3, 95.3), (39.55, 80.0), (39.7, 67.8), (40.0, 62.5), (40.6, 58.0), (41.5, 54.0), (42.8, 50.3), (44.4, 46.8), (46.4, 43.2), (48.6, 39.7), (50.4, 36.6), (51.7, 34.0), (52.4, 31.8), (52.7, 29.6), (52.4, 27.2), (51.7, 24.5), (24.9, 24.3), (24.9, 153.6)]


def front(m):
    # The covering of the front runs forward at its foot to the bar
    line = [(31.0, 146.5), (31.0, 120.0), (31.0, 90.0), (31.0, 62.0), (31.0, 41.0), (31.3, 37.4), (32.4, 33.8), (34.5, 30.4), (37.0, 27.9), (40.2, 26.2)]
    m.mesh(strip(line, 37.6, 0.02, 0.02, steps=1), "panel")
    # Dark gap on the left, slot for the release on the right, a plate behind the top of the lenses
    m.mesh(place(pressed(sg.box(-37.6, 38.0, -32.3, 146.4), [(0, 0), (0.5, 0)]), at=(0, 0, 31)), "matte")
    m.add(block(-37.5, -35.3, 38.0, 146.4, 31.4, 33.0), "black", seen="hero")
    slot = sg.Polygon([*curve([(26.5, 86.0), (30.2, 82.0), (32.0, 74.0), (32.3, 65.6), (31.6, 60.0), (30.0, 55.3), (25.5, 48.9)], 3), (33.6, 48.9), (33.8, 86.0)])
    m.mesh(place(flat(slot, print=False), at=(0, 0, 31.06)), "void", shade="point")
    m.mesh(place(pressed(sg.box(-10.2, 134, 10.2, 145.3).buffer(-2.2, 4).buffer(2.2, 4), [(0, 0), *bead(0.9, 0.3, 2)]), at=(0, 0, 31)), "black")
    for x in (-34.2, 34.2):
        m.mesh(place(screw(1.2, height=0.4, turn=40), at=(x, 34.6, 32.2)), "nickel", seen="hero", shade="point")
    # Plates of chrome steel on both sides
    plate = sg.Polygon(PLATE)
    slots = {1: sg.LineString([(41.5, 138.4), (36.0, 137.6), (33.6, 138.4), (32.9, 140.0), (32.9, 142.6)]).buffer(0.9, 4), -1: sg.Polygon([(41.5, 146.4), (41.5, 142.8), (31.4, 141.4), (30.9, 142.2), (31.2, 143.2)])}
    for s in (-1, 1):
        shape = plate.difference(slots[s]) if m.hero else plate
        beside(m, pressed(shape, [(37.6, 0), *bead(39.7, 0.15, 1)]), s, 0, "chrome")
    # Bar with the serial number at the foot
    bar = block(-32.56, 32.56, 22.33, 26.55, 38.6, 51.66)
    m.add(soft(bar, [e for e in bar.edges() if e.center().Z > 51.6], 0.2), "chrome")
    number = engraved("054817", 1.9, 0.2, spacing=0.42, slant=14)
    m.mesh(label(number, (19.6, 26.55, 45.7), "y", turn=180), "inkmodel", seen="hero", shade="point")
    wire(m, [(-39.0, 142.6, 33.4), (-37.6, 142.4, 34.6), (-35.6, 141.95, 35.2), (-21.0, 141.4, 35.3), (-9.0, 141.2, 35.3), (-6.7, 141.4, 35.5), (-5.0, 142.3, 35.8), (-3.2, 142.95, 36.0), (0.0, 143.25, 36.1), (3.0, 143.0, 36.0), (4.8, 142.3, 35.8), (6.2, 141.7, 35.5), (7.6, 141.7, 35.3), (10.0, 142.35, 35.3), (14.0, 142.5, 35.3), (26.0, 142.4, 35.3), (30.5, 141.9, 35.3), (35.6, 141.6, 35.2), (37.8, 141.9, 34.4), (39.4, 142.2, 33.5)], 0.65, "bright")
    # Knob that locks the lenses
    m.turn([(0.8, 0), (0.8, 2.2)], "bright", at=(39.6, 141.9, 33.7), axis="x", segments=12, bevel=0)
    knurl(m, [(1.2, 0), (2.6, 0.1), (3.0, 0.5), (3.0, 7.4), (2.75, 7.8), (0, 7.8)], "knob", (28, 0.3, 0.9, 7.2, "flat"), 28, at=(41.4, 141.9, 33.7), axis="x")


def wire(m, points, radius, zone, sides=8, **options):
    """Bent wire along a smooth line."""
    p = np.array(curve(points, 3 if m.hero else 1), float)
    sides = sides if m.hero else 4
    way = _unit(np.gradient(p, axis=0))
    side = _unit(np.cross(way, [0.0, 0.0, 1.0]) + 1e-9)
    up = np.cross(side, way)
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    n = side[:, None] * np.cos(a)[None, :, None] + up[:, None] * np.sin(a)[None, :, None]
    v = p[:, None] + n * radius
    i = np.arange(len(p) - 1)[:, None] * sides + np.arange(sides)
    j = np.arange(len(p) - 1)[:, None] * sides + (np.arange(sides) + 1) % sides
    f = np.concatenate([np.stack([i, j, j + sides], -1).reshape(-1, 3), np.stack([i, j + sides, i + sides], -1).reshape(-1, 3)])
    m.mesh(kit._outward(v.reshape(-1, 3), n.reshape(-1, 3), f), zone, **options)


def base(m):
    """The foot: a box with crinkle paint, wider at the top, with the maker's address on its leaning front."""
    low = hull([(x, y, z) for x, y, zz in ((33.8, 0, (-27, 38.35)), (38.6, 14.7, (-27, 44.4))) for x in (-x, x) for z in zz])
    high = hull([(x, y, z) for x, y, zz in ((38.55, 14.6, (20, 44.35)), (37.6, 22.4, (20, 47.55)), (37.6, 26.0, (20, 40.5))) for x in (-x, x) for z in zz])
    low = soft(low, edges_at(low, 0), 0.9)
    if m.hero:
        # Room for the thread, the two sockets beside it and the tab of the door
        for x, radius, deep in ((0.0, 6.15, 9.0), (-25.1, 3.4, 5.6), (25.3, 3.4, 5.6)):
            low -= Pos(x, deep / 2 - 1, 14.6) * Rot(90, 0, 0) * Cylinder(radius, deep + 2)
        low -= block(-7.9, 8.4, -1, 4.6, -30, -20.9)
    m.add(low, "crinkle")
    m.add(high, "crinkle")
    m.add(block(-32.4, 32.4, 20.6, 22.6, 38.0, 48.2), "crinkle")
    at = (0, 3.58, 39.83)
    place_on = lambda mesh, zone, **o: leaning(m, mesh, at, -SLOPE, zone, **o)
    edge = [(-36.24, 19.0), (-33.1, 0.0), (33.1, 0.0), (36.24, 19.0)]
    place_on(place(flat(sg.LineString(edge).buffer(0.17, 3, join_style="mitre"), print=False), at=(0, 0, 0.03)), "matte", seen="hero", shade="point")
    lift = lambda shape: place(even(shape) if m.hero else flat(shape.simplify(0.05), print=False), at=(0, 0, 0.05))
    place_on(lift(professional()), "inkmodel", shade="point")
    words = fitted([("MAMIYA", -18.9, -8.4), ("CAMERA", -6.0, 5.0), ("CO.,", 7.3, 12.8), ("LTD.", 15.0, 20.6)], 1.85, "Archivo", wght=640, spacing=0.5)
    place_on(lift(move(words, 0, 5.9)), "inkmaker", seen="hero", shade="point")
    # Socket for a cable release
    m.turn([(4.4, -1.0), (4.4, 0.25), (4.1, 0.5), (3.6, 0.5), (3.6, 0)], "crinkle", at=(-27.2, 8.3, 41.7), segments=32)
    m.turn([(3.3, 0), (3.3, 6.2)], "black", at=(-27.35, 8.1, 42.0), segments=40, bevel=0)
    m.turn([(3.3, 5.6), (3.45, 5.9), (3.45, 7.3), (3.2, 7.6), (1.75, 7.6), (1.45, 7.3), (1.45, 4.0)], "bright", at=(-27.45, 8.05, 42.0), segments=32)
    m.turn([(1.44, 7.0), (1.3, 6.8), (1.44, 6.6), (1.3, 6.4), (1.44, 6.2), (1.3, 6.0), (1.44, 5.8), (1.3, 5.6), (1.4, 5.0), (0, 5.0)], "nickel", at=(-27.45, 8.05, 42.0), segments=24, bevel=0, seen="hero")


def underside(m):
    """What the foot shows from below: the thread for a tripod in a disc of leather, two sockets, screws, the hinge of the door."""
    hinge = ((-38.4, -25.5), (-25.3, -8.8), (5.9, 21.1), (21.3, 38.5)) if m.hero else ((-38.4, 38.5),)
    for x0, x1 in hinge:
        m.turn([(0, 0), (2.4, 0), (2.4, x1 - x0), (0, x1 - x0)], "chrome", at=(x0, 2.9, -31.4), axis="x", bevel=0.1, segments=24 if m.hero else 8)
    if not m.hero:
        return
    below = lambda shape, x, z, low, zone: m.mesh(place(even(shape), at=(x, -low, z), axis="-y"), zone, shade="point")
    m.mesh(place(even(disc(1.7, segments=6)), at=(38.53, 2.9, -31.4), axis="x"), "void", shade="point")
    for x0, x1 in ((24.0, 38.4), (-22.0, -8.9)):
        m.add(block(x0, x1, 2.2, 2.7, -30.0, -26.8), "chrome")
    # Tab that opens the door, and the bridge it hangs on
    tab, bridge = block(-7.0, 7.5, 1.2, 5.0, -28.2, -21.5), block(-8.6, 5.7, 1.0, 5.0, -33.4, -28.0)
    tab = soft(tab, [e for x in (-7.0, 7.5) for e in edges_in(tab, x=(x, x), z=(-21.5, None))], 1.1)
    m.add(soft(tab, edges_at(tab, 1.2), 0.6), "chrome")
    m.add(soft(bridge, edges_at(bridge, 1.0), 0.4), "chrome")
    o = dict(at=(0, 0, 14.6), axis="-y", bevel=0)
    m.turn([(12.4, -0.3), (12.4, 0.02), (12.35, 0.06), (11.6, 0.06), (11.55, 0.02), (11.55, -0.3)], "chrome", segments=80, **o)
    below(disc(11.6, segments=20).difference(disc(6.2, segments=14)), 0, 14.6, 0.035, "skin")
    m.turn([(6.25, -0.3), (6.25, 0.04), (6.2, 0.07), (4.7, 0.07), (4.55, -0.08), (3.5, -0.25), (3.2, -0.8)], "bright", segments=56, **o)
    m.turn([*((3.2 - 0.42 * (i % 2), -0.8 - 0.64 * i) for i in range(12)), (2.7, -8.3), (0, -8.3)], "nickel", segments=28, **o)
    for x in (-25.1, 25.3):
        m.turn([(3.55, -0.3), (3.55, 0.05), (3.4, 0.18), (3.0, 0.18), (2.7, 0.0), (1.75, -1.7), (1.7, -4.4), (0, -4.4)], "gloss", segments=30, **{**o, "at": (x, 0, 14.6)})
    m.turn([(2.6, 0), (2.1, 0.07), (1.2, 0.12), (0, 0.14)], "crinkle", segments=32, **{**o, "at": (-0.2, 0, -10.8)})
    arm = sg.box(-0.95, -0.17, 0.95, 0.17)
    cross = arm.union(shapely.affinity.rotate(arm, 90, origin=(0, 0)))
    for i, (x, z) in enumerate(((25.5, 24.9), (-25.0, 24.7), (25.3, -10.5), (-25.1, -10.6), (29.7, -24.4), (-25.4, -25.0))):
        below(disc(1.6, segments=7), x, z, 0.02, "void")
        below(disc(1.45, segments=7), x, z, 0.04, "gloss")
        below(shapely.affinity.rotate(cross, 10 + 23 * i, origin=(0, 0)), x, z, 0.06, "void")


def corners(x0, y0, x1, y1, r, steps=4):
    """A rectangle with its own radius at each corner: lower left, lower right, upper right, upper left."""
    out = []
    for (cx, cy), a, q in (((x0, y0), 180, r[0]), ((x1, y0), 270, r[1]), ((x1, y1), 0, r[2]), ((x0, y1), 90, r[3])):
        mx, my = cx + (q if cx == x0 else -q), cy + (q if cy == y0 else -q)
        out += [(mx + q * math.cos(math.radians(a + t)), my + q * math.sin(math.radians(a + t))) for t in np.linspace(0, 90, steps + 1)] if q else [(cx, cy)]
    return sg.Polygon(out)


def professional():
    """The word on the foot in its square letters, measured along the slope from the lower edge of the plate."""
    y0, x1, top = 9.8, 14.2, 16.05  # baseline, height of the small letters and of the tall ones
    r, box = 1.15, sg.box
    round_o = lambda a, b: corners(a, y0, b, x1, (r, r, r, r)).difference(corners(a + 0.98, y0 + 1.12, b - 0.98, x1 - 1.12, (0.2,) * 4))
    s = lambda a, b: corners(a, y0, b, x1, (0.25, r, 0.25, r)).difference(box(a + 0.95, 12.45, b + 1, 12.95)).difference(box(a - 1, 10.95, b - 0.95, 11.35))
    letters = [
        box(-22.65, y0, -21.62, top), corners(-22.65, 13.1, -17.4, top, (0, 0.9, 1.4, 0.2)).difference(corners(-21.62, 14.25, -18.4, 14.95, (0, 0.2, 0.3, 0))),
        corners(-17.1, y0, -14.5, x1, (0.1, 0.1, 0.25, r)).difference(box(-16.07, y0 - 1, -14, 13.1)),
        round_o(-14.15, -9.62),
        corners(-9.3, y0, -6.5, top, (0.1, 0.1, 0.25, 1.4)).difference(box(-8.27, y0 - 1, -6, 13.12)).difference(box(-8.27, x1, -6, 14.95)),
        corners(-6.2, y0, -2.2, x1, (r, 0.2, r, 0.35)).difference(box(-5.22, 12.45, -3.2, 12.95)).difference(box(-5.22, 10.95, -1, 11.35)),
        s(-1.9, 2.2), s(2.5, 6.6),
        box(6.9, y0, 7.97, x1), box(6.95, 14.95, 8.02, top),
        round_o(8.25, 12.8),
        corners(13.1, y0, 17.3, x1, (0.1, 0.1, r, 0.2)).difference(box(14.13, y0 - 1, 16.27, 13.08)),
        corners(17.6, y0, 21.8, x1, (r, 0.2, r, 0.25)).difference(box(16, 12.45, 20.82, 12.95)).difference(box(18.58, 10.95, 20.82, 11.35)),
        box(22.1, y0, 23.2, top),
    ]
    return shapely.ops.unary_union(letters)


def fitted(items, height, font, **style):
    """Words stretched to fill the given (from, to) along a line, standing on y = 0."""
    out = []
    for text, x0, x1 in items:
        g = lettering(text, height, font, **style)
        a, b, c, _ = g.bounds
        g = shapely.affinity.scale(g, (x1 - x0) / (c - a), 1, origin=(a, 0))
        out.append(shapely.affinity.translate(g, x0 - a, height / 2))
    return shapely.ops.unary_union(out)


# -- Lenses ----------------------------------------------------------------


def lens_board(m):
    """One board carries both lenses: square at the top, round around the shutter."""
    half = [(0.0, 142.0), (9.0, 141.6), (14.0, 141.2), (18.6, 141.0), (21.4, 140.1), (23.5, 138.2), (24.3, 135.4), (24.3, 107.0), (23.9, 105.4), (22.0, 104.0), (20.3, 101.9), (19.3, 99.2), (19.2, 96.6), (20.2, 93.8), (22.6, 91.0), (26.8, 86.4), (29.6, 80.6), (31.2, 74.0), (31.7, 67.0), (31.2, 60.0), (28.9, 53.0), (24.7, 47.2), (19.0, 42.4), (15.8, 40.6), (15.6, 37.0)]
    outline = sg.Polygon([*half, *[(-x, y) for x, y in half[::-1]]])
    m.mesh(place(pressed(outline, [(0, 0), *bead(3.5, 0.6, 3)]), at=(0, 0, 31)), "barrel")
    m.mesh(place(pressed(sg.box(-13.8, 31.4, 15.6, 41).buffer(-0.5, 2).buffer(0.5, 2), [(0, 0), *bead(1.3, 0.25, 1)]), at=(0, 0, 30.6)), "black")
    # Fields with grain on both sides of the viewing lens
    pads = sg.box(-23.3, 105.8, 23.3, 140.1).buffer(-4.5, 5).buffer(4.5, 5).difference(sg.box(-9.0, 118, 8.6, 150)).difference(disc(20.0, VIEW)).buffer(-1.6, 4).buffer(1.6, 4)
    m.mesh(place(pressed(pads, [(0, 0), *bead(0.2, 0.1, 1)]), at=(0, 0, 34.48)), "crinkle", seen="hero")
    # Thin rod in front of the covering
    wire(m, [(-37.0, 35.6, 32.0), (-18.0, 35.9, 32.0), (0.0, 36.2, 32.0)], 0.5, "bright", seen="hero")
    # Collar around the viewing lens that the wire presses on
    a = np.radians(np.linspace(68, 112, 23))
    collar = sg.Polygon([*((25.6 * math.cos(t), 117 + 25.6 * math.sin(t)) for t in a), *((21.0 * math.cos(t), 117 + 21.0 * math.sin(t)) for t in a[::-1])])
    m.mesh(place(pressed(collar, [(0, 0), *bead(3.0, 0.4, 2)]), at=(0, 0, 33)), "barrel")


def flash_socket(m):
    """Socket for the flash cord on a bent bracket. Its disc faces up and to the right, away from the lens."""
    turn = math.radians(23)
    c, s = math.cos(turn), math.sin(turn)
    at = np.array([17.2, 134.3, 0.0])
    out = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])  # x away from the lens, y along the bracket, z to the front
    half = lambda r: sg.Point(0, 0).buffer(r, 16 if m.hero else 4).intersection(sg.box(-1.1, -9, 9, 9))
    m.mesh(place(pressed(half(5.4), [(34.4, 0), (35.0, 0)]), at=at, matrix=out), "brass", seen="hero")
    m.mesh(place(pressed(half(5.25), [(34.9, 0), *bead(35.5, 0.1, 1)]), at=at, matrix=out), "nickel")
    stand = np.column_stack([out[:, 1], out[:, 2], out[:, 0]])  # drawn in (along the bracket, forward)
    arch = sg.Point(0, 42.2).buffer(5.1, 16 if m.hero else 4).union(sg.box(-5.1, 34.6, 5.1, 42.2)).buffer(-0.5).buffer(0.5)
    m.mesh(place(pressed(arch, [(-1.1, 0), (-0.1, 0)]), at=at, matrix=stand), "brass")
    m.mesh(place(place(flat(arch, print=False), at=(0, 0, 0), matrix=np.diag([-1.0, 1, -1])), at=at + out[:, 0] * -1.1, matrix=stand), "brass", seen="hero")
    socket = [(4.9, 0), (4.9, 1.45), (4.7, 1.65), (1.55, 1.65), (1.5, 1.8), (1.5, 5.3), (1.38, 5.4), (1.05, 5.4), (1.05, 4.6)]
    v, n, f = lathe(socket, segments=44 if m.hero else 10, bevel=0 if kit._shelf else 0.05)
    m.mesh(place((v + [0, 42.2, 0], n, f), at=at, matrix=stand), "nickel", turned=(at + out @ [0, 0, 42.2], out[:, 0], 0.4))
    m.mesh(place(lathe([(1.05, 4.8), (0.5, 4.8), (0.45, 5.3), (0, 5.3)], segments=16, bevel=0), at=at + out[:, 2] * 42.2, matrix=stand), "void", seen="hero", shade="point")
    for y in (-3.4, 3.4):
        m.mesh(place(screw(1.25, height=0.45, turn=60, dome=0.25), at=at + out @ [2.5, y, 35.5], matrix=out), "nickel", seen="hero", shade="point")


def barrel_front(m, at):
    """The front rim is the same on both lenses: chrome edge, thread, the ring with the name, fine steps down to the glass."""
    opts = dict(at=(*at, 0), segments=96 if m.hero else None)
    m.turn([(24.0, 60.9), (24.0, 61.85), (23.85, 62.0), (23.2, 62.0), (23.05, 61.8)], "turned", bevel=0.03, marks=0.3, **opts)
    m.turn([(22.6, 54.2), (22.9, 56.4), (23.95, 57.1), (23.95, 60.9)], "barrel", bevel=0.12, **opts)
    thread = [(23.06, 61.8)] + [(23.05 - 0.13 * i - (0.16 if j else 0), 61.6 - 0.35 * i - (0.17 if j else 0)) for i in range(6) for j in (0, 1)] + [(22.15, 59.5), (22.0, 59.4)]
    inside = {**opts, "segments": 72 if m.hero else None}
    m.turn(thread if m.hero else [thread[0], thread[-1]], "barrel", bevel=0, marks=0, **inside)
    m.turn([(22.02, 59.4), (17.25, 55.0)], "ring", bevel=0, marks=0, at=(*at, 0), segments=120 if m.hero else None)
    steps = [(17.25, 55.0), (17.0, 54.6)]
    for i in range(7):
        r, z = 16.9 - 0.34 * i, 54.4 - 0.36 * i
        steps += [(r, z), (r - 0.2, z), (r - 0.22, z - 0.26)]
    steps += [(14.6, 51.6), (14.2, 50.2), (13.45, 48.6), (13.35, 47.4)]
    m.turn(steps if m.hero else [steps[0], (14.6, 51.6), (13.35, 47.4)], "barrel", bevel=0, marks=0.2, **inside)


def ring_letters(m, at, text, angles, zone):
    """Letters engraved in the ring with the name, each at its measured place. They read clockwise."""
    slope = (59.4 - 55.0) / (22.02 - 17.25)
    tilt = math.degrees(math.atan(slope))
    for sign, angle in zip(text, angles):
        shape = engraved(sign, 1.8, 0.3)
        m.mesh(place(ring_text(shape, 19.6, 55.0 + (19.6 - 17.25) * slope + 0.05 * math.hypot(1, slope), at_angle=angle, tilt=tilt), at=(*at, 0)), zone, seen="hero", shade="point")


def notches(m, at, angles, small):
    """Slots for the spanner in the ring with the name."""
    slope = (59.4 - 55.0) / (22.02 - 17.25)
    tilt = math.degrees(math.atan(slope))
    for angle, r, w, h in [*((a, 21.4, 1.1, 1.3) for a in angles), *((a, 17.45, 0.8, 0.7) for a in small)]:
        m.mesh(place(ring_text(sg.box(-w / 2, -h / 2, w / 2, h / 2), r, 55.0 + (r - 17.25) * slope + 0.04, at_angle=angle, tilt=tilt), at=(*at, 0)), "void", seen="hero", shade="point")


def scale(m, at, radius, z, items, height, step, zone, stroke=0.3):
    """Figures that read from the front to the rear along the barrel, their tops counterclockwise. step is from digit to digit."""
    for angle, text in items:
        parts, x = [], 0.0
        for sign in text:
            if sign == ".":
                parts.append(sg.box(x - step / 2 - 0.04, -height / 2, x - step / 2 + 0.22, -height / 2 + 0.3))
                x += 0.26
                continue
            g = engraved(sign, height, stroke)
            a, _, c, _ = g.bounds
            wide = min(step - 0.24, 1.2) if sign != "1" else c - a
            g = shapely.affinity.scale(g, wide / max(c - a, 0.05), 1, origin=((a + c) / 2, 0))
            parts.append(shapely.affinity.translate(g, x - (a + c) / 2, 0))
            x += step
        shape = shapely.ops.unary_union(parts)
        a, _, c, _ = shape.bounds
        # Reading direction toward the body, tops counterclockwise
        shape = shapely.affinity.rotate(shapely.affinity.translate(shape, -(a + c) / 2, 0), -90, origin=(0, 0))
        m.mesh(place(around(shape, radius, z, at_angle=angle), at=(*at, 0)), zone, seen="hero", shade="point")


def taking_lens(m):
    at = TAKE
    opts = dict(at=(*at, 0), segments=112 if m.hero else None)
    barrel_front(m, at)
    # The ring for the aperture, a thin ring with the index, the ring for the speeds with its teeth
    m.turn([(28.2, 36.0), (28.2, 41.4)], "barrel", bevel=0, **opts)
    speeds = [(28.2, 47.5), (27.7, 47.55), (27.7, 47.9), (28.05, 47.95), (28.2, 48.1), (28.2, 49.0), (28.05, 49.15), (26.7, 49.2), (26.7, 49.4), (27.0, 49.45), (27.1, 49.6), (27.1, 53.6), (26.75, 53.95), (26.35, 53.95), (26.2, 53.5), (25.9, 53.3), (25.7, 53.55), (23.4, 53.9), (22.6, 54.5)]
    m.turn(speeds if m.hero else [(28.2, 47.5), (28.2, 49.1), (26.7, 49.2), (27.1, 49.6), (27.1, 53.6), (26.3, 53.95), (25.7, 53.5), (22.6, 54.5)], "barrel", bevel=0, marks=0.3, **{**opts, "segments": 80 if m.hero else None})
    r, depth = 29.1, 0.55
    if m.hero:
        count, line = 175, []
        for i in range(count):
            a = 360 * i / count
            if 50.5 < a < 316.5:
                line += [(r - depth * (1 - h), a + 360 * t / count) for t, h in ((-0.3, 1), (0.2, 1), (0.32, 0), (0.58, 0))]
            else:
                line.append((r, a))
        teeth = sg.Polygon([(q * math.cos(math.radians(a)), q * math.sin(math.radians(a))) for q, a in line]).difference(sg.Point(0, 0).buffer(28.1, 24))
        m.mesh(place(pressed(teeth, [(41.3, 0), (47.3, 0), (47.5, 0.2)], smooth=30), at=(*at, 0)), "barrel")
    else:
        m.turn([(29.0, 41.3), (29.0, 47.5), (27.7, 47.5)], "barrel", **opts)
    speeds = ["B", "1", "2", "4", "8", "15", "30", "60", "125", "250", "500"]
    scale(m, at, r, 45.15, [(42.7 - 7.6 * i, t) for i, t in enumerate(speeds)], 2.9, 1.3, "lensink", 0.32)
    stops = ["2.8", "4", "5.6", "8", "11", "16", "22", "32"]
    scale(m, at, 27.1, 51.6, [(33.1 + 7.72 * i, t) for i, t in enumerate(stops)], 2.8, 1.35, "lensink", 0.32)
    for i in range(len(stops)):
        m.mesh(place(around(slot2d(0.6, 0.85, 0.28), 27.1, 49.95, at_angle=33.1 + 7.72 * i), at=(*at, 0)), "lensink", seen="hero", shade="point")
    m.mesh(place(around(sg.box(-0.55, -0.5, 0.55, 0.5), 28.2, 48.58, at_angle=34.2), at=(*at, 0)), "red", seen="hero", shade="point")
    m.mesh(place(around(fitted([("SEIKO", -4.35, 4.35)], 1.75, "Rokkitt", wght=480), 27.1, 50.45, at_angle=-68.6), at=(*at, 0)), "lensink", seen="hero", shade="point")
    ring_letters(m, at, "MAMIYA-SEKOR", (94.1, 85.5, 78.2, 71.3, 65.1, 59.2, 50.8, 43.3, 36.3, 29.0, 21.3, 13.9), "inkmakerlens")
    ring_letters(m, at, "1:2.8", (316.0, 309.3, 302.0, 296.7, 292.5), "inkmodellens")
    ring_letters(m, at, "f=80mm", (267.8, 259.7, 252.0, 244.5, 236.7, 228.3), "inkmodellens")
    ring_letters(m, at, "No.684295", (202.9, 196.7, 193.3, 186.3, 179.6, 172.6, 165.4, 159.2, 152.2), "inkmodellens")
    notches(m, at, (142.6, 323.8), (208.9, 32.3))
    glass(m, Glass(at=(*at, 47.5), radius=18, depth=9, iris=13.2, blades=24, coats=AMBER, strength=1.3), 13.4, 2.2)
    shutter_levers(m)


AMBER = ("#bfa886", "#d4ba95", "#e7cfaa")


def shutter_levers(m):
    """The small levers around the shutter."""
    # Cocking lever, painted grey, and the black tab of the aperture ring
    tongue = sg.Polygon(curve([(-15.0, 95.0), (-20.5, 96.6), (-23.4, 97.2), (-25.4, 96.8), (-26.1, 95.4), (-25.5, 93.8), (-23.6, 92.4), (-19.4, 89.4), (-16.0, 87.0)], 3))
    m.mesh(place(pressed(tongue, [(40.0, 0), *bead(41.3, 0.35, 2)])), "silver")
    tab = sg.Polygon(curve([(-20.0, 56.4), (-25.6, 54.6), (-29.4, 52.9), (-30.9, 51.2), (-30.8, 49.3), (-29.4, 47.8), (-27.2, 47.4), (-23.0, 48.6), (-18.0, 51.0)], 3))
    m.mesh(place(pressed(tab, [(48.6, 0), *bead(50.6, 0.5, 3)])), "barrel")
    # Self timer: a fluted cap with a blue disc on a thin arm
    x, y = 32.7, 74.1
    m.mesh(place(pressed(lever2d((x, y), 2.75, (31.0, 68.4), 2.3), [(41.6, 0), *bead(42.4, 0.15, 1)])), "nickel")
    knurl(m, [(2.35, 42.4), (2.55, 42.7), (2.55, 49.0), (2.35, 49.4), (1.75, 49.5), (1.7, 49.42)], "nickel", (22, 0.32, 43.0, 48.6, "round"), 44, at=(x, y, 0))
    m.turn([(2.45, 48.7), (2.55, 48.8), (2.55, 49.15), (2.4, 49.5), (1.8, 49.56), (1.7, 49.45)], "white", at=(x, y, 0), segments=44, seen="hero")
    m.mesh(place(flat(disc(1.75, segments=12), print=False), at=(x, y, 49.46)), "blue", shade="point")
    # Switch for the flash contact
    m.turn([(1.5, -2.2), (1.65, -2.0), (1.65, -0.2), (1.45, 0), (0, 0)], "nickel", at=(23.1, 88.0, 37.4), axis="z", segments=20, bevel=0.1, seen="shelf")
    if m.hero:
        way = _unit(np.array([[0.62, 0.52, 0.59]]))[0]
        side = _unit(np.cross(way, [0, 0, 1.0])[None])[0]
        turn = np.column_stack([side, np.cross(way, side), way])
        m.mesh(place(pressed(cog(20, 1.7, 0.25, "round"), [(-2.6, 0), (-0.25, 0), (0, 0.25)]), at=(23.1, 88.0, 37.4), matrix=turn), "nickel", shade="point")
        for sign, angle in (("M", 41.7), ("X", 34.2)):
            shape = shapely.affinity.rotate(engraved(sign, 2.0, 0.32), -90, origin=(0, 0))
            m.mesh(place(around(shape, 28.2, 37.6, at_angle=angle), at=(*TAKE, 0)), "lensink", shade="point")
        a = math.radians(71.5)
        ring = place(lathe([(1.5, 0), (1.5, 0.25), (0.9, 0.3), (0.8, 0.05), (0, 0.05)], segments=24, bevel=0.03), at=(28.1 * math.cos(a), 67 + 28.1 * math.sin(a), 37.6), matrix=np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]]))
        m.mesh(ring, "black", shade="point")


def viewing_lens(m):
    at = VIEW
    opts = dict(at=(*at, 0), segments=96 if m.hero else None)
    barrel_front(m, at)
    line = lambda z: [(21.0, z - 0.12), (20.85, z - 0.06), (20.85, z + 0.06), (21.0, z + 0.12)]
    m.turn([(21.0, 34.0), *(line(49.6) + line(50.2) if m.hero else []), (21.0, 54.2), (22.6, 54.2)], "barrel", bevel=0, marks=0.3, **opts)
    write = lambda sign, angle, z, h, stroke=0.24: m.mesh(place(around(shapely.affinity.rotate(engraved(sign, h, stroke), 180, origin=(0, 0)), 21.0, z, at_angle=angle), at=(*at, 0)), "lensink", seen="hero", shade="point")
    # The words read for someone who holds the camera, so they stand on their heads from the front
    for sign, angle in (("8", 86.2), ("0", 93.7)):
        write(sign, angle, 46.4, 3.0, 0.32)
    for sign, angle in zip("LENS", (81.1, 86.7, 92.2, 98.1)):
        write(sign, angle, 41.0, 1.8)
    for sign, angle in zip("MADEINJAPAN", (63.1, 68.8, 72.8, 76.7, 87.8, 91.3, 100.5, 104.6, 109.1, 113.5, 118.0)):
        write(sign, angle, 37.9, 1.7)
    for angle, z in ((49.3, 45.7), (57.2, 45.7), (51.2, 40.0), (59.6, 40.0)):
        m.mesh(place(around(slot2d(0.4, 1.0, 0.18), 21.0, z, at_angle=angle), at=(*at, 0)), "lensink", seen="hero", shade="point")
    ring_letters(m, at, "MAMIYA-SEKOR", (206.5, 198.3, 190.2, 183.8, 177.6, 171.0, 162.9, 154.8, 146.7, 138.9, 131.0, 123.0), "inkmakerlens")
    ring_letters(m, at, "1:2.8", (69.3, 62.0, 55.7, 51.0, 46.7), "inkmodellens")
    ring_letters(m, at, "f=80mm", (23.2, 15.3, 7.6, 1.0, 353.8, 345.1), "inkmodellens")
    ring_letters(m, at, "No.681370", (318.6, 311.6, 307.5, 303.8, 297.0, 289.8, 282.2, 275.0, 267.7), "inkmodellens")
    notches(m, at, (76.3, 255.5), (199.0,))
    glass(m, Glass(at=(*at, 47.5), radius=18, depth=9, iris=13.2, blades=24, coats=AMBER, strength=1.3), 13.4, 2.2)


def glass(m, spec, radius, bulge):
    """A front element whose inside is drawn larger than the opening, as the element behind it is nearly as wide."""
    m.glass.append(spec)
    zone = f"glass{len(m.glass) - 1}"
    m.zones[zone] = "glass"
    rings = 10 if m.hero else 3
    profile = [(radius * i / rings, bulge * (1 - (i / rings) ** 2)) for i in range(rings, -1, -1)]
    m.mesh(place(lathe(profile, segments=72 if m.hero else 24, bevel=0, smooth=180), at=spec.at), zone, shade="point")


# -- Sides -----------------------------------------------------------------


def focus_knobs(m):
    """The large knobs low on both sides: broad ribs with round ends, a bright ring and leather on the face."""
    y, z = 21.4, 28.8
    for s, first in ((1, 13.0), (-1, 9.5)):
        o = dict(at=(s * SIDE, y, z), axis="x" if s > 0 else "-x")
        m.turn([(7.0, -2.0), (7.0, 2.3)], "bright", bevel=0, seen="hero", **o)
        m.turn([(7.6, 2.25), (7.6, 3.3), (6.0, 3.3)], "black", bevel=0.1, **o)
        m.turn([(6.0, 3.3), (6.0, 5.3)], "bright", bevel=0, seen="hero", **o)
        if m.hero:
            m.turn([(5.8, 5.2), (15.5, 5.2), (15.5, 14.05), (15.05, 14.55), (15.0, 14.4)], "knob", bevel=0.1, marks=0, segments=72, **o)
            rib = sg.box(-1.35, 5.2, 1.35, 12.85).union(sg.Point(0, 12.85).buffer(1.35, 5))
            rib = pressed(rib, [(-0.05, 0), (0.58, 0.1), (0.9, 0.85)], smooth=60)
            ribs = [curl(rib, 15.5, 180 - a if s > 0 else a) for a in first + 15.0 * np.arange(24)]
            aside(m, merge(ribs), s, (SIDE, y, z), "knob", shade="point")
        else:
            aside(m, pressed(cog(24, 16.3, 0.9, "flat"), [(5.2, 0), (14.4, 0)], smooth=30), s, (SIDE, y, z), "knob")
        m.turn([(15.05, 14.35), (15.05, 14.6), (14.92, 14.7), (14.4, 14.7), (14.3, 14.6), (14.3, 14.2)], "white", bevel=0.04, segments=72 if m.hero else 18, **o)
        aside(m, pressed(disc(14.32), [(14.2, 0), (14.5, 0), (14.58, 0.1)] if m.hero else [(14.2, 0), (14.58, 0)]), s, (SIDE, y, z), "disc")


def spool_knobs(m):
    """The two knobs that are pulled out to change the film."""
    for y, z, face in ((19.5, -32.0, 50.9), (112.15, -32.3, 54.0)):
        o = dict(at=(SIDE, y, z), axis="x")
        h = face - SIDE
        m.turn([(9.15, -0.1), (9.15, 0.6), (8.9, 0.85), (8.35, 0.85)], "bright", bevel=0.08, seen="hero", segments=48, **o)
        m.turn([(8.3, 0), (8.3, h - 3.25), (8.6, h - 3.15), (8.6, h - 0.45), (8.4, h - 0.3)], "knob", bevel=0.05, segments=48 if m.hero else 14, **o)
        if m.hero:
            m.mesh(place(diamonds(8.95, h - 3.15, h - 0.45, 56, 0.35, rows=3), **o), "knob", shade="point")
        m.turn([(8.7, h - 0.5), (8.7, h - 0.1), (8.55, h), (8.0, h), (7.9, h - 0.1), (7.9, h - 0.5)], "white", bevel=0.04, segments=56 if m.hero else 14, **o)
        aside(m, pressed(disc(7.92), [(h - 0.5, 0), (h - 0.15, 0), (h - 0.08, 0.08)] if m.hero else [(h - 0.5, 0), (h - 0.08, 0)]), 1, (SIDE, y, z), "disc")


def film_dial(m):
    """Dial for the film, with the lenses on a blue disc around a ribbed knob."""
    y, z = 85.6, -24.2
    at = (SIDE, y, z)
    o = dict(at=at, axis="x")
    knurl(m, [(15.8, -0.1), (16.0, 0.05), (16.0, 3.45), (15.75, 3.65), (15.6, 3.7)], "black", (130, 0.4, 0.1, 3.4, "v"), 96, **o)
    m.turn([(15.65, 3.5), (15.65, 4.15), (15.5, 4.3), (15.0, 4.3), (14.88, 4.15), (14.88, 3.3)], "silver", bevel=0.05, segments=96 if m.hero else 18, **o)
    m.turn([(14.9, 3.35), (13.8, 3.35)], "matte", bevel=0, seen="hero", **o)
    m.turn([(14.9 if kit._shelf else 13.95, 3.2), (13.9, 3.95), (13.8, 4.0), (9.0, 4.0)], "blue", bevel=0.03 if m.hero else 0, segments=80 if m.hero else 18, **o)
    ribs = cog(56, 10.2, 0.45, "round") if m.hero else sg.Point(0, 0).buffer(10.0, 4)
    aside(m, drawn(ribs, [(3.9, 1.0), (9.55, 0.918), (9.8, 0.895)], cap=False), 1, at, "chrome")
    m.turn([(9.15, 9.72), (9.1, 9.85), (8.87, 9.85), (8.8, 9.65)], "chrome", bevel=0.03, segments=64 if m.hero else 16, **o)
    m.turn([(8.85, 9.72), (0, 9.72)], "knob", bevel=0, marks=0, segments=64 if m.hero else 16, **o)
    put = lambda mesh, zone, **k: aside(m, mesh, 1, at, zone, shade="point", **k)
    arrow = shapely.affinity.rotate(sg.Polygon([(6.0, -1.0), (8.6, 0), (6.0, 1.0)]), 32, origin=(0, 0))
    put(place(flat(arrow, print=False), at=(0, 0, 9.76)), "dialink")
    if not m.hero:
        return
    write = lambda text, height, r, angle, zone="dialink", **k: put(ring_text(lettering(text, height, "BarlowCondensed-Medium", **{"bold": 0.12, "spacing": 0.12, **k}), r, 4.0, at_angle=angle), zone)
    write("ASA", 1.1, 11.75, 73.6)
    write("LOCK", 1.75, 11.5, 36, spacing=0.3)
    write("UNLOCK", 1.75, 11.5, 153, spacing=0.3)
    for text, angle in (("180", -34.6), ("135", -54.0), ("105", -92.0), ("80", -148.5)):
        write(text, 1.75, 11.9, angle, bold=0.2)
    for text, angle, wide in (("250", -21.6, 2.9), ("55", -161.6, 2.4)):
        put(ring_text(slot2d(wide, 2.15, 0.12), 11.9, 4.0, at_angle=angle), "dialink")
        write(text, 1.65, 11.9, angle, "inkblack")
    # Window with the film speed, the hole beside it, the red mark on the rim
    field = lambda r0, r1, a0, a1: sg.Polygon([*((r1 * math.cos(math.radians(a)), r1 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 9)), *((r0 * math.cos(math.radians(a)), r0 * math.sin(math.radians(a))) for a in np.linspace(a1, a0, 9))])
    put(place(even(field(11.6, 13.85, 80, 104)), at=(0, 0, 4.03)), "dialink")
    put(place(ring_text(lettering("40", 1.75, "BarlowCondensed-Medium", bold=0.05, spacing=0.1), 12.9, 4.03, at_angle=86.5), at=(0, 0, 0)), "inkblack")
    for a0, a1 in ((93.8, 95.6), (98.0, 100.2), (102.6, 104.2)):
        put(place(even(field(11.75, 13.85, a0, a1)), at=(0, 0, 4.06)), "inkblack")
    put(place(even(disc(1.3, at=(12.45 * math.cos(math.radians(115.5)), 12.45 * math.sin(math.radians(115.5))), segments=20)), at=(0, 0, 4.03)), "inkblack")
    put(place(even(disc(1.0, at=(12.55 * math.cos(math.radians(116.3)), 12.55 * math.sin(math.radians(116.3))), segments=20)), at=(0, 0, 4.06)), "dialink")
    put(place(even(field(14.0, 14.85, -85, -60)), at=(0, 0, 3.7)), "silver")
    put(around(sg.box(-0.25, -1.3, 0.25, 1.3), 16.0, 2.2, at_angle=-145.7), "red")
    put(place(even(field(15.62, 15.95, -146.7, -144.7)), at=(0, 0, 3.72)), "red")


def scale_frame(m):
    """Raised frame low on the right side, with leather inside and the window for the lens scale."""
    put = lambda mesh, zone, **o: aside(m, mesh, 1, (0, 0, 0), zone, **o)
    rows = [(-23.6, 47.9, 44.3, 65.5, 1.4, 46.9), (-23.5, 48.0, 43.6, 65.4, 1.3, 47.4), (-23.3, 48.25, 40.4, 65.15, 1.1, 48.9), (-23.0, 48.6, 40.0, 64.8, 0.9, 49.1), (-22.3, 49.3, 39.3, 64.1, 0.7, 49.1), (-22.05, 49.55, 39.05, 63.85, 0.5, 48.9), (-22.0, 49.6, 39.0, 63.8, 0.5, 48.0)]
    put(trays(rows if m.hero else rows[::2], cap=False), "black")
    put(pressed(sg.box(-21.95, 49.65, 38.95, 63.75).buffer(-0.4).buffer(0.4), [(47.9, 0), (48.05, 0), (48.15, 0.15)]), "skin")
    window = [(-0.43, 53.3, 22.45, 59.7, 0.3, 48.1), (-0.43, 53.3, 22.45, 59.7, 0.3, 48.5), (-0.3, 53.45, 22.3, 59.55, 0.25, 48.6), (0.05, 53.8, 21.95, 59.2, 0.15, 48.6), (0.55, 54.35, 21.45, 58.65, 0.05, 48.3)]
    put(trays(window if m.hero else window[::2], cap=False), "silver")
    put(place(flat(sg.box(0.5, 54.3, 21.5, 58.7), print=False), at=(0, 0, 48.32)), "paper")


def accessory_shoe(m):
    """The shoe for a flash or a grip: a black plate with two rails open toward the front."""
    m.add(block(46.0, 47.3, 95.4, 118.3, 2.2, 23.6), "black")
    for y0, y1, lip0, lip1 in ((117.15, 117.8, 113.45, 117.8), (96.75, 97.4, 96.75, 100.35)):
        rail = block(46.9, 51.25, y0, y1, 2.5, 22.5) + block(50.65, 51.25, lip0, lip1, 2.5, 22.5)
        m.add(soft(rail, edges_in(rail, x=(51.2, 51.3)), 0.25), "chrome")
    if m.hero:
        for y0, y1 in ((114.0, 117.2), (97.3, 99.8)):
            m.add(block(47.2, 47.9, y0, y1, 1.4, 4.4), "chrome")
        m.turn([(1.3, 0), (1.3, 2.9)], "nickel", at=(47.25, 107.25, 5.0), axis="x", bevel=0, segments=24)
        m.mesh(place(screw(1.3, height=0.55, turn=50), at=(49.95, 107.25, 5.0), axis="x"), "nickel", shade="point")


def strap_eyes(m):
    """Flat eyes for the strap that come out from under the painted rim."""
    eye = sg.box(43, -6.7, 53, 9.7).union(sg.box(43, -6.7, 48, 9.7))
    eye = sg.box(43, -6.7, 50, 9.7).union(sg.box(46, -3.6, 53, 6.6)).union(disc(3.1, at=(49.9, -3.6), segments=24)).union(disc(3.1, at=(49.9, 6.6), segments=24))
    eye = eye.difference(slot2d(3.6, 12.6, 1.75, at=(49.1, 1.4), segments=6))
    for s in (-1, 1):
        one = plan(shapely.affinity.scale(eye, s, 1, origin=(0, 0)), 137.55, 138.85)
        m.add(soft(one, edges_at(one, 138.85) + edges_at(one, 137.55), 0.22) if m.hero else one, "nickel")
        m.add(block(*sorted((s * 45, s * 47.08)), 138.85, 139.5, -8.2, 11.2), "matte", seen="hero")


def gear_cover(m):
    """Black cover on the chrome plate, open toward the back, with a toothed wheel in its window."""
    line = [(39.75, 38.65), (43.2, 37.8), (44.4, 35.7), (45.1, 33.6), (45.6, 30.0), (45.75, 26.0)]
    box = plan(sg.Polygon([*line, (39.75, 26.0)]), 48.0, 64.3)
    box = soft(box, edges_at(box, 64.3) + edges_at(box, 48.0), 0.7)
    m.add(box - block(41.2, 48, 52.1, 60.6, 20, 33.6), "black")
    m.mesh(place(pressed(cog(14, 5.4, 1.25, "flat"), [(0, 0), *bead(2.4, 0.2, 1)]), at=(42.2, 56.3, 26.9), axis="x"), "chrome", seen="hero", shade="point")


# -- Side with the crank ---------------------------------------------------


def crank_side(m):
    """Raised lines, the plate with the words, the switch, the counter and the pin for the spool."""
    put = lambda mesh, zone, **o: aside(m, mesh, -1, (0, 0, 0), zone, **o)
    cy, cz = 80.5, -12.3
    ring = [(cz + 20.3 * math.cos(math.radians(a)), cy + 20.3 * math.sin(math.radians(a))) for a in np.linspace(90, 347, 40 if m.hero else 12)]
    line = sg.LineString([(23.6, 100.5), (0, 100.6), *ring, (7.8, 75.9), (23.6, 75.9)])
    put(place(flat(line.buffer(0.95, 3), print=False), at=(0, 0, 47.03)), "matte", seen="hero")
    put(pressed(line.buffer(0.62, 3), [(46.9, 0), (47.2, 0), *bead(47.5, 0.25, 2)]), "black")
    if m.hero:
        put(pressed(LABEL.buffer(-0.4).buffer(0.4), [(46.0, 0), (46.5, 0), (46.55, 0.05)]), "black")
        words = fitted([("SINGLE", 0.6, 7.25), ("MULTI", 11.35, 17.3)], 2.1, "ArchivoNarrow", wght=700, spacing=0.14, bold=0.08)
        put(place(even(words), at=(0, 93.7, 46.59)), "ink", shade="point")
    # Switch
    at = (-SIDE, 83.6, 9.2)
    knurl(m, [(5.7, -0.1), (5.9, 0.05), (5.9, 2.8), (5.75, 3.0), (4.62, 3.05)], "chrome", (48, 0.5, 0.0, 2.75, "v"), 56, at=at, axis="-x")
    m.turn([(4.65, 2.85), (4.6, 3.02), (0, 3.02)], "knob", bevel=0.02, marks=0, segments=48 if m.hero else 12, at=at, axis="-x")
    arrow = sg.Polygon([(-2.6, 3.75), (0.1, 1.7), (-1.65, 0.7)])
    aside(m, place(flat(arrow, print=False), at=(0, 0, 3.06)), -1, (SIDE, 83.6, 9.2), "dialink", shade="point")
    # Counter
    x0, y0, x1, y1 = COUNTER.bounds
    rows = [(0, 46.0, 0.2), (0, 46.9, 0.2), (0.12, 47.0, 0.15), (0.75, 47.0, 0.1), (0.95, 46.2, 0.05)]
    put(trays([(x0 + d, y0 + d, x1 - d, y1 - d, r, h) for d, h, r in (rows if m.hero else rows[::2])], cap=False), "silver")
    put(place(flat(sg.box(x0 + 0.8, y0 + 0.8, x1 - 0.8, y1 - 0.8), print=False), at=(0, 0, 46.25 if m.hero else 47.05)), "paper")
    if m.hero:
        put(place(even(move(engraved("0", 2.1, 0.3, width=1.0), x0 + 2.1, 126.2)), at=(0, 0, 46.29)), "pink", shade="point")
        # Hole for the pin that holds the spool
        o = dict(at=(-SIDE, 41.2, -34.4), axis="-x")
        m.turn([(7.35, -0.2), (7.3, 0.25), (7.0, 0.4), (6.3, 0.25), (6.2, -0.5)], "gloss", bevel=0.08, segments=48, **o)
        m.turn([(6.25, -0.4), (5.8, -0.35), (5.6, -1.2)], "bright", bevel=0.05, segments=48, **o)
        m.turn([(5.65, -0.9), (5.5, -4.5), (0, -4.5)], "void", bevel=0, segments=32, **o)


# Outline of the crank seen from the side, x toward the front of the camera, measured from (y 58, z -24)
ARM = [
    (18.55, 20.6), (18.3, 19.2), (17.2, 17.3), (14.6, 13.0), (12.0, 8.5), (8.4, 3.0), (4.65, -2.5), (1.75, -8.0), (-0.5, -12.0), (-2.75, -16.0), (-4.9, -20.0), (-7.2, -24.2), (-8.9, -26.6),
    (-10.0, -27.0), (-12.0, -26.4), (-15.0, -25.0), (-17.6, -22.9), (-18.5, -21.3), (-18.0, -20.2), (-16.6, -18.0), (-15.2, -16.0), (-13.2, -13.0), (-11.25, -9.5), (-9.0, -4.0), (-6.65, 1.0), (-3.9, 6.5), (-1.0, 12.0), (1.35, 17.0), (3.35, 21.5), (5.0, 26.6),
]


def crank(m):
    """The crank, folded down with its knob turned inward, on a bright cone."""
    y, z = 80.0, -12.35
    o = dict(at=(-SIDE, y, z), axis="-x")
    m.turn([(15.8, -0.1), (15.6, 0.35), (12.95, 4.5), (12.8, 4.8), (12.15, 4.8), (12.0, 4.6), (12.0, 2.3)], "bright", bevel=0.12, marks=0.15, segments=112 if m.hero else 24, **o)
    aside(m, pressed(disc(12.03), [(2.0, 0), (2.5, 0), (2.6, 0.1)]), -1, (SIDE, y, z), "skin")
    m.turn([(1.9, 2.5), (1.9, 6.3), (1.6, 6.7), (0, 6.75)], "black", bevel=0.12, segments=28 if m.hero else 8, at=(-SIDE, 88.7, -8.1), axis="-x")
    # The arm in its own directions: along it from the hinge to the tip, across it toward the front, outward
    along, across = np.array([-0.479, -0.878]), np.array([0.878, -0.479])
    u, v = _unit(np.array([[-0.0153, 0, 1.0], [-0.028, 1.0, 0]]))
    turn = np.column_stack([u * along[0] + v * along[1], u * across[0] + v * across[1], np.cross(u, v)])
    origin = np.array([-54.5, 58, -24.0]) + u * 11.8 + v * 23.6
    put = lambda mesh, zone, **k: m.mesh(place(mesh, at=origin, matrix=turn), zone, **k)
    q = np.array(ARM) - [11.8, 23.6]
    outline = sg.Polygon(np.column_stack([q @ along, q @ across])).buffer(0.5, 4).buffer(-1.0, 4).buffer(0.5, 4)
    wave = [(-4, 0.0), (3.4, 0.2), (11.4, 0.5), (19.4, 0.9), (25.0, 0.8), (30.8, 0.2), (36.4, -0.5), (42.1, -1.0), (46.7, -0.9), (51.3, -0.5), (58, 0.0)]
    if not m.hero:
        put(bent(pressed(outline, [(-1.6, 0), (0, 0)]), wave, 24), "chrome")
        return
    slot = sg.box(1.4, -2.9, 5.0, 4.1).buffer(-0.3, 3).buffer(0.3, 3)
    put(bent(pressed(outline.difference(slot), [(-2.0, 0), (-0.75, 0), *bead(0, 0.55, 3)]), wave, 4), "chrome")
    # Rolled tongue in the slot, rivet of the knob
    tongue = [(1.3, 0.12), (2.4, 0.05), (3.4, -0.45), (4.3, -1.5), (4.7, -2.6)]
    grid = np.array([[(x, w, h) for x, h in tongue] for w in (-2.95, 4.15)])
    put(_quads(np.stack([grid[0, :-1], grid[0, 1:], grid[1, 1:], grid[1, :-1]], 1), 60), "chrome", shade="point")
    rivet = (np.array([-9.0, -16.3]) - [11.8, 23.6])
    put(place(lathe([(2.05, -0.3), (2.0, 0.02), (1.7, 0.02), (1.6, -0.12), (1.5, 0.05), (0, 0.12)], segments=32, bevel=0.03), at=(rivet @ along, rivet @ across, -0.92)), "chrome", shade="point")
    # Ears at the hinge with the axle through them, the block below, and the knob that lies in the hole
    ear = sg.Point(1.6, -5.6).buffer(2.5, 8).union(sg.Polygon([(-0.6, -0.4), (9.5, -0.4), (9.0, -1.9), (4.1, -5.8), (-0.8, -5.0)])).difference(sg.Point(1.6, -5.6).buffer(0.95, 8))
    for w, facing in ((-7.25, -1), (6.85, 1)):
        # drawn in (along, outward), its front across the arm
        flip = np.column_stack([[1.0, 0, 0], [0, 0, 1.0], [0, -facing * 1.0, 0]]) if facing < 0 else np.column_stack([[1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
        put(place(pressed(ear, [(-0.55, 0), *bead(0.35, 0.2, 1)]), at=(0, w, 0), matrix=flip), "chrome", shade="point")
    put(place(lathe([(0.9, 0), (0.9, 14.4), (0, 14.4)], segments=16, bevel=0), at=(1.6, -7.4, -5.6), matrix=np.column_stack([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])), "nickel", shade="point")
    put(place(pressed(sg.box(-0.9, -6.2, 8.2, 5.8).buffer(-1).buffer(1), [(-6.2, 0), *bead(-1.4, 0.5, 2)])), "plate")
    m.turn([(1.25, 2.4), (1.25, 4.5), (0, 4.6)], "nickel", bevel=0.1, segments=16, at=(-SIDE, 77.4, -8.4), axis="-x")
    m.turn([(4.6, -2.5), (4.6, 4.8), (4.2, 5.2), (0, 5.2)], "matte", bevel=0.2, segments=32, at=(-SIDE, 41.4, -34.5), axis="-x")


def bent(mesh, line, reach):
    """Bends a flat part whose length runs along x: line gives (x, height) points."""
    v, n, f = mesh
    vn, f = _divide(np.hstack([v, n * 1e-3]), np.asarray(f), reach)
    v, n = vn[:, :3], vn[:, 3:]
    xs, zs = np.array(line, float).T
    dense = np.linspace(xs[0], xs[-1], 200)
    rise = np.interp(dense, xs, zs)
    rise = np.convolve(np.pad(rise, 12, mode="edge"), np.hanning(25) / np.hanning(25).sum(), "valid")
    slope = np.gradient(rise, dense)
    v = v + np.column_stack([np.zeros((len(v), 2)), np.interp(v[:, 0], dense, rise)])
    n = np.column_stack([n[:, 0] - np.interp(v[:, 0], dense, slope) * n[:, 2], n[:, 1], n[:, 2]])
    return v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), f


def lens_lock(m):
    """The plate that slides along the left chrome plate, bent around its edge to hold the pin beside the lens."""
    put = lambda mesh, zone, **o: aside(m, mesh, -1, (0, 0, 0), zone, **o)
    shape = sg.Polygon([(25.2, 48.3), (38.4, 48.6), (40.1, 52.2), (39.7, 75.5), (39.2, 97.0), (37.7, 124.0), (36.7, 135.7), (25.0, 135.3)]).buffer(-0.9, 5).buffer(0.9, 5)
    slot = sg.LineString([(29.0, 119.0), (29.0, 130.45)]).buffer(1.5, 8)
    put(pressed(shape.difference(slot) if m.hero else shape, [(39.72, 0), *bead(41.0, 0.18, 2)]), "chrome")
    if m.hero:
        put(place(flat(slot.buffer(0.2), print=False), at=(0, 0, 39.78)), "matte", shade="point")
        mark = sg.LineString([(29.7, 96.0), (29.9, 94.1), (31.0, 93.9)]).buffer(0.13, 2)
        put(place(even(mark), at=(0, 0, 41.03)), "red", shade="point")
        put(place(even(disc(0.6, at=(28.5, 73.1), segments=16)), at=(0, 0, 41.03)), "void", shade="point")
        put(place(even(slot2d(0.9, 2.4, at=(30.0, 89.0), segments=4)), at=(0, 0, 41.03)), "void", shade="point")
    # Round knob with two holes for a spanner, and the button with the red dot
    o = dict(at=(-41.0, 123.35, 30.5), axis="-x")
    m.turn([(4.0, 0.1), (4.2, 0.3), (4.2, 1.2), (4.0, 1.45), (0, 1.5)], "bright", bevel=0.1, segments=64 if m.hero else 14, **o)
    if m.hero:
        for k in (-1, 1):
            m.mesh(place(even(disc(0.42, at=(0.75 * k, 2.95 * k), segments=12)), at=(-42.54, 123.35, 30.5), axis="-x"), "void", shade="point")
        steps = [(2.6, 0), (2.6, 0.75), (2.45, 0.9), (2.1, 0.95), (2.1, 1.6), (1.95, 1.75), (1.6, 1.8), (1.6, 2.45), (1.45, 2.6), (1.1, 2.65), (1.1, 3.05), (0.95, 3.2), (0.68, 3.22), (0.65, 3.1)]
        m.turn(steps, "bright", bevel=0.06, segments=40, at=(-41.0, 90.5, 32.9), axis="-x")
        m.turn([(0.66, 3.12), (0, 3.2)], "red", bevel=0, segments=20, at=(-41.0, 90.5, 32.9), axis="-x")
    else:
        m.turn([(2.6, 0), (2.4, 0.9), (0, 3.0)], "chrome", at=(-41.0, 90.5, 32.9), axis="-x")
    # The end of the plate comes around the edge, dips behind it and carries the pin
    path = [(-40.45, 38.2), (-40.45, 39.3), (-40.2, 39.85), (-39.6, 40.1), (-34.5, 40.1), (-33.9, 39.85), (-33.6, 39.2), (-33.45, 37.2), (-33.1, 36.1), (-32.3, 35.6), (-31.4, 35.5), (-21.3, 35.5)]
    sheet_metal = plan(sg.LineString(path).buffer(0.45, 6, cap_style="flat"), 96.9, 105.3)
    front = sg.Polygon([(-45, 96.9), (-33.0, 96.9), (-27.0, 97.1), (-23.4, 97.7), (-21.9, 98.8), (-21.6, 100.2), (-22.4, 101.6), (-24.5, 102.5), (-28.5, 104.0), (-31.8, 105.3), (-45, 105.3)])
    m.add(sheet_metal & face_on(front, 30, 45), "chrome")
    m.turn([(2.15, 0), (2.1, 6.5), (2.25, 6.6), (2.2, 6.85), (1.1, 8.4), (0.9, 8.5), (0, 8.5)], "bright", bevel=0.06, segments=40 if m.hero else 8, at=(-23.8, 99.9, 35.9))


def release(m):
    """The ribbed lever that is pushed down to take the picture, and the claw at the shutter that it moves."""
    line = [(-41.9, 67.5), *arc(-49.35, 63.75, 0.85, 113, 215, 5), (-48.7, 62.25), (-47.7, 61.2), (-46.85, 60.15), (-46.0, 58.8), (-45.25, 57.4), (-44.7, 56.0), (-44.25, 54.7), (-43.8, 53.3), (-43.45, 52.1), (-42.0, 51.7)]
    whole = sg.Polygon(line + [(-40.9, 51.7), (-40.9, 67.5)])
    m.mesh(place(pressed(whole, [(36.6, 0), *bead(38.1, 0.25, 2)]), at=(0, 0, 0)), "knob")
    if m.hero:
        # Ribs run toward the back between two smooth strips
        cuts = []
        for a, b, count in (((-42.6, 67.2), (-48.6, 64.55), 8), ((-48.3, 61.8), (-44.0, 53.4), 10)):
            a, b = np.array(a), np.array(b)
            for k in range(count):
                p = a + (b - a) * (k + 0.5) / count
                near = whole.exterior.interpolate(whole.exterior.project(sg.Point(p)))
                cuts.append(sg.Point(near.x, near.y).buffer(0.27, 1))
        ribbed = whole.difference(shapely.ops.unary_union(cuts))
        m.mesh(pressed(ribbed, [(26.6, 0), (36.65, 0)], cap=False, smooth=25), "knob", shade="point")
        m.mesh(pressed(whole, [(25.4, 0), (26.65, 0)]), "knob")
        m.mesh(place(flat(mirrored(whole).buffer(-0.02), print=False), at=(0, 0, 25.42), axis="-z"), "void", shade="point")
        web = sg.Polygon([(31.1, 72.2), (35.6, 72.6), (35.6, 80.0), (31.1, 80.2)]).buffer(-0.3).buffer(0.3)
        m.mesh(pressed(web, [(37.2, 0), *bead(38.0, 0.15, 1)]), "chrome", shade="point")
        wall = sg.LineString([(27.6, 73.4), (27.6, 77.0), (28.2, 77.9), (31.3, 80.0)]).buffer(0.4, 4, cap_style="flat")
        m.mesh(pressed(wall, [(36.0, 0), *bead(40.9, 0.15, 1)]), "chrome", shade="point")
        m.mesh(pressed(sg.box(29.7, 70.7, 30.6, 77.2), [(36.0, 0), *bead(39.5, 0.15, 1)]), "chrome", shade="point")
        # Thin strip with two screws on the inner side of the right plate
        m.add(block(36.9, 37.35, 113.5, 139.0, 31.5, 34.0), "brass")
        for y in (127.8, 121.5):
            m.mesh(place(screw(0.8, height=1.8, turn=20), at=(37.0, y, 33.0), axis="-x"), "brass", shade="point")
