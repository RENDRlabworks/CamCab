"""
Minolta SR-T 101 (1966), satin chrome, with the MC Rokkor-PF 55 mm f/1.7.

Measured from studio photos of one camera from five sides (front left and right, back, above,
underneath). Where they were taken from was solved together with the main sizes of the body.
A second camera without a lens shows the mount. The lens is measured from studio photos of it
on its own.
"""

import scipy.spatial

from kit import *
from kit import _outward
from parts import *

ZONES = {
    "chrome": "chrome",
    "bright": "chrome-bright#d0d1d8",
    "turned": "chrome-turned#e1e3ec",
    "sheet": "chrome-clean#e1e4ee",
    "neck": "chrome#e1e6f0",  # matt chrome that stays chrome on a black camera
    "shade": "chrome#8d8e95",  # chrome that only sees the parts beside it
    "cast": "satin-black~0.63#0d1114",
    "gloss": "enamel-new~0.65#0c0b10",
    "skin": "beaded@0.85*0.42#0a0a0e",
    "black": "matte-black",
    "plastic": "plastic-smooth~0.80#0b0c11",
    "face": "matte-black#212021",
    "void": "void",
    "eye": "window-blue",
    "counter": "dial-black",
    "alloy": "aluminium",
    "barrel": "anodised",
    "rim": "chrome-bright",
    "inner": "lens-black",
    "nameplate": "plastic-smooth",
    "bead": "enamel-red",
    "brass": "brass",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkwine": "ink-red#7a2230",
    "inkgrey": "ink-grey",
    "inkbarrel": "ink-white",
    "inkgreen": "ink-green#4fa32c",
    "inkred": "ink-red#d5342b",
    "inkfigures": "ink-black",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
    "dialink": "ink-white",
    "dialwhite": "ink-white#ffffff",
    "dialred": "ink-red#d42a34",
    "dialyellow": "ink-yellow#e0b21e",
    "dialorange": "ink-orange#e4552a",
}

FACTORY = "chrome"
ROLES = {
    "metal": ["chrome", "shade"],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": ["barrel"],
    "barrel-ink": ["inkbarrel", "inkmakerlens", "inkmodellens"],
}

HALF, DEEP, ROUND = 72.5, 15.1, 5.9  # half the width and depth of the body, and its round corners
FRONT, REAR = (50.0, 170.0), (38.0, 199.0)  # from this far out the long sides fall back, in a curve of this radius
TOP = 75.51
AX, AY = 7.9, 33.1  # lens axis
PLATE, BAND, SEAT = 30.2, 33.3, 31.4  # depth of the chrome front, of the beam over the mount, of the raised ring
FLANGE = 31.95  # where the lens sits
MID = 8.05  # middle of the prism housing
BORE = (7.73, 1.95)  # tripod socket, as (x, z)
UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])  # lays a slab drawn in (x, z) flat, thickness upwards
READ = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])  # the same for print that is read from above


def build(m):
    shell(m)
    housing(m)
    mount(m)
    lettering_front(m)
    front_controls(m)
    lugs(m)
    shoe(m)
    wind_side(m)
    speeds(m)
    rewind_side(m)
    back(m)
    underneath(m)
    lens(m)


# -- Helpers ---------------------------------------------------------------


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def tube(path, radius, sides=8, closed=True):
    """Round wire along a path. radius may differ from point to point."""
    p = np.asarray(path, float)
    size = np.broadcast_to(np.asarray(radius, float), (len(p),))
    ahead = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed:
        ahead[0], ahead[-1] = p[1] - p[0], p[-1] - p[-2]
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead[0], [0.3, 0.9, 0.2])
    rings, normals = [], []
    for q, t, r in zip(p, ahead, size):
        side = side - t * (side @ t)
        side /= np.linalg.norm(side)
        up = np.cross(t, side)
        a = np.linspace(0, 2 * math.pi, sides, endpoint=False)[:, None]
        n = np.cos(a) * side + np.sin(a) * up
        rings.append(q + n * r)
        normals.append(n)
    count = len(p)
    faces = []
    for i in range(count if closed else count - 1):
        j = (i + 1) % count
        for k in range(sides):
            l = (k + 1) % sides
            faces += [(i * sides + k, j * sides + k, j * sides + l), (i * sides + k, j * sides + l, i * sides + l)]
    return _outward(np.concatenate(rings), np.concatenate(normals), np.array(faces))


def flush_screw(m, at, facing="y", radius=1.4, turn=30.0, zone="bright", height=0.24):
    """A cross head let into a plate, with the thin dark line around it."""
    m.mesh(label(disc2d(radius + 0.09), at, facing, lift=0.02), "black", shade="point")
    cross_head(m, at, facing, radius, turn, zone, height)


def cross_head(m, at, axis, radius, turn, zone="bright", height=0.24):
    """A screw whose cross is dark at the bottom."""
    flush = height < 0.3
    m.mesh(place(screw(radius, height=height, cross=True, turn=turn, countersunk=flush, width=0.3), at=at, axis=axis), zone, shade="point")
    bar = sg.box(-radius * 0.61, -radius * 0.145, radius * 0.61, radius * 0.145)
    slot = shapely.affinity.rotate(shapely.ops.unary_union([bar, shapely.affinity.rotate(bar, 90)]), turn, origin=(0, 0))
    floor = flat(slot, print=False)
    m.mesh(place((floor[0] + [0, 0, height * (0.2 if flush else 0.4)], floor[1], floor[2]), at=at, axis=axis), "void", shade="point", seen="hero")


def cut(text, height, stroke, **style):
    """Engraved lettering by its full height, stroke included."""
    return engraved(text, height - stroke, stroke, **style)


def words(m, text, zone, *, at, facing="y", turn=0.0, height=2.0, stroke=0.26, width=1.0, spacing=0.24, align="center"):
    m.mesh(label(cut(text, height, stroke, width=width, spacing=spacing, align=align), at, facing, turn=turn), zone, shade="point")


def fitted(text, length, height, stroke, spacing=0.24, **style):
    """Engraved lettering, stretched until it is as long as wanted."""
    low, high = 0.2, 3.5
    for _ in range(22):
        width = (low + high) / 2
        x0, _, x1, _ = cut(text, height, stroke, width=width, spacing=spacing, **style).bounds
        low, high = (width, high) if x1 - x0 < length else (low, width)
    shape = cut(text, height, stroke, width=width, spacing=spacing, **style)
    return shapely.affinity.translate(shape, -(shape.bounds[0] + shape.bounds[2]) / 2, 0)


def between(a, b, t):
    """Unit vectors on the way from one to another."""
    angle = math.acos(float(np.clip(a @ b, -1, 1)))
    if angle < 1e-4:
        return np.repeat(a[None], len(t), 0)
    return (np.sin((1 - t) * angle)[:, None] * a + np.sin(t * angle)[:, None] * b) / math.sin(angle)


def bowed(points, times=2):
    """A line whose corners are cut until it runs in a curve. Its ends stay where they are."""
    for _ in range(times):
        points = np.asarray(points, float)
        a, b = points[:-1], points[1:]
        points = np.concatenate([points[:1], np.stack([0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b], 1).reshape(-1, 2)[1:-1], points[-1:]])
    return [tuple(p) for p in points]


def pebble(points, radii, steps=4):
    """
    A convex solid whose corners are balls, each with a radius of its own. The edges run smoothly from one to the next.
    Returns the faces with the edges, and the corners.
    Edges beside a face to the front turn away from it quickly at first, as if they were pressed.
    """
    points = np.asarray(points, float)
    hull = scipy.spatial.ConvexHull(points)
    planes = {}
    for row, corners in zip(hull.equations, hull.simplices):
        planes.setdefault(tuple(np.round(row, 3)), (row, set()))[1].update(corners.tolist())
    faces = []
    for row, corners in planes.values():
        n, middle = row[:3], points[list(corners)].mean(0)
        side = np.cross(n, [0.31, 0.52, 0.79])
        side /= np.linalg.norm(side)
        up = np.cross(n, side)
        order = sorted(corners, key=lambda c: math.atan2((points[c] - middle) @ up, (points[c] - middle) @ side))
        faces.append((n, row[3], order, sg.Polygon([(points[c] @ side, points[c] @ up) for c in order]).area))
    centre = []
    for i, r in enumerate(radii):
        # Large faces come first, where more than three of them meet
        mine = [(n * area, (-d - r) * area) for n, d, corners, area in faces if i in corners]
        centre.append(np.linalg.lstsq(np.array([n for n, _ in mine]), np.array([d for _, d in mine]), rcond=None)[0])
    out, t = [], np.linspace(0, 1, steps + 1)
    grid = [(a, a + 1, a + steps + 2, a + steps + 1) for a in range(steps)]
    strip = np.array([q for a, b, c, d in grid for q in ((a, b, c), (a, c, d))])
    for n, _, corners, _ in faces:
        k = np.arange(1, len(corners) - 1)
        out.append(_outward(np.array([centre[c] + n * radii[c] for c in corners]), np.tile(n, (len(corners), 1)), np.stack([np.zeros_like(k), k, k + 1], 1)))
    edges = {}
    for f, (_, _, corners, _) in enumerate(faces):
        for a, b in zip(corners, corners[1:] + corners[:1]):
            edges.setdefault((min(a, b), max(a, b)), []).append(f)

    def shading(f, g):
        near, far = faces[f][0][2] > 0.8, faces[g][0][2] > 0.8
        return between(faces[f][0], faces[g][0], t if near == far else t**0.6 if near else 1 - (1 - t) ** 0.6)

    for (a, b), (f, g) in edges.items():
        n, light = between(faces[f][0], faces[g][0], t), shading(f, g)
        out.append(_outward(np.concatenate([centre[a] + n * radii[a], centre[b] + n * radii[b]]), np.concatenate([light, light]), strip))
    balls = []
    for i, r in enumerate(radii):
        # The part of the ball between the faces that meet here: rings around the middle direction
        mine = [f for f, (_, _, corners, _) in enumerate(faces) if i in corners]
        middle = np.sum([faces[f][0] for f in mine], 0)
        middle /= np.linalg.norm(middle)
        calm = np.sum([shading(*pair)[steps // 2] for (a, b), pair in edges.items() if i in (a, b)], 0)
        calm /= np.linalg.norm(calm)
        for (a, b), pair in edges.items():
            if i in (a, b):
                rims = between(faces[pair[0]][0], faces[pair[1]][0], t), shading(*pair)
                n, light = (np.concatenate([[between(heart, q, np.array([w]))[0] for q in rim] for w in (0.0, 0.5, 1.0)]) for heart, rim in zip((middle, calm), rims))
                balls.append(_outward(centre[i] + n * r, light, np.concatenate([strip + (steps + 1) * k for k in (0, 1)])))
    return merge(out), merge(balls)


def above(mesh, level, closed=True):
    """The part of a convex mesh over a level, cut off flat and closed there."""
    v, n, f = mesh
    v, n, faces, rim = list(v), list(n), [], []
    for tri in f:
        ring = []
        for a, b in zip(tri, (tri[1], tri[2], tri[0])):
            if v[a][1] >= level:
                ring.append(a)
            if (v[a][1] >= level) != (v[b][1] >= level):
                t = (level - v[a][1]) / (v[b][1] - v[a][1])
                v.append(v[a] + (v[b] - v[a]) * t)
                n.append(n[a] + (n[b] - n[a]) * t)
                n[-1] = n[-1] / np.linalg.norm(n[-1])
                ring.append(len(v) - 1)
                rim.append(v[-1])
        faces += [(ring[0], ring[k], ring[k + 1]) for k in range(1, len(ring) - 1)]
    if not closed:
        return _outward(np.array(v), np.array(n), np.array(faces))
    rim = np.array(rim)
    rim = rim[scipy.spatial.ConvexHull(rim[:, [0, 2]]).vertices]
    base = len(v)
    faces += [(base, base + k, base + k + 1) for k in range(1, len(rim) - 1)]
    return _outward(np.concatenate([v, rim]), np.concatenate([n, np.tile([0.0, -1, 0], (len(rim), 1))]), np.array(faces))


def pyramids(shape, pitch, height, turn=45.0):
    """The cross ribbed surface of caps and dials: rows of small pyramids that fill a flat shape."""
    inside = shapely.prepared.prep(shape)
    x0, y0, x1, y1 = shape.bounds
    reach = int(max(x1 - x0, y1 - y0) / pitch) + 2
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    u, w = np.array([c, s]) * pitch, np.array([-s, c]) * pitch
    v, n, f = [], [], []
    for i in range(-reach, reach):
        for j in range(-reach, reach):
            q = np.array([cx, cy]) + u * i + w * j
            corners = np.array([q, q + u, q + u + w, q + w])
            if not inside.contains(sg.Point(*(q + (u + w) / 2))):
                continue
            tip = np.array([*(q + (u + w) / 2), height])
            for k in range(4):
                a, b = np.array([*corners[k], 0]), np.array([*corners[(k + 1) % 4], 0])
                normal = np.cross(b - a, tip - a)
                base = len(v)
                v += [a, b, tip]
                n += [normal / np.linalg.norm(normal)] * 3
                f.append((base, base + 1, base + 2))
    return np.array(v), np.array(n), np.array(f)


# -- Body ------------------------------------------------------------------


def level(z):
    """Lower edge of the chrome top by depth. It steps up on the ends, where hinge and latch reach into it."""
    return np.minimum(55.25 + 4.1 * smooth((12.4 - z) / 8.4), 57.45 + 1.9 * smooth((z + 10.5) / 5.5))


def cover(z):
    """Upper edge of the covering, which follows the chrome at a distance."""
    return np.minimum(52.15 + 4.0 * smooth((12.4 - z) / 8.4), 52.85 + 2.6 * smooth((z + 10.5) / 5.5))


def corner(side):
    """Centre of a round corner, and the angle at which it takes over from the long curve."""
    start, reach = side
    x = HALF - ROUND
    rise = math.sqrt((reach - ROUND) ** 2 - (x - start) ** 2)
    return x, DEEP - reach + rise, math.atan2(rise, x - start)


def case(y0, y1, inset=0.0):
    """A slice of the body between two heights, with its walls moved in by inset."""

    def half(side, s):
        """The outline from the middle to the end at +X, as edges."""
        start, reach = side
        cx, cz, turn = corner(side)
        long = [(start + (reach - inset) * math.cos(a), y0, s * (DEEP - reach + (reach - inset) * math.sin(a))) for a in (math.pi / 2, (math.pi / 2 + turn) / 2, turn)]
        short = [(cx + (ROUND - inset) * math.cos(a), y0, s * (cz + (ROUND - inset) * math.sin(a))) for a in (turn, turn / 2, 0)]
        return long, short

    def flip(p):
        return -p[0], p[1], p[2]

    (a, b), (c, d) = half(FRONT, 1), half(REAR, -1)
    edges = [Line(flip(a[0]), a[0]), ThreePointArc(*a), ThreePointArc(*b), Line(b[2], d[2]), ThreePointArc(*d[::-1]), ThreePointArc(*c[::-1]), Line(c[0], flip(c[0]))]
    edges += [ThreePointArc(*map(flip, c)), ThreePointArc(*map(flip, d)), Line(flip(d[2]), flip(b[2])), ThreePointArc(*map(flip, b[::-1])), ThreePointArc(*map(flip, a[::-1]))]
    return extrude(Face(Wire(edges)), amount=y1 - y0, dir=(0, 1, 0))


def way(first, last, back=False):
    """Along the outside from the end at -X over the front (or back) to the end at +X, as (x, z, nx, nz)."""
    side = REAR if back else FRONT
    start, reach = side
    cx, cz, turn = corner(side)
    half = [(x, DEEP, 0, 1) for x in np.linspace(0, start, 5)]
    half += [(start + reach * math.cos(a), DEEP - reach + reach * math.sin(a), math.cos(a), math.sin(a)) for a in np.linspace(math.pi / 2, turn, 7)[1:]]
    half += [(cx + ROUND * math.cos(a), cz + ROUND * math.sin(a), math.cos(a), math.sin(a)) for a in np.linspace(turn, 0, 12)[1:]]
    left = half + [(HALF, z, 1, 0) for z in np.linspace(cz, first, 5)[1:]]
    right = half + [(HALF, z, 1, 0) for z in np.linspace(cz, last, 5)[1:]]
    out = np.array([(-x, z, -nx, nz) for x, z, nx, nz in left[:0:-1]] + right)
    return out * [1, -1, 1, -1] if back else out


def between_x(line, x0, x1):
    """The part of a line from way() between two places across the camera."""
    ends = [[np.interp(x, line[:, 0], line[:, k]) for k in range(4)] for x in (x0, x1)]
    return np.concatenate([ends[:1], line[(line[:, 0] > x0 + 0.05) & (line[:, 0] < x1 - 0.05)], ends[1:]])


def ribbon(line, low, high, profile):
    """
    A strip around the body between two heights. profile lists (part of the height, plus mm, mm outwards)
    from the lower edge to the upper one.
    """
    low, high = np.broadcast_to(low, len(line)), np.broadcast_to(high, len(line))
    y = np.array([low + (high - low) * t + d for t, d, _ in profile])
    out = np.array([o for _, _, o in profile])
    middle = np.array([(np.mean(high - low)) * t + d for t, d, _ in profile])
    lean = np.stack([np.diff(middle), -np.diff(out)], 1)  # normal of each step as (outwards, up)
    lean /= np.linalg.norm(lean, axis=1, keepdims=True)
    normal = np.concatenate([lean[:1], lean[:-1] + lean[1:], lean[-1:]])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    v = np.stack([line[None, :, 0] + line[None, :, 2] * out[:, None], y, line[None, :, 1] + line[None, :, 3] * out[:, None]], -1)
    n = np.stack([line[None, :, 2] * normal[:, :1], np.broadcast_to(normal[:, 1:], y.shape), line[None, :, 3] * normal[:, :1]], -1)
    a, b = y.shape
    k = np.arange(a * b).reshape(a, b)
    q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
    return _outward(v.reshape(-1, 3), n.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))


def round_edge(depth, r, steps=3):
    """Profile of a strip with rounded edges for ribbon(): flat in the middle, `depth` below the chrome."""
    turn = [(r * (1 - math.sin(a)), r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, steps + 1)]
    lower = [(0, d, -depth - s) for d, s in turn[::-1]]
    return lower + [(1, -d, -depth - s) for d, s in turn]


def shell(m):
    steps = 3 if m.hero else 1
    front, rear = way(0.55, 4.95), way(2.95, 4.95, back=True)
    if not m.hero:
        front, rear = front[::2], rear[::2]
    # Base plate with round edges. The door closes over it at the back
    base = case(0.015, 6.72, 1.7) - block(-80, 80, 2.6, 9, -20, 0)
    turn = [(2 - 2 * math.cos(a), -2 + 2 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9 if m.hero else 3)]
    for line, high in ((way(0, 0), 6.72), (way(0, 0, back=True), 2.6)):
        m.mesh(ribbon(line if m.hero else line[::2], 0, high, [(0, 0, -2.5), *((0, d, out) for d, out in turn), (1, 0, 0)]), "chrome")
        m.mesh(ribbon(line, high - 0.03, high - 0.03, [(0, 0, 0), (0, 0, -0.32)]), "black", shade="point", seen="hero")
    inner = case(2.6, 5.6, 1.3)
    # The rewind button lies in a hollow whose floor rises gently to the surface
    hollow = plan(sg.Point(-37.9, -4.65).buffer(4.66, 24).union(sg.box(-50, -9.31, -37.9, 0.01)), -1, 2.6)
    floor = [(-48.5, 0.0, -14.0), (-46.0, 0.28, -14.0), (-43.6, 1.1, -14.0), (-41.6, 2.1, -14.0), (-39.8, 2.6, -14.0)]
    ramp = Face(Wire([Spline(*floor, tangents=[(1, 0, 0), (1, 0, 0)]), Line(floor[-1], (-30, 2.6, -14)), Line((-30, 2.6, -14), (-30, -1, -14)), Line((-30, -1, -14), (-48.5, -1, -14)), Line((-48.5, -1, -14), floor[0])]))
    base -= hollow & extrude(ramp, amount=20, dir=(0, 0, 1))
    if m.hero:
        bore = Pos(BORE[0], 3, BORE[1]) * Rot(90, 0, 0) * Cylinder(3.42, 8)
        base, inner = base - bore, inner - bore
    m.add([block(*sorted((s * 70.4, s * 72.45)), 2.2, 6.7, 0.0, 1.0) for s in (-1, 1)] + [inner], "chrome")
    m.add(soft(base, [e for e in edges_in(base, x=(-47, -33), y=(0.0, 0.03), z=(-9.5, 0.2)) if e.length < 30], 0.4) if m.hero else base, "chrome")

    # Dark core that shows in the seams
    m.add(case(6.6 if m.hero else 5.0, 60.2, 0.9), "black")
    m.add(block(-72.3, -70.5, 2.5, 6.65, -3.4, 0.1), "black", seen="hero")
    # Black strips of the casting in front, of casting and door at the back
    m.mesh(ribbon(front, 6.55, 9.4, round_edge(0.05, 0.5, steps)), "gloss")
    m.mesh(ribbon(front, cover(front[:, 1]) - 0.4, level(front[:, 1]) + 0.1, round_edge(-0.05, 0.6, steps)), "gloss")
    m.mesh(ribbon(rear, 2.5, 4.1, round_edge(0.05, 0.45, steps)), "gloss")
    m.mesh(ribbon(rear, 4.0, 6.5, round_edge(0.3, 0.5, steps)), "gloss")
    # Under the chrome a bead that hangs over a flat band
    bead = [(-2.85, -0.42), (-2.6, -0.38), (-2.3, -0.2), (-2.0, -0.06), (-1.7, 0.0), (-1.35, -0.05), (-1.05, -0.22), (-0.85, -0.5), (-0.75, -0.9)]
    bead = bead if m.hero else [bead[0], bead[4], bead[8]]
    m.mesh(ribbon(rear, cover(rear[:, 1]) - 0.4, level(rear[:, 1]), [(0, 0, -0.4), (1, -2.95, -0.4), *((1, d, out) for d, out in bead)]), "gloss")
    # Covering
    m.mesh(ribbon(front, 8.9, cover(front[:, 1]), round_edge(0.2, 0.25, steps)), "skin")
    m.mesh(ribbon(rear, 6.0, cover(rear[:, 1]), round_edge(0.15, 0.25, steps)), "skin")

    # Hinge of the door, in three pieces that end under a metal plate, and the bar over its latch
    for y0, y1 in ((3.0, 17.9), (18.1, 43.6), (43.8, 57.45)):
        m.turn([(0, 0), (0.95, 0), (0.95, y1 - y0), (0, y1 - y0)], "sheet", at=(-73.15, y0, -1.2), axis="y", bevel=0.12, segments=20 if m.hero else 8, shade="point")
    m.add(plan(sg.Polygon([(-73.2, -3.1), (-73.2, -1.4), (-72.2, 1.1), (-71.5, 1.1), (-71.5, -3.1)]), 57.3, 59.45), "shade", seen="hero")
    bar = hull([(x, y, z) for y in (4.0, 59.42) for x, z in ((71.0, 5.0), (72.5, 5.0), (73.1, 0.3), (73.1, -4.7), (72.8, -5.0), (71.0, -5.0))])
    m.add(soft(bar, edges_at(bar, 59.42), 0.35), "black")


# -- Top plate with the housing of the prism --------------------------------


def housing(m):
    top = case(55.25, TOP)
    top = soft(top, edges_at(top, TOP), 1.3)
    z = np.concatenate([np.linspace(-20, -10.5, 2), np.linspace(-10, -5, 6), np.linspace(4, 12.35, 9)])
    side = Plane(origin=(-90, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    notch = [(float(a), float(level(a))) for a in z] + [(12.35, 50.0), (-20.0, 50.0)]
    top -= extrude(side * Polygon(*notch, align=None), amount=180, dir=(1, 0, 0))
    # Front and back stand out a little below the rounded edge: a step runs along both, with a light rim.
    # In front it ends at the shoulders in a slope
    if m.hero:
        cut_back = case(73.95, 75.6, -1.0) - case(73.0, 76.0, 0.3)
        for x0, x1, t0, t1, s in ((-69.0, -18.84, 0, 1.19, 1), (35.15, 69.0, -0.6, 0, 1), (-69.0, -9.8, 0, 0, -1), (25.9, 69.0, 0, 0, -1)):
            top -= cut_back & face_on(sg.Polygon([(x0, 73.95), (x1, 73.95), (x1 + t1, 75.6), (x0 + t0, 75.6)]), *sorted((0.0, s * 20.0)))
            line = between_x(way(5, 5, back=s < 0), x0, x1)
            rows = [(75.3, 0.57, 0.55, 0.84), (75.15, 0.38, 0.69, 0.72), (75.0, 0.27, 0.8, 0.6), (74.8, 0.27, 0.97, 0.25), (74.5, 0.27, 1.0, 0.0), (74.34, 0.27, 0.97, -0.25), (74.34, 0.27, 1.0, 0.0), (74.0, 0.27, 1.0, 0.0)]
            v = np.array([[(x - nx * deep, y, z - nz * deep) for x, z, nx, nz in line] for y, deep, *_ in rows])
            n = np.array([[(nx * out, up, nz * out) for x, z, nx, nz in line] for *_, out, up in rows])
            k = np.arange(v.shape[0] * v.shape[1]).reshape(v.shape[:2])
            q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1)
            for part, zone in ((q[:5], "chrome"), (q[6:], "shade")):
                part = part.reshape(-1, 4)
                m.mesh(_outward(v.reshape(-1, 3), n.reshape(-1, 3), np.concatenate([part[:, [0, 1, 2]], part[:, [0, 2, 3]]])), zone, shade="point")
            path = [((x, 73.95, z), (nx, 0, nz)) for x, z, nx, nz in line]
            if t0 or t1:
                x, lean = (x0, t0) if t0 else (x1, t1)
                up = [((x + lean * k, 73.95 + 1.65 * k, DEEP - 1.3 + 1.3 * math.cos(a)), (0, math.sin(a), math.cos(a))) for k in (0.2, 0.45, 0.7, 0.9) for a in [math.asin(max(1.65 * k - 0.26, 0) / 1.3)]]
                path = up[::-1] + path if t0 else path + up
            m.mesh(bright_rim(np.array([p for p, _ in path]), np.array([o for _, o in path], float)), "chrome", shade="point")

    # Two planes on each side meet in a soft crease that runs from the bend of the name plate to the foot
    def flank(y, z):
        return 16.2 + 0.1545 * (z + DEEP) - 0.555 * (y - TOP)

    nose, foot = 32.5, 72.22
    bend = np.array([flank(85.7, nose), 85.7, nose])
    crease = bend + (np.array([flank(TOP, 13.2), TOP, 13.2]) - bend) * 1.632  # on into the body, down to the plane of the lower edge
    back = foot - 0.1 * (nose + DEEP)
    rows = [(21.33, foot, nose), tuple(bend), (flank(96.65, 26.3), 96.65, 26.3), (flank(91.7, 4.0), 91.7, 4.0), (flank(85.2, -DEEP), 85.2, -DEEP), (flank(back, -DEEP), back, -DEEP), tuple(crease)]
    round_off = (0.8, 1.05, 2.4, 1.8, 0.9, 0.5, 1.5)
    prism = pebble([(MID + s * u, y, z) for u, y, z in rows for s in (-1, 1)], [r for r in round_off for _ in (0, 1)], 5 if m.hero else 1)
    (v, n, f), balls = above(prism[0], 73.84), above(prism[1], 73.84, closed=False)
    # The crease hardly shows: light turns from the upper plane to the lower one over the whole of the latter. The lower
    # one on the open side and the roof carry their light at the corners, so that what they touch leaves no dark streaks
    along, lower = (crease - bend) / np.linalg.norm(crease - bend), np.cross(crease - bend, bend - rows[0])
    lower /= np.linalg.norm(lower)
    upper = np.array([1.0, 0.555, -0.1545]) / np.linalg.norm([1.0, 0.555, -0.1545])
    down = np.cross(along, lower)
    down *= -np.sign(down[1])
    plain = (n @ np.array([0, 0.9763, -0.2167]) > 0.9995)[f].all(1)
    for s in (-1, 1):
        facing, spot = n * [s, 1, 1], (v - [MID, 0, 0]) * [s, 1, 1] - bend
        mine = facing @ lower > 0.9995
        plain |= mine[f].all(1) & (s > 0)
        turning = (abs(facing @ along) < 0.01) & (np.minimum(facing @ upper, facing @ lower) > 0.955)
        t = np.clip(spot @ down / (spot[mine] @ down).max(), 0, 1)[:, None]
        q = upper * (1 - t) + lower * t
        n[turning] = (q / np.linalg.norm(q, axis=1, keepdims=True) * [s, 1, 1])[turning]
    m.add(top, "chrome")
    m.mesh((v, n, f[~plain]), "chrome")
    m.mesh([(v, n, f[plain]), balls], "chrome", shade="point")
    # They run out into the top in a small hollow curve
    r, z = 1.1, np.linspace(13.2, -13.7, 8 if m.hero else 2)
    slope = np.array([1.0, 0.555, -0.1545])
    grown = np.linalg.norm(slope)
    for s in (-1, 1):
        turn = between(np.array([0.0, 1.0, 0]), slope / grown, np.linspace(0, 1, 6 if m.hero else 2))
        curve = np.array([[(flank(TOP + r, d) + grown * r, TOP + r, d) - q * r for q in turn] for d in z])
        k = np.arange(len(z) * len(turn)).reshape(len(z), len(turn))
        q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        v, n = curve.reshape(-1, 3) * [s, 1, 1] + [MID, 0.01, 0], np.tile(turn * [s, 1, 1], (len(z), 1))
        m.mesh(_outward(v, n, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])), "chrome")
    # Behind the slit under the name plate
    m.add(block(MID - 20.4, MID + 20.4, 71.5, 73.9, 14.5, 31.7), "void")

    # Black shoulders between the housing and the chrome front, with a set screw in each
    for side, front in ((-1, 26.5), (1, 28.0)):
        rows = [(25.6, 75.0), (27.7, 68.4), (29.9, 55.05), (20.0, 55.05), (17.0, 75.0)]
        shoulder = hull([(7.72 + side * u, y, z) for u, y in rows for z in (14.8, front - (0.8 if side > 0 and y < 60 else 0))])
        m.add(soft(shoulder, [e for e in shoulder.edges() if abs(e.center().X - 7.72) > 21], 0.35), "cast")
        # The chrome beside it curls up against it, wider toward the top
        y = np.array([55.3, 60.0, 64.0, 68.4, 71.5, 73.4, 74.0, 74.35, 74.6, 74.75, 74.83] if m.hero else [55.3, 68.4, 73.8, 74.8])
        r = np.interp(y, [55.3, 64.0, 68.4, 73.4, 74.0, 74.35, 74.6, 74.75, 74.83], [0.3, 0.5, 0.7, 1.05, 1.05, 0.92, 0.68, 0.42, 0.15]) * (1.0 if side > 0 else 0.55)
        foot_at = np.interp(y, [55.05, 68.4, 75.0], [29.9, 27.7, 25.6])
        rise = np.maximum(y - 74.21, 0) / 1.3
        plate_at = DEEP - 1.3 + 1.3 * np.sqrt(1 - rise**2)
        turn = np.linspace(0.1, math.pi / 2, 6 if m.hero else 2)
        v = np.array([[(7.72 + side * (w + k - k * math.cos(a)), h + 0.03 * up, z + 0.03 + k - k * math.sin(a)) for a in turn] for h, k, w, z, up in zip(y, r, foot_at, plate_at, rise)])
        n = np.array([(side * math.cos(a) * math.sqrt(1 - up**2), up, math.sin(a) * math.sqrt(1 - up**2)) for up in rise for a in turn])
        k = np.arange(len(n)).reshape(len(y), -1)
        q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        m.mesh(_outward(v.reshape(-1, 3), n, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])), "shade", shade="point")
        m.mesh(blinds(side, m.hero), "cast", shade="point")
        out = np.array([side * 13.0, 2.2, 0])
        out /= np.linalg.norm(out)
        along = np.cross([0, 0, 1.0], out)
        at = np.array([7.72 + side * (27.7 + 2.2 * (68.4 - 66.3) / 13.0), 66.3, front - 3.9])
        m.mesh(place(flat(disc2d(0.75, segments=8)), at=at + out * 0.03, matrix=np.column_stack([along, [0, 0, 1.0], out])), "void", shade="point", seen="hero")


def bright_rim(path, outward):
    """The rounded edge of a step in a plate: rows along a path, from the ground of the step to the plate in front of it."""
    ahead = np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    over = np.cross(outward, ahead)
    over *= np.sign(over[:, 1].sum())
    rows = [(0.09, -0.26, 0.95, 0.3), (0.08, -0.1, 0.85, 0.53), (0.04, -0.02, 0.6, 0.8), (-0.03, 0.012, 0.25, 0.97), (-0.11, 0.014, 0.0, 1.0)]
    v = np.concatenate([path + over * a + outward * b for a, b, _, _ in rows])
    n = np.concatenate([over * a + outward * b for _, _, a, b in rows])
    k = np.arange(len(v)).reshape(len(rows), -1)
    q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
    return _outward(v, n, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))


def blinds(side, hero):
    """
    Chrome beside a black shoulder mirrors it and grows dark toward it. The app only mirrors the studio, so
    slats just over the plate keep light from it. They face the plate: nobody sees them, only the light baker does.
    """
    lean, high = 0.07, [55.05, 58.2, 61.4, 64.6, 67.8, 71.0, 73.4]
    pitch, count, high = (0.475, 20, high) if hero else (0.95, 10, high[::3])
    v = []
    for middle in pitch * (np.arange(count) + 0.5):
        half = pitch / 2 * np.interp(middle, [0, 2, 4, 6.5, 9.5], [0.25, 0.4, 0.36, 0.22, 0])
        for y0, y1 in zip(high, high[1:]):
            for y, u in ((y0, -half), (y0, half), (y1, half), (y1, -half)):
                v.append((7.72 + side * (np.interp(y, [55.05, 68.4, 75.0], [29.9, 27.7, 25.6]) + middle + u), y, DEEP + 0.3 + (y1 - y) * lean))
    q = np.arange(len(v)).reshape(-1, 4)
    return _outward(np.array(v), np.tile(np.array([0, -lean, -1]) / math.hypot(lean, 1), (len(v), 1)), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))


# -- Mount -----------------------------------------------------------------

SIDE = [(73.9, 24.6), (67.5, 25.75), (60, 27.2), (52.6, 28.7), (46, 30.05), (40.4, 31.1), (36, 31.65), (32.6, 31.78), (29, 31.4), (25, 30.45), (20, 28.9), (15, 27.25), (10, 25.45), (7, 24.0), (5.0, 22.5), (3.7, 20.1), (2.95, 16.5), (2.5, 11.5), (2.2, 5.5)]
"""Half the width of the chrome front, by height."""
CENTRE = 7.6


def half_width(y):
    return float(np.interp(y, [a for a, _ in SIDE][::-1], [b for _, b in SIDE][::-1]))


def mount_outline(grow=0.0):
    """The chrome front around the mount, in (x, y)."""
    ring = [(CENTRE + w, y) for y, w in SIDE] + [(CENTRE, 1.6)] + [(CENTRE - w, y) for y, w in reversed(SIDE)]
    shape = sg.Polygon(ring)
    return shape.buffer(grow, 8) if grow else shape


def beam(hero):
    """
    The bar over the mount. Its upright face falls away in slopes to both ends, which follow the outline
    of the chrome front, and in a steep step to the lower edge. Returns the bar and that step.
    """
    high, top = BAND - PLATE, 73.45
    run, low, r = 3.2, -0.5, 2.8
    tilt = math.atan((high - low) / run)
    reach = r * math.tan(tilt / 2)
    arc = np.linspace(tilt, 0, 6 if hero else 2)
    # Across: mm in from the outline, mm over the front, and which way it faces (outwards, forwards)
    across = [(0.01, -1.0, 1.0, 0.0), (0.01, low - 0.1, 1.0, 0.0), (0.09, low + 0.09, math.sin(tilt), math.cos(tilt))]
    across += [(run + reach - r * math.sin(a), high - r + r * math.cos(a), math.sin(a), math.cos(a)) for a in arc]
    steep = 2.0
    down = np.array([-steep, 1.0]) / math.hypot(steep, 1)
    lean, small, edge = math.acos(down[1]), 0.3, 0.5
    corner_cut = small * math.tan(lean / 2)
    turn = np.linspace(0, 1, 4 if hero else 2)
    rows = []
    for u, h, out, ahead in across:
        n = np.array([out, 0.0, ahead])
        wall = np.array([0.0, 0.1, 0.995])
        y = 67.32 + h / steep
        ground = min(h - 0.4, -0.3)
        middle = (ground + h - 0.17) / 2
        column = [(67.32 + ground / steep, ground, wall), (67.32 + middle / steep, middle, wall), *((y + corner_cut - small * math.sin(lean * (1 - t)), h - small + small * math.cos(lean * (1 - t)), between(wall, n, np.array([t]))[0]) for t in turn)]
        for t in turn:
            q = between(n, np.array([0.0, 1, 0]), np.array([t]))[0]
            column.append((top - edge + edge * math.sin(t * math.pi / 2), h - edge + edge * math.cos(t * math.pi / 2), q))
        column.append((top, 25.9 - PLATE, np.array([0.0, 1, 0])))
        rows.append([(u, y, PLATE + z, q) for y, z, q in column])
    v, n = [], []
    for side in (-1, 1):
        for column in rows if side < 0 else rows[::-1]:
            v += [(CENTRE + side * (half_width(y) - u), y, z) for u, y, z, _ in column]
            n += [q * [side, 1, 1] for *_, q in column]
    k = np.arange(len(v)).reshape(2 * len(rows), -1)
    q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1)
    return [_outward(np.array(v), np.array(n), np.concatenate([a[:, [0, 1, 2]], a[:, [0, 2, 3]]])) for a in (q[:, 1:].reshape(-1, 4), q[:, 0])]


def mount(m):
    # Black mirror box behind the chrome front. Its sides run almost straight up to the shoulders
    box = [(CENTRE + s * w, y) for s, rows in ((1, ((55.15, 30.45), (41.0, 31.6), (34.0, 31.8), (30.0, 31.5))), (-1, ((30.0, 31.5), (34.0, 31.8), (41.0, 31.6), (55.15, 30.45)))) for y, w in rows]
    ring = [(CENTRE + w, y, 25.9) for y, w in SIDE] + [(CENTRE, 2.1, 25.9)] + [(CENTRE - w, y, 25.9) for y, w in reversed(SIDE)]
    curve = Spline(*ring)
    round_foot = sg.Polygon([(p.X, p.Y) for p in curve.positions([float(t) for t in np.linspace(0, 1, 161 if m.hero else 41)])])
    lower = sg.Polygon(box).buffer(-0.01).union(round_foot.buffer(-0.2, 8).intersection(sg.box(-60, 0, 60, 45))).simplify(0.01)
    m.mesh(place(slab(lower, 12.5, edge=0.3, steps=2), at=(0, 0, 13.5)), "cast")
    m.add(face_on(mount_outline(-0.3).intersection(sg.box(-60, 54, 60, 73.2)), 13.5, 26.0), "cast")

    face = Face(Wire([curve, Line(ring[-1], ring[0])]))
    plate = extrude(face, amount=8.0, dir=(0, 0, 1))
    front = plate & (block(-60, 60, -5, 67.48, 20, PLATE) + block(-60, 60, 67.0, 73.4, 20, PLATE - 0.75))
    rim = [e for e in front.edges() if abs(e.bounding_box().min.Z - PLATE) < 0.03 and abs(e.bounding_box().max.Z - PLATE) < 0.03 and e.bounding_box().max.Y - e.bounding_box().min.Y > 3]
    m.add(soft(front, rim, 0.55), "chrome", fine=0.7)
    bar, foot = beam(m.hero)
    m.mesh(bar, "chrome", shade="point")
    m.mesh(foot, "shade", shade="point")

    # Raised ring with a tab around the pin that couples the aperture, then the flange of the bayonet
    sides = 40 if m.hero else 14
    tab = sg.Polygon([(-9.5, 56.0), (-9.35, 58.6), (-8.75, 62.85), (-5.4, 64.95), (-1.5, 62.6), (0, 56)])
    ring = sg.Point(AX, AY).buffer(30.8, sides).union(tab.buffer(-0.8).buffer(0.8, 6))
    ring = ring.buffer(1.0, 6).buffer(-1.0, 6)
    m.mesh(place(slab(ring.difference(sg.Point(AX, AY).buffer(27, sides)), SEAT - PLATE + 0.1, edge=0.75, steps=4 if m.hero else 1), at=(0, 0, PLATE - 0.1)), "chrome")
    m.turn([(29.5, SEAT - 0.4), (29.5, SEAT + 0.45), (24, SEAT + 0.45)], "turned", at=(AX, AY, 0), bevel=0.12)
    m.turn([(1.45, 0), (1.45, 0.35), (1.2, 0.5), (0.95, 0.5)], "bright", at=(-6.1, 61.7, SEAT), bevel=0.08, marks=0.1, shade="point")
    pin = disc2d(0.93, segments=28).intersection(shapely.affinity.rotate(sg.box(-2, -0.42, 2, 2), 38.0, origin=(0, 0)))
    m.mesh(place(slab(pin, 3.0, edge=0.12), at=(-6.1, 61.7, SEAT)), "bright", shade="point")
    # Red dot to line the lens up with, button that frees it, screws
    m.turn([(1.43, -0.6), (1.43, 0.85), (1.15, 1.0), (1.06, 0.85)], "bright", at=(7.65, 71.15, BAND - 0.1), bevel=0.08, marks=0.1, shade="point")
    m.turn([(1.08, 0.82), (0, 0.9)], "bead", at=(7.65, 71.15, BAND - 0.1), bevel=0, shade="point")
    m.turn([(3.25, 0), (3.25, 1.4), (2.36, 2.95), (2.3, 3.0)], "bright", at=(30.25, 60.74, PLATE), bevel=0.05, marks=0.1, teeth=(24, 0.65, -1.0, 4.0, "v") if m.hero else None)
    m.turn([(2.3, 2.6), (2.3, 3.1), (2.2, 3.2), (0.2, 3.127), (0, 3.12)], "turned", at=(30.25, 60.74, PLATE), bevel=0.04, marks=1, shade="point")
    for x, turn in ((27.9, 12), (-12.5, 40)):
        m.mesh(label(disc2d(1.62), (x, 6.6, PLATE), lift=0.02), "black", shade="point")
        cross_head(m, (x, 6.6, PLATE), "z", 1.42, turn, height=0.9)


# -- Lettering on the front --------------------------------------------------


def lettering_front(m):
    # The maker's name, cut with a round tool. Traced from the photo
    lines = [
        [(-6.99, 79.35), (-6.99, 76.5)], [(-6.9, 77.9), (-5.7, 78.75), (-4.85, 79.02), (-4.3, 78.75), (-4.12, 78.1), (-4.12, 76.5)],
        [(-4.05, 77.95), (-3.0, 78.7), (-2.0, 79.0), (-1.4, 78.75), (-1.18, 78.15), (-1.18, 76.5)],
        [(0.63, 79.4), (0.63, 76.5)],
        [(2.5, 79.35), (2.5, 76.5)], [(2.6, 77.95), (3.9, 78.75), (5.1, 79.02), (5.85, 78.75), (6.1, 78.05), (6.1, 76.5)],
        [(14.2, 82.05), (14.2, 76.45)], [(16.23, 82.0), (16.23, 76.45)], [(15.3, 78.93), (17.3, 78.93)],
        [(23.0, 78.55), (21.9, 78.93), (20.7, 78.98), (19.5, 78.75), (18.7, 78.25), (18.45, 77.65), (18.75, 77.05), (19.6, 76.6), (20.8, 76.37), (22.0, 76.5), (23.35, 77.0)],
        [(22.95, 79.1), (23.82, 76.4)],
    ]
    word = [brush(l, 0.68, smooth=len(l) > 3) for l in lines]
    t = np.linspace(0, 2 * math.pi, 41)[:-1]
    loop = [(10.16 + 2.32 * math.copysign(abs(math.cos(a)) ** 0.86, math.cos(a)), 77.68 + 1.3 * math.copysign(abs(math.sin(a)) ** 0.86, math.sin(a))) for a in t]
    word += [sg.LinearRing(loop).buffer(0.34, 4), sg.Point(0.67, 80.87).buffer(0.44, 10)]
    m.mesh(label(shapely.ops.unary_union(word), (0, 0, 32.52)), "inkmaker", shade="point")
    m.mesh(label(fitted("CLC", 5.25, 1.92, 0.33, 0.3), (-5.42, 70.72, BAND)), "ink", shade="point")

    # Name of the model: thin strokes, and an outlined T
    w = 0.36
    lines = [
        [(-49.15, 64.22), (-52.7, 64.25), (-53.3, 63.95), (-53.25, 63.55), (-52.85, 63.3), (-49.7, 62.72), (-49.25, 62.35), (-49.35, 61.98), (-49.75, 61.82), (-53.42, 61.8)],
        [(-47.73, 64.2), (-47.75, 61.7)], [(-47.75, 64.18), (-44.3, 64.18), (-43.8, 63.9), (-43.66, 63.45), (-43.82, 63.0), (-44.3, 62.7), (-47.75, 62.68)], [(-44.9, 62.68), (-43.65, 61.72)],
        [(-33.5, 64.08), (-32.72, 64.22), (-32.76, 61.55)], [(-27.6, 64.05), (-26.82, 64.2), (-26.76, 61.55)],
    ]
    word = [brush(l, w, smooth=len(l) > 3) for l in lines]
    zero = [(-29.82 + 1.75 * math.copysign(abs(math.cos(a)) ** 0.92, math.cos(a)), 62.92 + 1.24 * math.sin(a)) for a in t]
    word.append(sg.LinearRing(zero).buffer(w / 2, 4))
    half = [(0, 67.0), (3.63, 67.0), (3.93, 64.55), (3.27, 64.55), (3.12, 65.1), (2.7, 65.75), (2.05, 66.2), (1.4, 66.4), (0.72, 66.42), (0.72, 62.75), (0.95, 62.4), (1.35, 62.28), (2.05, 62.25), (2.0, 61.55), (0, 61.52)]
    tee = [(-38.72 + x, y) for x, y in half] + [(-38.72 - x, y) for x, y in reversed(half)]
    word.append(sg.Polygon(tee).exterior.buffer(0.14, 3))
    m.mesh(label(shapely.ops.unary_union(word), (0, 0, DEEP)), "inkmodel", shade="point")


# -- Front -----------------------------------------------------------------


def front_controls(m):
    # Self timer: a lever with a ribbed grip that turns about a round base
    x, y, foot = -32.2, 22.4, DEEP - 0.1
    base = sg.Point(x, y).buffer(4.85, 24)
    arm = base.union(sg.Polygon([(-37.03, 22.4), (-36.75, 31.4), (-30.55, 31.4), (-30.6, 26.0), (-30.6, 22.4)])).buffer(1.6, 6).buffer(-1.6, 6)
    m.mesh(place(slab(base.buffer(-0.1), 1.0, edge=0.1), at=(0, 0, foot)), "turned")
    m.mesh(place(slab(arm.difference(sg.Point(x, y).buffer(4.3, 18)), 1.5, edge=0.08 if m.hero else 0.2), at=(0, 0, foot + 0.9)), "turned", shade="point")

    def across(t, y):
        """x on the grip, from its left edge (0) to its right one (1). It narrows toward the top."""
        k = (y - 31.0) / 11.25
        return -36.95 + 0.5 * k + t * (6.4 - 1.0 * k)

    grip = sg.Polygon([(across(0, 31.0), 31.0), (across(0, 42.25), 42.25), (across(1, 42.25), 42.25), (across(1, 31.0), 31.0)])
    grip = grip.buffer(-0.7).buffer(0.7, 5).union(sg.Polygon([(across(0, 31.0), 31.0), (across(0, 33.0), 33.0), (across(1, 33.0), 33.0), (across(1, 31.0), 31.0)]))
    m.mesh(place(slab(grip, 1.3 if m.hero else 2.0, edge=0.2), at=(0, 0, foot + 1.0)), "turned")
    # One broad strip and four ridges, with round hollows between them
    for t0, t1 in ((0.0, 0.25), (0.385, 0.48), (0.605, 0.69), (0.815, 0.885), (0.965, 1.0)):
        strip = sg.Polygon([(across(t0, 31.0), 31.0), (across(t0, 42.25), 42.25), (across(t1, 42.25), 42.25), (across(t1, 31.0), 31.0)]).intersection(grip)
        m.mesh(place(slab(strip.buffer(0.09, 2, join_style=2).intersection(grip), 0.85, edge=0.17 if t1 - t0 < 0.2 else 0.25, steps=2), at=(0, 0, foot + 2.2)), "turned", shade="point", seen="hero")
    m.turn([(4.32, 2.36), (3.76, 1.95)], "turned", at=(x, y, foot), bevel=0, marks=0, shade="point", segments=72)
    m.turn([(3.78, 1.9), (3.78, 3.08), (3.66, 3.2)], "bright", at=(x, y, foot), bevel=0, marks=0.5, shade="point", segments=72)
    m.turn([(3.66, 3.2), (0.2, 3.238), (0, 3.24)], "turned", at=(x, y, foot), bevel=0, marks=1, shade="point", segments=72)
    for dx, dy in ((-1.6, -1.45), (1.8, 0.95)):
        m.mesh(label(disc2d(0.36, segments=12), (x + dx, y + dy, foot + 3.27)), "void", shade="point")

    # Knob that locks the mirror up: a disc with a thin bar across it, on the side of the mirror box
    at = np.array([-23.4, 48.0, 22.2])
    frame = np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]])  # drawn as seen from the end of the camera
    m.turn([(4.75, -0.3), (4.75, 1.75), (4.5, 1.95)], "bright", at=tuple(at), axis="-x", bevel=0.1, marks=0.1)
    m.turn([(4.4, 1.85), (4.4, 2.1)], "void", at=tuple(at), axis="-x", bevel=0)
    m.turn([(4.65, 2.02), (4.65, 2.35), (4.5, 2.45), (0, 2.45)], "turned", at=tuple(at), axis="-x", bevel=0.05)
    bar = sg.Polygon([(-1.85, -3.8), (-0.55, -4.85), (0.55, -4.85), (1.85, -3.8), (1.85, 3.8), (0.55, 4.85), (-0.55, 4.85), (-1.85, 3.8)])
    m.mesh(place(slab(bar, 0.85, edge=0.16, steps=2), at=at + np.array([-2.35, 0, 0]), matrix=frame @ rotation(-9.0)), "turned")
    for a in (100, 280):
        q = math.radians(a)
        outward, along = np.array([math.cos(q), math.sin(q), 0]), np.array([-math.sin(q), math.cos(q), 0])
        spot = place(slab(sg.box(-0.5, -0.55, 0.5, 0.55), 0.3, edge=0.08, steps=1), at=outward * 4.55 + np.array([0, 0, 1.6]), matrix=np.column_stack([along, [0, 0, 1.0], outward]))
        m.mesh(place(spot, at=at, axis="-x"), "inkred", shade="point")

    # Button that closes the lens to its working aperture: a chrome rod in a block under the mount
    carrier = block(-22.0, -8.2, 1.35, 11.5, 13.5, 27.0)
    carrier = soft(carrier, [e for e in carrier.edges() if e.center().X < -21.9 or e.center().Y < 1.4], 0.8)
    m.add(carrier, "cast")
    m.turn([(3.7, -0.4), (3.7, 2.1), (3.5, 2.3), (2.7, 2.3)], "plastic", at=(-21.9, 6.1, 21.7), axis="-x", bevel=0.12)
    m.turn([(2.76, 1.2), (2.92, 11.2), (2.72, 11.42)], "bright", at=(-21.9, 6.1, 21.7), axis="-x", bevel=0, marks=0.5, shade="point", segments=72)
    m.turn([(2.72, 11.42), (0, 11.42)], "turned", at=(-21.9, 6.1, 21.7), axis="-x", bevel=0, marks=0, shade="point", segments=72)

    # Two sockets for flash leads: cups with a broad bevel on the rim, square to the side of the box
    def square_to(y):
        """A point on the side of the chrome front, and the frame that lies flat on it there."""
        slope = (half_width(y + 1) - half_width(y - 1)) / 2
        up = np.array([slope, 1.0, 0]) / math.hypot(slope, 1)
        return CENTRE + half_width(y), np.column_stack([[0, 0, -1.0], up, np.cross([0, 0, -1.0], up)])

    for y, r in ((37.85, 3.13), (28.8, 2.96)):
        cup = lathe([(r, -1.5), (r, 1.55), (r - 0.5, 2.3), (r - 0.7, 2.32), (r - 0.85, 2.1), (r - 0.9, 0.2)], bevel=0.05, segments=48 if m.hero else 12)
        side, turned = square_to(y)
        at = np.array([side - 0.1, y, 22.4])
        m.mesh(place(cup, at=at, matrix=turned), "bright", shade="point")
        m.mesh(place(lathe([(r - 0.8, 0.25), (0.95, 0.25), (0.95, 0.9), (0.8, 1.0), (0, 1.0)], bevel=0.04, segments=32 if m.hero else 8), at=at, matrix=turned), "plastic", shade="point")
        m.mesh(place(flat(disc2d(0.35, segments=8)), at=at + turned[:, 2] * 1.03, matrix=turned), "void", shade="point")
    # Their names on the edge of the chrome front
    for y, text, zone, high in ((40.35, "F", "inkgrey", 2.8), (37.0, "P", "inkgrey", 2.8), (29.0, "X", "inkred", 3.3)):
        side, turned = square_to(y)
        m.mesh(place(flat(cut(text, high, 0.3, width=0.95)), at=np.array([side, y, 27.9]) + turned[:, 2] * 0.06, matrix=turned), zone, shade="point")


def lugs(m):
    """Eyes on the round corners with a hole across them, and their three sided split rings."""
    wide, high = 1.75, 2.95
    eye = Pos(0, 0, 1.2) * Box(2 * wide, 2 * high, 2.6) + Pos(0, 0, 2.45) * Rot(0, 90, 0) * Cylinder(high, 2 * wide)
    if m.hero:
        eye = soft(eye, [e for e in eye.edges() if abs(abs(e.center().X) - wide) < 0.01 and e.center().Z > 0.1], 0.55)
    eye -= Pos(0, -0.1, 3.35) * Rot(0, 90, 0) * Cylinder(1.45, 8)
    if m.hero:
        eye = soft(eye, [e for e in eye.edges() if e.length > 7 and abs(e.center().Z - 3.35) < 0.4 and abs(e.center().Y + 0.1) < 0.3], 0.35)
    shape = tessellate(eye, 0.02 if m.hero else 0.3, 0.2 if m.hero else 1.1, 0.2)
    washer = lathe([(2.5, -1.0), (2.5, 0.3), (2.25, 0.5), (0, 0.5)], bevel=0.1, segments=32 if m.hero else 10)
    corners = np.array([(-3.0, -0.95), (3.0, -0.95), (7.0, -13.0), (-7.0, -13.0)])
    path = sg.Polygon(corners).buffer(-1.5, join_style=2).buffer(1.5, 6).exterior
    count = 64 if m.hero else 18
    loop = np.array([path.interpolate(i / count, normalized=True).coords[0] for i in range(count)])
    for side, around_corner, y in ((-1, 39.0, 48.95), (1, 55.0, 49.4)):
        a = math.radians(around_corner)
        n = np.array([side * math.sin(a), 0, math.cos(a)])
        across = np.cross([0, 1.0, 0], n)
        frame = np.column_stack([across, [0, 1, 0], n])
        foot = np.array([side * (HALF - ROUND), y, corner(FRONT)[1]]) + n * (ROUND - 0.15)
        m.mesh(place(washer, at=foot, matrix=frame), "bright", shade="point")
        m.mesh(place(shape, at=foot, matrix=frame), "bright", shade="point")
        for shift in (2.76, 3.94):
            p = foot + np.outer(loop[:, 0], across) + np.outer(loop[:, 1], [0, 1.0, 0]) + np.outer(shift + (loop[:, 1] + 0.95) * 0.04, n)
            m.mesh(tube(p, 0.58, 10 if m.hero else 3), "bright", shade="point")


# -- Accessory shoe ----------------------------------------------------------


def shoe(m):
    x, floor = 8.1, 93.1
    # Black wedge between the sloping roof and the level shoe
    points = [(x + s * w, y, z) for s in (-1, 1) for w, y, z in ((10.0, 92.1, 4.2), (10.0, 92.1, -13.1), (10.15, 85.0, -DEEP - 0.15), (10.0, 90.9, 4.3), (10.15, 85.0, -13.0))]
    wedge = hull(points)
    wedge = soft(wedge, [e for e in wedge.edges() if e.bounding_box().max.Z < -13 and e.length > 3], 0.6)
    m.add(wedge, "plastic")

    # The shoe, folded from one sheet: a floor whose front and rear edges are bent down, and two rails
    front, rear, half, wall = 4.9, -12.7, 10.5, 0.7
    sheet = block(x - half + 0.8, x + half - 0.8, floor - 0.75, floor, rear - 0.1, front)
    sheet += block(x - half + 0.8, x + half - 0.8, floor - 1.5, floor - 0.4, front - 1.4, front) + block(x - half + 0.8, x + half - 0.8, floor - 1.1, floor - 0.4, rear - 0.1, rear + 1.2)
    m.add(soft(sheet, [e for e in sheet.edges() if e.length > 5 and e.center().Y > floor - 0.1 and (e.center().Z > front - 0.1 or e.center().Z < rear)], 0.85), "sheet")
    for side in (-1, 1):
        r, high = 1.25 - wall / 2, 96.25 - wall / 2
        edge = half - wall / 2
        steps = 6 if m.hero else 2
        bend = [(edge - r + r * math.cos(a), high - r + r * math.sin(a)) for a in np.linspace(math.pi / 2, 0, steps)]
        foot = [(edge - 0.6 + 0.6 * math.cos(a), floor - 0.45 + 0.6 * math.sin(a)) for a in np.linspace(0, -math.pi / 2, steps)]
        profile = sg.LineString([(side * u, v) for u, v in [(7.35, high), *bend, *foot]]).buffer(wall / 2, 4 if m.hero else 1, cap_style=2, join_style=1)
        rail = extrude(solid2d(profile, Plane(origin=(x, 0, rear + 0.05))), amount=front - 0.8 - rear, dir=(0, 0, 1))
        if m.hero:
            # The rails have round corners inside
            tip = front - 0.75
            corner_piece = plan(sg.box(7.0, tip - 1.1, 8.45, tip + 0.5).difference(sg.Point(8.45, tip - 1.1).buffer(1.1, 12)), 95.0, 97.0)
            rail -= Pos(x, 0, 0) * (corner_piece if side > 0 else mirror(corner_piece, about=Plane.YZ))
        m.add(rail, "sheet")
        # Spring that holds the flash: a leaf that rises from the floor to its middle
        leaf = sg.LineString([(1.8, floor + 0.05), (0.2, floor + 0.35), (-4.2, floor + 1.55), (-8.6, floor + 0.35), (-10.2, floor + 0.05)]).buffer(0.13, 4, cap_style=2)
        u0, u1 = (6.9, 9.7) if side > 0 else (-9.7, -6.9)
        m.add(extrude(solid2d(leaf, Plane(origin=(x + u0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))), amount=u1 - u0, dir=(1, 0, 0)), "sheet", seen="hero")
    m.turn([(0.98, 0.06), (0.98, 0.5), (0.98, 1.75), (0, 1.8)], "turned", at=(x - 0.05, floor, 2.6), axis="y", bevel=0.12, shade="point")


# -- Winding, release, frame counter -----------------------------------------


def wind_side(m):
    # Lever: a plate around the hub, whose arm runs behind the speed dial to a black tip
    x, z = -46.45, 4.5
    m.turn([(7.6, 0), (7.6, 1.0)], "void", at=(x, TOP, z), axis="y", bevel=0)
    front = bowed([(-38.2, 4.6), (-38.35, 1.6), (-37.4, -1.4), (-35.4, -4.2), (-32.5, -7.0), (-29.0, -9.2), (-25.0, -11.0)])
    back = bowed([(-26.0, -17.5), (-32.0, -16.9), (-36.8, -13.6), (-42.1, -9.0), (-47.3, -4.4), (-51.0, -2.3)])
    plate = sg.Point(x, z).buffer(8.3, 40).union(sg.Polygon([*front, *back, (x, z)]))
    m.mesh(place(slab(plate, 2.0, edge=0.2, steps=2), at=(0, TOP + 0.75, 0), matrix=UP), "turned")
    v, _, f = flat(plate, print=False)
    m.mesh(_outward(np.column_stack([v[:, 0], np.full(len(v), TOP + 0.75), v[:, 1]]), np.tile([0.0, -1.0, 0.0], (len(v), 1)), f), "turned", shade="point", seen="hero")
    tip = sg.Polygon([(-29.0, -10.4), (-30.9, -12.2), (-32.3, -16.2), (-32.55, -17.9), (-31.7, -18.8), (-26.0, -20.9), (-19.9, -23.0), (-17.9, -23.2), (-16.4, -22.3), (-15.75, -20.6), (-16.3, -19.0), (-18.6, -15.9), (-20.8, -13.4), (-23.0, -11.6)])
    tip = tip.buffer(-0.8).buffer(1.3, 6).buffer(-0.5, 6)
    solid = plan(tip, 75.9, 81.25)
    m.add(soft(solid, edges_at(solid, 81.25), 0.6), "plastic")

    # Hub with the release in its middle: one polished cone that leans in toward the flat top and has a narrow bevel
    # along its lower edge, then a polished dish that falls to the button standing in it
    at = (x, TOP, z)
    m.turn([(7.55, 2.4), (7.55, 2.9)], "void", at=at, axis="y", bevel=0)
    crisp = dict(at=at, axis="y", bevel=0, shade="point", segments=72)
    m.turn([(7.6, 2.87), (7.92, 2.87), (8.2, 3.95)], "bright", marks=0.5, **crisp)
    m.turn([(8.2, 3.95), (7.64, 6.3)], "bright", marks=0, **crisp)
    m.turn([(7.64, 6.3), (6.42, 6.3)], "turned", **crisp)
    m.turn([(6.42, 6.3), (6.4, 5.75)], "bright", marks=0.5, **crisp)
    m.turn([(6.4, 5.75), (3.5, 4.4)], "bright", at=at, axis="y", bevel=0, marks=0.15, segments=72)
    m.turn([(3.8, 4.1), (3.2, 4.1)], "void", at=at, axis="y", bevel=0)
    m.turn([(3.35, 4.0), (3.35, 7.15), (3.12, 7.35), (1.95, 7.35), (1.66, 7.05), (1.6, 5.4)], "turned", at=at, axis="y", bevel=0.1)
    if m.hero:
        thread = [(1.7, 7.0)]
        for i in range(5):
            thread += [(1.42, 6.75 - 0.36 * i), (1.66, 6.57 - 0.36 * i)]
        m.turn([*thread, (1.5, 4.9)], "turned", at=at, axis="y", bevel=0, shade="point", segments=36)
    m.turn([(1.62, 4.95 if m.hero else 5.4), (0, 4.95 if m.hero else 5.4)], "void", at=at, axis="y", bevel=0)

    # Frame counter under its window, read from above with the front of the camera at the top
    cx, cz = -61.95, 4.15
    m.mesh(label(slot2d(9.35, 5.7, 0.35, segments=4), (cx, TOP, cz), "y", lift=0.015), "black", shade="point")
    m.mesh(label(slot2d(9.1, 5.45, 0.3, segments=4), (cx, TOP, cz), "y", lift=0.03), "counter")

    def on(shape, zone, lift=0.05):
        m.mesh(label(shape, (cx, TOP, cz), "y", lift=lift), zone, shade="point")

    middle, r = (-0.70, -4.85), 5.17
    window = slot2d(9.0, 5.35, 0.3, segments=4)
    marks = []
    for i in range(-6, 7):
        a = 90 - 7.1 * i
        long = 0.32 if i % 5 else 0.6
        marks.append(shapely.affinity.rotate(sg.box(r - 0.32, -0.19, r + long, 0.19), a, origin=(0, 0)))
    on(shapely.affinity.translate(shapely.ops.unary_union(marks), *middle).intersection(window), "dialink")
    on(shapely.affinity.translate(cut("15", 1.55, 0.22, width=0.85), -1.35, 1.7), "dialink")
    on(shapely.affinity.translate(shapely.affinity.rotate(cut("A", 1.2, 0.18), -32, origin=(0, 0)), 2.45, 0.6), "dialred")
    on(sg.Polygon([(-1.0, -2.65), (-1.0, -0.65), (0.1, -0.65), (0.1, -2.65)]).buffer(-0.3).buffer(0.3, 4), "dialink")
    m.mesh(label(fitted("2718365", 10.1, 2.05, 0.31, 0.36), (-62.4, TOP, -6.85), "y"), "inkmodel", shade="point")
    # Where the film lies
    mark = sg.Point(0, 0).buffer(1.02, 20).difference(sg.Point(0, 0).buffer(0.76, 20)).union(sg.box(-2.65, -0.13, 2.65, 0.13))
    m.mesh(label(mark, (-13.75, TOP, -12.0), "y"), "inkwine", shade="point")


def speeds(m):
    """Shutter speeds and film speed. The figures read from the rim inwards."""
    x, z, face = -22.48, 0.41, 84.75
    at = (x, 0, z)
    m.turn([(11.2, TOP - 0.05), (11.2, TOP + 0.4), (9.75, TOP + 0.95), (9.2, TOP + 0.95)], "bright", at=at, axis="y", bevel=0.04, marks=0, shade="point", segments=72)
    m.turn([(9.3, TOP + 0.6), (9.3, 79.0), (8.9, 79.1), (8.9, 79.6)], "turned", at=at, axis="y", bevel=0.05)
    m.turn([(8.8, 79.35), (9.95, 79.35), (9.95, 84.2)], "turned", at=at, axis="y", bevel=0.05)
    m.turn([(9.9, 84.1), (10.35, 84.15), (10.35, 84.45), (9.95, 84.95), (9.6, 84.95), (9.55, 84.6)], "sheet", at=at, axis="y", bevel=0.06, shade="point")
    m.turn([(9.6, face), (0, face)], "face", at=at, axis="y", bevel=0)
    # Its edge: tall ribs, and between them columns of three pads
    if m.hero:
        tall, pad = slab(slot2d(1.55, 4.75, 0.12, segments=2), 0.62, edge=0.14, steps=1), slab(slot2d(1.5, 1.38, 0.12, segments=2), 0.55, edge=0.16, steps=1)
        out = []
        for i in range(36):
            a = 2 * math.pi * (i + 0.5) / 36
            side, outward = np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])
            frame = np.column_stack([side, [0, 0, 1.0], outward])
            for h, shape in ([(81.85, tall)] if i % 2 else [(80.2, pad), (81.85, pad), (83.5, pad)]):
                out.append(place(shape, at=outward * 9.9 + np.array([0, 0, h]), matrix=frame))
        m.mesh(place(merge(out), at=at, axis="y"), "turned", shade="point")
    else:
        m.turn([(10.4, 79.5), (10.4, 84.2)], "turned", at=at, axis="y", bevel=0)

    def on(shape, zone, lift=LIFT):
        m.mesh(place(shape, at=(x, face + lift, z), matrix=READ), zone, shade="point")

    def radial(text, angle, outer, zone, height=2.1, width=0.9, stroke=0.3, gap=0.2, lift=LIFT):
        shape = shapely.affinity.translate(cut(text, height, stroke, width=width, spacing=gap, align="left"), -outer, 0)
        on(place(flat(shape), turn=angle - 180), zone, lift)

    step = 27.07
    for i, name in enumerate(["B", "1", "2", "4", "8", "15", "30", "60", "125", "250", "500", "1000"]):
        long = len(name)
        radial(name, 181.7 - step * (i - 1), 8.5 if name != "1" else 8.3, "dialred" if name == "60" else "dialink", height=1.95 if long > 3 else 2.15, width=(0.9, 0.9, 0.8, 0.76)[long - 1])
    # Opening on the film speeds, with a black step on one side
    angle = 228.5
    on(flat(shapely.affinity.rotate(sg.Polygon([(4.4, 1.1), (9.3, 1.3), (9.2, 2.3), (4.1, 2.0)]), angle, origin=(0, 0))), "void", 0.02)
    radial("100", angle, 8.35, "dialink", height=1.85, width=0.82, stroke=0.25)
    for a, r in ((228.5, 8.9), (237.0, 8.9)):
        t = math.radians(a)
        on(flat(sg.Point(r * math.cos(t), r * math.sin(t)).buffer(0.2, 6)), "dialink", 0.04)
    radial("ASA", angle - 1.0, 3.75, "dialyellow", height=1.55, width=1.02, stroke=0.24, gap=0.22)
    # The screw sits off the middle
    cross_head(m, (x - 0.9, face, z + 1.7), "y", 1.3, 38, height=0.45)
    # Red mark on the collar that the speeds are set to
    m.mesh(label(sg.box(-0.85, -0.55, 0.85, 0.55), (x + 10.35, TOP + 0.78, z - 0.3), "y"), "inkwine", shade="point")


# -- Rewinding ----------------------------------------------------------------


def rewind_side(m):
    x, z = 54.6, -0.7
    at = (x, 0, z)
    m.turn([(11.15, TOP - 0.05), (11.15, TOP + 0.45), (9.7, TOP + 0.95), (9.0, TOP + 0.95)], "bright", at=at, axis="y", bevel=0.04, marks=0, shade="point", segments=72)
    m.turn([(9.25, TOP + 0.5), (9.25, 79.6)], "neck", at=at, axis="y", bevel=0, marks=0)
    groove = 0.45
    m.turn([(9.1, 79.5), (10.0, 79.55), (10.1, 79.7), (10.1, 80.45), (10.1 - groove, 80.5), (10.1 - groove, 80.72), (10.1, 80.77), (10.1, 81.72), (10.1 - groove, 81.77), (10.1 - groove, 82.0), (10.1, 82.05), (10.1, 82.75), (9.1, 83.45)], "bright", at=at, axis="y", bevel=0.06, shade="point", marks=0.5, segments=72)
    # The crank lies flush in the top between two slits, which run over the edge on one side. A gap at its other end lets a finger under it
    angle, half, shift = math.radians(10.2), 3.19, 0.4
    c, s = math.cos(angle), math.sin(angle)

    def on(points, zone, lift=0.03):
        """A strip on the top, given as rows of two points in the direction of the crank, that follows the bevel."""
        q = np.asarray(points, float).reshape(-1, 2)
        far = np.hypot(q[:, 0], q[:, 1])
        slope = 0.7
        high = 83.45 - np.clip(far - 9.1, 0, 1.0) * slope
        u, w = q[:, 0] * c - q[:, 1] * s, q[:, 0] * s + q[:, 1] * c
        radial = np.stack([-u, np.zeros(len(u)), w], 1) / np.maximum(far, 0.1)[:, None]
        n = np.where((far > 9.12)[:, None], (radial * slope + [0, 1, 0]) / math.hypot(slope, 1), [0.0, 1.0, 0.0])
        v = np.stack([x - u, high, z + w], 1) + n * lift
        k = np.arange(0, len(q) - 2, 2)
        m.mesh(_outward(v, n, np.concatenate([np.stack([k, k + 1, k + 3], 1), np.stack([k, k + 3, k + 2], 1)])), zone, shade="point")

    top, wide, bevel = disc2d(9.16, segments=18), 0.13, 0.06
    for w in (shift - half, shift + half):
        edge = math.sqrt(10.1**2 - w * w)
        start = math.sqrt(9.1**2 - w * w)
        on([(u, w + d) for u in (-edge, -(edge + start) / 2, -start, 0.15 - start if m.hero else 8.4) for d in (-wide, wide)], "black")
        top = top.difference(sg.Polygon([(w * s - u * c, -u * s - w * c) for u, w in ((0.1 - start, w - wide + bevel), (8.4, w - wide + bevel), (8.4, w + wide - bevel), (0.1 - start, w + wide - bevel))]))
    if m.hero:
        m.mesh(place(slab(top, 0.35, edge=bevel, steps=1), at=(x, 83.1, z), axis="y"), "turned", shade="point")
    m.turn([(9.3, 83.1), (0, 83.1)] if m.hero else [(9.1, 83.45), (0, 83.45)], "black" if m.hero else "turned", at=at, axis="y", bevel=0, shade="point", segments=72)
    count = 10 if m.hero else 3
    for i in range(count):
        w0, w1 = (shift - half + 2 * half * (i + k) / count for k in (0, 1))
        on([(u, w) for u in (8.4, 8.75, 9.0) for w in (w0, w1)], "black", 0.05)
        on([(u, w) for u in (9.0, 9.1, 9.45) for w in (w0, w1)], "shade", 0.05)
    on([(u, w) for w in (shift - half, shift + half) for u in (8.33, 8.47)], "void", 0.06)
    # Maker's name, read from the back of the camera
    for text, x0, x1, dz in (("MINOLTA", 41.6, 28.7, -4.97), ("CAMERA", 41.3, 28.7, -7.8), ("CO.,LTD.", 41.6, 30.1, -10.7)):
        m.mesh(label(fitted(text, x0 - x1, 1.92, 0.34, 0.3), ((x0 + x1) / 2, TOP, dz), "y"), "inkmaker", shade="point")


# -- Back ------------------------------------------------------------------


def back(m):
    look = np.diag([-1.0, 1.0, -1.0])
    # Eyepiece: a black frame in two steps, whose walls slope in to the glass
    def plate(x, y, w, h, r, z, amount, edge):
        part = extrude(solid2d(slot2d(w, h, r, segments=8 if m.hero else 2), Plane(origin=(x, y, z), z_dir=(0, 0, -1), x_dir=(-1, 0, 0))), amount=amount, dir=(0, 0, -1))
        return soft(part, [e for e in part.edges() if abs(e.center().Z - z + amount) < 0.02], edge) if m.hero else part

    ox, oy = 8.3, 67.95
    funnel = hull([(ox + sx * w, oy + sy * h, z) for sx in (-1, 1) for sy in (-1, 1) for w, h, z in ((8.75, 6.0, -DEEP - 4.3), (8.75, 6.0, -DEEP - 3.9), (7.8, 5.55, -DEEP - 0.35))])
    if m.hero:
        funnel = soft(funnel, [e for e in funnel.edges() if e.bounding_box().max.Z - e.bounding_box().min.Z > 0.3], 0.7)
    m.add((plate(8.2, 67.4, 23.6, 17.6, 2.1, -DEEP + 0.1, 2.0, 0.5) + plate(8.2, 67.5, 21.9, 16.1, 1.8, -DEEP, 4.1, 0.7)) - funnel, "plastic")
    m.mesh(place(flat(slot2d(16.4, 11.8, 0.9), print=False), at=(ox, oy, -DEEP - 0.42), matrix=look), "eye")
    # Its foot reaches down to the door, and the finder is dark in one corner
    m.add(block(-1.9, 17.7, 57.0, 60.0, -DEEP - 0.9, -DEEP + 0.2), "black")
    dark = sg.Polygon([(7.6, 62.5), (15.9, 62.5), (15.9, 67.8), (13.3, 67.9), (13.3, 67.25), (7.6, 67.5)])
    m.mesh(label(shapely.affinity.scale(shapely.affinity.translate(dark, -ox, -oy), -1, 1, origin=(0, 0)), (ox, oy, -DEEP - 0.42), "-z"), "void", shade="point")
    for sx, turn in ((38.9, 45), (-31.2, 40)):
        flush_screw(m, (sx, 61.1, -DEEP), "-z", 1.32, turn=turn)

    # Reminder of the film speed, let into the door
    x, y, z = -7.55, 29.3, -DEEP + 0.1
    m.turn([(15.9, 0), (15.9, 0.75), (15.4, 0.95), (12.05, 0.95), (11.9, 0.75), (11.8, 0.3)], "cast", at=(x, y, z), axis="-z", bevel=0.15)
    m.turn([(11.85, 0.35), (0, 0.35)], "face", at=(x, y, z), axis="-z", bevel=0)
    m.turn([(5.85, 0.3), (5.7, 0.8), (5.5, 0.9), (0, 0.9)], "face", at=(x, y, z), axis="-z", bevel=0.1)

    def on(mesh, zone, lift):
        m.mesh(place(mesh, at=(x, y, z - lift), axis="-z"), zone, shade="point")

    outer = {"6400": 18.1, "3200": 41.5, "1600": 63, "800": 84, "400": 102, "200": 120, "160": 137, "100": 153.1, "80": 169.5, "64": 184.2, "50": 199.7, "40": 214.6, "32": 229.3, "25": 243.5, "20": 257.7, "16": 271.1, "12": 284.3, "10": 297, "8": 309.9, "6": 323.3}
    inner = {"39": 17.5, "36": 40.7, "33": 64, "30": 84.3, "27": 104.2, "24": 120.7, "23": 137.6, "21": 154.6, "20": 169.6, "19": 184.9, "18": 199.3, "17": 213.5, "16": 228.5, "15": 243.3, "14": 257.5, "13": 270.6, "12": 284.1, "11": 296.6, "10": 309.2, "9": 322.8}
    for table, r, high, wide, stroke, zone in ((outer, 9.66, 1.6, 0.61, 0.24, "dialink"), (inner, 7.02, 1.4, 0.6, 0.22, "dialorange")):
        for text, a in table.items():
            narrow = 0.28 * text.count("1")
            on(ring_text(fitted(text, len(text) * wide + (len(text) - 1) * 0.17 - narrow, high, stroke, 0.17 / (high - stroke)), r, at_angle=a), zone, 0.35)
    on(flat(sg.box(-0.63, -0.68, -0.05, 4.74)), "dialink", 0.93)
    for text, dy, high, zone in (("ASA", -1.77, 1.58, "dialink"), ("DIN", -3.87, 1.5, "dialorange")):
        on(flat(shapely.affinity.translate(fitted(text, 4.23, high, 0.27, 0.32), -0.27, dy)), zone, 0.93)
    # Screw with a raised, rounded hexagon inside its rim
    at = (-16.4, 27.2, z)
    m.turn([(1.84, 0.3), (1.84, 0.82), (1.62, 0.9), (1.45, 0.72), (0, 0.72)], "turned", at=at, axis="-z", bevel=0.06, shade="point")
    hexagon = sg.Polygon([(1.02 * math.cos(a), 1.02 * math.sin(a)) for a in np.linspace(0.2, 0.2 + 2 * math.pi, 7)[:-1]]).buffer(-0.2).buffer(0.2, 3)
    m.mesh(place(slab(hexagon, 0.24, edge=0.12), at=(at[0], at[1], z - 0.7), axis="-z"), "sheet", shade="point")


# -- Underneath --------------------------------------------------------------


def underneath(m):
    flush_screw(m, (-68.76, 0, 2.16), "-y", 1.35, turn=5)
    flush_screw(m, (68.36, 0, 6.31), "-y", 1.35, turn=38)
    # Tripod socket, brass inside. The bore for it is cut in shell()
    x, z = BORE
    m.mesh(label(disc2d(5.25, inner=4.9), (x, 0, z), "-y", lift=0.02), "black", shade="point")
    m.turn([(5.13, 0), (5.13, 0.1), (3.65, 0.1), (3.35, -0.2)], "turned", at=(x, 0, z), axis="-y", bevel=0.05)
    if m.hero:
        thread = [(3.4, -0.1)]
        for i in range(6):
            thread += [(3.0, -0.6 - 0.95 * i), (3.35, -1.05 - 0.95 * i)]
        m.turn([*thread, (3.0, -6.2)], "brass", at=(x, 0, z), axis="-y", bevel=0, shade="point", segments=48)
        m.turn([(3.1, -5.0), (0, -5.0)], "void", at=(x, 0, z), axis="-y", bevel=0)
    else:
        m.turn([(3.4, 0.06), (0, 0.06)], "void", at=(x, 0, z), axis="-y", bevel=0)

    # Battery cover: rows of small pyramids inside a black ring, with two holes for a key
    x, z = -24.07, 2.93
    m.turn([(9.53, 0), (9.53, 0.14), (8.85, 0.14), (8.8, 0.02)], "black", at=(x, 0, z), axis="-y", bevel=0.05)
    m.mesh(label(disc2d(8.85), (x, 0, z), "-y", lift=0.03), "turned")
    m.mesh(place(pyramids(disc2d(8.75), 1.06, 0.33, 43.0), at=(x, -0.04, z), axis="-y"), "turned", shade="point", seen="hero")
    for hx, hz in ((-18.85, 5.75), (-29.3, 0.0)):
        m.mesh(label(disc2d(0.5, segments=8), (hx, -0.4, hz), "-y"), "void", shade="point")

    # Switch of the meter
    x, z = 35.45, 0.88
    m.turn([(5.67, 0), (5.67, 0.6), (5.5, 0.85), (5.28, 0.8), (5.2, 0.45)], "gloss", at=(x, 0, z), axis="-y", bevel=0.1)
    m.mesh(label(disc2d(5.3), (x, -0.45, z), "-y", lift=0), "turned")
    m.mesh(place(pyramids(disc2d(5.2, inner=2.75), 0.8, 0.27, 0.0), at=(x, -0.47, z), axis="-y"), "turned", shade="point", seen="hero")
    m.turn([(2.72, 0.4), (2.72, 0.85), (0, 0.9)], "dialwhite", at=(x, 0, z), axis="-y", bevel=0.06, shade="point")
    line = shapely.affinity.rotate(sg.box(0.0, -0.2, 2.7, 0.2), 57, origin=(0, 0))
    m.mesh(label(line, (x, -0.9, z), "-y"), "dialorange", shade="point")
    for text, x0, x1, dz, gap in (("B.C.", 26.6, 30.4, 6.2, 0.02), ("OFF", 33.27, 37.7, 8.88, 0.24), ("ON", 41.4, 45.0, 6.18, 0.24)):
        m.mesh(label(fitted(text, x1 - x0, 2.4, 0.34, gap), ((x0 + x1) / 2, 0, dz), "-y"), "ink", shade="point")
    # Stamped without paint: a dark and a light edge
    for shift, zone, stroke in ((0.05, "shade", 0.26), (-0.07, "sheet", 0.2)):
        shape = fitted("JAPAN", 12.0, 2.58, stroke, 0.3)
        m.mesh(label(shape, (7.75 + shift, 0 if shift > 0 else -0.02, 11.05 + shift), "-y"), zone, shade="point", seen="hero")

    # Rewind button in its hollow
    x, z = -37.7, -4.75
    m.mesh(label(disc2d(2.3), (x, 2.6, z), "-y", lift=0.03), "void", shade="point")
    m.turn([(1.9, -2.6), (1.9, 0.0), (0, 0.05)], "turned", at=(x, 0, z), axis="-y", bevel=0.15)


# -- Lens ------------------------------------------------------------------


def arc_word(text, start, end, radius, height, stroke, z, spacing=0.34):
    """An engraved word that fills the arc from start to end, tops outward."""
    shape = fitted(text, abs(math.radians(start - end)) * radius, height, stroke, spacing)
    return ring_text(shape, radius, z, at_angle=(start + end) / 2)


def arc_wall(r0, r1, z0, z1, a0, a1, bevel=0.12):
    """A piece of a ring, from angle a0 to a1, that faces outward, both ways along the axis and to both ends."""
    a = np.radians(np.linspace(a0, a1, max(int(abs(a1 - a0) / 3), 2) + 1))
    c, s = np.cos(a), np.sin(a)
    e = bevel
    rows = [(r0, z0), (r1 - e, z0), (r1, z0 + e), (r1, z1 - e), (r1 - e, z1), (r0, z1)]
    v, n, f = [], [], []
    for (ra, za), (rb, zb) in zip(rows, rows[1:]):
        base = sum(len(p) for p in v)
        dr, dz = rb - ra, zb - za
        k = math.hypot(dr, dz)
        nr, nz = dz / k, -dr / k
        for r, z in ((ra, za), (rb, zb)):
            v.append(np.column_stack([r * c, r * s, np.full_like(a, z)]))
            n.append(np.column_stack([nr * c, nr * s, np.full_like(a, nz)]))
        i = np.arange(len(a) - 1)
        f += [np.column_stack([base + i, base + i + 1, base + i + 1 + len(a)]), np.column_stack([base + i, base + i + 1 + len(a), base + i + len(a)])]
    for t, side in ((a[0], 1), (a[-1], -1)):
        base = sum(len(p) for p in v)
        ct, st = math.cos(t), math.sin(t)
        v.append(np.array([[r0 * ct, r0 * st, z0], [r1 * ct, r1 * st, z0], [r1 * ct, r1 * st, z1], [r0 * ct, r0 * st, z1]]))
        n.append(np.tile([st * side, -ct * side, 0], (4, 1)))
        f.append(np.array([[0, 1, 2], [0, 2, 3]]) + base)
    return _outward(np.concatenate(v), np.concatenate(n), np.concatenate(f))


def grip_outline():
    """The focus ring from the front: fourteen pads of nine ridges, with plain hollows between them."""
    out = []
    period, pad, ridges = 360 / 14, 18.2, 9
    for i in range(14):
        start = 90 + period * i - pad / 2
        out.append((start - 0.9, 30.2))
        for k in range(ridges):
            a = start + pad * k / ridges
            w = pad / ridges
            out += [(a + 0.08 * w, 30.62), (a + 0.34 * w, 31.2), (a + 0.5 * w, 31.32), (a + 0.66 * w, 31.2), (a + 0.92 * w, 30.62)]
        out += [(start + pad + 0.9, 30.2), (start + pad + (period - pad) / 2, 30.12)]
    return sg.Polygon([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a, r in out])


def lens(m):
    f = FLANGE

    def turn(profile, zone="barrel", **options):
        m.turn([(r, h + f) for r, h in profile], zone, at=(AX, AY, 0), **options)

    def on(mesh, zone="inkbarrel"):
        m.mesh(place(mesh, at=(AX, AY, f)), zone, shade="point")

    # Aperture ring in plain metal, finely ribbed but for the field with the figures
    turn([(28.9, -0.1), (29.35, 0.0), (29.55, 0.35), (30.0, 2.2), (30.3, 4.2)], "alloy", bevel=0.12)
    turn([(30.2, 4.12), (31.2, 4.15)], "alloy", bevel=0)
    turn([(31.2, 4.15), (31.61, 4.5), (31.61, 8.65), (30.9, 9.25)], "alloy", bevel=0, teeth=(220, 0.32, f + 3.0, f + 11.0, "v") if m.hero else None, shade="point")
    turn([(31.0, 9.15), (30.4, 9.65), (30.0, 9.65)], "alloy", bevel=0)
    if m.hero:
        on(arc_wall(31.2, 31.66, 4.2, 8.62, 90 - 33.3, 90 + 33.8, 0.2), "alloy")
    on(arc_wall(29.0, 31.2, -0.2, 2.2, 90 - 16.6, 90 - 4.9, 0.2), "alloy")
    for angle, text in ((22.7, "1.7"), (14.6, "2.8"), (7.6, "4"), (0.4, "5.6"), (-6.8, "8"), (-13.55, "11"), (-20.9, "16")):
        whole, _, part = text.partition(".")
        if part:
            shape = cut(whole + ".", 2.0, 0.3, width=0.9, spacing=0.17, align="right")
            small = shapely.affinity.translate(cut(part, 1.55, 0.28, width=0.9, align="left"), 0.45, -0.22)
            shape = shapely.affinity.translate(shape.union(small), 0.35, 0)
        else:
            shape = cut(text, 2.0, 0.3, width=0.9, spacing=0.24)
        on(around(shape, 31.68, 6.4, at_angle=90 + angle), "inkfigures")

    # Fixed ring with the marks for depth of field
    turn([(30.3, 9.5), (30.18, 9.7), (30.18, 14.33), (29.3, 14.33)], bevel=0.12)
    for d in (1.6, 3.45, 6.9, 9.9, 12.95):
        for side in (-1, 1):
            on(around(sg.box(-0.13, -0.5, 0.13, 0.5), 30.2, 13.75, at_angle=90 + side * d))
    for d, text in ((12.5, "16"), (6.7, "8"), (3.25, "4"), (-3.7, "R"), (-7.3, "8"), (-13.5, "16")):
        on(around(cut(text, 1.7 if text != "R" else 1.45, 0.24, width=0.86, spacing=0.2), 30.2, 11.95, at_angle=90 + d), "inkred" if text == "R" else "inkbarrel")
    on(around(sg.Polygon([(0, 1.8), (0.72, 0), (0, -1.8), (-0.72, 0)]), 30.2, 12.1), "inkbarrel")
    a = math.radians(90 + 53.8)
    outward, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    dome = lathe([(0.85 * math.cos(t), 0.42 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 5)], segments=20, bevel=0, smooth=180)
    m.mesh(place(dome, at=np.array([AX, AY, f + 12.0]) + outward * 30.15, matrix=np.column_stack([side, [0, 0, 1.0], outward])), "bead", shade="point")

    # Focus ring: distances, then the grip, a shoulder and a bright line
    turn([(29.42, 14.2), (29.42, 22.1)], bevel=0)
    metres = ((7.4, "10"), (15.4, "5"), (25.25, "3"), (38.9, "2"), (52.5, "1.5"), (67.7, "1.2"), (82.6, "1"), (106.8, "0.8"), (125.2, "0.7"), (151.2, "0.6"), (169, "0.55"))
    feet = ((8.7, "30"), (16.8, "15"), (25.5, "10"), (36.8, "7"), (52.4, "5"), (66.3, "4"), (91.6, "3"), (113.4, "2.5"), (127, "2.25"), (148.3, "2"), (175, "1.75"))
    for table, h, high, zone in ((metres, 16.5, 2.15, "inkbarrel"), (feet, 19.2, 2.15, "inkgreen")):
        for angle, text in table:
            on(around(cut(text, high, 0.32, width=0.84 if len(text) < 3 else 0.7, spacing=0.17), 29.44, h, at_angle=90 + angle), zone)
    on(around(cut("∞", 3.0, 0.32, width=0.95), 29.44, 17.9, at_angle=90))
    on(around(cut("ft", 2.1, 0.3), 29.44, 19.35, at_angle=90 - 19.5), "inkgreen")
    on(around(cut("m", 2.2, 0.3, width=0.9), 29.44, 16.55, at_angle=90 - 19.65))
    outline = grip_outline() if m.hero else sg.Point(0, 0).buffer(31.0, 12)
    m.mesh(place(slab(outline.difference(sg.Point(0, 0).buffer(26.5, 24)), 7.5, edge=0.45, steps=2), at=(AX, AY, f + 21.9)), "barrel", shade="point")
    rear = shapely.affinity.scale(outline, -1, 1, origin=(0, 0)).difference(sg.Point(0, 0).buffer(29.3, 24))
    m.mesh(place(flat(rear, print=False), at=(AX, AY, f + 21.9), axis="-z"), "barrel", shade="point")
    turn([(30.0, 29.2), (30.9, 29.2), (30.6, 29.6), (29.1, 30.95), (28.9, 31.1)], bevel=0.12)
    turn([(29.0, 31.02), (29.0, 31.4), (28.75, 31.6), (28.0, 31.62)], "rim", bevel=0.08, marks=0.1, shade="point")
    # Fixed front ring
    turn([(28.6, 31.4), (27.75, 31.65), (27.75, 32.35), (27.3, 32.8), (26.6, 32.85)], bevel=0.08)
    turn([(26.7, 32.6), (26.7, 33.1), (27.25, 33.5), (27.25, 36.9)], bevel=0.08)
    turn([(27.25, 36.85), (26.75, 37.28), (26.45, 37.28), (26.4, 37.0)], "rim", bevel=0.05, marks=0.1, shade="point")
    thread = [(26.42, 37.05)]
    for i in range(5):
        thread += [(26.4, 36.9 - i * 0.46), (26.0, 36.67 - i * 0.46)]
    turn([*(thread if m.hero else thread[:1]), (26.0, 34.5), (25.9, 33.2), (25.1, 33.2)], "inner", bevel=0.03, marks=0.3, segments=72 if m.hero else 24)
    face = 33.3
    turn([(25.3, 33.1), (25.3, face), (21.95, face), (21.8, face - 0.2)], "nameplate", bevel=0.05, marks=0.1)
    funnel, r, h = [(21.85, face - 0.15)], 21.6, face - 0.75
    for _ in range(5 if m.hero else 0):
        funnel += [(r, h), (r - 0.44, h - 0.12)]
        r, h = r - 0.5, h - 0.65
    turn([*funnel, (18.95, 29.2), (18.1, 28.15), (17.7, 28.05)], "inner", bevel=0.03, marks=0.4, segments=72 if m.hero else 24)
    # The glass reaches on under its ring, so that the discs inside it are as wide as in the photos
    m.lens(Glass(at=(AX, AY, f + 25.63), radius=25.0, bulge=4.82, depth=14, iris=18.5, blades=6, coats=("#8fa099", "#dee3c4", "#9095a2"), strength=1.3))

    # Name ring
    s, h = 0.32, 2.05
    for text, a, b in (("LENS", 168, 149), ("MADE", 146, 124), ("IN", 120, 112), ("JAPAN", 108.5, 84), ("1:1.7", -24, -40), ("f=55mm", -47.5, -80.6)):
        on(arc_word(text, a, b, 23.5, h, s, face))
    for text, a, b in (("MC", 69.5, 56), ("ROKKOR", 48, 12), ("PF", 3.5, -7), ("MINOLTA", 221, 183.4)):
        on(arc_word(text, a, b, 23.5, h, s, face), "inkmakerlens")
    on(ring_text(sg.box(-0.5, -0.16, 0.5, 0.16), 23.5, face, at_angle=7.4), "inkmakerlens")
    on(arc_word("2718046", 266.7, 234.3, 23.5, h, s, face, spacing=0.3), "inkmodellens")
