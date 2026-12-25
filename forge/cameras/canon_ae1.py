"""
Canon AE-1 (1976), silver, with the New FD 50 mm f/1.8 that the photographed body carries.

Measured from studio photos of two silver bodies (three quarter front, top, back and
underside, solved together with one common set of dimensions) and from one black body
seen straight from the front and straight from above.
"""

import parts
from kit import *
from kit import _outward, _soften, tessellate
from parts import *

ZONES = {
    "cover": "chrome-clean#e4e2ea",
    "base": "chrome-clean#d4d3dc",
    "front": "chrome-clean#dadce5",
    "under": "enamel-white#dcdee2",
    "trim": "chrome-clean#d9d9e4",
    "shoe": "chrome-clean#d6d6e0",
    "bright": "chrome-bright#e3e1e5",
    "steel": "nickel",
    "skin": "leatherette@0.62*0.7#353437",
    "strip": "gloss-black#414045",
    "box": "plastic-smooth#2f2936",
    "door": "enamel-new",
    "plastic": "plastic~0.70#343439",
    "memo": "plastic#2b2a30",
    "tip": "plastic~0.5#3f3d45",
    "button": "plastic~0.50#424042",
    "dial": "matte-black",
    "eye": "window-blue#17152a",
    "film": "plastic-smooth#4f5e50",
    "lamp": "lamp-red#1d0506",
    "void": "void",
    "red": "enamel-red",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkwhite": "ink-white",
    "inkgreen": "ink-green#57b06a",
    "inkorange": "ink-orange",
    "cut": "ink-grey#8d8e92",
    "inkmakerbase": "ink-grey#8d8e92",
    "barrel": "gloss-black~0.47#0b0e10",
    "grip": "plastic#1e2123",
    "ring": "satin-black~0.78#0b0b10",
    "funnel": "matte-black#1d1f23",
    "nameplate": "lens-black#3b3b40",
    "inkcream": "ink-white#efe0c6",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
}

FACTORY = "chrome"
SILVER = "chrome-clean"
BLACK = "enamel-new"
ROLES = {
    "metal": ["cover", "base", "front", "under", "trim"],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmodel", "inkmakerbase"],
    "skin": ["skin"],
    "barrel": [],
    "barrel-ink": ["inkmakerlens", "inkmodellens"],
}

CX, CY = 3.79, 32.6  # the lens axis
FRONT, BACK = 14.9, -15.55  # the faces of the metal body
DECK = 68.1  # height of the top plate
PLATE = 26.1  # the plate the lens is mounted on
END = 70.4  # half the length of the metal body
LEFT = 69.9  # the same at the end with the hinge
HINGE = (-70.8, -0.95)  # the hinge of the back, in (x, z)


def build(m):
    core(m)
    base_plate(m)
    top_cover(m)
    back_door(m)
    mount_plate(m)
    battery_door(m)
    release_slide(m)
    side_buttons(m)
    sync_socket(m)
    for side in (-1, 1):
        strap_lug(m, side)
    rewind(m)
    wind_side(m)
    shoe(m)
    eyepiece(m)
    memo_holder(m)
    names(m)
    underside(m)
    lens(m)


# -- Helpers ---------------------------------------------------------------


def corner(q, into, out, radius):
    """The three points of an arc that rounds a corner."""
    q, into, out = (np.asarray(k, float) for k in (q, into, out))
    into, out = into / np.linalg.norm(into), out / np.linalg.norm(out)
    half = math.acos(np.clip(into @ out, -1, 1)) / 2
    reach, bisector = radius * math.tan(half), (out - into) / np.linalg.norm(out - into)
    return q - into * reach, q + bisector * radius * (1 / math.cos(half) - 1), q + out * reach


def outline(end=END, grow=0.0):
    """
    One half of the body seen from above, from the middle of the front to the middle of the
    back, as arcs of three points each with straight lines between them: a flat front, a
    slanted facet, a short straight end, then a tight and a wide curve behind.
    """
    run = np.array([1.0, -0.449]) / math.hypot(1, 0.449)  # along the facet
    facet = np.array([58.6, FRONT]) + np.array([-run[1], run[0]]) * grow
    front, side = FRONT + grow, end + grow
    q1 = facet + run * ((front - facet[1]) / run[1])
    q2 = facet + run * ((side - facet[0]) / run[0])
    a = corner(q1, (1, 0), run, 3.0)
    b = corner(q2, run, (0, -1), 5.5)
    wide, deep = 16.4 + grow, -6 - BACK + grow
    r = 0.7 * deep
    big = ((wide - r) ** 2 + deep**2 - r * r) / (2 * (deep - r))
    near, far = np.array([side - r, -6.0]), np.array([end - 16.4, BACK - grow + big])
    turn = math.atan2(near[1] - far[1], near[0] - far[0])
    on = lambda centre, radius, t: centre + radius * np.array([math.cos(t), math.sin(t)])
    c = (on(near, r, 0), on(near, r, turn / 2), on(near, r, turn))
    d = (c[2], on(far, big, (turn - math.pi / 2) / 2), on(far, big, -math.pi / 2))
    return a, b, c, d


def footprint(grow=0.0, *, left=END, right=END, steps=6):
    """The body seen from above as a flat shape in (x, z)."""

    def arc(q):
        (ax, ay), (bx, by), (cx, cy) = q
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        sq = [px * px + py * py for px, py in q]
        mx = (sq[0] * (by - cy) + sq[1] * (cy - ay) + sq[2] * (ay - by)) / d
        my = (sq[0] * (cx - bx) + sq[1] * (ax - cx) + sq[2] * (bx - ax)) / d
        r = math.hypot(ax - mx, ay - my)
        t0, t1 = math.atan2(ay - my, ax - mx), math.atan2(cy - my, cx - mx)
        return [(mx + r * math.cos(t), my + r * math.sin(t)) for t in np.linspace(t0, t1, steps)]

    line = []
    for s, end in ((1, right), (-1, left)):
        half = [(s * x, z) for q in outline(end, grow) for x, z in arc(q)]
        line += half if s > 0 else half[::-1]
    return sg.Polygon(line).buffer(0)


def storey(y0, y1, grow=0.0, *, left=END, right=END, top=0.0, bottom=0.0):
    """One storey of the body as a solid, its rims rounded."""
    edges = []
    at = lambda q, s: Vector(s * q[0], y0, q[1])
    for s, end in ((1, right), (-1, left)):
        last = np.array([0.0, FRONT + grow])
        for arc in outline(end, grow):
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


def polar(points, at=(0.0, 0.0)):
    """Points given as (angle in degrees, radius)."""
    return [(at[0] + r * math.cos(math.radians(a)), at[1] + r * math.sin(math.radians(a))) for a, r in points]


def on_deck(shape, x, z, y=DECK):
    """Print on the top plate, upright for someone holding the camera."""
    return label(shape, (x, y, z), "y")


#: Lays an outline drawn in (x, z) flat, its thickness going up
UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])


# -- Body ------------------------------------------------------------------


FRONT_ENDS = dict(left=69.0, right=69.8)  # the black front stops just short of the metal


def core(m):
    """The black inside, the covering in front and the black strips above and below it."""
    m.add(storey(4.9, 55.5, -1.6, left=69.2, right=69.2), "void")
    ahead = block(-80, 80, 0, 60, 4.6, 30)
    skin = storey(6.9, 48.1, -0.15, **FRONT_ENDS) & (block(0, 80, 0, 60, 4.6, 30) + block(-80, 1, 0, 60, 2.2, 30))
    # The covering stops at the battery door
    hole = sg.Polygon([(-44.7, 47.8), (-26.7, 47.8), (-26.7, 16.2), (-44.7, 16.2), (-45.6, 17.9), (-47.1, 18.3), (-47.1, 27.7), (-44.7, 28.0)])
    m.add(skin - face_on(hole, 14, 16), "skin")
    ahead = block(-80, 80, 0, 60, 2.2, 30)
    low = storey(5.45, 7.0, **FRONT_ENDS, top=0.25) & ahead
    low -= block(54.95, 55.15, 0, 60, 14.4, 16)
    m.add(low, "strip")
    upper = storey(48.0, 52.4, **FRONT_ENDS, bottom=0.2) & ahead
    for x in (-48.85, 53.8):
        upper -= block(x - 0.09, x + 0.09, 40, 60, 14.5, 16)
    m.add(upper, "strip")
    # At the open end a black rim closes the covering
    m.add(storey(6.9, 48.2, 0.0, **FRONT_ENDS) & block(60, 80, 0, 60, 3.3, 4.65), "strip")
    for x, turn in ((-45.95, 10), (45.75, 55)):
        m.mesh(place(screw(1.7, height=0.3, cross=True, turn=turn, dome=0.12), at=(x, 50.0, FRONT + 0.02)), "button", shade="point")


#: The hollow round the rewind button underneath, in (x, z)
ARROW = sg.Polygon([(-39.9, -5.6), (-37.6, -2.6), (-32.6, -2.9), (-31.7, -4.2), (-31.8, -11.6), (-32.8, -12.6), (-37.6, -12.7), (-38.6, -11.8), (-37.7, -9.0)]).buffer(-0.5).buffer(0.5, 6)


def base_plate(m):
    part = storey(0, 7.7, -0.1, left=69.4, bottom=1.0)
    part -= block(-60, 80, 5.4, 9, -8.6, 30) + block(-80, -59, 5.4, 9, 2.1, 30) + block(-80, -59, 6.1, 9, -8.6, 2.2)
    # Behind, its edge steps down for the lip of the door
    line = [(-90, 6.45), (38.7, 6.45), (41.4, 3.9), (62.8, 3.9), (65.4, 7.7), (90, 7.7)]
    part -= face_on(sg.Polygon([*line, (90, 12), (-90, 12)]), -30, -8.5)
    # Holes: tripod thread, rewind button, a drain at the end
    for x, z, r in ((-2.3, 4.4, 4.55), (-67.1, -6.8, 1.75)):
        part -= Pos(x, 0, z) * (Rot(90, 0, 0) * Cylinder(r, 9))
    if m.hero:
        part -= plan(ARROW, -1, 0.22)
    m.add(part, "base", fine=2.2)


def side_half(y, z):
    """Half the width of the finder housing at a height and depth."""
    return 23.34 - 0.865 * (y - 69.2) - 0.0283 * (25.1 - z)


def top_cover(m):
    cover = storey(52.45, 64.2, left=LEFT, top=0.45, bottom=0.15)
    cover -= block(-80, 37.2, 50, 55.1, -20, HINGE[1])
    cover -= face_on(sg.Polygon([(36.9, 50), (36.9, 55.1), (39.6, 57.05), (90, 57.05), (90, 50)]), -20, HINGE[1])
    cover -= block(62, 80, 50, 57.05, -5, 3.3)
    points = []
    for s in (-1, 1):
        points += [(CX + s * x, y, 25.1) for x, y in ((25.1, 63.95), (23.94, 68.37), (side_half(77.15, 25.1), 77.15), (25.1, 63.0))]
        low = 69.0 if s < 0 else 67.95
        points += [(CX + s * x, y, BACK) for x, y in ((side_half(low, BACK), 63.0), (side_half(low, BACK), low), (side_half(78.0, BACK), 78.0))]
        points += [(CX + s * side_half(87.2, 17.0), 87.2, 17.0)]
    housing = hull(points)
    housing = soft(housing, [e for e in housing.edges() if e.center().Y > 69.5 or (e.center().Y > 65 and not BACK + 0.1 < e.center().Z < 25 and e.length > 4)], 0.8)
    housing -= block(CX + 22.4, CX + 26, 60, 67.95, BACK - 1, BACK + 0.45)
    # What other parts cover is cut away, so that their shadow does not creep out from under them
    roof = lambda z: 78.0 + (z - BACK) * 9.2 / 32.55
    housing -= hull([(CX + s * x, y, z) for s in (-1, 1) for x, z in ((12.25, -14.9), (9.75, 5.0)) for y in (roof(z) - 1, 95)])
    deck = storey(63.9, DECK, -0.45, left=LEFT, top=1.05)
    raised, tray = steps()
    deck -= plan(tray.buffer(-0.3).simplify(0.02), DECK - 0.8, 80)
    # On the winding side it is higher by a step, which ends behind in the same rounded edge
    deck += storey(63.9, 69.4, -0.45, left=LEFT, top=0.95) & plan(raised, 60, 80)
    deck -= plan(FRAMES, DECK, 80)
    for x, z, r in ((54.4, -1.3, 12.2), (33.8, -7.5, 4.6)):
        deck -= Pos(x, DECK, z) * (Rot(90, 0, 0) * Cylinder(r, 1.6))
    # The slab that carries the name leans out over the mount. Its foot leaves the rounded edge of the housing free
    face = [(23.4, 63.55, 28.6), (22.9, 67.7, 28.47), (15.77, 76.2, 28.2)]
    foot = [(24.83, 59.53, PLATE), (24.6, 63.95, 25.1), (23.5, 68.15, 25.1), (16.25, 76.65, 25.1), (24.8, 59.6, 24.5), (16, 76, 24.5)]
    slab_ = hull([(CX + s * x, y, z) for s in (-1, 1) for x, y, z in face + foot])
    slab_ = soft(slab_, edges_in(slab_, y=(63, 77), z=(28.1, 28.7)), 0.45)
    slab_ -= Pos(CX, CY, 30.12) * Cylinder(33.5, 8)
    m.add(cover + deck + housing + slab_, "cover", fine=2.2)
    line = sg.LineString([(24.63, 63.95), (23.53, 68.17), (16.27, 76.68), (-16.27, 76.68), (-23.53, 68.17), (-24.63, 63.95)])
    seam = line.buffer(0.13, single_sided=True, join_style=2).union(line.buffer(0.02))
    high = sg.box(-30, 76.4, 30, 80)
    m.mesh(label(seam.difference(high), (CX, 0, 25.12)), "ink", shade="point")
    m.mesh(label(seam.intersection(high), (CX, 0, 25.12)), "cut", shade="point")
    # Underneath, the slab catches the light from below
    slope = 2.5 / 4.02
    under = sg.Polygon([(24.6, 59.7), (23.3, 63.4), (-23.3, 63.4), (-24.6, 59.7)]).difference(sg.Point(0, CY).buffer(33.6, 48))
    m.mesh(lay(shapely.affinity.translate(under, 0, -59.53), (CX, 59.53, PLATE), (1, 0, 0), (0, 1, slope), 0.06), "under")
    # The metal swells round the top of the hinge
    ring = lambda y, r, x: [(x + r * math.cos(t), y, HINGE[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 37)[:-1]]
    m.mesh(walls([ring(54.75, 1.9, HINGE[0]), ring(54.6, 2.0, HINGE[0]), ring(54.75, 2.15, HINGE[0]), ring(56.0, 2.13, HINGE[0] + 0.03), ring(64.1, 0.35, -70.05)], 45), "cover")
    m.mesh(lay_under(sg.Point(*HINGE).buffer(1.9, 12), 54.62), "cover", shade="point")
    for x, turn in ((23.6, 20), (-12.9, 65)):
        m.mesh(place(screw(1.42, height=0.35, cross=True, turn=turn, dome=0.3), at=(x, 61.6, BACK), axis="-z"), "trim", shade="point")
    for s in (-1, 1):
        m.mesh(place(screw(1.6, height=0.45, cross=True, turn=35 + 40 * s, dome=0.45), at=(END if s > 0 else -LEFT, 60.1, -5.3), axis="x" if s > 0 else "-x"), "trim", shade="point")


def door_line(right_end):
    """The back seen from above: from the hinge round both rear corners to the open end."""
    bow = lambda s: [(s * (54 + 17.2 * math.cos(t)), -6 - 9.95 * math.sin(t), False) for t in np.radians(np.linspace(2, 90, 19 if _hero() else 7))]
    close = [(-71.2 + 2.2 * (1 - math.sin(t)), -4.9 - 2.2 * (1 - math.cos(t)), False) for t in np.radians(np.linspace(0, 80, 6))]
    rear = [(x, -15.95, False) for x in (-30, 0, 36.9, 39.6)] + [(x, -15.95, False) for x in (41.3,)]
    end = [(71.2, right_end - 1.0, False), (70.95, right_end - 0.3, False), (70.3, right_end, False)]
    return [(-60.0, -4.9, True), *close, *bow(-1), *rear, *bow(1)[::-1], *end, (60.0, right_end, True)]


def back_door(m):
    """The back: covering between two rounded glossy lips, wrapped round the open end."""
    line = door_line(-4.7)
    top = lambda x, z: float(np.interp(x, [36.9, 39.6], [54.85, 56.75])) if z < -5 or x < 0 else 56.75
    low = lambda x, z: float(np.interp(x, [38.6, 41.3, 62.9, 65.5], [6.6, 4.05, 4.05, 7.85]))
    m.mesh(bead(line, lambda x, z: 50.3, top, below=0.9, above=1.3), "door")
    m.mesh(bead(line, low, lambda x, z: 11.15, below=0.4, above=1.7), "door")
    m.mesh(bead(line, lambda x, z: 11.0, lambda x, z: 50.45, below=0.25, above=0.25, proud=-0.12), "skin")
    # The smooth edge of the door at the open end
    bar = block(68.5, 71.25, 5.6, 56.5, -4.75, 1.2)
    bar = soft(bar, [e for e in bar.edges() if e.center().X > 71], 0.45)
    m.add(bar, "door")
    m.add(block(68.4, 69.0, 5.5, 57.0, 1.1, 3.4), "void")
    # The hinge, with a silver knuckle below
    x, z = HINGE
    m.turn([(1.72, 0), (1.72, 47.0), (0, 47.0)], "door", at=(x, 7.7, z), axis="y", bevel=0.15, marks=0.1, segments=30)
    m.turn([(1.68, 0), (1.68, 1.25), (1.4, 1.3)], "bright", at=(x, 6.35, z), axis="y", bevel=0.1, marks=0.1, segments=30, shade="point")
    m.turn([(1.5, 0), (1.5, 0.5)], "void", at=(x, 6.0, z), axis="y", bevel=0, segments=24)
    ring = lambda y, r, x: [(x + r * math.cos(t), y, z + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 37 if m.hero else 13)[:-1]]
    m.mesh(walls([ring(1.1, 0.5, -68.7), ring(2.6, 1.55, -69.75), ring(4.3, 2.0, -70.55), ring(6.0, 2.05, x), ring(6.2, 1.85, x), ring(6.15, 0.3, x)], 60), "base", shade="point")


# -- Front -----------------------------------------------------------------

BOX = [(21.96, 2.1), (26.45, 5.6), (28.85, 7.9), (29.9, 10.3), (29.95, 46.9), (29.4, 50.0), (28.2, 55.1), (27.1, 61.5), (26.1, 63.9)]


def mirrored(points):
    """An outline given by its right half, about the lens axis."""
    return sg.Polygon([(CX + x, y) for x, y in points] + [(CX - x, y) for x, y in points[::-1]])


def mount_plate(m):
    """The silver plate under the lens: straight at the sides and below, round between them."""
    low = (Pos(CX + 0.2, CY) * Circle(32.4)) & (Pos(CX, (3.1 + CY) / 2) * Rectangle(59.9, CY - 3.1))
    low = fillet([v for v in low.vertices() if v.Y < CY - 1], 13)
    sides = lambda points: make_face(Polyline(*[(CX + x, y) for x, y in points], *[(CX - x, y) for x, y in points[::-1]], close=True))
    high = fillet([v for v in sides([(29.95, CY), *BOX[4:]]).vertices() if v.Y > 63], 1.0)
    # Above the covering it runs back to the body
    back = high & (Pos(CX, 72.35) * Rectangle(80, 40))
    plate = Pos(0, 0, 22.6) * extrude(low, amount=PLATE - 22.6) + Pos(0, 0, 22.6) * extrude(high, amount=PLATE - 22.6) + Pos(0, 0, 13.5) * extrude(back, amount=PLATE - 13.5)
    m.add(soft(plate, edges_in(plate, z=(PLATE, PLATE)), 0.65), "front")
    # The black block behind it slopes away from the plate to its lower corners
    block_ = Pos(CX, (2.1 + 52.3) / 2) * Rectangle(59.8, 50.2)
    block_ = fillet([v for v in block_.vertices() if v.Y < 10], 8.2)
    dark = Pos(0, 0, 13.5) * extrude(block_, amount=22.7 - 13.5)
    cone = Pos(CX, CY, 13.2) * Cone(32.4 + 9.5 / 0.536, 32.4, 9.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    m.add((dark & block(-60, 60, 0, CY, 0, 40) & cone) + (dark & block(-60, 60, CY, 60, 0, 40)), "box")
    ear = sg.Point(4.1, 21.4).buffer(2.6, 24).union(sg.box(1.52, 21.4, 6.68, 23.4)).simplify(0.01)
    m.mesh(place(slab(ear, 0.9, edge=0.15), at=(0, 1.75, 0), matrix=UP), "front", shade="point")
    m.mesh(place(screw(1.65, height=0.3, cross=True, turn=20, dome=0.15), at=(4.1, 1.74, 21.2), axis="-y"), "bright", shade="point")
    for s in (-1, 1):
        x = CX + s * 27.75
        m.mesh(place(screw(1.55, height=0.25, cross=True, turn=25 + 30 * s, dome=0.15), at=(x, 58.1, 19.6), matrix=rotation(10, (0, 0, 1)) @ rotation(90, (0, 1, 0)) if s > 0 else rotation(-10, (0, 0, 1)) @ rotation(-90, (0, 1, 0))), "bright", shade="point")
    m.mesh(place(screw(1.45, height=0.2, cross=True, turn=8, dome=0.12), at=(CX, 62.6, PLATE)), "bright", shade="point")
    m.turn([(27.0, 0), (27.0, 1.2), (23.8, 1.2)], "steel", at=(CX, CY, PLATE - 0.05), segments=72)


def battery_door(m):
    """The door for the battery with the finger grip on it."""
    frame = sg.Polygon([(-44.75, 47.75), (-26.75, 47.75), (-26.75, 16.25), (-44.75, 16.25), (-45.6, 17.95), (-47.05, 18.35), (-47.05, 27.65), (-44.75, 27.95)])
    m.add(face_on(frame, 14.2, 14.95), "plastic")
    m.add(block(-37.6, -27.7, 17.6, 46.9, 14.5, 15.45), "plastic")
    m.add(block(-37.3, -29.0, 19.0, 45.5, 14.6, 15.65), "skin")
    # The grip in section: a straight flank beside the covering, a round back on the other side
    at = lambda x, z: Vector(x, 17.6, z)
    round_ = Edge.make_spline([at(-39.8, 19.3), at(-40.45, 19.7), at(-41.5, 19.4), at(-42.6, 18.5), at(-43.55, 17.2), at(-44.25, 15.9), at(-44.6, 14.6)])
    section = [Edge.make_line(at(-44.6, 14.6), at(-37.5, 14.6)), Edge.make_line(at(-37.5, 14.6), at(-39.8, 19.3)), round_]
    fin = extrude(Face(Wire(section)), amount=29.7, dir=(0, 1, 0))
    for y, tilt in ((47.3, -0.33), (17.6, 0.55)):
        fin -= hull([(x, y + tilt * (z - 15.2) + (-8 if tilt > 0 else 8) * away, z) for x in (-50, -30) for away in (0, 1) for z in (14.0, 24.0)])
    fin -= block(-48, -42.9, 18.4, 27.6, 15.0, 30)
    m.add(soft(fin, [e for e in fin.edges() if e.length > 4 and (e.center().Y > 44 or e.center().Y < 22) and e.center().Z > 15.5], 0.25), "plastic")
    flank = lambda t, out: (-37.5 - 2.3 * t + 0.898 * out, 14.6 + 4.7 * t + 0.44 * out)
    m.add(hull([(x, y, z) for t, low, high in ((0.12, 19.0, 45.6), (0.93, 21.2, 44.6)) for x, z in (flank(t, -0.2), flank(t, 0.12)) for y in (low, high)]), "skin")
    m.add(block(-47.05, -42.8, 18.5, 27.5, 14.0, 14.98), "void")
    m.add(block(-44.7, -42.85, 20.2, 26.2, 14.6, 16.4), "plastic")


def release_slide(m):
    """The slide that stops the lens down, beside the mount."""
    frame = face_on(sg.box(39.4, 16.3, 50.65, 25.9).difference(sg.box(40.3, 17.2, 49.75, 25.0)), 14.4, 16.1)
    m.add(soft(frame, edges_in(frame, z=(16.1, 16.1)), 0.2), "strip")
    m.add(block(39.5, 50.5, 16.5, 25.8, 14.3, 15.0), "void")
    plate = hull([(x, y, z) for x, z in ((40.0, 19.2), (47.7, 19.2), (40.0, 14.9), (47.9, 14.9)) for y in (18.2, 23.5)])
    m.add(soft(plate, edges_in(plate, z=(19.1, 19.3)), 0.25), "strip")
    for i in range(4):
        x, z, grow = 47.75 + 0.42 * i, 18.6 - 0.62 * i, 0.22 * i
        m.add(block(x - 0.2, x + 0.4, 18.0 - grow, 23.7 + grow * 1.3, 14.9, z), "strip")
    wedge = hull([(x, y, z) for x in (33.4, 39.45) for y, z in ((17.5, 20.0), (24.4, 20.0), (16.4, 14.9), (24.7, 14.9))])
    m.add(soft(wedge, edges_in(wedge, z=(16, 20.1)), 0.3), "strip")


def side_buttons(m):
    """Exposure preview (chrome) and backlight button (in its ring) on the flank of the mount."""
    low = sg.box(20.6, 33.2, 25.2, 43.7).union(sg.Point(20.6, 38.45).buffer(5.25, 32)).intersection(sg.box(14.5, 33.2, 25.2, 43.7))
    # Drawn in (z, y) and pushed out along x
    across = Plane(origin=(33.0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    lower = extrude(solid2d(low, across), amount=5.4, dir=(1, 0, 0))
    m.add(soft(lower, [e for e in lower.edges() if e.center().X > 38], 0.6), "strip")
    upper = block(33.0, 35.6, 43.2, 52.1, 14.6, 25.2)
    m.add(soft(upper, [e for e in upper.edges() if e.center().Z > 25 or e.center().Y > 52 and e.center().X > 35], 0.8), "strip")
    m.turn([(1.75, 0), (1.75, 1.15), (0, 1.25)], "bright", at=(35.5, 48.8, 22.9), axis="x", bevel=0.3, marks=0.2, shade="point")
    m.turn([(3.5, 0), (3.5, 0.45), (3.35, 0.62), (3.08, 0.62), (3.03, 0.3)], "bright", at=(38.3, 38.6, 20.9), axis="x", bevel=0.1, marks=0.2, shade="point")
    m.turn([(3.03, 0), (3.03, 0.45), (2.2, 0.35), (0, 0.25)], "strip", at=(38.3, 38.6, 20.9), axis="x", bevel=0.1, marks=0.1)


def sync_socket(m):
    """Flash socket: a low flange, a ring with a groove and two thin tubes inside."""
    at = (44.75, 58.5, FRONT)
    m.turn([(4.45, -0.1), (4.4, 0.55), (3.9, 1.1), (3.35, 1.2)], "trim", at=at, bevel=0.15, marks=0.2, shade="point")
    m.turn([(3.3, 1.0), (3.3, 1.65), (3.12, 1.75), (3.12, 1.95), (3.3, 2.05), (3.3, 2.55), (3.05, 2.75), (2.3, 2.75), (2.12, 2.55), (2.1, 1.2)], "trim", at=at, bevel=0.07, marks=0.2, segments=48, shade="point")
    m.turn([(2.12, 1.3), (0.6, 1.3)], "void", at=at, bevel=0, segments=32)
    m.turn([(1.42, 1.3), (1.42, 2.3), (1.35, 2.36), (1.2, 2.36), (1.17, 2.2), (1.15, 1.3)], "trim", at=at, bevel=0.03, segments=32, shade="point")
    m.turn([(0.66, 1.3), (0.66, 1.9), (0.42, 1.9), (0.4, 1.3)], "plastic", at=at, bevel=0.03, segments=20, shade="point")
    m.turn([(0.42, 1.4), (0, 1.4)], "void", at=at, bevel=0, segments=16)


LOOP = [(0.0, 60.75), (0.6, 60.75), (1.6, 60.6), (2.6, 60.35), (3.55, 59.9), (4.35, 59.25), (5.0, 58.5), (5.36, 57.75), (5.5, 56.9), (5.4, 55.9), (5.0, 54.7), (4.5, 53.9), (4.1, 53.3), (3.0, 52.75), (0.0, 52.4)]


#: How the ring hangs on either side: turned about the vertical, rolled in its plane, leaning out,
#: and the place of its upper end along the facet, in height and away from the body
HANG = {1: (-1.48, -4.75, 7.05, -0.51, 55.73, 3.14), -1: (4.01, -3.84, 3.23, 0.51, 56.63, 3.15)}


def strap_lug(m, side):
    """A solid chrome eye on the slanted corner, a triangular split ring and its plastic guard."""
    out = np.array([side * 0.41, 0, 0.912])
    along = np.array([side * 0.912, 0, -0.41])
    up = np.array([0, 1.0, 0])
    foot = np.array([side * (65.7 if side > 0 else 65.1), 0, 11.75])
    arch = [(3.0 * math.cos(t), 59.6 + 1.2 * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    plate = sg.Polygon([(-3.0, 52.4), (3.0, 52.4), *arch]).buffer(-0.3).buffer(0.3, 4)
    m.mesh(place(slab(plate, 0.6, edge=0.25), at=foot - out * 0.15, matrix=np.column_stack([along * side, up, out])), "bright", shade="point")
    eye = sg.Polygon(LOOP).buffer(0.01)
    if m.hero:
        eye = eye.difference(sg.Point(3.1, 57.0).buffer(1.6, 10))
    v, n, f = slab(shapely.segmentize(eye, 2.5), 1.58, edge=0.5, steps=3 if m.hero else 1)
    half = merge([(v, n, f), place((v, n, f), matrix=np.diag([1.0, 1.0, -1.0]))])
    m.mesh(place(half, at=foot, matrix=np.column_stack([out, up, np.cross(out, up)])), "bright", shade="point")
    if not m.hero:
        return
    turn, roll, lean, a, y, away = HANG[side]
    turn, roll, lean = map(math.radians, (turn, roll, lean))
    top = foot + along * a + up * y + out * away
    level, ahead = along * math.cos(turn) - out * math.sin(turn), out * math.cos(turn) + along * math.sin(turn)
    down = -up * math.cos(lean) - ahead * math.sin(lean)
    face = np.cross(level, down)
    face = face if face @ ahead > 0 else -face
    level, down = level * math.cos(roll) + down * math.sin(roll), down * math.cos(roll) - level * math.sin(roll)
    # Two turns of wire bent to a triangle
    bend = sg.Polygon([(-2.6, 0), (2.6, 0), (6.25, 14.6), (6.2, 16.7), (-6.2, 16.7), (-6.25, 14.6)]).buffer(-1.9).buffer(1.9, 5)
    path = np.array(shapely.segmentize(bend.simplify(0.01), 9.0).exterior.coords)[:-1]
    for k in (-0.7, 0.7):
        m.mesh(wire(path, 0.6, top + face * k, level, down, sides=7), "bright", shade="point")
    # The guard is threaded on both sides of the triangle
    guard = sg.Polygon([(-5.5, 8.2), (5.5, 8.2), (6.25, 12.2), (5.9, 13.0), (-5.9, 13.0), (-6.25, 12.2)]).buffer(-0.35).buffer(0.35, 3)
    guard = guard.difference(sg.box(-2.95, 10.65, 2.95, 12.25))
    v, n, f = slab(guard, 1.9, edge=0.45)
    both = merge([(v, n, f), place((v, n, f), matrix=np.diag([1.0, 1.0, -1.0]))])
    m.mesh(place(both, at=top + face * 1.5, matrix=np.column_stack([level, down, face])), "strip", shade="point")


def wire(path, radius, at, right, up, sides=8):
    """Round wire bent along a closed flat path."""
    right, up = np.asarray(right, float), np.asarray(up, float)
    out = np.cross(right, up)
    p = np.asarray(path)
    ahead = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    aside = np.column_stack([ahead[:, 1], -ahead[:, 0]])
    rings = []
    for t in np.linspace(0, 2 * math.pi, sides + 1):
        q = p + aside * radius * math.cos(t)
        rings.append(np.asarray(at) + q[:, :1] * right + q[:, 1:] * up + out * radius * math.sin(t))
    v, n, f = walls(rings, 70)
    return v, n, f


# -- Top -------------------------------------------------------------------


def spun(m, profile, zone, x, z, cut, *, marks=0.4):
    """A turned part on an upright axis with something milled out of it."""
    part = Pos(x, 0, z) * revolve(Face(Wire(Polyline(*[(r, y, 0) for r, y in profile], close=True).edges())), Axis.Y)
    linear = 0.02 if m.hero else 0.15
    m.mesh(tessellate(part - cut, linear, 0.13 if m.hero else 0.5, 0.2), zone, turned=(np.array([x, 0.0, z]), np.array([0, 1.0, 0]), marks))


def sized(shape, wide, high):
    """A shape scaled to a measured width and height, about its middle."""
    x0, y0, x1, y1 = shape.bounds
    shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return shapely.affinity.scale(shape, wide / (x1 - x0), high / (y1 - y0), origin=(0, 0))


def rewind(m):
    """The rewind knob. Its crank lies flush across the top, folded over the rim at one end."""
    x, z = 54.4, -1.3
    m.turn([(12.5, 0), (12.5, 0.65), (12.3, 0.9), (10.4, 3.3), (10.1, 3.45), (9.8, 3.2), (9.7, 2.4)], "strip", at=(x, DECK, z), axis="y", bevel=0.12, marks=0.1)
    m.turn([(9.9, 70.6), (9.3, 70.7), (9.3, 72.4)], "void", at=(x, 0, z), axis="y", bevel=0)
    a = math.radians(22.3)
    across, aside, up = np.array([math.cos(a), 0, -math.sin(a)]), np.array([math.sin(a), 0, math.cos(a)]), np.array([0, 1.0, 0])
    on = np.array([x, 0, z])
    lying = np.column_stack([across, aside, up])  # drawn along the crank, thickness up
    niche = Plane(origin=(x, 74.25, z), x_dir=tuple(across), z_dir=(0, 1, 0))
    cut = extrude(niche * (Pos(-9.4, 0) * Rectangle(7.4, 5.6)), amount=5.7)
    knob = [(0, 72.0), (9.6, 72.0), (9.85, 72.15), (9.95, 72.5), (9.95, 74.1), (10.12, 74.2), (10.2, 74.35), (10.2, 75.45), (10.1, 75.7), (9.55, 76.6), (9.4, 76.68), (8.55, 77.5), (8.35, 77.6), (0, 77.6)]
    if not m.hero:
        knob = [(0, 72.0), (9.9, 72.0), (9.95, 74.1), (10.2, 74.35), (10.2, 75.6), (8.45, 77.6), (0, 77.6)]
    spun(m, knob, "trim", x, z, cut, marks=0.5)
    inside = sg.Point(0, 0).buffer(9.75, 48)
    lining = sg.box(-10.0, -2.79, -5.72, 2.79).difference(sg.box(-12, -2.6, -5.9, 2.6)).intersection(inside)
    for part in getattr(lining, "geoms", [lining]):
        m.mesh(place(slab(part, 2.2, edge=0), at=on + up * 74.27, matrix=lying), "void", shade="point")
    m.mesh(place(flat(sg.box(-12, -2.7, -5.8, 2.7).intersection(inside), print=False), at=on + up * 74.28, matrix=lying), "void", shade="point")
    # The crank from the side, pushed out to both sides of its middle. It follows the rim at both ends
    side = [(-9.9, 75.7), (-9.4, 76.62), (-9.25, 76.76), (-8.45, 77.6), (-8.2, 77.74), (8.2, 77.74), (8.55, 77.6), (9.42, 76.75), (9.6, 76.65), (10.16, 75.72), (10.25, 75.45), (10.25, 74.35), (10.12, 74.2), (9.6, 74.2), (9.5, 75.8), (8.0, 77.0), (-8.2, 77.0), (-9.3, 75.7)]
    v, n, f = slab(sg.Polygon(side), 2.66, edge=0.12)
    both = merge([(v, n, f), place((v, n, f), matrix=np.diag([1.0, 1.0, -1.0]))])
    m.mesh(place(both, at=on, matrix=np.column_stack([across, up, aside])), "shoe")
    for s in (-1, 1):
        v, n, f = place(flat(sg.box(-8.3, s * 2.74 - 0.07, 8.3, s * 2.74 + 0.07), print=False), at=on + up * 77.67, matrix=lying)
        m.mesh((v, n, f), "cut", shade="point")
    # A groove for the fingernail near its free end
    m.mesh(lay(sg.box(-2.5, -0.22, 2.5, 0.22), on - across * 8.98 + up * 77.03, aside, across * 0.8 + up * 0.8), "void", shade="point")
    # Its fluted grip hangs in a niche of the knob
    grip = on - across * 7.8
    m.turn([(1.5, 74.4), (1.5, 76.1), (1.3, 76.3), (1.1, 76.35), (1.1, 77.0)], "bright", at=tuple(grip), axis="y", teeth=(16, 0.24, 74.4, 76.0, "round") if m.hero else None, segments=48)
    # Battery check button, the mark of the film plane and the serial number
    m.turn([(4.86, 0), (4.86, 0.75), (4.4, 1.25), (3.35, 1.35), (3.1, 0.9)], "trim", at=(33.8, DECK, -7.5), axis="y", bevel=0.2, marks=0.2, shade="point")
    m.turn([(3.05, 0.6), (3.0, 1.5), (2.4, 2.05), (1.2, 2.3), (0, 2.38)], "button", at=(33.8, DECK, -7.5), axis="y", bevel=0.3, marks=0)
    mark = shapely.ops.unary_union([sg.Point(0, 0).buffer(1.25, 24).difference(sg.Point(0, 0).buffer(1.0, 24)), sg.box(-3.1, -0.12, 3.1, 0.12)])
    m.mesh(on_deck(mark, 42.0, -12.3), "ink", shade="point")
    m.mesh(on_deck(sized(engraved("1407362", 2.1, 0.23, width=1.0, spacing=0.4), 13.0, 2.1), 37.3, 9.95), "inkmodel", shade="point")


#: The window of the frame counter, in (x, z)
FRAMES = shapely.affinity.translate(slot2d(5.55, 3.8, 0.3), -34.78, -3.35)

RELEASE = (-32.9, 7.45)
DIAL = (-54.4, 0.2)


def steps():
    """What stands on the deck on the winding side, in (x, z): the silver step and the black tray round the dial."""
    dial_ = sg.Point(*DIAL).buffer(13.9, 64)
    raised = sg.box(-49.3, -20, -16, 12.6).difference(dial_.buffer(0.3)).difference(sg.box(-60, -0.6, -32, 20))
    limit = sg.Polygon([(-20, 14.0), (-80, 14.0), (-80, -20), (-49.3, -20), (-41.0, -0.6), (-20, -0.6)])
    tray = dial_.union(sg.box(DIAL[0], -0.6, -30, 14.0)).intersection(limit)
    return raised, tray


def wind_side(m):
    platform(m)
    release(m)
    dial(m)
    lever(m)


def platform(m):
    """The deck rises by a step on the winding side; round the dial it carries a black tray and a wall."""
    dx, dz = DIAL
    tray = steps()[1]
    # The frame counter below its window
    m.mesh(on_deck(slot2d(5.7, 3.95, 0.2), -34.78, -3.35), "dial", shade="point")
    m.mesh(on_deck(sized(engraved("16", 1.65, 0.3, width=0.8, spacing=0.25), 2.05, 1.6), -33.4, -4.3, DECK + 0.03), "inkwhite", shade="point")
    m.mesh(on_deck(sg.box(-1.12, -0.27, 1.12, 0.27), -36.35, -3.03, DECK + 0.03), "inkwhite", shade="point")
    m.mesh(place(slab(tray, 1.3, edge=0.2), at=(0, DECK - 0.8, 0), matrix=UP), "strip")
    # The wall behind the dial. Outside it is rounder than the body, its front end is cut aslant
    edge = footprint(-1.35, left=LEFT).exterior

    def wall(y, inset, lean):
        count = 40 if m.hero else 12
        a = np.radians(np.linspace(162 + lean * 0.3, 291 - lean, count))
        back = np.radians(np.linspace(291 - lean, 172 + lean * 0.6, count))
        body = np.array([edge.intersection(sg.LineString([(dx, dz), (dx + 40 * math.cos(t), dz + 40 * math.sin(t))])).distance(sg.Point(dx, dz)) for t in a])
        bow = np.interp(np.degrees(a), [160, 173, 182, 195, 207, 222, 240, 260, 292], [17.0, 16.95, 16.77, 16.48, 16.01, 15.3, 14.9, 14.7, 14.7])
        r = np.minimum(body, bow) - inset
        line = [(r_ * math.cos(t), r_ * math.sin(t)) for r_, t in zip(r, a)] + [((13.7 + inset) * math.cos(t), (13.7 + inset) * math.sin(t)) for t in back]
        return [(dx + q[0], y, dz + q[1]) for q in line]

    rings = [wall(68.0, 0, 0), wall(70.3, 0, 4), wall(71.3, 0, 6.2), wall(71.75, 0.12, 7.6), wall(71.95, 0.3, 9)]
    m.mesh([walls(rings, 40), cap(rings[-1])], "strip")


def release(m):
    x, z = RELEASE
    at = (x, 0, z)
    # Black foot with the lamp of the self timer, silver switch ring above it, both drawn out to the finder
    foot = shapely.ops.unary_union([sg.Point(x, z).buffer(8.1, 48), sg.Polygon([(-32, 14.1), (-18.4, 14.1), (-18.4, 8.9), (-24.5, 6.6), (-32, 1.0)]), sg.box(-40.75, -0.2, -36, 3.0)])
    m.mesh(place(slab(foot, 4.35, edge=0.1), at=(0, DECK - 0.05, 0), matrix=UP), "button")
    # The mark that the speeds are set against
    m.mesh(lay(sg.Polygon([(-40.55, 0.6), (-38.7, 0.6), (-37.9, -0.05), (-40.55, -0.05)]), (0, 72.4, 0), (1, 0, 0), (0, 0, 1)), "inkwhite", shade="point")
    ring = shapely.ops.unary_union([sg.Point(x, z).buffer(8.55, 48), sg.Polygon([(-33, 13.9), (-27.5, 13.8), (-18.35, 13.1), (-18.4, 8.9), (-24.4, 6.5), (-32, 1.0)])]).buffer(-1.2).buffer(1.2, 8)
    m.mesh(place(slab(ring, 2.2, edge=0.25), at=(0, 72.42, 0), matrix=UP), "trim")
    glass = sg.Polygon([(-19.65, 12.85), (-25.5, 13.15), (-23.9, 8.2), (-21.7, 7.9), (-19.8, 8.7)]).buffer(-0.5).buffer(0.5, 4)
    m.mesh(place(slab(glass, 1.15, edge=0.25), at=(0, 74.6, 0), matrix=UP), "button")
    m.mesh(label(slot2d(4.3, 3.3, 0.2), (-26.25, 70.75, 14.08)), "box", shade="point")
    m.mesh(label(lettering("S", 2.15, "Archivo", wght=700), (-26.25, 70.7, 14.13)), "inkwhite", shade="point")
    m.mesh(label(slot2d(4.9, 1.5, 0.15), (-21.95, 71.65, 14.12)), "lamp", shade="point")
    # Polished collar with a satin top in two steps, a domed button in it, the thread for a cable
    m.turn([(8.1, 74.5), (8.1, 74.95), (8.4, 75.0), (8.4, 76.3)], "bright", at=at, axis="y", bevel=0, marks=0.2, shade="point")
    m.turn([(8.4, 76.3), (8.2, 76.5), (7.05, 76.62), (6.75, 76.92), (5.85, 77.2), (5.72, 77.1)], "trim", at=at, axis="y", bevel=0, marks=0.35, shade="point", smooth=20)
    m.turn([(5.72, 77.08), (5.3, 77.22), (3.6, 77.42), (1.95, 77.55)], "plastic", at=at, axis="y", bevel=0, marks=0, smooth=60, shade="point")
    m.turn([(2.05, 77.53), (1.9, 77.6), (1.45, 77.52), (1.3, 77.3)], "bright", at=at, axis="y", bevel=0, shade="point")
    m.turn([(1.3, 77.3), (1.3, 74.6), (0, 74.6)], "steel", at=at, axis="y", bevel=0, shade="point")
    if m.hero:
        for k in range(3):
            m.mesh(place(torus(1.3, 0.13, segments=16, sides=4), at=(x, 76.9 - 0.5 * k, z), axis="y"), "trim", shade="point")


def dial(m):
    x, z = DIAL
    at = (x, 0, z)
    m.turn([(12.1, 68.4), (12.1, 69.4)], "void", at=at, axis="y", bevel=0)
    m.turn([(12.0, 69.35), (12.3, 69.35), (12.45, 69.5), (12.45, 71.35), (11, 71.35)], "shoe", at=at, axis="y", bevel=0.1, marks=0.3)
    m.turn([(12.6, 71.4), (13.45, 71.4), (13.45, 73.2), (12.5, 73.2)], "shoe", at=at, axis="y", teeth=(80, 0.8, 71.15, 73.35, "v"), bevel=0.05)
    m.turn([(12.65, 73.05), (12.65, 73.95), (12.5, 74.1), (6.5, 74.1)], "dial", at=at, axis="y", bevel=0.08, marks=0.15)

    def spot(shape, angle, radius, turn, zone, lift=0.0):
        """Print on the dial. angle 90 is the front, 180 the side toward the finder."""
        shape = shapely.affinity.rotate(shape, turn, origin=(0, 0))
        t = math.radians(180 + angle)
        shape = shapely.affinity.translate(shape, radius * math.cos(t), radius * math.sin(t))
        v, n, f = flat(shape)
        m.mesh(place((v + [0, 0, LIFT + lift], n, f), at=(x, 74.1, z), axis="y"), zone, shade="point")

    # Evenly spaced from 1000 at the mark to 2 seconds. They read from the rim toward the hub
    speeds = ["1000", "500", "250", "125", "60", "30", "15", "8", "4", "2", "1"]
    for i, text in enumerate(speeds):
        angle = 180 + 19.72 * i
        shape = engraved(text, 2.1 if len(text) < 4 else 2.0, 0.3, width=0.78 if len(text) < 3 else 0.7, spacing=0.17)
        spot(shape, angle, 10.1 if len(text) < 3 else 9.9, angle, "inkwhite")
    spot(engraved("B", 2.1, 0.3, width=0.8), 428, 9.7, 428, "inkwhite")
    spot(engraved("2", 2.1, 0.3, width=0.78), 397, 9.7, 397, "inkorange")
    for ch, angle in (("A", 107.1), ("S", 99.4), ("A", 91.2)):
        spot(engraved(ch, 1.8, 0.26, width=0.95), angle, 9.4, angle + 90, "inkgreen")
    # Film speeds under a pale window
    a = np.radians(180 + np.linspace(118, 160, 16))
    pane_ = sg.Polygon([(12.0 * math.cos(t), 12.0 * math.sin(t)) for t in a] + [(9.1 * math.cos(t), 9.1 * math.sin(t)) for t in a[::-1]])
    v, n, f = flat(pane_, print=False)
    m.mesh(place((v + [0, 0, 0.02], n, f), at=(x, 74.1, z), axis="y"), "film", shade="point")
    spot(engraved("100", 1.7, 0.24, width=0.72, spacing=0.17), 136.8, 10.8, 136.8 + 90, "inkgreen", 0.02)
    spot(engraved("0", 1.7, 0.24, width=0.72), 153, 10.8, 153 + 90, "inkgreen", 0.02)
    for angle in (122, 129, 136, 142.5, 149, 155):
        spot(sg.Point(0, 0).buffer(0.15, 6), angle, 9.55, 0, "inkwhite", 0.02)
    spot(sg.box(-0.75, -0.15, 0.75, 0.15), 140.5, 8.1, 140.5, "inkgreen")

    # The hub turns with the wind lever
    m.turn([(6.4, 74.05), (6.4, 74.35), (7.3, 74.75), (7.45, 74.95), (7.45, 76.85), (5, 76.85)], "trim", at=at, axis="y", bevel=0.12, marks=0.4)
    m.turn([(7.1, 76.8), (7.15, 77.6), (6.95, 77.8), (0, 77.8)], "trim", at=at, axis="y", bevel=0.08, marks=0.5)
    for angle in (-1.9, 178.1):
        t = math.radians(angle)
        m.turn([(0.42, 0), (0, 0)], "void", at=(x - 5.0 * math.cos(t), 77.83, z + 5.0 * math.sin(t)), axis="y", bevel=0, segments=14)


#: The tip of the wind lever in (x, z), from its free end to the arm in front and back again
#: behind: the edge of its top, the hollow for the thumb below that and the lip at the bottom
TIP = (
    [(-19.7, -13.3), (-23.4, -12.2), (-27.7, -10.9), (-31.9, -9.9), (-34.7, -9.75), (-37.4, -9.6), (-39.8, -9.1), (-41.6, -7.9)],
    [(-19.35, -13.1), (-22.9, -12.0), (-27.5, -11.1), (-32.1, -10.6), (-35.5, -10.6), (-38.0, -10.4), (-40.0, -9.6), (-41.6, -8.2)],
    [(-19.2, -12.5), (-22.0, -10.9), (-27.1, -9.2), (-32.7, -8.5), (-36.0, -8.45), (-38.2, -8.6), (-40.2, -8.5), (-41.6, -7.9)],
    [(-48.6, -14.3), (-45.5, -15.4), (-41.4, -16.2), (-38.7, -16.2), (-34.6, -16.1), (-29.1, -16.0), (-24.2, -15.3), (-22.0, -14.6)],
)


def lever(m):
    x, z = DIAL
    arm = [(-47.0, 0.9), (-46.05, -2.2), (-44.45, -4.9), (-42.65, -6.7), (-41.35, -8.1), (-48.85, -14.15), (-51.0, -12.15), (-56.0, -8.7), (-59.7, -5.1)]
    shape = sg.Polygon(arm).union(sg.Point(x, z).buffer(7.3, 48)).buffer(-0.6).buffer(0.6, 6)
    m.mesh(place(slab(shape, 1.9, edge=0.25), at=(0, 74.95, 0), matrix=UP), "trim")
    # The plastic tip, hollowed for the thumb on the side toward the front
    count = 18 if m.hero else 8
    top, hollow, lip = (curve(q, count) for q in TIP[:3])
    behind = curve(TIP[3], count)

    def ring(y, ahead, inset, end="low"):
        """The outline at a height, drawn in by inset. Toward the arm the top drops a little."""
        line = np.vstack([ahead, behind, [(-20.1, -14.85), (-19.45, -14.45), (-19.1, -13.75)] if end == "low" else [(-20.2, -14.75), (-19.65, -14.4), (-19.4, -13.85)]])
        middle = np.array([-33.0, -13.0])
        d = middle - line
        line = line + d / np.linalg.norm(d, axis=1, keepdims=True) * inset
        fall = np.clip((-38.7 - line[:, 0]) / 6.3, 0, 1) * 0.95 * max(y - 75, 0) / 3
        return np.column_stack([line[:, 0], y - fall, line[:, 1]])

    rings = [ring(69.9, lip, 0.8), ring(70.15, lip, 0.2), ring(70.6, lip, 0), ring(71.2, lip * 0.8 + hollow * 0.2, 0), ring(72.4, lip * 0.35 + hollow * 0.65, 0), ring(74.2, hollow, 0)]
    rings += [ring(76.2, hollow * 0.7 + top * 0.3, 0), ring(77.5, top, 0, "top"), ring(77.85, top, 0.12, "top"), ring(78.05, top, 0.45, "top")]
    m.mesh([walls(rings, 35), cap(rings[-1]), cap(rings[0], -1)], "tip")


def shoe(m):
    """The hot shoe on its black wedge."""
    points = []
    for s in (-1, 1):
        points += [(CX + s * 9.85, 84.25, 5.2), (CX + s * 9.85, 84.25, -13.6), (CX + s * 12.7, 77.35, -15.72), (CX + s * 12.4, 76.2, -15.0), (CX + s * 9.7, 80, 5.6)]
    wedge = hull(points)
    wedge = soft(wedge, [e for e in wedge.edges() if e.center().Y > 83 or e.center().Z < -14 and e.center().Y > 78.5], 0.2)
    roof = [(-15.1, 70), (-15.1, 78.1), (8, 78.0 + (8 - BACK) * 9.2 / 32.55), (8, 70)]
    m.add(wedge - hull([(CX + x, y, z) for x in (-16, 16) for z, y in roof]), "box")
    c = CX + 0.15
    key = sg.Point(c, -4.6).buffer(3.85, 40).union(sg.box(c - 3.25, -13.75, c + 3.25, -4.6))
    m.mesh(place(slab(sg.box(c - 9.75, -13.0, c + 9.75, 5.0).difference(key), 1.25, edge=0.12), at=(0, 84.3, 0), matrix=UP), "shoe")
    m.mesh(place(slab(key.buffer(-0.12), 0.95, edge=0.1), at=(0, 83.95, 0), matrix=UP), "box")
    for px, pz, r, y in ((c, -4.6, 2.2, 85.05), (c + 1.95, -11.1, 0.97, 84.85), (c - 1.95, -11.1, 0.97, 84.85)):
        m.turn([(r, -0.3), (r, 0.1), (r - 0.15, 0.2), (0, 0.24)], "trim", at=(px, y, pz), axis="y", bevel=0.05, marks=0.6)
    # The floor is rolled over in front
    lip = block(c - 6.35, c + 5.65, 84.4, 85.72, 4.4, 5.4)
    m.add(soft(lip, [e for e in lip.edges() if e.center().Z > 5.3 and e.length > 5], 0.45), "shoe")
    for s in (-1, 1):
        # A lip with a bevelled edge over a wall that runs on behind
        rail = sg.Polygon([(9.75, 84.35), (10.1, 84.6), (10.1, 87.75), (9.45, 88.4), (6.45, 88.4), (6.45, 87.6), (9.05, 87.6), (9.05, 84.35)])
        rail = shapely.affinity.translate(shapely.affinity.scale(rail, s, 1, origin=(0, 0)), c)
        part = face_on(rail, -11.3, 4.4)
        m.add(soft(part, [e for e in part.edges() if e.center().Y > 87.7 and abs(e.center().Z + 3.45) > 7], 0.35), "shoe")
        m.add(hull([(c + s * x, y, z) for x in (9.12, 10.05) for y, z in ((84.4, -11), (87.9, -11), (87.7, -11.65), (85.2, -12.9), (84.4, -13.1))]), "shoe")
        # The end of the leaf spring closes the rail in front
        x0, x1 = sorted((c + s * 6.6, c + s * 9.1))
        m.add(block(x0, x1, 86.4, 87.5, 4.0, 4.3), "shoe")
        m.add(hull([(c + s * (x + k), y, z) for x, z in ((8.2, 4.0), (6.5, -9.7)) for k in (0, 0.22) for y in (85.75, 87.3)]), "bright")
        # Behind, the floor is folded down
        x0, x1 = sorted((c + s * 3.4, c + s * 9.0))
        tab = block(x0, x1, 84.35, 85.55, -13.85, -12.9)
        m.add(soft(tab, [e for e in tab.edges() if e.center().Y > 85.5 and e.center().Z < -13.8], 0.6), "shoe")


# -- Back ------------------------------------------------------------------


def eyepiece(m):
    """A flange for accessories on a narrower neck, with the window sunk into it."""
    x, y = 4.5, 65.85
    middle = y - 0.7
    hollow = block(x - 7.95, x + 7.95, middle - 5.4, middle + 5.4, -19, -15.7)
    foot = Pos(4.45, 64.9, -16.4) * extrude(RectangleRounded(23.3, 17.1, 1.6), amount=1.0)
    m.add(soft(foot, edges_in(foot, z=(-16.5, -16.3)), 0.3) - hollow, "plastic")
    m.add(Pos(x, y - 0.3, -18.6) * extrude(RectangleRounded(18.4, 14.6, 1.0), amount=2.6) - hollow, "plastic")
    ring = Pos(x, y, -19.4) * extrude(RectangleRounded(23.2, 15.6, 2.0), amount=1.1)
    ring -= hull([(x + sx * w, middle + sy * h, z) for sx in (-1, 1) for sy in (-1, 1) for w, h, z in ((8.5, 5.9, -19.45), (7.9, 5.35, -18.2))])
    ring = soft(ring, [e for e in ring.edges() if e.center().Z < -19.3], 0.5)
    m.add(ring, "plastic")
    m.mesh(place(well(15.8, 10.7, 3.4), at=(x, middle, -18.62), axis="-z"), "void")
    m.mesh(place(flat(sg.box(-7.9, -5.35, 7.9, 5.35), print=False), at=(x, middle, -15.8), axis="-z"), "eye")


def memo_holder(m):
    """The frame on the back that takes the end of a film box."""
    plate = sg.box(-21.0, 11.7, 32.5, 44.0).buffer(-0.8).buffer(0.8, 6)
    hole = sg.box(-9.5, 16.5, 22.3, 39.7).buffer(-0.4).buffer(0.4, 4)
    ring = face_on(plate.difference(hole), -17.2, -14.9)
    m.add(soft(ring, edges_in(ring, z=(-17.21, -17.19)), 0.3), "memo")
    m.mesh(place(flat(hole, print=False), at=(0, 0, -16.0), axis="z", matrix=np.diag([1.0, 1.0, -1.0])), "memo")
    # Raised middle, folded down to the wings with the rivets
    middle = sg.box(-14.0, 11.7, 27.0, 44.0).difference(hole.buffer(0.5))
    step = face_on(middle, -17.65, -17.0)
    m.add(soft(step, edges_in(step, z=(-17.66, -17.64)), 0.3), "memo")
    for px, py in ((29.6, 34.9), (-17.3, 34.4)):
        m.turn([(1.72, 0.03), (1.5, 0.03)], "void", at=(px, py, -17.2), axis="-z", bevel=0, segments=30, shade="point")
        m.turn([(1.58, 0.05), (1.5, 0.2), (0, 0.3)], "button", at=(px, py, -17.2), axis="-z", bevel=0, segments=30, shade="point")


# -- Lettering -------------------------------------------------------------

CANON = [
    # Centre lines, traced from the front view, in mm from the middle of the word
    [(-10.56, 0.08), (-8.58, 1.46), (-9.16, 2.01), (-9.93, 2.39), (-11.31, 2.56), (-12.27, 2.36), (-13.13, 1.92), (-13.79, 1.28), (-14.2, 0.51), (-14.33, -0.33), (-14.16, -1.17), (-13.71, -1.93), (-13.01, -2.53), (-12.14, -2.94), (-11.16, -3.11), (-10.17, -3.02), (-9.3, -2.64), (-8.48, -1.99)],
    [(-5.62, 0.85), (-3.27, 0.87), (-2.76, 0.43), (-1.83, -3.07)],
    [(-0.69, 0.88), (0.18, 0.84), (0.22, -3.07)],
    [(0.27, -0.01), (0.92, 0.52), (1.76, 0.81), (2.79, 0.88), (3.31, 0.67), (3.52, 0.13), (3.54, -3.05)],
    [(10.52, 0.88), (11.41, 0.83), (11.46, -3.07)],
    [(11.5, -0.01), (12.15, 0.52), (12.99, 0.81), (14.02, 0.88), (14.52, 0.67), (14.71, 0.13), (14.72, -3.05)],
]

AE1 = [
    [(-49.11, 61.57), (-45.03, 61.59), (-45.03, 60.7), (-45.75, 60.7), (-45.75, 57.34), (-45.03, 57.34), (-45.03, 56.55), (-47.25, 56.54), (-47.25, 58.37), (-49.2, 58.36), (-49.54, 57.32), (-48.6, 57.32), (-48.6, 56.53), (-52.21, 56.51), (-52.21, 57.28), (-51.08, 57.29)],
    [(-47.95, 60.73), (-47.2, 60.74), (-47.2, 59.2), (-48.6, 59.19)],
    [(-43.68, 61.58), (-38.28, 61.61), (-38.28, 60.23), (-39.24, 60.22), (-39.24, 60.77), (-41.56, 60.75), (-41.56, 59.49), (-40.06, 59.5), (-40.06, 58.59), (-41.56, 58.58), (-41.56, 57.28), (-39.24, 57.29), (-39.24, 57.77), (-38.28, 57.78), (-38.28, 56.54), (-43.68, 56.51), (-43.68, 57.3), (-43.01, 57.3), (-43.01, 60.71), (-43.68, 60.71)],
    [(-37.38, 59.51), (-35.74, 59.52), (-35.73, 58.53), (-37.37, 58.52)],
    [(-35.19, 61.56), (-32.66, 61.56), (-32.66, 57.3), (-31.65, 57.3), (-31.65, 56.44), (-35.27, 56.44), (-35.27, 57.31), (-34.37, 57.32), (-34.37, 60.64), (-35.19, 60.64)],
]


def names(m):
    wide = 0.9
    word = [sg.LineString(line).buffer(wide / 2, 6) for line in CANON]
    word.append(shapely.affinity.scale(sg.Point(0, 0).buffer(1, 24), 2.1, 1.3).exterior.buffer(wide / 2, 6))
    word[-1] = shapely.affinity.translate(word[-1], -4.63, -1.77)
    word.append(shapely.affinity.translate(sg.Point(0, 0).buffer(2.0, 24).exterior.buffer(wide / 2, 6), 7.29, -1.11))
    word = shapely.affinity.scale(shapely.ops.unary_union(word), 0.985, 0.985, origin=(0, 0))
    lean = (0, 1, -0.4 / 12.65)
    m.mesh(lay(word, (3.74, 71.4, 28.352), (1, 0, 0), lean), "inkmaker", shade="point")
    m.mesh(lay(sg.Point(0, 0).buffer(0.6, 12), (3.9, 66.75, 28.5), (1, 0, 0), lean), "red", shade="point")
    # The model name is an outline only
    model = shapely.ops.unary_union([sg.LinearRing(line).buffer(0.14, join_style=2) for line in AE1])
    model = shapely.affinity.affine_transform(model, [0.9927, 0, 0, 0.9922, -0.161, 0.23])
    m.mesh(label(model, (0, 0, FRONT)), "inkmodel", shade="point")


# -- Underneath ------------------------------------------------------------


def underside(m):
    # Tripod thread
    m.turn([(4.55, 0), (4.55, 0.12), (4.35, 0.25), (3.5, 0.25), (3.2, 0.0)], "bright", at=(-2.3, 0, 4.4), axis="-y", bevel=0.06, marks=0.6)
    thread = [(3.2, 0.0)]
    for i in range(5 if m.hero else 0):
        thread += [(3.45, -0.35 - i * 1.1), (3.0, -0.9 - i * 1.1)]
    m.turn([*thread, (3.0, -5.6)], "steel", at=(-2.3, 0, 4.4), axis="-y", bevel=0, segments=40, shade="point")
    m.turn([(3.4, -5.5), (0, -5.5)], "void", at=(-2.3, 0, 4.4), axis="-y", bevel=0, segments=24)
    # Cover of the winding shaft with its coin slot
    m.turn([(8.45, 0.03), (8.15, 0.03)], "cut", at=(-55.3, 0, 0.4), axis="-y", bevel=0)
    m.turn([(8.2, -0.2), (8.2, 0.12), (0, 0.12)], "base", at=(-55.3, 0, 0.4), axis="-y", bevel=0.05, marks=0.8)
    if not m.hero:
        return
    coin = sg.Point(0, -12.0).buffer(12.55, 48).intersection(sg.Point(0, 12.0).buffer(12.55, 48))
    for shape, zone, lift in ((shapely.affinity.scale(coin, 1.4, 1.0), "cut", 0.14), (shapely.affinity.scale(coin, 1.15, 0.4), "void", 0.16)):
        shape = shapely.affinity.translate(shapely.affinity.rotate(shape, -12.8, origin=(0, 0)), -55.7, -0.1)
        m.mesh(lay_under(shape, -lift), zone, shade="point")
    m.turn([(1.75, 0.02), (1.35, 0.05), (1.3, -2.5), (0, -2.5)], "void", at=(-67.1, 0, -6.8), axis="-y", bevel=0, segments=28)
    for x, z, turn in ((-67.85, 4.2, 12), (66.3, -6.6, 40)):
        m.mesh(place(screw(1.25, height=0.22, cross=True, turn=turn, dome=0.1, countersunk=True), at=(x, 0.02, z), axis="-y"), "bright", shade="point")
        m.mesh(place(flat(disc2d(1.36, inner=1.25), print=False), at=(x, -0.02, z), axis="-y"), "cut", shade="point")
    # Rewind button in its hollow
    m.turn([(2.15, -0.5), (2.15, -0.12), (1.9, 0.05), (1.7, 0.1)], "button", at=(-35.8, 0, -6.2), axis="-y", bevel=0.05, segments=32, shade="point")
    m.turn([(1.7, -0.5), (1.7, 2.75), (1.45, 3.1), (0, 3.2)], "plastic", at=(-35.8, 0, -6.2), axis="-y", bevel=0.15, segments=32, shade="point")
    m.turn([(0.4, 0), (0, 0)], "inkwhite", at=(-36.3, -3.2, -6.2), axis="-y", bevel=0, segments=12)
    m.mesh(label(engraved("CANON", 1.75, 0.22, width=1.12, spacing=0.36), (-18.1, 0, -7.7), "-y"), "inkmakerbase", shade="point")
    m.mesh(label(engraved("JAPAN", 1.75, 0.22, width=1.05, spacing=0.34), (-17.9, 0, -10.5), "-y"), "cut", shade="point")
    # Contacts for the winder
    m.mesh(lay_under(shapely.affinity.translate(slot2d(4.5, 7.6, 2.25), 62.3, -0.5), -0.02), "cut", shade="point")
    m.mesh(lay_under(shapely.affinity.translate(slot2d(4.2, 7.3, 2.1), 62.3, -0.5), -0.04), "button", shade="point")
    for z in (1.2, -2.05):
        m.turn([(1.2, 0), (1.2, 0.12), (0, 0.16)], "bright", at=(62.3, -0.03, z), axis="-y", bevel=0.04, segments=24)


def lay_under(shape, y):
    """A flat shape drawn in (x, z), facing down."""
    v, _, f = flat(shape, print=False)
    return _outward(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), np.tile([0.0, -1.0, 0], (len(v), 1)), f)


# -- Lens ------------------------------------------------------------------


def lens(m):
    at = (CX, CY, 0)
    barrel(m, at)
    scales(m, at)
    front_of_lens(m, at)
    unlock_block(m)


def scooped(radius, centres, wide, depth, z0, lines):
    """A ring with round scoops milled into its rim, only at the given angles. lines: (r, z) upward from z0."""
    angles, sink = [], []
    for c in centres:
        for t in np.linspace(-1, 1, 8):
            angles.append(c + t * wide / 2)
            sink.append(depth * (1 - t * t))
    taken = np.array(sorted(centres))
    for a in np.arange(0, 360, 4.0):
        if np.min(np.abs((taken - a + 180) % 360 - 180)) > wide / 2 + 0.6:
            angles.append(a)
            sink.append(0.0)
    order = np.argsort(np.mod(angles, 360))
    turn, sink = np.radians(np.mod(angles, 360)[order]), np.array(sink)[order]
    rings = []
    for r, z, cut in [(radius, z0, False), *((r, z, True) for r, z in lines)]:
        rr = np.minimum(r, radius - sink) if cut else np.full(len(turn), r)
        rings.append(np.column_stack([rr * np.cos(turn), rr * np.sin(turn), np.full(len(turn), z)]))
    return walls(rings, 38)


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


def barrel(m, at):
    m.turn([(29.9, 26.8), (30.5, 26.9), (30.5, 31.35), (30.1, 31.45)], "barrel", at=at, bevel=0.12, marks=0.15)
    m.turn([(29.6, 27.2), (29.6, 59.8)], "void", at=at, bevel=0, segments=72)
    if m.hero:
        # The aperture ring is scooped all round but for the figures
        m.turn([(30.0, 32.3), (30.9, 32.4), (30.9, 33.8), (31.1, 33.95), (31.1, 34.3)], "ring", at=at, bevel=0.1)
        centres = [(75.4 - 4.5 * k) for k in range(58)]
        m.mesh(place(scooped(31.1, centres, 2.6, 0.65, 34.3, [(31.1, 34.3), (31.1, 39.3), (30.85, 39.9), (30.55, 40.5), (29.6, 40.55)]), at=at), "ring", shade="point")
        a = math.radians(161.9)
        spot = np.array([CX + 30.75 * math.cos(a), CY + 30.75 * math.sin(a), 37.2])
        turn = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
        m.mesh(place(lathe([(3.0, 0), (2.7, 0.42), (1.65, 0.45), (1.6, -0.2)], segments=40, bevel=0.15), at=spot, matrix=turn), "ring", shade="point")
        m.mesh(place(lathe([(1.6, 0), (1.3, 0)], segments=24, bevel=0), at=spot, matrix=turn), "void", shade="point")
        m.mesh(place(lathe([(1.25, -0.1), (1.25, 0.85), (0.9, 1.15), (0, 1.2)], segments=28, bevel=0.12), at=spot, matrix=turn), "barrel", shade="point")
    else:
        m.turn([(30.0, 32.3), (30.9, 32.4), (30.9, 39.4), (30.55, 40.5), (29.6, 40.5)], "ring", at=at, segments=48)
    m.turn([(29.6, 40.65), (29.85, 40.7), (29.85, 44.2), (29.5, 44.25)], "barrel", at=at, bevel=0.08, marks=0.1)
    m.turn([(29.4, 44.75), (29.85, 44.8), (29.85, 51.15), (30.1, 51.2)], "barrel", at=at, bevel=0.08, marks=0.1)
    if m.hero:
        m.mesh(place(pyramids(31.0, 51.25, 58.9, 90, 4, 0.6), at=at), "grip", shade="point")
        m.turn([(29.9, 51.15), (30.25, 51.25)], "grip", at=at, bevel=0)
    else:
        m.turn([(30.1, 51.2), (30.7, 51.3), (30.7, 58.8), (30.3, 58.9)], "grip", at=at, segments=48)
    m.turn([(30.15, 58.9), (30.3, 59.0), (30.3, 59.55), (30.05, 60.0), (28.6, 60.05), (28.4, 59.3)], "ring", at=at, bevel=0.12, marks=0.2)
    m.turn([(28.9, 59.45), (26.7, 59.45)], "void", at=at, bevel=0)
    # Screws and the red dot of the bayonet on the rear part
    for angle, z, r in ((-19.0, 28.8, 1.55), (109.9, 28.85, 1.55)):
        a = math.radians(angle)
        turn = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
        spot = np.array([CX + 30.48 * math.cos(a), CY + 30.48 * math.sin(a), z])
        m.mesh(place(screw(r, height=0.16, cross=True, turn=angle, dome=0.08), at=spot, matrix=turn), "button", shade="point")
    a = math.radians(21.0)
    turn = np.column_stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]])
    spot = (CX + 30.3 * math.cos(a), CY + 30.3 * math.sin(a), 29.2)
    dome = [(1.75 * math.cos(t), 1.3 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 8)]
    m.mesh(place(lathe(dome, segments=28, bevel=0, smooth=180), at=spot, matrix=turn), "red", shade="point")


def scales(m, at):
    def place_for(metres):
        """Where a distance stands on the focus ring, by the thread of its helicoid."""
        return 90.3 - 77 / (metres - 0.093)

    feet = [(place_for(f * 0.3048), t) for f, t in ((2, "2"), (2.5, "2.5"), (3, "3"), (3.5, "3.5"), (4, "4"), (5, "5"), (7, "7"), (10, "10"), (15, "15"), (30, "30"))]
    metres = [(place_for(q), t) for q, t in ((0.6, "0.6"), (0.7, "0.7"), (0.8, "0.8"), (1, "1"), (1.2, "1.2"), (1.5, "1.5"), (2, "2"), (3, "3"), (5, "5"), (10, "10"))]
    figures(m, at, 29.85, 49.0, [*feet, (100.7, "ft")], 2.35, "inkgreen", stroke=0.31, width=0.85, spacing=0.2)
    figures(m, at, 29.85, 46.3, [*metres, (90.3, "∞"), (100.6, "m")], 2.35, "inkcream", stroke=0.32, width=0.85, spacing=0.2)
    depth = [(4.15, "4"), (8.3, "8"), (11.8, "11"), (16.7, "16"), (23.5, "22")]
    both = [(90 + s * a, t) for a, t in depth for s in (-1, 1)]
    figures(m, at, 29.85, 41.75, both, 1.75, "inkcream", stroke=0.24, width=0.78, spacing=0.18)
    dashes(m, at, 29.85, 43.55, [a for a, _ in both], 1.0, "inkcream", width=0.26)
    dashes(m, at, 29.85, 42.45, [90], 3.4, "inkorange", width=0.42)
    m.mesh(place(around(sg.Point(0, 0).buffer(0.32, 8), 29.85, 43.2, at_angle=95.3), at=at), "red", shade="point")
    figures(m, at, 29.85, 42.1, [(21.8, "50mm")], 2.5, "inkgreen", stroke=0.36, width=1.15, spacing=0.26)
    figures(m, at, 29.85, 42.3, [(-90.2 + 4.07 * (i - 3), ch) for i, ch in enumerate("2638415")], 2.2, "inkmodellens", stroke=0.26, width=0.9)
    stops = [(90.9, "1.8"), (98.5, "2.8"), (104.4, "4"), (110.4, "5.6"), (116.3, "8"), (122.2, "11"), (128.2, "16"), (134.5, "22")]
    figures(m, at, 31.1, 36.9, stops, 2.5, "inkcream", stroke=0.34, width=0.62, spacing=0.16)
    figures(m, at, 31.1, 36.9, [(150.5, "A")], 2.7, "inkgreen", stroke=0.32, width=0.9)


def front_of_lens(m, at):
    # Rim with its filter thread, name ring, funnel, all cut in one walk from outside to the glass
    m.turn([(27.0, 59.4), (27.4, 60.0), (27.4, 60.85), (27.15, 61.1), (27.15, 62.3), (26.95, 62.5), (26.15, 62.5), (25.95, 62.3)], "ring", at=at, bevel=0.08, marks=0.1)
    # The notch that a lens hood locks into
    m.add(Pos(CX, CY, 61.95) * Rot(0, 0, 90.5) * Pos(26.6, 0) * Box(1.2, 1.1, 1.2), "void", shade="point")
    thread = [(25.95, 62.3)]
    for i in range(4 if m.hero else 0):
        z = 62.2 - i * 0.55
        thread += [(26.1, z - 0.14), (25.75, z - 0.42)]
    m.turn([*thread, (25.6, 60.0), (24.0, 59.75)], "funnel", at=at, bevel=0, marks=0.2)
    slope = (59.9 - 58.85) / (24.1 - 19.0)
    m.turn([(24.2, 59.6), (24.1, 59.9), (19.0, 58.85)], "nameplate", at=at, bevel=0, marks=0.1)
    steps = [(19.0, 58.85)]
    for i in range(7 if m.hero else 0):
        r, z = 19.0 - i * 0.53, 58.85 - i * 0.363
        steps += [(r - 0.02, z - 0.3), (r - 0.5, z - 0.3)]
    m.turn([*steps, (15.3, 56.3), (15.0, 56.25)], "funnel", at=at, bevel=0, marks=0.3, smooth=20)
    m.turn([(15.0, 56.25), (14.9, 55.4), (14.55, 55.2), (14.5, 54.9)], "ring", at=at, bevel=0.05)
    m.lens(Glass(at=(CX, CY, 55.0), radius=14.7, bulge=2.4, depth=49, iris=11.0, blades=5, coats=("#c49464", "#b48062", "#424452"), strength=0.9))
    letters = [
        ("ink", "LENSMADEINJAPAN", (-161.5, -167.5, -172.6, -178.6, 169.9, 163.2, 156.6, 150.4, 141.2, 135.6, 125.0, 118.8, 113.2, 108.0, 102.4)),
        ("maker", "CANONLENS", (60.5, 54.7, 49.0, 42.0, 35.1, 25.2, 20.2, 14.9, 8.2)),
        ("model", "FD50mm1:1.8", (-4.2, -10.6, -23.3, -29.4, -36.1, -42.7, -51.2, -56.7, -61.4, -64.7, -68.3)),
        ("maker", "CANON", (-111.3, -117.6, -123.4, -129.9, -136.8)),
    ]
    zone = {"ink": "inkwhite", "maker": "inkmakerlens", "model": "inkmodellens"}
    tilt = math.degrees(math.atan(slope))
    for kind, word, angles in letters:
        ring = [ring_text(engraved(ch, 2.2, 0.3, width=1.12), 21.35, 58.85 + (21.35 - 19.0) * slope, at_angle=angle, tilt=tilt) for ch, angle in zip(word, angles)]
        m.mesh(place(merge(ring), at=at), zone[kind], shade="point")


def unlock_block(m):
    """The black block with the silver button that releases the lens."""
    outer = [(-59.3, 30.2), (-59.2, 32.3), (-57.7, 33.0), (-55.9, 33.7), (-54.0, 34.1), (-52.0, 34.3), (-50.0, 34.2), (-49.0, 33.4), (-48.6, 32.1), (-36.4, 32.1), (-35.6, 33.6), (-34.6, 34.5), (-33.2, 34.7), (-31.1, 34.6), (-28.0, 33.4), (-25.3, 31.9), (-24.0, 30.4)]
    arc = [(a, 29.7) for a in np.linspace(-24, -59.3, 14)]
    shape = sg.Polygon(polar(outer + arc, (CX, CY))).buffer(-0.5).buffer(0.5, 5)
    m.mesh(place(slab(shape, 5.2, edge=0.35), at=(0, 0, 28.0)), "plastic")
    # Its upper edge is bevelled toward the front
    knob = hull([(*polar([(a, r)], (CX, CY))[0], z) for a in (-47.2, -42.5, -37.8) for r, z in ((31.0, 28.8), (34.0, 28.8), (34.0, 32.45), (32.7, 32.8), (31.0, 32.8))])
    m.add(soft(knob, knob.edges().filter_by(lambda e: e.length > 2.5), 0.15), "trim")
    m.add(face_on(sg.Polygon(polar([(-48.9, 31.5), (-48.9, 33.3), (-43, 33.3), (-36.2, 33.3), (-36.2, 31.5)], (CX, CY))), 28.0, 28.7), "plastic")
