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
    "plate": "chrome-clean#dddce3",
    "deck": "chrome-clean#c1c4d1",
    "base": "chrome-clean#d6d5dc",
    "shoe": "chrome-clean#eeeff9",
    "bright": "chrome-bright#e5e4eb",
    "skin": "woven@1*2.8#3e3e40",
    "band": "enamel-new#1e1a1e",
    "door": "enamel-new#282528",
    "frame": "gloss-black~0.50#232225",
    "seam": "matte-black",
    "hollow": "void",
    "pane": "window",
    "grey": "plastic-grey#575556",
    "dim": "plastic-grey#46464b",
    "dark": "plastic-grey#26262a",
    "glow": "flash",
    "silver": "aluminium#b8b6b9",
    "turned": "chrome-bright#b4b4b9",
    "barrel": "enamel-deep#1b1a1d",
    "film": "enamel-deep~0.58#06080b",
    "cell": "plastic-grey#97969a",
    "cellmid": "plastic-grey#686769",
    "celldark": "plastic-grey#1b1c20",
    "name": "matte-black#3e3c3d",
    "funnel": "lens-black#1f1d21",
    "wheel": "plastic~0.88#0f0b0f",
    "mid": "plastic-grey#77777d",
    "flag": "plastic-grey#a8684a",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "lensink": "ink-black",
    "inkred": "ink-red",
    "inkorange": "ink-orange",
    "inkwhite": "ink-white#f4f5f8",
    "inkmakerlens": "ink-white#f4f5f8",
    "inkyellow": "ink-yellow#d8a53a",
}

FACTORY = "chrome"
BLACK = "enamel-new"
ROLES = {
    "metal": ["plate", "deck"],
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
KNOB, RECESS = (40.45, 0.0), 10.2  # the rewind, and the radius of the hollow it sits in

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


def corner(face, side, r, wide=0.0):
    """The centre of a round corner, and the direction in which it meets the bow."""
    middle, depth, big = face
    x = side * (END - r) + max(side, 0) * wide
    s = math.copysign(1.0, depth)
    down = math.sqrt((big - r) ** 2 - (x - middle) ** 2)
    return np.array([x, s * (abs(depth) - big + down)]), np.array([(x - middle) / (big - r), s * down / (big - r)])


ROUND_FRONT, ROUND_REAR = 6.0, 8.0


def footprint(inset, y0, y1, wide=0.0):
    """
    A slice of the body: bowed front and back, straight ends, round corners. wide moves out
    the end with the latch, where the door stands a little proud.
    """
    p = {}
    for name, face, side, r in (("fl", FRONT, -1, ROUND_FRONT), ("fr", FRONT, 1, ROUND_FRONT), ("br", REAR, 1, ROUND_REAR), ("bl", REAR, -1, ROUND_REAR)):
        c, d = corner(face, side, r, wide)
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
    dip = Spline((22.2, 7.12), (23.2, 6.95), (23.9, 6.4), (24.9, 4.7), (25.7, 3.35), (27.4, 2.95), tangents=((1, 0), (1, 0)))
    base -= extrude(Plane.XY.offset(-30) * make_face([dip, Line((27.4, 2.95), (62, 2.95)), Line((62, 2.95), (62, 9)), Line((62, 9), (22.2, 9)), Line((22.2, 9), (22.2, 7.12))]), amount=33)
    # The latch sits in a recess that is open at the end
    base -= block(55.3, 62, 1.15, 8, 4.4, 9.9)
    base -= block(55.3, 62, 2.95, 8, 2.9, 4.5)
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
    m.add(footprint(0.35, SKIN, 53.6, 0.75) & (block(-70, 0, 0, 60, -30, -2.7) + block(0, 70, 0, 60, -30, 1.45)), "skin")
    rim = footprint(0.05, 53.4, 56.15, 0.75)
    rim = soft(rim, edges_at(rim, 56.15), 0.9)
    rim = soft(rim, edges_at(rim, 53.4), 0.35)
    m.add(rim & behind, "door")
    dip = Spline((22.4, 8.0), (24.0, 7.85), (24.7, 7.3), (25.9, 5.3), (26.6, 4.4), (28.4, 3.95), tangents=((1, 0), (1, 0)))
    line = [dip, Line((28.4, 3.95), (70, 3.95)), Line((70, 3.95), (70, 12)), Line((70, 12), (-70, 12)), Line((-70, 12), (-70, 8.0)), Line((-70, 8.0), (22.4, 8.0))]
    rail = footprint(0.05, 3.0, 10.86, 0.75) & extrude(Plane.XY.offset(-30) * make_face(line), amount=32.3)
    rail = soft(rail, edges_at(rail, 10.86), 0.3)
    outside = [e for e in rail.edges() if e.position_at(0.5).Y < 8.1 and e.position_at(0.5).Z < 2.2 and not (abs(e.tangent_at(0.5).Z) > 0.99 and 20 < e.position_at(0.5).X < 30)]
    rail = soft(rail, outside, 0.3)
    m.add(rail & behind, "door")
    # Its front edge at the end of the latch
    edge = plan(sg.Polygon([(56.5, 2.35), (58.05, 2.35), (58.7, 1.7), (58.7, 1.4), (56.5, 1.4)]), 4.0, 54.5)
    m.add(edge, "grey")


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
NOTCH = ((-28.7, -6.75, 59.06), (-27.55, -7.75, 62.65))
EYE = (17.9, 28.1)
FRONT_RAMP, REAR_RAMP = (10.0, 12.7), (15.3, 17.4)  # where the shoulder climbs to the raised deck, at the front and at the back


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
        x = p[0] - n[0] * shape["rim"]  # where the shoulder meets the deck
        shape["deck"] = mix(deck_low(x), deck_high(x), shape["up"])
        out.append(dict(p=np.asarray(p, float), n=np.asarray(n, float), side=side, low=low, **shape))

    def ahead(x):
        s, up = smooth(x, *FRONT_RAMP), smooth(x, -4.6, -2.0)
        z = bow(FRONT, x)
        return dict(up=up, crease=mix(66.85, 70.33, s), wall=mix(64.5, 69.35, s), ledge=z - mix(12.85, 12.75, s), rim=z - mix(11.5, 10.9, s), bend=1.0)

    def behind(x):
        s = smooth(x, *REAR_RAMP)
        z = -bow(REAR, x)
        return dict(up=s, crease=mix(66.8, 70.33, s), wall=mix(64.5, 69.2, s), ledge=z - mix(12.85, 12.75, s), rim=z - mix(11.6, 11.0, s), bend=1.0)

    left = dict(up=0.0, crease=66.7, wall=65.0, ledge=1.15, rim=2.7, bend=0.75)
    right = dict(up=1.0, crease=70.0, wall=68.4, ledge=0.9, rim=2.2, bend=0.4)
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

    keys = [fl, AX, fr, -4.6, -2.0, *FRONT_RAMP, WINDOW[0], WINDOW[1], *np.arange(-4.6, -2.0, fine), *np.arange(*FRONT_RAMP, fine)]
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
        profile.append((e["rim"] + 0.5, e["deck"] - 0.03))
        rows.append([(e["p"][0] - e["n"][0] * d, y, e["p"][1] - e["n"][1] * d) for d, y in profile])
    p = np.array(rows)
    v, n, _ = quads(rows, closed=True)
    n = n.reshape(p.shape)
    for i, e in enumerate(edge):
        n[i, : len(heights) + 2] = (e["n"][0], 0, e["n"][1])
        n[i, -2:] = (0, 1, 0)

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
    rim = [(q[-2][0], q[-2][2], q[-2][1], e["up"]) for q, e in zip(rows, edge)]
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
    crowned(m, lower, deck_low, "deck")
    crowned(m, upper, deck_high, "deck")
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
        for shape in letters if m.hero else [shapely.union_all(letters)]:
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
    strip = sg.Polygon([(3.95, 0.5), (30.2, 0.5), (30.2, 4.0), (3.5, 4.0), (3.5, 0.95)]).buffer(-0.2).buffer(0.2)
    panel = sg.Polygon([(3.76, 0.02), (wide - 0.02, 0.02), (wide - 0.02, high - 0.02), (0.02, high - 0.02), (0.02, 3.24)]).buffer(-0.25).buffer(0.25)
    m.mesh(bent(sg.Polygon([(x0 - 0.1, y0 - 0.1), (x0 + 3.9, y0 - 0.1), (x0 + 3.76, y0 + 0.02), (x0 + 0.02, y0 + 3.24), (x0 - 0.1, y0 + 3.35)]), FRONT, lift=0.0), "plate", shade="point")
    put(move(slab(panel.difference(clear).difference(ribbed).difference(strip), 0.9, edge=0.12), 0, 0, -0.9), "frame")
    put(move(slab(strip.buffer(-0.12), 0.6, edge=0.15), 0, 0, -0.85), "frame")
    put(move(flat(panel.difference(clear), print=False), 0, 0, -0.95), "seam")

    count = 10
    pitch = (ribbed.bounds[3] - ribbed.bounds[1]) / count
    for i in range(count):
        y = ribbed.bounds[1] + (i + 0.5) * pitch
        bar = sg.box(ribbed.bounds[0] + 0.05, y - 0.3, ribbed.bounds[2] - 0.05, y + 0.3)
        put(move(slab(bar, 0.62, edge=0.28, steps=3), 0, 0, -0.85), "frame", shade="point")

    # Inside: a shallow dark box, at its back the lens of the finder with what it mirrors
    deep = -3.1
    put(move(well(15.9, 11.8, -deep + 0.35), 8.83, 10.27, -0.4), "hollow")
    lay = lambda points, zone, up, round_=0.0: put(move(flat(sg.Polygon([(x - x0, y - y0) for x, y in points]).buffer(-round_).buffer(round_), print=False), 0, 0, deep + up), zone, shade="point")
    lay([(16.2, 56.0), (31.0, 56.0), (31.0, 67.4), (16.2, 67.4)], "dark", 0.0)
    lay([(19.95, 66.3), (19.9, 61.4), (21.6, 60.1), (25.0, 59.4), (25.3, 61.0), (25.3, 66.3)], "grey", 0.05, 0.5)
    lay([(25.3, 66.3), (25.25, 59.3), (29.4, 58.6), (29.5, 66.3)], "pane", 0.05, 0.2)
    lay([(25.5, 66.0), (25.45, 61.4), (29.3, 60.4), (29.3, 66.0)], "grey", 0.1, 0.3)
    if m.hero:
        lay([(27.1, 65.9), (27.1, 63.1), (28.0, 62.6), (29.25, 62.1), (29.25, 65.9)], "glow", 0.15, 0.15)
        for x in (25.6, 26.1, 26.6):
            lay([(x, 65.8), (x, 63.3), (x + 0.26, 63.1), (x + 0.26, 65.8)], "glow", 0.15)


# -- Release side ----------------------------------------------------------


def release_side(m):
    x, z = -23.9, 8.6
    y = deck_low(x)
    m.turn([(3.9, 0.08), (3.9, 1.1), (3.78, 1.2), (2.6, 1.22), (2.58, 1.26), (2.58, 4.55), (2.38, 4.75), (1.42, 4.75), (1.25, 4.55), (1.25, 2.4), (0, 2.4)], "bright", at=(x, y, z), axis="y", bevel=0.05, segments=56 if m.hero else 20, marks=0.3)
    m.turn([(3.3, -0.05), (3.3, 0.2)], "seam", at=(x, y, z), axis="y", bevel=0, segments=40)
    if m.hero:
        # The thread for the cable release
        for i in range(4):
            m.turn([(1.27, 4.3 - 0.4 * i), (1.08, 4.17 - 0.4 * i), (1.27, 4.04 - 0.4 * i)], "bright", at=(x, y, z), axis="y", bevel=0, segments=24, shade="point")

    # Window of the counter: grey glass flush with the deck, with an orange mark over half of it
    x0, x1, z0, z1 = COUNTER
    hole = sg.box(x0, z0, x1, z1)
    crowned(m, hole.buffer(0.05, join_style=2), deck_low, "seam", lift=-0.12, shade="point")
    crowned(m, hole.buffer(-0.16).buffer(-0.25).buffer(0.25), deck_low, "mid", lift=-0.05, shade="point")
    crowned(m, sg.box(x0 + 6.2, z1 - 2.75, x1 - 0.35, z1 - 0.55), deck_low, "flag", lift=0.0, shade="point")

    # Serial number, cut into the deck behind the release
    for i, digit in enumerate("2816453"):
        at = -16.4 - 2.5 * i
        m.mesh(label(engraved(digit, 1.7, 0.16, width=0.82), (at, deck_low(at), 0.9), "y"), "inkmodel", shade="point")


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
    sheet = [face_on(shape, a, b) for shape, a, b in ((bare.intersection(left), z0, z1), (whole.intersection(left), z0, -1.0), (bare.intersection(right), z0, z1), (whole.intersection(right), z0, 3.0))]
    m.add(sheet[0] + sheet[1] + sheet[2] + sheet[3], "shoe")

    # Contact with its tongue, let into the floor
    cx, cz = 7.3, -3.75
    ring = disc2d(4.05, at=(cx, cz), segments=48)
    tongue = sg.box(cx - 3.25, z0 + 0.05, cx + 3.25, cz)
    whole = ring.union(tongue)
    m.mesh(place(flat(whole.buffer(0.14), print=False), at=(0, floor + 0.035, 0), matrix=UP), "seam", shade="point")
    laid(m, whole.difference(disc2d(2.52, at=(cx, cz), segments=40)), floor - 0.1, floor + 0.1, "mid", edge=0.04, steps=1)
    m.mesh(place(flat(disc2d(2.38, at=(cx, cz), segments=40), print=False), at=(0, floor + 0.075, 0), matrix=UP), "shoe", shade="point")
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
    for a in np.linspace(0, 2 * math.pi, sides, endpoint=False):
        c, s = math.cos(a), math.sin(a)
        rows.append([(x + r * c, deck_high(x + r * c) * (1 - t) + level * t + d, z + r * s) for r, d, t in ((RECESS, 0.0, 0), (RECESS - 0.3, -0.03, 0), (RECESS - 0.65, -0.15, 0), (RECESS - 0.95, -0.38, 0.2), (RECESS - 1.15, -0.75, 0.5), (RECESS - 1.25, -1.6, 1), (8.0, -1.8, 1))])
    v, n, f = quads(rows, closed=True)
    out = np.column_stack([x - v[:, 0], np.full(len(v), 6.0), z - v[:, 2]])
    n = np.where(np.einsum("ij,ij->i", n, out)[:, None] < 0, -n, n)
    m.mesh(_outward(v, n, f), "deck")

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
    fluted(m, (x + 1.1, 0, z + 5.35), "bright", [(3.0, 69.0), (3.0, 71.45), (2.85, 71.6), (0, 71.6)], [(2.76, 69.0), (2.76, 71.45), (2.76, 71.6), (0, 71.6)], 46, [(0, 0), (0.45, 0), (0.6, 1), (0.85, 1), (1, 0)], axis="y")

    # Its top: a flat half with the pivot, and a half that is dished for the finger. An S parts them
    s = curve([(-1.15, r2), (-1.05, 4.7), (-0.75, 2.5), (-1.1, -0.6), (-2.0, -4.6), (-2.35, -r2)], steps=8)
    s = [tuple(np.array(q) * min(1.0, r2 / math.hypot(*q))) for q in s]
    a0, a1 = (math.atan2(q[1], q[0]) for q in (s[0], s[-1]))
    right = [(r2 * math.cos(a), r2 * math.sin(a)) for a in np.linspace(a1, a0, 49)]
    m.mesh(place(flat(sg.Polygon([*s, *right[1:-1]]).buffer(0), print=False), at=(x, top, z), matrix=UP), "deck")
    left = np.linspace(a0, a1 + 2 * math.pi, len(s))
    sink = lambda px, pz: 0.25 * smooth(r2 - math.hypot(px, pz), 0.0, 2.6)
    rows = []
    for (px, pz), a in zip(s, left):
        q = (r2 * math.cos(a), r2 * math.sin(a))
        rows.append([(x + mix(px, q[0], t), top - sink(mix(px, q[0], t), mix(pz, q[1], t)), z + mix(pz, q[1], t)) for t in (0, 0.2, 0.4, 0.55, 0.7, 0.8, 0.9, 1)])
    v, n, f = quads(rows)
    n[np.linalg.norm(n, axis=1) < 0.5] = (0, 1, 0)  # where both halves meet the rim
    m.mesh(_outward(v, np.where(n[:, 1:2] < 0, -n, n), f), "deck")
    v, n, f = quads([[(x + px, top, z + pz), (x + px, top - sink(px, pz) - 0.02, z + pz)] for px, pz in s])
    n[np.linalg.norm(n, axis=1) < 0.5] = (-1, 0, 0)
    m.mesh(_outward(v, np.where(n[:, :1] > 0, -n, n), f), "deck", shade="point")
    m.mesh(place(flat(sg.LineString(s[1:-1]).buffer(0.09, cap_style=2), print=False), at=(x, top + 0.02, z), matrix=UP), "mid", shade="point")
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
    opening = slot2d(9.07, 7.74, 1.4, at=(0.1, -0.57))
    m.mesh(place(slab(slot2d(14.4, 10.8, 1.9).difference(opening), 1.1, edge=0.55, steps=4), at=(x, y, z + 0.1), matrix=flip), "wheel")
    m.mesh(place(well(9.4, 8.0, 7.0), at=(x - 0.1, y - 0.57, z + 0.1), matrix=flip), "hollow")
    inner = sg.box(20.0, 59.2, 25.4, 64.5)
    shade_ = sg.box(18.2, 57.3, 27.7, 65.6).difference(inner)
    look = lambda shape, zone, deep: m.mesh(_outward(*(lambda v, n, f: (v, -n, f))(*place(flat(shape, print=False), at=(0, 0, z + deep)))), zone, shade="point")
    look(shade_, "seam", 1.35)
    look(sg.box(20.0, 59.2, 25.4, 60.35).union(sg.box(23.7, 59.2, 25.4, 64.5)), "dim", 1.6)
    look(sg.box(20.0, 60.35, 23.7, 64.5), "grey", 1.6)
    look(sg.box(20.0, 60.29, 23.7, 60.44), "inkyellow", 1.55)

    # Wheel that winds the film, in its notch
    x0, x1, top = NOTCH[1]
    middle = (x0 + x1) / 2
    z = behind(middle)
    m.add(block(NOTCH[0][0] - 0.3, NOTCH[0][1] + 0.3, 56.0, NOTCH[0][2] + 0.1, z + 2.2, z + 3) + block(x0 - 0.3, x1 + 0.3, 58.6, top + 0.1, z + 5.0, z + 6), "seam")
    for a, b, y0, y1 in ((*NOTCH[0][:2], PLATE_BACK, NOTCH[0][2]), (x0, x1, NOTCH[0][2], top)):
        walls = block(a - 0.5, a, y0, y1, z + 0.45, z + 5) + block(b, b + 0.5, y0, y1, z + 0.45, z + 5) + block(a - 0.5, b + 0.5, y1, y1 + 0.5, z + 0.45, z + 5)
        m.add(walls, "seam")
    for corner_ in ([(x0 - 0.1, 62.3), (x0 + 2.1, 62.72), (x0 - 0.1, 62.72)], [(x1 + 0.1, 62.3), (x1 - 2.1, 62.72), (x1 + 0.1, 62.72)]):
        m.mesh(bent(sg.Polygon([(-a, b) for a, b in corner_]), REAR, lift=0.0, turn=True), "plate", shade="point")
    at = (middle, 0, z + 12.0)
    if m.hero:
        fluted(m, at, "wheel", [(12.5, 58.9), (13.1, 59.15), (13.1, 61.3), (12.8, 61.55), (12.0, 61.6)], [(12.5, 58.9), (12.62, 59.15), (12.62, 61.3), (12.5, 61.55), (12.0, 61.6)], 66, [(0, 0), (0.42, 0), (0.55, 0.8), (0.7, 1), (0.85, 0.8), (1, 0)], axis="y")
    m.turn([*([] if m.hero else [(13.0, 59.0)]), (12.2, 61.6), (9.5, 61.65)], "seam" if m.hero else "wheel", at=at, axis="y", bevel=0, segments=48)
    bar = block(NOTCH[0][0] + 0.1, NOTCH[0][1] - 0.1, 56.75, NOTCH[0][2] - 0.05, z - 0.45, z + 2.4)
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

    ring([(22.5, 15.0), (22.5, 18.7)], "seam", bevel=0)

    # Aperture ring: a smooth band, then ribs that run out into the bevel, except where its figures are
    ring([(24.6, 18.45), (25.0, 18.55), (25.14, 18.68), (25.14, 19.62)], "silver", bevel=0.04, segments=None if m.hero else 48)
    plain = (38.8, 126.0)
    if m.hero:
        tips = [(25.14, 19.6), (25.14, 19.7), (25.14, 21.8), (24.86, 22.3)]
        floors = [(25.14, 19.6), (25.03, 19.7), (25.03, 21.8), (24.84, 22.3)]
        fluted(m, at, "silver", tips, floors, 133, [(0, 0), (0.6, 0), (0.68, 1), (0.92, 1), (1, 0)], start=plain[1], sweep=360 - plain[1] + plain[0])
        ring([(24.87, 22.26), (24.66, 22.6), (24.63, 22.7)], "silver", bevel=0.05)
    else:
        ring([(25.14, 19.6), (25.14, 21.8), (24.66, 22.6), (24.63, 22.7)], "silver", segments=48)
    sector(m, [(25.14, 19.6), (25.14, 21.74), (25.08, 21.86), (24.85, 22.32)], *plain, "silver")
    ring([(24.63, 22.65), (24.63, 24.85), (24.55, 25.1), (24.2, 25.2)], "silver", bevel=0.08, marks=0.8)
    wrap(brush([(-0.7, -1.03), (0.0, 1.03), (0.7, -1.03)], 0.24, smooth=False).union(sg.box(-0.48, -0.5, 0.48, -0.27)), 25.14, 20.7, 51.3, "inkred")
    for i, text in enumerate(("2.8", "4", "5.6", "8", "11", "16", "22")):
        wrap(engraved(text, 1.7, 0.2, spacing=0.2, width=0.88), 25.14, 20.75, 69.2 + 8.5 * i, "lensink")
    wrap(sg.box(-0.16, -0.85, 0.16, 0.85), 24.63, 24.2, 51.0, "inkred")

    focus_ring(m, at)
    for shape, a in ((portrait(), 60.2), (pair(), 82.2), (group(), 104.0), (mountain(), 122.1)):
        wrap(shape, 24.78, 27.1, a, "inkorange", slope=-6)

    film_ring(m, at, ring, wrap)

    # Front ring: a milled edge, a bright face and a fine thread inside
    ring([(22.4, 39.4), (22.6, 39.5), (22.6, 40.98), (22.5, 41.02)], "turned", bevel=0.03, segments=None if m.hero else 48)
    if m.hero:
        fluted(m, at, "turned", [(22.5, 41.0), (22.56, 41.1), (22.56, 41.5), (22.4, 41.75), (22.05, 41.9)], [(22.5, 41.0), (22.38, 41.1), (22.38, 41.4), (22.2, 41.6), (22.0, 41.76)], 264, [(0, 0), (0.3, 0), (0.7, 1), (1, 0)], smooth=20)
        ring([(22.08, 41.86), (21.55, 41.9), (21.3, 41.68)], "turned", bevel=0.05)
    else:
        ring([(22.5, 41.0), (22.4, 41.85), (21.3, 41.7)], "turned", bevel=0, segments=48)
    thread = [(21.32, 41.65)]
    for i in range(7 if m.hero else 0):
        thread += [(21.17 - i * 0.04, 41.44 - i * 0.33), (21.29 - i * 0.04, 41.3 - i * 0.33)]
    ring([*thread, (21.0, 39.2), (20.95, 38.9)], "turned", bevel=0, segments=120 if m.hero else 40)

    cells(m, at)

    # Name ring
    ring([(13.2, 38.6), (13.2, 41.95), (13.05, 42.09), (10.6, 42.09), (10.45, 41.95)], "name", bevel=0.05, marks=0)
    for a, b in ((12.7, 13.03), (10.62, 10.88)):
        m.mesh(place(flat(disc2d(b, inner=a, segments=96)), at=(AX, AY, 42.09 + LIFT)), "inkwhite", shade="point")
    names = (("O", 209.8), ("l", 203.5), ("y", 198.7), ("m", 191.3), ("p", 183.5), ("u", 176.5), ("s", 169.8), ("D", 153.8), (".", 149.5), ("Z", 143.4), ("u", 136.8), ("i", 131.3), ("k", 125.3), ("o", 119.7))
    rest = (("1", 102.2), (":", 94.8), ("2", 86.4), (".", 83.3), ("8", 80.1), ("f", 63.1), ("=", 53.7), ("4", 43.5), ("0", 36.7), ("m", 26.3), ("m", 16.2), ("L", -9.0), ("e", -15.1), ("n", -21.5), ("s", -27.9))
    rest += (("m", -46.1), ("a", -53.7), ("d", -60.2), ("e", -67.1), ("i", -81.7), ("n", -87.1), ("J", -100.6), ("a", -106.8), ("p", -113.3), ("a", -119.6), ("n", -125.9))
    for letters, zone in ((names, "inkmakerlens"), (rest, "inkwhite")):
        for letter, a in letters:
            shape = lettering(letter, 1.27, "Archivo", wght=640, wdth=84)
            x0, _, x1, _ = shape.bounds
            m.mesh(place(ring_text(shapely.affinity.translate(shape, -(x0 + x1) / 2, 0), 11.68, 42.09, at_angle=a), at=at), zone, shade="point")

    # Stepped funnel down to the glass
    funnel = [(10.5, 42.0), (10.42, 41.6)]
    for i in range(10 if m.hero else 0):
        r, z = 10.32 - i * 0.28, 41.35 - i * 0.62
        funnel += [(r, z), (r - 0.05, z - 0.42), (r - 0.25, z - 0.5)]
    ring([*funnel, (7.35, 34.9), (7.2, 34.3)], "funnel", bevel=0, smooth=20, segments=96)
    m.lens(Glass(at=(AX, AY, 33.6), radius=9.6, bulge=1.8, depth=4.5, iris=7.4, blades=6, coats=("#050f38", "#07090e", "#7a6250"), strength=9))


def sector(m, line, a0, a1, zone):
    """A smooth stretch of a ring with the given (r, z) profile."""
    count = 49 if m.hero else 12
    line = np.asarray(line, float)
    way = np.gradient(line, axis=0)
    normal = np.column_stack([way[:, 1], -way[:, 0]])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    angles = np.radians(np.linspace(a0, a1, count))
    rows = [[(AX + r * math.cos(a), AY + r * math.sin(a), z) for r, z in line] for a in angles]
    v, _, f = quads(rows)
    n = np.array([[(p * math.cos(a), p * math.sin(a), q) for p, q in normal] for a in angles]).reshape(-1, 3)
    m.mesh(_outward(v, n, f), zone, shade="point")


def focus_ring(m, at):
    """A cone that widens toward the front, with twelve blocks of ten slots cut into its front half."""
    z0, z1, r0, r1, floor = 25.35, 34.76, 24.58, 25.58, 25.02
    slope = (r1 - r0) / (z1 - z0)
    if not m.hero:
        m.turn([(24.3, z0), (r0, z0), (r1, z1), (23.3, z1)], "barrel", at=at, bevel=0.1, segments=48)
        return
    cone = lambda z: r0 + (z - z0) * slope
    cut = z0 + (floor - r0) / slope
    m.turn([(24.3, z0 - 0.05), (r0 - 0.05, z0), (r0, z0 + 0.05), (floor, cut)], "barrel", at=at, bevel=0)
    pitch, lean = 1.95, math.atan(slope)
    lands, blocks = [], []
    for k in range(12):
        middle = 53.4 + 30 * k
        # The smooth stretch after this block
        angles = np.radians(np.linspace(middle + 5 * pitch, middle + 30 - 5 * pitch, 5))
        profile = [(floor, cut), (cone(z1 - 0.12), z1 - 0.12), (r1 - 0.1, z1), (23.3, z1)]
        tilt = [(math.cos(lean), -math.sin(lean)), (math.cos(lean), -math.sin(lean)), (0.25, 0.97), (0, 1)]
        v, _, f = quads([[(r * math.cos(a), r * math.sin(a), z) for r, z in profile] for a in angles])
        lands.append(_outward(v, np.array([(p * math.cos(a), p * math.sin(a), q) for a in angles for p, q in tilt]), f))
        # Ten slots with upright walls, whose floors run level
        line = []
        for i in range(10):
            a = middle + (i - 4.5) * pitch
            line += [(a - pitch / 2, 0), (a - 0.5, 0), (a - 0.4, 1), (a + 0.4, 1), (a + 0.5, 0)]
        line.append((middle + 5 * pitch, 0))
        rows = []
        for a, deep in line:
            a, front = math.radians(a), mix(r1, floor, deep)
            rows.append([(r * math.cos(a), r * math.sin(a), z) for r, z in ((floor, cut), (front, z1), (23.3, z1))])
        g = np.array(rows)
        q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], 2).reshape(-1, 4, 3)
        normal = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
        blocks.append(kit._soften(q, normal, 20))
    m.mesh(place(merge(lands), at=at), "barrel")
    m.mesh(place(merge(blocks), at=at), "barrel", shade="point")


def film_ring(m, at, ring, wrap):
    """The film speed ring, open at one side where the chosen number shows."""
    ring([(23.95, 34.5), (23.95, 34.95), (23.5, 35.4), (23.5, 35.9)], "film", bevel=0.15)
    gap = (46.7, 56.3)
    line = [(23.5, 35.7), (23.5, 38.6), (23.35, 38.95), (22.95, 39.15), (22.9, 39.4), (22.9, 40.75), (22.75, 40.95), (22.3, 40.95)]
    if not m.hero:
        ring(line, "film", bevel=0.05, segments=48)
        return
    line = [tuple(q) for q in rounded(line, 0.22)]
    d = np.array(line)
    t = np.gradient(d, axis=0)
    normal = np.column_stack([t[:, 1], -t[:, 0]])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    spots = np.linspace(math.radians(gap[1]), math.radians(gap[0] + 360), 97)
    rows = [[(AX + r * math.cos(a), AY + r * math.sin(a), z) for r, z in line] for a in spots]
    v, _, f = quads(rows)
    n = np.array([[(a * math.cos(s), a * math.sin(s), b) for a, b in normal] for s in spots]).reshape(-1, 3)
    m.mesh(_outward(v, n, f), "film", shade="point")
    # The cut ends of the ring, and the barrel between them
    for a, s in ((gap[0], 1), (gap[1], -1)):
        a = math.radians(a)
        shape = [*line, (22.3, 35.7)]
        q = np.array([(AX + r * math.cos(a), AY + r * math.sin(a), z) for r, z in shape])
        side = s * np.array([-math.sin(a), math.cos(a), 0])
        tri = np.array([(len(q) - 1, i, i + 1) for i in range(len(q) - 2)])
        m.mesh(_outward(q, np.tile(side, (len(q), 1)), tri), "film", shade="point")
    ring([(23.2, 36.0), (23.2, 38.0), (23.05, 38.15), (22.6, 38.2)], "film", bevel=0.05)
    ring([(22.64, 38.15), (22.64, 41.0)], "silver", bevel=0)
    wrap(engraved("100", 1.3, 0.19, spacing=0.2), 22.64, 39.0, 51.5, "lensink")
    wrap(lettering("ASA", 1.28, "Archivo", wght=600, wdth=108, spacing=0.12), 23.5, 37.4, 41.2, "inkwhite")


def cells(m, at):
    """
    The clear ring over the light cell: three rows of small moulded lenses, 36 to the turn, side
    by side without gaps. Each gathers light at one edge and fades towards the other, and where it
    looks past the cell it is dark. The fading is made with the normals: how far a spot leans
    up or down sets how much of the light it catches.
    """
    z = 38.75
    sides = 96 if m.hero else 40
    m.turn([(21.0, z), (13.1, z)], "cellmid", at=at, bevel=0, segments=sides, marks=0)
    parts = {zone: [] for zone in ("cell", "cellmid", "celldark")}
    lean = (-2.0, -1.2, -0.7, -0.35, 0.0, 0.35)
    levels = {"cell": (96, 112, 129, 143, 153, 163), "cellmid": (72, 87, 103, 111, 117, 128)}
    dice = np.random.default_rng(35)

    def put(k, points, light, toward=(1, 0), up=0.05, soft_=0.15):
        """points are (how far across the lens, radius); light goes from one level to the other in the direction toward."""
        shape = sg.Polygon([(u * 3, r) for u, r in points])
        shape = shape.buffer(-soft_, join_style=2).buffer(soft_, 3) if m.hero and soft_ else shape
        v, _, f = flat(shape, print=False)
        if not len(f):
            return
        a, b = light if isinstance(light, tuple) else (light, light)
        zone = "cell" if max(a, b) > 128 else "cellmid" if max(a, b) > 62 else "celldark"
        if a != b and m.hero:
            v, f = _divide(v, f, 1.0)
        if zone == "celldark":
            tip = np.full(len(v), -0.7 if 7.3 + 10 * k < 180 else -0.1)
        else:
            s = v[:, 0] / 3 * toward[0] + (v[:, 1] - 17) / 3 * toward[1]
            s = (s - s.min()) / max(float(np.ptp(s)), 1e-6)
            tip = np.interp(a + (b - a) * s, levels[zone], lean)
        angle, r = np.radians(7.3 + 10 * k + v[:, 0] * 10 / 3), v[:, 1]
        n = np.column_stack([np.zeros(len(v)), tip, np.ones(len(v))])
        parts[zone].append(_outward(np.column_stack([AX + r * np.cos(angle), AY + r * np.sin(angle), np.full(len(v), z + up)]), n / np.linalg.norm(n, axis=1, keepdims=True), f))

    box = lambda u0, u1, r0, r1: [(u0, r0), (u1, r0), (u1, r1), (u0, r1)]
    for k in range(36):
        t = (12.3 + 10 * k) % 360
        if not m.hero:
            put(k, box(0.0, 1.0, 17.1, 19.9), (150, 118))
            put(k, box(0.0, 1.0, 14.9, 16.9), (72, 100) if t < 65 or t > 335 else (146, 112))
            continue
        go = float(dice.uniform(-8, 8))
        base = lambda r0, r1, a, b, toward=(1, 0): put(k, box(0, 1, r0, r1), (a + go, b + go), toward, 0.03, 0)
        over = lambda points, a, b, toward=(1, 0), soft_=0.15, up=0.06: put(k, points, (a + go, b + go), toward, up, soft_)
        dark = lambda points, a=45, soft_=0.05: put(k, points, a, up=0.1, soft_=soft_)
        # Outer row
        if t >= 340 or t < 62:
            base(17.05, 20.8, 124, 92, (1, 0.6))
            over([(0.02, 17.4), (0.9, 17.4), (0.94, 18.7), (0.6, 19.5), (0.03, 19.3)], 158, 118, (1, 0.5), 0.3)
            over([(0.56, 17.4), (0.7, 17.4), (0.42, 19.4), (0.32, 19.4)], 108, 118, (0, 1), 0, 0.08)
            dark([(0.0, 17.2), (0.5, 17.05), (1.0, 17.2), (1.0, 17.42), (0.5, 17.24), (0.0, 17.42)], 55, 0)
        elif t < 102:
            base(17.05, 20.8, 122, 94, (1, 0.6))
            over([(0.03, 19.6), (0.97, 19.6), (0.85, 20.2), (0.5, 20.45), (0.15, 20.2)], 132, 108, (1, 0.3))
            over([(0.02, 17.1), (0.92, 17.1), (0.9, 18.3), (0.6, 19.1), (0.02, 19.3)], 152, 116, (1, 0.7), 0.4)
        elif t < 165:
            base(17.05, 20.8, 116, 92, (0.3, 1))
            over([(0.02, 19.1), (0.98, 19.1), (0.92, 19.7), (0.5, 20.05), (0.08, 19.75)], 130, 108, (1, 0.4))
            over([(0.01, 17.05), (0.94, 17.05), (0.95, 18.3), (0.76, 18.9), (0.03, 19.0)], 154, 116, (1, 0.6), 0.45)
        elif t < 245:
            base(17.05, 20.8, 120, 86, (0.2, 1))
            over([(0.02, 17.95), (0.98, 17.95), (0.94, 18.6), (0.72, 19.25), (0.42, 19.65), (0.14, 19.6), (0.02, 19.2)], 158, 112, (1, -0.2), 0.12)
            over([(0.5, 18.0), (0.62, 18.0), (0.4, 19.6), (0.3, 19.6)], 118, 124, (0, 1), 0, 0.08)
            dark(box(0.02, 0.42, 17.1, 18.15) if t < 182 else [(0.12, 17.05), (0.88, 17.05), (0.68, 17.7), (0.5, 18.15), (0.3, 17.7)], 50)
        elif t < 300:
            base(17.05, 20.8, 128, 110, (1, 0.5))
            over([(0.02, 17.12), (0.8, 17.12), (0.78, 17.9), (0.5, 18.35), (0.2, 18.3), (0.02, 17.9)], 156, 124, (1, 0.3), 0.15)
            over([(0.05, 19.0), (0.95, 19.75), (0.95, 19.95), (0.05, 19.25)], 146, 132, (1, 0), 0)
            if t < 275:
                over(box(0.82, 0.98, 17.2, 18.2), 82, 92, (0, 1), 0.05, 0.08)
        else:
            base(17.05, 20.8, 140, 114, (1, 0.5))
            over([(0.05, 17.35), (0.97, 17.2), (0.95, 18.0), (0.62, 18.65), (0.3, 18.4), (0.08, 17.8)], 160, 126, (1, 0.5), 0.12)
            over([(0.2, 18.9), (0.32, 18.9), (0.78, 20.3), (0.66, 20.3)], 106, 112, (0, 1), 0, 0.08)
        # Middle row
        if t >= 340 or t < 15:
            base(14.9, 17.05, 100, 78)
            dark(box(0.32, 0.76, 15.1, 16.95), 48)
        elif t < 62:
            base(14.9, 17.05, 96, 124, (1, -0.5))
            over([(0.58, 14.95), (1.0, 14.95), (1.0, 16.5), (0.86, 16.0)], 152, 118, (-1, 1), 0.02, 0.08)
            dark([(0.08, 17.0), (0.94, 17.0), (0.82, 16.0), (0.62, 15.4), (0.42, 15.4), (0.2, 16.0)], 34, 0.1)
        elif t < 102:
            base(14.9, 17.05, 120, 100)
            over([(0.03, 14.95), (0.98, 14.95), (0.98, 15.7), (0.62, 16.5), (0.2, 16.9), (0.03, 16.4)], 160, 118, (1, -0.4))
            dark([(0.0, 17.0), (0.36, 17.0), (0.02, 16.15)], 50, 0)
        elif t < 165:
            base(14.9, 17.05, 90, 108)
            over([(0.0, 14.9), (1.0, 14.9), (0.97, 15.6), (0.82, 16.2), (0.57, 16.65), (0.28, 16.88), (0.0, 16.9)], 158, 112, (1, -0.3), 0.08)
        elif t < 245:
            base(14.9, 17.05, 124, 104, (0.3, -1))
            over([(0.0, 15.6), (1.0, 15.7), (1.0, 16.5), (0.0, 16.6)], 154, 134, (1, 0), 0)
        elif t < 300:
            base(14.9, 17.05, 136, 112, (1, -0.4))
            over([(0.04, 15.6), (0.9, 15.6), (0.6, 16.6), (0.04, 16.75)], 146, 124, (1, 0.4), 0.25)
        else:
            base(14.9, 17.05, 126, 98, (1, -0.4))
            over([(0.1, 15.2), (0.3, 15.2), (0.85, 16.8), (0.65, 16.8)], 138, 122, (0, 1), 0.05)
        # Inner row, half in the shade of the name ring
        if t >= 330 or t < 62:
            put(k, box(-0.01, 1.01, 13.1, 14.6), 55, up=0.04, soft_=0)
        elif t >= 300:
            base(13.1, 14.75, 98, 74, (0.2, 1))
        else:
            base(13.1, 14.9, 146, 118)
            if 95 < t < 200:
                over(box(0.8, 1.0, 13.4, 14.4), 92, 80, (0, 1), 0.02)
    for zone, found in parts.items():
        if found:
            m.mesh(merge(found), zone, shade="point")
    m.turn([(21.0, z + 0.14), (20.68, z + 0.14)], "celldark", at=at, bevel=0, segments=sides, marks=0)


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
