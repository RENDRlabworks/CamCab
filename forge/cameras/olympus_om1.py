"""
Olympus OM-1 (1973), silver chrome, with the F.Zuiko Auto-S 50 mm f/1.8.

Measured from ten photos whose viewpoints were solved together: a three-quarter view of the
whole camera with this lens, one straight from above, and four studio views each (front, back,
top and base) of two more copies.
"""

from kit import *
from kit import _outward
from parts import *

ZONES = {
    "chrome": "chrome#d9d9e1",
    "base": "chrome-clean#ced1d6",
    "bright": "chrome-bright#dadbe1",
    "turned": "chrome-turned",
    "satin": "steel",
    "skin": "leatherette@0.85*0.5#1e1f24",
    "paint": "enamel-new#1c1820",
    "seam": "matte-black",
    "plastic": "plastic-smooth~0.68#0d1213",
    "tip": "matte-black~0.83#0e1214",
    "dial": "matte-black#333d3d",
    "cream": "enamel-white#e6d3b0",
    "red": "enamel-red",
    "window": "window",
    "screen": "frosted#6f6864",
    "hollow": "void",
    "socket": "brass#cdbd92",
    "ring": "aluminium#d2d2d8",
    "crease": "chrome#85888c",
    "lens": "lens-black",
    "grip": "rubber",
    "funnel": "lens-black",
    "nameplate": "gloss-black#373438",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkstamp": "ink-black#55585a",
    "inkmodelside": "ink-grey#5e6263",
    "inkred": "ink-red",
    "inkblue": "ink-blue#2b6a8c",
    "lensink": "ink-black",
    "dialink": "ink-white",
    "dialyellow": "ink-yellow#e3c64a",
    "inkcream": "ink-white#e9dfc4",
    "inkorange": "ink-orange#f07a2a",
    "inkgreen": "ink-green#3fa564",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
    "markmodel": "enamel-white",
}

FACTORY = "chrome"
BLACK = "enamel-new"
ROLES = {
    "metal": ["chrome", "crease", "base"],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmodel", "inkstamp"],
    "skin": ["skin"],
    "barrel": [],
    "barrel-ink": ["inkmakerlens", "inkmodellens"],
}

AX, AY = 5.65, 30.4  # the lens axis, which is also the middle of the prism
DECK = 64.4  # height of the top plate
APRON = 28.4  # depth of the chrome front around the mount
STRIP, SKIN, BAND, PLATE = 4.4, 7.4, 48.5, 51.7  # heights of the layers of the body

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def build(m):
    shell(m)
    prism(m)
    housing(m)
    front(m)
    lugs(m)
    wind_side(m)
    speed_dial(m)
    rewind_side(m)
    back(m)
    underneath(m)
    lens(m)


# -- Helpers ---------------------------------------------------------------


def footprint(inset, y0, y1):
    """A slice of the body: gently bowed front and back, and ends that run to a blunt point."""
    a, b, c, f = 65.0 - inset, 14.15 - inset, 69.25 - inset, 15.5 - inset
    face = make_face(
        [
            ThreePointArc((-a, b), (0, f), (a, b)),
            Line((a, b), (c, 0)),
            Line((c, 0), (a, -b)),
            ThreePointArc((a, -b), (0, -f), (-a, -b)),
            Line((-a, -b), (-c, 0)),
            Line((-c, 0), (-a, b)),
        ]
    )
    face = fillet([v for v in face.vertices() if abs(v.X) < a + 0.1], 6.5 - inset)
    face = fillet([v for v in face.vertices() if abs(v.X) > c - 0.1], 6.0)
    return extrude(Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * face, amount=y1 - y0)


def laid(m, outline, y0, y1, zone, edge=0.2, steps=2, **options):
    """A flat piece drawn in (x, z), lying on the camera from height y0 to y1."""
    m.mesh(place(slab(outline, y1 - y0, edge=edge, steps=steps), at=(0, y0, 0), matrix=UP), zone, **options)


def standing(m, x, z, profile, zone, *, teeth=None, **options):
    """A turned part on the top plate. Its profile is (radius, height above the plate)."""
    m.turn(profile, zone, at=(x, DECK, z), axis="y", teeth=teeth, **options)


def aim(direction, up=(0, 1, 0)):
    """The turn that points the +Z of a part some other way."""
    z = np.asarray(direction, float) / np.linalg.norm(direction)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


def spun(m, at, direction, profile, zone, *, marks=0.5, shade="atlas", **options):
    """A turned part about any axis."""
    r = aim(direction)
    m.mesh(place(lathe(profile, **options), at=at, matrix=r), zone, shade=shade, turned=(np.asarray(at, float), r[:, 2], marks))


def curve(points, closed=False, steps=6):
    """A smooth line through some points."""
    p = [points[-1], *points, points[0], points[1]] if closed else [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3) for k in range(len(b))))
    return out if closed else [*out, points[-1]]


def wire(points, radius, sides=8, closed=True):
    """Round wire bent along a line in space."""
    p = np.asarray(points, float)
    ahead = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed:
        ahead[0], ahead[-1] = p[1] - p[0], p[-1] - p[-2]
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    normal = np.linalg.svd(p - p.mean(0))[2][2]  # wire bends in one plane
    side = np.cross(ahead, normal)
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    ring = np.cos(a)[None, :, None] * side[:, None] + np.sin(a)[None, :, None] * normal[None, None]
    v = (p[:, None] + ring * radius).reshape(-1, 3)
    n = ring.reshape(-1, 3)
    f = []
    for i in range(len(p) if closed else len(p) - 1):
        for k in range(sides):
            a0, a1 = i * sides + k, i * sides + (k + 1) % sides
            b0, b1 = ((i + 1) % len(p)) * sides + k, ((i + 1) % len(p)) * sides + (k + 1) % sides
            f += [(a0, a1, b1), (a0, b1, b0)]
    f = np.array(f)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    wrong = np.einsum("ij,ij->i", face, n[f].mean(1)) < 0
    f[wrong] = f[wrong][:, [0, 2, 1]]
    return v, n, f


def rim(points, radius):
    """Rounds the corners of an outline that is drawn with straight and curved sides."""
    return sg.Polygon(points).buffer(-radius, 8).buffer(radius, 8)


def pressed(points, radius, smooth=20, steps=4):
    """
    The hull of some points as pressed sheet metal: every edge has a small radius, and faces
    that meet at less than `smooth` degrees flow into one curved face.
    """
    p = np.asarray(points, float)
    h = ConvexHull(p)
    faces = {}
    for row, corners in zip(h.equations, h.simplices):
        faces.setdefault(tuple(np.round(row, 3)), set()).update(int(c) for c in corners)
    normal = [np.array(k[:3]) / np.linalg.norm(k[:3]) for k in faces]
    offset = [k[3] for k in faces]
    loops = []
    for n, corners in zip(normal, faces.values()):
        c = list(corners)
        u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
        u /= np.linalg.norm(u)
        q = p[c] - p[c].mean(0)
        loops.append([c[i] for i in np.argsort(np.arctan2(q @ np.cross(n, u), q @ u))])
    at = {i: [f for f, loop in enumerate(loops) if i in loop] for i in range(len(p))}
    core = {i: np.linalg.lstsq(np.array([normal[f] for f in fs]), np.array([-offset[f] - radius for f in fs]), rcond=None)[0] for i, fs in at.items() if fs}
    # Faces that share an edge, and which of those edges disappear
    edges = {}
    for f, loop in enumerate(loops):
        for a, b in zip(loop, loop[1:] + loop[:1]):
            edges.setdefault((min(a, b), max(a, b)), []).append(f)
    gentle = {e: normal[fs[0]] @ normal[fs[1]] > math.cos(math.radians(smooth)) for e, fs in edges.items()}
    shade = {}
    for i, fs in at.items():
        for f in fs:
            group, todo = {f}, [f]
            while todo:
                g = todo.pop()
                for e, pair in edges.items():
                    if i in e and g in pair and gentle[e]:
                        other = pair[0] if pair[1] == g else pair[1]
                        if other not in group:
                            group.add(other)
                            todo.append(other)
            total = sum(normal[g] for g in group)
            shade[i, f] = total / np.linalg.norm(total)
    v, n, t = [], [], []

    def patch(points_, normals_):
        base = len(v)
        v.extend(points_)
        n.extend(normals_)
        for k in range(1, len(points_) - 1):
            t.append((base, base + k, base + k + 1))

    unit = lambda q: q / np.linalg.norm(q)
    for f, loop in enumerate(loops):
        patch([core[i] + radius * normal[f] for i in loop], [shade[i, f] for i in loop])
    for (i, j), (f, g) in edges.items():
        k = 1 if gentle[i, j] else steps
        for s0 in range(k):
            a, b = s0 / k, (s0 + 1) / k
            turn = [unit(normal[f] * (1 - q) + normal[g] * q) for q in (a, b)]
            look = [[unit(shade[c, f] * (1 - q) + shade[c, g] * q) for q in (a, b)] for c in (i, j)]
            patch([core[i] + radius * turn[0], core[j] + radius * turn[0], core[j] + radius * turn[1], core[i] + radius * turn[1]], [look[0][0], look[1][0], look[1][1], look[0][1]])
    for i, fs in at.items():
        if not fs:
            continue
        middle = unit(sum(normal[f] for f in fs))
        for (a, b), (f, g) in edges.items():
            if i in (a, b):
                k = 1 if gentle[a, b] else steps
                for s0 in range(k):
                    q = [unit(normal[f] * (1 - x) + normal[g] * x) for x in (s0 / k, (s0 + 1) / k)]
                    patch([core[i] + radius * middle, core[i] + radius * q[0], core[i] + radius * q[1]], [middle, *q])
    return _outward(np.array(v), np.array(n), np.array(t))


# -- Body ------------------------------------------------------------------


def shell(m):
    # Both ends have an upright groove: for the hinge at one, for the edge of the door at the other
    grooves_ = block(-75, -67.4, -1, 60, -2.4, 1.3) + block(67.5, 75, 4.5, 56.6, -0.2, 2.8)

    base = footprint(0, 0, STRIP)
    base = soft(base, edges_at(base, 0), 0.6)
    if m.hero:
        base = soft(base, edges_at(base, STRIP), 0.15)
    # The door reaches down into the plate at the corner of its latch
    dip = sg.Polygon([(41.6, 5), (41.6, 4.35), (43.9, 2.1), (58.2, 2.1), (60.6, 4.35), (60.6, 5)])
    base -= face_on(dip, -20, -13.0)
    for x, z, r, deep in UNDERSIDE:
        base -= Pos(x, 0, z) * Rot(90, 0, 0) * Cylinder(r, deep * 2)
    m.add(base, "base")

    m.add(footprint(0.75, 2.2, 53.4) - grooves_, "seam")
    low = footprint(0.18, STRIP + 0.12, SKIN)
    low += footprint(0.18, 2.3, STRIP + 0.4) & face_on(sg.Polygon([(42.0, 5), (44.1, 2.35), (58.0, 2.35), (60.2, 5)]), -20, -13.0)
    m.add(soft(low, edges_at(low, SKIN), 0.12) - grooves_, "paint")
    m.add(footprint(0.3, SKIN - 0.1, BAND + 0.1) - grooves_, "skin")
    high = footprint(0.18, BAND, PLATE - 0.12)
    high += footprint(0.18, BAND + 1, 56) & face_on(sg.Polygon([(-70, 50), (-70, 52.6), (34.2, 52.6), (37.3, 55.35), (70, 55.35), (70, 50)]), -20, -0.3)
    high = soft(high, [e for e in high.edges() if e.bounding_box().min.Y > PLATE - 0.2 and e.bounding_box().max.Z < 0.1], 0.35)
    m.add(high - grooves_, "paint")

    # Top plate, with a ledge milled along its front and back edges that runs out at the round corners
    top = footprint(0, PLATE, DECK)
    top = soft(top, edges_at(top, DECK), 1.3)
    top -= face_on(sg.Polygon([(-71, 51), (-71, 52.95), (34.0, 52.95), (37.0, 55.7), (71, 55.7), (71, 51)]), -20, 0)
    top -= block(66.9, 75, 51, 56.7, -5, 2.8) + block(-75, -67.4, 51, 52.95, -5, 1.4)
    ledge = DECK - 1.55
    top -= block(-70, 70, ledge, 70, 13.95, 20) + block(-70, 70, ledge, 70, -20, -13.45)
    long = lambda e: e.bounding_box().max.X - e.bounding_box().min.X > 90
    top = soft(top, [e for e in edges_at(top, DECK) if long(e)], 0.35)
    top = soft(top, [e for e in edges_at(top, ledge) if long(e) and abs(e.center().Z) > 14.0], 0.4)
    top -= block(AX - 8.1, AX + 8.4, 54.3, 66, -20, -8.5)
    m.add(top, "chrome")

    # Hinge pin with its bright ends, and the round edge of the door
    at = (-68.9, 0, 0.06)
    m.turn([(1.2, 5.8), (1.2, 51.2)], "paint", at=at, axis="y", bevel=0, segments=20)
    m.turn([(1.0, 4.45), (1.22, 4.6), (1.22, 5.7), (1.0, 5.9)], "bright", at=at, axis="y", bevel=0.06, segments=20)
    m.turn([(1.0, 51.0), (1.25, 51.15), (1.25, 52.3), (1.0, 52.55), (0.62, 52.55), (0.5, 52.35), (0, 52.35)], "bright", at=at, axis="y", bevel=0.06, segments=20)
    m.turn([(0, 4.6), (0.85, 4.6), (1.02, 4.8), (1.02, 56.0), (0.85, 56.25), (0, 56.25)], "paint", at=(68.95, 0, 0.9), axis="y", bevel=0.05, segments=20)
    m.add(block(67.2, 68.9, 4.8, 56.1, -0.4, 0.9), "paint")


# -- Prism -----------------------------------------------------------------


FACE = (62.8, 28.25), (69.45, 27.6)
"""The plane of the name plate on the prism: height and depth of its lower and upper edge."""


def on_face(x, y, lift=0.0):
    """A point on the name plate."""
    (y0, z0), (y1, z1) = FACE
    return (x, y, z0 + (z1 - z0) * (y - y0) / (y1 - y0) + lift)


def prism(m):
    half = [(15.2, 62.8), (14.95, 64.2), (14.1, 66.0), (12.95, 67.75), (11.35, 69.45)]
    side = [on_face(x, y) for x, y in half]
    side += [(-2.8, 82.75, 17.6), (-1.1, 71.1, -15.1), (1.9, 67.6, -15.75), (16.2, 62.8, 16.2), (6.6, 62.8, -13.8), (1.9, 62.8, -15.75)]
    points = [(-x, y, z) for x, y, z in side] + [(2 * AX + x, y, z) for x, y, z in side]
    m.mesh(pressed(points, 0.45, smooth=22, steps=4 if m.hero else 1), "chrome")

    # The name plate meets the sheet above it in a fine seam
    (y0, z0), (y1, z1) = FACE
    tilt = math.atan2(z1 - z0, y1 - y0)
    lean = np.column_stack([(1, 0, 0), (0, math.cos(tilt), math.sin(tilt)), (0, -math.sin(tilt), math.cos(tilt))])
    line = sg.box(-11.1, y1 - y0 - 0.52, 2 * AX + 11.1, y1 - y0 - 0.42)
    on = lambda shape, y, lift, zone: m.mesh(place(flat(shape), at=on_face(0, y0 + y, lift), matrix=lean), zone, shade="point")
    on(line, 0, 0.03, "crease")
    heavy = lettering("OLYMPUS", 3.55, "Archivo", wght=800, wdth=125)
    # Its strokes are thinner across than down
    word = heavy
    for dy in (-0.1, 0.1):
        word = word.intersection(shapely.affinity.translate(heavy, 0, dy))
    x0, _, x1, _ = word.bounds
    word = shapely.affinity.scale(word, 29.5 / (x1 - x0), 1, origin=(0, 0))
    word = shapely.affinity.translate(word, 5.35 - (word.bounds[0] + word.bounds[2]) / 2, 0)
    on(word, 2.95, 0.04, "inkmaker")

    # Threaded foot for the accessory shoe, square to the ridge
    slope = np.array([0, 17.6 + 15.1, -(82.75 - 71.1)]) / 34.7
    at = np.array([AX + 0.1, 74.1, -6.6])
    spun(m, at, slope, [(3.35, -1.0), (3.35, 0.5), (3.0, 0.95), (2.35, 0.95), (2.2, 0.6), (2.2, 0.25)], "bright", bevel=0.12)
    spun(m, at, slope, [(2.25, 0.3), (1.95, 0.32), (1.75, 0.1), (1.75, -3.0), (0, -3.0)], "socket", bevel=0.05)
    spun(m, at, slope, [(1.1, -3.0), (1.1, -1.2), (0, -1.2)], "hollow", bevel=0.05)


# -- Front -----------------------------------------------------------------

SIDE = [(21.4, 61.0), (22.9, 58), (24.7, 55), (26.8, 50), (28.4, 45), (29.7, 40), (30.7, 35), (31.2, 30), (30.9, 25), (29.8, 20), (28.1, 15), (26.2, 10), (24.4, 5), (22.7, 0.9)]
"""The mirror box from the front: half its width at each height."""


def outline_of_box(grow, corner, below):
    """The two lower corners are much rounder than the upper ones."""
    right = [(AX + w + grow, y) for w, y in curve(SIDE, steps=3)]
    right[0], right[-1] = (right[0][0], SIDE[0][1] + grow), (right[-1][0], SIDE[-1][1] - grow)
    whole = right + [(2 * AX - x, y) for x, y in reversed(right)]
    lower = sg.box(-60, -5, 60, 14)
    return rim(whole, corner).difference(lower).union(rim(whole, below).intersection(lower.buffer(0.01)))


def housing(m):
    box = outline_of_box(0.45, 2.4, 6.6).intersection(sg.box(-60, 0.7, 60, 62.6))
    m.mesh(place(slab(box, 26.55 - 13.5, edge=0.35, steps=3), at=(0, 0, 13.5)), "paint")
    m.mesh(place(slab(outline_of_box(0.0, 1.9, 6.2), APRON - 26.5, edge=0.6, steps=4), at=(0, 0, 26.5)), "chrome")
    # Contact marks on its edge, beside the socket
    down = np.array([0.347, -0.938, 0])
    edge = np.column_stack([down, (0, 0, -1), (0.938, 0.347, 0)])
    for shape, y, zone in ((engraved("FP", 1.12, 0.17, spacing=0.42, width=1.2), 48.6, "ink"), (engraved("X", 1.15, 0.2, width=1.3), 44.0, "inkblue")):
        half = np.interp(y, [q for _, q in reversed(SIDE)], [w for w, _ in reversed(SIDE)])
        m.mesh(place(flat(shape), at=(AX + half + 0.06, y, 27.15), matrix=edge), zone, shade="point")
    # Emblem low on the side of the mirror box, drawn on a slant
    sign = sg.box(-2.35, -2.0, 2.35, 2.0).exterior.buffer(0.13).union(lettering("OM", 2.1, "Archivo", wght=520, wdth=80))
    sign = shapely.affinity.scale(shapely.affinity.skew(sign, ys=38, origin=(0, 0)), 0.84, 0.84, origin=(0, 0))
    m.mesh(place(flat(sign), at=(32.55, 10.2, 22.0), matrix=aim((0.935, -0.355, 0))), "inkmodelside", shade="point")
    flash_socket(m)
    mirror_lock(m)


def flash_socket(m):
    at, out = np.array([33.4, 46.6, 21.3]), (0.964, 0.267, -0.015)
    r = aim(out)
    lay = lambda shape, z0, z1, zone, edge=0.12, **o: m.mesh(place(slab(shape, z1 - z0, edge=edge, **o), at=at + r @ [0, 0, z0], matrix=r), zone, shade="point")
    ray = lambda q, a: (q * math.cos(math.radians(a)), q * math.sin(math.radians(a)))
    arc = lambda r0, r1, a0, a1: sg.Polygon([ray(q, a) for q, ends in ((r1, (a0, a1)), (r0, (a1, a0))) for a in np.linspace(*ends, 16)])
    # The ring around it selects FP or X. It has two ribbed grips and a red mark
    grip = disc2d(5.2)
    for middle in (96, 276):
        grip = grip.union(sg.Polygon([ray(4.6, middle - 42), ray(6.05, middle - 27), ray(6.2, middle - 9), ray(6.2, middle + 9), ray(6.05, middle + 27), ray(4.6, middle + 42)]))
        for i in range(7):
            grip = grip.difference(disc2d(0.2, ray(6.2, middle - 24 + 8 * i), segments=10))
    lay(grip, -1.5, 1.55, "bright", edge=0.3)
    lay(sg.box(-5.05, -2.7, -3.95, -1.6), 1.5, 1.62, "red", edge=0.03)
    m.mesh(place(slab(sg.box(-0.55, -1.2, 0.55, 0.4), 0.1, edge=0.03), at=at + r @ [-4.75, -2.15, 0.0], matrix=r @ rotation(-90, (0, 1, 0)) @ rotation(90)), "red", shade="point")
    # The barrel, cut where a flash cord locks on
    lay(arc(3.3, 4.1, 28, 158).union(arc(3.3, 4.1, 174, 338)).union(arc(3.3, 4.1, 354, 372)), 1.4, 2.35, "bright", edge=0.03, steps=1)
    spun(m, at, out, [(3.7, 1.5), (3.7, 2.5)], "hollow", bevel=0)
    spun(m, at, out, [(4.1, 2.3), (4.1, 2.75), (3.62, 3.25), (3.42, 3.25), (3.36, 3.05)], "bright", bevel=0.08)
    spun(m, at, out, [(3.4, 2.95), (3.3, 3.12), (2.6, 3.3), (1.55, 3.36), (1.42, 3.2)], "plastic", bevel=0.05)
    spun(m, at, out, [(1.45, 3.1), (1.38, 3.44), (1.12, 3.46), (1.0, 3.3), (0.98, 1.4)], "satin", bevel=0.04)
    spun(m, at, out, [(1.05, 1.45), (0.36, 1.45), (0.36, 2.5), (0, 2.6)], "hollow", bevel=0.05)


def mirror_lock(m):
    at, out = np.array([-22.0, 46.6, 21.4]), (-0.93, 0.33, 0.05)
    r = aim(out)
    lay = lambda shape, z0, z1, zone, edge=0.2: m.mesh(place(slab(shape, z1 - z0, edge=edge), at=at + r @ [0, 0, z0], matrix=r), zone, shade="point")
    spun(m, at, out, [(5.0, -2.0), (5.0, 0.3), (4.6, 0.6), (4.2, 0.6)], "paint", bevel=0.1)
    spun(m, at, out, [(4.1, -1.0), (4.1, 1.1), (3.8, 1.45), (3.5, 1.45), (3.4, 1.25), (0, 1.25)], "bright", bevel=0.1)
    # The grip is a bar with a slot along it, and reaches past the edge on one side
    lay(sg.box(-3.6, 0.42, 4.7, 1.15), 0.9, 2.5, "bright")
    lay(sg.box(-3.6, -1.15, 4.7, -0.42), 0.9, 2.5, "bright")
    lay(sg.box(-3.5, -0.5, 4.6, 0.5), 0.9, 1.45, "seam", edge=0.05)


def front(m):
    # Rewind release
    x, y, z = -33.7, 53.6, 14.9
    m.turn([(4.35, 0), (4.35, 1.3), (4.1, 1.55), (3.8, 1.55), (3.72, 1.4), (3.72, 1.2)], "bright", at=(x, y, z), bevel=0.08, marks=0.3)
    m.turn([(3.75, 1.22), (3.62, 1.22), (3.62, 1.42), (0, 1.42)], "turned", at=(x, y, z), bevel=0.03, marks=0.3)
    ridges = [(-1.6, 1.0), (-1.5, 2.55), (-1.25, 2.95), (-0.95, 2.95), (-0.72, 2.5), (-0.5, 2.5), (-0.28, 2.95), (0.12, 2.95), (0.34, 2.5), (0.56, 2.5), (0.78, 2.95), (1.1, 2.95), (1.35, 2.55), (1.5, 1.0)]
    bar = extrude(Plane(origin=(0, 5, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0)) * make_face(Polyline(*ridges, close=True)), amount=10)
    bar &= Cylinder(4.12, 20)
    m.add(Pos(x, y, z) * bar, "chrome", shade="point")
    m.mesh(place(slab(slot2d(0.95, 0.45), 0.08, edge=0.03), at=(x - 0.1, y + 3.95, z + 1.52)), "red", shade="point")
    m.mesh(label(engraved("R", 2.05, 0.27), (-41.2, 53.2, 15.0)), "ink", shade="point")
    m.mesh(label(sg.box(-0.47, -0.38, 0.47, 0.38), (-38.9, 53.2, 15.03)), "inkred", shade="point")

    # Self timer
    x, y, z = -34.2, 19.4, 14.9
    m.turn([(8.0, 0), (8.0, 0.75), (7.7, 1.0), (7.0, 1.0), (6.8, 0.85), (0, 0.85)], "paint", at=(x, y, z), bevel=0.12)
    m.turn([(5.4, 0.8), (5.4, 3.9)], "paint", at=(x, y, z), bevel=0)
    m.turn([(5.5, 3.8), (5.75, 4.0), (5.75, 4.5), (4.25, 5.85), (4.05, 5.85), (3.95, 5.5)], "bright", at=(x, y, z), bevel=0.12, marks=0.8)
    m.turn([(4.0, 5.6), (0, 5.6)], "seam", at=(x, y, z), bevel=0)
    for a in (75, 255):
        t = math.radians(a)
        m.mesh(place(lathe([(0.5, 0.05), (0.42, 0.0), (0, 0.0)], segments=14), at=(x + 2.9 * math.cos(t), y + 2.9 * math.sin(t), z + 5.63)), "hollow", shade="point")
    arm = face_on(sg.Polygon([(-2.75, 3), (-2.35, 18.8), (2.35, 18.8), (2.75, 3)]), z + 1.6, z + 4.3)
    arm = Pos(x, y, 0) * soft(arm, [e for e in arm.edges() if e.bounding_box().min.Y > 18.7 or e.bounding_box().min.Z > z + 4.2], 0.5)
    m.add(arm, "paint")
    stripe = face_on(sg.box(-0.65, 4.2, 0.65, 18.95), z + 3.6, z + 4.95)
    m.add(Pos(x, y, 0) * soft(stripe, [e for e in stripe.edges() if e.bounding_box().min.Z > z + 4.9], 0.3), "bright")

    # The badge that says the motor drive fits
    x, y = 43.2, 16.05
    z = 15.5 - 1.15 * (x / 60) ** 2 - 0.3
    m.mesh(place(slab(sg.box(-2.8, -2.8, 2.8, 2.8), 0.22, edge=0.05), at=(x, y, z)), "seam", shade="point")
    square = sg.box(-2.8, -2.8, 2.8, 2.8).difference(sg.box(-2.52, -2.52, 2.52, 2.52))
    m.mesh(place(flat(square.union(lettering("MD", 2.5, "Archivo", wght=500, wdth=84))), at=(x, y, z + 0.25)), "markmodel", shade="point")


def lugs(m):
    """Strap lugs on the front corners, with the bent wire rings of the time."""
    for side in (-1, 1):
        at, out = np.array([side * 63.55, 48.6, 12.95]), np.array([side * 0.55, 0, 0.84])
        spun(m, at, out, [(3.6, -1.0), (3.6, 0.3), (3.3, 0.8), (2.5, 1.15), (1.8, 1.5), (1.55, 3.2)], "bright", bevel=0.2, smooth=50)
        r = aim(out)
        eye = lathe([(1.0, -0.9), (1.35, -1.15), (2.0, -0.95), (2.35, 0), (2.0, 0.95), (1.35, 1.15), (1.0, 0.9), (0.9, 0), (1.0, -0.9)], segments=28, bevel=0.1, smooth=60)
        m.mesh(place(eye, at=at + r @ [0, -0.3, 4.1], matrix=r @ rotation(90, (0, 1, 0))), "bright")
        # The ring hangs from the eye in the plane that faces outward
        frame = [(-2.6, 0.5), (-4.0, -1.0), (-4.7, -3.6), (-5.4, -9.4), (-6.3, -12.6), (-5.5, -14.2), (-3.2, -14.5), (3.6, -14.1), (5.4, -13.6), (6.0, -12.0), (5.3, -8.0), (4.7, -2.4), (3.6, -0.2), (1.8, 0.8), (-0.6, 0.95)]
        hang = at + r @ [0, 0.1, 4.1]
        swing = math.radians(-13 if side > 0 else 5)
        droop = lambda px, py, pz: hang + r @ [px * math.cos(swing) - py * math.sin(swing), px * math.sin(swing) + py * math.cos(swing), pz]
        line = [droop(px, py, 0.02 * py) for px, py in curve(frame, closed=True, steps=5 if m.hero else 2)]
        m.mesh(wire(line, 0.62, sides=8 if m.hero else 4), "bright", shade="point")
        bar = [droop(px, -7.6, -0.15) for px in (-4.9, -1.5, 1.5, 5.1)]
        m.mesh(wire(bar, 0.42, sides=6, closed=False), "bright", shade="point", seen="hero")


# -- Top -------------------------------------------------------------------


def wind_side(m):
    # Hub of the wind lever
    x, z = -51.4, 0.25
    standing(m, x, z, [(8.05, -0.1), (8.05, 1.55), (7.85, 1.68), (7.0, 1.68)], "bright", bevel=0.08)
    standing(m, x, z, [(8.0, 1.66), (8.6, 1.68), (8.72, 1.8), (8.72, 5.4), (8.5, 5.5)], "plastic", bevel=0.08)
    standing(m, x, z, [(8.3, 5.45), (8.68, 5.5), (8.68, 5.75), (7.6, 6.48), (7.42, 6.48), (7.38, 6.2)], "bright", bevel=0.1)
    standing(m, x, z, [(7.4, 6.34), (0, 6.34)], "dial", bevel=0, marks=0)
    for a in (22, 202):
        t = math.radians(a)
        m.mesh(place(lathe([(0.42, 0.05), (0.34, 0.0), (0, 0.0)], segments=14), at=(x + 5.8 * math.cos(t), DECK + 6.35, z + 5.8 * math.sin(t)), axis="y"), "hollow", shade="point")

    # Its arm, and the black tip under the thumb
    arm = rim([(-34.4, -5.0), (-40.6, -1.2), (-46.0, 3.0), (-54.0, -7.0), (-50.9, -9.1), (-45.5, -11.4), (-40.2, -13.6)], 0.3)
    laid(m, arm, DECK + 1.25, DECK + 4.95, "chrome", edge=0.25)
    tip = rim([(-34.5, -5.2), (-39.8, -13.6), (-36.5, -14.35), (-17.4, -15.25), (-15.8, -13.8), (-16.3, -11.9), (-18.5, -9.7), (-26.8, -8.6)], 0.8)
    laid(m, tip, DECK + 0.55, DECK + 5.45, "tip", edge=0.45, steps=3)
    laid(m, sg.Polygon([(-34.2, -5.0), (-39.5, -13.4), (-40.3, -13.5), (-34.9, -4.7)]).buffer(0.15), DECK + 1.2, DECK + 5.1, "seam", edge=0.05)

    # Frame counter
    pane_ = rim([(-64.7, -2.2), (-60.35, -2.2), (-60.3, 2.8), (-64.65, 2.8)], 0.42)
    laid(m, pane_, DECK - 0.4, DECK + 0.02, "seam", edge=0.02, steps=1)
    laid(m, sg.Polygon([(-63.95, -1.6), (-61.4, -1.6), (-61.1, 2.7), (-63.95, 2.7)]), DECK - 0.4, DECK + 0.04, "window", edge=0.02, steps=1)
    m.mesh(label(engraved("S", 1.75, 0.34, width=1.05), (-62.8, DECK + 0.05, 1.25), "y"), "dialyellow", shade="point")
    for dx, dz in ((-62.7, -0.15), (-62.75, -1.45)):
        m.mesh(label(disc2d(0.24, segments=8), (dx, DECK + 0.05, dz), "y"), "dialink", shade="point")
    m.mesh(label(sg.box(-0.27, -0.37, 0.27, 0.37), (-64.32, DECK + 0.05, 0.9), "y"), "screen", shade="point")

    # Shutter release
    x, z = -38.5, 8.35
    standing(m, x, z, [(4.6, -0.1), (4.6, 1.8)], "plastic", bevel=0)
    standing(m, x, z, [(4.9, 1.7), (5.2, 1.85), (5.2, 2.75), (4.9, 2.9)], "bright", bevel=0.1)
    standing(m, x, z, [(5.1, 2.85), (6.2, 6.25), (6.2, 6.55)], "plastic", bevel=0.1)
    standing(m, x, z, [(6.2, 6.4), (6.42, 6.5), (6.42, 6.75), (6.3, 6.85), (5.45, 6.88), (5.36, 6.75)], "bright", bevel=0.06)
    standing(m, x, z, [(5.4, 6.8), (4.6, 5.9), (3.6, 5.6)], "plastic", bevel=0.2)
    standing(m, x, z, [(3.74, 5.5), (3.74, 7.25), (3.4, 7.68), (1.75, 7.72), (1.55, 7.5), (1.5, 5.4)], "bright", bevel=0.12)
    standing(m, x, z, [(1.55, 5.45), (0, 5.45)], "hollow", bevel=0)
    for i in range(3):
        standing(m, x, z, [(1.5, 6.1 + i * 0.4), (1.28, 6.3 + i * 0.4), (1.5, 6.5 + i * 0.4)], "socket", bevel=0, seen="hero", shade="point", segments=24)

    # Rewind clutch
    x, z = -36.2, -1.5
    standing(m, x, z, [(2.6, -0.1), (2.6, 0.45), (2.35, 0.6), (2.0, 0.6)], "bright", bevel=0.08)
    standing(m, x, z, [(1.9, 0.4), (1.9, 1.3), (1.6, 1.6), (0, 1.65)], "bright", bevel=0.12)


def speed_dial(m):
    """The big dial. It looks like a shutter speed dial, but sets the speed of the film."""
    x, z = -21.2, 1.85
    standing(m, x, z, [(11.1, -0.1), (11.1, 0.75), (10.8, 1.0), (10.2, 1.0)], "bright", bevel=0.1)
    standing(m, x, z, [(10.2, 0.95), (10.2, 3.1)], "plastic", bevel=0)
    for i in range(4):
        y = 2.95 + i * 1.16
        standing(m, x, z, [(9.9, y), (10.65, y + 0.05), (10.65, y + 0.86), (9.9, y + 0.92)], "bright", teeth=(40, 0.42, y + 0.02, y + 0.9, "flat"), bevel=0)
    standing(m, x, z, [(10.1, 2.95), (10.1, 7.65)], "bright", bevel=0)
    standing(m, x, z, [(9.9, 7.55), (10.12, 7.65), (10.05, 8.05), (9.75, 8.32), (9.52, 8.32), (9.45, 8.12)], "bright", bevel=0.06)
    standing(m, x, z, [(9.48, 8.17), (0, 8.17)], "dial", bevel=0, marks=0)
    standing(m, x, z, [(3.95, 8.15), (3.95, 8.5), (3.75, 8.66), (0, 8.7)], "dial", bevel=0.08, marks=0.2)
    speeds = ["25", "32", "40", "50", "64", "80", "100", "125", "160", "200", "250", "320", "400", "500", "640", "800", "1000", "1250", "1600"]
    for i, text in enumerate(speeds):
        # Every number reads from the middle outward and ends at the rim
        shape = lettering(text, 1.6, "Archivo", wght=780, wdth=80, spacing=0.09, align="right")
        write_radial(m, shape, x, z, DECK + 8.18, 161 + 18.17 * i, 8.85, "dialyellow" if i % 3 == 0 else "dialink")
    for i, text in enumerate("ASA"):
        write_radial(m, lettering(text, 1.62, "Archivo", wght=700, wdth=88, align="right"), x, z, DECK + 8.18, 164 + 25 * i, 5.95, "dialink")


def write_radial(m, shape, x, z, y, angle, reach, zone):
    """Print that runs from the middle of a dial outward. The angle turns from +X toward the front."""
    a = math.radians(angle)
    out, along = np.array([math.cos(a), 0, math.sin(a)]), np.array([math.sin(a), 0, -math.cos(a)])
    v, n, f = flat(shape)
    if len(f):
        r = np.column_stack([out, along, (0, 1, 0)])
        m.mesh(place((v, n, f), at=np.array([x, y, z]) + out * reach, matrix=r), zone, shade="point")


def rewind_side(m):
    # Meter switch
    x, z = 32.0, -1.45
    standing(m, x, z, [(5.5, -0.1), (5.5, 0.4), (5.2, 0.65), (4.5, 0.65)], "bright", bevel=0.1)
    standing(m, x, z, [(4.55, 0.5), (4.55, 1.2), (4.2, 1.5), (0, 1.5)], "plastic", bevel=0.12)
    y0, y1 = DECK + 1.0, DECK + 3.6
    bar = hull([(sx * w, y, z + d) for sx in (-1, 1) for y, w, back_, fore in ((y0, 2.05, -9.35, 4.75), (y1, 1.6, -9.0, 3.95)) for d in (back_, fore)])
    m.add(Pos(x, 0, 0) * soft(bar, [e for e in bar.edges() if e.bounding_box().max.Y > y1 - 0.1], 0.45), "plastic")
    laid(m, sg.box(x - 0.65, z - 8.75, x + 0.65, z + 3.75), y1 - 0.3, y1 + 0.06, "cream", edge=0.06)
    m.mesh(label(engraved("OFF", 1.95, 0.26, spacing=0.3), (36.7, DECK, -9.0), "y"), "ink", shade="point")
    m.mesh(label(engraved("ON", 1.95, 0.26, spacing=0.34), (25.2, DECK, 1.5), "y"), "ink", shade="point")
    # The arc runs a quarter turn between two short marks
    arc = [(x - 8.0 * math.cos(t), z - 8.0 * math.sin(t)) for t in np.linspace(math.radians(5), math.radians(82), 14)]
    path = brush(arc, 0.5, smooth=False).union(sg.box(23.6, -2.45, 26.1, -1.45)).union(sg.box(31.6, -11.0, 32.6, -8.6))
    m.mesh(place(flat(path), at=(0, DECK + LIFT, 0), matrix=UP), "ink", shade="point")
    name = lettering("OM-1", 3.5, "Archivo", wght=690, wdth=106)
    name = shapely.affinity.scale(name, 11.0 / (name.bounds[2] - name.bounds[0]), 1, origin=(0, 0))
    m.mesh(label(name, (31.8, DECK, 8.75), "y"), "inkmodel", shade="point")

    # Rewind knob with the crank folded into its top
    x, z = 50.6, 0.55
    standing(m, x, z, [(12.6, -0.1), (12.6, 0.95), (12.3, 1.35), (11.8, 1.35), (11.65, 1.05), (11.6, 0.15)], "bright", bevel=0.12)
    standing(m, x, z, [(11.7, 0.25), (0, 0.25)], "seam", bevel=0)
    standing(m, x, z, [(9.6, 0.15), (9.6, 3.2)], "plastic", bevel=0)
    rings = [(9.45, 2.95)]
    for i in range(4):
        y = 3.05 + i * 1.12
        rings += [(9.6, y), (10.1, y + 0.1), (10.26, y + 0.42), (10.1, y + 0.76), (9.6, y + 0.88)] if m.hero else [(10.2, y + 0.2), (9.7, y + 0.95)]
    rings += [(9.6, 7.5), (10.12, 7.56), (10.3, 7.8), (10.22, 8.2), (9.85, 8.42), (9.45, 8.42), (9.2, 8.3), (9.12, 8.05)]
    standing(m, x, z, rings, "bright", bevel=0, smooth=50, segments=88)
    half, mid = 2.85, x + 0.35
    laid(m, disc2d(9.16, (x, z)), DECK + 7.9, DECK + 8.3, "chrome", edge=0.03, steps=1)
    # The crank lies across the rim, with a fine gap along both sides, and hooks down over the ridges
    knob = disc2d(10.27, (x, z))
    laid(m, knob.intersection(sg.box(mid - half - 0.09, z - 20, mid + half + 0.09, z + 20)), DECK + 7.6, DECK + 8.47, "seam", edge=0.02, steps=1)
    laid(m, knob.intersection(sg.box(mid - half, z - 20, mid + half, z + 20)), DECK + 7.6, DECK + 8.5, "chrome", edge=0.08, steps=1)
    front_ = disc2d(10.42, (x, z)).difference(disc2d(8.6, (x, z)))
    laid(m, front_.intersection(sg.box(mid - half - 0.35, z, mid + half + 0.35, z + 20)), DECK + 4.55, DECK + 8.0, "seam", edge=0.05, steps=1)
    hook = disc2d(10.62, (x, z)).difference(disc2d(8.6, (x, z))).intersection(sg.box(mid - half, z, mid + half, z + 20))
    hook = plan(hook, DECK + 5.0, DECK + 8.46)
    m.add(soft(hook, [e for e in hook.edges() if e.center().Z > z + 9.0 and e.bounding_box().max.Z > z + 10.0], 0.4) if m.hero else hook, "bright")


# -- Back ------------------------------------------------------------------


def back(m):
    # Eyepiece: a deep opening in a rubber frame, with the bright end of the finder far inside
    x, y, w, h = AX + 0.05, 60.15, 23.4, 14.3
    seen = Plane(origin=(x, y, -13.0), x_dir=(-1, 0, 0), z_dir=(0, 0, -1))
    frame = extrude(seen * RectangleRounded(w, h, 3.6), amount=4.85)
    frame = soft(frame, [e for e in frame.edges() if e.bounding_box().max.Z < -17.8], 0.7)
    hole = extrude(Plane(origin=(x + 0.15, 59.7, -20.0), x_dir=(-1, 0, 0), z_dir=(0, 0, 1)) * RectangleRounded(16.7, 10.6, 0.7), amount=8)
    # Above the top plate it only reaches as far as the slope of the prism
    m.add(frame - hole - block(-20, 40, DECK + 0.05, 70, -15.5, -12.9), "plastic")
    step = slot2d(17.0, 10.9, 0.7).difference(slot2d(15.9, 8.2, 0.5, at=(0, -1.15)))
    m.mesh(place(flat(step), at=(x + 0.15, 59.7, -15.95), axis="-z"), "seam")
    m.mesh(place(well(15.9, 8.2, 6.7), at=(x + 0.15, 58.55, -15.98), axis="-z"), "hollow")
    m.mesh(place(flat(slot2d(8.6, 6.2, 0.8)), at=(x + 0.6, 58.6, -9.4), axis="-z"), "screen", shade="point")
    for side in (-1, 1):
        m.mesh(place(flat(sg.box(-0.14, -3.3, 0.14, 3.3)), at=(x + 0.15 + side * 7.6, 58.55, -11.6), axis="-z"), "plastic", shade="point")


# -- Underneath ------------------------------------------------------------

UNDERSIDE = [(5.3, 6.9, 3.6, 3.2), (-51.9, 12.0, 1.45, 1.5), (-54.4, 0.1, 9.05, 0.35), (-32.9, 5.5, 7.6, 0.35)]
"""Holes in the base plate: x, z, radius and depth."""


def below(m, x, z, profile, zone, **options):
    m.turn(profile, zone, at=(x, 0, z), axis="-y", **options)


def underneath(m):
    # Tripod bush
    below(m, 5.3, 6.9, [(3.62, -3.0), (3.62, -0.05), (3.4, 0.0), (3.15, -0.2), (3.0, -0.6)], "socket", bevel=0.05)
    for i in range(4):
        y = -0.55 - i * 0.62
        below(m, 5.3, 6.9, [(3.05, y), (2.72, y - 0.3), (3.05, y - 0.6)], "socket", bevel=0, seen="hero", shade="point")
    below(m, 5.3, 6.9, [(3.1, -3.0), (0, -3.0)], "hollow", bevel=0)
    below(m, -51.9, 12.0, [(1.5, -1.2), (0, -1.2)], "hollow", bevel=0)
    below(m, -51.9, 12.0, [(1.9, -0.05), (1.75, 0.06), (1.5, 0.06), (1.42, -0.1), (1.42, -1.2)], "bright", bevel=0.03, seen="hero")

    # Battery cover, and the cap over the coupling for a motor
    below(m, -54.4, 0.1, [(8.85, -0.3), (8.85, -0.02), (8.75, 0.06), (7.65, 0.06), (7.5, -0.12), (7.35, 0.02), (0, 0.02)], "turned", bevel=0.04, marks=0.25)
    below(m, -32.9, 5.5, [(7.4, -0.3), (7.4, -0.05), (7.3, 0.03), (0, 0.03)], "turned", bevel=0.03, marks=0.25)
    for x, z, a, long in ((-54.8, -0.6, -30.5, 10.8), (-32.95, 5.2, 0, 8.8)):
        # Slots for a coin: a shallow groove with one steep side
        groove = sg.Polygon(curve([(-long / 2, 0.5), (long * 0.42, 0.72), (long / 2, 0.4), (long * 0.36, -0.6), (-long * 0.3, -0.75)], closed=True))
        steep = sg.Polygon([(-long / 2, 0.52), (-long * 0.1, 0.68), (long * 0.42, 0.72), (long * 0.1, 0.18), (-long * 0.3, 0.22)])
        for part, zone, lift in ((groove, "satin", 0.0), (steep, "seam", 0.03)):
            m.mesh(label(shapely.affinity.rotate(part, a, origin=(0, 0)), (x, -0.03 - lift, z), "-y"), zone, shade="point")
    m.mesh(label(disc2d(0.62), (-57.4, -0.03, -5.0), "-y"), "hollow", shade="point")
    m.mesh(label(disc2d(0.55), (-28.8, -0.03, 0.4), "-y"), "seam", shade="point")

    for i, (x, z) in enumerate(((-66.3, 0.0), (64.6, 0.0), (-0.1, 7.0), (11.0, 7.0))):
        m.mesh(label(disc2d(1.72), (x, 0.0, z), "-y"), "seam", shade="point")
        m.mesh(place(screw(1.55, height=0.16, cross=True, turn=20 + 37 * i, width=0.2), at=(x, 0.05, z), axis="-y"), "bright", shade="point")

    # Contacts of the motor drive
    oval = slot2d(4.2, 7.7, 2.1, at=(0, 0))
    m.mesh(place(slab(oval, 0.12, edge=0.04), at=(33.4, 0.02, -3.4), axis="-y"), "plastic", shade="point")
    for z in (-1.6, -5.1):
        m.mesh(label(disc2d(1.25), (33.4, -0.12, z), "-y"), "cream", shade="point")

    m.mesh(label(engraved("MADE IN JAPAN", 1.95, 0.22, spacing=0.42, width=0.92), (17.65, 0, -5.2), "-y"), "inkstamp", shade="point")
    m.mesh(label(engraved("417306", 2.05, 0.2, spacing=0.44, width=0.66), (43.0, 0, -5.25), "-y"), "inkmodelside", shade="point")


# -- Lens ------------------------------------------------------------------


def lens(m):
    at = (AX, AY, 0)
    ring = lambda profile, zone, **o: m.turn(profile, zone, at=at, **{"shade": "point", **o})

    def wrap(shape, radius, z, angle, zone, slope=0.0):
        m.mesh(place(around(shape, radius, z, slope=slope, at_angle=angle), at=at), zone, shade="point")

    # Shutter speed ring with its two grips
    ring([(31.0, 28.2), (31.0, 33.45), (30.85, 33.6), (30.0, 33.6)], "ring", bevel=0.1, marks=0.3)
    for middle in (0.5, 180.5):
        shape = [(30.5, -17.5), (32.6, -13.5), (32.9, -12.5)]
        for i in range(13):
            a = -12.5 + 25 * i / 12
            shape += [(32.95, a - 0.62), (32.95, a + 0.1), (32.35, a + 0.62), (32.35, a + 1.0)]
        shape += [(32.9, 14.0), (32.6, 15.0), (30.5, 18.5)]
        polar = [(r * math.cos(math.radians(a + middle)), r * math.sin(math.radians(a + middle))) for r, a in shape]
        inner = [(30.5 * math.cos(math.radians(a + middle)), 30.5 * math.sin(math.radians(a + middle))) for a in np.linspace(18.5, -17.5, 14)]
        m.mesh(place(slab(sg.Polygon(polar + inner[1:-1]).buffer(0), 4.9, edge=0.3), at=(AX, AY, 28.7)), "ring", shade="point")
    for text, a in (("B", 39), ("1", 47), ("2", 55.5), ("4", 64), ("8", 72.5), ("15", 81), ("30", 89.8), ("60", 98.5)):
        wrap(engraved(text, 2.0, 0.3, spacing=0.24, width=0.92), 31.0, 31.2, a, "inkblue")
    for text, a in (("125", 107.2), ("250", 116), ("500", 125), ("1000", 134.4)):
        wrap(engraved(text, 2.0, 0.28, spacing=0.2, width=0.84), 31.0, 31.2, a, "lensink")

    # Bayonet of the camera, then the silver foot of the lens
    ring([(30.6, 33.5), (30.95, 33.7), (30.95, 34.2), (30.75, 34.3), (30.75, 34.42), (30.95, 34.5), (30.95, 34.95), (30.7, 35.1), (29.2, 35.15)], "ring", bevel=0.06, marks=0.4)
    wrap(slot2d(0.75, 1.15, 0.12), 30.96, 34.35, 89.5, "inkred")
    ring([(28.8, 35.0), (28.8, 35.45)], "seam", bevel=0)
    ring([(29.0, 35.4), (29.45, 35.55), (29.45, 36.55), (29.15, 36.62), (29.15, 36.78), (29.45, 36.85), (29.45, 39.9), (29.2, 40.05), (28.6, 40.05)], "ring", bevel=0.07, marks=0.35)
    for text, a in (("16", 107.5), ("8", 100), ("4", 94.2), ("4", 85.7), ("8", 79.8), ("16", 72.2)):
        wrap(engraved(text, 1.9, 0.24, spacing=0.2, width=0.9), 29.45, 38.0, a, "lensink")
    wrap(disc2d(0.95), 29.45, 38.1, 89.8, "inkred")
    wrap(sg.box(-0.2, -1.1, 0.2, 1.1), 29.45, 38.95, 89.8, "inkred")
    for a, b in ((107.5, 102), (100, 96), (79.8, 83.5), (72.2, 77.3)):
        dx = math.radians(b - a) * 29.45
        bent = brush([(0.12 * dx, -0.85), (0.62 * dx, -0.45), (dx, 0.45), (dx, 1.0)], 0.2, smooth=False)
        wrap(bent, 29.45, 39.0, a, "lensink")
    wrap(sg.box(-0.1, -0.45, 0.1, 0.45), 29.45, 39.5, 86.7, "lensink")
    wrap(sg.box(-0.1, -0.5, 0.1, 0.5), 29.45, 39.45, 92.8, "inkred")
    wrap(shapely.affinity.rotate(engraved("2846193", 1.9, 0.24, spacing=0.42), 0), 29.45, 38.0, -91, "inkmodelside")

    # Lens release with its scalloped edge, and the button that closes the diaphragm for a look at the depth of field
    for lo, hi, cut in ((38, 55, True), (212, 229, False)):
        edge = [(32.0, lo), (32.35, lo + 1.2)]
        if cut:
            for a in np.linspace(lo + 5.0, hi - 4.0, 5):
                edge += [(32.35, a - 0.95), (31.85, a - 0.3), (31.85, a + 0.2), (32.35, a + 0.75)]
        edge += [(32.35, hi - 1.2), (32.0, hi)]
        arc = edge + [(28.9, a) for a in np.linspace(hi, lo, 8)]
        button = sg.Polygon([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in arc]).buffer(-0.15).buffer(0.15)
        m.mesh(place(slab(button, 2.95, edge=0.3), at=(AX, AY, 36.4)), "ring", shade="point")

    # Focus ring
    ring([(28.6, 40.0), (29.05, 40.2), (29.05, 44.1), (28.7, 44.2)], "lens", bevel=0.08)
    for text, a in (("∞", 88.7), ("10", 83), ("5", 77), ("3", 68.8), ("2", 58.2), ("1.5", 47), ("1", 23.8), ("0.7", -8.5), ("0.5", -63), ("0.45", -84.7)):
        wrap(engraved(text, 1.9, 0.32, spacing=0.22, width=0.9), 29.05, 41.08, a, "inkcream")
    for text, a in (("12", 72.5), ("8", 63.8), ("6", 55), ("4", 36.5), ("3", 17.2), ("2", -27.8)):
        wrap(engraved(text, 1.95, 0.32, spacing=0.22, width=0.9), 29.05, 42.05, a, "inkorange")
    wrap(engraved("m", 1.75, 0.28), 29.05, 41.0, 114.2, "inkcream")
    wrap(engraved("ft", 1.85, 0.28, spacing=0.22), 29.05, 42.05, 123.5, "inkorange")
    if m.hero:
        # Rows of pyramids, cut off square at both ends
        v, n, f = diamonds(30.55, 42.0, 57.3, 84, 1.05, rows=3, flat_top=0.1)
        v = v.copy()
        v[:, 2] = np.clip(v[:, 2], 44.6, 54.7)
        m.mesh(place((v, n, f), at=at), "grip", shade="point")
        ring([(28.8, 44.1), (28.8, 54.8)], "grip", bevel=0)
    else:
        ring([(30.0, 44.6), (30.0, 54.7)], "grip", bevel=0)
    ring([(28.7, 54.7), (29.3, 54.95), (29.3, 56.1), (29.0, 56.35), (27.9, 56.4)], "lens", bevel=0.1)
    ring([(28.0, 56.3), (28.0, 57.9)], "seam", bevel=0)

    # Aperture ring, ribbed where there are no figures
    ring([(28.0, 57.7), (28.5, 57.85), (28.5, 61.75), (28.2, 62.05), (27.4, 62.1), (27.3, 61.9)], "lens", bevel=0.1)
    ribs(m, at, 28.5, 58.0, 61.6, [(-222, 58)], 1.075, "lens", height=0.42, width=0.62, round_end=0.1)
    for text, a in (("16", 64.3), ("11", 72.3), ("8", 80.8), ("5.6", 89), ("4", 97.2), ("2.8", 105.3), ("1.8", 116)):
        wrap(engraved(text, 2.15, 0.36, spacing=0.16, width=0.88), 28.5, 59.75, a, "inkcream")
    wrap(brush([(-0.35, 0.9), (-0.35, 0.1), (0.25, -0.1)], 0.18, smooth=False), 28.5, 60.7, 111, "inkcream")
    wrap(engraved("50mm", 2.0, 0.28, spacing=0.3, width=1.05), 28.5, 59.75, 130, "inkgreen")

    # Front barrel with the thread for filters
    barrel = [(27.0, 61.9), (27.24, 62.05), (27.24, 62.6), (27.05, 62.75), (26.4, 62.78), (26.3, 62.9), (26.3, 63.35), (26.1, 63.5), (25.6, 63.55), (25.35, 63.9), (25.35, 65.6), (25.55, 66.8), (25.45, 67.12), (24.95, 67.15), (24.75, 66.9)]
    ring(barrel, "lens", bevel=0, smooth=48)
    wrap(slot2d(0.85, 0.5, 0.1), 27.25, 62.32, 88, "inkcream")
    m.mesh(place(ring_text(slot2d(0.85, 0.7, 0.1), 26.75, 62.78, at_angle=88), at=at), "inkcream", shade="point")
    thread = [(24.8, 66.95)]
    for i in range(4 if m.hero else 0):
        thread += [(24.5, 66.6 - i * 0.44), (24.78, 66.38 - i * 0.44)]
    ring([*thread, (24.6, 64.9), (24.0, 64.8)], "funnel", bevel=0, segments=96)
    ring([(24.05, 64.6), (23.95, 64.82), (22.62, 64.82), (22.5, 64.5)], "lens", bevel=0.05, marks=0)
    ring([(22.52, 64.45), (22.28, 64.45)], "hollow", bevel=0)
    ring([(22.3, 64.3), (22.24, 64.84), (18.78, 63.35), (18.68, 63.1)], "nameplate", bevel=0.04, marks=0)
    words = (
        ("OLYMPUS", 238.4, 41.8, 2.15, "inkmakerlens", 0),
        ("OM-SYSTEM", 176.5, 57, 2.15, "inkmakerlens", 0),
        ("F.ZUIKO", 116.6, 38, 1.75, "inkmakerlens", 0),
        ("AUTO-S", 66, 35.5, 1.65, "inkmakerlens", 0),
        ("1:1.8", 24.6, 20.8, 1.65, "inkmakerlens", 0),
        ("f=50mm", -16.3, 35, 1.7, "inkmakerlens", 10),
        ("1273605", -66.5, 34.5, 1.95, "inkmodellens", 0),
    )
    for text, a, arc, height, zone, slant in words:
        shape = lettering(text, height, "Archivo", wght=470, wdth=118, slant=slant)
        x0, _, x1, _ = shape.bounds
        wide = math.radians(arc) * 20.5
        # Spread the letters, not their shapes
        shape = lettering(text, height, "Archivo", wght=470, wdth=118, slant=slant, spacing=(wide - (x1 - x0)) / (len(text) - 1))
        x0, _, x1, _ = shape.bounds
        shape = shapely.affinity.translate(shape, -(x0 + x1) / 2, 0)
        m.mesh(place(ring_text(shape, 20.5, 64.09, at_angle=a, tilt=23.4), at=at), zone, shade="point")

    # Stepped funnel down to the front glass
    funnel = [(18.72, 63.2), (18.55, 62.9)]
    for i in range(9 if m.hero else 0):
        r, z = 18.5 - i * 0.41, 62.8 - i * 0.7
        funnel += [(r, z), (r, z - 0.46), (r - 0.35, z - 0.56)]
    ring([*funnel, (14.9, 56.2), (14.7, 55.9)], "funnel", bevel=0, smooth=20, segments=96)
    m.lens(Glass(at=(AX, AY, 55.9), radius=14.8, bulge=2.2, depth=38, iris=10.7, blades=6, coats=("#7f8c88", "#82958e", "#b08c7e"), strength=1.0))
