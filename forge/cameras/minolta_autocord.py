"""
Minolta Autocord with the Citizen-MVL shutter (1955), black leather and chrome, with the hood closed.

The front is measured from p07. The sides, the back, the base and the hood come from six studio views
of a slightly later copy (shop-1-1 to shop-1-6), solved together. Both copies share these parts.
"""

from kit import *
from kit import _divide, _soften
from parts import *
from scipy.interpolate import Akima1DInterpolator, PchipInterpolator

# Names of the maker and of the model live in zones of their own, so the app can hide them:
# "inkmaker*" and "markmaker*" say who made it, "inkmodel*" and "markmodel*" which model it is.
ZONES = {
    "trim": "chrome#d6d7de",
    "satin": "aluminium#bfbdc0",
    "plate": "chrome-clean#d5d3d7",
    "ring": "aluminium#e9e7ec",
    "bright": "chrome-bright#bebcbd",
    "polish": "chrome-bright#d0d1d4",
    "rim": "chrome-clean#ceced4",
    "slope": "aluminium#7c7b7a",
    "turned": "chrome-turned#c9cad2",
    "steel": "chrome-clean",
    "gloss": "enamel-new#110e13",
    "lacquer": "gloss-black",
    "black": "enamel-deep#1d1c1d",
    "matt": "satin-black",
    "crackle": "plastic#2b282a",
    "skin": "corded@0.75*0.9#302b30",
    "grain": "corded@0.75*0.9#353235",
    "weave": "enamel-new#211d1f",
    "funnel": "lens-black#262323",
    "face": "lens-black#0e0c0e",
    "dark": "matte-black",
    "void": "void",
    "hole": "cell#5a3f2a",
    "slide": "brass#8a7660",
    "smoke": "plastic-smooth#4a4340",
    "card": "enamel-white",
    "ink": "ink-white",
    "inkdark": "ink-black",
    "inkred": "ink-red#a80f1c",
    "inkgreen": "ink-green#a6e63c",
    "inkcream": "ink-white#d8cf9e",
    "red": "enamel-red#b00f1e",
    "markmaker": "aluminium#dadada",
    "markmodel": "aluminium#dadada",
    "inkmaker": "ink-white",
    "inkmakerlens": "ink-white",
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
    "barrel-ink": ["inkmaker", "inkmakerlens", "inkmodellens"],
}

SIDE = 38.5  # half the width of the body
FRONT, BACK = 37.3, -37.2
DECK = 127.0
BOARD = 51.4  # face of the front box
PLATE = 60.5  # plate around both lenses
VIEW, TAKE = (0.0, 94.5), (0.0, 51.9)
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
move = shapely.affinity.translate
turned = lambda shape, angle: shapely.affinity.rotate(shape, angle, origin=(0, 0))
rounding = lambda shape, r: shape.buffer(-r, 12).buffer(r, 12)  # rounds the corners that stick out
hollows = lambda shape, r: shape.buffer(r, 12).buffer(-r, 12)  # and the ones that go in


def rough(m, shape, by=0.15):
    """The outline as it is, or with fewer corners when the camera stands on the rack."""
    return shape if m.hero else shape.simplify(by)


def both(right):
    """A polygon from the points of its right half, listed from the bottom up."""
    return sg.Polygon([*right, *[(-x, y) for x, y in right[::-1]]]).buffer(0)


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
        m.mesh(place(flat(disc2d(1.25, segments=20), print=False), at=(x, 52.7, BACK - 0.22), axis="-z"), "void", shade="point", seen="hero")
        m.mesh(place(screw(0.95, height=0.12, turn=30 + x, dome=0.42, width=0.24), at=(x, 52.7, BACK - 0.2), axis="-z"), "slope", shade="point")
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


def oval(which):
    """The two edges of the bright band, traced from the front."""
    outer = [(-12.96, 138.05), (-18.39, 137.82), (-21.59, 137.5), (-24.78, 136.98), (-27.97, 136.2), (-29.57, 135.6), (-30.9, 134.7), (-31.8, 133.6), (-32.37, 132.3), (-32.55, 130.95), (-32.35, 129.5), (-31.75, 128.15), (-30.8, 127.1), (-29.4, 126.25), (-27.6, 125.6), (-24.74, 124.88), (-21.54, 124.42), (-18.34, 124.1), (-15.14, 123.9), (-11.93, 123.8), (-5.5, 123.75), (0, 123.75)]
    inner = [(-12.95, 136.95), (-18.39, 136.56), (-21.58, 136.2), (-24.78, 135.72), (-27.97, 134.95), (-29.5, 134.25), (-30.62, 133.3), (-31.28, 132.2), (-31.55, 130.95), (-31.4, 129.7), (-30.9, 128.6), (-30.0, 127.65), (-28.7, 126.9), (-26.98, 126.3), (-24.74, 125.82), (-21.54, 125.4), (-18.34, 125.1), (-11.94, 124.8), (-5.5, 124.77), (0, 124.77)]
    half = outer if which == "outer" else inner
    top = 138.35 if which == "outer" else 137.25
    left = [(0, top), (-7, top - 0.08), *half]
    smooth = PchipInterpolator(np.arange(len(left)), np.array(left))(np.linspace(0, len(left) - 1, 4 * len(left)))
    return sg.Polygon([*smooth, *[(-x - 0.3, y) for x, y in smooth[::-1]]]).buffer(0)


def name_housing(m):
    """A smooth black casting in front of the hood. Its face breaks over into a slanted border, which breaks again into the sides."""
    x0, top = -0.15, 45.35
    # Three lines from the middle of the lower edge around the left to the middle of the top: end of the flat face, end of the slanted border, outline
    face = [(0, 122.9), (-10, 122.9), (-20, 123.0), (-25.5, 123.35), (-28.5, 123.95), (-30.6, 124.95), (-32.2, 126.25), (-33.4, 127.9), (-34.1, 129.8), (-34.35, 132), (-34.35, 136), (-34.32, 139.5), (-34.05, 140.2), (-33.3, 140.35), (-20, 140.35), (0, 140.35)]
    fold = [(0, 121.6), (-10, 121.6), (-20, 121.55), (-26.2, 121.6), (-29.6, 122.1), (-32.0, 123.2), (-33.9, 124.75), (-35.3, 126.7), (-36.2, 129.2), (-36.45, 132), (-36.45, 136), (-36.25, 138.6), (-35.15, 140.15), (-33.8, 140.95), (-20, 141.1), (0, 141.1)]
    edge = [(0, 121.45), (-9.5, 121.3), (-18.5, 120.2), (-25.5, 119.05), (-29.6, 118.45), (-32.6, 118.6), (-34.6, 119.9), (-35.9, 121.7), (-36.5, 124.2), (-36.7, 128), (-36.7, 134), (-36.55, 138.7), (-35.6, 140.1), (-34.7, 141.3), (-20, 141.6), (0, 141.6)]
    count = 60 if m.hero else 14

    def line(points, z):
        half = flowing(np.column_stack([points, z]), count)
        other = half[::-1][1:-1] * [-1, 1, 1] + [2 * x0, 0, 0]
        return np.vstack([half, other])[::-1]

    rings = [line(face, [top] * 16), line(fold, [43.9, 43.9, 43.8, 43.5, 43.1, 42.6, 42.0, 41.4, 41.0, 40.9, 40.9, 41.4, 43.0, 44.6, 45.0, 45.0]), line(edge, [39.6] * 11 + [39.8, 40.8, 43.0, 44.0, 44.0])]
    a, b, c = rings
    back = np.column_stack([c[:, :2], np.where(c[:, 1] > 131.3, 38.6, 36.8)])
    if m.hero:
        border = [a + (b - a) * [t, t, 0.45 * t + 0.55 * t * t] for t in (0, 0.25, 0.5, 0.75, 0.9)]
        near = lambda p, q, far: p + (q - p) * np.minimum(far / np.maximum(np.linalg.norm(q - p, axis=1, keepdims=True), 1e-6), 0.3)
        loops = [*border, near(b, border[-1], 0.13) - [0, 0, 0.02], near(b, c, 0.13), near(b, c, 0.3), (b + c) / 2, c, back]
    else:
        loops = [a, b, c, back]
    m.mesh(loft(loops), "lacquer")
    # It is wider than the hood, so its back shows beside it
    rear = sg.Polygon(c[:, :2]).buffer(-0.02).intersection(sg.box(-50, 131, 50, 150)).simplify(0.02)
    rim = rear.difference(rear.buffer(-1.0))
    m.mesh(place(flat(mirror(rough(m, rim)), print=False), at=(0, 0, 38.62), axis="-z"), "lacquer")
    m.mesh(place(flat(mirror(rough(m, rear.buffer(-0.9))), print=False), at=(0, 0, 39.4), axis="-z"), "dark")
    m.add(block(-36.55, 36.25, 125.9, 131.3, 36.82, 39.5), "gloss")
    # Face, with two steps that follow the oval and the field for the maker's name
    flat_face = sg.Polygon(a[:, :2]).buffer(0)
    outer, inner = oval("outer"), oval("inner")
    middle = inner.buffer(0.4)
    m.mesh(place(flat(rough(m, flat_face.difference(middle)), print=False), at=(0, 0, top)), "lacquer")
    plate = sg.box(-12.75, 135.05, 12.2, 139.95)
    if m.hero:
        for grow, more, high in ((1.38, 0.17, 0.16), (0.7, 0.0, 0.34)):
            step = outer.buffer(grow, 12).union(plate.buffer(more)).intersection(flat_face.buffer(-0.08)).difference(middle.difference(plate))
            m.mesh(place(slab(step.simplify(0.015), high, edge=0.15, steps=2), at=(0, 0, top)), "lacquer")
    else:
        m.mesh(place(slab(plate, 0.34, edge=0.12, steps=1), at=(0, 0, top)), "lacquer")
    m.mesh(place(flat(rough(m, inner.buffer(0.45)), print=False), at=(0, 0, top + 0.02)), "weave")
    # The band is open at the top
    band = outer.difference(inner).difference(sg.box(-12.85, 134, 12.45, 145))
    band = rounding(band.simplify(0.01), 0.2).simplify(0.012)
    m.mesh(place(slab(rough(m, band), 0.8, edge=0.22, steps=2), at=(0, 0, top)), "satin", shade="point")
    model, maker = letters()
    if m.hero:
        m.mesh(place(bricks(inner.difference(plate).difference(model.buffer(-0.35))), at=(0, 0, top + 0.03)), "weave", shade="point")
    m.mesh(place(slab(model.simplify(0.014), 0.75, edge=0.2, steps=2) if m.hero else flat(model.simplify(0.12), print=False), at=(0, 0, top + (0.05 if m.hero else 0.6))), "markmodel", shade="point")
    m.mesh(place(slab(maker.simplify(0.016), 0.5, edge=0.15, steps=2) if m.hero else flat(maker.simplify(0.12), print=False), at=(0, 0, top + (0.32 if m.hero else 0.5))), "markmaker", shade="point")
    # Number, in a sunk field on top
    m.mesh(label(slot2d(17.0, 2.3), (0, 141.6, 42.4), "y"), "void", shade="point")
    m.mesh(label(slot2d(16.6, 1.95), (0, 141.61, 42.4), "y"), "black", shade="point")
    m.mesh(label(fitted("No.283067", 1.35, 0.17, 11.6), (0, 141.65, 42.4), "y", turn=180), "inkmodel", shade="point")


def bricks(field, wide=1.61, high=0.47, rise=0.2):
    """The pressed pattern behind the name: rows of small hip roofs with gaps as wide as themselves, every other row shifted."""
    x0, y0, x1, y1 = field.bounds
    spots = [(x0 + (i + 0.5 * (j % 2)) * wide, y0 + j * high) for j in range(int((y1 - y0) / high) + 2) for i in range(int((x1 - x0) / wide) + 2)]
    inside = field.buffer(-0.1)
    shapely.prepare(inside)
    spots = np.array([p for p in spots if inside.contains(sg.Point(p))])
    a, b, c = wide / 4 + 0.02, high / 2 + 0.01, wide / 4 - 0.17
    p = np.array([[-a, -b, 0], [a, -b, 0], [a, b, 0], [-a, b, 0], [-c, 0, rise], [c, 0, rise]])
    faces = p[[[0, 1, 5], [0, 5, 4], [2, 3, 4], [2, 4, 5], [1, 2, 5], [3, 0, 4]]]
    n = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    v = (faces.reshape(1, -1, 3) + np.column_stack([spots, np.zeros(len(spots))])[:, None]).reshape(-1, 3)
    return v, np.tile(np.repeat(n, 3, 0), (len(spots), 1)), np.arange(len(v)).reshape(-1, 3)


def letters():
    arc = lambda cx, cy, r, a, b, n=20: [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.radians(np.linspace(a, b, n))]
    model = [
        [(-26.15, 128.52), *arc(-23.32, 132.42, 0.98, 155.8, 24.2, 14), (-20.47, 128.52)], [(-25.3, 129.95), (-21.3, 129.95)],
        [(-18.82, 133.15), *arc(-17.22, 130.22, 1.6, 180, 270, 9), *arc(-16.01, 130.22, 1.6, 270, 360, 9), (-14.41, 133.15)],
        [(-12.48, 133.2), (-8.72, 133.2)], [(-10.72, 133.2), (-10.72, 128.56)],
        arc(-4.31, 130.96, 2.73, 0, 360, 56),
        arc(3.15, 131.0, 2.74, 47, 313, 44),
        arc(9.85, 131.01, 2.73, 0, 360, 56),
        [(15.0, 128.55), (15.0, 133.42), *arc(17.65, 131.92, 1.5, 90, -90, 15), (15.0, 130.42)], [(16.7, 130.42), (18.95, 128.55)],
        [(21.43, 128.82), (21.43, 133.44), *arc(23.48, 131.13, 2.31, 90, -90, 22), (21.43, 128.82)],
    ]
    maker = [
        [(-8.94, 137.75), (-8.94, 136.3)], [*arc(-8.05, 137.2, 0.88, 160, 0, 9), (-7.17, 136.3)], [*arc(-6.35, 137.2, 0.84, 170, 0, 9), (-5.51, 136.3)],
        [(-4.5, 137.8), (-4.5, 136.3)], [(-4.5, 139.12), (-4.5, 139.16)],
        [(-3.25, 137.8), (-3.25, 136.3)], [*arc(-2.3, 137.1, 0.95, 165, 0, 11), (-1.35, 136.3)],
        [(0.72 + 1.1 * math.cos(t), 137.22 + 0.93 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28)],
        [(2.96, 139.5), (2.96, 136.35)],
        [(4.25, 139.5), (4.25, 136.35)], [(3.65, 137.92), (4.8, 137.92)],
        [(6.8 + 1.18 * math.cos(t), 137.22 + 0.93 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 28)], [(8.02, 138.05), (8.12, 137.0), (8.72, 136.38)],
    ]
    draw = lambda lines, w: shapely.ops.unary_union([sg.LineString(p).buffer(w / 2, 6) for p in lines])
    return draw(model, 1.05), draw(maker, 0.68)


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


def bent(shape, thick, edge, line, angle, radius=1.2, steps=5):
    """Sheet metal, drawn flat and then bent forward along a level line."""
    full = math.radians(angle)
    levels = [line + radius * full * k / steps for k in range(steps + 1)]
    marks = [-1e3, *levels, 1e3]
    top = shape.buffer(-edge, join_style=2)
    out = [flat(top.intersection(sg.box(-1e3, a, 1e3, b)), print=False) for a, b in zip(marks, marks[1:])]
    out = [(v + [0, 0, thick], n, f) for v, n, f in out if len(f)]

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
    """Outer edge of the chrome border at the face of the front box."""
    low = circle(0, 73.67, 54.68, -90, -57.5, 16)
    return both([*low, (31.0, 28.5), (32.3, 28.75), (33.3, 29.3), (34.05, 30.5), (34.45, 32.5), (34.6, 36), (34.6, 107), (34.35, 108.5), (33.6, 109.8), (32.1, 111.0), (30, 111.9), (28, 112.55), (24, 113.8), (20, 114.8), (16, 115.6), (12.5, 116.17), (6.5, 116.75), (0, 116.95)])


def leather_line():
    """The leather inside that border. It makes room for the release and the flash socket."""
    inner = both([(33.25, 10), (33.25, 106), (33.0, 107.6), (32, 109.25), (30, 110.5), (28, 111.2), (24, 112.44), (20, 113.46), (16, 114.27), (12.5, 114.85), (6.5, 115.4), (0, 115.6)])
    field = inner.intersection(sg.Point(-0.1, 72.83).buffer(52.61, 48).union(sg.box(-50, 60, 50, 130)))
    field = field.difference(sg.Point(28.7, 34.5).buffer(5.95, 16)).difference(sg.Point(-28.9, 34.6).buffer(6.5, 16))
    return rounding(field.difference(sg.box(28.7, 10, 50, 39.7)).difference(sg.box(-50, 10, -28.9, 39.7)), 0.7)


def front_box(m):
    outline, field = box_line(), leather_line()
    # The bright bead around its foot
    bead = both([(33.5, 27.9), (34.35, 27.75), (34.85, 28.15), (35.55, 29.5), (36.2, 31.6), (36.5, 34.5), *(tuple(p) for p in flowing([(36.5, 107.6), (36.3, 109.0), (35.6, 110.45), (33.8, 111.9), (31.7, 113.2), (26.8, 115.0), (19.7, 117.0), (12.5, 118.4), (5.4, 119.15), (0, 119.3)], 46))])
    foot = outline.buffer(0.55, 8)
    wall(m, bead.difference(foot.buffer(-0.05)), [(FRONT - 0.1, 0), (FRONT + 0.55, 0), *curl(FRONT + 0.8, 0.25, 0.0, 2)], "satin")
    wall(m, outline, [(FRONT - 0.1, -0.95), (FRONT + 0.9, -0.62), (41.5, -0.45), (49.6, -0.18), *curl(BOARD - 0.22, 0.6, -0.13, 3)], "gloss", lid=False)
    patch = outline.intersection(sg.box(-14, 100, 14, 130)).buffer(-0.45)
    lay(m, patch, BOARD - 0.24, "gloss", lift=0)
    # Border and leather
    cut = sg.box(-12.35, 100, 11.7, 130)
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
    z = 37.8
    border = sg.Point(0.04, 73.29).buffer(57.97, 64)
    under = sg.Point(0, 73.6).buffer(52.5, 48)
    silver = rounding(border.intersection(sg.box(-33.78, 10, 33.76, 31)), 1.1).difference(under)
    m.mesh(place(slab(rough(m, silver.simplify(0.008)), 1.0, edge=0.16, steps=2), at=(0, 0, z - 1.0)), "ring")
    black = sg.Point(-0.12, 52.4).buffer(42.5, 64).difference(border.buffer(0.03)).intersection(sg.box(-33, 5, 33, 26))
    wall(m, black.simplify(0.008), [(z - 1.3, 0), (z - 0.75, 0), (z - 0.4, 0.3), (z - 0.05, 0.85)], "gloss")
    lay(m, silver.buffer(0.09).difference(silver.buffer(-0.04)).intersection(sg.box(-31.2, 5, 31.2, 23.9)), z, "inkdark", 0.012, seen="hero")
    on = lambda text, x, y, size, stroke, zone, tilt, wide=1.0, gap=0.17: lay(m, move(turned(engraved(text, size, stroke, spacing=gap, width=wide), tilt), x, y), z, zone)
    feet = {"30": (-24.78, 19.54), "15": (-19.07, 17.09), "12": (-16.33, 15.96), "10": (-13.36, 15.17), "8": (-9.22, 14.12), "7": (-5.86, 13.73), "6": (-1.42, 13.5), "5": (5.11, 13.62), "4.5": (9.67, 14.32), "4": (15.26, 15.64), "3.5": (23.04, 18.62), "ft": (26.17, 20.22)}
    for text, (x, y) in feet.items():
        on(text, x, y, 1.85, 0.36 if x < -12 else 0.4, "inkgreen", 0.65 * math.degrees(math.atan(x / 52)), 0.86 if -20 < x < -12 else 1.05, 0.08 if "." in text else 0.14)
    metres = {"∞": (-27.89, 23.58), "10": (-23.23, 20.88), "5": (-18.8, 19.32), "4": (-16.37, 18.63), "3": (-12.29, 17.55), "2.5": (-9.07, 16.71), "2": (-3.68, 16.27), "1.7": (1.18, 16.17), "1.5": (5.66, 16.41), "1.3": (11.62, 17.28), "1.2": (15.39, 18.34), "1.1": (19.58, 19.58), "1": (25.51, 22.06)}
    for text, (x, y) in metres.items():
        tilt = math.atan((x - 0.05) / 57)
        on(text, x - math.sin(tilt), y + math.cos(tilt), 2.0, 0.24, "inkdark", math.degrees(tilt), 1.05)
    # Knob, with the red index behind it
    at = (-31.2, 19.3, 0)
    milled(m, [(3.1, 37.2), (3.1, 38.4), (3.45, 38.5)], [(3.45, 38.5), (3.6, 38.75), (3.6, 50.55), (3.4, 50.95)], [(3.4, 50.95), (3.02, 51.05), (2.95, 50.98), (0, 50.98)], "satin", (40, 0.36, "v"), at=at, marks=0.9)
    red = sg.Polygon([(-30.95, 24.2), (-33.1, 22.4), (-31, 21), (-30.75, 22.6)])
    m.mesh(place(slab(red, 0.4, edge=0.08, steps=1), at=(0, 0, 39.7)), "red", shade="point")
    tip = sg.Polygon([(-28.3, 24.15), (-29.5, 23.35), (-31.2, 21.8), (-29.0, 20.6), (-28.75, 22.4)])
    m.mesh(place(slab(tip, 0.4, edge=0.1, steps=1), at=(0, 0, 39.9)), "trim", shade="point")


def eight(grow=0.0):
    """Outline of the plate that carries both lenses."""
    a, b = sg.Point(*VIEW).buffer(20.05, 30), sg.Point(*TAKE).buffer(23.85, 34)
    return hollows(a.union(b), 9.3).buffer(grow, 20)


def roof_line():
    """The casting around the lenses is cut off level at the top, where the settings are read."""
    top = 116.4
    return sg.Point(*VIEW).buffer(22.85, 40).union(sg.box(-8.4, top - 3, 8.4, top)).convex_hull.intersection(sg.box(-40, 90, 40, top))


def shroud(m):
    outline = eight(2.8).intersection(sg.box(-50, 0, 50, 95)).union(roof_line()).simplify(0.006)
    if m.hero:
        # Room for the windows in the roof
        outline = outline.difference(sg.box(-7.6, 115.3, 7.6, 120))
        # Two slots let the levers through
        x, y = TAKE
        slotted = outline.difference(move(sector(25.2, 32, 127.4, 204, 40).union(sector(25.2, 32, -4, 47, 30)), x, y))
        wall(m, outline, [(BOARD - 0.4, 0), (57.0, 0)], "lacquer", lid=False, smooth=40)
        wall(m, slotted, [(56.98, 0), (58.42, 0)], "lacquer", lid=False, smooth=40)
        m.mesh(place(flat(outline.difference(slotted.buffer(-0.02)), print=False), at=(0, 0, 57.0)), "matt")
        wall(m, outline, [(58.4, 0), *curl(59.3, 0.9, 0.0, 1)[:1], *curl(59.3, 0.9, 0.0, 3)[1:]], "lacquer", lid=False, smooth=40)
    else:
        wall(m, outline, [(BOARD - 0.4, 0), (59.3, 0.6)], "lacquer", lid=False)
    # Inside its rim a narrow step runs around the bright plate
    inner = eight(0.65).simplify(0.006)
    m.mesh(place(flat(rough(m, outline.buffer(-0.89 if m.hero else -0.3).difference(inner.buffer(-0.1))), print=False), at=(0, 0, 59.3)), "lacquer")
    wall(m, inner, [(59.25, 0), (59.8, 0), *curl(60.05, 0.22, 0.0, 2), (60.05, 0.75)], "lacquer", lid=False, smooth=40)
    # Hump that covers the synchroniser, on the side of the crank
    left = PchipInterpolator(np.arange(12), np.array([(-12.6, 75.7), (-15.6, 75.2), (-19.2, 74.1), (-23.0, 72.35), (-26.6, 69.9), (-29.6, 67.4), (-31.35, 64.3), (-32.2, 59.9), (-31.95, 56.0), (-31.0, 52.6), (-29.4, 49.9), (-26.9, 47.7)]))(np.linspace(0, 11, 54))
    ear = sg.Polygon([*left, (-15, 52), (-12, 66)]).buffer(0).difference(outline.buffer(-2.2))
    ear = max(getattr(ear, "geoms", [ear]), key=lambda g: g.area)
    wall(m, rounding(ear, 0.25).simplify(0.006), [(BOARD - 0.4, 0), (52.6, 0), *curl(54.3, 1.7, 0.0, 4)], "lacquer", smooth=40)


def display(m):
    """Speed and aperture are read from above, in small windows in the roof."""
    top = 116.46
    cap = roof_line().buffer(0.05).intersection(sg.box(-11, 114.9, 11, top))
    roof = face_on(cap, 50.6, 59.33)
    windows = [(-1.45, 6.45, 56.1, 58.95), (-5.6, -1.35, 51.4, 54.6)]
    if m.hero:
        slants = [e for e in roof.edges() if e.center().Z > 59.3 and 8.45 < abs(e.center().X) < 10.9 and e.center().Y > 115.0]
        roof = soft(roof, slants, 1.2)
        roof = soft(roof, [e for e in roof.edges() if e.center().Z > 59.3 and e.center().Y > top - 0.02], 0.12)
        for x0, x1, z0, z1 in windows:
            roof -= block(x0, x1, top - 0.8, top + 1, z0, z1)
    m.add(roof, "lacquer")
    if not m.hero:
        return
    for x0, x1, z0, z1 in windows:
        m.mesh(place(flat(sg.box(x0 - 0.05, -z1 - 0.05, x1 + 0.05, -z0 + 0.05), print=False), at=(0, top - 0.75, 0), axis="y"), "card")
    text = lambda t, h, w, x, z, zone, y=top, **style: m.mesh(label(engraved(t, h, w, **style), (x, y, z), "y"), zone, shade="point")
    text("8", 2.0, 0.3, 1.0, 57.5, "inkred", top - 0.72)
    text("5.6", 1.9, 0.28, -3.45, 53.0, "inkdark", top - 0.72, spacing=0.16)
    text("SEC", 1.7, 0.24, -4.6, 57.75, "inkred")
    text("f:", 2.0, 0.26, 0.55, 52.6, "ink")
    q = math.sqrt(0.5)
    m.mesh(place(slab(sg.box(-7.1, -0.09, 7.1, 0.09), 0.05, edge=0.01, steps=1), at=(0, top - 0.06, 59.27), matrix=np.array([[1.0, 0, 0], [0, q, q], [0, -q, q]])), "ink", shade="point")
    # Arrows down the slopes, and a dimple on each side
    for s, zone in ((-1, "inkred"), (1, "ink")):
        a, b = np.array([s * 8.95, 116.05, 57.7]), np.array([s * 12.8, 113.95, 57.9])
        matrix = along((0, 0, 0), np.cross([0, 0, 1], b - a) * -s, b - a)
        long = np.linalg.norm(b - a)
        arrow = shapely.ops.unary_union([sg.LineString(p).buffer(0.13, 2) for p in ([(0, 0), (long, 0)], [(long - 1.2, 0.75), (long, 0), (long - 1.2, -0.75)])])
        v, n, f = place(flat(arrow), at=a, matrix=matrix)
        out = np.array([s * 0.48, 0.877, 0])
        m.mesh((v + out * 0.12, np.tile(out, (len(v), 1)), f if (np.cross(v[f[0][1]] - v[f[0][0]], v[f[0][2]] - v[f[0][0]]) @ out) > 0 else f[:, ::-1]), zone, shade="point")
        m.turn([(1.05, 0.0), (0.8, 0.22), (0.4, 0.32), (0, 0.35)], "black", at=(s * 9.3, 115.85, 55.3), axis="y", bevel=0, smooth=80, segments=20)


def flash_switch(m):
    """Switch between bulb and flash, in a housing below the lens."""
    around_lens = sg.Point(*TAKE).buffer(26.2, 48)
    line = [(-0.35, 28), (-0.5, 23.6), (-0.2, 22.3), (0.55, 21.35), (1.6, 21.05), (5.4, 21.35), (9.6, 22.05), (13.7, 23.0), (18.0, 24.35), (19.2, 25.2), (19.85, 26.5), (20.05, 28.4), (20.0, 32), (14, 34), (4, 34)]
    housing = rounding(sg.Polygon(line).difference(around_lens), 0.5)
    slot = rounding(sg.Polygon([(6.55, 24.93), (6.46, 24.16), (7.13, 23.58), (8.68, 23.48), (10.99, 24.06), (11.36, 26.38), (7.7, 25.18)]).buffer(0.12), 0.35)
    if m.hero:
        # The slot has straight sides, so the face around it is made on its own
        wall(m, housing.difference(slot), [(BOARD - 0.4, 0), (52.1, 0), *curl(53.0, 0.85, 0.0, 3)], "lacquer", smooth=60, lid=False)
        lay(m, housing.buffer(-0.85, join_style=2).difference(slot), 53.0, "lacquer", 0.0)
        lay(m, slot.buffer(0.3), 52.0, "slide", 0.0)
    else:
        wall(m, housing, [(BOARD - 0.4, -0.15), (53.0, 0.85)], "lacquer")
    fair = sg.Polygon([(-19, 34), (-16.3, 29.3), (-15.3, 28.6), (-14.7, 27.5), (-12.8, 26.2), (-9.5, 24.7), (-5.9, 23.85), (-3.3, 23.5), (-1.2, 23.4), (0.5, 24), (0.5, 30)]).difference(around_lens)
    wall(m, fair, [(BOARD - 0.4, 0), (51.7, 0), (52.2, 0.25), (52.5, 0.7)], "lacquer", smooth=60)
    bolt = [(4.03, 24.19), (2.84, 22.74), (4.34, 23.18), (3.46, 21.77)]
    flash = sg.LineString(bolt).buffer(0.16, 3).union(sg.Polygon([(3.1, 21.3), (3.98, 21.95), (3.05, 22.28)]))
    oval = lambda x, y, a, b: shapely.affinity.scale(sg.Point(x, y).buffer(1, 14), a, b)
    bulb = oval(16.16, 27.47, 0.96, 1.35).difference(oval(16.16, 27.47, 0.54, 0.86)).union(sg.box(15.55, 25.78, 16.84, 26.42).buffer(0.05)).difference(sg.box(15.92, 26.12, 16.4, 26.4))
    lay(m, flash, 53.0, "inkcream")
    lay(m, bulb, 53.0, "inkcream")


# -- Lenses ----------------------------------------------------------------


def lenses(m):
    """One bright plate for both lenses, with the speeds around the lower one."""
    plate = eight().difference(sg.Point(*VIEW).buffer(18.4, 30)).difference(sg.Point(*TAKE).buffer(18.4, 30))
    m.mesh(place(slab(rough(m, plate.simplify(0.012), 0.35), 1.6, edge=0.3, steps=2), at=(0, 0, PLATE - 1.6)), "plate")
    vx, vy = VIEW
    x, y = TAKE
    at = (x, y, 0)
    m.turn([(23.3, PLATE - 0.03), (23.05, PLATE + 0.12), (17.5, PLATE + 0.12)], "ring", at=at, bevel=0, marks=0.12, smooth=10, segments=112)
    m.turn([(20.05, PLATE - 0.2), (20.0, PLATE + 0.45), (19.8, PLATE + 0.55), (18.2, PLATE + 0.55)], "satin", at=(vx, vy, 0), bevel=0, marks=0.5, smooth=20)
    z = PLATE + 0.12
    for r0, r1, a, b in ((20.35, 21.2, 154.65, 46.9), (20.4, 21.3, -76.5, -134)):
        m.mesh(place(flat(sector(r0, r1, a, b, 40)), at=(x, y, z + 0.03)), "inkdark", shade="point")
    ring = lambda shape, r, a, zone="inkdark": m.mesh(place(ring_text(shape, r, z, at_angle=a, outward=False), at=at), zone, shade="point")
    for k in range(16):
        text = str(k + 3)
        ring(engraved(text, 2.1, 0.38, spacing=0.1 if k > 6 else 0.17, width=0.72 if k > 6 else 0.78), 21.2, 41.6 - 7.487 * k, "inkred" if k == 0 else "inkdark")
    ring(fitted("CITIZEN-MVL", 2.05, 0.26, math.radians(61.2) * 21.2, 1.3), 21.2, 189.9)
    bayonet(m, VIEW, 64.6, 63.9)
    bayonet(m, TAKE, 64.4, 62.15)
    # Name rings, steep and black
    m.turn(coarse(m, [(15.1, 63.85), (14.85, 63.85), (14.8, 63.45), (14.2, 63.4), (12.3, 61.95), (11.95, 61.6)], (0, 3, 4)), "funnel", at=(vx, vy, 0), bevel=0, marks=0.2)
    m.turn(coarse(m, [(15.25, 62.1), (15.05, 62.1), (15.0, 61.75), (14.6, 61.7), (11.05, 58.3)], (0, 3, 4)), "funnel", at=at, bevel=0, marks=0.2)

    def name(text, height, a, b, r, z, tilt, zone, where, stroke=0.3, stretch=1.0):
        if not m.hero:
            return
        shape = fitted(text, height, stroke, math.radians(abs(a - b)) * r, stretch)
        shape = shapely.affinity.scale(shape, 1, math.cos(math.radians(tilt)), origin=(0, 0))  # the ring slopes
        m.mesh(place(ring_text(shape, r, z + 0.05, at_angle=(a + b) / 2, tilt=tilt), at=(*where, 0)), zone, shade="point")

    tilt = math.degrees(math.atan2(63.4 - 61.95, 14.2 - 12.3))
    upper = lambda text, a, b, zone, stretch=1.95: name(text, 1.1, a, b, 12.55, 61.95 + 0.25 * math.tan(math.radians(tilt)), tilt, zone, VIEW, 0.27, stretch)
    upper("VIEW", 102, 52.7, "inkmakerlens")
    upper("ROKKOR", 32.3, -42, "inkmakerlens")
    upper("1:3.2", -71.8, -122, "ink")
    upper("f=75mm", -158, -225.5, "ink")
    slope = math.degrees(math.atan2(61.7 - 58.3, 14.6 - 11.05))
    lower = lambda text, a, b, zone, stretch=1.4: name(text, 1.42, a, b, 11.85, 58.3 + 0.8 * math.tan(math.radians(slope)), slope, zone, TAKE, 0.35, stretch)
    lower("1:3.5", 132.7, 103.9, "ink")
    lower("f=75mm", 86.4, 36, "ink")
    lower("1073584", 18, -37, "inkmodellens")
    lower("MINOLTA", -56, -126, "inkmakerlens", 1.7)
    lower("ROKKOR", -153, -213, "inkmakerlens", 1.6)
    m.lens(Glass(at=(*VIEW, 61.95), radius=12.0, bulge=2.4, depth=16, iris=9.6, blades=36, coats=("#bcab9b", "#aaa6a0", "#baaf98"), strength=1.0), segments=56)
    m.lens(Glass(at=(*TAKE, 58.3), radius=11.1, bulge=2.2, depth=20, iris=8.4, blades=36, coats=("#a0968d", "#ddbb8f", "#3d2d20"), strength=0.9), segments=56)


def bayonet(m, where, z, foot):
    """Bay I: a rim that steps outward at three places, so a hood can be turned on. foot is where the name ring begins."""
    at = (*where, 0)
    a = np.radians(np.arange(0, 360, 3 if m.hero else 12))
    out = np.zeros(len(a))
    for middle in (91.5, -28.5, -148.5):
        d = np.abs((np.degrees(a) - middle + 180) % 360 - 180)
        q = np.clip((20.5 - d) / 4.5, 0, 1)
        out = np.maximum(out, q * q * (3 - 2 * q))
    line = lambda r: np.column_stack([(r + 1.1 * out) * np.cos(a), (r + 1.1 * out) * np.sin(a)])
    band = sg.Polygon(line(18.72), [line(16.78)])
    m.mesh(place(slab(band, 0.85, edge=0.2, steps=2), at=(*where, z - 0.85)), "rim")
    m.turn([(18.5, PLATE), (18.5, z - 0.8)], "bright", at=at, bevel=0, marks=0.7)
    # A slope with fine steps leads down to the name ring
    deep = z - 0.75 - foot
    steps = [(18.0, z - 0.6), (16.8, z - 0.75)]
    count = 4 if m.hero and deep > 0.2 else 0
    for k in range(count):
        q, p = k / count, (k + 1) / count
        steps += [(16.75 - 1.6 * q - 0.05, z - 0.75 - deep * (q + 0.2 / 4)), (16.75 - 1.6 * p + 0.12, z - 0.75 - deep * p)]
    m.turn([*steps, (15.05, foot - 0.05)], "slope", at=at, bevel=0, marks=0.7, segments=72)
    for angle in (126, 5, -115):
        q = math.radians(angle)
        m.turn([(0.62, 0), (0.62, 0.35), (0.4, 0.62), (0, 0.7)], "bright", at=(where[0] + 16.75 * math.cos(q), where[1] + 16.75 * math.sin(q), z - 0.75), bevel=0, smooth=60, segments=14, seen="hero", marks=0)


def levers(m):
    """Small milled heads: aperture on the left, shutter speed on the right, the cocking lever and the self timer."""

    def head(x, y, z, r, tall, count, zone="turned", floor=None, shape="flat", face=0.0):
        floor = z - tall if floor is None else floor
        low, high = [(r * 0.7, floor), (r * 0.7, z - tall), (r, z - tall + 0.1)], [(r - 0.18, z), (r - 0.55, z), (r - 0.62, z - 0.06), (0, z - 0.06)]
        milled(m, low, [low[-1], (r, z - 0.2), high[0]], high, zone, (count, r * 0.12, shape), at=(x, y, 0), segments=32, marks=0.6)

    ring = lambda x, y, z, r0, r1, zone: m.mesh(place(flat(disc2d(r1, inner=r0, segments=14)), at=(x, y, z)), zone, shade="point", seen="hero")
    # Aperture
    x, y, z = -18.1, 69.9, 64.0
    head(x, y, z, 2.65, 2.1, 28, shape="v")
    ring(x, y, z - 0.03, 1.72, 2.17, "inkred")
    m.turn([(0.55, 60), (0.55, 62.5)], "turned", at=(x, y, 0), bevel=0, segments=12)
    q = math.radians(135.5)
    tangent, radial = np.array([-math.sin(q), math.cos(q)]), np.array([math.cos(q), math.sin(q)])
    tongue = lambda r0, r1, half: sg.Polygon([tuple(np.array(TAKE) + radial * r + tangent * t) for r, t in ((r0, -half), (r1, -half), (r1, half), (r0, half))])
    m.mesh(place(slab(tongue(21.7, 27.2, 1.7), 0.5, edge=0.12), at=(0, 0, 61.4)), "trim", shade="point")
    m.mesh(place(slab(tongue(26.75, 27.25, 1.7), 4.2, edge=0.12), at=(0, 0, 57.6)), "trim", shade="point")
    # Shutter speed, with a pointer to the figures
    x, y, z = 19.75, 68.6, 64.0
    head(x, y, z, 2.8, 2.2, 28, shape="v")
    ring(x, y, z - 0.03, 1.62, 1.98, "inkdark")
    m.turn([(0.55, 60), (0.55, 62.5)], "turned", at=(x, y, 0), bevel=0, segments=12)
    q = math.radians(41.0)
    tangent, radial = np.array([-math.sin(q), math.cos(q)]), np.array([math.cos(q), math.sin(q)])
    m.mesh(place(slab(tongue(23.3, 27.4, 1.5), 0.5, edge=0.12), at=(0, 0, 61.35)), "trim", shade="point")
    m.mesh(place(slab(tongue(26.9, 27.45, 1.5), 4.1, edge=0.12), at=(0, 0, 57.6)), "trim", shade="point")
    pointer = sg.Polygon([tuple(np.array(TAKE) + radial * r + tangent * t) for r, t in ((22.35, 0.0), (24.2, -0.95), (25.2, -1.2), (25.2, 1.2), (24.2, 0.95))])
    m.mesh(place(slab(pointer, 0.3, edge=0.08, steps=1), at=(0, 0, 61.1)), "trim", shade="point")
    # Cocking lever, on a grey blade that comes out of the casting
    x, y, z = 28.1, 58.8, 55.7
    blade = sg.Polygon([(29.55, 58.3), (29.0, 60.0), (27.2, 60.2), (26.6, 58.6), (26.75, 53.9), (27.3, 53.3)])
    m.mesh(place(slab(rounding(blade, 0.3), 0.6, edge=0.12), at=(0, 0, 52.9)), "steel", shade="point")
    head(x, y, z, 1.55, 2.0, 14, floor=53.3)
    m.turn([(0.95, z - 0.1), (0.95, z + 0.05), (0.72, z + 0.2), (0, z + 0.27)], "red", at=(x, y, 0), bevel=0, smooth=60, segments=20, seen="hero")
    # Flash and self timer
    x, y, z = 12.42, 25.88, 56.5
    head(x, y, z, 1.55, 1.9, 12, floor=52, shape="round")
    m.turn([(0.95, z - 0.1), (0.95, z + 0.03), (0.7, z + 0.2), (0, z + 0.26)], "red", at=(x, y, 0), bevel=0, smooth=60, segments=20, seen="hero")


def connections(m):
    """Flash socket at the lower right, thread for the cable release at the lower left."""
    at = (28.7, 34.5, 0)
    spin(m, [(4.45, BOARD - 0.2), (4.45, BOARD + 0.35), (4.1, BOARD + 0.55), (4.1, 55.8), (3.9, 56.2), (3.62, 56.2), (3.54, 56.0), (3.54, 52.2)], "bright", at=at, marks=0.3, segments=52)
    m.turn([(3.57, 53.0), (1.5, 53.0)], "dark", at=at, bevel=0, segments=36)
    spin(m, [(1.53, 52.8), (1.53, 54.9), (1.45, 55.0), (1.25, 55.0), (1.2, 54.9), (1.2, 54.4)], "satin", at=at, ease=0.05, marks=0.4, segments=28)
    m.turn([(1.21, 54.7), (0.85, 54.7)], "hole", at=at, bevel=0, segments=24, seen="hero")
    m.turn([(0.9, 54.6), (0.9, 54.85), (0.4, 54.85)], "plate", at=at, bevel=0, segments=20, seen="hero")
    m.turn([(0.46, 54.88), (0, 54.88)], "void", at=at, bevel=0, segments=14, seen="hero")
    at = (-28.9, 34.6, 0)
    milled(m, [(6.05, BOARD - 0.2), (6.05, BOARD + 0.2), (5.65, BOARD + 0.4), (5.65, 53.2), (5.95, 53.35)], [(5.95, 53.35), (5.95, 54.75), (5.05, 55.4)], [(5.05, 55.4), (4.42, 55.42), (4.38, 55.2)], "bright", (84, 0.36, "v"), at=at, segments=56, marks=0.3)
    spin(m, [(4.38, 55.0), (4.3, 55.62), (4.1, 55.75), (2.6, 55.75)], "turned", at=at, marks=0.7, ease=0.06, segments=48)
    spin(m, [(2.85, 55.6), (2.58, 56.0), (2.58, 58.9), (2.35, 59.25), (1.95, 59.3), (1.5, 58.9), (1.5, 57.0)], "bright", at=at, marks=0.3, segments=40)
    m.turn([(1.51, 57.4), (0, 57.4)], "void", at=at, bevel=0, segments=20)
    for k in range(3):
        m.turn([(1.52, 58.8 - k * 0.5), (1.22, 58.55 - k * 0.5), (1.52, 58.3 - k * 0.5)], "steel", at=at, bevel=0, seen="hero", marks=0, segments=18)
    lay(m, sg.Point(-32.25, 34.65).buffer(0.42, 6), 55.75, "inkred", 0.03)
    lay(m, sg.Point(-27.5, 30.3).buffer(0.42, 6), 55.75, "void", 0.03)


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
            beside(m, screw(1.45, height=0.12, turn=turn, width=0.17), s, face - 0.02, "steel", at=(z, y), shade="point")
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
    m.mesh(place(slab(shape, thick, edge=edge, steps=2), at=corner, matrix=np.column_stack([d, out, np.cross(d, out)])), zone)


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
