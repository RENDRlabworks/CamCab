"""
Yashica Mat-124 G (1970 to 1986), black, with the hood closed.

Measured from seven studio photos of one copy whose cameras were solved together, so nearly every
point here is known from two sides: shop-2-1 and 2-2 (front), 2-3 and 2-4 (back), 2-5 (hood),
2-6 (base) and 2-7 (lenses). The two lens axes are 42.4 mm apart.
"""

import kit
from kit import *
from kit import _divide, _soften
from parts import *

# Names of the maker and of the model live in zones of their own, so the app can hide them:
# "inkmaker*" and "markmaker*" say who made it, "inkmodel*" and "markmodel*" which model it is.
ZONES = {
    "black": "satin-black~0.92#130b13",
    "gloss": "enamel-new",
    "case": "matte-black~0.52#0b0b0f",
    "crinkle": "plastic*1.8~0.54#0d0b10",
    "hide": "pebbled@0.75*1.1#423f44",
    "skin": "pebbled@0.88*0.8#2d2b30",
    "barrel": "satin-black#16161b",
    "knob": "plastic-smooth~0.45#0d0b10",
    "matte": "matte-black",
    "void": "void",
    "bright": "chrome-bright#b7b9c1",
    "turned": "chrome-turned",
    "name": "lens-black#23222a",
    "line": "enamel-white",
    "frostedlight": "frosted#c3c4c6",
    "frosteddark": "frosted#5d5a59",
    "ring": "chrome-bright#d1d1da",
    "steelbrown": "steel#7a6a5c",
    "clearedge": "enamel-white#b9b8bd",
    "clearpane": "enamel-white#76747d",
    "blush": "ink-red#9c757e",
    "socket": "nickel#9c9894",
    "scale": "dial-white#c9b78f",
    "scaledark": "dial-white#5a585c",
    "needle": "dial-white#b9c23a",
    "sticker": "ink-yellow#d9d08c",
    "stickerink": "ink-black#4a452c",
    "ink": "ink-white",
    "inkred": "ink-red",
    "inkyellow": "ink-yellow#ffb21a",
    "markmaker": "aluminium#e9e6df",
    "markmakergold": "brass#dcc79b",
    "markmodel": "aluminium#e9e6df",
    "markmodelgold": "brass#e2b657",
    "inkmodel": "ink-white",
    "markgrip": "satin-black#16161b",  # ribs on the lid, too low to throw a shadow
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
}

FACTORY = "black"
ROLES = {
    "metal": ["black", "gloss", "case", "markgrip"],
    "base": [],
    "ink": ["ink", "inkmodel", "markmaker", "markmakergold", "markmodel", "markmodelgold"],
    "skin": ["skin", "hide"],
    "barrel": ["barrel"],
    "barrel-ink": ["inkmakerlens", "inkmodellens"],
}
# These sit on leather or on parts that stay black, so they keep their colour in every finish
FIXED = {z: ZONES[z] for z in ("markmaker", "markmakergold", "markmodel", "markmodelgold", "inkmakerlens", "inkmodellens")}
FINISHES = {name: FIXED for name in ("chrome", "two-tone", "tan", "oxblood", "forest", "navy")}

SIDE = 38.3  # leather of the sides, measured from the middle
FRONT, BACK = 36.2, -34.8
DECK = 121.55  # upper edge of the sides
TAKE, VIEW = (0.0, 52.1), (0.0, 94.5)
BOARD = 52.5  # leather of the lens board
FACE = 62.55  # front of the lens housing
AXLE = -1.95  # tripod thread and film plate lock

WHEEL = (20.76, 71.97)
DIAL = (72.92, 17.5)  # axis of the focusing knob, height and depth


def build(m):
    shell(m)
    deck(m)
    hood(m)
    meter(m)
    name_plate(m)
    lens_board(m)
    housing(m)
    wheels(m)
    levers(m)
    lenses(m)
    crank_side(m)
    focus_side(m)
    underneath(m)


# -- Shapes ----------------------------------------------------------------


def bead(z, r, steps=4):
    """Layers for pressed() that round an edge with radius r and end at height z."""
    return [(z - r + r * math.sin(a), r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, (steps if not kit._shelf else 1) + 1)]


def pressed(shape, layers, *, cap=True, smooth=45):
    """
    A flat outline given height along +Z. layers are (height, how far inside the outline) from
    the foot up, and the last one is closed with a flat face.
    """
    shape = shape.simplify(0.1 if kit._shelf else 0.008)
    out = []
    unit = lambda e: e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
    for poly in getattr(shape, "geoms", [shape]):
        if poly.is_empty or poly.area < 1e-6:
            continue
        ends = []
        for ring, hole in [(poly.exterior, False), *((i, True) for i in poly.interiors)]:
            p = np.array(sg.polygon.orient(sg.Polygon(ring)).exterior.coords)[:-1]
            p = p[::-1] if hole else p
            nb, na = (np.column_stack([u[:, 1], -u[:, 0]]) for u in (unit(p - np.roll(p, 1, 0)), unit(np.roll(p, -1, 0) - p)))
            mid = nb + na
            mid /= np.maximum((mid * mid).sum(1, keepdims=True) / 2, 0.35)
            loops = [np.column_stack([p - mid * i, np.full(len(p), z)]) for z, i in layers]
            quads = np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])])
            normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
            size = np.linalg.norm(normal, axis=1)
            good = size > 1e-10
            out.append(_soften(quads[good], normal[good] / size[good][:, None], smooth))
            ends.append(loops[-1][:, :2])
        if cap:
            v, n, f = even(sg.Polygon(ends[0], ends[1:]))
            out.append((v + [0, 0, layers[-1][0]], n, f))
    return merge(out)


def even(shape):
    """Triangles of a flat shape without long slivers, which would flicker along curved letters and rings."""
    shape = shape if shape.is_valid else shape.buffer(0)
    corners = np.array([sg.polygon.orient(t).exterior.coords[:3] for t in shapely.constrained_delaunay_triangles(shape).geoms])[..., :2]
    points, index = np.unique(corners.reshape(-1, 2).round(6), axis=0, return_inverse=True)
    return np.column_stack([points, np.zeros(len(points))]), np.tile([0.0, 0, 1], (len(points), 1)), index.reshape(-1, 3)


def strip(path, half, radius=0.3, depth=1.0, steps=6):
    """
    Sheet bent along a line in (z, y), as wide as the camera: x runs from -half to half. Its long
    edges are rounded and then go down by depth. Walk along the line with the outside on the left.
    radius and depth may change along the way.
    """
    p = np.array(path, float)
    n = len(p)
    radius, depth = (np.broadcast_to(np.asarray(q, float), n) for q in (radius, depth))
    step = np.diff(p, axis=0)
    step /= np.linalg.norm(step, axis=1, keepdims=True)
    way = np.vstack([step[:1], step[:-1] + step[1:], step[-1:]])
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    out = np.column_stack([-way[:, 1], way[:, 0]])
    rows = []
    angles = np.linspace(0, math.pi / 2, (steps if not kit._shelf else 2) + 1)
    for side in (-1, 1):
        half_rows = [(half - radius + radius * math.sin(a), radius * (1 - math.cos(a))) for a in angles] + [(np.full(n, half), np.maximum(depth, radius))]
        for x, down in half_rows[::side]:
            q = p - out * down[:, None]
            rows.append(np.column_stack([side * x, q[:, 1], q[:, 0]]))
    grid = np.array(rows)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], 40)


def arc(z, y, r, start, end, steps=12):
    """Points on a circle in (z, y), in degrees."""
    return [(z + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a))) for a in np.linspace(start, end, (steps if not kit._shelf else 4) + 1)]


def bowed(half, bottom, rise, top, drop, corner, inset=0.0):
    """
    Straight sides, with a top and a bottom that bow outward. bottom and top are the heights at
    the sides, rise and drop how far the middle goes beyond them (negative bows inward).
    """

    def bow(y, by, sign):
        if abs(by) < 0.01:
            return [(-half, y), (half, y)]
        sign, by = sign * math.copysign(1, by), abs(by)
        r = (half**2 + by**2) / (2 * by)
        a = math.asin(half / r)
        return [(r * math.sin(t), y + sign * r * (math.cos(t) - math.cos(a))) for t in np.linspace(-a, a, 25)]

    shape = sg.Polygon([*bow(top, drop, 1)[::-1], *bow(bottom, rise, -1)]).buffer(0)
    return shape.buffer(-corner - inset, 8).buffer(corner, 8)


def curve(points, steps=5):
    """A smooth line through some points."""
    out, p = [], [points[0], *points, points[-1]]
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3) for k in (0, 1)))
    return [*out, points[-1]]


def sector(radius, start, end, inner=0.0, steps=10):
    """Part of a disc or ring, in degrees."""
    a = np.radians(np.linspace(start, end, steps + 1))
    outer = [(radius * math.cos(t), radius * math.sin(t)) for t in a]
    return sg.Polygon([*outer, *([(inner * math.cos(t), inner * math.sin(t)) for t in a[::-1]] if inner else [(0, 0)])])


def knurl(m, profile, zone, teeth, segments=None, **options):
    """
    A turned part with teeth in one band only, cut straight through like a cog. The profile has
    to touch the largest radius at both ends of the band.
    """
    count, depth, z0, z1, kind = teeth
    if not m.hero:
        return m.turn(profile, zone, segments=segments, **options)
    r = max(q[0] for q in profile)
    first = next(i for i, q in enumerate(profile) if q[0] == r)
    last = max(i for i, q in enumerate(profile) if q[0] == r)
    below, above = [*profile[:first], (r - depth * 0.6, z0)], [(r - depth, z1), *profile[last + 1 :]]
    for part in (below, above):
        if len(part) > 1:
            m.turn(part, zone, segments=segments, **options)
    band = cog(count, r, depth, kind).difference(sg.Point(0, 0).buffer(r - depth * 1.3, 8))
    teeth = pressed(band, [(z0, 0), (z1 - 0.08, 0), (z1, 0.08)], smooth=50 if kind == "round" else 30)
    m.mesh(place(teeth, at=options["at"], axis=options.get("axis", "z")), zone, shade="point" if r < 3 else "atlas")


def move(shape, x, y, turn=0.0):
    return shapely.affinity.translate(shapely.affinity.rotate(shape, turn, origin=(0, 0)), x, y)


def beside(m, mesh, s, x, zone, **options):
    """
    Puts a mesh drawn in (z, y) with its front toward +Z on one of the sides, x away from the
    middle. s is -1 for the crank and 1 for the focusing knob. There it comes out mirrored.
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


def bent(mesh, line, reach=2.8):
    """Bends a flat part whose length runs along x: line gives (x, height) points."""
    v, n, f = mesh
    if kit._shelf:
        reach *= 3
    vn, f = _divide(np.hstack([v, n * 1e-3]), f, reach)
    v, n = vn[:, :3], vn[:, 3:]
    xs, zs = np.array(line, float).T
    dense = np.linspace(xs[0], xs[-1], 200)
    rise = np.interp(dense, xs, zs)
    rise = np.convolve(np.pad(rise, 12, mode="edge"), np.hanning(25) / np.hanning(25).sum(), "valid")
    slope = np.gradient(rise, dense)
    v = v + np.column_stack([np.zeros((len(v), 2)), np.interp(v[:, 0], dense, rise)])
    n = np.column_stack([n[:, 0] - np.interp(v[:, 0], dense, slope) * n[:, 2], n[:, 1], n[:, 2]])
    return v, n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), f


def fitted(items, height, font, **style):
    """Characters stretched to fill the given (from, to) along a line, standing on y = 0."""
    out = []
    for text, x0, x1 in items:
        g = lettering(text, height, font, **style)
        a, b, c, _ = g.bounds
        g = shapely.affinity.scale(g, (x1 - x0) / (c - a), 1, origin=(a, 0))
        out.append(shapely.affinity.translate(g, x0 - a, height / 2))
    return shapely.ops.unary_union(out)


# -- Body ------------------------------------------------------------------


def shell(m):
    path = [(34.7, 6.3), (10, 6.3), (-10, 6.3), *arc(-22.3, 18.8, 12.5, 270, 180, 16), (-34.8, 45), (-34.8, 75), (-34.8, 100), (-34.8, 108), (-34.8, 112), (-34.8, 114.8), (-34.95, 116.4), (-34.95, 117.6), (-34.6, 118.8), (-33.75, 119.8), (-32.65, 120.45), (-31.75, 120.8), (-31.35, 120.75), (-31.2, 120.2)]
    core = sg.Polygon([(33.9, 6.9), (-22.3, 6.9), *arc(-22.3, 18.8, 11.9, 270, 180), (-34.0, 116), (-30.2, 120.6), (33.9, 120.6)])
    m.add(sheet(core, -1, 34.4, -34.4), "matte")
    m.add(sheet(sg.Polygon([*path[-9:], (-31.2, 114.8)]).buffer(-0.3), -1, 35.6, -35.6), "black")
    # Front plate with crinkle paint, its bare edge shows at the sides
    plate = block(-38.25, 38.25, 7.0, DECK, 35.25, 36.1)
    m.add(soft(plate, [e for e in plate.edges() if e.center().Z > 36.09], 0.25), "black")
    m.add(block(-38.1, 38.1, 7.05, 14.3, 33.7, 35.6), "black")
    m.mesh(place(pressed(sg.box(-37.9, 7.35, 37.9, 121.3), [(0, 0), (0.12, 0), (0.17, 0.05)]), at=(0, 0, 36.05)), "crinkle")
    # The back opens together with the floor: one plate bent around the lower edge and rolled at the top
    y = np.array([q[1] for q in path])
    top = np.arange(len(path)) > len(path) - 13
    radius = np.where(top, np.interp(y, [108, 118], [4.2, 0.9]), 4.2)
    depth = np.where(top, np.interp(y, [112, 118], [8.0, 2.4]), 8.0)
    radius[-3:], depth[-3:] = 0.7, 1.0
    m.mesh(strip(path, 37.15, radius, depth), "black")
    back = [(-22.0, 6.12), *arc(-22.3, 18.8, 12.68, 270, 180, 16), (-34.98, 45), (-34.98, 75), (-34.98, 100), (-34.98, 114.1)]
    m.mesh(strip(back, 34.1, 0.15, 0.4, 2), "skin")
    m.add(block(-34.0, 34.0, 114.0, 114.25, -34.95, -34.5), "void", seen="hero")
    # Sides. The leather leaves room for the parts that lie level with it
    whole = sg.box(-28.0, 14.7, 60, 160).buffer(-3.2, 10).buffer(3.2, 10).intersection(sg.box(-50, 0, 35.2, DECK - 0.1))
    for s, gap in ((-1, sg.Point(26.8, 106.8).buffer(4.2, 16)), (1, scale_plate().buffer(0.12))):
        beside(m, pressed(whole.difference(gap), [(0, 0), *bead(1.75, 0.3, 2)]), s, 36.38, "black")
        beside(m, pressed(whole.buffer(-0.42, 6).difference(gap.buffer(0.05)), [(0, 0), *bead(0.42, 0.18, 2)]), s, SIDE - 0.42, "skin")


def deck(m):
    """The frame on top of the body in which the hood stands."""
    foot, top = 38.35, 36.35
    m.add(hull([(s * foot, y, z) for s in (-1, 1) for y in (119.5, DECK) for z in (-28.9, 36.1)] + [(s * top, 124.45, z) for s in (-1, 1) for z in (-29.4, 36.1)]), "black")
    # The gutter between the hood and the rolled edge of the back
    gutter = [(-31.3, 120.3), (-31.0, 120.75), (-30.3, 121.2), (-29.65, 122.0), (-29.35, 123.0), (-29.5, 123.9), (-30.0, 124.5), (-30.9, 124.75)]
    m.mesh(strip(curve(gutter, 2), 36.2, 0.2, 0.5, 2), "gloss")
    m.add(sheet(sg.Polygon([*gutter, (-28.0, 124.7), (-28.0, 120.3)]).buffer(-0.12), -1, 36.15, -36.15), "gloss")
    m.add(block(-35.0, 35.0, 124.0, 124.95, -30.9, 36.0), "hide")
    for s in (-1, 1):
        rim = block(*sorted((s * 34.95, s * 36.2)), 124.2, 125.95, -28.9, 36.0)
        m.add(soft(rim, edges_at(rim, 125.95), 0.25), "black")
        # Felt between the rim and the wall of the hood
        m.add(block(*sorted((s * 32.9, s * 34.9)), 124.5, 125.55, -28.6, 36.0), "matte")
        for z in (-14.6, 25.6):
            m.turn([(1.5, 0), (1.3, 0.35), (0, 0.55)], "black", at=(s * 33.75, 125.5, z), axis="y", bevel=0.1, segments=20, seen="hero")


# -- Hood ------------------------------------------------------------------


def hood(m):
    wall = block(-32.8, 32.8, 124.8, 134.2, -30.5, 34.6)
    m.add(soft(wall, [e for e in wall.edges() if abs(e.center().Y - 129.5) < 0.1 and e.center().Z < 0], 0.6), "hide")
    m.add(block(-33.3, 33.3, 124.8, 125.35, -30.95, 34.6), "hide")
    if m.hero:
        # Seams at the corners, and the strip that slides in the back wall
        for s in (-1, 1):
            m.add(block(*sorted((s * 32.0, s * 32.14)), 125.4, 134, -30.54, -30.4), "void", shade="point")
        m.add(block(-15.85, 17.3, 130.6, 133.4, -30.54, -30.3), "void", shade="point")
        strip_ = block(-12.2, 17.15, 130.55, 132.75, -31.0, -30.3)
        m.add(soft(strip_, [e for e in strip_.edges() if e.center().Z < -30.9], 0.15), "hide")
    # The lid: its edge is one wide rounding, then the metal slopes down to the leather
    m.add(block(-33.2, 33.2, 133.45, 145.0, -32.0, 34.2), "void")
    low, top, r = 133.35, 146.75, 2.7
    rim = lambda i, y: (frame(34.15 - i, -33.0 + i, 35.1 - i, max(2.6 - i, 0.7), 1.15), y)
    rings = [rim(0, low), rim(0, top - r), *(rim(r * (1 - math.cos(a)), top - r + r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7 if m.hero else 3)[1:])]
    rings += [(frame(30.55, -28.9, 32.5, 0.75, 0.2), top), (frame(28.55, -26.2, 30.0, 0.9), 146.25), (frame(28.5, -26.15, 29.95, 0.9), 146.0)]
    m.mesh(loft(rings), "black")
    m.mesh(_upward(sg.Polygon(frame(28.52, -26.17, 29.97, 0.9)), 146.13), "skin")
    # Raised frame with the emblem in the middle
    m.mesh(loft([(frame(23.5, -21.5, 25.6, 3.7), 146.0), (frame(23.4, -21.4, 25.5, 3.6), 146.4), (frame(22.75, -20.6, 24.75, 3.0), 147.5), (frame(22.45, -20.3, 24.45, 2.7), 147.72), (frame(20.0, -18.1, 21.65, 0.9), 147.78), (frame(19.9, -18.0, 21.55, 0.9), 147.3)]), "black")
    m.mesh(_upward(sg.Polygon(frame(19.93, -18.03, 21.58, 0.9)), 147.5), "skin")
    letter = sg.Polygon([(-3.5, 3.45), (-1.75, 3.45), (0.38, 0.1), (2.55, 3.45), (3.5, 3.45), (0.85, -0.7), (0.85, -3.6), (-0.75, -3.6), (-0.75, -0.7)])
    emblem = disc(5.75, inner=4.95).union(letter.intersection(disc(5.2)))
    up = lambda mesh, zone, y: m.mesh(place(mesh, at=(0, y, 0), matrix=[[1, 0, 0], [0, 0, 1], [0, -1, 0]]), zone, shade="point")
    up(raised(move(emblem, 0, -2.43), 0.42), "markmakergold", 147.48)
    up(flat(disc(5.0, at=(0, -2.43)), print=False), "matte", 147.56)
    # Grips for the thumb and the serial number
    if m.hero:
        for x in (-19.8, 19.8):
            for h in (136.95, 140.95):
                m.mesh(place(pressed(slot2d(15.4, 2.1), [(-0.05, 0), (0.02, 0.2), (0.12, 0.42), (0.22, 0.66), (0.28, 0.9)], smooth=60), at=(x, h, -33.0), axis="-z"), "markgrip", shade="point")
    m.mesh(label(lettering("164208", 2.05, "BarlowSemiCondensed-Medium", spacing=0.34, stretch=0.88), (0.1, 138.6, -33.0), "-z"), "inkmodel", shade="point")


# -- Light meter -----------------------------------------------------------


def step2d(half, low, middle, top, corner):
    """Outline of one step of the meter housing: only its foot is curved, by true arcs."""
    a, b = (-half, low), (half, low)
    face = make_face([Line(a, (-half, top)), Line((-half, top), (half, top)), Line((half, top), b), ThreePointArc(b, (0, middle), a)] if abs(middle - low) > 0.01 else [Line(a, (-half, top)), Line((-half, top), (half, top)), Line((half, top), b), Line(b, a)])
    return fillet([v for v in face.vertices() if v.Y < low + 0.1], corner)


def meter(m):
    """The housing of the light meter in front of the hood, with its three steps."""
    top = 145.0
    tier = lambda half, low, middle, corner, z0, z1: extrude(Pos(0, 0, z0) * step2d(half, low, middle, 143.2, corner), amount=z1 - z0)
    main = tier(36.95, 116.0, 119.7, 2.6, 30, 49.0)
    # Seen from the side the back is cut away where the lid comes down
    side = sg.Polygon([(37.2, 110), (60, 110), (60, 150), (40.0, 150), *curve([(40.0, 143.4), (39.8, 142.9), (39.1, 140.7), (38.6, 138.0), (37.7, 136.0), (37.2, 134.2)], 4)])
    main &= sheet(side, -1, 60, -60)
    main += tier(34.75, 121.0, 121.3, 2.4, 45, 51.5) + tier(32.45, 125.2, 123.3, 2.4, 45, 54.25)
    for z, r in ((54.25, 0.75), (51.5, 0.85), (49.0, 0.6)):
        main = soft(main, [e for e in main.edges() if abs(e.bounding_box().min.Z - z) < 0.02 and abs(e.bounding_box().max.Z - z) < 0.02], r)
    slot = block(-40, -34.6, 126.3, 136.05, 41.0, 43.9)
    m.add(main - slot, "black")
    # Between the corners the back reaches further, down to a strip of black felt in front of the lid
    m.add(block(-34.2, 34.2, 126.0, 142.4, 37.0, 41.0), "black")
    m.add(block(-34.0, 34.0, 126.0, 143.9, 35.2, 38.6), "matte")
    # The top spans all three steps, which run out into it
    corner = curve([(36.97, 47.6), (36.75, 49.2), (35.9, 50.9), (34.5, 52.4), (32.9, 53.6), (30.8, 54.25)], 4)
    rear = curve([(33.4, 36.9), (35.2, 37.4), (36.5, 38.7), (36.97, 40.6)], 4)
    half = [*rear, *corner]
    roof = sg.Polygon([*half, *[(-x, z) for x, z in half[::-1]]])
    turned = lambda shape: shapely.affinity.scale(shape, 1, -1, origin=(0, 0))
    up = lambda mesh, zone, y, **o: m.mesh(place(mesh, at=(0, y, 0), matrix=[[1, 0, 0], [0, 0, 1], [0, -1, 0]]), zone, **o)
    needles, film = sg.box(-8.9, 46.5, 9.35, 51.05), sg.box(-26.05, 45.85, -19.9, 49.85)
    round_ = 2.5
    up(pressed(turned(roof), [(140.4, 1.9), (141.6, 0.8), (142.3, 0.15), *bead(top, round_, 8)], cap=False), "black", 0)
    up(flat(turned(roof.buffer(0.02 - round_).difference(needles).difference(film)), print=False), "black", top)
    for hole in (needles, film):
        up(pressed(turned(hole.buffer(0.25, join_style=2).difference(hole)), [(143.8, 0), (top, 0)]), "black", 0, shade="point")

    # Both windows have clear covers that bulge a little. Everything below is seen on them
    def cover(shape, hole, rise, lift, zone, print=True):
        x0, z0, x1, z1 = hole.bounds
        v, n, f = flat(shape.intersection(hole.buffer(-0.02)), print=print)
        if not kit._shelf:
            v, f = _divide(v, f, 1.2)
        t = (v[:, 0] * 2 - x0 - x1) / (x1 - x0)
        height = top + 0.03 + rise * (1 - t * t) + lift
        slope = -4 * rise * t / (x1 - x0)
        long = np.hypot(1, slope)
        out = np.column_stack([v[:, 0], height, v[:, 1]])
        normal = np.column_stack([-slope / long, 1 / long, np.zeros(len(v))])
        m.mesh((out, normal, np.asarray(f)[:, ::-1]), zone, shade="point")

    cover(needles, needles, 0.7, 0, "scaledark", False)
    cover(film, film, 0.4, 0, "scaledark", False)
    if not m.hero:
        return
    see = lambda shape, zone, lift=0.03: cover(shape, needles, 0.7, lift, zone)
    see(sg.box(-8.9, 46.5, 9.35, 46.85), "scale")
    see(sg.Polygon([(2.9, 51.05), (-8.9, 51.05), (-8.9, 49.0), (-5.4, 48.7), (-3.0, 48.6), (0.4, 49.2), (2.4, 50.2)]), "scale")
    see(sg.Polygon([(-5.2, 46.85), (-8.9, 46.85), (-8.9, 49.0), (-5.4, 48.7)]), "clearpane")
    see(sg.Polygon([(-5.3, 46.5), (-3.9, 46.5), (-4.6, 49.0), (-5.2, 49.0)]), "needle", 0.07)
    see(disc(1.0, at=(-5.0, 49.85), inner=0.76, segments=10), "needle", 0.07)
    see(sg.Polygon([(-0.3, 47.5), (-0.14, 47.5), (1.15, 50.7), (0.99, 50.7)]), "inkred", 0.07)
    look = lambda shape, zone, lift=0.03: cover(shape, film, 0.4, lift, zone)
    look(sg.box(-26.05, 46.2, -23.6, 49.85), "scale")
    look(sg.box(-24.05, 45.85, -23.4, 47.2), "inkred", 0.06)
    look(move(shapely.affinity.scale(engraved("10", 2.0, 0.2, spacing=0.2), -1, 1, origin=(0, 0)), -25.3, 48.3), "stickerink", 0.05)
    asa = shapely.affinity.translate(fitted([("A", 0, 1.5), ("S", 1.56, 2.78), ("A", 2.84, 4.3)], 2.05, "Arimo", wght=640), -2.15, -1.02)
    m.mesh(label(asa, (-22.87, top, 43.3), "y"), "ink", shade="point")
    knurl(m, [(10.9, -0.75), (11.6, -0.65), (11.6, 0.65), (10.9, 0.75), (6, 0.75)], "line", (77, 0.3, -0.65, 0.65, "v"), at=(-25.95, 131.2, 41.95), axis="z", bevel=0.05, segments=60)
    # The gold sticker of the Japanese export inspection
    oval = shapely.affinity.scale(sg.Point(0, 0).buffer(1, 32), 10.05, 4.3)
    m.mesh(label(oval, (22.9, top, 46.3), "y", turn=-1.5), "sticker", shade="point")
    put = lambda shape, rise: m.mesh(label(shapely.affinity.translate(shape, 0, rise), (22.9, top + 0.02, 46.3), "y", turn=-1.5), "stickerink", shade="point")
    put(lettering("PASSED", 1.95, "Archivo", wght=640, wdth=112, spacing=0.12), 0.05)
    put(engraved("JCII 32", 1.25, 0.13), 2.05)
    put(engraved("JMDC", 1.25, 0.13, spacing=0.4), -2.1)
    put(sg.box(-7.3, -0.05, 7.3, 0.05), -1.3)
    wave = shapely.affinity.scale(sg.Point(0, 0).buffer(1, 40), 9.2, 3.65).exterior
    put(shapely.ops.unary_union([sg.Point(wave.interpolate(t, normalized=True)).buffer(0.36, 4).exterior.buffer(0.045, 1) for t in np.linspace(0, 1, 34, endpoint=False)]).intersection(shapely.affinity.scale(sg.Point(0, 0).buffer(1, 40), 9.45, 3.9)), 0)


def _upward(shape, y):
    """A flat shape drawn in (x, z) that faces up at height y."""
    v, n, f = flat(shapely.affinity.scale(shape, 1, -1, origin=(0, 0)), print=False)
    return place((v, n, f), at=(0, y, 0), matrix=[[1, 0, 0], [0, 0, 1], [0, -1, 0]])


def name_plate(m):
    z = 54.25
    outer = bowed(30.35, 127.35, 1.65, 142.05, 0, 2.5)
    cell = (22.64, 134.49)
    hole = sg.Point(*cell).buffer(6.4, 32)
    m.mesh(place(pressed(outer.buffer(0.55, 8).difference(outer.buffer(0.1, 8)), [(0, 0), (0.05, 0)]), at=(0, 0, z - 0.02)), "void", shade="point")
    line = outer.difference(outer.buffer(-0.62, 8)).difference(hole)
    m.mesh(place(pressed(line, [(-0.2, 0), (0.45, 0)]), at=(0, 0, z)), "line", shade="point")
    m.mesh(place(flat(outer.buffer(-0.3, 8).difference(hole), print=False), at=(0, 0, z + 0.22)), "skin")
    # Raised letters
    letters = lambda shape, zone: m.mesh(place(raised(shape, 0.42), at=(0, 0, z + 0.15)), zone, shade="point")
    letters(shapely.affinity.translate(shapely.affinity.scale(yashica(), 1.007, 1.007, origin=(0, 0)), 0, 133.32), "markmaker")
    model = fitted([("M", -17.72, -14.85), ("a", -14.2, -11.95), ("t", -11.6, -10.4), ("-", -8.95, -7.6), ("1", -6.85, -5.75), ("2", -4.85, -2.95), ("4", -2.45, -0.1)], 3.05, "Arimo", wght=470)
    letters(shapely.affinity.translate(model, 0, 128.14), "markmodel")
    g = sg.Polygon([(0, 3.7), (5.15, 3.7), (5.15, 2.95), (1.08, 2.95), (1.08, 0.86), (4.1, 0.86), (4.1, 1.56), (2.55, 1.56), (2.55, 2.26), (5.15, 2.26), (5.15, 0), (0, 0)])
    letters(shapely.affinity.translate(g, 2.18, 127.94), "markmodelgold")
    # Window of the light meter: a black tube with a shallow funnel
    x, y = cell
    m.turn([(6.42, 0), (6.42, 3.1), (6.3, 3.25), (6.1, 3.3)], "gloss", at=(x, y, z + 0.2), bevel=0.08)
    m.turn([(6.3, 3.24), (6.28, 3.38), (5.72, 3.38), (5.7, 3.25)], "line", at=(x, y, z + 0.2), bevel=0.04, marks=0)
    m.turn([(5.75, 3.3), (5.5, 3.1), (3.15, 1.75), (3.0, 1.55), (2.95, 0.9)], "gloss", at=(x, y, z + 0.2), bevel=0.1, marks=0.15)
    m.turn([(2.97, 1.0), (2.4, 0.95), (2.38, 1.3)], "matte", at=(x, y, z + 0.2), bevel=0)
    m.turn([(2.45, 1.1), (2.35, 1.4), (1.6, 1.62), (0, 1.7)], "frosteddark", at=(x, y, z + 0.2), bevel=0.1, smooth=50, marks=0, shade="point", segments=32)


def yashica():
    """The name as on the plate, from the baseline up. Traced letter by letter."""
    y = sg.Polygon([(-24.8, 6.5), (-22.87, 6.5), (-20.88, 3.05), (-18.78, 6.5), (-17.8, 6.5), (-20.47, 2.45), (-20.47, 0), (-22.18, 0), (-22.18, 2.05)])
    a = sg.Polygon([(-16.84, 6.5), (-15.38, 6.5), (-13.24, 0), (-14.97, 0), (-15.46, 1.3), (-17.85, 1.3), (-18.4, 0), (-19.25, 0)], [[(-17.36, 2.05), (-15.62, 2.05), (-16.55, 4.75)]])
    s = sg.Polygon([
        *curve([(-8.91, 6.11), (-9.81, 6.44), (-10.81, 6.58), (-11.64, 6.53), (-12.47, 6.17), (-13.07, 5.62), (-13.34, 4.88), (-13.34, 4.05), (-12.97, 3.36), (-12.31, 2.81), (-11.48, 2.4), (-10.74, 2.12), (-10.14, 1.76), (-9.94, 1.35), (-10.08, 0.94), (-10.58, 0.61), (-11.24, 0.5), (-11.91, 0.66), (-12.47, 1.07), (-12.81, 1.46)]),
        (-13.11, 1.43),
        *curve([(-12.97, 0.28), (-12.24, 0.02), (-11.31, -0.1), (-10.31, 0.0), (-9.48, 0.39), (-8.81, 1.07), (-8.58, 1.76), (-8.61, 2.4), (-8.91, 2.95), (-9.48, 3.42), (-10.31, 3.91), (-11.08, 4.24), (-11.58, 4.52), (-11.84, 4.88), (-11.84, 5.34), (-11.48, 5.73), (-10.91, 5.86), (-10.24, 5.75), (-9.65, 5.43), (-9.28, 5.01)]),
        (-9.08, 4.93),
    ])
    h = sg.box(-8.3, 0, -6.6, 6.5).union(sg.box(-4.4, 0, -2.7, 6.5)).union(sg.box(-7, 2.9, -4, 3.6))
    i = sg.box(-2.05, 0, -0.35, 6.5)
    c = sg.Polygon([
        *curve([(5.85, 5.69), (5.35, 6.0), (4.75, 6.33), (3.75, 6.58), (2.79, 6.5), (1.91, 6.15), (1.02, 5.5), (0.38, 4.58), (0.13, 3.6), (0.17, 2.62), (0.62, 1.59), (1.4, 0.67), (2.44, 0.08), (3.4, -0.1), (4.22, -0.08), (5.1, 0.11), (5.78, 0.39)]),
        (5.71, 1.12),
        *curve([(5.46, 1.17), (5.0, 0.7), (4.39, 0.4), (3.68, 0.35), (2.97, 0.63), (2.33, 1.23), (1.94, 2.06), (1.76, 2.9), (1.8, 3.74), (2.08, 4.58), (2.51, 5.27), (3.15, 5.74), (3.86, 5.86), (4.57, 5.69), (5.17, 5.13), (5.49, 4.52)]),
        (5.71, 4.44),
    ])
    last = shapely.affinity.translate(a, 24.8, 0)
    return shapely.ops.unary_union([p.buffer(0) for p in (y, a, s, h, i, c, last)])


# -- Lens board ------------------------------------------------------------


def lens_board(m):
    outline = bowed(34.5, 21.7, 5.3, 111.8, 6.4, 4.4)
    # The rim around the leather. In the middle of its top the read-out interrupts it
    rim = [(FRONT, 0), (BOARD - 0.85, 0), *bead(BOARD + 0.35, 1.1)[1:], (BOARD + 0.33, 1.42), (BOARD - 0.2, 1.6)]
    m.mesh(pressed(outline, rim, cap=False), "black")
    field = outline.buffer(-1.55, 8)
    m.mesh(place(flat(field, print=False), at=(0, 0, BOARD)), "skin")
    m.mesh(place(pressed(outline.buffer(0.9, 8).difference(outline.buffer(-0.3, 8)), [(0, 0), *bead(0.5, 0.3, 2)]), at=(0, 0, FRONT + 0.05)), "crinkle", seen="hero")
    gap = sg.box(-10.0, 112, 9.6, 125).intersection(outline)
    m.mesh(pressed(gap, [(40, 0), (51.0, 0), (51.2, 0.2)]), "gloss", seen="hero", shade="point")
    # Flash socket
    x, y = 25.79, 103.91
    m.turn([(4.35, 0), (4.35, 0.5), (4.06, 0.62), (4.06, 0.85), (3.15, 0.9), (3.0, 0.7), (3.0, -0.4)], "bright", at=(x, y, BOARD - 0.1), bevel=0.08, marks=0.2)
    m.turn([(3.05, 0.72), (2.9, 0.62), (2.0, 0.24), (1.62, 0.14)], "socket", at=(x, y, BOARD), bevel=0, shade="point")
    m.turn([(1.62, -0.6), (1.62, 0.35), (1.3, 0.45), (1.0, 0.4), (1.0, -0.6)], "bright", at=(x, y, BOARD), bevel=0.06, marks=0, segments=28)
    m.turn([(1.0, -0.2), (0, -0.2)], "matte", at=(x, y, BOARD), bevel=0, segments=20)
    m.turn([(0.35, -0.3), (0.35, 0.1), (0, 0.15)], "turned", at=(x, y, BOARD), bevel=0.05, segments=16)


def housing(m):
    """The black figure of eight the two lenses sit in."""
    mounts = shapely.ops.unary_union([sg.Point(*at).buffer(18.0, 32) for at in (TAKE, VIEW)])
    upper = sg.Point(*VIEW).buffer(21.9, 40).intersection(sg.box(-30, 60, 30, 114.75)).difference(sg.box(-9.6, 113.4, 9.6, 120)).union(sg.Polygon([(-10.9, 113.4), (10.9, 113.4), (17.6, 107.4), (17.6, 95), (-17.6, 95), (-17.6, 107.4)]))
    lower = sg.Point(0, 51.6).buffer(27.0, 48)
    waist = sg.box(-20.1, 62, 20.1, 86)
    body = upper.union(lower).union(waist).buffer(2.4, 8).buffer(-3.4, 8).buffer(1.0, 8)
    ears = shapely.ops.unary_union([sg.Point(s * WHEEL[0], WHEEL[1]).buffer(8.1, 28) for s in (-1, 1)])
    outline = body.union(ears).buffer(1.4, 8).buffer(-1.4, 8)
    m.mesh(pressed(outline.difference(mounts), [(BOARD - 0.3, 0), *bead(FACE, 0.6, 4)]), "case")
    # A trim runs around the edge, with a gap beside it. It stops at the two wheels
    near = lambda r: shapely.ops.unary_union([sg.Point(s * WHEEL[0], WHEEL[1]).buffer(r, 32) for s in (-1, 1)])
    way = [*[(19.45 * math.cos(math.radians(a)), VIEW[1] + 19.45 * math.sin(math.radians(a))) for a in np.linspace(121, 202, 30)], *curve([(-17.6, 86.3), (-17.4, 84.2), (-17.7, 82.0), (-18.6, 79.6)], 4)]
    below = [(25.1 * math.cos(math.radians(a)), 51.65 + 25.1 * math.sin(math.radians(a))) for a in np.linspace(153, 270, 48)]
    gaps = []
    for s in (-1, 1):
        for line in (way, below):
            gaps.append(sg.LineString([(-s * x, y) for x, y in line]).buffer(0.17, 3))
    ends = near(8.75).exterior if hasattr(near(8.75), "exterior") else shapely.ops.unary_union([p.exterior for p in near(8.75).geoms])
    trim = shapely.ops.unary_union([sg.box(s * 17.9 if s > 0 else -40, 60, 40 if s > 0 else -17.9, 86) for s in (-1, 1)])
    inside = sg.Point(0, 51.65).buffer(25.1, 48).union(sg.box(-17.6, 60, 17.6, 90))
    gaps.append(ends.buffer(0.15).intersection(trim).intersection(outline.buffer(-0.3)).difference(inside.buffer(-0.1)).difference(sg.box(-40, 64.5, 40, 78.5)))
    m.mesh(place(flat(shapely.ops.unary_union(gaps), print=False), at=(0, 0, FACE + 0.03)), "void", shade="point", seen="hero")
    # Matt plate around the taking lens, with a tab for the name of the shutter
    tab = sector(23.95, -109.6, -69.0, inner=20, steps=20).buffer(-0.7, 6).buffer(0.7, 6)
    plate = sg.Point(*TAKE).buffer(22.55, 48).union(shapely.affinity.translate(tab, *TAKE)).union(sg.Polygon([(-17.4, 60), (17.4, 60), (17.3, 85), (19.1, 92), (-19.1, 92), (-17.3, 85)])).union(sg.Point(*VIEW).buffer(19.2, 40)).difference(near(10.9)).difference(mounts)
    m.mesh(place(even(plate), at=(0, 0, FACE + 0.03)), "black", seen="hero")
    word = fitted([("C", 0, 1.62), ("O", 2.05, 4.1), ("P", 4.62, 5.9), ("A", 6.0, 7.75), ("L", 8.15, 9.2), ("-", 9.85, 10.6), ("S", 11.0, 12.25), ("V", 12.45, 14.1)], 1.87, "Jost", wght=480)
    m.mesh(place(ring_text(shapely.affinity.translate(word, -7.05, -0.935), 22.2, FACE + 0.04, at_angle=-89.0, outward=False), at=(*TAKE, 0)), "ink", shade="point")
    # Bulge over the cocking lever, hollow like a scoop
    leaf = sg.Polygon([*curve([(-26.4, 52.8), (-28.6, 55.4), (-30.1, 58.9), (-30.75, 63.0), (-30.3, 67.3), (-28.3, 71.6)], 6), (-20, 72), (-20, 53)])
    hollow = leaf.buffer(-1.05, 6).union(sg.box(-28, 55.5, -20, 69.5).intersection(leaf.buffer(-1.05)))
    m.mesh(pressed(leaf.difference(hollow), [(BOARD - 0.2, 0), *bead(56.8, 0.5, 3)]), "case")
    m.mesh(place(flat(hollow.buffer(0.1), print=False), at=(0, 0, 55.0)), "case", seen="hero")
    m.add(block(2.4, 7.2, 23.4, 26, BOARD + 0.05, 54.0), "void", seen="hero")
    read_out(m)


def read_out(m):
    """Speed and aperture, read from above through one window in a sloping face."""
    front, back, z0, z1 = 114.67, 116.55, 62.5, 51.2
    slope = (back - front) / (z0 - z1)
    y = lambda z: front + (z0 - z) * slope
    roof = hull([(x, h, z) for x in (-9.9, 10.0) for h, z in ((front, z0), (back, z1), (111, z0), (111, z1))])
    roof = soft(roof, [e for e in roof.edges() if abs(e.center().Z - z0) < 0.01 and e.center().Y > 114], 0.5)
    m.add(roof - block(-2.75, 3.65, 113.6, 120, 52.0, 59.75), "gloss")
    if not m.hero:
        return
    long = math.hypot(1, slope)
    lean = np.column_stack([[-1, 0, 0], [0, -slope / long, 1 / long], [0, 1 / long, slope / long]])

    def put(shape, x, z, zone, deep=0.0):
        m.mesh(place(flat(shape), at=(x, y(z) - deep + 0.02, z), matrix=lean), zone, shade="point")

    put(sg.box(-1.6, -1.7, 2.6, 1.7), 0.0, 57.85, "matte", 0.75)
    put(engraved("B", 2.9, 0.36), 0.15, 57.9, "needle", 0.7)
    put(engraved("32", 2.9, 0.36), -0.75, 54.2, "ink", 0.7)
    put(lettering("sec", 3.1, "BarlowSemiCondensed-Medium", bold=0.12), -5.45, 58.3, "ink")
    put(lettering("f:", 2.85, "BarlowSemiCondensed-Medium", spacing=0.2, bold=0.12), 6.2, 54.35, "ink")


def wheels(m):
    """Aperture and shutter speed are set with these two."""
    for s in (-1, 1):
        at = (s * WHEEL[0], WHEEL[1], 0)
        m.mesh(place(flat(disc(7.95), print=False), at=(at[0], at[1], FACE + 0.05)), "void", shade="point", seen="hero")
        if m.hero:
            m.turn([(7.3, 62.4), (7.3, 63.05)], "barrel", at=at, bevel=0, segments=40)
            m.mesh(place(pressed(cog(48, 8.0, 0.3, "round"), [(62.95, 0.1), (63.05, 0), (64.05, 0), (64.2, 0.15)], smooth=50), at=at), "barrel")
        m.turn([(7.72, 64.1) if m.hero else (7.9, 62.6), (7.68, 64.24), (7.42, 64.62), (7.3, 64.72), (6.9, 64.74), (6.78, 64.5)], "barrel", at=at, bevel=0.05, marks=0.1, segments=64)
        m.mesh(place(flat(disc(6.82), print=False), at=(at[0], at[1], 64.62)), "skin")


def levers(m):
    # Flash and self timer levers show as small chrome buttons with a coloured top
    for x, y, z, zone in ((25.58, 80.43, 55.15, "inkyellow"), (18.85, 29.46, 55.65, "inkred")):
        foot = BOARD - 0.1
        knurl(m, [(1.3, foot), (1.3, z - 1.75), (1.72, z - 1.65), (1.72, z - 0.3), (1.5, z - 0.05), (1.15, z - 0.02)], "bright", (18, 0.2, z - 1.65, z - 0.3, "round"), at=(x, y, 0), bevel=0.08, marks=0.1)
        m.turn([(1.25, z - 0.05), (0.9, z + 0.08), (0, z + 0.12)], zone, at=(x, y, 0), bevel=0, segments=20)
    if m.hero:
        # Marks for flash bulbs and electronic flash, on the side of the housing
        for text, x, y, zone in (("M", 27.2, 76.6, "inkyellow"), ("X", 28.15, 72.7, "inkred")):
            shape = engraved(text, 1.75, 0.26)
            away = math.degrees(math.atan2(y - WHEEL[1], x - WHEEL[0]))
            m.mesh(place(around(move(shape, 0, 0, 180), 8.1, 57.0, at_angle=away), at=(WHEEL[0], WHEEL[1], 0)), zone, shade="point")
        m.mesh(place(around(sg.box(-0.25, -1.2, 0.25, 1.2), 27.0, 57.2, at_angle=208.8), at=(0, 51.6, 0)), "inkred", shade="point")
    # Shutter release with the ring that locks it
    x, y = -25.5, 28.2
    m.turn([(5.35, 0), (5.35, 3.2), (5.1, 3.5), (4.3, 3.55), (4.1, 4.2), (3.9, 4.4), (2.2, 4.4)], "gloss", at=(x, y, BOARD - 0.1), bevel=0.2)
    m.turn([(2.3, 3.0), (2.3, 9.45), (2.1, 9.75), (1.75, 9.75), (1.62, 9.5), (1.62, 6.0)], "bright", at=(x + 0.15, y - 0.2, BOARD), bevel=0.12, marks=0.2)
    m.turn([(1.62, 9.4), (1.3, 9.05), (1.62, 8.7), (1.3, 8.35), (1.62, 8.0), (1.3, 7.65), (1.62, 7.3), (1.3, 6.95)], "steelbrown", at=(x + 0.15, y - 0.2, BOARD), bevel=0, smooth=20, seen="hero", segments=28)
    m.turn([(1.7, 6.95), (0, 6.95)], "steelbrown", at=(x + 0.15, y - 0.2, BOARD), bevel=0, segments=20)
    lever = sg.Polygon([(-30.7, 30.4), (-28.75, 37.3), (-28.2, 38.2), (-26.3, 38.35), (-25.6, 37.6), *curve([(-25.2, 36.9), (-24.4, 35.2), (-23.0, 33.8), (-21.0, 32.4)], 3), (-24, 26), (-30.8, 27.6)]).buffer(-0.3).buffer(0.3)
    m.mesh(pressed(lever, [(BOARD + 1.0, 0), *bead(56.35, 0.35, 3)]), "gloss")
    m.mesh(place(flat(sg.Polygon([(-26.15, 34.0), (-25.55, 34.0), (-25.8, 38.0), (-26.4, 38.0)])), at=(0, 0, 56.38)), "inkred", shade="point")
    m.add(block(-26.75, -26.05, 38.1, 38.4, 54.4, 56.3), "inkred", shade="point", seen="hero")
    m.mesh(place(flat(disc(1.45)), at=(-13.9, 22.75, BOARD + 0.02)), "matte", shade="point")
    m.mesh(label(engraved("L", 2.2, 0.4), (-13.95, 22.65, BOARD + 0.05)), "inkred", shade="point")


# -- Lenses ----------------------------------------------------------------


def lenses(m):
    # The black ring with the name slopes down to the glass: (radius, height) of its two ends
    inner = {VIEW: ((15.0, 63.6), (13.35, 59.5)), TAKE: ((13.95, 63.25), (11.25, 59.5))}
    for at, ends in inner.items():
        bayonet(m, at, *ends)

    def write(text, height, middle, r, at, zone, spacing):
        (r1, z1), (r0, z0) = inner[at]
        slope = (z1 - z0) / (r1 - r0)
        # Letters are drawn flat, so they are squeezed by the slope they will lie on, and lie a hair above it
        shape = shapely.affinity.scale(engraved(text, height, 0.28, spacing=spacing), 1, math.cos(math.atan(slope)), origin=(0, 0))
        m.mesh(place(ring_text(shape, r, z0 + (r - r0) * slope + 0.05 * math.hypot(1, slope), at_angle=middle, tilt=math.degrees(math.atan(slope))), at=(*at, 0)), zone, shade="point")

    for text, height, middle, zone, gap in (("Yashinon", 2.1, -48.5, "inkmakerlens", 0.42), ("1:2.8", 2.2, 197.7, "inkmodellens", 0.33), ("f=80mm", 2.2, 85.4, "inkmodellens", 0.42)):
        write(text, height, middle, 14.05, VIEW, zone, gap)
    for text, height, middle, zone, gap in (("Yashinon", 2.05, 148.3, "inkmakerlens", 0.4), ("1:3.5", 2.05, 33.5, "inkmodellens", 0.36), ("f=80mm", 2.05, -83, "inkmodellens", 0.48)):
        write(text, height, middle, 12.48, TAKE, zone, gap)
    glass(m, Glass(at=(*VIEW, 59.6), radius=20, depth=5, iris=14.6, blades=24, coats=("#66566b", "#8e6d71", "#9d7b6b"), strength=0.67), 13.45, 2.4)
    glass(m, Glass(at=(*TAKE, 59.6), radius=18, depth=5, iris=13.2, blades=24, coats=("#9b8d95", "#b2998b", "#c0ae99"), strength=0.6), 11.35, 1.9)


def bayonet(m, at, outer, inner):
    """Bay I mount: a lip with three lobes over a polished step, then the black ring with the lens name."""
    lobes = ((74, 110), (-46, -13), (-166, -130))
    seg = 32 if m.hero else 7
    face = (np.array([*at, 0.0]), np.array([0, 0, 1.0]), 0.6)
    ends = lambda r, width, more: shapely.ops.unary_union([sg.Point(r * math.cos(t), r * math.sin(t)).buffer(width, 4) for a, b in lobes for t in (math.radians(a - more), math.radians(b + more))])
    outside = shapely.ops.unary_union([disc(18.75, segments=seg), *(sector(19.72, a, b) for a, b in lobes)]).difference(ends(19.1, 0.45, 1.3))
    inside = shapely.ops.unary_union([sg.Point(0, 0).buffer(16.85, seg), *(sector(17.65, a + 2, b - 1.5) for a, b in lobes), ends(17.2, 0.4, -2.6)])
    lip = outside.difference(inside)
    if not m.hero:
        lip = shapely.ops.unary_union([sg.Point(0, 0).buffer(18.75, seg), *(sector(19.72, a, b, steps=3) for a, b in lobes)]).difference(sg.Point(0, 0).buffer(16.85, seg))
    m.mesh(place(pressed(lip, [(65.4, 0), *bead(66.77, 0.18, 2)] if m.hero else [(65.4, 0), (66.77, 0)]), at=(*at, 0)), "ring", turned=face)

    rings = dict(at=(*at, 0), segments=84 if m.hero else None)
    m.turn([(18.1, FACE), (18.1, 65.45)], "bright", bevel=0, marks=0.15, **rings)
    # The step below the lip and the inner rim
    m.turn([(17.95, 65.85), (16.2, 65.85), (16.05, 65.98), (15.4, 65.98), (15.22, 65.75), (15.22, 64.3)], "bright", bevel=0.06, marks=0.35, **rings)
    if m.hero:
        a = math.radians(129)
        m.turn([(0.55, 0), (0.55, 0.3), (0, 0.75)], "bright", at=(at[0] + 16.9 * math.cos(a), at[1] + 16.9 * math.sin(a), 65.8), segments=14, bevel=0.05)
    (r1, z1), (r0, z0) = outer, inner
    step = (15.2 - r1) / 3
    m.turn([(15.24, 64.6), (15.1, 64.55), (15.1 - step, 64.35), (15.05 - step, 63.95), (r1 + step + 0.02, 63.85), (r1 + step, z1 + 0.1), (r1, z1)], "name", bevel=0, marks=0, **rings)
    m.turn([(r1, z1), (r0, z0), (r0 - 0.05, z0 - 0.4)], "name", bevel=0, marks=0, at=(*at, 0), segments=120 if m.hero else None)


# -- Crank side ------------------------------------------------------------


def crank_side(m):
    s = -1
    strap_bracket(m, s)
    # Funnel beside the strap bracket, sunk into the body
    y, z = 106.8, 26.8
    m.turn([(4.3, -0.4), (4.3, 0.25), (4.1, 0.4), (3.8, 0.35), (1.95, -0.85), (1.8, -1.05), (1.75, -1.5)], "gloss", at=(s * SIDE, y, z), axis="-x", bevel=0.1, segments=40)
    m.turn([(1.78, -1.3), (1.72, -0.95), (1.4, -0.85), (0, -0.8)], "turned", at=(s * SIDE, y, z), axis="-x", bevel=0.08, segments=24)
    # Cover of the film counter, cut out around the disc of the crank
    y, z = 64.0, 4.8
    cover = sg.Polygon([*curve([(-22.6, 70), (-22.3, 77), (-20.7, 86), (-17.6, 94), (-14.3, 100.0), (-11.4, 102.9), (-8.5, 103.9), (-2, 104.9), (3.6, 105.9), (5.8, 105.6), (7.2, 103.2), (9.2, 98.0), (12.3, 89.6), (15.5, 82)]), (10, 64), (-15, 60)])
    cover = cover.difference(sg.Point(z, y).buffer(28.5, 48)).buffer(-0.3, 4).buffer(0.3, 4)
    beside(m, pressed(cover, [(0, 0), (0.7, 0.0), *bead(2.0, 0.9)]), s, SIDE - 0.1, "black")
    eye = slot2d(5.0, 3.75, 0.45, at=(3.25, 96.92), segments=3)
    beside(m, pressed(eye.buffer(0.35).difference(eye), [(0, 0), *bead(0.16, 0.08, 1)]), s, SIDE + 1.88, "black", shade="point")
    beside(m, flat(eye.buffer(0.05), print=False), s, SIDE + 2.06, "frosteddark", shade="point")
    beside(m, flat(sg.box(2.3, 95.25, 5.6, 98.6)), s, SIDE + 2.09, "frostedlight", shade="point")
    beside(m, flat(sg.box(1.0, 95.25, 1.25, 98.6)), s, SIDE + 2.09, "frostedlight", shade="point")
    # Disc of the crank, covered like the body. It floats over a dark plate
    at = (s * SIDE, y, z)
    m.mesh(place(flat(disc(30.0, inner=20), print=False), at=(s * (SIDE + 0.05), y, z), axis="-x"), "matte")
    m.turn([(30.15, -0.1), (30.12, 0.2), (29.95, 0.25), (29.85, 0.0)], "black", at=at, axis="-x", bevel=0.04, seen="hero", segments=96)
    m.turn([(25.6, 0), (25.6, 2.7), (26.8, 3.0), (27.25, 3.7), (27.25, 4.7), (26.9, 5.6), (26.2, 6.2), (25.2, 6.45), (24.0, 6.45), (23.8, 6.1)], "black", at=at, axis="-x", bevel=0.35, marks=0)
    m.mesh(place(flat(disc(23.85, inner=12.0), print=False), at=(s * (SIDE + 6.12), y, z), axis="-x"), "skin")
    hub = [(12.4, 6.0), (12.4, 6.7), (12.1, 7.1), (11.2, 7.25), (10.95, 6.95), (10.8, 7.2), (10.5, 8.0), (9.6, 8.6), (8.5, 8.75), (8.1, 8.5), (7.9, 7.4), (7.6, 7.2)]
    m.turn(hub if m.hero else [(12.4, 6.0), (12.0, 7.1), (10.9, 7.2), (9.9, 8.6), (8.3, 8.7), (7.8, 7.2)], "black", at=at, axis="-x", bevel=0.12, marks=0.1, segments=80 if m.hero else 20)
    m.turn([(7.65, 7.2), (6.7, 7.3), (6.6, 7.9), (6.2, 7.95), (6.1, 7.4), (5.2, 7.4), (5.1, 8.0), (4.7, 8.05), (4.6, 7.5), (3.7, 7.5), (3.6, 8.1), (3.2, 8.15), (3.1, 7.6), (0, 7.6)], "gloss", at=at, axis="-x", bevel=0, seen="hero", segments=56)
    m.turn([(7.65, 7.4), (0, 7.4)], "matte", at=at, axis="-x", bevel=0, seen="shelf")
    crank(m, s, y, z)
    # Where the knob of the folded crank rests
    y, z = 24.6, -16.95
    m.turn([(7.1, 0), (7.0, 0.3), (6.7, 0.32), (6.6, 0.1)], "gloss", at=(s * SIDE, y, z), axis="-x", bevel=0.06, segments=44)
    m.mesh(place(flat(disc(6.65), print=False), at=(s * (SIDE + 0.06), y, z), axis="-x"), "void", shade="point")


def crank(m, s, y, z):
    """The folded crank: hinged in the hub, its knob turned inward."""
    # Along the arm from the hinge to the tip; the second axis points forward
    outline = sg.Polygon([
        (-0.9, -8.3), (0.6, -8.45), (3.0, -8.2), (8.0, -7.3), (14.4, -5.4), (20.0, -5.2), (30.0, -5.0), (40.0, -5.1), (47.0, -5.2),
        (51.2, -4.7), (52.4, -3.2), (52.7, 0.6), (51.4, 2.7), (45.0, 3.3), (36.0, 3.4), (26.0, 3.1), (15.6, 3.6), (9.0, 5.7), (4.0, 7.1), (0.4, 7.3), (-0.9, 6.9),
    ])
    outline = outline.buffer(1.2, 8).buffer(-2.0, 8).buffer(0.8, 8)
    outline = outline.difference(slot2d(5.4, 6.9, 0.7, at=(1.3, -1.2), segments=4)).difference(sg.Point(45.0, -1.05).buffer(0.95, 12))
    line = [(-3, 9.75), (12, 9.2), (26, 8.6), (30, 8.0), (38, 5.0), (43, 4.0), (47, 3.5), (54, 2.6)]
    arm = bent(pressed(outline, [(0, 0), *bead(1.2, 0.3, 3)]), line)
    down = np.array([-0.4645, -0.8856])  # direction of the arm in (z, y)
    across = np.array([0.8856, -0.4645])
    v, n, f = arm
    lay = lambda a: np.column_stack([a[:, 0] * down[0] + a[:, 1] * across[0], a[:, 0] * down[1] + a[:, 1] * across[1], a[:, 2]])
    beside(m, (lay(v) + [z, y, 0], lay(n), f), s, SIDE, "black")
    if not m.hero:
        return
    # Hinge: a block with its pin in the slot of the arm
    bar = pressed(slot2d(3.6, 6.4, 0.6, at=(0.3, -1.2)), [(0, 0), *bead(10.3, 0.9)])
    v, n, f = bar
    beside(m, (lay(v) + [z, y, 0], lay(n), f), s, SIDE, "gloss")
    ends = [np.array([z, y]) + down * -0.2 + across * w for w in (-6.9, 5.9)]
    along = np.array([0, *(ends[1] - ends[0])[::-1]]) / np.linalg.norm(ends[1] - ends[0])
    side = np.cross([1.0, 0, 0], along)
    pin = lathe([(0, 0), (0.85, 0.1), (0.85, 12.7), (0, 12.8)], segments=16, bevel=0.1)
    m.mesh(place(pin, at=(s * (SIDE + 9.3), ends[0][1], ends[0][0]), matrix=np.column_stack([np.cross(side, along), side, along])), "gloss", shade="point")
    hole = np.array([z, y]) + down * 45.0 + across * -1.05
    m.turn([(3.9, 0.3), (3.9, 3.9), (0, 3.9)], "matte", at=(s * SIDE, hole[1], hole[0]), axis="-x", bevel=0.2, segments=28)


def strap_bracket(m, s):
    """Plate along the upper edge of the side, with the eye for the strap standing out from it."""
    front = 35.3 if s < 0 else 26.0
    rear = sg.Point(-31.0, 118.4).buffer(3.45, 16)
    bar = sg.Polygon([(-31.5, 115.05), (-20, 114.2), (-8, 113.3), (0, 112.9), (24, 113.4), (30, 115.0), (36.5, 116.6), (36.5, 122.1), (24, 121.9), (-31, 121.75)]).union(rear)
    bar = bar.intersection(sg.box(-40, 100, front, 130)).buffer(-0.6, 5).buffer(0.6, 5)
    flange = sg.Polygon([(-0.9, 113.4), (9.2, 105.1), (15.6, 105.0), (25.9, 113.6)])
    eye = sg.Polygon([(3.6, 122.3), (3.6, 113.4), *curve([(3.6, 113.4), (4.5, 111.9), (6.4, 111.2)], 3), *curve([(17.4, 111.2), (18.9, 111.8), (20.0, 113.4), (20.5, 116.2)], 3), (20.5, 122.3)])
    plate = bar.union(flange.buffer(-0.4).buffer(0.4)).difference(eye)
    beside(m, pressed(plate, [(0, 0), *bead(1.15, 0.25, 2)]), s, SIDE - 0.05, "black")
    axis = "x" if s > 0 else "-x"
    # Behind the body the round end is closed on its inner side as well
    m.turn([(0, -2.2), (3.35, -2.2), (3.35, 0.1)], "black", at=(s * SIDE, 118.4, -31.0), axis=axis, bevel=0.05, segments=30)
    # Pressed up further in the middle
    raised = sg.Polygon([(-0.9, 113.6), (3.6, 113.5), (3.6, 122.25), (-0.9, 122.2)])
    other = sg.Polygon([(20.5, 113.6), (25.9, 113.6), (25.9, 122.25), (20.5, 122.25)])
    for part in (raised, other):
        beside(m, pressed(part, [(0, 0), (1.0, 0), *bead(1.45, 0.25, 2)]), s, SIDE - 0.05, "black", shade="point")
    # The bar the strap goes around: a strip bent outward at both ends
    if m.hero:
        points = np.array([(2.8, 1.0), (3.7, 1.05), (4.6, 1.8), (5.8, 4.1), (6.8, 4.75), (12.5, 4.95), (18.0, 4.85), (19.1, 4.4), (19.6, 2.6), (20.1, 1.3), (21.0, 1.0)])
        outline = sg.LineString(curve([tuple(p) for p in points], 3)).buffer(0.55, 4, cap_style=2)
        shape = shapely.affinity.translate(outline, 0, SIDE)
        v, n, f = slab(shape, 3.75, edge=0.2)
        turn = lambda a: np.column_stack([s * a[:, 1], a[:, 2], a[:, 0]])
        m.mesh((turn(v) + [0, 118.35, 0], turn(n), f if s > 0 else np.asarray(f)[:, ::-1]), "black")
    m.turn([(1.55, 0.5), (1.55, 4.2), (2.9, 4.25), (3.02, 4.45), (3.02, 4.85), (2.75, 5.05), (0, 5.1)], "black", at=(s * SIDE, 108.67, 12.67), axis=axis, bevel=0.08, segments=30)
    # Pin of the hood and the screws
    m.turn([(2.95, 1.0), (2.95, 1.9), (2.7, 2.1), (2.05, 2.1), (2.05, 4.0), (1.7, 4.5), (0.9, 4.7), (0, 4.75)], "black", at=(s * SIDE, 118.4, -31.0), axis=axis, bevel=0.08, segments=26)
    spots = [(-21.9, 119.05, 20), (-6.2, 119.2, 65)] + ([(32.6, 119.2, 40)] if s < 0 else [])
    for z, y, turn in spots:
        m.mesh(place(screw(2.05, height=0.7, cross=True, turn=turn, dome=0.5, width=0.3), at=(s * (SIDE + 1.0), y, z), axis=axis), "gloss", shade="point")


# -- Focusing side ---------------------------------------------------------


def focus_side(m):
    s = 1
    strap_bracket(m, s)
    accessory_shoe(m)
    dial(m)
    for y, z, face, r in ((95.1, -18.8, 45.07, 6.4), (21.43, 17.79, 44.68, 6.55)):
        at = (SIDE, y, z)
        top = face - SIDE
        m.turn([(8.45, 0), (8.35, 0.5), (7.9, 0.75), (6.8, 0.5), (5.9, 0.1)], "gloss", at=at, axis="x", bevel=0.15, segments=48)
        knurl(m, [(5.85, 0.05), (5.85, top - 1.75), (r - 0.1, top - 1.6), (r, top - 1.45), (r, top - 0.3), (r - 0.3, top + 0.1), (r - 0.8, top + 0.2), (r - 0.95, top)], "knob", (48, 0.3, top - 1.45, top - 0.3, "v"), at=at, axis="x", bevel=0.1, segments=56)
        m.mesh(place(flat(disc(r - 0.9), print=False), at=(SIDE + top + 0.08, y, z), axis="x"), "skin")
    battery_cover(m)


def dial(m):
    """Focusing knob with its distance ring and the depth of field scale behind it."""
    y, z = DIAL
    level = 38.08
    beside(m, pressed(scale_plate(), [(-1.6, 0), *bead(0, 0.45, 3)]), 1, level, "gloss")
    # On this side the front of the camera is at the reader's left
    write = lambda text, a, r, height, stroke: m.mesh(place(ring_text(engraved(text, height, stroke, spacing=0.26, width=0.86), r, 0, at_angle=90 + a), at=(level + 0.03, y, z), axis="x"), "ink", shade="point")
    for a, text in ((41.9, "22"), (29.5, "16"), (16.1, "8"), (0.4, "3.5"), (-16.2, "8"), (-30, "16"), (-41.9, "22")):
        write(text, a, 21.35, 2.35, 0.28)
    marks = [shapely.affinity.rotate(sg.box(17.7, -0.13, 19.15, 0.13), 90 + a, origin=(0, 0)) for a in (45, 32.5, 16.5, 7, 0, -7, -16.5, -32.5, -45)]
    m.mesh(place(flat(shapely.ops.unary_union(marks)), at=(level + 0.03, y, z), axis="x"), "ink", shade="point")
    # Distance ring, a cone
    at = (SIDE, y, z)
    r0, r1, h0, h1 = 18.35, 15.95, 0.35, 6.0
    m.turn([(17.9, -1.0), (18.2, -0.2), (r0, h0), (r1, h1), (15.4, h1)], "gloss", at=at, axis="x", bevel=0.12, marks=0.1)
    slope = math.degrees(math.atan2(r0 - r1, h1 - h0))
    if m.hero:

        def ring(shape, a, height):
            r = r0 + (r1 - r0) * (height - h0) / (h1 - h0)
            m.mesh(place(around(move(shape, 0, 0, 180), r, height, slope=slope, at_angle=90 + a), at=at, axis="x"), "ink", shade="point")

        angle = lambda metres: 47 - 264 / (metres - 0.13)
        near, far = 2.55, 4.95
        eight = brush([(0, 0), (0.55, 0.62), (1.2, 0.75), (1.75, 0.35), (1.75, -0.35), (1.2, -0.75), (0.55, -0.62), (0, 0), (-0.55, 0.62), (-1.2, 0.75), (-1.75, 0.35), (-1.75, -0.35), (-1.2, -0.75), (-0.55, -0.62), (0, 0)], 0.3, steps=4)
        ring(eight, 47.0, 3.0)
        for metres, text in ((20, "20"), (10, "10"), (6, "6"), (4, "4"), (3, "3"), (2, "2"), (1.5, "1.5"), (1.2, "1.2"), (1, "1")):
            ring(engraved(text, 1.95, 0.27, spacing=0.22, width=0.95), angle(metres), near)
        for feet, text in ((60, "60"), (30, "30"), (15, "15"), (10, "10"), (7, "7"), (5, "5"), (4, "4"), (3.3, "3.3")):
            ring(engraved(text, 1.95, 0.27, spacing=0.22, width=0.95), angle(feet * 0.3048), far)
        ring(engraved("M", 1.75, 0.27), 72.4, near)
        ring(engraved("Ft", 1.75, 0.27), 72.4, far)
    # The knob: straight ribs up to its front edge, two flat rings with a groove, then leather
    r, top = 16.1, 52.62 - SIDE
    knurl(m, [(15.6, h1 + 0.05), (r, h1 + 0.35), (r, top - 0.3), (r - 0.35, top), (15.05, top), (14.95, top - 0.35)], "knob", (64, 0.44, h1 + 0.35, top - 0.3, "round"), at=at, axis="x", bevel=0.08)
    m.turn([(14.95, top - 0.35), (14.75, top - 0.35), (14.7, top + 0.02), (13.45, top + 0.02), (13.35, top - 0.75), (12.6, top - 0.8), (12.5, top - 0.5)], "knob", at=at, axis="x", bevel=0.08, marks=0.2)
    face = SIDE + top - 0.35
    window = sector(10.6, 197, 255, inner=4.7)
    peg = (5.84, 5.2)
    leather = disc(12.55).difference(window).difference(sg.Point(*peg).buffer(1.25, 10))
    m.mesh(place(pressed(leather, [(-0.9, 0), *bead(0, 0.2, 2)]), at=(face, y, z), axis="x"), "skin")
    if m.hero:
        m.mesh(place(pressed(window.difference(window.buffer(-0.28)), [(-0.6, 0), (0.1, 0)]), at=(face, y, z), axis="x"), "clearedge", shade="point")
        m.mesh(place(flat(window.buffer(-0.2), print=False), at=(face + 0.13, y, z), axis="x"), "clearpane", shade="point")
        patches = sector(10.2, 199, 216, inner=9.0).union(sector(7.4, 199, 212, inner=6.2))
        m.mesh(place(flat(patches), at=(face + 0.15, y, z), axis="x"), "blush", shade="point")
        m.turn([(1.25, -0.9), (0, -0.9)], "void", at=(face, y + peg[1], z - peg[0]), axis="x", bevel=0, segments=16)
        m.turn([(0.95, -0.9), (0.93, -0.1), (0.75, 0.05), (0, 0.08)], "knob", at=(face, y + peg[1], z - peg[0] + 0.45), axis="x", bevel=0.05, segments=20)
        for a, tilt in ((86, 0), (-85, 0)):
            t = math.radians(a)
            m.mesh(place(flat(shapely.affinity.rotate(sg.box(-0.75, -0.16, 0.45, 0.16), a, origin=(0, 0))), at=(SIDE + top + 0.05, y + 14.3 * math.sin(t), z - 14.3 * math.cos(t)), axis="x"), "void", shade="point")


def battery_cover(m):
    y, z = 32.52, -13.15
    at = (SIDE, y, z)
    m.turn([(11.95, 0), (11.85, 0.35), (11.5, 0.75), (9.35, 1.25), (9.15, 1.25), (9.1, 1.0)], "black", at=at, axis="x", bevel=0.08)
    m.mesh(place(flat(disc(9.15), print=False), at=(SIDE + 1.05, y, z), axis="x"), "black")
    if not m.hero:
        return
    # Fine grooves on the slope of the ring
    tilt = math.atan2(0.5, 2.15)
    groove = flat(sg.box(-0.13, -0.8, 0.13, 0.8))
    out = []
    for a in np.arange(88) * 2 * math.pi / 88:
        outward = np.array([math.cos(a), math.sin(a), 0])
        away = np.array([outward[0] * math.cos(tilt), outward[1] * math.cos(tilt), -math.sin(tilt)])
        up = np.array([outward[0] * math.sin(tilt), outward[1] * math.sin(tilt), math.cos(tilt)])
        out.append(place(groove, at=outward * 10.42 + [0, 0, 1.03], matrix=np.column_stack([np.cross(away, up), away, up])))
    m.mesh(place(merge(out), at=at, axis="x"), "void", shade="point")
    # Small pyramids, and a plate with the slot for a coin
    plate = sg.Polygon([(-2.45, -8.3), (-1.1, 8.3), (2.7, 8.3), (2.0, -8.3)]).intersection(disc(8.95))
    keep = shapely.prepared.prep(disc(9.0).difference(plate.buffer(0.2)))
    pitch, tall, high = 1.5, 1.1, 0.42
    base = np.array([(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]) * (pitch, tall)
    faces, normals = [], []
    for i in range(-8, 9):
        for j in range(-10, 11):
            cx, cy = (i + 0.5 * (j % 2)) * pitch, j * tall
            if not keep.contains(sg.Point(cx, cy).buffer(0.5, 2)):
                continue
            for k in range(4):
                p, q = base[k] + (cx, cy), base[(k + 1) % 4] + (cx, cy)
                corner = np.array([(*p, 0), (*q, 0), (cx, cy, high)])
                n = np.cross(corner[1] - corner[0], corner[2] - corner[0])
                faces.append(corner), normals.append(np.tile(n / np.linalg.norm(n), (3, 1)))
    v = np.concatenate(faces)
    m.mesh(place((v, np.concatenate(normals), np.arange(len(v)).reshape(-1, 3)), at=(SIDE + 1.06, y, z), axis="x"), "black", shade="point")
    slot = sg.Polygon([*curve([(-1.35, -6.1), (-1.15, -3.5), (-0.7, -0.8), (0.3, 2.8), (1.75, 6.2)], 4), *curve([(1.75, 6.2), (1.25, 2.5), (0.95, -0.9), (0.6, -3.6), (0.3, -6.0)], 4)]).buffer(0)
    m.mesh(place(pressed(plate.difference(slot), [(-0.6, 0), *bead(0.3, 0.1, 2)]), at=(SIDE + 1.05, y, z), axis="x"), "black", shade="point")
    m.mesh(place(flat(slot.buffer(0.1), print=False), at=(SIDE + 0.6, y, z), axis="x"), "void", shade="point")


def accessory_shoe(m):
    """Screwed to the corner of the meter housing: a plate with folded lips above and below."""
    z0, z1, y0, y1 = 26.8, 47.6, 114.2, 133.7
    notch = (z0 + 0.1, 123.45)
    plate = sg.box(z0, y0, z1, y1).difference(sg.Point(*notch).buffer(2.1, 16))
    beside(m, pressed(plate, [(0, 0), *bead(1.5, 0.2, 2)]), 1, 39.05, "black")
    beside(m, flat(sg.Point(*notch).buffer(2.05, 16), print=False), 1, 39.7, "void", shade="point")
    m.add(block(36.5, 39.4, 114.6, 133.3, 35.5, 48.05), "black")
    m.add(block(36.8, 38.95, 113.0, 124.4, 27.5, 36.0), "matte", seen="hero")
    # Seen from the front each lip is a hook
    for hook, front, back in (([(39.4, 132.3), (39.85, 133.4), (41.0, 133.95), (42.6, 133.85), (43.2, 133.1), (43.35, 130.4)], 44.55, 26.4), ([(39.4, 115.9), (39.85, 114.85), (41.0, 114.35), (42.5, 114.45), (43.1, 115.1), (43.2, 117.45)], 45.4, 27.0)):
        lip = sg.LineString(curve(hook, 4)).buffer(0.42, 4, cap_style=2)
        m.mesh(pressed(lip, [(back + 0.12, 0.12), (back + 0.2, 0), (front - 0.2, 0), (front - 0.05, 0.1), (front, 0.2)]), "black")
        v, n, f = flat(lip.buffer(-0.1), print=False)
        m.mesh((v + [0, 0, back + 0.12], -n, np.asarray(f)[:, ::-1]), "black", shade="point")
    for z, y, turn in ((32.5, 119.4, 10), (44.4, 119.4, 35), (32.5, 128.1, 62), (44.4, 128.1, 20)):
        m.mesh(place(screw(1.95, height=0.4, cross=True, turn=turn, countersunk=True, width=0.24), at=(40.56, y, z), axis="x"), "gloss", shade="point")


# -- Underneath ------------------------------------------------------------


def underneath(m):
    floor = 6.3
    down = lambda mesh, zone, y=floor, **o: m.mesh(place(mesh, at=(0, y, 0), axis="-y"), zone, **o)
    # Leather on both sides of the channel in which the front foot lies
    cut = sg.Point(0, AXLE).buffer(19.5, 40).union(sg.box(-10.9, 0, 10.9, 40))
    down(pressed(sg.box(-34.1, -22.2, 34.1, 30.2).difference(cut), [(-0.1, 0), (0.12, 0), (0.18, 0.06)]), "skin")
    for x in (-27.2, 27.2):
        for z in (23.4, -18.8):
            foot = [(3.4, 0.1), (3.4, 0.4), (3.0, 0.6), (2.0, 1.35), (1.65, 1.8), (1.6, 3.1), (1.95, 3.6), (2.1, 4.4), (1.95, 5.2), (1.4, 5.95), (0.7, 6.25), (0, 6.3)]
            m.turn(foot if m.hero else [(3.3, 0.1), (1.8, 1.6), (1.9, 5.0), (0, 6.3)], "bright", at=(x, floor, z), axis="-y", bevel=0, smooth=50, marks=0.1, segments=22 if m.hero else 8)
    # Lock of the back, with the tripod thread in its middle
    at = (0, floor, AXLE)
    m.turn([(19.4, -0.1), (19.4, 0.25), (19.0, 0.4), (18.2, 0.4), (18.0, 0.1)], "gloss", at=at, axis="-y", bevel=0.1)
    knurl(m, [(17.3, 0.2), (17.75, 0.45), (17.75, 3.95), (17.35, 4.45), (11.9, 4.45), (11.8, 4.2)], "black", (36, 0.75, 0.45, 3.95, "flat"), at=at, axis="-y", bevel=0.12)
    m.turn([(11.7, 4.2), (11.65, 5.0), (11.4, 5.25), (7.1, 5.25), (7.0, 5.0)], "black", at=at, axis="-y", bevel=0.1, marks=0.2)
    m.mesh(place(flat(disc(7.05, inner=3.7), print=False), at=(0, floor - 5.2, AXLE), axis="-y"), "skin")
    m.turn([(3.95, 5.1), (3.9, 5.5), (3.65, 5.6), (3.3, 5.5), (3.1, 5.2)], "bright", at=at, axis="-y", bevel=0.08, marks=0.1, segments=40)
    if m.hero:
        for turns, first, zone in ((range(0, 7), 5.0, "turned"), (range(6, 17), 5.0, "steelbrown")):
            m.turn([((3.0, 2.5)[i % 2], first - 0.36 * i) for i in turns], zone, at=at, axis="-y", bevel=0, smooth=20, segments=36, shade="point")
        m.turn([(2.9, -0.8), (0, -0.8)], "void", at=at, axis="-y", bevel=0, segments=20)
    else:
        m.turn([(3.2, 5.0), (0, 5.0)], "matte", at=at, axis="-y", bevel=0)
    face = floor - 4.48
    print2d = lambda shape, zone: m.mesh(place(shape, at=(0, face, AXLE), axis="-y"), zone, shade="point", seen="hero")
    print2d(ring_text(engraved("MADE IN JAPAN", 2.45, 0.34, spacing=0.3), 14.1, at_angle=-89), "void")
    for text, a in (("C", 34.4), ("O", 148.2)):
        print2d(ring_text(engraved(text, 2.4, 0.34), 14.25, at_angle=a), "ink")
    for a0, a1, barb in ((86, 45.5, 53.5), (99, 139, 130.4)):
        points = [(14.35 * math.cos(math.radians(a)), 14.35 * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 12)]
        tip = (15.7 * math.cos(math.radians(barb)), 15.7 * math.sin(math.radians(barb)))
        print2d(flat(sg.LineString([*points, tip]).buffer(0.17, 3, join_style=2)), "ink")
    # Small plate with a rivet, and the foot that lifts the front: a tray of pressed steel
    m.add(block(-7.35, 7.35, 5.7, floor + 0.2, 8, 22.6), "black")
    m.turn([(2.62, 0), (2.62, 0.3), (2.4, 0.42), (0, 0.45)], "turned", at=(0, 5.7, 19.15), axis="-y", bevel=0.05, marks=0.2, segments=36)
    tray(m)


def tray(m):
    outside = [(s * x, y, z) for s in (-1, 1) for x, y, z in ((6.45, 5.95, 23.4), (6.45, 5.2, 23.4), (7.0, 5.7, 45.0), (7.35, 1.75, 45.4))]
    shape = hull(outside)
    shape = soft(shape, [e for e in shape.edges() if e.center().Z > 40 and e.center().Y > 5], 1.1)
    inner = hull([(s * x, y, z) for s in (-1, 1) for x, y, z in ((5.6, 5.0, 24.0), (5.6, 3.5, 24.0), (6.2, 4.75, 44.2), (6.55, 0.5, 44.5))])
    window = block(-3.3, 3.3, 0, 10, 37.4, 42.4)
    m.add(shape - inner - window, "black")


def scale_plate():
    """Outline of the depth of field scale in (z, y): a disc whose upper part is wider."""
    y, z = DIAL
    lobe = sg.Polygon([(z + 18, y), *arc(z, y, 24.7, 42, 137.5, 24), (z - 18.3, y + 14), (z - 18.3, y)])
    return sg.Point(z, y).buffer(20.1, 32).union(lobe).intersection(sg.box(-50, 0, 35.15, 200))


def frame(half, back, front, r, bow=0.0, steps=5):
    """Corner points of a rounded rectangle in (x, z), always the same number of them. bow bends its front outward."""
    steps = 2 if kit._shelf else steps
    out = []
    for cx, cz, start in ((half - r, front - r, 0), (-half + r, front - r, 90), (-half + r, back + r, 180), (half - r, back + r, 270)):
        out += [(cx + r * math.cos(math.radians(start + a)), cz + r * math.sin(math.radians(start + a))) for a in np.linspace(0, 90, steps + 1)]
        if start == 0:
            out += [(x, front) for x in np.linspace(half - r, r - half, 10 if steps > 2 else 3)[1:-1]]
    return [(x, z + bow * (1 - (x / half) ** 2)) if z > front - 0.01 else (x, z) for x, z in out]


def loft(rings, smooth=30):
    """A skin over outlines in (x, z) that lie above each other: (points, height), from the foot up or inward."""
    loops = [np.column_stack([np.array(p)[:, 0], np.full(len(p), y), np.array(p)[:, 1]]) for p, y in rings]
    quads = np.concatenate([np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1) for a, b in zip(loops, loops[1:])])[:, ::-1]
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], smooth)


def glass(m, spec, radius, bulge):
    """
    A front element whose inside is drawn larger than the opening. The next element of these
    lenses is nearly as wide as the front one, wider than the shader would draw it.
    """
    m.glass.append(spec)
    zone = f"glass{len(m.glass) - 1}"
    m.zones[zone] = "glass"
    rings = 10 if m.hero else 3
    profile = [(radius * i / rings, bulge * (1 - (i / rings) ** 2)) for i in range(rings, -1, -1)]
    m.mesh(place(lathe(profile, segments=72 if m.hero else 24, bevel=0, smooth=180), at=spec.at), zone, shade="point")


def disc(radius, at=(0.0, 0.0), inner=0.0, segments=48):
    """A flat disc or ring, with few corners on the small version."""
    return disc2d(radius, at, inner, segments if not kit._shelf else 5 if radius < 12 else 8)


def raised(shape, height):
    """Letters stand out when the camera is lifted. On the rack only their faces are left."""
    return pressed(shape, [(0, 0), (height, 0)]) if not kit._shelf else place(flat(shape.simplify(0.09), print=False), at=(0, 0, height))


def cog(count, radius, depth, kind="v"):
    """Outline of a toothed wheel."""
    shapes = {"v": [(0, 1), (0.5, 0)], "flat": [(-0.3, 1), (0.22, 1), (0.34, 0), (0.58, 0)], "round": [(-0.3, 0.72), (-0.12, 1), (0.12, 1), (0.3, 0.72), (0.5, 0)]}
    points = [(2 * math.pi * (i + t) / count, radius - depth * (1 - h)) for i in range(count) for t, h in shapes[kind]]
    return sg.Polygon([(r * math.cos(a), r * math.sin(a)) for a, r in points])
