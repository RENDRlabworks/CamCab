"""
Olympus Trip 35 (1967), silver chrome.

Measured from five photos whose viewpoints were solved together: two studio views of the front
and two of the back, of two copies, and one looking down on a third. No photo shows the base
plate, so its fittings are drawn from knowledge of the camera.
"""

import kit
from kit import *
from kit import _divide, _outward
from parts import *

ZONES = {
    "plate": "chrome-clean#dfe2e5",
    "base": "chrome-clean#dfe2e5",
    "shoe": "chrome-clean#dfe2e5",
    "bright": "chrome-bright",
    "skin": "woven#38383d",
    "band": "enamel-new",
    "door": "enamel-new",
    "frame": "gloss-black",
    "seam": "matte-black",
    "hollow": "void",
    "pane": "window",
    "pale": "window-eye",
    "eyepale": "plastic-grey#8f8f92",
    "eyedim": "plastic-grey#55555a",
    "silver": "aluminium",
    "turned": "chrome-turned",
    "barrel": "gloss-black",
    "film": "anodised",
    "bed": "plastic-grey#2c2c31",
    "cell": "plastic-grey#8d8d95",
    "cellmid": "plastic-grey#6c6c74",
    "celldark": "plastic-grey#3a3a40",
    "name": "matte-black",
    "funnel": "lens-black",
    "wheel": "plastic",
    "contact": "plastic-grey#54555a",
    "counter": "plastic-grey#8b8d92",
    "flag": "enamel-red#d9713f",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "lensink": "ink-black",
    "inkred": "ink-red",
    "inkorange": "ink-orange",
    "inkwhite": "ink-white",
    "inkmakerlens": "ink-white",
    "inkyellow": "ink-yellow#d8a53a",
}

FACTORY = "chrome"
BLACK = "enamel-new"
ROLES = {
    "metal": ["plate"],
    "base": ["base"],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": [],
    "barrel-ink": ["inkmakerlens"],
}

AX, AY = 3.02, 32.17  # the lens axis
END = 58.0  # half the width
FRONT = (-4.8, 16.48, 730.0)  # where its bow is deepest, how deep, and the radius of the bow
REAR = (-4.8, -16.48, 971.0)
BASE, SKIN = 7.1, 10.2  # heights of the layers of the body
PLATE_LEFT, PLATE_RIGHT, PLATE_BACK = 51.0, 48.5, 56.55  # lower edge of the top plate
HINGE_CUT, DOOR_CUT = 2.6, 5.0  # how far forward the parts of the door reach at either end
KNOB, RECESS = (40.45, 0.0), 10.15  # the rewind, and the radius of the hollow it sits in

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def build(m):
    shell(m)
    top_plate(m)
    lettering_(m)
    window(m)
    release_side(m)
    shoe(m)
    rewind(m)
    ends(m)
    back(m)
    underneath(m)
    lens(m)


# -- Helpers ---------------------------------------------------------------


def smooth(x, a, b):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def bow(face, x):
    """How deep the front or the back is at x."""
    middle, depth, r = face
    return math.copysign(abs(depth) - r + math.sqrt(r * r - (x - middle) ** 2), depth)


def deck_low(x):
    """Height of the deck on the side of the release. It is slightly arched."""
    return 69.02 - (x + 4.8) ** 2 / 3400


def deck_high(x):
    """Height of the raised part of the deck, round the rewind."""
    return 70.88 - (x - 22.0) ** 2 / 3400


def corner(face, side, r):
    """The centre of a round corner, and the direction in which it meets the bow."""
    middle, depth, big = face
    x = side * (END - r)
    s = math.copysign(1.0, depth)
    down = math.sqrt((big - r) ** 2 - (x - middle) ** 2)
    return np.array([x, s * (abs(depth) - big + down)]), np.array([(x - middle) / (big - r), s * down / (big - r)])


ROUND_FRONT, ROUND_REAR = 6.0, 8.0


def footprint(inset, y0, y1):
    """A slice of the body: bowed front and back, straight ends, round corners."""
    p = {}
    for name, face, side, r in (("fl", FRONT, -1, ROUND_FRONT), ("fr", FRONT, 1, ROUND_FRONT), ("br", REAR, 1, ROUND_REAR), ("bl", REAR, -1, ROUND_REAR)):
        c, d = corner(face, side, r)
        e = np.array([side, 0.0])
        mid = (d + e) / np.linalg.norm(d + e)
        p[name] = [tuple(c + (r - inset) * k) for k in (d, mid, e)]
    f, b = (FRONT[0], FRONT[1] - inset), (REAR[0], REAR[1] + inset)
    flip = lambda q: (q[0], -q[1])  # the second axis of this sketch points to -z
    arc = lambda *q: ThreePointArc(*(flip(k) for k in q))
    line = lambda a, b_: Line(flip(a), flip(b_))
    face = make_face(
        [
            arc(p["fl"][0], f, p["fr"][0]),
            arc(*p["fr"]),
            line(p["fr"][2], p["br"][2]),
            arc(*reversed(p["br"])),
            arc(p["br"][0], b, p["bl"][0]),
            arc(*p["bl"]),
            line(p["bl"][2], p["fl"][2]),
            arc(*reversed(p["fl"])),
        ]
    )
    return extrude(Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * face, amount=y1 - y0, dir=(0, 1, 0))


def side_on(shape, x0, x1):
    """Extrudes an outline drawn as (z, y) from x0 to x1."""
    return Rot(0, 90, 0) * face_on(shapely.affinity.scale(shape, -1, 1, origin=(0, 0)), x0, x1)


def laid(m, outline_, y0, y1, zone, edge=0.2, steps=2, **options):
    """A flat piece drawn in (x, z), lying on the camera from height y0 to y1."""
    m.mesh(place(slab(outline_, y1 - y0, edge=edge, steps=steps), at=(0, y0, 0), matrix=UP), zone, **options)


def bent(shape, face, lift=LIFT, turn=False):
    """Print on the bowed front or back. turn makes it read from behind the camera."""
    v, _, f = flat(shape)
    if not len(f):
        return v, v.copy(), f
    v, f = _divide(v, f, 4.0)
    v = v.copy()
    if turn:
        v[:, 0] *= -1
    middle, depth, r = face
    s = math.copysign(1.0, depth)
    n = np.column_stack([(v[:, 0] - middle) / r, np.zeros(len(v)), np.full(len(v), s)])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    v[:, 2] = [bow(face, x) for x in v[:, 0]]
    return _outward(v + n * lift, n, f)


def curve(points, closed=False, steps=6):
    """A smooth line through some points."""
    p = [points[-1], *points, points[0], points[1]] if closed else [points[0], *points, points[-1]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3) for k in range(len(b))))
    return out if closed else [*out, points[-1]]


def quads(rows, closed=False):
    """Triangles between lines of points, with smooth normals. rows[i][k] is a point in space."""
    p = np.asarray(rows, float)
    a = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed:
        a[0], a[-1] = p[1] - p[0], p[-1] - p[-2]
    b = np.empty_like(p)
    b[:, 1:-1] = p[:, 2:] - p[:, :-2]
    b[:, 0], b[:, -1] = p[:, 1] - p[:, 0], p[:, -1] - p[:, -2]
    n = np.cross(a, b)
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-12)
    count, wide = p.shape[:2]
    f = []
    for i in range(count if closed else count - 1):
        j = (i + 1) % count
        for k in range(wide - 1):
            f += [(i * wide + k, j * wide + k, j * wide + k + 1), (i * wide + k, j * wide + k + 1, i * wide + k + 1)]
    return p.reshape(-1, 3), n.reshape(-1, 3), np.array(f)


def fluted(m, at, zone, tips, floors, count, tooth, *, axis="z", start=0.0, sweep=360.0, smooth=32, **options):
    """
    A turned part with teeth, given by its (r, z) profile along the tips and along the floor
    between them. tooth lists places within one tooth, from 0 to 1, and how deep it is cut there.
    """
    tips, floors = np.asarray(tips, float), np.asarray(floors, float)
    a = [(t + u) / count for t in range(count) for u, _ in tooth[:-1]] + [1.0]
    deep = np.array([d for _ in range(count) for _, d in tooth[:-1]] + [tooth[-1][1]])
    a = np.radians(start + np.array(a) * sweep)
    p = tips[:, None] + (floors - tips)[:, None] * deep[None, :, None]
    grid = np.stack([p[..., 0] * np.cos(a), p[..., 0] * np.sin(a), p[..., 1]], -1)
    q = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    mesh = kit._soften(q[good], normal[good] / size[good][:, None], smooth)
    m.mesh(place(mesh, at=at, axis=axis), zone, shade="point", **options)


def crowned(m, shape, level, zone, lift=0.0, reach=6.0, **options):
    """A flat shape drawn in (x, z), laid on the arched deck."""
    v, _, f = flat(shape, print=False)
    v, f = _divide(v, f, reach)
    x, z = v[:, 0], v[:, 1]
    slope = (level(x + 0.01) - level(x - 0.01)) / 0.02
    n = np.column_stack([-slope, np.ones(len(x)), np.zeros(len(x))])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    m.mesh(_outward(np.column_stack([x, level(x) + lift, z]), n, f), zone, **options)


# -- Body ------------------------------------------------------------------


def shell(m):
    # What belongs to the front part of the body, and what belongs to the door
    ahead = block(-70, 0, -1, 80, HINGE_CUT, 30) + block(0, 70, -1, 80, DOOR_CUT, 30)
    behind = block(-70, 0, -1, 80, -30, -2.7) + block(0, 70, -1, 80, -30, 2.3)

    base = footprint(0, 0, BASE)
    base = soft(base, edges_at(base, 0), 1.15)
    # The door reaches down into the plate on the side of its latch
    base -= face_on(sg.Polygon([(22.5, 8), (22.5, 7.2), (22.9, 6.9), (25.45, 3.3), (26.15, 2.87), (62, 2.87), (62, 8)]), -30, 3.0)
    # The latch sits in a recess that is open at the end
    base -= block(55.3, 62, 1.15, 8, 4.4, 9.9)
    base -= block(55.3, 62, 2.85, 8, 2.9, 4.5)
    if m.hero:
        base = soft(base, [e for e in edges_at(base, BASE) if e.length > 20], 0.12)
    m.add(base, "base")
    latch = side_on(sg.Polygon([(4.45, 1.0), (4.4, 7.7), (4.15, 7.95), (3.5, 7.95), (3.25, 7.7), (3.15, 5.6), (2.95, 4.3), (2.4, 3.3), (1.5, 2.85), (1.5, 1.0)]), 55.4, 60)
    m.add(latch & footprint(0.02, 0, 9), "bright")
    # What shows in the recess behind the latch
    m.add(block(55.0, 56.3, 1.3, 7.05, 4.7, 9.75), "frame")

    core = footprint(0.95, 1.6, 65.2)
    core -= block(14.9, 44.8, 51.6, 67.8, 4, 20) + block(18.0, 28.0, 57.0, 66.0, -20, -6) + block(-29.4, -6.0, 56.0, 63.2, -20, -4)
    core -= block(48, 62, 1.0, 7.4, 3.0, 9.9)
    m.add(core, "seam")

    # Black strips above and below the covering, with a seam to either side of the lens
    gaps = block(50, 62, 7, 52, 10.25, 10.5)
    for x in (-35.4, 34.1):
        gaps += block(x - 0.13, x + 0.13, 7, 52, 12, 30)
    low = footprint(0.1, BASE + 0.08, SKIN)
    high = footprint(0.1, 47.63, PLATE_LEFT) & block(-70, AX, 40, 60, -30, 30)
    high += footprint(0.1, 45.52, PLATE_RIGHT) & block(AX, 70, 40, 60, -30, 30)
    for part in (low, high):
        part = soft(part, [e for e in part.edges() if e.length > 25 and abs(e.tangent_at(0.5).Y) < 0.1], 0.18) if m.hero else part
        m.add((part & ahead) - gaps, "band")
    front = footprint(0.32, SKIN - 0.1, 47.75) & block(-70, AX, 0, 60, -30, 30)
    front += footprint(0.32, SKIN - 0.1, 45.65) & block(AX, 70, 0, 60, -30, 30)
    m.add(front & ahead, "skin")

    # The door: covering in a glossy frame that is a little proud of it
    m.add(footprint(0.35, SKIN, 53.6) & (block(-70, 0, 0, 60, -30, -2.7) + block(0, 70, 0, 60, -30, -0.6)), "skin")
    rim = footprint(0.05, 53.4, 56.15)
    rim = soft(rim, edges_at(rim, 56.15), 0.9)
    rim = soft(rim, edges_at(rim, 53.4), 0.35)
    m.add(rim & behind, "door")
    rail = footprint(0.05, 7.62, 10.86)
    rail = soft(rail, edges_at(rail, 7.62), 0.8)
    rail = soft(rail, edges_at(rail, 10.86), 0.3)
    m.add(rail & behind & block(-70, 24.35, 0, 60, -30, 30), "door")
    deep = footprint(0.05, 3.35, 10.86)
    deep = soft(deep, edges_at(deep, 3.35), 0.6)
    deep = soft(deep, edges_at(deep, 10.86), 0.3)
    slope = face_on(sg.Polygon([(24.3, 12), (24.3, 5.7), (25.95, 3.2), (70, 3.2), (70, 12)]), -30, 2.3)
    m.add(deep & slope, "door")
    wedge = footprint(0.05, 3.35, 9.5) & face_on(sg.Polygon([(21.35, 9.5), (23.05, 7.62), (26.15, 3.35), (27.35, 3.35), (27.35, 9.5)]), -30, -8)
    m.add(wedge, "door")
    # Its front edge at the end of the latch
    edge = footprint(-0.75, 3.1, 55.1) & plan(sg.Polygon([(50, 2.3), (58.05, 2.3), (58.75, 1.6), (58.75, -0.6), (50, -0.6)]), 0, 60)
    m.add(edge, "door")


# -- Top plate -------------------------------------------------------------


def spread(keys, step):
    """The given places, with more between them where they are far apart."""
    keys = sorted(set(round(k, 4) for k in keys))
    out = [keys[0]]
    for a, b in zip(keys, keys[1:]):
        n = max(int(math.ceil((b - a) / step - 1e-6)), 1)
        out += [a + (b - a) * (i + 1) / n for i in range(n)]
    return out


WINDOW = (14.44, 45.14, 51.37, 67.95)
NOTCH = ((-28.37, -6.8, 59.06), (-27.25, -7.75, 62.6))
EYE = (17.9, 28.1)
REAR_RAMP = (15.0, 18.4)  # where the back edge climbs from the lower deck to the raised one


def round_the_edge(m):
    """
    Stations round the edge of the plate: where they are, which way the side faces, and the shape
    of the shoulder there. The shoulder has a ledge below the deck, which fades out at both ends.
    up says which deck it belongs to: 0 the lower one, 1 the raised one.
    """
    step, turns = (4.0, 9) if m.hero else (14.0, 4)
    fine = 0.4 if m.hero else 1.2
    out = []

    def add(p, n, side, low, **shape):
        shape["deck"] = mix(deck_low(p[0]), deck_high(p[0]), shape["up"])
        out.append(dict(p=np.asarray(p, float), n=np.asarray(n, float), side=side, low=low, **shape))

    def ahead(x):
        s, up = smooth(x, 10.6, 14.2), smooth(x, -4.6, -2.0)
        z = bow(FRONT, x)
        return dict(up=up, crease=mix(66.85, 70.33, s), wall=mix(64.5, 69.35, s), ledge=z - mix(12.85, 12.75, s), rim=z - mix(11.5, 10.9, s), bend=1.0)

    def behind(x):
        s = smooth(x, *REAR_RAMP)
        z = -bow(REAR, x)
        return dict(up=s, crease=mix(66.8, 70.33, s), wall=mix(64.5, 69.2, s), ledge=z - mix(12.85, 12.75, s), rim=z - mix(11.6, 11.0, s), bend=1.0)

    left = dict(up=0.0, crease=66.9, wall=65.2, ledge=1.0, rim=2.6, bend=0.0)
    right = dict(up=1.0, crease=70.2, wall=68.3, ledge=0.9, rim=2.2, bend=0.0)
    blend = lambda a, b, t: {k: mix(a[k], b[k], t) for k in a}

    def bowed(face, xs, shape, side, low):
        for x in xs:
            z = bow(face, x)
            n = np.array([(x - face[0]) / face[2], math.copysign(1.0, face[1])])
            add((x, z), n / np.linalg.norm(n), side, low(x), **shape(x))

    def turned(face, sign, r, a, b, side, low, from_end):
        """Round a corner, from the bow to the end or the other way."""
        c, d = corner(face, sign, r)
        e = np.array([sign, 0.0])
        whole = math.acos(np.clip(d @ e, -1, 1))
        for i in range(1, turns):
            t = i / turns
            q = 1 - t if from_end else t
            n = (math.sin((1 - q) * whole) * d + math.sin(q * whole) * e) / math.sin(whole)
            add(c + r * n, n, side, low, **blend(a, b, smooth(t, 0, 1)))

    tangent = lambda face, sign, r: (lambda c, d: c[0] + r * d[0])(*corner(face, sign, r))
    fl, fr = tangent(FRONT, -1, ROUND_FRONT), tangent(FRONT, 1, ROUND_FRONT)
    bl, br = tangent(REAR, -1, ROUND_REAR), tangent(REAR, 1, ROUND_REAR)

    keys = [fl, AX, fr, -4.6, -2.0, 10.6, 14.2, WINDOW[0], WINDOW[1], *np.arange(-4.6, -2.0, fine), *np.arange(10.6, 14.2, fine)]
    bowed(FRONT, spread(keys, step), ahead, "front", lambda x: PLATE_LEFT if x < AX - 1e-6 else PLATE_RIGHT)
    turned(FRONT, 1, ROUND_FRONT, ahead(fr), right, "right", PLATE_RIGHT, False)
    z0, z1 = corner(FRONT, 1, ROUND_FRONT)[0][1], corner(REAR, 1, ROUND_REAR)[0][1]
    for z in reversed(spread([z0, DOOR_CUT, z1], step)):
        add((END, z), (1, 0), "right", PLATE_RIGHT if z > DOOR_CUT - 1e-6 else PLATE_BACK, **right)
    turned(REAR, 1, ROUND_REAR, right, behind(br), "back", PLATE_BACK, True)
    keys = [bl, br, *REAR_RAMP, EYE[0], EYE[1], *np.arange(*REAR_RAMP, fine), *(x for a, b, _ in NOTCH for x in (a, b))]
    bowed(REAR, reversed(spread(keys, step)), behind, "back", lambda x: PLATE_BACK)
    turned(REAR, -1, ROUND_REAR, behind(bl), left, "left", PLATE_BACK, False)
    z0, z1 = corner(REAR, -1, ROUND_REAR)[0][1], corner(FRONT, -1, ROUND_FRONT)[0][1]
    for z in spread([z0, HINGE_CUT, z1], step):
        add((-END, z), (-1, 0), "left", PLATE_BACK if z < HINGE_CUT - 1e-6 else PLATE_LEFT, **left)
    turned(FRONT, -1, ROUND_FRONT, left, ahead(fl), "left", PLATE_LEFT, True)
    return out


def arch(count, power):
    """From upright to level, as (how far in, how far up), both from 0 to 1."""
    a = np.linspace(0, math.pi / 2, count)
    return np.column_stack([1 - np.cos(a) ** (2 / power), np.sin(a) ** (2 / power)])


def top_plate(m):
    edge = round_the_edge(m)
    n1, n2 = (7, 8) if m.hero else (3, 3)
    ledge, tier, plain = arch(n1, 1.55), arch(n2, 2.5), arch(n1 + n2, 2.0)
    heights = [PLATE_RIGHT, PLATE_LEFT, WINDOW[2], PLATE_BACK, NOTCH[0][2], NOTCH[1][2]]

    rows = []
    for e in edge:
        between = 67.95 if e["side"] == "front" and e["wall"] > 68.2 else min(66.2, e["wall"] - 0.35)
        profile = [(0.0, y) for y in heights] + [(0.0, between)]
        stepped = np.concatenate(
            [
                np.column_stack([ledge[:, 0] * (e["ledge"] - 0.1), e["wall"] + ledge[:, 1] * (e["crease"] - e["wall"])]),
                np.column_stack([e["ledge"] + tier[:, 0] * (e["rim"] - e["ledge"]), e["crease"] + 0.12 + tier[:, 1] * (e["deck"] - e["crease"] - 0.12)]),
            ]
        )
        round_ = np.column_stack([plain[:, 0] * e["rim"], e["wall"] + plain[:, 1] * (e["deck"] - e["wall"])])
        profile += [tuple(q) for q in mix(round_, stepped, e["bend"])]
        rows.append([(e["p"][0] - e["n"][0] * d, y, e["p"][1] - e["n"][1] * d) for d, y in profile])
    p = np.array(rows)
    v, n, _ = quads(rows, closed=True)
    n = n.reshape(p.shape)
    for i, e in enumerate(edge):
        n[i, : len(heights) + 2] = (e["n"][0], 0, e["n"][1])
        n[i, -1] = (0, 1, 0)

    count, wide = p.shape[:2]
    f = []
    for i in range(count):
        j = (i + 1) % count
        a, b = edge[i], edge[j]
        x0, x1 = sorted((a["p"][0], b["p"][0]))
        same = a["side"] == b["side"]
        low = max(a["low"], b["low"])
        for k in range(wide - 1):
            y0, y1 = p[i, k, 1], p[i, k + 1, 1]
            if k < len(heights) and y1 < low + 1e-6:
                continue
            if same and a["side"] == "front" and x0 > WINDOW[0] - 1e-3 and x1 < WINDOW[1] + 1e-3 and WINDOW[2] - 1e-6 <= y0 and y1 <= WINDOW[3] + 1e-3:
                continue
            if same and a["side"] == "back" and k <= len(heights):
                if x0 > EYE[0] - 1e-3 and x1 < EYE[1] + 1e-3 and k <= len(heights) - 1:
                    continue
                if any(x0 > l - 1e-3 and x1 < r + 1e-3 and y1 < t + 1e-3 for l, r, t in NOTCH):
                    continue
            f += [(i * wide + k, j * wide + k, j * wide + k + 1), (i * wide + k, j * wide + k + 1, i * wide + k + 1)]
    m.mesh(_outward(p.reshape(-1, 3), n.reshape(-1, 3), np.array(f)), "plate")

    # Its lower edge has the thickness of the sheet
    lip = []
    for i in range(count):
        j = (i + 1) % count
        a, b = edge[i], edge[j]
        y = max(a["low"], b["low"])
        inner = lambda e: e["p"] - e["n"] * 0.7
        q = [(*a["p"], y), (*b["p"], y), (*inner(b), y), (*inner(a), y)]
        q = np.array([(x, h, z) for x, z, h in q])
        lip.append((q, np.tile([0.0, -1, 0], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]])))
        if abs(a["low"] - b["low"]) > 1:
            e = min((a, b), key=lambda s: -s["low"])
            y0, y1 = sorted((a["low"], b["low"]))
            q = np.array([(e["p"][0], y0, e["p"][1]), (e["p"][0], y1, e["p"][1]), (inner(e)[0], y1, inner(e)[1]), (inner(e)[0], y0, inner(e)[1])])
            lip.append((q, np.tile([0.0, 0, -1], (4, 1)), np.array([[0, 1, 2], [0, 2, 3]])))
    v, n, f = merge(lip)
    m.mesh(_outward(v, n, f), "plate", shade="point")

    # The deck: a lower level on the side of the release, a higher one round the rewind
    rim = [(q[-1][0], q[-1][2], q[-1][1], e["up"]) for q, e in zip(rows, edge)]
    low = [i for i, q in enumerate(rim) if q[3] < 1e-6]
    high = [i for i, q in enumerate(rim) if q[3] > 1 - 1e-6]
    # Both runs go round the corners once; each begins where the one before it is of the other kind
    start = next(i for i in low if (i - 1) % count not in low)
    first = next(i for i in high if (i - 1) % count not in high)
    around_low = [i % count for i in range(start, start + len(low))]
    around_high = [i % count for i in range(first, first + len(high))]
    back_, step_, side_ = -10.4, 4.3, REAR_RAMP[1]
    pts = lambda ids: [(rim[i][0], rim[i][1]) for i in ids]
    lower = sg.Polygon([*pts(around_low), (-4.6, step_), (side_, step_), (side_, back_), (REAR_RAMP[0], back_)])
    upper = sg.Polygon([*pts(around_high), (side_, back_), (side_, step_), (-2.0, step_)])
    upper = upper.difference(disc2d(RECESS, at=KNOB, segments=72 if m.hero else 28))
    cw = COUNTER
    lower = lower.difference(sg.box(cw[0], cw[2], cw[1], cw[3]))
    crowned(m, lower, deck_low, "plate")
    crowned(m, upper, deck_high, "plate")
    ramps = []
    for a, b, z in ((around_low[-1], first, step_), (around_high[-1], start, back_)):
        ids = [i % count for i in range(a, (b if b > a else b + count) + 1)]
        ramps.append(quads([[(rim[i][0], rim[i][2], rim[i][1] + (z - rim[i][1]) * t) for t in (0, 0.5, 1)] for i in ids]))
        ramps.append(quads([[(rim[i][0], rim[i][2], z), (rim[i][0], deck_low(rim[i][0]) - 0.2, z)] for i in ids]))
    # The upright faces of the step, behind and beside the shoe
    xs = np.linspace(-2.0, side_, 6)
    ramps.append(quads([[(x, deck_high(x), step_), (x, deck_low(x) - 0.2, step_)] for x in xs]))
    ramps.append(quads([[(side_, deck_high(side_), z), (side_, deck_low(side_) - 0.2, z)] for z in np.linspace(back_, step_, 4)]))
    for k, (v, n, f) in enumerate(ramps):
        if k in (0, 2):
            n = np.where(n[:, 1:2] < 0, -n, n)
        elif k == 5:
            n = np.where(n[:, :1] > 0, -n, n)
        else:
            n = np.where(n[:, 2:] > 0, -n, n)
        m.mesh(_outward(v, n, f), "plate")


COUNTER = (-48.8, -35.75, -1.2, 3.05)


def stroke(points, width):
    return sg.LineString(points).buffer(width / 2, cap_style=2, join_style=2)


def lettering_(m):
    """The name is cut from strokes: heavy condensed letters of even weight."""
    y0, y1 = 57.72, 61.19
    w, h = 0.67, 0.6
    mid = (y0 + y1) / 2
    box = lambda a, b, c, d: sg.box(a, c, b, d)
    clip = lambda s: s.intersection(sg.box(-60, y0, 0, y1))

    def ring(x0, x1, low, top):
        cx, cy = (x0 + x1) / 2, (low + top) / 2
        r = (x1 - x0) / 2
        outer = sg.LineString([(cx, low + r), (cx, top - r)]).buffer(r, 16)
        inner = sg.LineString([(cx, low + r), (cx, top - r)]).buffer(1.0, 16)
        inner = shapely.affinity.scale(inner, (r - w) / 1.0, ((top - low) / 2 - h) / ((top - low) / 2 - r + 1.0), origin=(cx, cy))
        return outer.difference(inner)

    def bowl(x0, x1, low, top):
        """The loop of P and R, open toward its stem."""
        r = (top - low) / 2
        outer = sg.box(x0, low, x1 - r, top).union(sg.Point(x1 - r, low + r).buffer(r, 16))
        inner = sg.box(x0, low + h, x1 - r, top - h).union(shapely.affinity.scale(sg.Point(x1 - r, low + r).buffer(1, 16), r - w, r - h))
        return outer.difference(inner)

    word = [
        ring(-45.62, -43.26, y0 - 0.08, y1 + 0.08),
        box(-42.43, -42.43 + w, y0, y1).union(box(-42.43, -41.11, y0, y0 + h)),
        clip(sg.Polygon([(-41.03, y1), (-40.3, y1), (-39.93, 60.1), (-39.56, y1), (-38.83, y1), (-39.66, 59.4), (-39.66, y0), (-40.33, y0), (-40.33, 59.4)])),
        sg.Polygon([(-38.41, y0), (-38.07, y1), (-37.45, y1), (-36.95, 59.5), (-36.45, y1), (-35.81, y1), (-35.5, y0), (-36.13, y0), (-36.32, 59.75), (-36.74, 58.0), (-37.16, 58.0), (-37.58, 59.75), (-37.78, y0)]),
        box(-34.49, -34.49 + w, y0, y1).union(bowl(-34.2, -32.66, 59.05, y1)),
        box(-31.87, -31.87 + w, y0 + 0.95, y1).union(box(-29.94 - w, -29.94, y0 + 0.95, y1)).union(ring(-31.87, -29.94, y0 - 0.05, y0 + 2.4).intersection(sg.box(-32, 57, -29, y0 + 0.96))),
        sg.LineString(curve([(-27.62, 60.55), (-28.05, 60.88), (-28.45, 60.86), (-28.82, 60.45), (-28.7, 59.95), (-28.28, 59.5), (-27.86, 59.0), (-27.76, 58.45), (-28.1, 58.05), (-28.55, 58.02), (-29.0, 58.38)], steps=6)).buffer(0.32, cap_style=2),
    ]
    model = [
        box(-25.87, -24.11, y1 - h, y1).union(box(-25.33, -24.65, y0, y1)),
        box(-23.47, -23.47 + w, y0, y1).union(bowl(-23.2, -21.55, 59.2, y1)).union(sg.Polygon([(-22.6, 59.6), (-21.95, 59.6), (-21.38, y0), (-22.08, y0)])),
        box(-20.73, -20.04, y0, y1),
        box(-19.02, -19.02 + w, y0, y1).union(bowl(-18.7, -17.1, 59.05, y1)),
        clip(sg.LineString(curve([(-15.55, 60.3), (-15.25, 60.8), (-14.75, 60.9), (-14.25, 60.6), (-14.2, 60.0), (-14.6, 59.62), (-14.95, 59.55)], steps=6)).buffer(0.31, cap_style=2).union(sg.LineString(curve([(-14.95, 59.55), (-14.45, 59.45), (-14.05, 59.0), (-14.12, 58.4), (-14.6, 58.0), (-15.15, 58.05), (-15.5, 58.55)], steps=6)).buffer(0.32, cap_style=2))),
        clip(box(-13.1, -11.65, y1 - h, y1).union(sg.Polygon([(-13.1, y1), (-12.5, y1), (-12.62, 59.45), (-13.2, 59.35)])).union(sg.LineString(curve([(-12.95, 59.55), (-12.45, 59.9), (-11.98, 59.65), (-11.8, 59.0), (-11.95, 58.35), (-12.4, 58.02), (-12.85, 58.15), (-13.1, 58.6)], steps=6)).buffer(0.31, cap_style=2))),
    ]
    for letters, zone in ((word, "inkmaker"), (model, "inkmodel")):
        for shape in letters:
            m.mesh(bent(shape.buffer(0), FRONT), zone, shade="point")


# -- Finder ----------------------------------------------------------------


def window(m):
    """The black panel with the finder window and the ribbed window that lights its frame."""
    x0, x1, y0, y1 = WINDOW
    a, b = np.array([x0, bow(FRONT, x0)]), np.array([x1, bow(FRONT, x1)])
    along = (b - a) / np.linalg.norm(b - a)
    turn = np.array([[along[0], 0, -along[1]], [0, 1, 0], [along[1], 0, along[0]]])
    at = np.array([x0, y0, a[1] - 0.12])
    put = lambda mesh, zone, **o: m.mesh(place(mesh, at=at, matrix=turn), zone, **o)
    move = lambda mesh, x, y, z: (mesh[0] + np.array([x, y, z]), mesh[1], mesh[2])
    wide, high = float(np.linalg.norm(b - a)), y1 - y0

    clear = sg.box(0.95, 4.45, 16.72, 16.1).buffer(-0.35).buffer(0.35)
    ribbed = sg.box(16.98, 4.65, 30.2, 16.3)
    strip = sg.box(0.9, 0.5, 30.2, 4.12).buffer(-0.25).buffer(0.25)
    panel = sg.box(0.02, 0.02, wide - 0.02, high - 0.02).buffer(-0.25).buffer(0.25)
    put(move(slab(panel.difference(clear).difference(ribbed).difference(strip), 0.9, edge=0.12), 0, 0, -0.9), "frame")
    put(move(slab(strip.buffer(-0.12), 0.6, edge=0.15), 0, 0, -0.85), "frame")
    put(move(flat(panel.difference(clear), print=False), 0, 0, -0.95), "seam")

    count = 10
    pitch = (ribbed.bounds[3] - ribbed.bounds[1]) / count
    for i in range(count):
        y = ribbed.bounds[1] + (i + 0.5) * pitch
        bar = sg.box(ribbed.bounds[0] + 0.05, y - 0.3, ribbed.bounds[2] - 0.05, y + 0.3)
        put(move(slab(bar, 0.62, edge=0.28, steps=3), 0, 0, -0.85), "frame", shade="point")

    # Inside: a dark box with the pale lens of the finder and the light of the eyepiece
    cx, cy = 8.83, 10.27
    put(move(well(15.6, 11.5, 9.5), cx, cy, -0.4), "hollow")
    put(move(flat(sg.box(-7.8, -5.7, 7.8, 5.7), print=False), cx, cy, -9.0), "pane")
    lens_ = lathe([(5.6 * math.sin(t), 2.2 * math.cos(t)) for t in np.linspace(math.pi / 2, 0, 7)], segments=40, bevel=0, smooth=180)
    put(move(lens_, 9.6, 10.6, -8.6), "pale")


# -- Release side ----------------------------------------------------------


def release_side(m):
    x, z = -23.9, 8.6
    y = deck_low(x)
    m.turn([(3.9, 0.16), (3.9, 1.1), (3.78, 1.2), (2.6, 1.22), (2.58, 1.26), (2.58, 4.55), (2.38, 4.75), (1.42, 4.75), (1.25, 4.55), (1.25, 2.4), (0, 2.4)], "bright", at=(x, y, z), axis="y", bevel=0.05, segments=56 if m.hero else 20, marks=0.3)
    m.turn([(3.3, -0.05), (3.3, 0.2)], "seam", at=(x, y, z), axis="y", bevel=0, segments=40)
    if m.hero:
        # The thread for the cable release
        for i in range(4):
            m.turn([(1.27, 4.3 - 0.4 * i), (1.08, 4.17 - 0.4 * i), (1.27, 4.04 - 0.4 * i)], "bright", at=(x, y, z), axis="y", bevel=0, segments=24, shade="point")

    # Window of the counter: grey glass flush with the deck, with an orange mark over half of it
    x0, x1, z0, z1 = COUNTER
    hole = sg.box(x0, z0, x1, z1)
    crowned(m, hole.buffer(0.05, join_style=2), deck_low, "seam", lift=-0.12, shade="point")
    crowned(m, hole.buffer(-0.16).buffer(-0.25).buffer(0.25), deck_low, "counter", lift=-0.05, shade="point")
    crowned(m, sg.box(x0 + 6.2, z1 - 2.75, x1 - 0.35, z1 - 0.55), deck_low, "flag", lift=0.0, shade="point")

    # Serial number, cut into the deck behind the release
    for i, digit in enumerate("2816453"):
        at = -16.4 - 2.5 * i
        m.mesh(label(engraved(digit, 1.75, 0.2, width=0.82), (at, deck_low(at), 0.9), "y"), "inkmodel", shade="point")


# -- Accessory shoe --------------------------------------------------------


def shoe(m):
    x0, x1, z0, z1 = -2.9, 17.25, -11.4, 4.2
    thick, floor, top = 0.75, 69.45, 72.65
    half = thick / 2

    def folded(lips):
        """The sheet seen from behind: a floor with both sides folded up, and over."""
        r = 0.8
        turn = lambda cx, cy, a, b: [(cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))) for t in np.linspace(a, b, 7)]
        l, u, a, b = floor - half, top - half, x0 + half, x1 - half
        left = [*([(0.4, u)] if lips else []), *(turn(a + r, u - r, 90, 180) if lips else [(a, u - 0.4)])]
        right = [*(turn(b - r, u - r, 0, 90) if lips else [(b, u - 0.4)]), *([(13.2, u)] if lips else [])]
        path = [*left, *turn(a + r, l + r, 180, 270), *turn(b - r, l + r, 270, 360), *right]
        return sg.LineString(path).buffer(half, cap_style=2, join_style=1)

    # Both lips are cut back at the front, the left one much more
    whole, bare = folded(True), folded(False)
    left, right = sg.box(-9, 60, 7, 80), sg.box(7, 60, 30, 80)
    for shape, a, b in ((whole.intersection(left), z0, -1.0), (bare.intersection(left), -1.0, z1), (whole.intersection(right), z0, 3.0), (bare.intersection(right), 3.0, z1)):
        part = face_on(shape, a, b)
        m.add(part, "shoe")

    # Contact with its tongue, let into the floor
    cx, cz = 7.3, -3.75
    ring = disc2d(4.05, at=(cx, cz), segments=48)
    tongue = sg.box(cx - 3.25, z0 + 0.05, cx + 3.25, cz)
    whole = ring.union(tongue)
    m.mesh(place(flat(whole.buffer(0.14), print=False), at=(0, floor + 0.02, 0), matrix=UP), "seam", shade="point")
    laid(m, whole.difference(disc2d(2.52, at=(cx, cz), segments=40)), floor - 0.1, floor + 0.07, "contact", edge=0.04, steps=1, shade="point")
    m.mesh(place(flat(disc2d(2.38, at=(cx, cz), segments=40), print=False), at=(0, floor + 0.05, 0), matrix=UP), "shoe", shade="point")
    m.mesh(label(sg.box(-3.3, -0.36, 3.3, 0.4), (cx, floor - half, z0), "-z", lift=0.04), "seam", shade="point")
    for x, z in ((-0.6, -8.3), (15.2, 2.4)):
        m.mesh(place(flat(slot2d(1.1, 0.7), print=True), at=(x, floor + LIFT, z), matrix=UP), "seam", shade="point")


# -- Rewind ----------------------------------------------------------------


def rewind(m):
    x, z = KNOB
    at = (x, 0, z)
    sides = 96 if m.hero else 30
    level = deck_high(x)
    # A dished recess in the deck
    rows = []
    for a in np.linspace(0, 2 * math.pi, sides // (1 if not m.hero else 1), endpoint=False):
        c, s = math.cos(a), math.sin(a)
        rows.append([(x + r * c, deck_high(x + r * c) * (1 - t) + level * t + d, z + r * s) for r, d, t in ((RECESS, 0.0, 0), (RECESS - 0.12, -0.1, 0), (RECESS - 0.3, -0.7, 0.4), (RECESS - 0.6, -1.7, 1), (8.0, -2.0, 1))])
    v, n, f = quads(rows, closed=True)
    out = np.column_stack([x - v[:, 0], np.full(len(v), 6.0), z - v[:, 2]])
    n = np.where(np.einsum("ij,ij->i", n, out)[:, None] < 0, -n, n)
    m.mesh(_outward(v, n, f), "plate")

    # The knob: an upright rim with a bevel, and a lid that folds out as the crank
    r1, r2, y1, top = 8.75, 7.75, 72.42, 72.85
    rim = [(r1, 68.8), (r1, 72.05), (r1, y1 - 0.12), (r1 - 0.12, y1), (r2 + 0.1, top - 0.04), (r2, top)]
    if not m.hero:
        m.turn([*rim, (0, top)], "plate", at=at, axis="y", bevel=0, segments=sides, marks=0.2)
        return
    cut = [math.radians(a) for a in (-19, 16)]  # the opening in the rim, from the front toward +X
    v, n, f = place(lathe(rim, segments=144, bevel=0, smooth=30), at=at, axis="y")
    angle = np.arctan2(v[:, 0] - x, v[:, 2] - z)
    away = np.hypot(v[:, 0] - x, v[:, 2] - z)
    inside = lambda i: cut[0] < angle[i] < cut[1] and away[i] > r1 - 0.01 and v[i, 1] < 72.06
    keep = np.array([not all(inside(i) for i in t) for t in f])
    m.mesh((v, n, f[keep]), "plate", turned=(np.asarray(at, float), np.array([0.0, 1, 0]), 0.2))
    m.turn([(8.0, 68.9), (8.0, 72.0)], "seam", at=at, axis="y", bevel=0, segments=48)
    ledge = [(r1 * math.sin(a), r1 * math.cos(a)) for a in np.linspace(cut[0], cut[1], 15)]
    ledge += [(7.9 * math.sin(a), 7.9 * math.cos(a)) for a in np.linspace(cut[1], cut[0], 15)]
    v, n, f = place(flat(sg.Polygon(ledge), print=False), at=(x, 72.05, z), matrix=UP)
    m.mesh(_outward(v, -n, f), "seam", shade="point")
    fluted(m, (x + 0.75, 0, z + 7.05), "bright", [(1.62, 69.0), (1.62, 71.45), (1.5, 71.55), (0, 71.55)], [(1.4, 69.0), (1.4, 71.45), (1.4, 71.55), (0, 71.55)], 26, [(0, 0), (0.45, 0), (0.6, 1), (0.85, 1), (1, 0)], axis="y")

    # Its top: a flat half with the pivot, and a half that is dished for the finger. An S parts them
    s = curve([(-1.15, r2), (-1.05, 4.7), (-0.75, 2.5), (-1.1, -0.6), (-2.0, -4.6), (-2.35, -r2)], steps=8)
    s = [tuple(np.array(q) * min(1.0, r2 / math.hypot(*q))) for q in s]
    a0, a1 = (math.atan2(q[1], q[0]) for q in (s[0], s[-1]))
    right = [(r2 * math.cos(a), r2 * math.sin(a)) for a in np.linspace(a1, a0, 49)]
    m.mesh(place(flat(sg.Polygon([*s, *right[1:-1]]).buffer(0), print=False), at=(x, top, z), matrix=UP), "plate")
    left = np.linspace(a0, a1 + 2 * math.pi, len(s))
    sink = lambda px, pz: 0.75 * smooth(r2 - math.hypot(px, pz), 0.0, 2.6)
    rows = []
    for (px, pz), a in zip(s, left):
        q = (r2 * math.cos(a), r2 * math.sin(a))
        rows.append([(x + mix(px, q[0], t), top - sink(mix(px, q[0], t), mix(pz, q[1], t)), z + mix(pz, q[1], t)) for t in (0, 0.2, 0.4, 0.55, 0.7, 0.8, 0.9, 1)])
    v, n, f = quads(rows)
    m.mesh(_outward(v, np.where(n[:, 1:2] < 0, -n, n), f), "plate")
    v, n, f = quads([[(x + px, top, z + pz), (x + px, top - sink(px, pz) - 0.02, z + pz)] for px, pz in s])
    m.mesh(_outward(v, np.where(n[:, :1] > 0, -n, n), f), "seam", shade="point")
    hinge = sg.LineString(curve([(-0.2, -6.9), (0.9, -6.5), (2.2, -6.7)], steps=5)).buffer(0.13, cap_style=2)
    m.mesh(place(flat(hinge), at=(x, top + LIFT, z), matrix=UP), "seam", shade="point")


# -- Ends ------------------------------------------------------------------


def ends(m):
    # Strap lugs: a flat eye with straight sides on a square foot
    for side in (1, -1):
        y, z = 60.26, 1.8
        eye = disc2d(2.35, at=(1.55, 0), segments=36).union(sg.box(-0.4, -2.3, 1.55, 2.3))
        eye = eye.difference(disc2d(1.42, at=(1.55, 0), segments=28))
        eye = eye if side > 0 else shapely.affinity.scale(eye, -1, 1, origin=(0, 0))
        for flip in (1, -1):
            half = place(slab(eye, 0.75, edge=0.25, steps=2), at=(side * 58.35, y, z))
            if flip < 0:
                hv, hn, hf = half
                half = (hv * [1, 1, -1] + [0, 0, 2 * z], hn * [1, 1, -1], hf[:, ::-1])
            m.mesh(half, "bright", shade="point")
        m.mesh(place(slab(slot2d(2.9, 5.2, 0.7), 0.6, edge=0.25, steps=2), at=(side * 57.95, y, z), axis="x" if side > 0 else "-x"), "bright", shade="point")

    # Hinge: three knuckles on a pin
    at = (-58.55, 0, 1.55)
    for y0, y1 in ((7.2, 13.0), (13.2, 47.3), (47.5, 55.9)):
        m.turn([(0, y0), (0.72, y0), (0.8, y0 + 0.1), (0.8, y1 - 0.1), (0.72, y1), (0, y1)], "door", at=at, axis="y", bevel=0, segments=24 if m.hero else 10, smooth=50)
    m.add(block(-57.9, -56.8, 7.2, 56.0, -2.8, 2.7), "seam")

    # Flash socket on the front
    x, y = -25.98, 15.97
    at = (x, y, bow(FRONT, x))
    m.turn([(3.25, -0.6), (3.25, 0.35), (2.95, 0.62), (2.45, 0.62), (2.3, 0.3), (2.3, -2.2)], "bright", at=at, bevel=0.1, segments=56 if m.hero else 18)
    m.turn([(2.32, -0.9), (0, -0.9)], "hollow", at=at, bevel=0, segments=32)
    m.turn([(1.25, -1.0), (1.25, 0.1), (1.05, 0.25), (0.75, 0.25), (0.65, 0.0), (0.65, -0.9)], "bright", at=at, bevel=0.05, segments=28, seen="hero")


# -- Back ------------------------------------------------------------------


def back(m):
    behind = lambda x: bow(REAR, x)
    flip = np.diag([-1.0, 1.0, -1.0])

    # Eyepiece: a deep frame, and in it a grey pane with a yellow line
    x, y = 23.03, 62.0
    z = behind(x)
    opening = slot2d(9.07, 7.74, 1.0, at=(0.1, -0.57))
    m.mesh(place(slab(slot2d(14.4, 10.8, 1.5).difference(opening), 1.1, edge=0.4, steps=3), at=(x, y, z + 0.1), matrix=flip), "frame")
    m.mesh(place(well(9.4, 8.0, 7.0), at=(x - 0.1, y - 0.57, z + 0.1), matrix=flip), "hollow")
    inner = sg.box(20.0, 59.2, 25.4, 64.5)
    shade_ = sg.box(18.2, 57.3, 27.7, 65.6).difference(inner)
    look = lambda shape, zone, deep: m.mesh(_outward(*(lambda v, n, f: (v, -n, f))(*place(flat(shape, print=False), at=(0, 0, z + deep)))), zone, shade="point")
    look(shade_, "seam", 1.35)
    look(sg.box(20.0, 59.2, 25.4, 60.35).union(sg.box(23.7, 59.2, 25.4, 64.5)), "eyedim", 1.6)
    look(sg.box(20.0, 60.35, 23.7, 64.5), "eyepale", 1.6)
    look(sg.box(20.0, 60.29, 23.7, 60.44), "inkyellow", 1.55)

    # Wheel that winds the film, in its notch
    x0, x1, top = NOTCH[1]
    middle = (x0 + x1) / 2
    z = behind(middle)
    m.add(block(NOTCH[0][0] - 0.3, NOTCH[0][1] + 0.3, 56.0, NOTCH[0][2] + 0.1, z + 2.2, z + 3) + block(x0 - 0.3, x1 + 0.3, 58.6, top + 0.1, z + 5.0, z + 6), "seam")
    for a, b, y0, y1 in ((*NOTCH[0][:2], PLATE_BACK, NOTCH[0][2]), (x0, x1, NOTCH[0][2], top)):
        walls = block(a - 0.5, a, y0, y1, z + 0.45, z + 5) + block(b, b + 0.5, y0, y1, z + 0.45, z + 5) + block(a - 0.5, b + 0.5, y1, y1 + 0.5, z + 0.45, z + 5)
        m.add(walls, "seam")
    at = (middle, 0, z + 12.0)
    if m.hero:
        fluted(m, at, "wheel", [(12.5, 58.9), (13.1, 59.2), (13.1, 61.75), (12.7, 62.1), (12.0, 62.2)], [(12.5, 58.9), (12.62, 59.2), (12.62, 61.75), (12.5, 62.1), (12.0, 62.2)], 68, [(0, 0), (0.42, 0), (0.55, 0.8), (0.7, 1), (0.85, 0.8), (1, 0)], axis="y")
    m.turn([*([] if m.hero else [(13.0, 59.0)]), (12.0, 62.2), (9.5, 62.25)], "wheel", at=at, axis="y", bevel=0, segments=48)
    bar = block(NOTCH[0][0] + 0.1, NOTCH[0][1] - 0.1, 56.6, NOTCH[0][2] - 0.05, z - 0.45, z + 2.4)
    m.add(soft(bar, edges_in(bar, z=(None, z - 0.4)), 0.35), "door")


# -- Underneath ------------------------------------------------------------


def underneath(m):
    tripod_socket(m, 3.0, -1.0, "bright", radius=4.6)
    m.turn([(3.0, 0.02), (2.95, 0.12), (2.3, 0.12), (2.25, 0.02)], "bright", at=(-27.0, 0, -1.0), axis="-y", bevel=0.03, segments=36)
    m.turn([(2.2, 0.05), (2.0, 0.3), (0, 0.42)], "bright", at=(-27.0, 0, -1.0), axis="-y", bevel=0.1, segments=30, shade="point")
    for i, (x, z) in enumerate(((-50.5, 0.0), (47.0, 7.5), (47.0, -8.0))):
        m.mesh(label(disc2d(1.95), (x, 0, z), "-y"), "seam", shade="point")
        m.mesh(place(screw(1.75, height=0.2, slot=True, turn=25 + 52 * i, width=0.4), at=(x, -0.04, z), axis="-y"), "bright", shade="point")
    m.mesh(label(engraved("JAPAN", 2.0, 0.24, spacing=0.36), (3.0, 0, -9.4), "-y"), "ink", shade="point")


# -- Lens ------------------------------------------------------------------


def lens(m):
    at = (AX, AY, 0)
    ring = lambda profile, zone, **o: m.turn(profile, zone, at=at, **{"shade": "point", **o})

    def wrap(shape, radius, z, angle, zone, slope=0.0):
        m.mesh(place(around(shape, radius, z, slope=slope, at_angle=angle), at=at), zone, shade="point")

    ring([(24.4, 15.0), (24.4, 18.7)], "seam", bevel=0)

    # Aperture ring, ribbed except where its figures are
    teeth = (175, 0.26, 18.75, 20.55, "flat") if m.hero else None
    ring([(24.6, 18.5), (25.0, 18.62), (25.14, 18.75), (25.14, 20.55), (25.0, 20.7)], "silver", teeth=teeth, bevel=0.04, segments=None if m.hero else 48)
    ring([(25.05, 20.62), (24.72, 22.5), (24.63, 22.62)], "silver", bevel=0.05)
    sector(m, 25.2, 18.7, 20.66, 38.4, 132.0, "silver")
    ring([(24.63, 22.6), (24.63, 24.85), (24.55, 25.1), (24.2, 25.2)], "silver", bevel=0.08, marks=0.8)
    wrap(brush([(-0.75, -1.05), (0.0, 1.05), (0.75, -1.05)], 0.3, smooth=False).union(sg.box(-0.5, -0.5, 0.5, -0.22)), 25.2, 19.72, 51.7, "inkred")
    for text, a in (("2.8", 69.7), ("4", 78.9), ("5.6", 88.4), ("8", 97.4), ("11", 106.6), ("16", 115.8), ("22", 125.0)):
        wrap(engraved(text, 1.65, 0.24, spacing=0.2, width=0.88), 25.2, 19.72, a, "lensink")
    wrap(sg.box(-0.13, -1.15, 0.13, 1.15), 24.63, 23.8, 51.4, "inkred")

    focus_ring(m, at)
    for shape, a in ((portrait(), 60.2), (pair(), 82.2), (group(), 104.0), (mountain(), 122.1)):
        wrap(shape, 24.78, 27.1, a, "inkorange", slope=-6)

    film_ring(m, at, ring, wrap)

    # Front ring with a milled edge and a fine thread inside
    fine = (230, 0.16, 41.05, 41.7, "v") if m.hero else None
    ring([(22.4, 39.4), (22.6, 39.5), (22.6, 41.0), (22.5, 41.05), (22.5, 41.7), (22.3, 41.85), (21.55, 41.85), (21.3, 41.6)], "turned", teeth=fine, bevel=0.03, segments=None if m.hero else 48)
    thread = [(21.32, 41.65)]
    for i in range(6 if m.hero else 0):
        thread += [(21.18 - i * 0.05, 41.42 - i * 0.36), (21.3 - i * 0.05, 41.26 - i * 0.36)]
    ring([*thread, (20.95, 39.2), (20.8, 38.9)], "turned", bevel=0, segments=120 if m.hero else 40)

    cells(m, at)

    # Name ring
    ring([(13.2, 38.6), (13.2, 41.95), (13.05, 42.09), (10.6, 42.09), (10.45, 41.95)], "name", bevel=0.05, marks=0)
    for a, b in ((12.72, 13.05), (10.52, 10.76)):
        m.mesh(place(flat(disc2d(b, inner=a, segments=96)), at=(AX, AY, 42.09 + LIFT)), "inkwhite", shade="point")
    words = (("Olympus", 189.9, 42.5, "inkmakerlens"), ("D.Zuiko", 136.6, 38, "inkmakerlens"), ("1:2.8", 91.2, 26.5, "inkwhite"), ("f=40mm", 38.3, 50.5, "inkwhite"), ("Lens", -18.6, 23, "inkwhite"), ("made", -55.5, 25.6, "inkwhite"), ("in", -84.6, 7.4, "inkwhite"), ("Japan", -113.8, 28.6, "inkwhite"))
    for text, a, arc, zone in words:
        make = lambda gap: lettering(text, 1.32, "NunitoSans", wght=760, spacing=gap)
        x0, _, x1, _ = make(0).bounds
        shape = make((math.radians(arc) * 11.62 - (x1 - x0)) / (len(text) - 1))
        x0, _, x1, _ = shape.bounds
        m.mesh(place(ring_text(shapely.affinity.translate(shape, -(x0 + x1) / 2, 0), 11.65, 42.09, at_angle=a), at=at), zone, shade="point")

    # Stepped funnel down to the glass
    funnel = [(10.5, 42.0), (10.42, 41.6)]
    for i in range(10 if m.hero else 0):
        r, z = 10.32 - i * 0.3, 41.35 - i * 0.62
        funnel += [(r, z), (r - 0.05, z - 0.42), (r - 0.27, z - 0.5)]
    ring([*funnel, (7.15, 34.9), (6.95, 34.2)], "funnel", bevel=0, smooth=20, segments=96)
    m.lens(Glass(at=(AX, AY, 34.2), radius=7.0, bulge=1.1, depth=13, iris=5.3, blades=6, coats=("#2f3a86", "#27307a", "#7a6468"), strength=1.0))


def sector(m, radius, z0, z1, a0, a1, zone):
    """A smooth stretch of a ring."""
    count = 48 if m.hero else 12
    rows = []
    for a in np.linspace(math.radians(a0), math.radians(a1), count):
        line = [(radius - 0.3, z0 - 0.02), (radius - 0.1, z0), (radius, z0 + 0.12), (radius, z1 - 0.12), (radius - 0.1, z1), (radius - 0.3, z1 + 0.02)]
        rows.append([(AX + r * math.cos(a), AY + r * math.sin(a), z) for r, z in line])
    v, n, f = quads(rows)
    out = v - [AX, AY, 0]
    n = np.where(np.einsum("ij,ij->i", n, out * [1, 1, 0])[:, None] < 0, -n, n)
    m.mesh(_outward(v, n, f), zone, shade="point")


def focus_ring(m, at):
    """A cone that widens toward the front, with twelve blocks of ten ribs cut into its front half."""
    z0, z1, r0, r1, floor = 25.35, 34.76, 24.58, 25.58, 24.86
    slope = (r1 - r0) / (z1 - z0)
    if not m.hero:
        m.turn([(24.3, z0), (r0, z0), (r1, z1), (23.3, z1)], "barrel", at=at, bevel=0.1, segments=48)
        return
    lines = []  # angle, radius of the cut there
    pitch = 1.95
    for k in range(12):
        middle = 53.4 + 30 * k
        for i in range(10):
            a = middle + (i - 4.5) * pitch
            lines += [(a - pitch / 2, None), (a - 0.12, floor), (a + 0.12, floor)]
        lines.append((middle + 5 * pitch, None))
        lines += [(middle + 5 * pitch + j * (30 - 10 * pitch) / 5, None) for j in range(1, 5)]
    v, n, f = [], [], []

    def patch(points, normals):
        base = len(v)
        v.extend(points)
        n.extend(normals)
        for i in range(1, len(points) - 1):
            f.append((base, base + i, base + i + 1))

    lean = math.atan(slope)
    for (a, ra), (b, rb) in zip(lines, lines[1:] + [(lines[0][0] + 360, lines[0][1])]):
        a, b = math.radians(a), math.radians(b)
        spot = lambda t, r, z: np.array([r * math.cos(t), r * math.sin(t), z])
        out = lambda t: np.array([math.cos(t) * math.cos(lean), math.sin(t) * math.cos(lean), -math.sin(lean)])
        begin = lambda r: z1 if r is None else z0 + (r - r0) / slope
        za, zb = begin(ra), begin(rb)
        cone = lambda z: r0 + (z - z0) * slope
        patch([spot(a, r0, z0), spot(b, r0, z0), spot(b, cone(zb), zb), spot(a, cone(za), za)], [out(a), out(b), out(b), out(a)])
        ea, eb = r1 if ra is None else ra, r1 if rb is None else rb
        if ra is not None or rb is not None:
            corners = [spot(a, cone(za), za), spot(b, cone(zb), zb), spot(b, eb, z1), spot(a, ea, z1)]
            corners = [c for i, c in enumerate(corners) if np.linalg.norm(c - corners[i - 1]) > 1e-6]
            normal = np.cross(corners[1] - corners[0], corners[2] - corners[0])
            normal /= np.linalg.norm(normal)
            if normal @ out((a + b) / 2) < 0:
                normal = -normal
            patch(corners, [normal] * len(corners))
        patch([spot(a, ea, z1), spot(b, eb, z1), spot(b, 23.3, z1), spot(a, 23.3, z1)], [np.array([0, 0, 1.0])] * 4)
    mesh = _outward(np.array(v), np.array(n), np.array(f))
    m.mesh(place(mesh, at=at), "barrel", shade="point")
    m.turn([(24.3, z0 - 0.1), (r0, z0)], "barrel", at=at, bevel=0, shade="point")


def film_ring(m, at, ring, wrap):
    """The film speed ring, open at one side where the chosen number shows."""
    ring([(23.95, 34.5), (23.95, 34.95), (23.5, 35.4), (23.5, 35.9)], "film", bevel=0.1)
    gap = (46.7, 56.3)
    line = [(23.5, 35.7), (23.5, 38.6), (23.35, 38.95), (22.95, 39.15), (22.88, 39.4), (22.88, 40.1), (22.7, 40.25), (22.3, 40.25)]
    if not m.hero:
        ring(line, "film", bevel=0.05, segments=48)
        return
    line = [tuple(q) for q in rounded(line, 0.12)]
    spots = np.linspace(math.radians(gap[1]), math.radians(gap[0] + 360), 121)
    rows = [[(AX + r * math.cos(a), AY + r * math.sin(a), z) for r, z in line] for a in spots]
    v, n, f = quads(rows)
    d = np.array(line)
    t = np.gradient(d, axis=0)
    normal = np.column_stack([t[:, 1], -t[:, 0]])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    n = np.array([[(a * math.cos(s), a * math.sin(s), b) for a, b in normal] for s in spots]).reshape(-1, 3)
    m.mesh(_outward(v, n, f), "film", shade="point")
    # The cut ends of the ring, and the silver barrel between them
    for a, s in ((gap[0], 1), (gap[1], -1)):
        a = math.radians(a)
        shape = [*line, (22.3, 35.7)]
        q = np.array([(AX + r * math.cos(a), AY + r * math.sin(a), z) for r, z in shape])
        normal = s * np.array([-math.sin(a), math.cos(a), 0])
        tri = np.array([(len(q) - 1, i, i + 1) for i in range(len(q) - 2)])
        m.mesh(_outward(q, np.tile(normal, (len(q), 1)), tri), "film", shade="point")
    ring([(23.3, 36.0), (22.62, 36.2), (22.62, 40.3)], "silver", bevel=0.05)
    wrap(engraved("100", 1.9, 0.26, spacing=0.2), 22.62, 38.6, 51.5, "lensink")
    wrap(lettering("ASA", 1.45, "Archivo", wght=480, wdth=112, spacing=0.12), 23.5, 37.35, 40.9, "inkwhite")


def cells(m, at):
    """The clear ring over the light cell: two rows of moulded lenses."""
    z = 38.75
    m.turn([(20.95, z), (13.1, z)], "bed", at=at, bevel=0, segments=96 if m.hero else 40, marks=0)
    count = 36
    for row, (r0, r1) in enumerate(((13.55, 17.0), (17.15, 20.75))):
        for i in range(count):
            a = 8.7 + 10 * (i + 0.5)
            shade = ("cell", "cellmid", "cell", "celldark")[(i * 7 + row * 3 + i // 5) % 4]
            m.mesh(place(tile(r0, r1, a, 10.0, m.hero), at=(AX, AY, z)), shade, shade="point")


def tile(r0, r1, angle, wide, fine):
    """One lens of the light cell: a cushion with a round outer edge."""
    nu, nv = (6, 6) if fine else (2, 2)
    half = math.radians(wide / 2 * 0.93)
    rows = []
    for u in np.linspace(-1, 1, nu + 1):
        line = []
        for w in np.linspace(0, 1, nv + 1):
            far = r1 - (r1 - r0) * 0.2 * u * u
            r = mix(r0, far, w)
            a = math.radians(angle) + half * u
            h = 0.62 * (1 - u * u) ** 0.6 * (1 - (2 * w - 1) ** 4) ** 0.6 + 0.02
            line.append((r * math.cos(a), r * math.sin(a), h))
        rows.append(line)
    v, n, f = quads(rows)
    n = np.where(n[:, 2:] < 0, -n, n)
    return _outward(v, n, f)


# -- Signs for the distance ------------------------------------------------


def person(x, scale=1.0):
    """Head and shoulders, drawn in outline."""
    head = sg.Point(x, 0.88 * scale).buffer(0.36 * scale, 8)
    body = sg.Polygon([(x - 0.78 * scale, -0.95 * scale), (x + 0.78 * scale, -0.95 * scale), (x + 0.66 * scale, 0.22 * scale), (x - 0.66 * scale, 0.22 * scale)]).buffer(0.12 * scale)
    return head, body


def traced(shape, width):
    return shape.buffer(width / 2).difference(shape.buffer(-width / 2))


def portrait():
    head, body = person(0, 1.15)
    return traced(head, 0.24).union(traced(body, 0.26))


def pair():
    out = sg.Polygon()
    for x in (-0.95, 0.95):
        head, body = person(x, 0.92)
        out = out.union(head).union(traced(body, 0.24))
    return out


def group():
    out = sg.Polygon()
    for x, y, s in ((-1.05, 0.25, 0.6), (0.0, 0.35, 0.6), (1.05, 0.25, 0.6), (-0.52, -0.5, 0.6), (0.52, -0.5, 0.6)):
        head, body = person(0, s)
        out = out.union(shapely.affinity.translate(head.union(traced(body, 0.2)), x, y))
    return out


def mountain():
    peaks = sg.Polygon([(-1.5, -1.0), (-0.8, 1.05), (-0.3, 0.15), (0.1, 0.8), (0.42, 0.3), (0.8, 1.05), (1.5, -1.0)])
    return traced(peaks, 0.28)
