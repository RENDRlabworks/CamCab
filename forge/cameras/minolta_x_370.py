"""
Minolta X-370 (1984), silver, with the MD 50 mm f/2 it was often sold with. Outside North
America the same body was called X-300.

Measured from studio photos of three bodies (front, top, back and underside, solved together
with one common set of dimensions). The photos give shapes only up to one common size: SIZE
brings the numbers below to true millimetres, by the film gate and the strap lug to lug width.
"""

import parts
from kit import *
from kit import _outward, _soften
from parts import *

ZONES = {
    "cover": "chrome-clean#e0e2e6",
    "base": "chrome-clean#dadbe0",
    "trim": "chrome-clean#dfe0e3",
    "shoe": "chrome-clean#d8d9dc",
    "bright": "chrome-bright#e3e1e5",
    "battery": "nickel#ddd2c8",
    "gold": "brass#e2bd6b",
    "skin": "leatherette@1.3*0.65~0.6#1a1e20",
    "body": "plastic~0.62#232327",
    "box": "satin-black~0.7#0c0e10",
    "grip": "plastic~0.62#26262a",
    "plastic": "plastic~0.6#1f1f23",
    "pad": "plastic-smooth~0.5#1c1c1f",
    "tip": "plastic-smooth#111114",
    "door": "enamel-new",
    "memo": "plastic~0.5#1e1e22",
    "eye": "window-blue#0d0c1d",
    "lamp": "lamp-red#170a0c",
    "dial": "matte-black",
    "film": "plastic-smooth#86868b",
    "smoke": "plastic-smooth#626266",
    "glow": "plastic-smooth#8a323c",
    "void": "void",
    "red": "enamel-red#e0190f",
    "ink": "ink-black",
    "inkmaker": "ink-black#434347",
    "inkmodel": "ink-black",
    "inkmakerback": "ink-white",
    "inkwhite": "ink-white",
    "inkgreen": "ink-green#2fae4a",
    "inkorange": "ink-orange#e8992f",
    "cut": "ink-grey#8d8e92",
    "barrel": "gloss-black~0.5#0e1012",
    "ring": "satin-black~0.78#0b0b10",
    "focus": "plastic#1b1d20",
    "funnel": "matte-black#1d1f23",
    "nameplate": "lens-black#1c1c1f",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
}

FACTORY = "chrome"
SILVER = "chrome-clean"
BLACK = "enamel-new"
ROLES = {
    "metal": ["cover", "base", "trim", "shoe"],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": [],
    "barrel-ink": ["inkmakerlens", "inkmodellens"],
}

SIZE = 1.03
CX, CY = 4.95, 31.44  # the lens axis
PX = 5.0  # the middle of the finder housing
DECK = 65.2  # height of the top plate
FACE = 15.1  # the front of the black body, before it is leaned forward
SEAM = 0.9  # where the back begins at the open end, and at the hinge
HINGE_SEAM = -0.2

#: The body seen from above, layer by layer: how far its front and back stand from the middle, and
#: for either side where the line of the slanted corner crosses the middle, how far the end reaches
#: and at what depth, how much it bows, the radius of the corner in front, and of the one behind
#: with the angle over which it holds. fold is the radius of the bend between front and slant
PLANS = {
    "cover": dict(fold=4.8, front=14.7, back=-17.65, right=(74.4, 67.4, -2.45, 65, 2.4, 13.6, 69.5), left=(73.5, 64.7, -5.5, 130, 2.6, 10.2, 74)),
    "upper": dict(fold=4.8, front=14.25, back=-17.0, right=(74.0, 66.85, -2.5, 65, 2.0, 13.0, 66), left=(72.85, 64.2, -5.2, 75, 3.0, 10.0, 74)),
    "body": dict(front=FACE, back=-16.4, right=(75.9, 67.05, -3.5, 65, 2.4, 9.8, 32), left=(75.55, 65.95, -3.45, 58, 3.6, 12.0, 45)),
    "base": dict(fold=4.8, front=13.2, back=-16.8, right=(75.2, 66.1, -4.0, 65, 2.4, 12.0, 65), left=(72.3, 66.0, -3.0, 40, 2.4, 11.5, 45)),
}


def build(m):
    base_plate(m)
    front(m)
    top_cover(m)
    housing(m)
    mirror_box(m)
    self_timer(m)
    back_door(m)
    for side in (-1, 1):
        strap_lug(m, side)
    right_deck(m)
    rewind(m)
    wind_side(m)
    shoe(m)
    eyepiece(m)
    memo_holder(m)
    names(m)
    underside(m)
    lens(m)
    enlarge(m)


def enlarge(m):
    """From the measure of the photos to true millimetres."""
    for part in m.parts:
        part.v = np.asarray(part.v) * SIZE
        if part.turned is not None:
            at, axis, marks = part.turned
            part.turned = (np.asarray(at, float) * SIZE, axis, marks)
    for glass in m.glass:
        glass.at = tuple(SIZE * q for q in glass.at)
        for name in ("radius", "bulge", "depth", "iris"):
            setattr(glass, name, getattr(glass, name) * SIZE)


# -- Helpers ---------------------------------------------------------------


def corner(q, into, out, radius):
    """The three points of an arc that rounds a corner."""
    q, into, out = (np.asarray(k, float) for k in (q, into, out))
    into, out = into / np.linalg.norm(into), out / np.linalg.norm(out)
    half = math.acos(np.clip(into @ out, -1, 1)) / 2
    reach, bisector = radius * math.tan(half), (out - into) / np.linalg.norm(out - into)
    return q - into * reach, q + bisector * radius * (1 / math.cos(half) - 1), q + out * reach


def lay(shape, at, right, up, lift=LIFT):
    """Print on a face that slopes. right and up are the directions of the lettering."""
    right, up = (np.asarray(q, float) / np.linalg.norm(q) for q in (right, up))
    out = np.cross(right, up)
    v, _, f = flat(shape)
    turn = np.column_stack([right, up, out])
    return _outward(v @ turn.T + np.asarray(at, float) + out * lift, np.tile(out, (len(v), 1)), f)


def walls(rings, smooth=40):
    """A skin through a stack of closed outlines that all have the same number of points."""
    rings = [np.asarray(r, float) for r in rings]
    quads = np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(rings, rings[1:])])
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    middle = quads.mean(1)
    if np.einsum("ij,ij->", normal, middle - middle.mean(0)) < 0:
        normal = -normal  # the outlines ran the other way round
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def bead(line, low, high, *, below=0.6, above=1.4, deep=2.2, proud=0.0):
    """
    A rounded lip that runs along an outline. line holds (x, z, inside?) points, low and high
    are heights as functions of (x, z). Points marked inside stay where they are.
    """
    p = np.array([q[:2] for q in line], float)
    fixed = np.array([q[2] for q in line], bool)
    before, after = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
    unit = lambda e: e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9)
    b, a = unit(before), unit(after)
    out = unit(np.column_stack([b[:, 1], -b[:, 0]]) + np.column_stack([a[:, 1], -a[:, 0]]))
    if np.einsum("ij,ij->", out[~fixed], (p - p.mean(0))[~fixed]) < 0:
        out = -out
    out[fixed] = 0
    # In a tight bend the lip is only as deep as the bend is round
    length = (np.linalg.norm(before, axis=1) + np.linalg.norm(after, axis=1)) / 2
    bend = length / np.maximum(np.arccos(np.clip(np.einsum("ij,ij->i", a, b), -1, 1)), 1e-3)
    reach = np.clip(0.75 * np.minimum(bend, np.minimum(np.roll(bend, 1), np.roll(bend, -1))), 0.45, deep)
    y0, y1 = (np.array([f(x, z) for x, z in p], float) for f in (low, high))
    turn = np.radians(np.linspace(0, 90, 5 if _hero() else 2))
    section = [(deep, 0, 0.0)] + [(below * (1 - math.sin(t)), 0, below * (1 - math.cos(t))) for t in turn]
    section += [(above * (1 - math.cos(t)), 1, above * (1 - math.sin(t))) for t in turn] + [(deep, 1, 0.0)]
    rings = []
    for depth, side, dy in section:
        q = p + out * (proud - np.minimum(depth, reach))[:, None]
        rings.append(np.column_stack([q[:, 0], (y1 - dy) if side else (y0 + dy), q[:, 1]]))
    return walls(rings, 50)


def cap(ring, side=1):
    """Closes a ring of points at its top (side 1) or underneath (side -1)."""
    ring = np.asarray(ring, float)
    v, _, f = flat(sg.Polygon(ring[:, [0, 2]]).buffer(0), print=False)
    near = np.argmin(((v[:, None, :2] - ring[None, :, [0, 2]]) ** 2).sum(2), 1)
    return _outward(np.column_stack([v[:, 0], ring[near, 1], v[:, 1]]), np.tile([0.0, side, 0], (len(v), 1)), f)


def curve(points, count):
    """A smooth line through points."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for t in np.linspace(0, len(points) - 1 - 1e-9, count):
        i, u = int(t), t - int(t)
        a, b, c, d = p[i : i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u**3))
    return np.array(out)


def _hero():
    import kit

    return not kit._shelf


def soft(part, edges, radius):
    """Rounds edges. In the small version only what still shows there."""
    return parts.soft(part, edges, radius) if _hero() or radius > 0.9 else part


def on_deck(shape, x, z, y=DECK):
    """Print on the top plate, upright for someone holding the camera."""
    return label(shape, (x, y, z), "y")


def sized(shape, wide, high):
    """A shape scaled to a measured width and height, about its middle."""
    x0, y0, x1, y1 = shape.bounds
    shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return shapely.affinity.scale(shape, wide / (x1 - x0), high / (y1 - y0), origin=(0, 0))


def pyramids(radius, z0, z1, count, rows, depth, tip=0.14):
    """Rows of square pyramids round a barrel, standing exactly behind each other."""
    dz = (z1 - z0) / rows

    def point(u, v, r):
        a = u / count * 2 * math.pi
        return (r * math.cos(a), r * math.sin(a), z0 + v * dz)

    quads = []
    for j in range(rows):
        for i in range(count):
            low = [point(i + a, j + b, radius - depth) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            top = [point(i + 0.5 + a * tip, j + 0.5 + b * tip, radius) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            quads += [(low[k], low[(k + 1) % 4], top[(k + 1) % 4], top[k]) for k in range(4)] + [tuple(top)]
    quads = np.array(quads)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    return _soften(quads, normal, 12)


#: Lays an outline drawn in (x, z) flat, its thickness going up
UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])


SLANT = math.radians(44)  # how far the front corners are turned back


def half(layer, side, grow=0.0):
    """
    One half of a layer seen from above, from the front to the middle of the back, as arcs of
    three points each with straight lines between them: a slanted corner, an end that bows out a
    little, and a round corner behind that runs out into the back.
    """
    plan_ = PLANS[layer]
    cross, reach, widest, bow, r, r1, turn = plan_["right" if side > 0 else "left"]
    front_, back = plan_["front"] + grow, plan_["back"] - grow
    sin, cos, turn = math.sin(SLANT), math.cos(SLANT), math.radians(turn)
    cross, reach = cross + grow / sin, reach + grow
    bow, r, r0, r1 = bow + grow, r + grow, plan_.get("fold", 1.4) + grow, r1 + grow
    on = lambda centre, radius, t: np.asarray(centre) + radius * np.array([math.cos(t), math.sin(t)])
    arc = lambda centre, radius, t0, t1: tuple(on(centre, radius, t) for t in (t0, (t0 + t1) / 2, t1))
    inside = lambda z, radius: np.array([cross - z * cos / sin - radius / sin, z])
    # Between front and slant
    a = arc(inside(front_ - r0, r0), r0, math.pi / 2, math.pi / 2 - SLANT)
    # Between slant and end: the centre is as far from the one as from the other
    far = np.array([reach - bow, widest])
    p, d = inside(0, r) - far, np.array([-cos, sin])
    half_ = p @ d
    middle = inside(0, r) + d * (-half_ - math.sqrt(half_**2 - p @ p + (bow - r) ** 2))
    t0 = math.atan2(*(middle - far)[::-1])
    b, e = arc(middle, r, math.pi / 2 - SLANT, t0), arc(far, bow, t0, 0)
    c = arc((reach - r1, widest), r1, 0, -turn)
    x, z = c[2]
    r2 = (z - back) / (1 - math.sin(turn))
    return a, b, e, c, arc((x - r2 * math.cos(turn), z + r2 * math.sin(turn)), r2, -turn, -math.pi / 2)


def bend(q, steps):
    """Points along the arc through three points."""
    (ax, ay), (bx, by), (cx, cy) = q
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    sq = [px * px + py * py for px, py in q]
    mx = (sq[0] * (by - cy) + sq[1] * (cy - ay) + sq[2] * (ay - by)) / d
    my = (sq[0] * (cx - bx) + sq[1] * (ax - cx) + sq[2] * (bx - ax)) / d
    r = math.hypot(ax - mx, ay - my)
    t0, t1 = math.atan2(ay - my, ax - mx), math.atan2(cy - my, cx - mx)
    return [(mx + r * math.cos(t), my + r * math.sin(t)) for t in np.linspace(t0, t1, steps)]


def storey(layer, y0, y1, grow=0.0, *, top=0.0, bottom=0.0):
    """One storey of the body as a solid, its rims rounded."""
    edges = []
    at = lambda q, s: Vector(s * q[0], y0, q[1])
    for s in (1, -1):
        last = np.array([0.0, PLANS[layer]["front"] + grow])
        for arc in half(layer, s, grow):
            if np.linalg.norm(arc[0] - last) > 1e-6:
                edges.append(Edge.make_line(at(last, s), at(arc[0], s)))
            edges.append(Edge.make_three_point_arc(*(at(q, s) for q in arc)))
            last = arc[2]
        edges.append(Edge.make_line(at(last, s), at((0.0, last[1]), s)))
    part = extrude(Face(Wire(edges)), amount=y1 - y0, dir=(0, 1, 0))
    if top:
        part = soft(part, edges_at(part, y1), top)
    if bottom:
        part = soft(part, edges_at(part, y0), bottom)
    return part


def sheet(rows, smooth=40):
    """A skin over a grid of points, open at its edges. Its outside is on the left of the rows, seen along the first one."""
    p = np.asarray(rows, float)
    a, b, c, d = p[:-1, :-1], p[:-1, 1:], p[1:, 1:], p[1:, :-1]
    quads = np.stack([a, b, c, d], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


# -- Body ------------------------------------------------------------------


def base_plate(m):
    """The silver plate underneath. Its floor stands out by a step that shows as a second bright line."""
    part = storey("base", 0.5, 5.4, bottom=0.7) + storey("base", 0, 1.4, -1.25, bottom=0.3)
    # Behind, the lip of the door reaches lower
    part -= block(0, 80, 4.25, 9, -30, SEAM) + block(-80, 0, 4.25, 9, -30, HINGE_SEAM)
    for x, z, r in ((4.6, 0.1, 3.7), (-61.25, -6.8, 1.75), (-49.8, -2.0, 4.5)):
        part -= Pos(x, 0, z) * (Rot(90, 0, 0) * Cylinder(r, 13))
    if m.hero:
        part -= plan(REWIND_HOLLOW, -1, 3) + plan(CONTACTS.buffer(0.12), -1, 0.5)
    m.add(part, "base", fine=2.2)


#: The covering as seen from the front: right of the lens, with a step round the strap lug, and left of it
PANEL = sg.Polygon([(35.2, 48.2), (37.0, 35.9), (37.15, 30.5), (36.6, 23.9), (35.2, 16.0), (34.75, 10.4), (35.2, 9.2), (36.4, 8.85), (80, 8.85), (80, 42.8), (58.7, 42.8), (57.8, 43.5), (56.75, 47.3), (55.7, 48.2)])
INSERT = sg.Polygon([(-36.85, 8.85), (-36.85, 34.4), (-26.25, 34.4), (-26.15, 25.75), (-24.8, 16.5), (-22.5, 8.85)])

#: The grip from above: x, and how far it stands out in front of its flat inner part. It swells to
#: a rounded ridge and runs back into the slanted corner of the body
GRIP = [(-39.65, 0.0), (-41.5, 0.0), (-43.4, 0.0), (-44.4, 0.06), (-45.64, 0.3), (-46.86, 0.85), (-47.95, 1.85), (-49.12, 2.55), (-50.54, 2.85), (-51.98, 2.87), (-53.42, 2.7), (-54.83, 2.4), (-56.17, 2.03), (-57.5, 1.45), (-58.83, 0.65), (-60.0, -0.33), (-61.05, -1.35), (-62.05, -2.35)]
GRIP_FACE = 15.4
INNER = -39.15  # where the waffle begins beside the covering

#: Outlines on the grip as heights over x: the lower and upper edge of the waffle, the edges above
#: and below from where it slopes back, and how deep that lower slope runs
WAFFLE_FOOT = [(-64, 10.5), (-49.8, 10.35), (-48.6, 10.2), (-47.6, 9.75), (-46.6, 9.2), (-45.6, 8.95), (-39.65, 8.95), (-39.3, 9.1), (-39.15, 9.45)]
WAFFLE_HEAD = [(-64, 43.3), (-58.6, 43.3), (-58.0, 43.8), (-56.2, 47.7), (-55.6, 48.1), (-49.4, 48.0), (-48.0, 48.35), (-46.8, 49.05), (-45.6, 49.9), (-44.6, 50.15), (-39.65, 50.1), (-39.3, 49.95), (-39.15, 49.6)]
HOOD = [(-66, 52.4), (-59.9, 52.45), (-58.6, 52.3), (-57.2, 51.6), (-55.35, 51.07), (-53.6, 50.72), (-51.9, 50.46), (-50.2, 50.38), (-48.8, 50.48), (-47.8, 50.87), (-46.9, 51.37), (-45.95, 51.72), (-44.8, 51.95), (-43.6, 52.0), (-36, 52.0)]
SOLE = [(-66, 5.75), (-60.2, 5.75), (-58.5, 6.15), (-57.0, 6.6), (-55.3, 7.0), (-53.5, 7.4), (-51.8, 7.55), (-50.1, 7.5), (-48.6, 7.3), (-47.5, 6.85), (-46.5, 6.45), (-45.3, 6.0), (-43.5, 5.85), (-36, 5.8)]
UNDER = [(-59.3, 14.7), (-58.0, 13.2), (-56.0, 12.2), (-47.5, 12.3), (-45.3, 13.3), (-36, 13.4)]
at_x = lambda table, x: np.interp(x, *zip(*table))

LEAN, GRIP_LEAN = 0.0315, 0.01


def lean(m, first):
    """The front of the body leans out toward the top. It is drawn upright and pushed over afterwards."""
    for part in m.parts[first:]:
        v, n = np.array(part.v, float), np.array(part.n, float)
        slip = LEAN * (v[:, 1] - 27.6)
        share = np.clip((v[:, 2] - 1) / 10, 0, 1)
        n[:, 2] /= 1 + slip * ((v[:, 2] > 1) & (v[:, 2] < 11)) / 10
        n[:, 1] -= LEAN * share * n[:, 2]
        v[:, 2] += slip * share
        part.v, part.n = v, n / np.linalg.norm(n, axis=1, keepdims=True)


def front(m):
    """The black shell in front with its covering, and the grip with the waffle."""
    first = len(m.parts)
    m.add(storey("body", 4.6, 55.9, -3.3), "void")
    ahead = block(0, 80, 0, 60, SEAM, 30) + block(-36.85, 1, 0, 60, HINGE_SEAM, 30)
    shell = storey("body", 5.35, 52.75, bottom=0.25)
    if m.hero:
        shell = chamfer(edges_at(shell, 52.75), 0.8)
        shell = soft(shell, edges_at(shell, 51.95), 0.12)
    shell &= ahead
    # The covering ends just before the back does, with a round corner below
    side = Plane(origin=(50, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    until = sg.box(3.3, 0, 40, 60).difference(sg.box(3.3, 0, 7.3, 12.85)).union(sg.Point(7.3, 12.85).buffer(4, 16))
    until = extrude(solid2d(until, side), amount=40, dir=(1, 0, 0))
    right, left = face_on(PANEL, 3.0, 40), face_on(INSERT, 10, 40)
    outside = block(0, 50, 0, 60, 3.0, 40)
    shell -= (right & outside) + (right & until) + left
    m.add(shell, "body", fine=1.5)
    skin = storey("body", 8, 49, -0.14)
    # Beside the grip a narrow gap stays open
    right, left = face_on(PANEL.buffer(-0.07), 3.05, 40), face_on(INSERT.buffer(-0.07) - sg.box(-40, 0, -36.55, 60), 10, 40)
    m.add(skin & ((right & outside) + (right & until)), "skin")
    m.add(skin & left, "skin")
    # Dark behind the gaps round the covering
    for area in (INSERT, PANEL & sg.box(30, 0, 56, 60)):
        m.mesh(place(flat(area.buffer(1.6, join_style=2), print=False), at=(0, 0, FACE - 1.0)), "void")
    lean(m, first)
    grip(m)


def grip_line():
    """The way round the grip and the slanted corner to the hinge, as points (x, z), and which share each has in the lean of the body."""
    fine = _hero()
    foot = [(-36.85, GRIP_FACE - 4.0), (-36.85, GRIP_FACE - 0.75), (-38.15, GRIP_FACE - 0.07), (-38.32, GRIP_FACE), (INNER, GRIP_FACE), (INNER, GRIP_FACE), (-39.3, GRIP_FACE)]
    swell = [(x, GRIP_FACE + z) for x, z in curve(GRIP, 90 if fine else 17)]
    _, b, e, *_ = half("body", -1)
    turn = [(-x, z) for x, z in bend(b, 8 if fine else 3)]
    end = [(-x, z) for x, z in bend(e, 16 if fine else 5)[1:] if z > HINGE_SEAM + 0.3]
    last = bend(e, 60)
    end.append((-np.interp(-HINGE_SEAM, [-z for _, z in last], [x for x, _ in last]), HINGE_SEAM))
    # The waffle ends at the corner: there the line steps out of it again
    line = np.array([*foot, *swell, turn[0], *turn, *end])
    sunk = np.zeros(len(line), bool)
    sunk[5 : len(foot) + len(swell) + 1] = True
    share = np.clip((-57.5 - line[:, 0]) / 5, 0, 1)
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return line, sunk, share, way


def grip(m):
    """The grip as a skin from the covering round to the hinge, and the pads of its waffle."""
    line, sunk, share, way = grip_line()
    # Straight out from the line, seen from above
    kept = np.unique(way, return_index=True)[1]
    d = np.gradient(line[kept], way[kept], axis=0)
    d = np.column_stack([np.interp(way, way[kept], d[:, k]) for k in (0, 1)])
    d[:4] = [-1, 0]
    out = np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1, keepdims=True)

    def shift(z, s, y):
        return (1 - s) * GRIP_LEAN * (y - 29.5) + s * LEAN * np.clip((z - 1) / 10, 0, 1) * (y - 27.6)

    deep = 0.52 if m.hero else 0.25
    rows = []
    for i, ((x, z), n, s) in enumerate(zip(line, out, share)):
        at = lambda y, inward=0.0: np.array([x - n[0] * inward, y, z + shift(z, s, y) - n[1] * inward])
        sole, foot, head, hood = (float(at_x(t, x)) for t in (SOLE, WAFFLE_FOOT, WAFFLE_HEAD, HOOD))
        lip = 0.22 * float(np.interp(x, [-46.5, -45, -38.3, -38.1], [0, 1, 1, 0]))
        if x > -59.3:
            low, high = np.array([x, 5.35, at_x(UNDER, x)]), np.array([x, 52.75, np.interp(x, [-59.3, -57.5], [15.0, 14.75])])
        else:
            low, high = at(5.35, 0.5), at(52.75, 0.45)
        back = np.array([n[0], 0, n[1]]) * 1.3

        def rounded(edge, far, near, r=0.32):
            """Three points round the edge between the slope and the face."""
            a = edge + (far - edge) * min(r / np.linalg.norm(far - edge), 0.9)
            b = edge + (near - edge) * min(r / np.linalg.norm(near - edge), 0.9)
            return [a, (a + 2 * edge + b) / 4, b]

        below, above = rounded(at(sole), low, at(foot)), rounded(at(hood, -lip), high, at(hood - 0.7, -lip))
        inner = [at(foot), at(foot, deep * sunk[i]), at(head, deep * sunk[i]), at(head)]
        if i < 2:
            # Beside the covering the slope goes a little deeper than below it
            level = lambda y, d: np.array([x, y, FACE + LEAN * (y - 27.6) - d - (3.0 if i == 0 else 0)])
            inner = [level(8.85, 0.02), level(8.85, 0.3), level(50, 0.3), level(50.1, 0.3)]
        rows.append([low - back, low, *below, *inner, at(max(hood - 1.0, head + 0.05)), *above[::-1], high, high - back])
    m.mesh(sheet(rows, 38), "body")
    # Its underside, which stands out over the plate at the slanted corner
    foot_ = [(float(r[1][0]), float(r[1][2])) for r in rows]
    under = sg.Polygon([*foot_, (-60, HINGE_SEAM), (-36.85, HINGE_SEAM)]).buffer(0)
    m.mesh(lay_under(under, 5.36), "body")
    if m.hero:
        waffle(m, line, out, share, way, shift)


def waffle(m, line, out, share, way, shift):
    """
    Small square pads in 28 rows and 19 columns, which bend with the grip, and the ground between
    them. On the rack they are too fine to see.
    """
    sizes = [(0.6, -0.05), (0.49, 0.25), (0.38, 0.41), (0.22, 0.47)]
    corners = ((1, -1), (-1, -1), (-1, 1), (1, 1))  # the line runs toward the left, seen from the front
    # The grooves turn more gently than the grip does, or the pads would crowd where it bends
    steady = np.array([[np.interp(s + np.linspace(-1.8, 1.8, 13), way, q).mean() for q in out.T] for s in way])

    def at(s, y, h):
        """A place this far along the line, at this height, and h above the ground."""
        x, z, t, *n = (np.interp(s, way, q) for q in (line[:, 0], line[:, 1], share, *steady.T))
        n = np.array([n[0], 0, n[1]]) / math.hypot(*n)
        return np.array([x, y, z + shift(z, t, y)]) + n * (h - 0.52)

    quads, ground = [], []
    for s in way[5] + 0.83 + 1.43 * np.arange(19):
        reach = np.interp(s, way, line[:, 0]) + np.array([-0.45, 0, 0.45])
        low, high = at_x(WAFFLE_FOOT, reach).max(), at_x(WAFFLE_HEAD, reach).min()
        for y in 10.0 + 1.449 * np.arange(28):
            if y < low - 0.25 or y > high + 0.3:
                continue
            ground += [[at(s + (a + half) * 0.3575, y + b * 0.7245, 0.03) for a, b in corners] for half in (-1, 1)]
            rings = [[at(s + a * w, y + b * w, h) for a, b in corners] for w, h in sizes]
            for lower, upper in zip(rings, rings[1:]):
                quads += [(lower[k], lower[(k + 1) % 4], upper[(k + 1) % 4], upper[k]) for k in range(4)]
            quads.append(tuple(rings[-1]))
    for faces, crease, zone in ((np.array(quads), 50, "grip"), (np.array(ground), 40, "dial")):
        normal = np.cross(faces[:, 2] - faces[:, 0], faces[:, 3] - faces[:, 1])
        m.mesh(_soften(faces, normal / np.linalg.norm(normal, axis=1, keepdims=True), crease), zone, shade="point")


def draft(m, first, slope, level, until):
    """The walls of the cover lean in toward the top. They are drawn upright and pushed over afterwards."""
    for part in m.parts[first:]:
        v, n = np.array(part.v, float), np.array(part.n, float)
        d = slope * (level - np.minimum(v[:, 1], until))
        n[:, 1] += slope * np.hypot(n[:, 0], n[:, 2]) * (v[:, 1] < until)
        v[:, 0] *= 1 + d / 66
        v[:, 2] *= 1 + d / 15.5
        part.v, part.n = v, n / np.linalg.norm(n, axis=1, keepdims=True)


DRAFT = 0.05  # how far the lower wall of the cover leans in, for every mm up


#: Where one looks into the finder
EYE = block(-3.4, 13.0, 57.0, 68.3, -30, -16.4)


def top_cover(m):
    first = len(m.parts)
    lower = storey("cover", 52.6, 61.2, top=0.3, bottom=0.15)
    lower -= block(0, 80, 50, 55.7, -20, SEAM) + block(-80, 0, 50, 55.7, -20, HINGE_SEAM)
    m.add(lower - EYE, "cover", fine=2.2)
    draft(m, first, DRAFT, 57, 61)
    first = len(m.parts)
    upper = storey("upper", 60.4, DECK, top=1.0)
    for shape, deep in ((FRAMES, 0.5), (SIGNAL, 0.4)):
        upper -= plan(shape, DECK - deep, 80)
    m.add(upper - EYE, "cover", fine=2.2)
    draft(m, first, 0.07, 62.7, 64.2)
    fixing(m, 1.55, (67.32, 58.0, -1.1), "x", 30, height=0.4, dome=0.35)
    for x, turn in ((-10.87, 20), (19.39, 60)):
        fixing(m, 1.5, (x, 58.44, -17.6), "-z", turn, height=0.35, dome=0.25)


# -- Finder housing --------------------------------------------------------

#: Its outline from the side, as (z, y, radius of the corner), from the foot behind over the roof
#: and the name plate to the foot in front
PROFILE = [(-14.5, 60.5, 0), (-14.5, 82.1, 0), (-14.5, 85.5, 0.8), (3.9, 85.67, 0), (8.8, 85.75, 3.0), (14.5, 85.0, 2.2), (33.25, 74.5, 0.5), (34.5, 67.35, 0.7), (29.6, 65.3, 0.3), (29.6, 59.65, 0)]
ROLL = 0.65  # how round the edges between flank and roof are
OPEN = 9.75  # half the width of the opening for the shoe, which reaches out behind
RING = 32.2  # the plate leaves this much room round the lens


def wide_at(y, z):
    """Half the width of the housing at a height and depth: two slanted planes that flow into each other."""
    upper = 65.47 - 0.638 * y - 0.0239 * z
    ahead, behind = np.maximum(z - 17.0, 0), np.maximum(5.0 - z, 0)
    lower = 23.6 - 0.41 * (y - 61.5) - 0.00425 * ahead**2 - 0.00237 * behind**2
    share = np.clip(0.5 + 0.5 * (lower - upper), 0, 1)
    return lower * (1 - share) + upper * share - share * (1 - share)


def flank(z, y):
    """Points on the right side of the housing, measured from its middle, and their normals."""
    z, y = np.asarray(z, float), np.asarray(y, float)
    e = 0.05
    dy = (wide_at(y + e, z) - wide_at(y - e, z)) / (2 * e)
    dz = (wide_at(y, z + e) - wide_at(y, z - e)) / (2 * e)
    n = np.column_stack([np.ones(len(y)), -dy, -dz])
    return np.column_stack([wide_at(y, z), y, z]), n / np.linalg.norm(n, axis=1, keepdims=True)


def sided(mesh, side):
    """Puts a mesh drawn for the right side, from the middle of the housing, on either side of it."""
    v, n, f = mesh
    turn = np.array([side, 1.0, 1.0])
    return np.asarray(v) * turn + [PX, 0, 0], np.asarray(n) * turn, np.asarray(f) if side > 0 else np.asarray(f)[:, ::-1]


def profile_line(steps):
    """The outline with its corners rounded: points (z, y), their normals and which stretch each belongs to."""
    q = np.array([p[:2] for p in PROFILE], float)
    out, normals, stretch = [], [], []
    for i in range(len(q)):
        ahead = (q[i + 1] - q[i]) / np.linalg.norm(q[i + 1] - q[i]) if i < len(q) - 1 else None
        before = (q[i] - q[i - 1]) / np.linalg.norm(q[i] - q[i - 1]) if i else None
        left = lambda d: np.array([-d[1], d[0]])
        if before is None or ahead is None:
            out.append(q[i]), normals.append(left(ahead if before is None else before)), stretch.append(i)
            continue
        a0, a1 = math.atan2(*left(before)[::-1]), math.atan2(*left(ahead)[::-1])
        turn = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi  # negative round an outer corner
        r = PROFILE[i][2]
        cut = r * math.tan(abs(turn) / 2)
        start = q[i] - before * cut
        centre = start - left(before) * r * (1 if turn < 0 else -1)
        for t in np.linspace(0, 1, steps):
            n = np.array([math.cos(a0 + turn * t), math.sin(a0 + turn * t)])
            out.append(centre + n * r * (1 if turn < 0 else -1)), normals.append(n), stretch.append(i)
    return np.array(out), np.array(normals), np.array(stretch)


def on_flank(shape, reach=2.0, lift=0.0):
    """A flat shape drawn in (z, y), laid on the right side of the housing."""
    v, _, f = flat(shape, reach=reach, print=False)
    p, n = flank(v[:, 0], v[:, 1])
    return _outward(p + n * lift, n, f)


def housing(m):
    """The finder housing, as a skin: a side, a rolled edge, roof and front, and the same mirrored."""
    line, normal, stretch = profile_line(7 if m.hero else 2)
    # More points where the sides are bent, so that the edge follows them
    fine = [(line[0], normal[0], 0)]
    for k in range(1, len(line)):
        parts_ = max(int(np.linalg.norm(line[k] - line[k - 1]) / (1.6 if m.hero else 9)), 1)
        for t in np.linspace(0, 1, parts_ + 1)[1:]:
            fine.append((line[k - 1] * (1 - t) + line[k] * t, normal[k - 1] * (1 - t) + normal[k] * t, stretch[k]))
    line = np.array([q[0] for q in fine])
    ns = np.array([[0, q[1][1], q[1][0]] for q in fine])
    ns /= np.linalg.norm(ns, axis=1, keepdims=True)
    p, nf = flank(line[:, 0], line[:, 1])
    centre = p - ROLL * (nf + ns) / (1 + np.einsum("ij,ij->i", nf, ns))[:, None]
    rows, normals = [], []
    for t in np.linspace(0, 1, 6 if m.hero else 2):
        n = nf * (1 - t) + ns * t
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        rows.append(centre + ROLL * n), normals.append(n)
    count, wide = len(line), len(rows)
    f = np.array([[a, b, b + count, a, b + count, a + count] for r in range(wide - 1) for a, b in ((r * count + k, r * count + k + 1) for k in range(count - 1))]).reshape(-1, 3)
    roll = _outward(np.concatenate(rows), np.concatenate(normals), f)
    # The side itself, cut into small fields that bend together
    inner = sg.Polygon([(q[2], q[1]) for q in rows[0]]).buffer(0.03, join_style=2)  # a little under the rolled edge
    if m.hero:
        levels = [55, *np.arange(60, 66, 1.5), *np.arange(66, 80.1, 1.05), 84, 90]
        columns = [-30, *np.arange(-16, 6, 2.0), 9, 13, *np.arange(17, 29.1, 1.5), 29.6, 50]
    else:
        levels, columns = [55, 63, 67, *np.arange(69.5, 80.1, 3.5), 90], [-30, 0, 5, 20, 25, 29.6, 50]
    strips = [on_flank(part, 9.0 if m.hero else 12) for a, b in zip(levels, levels[1:]) for c, d in zip(columns, columns[1:]) for part in [inner.intersection(sg.box(c, a, d, b))] if part.area > 1e-4]
    # Roof, back and front reach from edge to edge. The plate under the name is cut out for the lens
    last = rows[-1]
    keep = [k for k in range(count - 1) if not (line[k][0] > 29.59 and line[k][1] < 65.31 and line[k + 1][0] < 29.61)]
    v, n, f = [], [], []
    for k in keep:
        ends = np.array([last[k], last[k + 1]])
        shoe_ = line[[k, k + 1]].mean(0)
        shoe_ = shoe_[0] < 3.9 and shoe_[1] > 82.1
        for s0, s1 in ((-1, None), (None, 1)) if shoe_ else ((-1, 1),):
            left = ends[:, 0] * -1 if s0 else np.full(2, OPEN)
            right = ends[:, 0] if s1 else np.full(2, -OPEN)
            for t0, t1 in [(0, 1)] if shoe_ or not m.hero else [(j / 8, (j + 1) / 8) for j in range(8)]:
                x0, x1 = left + (right - left) * t0, left + (right - left) * t1
                q = [(PX + x0[0], *ends[0, 1:]), (PX + x0[1], *ends[1, 1:]), (PX + x1[1], *ends[1, 1:]), (PX + x1[0], *ends[0, 1:])]
                base = 4 * len(f)
                v += q
                n += [ns[k], ns[k + 1], ns[k + 1], ns[k]]
                f.append([(base, base + 1, base + 2), (base, base + 2, base + 3)])
    skins = _outward(np.array(v, float), np.array(n, float), np.array(f).reshape(-1, 3))
    solid = [sided(merge([roll, *strips]), side) for side in (-1, 1)]
    m.mesh(merge([*solid, skins]), "cover")
    name_plate(m, last)
    seams(m)


def name_plate(m, edge):
    """The front of the plate below the name, with its lower edge bent round the lens."""
    side = edge[(edge[:, 1] < 65.35) & (edge[:, 2] > 29.55)]
    order = np.argsort(side[:, 1])
    y = np.linspace(65.25, 60.0, 8)
    x = np.interp(y, side[order, 1], side[order, 0])
    foot = np.interp(59.65, side[order, 1], side[order, 0]) - 0.1
    a0 = math.asin((59.65 - CY) / RING)
    arc = [(CX + RING * math.cos(t), CY + RING * math.sin(t)) for t in np.linspace(a0, math.pi - a0, 40 if m.hero else 12)]
    p = np.array([(PX + foot, 59.65), *arc, (PX - foot, 59.65)])
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    out, round_ = np.column_stack([-d[:, 1], d[:, 0]]), 0.42
    inside = p - out * round_
    face = sg.Polygon([*zip(PX + x, y), *inside, *zip(PX - x[::-1], y[::-1])]).buffer(0)
    m.mesh(place(flat(face, print=False), at=(0, 0, 29.6)), "cover")
    # The rolled lower edge and the wall behind it
    rows = [np.column_stack([p + out * round_ * (math.sin(t) - 1), np.full(len(p), 29.6 - round_ * (1 - math.cos(t)))]) for t in np.linspace(0, math.pi / 2, 5 if m.hero else 2)]
    v, n, f = sheet([*rows, np.column_stack([p, np.full(len(p), 25.0)])], 50)
    m.mesh((v, n, f) if n[:, 2].sum() > 0 else (v, -n, f[:, ::-1]), "cover")
    for x_, turn in ((-13.5, 20), (23.84, 55)):
        fixing(m, 1.6, (x_, 62.4, 29.6), "z", turn, height=0.42, dome=0.4)


def fixing(m, radius, at, axis, turn, **shape):
    """A screw with a cross. The gap round its head and the bottom of the cross are dark."""
    m.mesh(place(screw(radius, cross=True, turn=turn, **shape), at=at, axis=axis), "trim", shade="point")
    if m.hero:
        bar = sg.box(-radius * 0.62, -radius * 0.12, radius * 0.62, radius * 0.12)
        mark = shapely.affinity.rotate(bar.union(shapely.affinity.rotate(bar, 90)), turn, origin=(0, 0))
        m.mesh(place(place(flat(mark), at=(0, 0, shape["height"] * 0.25 + 0.01)), at=at, axis=axis), "dial", shade="point")
        m.mesh(place(place(flat(disc2d(radius + 0.13, inner=radius - 0.1), print=False), at=(0, 0, 0.02)), at=at, axis=axis), "void", shade="point")


def seams(m):
    """Hairlines where the front plate and the cap of the finder meet the rest."""
    if not m.hero:
        return
    plate = sg.LineString([(32.75, 74.22), (26.3, 74.12), (25.72, 73.92), (25.5, 73.4), (25.5, 60.7)]).buffer(0.075, 4)
    cap_ = sg.LineString([(-14.1, 79.9), (2.8, 79.9), (14.2, 84.75)]).buffer(0.07, 4)
    for side in (-1, 1):
        m.mesh(sided(on_flank(plate, 1.5, 0.02), side), "cut", shade="point")
        m.mesh(sided(on_flank(cap_, 1.5, 0.02), side), "cut", shade="point")
    half_ = wide_at(79.9, -14.5) - 0.3
    m.mesh(label(sg.box(-half_, -0.07, half_, 0.07), (PX, 79.9, -14.5), "-z"), "cut", shade="point")
    # Across the roof at its break, and just behind the edge above the name
    slope = (0, 10.5, -18.75)
    for z, zone, wide in ((15.6, "cut", 0.06), (32.55, "cut", 0.07)):
        y = 74.5 + (33.25 - z) * 10.5 / 18.75
        reach = wide_at(y, z) - 0.35
        m.mesh(lay(sg.box(-reach, -wide, reach, wide), (PX, y, z), (1, 0, 0), slope, 0.02), zone, shade="point")


# -- Front -----------------------------------------------------------------

#: The front edge of the mirror box in space: right of the lens from top to bottom, along the bottom,
#: and up on the left. It is flat above and falls back at the two lower corners
BOX = [
    (29.9, 60.85, 26.9), (30.7, 56, 26.8), (31.5, 52, 26.7), (32.2, 48, 26.6), (32.9, 44, 26.5), (33.5, 40, 26.4), (34.0, 36, 26.4), (34.3, 32, 26.5),
    (34.3, 28, 26.6), (34.0, 24, 26.7), (33.5, 20, 26.7), (33.05, 16, 26.4), (32.7, 12, 25.6), (32.2, 9, 24.8), (31.4, 6.2, 23.9), (30.1, 3.9, 23.4),
    (28.2, 2.4, 23.6), (25, 1.75, 24.1), (20, 1.5, 25.3), (15, 1.35, 26.5), (10, 1.15, 27.0), (5, 0.94, 27.1), (0, 1.0, 26.9), (-5, 1.17, 26.25),
    (-10, 1.3, 25.4), (-14, 1.6, 24.5), (-16.6, 2.3, 23.9), (-18.5, 3.6, 23.6), (-19.8, 5.4, 23.5), (-20.8, 8, 23.9), (-21.75, 12, 24.9), (-22.7, 16, 25.9),
    (-23.6, 20, 26.4), (-24.35, 24, 26.6), (-24.85, 28, 26.7), (-24.95, 32, 26.7), (-24.6, 36, 26.7), (-24.0, 40, 26.65), (-23.3, 44, 26.6), (-22.55, 48, 26.6),
    (-21.7, 52, 26.65), (-20.8, 56, 26.8), (-19.6, 60.85, 27.0),
]
FLARE = 0.094  # how much the sides of the box widen for every mm toward the body

#: The plate of the lens release on the right side: height, where its front wall begins at the
#: side of the box, and how far out its front edge stands. It grows thicker toward its lower end
PLATE_AT = 23.0
RELEASE_PLATE = [(55.6, 31.0, 31.5), (54.6, 31.2, 31.8), (53, 31.4, 32.05), (50, 31.65, 32.35), (46, 32.06, 32.7), (42, 32.6, 33.5), (38, 33.1, 34.3), (34, 33.5, 34.7), (30, 33.5, 34.65), (26, 33.25, 34.5), (22, 32.9, 34.3), (18, 32.4, 34.3), (14, 32.0, 34.2), (11.2, 31.7, 34.3)]


def mirror_box(m):
    """The black box behind the lens: a crisp rim with a groove behind it, and a face that falls back at the lower corners."""
    corner_ = np.array(BOX, float)
    # The measured points as one smooth line, finer where it bends
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(corner_, axis=0), axis=1))]
    if m.hero:
        s = np.linspace(0, way[-1], 150)
        edge = np.column_stack([_smooth(way, corner_[:, k], s) for k in range(3)])
    else:
        edge = corner_[[0, 3, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 33, 35, 38, 42]]
    d = np.gradient(edge[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    out = np.column_stack([-d[:, 1], d[:, 0]])
    out[np.einsum("ij,ij->i", out, edge[:, :2] - (CX, CY)) < 0] *= -1
    x, y = edge[:, 0], edge[:, 1]
    # Crisp at the sides, rounder along the bottom
    r = 0.4 + 0.75 * np.clip((8 - y) / 5, 0, 1)
    flare = np.interp(y, [1.2, 7, 60.85], [0.0, FLARE, FLARE])

    def ring(back, inset):
        """The outline a given depth behind the front edge, moved inward."""
        q = edge[:, :2] + out * (flare * np.maximum(back - r, 0) - inset)[:, None]
        return np.column_stack([q, edge[:, 2] - back])

    count = 5 if m.hero else 1
    rows = [ring(r * (1 - math.cos(t)), r * (1 - math.sin(t))) for t in np.linspace(0, math.pi / 2, count + 1)]
    if m.hero:
        sides = np.clip((y - 6) / 4, 0, 1)  # the groove fades out toward the bottom
        rows += [ring(r + b, i * sides) for b, i in ((0.55, 0), (0.62, 0.1), (0.75, 0.32), (1.05, 0.32), (1.2, 0.1), (1.28, 0))]
    for z in (22.0, 14.0):
        q = edge[:, :2] + out * (flare * (edge[:, 2] - r - z))[:, None]
        rows.append(np.column_stack([q, np.full(len(q), z)]))
    # Below, it runs on until it is hidden above the rim of the base plate
    low = np.clip((4 - y) / 2, 0, 1)
    rows.append(np.column_stack([x, y + 1.7 * low, np.full(len(x), 12.6)]))
    m.mesh(_facing(sheet(rows, 40), (CX, CY, 20)), "box")
    # The face runs from the rim to the ring round the mount
    inner = rows[0]
    middle, mount = np.array([CX, CY]), 29.6
    spokes = []
    for t in np.linspace(0, 1, 9 if m.hero else 2):
        d = inner[:, :2] - middle
        r0 = np.linalg.norm(d, axis=1)
        q = middle + d / r0[:, None] * (r0 * (1 - t) + np.minimum(mount, r0 - 0.1) * t)[:, None]
        # Flat round the mount, bent toward the edge
        spokes.append(np.column_stack([q, inner[:, 2] * (1 - t) ** 1.6 + 26.85 * (1 - (1 - t) ** 1.6)]))
    v, n, f = sheet(spokes, 35)
    m.mesh((v, n, f) if n[:, 2].sum() > 0 else (v, -n, f[:, ::-1]), "box")
    # Above, the face runs on behind the plate with the name
    top = np.array([p for p in (*spokes[0][[-1]], *[q[-1] for q in spokes[1:]], *[q[0] for q in spokes[::-1]])])
    behind = sg.Polygon([*top[:, :2], (28, 66), (-18, 66)]).buffer(0)
    behind = behind.difference(sg.Point(CX, CY).buffer(mount - 0.2, 64))
    inside = [(PX + s * (float(wide_at(h, 26.7)) - 0.3), h) for s, hs in ((1, (60.8, 62.5, 64.2, 66)), (-1, (66, 64.2, 62.5, 60.8))) for h in hs]
    behind = behind.intersection(sg.box(-60, 0, 60, 60.9).union(sg.Polygon(inside)))
    behind = behind.union(behind.buffer(1.0).intersection(sg.Polygon(edge[:, :2]).buffer(-0.5)))  # a little under the face
    m.mesh(place(flat(behind, print=False), at=(0, 0, 26.7)), "box")
    m.mesh(place(flat(sg.box(-18.3, 60.7, 28.3, 61), print=False), at=(0, 0, 26.6)), "box")
    # A raised ring round the mount between two grooves, and the steel of the mount itself
    at = (CX, CY, 0)
    m.turn([(30.3, 26.75), (30.0, 26.3), (29.6, 26.3), (29.5, 27.1), (29.2, 27.35), (28.4, 27.4), (28.2, 27.1), (27.4, 27.1)], "box", at=at, bevel=0.1, marks=0.1)
    m.turn([(27.3, 27.0), (27.3, 27.9), (23, 27.9)], "bright", at=at, bevel=0.1, marks=0.5)
    # A small tab above the mount
    tab = face_on(sg.Polygon([(-7.2, 57.8), (-3.9, 57.0), (-1.2, 57.8), (-2.55, 59.4)]).buffer(-0.3).buffer(0.3, 4), 24.5, 28.0)
    m.add(soft(tab, [e for e in tab.edges() if e.center().Z > 27.9], 0.2), "box")
    # The bottom has a rib in the middle with a bevelled end
    rib = hull([(x_, y_, z) for x_ in (2.6, 7.1) for y_, z in ((-0.45, 23.6), (1.45, 24.6), (1.45, 13.5), (-0.45, 13.5))])
    m.add(soft(rib, [e for e in rib.edges() if e.center().Y < 0], 0.3), "box")
    ledges(m)
    box_flanks(m)


def _smooth(x, y, at):
    """A smooth line through given points that never swings past them."""
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    same = d[:-1] * d[1:] > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        inside = np.where(same, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    m = np.r_[d[0], inside, d[-1]]
    k = np.clip(np.searchsorted(x, at) - 1, 0, len(h) - 1)
    t = (at - x[k]) / h[k]
    return y[k] * (1 + 2 * t) * (1 - t) ** 2 + h[k] * m[k] * t * (1 - t) ** 2 + y[k + 1] * t * t * (3 - 2 * t) + h[k] * m[k + 1] * t * t * (t - 1)


def _facing(mesh, middle):
    """The mesh turned so that it looks away from a point."""
    v, n, f = mesh
    return (v, n, f) if np.einsum("ij,ij->", n, v - middle) > 0 else (v, -n, f[:, ::-1])


def ledges(m):
    """On top the box ends beside the housing in two flat black ledges, let into the silver cover behind."""
    for side in (1, -1):
        e = np.array(BOX[0] if side > 0 else BOX[-1])
        near = 27.7 if side > 0 else -17.4  # where the flank of the housing stands
        shape = [(near, 26.5), (e[0] - side * 0.1, e[2] - 0.1), (e[0] + side * 1.05, 15.6), (e[0] + side * 0.7, 14.6), (e[0] - side * 0.4, 14.2), (near, 14.2)]
        shape = sg.Polygon(shape).buffer(-0.2).buffer(0.2, 5)
        m.mesh(_ledge(slab(shape, 0.9, edge=0.3, steps=3 if m.hero else 1)), "box")


def _ledge(mesh):
    """Laid on the box: it rises a little from the front edge to the cover."""
    v, n, f = place(mesh, at=(0, 60.0, 0), matrix=UP)
    v = np.array(v)
    v[:, 1] += np.interp(v[:, 2], [14.5, 27], [0.75, 0.0])
    return v, n, f


def box_flanks(m):
    """What sits on the sides of the box: the lens release on its plate, and the lettering of the exposure lock."""
    y_, inner_, outer_ = np.array(RELEASE_PLATE[::-1]).T
    fine = m.hero
    # Upright sections: up the front edge, over a round corner, and back along the top
    ys = np.linspace(11.6, 53.9, 40 if fine else 7)
    stations = [(y, PLATE_AT, 1.0) for y in ys] + [(53.9 + 1.8 * math.sin(t), PLATE_AT - 1.8 * (1 - math.cos(t)), 1.0) for t in np.linspace(0.2, math.pi / 2, 7 if fine else 2)]
    stations += [(55.7, z, 1.0) for z in np.linspace(PLATE_AT - 3, 14.4, 5 if fine else 2)]
    foot = [(11.2 + 0.4, PLATE_AT, 1.0), (11.25, PLATE_AT - 0.35, 1.0), (11.15, PLATE_AT - 1.2, 1.0), (11.1, 18.0, 1.0), (11.1, 14.4, 1.0)]
    line = np.array(foot[::-1] + stations)
    line = line[np.r_[True, np.linalg.norm(np.diff(line, axis=0), axis=1) > 1e-6]]
    d = np.gradient(line[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    inward = np.column_stack([d[:, 1], -d[:, 0]])  # toward the middle of the plate
    centre = np.array([33.0, 18.0])
    if np.einsum("ij,ij->", inward, centre - line[:, :2]) < 0:
        inward = -inward
    low = lambda y, z: np.interp(y, y_, inner_) + FLARE * (PLATE_AT - z)
    high = lambda y, z: np.maximum(np.interp(y, y_, outer_), low(y, PLATE_AT) + 0.3) + FLARE * (PLATE_AT - z)
    rows = []
    round_ = 0.35
    for share, inset in ((-0.3, 0.0), (0.0, 0.0), (1.0, 0.0), *([(None, t) for t in np.linspace(0, math.pi / 2, 5)] if fine else [(1.0, 0.01)]), (1.0, 3.2)):
        if share is None:
            push, drop = round_ * (1 - math.cos(inset)), round_ * (1 - math.sin(inset))
        else:
            push, drop = inset, round_ if share == 1.0 and inset == 0 else 0.0
        q = line[:, :2] + inward * push
        base, top_ = low(line[:, 0], line[:, 1]), high(q[:, 0], q[:, 1])
        x = top_ - drop if share is None or share == 1.0 else base + (top_ - round_ - base) * share
        rows.append(np.column_stack([x, q]))
    v, n, f = sheet(rows, 40)
    m.mesh((v, n, f) if n[:, 0].sum() > 0 else (v, -n, f[:, ::-1]), "box")
    # The middle of the plate, from the last row back to the body
    ring_ = rows[-1][:, [2, 1]]
    v, _, f = flat(sg.Polygon([(14.3, 11.1 + 3.2), *ring_, (14.3, 55.7 - 3.2)]).buffer(0.02), reach=4.0 if fine else 14, print=False)
    x = high(v[:, 1], v[:, 0])
    m.mesh(_outward(np.column_stack([x, v[:, 1], v[:, 0]]), np.tile([1.0, 0, FLARE], (len(v), 1)) / math.hypot(1, FLARE), f), "box")
    m.turn([(3.0, 0.02), (2.5, 0.02)], "void", at=(32.32, 51.25, 21.9), axis="x", bevel=0, segments=32)
    m.turn([(2.55, 0), (2.55, 0.5), (2.75, 0.62), (2.85, 0.75), (2.85, 1.45), (2.74, 1.62), (2.55, 1.7)], "bright", at=(32.32, 51.25, 21.9), axis="x", bevel=0.08, marks=0, shade="point")
    m.turn([(2.58, 1.68), (2.2, 1.8), (1.6, 1.92), (0.8, 2.0), (0, 2.02)], "trim", at=(32.32, 51.25, 21.9), axis="x", bevel=0.02, marks=0, shade="point")
    m.turn([(2.75, 0), (2.75, 0.65), (2.5, 0.85), (2.05, 0.85), (1.9, 0.45)], "bright", at=(35.35, 37.6, 20.7), axis="x", bevel=0.1, marks=0.2, shade="point")
    m.turn([(1.95, 0.55), (1.7, 0.3), (1.2, 0.12), (0.6, 0.04), (0, 0.02)], "trim", at=(35.35, 37.6, 20.7), axis="x", bevel=0, marks=0, segments=32, shade="point")
    if not m.hero:
        return
    # Reads toward the lens, upright
    left_edge = np.array([q for q in BOX if q[0] < -15 and q[1] > 30])
    left = lambda y, z: np.interp(y, left_edge[:, 1], left_edge[:, 0]) - FLARE * (26.3 - z)
    for text, y, tip in (("S.T.", 56.0, 1), ("AEL", 53.7, -1)):
        word = lettering(text, 1.75, "Barlow-Medium", stretch=0.72, bold=0.05)
        mark = sg.Polygon([(-0.85, -0.7 * tip), (0.85, -0.7 * tip), (0, 0.8 * tip)])
        for shape, z in ((mark, 20.6), (word, 22.9)):
            lean_ = (left(y + 1, z) - left(y - 1, z)) / 2
            m.mesh(lay(shape, (left(y, z), y, z), (FLARE, 0, 1), (lean_, 1, 0), 0.05), "inkwhite", shade="point")


def self_timer(m):
    """The block beside the lens with the slide of the self timer and the window of its lamp. It leans with the front."""
    first = len(m.parts)
    part = hull([(x, y, z) for x, z in ((-38.5, 14.4), (-37.2, 17.5), (-21.5, 17.5), (-21.5, 14.4)) for y in (34.35, 49)] + [(x, y, z) for x, y, z in ((-37.2, 50.3, 17.5), (-21.5, 50.3, 17.5), (-38.3, 52.55, 14.95), (-21.5, 52.55, 14.95))])
    part = soft(part, [e for e in part.edges() if e.center().Z > 17.4 or (e.center().X < -37 and e.center().Z > 15 and e.length > 3)], 0.3)
    slot = block(-35.85, -25.6, 46.0, 54, 15.0, 20)
    window = face_on(sg.box(-35.1, 38.3, -26.4, 41.7).buffer(-0.3).buffer(0.3, 4), 17.05, 20)
    lip = hull([(x, y, z) for x in (-36.1, -24.9) for y, z in ((46.1, 16.95), (45.1, 17.8), (46.1, 17.8))])
    m.add(part - slot - window - lip, "body")
    m.add(block(-35.95, -25.5, 45.9, 52.0, 14.2, 15.05), "void")
    # The slide: a smooth slope above, four level ridges below
    slide = [(52.35, 14.6), (50.9, 17.25)]
    for k in range(4):
        y = 50.6 - 0.62 * k
        slide += [(y, 17.6), (y - 0.3, 17.6), (y - 0.42, 17.22), (y - 0.55, 17.22)]
    slide += [(48.1, 17.0), (48.1, 14.6)]
    across = Plane(origin=(-35.6, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    m.add(extrude(solid2d(sg.Polygon([(z, y) for y, z in slide]), across), amount=9.8, dir=(1, 0, 0)), "plastic")
    m.mesh(label(sg.box(-35.15, 38.25, -26.35, 41.75), (0, 0, 17.1)), "lamp")
    lean(m, first)


def strap_lug(m, side):
    """A chrome plate on the slanted corner with a broad loop on it."""
    out, along = np.array([side * 0.676, 0, 0.737]), np.array([side * 0.737, 0, -0.676])
    up = np.array([0, 1.0, 0])
    hole = np.array([side * 64.75 + 0.5, 48.5, 14.55])
    foot = hole - out * 2.55
    plate = sg.box(-2.8, -2.9, 2.8, 2.9)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        plate = plate.difference(sg.Polygon([(a * 2.9, b * 1.6), (a * 2.9, b * 3), (a * 1.6, b * 3)]))
    m.mesh(place(slab(plate, 0.75, edge=0.2), at=foot, matrix=np.column_stack([along * side, up, out])), "bright", shade="point")
    # Drawn in the plane of the loop: outward and up
    loop = sg.Point(2.55, 0).buffer(2.9, 20).union(sg.box(0.3, -2.4, 2.55, 2.4)).difference(sg.box(-3, -5, 0.3, 5))
    if m.hero:
        loop = loop.difference(sg.Point(2.65, 0).buffer(1.25, 14))
    v, n, f = slab(shapely.segmentize(loop, 1.2), 1.25, edge=0.45, steps=4 if m.hero else 1)
    half_ = merge([(v, n, f), place((v, n, f), matrix=np.diag([1.0, 1.0, -1.0]))])
    m.mesh(place(half_, at=foot, matrix=np.column_stack([out, up, np.cross(out, up)])), "bright", shade="point")


# -- Top, right of the finder ----------------------------------------------

REWIND = (48.75, 0.1)


def right_deck(m):
    """A step on the deck runs from the housing into the foot of the rewind knob and carries the main switch."""
    top = [(20, 12.75), (47.5, 12.42), (48.9, 8), (37.0, -13.4), (34.0, -14.5), (20, -14.5)]
    low = [(20, 13.75), (50.4, 13.05), (52, 8), (37.3, -13.9), (34.3, -14.9), (20, -14.9)]
    part = hull([(x, 67.5, z) for x, z in top] + [(x, 64.6, z) for x, z in low])
    part = soft(part, [e for e in part.edges() if e.center().Y > 64.8 and e.center().Z > 5], 0.3)
    m.add(part, "cover")
    # The tray of the switch: a low rim, and beside the housing a wall that leans against it
    rim = sg.box(22, -13.4, 34.4, 12.05).buffer(-0.5).buffer(0.5, 5)
    tray = plan(rim, 67.3, 68.95)
    wall = hull([(x, y, 12.6 if y < 70 else 10.9) for x, y in ((22, 67.3), (22, 71.35), (24.72, 71.35), (25.05, 71.15), (26.6, 68.9), (26.9, 67.3))] + [(x, y, -13.0) for x, y in ((22, 67.3), (22, 71.7), (24.2, 71.7), (24.6, 71.45), (26.6, 68.9), (26.9, 67.3))])
    if m.hero:
        tray = soft(tray, edges_at(tray, 68.95), 0.22)
        wall = soft(wall, [e for e in wall.edges() if e.center().Z > 10.5 and e.center().Y > 68 and e.length > 0.5], 0.2)
    hollow = block(27.6, 33.6, 68.2, 75, -11.1, 10.6)
    m.add(tray - hollow, "cover")
    m.add(wall - hollow, "cover")
    m.mesh(place(flat(sg.box(27.5, -11.2, 33.7, 10.7), print=False), at=(0, 68.32, 0), matrix=UP), "dial", shade="point")
    # The switch: a hollow slope in front, ribs across the rest
    side = [(-10.7, 68.2), (-10.0, 70.4), (3.7, 70.4), (7.7, 69.4), (7.8, 68.2)]
    line = [(-10.8, 68.2), (-10.7, 69.4), (-10.0, 70.55), (-9.6, 70.7)]
    for k in range(14 if m.hero else 0):
        z = -9.3 + 0.92 * k
        line += [(z, 70.35), (z + 0.25, 70.35), (z + 0.35, 70.75), (z + 0.8, 70.75)]
    line += [(3.7, 70.75), (4.3, 70.55), (4.9, 70.2), (5.7, 69.8), (6.7, 69.55), (7.5, 69.5), (7.75, 69.35), (7.8, 68.2)]
    across = Plane(origin=(28.1, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    m.add(extrude(solid2d(sg.Polygon(line if m.hero else side), across), amount=5.0, dir=(1, 0, 0)), "plastic")
    m.mesh(on_deck(engraved("OFF", 1.35, 0.32, width=1.0, spacing=0.3), 30.6, 9.55, 68.33), "inkwhite", shade="point")
    # The button for the film speeds, on a boss that runs into the foot of the rewind knob
    x, z = 38.95, -11.4
    boss = sg.MultiPoint([*sg.Point(x, z).buffer(2.72, 14 if m.hero else 4).exterior.coords, (40.6, -7.6), (47.5, -12.6), (45.5, -13.6)]).convex_hull
    m.mesh(place(slab(boss, 3.2, edge=0.22), at=(0, 64.6, 0), matrix=UP), "cover")
    m.turn([(1.92, 67.5), (1.86, 69.8), (1.55, 70.1), (0, 70.15)], "box", at=(x, 0, z), axis="y", bevel=0.2, marks=0.1)


def rewind(m):
    """The rewind knob with the film speed ring under it and its crank folded away."""
    x, z = REWIND
    at = (x, 0, z)
    m.turn([(13.1, 64.6), (12.7, 65.8), (12.32, 67.35), (12.12, 68.5), (11.95, 68.72), (11.2, 68.76)], "cover", at=at, axis="y", bevel=0.1, marks=0.2)
    m.turn([(11.6, 68.6), (11.55, 69.4), (10, 69.4)], "void", at=at, axis="y", bevel=0)
    m.turn([(11.4, 69.28), (12.15, 69.3), (12.2, 70.5), (11.6, 70.62)], "trim", at=at, axis="y", bevel=0.14, marks=0.3)
    # The black ring: one row of pits between flat ridges, and one upright bar that shows the speed
    wall = [(11.9, 70.65), (11.9, 72.3), (11.75, 72.6), (11.45, 72.9), (11.1, 73.05), (10.1, 73.2), (9.9, 72.9), (9.85, 72.3)]
    if m.hero:
        m.turn([(11.5, 70.5), *wall[:1], (11.9, 71.35)], "plastic", at=at, axis="y", bevel=0.06, marks=0.1)
        m.mesh(place(pits(wall, 71.35, 72.93), at=at, axis="y"), "plastic", shade="point")
        m.turn([(np.interp(72.93, [72.9, 73.05], [11.45, 11.1]), 72.93), *wall[4:]], "plastic", at=at, axis="y", bevel=0.06, marks=0.1)
        a = math.radians(50)
        out = np.array([math.cos(a), 0, math.sin(a)])
        side = np.cross([0, 1.0, 0], out)
        bar = slab(sg.box(-0.33, 0, 0.33, 1.95).buffer(-0.1).buffer(0.1, 3), 0.7, edge=0.1)
        m.mesh(place(bar, at=np.array([x, 70.75, z]) + out * 11.27, matrix=np.column_stack([side, [0, 1.0, 0], out])), "plastic", shade="point")
    else:
        m.turn(wall, "plastic", at=at, axis="y", bevel=0)
    m.turn([(9.9, 72.4), (9.3, 72.4)], "void", at=at, axis="y", bevel=0)
    cone(m)
    crank(m)
    # The film speed in its window behind, with the index below it
    def round_drum(shape, lift):
        """Lays a shape on the drum. Its x runs to the right for someone behind the camera, its y is the height."""
        v, _, f = flat(shape.segmentize(0.7), print=False)
        r = 12.97 - 0.2417 * (v[:, 1] - 65) + lift
        a = math.radians(-90) - v[:, 0] / 12.3
        out = np.column_stack([np.cos(a), np.full(len(a), 0.2), np.sin(a)])
        return _outward(np.column_stack([x + r * np.cos(a), v[:, 1], z + r * np.sin(a)]), out / np.linalg.norm(out, axis=1, keepdims=True), f)

    strips = [sg.box(u, 66.25, u + 0.76, 68.6) for u in np.arange(-4.6, 6.0, 0.76)]
    m.mesh(merge([round_drum(q, 0.02) for q in strips]), "film", shade="point")
    if m.hero:
        frame = sg.box(-4.72, 66.12, 6.08, 68.73).difference(sg.box(-4.58, 66.27, 5.94, 68.58))
        m.mesh(round_drum(frame, 0.05), "bright", shade="point")
        text = lettering("100", 1.2, "Barlow-Medium", stretch=0.92, align="center", bold=0.05)
        m.mesh(round_drum(shapely.affinity.translate(text, 1.07, 67.45), 0.045), "inkwhite", shade="point")
        text = lettering("200", 1.2, "Barlow-Medium", stretch=0.92, align="center", bold=0.05)
        m.mesh(round_drum(shapely.affinity.translate(text, 6.1, 67.45).intersection(sg.box(0, 60, 5.9, 70)), 0.045), "inkwhite", shade="point")
        for u in (-1.88, -0.55, 2.8, 4.45):
            m.mesh(round_drum(sg.Point(u, 67.6).buffer(0.17, 8), 0.045), "inkwhite", shade="point")
        m.mesh(round_drum(sg.Polygon([(-0.45, 66.05), (0.33, 66.05), (0.23, 65.0), (-0.35, 65.0)]), 0.03), "dial", shade="point")


def pits(wall, low, high, count=48, deep=0.8):
    """A knurled band as a skin round Z: one row of hollows shaped like lenses, which pinch the band where two of them meet."""
    r_, h_ = np.array([q for q in wall if q[1] <= high + 0.2]).T
    out = lambda h: np.interp(h, h_, r_)
    middle, tall = (low + high) / 2, (high - low) / 2 * 0.9
    u = np.array([-1, -0.86, -0.6, -0.3, 0, 0.3, 0.6, 0.86, 1])
    round_ = np.sqrt(np.clip(1 - u**2, 0, 1))
    reach = 0.05 + (tall - 0.05) * round_**1.3
    sink = 0.12 + (deep - 0.12) * round_
    grid = []  # for every column its points from low to high, as (angle, radius, height)
    for k in range(count):
        for a, h, d in zip((k + u[:-1] / 2) * 2 * math.pi / count, reach[:-1], sink[:-1]):
            levels = [(low, 0), (middle - h, 0), (middle - 0.16 * h, d), (middle + 0.16 * h, d), (middle + h, 0), (high, 0)]
            grid.append([((out(y) - s) * math.cos(a), (out(y) - s) * math.sin(a), y) for y, s in levels])
    p = np.array(grid)
    q = np.roll(p, -1, 0)
    quads = np.stack([p[:, :-1], q[:, :-1], q[:, 1:], p[:, 1:]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], 24)


CRANK = 17  # the way the crank points, in degrees from the side toward the front
CONE = [(9.4, 73.4), (7.15, 76.18)]  # foot and shoulder of the silver cone in the middle


def crank_axes():
    a = math.radians(CRANK)
    across, up = np.array([math.cos(a), 0, math.sin(a)]), np.array([0, 1.0, 0])
    return np.column_stack([across, up, np.cross(across, up)])


def cone(m):
    """The silver cone, cut open on one side for the grip of the crank."""
    x, z = REWIND
    (r0, h0), (r1, h1) = CONE
    if not m.hero:
        m.turn([(9.4, 72.2), *CONE, (0, h1)], "trim", at=(x, 0, z), axis="y", bevel=0, marks=0.45)
        return
    body = revolve_y([(9.4, 72.2), (r0, h0), (r1, h1), (0, h1), (0, 72.2)])
    body = soft(body, [e for e in body.edges() if abs(e.center().Y - h1) < 0.01 and e.length > 20], 0.5)
    notch = face_on(sg.box(5.75, 72.8, 12, 78), -2.45, 2.45)
    trough = face_on(sg.Polygon([(-12, h1 - 0.55), (-12, 78), (9, 78), (9, h1 - 0.55)]), -2.22, 2.22)
    m.add(Pos(x, 0, z) * (Rot(0, -CRANK, 0) * (body - notch - trough)), "trim", fine=1.0)
    m.mesh(place(slab(sg.box(5.6, -2.5, 9.6, 2.5), 0.2, edge=0.05), at=(x, 72.75, z), matrix=crank_axes() @ np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])), "void", shade="point")
    for shape in (place(flat(sg.box(-2.5, 72.8, 2.5, h1 - 0.1), print=False), matrix=np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), at=(5.78, 0, 0)),):
        m.mesh(place(shape, at=(x, 0, z), matrix=crank_axes()), "void", shade="point")


def revolve_y(profile):
    """A solid turned about the upright axis from an (r, y) outline."""
    return revolve(solid2d(sg.Polygon(profile), Plane.XY), axis=Axis.Y)


def crank(m):
    """The black crank let into the cone. It wraps over the shoulder at its hinge, and its free end rises as a wedge."""
    x, z = REWIND
    side = [(-9.1, 73.9), (-8.95, 74.2), (-7.6, 75.95), (-7.2, 76.35), (-6.7, 76.55)]
    if m.hero:
        for u in (-4.85, -3.5):
            side += [(u - 0.2, 76.55), (u - 0.2, 76.2), (u + 0.2, 76.2), (u + 0.2, 76.55)]
    side += [(4.2, 76.55), (6.0, 76.9), (7.4, 77.28), (7.9, 77.32), (8.25, 77.12), (8.2, 76.8), (7.6, 76.35), (7.0, 76.2), (5.6, 76.15), (5.5, 75.7), (-6.2, 75.7), (-7.4, 74.6), (-8.0, 73.7)]
    part = extrude(solid2d(sg.Polygon(side), Plane(origin=(0, 0, -2.15))), amount=4.3, dir=(0, 0, 1))
    if m.hero:
        # Rounded at both ends, with an oval hollow for the thumb
        shape = sg.box(-9.3, -2.15, 8.35, 2.15).buffer(-1.0).buffer(1.0, 8)
        part &= plan(shape, 70, 80)
        part -= Pos(5.65, 76.83 + 4.15, 0) * Rot(0, 0, 14) * Sphere(4.5)
        part = soft(part, [e for e in part.edges() if e.center().Y > 76.6 and e.length > 2], 0.2)
    m.add(Pos(x, 0, z) * (Rot(0, -CRANK, 0) * part), "plastic")
    # Under the free end the grip lies in the cut: ribbed, leaning with the cone, with a pin on top
    if m.hero:
        axes = crank_axes()
        lean_ = np.array([7.9 - 8.8, 75.4 - 72.7, 0])
        lean_ /= np.linalg.norm(lean_)
        side_ = np.array([0, 0, 1.0])
        turn = axes @ np.column_stack([np.cross(lean_, side_), side_, lean_])
        turn = turn if np.linalg.det(turn) > 0 else axes @ np.column_stack([-np.cross(lean_, side_), side_, lean_])
        foot = np.array([x, 0, z]) + axes @ np.array([8.8, 72.7, 0])
        barrel_ = lathe([(1.3, 0), (1.2, 1.4), (0.98, 2.8), (0.8, 2.9)], teeth=(16, 0.2, 0, 2.8, "v"), bevel=0.05)
        m.mesh(place(barrel_, at=foot, matrix=turn), "plastic", shade="point")
        m.mesh(place(lathe([(0.8, 2.8), (0.8, 3.4), (0, 3.45)], bevel=0.08, segments=20), at=foot, matrix=turn), "film", shade="point")


# -- Top, winding side -----------------------------------------------------

RELEASE = (-35.7, 7.1)
LEVER = (-49.0, -0.85)
UPPER = 72.3  # height of the raised deck round the release

#: Windows in the deck: the frame counter beside the lever, and the slot that shows the film moving
FRAMES = sg.Polygon([(-48, 2.2), (-59.45, 2.2), (-59.75, 1.2), (-59.9, -0.6), (-59.75, -2.4), (-59.45, -3.4), (-48, -3.4)]).buffer(-0.3).buffer(0.3, 4)
SIGNAL = shapely.affinity.translate(slot2d(5.3, 1.8, 0.9), -54.25, 9.4)

#: The raised deck round the release in (x, z), from the gap beside the lever along the front
RAISED = [(-41.8, 11.2), (-39.9, 12.8), (-37.9, 13.8), (-35.7, 14.15), (-33.5, 13.8), (-31.6, 12.85), (-30.1, 11.4), (-29.2, 9.9), (-28.6, 9.0), (-27.7, 8.6)]
#: The silver plate of the wind lever, its black pad, and where that is ribbed
PLATE = [(-44.5, 10.7), (-50.5, 8.0), (-53.7, 5.3), (-55.7, 2.9), (-56.85, 0.5), (-57.05, -1.1), (-56.55, -3.1), (-55.4, -4.9), (-53.9, -6.15), (-52.8, -6.65), (-45.8, -7.75), (-37.55, -8.98)]
PAD = [(-45.3, 9.5), (-45.9, 9.3), (-52.7, 4.6), (-55.0, 1.9), (-55.65, -0.6), (-55.5, -2.5), (-54.6, -4.5), (-53.3, -5.85), (-52.3, -6.1), (-39.0, -8.1), (-38.5, -7.7), (-38.8, -6.3), (-44.3, 8.9)]
RIBBED = [(-40.6, -5.1), (-50.7, -3.6), (-52.8, 2.8), (-45.9, 7.4)]


def rounded_through(points, first, last, steps=5):
    """Points of an outline with the stretch between two of them drawn as a smooth line."""
    middle = curve(points[first : last + 1], (last - first) * (steps if _hero() else 1) + 1)
    return [*points[:first], *map(tuple, middle), *points[last + 1 :]]


def wind_side(m):
    platform(m)
    raised_deck(m)
    release(m)
    lever(m)
    counter(m)


def platform(m):
    """A silver step on the deck under the wheel of the speeds: slanted beside the lever, round below the release, then level to the housing."""
    x, z = RELEASE
    shape = sg.MultiPoint([(-47.56, 9.57), (-39.87, 13.93), *sg.Point(x, z).buffer(8.05, 64 if m.hero else 8).exterior.coords, (-47.56, -2)]).convex_hull
    shape = shape.union(sg.box(-36, -4, -12, 7))
    m.mesh(place(slab(shape, 2.75, edge=0.2), at=(0, 64.75, 0), matrix=UP), "cover")
    step = hull([(a, b, c) for a in (-33, -12) for b, c in ((64.0, 13.35), (67.5, 12.6), (64.0, 0), (67.5, 0))])
    m.add(soft(step, [e for e in step.edges() if e.center().Y > 67.4 and e.center().Z > 12], 0.25), "cover")


#: The window of the speeds, and the opening in its black pane behind which the number shows
SPEED = sg.box(-27.2, -3.85, -15.8, 1.15).buffer(-0.2).buffer(0.2, 3)
GATE = sg.box(-22.1, -2.55, -16.6, 0.1).buffer(-0.4).buffer(0.4, 4)


def raised_deck(m):
    x, z = RELEASE
    line = [(-44.1, 10.4), *RAISED, (-12, 8.45), (-12, -11.2), (-25.5, -11.2), (-32.6, -10.3), (-36.8, -9.62)]
    shape = sg.Polygon(rounded_through(line, 1, 10)).buffer(0)
    high = 2.05
    top = shape.difference(sg.Point(x, z).buffer(5.9, 40))
    v, n, f = place(slab(top.difference(SPEED.buffer(0.1)) if m.hero else top, high, edge=0.28, steps=3), at=(0, UPPER - high, 0), matrix=UP)
    # The wall round the release leans in toward the top
    d = v[:, [0, 2]] - (x, z)
    r = np.linalg.norm(d, axis=1)
    push = 0.33 * np.clip((UPPER - 0.2 - v[:, 1]) / 1.8, 0, 1) * np.clip((r - 6.2) / 0.5, 0, 1) * np.clip((9 - r) / 1.5, 0, 1)
    v = np.array(v)
    v[:, [0, 2]] += d / np.maximum(r, 1e-6)[:, None] * push[:, None]
    m.mesh((v, n, f), "cover")
    under = shape.difference(sg.Point(x, z).buffer(8.0, 40))
    m.mesh(place(place(flat(under, print=False), matrix=np.diag([1.0, 1.0, -1.0])), at=(0, UPPER - high, 0), matrix=UP), "cover", shade="point")
    # What carries it
    m.add(block(-26.5, -12, 64.6, 71.0, -10.6, 8.3), "cover")
    m.add(block(-36.2, -26, 64.6, 71.0, -9.5, -3.0), "cover")
    # The plate with the window
    label_ = sg.box(-28.3, -6.6, -14.75, 7.0).buffer(-0.4).buffer(0.4, 4)
    m.mesh(place(slab(label_.difference(SPEED), 0.4, edge=0.2), at=(0, UPPER - 0.02, 0), matrix=UP), "cover")
    pane = UPPER - 0.02
    lies = lambda shape_, y: place(flat(shape_, print=False), at=(0, y, 0), matrix=UP)
    if not m.hero:
        m.mesh(lies(SPEED.buffer(0.05), pane + 0.12), "dial", shade="point")
        return
    m.mesh(lies(SPEED.buffer(0.08).difference(GATE), pane), "dial", shade="point")
    m.mesh(on_deck(sg.box(-2.2, -0.22, 2.2, 0.22), -25.0, -1.25, pane + 0.01), "glow", shade="point")
    ring = np.array(GATE.exterior.coords)[:-1]
    level = lambda y: np.column_stack([ring[:, 0], np.full(len(ring), y), ring[:, 1]])
    v, n, f = walls([level(pane), level(pane - 1.1)])
    if np.einsum("ij,ij->", n[:, [0, 2]], v[:, [0, 2]] - ring.mean(0)) > 0:
        n, f = -n, f[:, ::-1]  # it is seen from inside
    m.mesh((v, n, f), "film", shade="point")
    m.mesh(lies(GATE.buffer(0.03), pane - 1.1), "film", shade="point")
    m.mesh(on_deck(sized(engraved("500", 1.55, 0.27, width=0.85, spacing=0.26), 3.2, 1.55), -18.45, -1.3, pane - 1.09), "inkwhite", shade="point")


def release(m):
    """The black wheel of the speeds and the release above it: a dish, a ring, a black disc and its contact."""
    x, z = RELEASE
    at = (x, 0, z)
    m.turn([(7.3, 67.62), (7.95, 67.7), (8.05, 69.95), (7.5, 70.15), (5, 70.2)], "plastic", at=at, axis="y", teeth=(48, 0.5, 67.6, 70.1, "flat"), bevel=0.05)
    m.turn([(6.2, 72.0), (6.2, 72.4), (6.0, 72.52), (4.75, 72.05), (4.55, 71.6)], "bright", at=at, axis="y", bevel=0.08, marks=0.4, shade="point")
    m.turn([(4.6, 71.75), (4.2, 71.75)], "void", at=at, axis="y", bevel=0)
    m.turn([(4.4, 71.6), (4.4, 72.3), (4.2, 72.7), (3.6, 73.1), (3.3, 73.16)], "bright", at=at, axis="y", bevel=0.1, marks=0.3, shade="point")
    m.turn([(3.3, 73.12), (3.15, 73.17), (1.5, 73.2), (1.15, 73.15)], "box", at=at, axis="y", bevel=0.04, marks=0)
    m.turn([(1.15, 73.05), (1.12, 73.24), (1.0, 73.3), (0, 73.32)], "bright", at=at, axis="y", bevel=0.04, marks=0.3, shade="point")


def tilted(mesh):
    """The lever falls away from the release. Its parts are drawn level and lowered, each in proportion to its height."""
    v, n, f = (np.array(q) for q in mesh)
    fall = 0.117 * np.maximum(-(v[:, 0] + 44.4) * 0.9455 - (v[:, 2] - 10.7) * 0.327, 0)
    share = np.clip((v[:, 1] - 69.4) / (72.15 - 69.4), 0, None)
    n[:, 0] -= 0.1106 * share * n[:, 1]
    n[:, 2] -= 0.0383 * share * n[:, 1]
    v[:, 1] -= fall * share
    return v, n / np.linalg.norm(n, axis=1, keepdims=True), f


def lever(m):
    x, z = LEVER
    at = (x, 0, z)
    m.turn([(7.6, 65.2), (7.5, 65.95), (7.0, 66.0)], "trim", at=at, axis="y", bevel=0.12, marks=0.3)
    m.turn([(7.34, 65.8), (7.34, 69.5), (5, 69.5)], "plastic", at=at, axis="y", bevel=0.1, marks=0.1)
    plate = sg.Polygon(rounded_through(PLATE, 1, 9, 4)).buffer(-0.25).buffer(0.25, 5)
    m.mesh(tilted(place(slab(plate, 2.75, edge=0.5, steps=4), at=(0, 69.4, 0), matrix=UP)), "trim")
    under = place(flat(plate, print=False), matrix=np.diag([1.0, 1.0, -1.0]))
    m.mesh(place(under, at=(0, 69.4, 0), matrix=UP), "trim", shade="point")
    # In front it reaches down to the step beside the wheel
    foot = plan(sg.Polygon([(-47.5, 9.3), (-44.62, 10.58), (-43.6, 8.2), (-46.7, 6.8)]), 67.62, 69.6)
    m.add(foot, "trim")
    # The black pad with fine ribs, level with the rim. The ribs run along the gap beside the release
    pad = sg.Polygon(rounded_through(PAD, 2, 8, 4)).buffer(0)
    m.mesh(tilted(place(slab(pad, 0.5, edge=0.1), at=(0, 72.15 - 0.42, 0), matrix=UP)), "pad")
    if m.hero:
        area = sg.Polygon(RIBBED)
        d = np.array([-37.2 + 44.3, -9.4 - 10.7])
        d /= np.linalg.norm(d)
        across, middle = np.array([d[1], -d[0]]), np.array([-47.5, 0.8])
        ribs_ = [sg.LineString([middle + across * k * 0.6 - d * 20, middle + across * k * 0.6 + d * 20]).buffer(0.2).intersection(area) for k in range(-16, 17)]
        ribs_ = [r for r in ribs_ if not r.is_empty and r.area > 0.8]
        m.mesh(tilted(place(merge([slab(r, 0.2, edge=0.09, steps=1) for r in ribs_]), at=(0, 72.21, 0), matrix=UP)), "pad", shade="point")
    lever_tip(m)


#: The outline of the lever's plastic end from above, from its right end in front round to behind
TIP = [(-51.1, -9.6), (-49.4, -8.3), (-36.0, -10.7), (-19.9, -13.85), (-19.95, -19.6), (-36.0, -17.65), (-47.2, -15.75), (-51.1, -12.0)]


def lever_tip(m):
    """The plastic end of the wind lever: a block with a slope behind for the thumb, a hollow at its end and a lip."""
    top = lambda x: 73.0 + 0.03 * (x + 21.3)
    upright = lambda q, *xs: [e for e in q.edges() if abs(e.start_point().Y - e.end_point().Y) > 1 and min(abs(e.center().X - x) for x in xs) < 0.3]

    def block_(low, high, wider=0.0):
        """The outline as a solid with round corners, wide ones at the free end."""
        shape = sg.Polygon(TIP).buffer(wider, join_style=2) if wider else sg.Polygon(TIP)
        q = hull([(x, y, z) for x, z in list(shape.exterior.coords)[:-1] for y in (low, high(x) if callable(high) else high)])
        q = soft(q, upright(q, -19.9), 2.1 if m.hero else 1.5)
        return soft(q, upright(q, -51.1, -49.4, -47.2), 1.3) if m.hero else q

    part = block_(66.4, top)
    # Towards the hinge its upper edge falls off
    falls = lambda x, z: 72.6 + 0.208 * (x + 36) + 0.6 * (z + 16.8)
    part -= hull([(x, falls(x, z) + h, z) for x in (-54, -30) for z in (-24, -5) for h in (0, 9)])
    slope = lambda x, y: -34.476 - 0.1786 * x + 0.1549 * y
    face = [(-20.6, 74.0), (-47.6, 74.0), (-47.5, 71.6), (-47.0, 70.5), (-46.3, 69.7), (-45.3, 69.2), (-44.2, 69.05), (-29.0, 69.05)]
    part -= hull([(x, y, slope(x, y) - deep) for x, y in face for deep in (0, 9)])
    part = soft(part, [e for e in part.edges() if min(e.start_point().Y, e.end_point().Y) > 70.6], 0.28)
    if m.hero:
        slot = sg.Polygon([(-43.4, 68.9), (-45.0, 69.15), (-46.5, 69.05), (-46.5, 68.1), (-44.6, 68.4)])
        part -= face_on(slot, -24, -14.2)
        # The lip is a hair wider than the block
        lip = block_(66.35, 68.35, 0.08)
        part += soft(lip, edges_at(lip, 68.35) + edges_at(lip, 66.35), 0.2)
    m.add(part, "tip")
    # The arm that carries it, below the plate
    x, z = LEVER
    disc = sg.Point(x, z).buffer(7.2, 32 if m.hero else 6)
    arm = sg.MultiPoint([*disc.exterior.coords, (-55.5, -4.3), (-50.5, -10.8), (-47.0, -12.4), (-40.0, -11.3), (-41.5, -7.0)]).convex_hull
    m.mesh(place(slab(arm, 2.9, edge=0.15), at=(0, 66.3, 0), matrix=UP), "plastic")


def counter(m):
    """What shows in the two windows of the deck."""
    y = DECK - 0.1
    m.mesh(place(flat(FRAMES.buffer(0.1), print=False), at=(0, y, 0), matrix=UP), "dial", shade="point")
    m.mesh(place(flat(FRAMES.buffer(-0.16), reach=1.2 if m.hero else None, print=False), at=(0, y + 0.02, 0), matrix=UP), "smoke", shade="point")
    m.mesh(place(flat(SIGNAL.buffer(0.1), print=False), at=(0, DECK - 0.35, 0), matrix=UP), "dial", shade="point")
    if not m.hero:
        return
    # Behind the smoky pane: the shade of the lever's hub, two red marks and the pale index
    inside = FRAMES.buffer(-0.2)
    shown = lambda shape, zone: m.mesh(place(flat(shape.intersection(inside), print=False), at=(0, y + 0.03, 0), matrix=UP), zone, shade="point")
    shown(sg.Polygon([(-58.2, 2.3), (-56.5, -3.5), (-48, -3.5), (-48, 2.3)]), "dial")
    shown(sg.box(-59.0, 0.15, -58.3, 1.6).buffer(-0.2).buffer(0.2, 4), "glow")
    shown(sg.box(-60, -0.4, -59.35, 0.8).buffer(-0.15).buffer(0.15, 4), "glow")
    shown(sg.Polygon([(-58.75, -1.0), (-58.3, -0.75), (-57.6, -2.3), (-58.05, -2.45)]), "film")


# -- Accessory shoe --------------------------------------------------------


def shoe(m):
    """The hot shoe sunk into the roof: a black bar in front, silver rails and floor, a black insert with the contacts."""
    bar = hull([(PX + s * x, y, z) for s in (-1, 1) for x, y, z in ((9.15, 85.5, 9.1), (8.8, 86.55, 8.2), (10.3, 85.5, 3.7), (10.0, 86.65, 3.7))])
    m.add(soft(bar, [e for e in bar.edges() if e.center().Y > 85.9], 0.3), "box")
    m.add(block(PX - 9.75, PX + 9.75, 81.5, 82.9, -14.3, 4.2), "void")
    m.add(block(PX - 9.75, PX + 9.75, 82.2, 85.7, 3.75, 4.6), "box")
    for s in (-1, 1):
        x0, x1 = sorted((PX + s * 9.7, PX + s * 9.9))
        m.add(block(x0, x1, 81.5, 85.4, -14.3, 4.2), "void")
    key = sg.Point(PX, -4.9).buffer(3.9, 40).union(sg.box(PX - 3.3, -13.9, PX + 3.3, -4.9))
    floor_ = sg.box(PX - 9.3, -13.9, PX + 9.3, 3.8)
    m.mesh(place(slab(floor_.difference(key), 0.6, edge=0.1), at=(0, 82.8, 0), matrix=UP), "shoe")
    m.mesh(place(slab(key.buffer(-0.1), 0.62, edge=0.12), at=(0, 82.75, 0), matrix=UP), "box")
    m.turn([(2.35, 0), (2.35, 0.12), (0, 0.16)], "bright", at=(PX, 83.37, -4.9), axis="y", bevel=0.05, marks=0.5)
    m.turn([(0.85, 0), (0.85, 0.14), (0, 0.18)], "bright", at=(PX + 1.75, 83.37, -9.8), axis="y", bevel=0.05, marks=0.4)
    # Behind, the floor is folded down
    tab = block(PX - 9.2, PX + 9.2, 82.0, 83.4, -14.75, -13.8) - block(PX - 3.3, PX + 3.3, 80, 90, -20, -13)
    m.add(soft(tab, [e for e in tab.edges() if e.center().Z < -14.7 and e.center().Y > 83.3], 0.5), "shoe")
    for s in (-1, 1):
        rail = sg.Polygon([(9.35, 82.9), (9.6, 83.3), (9.6, 86.2), (9.3, 86.55), (6.25, 86.55), (6.25, 85.85), (8.8, 85.85), (8.8, 82.9)])
        rail = shapely.affinity.translate(shapely.affinity.scale(rail, s, 1, origin=(0, 0)), PX)
        part = face_on(rail, -11.8, 3.8)
        m.add(soft(part, [e for e in part.edges() if e.center().Y > 85.9 and e.length > 10], 0.25), "shoe")
        # A blade that holds what is pushed in, bent inward toward the back
        blade = [(PX + s * (u + w), y_, z) for w in (0, 0.18) for u, y_, z in ((5.95, 83.3, 3.7), (5.95, 84.75, 3.7), (5.75, 83.3, -5.0), (5.75, 84.6, -5.0), (5.35, 83.3, -10.6), (5.35, 83.5, -10.6))]
        m.add(hull(blade), "shoe")
    m.mesh(on_deck(sized(engraved("2417360", 1.15, 0.16, width=1.0, spacing=0.35), 7.6, 1.15), PX, 1.9, 83.41), "cut", shade="point")


# -- Back ------------------------------------------------------------------

HINGE = (-65.45, -1.8)


def door_line():
    """The back seen from above: from the hinge round both rear corners to the open end."""
    steps = (7, 9) if _hero() else (3, 4)

    def rear(side):
        *_, c, d = half("cover", side, 0.12)
        return [(side * x, z, False) for q, n in ((c, steps[0]), (d, steps[1])) for x, z in bend(q, n)]

    left, right = rear(-1), rear(1)
    end = PLANS["cover"]["right"][1]
    close = [(end + 0.12, SEAM - 1.9, False), (end - 0.2, SEAM - 1.5, False), (end - 0.9, SEAM - 1.3, False)]
    start = [(-64.3, HINGE_SEAM - 1.2, False), (-64.72, HINGE_SEAM - 2.0, False), (-64.8, -4.5, False)]
    middle = [(x, left[-1][1], False) for x in (-30, -10, 10, 30)]
    return [(-56.0, HINGE_SEAM - 1.2, True), *start, *left, *middle, *right[::-1], *close, (56.0, SEAM - 1.3, True)]


def back_door(m):
    """The back: covering between two rounded glossy rails, wrapped round the open end, and its hinge."""
    line = door_line()
    m.mesh(bead(line, lambda x, z: 51.35, lambda x, z: 55.55, below=0.5, above=1.0, proud=0.15), "door")
    m.mesh(bead(line, lambda x, z: 4.4, lambda x, z: 8.45, below=0.6, above=0.8, proud=0.15), "door")
    behind = max(z for x, z, _ in line if -20 < x < 20 and z < -10)
    cut = [q for q in line if not (-17 < q[0] < 26 and q[1] < -10)]
    first = next(i for i, q in enumerate(cut) if q[0] >= 26 and q[1] < -10)
    cut[first:first] = [(-17.0, behind, False), (-16.98, behind, False), (25.98, behind, False), (26.0, behind, False)]
    m.mesh(bead(cut, lambda x, z: 39.5 if -16.99 < x < 25.99 and z < -10 else 8.3, lambda x, z: 51.5, below=0.2, above=0.2, proud=-0.12), "skin")
    low = [(-17.0, -14.0, True), (-17.0, behind, False), (26.0, behind, False), (26.0, -14.0, True)]
    m.mesh(bead(low, lambda x, z: 8.3, lambda x, z: 10.0, below=0.2, above=0.2, proud=-0.12), "skin")
    # The smooth edge of the door at the open end
    end = PLANS["cover"]["right"][1]
    bar = block(end - 2.5, end + 0.2, 4.3, 55.2, -1.6, SEAM - 0.15)
    m.add(soft(bar, [e for e in bar.edges() if e.center().X > end], 0.6), "door")
    # The hinge: a black rod with a silver collar on top, held by a hook of the cover that is cut off aslant
    x, z = HINGE
    m.turn([(1.88, 0), (1.88, 47.6), (0, 47.6)], "door", at=(x, 5.7, z), axis="y", bevel=0.1, marks=0.1, segments=36)
    for y, high in ((4.3, 1.5), (53.3, 0.9)):
        m.turn([(1.92, 0), (1.92, high), (0, high)], "bright", at=(x, y, z), axis="y", bevel=0.12, marks=0.2, segments=36, shade="point")
    m.turn([(1.5, 54.1), (1.5, 54.9)], "void", at=(x, 0, z), axis="y", bevel=0, segments=24)
    hook = Pos(x, 58.1, z) * (Rot(90, 0, 0) * Cylinder(2.1, 6.6))
    aslant = Plane(origin=(-65.9, 59.7, z), x_dir=(0, 0, 1), z_dir=(-1, 1, 0))
    hook -= aslant * (Pos(0, 0, 5) * Box(20, 20, 10))
    m.add(soft(hook, [e for e in hook.edges() if e.center().Y > 55.5 and e.center().X < -65.2 or e.center().Y < 55], 0.2), "cover")
    round_ = lambda y, r, cx, cz=z: [(cx + r * math.cos(t), y, cz + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 37 if m.hero else 13)[:-1]]
    m.mesh(walls([round_(0.3, 0.4, -63.6), round_(0.9, 1.4, -64.2), round_(1.9, 1.95, -65.2), round_(4.1, 1.95, x), round_(4.3, 1.7, x)], 60), "base", shade="point")


def eyepiece(m):
    """A black frame on a neck, with the window sunk into it, on a plate inside the bright lip of the cover."""
    x0, x1, y0, y1 = -5.65, 14.45, 55.9, 70.45
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    # The lip of the cover
    lip = sg.box(-8.6, 55.6, 17.6, 72.3).buffer(-2.0).buffer(2.0, 10)
    inside = sg.box(-7.75, 54.0, 16.75, 71.35).buffer(-1.4).buffer(1.4, 8)
    part = face_on(lip, -17.55, -13.0)
    part = soft(part, [e for e in part.edges() if e.center().Z < -17.5 and e.center().Y > 58], 0.6)
    hollow = block(-3.4, 13.0, 57.0, 68.3, -30, -16.4)
    m.add(part - face_on(inside, -20, -17.0) - hollow, "cover")
    foot = face_on(inside.intersection(sg.box(-20, 55.6, 30, 80)).buffer(-0.1), -17.75, -16.9)
    m.add(foot - hollow, "plastic")
    m.add(face_on(sg.box(x0 + 1.6, y0 + 1.2, x1 - 1.6, y1 - 1.6), -19.2, -17.6) - hollow, "void")
    ring = face_on(sg.box(x0, y0, x1, y1).buffer(-1.5).buffer(1.5, 8), -20.3, -19.0)
    mouth = hull(corners(-4.25, 57.65, 12.6, 68.75, 1.0, -20.31) + corners(-3.3, 58.25, 12.75, 68.05, 0.6, -18.0))
    ring = soft(ring, [e for e in ring.edges() if e.center().Z < -20.2], 0.5) - mouth
    ring = soft(ring, [e for e in ring.edges() if e.center().Z < -20.25 and -4.6 < e.center().X < 13 and 57.3 < e.center().Y < 69], 0.18)
    m.add(ring, "plastic")
    # Sloping walls, a second frame inside and the glass
    m.mesh(place(well(16.2, 9.9, 1.9), at=(4.8, 63.15, -18.0), axis="-z"), "plastic")
    m.mesh(place(slab(sg.box(-8.1, -4.95, 8.1, 4.95).difference(sg.box(-7.2, -4.2, 7.2, 4.2).buffer(-0.4).buffer(0.4, 4)), 0.4, edge=0.15), at=(4.8, 63.15, -16.9), axis="-z"), "plastic", shade="point")
    m.mesh(place(flat(sg.box(-7.3, -4.3, 7.3, 4.3), print=False), at=(4.8, 63.15, -16.6), axis="-z"), "eye")


#: The film speeds printed on the back: degrees DIN, then ASA
SPEEDS = [(12, 12), (15, 25), (18, 50), (21, 100), (24, 200), (27, 400), (30, 800), (33, 1600), (36, 3200), (39, 6400)]


def corners(x0, y0, x1, y1, radius, z):
    """The corner points of a rounded rectangle at a depth, for a hull."""
    return [(x, y, z) for x, y in sg.box(x0, y0, x1, y1).buffer(-radius).buffer(radius, 5 if _hero() else 1).exterior.coords[:-1]]


def memo_holder(m):
    """The frame on the back that takes the end of a film box, with a table of film speeds in it."""
    ring = hull(corners(-19.6, 8.4, 28.0, 41.5, 1.7, -15.0) + corners(-19.6, 8.4, 28.0, 41.5, 1.7, -18.0) + corners(-17.0, 11.3, 25.7, 40.7, 0.4, -19.3))
    ring = soft(ring, [e for e in ring.edges() if e.center().Z < -19.2 and e.length > 5], 0.12)
    mouth = hull(corners(-12.2, 13.6, 20.5, 38.3, 2.3, -19.35) + corners(-11.45, 14.35, 19.75, 37.55, 1.7, -18.95))
    hole = sg.box(-11.45, 14.35, 19.75, 37.55).buffer(-1.7).buffer(1.7, 6)
    m.add(ring - mouth - face_on(hole, -19.1, -16.6), "memo")
    m.mesh(place(flat(hole.buffer(0.05), print=False), at=(0, 0, -17.05), matrix=np.diag([1.0, 1.0, -1.0])), "memo")
    if not m.hero:
        return
    at = lambda shape: m.mesh(label(shape.buffer(0.05, 2).simplify(0.012), (0, 0, -17.06), "-z"), "inkwhite", shade="point")

    def line(text, height, y, left=None, right=None, wide=None):
        """Type with its left or right end at a place. Seen from behind, x runs to the left."""
        shape = lettering(text, height, "Barlow-Medium", stretch=0.86)
        x0, _, x1, _ = shape.bounds
        if wide:
            shape = shapely.affinity.scale(shape, wide / (x1 - x0), 1, origin=(x0, 0))
            x1 = x0 + wide
        at(shapely.affinity.translate(shape, -left - x0 if right is None else -right - x1, y + height / 2))

    dot = lambda x, y, r: at(sg.Point(-x, y).buffer(r, 8))
    at(shapely.affinity.translate(sg.box(-0.09, 19.8, 0.09, 35.3), -5.035, 0))
    line("ISO", 2.0, 33.3, left=12.9, wide=3.8)
    line("(DIN", 1.5, 30.8, left=16.5, wide=4.1)
    line("ASA)", 1.5, 30.8, right=5.85, wide=4.0)
    dot(11.2, 31.5, 0.17)
    for i, (degrees, number) in enumerate(SPEEDS):
        first = i < 4
        x, y = (15.1, 28.0 - 2.7 * i) if first else (2.6, 33.2 - 2.68 * (i - 4))
        line(str(degrees), 1.5, y, left=x, wide=1.75)
        at(shapely.affinity.translate(sg.Point(0, 0).buffer(0.3, 10).difference(sg.Point(0, 0).buffer(0.19, 8)), 2.2 - x, y + 1.27))
        line(str(number), 1.5, y, right=7.35 if first else -6.2, wide=0.92 * len(str(number)))
        column = 11.36 if first else -1.36
        dot(column, y + 1.0, 0.19)
        for k in (1, 2) if i not in (3, 9) else (1,) * first:
            dot(column, y + 1.0 - 0.9 * k, 0.1)
    dot(-1.36, 35.1, 0.1)
    text = lettering("MINOLTA CAMERA CO., LTD.", 1.45, "Barlow-Medium")
    x0, _, x1, _ = text.bounds
    text = shapely.affinity.translate(shapely.affinity.scale(text, 22.75 / (x1 - x0), 1, origin=(x0, 0)), -16.17 - x0, 17.35 + 0.725)
    m.mesh(label(text.buffer(0.045, 2).simplify(0.012), (0, 0, -17.06), "-z"), "inkmakerback", shade="point")


# -- Lettering -------------------------------------------------------------

#: The letters of the maker, traced from the front view on the slope of the plate, in mm
MAKER = [
    [(-9.06, 0.05), (-8.33, 0.05), (-8.33, 4.2), (-6.47, 0.05), (-5.69, 0.05), (-4.0, 4.2), (-4.0, 0.05), (-3.28, 0.05), (-3.28, 5.0), (-4.58, 5.0), (-6.06, 1.18), (-7.72, 5.0), (-9.06, 5.0)],
    [(-2.39, 0.05), (-1.67, 0.05), (-1.67, 5.0), (-2.39, 5.0)],
    [(-0.75, 0.05), (-0.03, 0.05), (-0.03, 4.2), (2.5, 0.05), (3.67, 0.05), (3.67, 5.0), (2.89, 5.0), (2.89, 1.04), (0.44, 5.0), (-0.75, 5.0)],
    [(10.67, 0.05), (13.67, 0.05), (13.67, 0.68), (11.44, 0.68), (11.44, 5.0), (10.67, 5.0)],
    [(12.3, 4.4), (14.0, 4.4), (14.0, 0.05), (14.83, 0.05), (14.83, 4.4), (16.4, 4.4), (16.4, 5.0), (12.3, 5.0)],
]
MODEL = [
    [(-51.5, 59.25), (-49.33, 59.25), (-48.93, 58.0), (-47.6, 59.25), (-46.1, 59.25), (-46.35, 58.33), (-47.2, 58.33), (-48.7, 57.13), (-48.18, 55.83), (-46.68, 55.83), (-46.93, 54.9), (-49.38, 54.9), (-49.85, 56.3), (-51.38, 54.9), (-52.95, 54.9), (-52.75, 55.83), (-51.75, 55.83), (-50.13, 57.18), (-50.6, 58.35), (-51.75, 58.35)],
    [(-45.58, 57.2), (-44.15, 57.2), (-44.4, 56.25), (-45.83, 56.25)],
    [(-42.95, 57.9), (-42.75, 58.38), (-42.05, 58.75), (-39.75, 58.75), (-39.25, 58.38), (-39.18, 58.0), (-39.45, 57.13), (-39.93, 56.8), (-39.7, 56.5), (-39.95, 55.38), (-40.5, 54.9), (-43.0, 54.9), (-43.55, 55.25), (-43.58, 55.88), (-42.63, 55.88), (-42.45, 55.6), (-41.13, 55.6), (-40.85, 55.88), (-40.83, 56.5), (-42.45, 56.58), (-42.25, 57.25), (-40.7, 57.25), (-40.45, 57.55), (-40.4, 58.05), (-42.0, 58.05), (-42.1, 57.9)],
    [(-38.38, 58.75), (-34.68, 58.75), (-34.88, 57.88), (-36.25, 56.63), (-37.05, 54.9), (-38.2, 54.9), (-37.75, 56.38), (-36.38, 58.05), (-38.55, 58.05)],
    [(-33.5, 58.75), (-30.75, 58.75), (-30.3, 58.13), (-31.13, 55.38), (-31.63, 54.9), (-34.13, 54.9), (-34.6, 55.38), (-34.0, 58.13)],
    [(-32.95, 58.03), (-31.3, 58.03), (-31.95, 55.55), (-33.6, 55.55)],
]


def names(m):
    word = [sg.Polygon(q) for q in MAKER]
    # The A, and the globe with its five lines of light
    word.append(sg.Polygon([(15.25, 0.05), (16.08, 0.05), (17.03, 2.43), (18.9, 2.43), (19.83, 0.05), (20.67, 0.05), (18.3, 5.0), (17.3, 5.0)]).difference(sg.Polygon([(17.28, 3.1), (18.65, 3.1), (17.93, 4.45)])))
    globe = shapely.affinity.scale(sg.Point(7.11, 2.54).buffer(1, 40), 2.985, 2.82)
    gaps = [(3.46, 3.71), (2.77, 2.99), (2.13, 2.29), (1.43, 1.63)]
    middle = [(3.32, 3.72), (2.72, 3.07), (2.04, 2.4), (1.42, 1.74)]
    for (y0, y1), (c0, c1) in zip(gaps, middle):
        bow = lambda a, b: [(7.11 + 3.1 * u, b + (a - b) * u * u) for u in np.linspace(-1, 1, 15)]
        globe = globe.difference(sg.Polygon(bow(y0, c0) + bow(y1, c1)[::-1]))
    word.append(globe)
    word = shapely.ops.unary_union(word)
    m.mesh(lay(word, (0, 68.6, 34.28), (1, 0, 0), (0, 0.985, -0.172)), "inkmaker", shade="point")
    if m.hero:
        # The letters are pressed in: their upper and left edges lie in the shade
        shade = word.difference(shapely.affinity.translate(word, 0.13, -0.13))
        m.mesh(lay(shade, (0, 68.6, 34.28), (1, 0, 0), (0, 0.985, -0.172), 0.03), "inkmodel", shade="point")
    model = shapely.ops.unary_union([sg.LinearRing(line_).buffer(0.155, join_style=2) for line_ in MODEL])
    # The wall it is painted on leans back a little
    m.mesh(lay(shapely.affinity.translate(model, 0, -57), (0, 57, PLANS["cover"]["front"]), (1, 0, 0), (0, 1, -DRAFT)), "inkmodel", shade="point")


# -- Underneath ------------------------------------------------------------

#: The hollow with the rewind button, the floor of it, and the contacts for the winder, in (x, z)
REWIND_HOLLOW = sg.box(-41.6, -11.92, -34.0, -4.85).buffer(-2.1).buffer(2.1, 8).union(sg.Point(-34.15, -8.39).buffer(3.54, 32))
REWIND_FLOOR = sg.box(-39.3, -11.1, -34.0, -5.7).buffer(-1.2).buffer(1.2, 8).union(sg.Point(-34.15, -8.39).buffer(2.7, 32))
CONTACTS = shapely.affinity.translate(slot2d(12.15, 4.2, 2.1), 53.97, 7.9)

#: Fine steps in the plate round everything that sits in it
STEPS = [
    ([(19.45 + 9.85 * math.cos(t), 0.25 + 9.85 * math.sin(t)) for t in np.linspace(-1.95, 2.25, 25)] + [(11.6, 5.75), (4.0, 5.2), (1.2, 4.9), (-0.25, 2.5), (-0.45, -0.6), (0.9, -3.8), (3.55, -6.6), (6.6, -9.2), (9.4, -10.3), (12.15, -10.35)], True),
    ([(-28.5, -7.9), (-29.3, -11.0), (-31.3, -12.75), (-34.75, -13.3), (-40.45, -13.05), (-41.7, -12.4), (-42.75, -8.8), (-42.35, -4.7), (-41.3, -2.75), (-37.0, -2.6), (-33.0, -2.75), (-30.7, -4.2), (-28.95, -6.0)], True),
    ([(0.55 + 2.75 * math.cos(t), -10.1 + 2.75 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]], True),
    ([(-49.8 + 5.9 * math.cos(t), -2.0 + 5.9 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 41)[:-1]], True),
    ([(3.4, 12.4), (3.1, 8.0), (2.05, 6.9), (-0.95, 7.0), (-2.15, 8.3), (-2.45, 10.7), (-3.0, 12.2)], False),
    ([(-54.0, -13.4), (-56.65, -13.0), (-57.8, -11.25), (-58.2, -7.9), (-58.6, -4.5), (-59.1, -1.15), (-60.25, 0.4), (-62.5, 0.8), (-63.2, 2.2)], False),
    ([(47.1, 4.0), (46.45, 9.1), (45.5, 11.1), (44.1, 12.2)], False),
]


def bowl(outline, floor, low, high, steps):
    """A hollow pressed into the plate: rounded at the rim, with a flat floor."""
    middle = floor.centroid
    count = 64 if _hero() else 20
    away = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, count + 1)[:-1]]
    reach = lambda shape: np.array([middle.distance(sg.LineString([middle, (middle.x + 40 * c, middle.y + 40 * s)]).intersection(shape.exterior)) for c, s in away])
    outer, inner = reach(outline), reach(floor)
    rings = []
    for t in np.linspace(0, 1, steps + 1):
        r = outer * (1 - t) + inner * t
        y = low + (high - low) * t * t * (3 - 2 * t)
        rings.append([(middle.x + c * k, y, middle.y + s * k) for (c, s), k in zip(away, r)])
    v, n, f = walls(rings, 60)
    return merge([_outward(v, -n, f), cap(rings[-1], -1)])


#: Drawn (x, y) becomes (x, z), facing down
FACING_DOWN = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])


def lay_under(shape, y):
    """A flat shape drawn in (x, z), facing down."""
    v, _, f = flat(shape, print=False)
    return _outward(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), np.tile([0.0, -1.0, 0], (len(v), 1)), f)


def ridge(line, y, half=0.09, high=0.03):
    """A hair of a ridge along a line of points (x, z) on a face that looks down, y high. It stands for a step pressed into sheet."""
    p = np.array(line, float)
    d = np.gradient(p, axis=0)
    if np.allclose(p[0], p[-1]):
        d[0] = d[-1] = p[1] - p[-2]
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    side = np.column_stack([-d[:, 1], d[:, 0]]) * half
    lift = lambda q, h: np.column_stack([q[:, 0], np.full(len(q), y - h), q[:, 1]])
    top, quads = lift(p, high), []
    for foot in (lift(p + side, 0.002), lift(p - side, 0.002)):
        quads.append(np.stack([foot[:-1], foot[1:], top[1:], top[:-1]], 1))
    quads = np.concatenate(quads)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal *= -np.sign(normal[:, 1:2])
    return _soften(quads, normal / np.linalg.norm(normal, axis=1, keepdims=True), 25)


def underside(m):
    # Tripod thread
    at = (4.6, 0, 0.1)
    m.turn([(3.72, 0.0), (3.62, 0.12), (3.35, 0.1), (3.1, -0.35)], "bright", at=at, axis="-y", bevel=0.05, marks=0.4)
    thread = [(3.1, -0.35)]
    for i in range(6 if m.hero else 0):
        thread += [(3.3, -0.85 - i * 0.95), (2.85, -1.3 - i * 0.95)]
    m.turn([*thread, (2.85, -6.4)], "trim", at=at, axis="-y", bevel=0, segments=40, shade="point")
    m.turn([(2.9, -6.3), (0, -6.3)], "void", at=at, axis="-y", bevel=0, segments=24)
    # The cover of the batteries, of a warmer metal than the plate, with its coin slot
    at = (19.45, 0, 0.25)
    m.turn([(8.5, 0.02), (8.0, 0.02)], "void", at=at, axis="-y", bevel=0)
    if not m.hero:
        m.turn([(8.1, -0.3), (8.1, 0.4), (0, 0.4)], "battery", at=at, axis="-y", bevel=0)
        return
    m.turn([(8.15, -0.3), (8.15, 0.32), (8.0, 0.45), (7.9, 0.45)], "battery", at=at, axis="-y", bevel=0.06, marks=0.5)
    m.mesh(ridge([(at[0] + 7.25 * math.cos(t), at[2] + 7.25 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 65)], -0.45), "battery", shade="point")
    coin = math.radians(24)
    turned = lambda x, z: (at[0] + x * math.cos(coin) + z * math.sin(coin), at[2] - x * math.sin(coin) + z * math.cos(coin))
    along = np.linspace(-1, 1, 25)
    rim = lambda side: [turned(5.4 * u, side * 0.8 * (1 - u * u)) for u in along]
    m.mesh(lay_under(sg.Point(at[0], at[2]).buffer(7.92, 64).difference(sg.Polygon(rim(1) + rim(-1)[::-1])), -0.45), "battery")
    deep = [(x, 0.75 * (1 - u * u) - 0.45, z) for u, (x, z) in ((u, turned(5.4 * u, 0.12 * (1 - u * u))) for u in along)]
    for side in (-1, 1):
        edge = [(x, -0.45, z) for x, z in rim(side)]
        quads = np.array([(p, q, s_, r) for p, q, r, s_ in zip(edge, edge[1:], deep, deep[1:])])
        normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
        size = np.linalg.norm(normal, axis=1)
        good = size > 1e-9
        normal = normal[good] / size[good][:, None]
        m.mesh(_soften(quads[good], normal * -np.sign(normal[:, 1:2]), 40), "battery", shade="point")
    # Gold contact, drain, motor coupling
    m.turn([(1.7, 0.02), (1.65, 0.08), (0.95, 0.08)], "box", at=(9.5, 0, -6.9), axis="-y", bevel=0, segments=32, shade="point")
    m.turn([(0.95, 0.0), (0.9, 0.18), (0, 0.22)], "gold", at=(9.5, 0, -6.9), axis="-y", bevel=0.05, segments=28, shade="point")
    m.turn([(1.75, 0.01), (1.2, -0.55)], "bright", at=(-61.25, 0, -6.8), axis="-y", bevel=0, segments=28, shade="point")
    m.turn([(1.2, -0.5), (1.15, -2.5), (0, -2.5)], "void", at=(-61.25, 0, -6.8), axis="-y", bevel=0, segments=28)
    m.mesh(place(slab(sg.box(-0.33, -0.5, 0.33, 0.5), 0.3, edge=0.1), at=(-58.65, 0.05, -6.5), matrix=FACING_DOWN), "box", shade="point")
    hub = (-49.8, 0, -2.0)
    m.turn([(4.52, 0.02), (4.4, 0.0), (4.4, -1.2)], "trim", at=hub, axis="-y", bevel=0.03, segments=48, shade="point")
    m.turn([(4.45, -1.2), (0, -1.2)], "void", at=hub, axis="-y", bevel=0, segments=32)
    ring = sg.Point(0, 0).buffer(4.15, 48).difference(sg.Point(0, 0).buffer(2.5, 32))
    for a in (45, 225):
        ring = ring.difference(shapely.affinity.rotate(sg.box(1.9, -0.92, 5, 0.92), a, origin=(0, 0)))
    m.mesh(place(slab(ring, 1.0, edge=0.14), at=(hub[0], 1.05, hub[2]), matrix=FACING_DOWN), "trim", shade="point")
    m.turn([(2.3, -1.2), (2.3, -0.12), (2.1, 0.05), (1.5, 0.05), (1.4, -0.1), (1.0, -0.1), (0.9, 0.02), (0.4, 0.02), (0.3, -0.08), (0, -0.08)], "trim", at=hub, axis="-y", bevel=0.05, segments=36, shade="point")
    # Rewind button in its hollow
    m.mesh(bowl(REWIND_HOLLOW, REWIND_FLOOR, 0.0, 1.25, 7), "base", shade="point")
    m.turn([(1.62, -1.23), (1.2, -1.23)], "void", at=(-34.15, 0, -8.6), axis="-y", bevel=0, segments=32, shade="point")
    m.turn([(1.3, -1.25), (1.3, 0.02), (1.12, 0.2), (0, 0.24)], "trim", at=(-34.15, 0, -8.6), axis="-y", bevel=0.1, segments=32, shade="point")
    # Contacts for the winder
    m.mesh(lay_under(CONTACTS.buffer(0.1), 0.45), "box", shade="point")
    for x in (50.2, 52.8, 55.4):
        m.turn([(1.0, -0.45), (1.0, -0.2), (0.85, -0.1), (0, -0.08)], "gold", at=(x, 0, 8.0), axis="-y", bevel=0, segments=28, shade="point")
    m.turn([(1.0, -0.42), (0, -0.42)], "void", at=(58.1, 0, 8.0), axis="-y", bevel=0, segments=24)
    for x, z, turn in ((-61.5, -2.1, 12), (0.45, 9.0, 40), (0.55, -10.1, 25), (61.5, 4.7, 60)):
        fixing(m, 1.5, (x, 0.02, z), "-y", turn, height=0.25, dome=0.12)
    for points, closed in STEPS:
        line = sg.Polygon(points).buffer(-1.0).buffer(2.0, 10).buffer(-1.0, 10).exterior.coords if closed else curve(points, 5 * len(points))
        m.mesh(ridge(line, 0.0), "base", shade="point")
    m.mesh(place(slab(engraved("JAPAN", 1.5, 0.22, width=0.95, spacing=0.35, align="center"), 0.1, edge=0.08), at=(-14.75, 0.02, 0.2), matrix=FACING_DOWN), "base", shade="point")


# -- Lens ------------------------------------------------------------------


def swept(profile, a0, a1, smooth=35):
    """A length of ring: an (r, z) profile, from its rear to its front end, carried from one angle to another, its ends closed."""
    count = max(int(abs(a1 - a0) / (3.0 if _hero() else 12)), 1) + 1
    turn = np.radians(np.linspace(a0, a1, count))
    rows = [[(r * math.cos(t), r * math.sin(t), z) for t in turn] for r, z in profile]
    v, n, f = sheet(rows, smooth)
    middle = (np.array([p[0] for p in profile]).min() - 0.5) * v[:, :2] / np.linalg.norm(v[:, :2], axis=1, keepdims=True)
    if np.einsum("ij,ij->", n[:, :2], v[:, :2] - middle) < 0:
        n, f = -n, f[:, ::-1]
    out = [(v, n, f)]
    for t, s in ((turn[0], -1), (turn[-1], 1)):
        q, _, g = flat(sg.Polygon(profile).buffer(0), print=False)
        normal = s * np.array([-math.sin(t), math.cos(t), 0]) * (1 if a1 > a0 else -1)
        out.append(_outward(np.column_stack([q[:, 0] * math.cos(t), q[:, 0] * math.sin(t), q[:, 1]]), np.tile(normal, (len(q), 1)), g))
    return merge(out)


def lens(m):
    at = (CX, CY, 0)
    barrel(m, at)
    stop_ring(m, at)
    scales(m, at)
    front_of_lens(m, at)


RIDGES = [-72.97 + 4.865 * k for k in range(-27, 21)]  # where the ribs of the aperture ring stand


def barrel(m, at):
    m.turn([(28.3, 27.6), (28.3, 59.0)], "void", at=at, bevel=0, segments=72)
    m.turn([(28.6, 27.7), (29.6, 27.9), (29.6, 30.4)], "ring", at=at, bevel=0.1, marks=0.1)
    m.turn([(29.4, 30.45), (30.1, 30.6), (30.4, 31.0), (30.4, 33.5), (30.2, 33.6)], "barrel", at=at, bevel=0.12, marks=0.1)
    # The ring with the depth of field leaves room for the lock of the aperture ring
    ring = [(28.8, 39.15), (29.75, 39.15), (29.9, 39.3), (29.9, 43.85), (29.7, 44.1), (28.8, 44.1)]
    m.mesh(place(swept(ring, 151.7, 480.4), at=at), "barrel", turned=(np.array(at, float), np.array([0, 0, 1.0]), 0.1))
    m.turn([(29.0, 44.0), (29.0, 44.8)], "void", at=at, bevel=0, segments=72)
    m.turn([(28.6, 44.7), (29.2, 44.7), (29.3, 44.8), (29.3, 49.35)], "barrel", at=at, bevel=0.05, marks=0.1)
    if m.hero:
        m.mesh(place(pyramids(29.8, 49.45, 59.25, 75, 4, 0.66, tip=0.08), at=at), "focus", shade="point")
        m.turn([(29.3, 49.3), (29.35, 49.45), (29.15, 49.5)], "focus", at=at, bevel=0)
    else:
        m.turn([(29.3, 49.35), (29.5, 49.5), (29.5, 59.3)], "focus", at=at, segments=48)
    m.turn([(29.2, 59.2), (29.44, 59.3), (29.44, 59.6), (29.2, 59.95), (27.55, 60.2), (27.44, 60.1), (27.4, 58)], "focus", at=at, bevel=0.05, marks=0.3)
    m.turn([(27.6, 59.3), (26.7, 59.3)], "void", at=at, bevel=0, segments=72)
    m.turn([(26.87, 58.5), (26.87, 60.7), (26.7, 60.83), (24.75, 61.0), (24.6, 60.9)], "focus", at=at, bevel=0.06, marks=0.3)


def stop_ring(m, at):
    """The aperture ring: ribbed most of the way round, smooth under its figures, with a sliding lock."""
    if m.hero:
        m.turn([(30.2, 33.6), (30.45, 33.65), (30.45, 38.4), (30.2, 39.0), (29.0, 39.05)], "ring", at=at, bevel=0.05, marks=0.1)
        rib = [(30.2, 33.6), (30.9, 33.6), (31.0, 33.7), (31.0, 38.1), (30.85, 38.35), (30.2, 38.6)]
        m.mesh(place(merge([swept(rib, a - 1.98, a + 1.98) for a in RIDGES]), at=at), "dial", shade="point")
    else:
        m.turn([(30.2, 33.6), (31.0, 33.65), (31.0, 38.2), (30.2, 39.0), (29.0, 39.05)], "ring", at=at, segments=48)
    band = [(30.0, 33.6), (30.9, 33.6), (31.0, 33.7), (31.0, 38.25), (30.35, 38.98), (29.0, 39.0)]
    m.mesh(place(swept(band, 26.7, 147.2), at=at), "ring", turned=(np.array(at, float), np.array([0, 0, 1.0]), 0.1))
    # The lock: two wings that reach forward over the ring in front, and between them the slide
    wing = lambda z: [(29.2, z), (30.95, z), (31.0, z + 0.05), (31.0, 43.1), (30.85, 43.25), (29.2, 43.25)]
    for a0, a1, z in ((120.8, 129.4, 38.1), (129.2, 131.9, 37.0), (144.7, 151.4, 38.1), (143.2, 144.9, 34.6)):
        m.mesh(place(swept(wing(z), a0, a1, 25), at=at), "ring", shade="point")
    m.mesh(place(swept([(29.0, 35.0), (30.3, 35.0), (30.3, 43.2), (29.0, 43.2)], 131.8, 143.4), at=at), "void", shade="point")
    slide = [(29.8, 35.2), (31.1, 35.2)]
    for k in range(6 if m.hero else 0):
        z = 35.4 + 0.78 * k
        slide += [(31.45, z + 0.1), (31.45, z + 0.42), (31.15, z + 0.56), (31.15, z + 0.72)]
    m.mesh(place(swept([*slide, (31.2, 40.15), (29.8, 40.25)], 132.7, 142.9, 25), at=at), "plastic", shade="point")
    m.mesh(place(around(sg.box(-1.5, -0.42, 1.5, 0.42), 30.3, 42.0, at_angle=137.5), at=at), "inkgreen", shade="point")
    # The ball that marks where the lens goes in
    a = math.radians(33.65)
    turn = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
    ball = [(1.6 * math.cos(t), 1.6 * math.sin(t)) for t in np.linspace(-1.2, math.pi / 2, 12)]
    m.mesh(place(lathe(ball, segments=32, bevel=0, smooth=180), at=(CX + 31.2 * math.cos(a), CY + 31.2 * math.sin(a), 43.1 - 1.6 * 0), matrix=turn), "red", shade="point")


def scales(m, at):
    feet = [(-72.3, "1.5"), (-41.8, "1.75"), (-20.7, "2"), (7.35, "2.5"), (23.5, "3"), (35.2, "3.5"), (43.6, "4"), (55.1, "5"), (68.0, "7"), (77.5, "10"), (84.6, "15"), (91.7, "30"), (118.15, "ft")]
    metres = [(-76.5, "0.45"), (-53.8, "0.5"), (-23.1, "0.6"), (-3.7, "0.7"), (11.5, "0.8"), (22.1, "0.9"), (30.6, "1"), (43.1, "1.2"), (54.9, "1.5"), (66.0, "2"), (77.2, "3"), (85.9, "5"), (92.2, "10"), (118.2, "m")]
    figures(m, at, 29.3, 48.07, feet, 1.75, "inkorange", stroke=0.27, width=0.85, spacing=0.2)
    figures(m, at, 29.3, 45.75, metres, 1.75, "inkwhite", stroke=0.27, width=0.85, spacing=0.2)
    figures(m, at, 29.3, 47.2, [(98.4, "∞")], 2.6, "inkwhite", stroke=0.3, width=0.9)
    depth = [(70.0, "22"), (75.3, "16"), (81.25, "8"), (84.4, "4"), (90.2, "4"), (93.5, "8"), (99.4, "16"), (104.3, "22")]
    figures(m, at, 29.9, 40.6, depth, 1.75, "inkwhite", stroke=0.25, width=0.8, spacing=0.18)
    lines = [70.1, 75.15, 78.7, 81.15, 84.35, 93.3, 95.8, 99.3, 104.3]
    dashes(m, at, 29.9, 42.95, lines, 1.8, "inkwhite", width=0.24)
    dashes(m, at, 29.9, 43.4, [90.3], 0.9, "inkwhite", width=0.24)
    dashes(m, at, 29.9, 41.7, [87.2], 4.2, "inkwhite", width=0.5)
    m.mesh(place(around(sg.Point(0, 0).buffer(0.38, 8), 29.9, 42.2, at_angle=91.28), at=at), "red", shade="point")
    figures(m, at, 29.9, 41.3, [(47.6, "0"), (43.45, "5")], 2.4, "inkorange", stroke=0.34, width=0.95)
    figures(m, at, 29.9, 40.9, [(-101.5 + 3.08 * i, ch) for i, ch in enumerate("5148263")], 1.9, "inkmodellens", stroke=0.25, width=0.9)
    stops = [(40.45, "2"), (46.3, "2.8"), (53.1, "4"), (59.4, "5.6"), (66.3, "8"), (73.3, "11"), (80.1, "16")]
    figures(m, at, 31.0, 35.85, stops, 1.95, "inkwhite", stroke=0.29, width=0.82, spacing=0.17)
    figures(m, at, 31.0, 35.85, [(87.16, "22")], 1.95, "inkgreen", stroke=0.31, width=0.82, spacing=0.17)
    dashes(m, at, 31.0, 37.5, [43.1], 1.0, "inkwhite", width=0.28)


def front_of_lens(m, at):
    # The rim with its filter thread
    foot = [(24.9, 60.95)]
    for i in range(3 if m.hero else 0):
        foot += [(24.6, 61.05 + 0.42 * i), (24.3, 61.15 + 0.42 * i), (24.3, 61.35 + 0.42 * i)]
    m.turn([*foot, (24.35, 62.4), (24.27, 63.6), (24.1, 63.83), (23.75, 63.8)], "ring", at=at, bevel=0.05, marks=0.2)
    thread = [(23.75, 63.8)]
    for i in range(4 if m.hero else 0):
        z = 63.6 - i * 0.5
        thread += [(23.85, z - 0.12), (23.45, z - 0.38)]
    m.turn([*thread, (23.4, 61.4), (23.0, 61.3)], "funnel", at=at, bevel=0, marks=0.2)
    m.turn([(23.1, 61.3), (22.95, 60.6), (22.75, 60.6)], "void", at=at, bevel=0)
    m.turn([(22.75, 60.5), (22.7, 60.95), (22.0, 60.95), (21.95, 60.5)], "ring", at=at, bevel=0.05, marks=0.2)
    m.turn([(22.0, 60.55), (21.65, 60.55)], "void", at=at, bevel=0)
    m.turn([(21.69, 60.5), (21.66, 60.9), (18.86, 60.9), (18.83, 60.5)], "nameplate", at=at, bevel=0.03, marks=0.1)
    m.turn([(18.9, 60.5), (18.55, 60.5)], "void", at=at, bevel=0)
    m.turn([(18.6, 60.45), (18.6, 60.88), (17.4, 59.4)], "ring", at=at, bevel=0.05, marks=0.2)
    steps = [(17.4, 59.4)]
    for i in range(13 if m.hero else 0):
        r, z = 17.4 - i * 0.2615, 59.4 - i * 0.646
        steps += [(r - 0.02, z - 0.6), (r - 0.2615, z - 0.646)]
    m.turn([*steps, (14.0, 51.0)], "funnel", at=at, bevel=0, marks=0.3, smooth=20)
    m.turn([(14.0, 51.05), (13.75, 51.0), (13.7, 50.4)], "ring", at=at, bevel=0.04)
    m.lens(Glass(at=(CX, CY, 50.5), radius=13.85, bulge=2.3, depth=40, iris=10.5, blades=6, coats=("#c48f68", "#a56c48", "#5a4a78"), strength=1.05))
    letters = [
        ("inkmodellens", 1.8, 20.3, 0.34, 1.05, [("M", 177.9), ("D", 170.3), ("5", 155.7), ("0", 149.8), ("1", 122.9), (":", 118.5), ("2", 112.0)]),
        ("inkmodellens", 1.8, 20.3, 0.3, 0.92, [("m", 142.3), ("m", 136.9)]),
        ("inkwhite", 1.4, 20.2, 0.24, 1.0, list(zip("JAPAN", (96.9, 93.0, 88.7, 84.8, 80.1)))),
        ("inkmodellens", 1.1, 20.2, 0.24, 1.0, [("Ø", 65.4)]),
        ("inkmodellens", 1.35, 20.2, 0.27, 1.0, [("4", 60.2), ("9", 56.0)]),
        ("inkmodellens", 1.5, 20.2, 0.29, 0.92, [("m", 51.2), ("m", 47.6)]),
        ("inkmakerlens", 1.8, 20.3, 0.34, 1.05, list(zip("MINOLTA", (309.4, 304.5, 299.0, 292.6, 285.9, 281.5, 275.9)))),
    ]
    for zone, height, radius, stroke, wide, word in letters:
        ring = [ring_text(engraved(ch, height, stroke, width=wide), radius, 60.9, at_angle=angle) for ch, angle in word]
        m.mesh(place(merge(ring), at=at), zone, shade="point")
