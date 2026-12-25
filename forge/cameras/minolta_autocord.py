"""
Minolta Autocord with the Optiper-MVL shutter and the scale in metres, black leather and chrome,
with the hood closed.

All of it is measured from one copy, in seven studio views that were solved together (shop-1-1 to shop-1-7).
"""

from kit import *
from kit import _divide, _soften
from parts import *
from scipy.interpolate import Akima1DInterpolator, PchipInterpolator

# Names of the maker and of the model live in zones of their own, so the app can hide them:
# "inkmaker*" and "markmaker*" say who made it, "inkmodel*" and "markmodel*" which model it is.
ZONES = {
    "trim": "chrome#cccdd4",
    "satin": "aluminium#bab8ba",
    "plate": "chrome-clean#cecdce",
    "ring": "aluminium#d6d4d7",
    "scale": "silver-paint#e8e8ea",
    "band": "aluminium#e6e6e8",
    "bright": "chrome-bright#979696",
    "polish": "chrome-bright#c2c2c7",
    "rim": "chrome-bright#d6d7da",
    "turned": "chrome-turned#bec0c6",
    "steel": "chrome-clean#cfcfd5",
    "gloss": "enamel-deep",
    "lacquer": "chrome-bright#343333",
    "black": "enamel-deep#262326",
    "matt": "satin-black~0.74#0c0b0e",
    "crackle": "creased@0.7*0.8#3c3a3c",
    "skin": "lumped*0.72#302b30",
    "grain": "lumped*0.72#353235",
    "weave": "enamel-new~0.93#130b12",
    "funnel": "chrome-bright#292929",
    "face": "lens-black#1b171b",
    "dark": "matte-black",
    "void": "void",
    "hole": "cell#5a3f2a",
    "smoke": "plastic-smooth#4a4340",
    "card": "enamel-white",
    "ink": "ink-white",
    "inkdark": "ink-black",
    "inkred": "ink-red#a80f1c",
    "inkcream": "ink-white#d8cf9e",
    "red": "enamel-red#b00f1e",
    "markmaker": "aluminium#dadada",
    "markmodel": "aluminium#dadada",
    "markmakerside": "enamel-new~0.93#130b12",
    "markmodelside": "enamel-new~0.93#130b12",
    "inkmaker": "ink-white",
    "inkmodel": "ink-grey#85868a",
    "inkmodellens": "ink-white",
}

FACTORY = "two-tone"
ROLES = {
    "metal": ["trim", "satin", "plate", "ring", "polish", "rim"],
    "base": ["gloss", "lacquer", "black", "matt", "crackle"],
    "ink": ["inkdark", "inkmodel"],
    "skin": ["skin", "grain"],
    "barrel": [],
    "barrel-ink": ["inkmaker", "inkmodellens"],
}

SIDE = 38.5  # half the width of the body
FRONT, BACK = 37.3, -37.2
DECK = 127.0
BOARD = 51.4  # face of the front box
PLATE = 60.5  # plate around both lenses
VIEW, TAKE = (0.0, 94.9), (0.0, 52.0)
# Where the leather is cut away for the clip of the crank, in (z, y)
CLIP = sg.Polygon([(-20.6, 112.0), (-20.4, 117.4), (-17.0, 120.0), (-11.5, 119.6), (-10.0, 117.0), (-6.5, 106.7), (-7.5, 105.3), (-14, 103.8), (-18.6, 103.2)]).buffer(-2.2, 12).buffer(2.2, 12).simplify(0.02)


def build(m):
    shell(m)
    door(m)
    base(m)
    hood(m)
    name_housing(m)
    front_box(m)
    focus(m)
    shroud(m)
    display(m)
    flash_switch(m)
    lenses(m)
    levers(m)
    connections(m)
    for s in (-1, 1):
        lug(m, s)
        hinge(m, s)
    shoe(m)
    film_knobs(m)
    dial(m)
    crank(m)
    small_parts(m)
    if not m.hero:
        m.parts[:] = [p for p in m.parts if np.linalg.norm(np.ptp(p.v, axis=0)) > 7.0 and not p.zone.startswith("ink")]


# -- Shapes ----------------------------------------------------------------

mirror = lambda shape: shapely.affinity.scale(shape, -1, 1, origin=(0, 0))
unary_union = shapely.ops.unary_union
move = shapely.affinity.translate
turned = lambda shape, angle: shapely.affinity.rotate(shape, angle, origin=(0, 0))
rounding = lambda shape, r: shape.buffer(-r, 12).buffer(r, 12)  # rounds the corners that stick out
hollows = lambda shape, r: shape.buffer(r, 12).buffer(-r, 12)  # and the ones that go in


def rough(m, shape, by=0.15):
    """The outline as it is, or with fewer corners when the camera stands on the rack."""
    return shape if m.hero else shape.simplify(by)


def both(right):
    """A polygon from the points of its right half, listed from the bottom up."""
    return sg.Polygon([*right, *[(-x, y) for x, y in right[::-1] if x > 1e-6]]).buffer(0)


def sector(r0, r1, a, b, steps=24):
    """Part of a ring, in degrees."""
    t = np.radians(np.linspace(a, b, steps))
    return sg.Polygon([*[(r1 * math.cos(q), r1 * math.sin(q)) for q in t], *[(r0 * math.cos(q), r0 * math.sin(q)) for q in t[::-1]]])


def fitted(text, height, stroke, wide, stretch=1.0, **style):
    """Engraved words, their letters spaced out to a given width."""
    size = lambda s: np.ptp(np.array(engraved(text, height, stroke, spacing=s, width=stretch, **style).bounds)[[0, 2]])
    a, b = size(0.1), size(0.5)
    return engraved(text, height, stroke, spacing=0.1 + 0.4 * (wide - a) / max(b - a, 1e-6), width=stretch, **style)


def eased(profile, by):
    """Cuts every corner of an (r, z) profile with one small facet. Long faces get a point beside it, so they stay flat."""
    p = [np.array(q[:2], float) for q in profile]
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        ab, bc = b - a, c - b
        la, lc = np.linalg.norm(ab), np.linalg.norm(bc)
        cut = min(by, la * 0.45, lc * 0.45)
        if ab @ bc / la / lc > 0.9 or cut < 0.01:
            out.append(b)
            continue
        out += [b - ab / la * (cut + 0.12)] if la > 1.2 else []
        out += [b - ab / la * cut, b + bc / lc * cut]
        out += [b + bc / lc * (cut + 0.12)] if lc > 1.2 else []
    return [tuple(q) for q in [*out, p[-1]]]


def knurl(radius, z0, z1, count, depth, rows):
    """Crossed knurling with sharp points, around a barrel along +Z."""
    dz = (z1 - z0) / (2 * rows)
    point = lambda u, v, r: np.stack([r * np.cos(u / count * 2 * math.pi), r * np.sin(u / count * 2 * math.pi), z0 + v * dz], -1)
    j, i = np.meshgrid(np.arange(1, 2 * rows), np.arange(count), indexing="ij")
    u, j = (i + 0.5 * (j % 2)).ravel(), j.ravel().astype(float)
    ring = [point(u - 0.5, j, radius - depth), point(u, j - 1, radius - depth), point(u + 0.5, j, radius - depth), point(u, j + 1, radius - depth)]
    top = point(u, j, radius)
    v = np.concatenate([np.stack([ring[k], ring[(k + 1) % 4], top], 1) for k in range(4)])
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return v.reshape(-1, 3), np.repeat(n, 3, 0), np.arange(3 * len(v)).reshape(-1, 3)


def spin(m, profile, zone, at=(0, 0, 0), axis="z", ease=0.12, **options):
    """A small turned part. Its corners are one facet each, shaded as if they were round."""
    m.turn(eased(profile, ease) if m.hero else profile, zone, at=at, axis=axis, bevel=0, smooth=50, **options)


def milled(m, low, band, high, zone, teeth, matrix=None, at=(0, 0, 0), axis="z", segments=40, marks=0.5, smooth=40):
    """A turned part with milling on the middle one of its three profiles. teeth = (count, depth, shape)."""
    count, depth, shape = teeth
    pieces = [(low, None, segments), (band, (count, depth, band[0][1], band[-1][1], shape), None), (high, None, segments)] if m.hero else [([*low, *band[1:-1], *high], None, segments)]
    spot, turned = np.asarray(at, float), (matrix if matrix is not None else AXES[axis])[:, 2]
    for profile, cut, sides in pieces:
        mesh = place(lathe(profile, segments=sides, bevel=0, smooth=smooth, teeth=cut), at=at, axis=axis, matrix=matrix)
        m.mesh(mesh, zone, shade="point" if m.hero else "atlas", turned=(spot, turned, marks))


def coarse(m, profile, keep):
    """The profile itself, or for the rack only those of its points."""
    return profile if m.hero else [profile[i] for i in keep]


def pad(m, r, at, axis="z", zone="skin", segments=36):
    """A round piece of leather let into a knob."""
    m.turn([(r, 0), (r - 0.7, 0), (0, 0)], zone, at=at, axis=axis, bevel=0, marks=0, segments=segments)


def pressed(shape, thick, edge, height, reach=2.0, steps=3):
    """A part cut from sheet and then pressed: height(x, y) says how far its front lies out."""
    v, n, f = slab(shapely.segmentize(shape, reach), thick, edge=edge, steps=steps)
    vn, f = _divide(np.hstack([v, n * 1e-3]), f, reach)
    v, n = vn[:, :3].copy(), vn[:, 3:] * 1e3
    x, y, e = v[:, 0], v[:, 1], 0.05
    dx, dy = (height(x + e, y) - height(x - e, y)) / (2 * e), (height(x, y + e) - height(x, y - e)) / (2 * e)
    n = np.column_stack([n[:, 0] - dx * n[:, 2], n[:, 1] - dy * n[:, 2], n[:, 2]])
    v[:, 2] += height(x, y) - thick
    return v, n / np.linalg.norm(n, axis=1, keepdims=True), f


AXIS = {1: "x", -1: "-x"}


def beside(m, mesh, s, x, zone, at=(0.0, 0.0), turn=0.0, **options):
    """Puts something that faces +Z on a side of the body, x from the middle. at is (z, y). s is 1 for the film knobs, -1 for the crank."""
    m.mesh(place(mesh, at=(s * x, at[1], at[0]), axis=AXIS[s], turn=turn), zone, **options)


def seen(shape, s):
    """A shape drawn in (z, y), as someone sees it who looks at that side."""
    return mirror(shape) if s > 0 else shape


def sheet(shape, s, x0, x1):
    """A solid for one of the sides, drawn in (z, y), from x0 to x1 away from the middle."""
    return extrude(solid2d(shape, Plane(origin=(s * x0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))), amount=x1 - x0, dir=(s, 0, 0))


def outer_edges(part, s, x):
    return [e for e in part.edges() if abs(e.bounding_box().min.X - s * x) < 0.02 and abs(e.bounding_box().max.X - s * x) < 0.02]


def slab_beside(shape, s, thick, edge, x=SIDE - 0.05, steps=2):
    """A flat part cut from sheet, drawn in (z, y), lying on one of the sides."""
    return place(slab(seen(shape, s), thick, edge=edge, steps=steps), at=(s * x, 0, 0), axis=AXIS[s])


def along(a, b, side=(1.0, 0, 0)):
    """Turns +Z to point from a to b, for parts that lie askew."""
    z = np.subtract(b, a) / np.linalg.norm(np.subtract(b, a))
    x = np.cross(np.cross(z, side), z)
    x /= np.linalg.norm(x)
    return np.column_stack([x, np.cross(z, x), z])


# -- Body ------------------------------------------------------------------


def shell(m):
    """A black box whose sides carry leather in a chrome rim."""
    m.add(sheet(sg.box(-30.2, 5.6, 36.6, 125.6), -1, 37.5, -37.5), "gloss")
    front = rounding(both([(37.9, 4.6), (38.45, 5.3), (38.45, 123.9), (37.65, 126.6), (0, 126.7)]), 0.3)
    plate = face_on(rough(m, front.difference(recess())), 35.4, FRONT)
    m.add(soft(plate, [e for e in plate.edges() if e.center().Z > FRONT - 0.01], 0.35) if m.hero else plate, "crackle")
    m.mesh(place(flat(recess().buffer(0.1), print=False), at=(0, 0, FRONT - 1.15)), "black")
    for s in (-1, 1):
        rim = sg.box(-29.9, 10.2, FRONT - 0.05, 124.95)
        rim = rim.difference(sg.box(-31, 9, -23.4, 16.7).difference(sg.Point(-23.4, 16.7).buffer(6.5, 14)))
        field = rounding(sg.box(-28.5, 11.7, 35.3, 123.75), 2.0)
        field = field.difference(sg.box(-29, 11, -23.5, 16.7).difference(sg.Point(-23.5, 16.7).buffer(5.0, 12)))
        if s > 0:
            # The leather makes room for the knobs
            for z, y, r, away in ((-19.4, 97.5, 8.85, (-31, 0)), (-24.1, 115.7, 4.9, (-31, 0)), (15.6, 20.05, 8.85, (0, 9))):
                corner = sg.box(away[0], y - r, z, y + r) if away[0] else sg.box(z - r, away[1], z + r, y)
                field = field.difference(sg.Point(z, y).buffer(r, 24).union(corner))
            field = rounding(field, 0.9)
        m.mesh(slab_beside(rim.difference(field).simplify(0.012 if m.hero else 0.25), s, 1.05, 0.15, x=37.45), "satin")
        leather = field.buffer(-0.05)
        if s < 0 and m.hero:
            leather = leather.difference(sg.Point(22.4, 90.8).buffer(3.0, 16)).difference(sg.Point(21.9, 37.4).buffer(2.2, 16)).difference(CLIP)
        m.mesh(slab_beside(leather.simplify(0.015 if m.hero else 0.25), s, 0.8, 0.12, x=37.6), "grain")
    # The deck is a tray with the hood in it
    tray = block(-38.45, 38.45, 124.98, DECK, -30.1, FRONT - 0.04)
    tray = soft(tray, [e for e in edges_at(tray, DECK) if abs(e.center().X) > 38 or e.center().Z < -30], 0.8) - block(-36.9, 36.9, 126.0, 130, -28.8, 45)
    m.add(tray, "gloss")
    for x in (-35.2, 35.2):
        for z, turn in ((25.5, 60), (-18.5, 15)):
            m.mesh(place(screw(1.25, height=0.8, turn=turn + x, dome=0.3), at=(x, 125.95, z), axis="y"), "steel", shade="point")


def door(m):
    """Back and floor in one piece. It opens downward on the hinge at the front."""

    def bend(half, low, high, rear, front, r, top=0.0):
        part = block(-half, half, low, high, rear, front)
        if top:
            part -= hull([(x, y, z) for x in (-50, 50) for y, z in ((high - top * 0.72, rear - 1), (high + 5, rear - 1), (high + 5, rear + top + 4.2), (high, rear + top))])
        return soft(part, [e for e in part.edges() if abs(e.center().Y - low) < 0.01 and abs(e.center().Z - rear) < 0.01], r)

    outside = bend(38.45, 5.5, 125.2, BACK, 35.3, 10.0, top=6.0)
    rear_top = [e for e in outside.edges() if abs(e.center().X) < 0.1 and e.center().Z < BACK + 0.02 and e.center().Y > 100]
    outside = soft(outside, rear_top, 3.0)
    whole = outside - bend(45, 9.9, 140, -30.5, 45, 6.9)
    edge = [e for e in whole.edges() if abs(abs(e.center().X) - 38.45) < 0.02 and (e.center().Z < -33 or e.center().Y < 8) and e.center().Z < 34]
    m.add(soft(whole, edge, 1.9), "black")
    leather = bend(35.0, 5.3, 117.4, BACK - 0.2, 29.6, 10.2) - bend(45, 6.0, 130, BACK + 0.6, 45, 9.3)
    leather = soft(leather, [e for e in leather.edges() if abs(abs(e.center().X) - 35.0) < 0.02 and e.center().Y > 117.3 and abs(e.bounding_box().size.Z) > 0.3], 2.2)
    m.add(leather, "grain")
    for x in (-21.8, 21.8):
        m.mesh(place(flat(disc2d(1.1, segments=20), print=False), at=(x, 52.7, BACK - 0.22), axis="-z"), "void", shade="point", seen="hero")
        m.mesh(place(screw(0.82, height=0.06, turn=30 + x, dome=0.4, width=0.26), at=(x, 52.7, BACK - 0.2), axis="-z"), "bright", shade="point")
    # Hinge rod below the front
    m.turn([(1.02, -38.6), (1.02, 38.6)], "satin", at=(0, 3.55, 31.2), axis="x", bevel=0, marks=0.1, segments=20)


def base(m):
    y = 5.3
    at = (0, y, 0.2)
    spin(m, [(15.1, -0.3), (15.1, 2.9), (14.3, 3.9), (10.75, 3.9), (10.75, 3.3)], "satin", at=at, axis="-y", ease=0.08, marks=0.5, segments=76)
    m.turn([(10.8, 3.6), (6.7, 3.6)], "grain", at=at, axis="-y", bevel=0, marks=0, segments=60)
    spin(m, [(6.75, 3.3), (6.75, 3.95), (3.5, 3.95), (3.2, 3.6), (3.2, -3), (0, -3)], "satin", at=at, axis="-y", ease=0.1, marks=0.4, segments=44)
    for k in range(4):
        m.turn([(3.25, 3.2 - k * 1.25), (2.65, 2.7 - k * 1.25), (3.25, 2.2 - k * 1.25)], "steel", at=at, axis="-y", bevel=0, seen="hero", marks=0, segments=20)
    for x in (-30.75, 30.75):
        spin(m, coarse(m, [(3.05, -0.2), (3.05, 0.75), (2.75, 1.15), (2.1, 1.25), (2.1, 2.9), (1.97, 3.7), (1.55, 4.45), (0.85, 4.92), (0.5, 4.95), (0, 4.85)], (0, 1, 3, 6, 9)), "satin", at=(x, y, -20.4), axis="-y", marks=0.1, segments=28)


# -- Hood ------------------------------------------------------------------


def loft(loops, smooth=40):
    """A skin over closed lines with the same number of points each. They run counterclockwise and follow each other from the front to the back."""
    quads = np.concatenate([np.stack([a, b, np.roll(b, -1, 0), np.roll(a, -1, 0)], 1) for a, b in zip(loops, loops[1:])])
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-10
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def flowing(points, count):
    """A smooth line through points in a row."""
    return Akima1DInterpolator(np.arange(len(points)), np.array(points, float), method="makima")(np.linspace(0, len(points) - 1, count))


def hood(m):
    foot = block(-32.5, 32.5, 125.9, 134.0, -28.3, 37.0)
    foot = soft(foot, [e for e in foot.edges() if abs(e.center().Y - 129.95) < 0.1 and e.center().Z < 0], 1.0)
    slot = slot2d(31, 2.5, 1.2, at=(0, 131.4))
    foot -= face_on(rough(m, slot), -30, -27.0)
    m.add(foot, "crackle")
    m.mesh(place(slab(slot2d(29.6, 1.1, at=(0, 131.5)), 1.0, edge=0.45), at=(0, 0, -26.95), axis="-z"), "gloss", shade="point", seen="hero")
    # Lid. From the leather it falls off to the sides, more and more
    half, front, rear = 34.2, 38.2, -29.0
    deep, back = (front - rear) / 2, -(front + rear) / 2
    turns = np.radians(np.linspace(0, 90, 9 if m.hero else 3))
    fall = [(6.0, 144.97), (4.6, 144.72), (3.2, 144.3), (2.1, 143.75), (1.25, 143.1), (0.6, 142.3), (0.2, 141.35), (0.0, 140.2), (0.0, 139.0), (0.0, 133.6), (1.8, 133.6)]
    loops = []
    for i, y in fall if m.hero else [fall[k] for k in (0, 3, 6, 9, 10)]:
        r = 2.3 - 0.18 * i
        corner = lambda sx, sy, a: np.column_stack([sx * (half - i - r) + r * np.cos(turns + a), back + sy * (deep - i - r) + r * np.sin(turns + a), np.full(len(turns), y)])
        loops.append(np.concatenate([corner(1, -1, -math.pi / 2), corner(1, 1, 0), corner(-1, 1, math.pi / 2), corner(-1, -1, math.pi)]))
    m.mesh(place(loft(loops), axis="y"), "gloss")
    for x in (-half + 0.3, half - 0.3):
        m.turn([(0.6, -0.1), (0.6, 0.15), (0.3, 0.3), (0, 0.32)], "gloss", at=(x, 141.6, 34.2), axis="x" if x > 0 else "-x", bevel=0, seen="hero", segments=14)
    middle = 3.7
    on_top = lambda mesh, zone, y=144.95, **options: m.mesh(place(mesh, at=(0, y, 0), axis="y"), zone, **options)
    square = lambda w, h, r: slot2d(w, h, r, at=(0, -middle))
    on_top(slab(square(56.7, 57.1, 1.2).difference(square(55.3, 55.7, 0.5)), 0.3, edge=0.1), "satin", shade="point")
    on_top(slab(square(55.2, 55.6, 0.5).difference(square(47.9, 48.2, 1.8)), 0.2, edge=0.1), "grain")
    on_top(slab(square(47.8, 48.1, 1.8).difference(square(46.0, 46.3, 1.2)), 0.42, edge=0.3, steps=3), "gloss")
    on_top(slab(square(46.1, 46.4, 1.2).difference(square(41.6, 42.6, 0.8)), 0.1, edge=0.04), "void")
    on_top(slab(square(44.6, 45.0, 1.4).difference(square(41.6, 42.4, 0.8)), 0.36, edge=0.3, steps=3), "gloss")
    on_top(slab(square(41.7, 42.5, 0.8), 0.18, edge=0.05), "grain")
    emblem(m, middle)


def emblem(m, middle):
    """Chiyoko, the short name of the maker, in the shape of a cut stone. It reads from the front."""
    y = 145.1
    corner = lambda x, z, r: sg.Point(x, z).buffer(r, 20)
    plate = shapely.ops.unary_union([corner(-4.6, -0.5, 3.9), corner(4.6, -0.5, 3.9), corner(0.05, -7.4, 3.2)]).convex_hull
    plate = move(plate, 0, 3.1 - middle)
    m.mesh(place(slab(plate, 0.62, edge=0.4, steps=3), at=(0, y, 0), axis="y"), "gloss")
    arc = [(5.0 - 10.5 * t, -0.5 + 0.92 * 4 * t * (1 - t)) for t in np.linspace(0, 1, 13)]
    lines = [
        [(-4.1, 1.95), (3.75, 1.95), (5.3, 0.2), *arc, (-5.9, 0.2), (-4.1, 1.95)],
        [(-5.43, -1.67), (-6.53, -1.67), (-7.1, -2.4), (-6.1, -3.73), (-5.43, -3.73)],
        [(-4.8, -1.2), (-4.8, -3.73)], [(-3.73, -1.0), (-3.73, -3.73)], [(-4.8, -2.5), (-3.73, -2.5)],
        [(-2.63, -0.75), (-2.63, -3.73)],
        [(-1.73, -0.65), (-0.93, -2.17), (-0.13, -0.65)], [(-0.93, -2.17), (-0.93, -3.78)],
        [(1.03 + 0.5 * math.cos(t), -2.23 + math.copysign(1.0, math.sin(t)) * 1.0 + 0.5 * math.sin(t)) for t in np.linspace(0.01, 2 * math.pi + 0.01, 25)],
        [(2.5, -0.8), (2.5, -3.73)], [(3.63, -0.98), (2.63, -2.5), (3.8, -3.73)],
        [(4.8, -1.6), (5.63, -1.6), (6.17, -2.33), (5.3, -3.73), (4.8, -3.73), (4.8, -1.6)],
        [(-3.17, -4.7), (2.33, -4.7), (0.4, -8.3), (-1.2, -8.3), (-3.17, -4.7)],
    ]
    marks = shapely.ops.unary_union([sg.LineString(p).buffer(0.31 if i in (0, 12) else 0.27, 3) for i, p in enumerate(lines)])
    m.mesh(label(move(marks, 0.42, 3.5 - middle).simplify(0.01), (0, y + 0.62, 0), "y", turn=180), "markmaker", shade="point", seen="hero")


# -- Name plate ------------------------------------------------------------

# Right half of the bright band and of the casting around it, from the middle of the top to the middle of the bottom.
# Each row holds a point of the outer edge of the band, one of its inner edge, and the point of the casting's outline that belongs to it.
BAND = np.array([
    (0, 141.83, 0, 140.69, 0, 143.5), (5.2, 141.79, 5.1, 140.65, 5.6, 143.5), (10.4, 141.56, 10.2, 140.44, 11.6, 143.5), (14.6, 141.22, 14.3, 140.13, 16.7, 143.5),
    (17.4, 140.92, 17.0, 139.83, 20.1, 143.5), (20.9, 140.45, 20.3, 139.33, 24.6, 143.5), (24.7, 139.47, 23.8, 138.42, 30.2, 143.5), (27.8, 137.75, 26.7, 137.05, 34.5, 142.3),
    (29.35, 135.45, 28.15, 135.2, 35.75, 138.4), (29.72, 132.95, 28.5, 132.95, 35.75, 133.0), (28.93, 130.3, 27.75, 130.9, 35.75, 127.5), (26.7, 128.12, 25.4, 128.75, 33.9, 122.5),
    (22.9, 126.7, 21.6, 127.55, 29.0, 120.6), (18.85, 126.0, 17.6, 126.94, 22.8, 121.1), (15.5, 125.6, 14.5, 126.58, 18.2, 121.7), (13.0, 125.38, 12.2, 126.38, 14.9, 122.1),
    (9.2, 125.1, 8.7, 126.12, 10.2, 122.5), (5.0, 124.88, 4.8, 125.93, 5.4, 122.8), (0, 124.79, 0, 125.86, 0, 122.9),
])
MID, FACE = -0.27, 46.5  # middle of the oval, and the level of the band and the letters


def oval(which):
    """One of the two edges of the bright band."""
    half = flowing(BAND[:, :2] if which == "outer" else BAND[:, 2:4], 120)
    return sg.Polygon([*(half + [MID, 0]), *(half[::-1] * [-1, 1] + [MID, 0])]).buffer(0)


def name_housing(m):
    """A glossy black casting in front of the hood. From the oval its face falls outward in three soft steps, which close up along the top and the bottom."""
    count, foot = 62 if m.hero else 14, FACE - 0.75
    ends = rounding(sg.box(-35.75, 100, 35.75, 143.5), 4.4).intersection(rounding(sg.box(-35.75, 120.6, 35.75, 170), 6.4))
    ends = rounding(ends.difference(sg.Point(0, 122.9 - 148).buffer(148, 512)), 3)
    around = np.array(ends.exterior.coords)
    top, low = sg.Point(0, 143.5), sg.Point(0, 122.9)
    line = sg.LineString([tuple(p) for p in sorted((p for p in around if p[0] >= 0), key=lambda p: -math.atan2(p[1] - 132, p[0]))])
    line = sg.LineString([top, *line.coords, low])
    at = np.linspace(0, len(BAND) - 1, count)
    spots = np.maximum.accumulate([line.project(sg.Point(p)) for p in BAND[:, 4:]])
    spots[0], spots[-1] = 0, line.length
    rim = np.array([line.interpolate(d).coords[0] for d in PchipInterpolator(np.arange(len(BAND)), spots)(at)])
    inner = flowing(BAND[:, :2], count)
    deep = PchipInterpolator(np.arange(len(BAND)), foot - np.array([44.6, 44.6, 44.5, 44.3, 44.1, 43.8, 43.3, 42.9, 42.8, 42.8, 42.8, 42.6, 42.4, 42.0, 41.6, 41.4, 41.2, 41.0, 41.0]))(at)

    def loop(xy, z, shift):
        half = np.column_stack([xy + [shift, 0], z])
        other = np.column_stack([xy * [-1, 1] + [shift, 0], z])[::-1][1:-1]
        return np.vstack([half, other])[::-1]

    def between(t, fall):
        return loop(inner + (rim - inner) * t, foot - deep * fall, MID * (1 - t))

    def beyond(out, back):
        # The outline grows toward the back, but the top stays level
        up = np.where(rim[:, 1] > 132, 0.12, 1.0)
        return np.column_stack([rim[:, 0] * (1 + out / 35.75), 132 + (rim[:, 1] - 132) * (1 + out * up / 11.0)]), back

    # Each step is a soft round that ends in a sharp crease. Beyond the last one the face slopes off evenly
    creases = (-0.03, 0.19, 0.4, 0.6)
    round_ = lambda q: (1 - math.sqrt(1 - (0.93 * q) ** 2)) / (1 - math.sqrt(1 - 0.93**2))
    falls = [(-0.05, 0)]
    for k, (c, d) in enumerate(zip(creases, creases[1:])):
        falls += [(c + (d - c) * q, 0.03 * (k + q) + 0.2 * (k + round_(q))) for q in ((0.0, 0.35, 0.6, 0.8, 0.92) if k == 0 else (0.35, 0.6, 0.8, 0.92))]
        falls.append((d, 0.23 * (k + 1)))
    falls += [(0.75, 0.69 + 0.31 * 0.36), (0.92, 0.69 + 0.31 * 0.79), (1.0, 1.0)]
    if not m.hero:
        falls = [(-0.04, 0), (0.2, 0.27), (0.5, 0.7), (1.0, 1.0)]
    loops = [between(*q) for q in falls]
    level = foot - deep
    # Its walls are short. Beside the hood they end at 41, and a foot below that reaches the body
    behind = np.interp(rim[:, 1], [126.0, 127.5, 130.4, 133.2], [36.8, 38.6, 38.6, 41.0])
    rest = [(0.05, level - 0.04), (0.11, level - 0.13), (0.15, level - 0.3), (0.18, behind + 0.12)] if m.hero else [(0.15, behind + 0.1)]
    for out, back in rest:
        loops.append(loop(*beyond(out, back), 0))
    edge = loops[-1][:, :2]
    loops.append(loop(*beyond(0.05, behind), 0))
    m.mesh(loft(loops, 45), "lacquer")
    # Its back shows beside the hood: crinkled black, and so are the foot and the bridge to the hood
    rear = sg.Polygon(edge).buffer(-0.1).intersection(sg.box(-50, 131.5, 50, 150)).simplify(0.02)
    m.mesh(place(flat(mirror(rough(m, rear)), print=False), at=(0, 0, 41.05), axis="-z"), "crackle")
    m.add(hull([(x, y, z) for x in (-35.6, 35.6) for y, z in ((125.9, 38.65), (130.35, 38.65), (133.1, 41.02), (133.1, 41.8), (125.9, 41.8))]), "crackle")
    m.add(block(-31.4, 31.4, 126.5, 141.7, 37.2, 41.3), "dark")
    # The band and the letters stand on a sunk ground with a net of fine ridges
    outer, inside = oval("outer"), oval("inner")
    m.mesh(place(flat(rough(m, inside.buffer(0.2)), print=False), at=(0, 0, foot - 0.4)), "weave")
    band = outer.difference(inside).simplify(0.008)
    m.mesh(place(slab(rough(m, band), 0.16, edge=0.07, steps=1), at=(0, 0, FACE - 0.16)), "band", shade="point")
    m.mesh(casting(rough(m, band), [(foot - 0.35, 0), (FACE - 0.1, 0)], 50), "weave", shade="point")
    model, maker = letters()
    if m.hero:
        m.mesh(place(net(inside.buffer(-0.5)), at=(0, 0, foot - 0.42)), "weave", shade="point")
    for word, zone in ((model.simplify(0.02), "markmodel"), (maker.simplify(0.02), "markmaker")):
        if m.hero:
            m.mesh(casting(word, [(foot - 0.35, 0), (FACE - 0.1, 0)], 50), zone + "side", shade="point")
        m.mesh(place(slab(word, 0.16, edge=0.07, steps=1) if m.hero else flat(word.simplify(0.12), print=False), at=(0, 0, FACE - (0.16 if m.hero else 0.1))), zone, shade="point")
    if not m.hero:
        return
    # Number, in a sunk field on top
    x, y, z = -0.6, 143.52, 43.0
    m.mesh(label(slot2d(18.6, 2.6), (x, y, z), "y"), "void", shade="point")
    m.mesh(label(slot2d(18.2, 2.2), (x, y + 0.01, z), "y"), "black", shade="point")
    number = [(engraved("N", 1.55, 0.2, width=0.95), 0.0, 0.0), (engraved("o", 1.35, 0.17), 1.5, 0.35)]
    number += [(engraved(c, 1.55, 0.2, width=0.95), 3.2 + 1.55 * k, 0.0) for k, c in enumerate("283067")]
    number = unary_union([move(shape, u - 5.6, v) for shape, u, v in number])
    m.mesh(label(number, (x, y + 0.05, z), "y", turn=180), "inkmodel", shade="point")


def net(field, step=0.863, rise=0.42, reach=2.6):
    """The pressed ground behind the name: two sets of rounded ridges that cross, with small pits between them."""
    x0, y0, x1, y1 = field.bounds
    across = np.array([(-0.5, 0.0, 1.3), (-0.19, 0.8, 0.75), (0.0, 1.0, 0.0), (0.19, 0.8, -0.75), (0.5, 0.0, -1.3)])  # place, height and slope over one ridge
    vs, ns, fs, base = [], [], [], 0
    for d in (np.array([1.0, 1.0]) / math.sqrt(2), np.array([1.0, -1.0]) / math.sqrt(2)):
        n = np.array([-d[1], d[0]])
        reachable = [float(np.dot(c, n)) for c in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
        for k in range(math.floor(min(reachable) / step), math.ceil(max(reachable) / step) + 1):
            middle = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
            start = middle + n * (k * step - middle @ n)
            cut = field.intersection(sg.LineString([start - d * 100, start + d * 100]))
            for piece in getattr(cut, "geoms", [cut]):
                if piece.is_empty or piece.length < 0.35:
                    continue
                a, b = np.array(piece.coords[0]), np.array(piece.coords[-1])
                parts = max(1, round(piece.length / reach))
                for i in range(parts + 1):
                    p = a + (b - a) * i / parts
                    for u, h, s in across:
                        vs.append([*(p + n * u * step), h * rise])
                        normal = np.array([*(-n * s), 1.0])
                        ns.append(normal / np.linalg.norm(normal))
                for i in range(parts):
                    for j in range(4):
                        q = base + 5 * i + j
                        fs += [[q, q + 1, q + 6], [q, q + 6, q + 5]]
                base += 5 * (parts + 1)
    v, n, f = np.array(vs), np.array(ns), np.array(fs)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    f[face[:, 2] < 0] = f[face[:, 2] < 0][:, [0, 2, 1]]
    return v, n, f


def letters():
    """Both names, traced from the front. They were cut with a round tool."""
    round_ = lambda cx, cy, a, b, t0=0, t1=360, n=48: [(cx + a * math.cos(t), cy + b * math.sin(t)) for t in np.radians(np.linspace(t0, t1, n))]
    mirrored = lambda points, x: [*points, *[(2 * x - u, v) for u, v in points[-2::-1]]]
    model = [
        flowing(mirrored([(-21.61, 128.85), (-20.92, 131.42), (-20.72, 132.11), (-20.42, 132.69), (-20.04, 133.01), (-19.69, 133.13)], -19.69), 41), [(-21.15, 130.24), (-18.2, 130.24)],
        [(-16.04, 133.01), *round_(-14.79, 129.99, 1.25, 1.25, 180, 270, 9), *round_(-13.42, 129.99, 1.25, 1.25, 270, 360, 9), (-12.17, 133.01)],
        [(-10.28, 133.11), (-6.97, 133.11)], [(-8.5, 133.11), (-8.5, 128.83)],
        round_(-3.36, 130.93, 1.96, 2.2), round_(2.47, 130.92, 2.0, 2.22, 34, 326, 40), round_(7.76, 130.93, 1.95, 2.2),
        [(11.56, 128.88), (11.56, 132.9), (11.62, 133.09), (11.75, 133.15), *round_(13.86, 132.02, 1.52, 1.13, 90, -60, 15), (14.3, 130.95), (13.4, 130.9), (11.56, 130.9)],
        [(13.4, 130.9), (14.1, 130.72), (14.75, 130.25), (15.15, 129.6), (15.43, 128.88)],
        [(17.44, 128.76), (17.44, 133.11), *round_(19.14, 130.93, 2.24, 2.17, 90, -90, 24), (17.44, 128.76)],
    ]
    maker = [
        [(-12.81, 136.0), (-12.81, 138.92), (-12.68, 139.22), (-12.36, 139.32), (-11.92, 139.22), (-10.6, 138.18), (-9.28, 139.19), (-8.86, 139.32), (-8.55, 139.22), (-8.43, 138.92), (-8.43, 136.0)],
        [(-6.15, 138.15), (-6.15, 136.0)],
        [(-4.01, 138.2), (-4.01, 136.0)], flowing([(-4.01, 137.3), (-3.6, 137.85), (-3.1, 138.2), (-2.6, 138.28), (-2.05, 138.05), (-1.7, 137.5), (-1.57, 136.8), (-1.57, 136.0)], 22),
        round_(1.22, 137.1, 1.23, 1.19), [(4.18, 139.47), (4.18, 136.0)],
        flowing([(6.51, 139.4), (6.51, 136.9), (6.62, 136.35), (6.95, 136.0), (7.42, 135.96)], 13), [(5.67, 138.29), (7.43, 138.29)],
        round_(10.25, 137.1, 1.14, 1.2), flowing([(11.61, 138.36), (11.61, 136.6), (11.78, 136.2), (12.19, 135.89)], 12),
    ]
    draw = lambda lines, w: unary_union([sg.LineString(p).buffer(w / 2, 6) for p in lines])
    return draw(model, 0.88), draw(maker, 0.79).union(sg.Point(-6.26, 139.36).buffer(0.5, 10))


# -- Front -----------------------------------------------------------------


def curl(z, r, start=0.0, steps=3):
    """Layers of a rounded edge that ends at height z, for wall()."""
    return [(z - r + r * math.sin(a), start + r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, steps + 1)]


def wall(m, shape, layers, zone, lid=True, smooth=50, **options):
    """A casting that faces the front: its outline, pushed in by so much at each height. layers are (z, in), from the foot up."""
    if not m.hero:
        shape, layers = shape.simplify(0.25), [layers[0], (layers[-1][0], (layers[0][1] + layers[-1][1]) / 2)]
    out = [casting(shape, layers, smooth)]
    if lid:
        z, i = layers[-1]
        v, n, f = flat(shape.buffer(-i, join_style=2) if i else shape, print=False)
        out.append((v + [0, 0, z], n, f))
    m.mesh(merge(out), zone, **options)


def casting(shape, layers, smooth=50):
    """The sides of such a part."""
    out = []
    for poly in getattr(shape, "geoms", [shape]):
        for ring, hole in [(poly.exterior, False), *((i, True) for i in poly.interiors)]:
            p = np.array(sg.polygon.orient(sg.Polygon(ring)).exterior.coords)[:-1]
            p = p[::-1] if hole else p
            unit = lambda e: e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
            a, b = (np.column_stack([u[:, 1], -u[:, 0]]) for u in (unit(np.roll(p, -1, 0) - p), unit(p - np.roll(p, 1, 0))))
            mid = a + b
            mid /= np.maximum((mid * mid).sum(1, keepdims=True) / 2, 0.35)
            rows = [np.column_stack([p - mid * i, np.full(len(p), z)]) for z, i in layers]
            quads = np.concatenate([np.stack([r, np.roll(r, -1, 0), np.roll(s, -1, 0), s], 1) for r, s in zip(rows, rows[1:])])
            normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
            size = np.linalg.norm(normal, axis=1)
            good = size > 1e-10
            out.append(_soften(quads[good], normal[good] / size[good][:, None], smooth))
    return merge(out)


def tiled(shape, step):
    """A flat shape cut up along a grid, so it can be pressed or bent without long thin triangles."""
    x0, y0, x1, y1 = shape.bounds
    out = []
    for i in range(math.floor(x0 / step), math.ceil(x1 / step)):
        strip = shape.intersection(sg.box(i * step, y0 - 1, (i + 1) * step, y1 + 1))
        for j in range(math.floor(y0 / step), math.ceil(y1 / step)):
            out.append(flat(strip.intersection(sg.box(i * step, j * step, (i + 1) * step, (j + 1) * step)), print=False))
    return merge([p for p in out if len(p[2])])


def stamped(shape, thick, edge, height, crease, step=2.5, steps=3):
    """A part pressed along a crease. height(x, y, front) is the level of its face, front tells the two sides of the crease apart."""
    x, y = np.array(crease, float).T
    ahead = lambda u, v: u > np.interp(v, y, x)
    rim = casting(shape, [(-thick, 0.0), *curl(0.0, edge, 0.0, steps)])
    pieces = [(rim, ahead(rim[0][:, 0], rim[0][:, 1]))]
    for part in shapely.ops.split(shape.buffer(-edge, join_style=2), sg.LineString(crease)).geoms:
        top = tiled(part, step)
        pieces.append((top, np.full(len(top[0]), ahead(*part.representative_point().coords[0]))))
    out = []
    for (v, n, f), front in pieces:
        u, w, e = v[:, 0], v[:, 1], 0.05
        du, dw = (height(u + e, w, front) - height(u - e, w, front)) / (2 * e), (height(u, w + e, front) - height(u, w - e, front)) / (2 * e)
        n = np.column_stack([n[:, 0] - du * n[:, 2], n[:, 1] - dw * n[:, 2], n[:, 2]])
        out.append((v + np.column_stack([0 * u, 0 * u, height(u, w, front)]), n / np.linalg.norm(n, axis=1, keepdims=True), f))
    return merge(out)


def behind(mesh):
    """The other side of a flat sheet."""
    v, n, f = mesh
    return v, -n, f[:, ::-1]


def bent(shape, thick, edge, line, angle, radius=1.2, steps=5):
    """Sheet metal, drawn flat and then bent forward along a level line."""
    full = math.radians(angle)
    levels = [line + radius * full * k / steps for k in range(steps + 1)]
    marks = [-1e3, *levels, 1e3]
    top = shape.buffer(-edge, join_style=2)
    out = [flat(top.intersection(sg.box(-1e3, a, 1e3, b)), print=False) for a, b in zip(marks, marks[1:])]
    out = [(v + [0, 0, thick], n, f) for v, n, f in out if len(f)] + [behind((v, n, f)) for v, n, f in out if len(f)]

    def crossed(ring):
        """The outline with a corner wherever it crosses one of those levels."""
        p = np.array(ring.coords)
        spots = []
        for a, b in zip(p, p[1:]):
            cuts = sorted((q - a[1]) / (b[1] - a[1]) for q in levels if (a[1] - q) * (b[1] - q) < -1e-9)
            spots += [a, *[a + (b - a) * t for t in cuts]]
        return spots

    whole = sg.Polygon(crossed(shape.exterior), [crossed(r) for r in shape.interiors])
    out.append(casting(whole, [(0.0, 0.0), *curl(thick, edge, 0.0, 2)]))
    v, n, f = merge(out)
    t = np.clip((v[:, 1] - line) / radius, 0, full)
    rest, s, c = np.maximum(v[:, 1] - line - radius * full, 0), np.sin(t), np.cos(t)
    low = v[:, 1] <= line
    y, z = line + (radius - v[:, 2]) * s + rest * c, radius - (radius - v[:, 2]) * c + rest * s
    n = np.column_stack([n[:, 0], n[:, 1] * c - n[:, 2] * s, n[:, 1] * s + n[:, 2] * c])
    return np.column_stack([v[:, 0], np.where(low, v[:, 1], y), np.where(low, v[:, 2], z)]), n, f


def lay(m, shape, z, zone, lift=0.03, **options):
    """Print on something that faces the front, drawn in (x, y)."""
    m.mesh(place(flat(shape), at=(0, 0, z + lift)), zone, shade="point", **options)


def circle(x, y, r, a, b, steps=24):
    """Points on an arc, in degrees."""
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in np.radians(np.linspace(a, b, steps))]


def box_line():
    """Outer edge of the chrome border at the face of the front box: an arc below, a flat one on top, and full corners between them."""
    corner = flowing([*circle(0, 73.67, 54.68, -61, -57.5, 3), (31.0, 28.5), (32.3, 28.75), (33.3, 29.3), (34.05, 30.5), (34.45, 32.5), (34.6, 36), (34.57, 42)], 24)
    whole = both([*circle(0, 73.67, 54.68, -90, -61, 11)[:-1], *(tuple(p) for p in corner), (34.25, 107.2), *circle(0, 26.4, 91, 67.89, 90, 18)])
    return whole.intersection(sg.box(-50, 0, 50, 70.0)).union(rounding(whole, 5.4).intersection(sg.box(-50, 69.9, 50, 130)))


def leather_line():
    """The leather inside that border. It makes room for the release and the flash socket."""
    inner = both([(33.25, 10), (33.25, 36), (32.9, 106.4), (32.65, 108.1), (31.7, 109.75), (29.7, 111.0), (27.7, 111.7), (23.8, 112.95), (19.9, 113.95), (15.9, 114.77), (12.4, 115.35), (6.5, 115.95), (0, 116.15)])
    field = inner.intersection(sg.Point(-0.1, 72.83).buffer(52.61, 48).union(sg.box(-50, 60, 50, 130)))
    field = field.difference(sg.Point(28.7, 34.5).buffer(5.95, 16)).difference(sg.Point(-28.9, 34.6).buffer(6.5, 16))
    return rounding(field.difference(sg.box(28.7, 10, 50, 39.7)).difference(sg.box(-50, 10, -28.9, 39.7)), 0.7)


def front_box(m):
    outline, field = box_line(), leather_line()
    # The bright bead around its foot
    bead = both([(33.5, 27.9), (34.35, 27.75), (34.85, 28.15), (35.55, 29.5), (36.2, 31.6), (36.5, 34.5), *(tuple(p) for p in flowing([(36.5, 107.6), (36.45, 109.2), (35.95, 110.8), (34.3, 112.35), (32.0, 113.75), (27.0, 115.6), (19.85, 117.6), (12.6, 119.0), (5.4, 119.75), (0, 119.9)], 30))])
    foot = outline.buffer(0.55, 4)
    wall(m, bead.difference(foot.buffer(-0.05)), [(FRONT - 0.1, 0), (FRONT + 0.55, 0), *curl(FRONT + 0.8, 0.25, 0.0, 2)], "satin")
    if m.hero:
        groove = outline.buffer(1.12, 8).difference(outline.buffer(0.98, 8)).intersection(bead.buffer(-0.3)).intersection(sg.box(-50, 108, 50, 130))
        lay(m, groove, FRONT + 0.8, "void", 0.015)
    wall(m, outline, [(FRONT - 0.1, -0.95), (FRONT + 0.9, -0.62), (41.5, -0.45), (49.6, -0.18), *curl(BOARD - 0.22, 0.6, -0.13, 3)], "matt", lid=False)
    patch = outline.intersection(sg.box(-14, 100, 14, 130)).buffer(-0.45)
    lay(m, patch, BOARD - 0.24, "matt", lift=0)
    # Border and leather
    cut = sg.box(-12.0, 100, 11.7, 130)
    border = outline.difference(field.buffer(0.02)).buffer(-0.05).difference(cut)
    border = border.buffer(-0.42, 8).buffer(0.42, 8)
    m.mesh(place(slab(rough(m, border.simplify(0.01), 0.3), 0.55, edge=0.14, steps=2), at=(0, 0, BOARD - 0.55)), "satin")
    hidden = eight(2.3).union(roof_line().buffer(-0.5))
    m.mesh(place(flat(rough(m, field.difference(hidden)), print=False), at=(0, 0, BOARD - 0.17)), "skin")
    # Four short bars at the foot of the camera
    for s in (-1, 1):
        for a, b, y in ((29.2, 35.4, 11.2), (24.3, 35.7, 7.6)):
            m.mesh(place(slab(slot2d(b - a, 1.6, at=((a + b) / 2 * s, y)), 0.55, edge=0.18), at=(0, 0, FRONT - 0.05)), "satin")


def recess():
    """Where the focusing scale turns in the front plate."""
    return move(sector(30, 44.76, -139.5, -40.6, 40), -0.09, 52.16)


def focus(m):
    """The scale below the front box, and the knob that moves it."""
    z = 37.4
    disc = sg.Point(-0.12, 52.4).buffer(42.5, 64)
    under = sg.Point(0, 73.6).buffer(52.5, 48)
    plate = rounding(disc.intersection(sg.box(-33.5, 5, 34.2, 29.6)), 0.5).difference(under)
    m.mesh(place(slab(rough(m, plate.simplify(0.008)), 1.25, edge=0.16, steps=2), at=(0, 0, z - 1.25)), "scale")
    spot = lambda a, r: (r * math.sin(math.radians(a)), 66.5 - r * math.cos(math.radians(a)))
    figures = {"∞": -34.4, "10": -28.9, "6": -24.4, "4": -19.7, "3": -14.55, "2.5": -9.75, "2": -3.6, "1.7": 1.8, "1.5": 7.05, "1.3": 14.0, "1.2": 18.8, "1.1": 25.0, "1": 32.2}
    low = sg.Point(-0.12, 52.4).buffer(41.88, 64).difference(sg.Point(0, 66.5).buffer(52.3, 64)).intersection(sg.box(-26.9, 5, 26.6, 30))
    low = rounding(low, 0.35)
    if m.hero:
        marks = [sg.LineString([spot(a, 51.75), spot(a, 52.6)]).buffer(0.17, 2) for a in list(figures.values())[1:-1]]
        low = unary_union([low, *marks])
    m.mesh(place(flat(rough(m, low.simplify(0.008)), print=False), at=(0, 0, z + 0.03)), "weave", shade="point")
    lay(m, sg.Point(27.8, 22.1).buffer(0.26, 6).union(move(turned(slot2d(0.75, 1.7), -28), -30.3, 27.0)), z, "inkdark", seen="hero")
    for text, a in figures.items():
        shape = engraved(text, 1.5, 0.21, spacing=0.13 if "." in text else 0.2, width=0.98)
        lay(m, move(turned(shape, a), *spot(a, 50.05)), z, "inkred" if text == "6" else "inkdark")
    word = fitted("meter", 2.5, 0.52, 10.9, 1.05)
    m.mesh(place(ring_text(word, 40.95, 0, at_angle=270.3, outward=False), at=(-0.12, 52.4, z + 0.03)), "scale", shade="point")
    # Knob, with the red index behind it and a wire that points at the figures
    at = (-31.2, 19.3, 0)
    milled(m, [(3.1, 37.2), (3.1, 38.4), (3.45, 38.5)], [(3.45, 38.5), (3.6, 38.75), (3.6, 50.55), (3.4, 50.95)], [(3.4, 50.95), (3.02, 51.05), (2.95, 50.98), (0, 50.98)], "satin", (40, 0.36, "v"), at=at, marks=0.4)
    red = sg.Polygon([(-31.7, 24.2), (-33.1, 22.9), (-31.8, 21.2), (-30.0, 22.4)])
    m.mesh(place(slab(red, 0.4, edge=0.08, steps=1), at=(0, 0, 38.0)), "red", shade="point")
    m.mesh(place(slab(sg.LineString([(-29.1, 24.95), (-30.4, 22.4)]).buffer(0.12, 2), 0.2, edge=0.04, steps=1), at=(0, 0, 38.2)), "matt", shade="point", seen="hero")
    # Eye at the right end
    spin(m, [(1.15, z - 0.1), (1.15, z + 0.12), (0.95, z + 0.2), (0.75, z + 0.1), (0.7, z - 0.4)], "trim", at=(32.0, 27.9, 0), segments=24, seen="hero")
    m.turn([(0.75, z + 0.05), (0, z + 0.05)], "void", at=(32.0, 27.9, 0), bevel=0, segments=18, seen="hero")


def eight(grow=0.0):
    """Outline of the plate that carries both lenses."""
    a, b = sg.Point(*VIEW).buffer(20.05, 30), sg.Point(*TAKE).buffer(23.95, 34)
    return hollows(a.union(b), 9.3).buffer(grow, 20)


def roof_line():
    """The casting around the lenses is cut off level at the top, where the settings are read."""
    top = 116.4
    return sg.Point(*VIEW).buffer(22.85, 40).union(sg.box(-8.4, top - 3, 8.4, top)).convex_hull.intersection(sg.box(-40, 90, 40, top))


def shroud(m):
    outline = eight(2.8).intersection(sg.box(-50, 0, 50, 95)).union(roof_line()).simplify(0.012)
    if m.hero:
        # Room for the windows in the roof
        outline = outline.difference(sg.box(-7.6, 115.3, 7.6, 120))
        # Two slots let the levers through
        x, y = TAKE
        slotted = outline.difference(move(sector(25.2, 32, 127.4, 204, 40).union(sector(25.2, 32, -4, 47, 30)), x, y))
        wall(m, outline, [(BOARD - 0.4, 0), (57.0, 0)], "matt", lid=False, smooth=40)
        wall(m, slotted, [(56.98, 0), (58.42, 0)], "matt", lid=False, smooth=40)
        m.mesh(place(flat(outline.difference(slotted.buffer(-0.02)), print=False), at=(0, 0, 57.0)), "matt")
        wall(m, outline, [(58.4, 0), (58.75, 0), *curl(59.4, 0.62, 0.0, 4)[1:]], "lacquer", lid=False, smooth=40)
    else:
        wall(m, outline, [(BOARD - 0.4, 0), (59.4, 0.6)], "matt", lid=False)
    # Inside its rim a narrow step runs around the bright plate
    inner = eight(0.7).simplify(0.012)
    m.mesh(place(flat(rough(m, outline.buffer(-0.61 if m.hero else -0.3).difference(inner.buffer(-0.1))), print=False), at=(0, 0, 59.4)), "lacquer")
    wall(m, inner, [(59.35, 0), (59.85, 0), *curl(60.15, 0.25, 0.0, 2), (60.15, 0.8)], "lacquer", lid=False, smooth=40)
    # Hump that covers the synchroniser, on the side of the crank, in two rounded layers
    left = PchipInterpolator(np.arange(12), np.array([(-12.6, 75.7), (-15.6, 75.2), (-19.2, 74.1), (-23.0, 72.35), (-26.6, 69.9), (-29.6, 67.4), (-31.35, 64.3), (-32.2, 59.9), (-31.95, 56.0), (-31.0, 52.6), (-29.4, 49.9), (-26.9, 47.7)]))(np.linspace(0, 11, 54))
    whole = sg.Polygon([*left, (-15, 52), (-12, 66)]).buffer(0)
    largest = lambda shape: max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)
    for inset, levels in ((0.0, [(BOARD - 0.4, 0), (52.0, 0), *curl(53.7, 1.5, 0.0, 4)]), (2.35, [(53.0, 0), (54.6, 0), *curl(55.6, 0.95, 0.0, 3)])):
        ear = largest(whole.buffer(-inset, 12).difference(outline.buffer(-2.2)))
        wall(m, rounding(ear, 0.25).simplify(0.006), levels, "matt", smooth=40)
    if m.hero:
        # A lower ledge runs around the lens from there to the lever on the right
        ledge = move(sector(24.5, 27.75, 196, 352, 90), *TAKE)
        wall(m, ledge, [(BOARD - 0.4, 0), (54.1, 0), *curl(54.8, 0.65, 0.0, 3)], "matt", smooth=40)


def display(m):
    """Speed and aperture are read from above, in small windows in the roof."""
    top = 116.46
    cap = roof_line().buffer(0.05).intersection(sg.box(-11, 114.9, 11, top))
    roof = face_on(cap, 50.6, 59.43)
    windows = [(-1.45, 6.45, 56.1, 58.95), (-5.6, -1.35, 51.4, 54.6)]
    if m.hero:
        slants = [e for e in roof.edges() if e.center().Z > 59.4 and 8.45 < abs(e.center().X) < 10.9 and e.center().Y > 115.0]
        roof = soft(roof, slants, 1.2)
        roof = soft(roof, [e for e in roof.edges() if e.center().Z > 59.4 and e.center().Y > top - 0.02], 0.12)
        for x0, x1, z0, z1 in windows:
            roof -= block(x0, x1, top - 0.8, top + 1, z0, z1)
    m.add(roof, "matt")
    if not m.hero:
        return
    for x0, x1, z0, z1 in windows:
        m.mesh(place(flat(sg.box(x0 - 0.05, -z1 - 0.05, x1 + 0.05, -z0 + 0.05), print=False), at=(0, top - 0.75, 0), axis="y"), "card")
    text = lambda t, h, w, x, z, zone, y=top, **style: m.mesh(label(engraved(t, h, w, **style), (x, y, z), "y"), zone, shade="point")
    text("B", 2.0, 0.3, 1.0, 57.5, "inkred", top - 0.72)
    text("5.6", 1.9, 0.28, -3.45, 53.0, "inkdark", top - 0.72, spacing=0.16)
    text("SEC", 1.7, 0.24, -4.6, 57.75, "inkred")
    text("f:", 2.0, 0.26, 0.55, 52.6, "ink")
    q = math.sqrt(0.5)
    m.mesh(place(slab(sg.box(-7.1, -0.09, 7.1, 0.09), 0.05, edge=0.01, steps=1), at=(0, top - 0.06, 59.37), matrix=np.array([[1.0, 0, 0], [0, q, q], [0, -q, q]])), "ink", shade="point")
    # Arrows down the slopes, and a dimple on each side
    for s, zone in ((-1, "inkred"), (1, "ink")):
        a, b = np.array([s * 8.95, 116.05, 57.7]), np.array([s * 12.8, 113.95, 57.9])
        matrix = along((0, 0, 0), np.cross([0, 0, 1], b - a) * -s, b - a)
        long = np.linalg.norm(b - a)
        arrow = unary_union([sg.LineString(p).buffer(0.13, 2) for p in ([(0, 0), (long, 0)], [(long - 1.2, 0.75), (long, 0), (long - 1.2, -0.75)])])
        v, n, f = place(flat(arrow), at=a, matrix=matrix)
        out = np.array([s * 0.48, 0.877, 0])
        m.mesh((v + out * 0.12, np.tile(out, (len(v), 1)), f if (np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]]) @ out) > 0 else f[:, ::-1]), zone, shade="point")
        m.turn([(1.05, 0.0), (0.8, 0.22), (0.4, 0.32), (0, 0.35)], "black", at=(s * 9.3, 115.85, 55.3), axis="y", bevel=0, smooth=80, segments=20)


def flash_switch(m):
    """Switch between bulb and flash, in a housing below the lens."""
    level = 52.7
    around_lens = sg.Point(*TAKE).buffer(26.2, 48)
    line = [(-0.8, 28), (-0.85, 23.4), (-0.75, 22.1), (-0.17, 21.1), (1.1, 20.85), (5.5, 21.05), (9.9, 21.55), (13.9, 22.4), (17.4, 23.4), (19.2, 24.6), (19.95, 26.2), (20.4, 29.3), (20.9, 32.6), (14, 34), (4, 34)]
    housing = rounding(sg.Polygon(line).difference(around_lens), 0.6)
    slot = rounding(sg.Polygon([(6.6, 24.9), (6.5, 24.1), (7.2, 23.5), (8.7, 23.45), (12.6, 24.5), (12.4, 26.9), (7.7, 25.2)]).buffer(0.12), 0.35)
    if m.hero:
        # The slot has straight sides, so the face around it is made on its own
        wall(m, housing.difference(slot), [(BOARD - 0.4, 0), (51.8, 0), *curl(level, 0.85, 0.0, 4)], "matt", smooth=60, lid=False)
        lay(m, housing.buffer(-0.85, join_style=2).difference(slot), level, "matt", 0.0)
        lay(m, slot.buffer(0.3), level - 1.0, "dark", 0.0)
    else:
        wall(m, housing, [(BOARD - 0.4, -0.15), (level, 0.85)], "matt")
    fair = sg.Polygon([(-19, 34), (-16.3, 29.3), (-15.3, 28.6), (-14.7, 27.5), (-12.8, 26.2), (-10.5, 25.1), (-6.0, 23.6), (-3.3, 23.35), (-1.2, 23.4), (0.5, 24), (0.5, 30)]).difference(around_lens)
    wall(m, fair, [(BOARD - 0.4, 0), (51.6, 0), *curl(52.5, 0.85, 0.0, 3)], "matt", smooth=60)
    flash = sg.LineString([(4.13, 24.36), (3.5, 22.8), (4.45, 23.1), (4.0, 22.2)]).buffer(0.12, 3).union(sg.Polygon([(3.62, 22.25), (4.42, 22.12), (3.87, 21.44)]))
    oval = lambda x, y, a, b: shapely.affinity.scale(sg.Point(x, y).buffer(1, 14), a, b)
    bulb = oval(16.3, 27.5, 0.92, 1.3).difference(oval(16.3, 27.5, 0.7, 1.06)).union(sg.box(15.85, 25.85, 16.8, 26.4).buffer(0.05)).difference(sg.box(16.03, 25.98, 16.62, 26.45))
    lay(m, flash, level, "inkcream")
    lay(m, bulb, level, "inkcream")


# -- Lenses ----------------------------------------------------------------


def lenses(m):
    """One bright plate for both lenses, with the light values around the lower one."""
    plate = eight().difference(sg.Point(*VIEW).buffer(18.0, 30)).difference(sg.Point(*TAKE).buffer(18.0, 30))
    m.mesh(place(slab(rough(m, plate.simplify(0.02), 0.35), 1.6, edge=0.25, steps=2), at=(0, 0, PLATE - 1.6)), "plate")
    vx, vy = VIEW
    x, y = TAKE
    at = (x, y, 0)
    z = PLATE + 0.12
    m.turn(coarse(m, [(23.93, PLATE - 0.03), (23.88, z - 0.03), (23.8, z), (23.45, z), (23.42, z - 0.06), (23.36, z), (19.05, z), (19.0, z - 0.08)], (0, 2, 7)), "ring", at=at, bevel=0, marks=0.12, smooth=10, segments=128)
    m.turn(coarse(m, [(20.05, PLATE - 0.2), (20.0, PLATE + 0.4), (19.85, PLATE + 0.52), (19.35, PLATE + 0.52)], (0, 2, 3)), "satin", at=(vx, vy, 0), bevel=0, marks=0.5, smooth=20)
    for r0, r1, a, b in ((20.6, 21.55, 81, 47.5), (20.6, 21.55, 222, 283)):
        m.mesh(place(flat(sector(r0, r1, a, b, 40)), at=(x, y, z + 0.03)), "inkdark", shade="point")
    ring = lambda shape, r, a, zone="inkdark": m.mesh(place(ring_text(shape, r, z, at_angle=a, outward=False), at=at), zone, shade="point")
    for k in range(16):
        ring(engraved(str(k + 3), 1.74, 0.19, spacing=0.15, width=0.72), 21.0, 42.9 - 7.707 * k, "inkred" if k == 0 else "inkdark")
    ring(fitted("OPTIPER-MVL", 1.7, 0.18, math.radians(55.5) * 21.75, 1.15), 21.75, 188.5)
    bayonet(m, VIEW, 65.3, 63.85, PLATE + 0.5)
    bayonet(m, TAKE, 64.85, 62.85, z)
    name_ring(m, VIEW, 15.07, 65.0, 12.55, (12.2, 60.8))
    name_ring(m, TAKE, 14.88, 62.5, 11.9, (11.3, 58.0))

    def name(text, height, a, b, r, z, zone, where, stroke=0.21, stretch=1.0):
        """Words on the slope of a name ring, clockwise from a to b."""
        if not m.hero:
            return
        shape = fitted(text, height, stroke, math.radians(abs(a - b)) * r, stretch)
        shape = shapely.affinity.scale(shape, 1, math.cos(math.radians(SLOPE)), origin=(0, 0))
        m.mesh(place(ring_text(shape, r, z + 0.04, at_angle=(a + b) / 2, tilt=SLOPE), at=(*where, 0)), zone, shade="point")

    drop = math.tan(math.radians(SLOPE))
    upper = lambda text, a, b, zone, stretch=1.45: name(text, 1.6, a, b, 13.72, 64.86 - (14.65 - 13.72) * drop, zone, VIEW, 0.25, stretch)
    upper("VIEW.", 192.0, 158.5, "inkmaker", 1.25)
    upper("ROKKOR", 155.2, 104.0, "inkmaker")
    upper("1:3.2", 74.0, 46.0, "ink")
    upper("f=75mm", 21.0, -28.0, "ink")
    upper("1069238", -61.0, -117.0, "inkmodellens", 1.35)
    lower = lambda text, a, b, zone, stretch=1.45: name(text, 1.55, a, b, 13.06, 62.36 - (14.46 - 13.06) * drop, zone, TAKE, 0.2, stretch)
    lower("1073584", 251.0, 198.0, "inkmodellens", 1.3)
    lower("MINOLTA", 180.0, 112.5, "inkmaker")
    lower("ROKKOR", 89.5, 28.0, "inkmaker")
    lower("1:3.5", 10.0, -20.5, "ink")
    lower("f=75mm", -37.5, -89.5, "ink")
    m.lens(Glass(at=(*VIEW, 60.85), radius=12.2, bulge=2.4, depth=1.2, iris=12.0, blades=36, coats=("#bcab9b", "#aaa6a0", "#baaf98"), strength=1.0), segments=56)
    m.lens(Glass(at=(*TAKE, 58.05), radius=11.3, bulge=2.2, depth=2, iris=11.2, blades=36, coats=("#a0968d", "#ddbb8f", "#3d2d20"), strength=0.9), segments=56)


SLOPE = 47.5  # of the rings with the names of the lenses


def name_ring(m, where, r, z, hole, glass):
    """The black ring that holds the front glass: milled along its edge, with a slope for the engraving and a steep step down to the glass."""
    at = (*where, 0)
    drop = math.tan(math.radians(SLOPE))
    ledge = r - 0.42
    foot = z - 0.14 - (ledge - hole) * drop
    if m.hero:
        turn = np.arange(380) * math.pi / 190
        star = sg.Polygon(np.column_stack([np.cos(turn), np.sin(turn)]) * np.where(np.arange(380) % 2, r, r - 0.22)[:, None])
        m.mesh(place(casting(star, [(z - 1.3, 0), (z - 0.1, 0)], 20), at=at), "funnel", shade="point")
        m.mesh(place(flat(star.difference(sg.Point(0, 0).buffer(r - 0.32, 24)), print=False), at=(*where, z - 0.1)), "funnel", shade="point")
        m.turn([(r - 0.12, z - 4.4), (r - 0.12, z - 1.25), (r - 0.3, z - 1.2)], "funnel", at=at, bevel=0, marks=0, segments=80)
        m.turn([(r - 0.3, z - 0.1), (r - 0.36, z), (ledge, z), (ledge - 0.05, z - 0.14 - 0.05 * drop)], "funnel", at=at, bevel=0, marks=0, smooth=30, segments=96)
    else:
        m.turn([(r - 0.1, z - 3), (r - 0.1, z), (ledge, z - 0.1)], "funnel", at=at, bevel=0)
    m.turn(coarse(m, [(ledge, z - 0.14), (hole + 0.15, foot + 0.15 * drop), (hole, foot), (hole - 0.06, foot - 0.12), (glass[0] - 0.05, glass[1] - 0.1)], (0, 2, 4)), "funnel", at=at, bevel=0, marks=0, smooth=30, segments=96)


def bayonet(m, where, z, floor, base):
    """Bay I: a polished rim that stands out at three places and is cut in behind them, so that a hood can be turned on. floor is the ledge inside, base where its tube stands."""
    at = (*where, 0)
    fine = np.radians(np.arange(0, 360, 0.5 if m.hero else 12))

    def line(r, step, half, bow):
        """A circle with three steps outward. bow bends their ends, as the milling cutter left them."""
        off = np.min([np.abs((np.degrees(fine) - c + 180) % 360 - 180) for c in (92.0, -29.5, -149.0)], axis=0)
        beside_ = np.radians(off - half) * r  # way along the edge from the corner of a step
        if bow > 0:
            t = np.clip(1 - beside_ / 1.5, 0, 1)  # outside the step a hollow curve runs down from its sharp corner
            rise = np.where(beside_ <= 0, 1.0, 1 - np.sqrt(np.clip(1 - t * t, 0, 1)))
        else:
            t = np.clip(-beside_ / 1.2, 0, 1)  # a pocket with round ends
            rise = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
        return np.column_stack([(r + step * rise) * np.cos(fine), (r + step * rise) * np.sin(fine)])

    outer, inner = line(19.05, 1.12, 16.6, 1), line(16.95, 1.1, 15.6, -1)
    band = sg.Polygon(outer, [inner]).buffer(0)
    m.mesh(place(slab(band.simplify(0.014), 0.8, edge=0.17, steps=2), at=(*where, z - 0.8)), "rim")
    # The tube outside, with a hollow curve at its foot
    m.turn(coarse(m, [(19.35, base), (19.0, base + 0.06), (18.78, base + 0.22), (18.62, base + 0.5), (18.5, base + 0.95), (18.5, z - 0.75)], (0, 4, 5)), "bright", at=at, bevel=0, marks=0.7, smooth=50, segments=96)
    if not m.hero:
        m.turn([(16.95, z - 0.4), (16.5, floor), (15, floor)], "polish", at=at, bevel=0)
        return
    # And inside: a polished cone that follows the pockets, and below it a thin ledge around the black ring
    hole = sg.Polygon(inner).buffer(0).simplify(0.014)
    shelf, slant = z - 0.35 - 0.55 * (z - floor), 0.85
    v, n, f = casting(hole, [(shelf, slant), (z - 0.4, 0), (z - 0.1, 0)], 22)
    m.mesh(place((v, -n, f[:, ::-1]), at=(*where, 0)), "polish")
    m.mesh(place(flat(hole.buffer(0.03 - slant).difference(sg.Point(0, 0).buffer(16.08, 48)), print=False), at=(*where, shelf)), "polish")
    m.turn([(16.1, shelf), (16.1, floor + 0.04), (16.06, floor), (15.74, floor), (15.66, floor - 0.08), (15.6, floor - 2.4)], "polish", at=at, bevel=0, smooth=20, marks=0, segments=96)
    m.turn([(15.6, floor - 2.0), (14.5, floor - 2.0)], "void", at=at, bevel=0, segments=48)
    for angle in (125, 5, -115):
        q = math.radians(angle)
        m.turn([(0.45, -0.5), (0.62, 0), (0.45, 0.42), (0, 0.62)], "bright", at=(where[0] + 16.5 * math.cos(q), where[1] + 16.5 * math.sin(q), z - 0.95), bevel=0, smooth=60, segments=14, marks=0)


def levers(m):
    """Small milled heads: aperture on the left, shutter speed on the right, the cocking lever and the switch for the flash."""

    def head(x, y, z, r, tall, count, zone="turned", floor=None, shape="flat", face=0.0):
        floor = z - tall if floor is None else floor
        low, high = [(r * 0.7, floor), (r * 0.7, z - tall), (r, z - tall + 0.1)], [(r - 0.18, z), (r - 0.55, z), (r - 0.62, z - 0.06), (0, z - 0.06)]
        milled(m, low, [low[-1], (r, z - 0.2), high[0]], high, zone, (count, r * 0.12, shape), at=(x, y, 0), segments=32, marks=0.6)

    ring = lambda x, y, z, r0, r1, zone: m.mesh(place(flat(disc2d(r1, inner=r0, segments=14)), at=(x, y, z)), zone, shade="point", seen="hero")

    def arm(x, y, half):
        """The sheet metal below a head: a tongue over the rim of the casting, bent down into its slot."""
        q = math.atan2(y - TAKE[1], x - TAKE[0])
        tangent, radial = np.array([-math.sin(q), math.cos(q)]), np.array([math.cos(q), math.sin(q)])
        spot = lambda r, t: tuple(np.array(TAKE) + radial * r + tangent * t)
        tongue = lambda r0, r1: sg.Polygon([spot(r0, -half), spot(r1, -half), spot(r1, half), spot(r0, half)])
        m.mesh(place(slab(tongue(22.6, 27.4), 0.5, edge=0.12), at=(0, 0, 61.6)), "polish", shade="point")
        m.mesh(place(slab(tongue(26.95, 27.45), 4.4, edge=0.12), at=(0, 0, 57.6)), "polish", shade="point")
        return spot

    # Aperture
    x, y, z = -18.23, 70.69, 64.6
    head(x, y, z, 2.65, 2.2, 28, shape="v")
    ring(x, y, z - 0.03, 1.72, 2.17, "inkred")
    m.turn([(0.55, 60), (0.55, 62.8)], "turned", at=(x, y, 0), bevel=0, segments=12)
    arm(x, y, 1.7)
    # Shutter speed, with a pointer to the light values
    x, y, z = 21.56, 66.83, 64.6
    head(x, y, z, 2.8, 2.3, 28, shape="v")
    ring(x, y, z - 0.03, 1.62, 1.98, "inkdark")
    m.turn([(0.55, 60), (0.55, 62.8)], "turned", at=(x, y, 0), bevel=0, segments=12)
    spot = arm(x, y, 1.5)
    pointer = sg.Polygon([spot(22.2, 0.0), spot(24.0, -0.95), spot(25.2, -1.2), spot(25.2, 1.2), spot(24.0, 0.95)])
    m.mesh(place(slab(pointer, 0.3, edge=0.08, steps=1), at=(0, 0, 61.2)), "trim", shade="point")
    # Cocking lever, on a blade that comes out of the casting
    x, y, z = 28.6, 58.2, 55.7
    blade = sg.Polygon([(30.05, 57.7), (29.5, 59.4), (27.7, 59.6), (27.1, 58.0), (26.5, 52.6), (27.2, 51.6)])
    m.mesh(place(slab(rounding(blade, 0.3), 0.6, edge=0.12), at=(0, 0, 52.9)), "steel", shade="point")
    # And the switch at the sign for the flash
    for (x, y, z), low, count in (((x, y, z), 53.3, 14), ((7.76, 23.75, 56.55), 51.6, 14)):
        head(x, y, z, 1.62, 2.4, count, floor=low)
        m.turn([(1.05, z - 0.1), (1.05, z + 0.03), (0.8, z + 0.16), (0, z + 0.22)], "red", at=(x, y, 0), bevel=0, smooth=60, segments=20, seen="hero")


def connections(m):
    """Flash socket at the lower right, thread for the cable release at the lower left."""
    at = (28.95, 34.5, 0)
    spin(m, [(5.2, BOARD - 0.2), (5.1, BOARD + 0.1), (4.75, 51.7), (4.6, 52.1), (4.42, 54.3), (4.42, 55.0), (4.25, 55.2), (3.68, 55.2), (3.6, 55.05), (3.6, 52.2)], "polish", at=at, marks=0.3, segments=52)
    m.turn([(3.62, 53.0), (1.5, 53.0)], "dark", at=at, bevel=0, segments=36)
    for k in range(3):
        m.turn([(3.62, 54.7 - k * 0.5), (3.35, 54.5 - k * 0.5), (3.62, 54.3 - k * 0.5)], "steel", at=at, bevel=0, seen="hero", marks=0, segments=36)
    spin(m, [(1.53, 52.8), (1.53, 54.7), (1.45, 54.8), (1.25, 54.8), (1.2, 54.7), (1.2, 54.2)], "satin", at=at, ease=0.05, marks=0.4, segments=28)
    m.turn([(1.21, 54.5), (0.85, 54.5)], "hole", at=at, bevel=0, segments=24, seen="hero")
    m.turn([(0.9, 54.4), (0.9, 54.65), (0.4, 54.65)], "plate", at=at, bevel=0, segments=20, seen="hero")
    m.turn([(0.46, 54.68), (0, 54.68)], "void", at=at, bevel=0, segments=14, seen="hero")
    if m.hero:
        # A gap in its rim, between two small stops
        cut = lambda a, b, r0, r1, z0, z1, zone: m.mesh(place(slab(sector(r0, r1, a, b, 5), z1 - z0, edge=0.06, steps=1), at=(at[0], at[1], z0)), zone, shade="point")
        cut(43, 51, 3.55, 4.46, 54.45, 55.24, "void")
        cut(52, 58, 3.7, 4.85, 54.6, 55.25, "polish")
        cut(36, 42, 3.7, 4.85, 54.6, 55.25, "polish")
    at = (-28.95, 34.5, 0)
    milled(m, [(5.95, BOARD - 0.2), (5.95, 53.9), (6.02, 54.05)], [(6.02, 54.05), (6.02, 54.75), (5.15, 55.35)], [(5.15, 55.35), (4.45, 55.38), (4.4, 55.2)], "polish", (72, 0.42, "v"), at=at, segments=60, marks=0.3)
    spin(m, [(4.4, 55.05), (4.28, 55.5), (4.12, 55.6), (2.95, 55.6), (2.85, 55.3)], "ring", at=at, marks=0.4, ease=0.06, segments=48)
    m.turn([(2.9, 55.32), (2.5, 55.32)], "dark", at=at, bevel=0, segments=30, seen="hero")
    spin(m, [(2.52, 55.2), (2.52, 59.2), (2.4, 59.5), (2.2, 59.57), (1.75, 59.57), (1.58, 59.35), (1.58, 57.0)], "polish", at=at, marks=0.3, segments=40)
    m.turn([(1.6, 57.2), (0, 57.2)], "void", at=at, bevel=0, segments=20)
    for k in range(4):
        m.turn([(1.6, 59.2 - k * 0.5), (1.3, 58.95 - k * 0.5), (1.6, 58.7 - k * 0.5)], "steel", at=at, bevel=0, seen="hero", marks=0, segments=20)
    lay(m, sg.Point(-32.3, 34.2).buffer(0.42, 6), 55.6, "inkred", 0.03)
    lay(m, sg.Point(-27.5, 30.6).buffer(0.42, 6), 55.6, "void", 0.03)


# -- Sides -----------------------------------------------------------------


def lug(m, s):
    """Plate for the strap. Its upper edge is bent outward and has a slot."""
    line = 122.9
    outline = slot2d(30.0, 7.0, at=(17.5, 120.5)).union(sg.Polygon([(3.1, 120.5), (4.4, line + 0.7), (8.6, line + 5.0), (26.6, line + 5.0), (30.9, line + 0.7), (31.9, 120.5)]))
    outline = rough(m, hollows(rounding(outline, 1.3), 1.5).simplify(0.015), 0.3)
    if m.hero:
        outline = outline.difference(slot2d(17.2, 1.4, at=(17.9, line + 2.0)))
    beside(m, bent(seen(outline, s), 1.3, 0.25, line, 56.5, steps=5 if m.hero else 1), s, SIDE - 0.05, "trim")
    for z, turn in ((29.75, 62 if s > 0 else 15), (5.7, 48 if s > 0 else 60)):
        beside(m, screw(2.35, height=0.45, turn=turn, dome=0.45, width=0.13), s, SIDE + 1.2, "steel", at=(z, 120.3), shade="point")


def hinge(m, s):
    """Plate that holds the rod of the back."""
    plate = sg.box(27.0, 3.7, 35.6, 22.0).union(rounding(sg.box(27.0, 14, 35.6, 26.3), 3.4)).union(sg.Point(31.2, 3.7).buffer(3.75, 20))
    m.mesh(slab_beside(rough(m, plate), s, 1.85, 0.3), "trim")
    for y, turn in ((22.5, 35 * s), (12.2, 25 * s)):
        beside(m, screw(2.0, height=0.35, turn=turn, dome=0.3, width=0.13), s, SIDE + 1.75, "steel", at=(30.6, y), shade="point")
    spin(m, [(3.72, 1.5), (3.72, 2.3), (3.4, 2.75), (0, 2.75)], "trim", at=(s * SIDE, 3.7, 31.2), axis=AXIS[s], ease=0.2, segments=44)


def shoe(m):
    """Accessory shoe on the side of the film knobs."""
    s, face, middle = 1, 40.4, 97.2
    plate = sheet(sg.box(16.65, 86.15, 35.8, 108.25), s, SIDE - 0.3, face)
    hollow = sheet(sg.box(20.66, 95.08, 31.93, 99.11), s, SIDE + 0.7, SIDE + 3)
    m.add(plate - hollow if m.hero else plate, "satin")
    # Two rails: a wall whose top is cut at a slant, a step, and the lip that hangs over the channel
    profile = [(11.05, SIDE - 0.3), (11.05, 42.8), (10.1, 43.75), (8.47, 43.8), (8.47, 44.45), (8.42, 44.5), (6.58, 44.5), (6.53, 44.45), (6.53, 42.95), (8.05, 42.95), (8.5, 43.25), (9.65, 42.6), (9.65, SIDE - 0.3)]
    for flip in (1, -1):
        rail = extrude(solid2d(sg.Polygon([(x, middle + flip * v) for v, x in profile]), Plane(origin=(0, 0, 16.75), x_dir=(1, 0, 0), z_dir=(0, 0, 1))), amount=19.05, dir=(0, 0, 1))
        # The front ends are cut off at a slant
        rail -= hull([(x, v, z) for v in (80, 115) for x, z in ((SIDE - 1, 35.79), (face, 35.79), (SIDE - 1, 45), (46.0, 32.25), (46.0, 45))])
        m.add(rail, "satin")
    beside(m, pressed(slot2d(10.6, 3.35, 0.4), 0.7, 0.3, lambda u, v: 1.05 - 0.016 * u * u - 0.03 * v * v, reach=2.0 if m.hero else 12), s, SIDE + 0.95, "plate", at=(26.35, 97.1))
    beside(m, flat(sg.box(-5.68, -2.06, 5.68, 2.06), print=False), s, SIDE + 0.72, "void", at=(26.3, 97.1), shade="point")
    for z in (31.85, 20.8):
        for y, turn in ((92.65, 20 + z * 3), (101.75, 80 - z * 2)):
            beside(m, screw(1.45, height=0.12, turn=turn, width=0.17), s, face - 0.02, "satin", at=(z, y), shade="point")
    spin(m, [(1.02, 0), (1.02, 1.7), (0.8, 1.95), (0, 2.0)], "trim", at=(face - 0.05, 97.2, 18.3), axis="x", segments=20, ease=0.1)


def film_knobs(m):
    """Three knobs: the upper film spool, the lower one with leather in its end, and the lock of the back."""
    for y, z, reach, spots, top in ((97.5, -19.4, 47.1, (60, 180, 300), True), (20.05, 15.6, 47.6, (90, 226, 318), False)):
        at = (SIDE, y, z)
        r = 8.6
        spin(m, [(r, -0.2), (r, 0.75), (r - 0.35, 1.0), (r - 0.9, 1.0), (5.2, 0.7), (5.2, 0.4)], "polish", at=at, axis="x", ease=0.12, marks=0.5, segments=60)
        for a in np.radians(spots):
            beside(m, screw(1.2, height=0.2, turn=20 + 55 * a, width=0.16), 1, SIDE + 0.85, "steel", at=(z - 6.75 * math.cos(a), y + 6.75 * math.sin(a)), shade="point")
        face = reach - SIDE
        m.mesh(place(knurl(6.18, 0.9, face - 0.7, 54, 0.36, 11) if m.hero else lathe([(6.0, 1.0), (6.0, face - 0.7)], segments=20, bevel=0), at=at, axis="x"), "polish", shade="point")
        if top:
            spin(m, [(5.95, face - 0.8), (6.12, face - 0.6), (6.12, face - 0.15), (5.95, face), (5.35, face), (5.2, face - 0.12), (4.6, face - 0.35), (2.75, face - 0.55), (2.75, face - 2.4)], "polish", at=at, axis="x", ease=0.05, marks=0.7, segments=52)
            m.turn([(2.8, face - 2.2), (0, face - 2.2)], "hole", at=at, axis="x", bevel=0, segments=24, marks=0.5)
        else:
            spin(m, [(5.95, face - 0.8), (6.12, face - 0.6), (6.12, face - 0.15), (5.95, face), (5.45, face), (5.3, face - 0.3)], "polish", at=at, axis="x", ease=0.05, marks=0.5, segments=52)
            pad(m, 5.36, (SIDE + face - 0.18, y, z), "x", segments=32)
    at = (SIDE, 115.7, -24.1)
    spin(m, [(4.65, -0.2), (4.65, 0.7), (4.3, 0.95), (3.0, 1.0), (2.6, 1.3), (2.55, 3.8), (2.75, 4.6), (3.5, 5.2), (4.1, 5.4), (4.1, 6.0), (3.8, 6.3), (0, 6.4)], "polish", at=at, axis="x", ease=0.15, marks=0.4, segments=44)


def small_parts(m):
    """On the side of the crank: the red signal in its round window, an eyelet, and a button."""
    s = -1
    at = lambda z, y: (-SIDE, y, z)
    spin(m, [(4.65, -0.2), (4.65, 0.3), (4.2, 0.75), (3.6, 0.8), (2.6, -0.05), (2.5, -0.5)], "satin", at=at(22.4, 90.8), axis="-x", ease=0.12, marks=0.3, segments=44)
    m.turn([(2.55, -0.35), (0, -0.35)], "smoke", at=at(22.4, 90.8), axis="-x", bevel=0, marks=0, segments=24)
    warn = sg.Polygon([(22.9, 92.7), (24.4, 92.3), (23.6, 90.9)])
    beside(m, flat(warn.exterior.buffer(0.16)), s, SIDE - 0.31, "inkred", shade="point")
    spin(m, [(3.05, -0.2), (3.05, 0.45), (2.7, 0.75), (2.1, 0.7), (2.0, 0.4), (1.95, -0.6)], "satin", at=at(21.9, 37.4), axis="-x", ease=0.1, marks=0.3, segments=32)
    m.turn([(2.0, -0.5), (0, -0.5)], "void", at=at(21.9, 37.4), axis="-x", bevel=0, segments=20)
    spin(m, [(3.4, -0.2), (3.4, 0.55), (3.1, 0.75), (2.45, 0.8), (2.4, 1.15), (2.1, 1.35), (1.55, 1.4), (1.45, 1.6), (0, 1.62)], "satin", at=at(-18.0, 86.3), axis="-x", ease=0.06, marks=0.4, segments=40)
    beside(m, flat(sg.Point(0, 0).buffer(0.32, 6)), s, SIDE + 1.63, "void", at=(-18.0, 86.3), shade="point")
    beside(m, flat(sg.box(-3.45, -0.35, -2.55, 0.35)), s, SIDE + 0.78, "void", at=(-18.0, 86.3), shade="point")


def dial(m):
    """The big disc under the crank: a scale of distances, with depth of field and the maker's address."""
    y, z = 62.9, 3.3
    at = (-SIDE, y, z)
    m.turn(coarse(m, [(27.1, -0.2), (27.0, 0.45), (26.75, 1.05), (26.3, 1.6), (25.7, 1.95), (25.1, 2.1), (24.9, 2.35), (24.6, 2.5)], (0, 2, 4, 7)), "gloss", at=at, axis="-x", bevel=0, smooth=60, marks=0.1, segments=96)
    m.turn([(24.7, 2.48), (24.0, 2.5), (9.0, 2.5)], "face", at=at, axis="-x", bevel=0, marks=0.15, segments=112)
    x = SIDE + 2.5
    paint = lambda shape, zone="ink": beside(m, flat(shape), -1, x + 0.03, zone, shade="point")
    ring = lambda shape, r, a, zone="ink", outward=False: beside(m, ring_text(shape, r, 0, at_angle=a, outward=outward), -1, x, zone, at=(z, y), shade="point")
    here = lambda shape: move(shape, z, y)
    paint(here(sector(22.3, 23.1, 3.8, 189.8, 80)))
    paint(here(sector(17.8, 18.7, 32.5, 179, 64)))
    for a, way in ((29.9, 1), (180.6, -1)):
        # Half an arrow head: the tip, a barb on the outside, and the line it grows from
        spots = [(17.95, 0), (19.95, 10.9), (18.65, 8.2), (18.7, 16), (17.8, 16), (17.75, 5)]
        spots = [(r * math.cos(math.radians(a + way * d)), r * math.sin(math.radians(a + way * d))) for r, d in spots]
        paint(here(sg.Polygon(spots).buffer(0)))
    figures = {"∞": 62, "10": 84, "6": 100, "4": 122, "3": 141, "2.5": 157, "2": 182, "1.7": 205, "1.5": 227, "1.3": 255, "1.2": 274, "1.1": 296, "1": 323}
    marks = here(sector(12.8, 14.3, 54, 329, 110))
    for a in figures.values():
        marks = marks.difference(here(turned(sg.box(12, -0.19, 15, 0.19), a)))
    paint(marks)
    for text, a in figures.items():
        ring(engraved(text, 1.8, 0.33, spacing=0.12, width=0.95), 11.85, a)
    ring(fitted("-meter-", 2.2, 0.28, math.radians(48) * 12.6), 12.6, 12.7)
    # Depth of field: a line from each stop to its figure
    depth = [
        ("22", [(-4.2, 50.7), (-4.9, 49.85), (-11.2, 52.9)], (-12.5, 52.4)), ("16", [(-1.35, 49.3), (-1.8, 48.35), (-9.2, 50.1)], (-9.9, 49.3)), ("11", [(0.95, 48.7), (0.85, 47.75), (-6.2, 47.7)], (-6.8, 46.8)),
        ("8", [(2.7, 48.5), (2.7, 47.6), (-2.6, 46.05)], (-2.9, 45.0)), ("5.6", [(4.0, 48.6), (4.05, 47.6), (0.4, 45.3)], (0.2, 44.2)), ("", [(4.85, 48.7), (4.95, 47.6), (2.6, 45.0)], (2.55, 44.4)), ("3.5", [(5.2, 48.7), (5.4, 47.7), (4.3, 45.2)], (5.0, 44.0)),
        ("22", [(15.9, 56.3), (16.7, 55.9), (20.8, 62.0)], (21.8, 61.8)), ("16", [(13.9, 53.6), (14.8, 52.95), (20.2, 58.2)], (21.2, 58.0)), ("11", [(12.2, 51.9), (12.85, 51.0), (18.9, 54.7)], (19.7, 54.3)),
        ("8", [(10.9, 50.9), (11.4, 50.0), (16.6, 51.3)], (17.5, 50.6)), ("5.6", [(9.8, 50.2), (10.2, 49.25), (14.5, 49.1)], (15.1, 48.3)), ("", [(9.2, 49.9), (9.6, 48.8), (12.8, 47.8)], (13.1, 47.4)), ("3.5", [(8.7, 49.6), (9.1, 48.5), (11.3, 47.0)], (11.2, 45.7)),
    ]
    paint(shapely.ops.unary_union([sg.LineString(points).buffer(0.13, 1) for _, points, _ in depth]))
    for text, _, (u, v) in depth:
        if text:
            tilt = math.degrees(math.atan2(v - y, u - z)) + 90
            paint(move(turned(engraved(text, 1.65, 0.34, spacing=0.06, width=0.95), tilt), u, v))
        else:
            paint(sg.Point(u, v).buffer(0.35, 5))
    words = (("CHIYODA", -139.75, 19.5, "inkmaker"), ("KOGAKU", -112.8, 17.4, "inkmaker"), ("SEIKO", -89.9, 12.3, "inkmaker"), ("K.K.", -72.4, 8, "inkmaker"), ("OSAKA", -49.6, 15.3, "ink"), ("JAPAN", -26.3, 14.6, "ink"))
    for text, a, span, zone in words:
        ring(fitted(text, 1.25, 0.3, math.radians(span) * 21.7, 1.22), 21.7, a, zone)
    # Pointer that shows the distance
    tab = sg.Point(8.1, 45.2).buffer(1.75, 16).union(sg.Polygon([(5.8, 49.3), (8.4, 49.3), (9.8, 45.6), (6.4, 44.7)])).convex_hull
    beside(m, slab(tab, 0.35, edge=0.1), -1, x + 0.02, "bright", shade="point")
    beside(m, flat(sg.Polygon([(7.05, 49.2), (7.3, 46.2), (8.15, 46.3)])), -1, x + 0.4, "inkred", shade="point")
    spin(m, [(0.8, 0), (0.75, 0.15), (0.4, 0.3), (0, 0.35)], "bright", at=(-x - 0.36, 45.4, 8.0), axis="-x", segments=16, seen="hero")
    spin(m, [(0.8, 0), (0.75, 0.6), (0.5, 0.8), (0, 0.85)], "ring", at=(-x, 50.1, 6.1), axis="-x", segments=16, seen="hero")
    spin(m, [(0.8, 0), (0.75, 0.5), (0.5, 0.75), (0, 0.8)], "trim", at=(-x, 80.0, -2.75), axis="-x", segments=16, seen="hero")


def panel(m, corner, up, shape, thick, zone, edge=0.15):
    """Sheet metal standing on the side of the crank. up is its direction there in (z, y), the shape runs along it and outward."""
    d = np.array([0, up[1], up[0]]) / math.hypot(*up)
    out = np.array([-1.0, 0, 0])
    for side in (slab(shape, thick, edge=edge, steps=2), behind(flat(shape, print=False))):
        m.mesh(place(side, at=corner, matrix=np.column_stack([d, out, np.cross(d, out)])), zone)


def crank(m):
    """Folded up, with its handle in a clip. The arm is stamped, with a crease along it and a fork at its end."""
    y, z = 62.9, 3.3
    at = (-SIDE, y, z)
    spin(m, [(10.2, 2.4), (10.2, 3.1), (9.6, 3.25), (9.55, 3.9), (8.9, 4.05), (8.85, 4.75), (8.3, 4.9), (7.9, 5.0), (0, 5.0)], "turned", at=at, axis="-x", ease=0.08, marks=0.8, segments=64)
    line = [
        (-14.4, 97.8), (-13.1, 96.4), (-12.1, 94.8), (-11.2, 92.25), (-9.7, 86.8), (-8.85, 84.2), (-7.9, 81.35), (-7.0, 78.8), (-6.25, 76.7), (-5.5, 75.2), (-4.3, 74.0), (-3.3, 72.8), (-2.75, 71.6), (-2.65, 70.2), (-3.04, 68.9),
        (-4.16, 65.65), (-4.72, 62.4), (-4.3, 59.7), (-2.95, 57.2), (-1.1, 55.4), (1.45, 54.05), (3.9, 53.42), (6.2, 53.42), (8.4, 54.4), (9.95, 56.3), (11.15, 59.25), (11.62, 62.4), (11.6, 65.1), (11.0, 67.5), (9.85, 69.25), (8.4, 70.6), (6.95, 71.7),
        (6.1, 72.8), (5.75, 74.0), (5.5, 75.2), (5.0, 76.6), (4.23, 77.5), (3.14, 78.35), (2.39, 79.5), (1.62, 80.9), (0.93, 82.55), (0.13, 84.8), (-0.6, 86.7), (-1.57, 88.7), (-2.62, 90.9), (-3.84, 93.65), (-5.1, 96.6), (-6.2, 98.2), (-7.05, 99.2),
        (-6.95, 101.3), (-7.5, 103.1), (-8.4, 104.6), (-13.2, 104.4), (-15.2, 103.0), (-15.6, 100.6), (-14.4, 97.8),
    ]
    line = np.array(line)
    line = PchipInterpolator(np.arange(len(line)), line)(np.linspace(0, len(line) - 1, 3 * len(line)))
    way = np.array([-3.4, 9.4]) / 10
    slot = sg.LineString([(-10.55, 100.85), tuple(np.array([-10.55, 100.85]) + way * 8)]).buffer(1.4, 10)
    arm = hollows(sg.Polygon(line).buffer(0), 0.3)
    arm = (arm.difference(slot) if m.hero else arm).simplify(0.012 if m.hero else 0.25)
    crease = [(0.6, 40), (0.6, 72), (-0.85, 78.4), (-2.3, 81.7), (-3.4, 84.2), (-4.75, 87.9), (-6.05, 91.0), (-7.35, 94.7), (-8.7, 97.6), (-11, 103), (-14, 112)]
    ease = lambda q: (lambda t: t * t * (3 - 2 * t))(np.clip(q, 0, 1))

    def height(u, v, front):
        off = u - np.interp(v, [p[1] for p in crease], [p[0] for p in crease])
        return 44.2 - SIDE + 1.85 * ease((v - 71.5) / 8) + np.where(front, 0.27, -0.1) * off * ease((v - 78) / 4.5)

    beside(m, stamped(arm, 2.1, 0.4, height, crease, step=2.5 if m.hero else 12), -1, SIDE, "trim")
    eye = arm.buffer(0.03).intersection(sg.Point(-11.2, 102.0).buffer(5.1, 24))
    m.mesh(slab_beside(eye, -1, 2.4, 0.3, x=44.95), "trim")
    spin(m, [(0.9, 0), (0.85, 0.3), (0.5, 0.45), (0, 0.45)], "steel", at=(-46.0, 101.2, -15.35), axis="-z", segments=18, seen="hero")
    spin(m, [(5.78, 44.0 - SIDE), (5.78, 6.62), (5.55, 6.86), (0, 6.88)], "turned", at=(-SIDE, 63.15, 3.5), axis="-x", ease=0.06, marks=0.8, segments=56)
    for u, v in ((6.65, 65.2), (0.25, 61.1)):
        beside(m, flat(sg.Point(u, v).buffer(0.55, 7)), -1, SIDE + 6.91, "void", shade="point")
    # Handle on its pin
    a, b = np.array([-47.1, 103.2, -11.3]), np.array([-45.6, 113.7, -15.7])
    matrix = along(a, b)
    long = float(np.linalg.norm(b - a))
    m.mesh(place(lathe([(0, -3.25), (0.85, -3.25), (1.02, -3.05), (1.02, 0.5)][::1], segments=18, bevel=0), at=a, matrix=matrix), "steel")
    milled(m, [(1.0, 0.0), (2.9, 0.0), (3.3, 0.12)], [(3.3, 0.12), (3.52, 0.35), (3.6, 0.65), (3.6, long - 0.3), (3.45, long - 0.1)], [(3.45, long - 0.1), (3.35, long), (3.12, long), (3.0, long - 0.35)], "trim", (40, 0.2, "v"), at=a, matrix=matrix, segments=44, marks=0.2)
    m.mesh(place(lathe([(3.02, long - 0.3), (2.7, long - 1.15), (2.45, long - 1.2), (1.4, long - 1.05), (0, long - 1.0)], segments=36, bevel=0, smooth=50), at=a, matrix=matrix), "bright", shade="point")
    # Clip, and the bare metal under it
    m.mesh(slab_beside(rough(m, CLIP.buffer(0.1)), -1, 0.3, 0.05, x=SIDE - 0.75), "matt")
    plate = rounding(sg.Polygon([(-11.1, 116.6), (-12.2, 116.6), (-19.1, 112.4), (-19.0, 109.0), (-18.1, 104.2), (-13.0, 105.0), (-8.3, 106.2), (-7.84, 106.75)]), 0.6)
    m.mesh(slab_beside(plate, -1, 1.55, 0.12, x=SIDE - 0.5), "trim")
    reach = 45.4 - SIDE - 0.8
    wing = lambda long: rounding(sg.box(0, -2, long, reach), 1.6).intersection(sg.box(0, 0, long, reach))
    panel(m, (-SIDE - 0.8, 106.75, -7.84), (-3.26, 9.85), wing(10.37), 0.85, "trim")
    panel(m, (-SIDE - 0.8, 104.2, -18.1), (-0.9, 4.8), wing(4.9), 0.85, "trim")
    spin(m, [(1.3, 0), (1.15, 0.35), (0.7, 0.65), (0, 0.75)], "bright", at=(-SIDE - 1.0, 113.0, -14.6), axis="-x", segments=20, seen="hero")
