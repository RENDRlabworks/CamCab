"""
Praktica MTL 5 (1983), satin chrome with black covering, and the Pentacon auto 50 mm f/1.8.

Measured from studio photos of one camera with its lens from four sides and of a second one
without a lens from the front. Where they were taken from was solved together with the main sizes
of the body; the thread of the lens mount (M42) gives the scale.
"""

import scipy.interpolate
import scipy.spatial

from kit import *
from kit import _outward
from parts import *

ZONES = {
    "chrome": "chrome#cfd6db",
    "bright": "chrome-bright#c1c5c9",
    "turned": "chrome-turned",
    "cap": "chrome-turned#7c7d80",
    "sheet": "chrome-clean",
    "cast": "satin-black~0.63#101515",
    "edge": "satin-black#3e4140",
    "gloss": "enamel-new~0.69#0b0e11",
    "skin": "leatherette@0.58*0.9#1b1f1f",
    "black": "matte-black#222723",
    "grain": "leatherette@0.45*0.6#3d4141",
    "plastic": "plastic-smooth",
    "face": "satin-black~0.80#2b333c",
    "void": "void",
    "eye": "window-blue",
    "counter": "dial-black",
    "barrel": "anodised~0.45#0d1110",
    "rim": "chrome-bright#d2d3d5",
    "inner": "lens-black~0.51#0b0d0d",
    "nameplate": "satin-black~0.69#131919",
    "brass": "brass",
    "nickel": "nickel#d3cabc",
    "bakelite": "plastic-smooth#4a3320",
    "signal": "enamel-red#f0452c",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmakeredge": "ink-white",
    "inkmodel": "ink-grey#5d626b",
    "inkline": "ink-grey#9aa0a9",
    "inkbarrel": "ink-white#e9e6d8",
    "inkmetres": "ink-white#ddd6b4",
    "inkfront": "ink-white#d9dbde",
    "inkred": "ink-red#e0382c",
    "inkmakerlens": "ink-white#d9dbde",
    "inkmodellens": "ink-white#e9e6d8",
    "dialink": "ink-white",
    "dialorange": "ink-orange#ee6a2e",
}

FACTORY = "chrome"
ROLES = {
    "metal": ["chrome"],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmakeredge", "inkmodel", "inkline"],
    "skin": ["skin"],
    "barrel": ["barrel"],
    "barrel-ink": ["inkbarrel", "inkfront", "inkmakerlens", "inkmodellens"],
}

HALF, FRONT, REAR = 70.85, 15.9, -16.1  # half the width of the body, depth of its front and back
CENTRE = 0.75  # its middle
ROUND, ROUND_BACK = 4.7, 8.9  # its corners as seen from above
BASE, LOW, SIDE, LEDGE, TOP = 5.4, 54.0, 60.0, 70.65, 74.6  # base plate, lower edges of the chrome top, the ledge around it, its surface
MID = 7.95  # middle of the prism housing and of the mirror box
AX, AY = 7.67, 32.35  # lens axis
BATTERY = (5.35, 4.45)  # middle of the battery cover underneath
FACE = 30.35  # chrome front of the mirror box
UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])  # lays a slab drawn in (x, z) flat, thickness upwards
READ = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])  # the same for print that is read from above
BACK = np.diag([-1.0, 1.0, -1.0])  # print and parts that face backwards
WINDOW = sg.Polygon([(-55.45, -8.0), (-63.45, -8.0), (-63.45, -11.95), *[(-59.45 + 7.4 * math.sin(a), -5.9 - 7.3 * math.cos(a)) for a in np.linspace(-0.5, 0.5, 9)], (-55.45, -11.95)]).convex_hull  # of the frame counter


def build(m):
    shell(m)
    housing(m)
    mirror_box(m)
    lettering_front(m)
    release(m)
    metering_key(m)
    self_timer(m)
    flash_socket(m)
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


def cut(text, height, stroke, **style):
    """Engraved lettering by its full height, stroke included."""
    return engraved(text, height - stroke, stroke, **style)


def fitted(text, length, height, stroke, spacing=0.24, **style):
    """Engraved lettering, stretched until it is as long as wanted."""
    low, high = 0.2, 3.5
    for _ in range(22):
        width = (low + high) / 2
        x0, _, x1, _ = cut(text, height, stroke, width=width, spacing=spacing, **style).bounds
        low, high = (width, high) if x1 - x0 < length else (low, width)
    shape = cut(text, height, stroke, width=width, spacing=spacing, **style)
    return shapely.affinity.translate(shape, -(shape.bounds[0] + shape.bounds[2]) / 2, 0)


def moved(shape, x=0.0, y=0.0, turn=0.0):
    return shapely.affinity.translate(shapely.affinity.rotate(shape, turn, origin=(0, 0)), x, y)


def joined(shapes):
    return shapely.ops.unary_union(list(shapes))


def slotted(m, at, facing="z", radius=1.5, turn=30.0):
    """A slotted screw with a slightly domed head in its hollow."""
    m.mesh(label(disc2d(radius + 0.08, segments=28), at, facing, lift=0.02), "black", shade="point")
    m.mesh(place(screw(radius, height=0.42, turn=turn, dome=0.25, width=0.2), at=at, axis=facing), "bright", shade="point")


def drum(x, z, r, y0, y1):
    """An upright cylinder between two heights."""
    return extrude(Plane(origin=(x, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * Circle(r), amount=y1 - y0, dir=(0, 1, 0))


def across(n, hint=(1.0, 0, 0)):
    """A frame whose third axis is n and whose first one lies close to hint."""
    n = np.asarray(n, float) / np.linalg.norm(n)
    x = np.asarray(hint, float) - n * (np.asarray(hint, float) @ n)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(n, x), n])


def skin_between(rings, closed=True):
    """A surface through rows of points, with smooth normals. rings is (rows, points, 3)."""
    p = np.asarray(rings, float)
    along = np.gradient(p, axis=0)
    around_it = np.roll(p, -1, 1) - np.roll(p, 1, 1)
    if not closed:
        around_it = np.gradient(p, axis=1)
    n = np.cross(around_it, along)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
    middle = p.mean(1, keepdims=True)
    if closed and ((p - middle) * n).sum() < 0:
        n = -n
    a, b = p.shape[:2]
    k = np.arange(a * b).reshape(a, b)
    if closed:
        k = np.concatenate([k, k[:, :1]], 1)
    q = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
    return _outward(p.reshape(-1, 3), n.reshape(-1, 3), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))


def between(a, b, t):
    """Unit vectors on the way from one to another."""
    angle = math.acos(float(np.clip(a @ b, -1, 1)))
    if angle < 1e-4:
        return np.repeat(a[None], len(t), 0)
    return (np.sin((1 - t) * angle)[:, None] * a + np.sin(t * angle)[:, None] * b) / math.sin(angle)


def pebble(points, radii, steps=4):
    """A convex solid whose corners are balls, each with a radius of its own. The edges run smoothly from one to the next."""
    points = np.asarray(points, float)
    shell = scipy.spatial.ConvexHull(points)
    planes = {}
    for row, corners in zip(shell.equations, shell.simplices):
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
    for (a, b), (f, g) in edges.items():
        n = between(faces[f][0], faces[g][0], t)
        out.append(_outward(np.concatenate([centre[a] + n * radii[a], centre[b] + n * radii[b]]), np.concatenate([n, n]), strip))
    for i, r in enumerate(radii):
        # The part of the ball between the faces that meet here: rings around the middle direction
        mine = [f for f, (_, _, corners, _) in enumerate(faces) if i in corners]
        middle = np.sum([faces[f][0] for f in mine], 0)
        middle /= np.linalg.norm(middle)
        for (a, b), pair in edges.items():
            if i in (a, b):
                rim = between(faces[pair[0]][0], faces[pair[1]][0], t)
                rings = [np.array([between(middle, q, np.array([w]))[0] for q in rim]) for w in (0.0, 0.5, 1.0)]
                n = np.concatenate(rings)
                out.append(_outward(centre[i] + n * r, n, np.concatenate([strip + (steps + 1) * k for k in (0, 1)])))
    return merge(out)


# -- Body ------------------------------------------------------------------


def case(y0, y1, inset=0.0, front=FRONT, rear=REAR, half=HALF, middle=CENTRE, corners=(ROUND, ROUND_BACK)):
    """A slice of the body between two heights, with its walls moved in by inset."""
    x, a, b, f, r = half - inset, front - inset, rear + inset, corners[0] - inset, corners[1] - inset
    c = math.sqrt(0.5)
    side = [((x - f, a), (x - f + f * c, a - f + f * c), (x, a - f)), ((x, b + r), (x - r + r * c, b + r - r * c), (x - r, b))]
    p = [[(middle + u, y0, z) for u, z in arc] for arc in side]
    q = [[(middle - u, y0, z) for u, z in arc] for arc in side]
    edges = [Line(q[0][0], p[0][0]), ThreePointArc(*p[0]), Line(p[0][2], p[1][0]), ThreePointArc(*p[1]), Line(p[1][2], q[1][2]), ThreePointArc(*q[1][::-1]), Line(q[1][0], q[0][2]), ThreePointArc(*q[0][::-1])]
    return extrude(Face(Wire(edges)), amount=y1 - y0, dir=(0, 1, 0))


def way(first, last):
    """Along the outside of the back, from the end at +X to the end at -X, as (x, z, nx, nz). first and last are the depths of the ends."""
    r = ROUND_BACK
    cx, cz = HALF - r, REAR + r
    half = [(x, REAR, 0, -1) for x in np.linspace(0, cx, 4)]
    half += [(cx + r * math.cos(a), cz - r * math.sin(a), math.cos(a), -math.sin(a)) for a in np.linspace(math.pi / 2, 0, 15)[1:]]
    ends = [half + [(HALF, z, 1, 0) for z in np.linspace(cz, end, 3)[1:]] for end in (first, last)]
    return np.array([(CENTRE + x, z, nx, nz) for x, z, nx, nz in ends[0][:0:-1]] + [(CENTRE - x, z, -nx, nz) for x, z, nx, nz in ends[1]])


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


CORNER = 2.2  # radius of the lower corner of the chrome front, where it ends behind the round corner of the body


def loop(count, front=FRONT, rear=REAR, corners=(ROUND, ROUND_BACK), inset=0.0, narrow=0.0):
    """
    Points around the body as seen from above, as (x, z). They begin where the round corner in front at -X
    begins, and loops of other sizes match point by point. Also tells how many points belong to the front.
    """
    f, r, a, b, h = corners[0], corners[1], front, rear, HALF - narrow
    near = CORNER / ROUND
    turn = np.concatenate([np.linspace(0, near, count // 2 + 1), np.linspace(near, math.pi / 2, count // 2 + 2)[1:]])
    arc = lambda x, z, radius, angles, side: [(side * (x + (radius - inset) * math.cos(t)), z + (radius - inset) * math.sin(t)) for t in angles]
    line = lambda p, q, n: [tuple(np.array(p) + (np.array(q) - p) * k / (n + 1)) for k in range(1, n + 1)]
    left = arc(h - f, a - f, f, turn, -1)
    ahead = left + line(left[-1], (-left[-1][0], left[-1][1]), 9) + [(-x, z) for x, z in left[::-1]]
    back = np.linspace(0, -math.pi / 2, count + 1)
    right = arc(h - r, b + r, r, back, 1)
    behind = right + line(right[-1], (-right[-1][0], right[-1][1]), 9) + [(-x, z) for x, z in right[::-1]]
    points = ahead + line(ahead[-1], behind[0], 2) + behind + line(behind[-1], ahead[0], 2)
    return np.array(points) + [CENTRE, 0], len(ahead)


def housing_shell(m):
    """
    Chrome top without the prism. Its front reaches further down than its sides. The ledge around it
    fades out on the round corners, the sides are flat from top to bottom.
    """
    n = 14 if m.hero else 4
    lower, ahead = loop(n)
    inner, _ = loop(n, inset=1.0)
    raised = lambda inset: loop(n, FRONT - 0.85, REAR + 0.85, (3.6, 7.75), inset, 0.02)[0]
    at = lambda q, y: np.column_stack([q[:, 0], np.broadcast_to(y, len(q)), q[:, 1]])
    # Lower edge: on the round corners it steps up to the sides
    h = np.full(len(lower), SIDE)
    way_in = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(lower[:ahead], axis=0).T))])
    way_in = np.minimum(way_in, way_in[::-1])
    h[:ahead] = np.where(way_in < CORNER, LOW + CORNER - np.sqrt(np.maximum(CORNER**2 - (CORNER - way_in) ** 2, 0)), LOW)
    front = [at(lower, h)[:ahead] * (1 - t) + at(lower, SIDE)[:ahead] * t for t in ((0, 0.5, 1) if m.hero else (0, 1))]
    m.mesh(skin_between(front, closed=False), "chrome")
    outer, reach = at(lower, h), at(inner, h)
    begin, end = np.array([[outer[0]], [outer[ahead - 1]]]), np.array([[reach[0]], [reach[ahead - 1]]])
    raise_ = lambda q: q * [1, 0, 1] + [0, SIDE, 0]
    outer = np.concatenate([raise_(begin[0]), outer[:ahead], raise_(begin[1]), outer[ahead:]])
    reach = np.concatenate([raise_(end[0]), reach[:ahead], raise_(end[1]), reach[ahead:]])
    lip = skin_between([outer, reach])
    if lip[1][:, 1].mean() > 0:
        lip = (lip[0], -lip[1], lip[2][:, ::-1])
    m.mesh(lip, "chrome", shade="point")
    # Up to the ledge, then the raised middle with its round edge
    top, r, rows = raised(0), 0.68, [at(lower, SIDE), at(lower, LEDGE - 2.0), at(lower, LEDGE - 0.68)]
    blend = lambda t, y: at(lower + (top - lower) * t, y)
    for a in np.linspace(0, math.pi / 2, 7 if m.hero else 2)[1:]:
        rows.append(blend(r * (1 - math.cos(a)) / 0.85, LEDGE - r + r * math.sin(a)))
    m.mesh(skin_between([*rows, blend(0.88, LEDGE + 0.01), blend(0.97, LEDGE + 0.05), blend(1.0, LEDGE + 0.14)]), "chrome")
    r, rows = 1.25, [at(top, LEDGE + 0.14), at(top, TOP - 2.2)]
    rows += [at(raised(r * (1 - math.cos(a))), TOP - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 8 if m.hero else 3)]
    rows.append(at(raised(r + 0.6), TOP))
    m.mesh(skin_between(rows), "chrome")
    lid = sg.Polygon(raised(r + 0.5))
    if m.hero:
        rim = np.array(WINDOW.exterior.coords[:-1])
        for high, low, zone in ((TOP - 0.003, TOP - 0.3, "chrome"), (TOP - 0.3, TOP - 2.1, "black")):
            v, n, f = skin_between([at(rim, high), at(rim, low)])
            m.mesh((v, -n, f[:, ::-1]) if ((v - v.mean(0)) * n).sum() > 0 else (v, n, f), zone, shade="point")
        lid = lid.difference(WINDOW)
    m.mesh(place(flat(lid, print=False), at=(0, TOP - 0.003, 0), matrix=UP), "chrome")


def far(points, line):
    """Distance of many points to a line through corners."""
    line, best = np.asarray(line, float), np.full(len(points), np.inf)
    for a, b in zip(line, line[1:]):
        t = np.clip((points - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1)
        best = np.minimum(best, np.linalg.norm(points - a - t[:, None] * (b - a), axis=1))
    return best


def outside(s, back=False):
    """Places along the outside of the body, counted from its middle, as (x, z), with the directions outwards and along."""
    depth, r = (-REAR, ROUND_BACK) if back else (FRONT, ROUND)
    straight, turn = HALF - r, r * math.pi / 2
    side, a = np.sign(s) + (s == 0), np.abs(s)
    angle = np.clip((a - straight) / r, 0, math.pi / 2)
    n = np.stack([side * np.sin(angle), np.cos(angle)], 1)
    along = np.stack([np.cos(angle), -side * np.sin(angle)], 1)
    at = np.stack([side * (np.minimum(a, straight) + r * np.sin(angle)), depth - r + r * np.cos(angle) - np.maximum(a - straight - turn, 0)], 1)
    return at, n, along


def covered(q, height, back=False):
    """Points of the covering in the space of the camera. q lists (place along the outside, y), height is how far they stand out."""
    at, n, _ = outside(q[:, 0], back)
    v = np.stack([at[:, 0] + n[:, 0] * height, q[:, 1], at[:, 1] + n[:, 1] * height], 1)
    if back:
        v = v * [-1, 1, -1]
    else:
        v[:, 2] -= 0.75 * smooth((LOW - q[:, 1]) / (LOW - BASE)) * n[:, 1]  # the front leans back a little
    return v + [CENTRE, 0, 0]


def moulded(s, y, border, grooves, back=False, out=0.42, r=0.4):
    """
    The covering between lines s (along the outside, from the middle of the front) and heights y. It is
    rounded off towards its border and has shallow grooves pressed in along some lines.
    """
    def height(q):
        edge = np.clip(far(q, border) / r, 0, 1)
        dent = np.max([0.52 * np.exp(-((far(q, g) / 0.42) ** 2)) for g in grooves], axis=0)
        return out - r * (1 - np.sqrt(1 - (1 - edge) ** 2)) - dent

    q = np.stack(np.meshgrid(s, y, indexing="ij"), -1).reshape(-1, 2)
    h, e = height(q), 0.02
    slope = [(height(q + d) - height(q - d)) / (2 * e) for d in (np.array([e, 0]), np.array([0, e]))]
    _, n, along = outside(q[:, 0], back)
    v, up = covered(q, h, back), -slope[1]
    level = n - along * slope[0][:, None]
    normal = np.stack([level[:, 0], up, level[:, 1]], 1)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    if back:
        normal = normal * [-1, 1, -1]
    k = np.arange(len(q)).reshape(len(s), len(y))
    f = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
    return _outward(v, normal, np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]))


def lip(border, back=False, step=1.5):
    """Closes the covering along its border, given against the clock as seen from outside: a strip that runs inwards from it."""
    points = []
    for a, b in zip(border, border[1:]):
        a, b = np.array(a), np.array(b)
        n = max(int(np.linalg.norm(b - a) / step), 1)
        points += [a + (b - a) * k / n for k in range(n)]
    q = np.array([*points, border[-1]])
    outer, inner = covered(q, np.full(len(q), 0.05), back), covered(q, np.full(len(q), -0.9), back)
    out = []
    for i in range(len(q) - 1):
        a, b, c, d = outer[i], outer[i + 1], inner[i + 1], inner[i]
        n = np.cross(b - a, a - d)
        if np.linalg.norm(b - a) > 0.02:
            out.append(_outward(np.array([a, b, c, d]), np.tile(n / np.linalg.norm(n), (4, 1)), np.array([[0, 1, 2], [0, 2, 3]])))
    return merge(out)


def steps_near(places, low, high, coarse, fine=(0.12, 0.34, 0.62, 1.0)):
    """Lines for a grid: close together beside the given places, far apart elsewhere."""
    marks = {low, high, *(p + d * k for p in places for d in (-1, 1) for k in fine), *np.linspace(low, high, coarse)}
    out = []
    for m in sorted(x for x in marks if low <= x <= high):
        if not out or m - out[-1] > 0.09:
            out.append(m)
    out[-1] = high
    return np.array(out)


def covering(m):
    """
    The black covering with its moulded lines, in one sheet for the front and one for the door. Places along
    the outside count from the middle, towards +X in front and towards -X on the door.
    """
    fine = (0.12, 0.34, 0.62, 1.0) if m.hero else (0.5,)
    rim = (0.05, 0.14, 0.27, 0.42) if m.hero else (0.3,)
    sort = lambda *lists: (lambda q: q[np.concatenate([[True], np.diff(q) > 0.07])])(np.unique(np.concatenate(lists)))

    # Front: the chrome ends at s0, behind the round corner. Each side has its own end and upright line
    flat_part, s0 = HALF - ROUND, HALF - ROUND + ROUND * math.pi / 2
    along = lambda z: s0 + FRONT - ROUND - z
    sides = {1: (along(3.5), along(7.9), along(8.1)), -1: (along(0.9), along(5.3), along(8.3))}
    low, high, edge = BASE + 0.08, SIDE - 0.1, LOW - 0.08
    quarter = np.linspace(0.2, math.pi / 2, 7)
    grooves, top = [[(-sides[-1][0], 8.6), (sides[1][0], 8.6)], [(-sides[-1][1], 12.1), (sides[1][1], 12.1)], [(-s0 + 3, 46.1), (s0 - 3, 46.1)], [(-s0 + CORNER, 50.1), (s0 - CORNER, 50.1)]], {}
    for d, (end, upright, bend) in sides.items():
        turn = [(d * (s0 - 3), 46.1), (d * (s0 - 1), 46.2), (d * (s0 + 1.0), 46.5), (d * upright, 47.0)]
        rise = [(d * (s0 - CORNER + (CORNER + bend - s0) * math.sin(a)), 50.1 + (LOW - 50.1 + CORNER) * (1 - math.cos(a))) for a in quarter]
        grooves += [turn, [(d * (s0 - CORNER), 50.1), *rise, (d * bend, high)], [(d * upright, 12.1), (d * upright, high)]]
        top[d] = [(d * (s0 - CORNER), edge), *[(d * (s0 - CORNER + CORNER * math.sin(a)), edge + CORNER - CORNER * math.cos(a)) for a in quarter], (d * (s0 + 0.08), high), (d * end, high), (d * end, low)]
    border = [*top[1], *top[-1][::-1], top[1][0]]
    places = [d * k for d in (1, -1) for k in (sides[d][1],)]
    lines = [steps_near(places, -sides[-1][0], sides[1][0], 14 if m.hero else 7, fine)]
    for d, (end, _, _) in sides.items():
        lines += [d * np.arange(s0 - 3, s0 + 4.2, 0.5 if m.hero else 2.4), d * np.linspace(flat_part, s0, 13 if m.hero else 4), [d * (end - k) for k in rim]]
    rows = steps_near([8.6, 12.1, 46.1, 50.1], low, edge, 5, fine)
    if m.hero:
        rows = sort(rows, [low + k for k in rim], np.arange(50.6, LOW - 0.4, 0.5))
    m.mesh(moulded(sort(*lines), rows, border, grooves), "skin")
    m.mesh(lip(border[::-1], step=1.5 if m.hero else 8), "black", shade="point")
    # Beside the end of the chrome it reaches further up
    for d, (end, upright, bend) in sides.items():
        a = sort(np.linspace(s0 + 0.08, end, 22 if m.hero else 4), [s0 + 0.08 + k for k in rim], [end - k for k in rim], [upright - 0.3, upright, upright + 0.3])
        b = sort(np.linspace(edge, high, 14 if m.hero else 4), [high - k for k in rim])
        m.mesh(moulded(np.sort(d * a), b, border, grooves), "skin")

    # Door
    flat_part, s1 = HALF - ROUND_BACK, HALF - ROUND_BACK + ROUND_BACK * math.pi / 2
    along = lambda z: s1 + z - REAR - ROUND_BACK
    first, last, low, high, frame = -along(-1.9), along(-2.9), BASE + 0.08, 56.0, s1 - 1.1
    ring = [(0, 52.8), *bent([(frame - 2.2, 52.8), (frame, 52.8), (frame, 11.5), (frame - 2.2, 11.5)], 1.2), (0, 11.5)]
    grooves = [ring, [(-a, b) for a, b in ring], [(first, 8.7), (last, 8.7)]]
    lines = sort(steps_near([-frame, frame], first, last, 12 if m.hero else 6, fine), *(d * np.linspace(flat_part, s1, 15 if m.hero else 5) for d in (1, -1)), [first + k for k in rim], [last - k for k in rim])
    rows = sort(steps_near([8.7, 11.5, 52.8], low, high, 5, fine), [low + k for k in rim], [high - k for k in rim])
    border = [(first, low), (last, low), (last, high), (first, high), (first, low)]
    m.mesh(moulded(lines, rows, border, grooves, back=True), "skin")
    m.mesh(lip(border, back=True, step=1.5 if m.hero else 8), "black", shade="point")


def shell(m):
    # The base is a little shorter than the body
    base = case(0, BASE, front=16.0, rear=-16.0, half=69.65, middle=0.45, corners=(4.2, 8.3))
    base = soft(base, edges_at(base, 0), 1.1)
    if m.hero:
        # A hollow around the button that frees the film for rewinding, and the hole for the battery cover
        base -= Pos(-38.1, 2.6 - 8.69, -6.4) * Sphere(8.69)
        base = soft(base, edges_at(base, BASE), 0.2)
        base -= drum(*BATTERY, 10.27, -1, 1.6)
    m.add(base, "chrome")
    housing_shell(m)

    # Dark casting that shows in the seams and the smooth strip above the door
    m.add(case(BASE - 0.4, SIDE + 0.4, 0.95, front=15.7), "black")
    if m.hero:
        m.add(case(55.2, 57.0, 0.1, front=FRONT - 1), "black")
    covering(m)
    m.mesh(ribbon(way(-1.9, -2.9), 55.9, SIDE - 0.05, [(0, 0, -0.5), (0, 0.05, -0.1), (0, 0.3, 0.1), (1, -0.5, 0.1), (1, -0.15, 0), (1, 0, -0.4)]), "cast")
    # The edge of the door stands out at +X, at the other end is the rod it turns on
    right, left = CENTRE + HALF, CENTRE - HALF
    door = block(right - 1.6, right + 1.35, 4.7, 59.4, -1.75, 3.35)
    m.add(soft(door, [e for e in door.edges() if e.center().X > right], 0.5) if m.hero else door, "edge")
    joint = lambda y: [(1.0, y - 0.1), (0.9, y - 0.04), (0.9, y + 0.04), (1.0, y + 0.1)]
    rod = [(1.0, 0), *(joint(8.4) if m.hero else ()), *(joint(44.4) if m.hero else ()), (1.0, 53.2), (0.75, 53.75), (0.45, 53.9), (0.45, 55.8), (0, 55.8)]
    m.turn(rod, "gloss", at=(left - 0.4, 5.3, -0.2), axis="y", bevel=0.12 if m.hero else 0, segments=24 if m.hero else 8, shade="point")
    m.add(block(left - 0.15, left + 1.5, BASE, SIDE - 0.4, -3.2, 1.2), "black")


# -- Housing of the prism --------------------------------------------------

PLATE = ((24.4, 67.7, 31.2), (22.3, 81.3, 30.65))  # half width, height and depth of the name plate, at its lower and upper edge


LEAN = across((0, (PLATE[0][2] - PLATE[1][2] - 0.032) / (PLATE[1][1] - PLATE[0][1]), 1.0))


def on_plate(x, y, lift=0.0):
    """A place on the name plate, which leans back a little."""
    t = (y - PLATE[0][1]) / (PLATE[1][1] - PLATE[0][1])
    return np.array([x, y, PLATE[0][2] + (PLATE[1][2] + 0.032 - PLATE[0][2]) * t + lift])


def housing(m):
    low, bend, crown, tail = np.array(PLATE[0]), np.array(PLATE[1]), np.array([7.95, 95.95, 18.4]), np.array([13.85, 81.3, -15.5])
    # The flanks are flat: half their width by height and depth
    p, q, r = np.linalg.solve(np.array([[1, v[1], v[2]] for v in (bend, crown, tail)]), [bend[0], crown[0], tail[0]])
    flank = lambda y, z: p + q * y + r * z
    # In front, below the bend, the walls open towards the body
    fall = (low[0] + 0.155 * (low[2] - bend[2]) - bend[0]) / (bend[1] - low[1])
    y = low[1]
    z = (low[0] + 0.155 * low[2] - p - q * y) / (r + 0.155)
    assert abs(low[0] + 0.155 * (low[2] - z) - flank(y, z)) < 1e-6 and fall > 0
    rows = [tuple(low), tuple(bend), tuple(crown), tuple(tail), (flank(y, -15.5), y, -15.5), (flank(y, z), y, z)]
    radii = (0.75, 1.1, 1.3, 1.0, 0.5, 1.0)
    m.mesh(pebble([(MID + s * u, v, w) for u, v, w in rows for s in (-1, 1)], [a for a in radii for _ in (0, 1)], 5 if m.hero else 1), "chrome")

    # A thin line frames the name plate
    outer = [(-22.75, 68.6), (22.75, 68.6), (20.7, 80.5), (-20.7, 80.5)]
    ring = sg.Polygon([(MID + a, b - PLATE[0][1]) for a, b in outer]).exterior
    m.mesh(place(flat(ring.buffer(0.07, 2)), at=on_plate(0, PLATE[0][1], 0.03), matrix=LEAN), "inkline", shade="point", seen="hero")

    # Black band between the housing and the mirror box
    band = sg.Polygon([(MID + a, b) for a, b in ((-24.7, 31.0), (24.7, 31.0), (25.45, 30.3), (27.1, 16.0), (27.1, 12.0), (-27.1, 12.0), (-27.1, 16.0), (-25.45, 30.3))])
    band = plan(band, 66.3, 68.0)
    m.add(soft(band, [e for e in band.edges() if e.center().Z > 14 and abs(e.center().Y - 66.3) < 0.01], 0.6) if m.hero else band, "cast")


# -- Mirror box ------------------------------------------------------------

SIDES = [(66.75, 24.62), (66.1, 24.75), (60, 25.95), (54, 27.15), (48, 28.35), (42, 29.55), (37, 30.4), (33, 30.7), (30, 30.5), (26, 29.7), (22, 28.6), (16, 26.9), (10, 25.45), (7, 24.75), (5.0, 23.9), (3.6, 22.8), (2.55, 21.0), (2.1, 18.5)]
"""Half the width of the chrome front, by height."""
CASTING = [(66.75, 26.23), (66.1, 26.4), (60, 27.95), (54, 29.6), (48, 31.0), (42, 32.05), (37, 33.05), (33, 33.45), (30, 33.4), (26, 32.95), (22, 32.3), (16, 31.15), (10, 29.8), (7, 29.05), (5.0, 28.1), (3.4, 26.7), (2.1, 24.6), (1.6, 21.6)]
"""The same for the black casting behind it, where it meets the body."""
SEAM = [(1.6, 21.9), (3, 22.0), (7, 22.6), (40, 22.6), (50, 21.75), (56.5, 20.7), (61, 20.1), (66.75, 19.85)]
"""Depth at which the chrome ends and the casting begins, by height."""


def outline(table, count):
    """Points around a shape that is as wide at each height as the table says, against the clock."""
    y, w = np.array(table).T
    t = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(w)))])
    at = np.linspace(0, len(t) - 1, 6 * len(t)) if count is None else np.interp(np.linspace(0, 1, count), t / t[-1], np.arange(len(t)))
    k = np.arange(len(t))
    right = np.column_stack([MID + scipy.interpolate.PchipInterpolator(k, w)(at), scipy.interpolate.PchipInterpolator(k, y)(at)])
    left = right[::-1] * [-1, 1] + [2 * MID, 0]
    return np.concatenate([right[::-1], left[::-1]])[::1]


def mirror_box(m):
    count = 46 if m.hero else 14
    front, rear = outline(SIDES, count), outline(CASTING, count)
    d = np.roll(front, -1, 0) - np.roll(front, 1, 0)
    n = np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1, keepdims=True)
    if (n * (front - front.mean(0))).sum() < 0:
        n = -n
    r, seam = 0.7, np.interp(front[:, 1], *np.array(SEAM).T)
    wall = lambda z, inset=0.0: np.column_stack([front + (rear - front) * (np.clip((FACE - z) / (FACE - FRONT), 0, 1.1) * np.ones(len(front)))[:, None] - n * inset, z * np.ones(len(front))])
    curve = [np.column_stack([front - n * r * (1 - math.cos(a)), np.full(len(front), FACE - r + r * math.sin(a))]) for a in np.linspace(0, math.pi / 2, 5 if m.hero else 2)]
    ahead = FACE - r - 0.4
    m.mesh(skin_between([wall(seam + 0.03, 1.2), wall(seam + 0.03, 0.12), wall(seam + 0.15), *(wall(seam + (ahead - seam) * k) for k in (0.3, 0.65, 1.0)), *curve]), "chrome")
    m.mesh(place(flat(sg.Polygon(curve[-1][:, :2]).buffer(0), print=False), at=(0, 0, FACE)), "chrome")
    # The casting begins with a round edge, so that a dark line runs between the two
    m.mesh(skin_between([wall(14.6), wall(17.0), wall(seam - 0.7), wall(seam - 0.3, 0.1), wall(seam - 0.08, 0.3), wall(seam, 0.6), wall(seam, 1.4)]), "cast")
    # The front rises towards the ring of the mount
    m.turn([(31.0, FACE - 0.1), (30.7, FACE + 0.02), (30.2, FACE + 0.35), (29.85, FACE + 0.75), (29.7, FACE + 0.85)], "chrome", at=(AX, AY, 0), bevel=0, shade="point")
    m.turn([(29.72, FACE + 0.6), (29.6, FACE + 0.62)], "void", at=(AX, AY, 0), bevel=0, shade="point")
    m.turn([(29.6, FACE + 0.4), (29.6, FACE + 0.95), (29.45, FACE + 1.1), (26, FACE + 1.1)], "bright", at=(AX, AY, 0), bevel=0.05, shade="point")


# -- Lettering on the front ------------------------------------------------


def bent(points, r, steps=4):
    """A line through the points with its corners rounded."""
    p = [np.array(q, float) for q in points]
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        u, v = a - b, c - b
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        d = min(r, lu / 2, lv / 2)
        s, e, t = b + u / lu * d, b + v / lv * d, np.linspace(0, 1, steps + 1)[:, None]
        out += list((1 - t) ** 2 * s + 2 * t * (1 - t) * b + t**2 * e)
    return np.array([*out, p[-1]])


def letter(lines, box, width, r=0.0, square=False):
    """
    A letter from lines in a box one unit wide and high. box is (x0, x1, y0, y1), stroke
    included. r rounds the corners of the lines, square leaves their ends and corners sharp.
    """
    x0, x1, y0, y1 = box
    low, size = np.array([x0, y0]) + width / 2, np.array([x1 - x0, y1 - y0]) - width
    style = dict(cap_style=3, join_style=2) if square else {}
    return joined(sg.LineString(bent(low + np.array(line, float) * size, r) if r else low + np.array(line, float) * size).buffer(width / 2, 4, **style) for line in lines)


PRAKTICA = (
    ("P", -12.05, -7.80), ("R", -6.44, -1.97), ("A", -0.80, 3.95), ("K", 5.01, 9.09),
    ("T", 10.28, 14.53), ("I", 15.57, 16.62), ("C", 18.21, 22.76), ("A", 23.51, 28.16),
)  # fmt: skip
SHAPES = {  # lines, rounding of their corners, form of their ends (1 round, 2 flat)
    "P": [([(0, -0.3), (0, 1.3)], 0, 2), ([(0, 1), (1, 1), (1, 0.27), (0, 0.27)], 1.0, 2)],
    "R": [([(0, -0.3), (0, 1.3)], 0, 2), ([(0, 1), (1, 1), (1, 0.31), (0, 0.31)], 0.95, 2), ([(0.4, 0.31), (0.98, 0.31), (0.98, -0.3)], 0.85, 2)],
    "A": [([(-0.12, -0.3), (0.42, 1), (0.58, 1), (1.12, -0.3)], 0, 2), ([(0.12, 0.24), (0.88, 0.24)], 0, 2)],
    "K": [([(0, -0.3), (0, 1.3)], 0, 2), ([(0, 0.45), (0.36, 0.45)], 0, 2), ([(0.22, 0.38), (0.95, 1.04)], 0, 2), ([(0.3, 0.52), (1.02, -0.05)], 0, 2)],
    "T": [([(-0.3, 1), (1.3, 1)], 0, 2), ([(0.5, 1), (0.5, -0.3)], 0, 2)],
    "I": [([(0.5, -0.3), (0.5, 1.3)], 0, 2)],
    "C": [([(1, 0.76), (0.97, 0.92), (0.82, 1), (0, 1), (0, 0), (0.82, 0), (0.97, 0.08), (1, 0.24)], 1.0, 1)],
}


def broad(lines, box, wide=0.93, high=0.73):
    """A letter whose upright strokes are wider than the level ones: drawn in a stretched space, with worn corners."""
    x0, x1, y0, y1 = box
    k = wide / high
    low, size = np.array([x0 + wide / 2, y0 * k + wide / 2]), np.array([x1 - x0 - wide, (y1 - y0) * k - wide])
    shape = joined(sg.LineString(bent(low + np.array(q) * size, r, 6) if r else low + np.array(q) * size).buffer(wide / 2, 5, cap_style=cap, join_style=2) for q, r, cap in lines)
    shape = shape.intersection(sg.box(x0, y0 * k, x1, y1 * k)).buffer(-0.2).buffer(0.2, 3)
    return shapely.affinity.scale(shape, 1, 1 / k, origin=(0, 0))


def lettering_front(m):
    y0, y1 = 72.7, 76.25
    name = joined(broad(SHAPES[c], (a, b, y0, y1)) for c, a, b in PRAKTICA)
    m.mesh(place(flat(moved(name, 0, -PLATE[0][1])), at=on_plate(0, PLATE[0][1], 0.035), matrix=LEAN), "inkmaker", shade="point")
    m.mesh(place(flat(moved(name, 0.07, -0.09 - PLATE[0][1])), at=on_plate(0, PLATE[0][1], 0.018), matrix=LEAN), "inkmakeredge", shade="point", seen="hero")
    box = lambda a, b: (a, b, 62.6, 65.7)
    model = [
        letter([[(0, 0), (0, 1), (0.04, 1), (0.5, 0.06), (0.96, 1), (1, 1), (1, 0)]], box(-61.51, -56.34), 0.7, square=True),
        letter([[(0, 1), (1, 1)], [(0.5, 1), (0.5, 0)]], box(-55.47, -51.86), 0.68, square=True),
        letter([[(0, 1), (0, 0), (1, 0)]], box(-51.31, -48.34), 0.68, square=True),
        letter([[(1, 1), (0, 1), (0, 0.56), (0.5, 0.56)]], box(-47.09, -43.36), 0.66, square=True).union(letter([[(0.3, 0.56), (1, 0.56), (1, 0), (0, 0), (0, 0.12)]], box(-47.09, -43.36), 0.66, 0.42)),
    ]
    m.mesh(label(joined(model), (0, 0, FRONT)), "inkmodel")
    slotted(m, (-52.3, 59.66, FRONT), radius=1.4, turn=62)
    slotted(m, (53.7, 59.66, FRONT), radius=1.4, turn=20)


# -- Controls on the front -------------------------------------------------

SLANT = np.array([0, math.sqrt(0.5), math.sqrt(0.5)])  # direction of the shutter release


def panel(m):
    """Smooth black field behind the release, with a thin raised rim."""
    edge = [(-43.0, 54.2), (-42.9, 45.5), (-41.7, 40.6), (-40.9, 35.0), (-40.1, 32.9), (-38.6, 31.4), (-36.7, 30.8), (-29.3, 30.2), (-22.0, 29.6)]
    field = sg.Polygon([*bent(edge, 1.6), (-22.0, 54.2)])
    m.mesh(place(slab(field, 1.2, edge=0.25), at=(0, 0, 15.25)), "cast", shade="point")
    line = sg.LineString(bent(edge, 1.6)).buffer(0.32, 3, cap_style=2, single_sided=True)
    m.mesh(place(slab(line, 1.5, edge=0.15, steps=1), at=(0, 0, 15.25)), "gloss", shade="point", seen="hero")


def release(m):
    """The slanted shutter release, on a tube that runs down into the body."""
    panel(m)
    top, frame = np.array([-34.05, 56.9, 25.6]), across(SLANT)

    def turn(profile, zone, **options):
        m.mesh(place(lathe(profile, **options), at=top, matrix=frame), zone, shade="point", turned=(top, SLANT, 1.0) if zone == "turned" else None)

    up = 1.95
    thread = [(1.5 - 0.17 * (i % 2), up - 0.45 - 0.2 * i) for i in range(9)] if m.hero else [(1.5, up - 0.45)]
    turn([(4.65, -2.6), (4.65, up - 0.5), (4.5, up - 0.15), (4.15, up), (1.95, up), *thread, (1.33, up - 2.3)], "turned", bevel=0.05)
    turn([(1.45, up - 1.9), (0, up - 1.9)], "void", bevel=0)
    m.mesh(place(arc_wall(4.4, 4.69, 0.15, 1.5, -57, -33, 0.04), at=top, matrix=frame), "black", shade="point")
    turn([(5.7, -2.05), (4.6, -2.05)], "void", bevel=0)
    turn([(5.92, -2.7), (5.92, -1.95), (5.84, -1.86), (5.66, -1.86), (5.6, -2.1)], "bright", bevel=0.03)
    turn([(6.45, -7.45), (6.45, -7.1), (6.1, -2.75), (5.95, -2.6), (5.8, -2.6)], "gloss", bevel=0.12)
    turn([(6.1, -8.2), (6.1, -7.4)], "void", bevel=0)
    turn([(5.6, -9.3), (6.5, -8.9), (6.72, -8.4), (6.72, -8.0), (6.55, -7.8), (6.0, -7.8)], "gloss", bevel=0.1)
    # Its tube tapers, bends down and comes to rest on the panel
    count, rows = (40, 10) if m.hero else (10, 4)
    a = np.linspace(0, 2 * math.pi, count, endpoint=False)
    start, end = top - SLANT * 7.9, np.array([-32.9, 29.8, 18.3])
    rings = []
    for t in np.linspace(0, 1, rows):
        middle = start + (end - start) * t + np.array([0.86, 0, 1.24]) * math.sin(math.pi * t)
        n = SLANT * (1 - smooth(t * 1.6)) + np.array([0, 0.917, 0.4]) * smooth(t * 1.6)
        across_it = across(n)
        r = 6.3 + (2.1 - 6.3) * t**0.85
        rings.append(middle + r * (np.outer(np.cos(a), across_it[:, 0]) + np.outer(np.sin(a), across_it[:, 1])))
    for k, on in ((0.7, 0.55), (0.02, 0.8)):
        rings.append(end + (rings[rows - 1] - end) * k - np.array([0, 0.917, 0.4]) * on)
    m.mesh(skin_between(rings), "gloss", shade="point")


def metering_key(m):
    """The black key beside the prism that stops the lens down and switches the meter on: a plate, thicker towards a wing at its side."""
    point = lambda *q: np.array(q, float)
    a, b, c, d = point(-30.4, 69.0, 24.1), point(-20.9, 69.0, 26.4), point(-22.4, 56.7, 23.4), point(-30.7, 60.2, 22.1)
    a1, b1, c1, d1 = point(-30.0, 69.1, 23.0), point(-19.2, 69.1, 22.75), point(-20.9, 56.7, 19.8), point(-30.3, 60.2, 21.0)
    top, low, top1, low1 = point(-19.6, 69.7, 30.6), point(-21.1, 57.1, 30.8), point(-18.05, 69.7, 30.8), point(-19.5, 57.1, 31.0)
    steps = 3 if m.hero else 1
    m.mesh(pebble([a, b, c, d, a1, b1, c1, d1], [0.4] * 8, steps), "plastic", shade="point")
    m.mesh(pebble([b, top, low, c, b1 - [0, 0.7, 0], top1, low1, c1], [0.4, 0.7, 0.7, 0.4, 0.4, 0.7, 0.7, 0.4], steps), "plastic", shade="point")
    # Both faces are grained inside a smooth border
    for corners in ((d, c, b, a), (c, low, top, b)):
        n = np.cross(corners[1] - corners[0], corners[3] - corners[0])
        n /= np.linalg.norm(n)
        frame = across(n, corners[1] - corners[0])
        flat_part = sg.Polygon([tuple(((k - corners[0]) @ frame)[:2]) for k in corners])
        crease = sg.LineString([tuple(((k - corners[0]) @ frame)[:2]) for k in (b + (b - c), c - (b - c))])
        field = flat_part.buffer(-0.62, join_style=2).union(flat_part.buffer(-0.02).intersection(crease.buffer(1.6, cap_style=2)).difference(flat_part.exterior.difference(crease.buffer(0.2)).buffer(0.62)))
        field = max(getattr(field, "geoms", [field]), key=lambda g: g.area)
        lift = max(((k - corners[0]) @ n) for k in corners) + 0.03
        m.mesh(place(flat(field, print=False), at=corners[0] + n * lift, matrix=frame), "grain", shade="point")
    # Its end is hollow
    middle, up = (a + d + a1 + d1) / 4, a - d
    n = np.cross(up, a1 - a)
    n = n / np.linalg.norm(n) * (1 if n[0] < 0 else -1)
    m.mesh(place(flat(slot2d(5.2, 0.42, 0.2), print=False), at=middle + n * 0.05, matrix=across(n, up)), "void", shade="point", seen="hero")


def self_timer(m):
    x, y = -34.2, 25.7
    turn = lambda profile, zone, **o: m.turn(profile, zone, at=(x, y, 0), shade="point", **o)
    turn([(3.2, 21.0), (3.2, 21.6), (2.95, 21.9), (1.6, 22.05), (0, 22.1)], "turned", bevel=0.1, marks=1.0)
    turn([(4.0, 21.0), (3.1, 21.0)], "void", bevel=0)
    turn([(4.44, 20.6), (4.44, 21.55), (4.3, 21.7), (3.95, 21.7), (3.84, 21.55), (3.84, 21.0)], "bright", bevel=0.05)
    turn([(5.0, 16.4), (4.85, 17.6), (4.4, 20.7), (4.0, 20.7)], "plastic", bevel=0.1)
    arm = sg.Polygon([(-38.4, 25.0), (-36.1, 9.9), (-29.6, 9.9), (-29.8, 25.0)]).buffer(-0.6, join_style=2).buffer(0.6, 4)
    m.mesh(place(slab(arm, 1.4, edge=0.3), at=(0, 0, 16.4)), "plastic", shade="point")
    rib = hull([(px, py, z) for y0, half in ((21.8, 0.9), (10.6, 0.7)) for px, py, z in ((-33.7 + (21.8 - y0) * 0.07 + s * w, y0 - (0.5 if w > 1 else 0) * (y0 < 15), h) for s in (-1, 1) for w, h in ((half + 0.6, 17.6), (half - 0.1, 20.55)))])
    m.add(rib, "plastic")
    strip = sg.LineString([(-33.72, 21.2), (-33.02, 11.0)]).buffer(0.52, cap_style=2)
    m.mesh(place(slab(strip, 0.5, edge=0.1, steps=1), at=(0, 0, 20.3)), "bright", shade="point")


def flash_socket(m):
    """Socket for the flash cable, low on the side of the mirror box."""
    at, frame = np.array([35.75, 8.0, 25.4]), across((0.955, -0.29, 0.0), (0, 0, 1.0))
    turn = lambda profile, zone, **o: m.mesh(place(lathe(profile, **o), at=at, matrix=frame), zone, shade="point")
    turn([(4.62, -5.5), (4.62, -2.0)], "black", bevel=0)
    turn([(4.4, -5.5), (4.4, -1.85), (4.25, -1.65), (3.0, -0.1), (2.75, 0), (2.45, 0), (2.3, -0.15), (2.3, -0.8)], "bright", bevel=0.06)
    turn([(2.32, -0.75), (0, -0.75)], "void", bevel=0)
    turn([(2.1, -0.8), (2.1, -0.45), (1.6, -0.4), (1.5, -0.6)], "bakelite", bevel=0.05)
    turn([(1.42, -0.9), (1.42, -0.32), (1.3, -0.22), (0.8, -0.22), (0.7, -0.35), (0.7, -0.9)], "nickel", bevel=0.05)


def lugs(m):
    """Blocks for the strap that come out of a slot in the chrome, round at the end, with a hole from front to back."""
    y, z, thick, high = 63.5, 8.93, 3.95, 4.9
    for x, wall, side in ((73.79, CENTRE + HALF, 1), (-72.83, CENTRE - HALF, -1)):
        m.add(case(60.9, 67.3, -0.03) & block(*sorted((wall - side * 2, wall + side)), 60, 68, 6.35, 12.2), "black")
        lug = Pos(x, y, z) * Box(12, high, thick) & (Pos(x, y, z) * Sphere(3.18) + Pos((x + wall) / 2 - side * 1.2, y, z) * Box(abs(x - wall) + 2.4, 20, 20))
        if m.hero:
            lug = soft(lug, [e for e in lug.edges() if (e.center().X - x) * side > 0.1], 0.22)
        lug -= Pos(x, y, z) * Cylinder(1.67, 12)
        if m.hero:
            lug = soft(lug, [e for e in lug.edges() if abs(e.length - 2 * math.pi * 1.67) < 0.3], 0.2)
        m.add(lug, "bright")


# -- Accessory shoe --------------------------------------------------------


def shoe(m):
    x, floor = 7.9, 93.5
    side = lambda y, z: 10.35 + 0.2 * (92.4 - y) + 0.017 * (6 - z)
    foot = hull([(x + s * side(y, z), y, z) for s in (-1, 1) for y, z in ((92.4, 5.6), (89.0, 6.25), (92.1, -15.85), (80.8, -15.75), (80.8, -14.0))])
    if m.hero:
        foot = soft(foot, [e for e in foot.edges() if e.center().Z < -15 and abs(e.center().X - x) > 9], 0.25)
    m.add(foot - block(x - 9.5, x + 9.5, 91.3, 93, -17, -14.7), "cast")
    m.add(hull([(x + s * 9.6, y, z) for s in (-1, 1) for y, z in ((92.2, 4.3), (93.52, 4.3), (93.52, 5.5), (92.2, 5.75))]), "cast")
    m.add(block(x - 9.15, x + 9.15, 91.9, 92.85, -14.65, 4.25), "black")
    # The chrome comes up behind it over the eyepiece
    rise = hull([(x + s * w, y, z) for s in (-1, 1) for w, y in ((10.7, 82.4), (12.5, 81.0), (12.5, 79.6)) for z in (-15.95, -14.2)])
    m.add(soft(rise, [e for e in rise.edges() if abs(e.center().Z + 15.95) < 0.02 and e.center().Y > 81.5], 0.6) if m.hero else rise, "chrome")
    # The floor has a keyhole for the contact. Its rear edge is rolled down on both sides of it
    half, front, rear = 9.2, 5.0, -16.1
    cx, cz, wide = x + 0.03, -5.1, 2.55
    keyhole = sg.Point(cx, cz).buffer(3.75, 16 if m.hero else 5).union(sg.box(cx - wide, rear - 1, cx + wide, cz))
    sheet = sg.box(x - half, rear + 1.0, x + half, front).difference(keyhole)
    m.mesh(place(slab(sheet, 0.7, edge=0.1, steps=1), at=(0, floor - 0.7, 0), matrix=UP), "sheet")
    for lo, hi in ((x - half, cx - wide), (cx + wide, x + half)):
        line = [(rear + 1.02, floor - 0.35)] + [(rear + 1.02 - 0.67 * math.sin(a), floor - 1.02 + 0.67 * math.cos(a)) for a in np.linspace(0, 2.5, 8 if m.hero else 3)[1:]]
        profile = sg.LineString(line).buffer(0.35, 4 if m.hero else 1, cap_style=2, join_style=1)
        m.add(extrude(solid2d(profile, Plane(origin=(lo, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))), amount=hi - lo, dir=(1, 0, 0)), "sheet")
    m.mesh(place(slab(keyhole.intersection(sg.box(x - half, rear + 0.25, x + half, front)).buffer(0.03), 2.4, edge=0.1, steps=1), at=(0, floor - 2.48, 0), matrix=UP), "black", shade="point")
    m.turn([(2.55, floor - 0.2), (2.55, floor + 0.08), (2.4, floor + 0.16), (0, floor + 0.18)], "nickel", at=(cx, 0, cz), axis="y", bevel=0.05, shade="point")
    if m.hero:
        m.add(block(cx + wide - 0.2, cx + wide - 0.06, floor - 0.5, floor - 0.02, rear + 0.5, cz - 2.7), "sheet")
    # Rails with a crease along the bend. Behind they are cut at a slant
    arc = lambda r, a0, a1, n: [(8.95 + r * math.cos(a), 95.2 + r * math.sin(a)) for a in np.radians(np.linspace(a0, a1, n))]
    profile = [(6.55, 95.5), (6.55, 96.35), (6.7, 96.48), (8.25, 96.5), (8.45, 96.37), (8.65, 96.5), *arc(1.3, 84, 0, 8 if m.hero else 3), (10.25, 93.0), (10.1, 92.55), (9.4, 92.55), (9.28, 92.8), *arc(0.33, 0, 90, 4 if m.hero else 2)]
    behind = hull([(x + s * 12, *q) for s in (-1, 1) for q in ((97.5, -13.3), (91.5, -15.9), (97.5, -18), (91.5, -18))])
    for s in (-1, 1):
        rail = extrude(solid2d(sg.Polygon([(s * a, b) for a, b in profile]), Plane(origin=(x, 0, -16.4))), amount=21.55, dir=(0, 0, 1))
        m.add(rail - behind, "sheet")
        # A leaf spring slopes from its front end down to the floor. Only its edge catches the light
        if m.hero:
            leaf = lambda a, b, c: hull([(x + s * u, y + d, z) for u in (a, b) for y, z in ((94.75 - c, 4.9), (94.6 - c, 3.4), (floor + 0.12, -12.6), (floor + 0.12, -13.0)) for d in (0, 0.22)])
            m.add(leaf(6.95, 9.3, 0.02), "black")
            m.add(leaf(6.5, 6.97, 0.0), "sheet")
            m.add(block(*sorted((x + s * 6.6, x + s * 9.3)), 94.7, 95.52, 4.55, 5.12), "sheet")
            dark = sg.Polygon([(x + s * a, b) for a, b in ((6.05, 3.9), (9.2, 4.9), (9.2, -12.0), (6.75, -12.4), (6.35, -8.0))])
            m.mesh(place(flat(dark, print=False), at=(0, floor + 0.03, 0), matrix=UP), "black", shade="point")


# -- Winding lever, frame counter --------------------------------------------


def wind_side(m):
    x, z = -52.5, 4.7
    turn = lambda profile, zone, **o: m.turn(profile, zone, at=(x, 0, z), axis="y", **o)
    turn([(7.4, TOP - 0.1), (7.4, 75.25), (7.15, 75.45), (6.8, 75.45)], "gloss", bevel=0.12, shade="point")
    turn([(6.85, 75.4), (6.85, 76.4)], "void", bevel=0, shade="point")
    arm = [(-45.2, 4.1), (-43.1, -8.2), (-41.6, -10.2), (-45.4, -17.3), (-47.4, -16.5), (-49.1, -15.3), (-50.45, -13.6), (-58.8, 1.2)]
    arm = sg.Polygon([*bent([*arm[:4]], 0.8), *bent(arm[4:], 1.4)]).union(sg.Point(x, z).buffer(7.2, 24))
    m.mesh(place(slab(arm.simplify(0.01), 1.95, edge=0.3, steps=3 if m.hero else 1), at=(0, 75.75, 0), matrix=UP), "gloss")
    # The grip is a cap pushed over the end of the arm. It slopes down to it
    shape = [(-41.4, -10.2), (-40.3, -10.9), (-29.4, -12.5), (-26.7, -14.8), (-24.1, -21.2), (-24.9, -23.3), (-26.2, -23.35), (-45.0, -18.0), (-46.2, -17.4)]
    grip = plan(sg.Polygon([shape[0], *bent(shape[1:-1], 0.9), shape[-1]]).simplify(0.02), 75.0, 79.65)
    ends = np.array([(-39.6, -11.6), (-44.1, -17.9), (-41.4, -10.2), (-46.2, -17.4)])  # top and foot of the slope
    along = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
    ends[[0, 2]] -= along * 4
    ends[[1, 3]] += along * 4
    away = (ends[2] - ends[0]) * 3
    grip -= hull([(*(p + q)[:1], h, *(p + q)[1:]) for p, q, h in ((ends[0], 0, 79.66), (ends[1], 0, 79.66), (ends[2], 0, 77.95), (ends[3], 0, 77.95), (ends[0], away, 79.66), (ends[1], away, 79.66), (ends[2], away, 74.0), (ends[3], away, 74.0), (ends[2], 0, 74.0), (ends[3], 0, 74.0))])
    if m.hero:
        grip = soft(grip, [e for e in edges_at(grip, 79.65)], 0.75)
        grip = soft(grip, edges_at(grip, 75.0), 0.45)
    m.add(grip, "gloss")
    # Chrome ring with the dark disc in its middle
    turn([(6.2, 77.6), (6.2, 79.45)], "cap", bevel=0, marks=0.8, shade="point")
    turn([(6.2, 79.4), (5.85, 79.95), (5.7, 80.17), (5.25, 80.2), (5.05, 80.08)], "bright", bevel=0.04, shade="point")
    turn([(5.1, 80.08), (0, 80.08)], "face", bevel=0, shade="point")

    # Red mark for setting the figures of the dial
    m.turn([(1.85, TOP - 0.1), (1.85, 75.12), (1.72, 75.25), (0, 75.25)], "bright", at=(-18.53, 0, -8.6), axis="y", bevel=0.06, shade="point")
    m.mesh(place(flat(sg.Polygon([(-17.2, -8.4), (-19.8, -7.6), (-19.0, -10.1)])), at=(0, 75.28, 0), matrix=UP), "signal", shade="point")

    # Frame counter, sunk below its window
    deep = 2.0 if m.hero else -0.03
    m.mesh(place(flat(WINDOW.buffer(0.05), print=False), at=(0, TOP - deep, 0), matrix=UP), "counter", shade="point")
    wedge = sg.Polygon([(-60.3, -8.2), (-59.0, -8.2), (-59.4, -9.75), (-59.95, -9.75)])
    one = sg.LineString([(-61.7, -10.1), (-62.45, -11.6)]).buffer(0.12)
    dots = [sg.Point(p).buffer(0.17, 6) for p in ((-61.65, -9.55), (-62.2, -9.3), (-62.75, -9.1))]
    m.mesh(place(flat(moved(joined([wedge, one, *dots]), 0.47 * m.hero, -0.25 - 0.66 * m.hero)), at=(0, TOP - deep + 0.03, 0), matrix=UP), "dialink", shade="point")


# -- Speed dial ------------------------------------------------------------


def radial(text, angle, inner, height, stroke, pitch):
    """Figures that are read from the rim of a dial towards its middle. angle in degrees, inner is where the last one ends."""
    a = math.radians(angle)
    shapes = []
    for i, c in enumerate(text[::-1]):
        r = inner + i * pitch
        shapes.append(moved(cut(c, height, stroke, width=0.92, spacing=0), r * math.cos(a), r * math.sin(a), angle + 180))
    return joined(shapes)


def polar(r, degrees):
    return (r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees)))


def speeds(m):
    x, z, top = -29.71, 2.40, 84.84
    turn = lambda profile, zone, **o: m.turn(profile, zone, at=(x, 0, z), axis="y", shade="point", **o)
    printed = lambda shape, zone, y=top: m.mesh(place(flat(shape), at=(x, y + 0.03, z), matrix=READ), zone, shade="point")
    turn([(11.6, TOP - 0.1), (11.55, 74.95), (11.3, 75.2), (10.3, 75.95), (9.5, 75.95)], "bright", bevel=0.08)
    turn([(9.9, 76.1), (9.9, 84.2)], "black", bevel=0)
    teeth = 66 if m.hero else None
    for low, high in ((76.55, 78.95), (79.15, 81.7), (81.9, 84.4)):
        turn([(10.0, low), (10.5, low + 0.2), (10.5, high - 0.2), (10.0, high)], "gloss", bevel=0, teeth=(teeth, 0.42, low + 0.05, high - 0.05, "flat") if teeth else None)
    # Top with a notch in which the film speed shows
    notch = sg.Polygon([polar(10.2, 63.5), polar(6.3, 62.9), polar(5.5, 34.7), polar(10.4, 28.5), polar(11.5, 45)])
    disc = sg.Point(0, 0).buffer(9.95, 32 if m.hero else 8).difference(notch)
    m.mesh(place(slab(disc, 1.0, edge=0.2, steps=1), at=(x, top - 1.0, z), matrix=READ), "face", shade="point")
    m.mesh(place(flat(notch.intersection(sg.Point(0, 0).buffer(9.9, 24)), print=False), at=(x, top - 0.75, z), matrix=READ), "black", shade="point")
    iso = joined([moved(cut("100", 1.55, 0.26, width=0.8, spacing=0.15), *polar(9.0, 44.7), -45), moved(cut("21", 1.35, 0.24, width=0.8, spacing=0.15), *polar(7.35, 46.8), -45)])
    printed(iso, "dialink", top - 0.75)
    line = arc_band(9.28, 9.68, 65.4, 380.7)
    white = [line]
    orange = []
    for i, text in enumerate(("1000", "500", "250", "125", "60", "30")):
        white.append(radial(text, 81.5 + 24.35 * i, 8.05 - 1.3 * (len(text) - 1), 1.98, 0.41, 1.3))
    for angle, text in ((227, "15"), (251.5, "8"), (275.5, "4"), (299.5, "2"), (323.5, "1"), (347.5, "B")):
        orange.append(radial(text, angle, 8.05 - 1.3 * (len(text) - 1), 1.98, 0.41, 1.3))
    flash = sg.Polygon([(6.1, 1.2), (7.32, 1.72), (7.42, 1.44), (8.75, 1.35), (7.48, 0.85), (7.36, 1.2)])
    sun = [sg.Point(-3.12, -1.42).buffer(0.78, 12).difference(sg.Point(-3.12, -1.42).buffer(0.46, 12))]
    sun += [sg.LineString([(-3.12 + r * math.cos(a), -1.42 + r * math.sin(a)) for r in (1.02, 1.42)]).buffer(0.14, 2) for a in np.arange(8) * math.pi / 4 + 0.35]
    triangle = sg.Polygon([polar(3.11, 59.4), polar(4.64, 43.7), polar(3.25, 26.7)])
    words = [moved(fitted("ASA", 3.2, 1.85, 0.33, 0.16), *polar(1.68, 34.7), -45), moved(fitted("DIN", 2.95, 1.85, 0.33, 0.2), *polar(0.37, 286), -45)]
    printed(joined([*white, flash, *sun, triangle, *words]), "dialink")
    printed(joined(orange), "dialorange")


def arc_band(r0, r1, a0, a1):
    """A flat ring between two angles (degrees)."""
    a = np.radians(np.linspace(a0, a1, max(8, int(abs(a1 - a0) / 5))))
    ends = [np.column_stack([r * np.cos(a), r * np.sin(a)]) for r in (r1, r0)]
    return sg.Polygon(np.concatenate([ends[0], ends[1][::-1]]))


# -- Rewind crank ------------------------------------------------------------


def rewind_side(m):
    x, z = 53.46, -1.53
    turn = lambda profile, zone, **o: m.turn(profile, zone, at=(x, 0, z), axis="y", shade="point", **o)
    turn([(12.2, TOP - 0.1), (12.2, 76.3), (11.9, 76.6), (10.35, 76.6), (10.15, 76.4), (10.15, 75.6), (9.0, 75.6)], "gloss", bevel=0.12)
    turn([(9.3, 75.5), (9.3, 78.2), (9.15, 78.35), (9.0, 78.4)], "plastic", bevel=0.05)
    # The cap has a slot from side to side in which the folded crank lies
    u = np.array([math.cos(math.radians(31.5)), math.sin(math.radians(31.5))])
    at = lambda along, aside: (x + along * u[0] - aside * u[1], z + along * u[1] + aside * u[0])
    lane = lambda a0, a1, s0, s1: sg.Polygon([at(a0, s0), at(a1, s0), at(a1, s1), at(a0, s1)])
    tube = lambda r1, r0, y0, y1: drum(x, z, r1, y0, y1) - drum(x, z, r0, y0 - 1, y1 + 1)
    slot, open_end = (plan(lane(a, 12, -2.75, 2.7), 70, 90) for a in (-12, 4.2))
    m.add(tube(9.62, 8.7, 78.35, 80.0) - open_end, "gloss")
    m.add(drum(x, z, 8.75, 78.35, 79.95) - open_end, "black")
    m.add(tube(9.66, 8.9, 79.9, 81.08) - slot, "gloss")
    m.add(drum(x, z, 9.25, 79.9, 81.42) - slot, "face")
    rim = drum(x, z, 9.68, 81.0, 81.4)
    if m.hero:
        rim = chamfer(edges_at(rim, 81.4), 0.27)
    m.add(rim - drum(x, z, 9.2, 80, 82) - slot, "rim")
    # Crank: one strip of sheet, its head bent up, its end down over the edge of the knob
    line = bent([(8.0, 82.1), (3.7, 82.1), (3.05, 81.35), (-4.65, 81.15), (-5.4, 80.55), (-7.9, 80.2), (-8.5, 79.85), (-8.62, 79.3)], 0.3, 3 if m.hero else 1)
    side = Plane(origin=(at(0, -4)[0], 0, at(0, -4)[1]), x_dir=(u[0], 0, u[1]), z_dir=(-u[1], 0, u[0]))
    strip = extrude(solid2d(sg.LineString(line).buffer(0.3, 2, cap_style=2, join_style=1), side), amount=8, dir=(-u[1], 0, u[0]))
    shape = [(6.95, -0.5), (6.8, 0.7), (6.4, 1.95), (5.5, 2.65), (4.5, 2.6), (3.1, 2.3), (-4.6, 2.2), (-5.6, 2.25), (-7.6, 2.15), (-11, 2.0), (-11, -2.2), (-7.4, -2.4), (-5.6, -2.3), (-4.6, -2.5), (3.1, -2.5), (4.0, -2.3), (4.9, -2.45), (5.9, -2.1), (6.7, -1.45)]
    m.add(strip & plan(sg.Polygon([at(*q) for q in shape]), 70, 90), "sheet")
    rivet = at(4.6, 0.05)
    small = 28 if m.hero else 8
    m.turn([(0.92, 82.3), (0.92, 82.55), (0.75, 82.7), (0, 82.74)], "bright", at=(rivet[0], 0, rivet[1]), axis="y", bevel=0.05, shade="point", segments=small)
    m.turn([(1.5, 81.05), (1.6, 81.15), (1.6, 81.5), (1.5, 81.6), (0, 81.6)], "bright", at=(rivet[0], 0, rivet[1]), axis="y", bevel=0.05, shade="point", segments=small)
    # Its knurled knob, folded down over the edge
    top, down = (59.35, 81.35, 2.45), across(np.array([0.441, -0.885, 0.151]))
    m.mesh(place(lathe([(0, -0.35), (1.0, -0.35), (1.08, -0.2), (1.08, 0.5), (1.5, 0.52), (1.78, 4.15), (1.6, 4.3), (0, 4.3)], bevel=0.05, segments=small), at=top, matrix=down), "bright", shade="point")
    if m.hero:
        v, n, f = studs(24, 7, 1.0, 1.12, 0.55, 4.25, 0.66)
        m.mesh(place((v * np.column_stack([1.46 + 0.077 * v[:, 2:], 1.46 + 0.077 * v[:, 2:], np.ones((len(v), 1))]), n, f), at=top, matrix=down), "sheet", shade="point")


# -- Back --------------------------------------------------------------------


def back(m):
    """Eyepiece: a black frame in two steps, whose walls slope in to the glass."""
    x, y = 8.66, 70.8
    face = lambda w, h, r, z, dy=0.0: solid2d(slot2d(w, h, r), Plane(origin=(x, y + dy, z), x_dir=(-1, 0, 0), z_dir=(0, 0, -1)))
    rear = extrude(face(25.6, 20.1, 2.2, -15.3, -0.5), amount=1.2, dir=(0, 0, -1))
    front = extrude(face(24.2, 19.2, 1.6, -17.2), amount=3.0, dir=(0, 0, -1))
    neck = extrude(face(23.0, 18.0, 1.5, -16.0), amount=2.0, dir=(0, 0, -1))
    if m.hero:
        rear = soft(rear, [e for e in rear.edges() if abs(e.center().Z + 16.5) < 0.02], 0.3)
        front = front - extrude(face(40, 40, 1, -17.2) - face(23.0, 18.0, 1.5, -17.2), amount=0.75, dir=(0, 0, -1))
        front = soft(front, [e for e in front.edges() if abs(e.center().Z + 20.2) < 0.02], 0.75)
    pocket = hull([(x + sx * w, y - 0.45 + sy * h, z) for sx in (-1, 1) for sy in (-1, 1) for w, h, z in ((9.75, 7.9, -20.32), (6.35, 4.65, -18.5), (6.35, 4.65, -18.1))])
    if m.hero:
        pocket = soft(pocket, [e for e in pocket.edges() if 0.8 < e.bounding_box().max.Z - e.bounding_box().min.Z < 2 and e.length > 2], 0.9)
    m.add((rear + neck + front) - pocket, "plastic")
    m.mesh(place(flat(slot2d(13.0, 9.6, 0.4), print=False), at=(x, y - 0.45, -18.2), matrix=BACK), "eye")
    slotted(m, (39.1, 63.9, REAR), "-z", turn=50)
    slotted(m, (-22.9, 63.7, REAR), "-z", turn=-35)


# -- Underneath --------------------------------------------------------------

TRIPOD = (7.0, 22.1)


def underneath(m):
    for x, z, turn in ((-37.6, 12.75, 20), (-49.1, -13.0, 70), (37.7, 12.6, -30), (49.6, -13.25, 10)):
        slotted(m, (x, 0, z), "-y", 1.6, turn=turn)
    # Battery cover, with a slot for a coin
    x, z = BATTERY
    m.turn([(10.3, -0.55), (9.8, -0.55)], "black", at=(x, 0, z), axis="-y", bevel=0, shade="point")
    cover = drum(x, z, 9.95, 0.03, 2.0)
    if m.hero:
        cover = soft(cover, edges_at(cover, 0.03), 0.18)
        a = math.radians(-43.0)
        slot = Pos(4.9, 0.95 - 17.0, 3.9) * Rot(0, -math.degrees(a), 0) * Cylinder(17.0, 1.75)
        cover -= slot
    m.add(cover, "chrome")

    # Button that frees the film, in its hollow
    m.turn([(2.15, -2.5), (1.8, -2.5)], "void", at=(-38.1, 0, -6.4), axis="-y", bevel=0, shade="point")
    m.turn([(1.88, -2.6), (1.88, -0.12), (1.76, 0), (0, 0)], "bright", at=(-38.1, 0, -6.4), axis="-y", bevel=0.05, shade="point")
    m.mesh(label(moved(slot2d(1.05, 0.34, 0.1), -37.0, -5.35, -50), (0, 0, 0), "-y"), "void", shade="point", seen="hero")

    # Black block with the thread for the tripod
    x, z = TRIPOD
    shape = sg.box(-2.3, 16.0, 16.6, 28.5)
    shape = shape.buffer(-1.3).buffer(1.3, 5).union(sg.box(-2.3, 16.0, 16.6, 20.0))
    foot = plan(shape, 0.0, 3.4)
    if m.hero:
        foot = soft(foot, [e for e in edges_at(foot, 0.0) if e.center().Z > 17.2], 0.3)
    m.add(foot - drum(x, z, 3.3, -1, 3.0), "cast")
    thread = [q for i in range(3 if m.hero else 0) for q in ((2.85, -0.42 - 0.42 * i), (3.12, -0.63 - 0.42 * i))]
    m.turn([(3.33, 0.0), (3.12, -0.2), *thread, (2.8, -1.5)], "turned", at=(x, 0, z), axis="-y", bevel=0, shade="point", segments=48 if m.hero else 8)
    m.turn([(3.0, -1.48), (0, -1.48)], "void", at=(x, 0, z), axis="-y", bevel=0, shade="point", segments=24 if m.hero else 8)

    # Lettering
    below = lambda text, x0, x1, z0, z1, stroke, zone, **style: m.mesh(label(fitted(text, x1 - x0, z1 - z0, stroke, **style), ((x0 + x1) / 2, 0, (z0 + z1) / 2), "-y"), zone, shade="point")
    below("PENTACON", 41.6, 57.75, 7.3, 9.3, 0.31, "inkmaker")
    below("MADE IN GERMAN", 41.7, 57.85, 4.85, 6.45, 0.26, "ink")
    below("DEMOCRATIC REPUBLIC", 36.8, 62.4, 2.7, 4.25, 0.26, "ink", spacing=0.42)
    dome = [(37.6, 7.05), (37.57, 7.9), *[(38.0 - 0.43 * math.cos(a), 7.97 + 0.43 * math.sin(a)) for a in np.linspace(0.3, math.pi - 0.3, 7)], (38.43, 7.9), (38.4, 7.05)]
    tower = [sg.LineString(q).buffer(0.13, 2) for q in (dome, [(37.12, 7.05), (38.88, 7.05)], [(37.42, 7.05), (37.5, 5.87)], [(38.58, 7.05), (38.5, 5.87)], [(36.7, 5.87), (39.3, 5.87)], [(37.05, 5.87), (37.05, 5.6)], [(38.05, 5.87), (38.05, 5.6)])]
    m.mesh(label(joined(tower), (0, 0, 0), "-y"), "inkmaker", shade="point")


# -- Lens --------------------------------------------------------------------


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


def studs(count, rows, low, high, z0, z1, top=0.2):
    """Rows of small pyramids with blunt tips around a barrel whose axis is +Z."""
    a = np.arange(count) * 2 * math.pi / count
    half, pitch, quads = math.pi / count, (z1 - z0) / rows, []
    at = lambda r, t, z: np.stack([r * np.cos(t), r * np.sin(t), np.full_like(t, z)], -1)
    for j in range(rows):
        middle = z0 + (j + 0.5) * pitch
        base = [at(low, a + sx * half, middle + sz * pitch / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        tip = [at(high, a + sx * half * top, middle + sz * pitch / 2 * top) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        quads += [np.stack([base[k], base[(k + 1) % 4], tip[(k + 1) % 4], tip[k]], 1) for k in range(4)] + [np.stack(tip, 1)]
    q = np.concatenate(quads)
    n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    i = np.arange(len(q) * 4).reshape(-1, 4)
    return _outward(q.reshape(-1, 3), np.repeat(n, 4, 0), np.concatenate([i[:, [0, 1, 2]], i[:, [0, 2, 3]]]))


def lens(m):
    """Pentacon auto 1.8/50 at infinity. Heights along the axis are measured in the space of the camera."""

    def turn(profile, zone="barrel", **options):
        m.turn(profile, zone, at=(AX, AY, 0), **options)

    def on(mesh, zone="inkbarrel", **options):
        m.mesh(place(mesh, at=(AX, AY, 0)), zone, shade="point", **options)

    def scale(table, r, z, height, stroke, zone, width=0.92, spacing=0.2, extra=()):
        """All figures of one ring in one piece. table lists (angle, text)."""
        shape = joined([*(moved(cut(text, height, stroke, width=width, spacing=spacing), math.radians(a) * r) for a, text in table), *extra])
        on(around(shape, r, z, at_angle=0), zone)

    spot = lambda angle, r, dz, radius=0.24: sg.Point(math.radians(angle) * r, dz).buffer(radius, 6)

    # Base, with the slider for the automatic diaphragm
    turn([(28.4, 31.0), (29.1, 31.05), (29.3, 31.4), (29.45, 37.4), (29.9, 37.65), (29.9, 40.3)], bevel=0.1)
    if m.hero:
        on(arc_wall(29.2, 30.35, 33.4, 39.0, -176, -103, 0.2), "gloss")
        for angle in np.arange(-174.6, -110.5, 2.55):
            on(arc_wall(30.2, 31.0, 33.5, 38.9, angle - 0.62, angle + 0.62, 0.2), "gloss")
        on(arc_wall(30.2, 31.05, 33.4, 39.0, -109.5, -103, 0.25), "gloss")
    else:
        on(arc_wall(29.2, 30.9, 33.4, 39.0, -176, -103, 0.2), "gloss")
    on(arc_wall(29.3, 29.75, 33.4, 39.0, -103, -100.5, 0.05), "void")

    # Aperture ring
    turn([(29.6, 40.1), (31.3, 40.1), (31.52, 40.4), (31.52, 46.4), (31.3, 46.95), (30.0, 47.0)], bevel=0, shade="point")
    if m.hero:
        on([arc_wall(31.4, 31.9, 40.35, 46.6, a - 0.68, a + 0.68, 0.14) for a in np.arange(136.5, 422.5, 2.0)], "barrel")
        on(arc_wall(31.0, 31.92, 40.45, 46.4, 64.4, 134.5, 0.25), "barrel")
    scale(((77.1, "16"), (84.2, "11"), (91.1, "8"), (97.8, "5.6"), (104.3, "4"), (110.9, "2.8"), (119.4, "1.8")), 31.92, 44.35, 2.0, 0.36, "inkbarrel")

    # Fixed ring with the marks for depth of field
    turn([(30.6, 46.8), (30.25, 47.1), (30.25, 52.95), (30.05, 53.15), (28.8, 53.15)], bevel=0.05)
    r = 30.27
    figures = ((72.3, "16"), (82.3, "8"), (87.2, "4"), (97.3, "4"), (102.8, "8"), (113.3, "16"))
    scale(figures, r, 50.95, 2.0, 0.36, "inkbarrel", extra=[spot(a, r, 0.75) for a in (78.0, 85.2, 99.8, 107.1)])
    index = math.radians(92.6) * r
    on(around(joined([sg.box(index - 0.24, -2.4, index + 0.24, 1.25), spot(96.5, r, -1.4, 0.42)]), r, 50.95, at_angle=0), "inkred")
    word = fitted("7264195", math.radians(22.3) * r, 1.9, 0.32, 0.42)
    on(around(word, r, 50.95, at_angle=-94.55), "inkmodellens")

    # Distances in metres and feet
    turn([(29.2, 52.7), (29.0, 52.9), (29.0, 60.55)], bevel=0.05)
    r = 29.02
    feet = ((85.4, "30"), (77.8, "15"), (69.9, "10"), (58.5, "7"), (44.0, "5"), (30.3, "4"), (19.9, "3.5"), (5.6, "3"), (345.8, "2.5"), (329.2, "2.2"), (314.4, "2"), (295.9, "1.8"), (272.2, "1.6"), (255.1, "1.5"), (235.9, "1.4"), (213.3, "1.3"), (184.0, "1.2"), (145.3, "1.1"), (123.0, "ft"))
    metres = ((86.4, "10"), (78.8, "5"), (69.1, "3"), (57.0, "2"), (44.2, "1,5"), (30.3, "1,2"), (15.4, "1"), (4.0, "0,9"), (351.9, "0,8"), (335.3, "0,7"), (311.6, "0,6"), (296.1, "0,55"), (276.0, "0,5"), (250.4, "0,45"), (215.3, "0,4"), (177.4, "0,36"), (137.4, "0,33"), (123.2, "m"))
    scale(feet, r, 58.0, 2.05, 0.34, "inkred")
    scale(metres, r, 55.0, 1.95, 0.3, "inkmetres", extra=[moved(cut("∞", 2.6, 0.32, width=1.0), math.radians(93.2) * r)])

    # Grip of the focus ring: rows of small pyramids
    turn([(29.45, 60.3), (29.45, 69.1)], bevel=0)
    turn([(29.0, 60.4), (29.6, 60.45)], bevel=0)
    if m.hero:
        on(studs(96, 6, 29.4, 30.2, 60.45, 69.15), "barrel")
    turn([(29.4, 69.1), (29.85, 69.1), (29.85, 69.45), (29.6, 69.65), (28.85, 69.7)], bevel=0.05, shade="point")
    turn([(28.95, 69.6), (28.85, 69.95), (28.65, 70.1), (28.2, 70.1), (28.05, 69.9), (28.05, 69.0)], "rim", bevel=0.04, shade="point")
    # Dark gap, then the tube with the thread for filters
    turn([(28.1, 69.4), (28.05, 63.5), (25.05, 63.5)], "black", bevel=0, shade="point")
    ridges = [q for i in range(7 if m.hero else 1) for q in ((24.5 - 0.075 * i, 70.05 - 0.52 * i), (24.12 - 0.05 * i, 69.8 - 0.52 * i))]
    turn([(25.1, 63.4), (25.1, 70.35), (24.95, 70.5), (24.6, 70.5), *ridges, (23.9, 66.2)], "inner", bevel=0, marks=0.3, segments=96 if m.hero else None)

    # Name ring
    face = 66.3
    turn([(24.1, face - 0.1), (24.0, face), (18.55, face), (18.45, face - 0.12)], "nameplate", bevel=0.03, marks=0.1)
    letters = {
        "inkred": "M75.8 u66.9 l59.8 t53.7 i48.0 C34.4 o26.2 a17.9 t11.0 i4.8 n-1.7 g-10.0",
        "inkmakerlens": "P-64.0 E-73.4 N-81.8 T-89.4 A-98.3 C-106.1 O-115.5 N-124.3 a-149.7 u-157.5 t-165.3 o-172.8",
        "inkfront": "1163.8 .160.4 8154.4 /147.1 5139.5 0131.8",
    }
    for zone, words in letters.items():
        for item in words.split():
            on(ring_text(cut(item[0], 2.1, 0.33, width=1.05), 20.55, face, at_angle=float(item[1:])), zone, seen="both" if zone == "inkmakerlens" else "hero")

    # Ridged funnel down to the glass
    funnel = [(18.5, face - 0.05)]
    for i in range(7 if m.hero else 1):
        funnel += [(18.45 - 0.27 * i, 66.1 - 0.95 * i), (18.40 - 0.27 * i, 65.25 - 0.95 * i)]
    funnel += [(16.76, 58.7), (16.2, 58.62)]
    if m.hero:
        funnel += [q for i in range(4) for q in ((16.15 - 0.27 * i, 58.55 - 0.4 * i), (16.12 - 0.27 * i, 58.25 - 0.4 * i))]
    turn([*funnel, (14.8, 56.95), (14.75, 56.6), (14.4, 56.6), (14.35, 56.86), (14.1, 56.88)], "inner", bevel=0, marks=0.4, segments=96 if m.hero else None)
    turn([(14.15, 56.87), (13.6, 56.82)], "black", bevel=0, shade="point")
    m.lens(Glass(at=(AX, AY, 56.85), radius=13.7, bulge=2.2, depth=43.5, iris=11.6, blades=6, coats=("#342012", "#88522f", "#8a3d24"), strength=1.1))
