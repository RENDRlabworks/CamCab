"""
Rolleiflex 2.8F with Planar 80 mm f/2.8 (1960), black leather and chrome, with the hood closed.

Measured from p00 (three quarter view from the front) and from six studio views of another copy
(shop-2-1 to shop-2-6: both sides, back, base and hood), solved together. Lettering of the lenses
from the close-ups shop-1-7 and shop-2-7.
"""

from dataclasses import replace

from kit import *
from kit import _divide
from parts import *
from scipy.interpolate import CubicSpline, PchipInterpolator
from strokes import GLYPHS, brush

GLYPHS.setdefault("&", (0.6, [[(0.6, 0), (0.13, 0.62), ("arc", 0.27, 0.79, 0.17, 0.21, 205, -25), (0.1, 0.42), ("arc", 0.24, 0.24, 0.24, 0.24, 140, 325), (0.58, 0.44)]]))

# Names of the maker and of the model live in zones of their own, so the app can hide them:
# "inkmaker*" and "markmaker*" say who made it, "inkmodel*" and "markmodel*" which model it is.
ZONES = {
    "trim": "chrome#e0dfe4",
    "bright": "chrome-bright#cdcdd6",
    "turned": "chrome-turned#9c9ca0",
    "black": "satin-black#292530",
    "gloss": "enamel-new~0.59#100b11",
    "crackle": "plastic#141415",
    "skin": "pebbled@1.12*0.42#322f34",
    "dark": "matte-black#29272c",
    "void": "void",
    "worn": "enamel-new~0.72#100b11",
    "bare": "aluminium#958783",
    "barebrass": "aluminium#b98e62",
    "plate": "leatherette#423f44",
    "cells": "cell#465064",
    "deck": "chrome-clean#d4d4da",
    "steel": "steel",
    "funnel": "lens-black",
    "gold": "brass",
    "clear": "cell#a19ea4",
    "smoke": "cell#55534c",
    "white": "enamel-white",
    "paper": "ink-white#e4e2e8",
    "table": "ink-black#424044",
    "ink": "ink-white",
    "inktop": "ink-white",
    "inkdark": "ink-black",
    "inkred": "ink-red",
    "inkgrey": "ink-grey",
    "inkgold": "ink-gold#8f7f63",
    "inkbrass": "ink-gold#b57a3a",
    "tableink": "ink-white",
    "tabledark": "ink-black",
    "markmaker": "chrome-clean",
    "inkmaker": "ink-white",
    "inkmakerring": "ink-black",
    "inkmakerlens": "ink-white",
    "inkmodel": "ink-white",
    "inkmodellens": "ink-white",
}

FACTORY = "two-tone"
ROLES = {
    "metal": ["trim", "deck"],
    "base": ["black", "crackle"],
    "ink": ["inkdark", "inktop", "inkmakerring", "inkmodel"],
    "skin": ["skin"],
    "barrel": [],
    "barrel-ink": ["inkmakerlens", "inkmodellens"],
}

SIDE = 39.05  # half the width of the body
FRONT, BACK = 37.2, -36.5
FLOOR, DECK = 1.6, 123.1  # underside of the back, top of the body
BOARD = 52.2  # leather of the front standard
VIEW, TAKE = (0.0, 96.03), (0.0, 49.13)
NAME = 46.6  # front of the housing that carries the name
FEET = 1.65  # how far the feet reach below the zero of these measurements


def build(m):
    shell(m)
    back(m)
    base(m)
    hood(m)
    name_housing(m)
    standard(m)
    casting(m)
    display(m)
    lenses(m)
    wheels(m)
    release(m)
    for s in (-1, 1):
        strap_rail(m, s)
    focus_knob(m)
    speed_dial(m)
    film_knobs(m)
    crank_side(m)
    stand(m, FEET)
    if not m.hero:
        m.parts[:] = [p for p in m.parts if np.linalg.norm(np.ptp(p.v, axis=0)) > 4.5 and not p.zone.startswith(("ink", "tableink", "tabledark"))]


def stand(m, height):
    """Everything above is measured from the lower edge of the front. This puts the feet on y = 0."""
    for part in m.parts:
        part.v = part.v + [0, height, 0]
        if part.turned:
            at, *rest = part.turned
            part.turned = (at + [0, height, 0], *rest)
    m.glass[:] = [replace(g, at=(g.at[0], g.at[1] + height, g.at[2])) for g in m.glass]


# -- Shapes ----------------------------------------------------------------

mirror = lambda shape: shapely.affinity.scale(shape, -1, 1, origin=(0, 0))
mirror_z = lambda shape: shapely.affinity.scale(shape, 1, -1, origin=(0, 0))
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


def spread(text, height, stroke, width, **style):
    """Engraved words with the letters spaced out to a given width."""
    a, b = (np.ptp(np.array(engraved(text, height, stroke, spacing=s, **style).bounds)[[0, 2]]) for s in (0.2, 0.6))
    return engraved(text, height, stroke, spacing=0.2 + 0.4 * (width - a) / (b - a), **style)


def eased(profile, by):
    """Cuts every corner of an (r, z) profile with one small facet."""
    p = [np.array(q[:2], float) for q in profile]
    out = [p[0]]
    for a, b, c in zip(p, p[1:], p[2:]):
        ab, bc = b - a, c - b
        la, lc = np.linalg.norm(ab), np.linalg.norm(bc)
        cut = min(by, la * 0.45, lc * 0.45)
        out += [b] if ab @ bc / la / lc > 0.9 or cut < 0.01 else [b - ab / la * cut, b + bc / lc * cut]
    return [tuple(q) for q in [*out, p[-1]]]


def spin(m, profile, zone, at=(0, 0, 0), axis="z", ease=0.12, **options):
    """A small turned part. Its corners are one facet each, shaded as if they were round."""
    m.turn(eased(profile, ease) if m.hero else profile, zone, at=at, axis=axis, bevel=0, smooth=50, **options)


def scuffed(m, profile, at, seed, zone="bare", axis="-x", ragged=0.45):
    """Bare metal on the rim of a turned part. It follows the profile from the crisp end to a ragged one, where paint is left."""
    p = np.array(profile, float)
    count, steps = (300, 7) if m.hero else (32, 1)
    a = np.linspace(0, 2 * np.pi, count + 1)
    random = np.random.default_rng(seed)
    waves = sum(random.uniform(0.5, 1.0) / k**0.55 * np.sin(k * a + random.uniform(0, 6.28)) for k in (1, 2, 3, 5, 8, 13, 21, 34, 47))
    reach = 1 - ragged * np.clip(0.5 + 0.32 * waves, 0, 1)
    long = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    along = np.clip(np.linspace(0, 1, steps + 1)[None, :] * reach[:, None], 0.0, 1.0) * long[-1]
    r, z = (np.interp(along, long, p[:, k]) for k in range(2))
    dr, dz = (np.interp(along + 0.12, long, p[:, k]) - np.interp(along - 0.12, long, p[:, k]) for k in range(2))
    size = np.maximum(np.hypot(dr, dz), 1e-9)
    nr, nz = -dz / size, dr / size
    lift = 0.02
    c, s = np.cos(a)[:, None], np.sin(a)[:, None]
    v = np.stack([(r + nr * lift) * c, (r + nr * lift) * s, z + nz * lift], -1).reshape(-1, 3)
    n = np.stack([nr * c, nr * s, nz], -1).reshape(-1, 3)
    i = np.arange((count + 1) * (steps + 1)).reshape(count + 1, steps + 1)
    f = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    q = v[f]
    turned_round = (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * n[f].mean(1)).sum(1) < 0
    f[turned_round] = f[turned_round][:, ::-1]
    m.mesh(place((v, n, f), at=at, axis=axis), zone, shade="point")


def coarse(m, profile, keep):
    """The profile itself, or for the rack only those of its points."""
    return profile if m.hero else [profile[i] for i in keep]


def pad(m, r, at, axis="z", zone="skin", inner=0.0, segments=36):
    """A round piece of leather let into a knob."""
    rings = [(r, 0), (r - 0.7, 0), *([(inner + 0.6, 0), (inner, 0)] if inner else [(0, 0)])]
    m.turn(rings, zone, at=at, axis=axis, bevel=0, marks=0, segments=segments)


def drape(shape, height, lift=0.04, reach=1.0):
    """A flat shape drawn in (x, z), laid over a surface that faces up and whose height depends on z."""
    v, _, f = flat(shapely.segmentize(mirror_z(shape), reach), print=False)
    v, f = _divide(v, f, reach)
    x, z = v[:, 0], -v[:, 1]
    slope = (height(z + 0.05) - height(z - 0.05)) / 0.1
    n = np.column_stack([np.zeros(len(z)), np.ones(len(z)), -slope])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.column_stack([x, height(z), z]) + n * lift, n, f


def bent(shape, thick, edge, height, slope, reach=2.0):
    """A part cut from sheet and then bent: its front lies at height(y) and slope(y) is how fast that rises."""
    v, n, f = slab(shapely.segmentize(shape, reach), thick, edge=edge, steps=3)
    vn, f = _divide(np.hstack([v, n * 1e-3]), f, reach)
    v, n = vn[:, :3].copy(), vn[:, 3:] * 1e3
    n = np.column_stack([n[:, 0], n[:, 1] - slope(v[:, 1]) * n[:, 2], n[:, 2]])
    v[:, 2] += height(v[:, 1]) - thick
    return v, n / np.linalg.norm(n, axis=1, keepdims=True), f


AXIS = {1: "x", -1: "-x"}


def beside(m, mesh, s, x, zone, at=(0.0, 0.0), turn=0.0, **options):
    """Puts something that faces +Z on a side of the body, x from the middle. at is (z, y). s is 1 for the focusing knob, -1 for the crank."""
    m.mesh(place(mesh, at=(s * x, at[1], at[0]), axis=AXIS[s], turn=turn), zone, **options)


def seen(shape, s):
    """A shape drawn in (z, y), as someone sees it who looks at that side."""
    return mirror(shape) if s > 0 else shape


def sheet(shape, s, x0, x1):
    """A solid for one of the sides, drawn in (z, y), from x0 to x1 away from the middle."""
    return extrude(solid2d(shape, Plane(origin=(s * x0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))), amount=x1 - x0, dir=(s, 0, 0))


def outer_edges(part, s, x):
    return [e for e in part.edges() if abs(e.bounding_box().min.X - s * x) < 0.02 and abs(e.bounding_box().max.X - s * x) < 0.02]


# -- Body ------------------------------------------------------------------


def shell(m):
    # What shows between the side plates and the back: black, with a slope along the upper rear edge
    core = sg.Polygon([(-33.7, 5.0), (36.9, 5.0), (36.9, DECK - 0.1), (-31.2, DECK - 0.1), (-34.8, 119.4), (-34.8, 60)])
    core = core.difference(sg.box(-40, 0, -23.8, 14.5).difference(sg.Point(-23.8, 14.5).buffer(9.6, 14)))
    m.add(sheet(rough(m, core), -1, 38.5, -38.5), "gloss")
    front = face_on(rounding(sg.box(-38.15, 2.95, 38.15, DECK + 9), 1.8).intersection(sg.box(-50, 0, 50, DECK - 0.05)), 36.5, FRONT)
    m.add(soft(front, [e for e in front.edges() if e.center().Z > FRONT - 0.01], 0.3) if m.hero else front, "crackle")
    # Side plates: a chrome rim around the leather
    for s in (-1, 1):
        rim = sg.box(-29.8, 10.0, FRONT + 0.05, DECK + 0.1)
        rim = rim.difference(sg.box(-30, 9, -23.3, 16.5).difference(sg.Point(-23.3, 16.5).buffer(6.5, 14)))
        field = sg.box(-28.45, 11.2, 35.9, 121.8)
        field = rounding(field, 0.8).difference(sg.box(-29, 11, -23.4, 16.2).difference(sg.Point(-23.4, 16.2).buffer(5.05, 12)))
        if s < 0:  # the grip of the crank rests in this corner
            corner = sg.Point(-18.7, 20.1).buffer(6.6, 14).union(sg.box(-29, 11, -16.4, 20.1)).union(sg.box(-29, 11, -22, 24.2))
            field = rounding(field.difference(hollows(corner, 1.0)), 0.8)
        plate = sheet(rough(m, rim.difference(field), 0.25), s, 38.0, SIDE)
        m.add(soft(plate, outer_edges(plate, s, SIDE), 0.18) if m.hero else plate, "trim")
        if s < 0:
            field = field.difference(sg.Point(22.4, 91.3).buffer(4.4, 14))
        m.add(sheet(rough(m, field.buffer(-0.05), 0.25), s, 38.0, SIDE - 0.05), "skin")


def back(m):
    """The back and the floor swing open together: one bent sheet with a chrome rim, black sides, and one piece of leather around the bend."""

    def bend(half, low, high, rear, front, r):
        part = block(-half, half, low, high, rear, front)
        return soft(part, [e for e in part.edges() if abs(e.center().Y - low) < 0.01 and abs(e.center().Z - rear) < 0.01], r)

    # Seen from the leather outwards: a rolled rim, a crease, a narrow lip, and then the black side
    top, lip, roll = 119.0, 37.9, 1.5
    door = bend(lip, FLOOR, top, BACK, 34.9, 13.0) - bend(45, 5.25, 130, -34.6, 45, 11.0)
    door = soft(door, [e for e in door.edges() if e.center().Z < 34 and (abs(abs(e.center().X) - lip) < 0.02 or abs(e.center().Y - top) < 0.02) and (e.center().Z < BACK + 0.01 or e.center().Y < FLOOR + 0.01 or (e.center() - Vector(e.center().X, FLOOR + 13, BACK + 13)).length > 11.6 and e.center().Z < -24 and e.center().Y < 10)], roll)
    m.add(door, "trim")
    edge = bend(39.0, 3.6, top, -34.95, 34.9, 12.0) - bend(45, 5.25, 130, -34.6, 45, 11.0) - block(-lip + 0.3, lip - 0.3, -5, 130, -45, 45)
    m.add(soft(edge, [e for e in edge.edges() if abs(abs(e.center().X) - 39.0) < 0.02 and (e.center().Z < -34.94 or e.center().Y < 3.61)], 0.25), "trim")
    side = bend(38.94, 5.15, top, -34.7, 34.9, 11.1) - bend(45, 9.7, 130, -30.4, 45, 6.6)
    m.add(side, "gloss")
    wide, high = 35.85, 114.1
    leather = bend(wide, FLOOR - 0.15, high, BACK - 0.15, 30.4, 13.1) - bend(45, FLOOR + 0.5, 130, BACK + 0.5, 45, 12.5)
    leather = soft(leather, [e for e in leather.edges() if abs(abs(e.center().X) - wide) < 0.02 and e.center().Y > high - 0.1 and abs(e.bounding_box().size.Z) > 0.3], 3.0)
    leather = soft(leather, [e for e in leather.edges() if abs(abs(e.center().X) - wide) < 0.02 and e.center().Z > 30.3 and abs(e.bounding_box().size.Y) > 0.3], 1.5)
    m.add(leather, "skin")
    exposure_table(m)


def exposure_table(m):
    """What light value belongs to which stop and time."""
    x, y, z = 0.0, 82.1, BACK
    frame = slot2d(48.9, 41.7, 0.5).difference(slot2d(46.5, 39.6, 0.2))
    m.mesh(place(slab(frame, 1.1, edge=0.35), at=(x, y, z), axis="-z"), "trim", shade="point")
    lay = lambda shape, u, v, zone, lift, **o: m.mesh(label(move(shape, u, v), (0, 0, z - lift), "-z"), zone, **o)
    lay(sg.box(-23.3, 62.25, 23.3, 101.95), 0, 0, "paper", 0.5)
    lay(sg.box(-16.2, 62.4, 23.2, 97.1), 0, 0, "table", 0.54)
    lay(sg.box(-22.9, 97.0, -16.2, 97.2), 0, 0, "tabledark", 0.54)
    if not m.hero:
        return
    columns = [-13.75, -8.75, -3.9, 1.15, 6.15, 11.0, 16.1, 21.0]
    text = lambda t, h, w: engraved(t, h, w, spacing=0.2, steps=3)
    for u, t in zip(columns, ("2,8", "3,5", "4", "5,6", "8", "11", "16", "22")):
        lay(text(t, 2.3, 0.2), u, 99.4, "tabledark", 0.54)
    lay(text("f:", 2.3, 0.2), -19.4, 99.4, "tabledark", 0.54)
    first = [3, 3.5, 4, 5, 6, 7, 8, 9]
    for row, t in enumerate(("1sec", "1/2", "1/4", "1/8", "/15", "/30", "/60", "125", "250", "500")):
        v = 94.8 - 3.36 * row
        shape = text(t, 2.2, 0.2)
        lay(move(shape, -shape.bounds[2]), -16.75, v, "tabledark", 0.54)
        for u, n in zip(columns, first):
            lay(text(f"{n + row:g}".replace(".", ","), 2.1, 0.32), u, v, "tableink", 0.59)


# -- Underneath ------------------------------------------------------------


def base(m):
    for x in (-31.0, 31.4):
        for z in (26.5, -19.6):
            spin(m, coarse(m, [(3.8, 0), (3.8, 0.75), (2.0, 0.95), (2.0, 2.0), (1.7, 2.7), (1.1, 3.1), (0, 3.2)], (0, 1, 2, 4, 6)), "steel", at=(x, FLOOR - 0.05, z), axis="-y", ease=0.15, marks=0.15, segments=28)
    # Disc that locks the back, with the tripod bush in the middle
    z = -3.2
    at = (0, FLOOR - 0.1, z)
    m.turn([(20.4, 0.08), (18.0, 0.08)], "void", at=at, axis="-y", bevel=0, seen="hero", segments=72)
    spin(m, [(19.4, 0), (19.4, 0.9), (18.9, 1.1), (18.9, 1.9), (18.5, 2.3), (13.35, 2.3)], "deck", at=at, axis="-y", marks=0.4, segments=96)
    m.turn([(13.4, 2.15), (11.3, 2.15)], "dark", at=at, axis="-y", bevel=0, segments=72)
    if not m.hero:
        return
    m.turn([(11.35, 2.1), (11.35, 2.3), (8.8, 2.3), (8.8, 2.1)], "deck", at=at, axis="-y", bevel=0, marks=0.4, segments=72)
    m.turn([(8.85, 2.15), (6.4, 2.15)], "dark", at=at, axis="-y", bevel=0, segments=72)
    spin(m, [(6.5, 1.0), (6.5, 2.35), (6.2, 2.45), (4.9, 2.45), (4.5, 2.1), (4.5, -3.2), (0, -3.2)], "steel", at=at, axis="-y", ease=0.08, marks=0.6, segments=48)
    for k in range(4):
        m.turn([(4.5, 1.2 - k * 0.8), (4.05, 0.85 - k * 0.8), (4.5, 0.5 - k * 0.8)], "steel", at=at, axis="-y", bevel=0, seen="hero", marks=0, segments=24)
    m.mesh(place(flat(turned(slot2d(13.0, 1.4, 0.1), -25).difference(disc2d(4.45, segments=16)), print=False), at=(0, at[1] - 2.48, z), axis="-y"), "void", shade="point", seen="hero")
    arrow = sector(14.75, 15.25, 72, 101).union(sg.Polygon([(-2.4, 16.2), (-5.6, 14.2), (-2.3, 13.85), (-3.0, 15.0)]))
    m.mesh(place(flat(arrow), at=(0, at[1] - 2.33, z), axis="-y"), "inkdark", shade="point")
    latch(m)


def latch(m):
    """Slider that frees the disc, and the lip that hooks over the front."""
    y = FLOOR - 0.1
    frame = rounding(sg.box(-8.3, 12.6, 8.3, 27.3), 0.4).difference(slot2d(11.6, 10.4, 0.3, at=(0, 19.9))).difference(sg.Point(0, -3.2).buffer(19.0, 32))
    m.mesh(place(slab(frame, 2.4, edge=0.25), at=(0, y, 0), axis="-y"), "trim")
    m.mesh(place(grooves(11.4, 10.3, 1.05, 0.5), at=(0, y - 1.0, 19.9), axis="-y"), "dark")
    m.turn(beehive(2.6, 1.4, 4, tip=0.35), "bright", at=(0, y - 1.9, 24.6), axis="-y", bevel=0, segments=28)
    # The lip: thin at its hinge, with a thick rounded nose in front of the body. It sits a little to one side
    x = -1.2
    lip = move(rounding(hollows(both([(0, 27.4), (7.5, 27.4), (7.3, 31.0), (6.8, 35.0), (6.8, 38.5), (7.2, 42.0), (7.8, 45.0), (7.9, 48.2), (0, 48.2)]), 6.0), 0.4), x, 0)
    inset = move(hollows(both([(0, 28.6), (6.2, 28.6), (6.1, 32), (5.75, 36), (5.8, 39), (6.15, 42.6), (6.7, 45.5), (6.75, 50), (0, 50)]), 6.0), x, 0)
    line = [(26, 0.65), (34.5, 0.45), (40, -0.4), (43.3, -1.15), (45.6, -1.5)]
    under = PchipInterpolator(*zip(*line))
    nose = np.array([(43.3, -1.15), (45.6, -1.5), (46.8, -1.0), (47.4, -0.1), (47.5, 0.95), (47.0, 2.1), (45.8, 2.9), (43.5, 3.1)])
    nose = CubicSpline(np.linspace(0, 1, len(nose)), nose)(np.linspace(0, 1, 22))
    side = sg.Polygon([(26, 2.35), *line[:3], *nose, (40, 2.9), (37.7, 2.6), (37.0, 2.35)])
    z = np.linspace(28, 42.4, 6)
    hollow = sg.Polygon([(28, -3), (50, -3), (50, 0.9), (47.0, 0.9), (45.2, 0.7), (43.6, 0.1), *[(q, float(under(q)) + 0.45) for q in z[::-1]]])
    solid = plan(lip.simplify(0.02), -3, 6) & sheet(side, 1, -14, 14)
    m.add(solid - (plan(inset.simplify(0.02), -3, 2.2) & sheet(hollow, 1, -14, 14)), "trim")
    v, n, f = drape(inset.intersection(sg.box(-20, 20, 20, 42.3)).buffer(-0.05).simplify(0.03), lambda q: under(q) + 0.2, lift=0, reach=4.0)
    m.mesh((v, -n, f[:, ::-1]), "skin")
    top = lambda q: np.interp(q, [36, 37.7, 40, 43.5, 45.8, 47.0, 47.5], [2.35, 2.6, 2.9, 3.1, 2.9, 2.1, 0.9])
    for k in range(5):
        u = np.linspace(-6.2, 6.2, 13)
        arc = move(sg.LineString(np.column_stack([u, 46.4 - 1.1 * k - u * u / 34])).buffer(0.09, 2), x, 0)
        m.mesh(drape(arc, top, lift=0.07), "void", shade="point", seen="hero")
    # Bracket on the body that it hooks into
    bracket = sg.Polygon([(-9.4, 2.4), (6.9, 2.4), (6.0, 3.6), (4.2, 6.0), (2.6, 7.4), (-4.8, 7.4), (-6.5, 6.0), (-8.4, 3.6)])
    m.mesh(place(slab(hollows(bracket, 1.5), 0.9, edge=0.2), at=(0, 0, FRONT)), "trim")
    m.mesh(place(screw(1.0, height=0.3, turn=70), at=(-1.4, 5.4, FRONT + 0.85)), "bright", shade="point")


def core():
    """Outline of what stands up from the front panel: the shutter, the tube above it and the seats of the two wheels."""
    wheels = [sg.Point(s * 23.7, 72.95).buffer(9.0, 24) for s in (-1, 1)]
    return hollows(shapely.ops.unary_union([sg.Point(*VIEW).buffer(22.7, 48), sg.Point(*TAKE).buffer(31.3, 48), *wheels]), 9.0).simplify(0.02)


def skirt():
    """How far the casting reaches over the front panel. The leather starts there."""
    return housing().union(core().buffer(1.6, 12).intersection(sg.box(-60, 0, 60, VIEW[1]))).buffer(0)


def casting(m):
    """The black casting around the lenses. Its walls run out into the panel in a soft hollow."""
    shape, top = rough(m, core(), 0.2), 59.6
    window = sg.box(-9.0, VIEW[1] + 15, 9.0, 130)  # the roof is a part of its own
    m.mesh(place(flat(shape.difference(window), print=False), at=(0, 0, top)), "gloss")
    fall = [(0.0, 0.0), (0.4, 0.1), (0.75, 0.45), (0.95, 1.1), (1.05, 5.2), (1.2, 6.3), (1.5, 7.0), (2.1, 7.35), (8.5, 7.45)]
    d, h = (np.array(q) for q in zip(*fall))
    line = PchipInterpolator(d, h)
    d, h = (d, h) if m.hero else (d[[0, 3, 4, 8]], h[[0, 3, 4, 8]])
    edge = skirt().buffer(0.4).intersection(outline(-1.1)).difference(window)
    around_it = shape.exterior
    turn = 1 if shapely.is_ccw(around_it) else -1
    for a, b in zip(d, d[1:]):
        ring = shape.buffer(b, 12).difference(shape.buffer(a, 12) if a else shape).intersection(edge)
        if ring.area < 0.5:
            continue
        v, _, f = flat(shapely.segmentize(rough(m, ring), 3.0 if m.hero else 9.0), print=False)
        points = [sg.Point(q) for q in v[:, :2]]
        s = np.array([around_it.project(p) for p in points])
        ahead, behind = (np.array([around_it.interpolate(q % around_it.length).coords[0] for q in s + e]) for e in (0.3, -0.3))
        along = ahead - behind
        away = np.column_stack([along[:, 1], -along[:, 0]]) * turn / np.linalg.norm(along, axis=1, keepdims=True)
        out = np.clip([shape.distance(p) for p in points], 0, 8.5)
        n = np.column_stack([away * line(out, 1)[:, None], np.ones(len(v))])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        m.mesh((np.column_stack([v[:, :2], top - line(out)]), n, f), "gloss")


# -- Hood ------------------------------------------------------------------


def hood(m):
    # Its base, in steps
    slope = [(38.4, DECK - 0.2, 38.0), (37.5, 124.3, 37.0), (37.5, 126.2, 37.0)]
    step = hull([(sx * x, y, z) for x, y, front in slope for sx in (-1, 1) for z in (-31.0 - (0.0 if y > 124 else 0.6), front)])
    m.add(soft(step, edges_at(step, 126.2), 0.4), "crackle")
    wall = block(-36.9, 36.9, 126.0, 133.6, -32.6, 35.6)
    m.add(soft(wall, [e for e in wall.edges() if abs(e.center().Y - 129.8) < 0.1], 1.6), "crackle")
    bead = block(-37.85, 37.85, 132.1, 133.5, -33.3, 35.9)
    bead = soft(bead, [e for e in bead.edges() if abs(e.center().Y - 132.8) < 0.1], 1.4)
    m.add(soft(bead, [*edges_at(bead, 132.1), *edges_at(bead, 133.5)], 0.55) if m.hero else bead, "black")
    # Plate that holds the hood at the back
    m.mesh(place(slab(slot2d(5.6, 6.4, 0.6), 0.5, edge=0.2), at=(3.1, 128.2, -32.6), axis="-z"), "black")
    m.mesh(place(screw(0.8, slot=False, height=0.3, dome=0.2), at=(3.4, 127.0, -33.05), axis="-z"), "bright", shade="point")
    # Lid
    half = 38.0
    lid = block(-half, half, 134.0, 147.0, -33.7, 38.2)
    for y, z, r in ((134, 38.2, 6.0), (147, 38.2, 5.0), (147, -33.7, 2.6)):
        lid = soft(lid, [e for e in lid.edges() if abs(e.center().Y - y) < 0.02 and abs(e.center().Z - z) < 0.02 and abs(e.center().X) < 0.1], r)
    loop = [e for e in lid.edges() if abs(abs(e.bounding_box().min.X) - half) < 0.02 and abs(abs(e.bounding_box().max.X) - half) < 0.02 and e.center().Y > 134.1]
    m.add(soft(lid, loop, 1.7), "black")
    m.add(block(-36.8, 36.8, 133.3, 134.4, -33.0, 34.0), "void")
    middle = 2.0
    on_top = lambda mesh, zone, y=146.95, **options: m.mesh(place(mesh, at=(0, y, 0), axis="y"), zone, **options)
    field = slot2d(64.2, 64.4, 3.2, at=(-0.3, -2.4))
    square = lambda size, r: slot2d(size, size + 0.2, r, at=(0, -middle))
    on_top(slab(field.difference(square(51.9, 3.6)), 0.3, edge=0.12), "skin")
    on_top(slab(square(52.0, 3.6).difference(square(50.0, 2.6)), 0.75, edge=0.2), "black")
    on_top(slab(square(51.4, 3.3).difference(square(50.4, 2.8)), 0.95, edge=0.15), "bright", shade="point")
    on_top(slab(square(50.3, 2.7).difference(square(46.3, 1.0)), 1.45, edge=0.7, steps=4), "black")
    on_top(slab(square(46.4, 1.0), 1.0, edge=0.1), "skin")
    emblem(m, middle)
    # Studs for the sports finder and its magnifier
    for x in (-28.4, 28.4):
        spin(m, [(2.45, 0), (2.45, 1.6), (2.2, 1.85), (1.6, 1.85), (1.3, 1.6), (1.3, 0.3), (0, 0.3)], "bright", at=(x, 147.1, 1.6), axis="y", marks=0.2, segments=28)
    spin(m, [(2.1, 0), (2.1, 1.4), (1.8, 1.7), (0, 1.8)], "bright", at=(-0.4, 147.1, -27.2), axis="y", ease=0.2, marks=0.2, segments=28)
    # Bars on the back of the lid
    for x in (25.1, -21.7):
        for y in (140.9, 136.9):
            m.mesh(place(slab(slot2d(15.7, 1.25, 0.15), 0.35, edge=0.12), at=(x, y, -33.65), axis="-z"), "bright", shade="point")
    # Ribbed sliders that open the lid, bent outward like a thumb rest
    ys = np.array([132.4, 131.4, 130.0, 128.4, 126.9, 125.4])
    xs = np.array([37.2, 38.2, 38.95, 39.6, 40.15, 40.55])
    out = PchipInterpolator(ys[::-1], xs[::-1])
    ridges = []
    for k in range(8):
        y0, y1 = 132.4 - 7.0 * k / 8, 132.4 - 7.0 * (k + 1) / 8
        ridges += [(float(out(y)) - 0.42 * math.sin(math.pi * (i / 4)), y) for i, y in enumerate(np.linspace(y0, y1, 5)[:-1])]
    grip = sg.Polygon([(36.5, 132.4), *ridges, (40.55, 125.4), (36.5, 125.4)])
    for s in (-1, 1):
        shape = grip if s > 0 else mirror(grip)
        m.mesh(place(slab(shape, 3.4, edge=0.12, steps=1), at=(0, 0, 18.8)), "black", shade="point")
        m.mesh(place(slab(mirror(shape), 3.4, edge=0.12, steps=1), at=(0, 0, 18.8), axis="-z"), "black", shade="point")


def emblem(m, middle):
    """Rollei, with the F and the H of its makers, in a triangle whose line runs on into the R. Traced from above."""
    at = lambda points: [((x - 520) / 40 - 0.45, (400 - y) / 40 - 0.45) for x, y in points]
    line = [(434, 206), (600, 202), (775, 199), (822, 218), (850, 258), (852, 312), (828, 358), (780, 412), (690, 512), (603, 606), (572, 634), (543, 642), (515, 632), (486, 606), (380, 505), (268, 402), (242, 356), (237, 300), (252, 252), (288, 220), (342, 208), (378, 224), (391, 254), (383, 284), (358, 302), (322, 304)]
    script = [
        [(296, 256), (311, 266), (311, 310), (308, 360)],
        [(352, 304), (372, 322), (390, 346), (412, 353), (432, 340)],
        [(498, 282), (470, 273), (438, 285), (427, 313), (438, 342), (466, 353), (494, 341), (505, 313), (498, 284), (512, 300), (536, 290), (554, 262), (553, 238), (540, 230), (528, 244), (526, 290), (534, 336), (556, 352), (580, 340), (600, 300), (612, 256), (608, 236), (596, 230), (584, 244), (582, 290), (590, 334), (610, 352), (636, 344), (668, 316)],
        [(640, 312), (676, 308), (706, 294), (706, 274), (684, 265), (654, 275), (638, 306), (646, 338), (676, 352), (712, 340), (738, 306), (752, 262), (750, 310), (758, 342), (776, 348), (794, 338), (806, 318)],
    ]
    straight = [
        [(406, 400), (408, 396), (522, 391), (517, 412)], [(424, 397), (418, 492)], [(406, 492), (430, 496)], [(424, 440), (476, 434)], [(478, 424), (474, 450)],
        [(580, 392), (580, 530), (522, 530)], [(564, 392), (598, 391)], [(684, 390), (680, 440), (668, 488)], [(668, 390), (692, 387)], [(658, 492), (684, 487)], [(580, 437), (680, 433)],
    ]
    curved = [[(528, 456), (508, 448), (494, 462), (502, 482), (524, 486), (500, 488), (480, 504), (484, 526), (508, 534), (524, 530)], [(530, 478), (528, 540), (534, 584), (548, 598), (566, 584)]]
    draw = lambda paths, width, smooth: [brush(at(p), width, smooth=smooth, steps=4) for p in paths]
    marks = shapely.ops.unary_union([*draw([line], 0.36, True), *draw(script, 0.3, True), *draw(straight, 0.3, False), *draw(curved, 0.28, True), sg.Point(*at([(753, 234)])[0]).buffer(0.22, 6)])
    plate = sg.Polygon(at([(300, 268), (786, 262), (545, 578)])).buffer(3.0, 16)
    m.mesh(place(slab(plate, 1.6, edge=0.9, steps=4), at=(0, 147.08, 0), axis="y"), "gloss")
    m.mesh(label(marks.simplify(0.01), (0, 148.7, 0), "y", turn=180), "markmaker", shade="point", seen="hero")


# -- Name plate ------------------------------------------------------------


def arch(x, middle, at25):
    """Height of the arches below the name, which follow the lens."""
    return middle - (middle - at25) * (x / 25.0) ** 2


def name_housing(m):
    tiers = 5
    for i in range(tiers) if m.hero else (0, 2, 4):
        half, z = 36.8 - 1.45 * i, NAME - 0.26 * (tiers - i)
        shape = rough(m, rounding(sg.box(-half, 119.5 + 0.25 * i, half, 140.7 - 0.12 * i), 4.5 - 0.35 * i))
        m.mesh(place(slab(shape.simplify(0.01), z - 40.5, edge=0.62, steps=2), at=(0, 0, 40.5)), "black")
    outer = rounding(sg.box(-36.8, 119.5, 36.8, 140.7), 4.5)
    m.add(face_on(rough(m, outer.buffer(-0.02)), 35.0, 41.0), "black")
    # Plate with its chrome frame
    curve = [(x, arch(x, 123.4, 121.9)) for x in np.linspace(0, 29.7, 16)]
    frame = rounding(both([*curve, (29.7, 139.2)]), 3.0)
    x = np.linspace(-25.4, 25.4, 33)
    band = sg.Polygon([*[(t, arch(t, 130.7, 129.1)) for t in x], (24.4, 128.4), *[(t, arch(t, 121.5, 119.5)) for t in x[::-1]], (-24.4, 128.4)]).buffer(0)
    ends = shapely.ops.unary_union([sg.Point(s * 26.0, 125.5).buffer(3.15, 32) for s in (-1, 1)])
    chrome = frame.difference(frame.buffer(-1.1, 12)).union(band.intersection(frame).difference(ends))
    window = both([*[(t, arch(t, 124.4, 123.05)) for t in np.linspace(0, 22.3, 12)], *[(t, arch(t, 129.7, 128.05)) for t in np.linspace(22.3, 0, 12)]])
    m.mesh(place(slab(rough(m, chrome.difference(window), 0.2), 0.75, edge=0.18), at=(0, 0, NAME - 0.4)), "trim", shade="point")
    m.mesh(place(flat(rough(m, frame.buffer(-0.5).difference(window.buffer(0.2))), print=False), at=(0, 0, NAME + 0.04)), "plate")
    m.mesh(place(flat(rough(m, window.buffer(0.3)), print=False), at=(0, 0, NAME - 0.9)), "void")
    for i in range(11):
        x = -20.25 + 4.05 * i
        m.mesh(place(pillow(3.95, 5.35, 1.3, n=9 if m.hero else 4), at=(x, (arch(x, 124.4, 123.05) + arch(x, 129.7, 128.05)) / 2, NAME - 0.85), turn=math.degrees(-math.atan(2 * 1.6 * x / 625))), "cells", shade="point")
    for s in (-1, 1):
        m.turn([(1.95, 0), (1.95, 2.4), (1.6, 2.75), (1.3, 2.75), (1.2, 2.3)], "bright", at=(s * 26, 125.5, NAME), bevel=0.12, marks=0.2)
        m.mesh(place(flat(disc2d(1.25), print=False), at=(s * 26, 125.5, NAME + 2.4)), "dark", shade="point")
    m.mesh(place(slab(rolleiflex(), 0.42, edge=0.14, steps=1) if m.hero else flat(rolleiflex().simplify(0.12), print=False), at=(0, 0, NAME + (0.0 if m.hero else 0.3))), "markmaker", shade="point")
    # On top
    top = 140.72
    for text, x, h, zone in (("DBP", -31.0, 1.9, "inktop"), ("DBGM", 17.2, 1.9, "inktop"), ("2,8 F 2417356", -6.0, 1.45, "inkmodel")):
        width = {"DBP": 7.2, "DBGM": 10.4}.get(text, 15.0)
        m.mesh(label(spread(text, h, 0.24, width), (x + width / 2 if text != "2,8 F 2417356" else 0.0, top, 42.8), "y", turn=180), zone, shade="point")


def pillow(width, height, bulge, n=9):
    """One clear cylinder of the light collector, rounded at its ends."""
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    z = bulge * np.sqrt(np.clip(1 - 0.94 * np.abs(u) ** 2.6, 0, 1)) * (1 - 0.5 * np.abs(v) ** 5)
    p = np.stack([u * width / 2, v * height / 2, z], -1)
    du, dv = np.gradient(p, axis=1), np.gradient(p, axis=0)
    normal = np.cross(du, dv)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    i = np.arange(n * n).reshape(n, n)
    f = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
    return p.reshape(-1, 3), normal.reshape(-1, 3), f


def rolleiflex():
    """The raised letters, each with its own place under the arch."""
    top, out = 136.5, []
    letters = (("R", -24.65, -19.9, 130.7), ("O", -18.3, -13.5, 131.8), ("L", -12.15, -9.1, 132.0), ("L", -8.0, -4.85, 132.3), ("E", -3.65, 0.1, 132.15), ("I", 2.6, 2.6, 132.15), ("F", 5.2, 8.85, 132.3), ("L", 10.2, 13.3, 131.8), ("E", 14.2, 17.8, 131.4), ("X", 19.7, 24.5, 130.8))
    for ch, x0, x1, y0 in letters:
        h, w = top - y0, x1 - x0
        q = lambda *points: [(x0 + 0.375 + a * (w - 0.75), y0 + 0.375 + b * (h - 0.75)) for a, b in points]
        arc = lambda cx, cy, rx, ry, a, b, n=20: [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in np.radians(np.linspace(a, b, n))]
        strokes = {
            "R": [q((0, 0), (0, 1)), q((0, 1), (0.55, 1), *arc(0.58, 0.745, 0.42, 0.255, 90, -90), (0, 0.49)), q((0.5, 0.49), (1, 0))],
            "O": [q(*arc(0.5, 0.5, 0.5, 0.5, 0, 360, 48))],
            "L": [q((0, 1), (0, 0), (1, 0))],
            "E": [q((1, 0), (0, 0), (0, 1), (1, 1)), q((0, 0.5), (0.86, 0.5))],
            "I": [[(x0, y0 + 0.375), (x0, top - 0.375)]],
            "F": [q((0, 0), (0, 1), (1, 1)), q((0, 0.5), (0.86, 0.5))],
            "X": [q((0, 0), (1, 1)), q((0, 1), (1, 0))],
        }[ch]
        out += [sg.LineString(s).buffer(0.375, 8) for s in strokes]
    return shapely.ops.unary_union(out)


# -- Front standard --------------------------------------------------------


def outline(grow=0.0):
    """The front panel: bowed below, sloping above."""
    low = [(x, 9.2 + x * x / 236) for x in np.linspace(0, 36.45, 20)]
    shape = both([*low, (36.45, 113.4), (34.75, 113.9), (31.4, 114.9), (25.2, 116.6), (16.0, 118.9), (8.0, 120.7), (0, 121.5)])
    return rounding(shape, 3.0).buffer(grow, 12)


def housing():
    """Outline of the black casting that carries the lenses and the wheels."""
    right = [(0, 60), (30, 60), (31.25, 58.6), (30.8, 62.1), (31.4, 64.8), (32.6, 67.4), (33.9, 70.9), (34.15, 73.5), (33.9, 76.2), (32.7, 79.2), (30.0, 82.3), (27.0, 85.0), (25.0, 88.5), (24.4, 92.0), (0, 92)]
    deck = both(right)
    return shapely.ops.unary_union([hollows(rounding(deck, 1.0), 2.0), sg.Point(*VIEW).buffer(24.0, 72), sg.Point(*TAKE).buffer(32.6, 72)])


def roof():
    """The flat part above the tube of the viewing lens, with the window that shows stop and time."""
    r, top = 24.0, 120.1 - VIEW[1]
    a = math.atan2(9.1, top) + math.acos(r / math.hypot(9.1, top))  # where the slopes meet the tube
    x, y = r * math.sin(a), VIEW[1] + r * math.cos(a)
    return sg.Polygon([(-9.1, 120.1), (9.1, 120.1), (x, y), (x - 4, y - 4), (4 - x, y - 4), (-x, y)])


def standard(m):
    shape = rough(m, outline(), 0.1)
    body = face_on(shape, 36.0, BOARD - 0.15)
    m.add(soft(body, [e for e in body.edges() if e.center().Z > BOARD - 0.16], 0.5) if m.hero else body, "gloss")
    gap = sg.box(-15.9, 100, 15.9, 130).difference(sg.MultiPoint([(-15.9, 118.25), (15.9, 118.25)]).buffer(0.62, 8))
    trim = shape.difference(shape.buffer(-1.2, 8)).difference(gap).simplify(0.01)
    m.mesh(place(slab(trim, 1.0, edge=0.3), at=(0, 0, BOARD - 0.3)), "trim")
    worn = shape.buffer(-1.25, 8).difference(shape.buffer(-1.55, 8)).intersection(sg.box(14, 80, 40, 130)).difference(gap.buffer(0.4))
    m.mesh(place(flat(worn, print=False), at=(0, 0, BOARD - 0.02)), "inkbrass")
    # A second line where the standard slides out of the body
    second = rough(m, outline(0.75).difference(outline(-0.25)).intersection(sg.box(-60, 0, 60, 115.8)).simplify(0.01))
    m.mesh(place(slab(second, 0.4, edge=0.12, steps=1), at=(0, 0, FRONT - 0.02)), "trim", seen="hero")
    m.mesh(place(flat(outline(0.05).difference(outline(-0.6)), print=False), at=(0, 0, FRONT + 0.05)), "void", seen="hero")
    # Leather
    field = shape.buffer(-1.75, 8).difference(skirt().buffer(0.25)).difference(roof().union(sg.Point(*VIEW).buffer(24.0, 72)).buffer(0.3))
    upper = field.intersection(sg.box(-40, 79.7, 40, 118))
    lower = field.intersection(sg.box(-40, 5, 40, 42.6)).difference(sg.box(-27.4, 5, -10.6, 26))
    for region in (upper, lower):
        for part in getattr(region, "geoms", [region]):
            if part.area > 4:
                m.mesh(place(slab(rounding(part, 0.3).simplify(0.015), 0.3, edge=0.1, steps=1), at=(0, 0, BOARD - 0.2)), "skin")
    mark = sg.Point(0, 0).buffer(1.85, 16).difference(sg.Point(0, 0).buffer(1.25, 16)).difference(sg.box(-0.75, -3, 0.75, 3)).union(sg.LineString([(0, 1.7), (0, -1.7)]).buffer(0.16, 3)).union(sg.Point(0, 0.0).buffer(0.38, 6))
    m.mesh(label(mark, (-12.9, 14.1, BOARD - 0.15), "z"), "ink", shade="point")
    # Eyelets in the body below it
    for s in (-1, 1):
        spin(m, [(2.1, 0), (2.1, 0.55), (1.9, 0.8), (1.25, 0.8), (1.1, 0.5), (1.1, 0.1), (0, 0.1)], "bright", at=(s * 22.8, 6.8, FRONT), marks=0.2, segments=28)
        m.mesh(place(flat(disc2d(1.05, segments=6), print=False), at=(s * 22.8, 6.8, FRONT + 0.14)), "void", shade="point")


def display(m):
    """Stop and time, read from above."""
    top, z1 = 120.1, 62.4
    solid = face_on(roof(), BOARD - 0.5, z1) + Pos(*VIEW, (BOARD - 0.5 + z1) / 2) * Cylinder(24.0, z1 - BOARD + 0.5)
    solid -= block(-4.65, 4.0, top - 2.2, top + 1, 52.9, 61.2)
    m.add(soft(solid, [e for e in solid.edges() if e.center().Z > z1 - 0.01], 0.3) if m.hero else solid, "gloss")
    m.mesh(place(flat(sg.box(-4.55, -61.1, 3.9, -53.0), reach=1.4, print=False), at=(0, top - 0.9, 0), axis="y"), "paper", shade="point")
    m.mesh(label(sg.box(-4.2, 56.85, 4.85, 57.15), (0, top - 0.88, 0), "y"), "inkgrey", shade="point")
    lay = lambda shape, x, z, zone, y: m.mesh(label(shape, (x, y, z), "y"), zone, shade="point")
    lay(engraved("2,8", 2.6, 0.32, spacing=0.12), -0.4, 59.0, "inkgrey", top - 0.87)
    lay(engraved("60", 2.4, 0.36, spacing=0.2), -0.6, 54.9, "inkred", top - 0.87)
    lay(lettering("f:", 2.9, "Jost", wght=420, steps=3), 7.0, 58.6, "ink", top)
    lay(lettering("t", 2.9, "Jost", wght=420, steps=3), -6.6, 55.8, "ink", top)
    for s in (-1, 1):
        m.mesh(place(screw(1.05, height=0.3, turn=40 * s), at=(s * 10.7, 118.35, 56.9), matrix=rotation(-52 * s, (0, 0, 1)) @ np.column_stack([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])), "black", shade="point")
    # Switch for the two kinds of flash
    x, y = -32.1, 102.9
    m.mesh(label(slot2d(2.2, 9.0, 0.6), (x + 0.6, y + 3.0, BOARD + 0.08), "z"), "void")
    at = (x, y, BOARD)
    m.turn([(1.7, 0), (1.7, 3.1), (0.9, 3.1)], "bright", at=at, bevel=0, segments=24)
    for z in (3.0, 5.3):
        m.turn([(1.5, z), (2.35, z + 0.15), (2.35, z + 1.55), (1.9, z + 1.75), (1.4, z + 1.75)], "bright", at=at, bevel=0, teeth=(24, 0.3, z + 0.2, z + 1.5, "v"), smooth=40)
    m.turn([(1.95, 4.7), (1.95, 5.5)], "dark", at=at, bevel=0, segments=20)
    m.mesh(place(flat(disc2d(1.35, segments=8), print=False), at=(x, y, BOARD + 7.08)), "dark", shade="point")


# -- Lenses ----------------------------------------------------------------


def lenses(m):
    x, y = TAKE
    m.turn(coarse(m, [(32.62, 53.2), (32.62, 58.6), (32.5, 59.6), (32.1, 60.6), (31.4, 61.4), (30.5, 61.85), (30.15, 61.85), (29.95, 61.5), (28.75, 61.4)], (0, 2, 5, 8)), "gloss", at=(x, y, 0), bevel=0, smooth=60, marks=0.05)
    spin(m, [(0.7, 61.6), (0.7, 61.95), (0, 62.0)], "bright", at=(x + 30.9 * math.cos(-0.3), y + 30.9 * math.sin(-0.3), 0), seen="hero", segments=16)
    compur(m)
    bayonet(m, VIEW, 71.3)
    bayonet(m, TAKE, 71.12)
    # Name rings
    vx, vy = VIEW
    m.turn(coarse(m, [(19.95, 68.7), (19.2, 69.3), (17.35, 65.4), (17.35, 64.2), (16.9, 63.9), (16.9, 63.2), (14.7, 62.8)], (1, 2, 6)), "funnel", at=(vx, vy, 0), bevel=0, marks=0)
    m.turn(coarse(m, [(20.0, 68.7), (19.9, 69.0), (17.0, 66.2), (16.9, 65.6), (16.6, 65.5), (16.4, 65.0)], (1, 2, 5)), "funnel", at=(x, y, 0), bevel=0, marks=0)

    def lens(text, height, a, b, r, z, tilt, zone, at):
        if not m.hero:
            return
        shape = spread(text, height, 0.3, math.radians(abs(a - b)) * r)
        shape = shapely.affinity.scale(shape, 1, math.cos(math.radians(tilt)), origin=(0, 0))  # the ring slopes
        m.mesh(place(ring_text(shape, r, z + 0.05, at_angle=(a + b) / 2, tilt=tilt), at=(*at, 0)), zone, shade="point")

    lens("Heidosmat", 2.15, 156, 80, 18.35, 67.5, 64.6, "inkmakerlens", VIEW)
    lens("1:2,8/80", 2.15, 35, -9, 18.35, 67.5, 64.6, "inkmodellens", VIEW)
    lens("736052", 2.15, -78, -112, 18.35, 67.5, 64.6, "inkmodellens", VIEW)
    lens("Planar", 1.8, 96, 60, 18.45, 67.6, 44, "inkmakerlens", TAKE)
    lens("1:2,8 f=80mm", 1.8, 44, -34, 18.45, 67.6, 44, "inkmodellens", TAKE)
    lens("Carl Zeiss", 1.8, -64, -126, 18.45, 67.6, 44, "inkmakerlens", TAKE)
    lens("Nr 3270946", 1.8, -139, -211, 18.45, 67.6, 44, "inkmodellens", TAKE)
    m.lens(Glass(at=(*VIEW, 62.9), radius=14.75, bulge=3.0, depth=10, iris=12.4, blades=36, coats=("#7a6a72", "#6a5a60", "#8c7a84"), strength=0.85))
    m.lens(Glass(at=(*TAKE, 65.1), radius=16.45, bulge=2.8, depth=38, iris=12.6, blades=5, coats=("#b1a59e", "#e5e3de", "#858286"), strength=1.3))


def bayonet(m, at, z):
    """Bay III: a wide polished face with three lugs outside, three shallow gates inside, and fine steps down to the name."""
    shape = sg.Point(0, 0).buffer(24.0, 28)
    for a in (150, 30, -90):
        shape = shape.difference(sector(23.35, 26, a - 11, a + 11, 8).buffer(0.25, 3))
    shape = shape.difference(sg.Point(0, 0).buffer(21.95, 28))
    for a in (92, -28, 212):
        shape = shape.difference(hollows(sg.Point(0, 0).buffer(21.9, 28).union(sector(21, 22.75, a - 9, a + 9, 8).buffer(0.2, 3)), 1.2))
    if m.hero:
        m.mesh(place(slab(shape.simplify(0.01), 1.5, edge=0.35, steps=3), at=(*at, z - 1.5)), "bright")
    else:
        m.turn([(24.0, z - 1.5), (24.0, z), (22.0, z), (21.9, z - 1.0)], "bright", at=(*at, 0), bevel=0)
    m.turn([(21.9, 61.4), (21.9, z - 6.5)], "gloss", at=(*at, 0), bevel=0, marks=0.1)
    m.turn([(21.8, z - 6.7), (23.1, z - 6.6), (23.35, z - 6.3), (23.35, z - 1.45), (22.6, z - 1.45)], "bright", at=(*at, 0), bevel=0, marks=0.8)
    steps = [(22.8, z - 0.55), (21.85, z - 0.6), (21.8, z - 1.05), (21.2, z - 1.15), (21.15, z - 1.55), (20.55, z - 1.65), (20.5, z - 2.05), (19.85, z - 2.15), (19.8, z - 2.5)]
    m.turn(steps if m.hero else [steps[0], steps[-1]], "turned", at=(*at, 0), bevel=0, marks=0.6)
    for a in (107, 227, -13):
        r = 21.5
        m.turn([(0.45, 0), (0.45, 0.5), (0.25, 0.75), (0, 0.8)], "bright", at=(at[0] + r * math.cos(math.radians(a)), at[1] + r * math.sin(math.radians(a)), z - 1.2), bevel=0, smooth=60, segments=12, seen="hero", marks=0)


def compur(m):
    """Front ring of the shutter."""
    x, y = TAKE
    at = (x, y, 0)
    m.turn([(28.75, 61.2), (28.7, 61.95), (28.4, 62.1), (21.0, 62.1)], "deck", at=at, bevel=0.1, marks=0.35)
    z = 62.1
    lay = lambda shape, zone="inkdark": m.mesh(place(flat(shape), at=(x, y, z + 0.03)), zone, shade="point")
    for flip in (False, True):
        turnover = mirror if flip else (lambda s: s)
        for r0, r1, a, b in ((27.45, 27.85, 31, -40), (25.6, 26.65, -4, -41), (24.25, 24.6, 35, -44)):
            lay(turnover(sector(r0, r1, a, b, 32)))
    text = lambda t, h, w, a, b, r, out, zone="inkdark": m.mesh(place(ring_text(spread(t, h, w, math.radians(abs(a - b)) * r), r, z, at_angle=(a + b) / 2, outward=out), at=at), zone, shade="point")
    text("COMPUR", 1.85, 0.26, 24, -2, 26.2, True)
    text("SYNCHRO", 1.85, 0.26, 183, 154, 26.2, True)
    text("MADE IN GERMANY", 0.95, 0.17, -117, -63, 24.7, False)
    text("FRANKE & HEIDECKE", 1.85, 0.34, -131, -49, 26.7, False, "inkmakerring")


def wheels(m):
    """Aperture and shutter speed are set with these two."""
    for s in (-1, 1):
        x, y = s * 23.7, 72.95
        m.turn([(9.0, 55.0), (9.0, 59.8)], "dark", at=(x, y, 0), bevel=0, segments=40)
        m.turn([(8.9, 59.7), (10.0, 59.9), (10.0, 63.75), (9.55, 64.3), (8.45, 64.3), (8.4, 63.9)], "turned", at=(x, y, 0), bevel=0, teeth=(48, 0.5, 59.95, 63.9, "flat"), marks=0.4)
        pad(m, 8.42, (x, y, 64.1), inner=4.4)
        spin(m, [(4.5, 63.8), (4.5, 64.25), (2.7, 64.25), (2.7, 63.8)], "turned", at=(x, y, 0), ease=0.06, marks=0.4)
        pad(m, 2.72, (x, y, 64.1), segments=24)


def release(m):
    """Shutter release at the lower left, flash socket at the lower right."""
    for s, button in ((-1, (-18.1, 17.9)), (1, (32.4, 27.5))):
        x, y = s * 26.9, 20.6
        at = (x, y, BOARD)
        arm = lever2d((x, y), 5.0, button, 2.9).simplify(0.01)
        m.mesh(place(slab(arm, 1.1, edge=0.3), at=(0, 0, BOARD + 0.35)), "trim")
        r = 5.4 if s < 0 else 5.8
        spin(m, [(r, 0), (r, 3.7), (r - 0.4, 4.2), (r - 0.55, 4.2), (r - 0.6, 3.9)], "bright", at=at, marks=0.3, segments=56)
        m.turn([(r - 0.54, 3.95), (3.88, 3.95)], "dark", at=at, bevel=0, segments=48)
        spin(m, [(3.9, 3.9), (3.85, 4.3), (3.0, 4.3), (2.85, 4.0)], "bright", at=at, marks=0.3, segments=48)
        m.turn(beehive(3.0, 2.3, 4, tip=0.32) if m.hero else [(3.0, 0), (0.6, 2.3), (0, 2.3)], "bright", at=(*button, BOARD + 1.4), bevel=0, marks=0.2, segments=32)
        if s < 0:
            spin(m, [(2.9, 3.0), (2.5, 4.2), (2.5, 9.5), (2.2, 9.95), (1.7, 9.95), (1.55, 9.7), (1.55, 7.2), (0, 7.0)], "bright", at=at, marks=0.2, segments=40)
            for k in range(4):
                m.turn([(1.57, 9.4 - k * 0.55), (1.3, 9.15 - k * 0.55), (1.57, 8.9 - k * 0.55)], "bright", at=at, bevel=0, seen="hero", marks=0, segments=20)
        else:
            m.turn([(2.95, 4.1), (2.9, 1.2)], "steel", at=at, bevel=0, marks=0.5, segments=32)
            m.turn([(2.95, 1.25), (2.3, 1.25), (0, 1.25)], "dark", at=at, bevel=0, segments=24)
            m.turn([(1.3, 1.2), (1.3, 2.6), (1.0, 2.75), (0.75, 2.6), (0.7, 1.5), (0, 1.5)], "gold", at=at, bevel=0, seen="hero", segments=20)
            m.turn([(0.36, 1.4), (0.36, 2.9), (0, 3.1)], "bright", at=at, bevel=0, seen="hero", segments=10)


# -- Sides -----------------------------------------------------------------


def strap_rail(m, s):
    """Rail along the upper edge of the side, with a clip for the strap."""
    y = 118.5
    rail = shapely.ops.unary_union([sg.box(-26, y - 4.15, 26.7, y + 4.15), sg.Point(26.7, y).buffer(4.15, 24), rounding(sg.box(-35.2, y - 4.0, -20, y + 4.2), 2.6)])
    floor = shapely.ops.unary_union([sg.box(-26.3, y - 2.7, 26.7, y + 2.7), sg.Point(26.7, y).buffer(2.7, 24)])
    m.mesh(slab_beside(rail.difference(floor), s, 2.2, 0.55), "trim")
    beside(m, flat(seen(floor.buffer(0.1), s), print=False), s, SIDE + 0.75, "skin")
    for z, r, turn in ((26.6, 2.0, 60 * s), (-23.4, 2.1, 100 + 30 * s)):
        beside(m, screw(r, height=0.55, turn=turn, dome=0.35), s, SIDE + 0.75, "steel", at=(z, y), shade="point")
    for z in (21.9, -8.6):
        beside(m, screw(1.45, height=0.5, slot=False, dome=0.4), s, SIDE + 0.75, "steel", at=(z, y), shade="point")
    at = lambda z, h=0.0, v=y: (s * (SIDE + h), v, z)
    m.turn([(3.0, 2.0), (3.0, 3.0), (2.6, 3.35), (0, 3.45)], "bright", at=at(-31.6, v=118.2), axis=AXIS[s], bevel=0.25, marks=0.3)
    # Half moon below the clip
    moon = sg.Point(6.45, 118.7).buffer(12.9, 64).intersection(sg.box(-20, 100, 40, 115.5))
    m.mesh(slab_beside(moon, s, 0.55, 0.15), "deck")
    # The clip: a sprung plate with two slots, standing off the rail
    plate = sg.Polygon([(-1.9, 123.2), (18.4, 123.2), (19.6, 121.8), (19.6, 118.6), (17.4, 115.2), (0.6, 115.2), (-2.4, 116.0), (-4.6, 118.6), (-4.6, 120.6)])
    plate = rough(m, rounding(plate, 0.9))
    clip = sheet(plate, s, SIDE + 0.8, SIDE + 5.6)
    clip = soft(clip, outer_edges(clip, s, SIDE + 5.6), 0.8) if m.hero else clip
    clip -= sheet(sg.box(1.0, 121.6, 16.8, 130), s, SIDE + 1.0, SIDE + 4.6)
    m.add(clip, "bright")
    beside(m, flat(seen(sg.box(1.0, 119.4, 16.8, 123.0), s), print=False), s, SIDE + 1.05, "void")
    for z, v in ((5.5, 120.15), (7.7, 117.35)):
        beside(m, slab(slot2d(18.4, 1.35, 0.6), 0.04, edge=0.01), s, SIDE + 5.6, "void", at=(z, v), shade="point")
    throat = hull([(s * (SIDE + h), v, z) for h, z, a, b in ((0.7, 18.8, 116.0, 121.4), (4.4, 18.8, 116.0, 121.4), (0.7, 21.2, 116.8, 120.6)) for v in (a, b)])
    m.add(soft(throat, [e for e in throat.edges() if abs(e.center().X) > SIDE + 1], 0.4), "trim", seen="hero")


def slab_beside(shape, s, thick, edge, x=SIDE - 0.05):
    """A flat part cut from sheet, drawn in (z, y), lying on one of the sides."""
    return place(slab(seen(shape, s), thick, edge=edge, steps=2), at=(s * x, 0, 0), axis=AXIS[s])


def focus_knob(m):
    """The focusing knob carries the light meter."""
    y, z = 72.3, 15.96
    at = (SIDE, y, z)
    m.turn(coarse(m, [(21.6, -0.3), (21.6, 0.7), (21.4, 1.5), (20.8, 2.7), (20.0, 3.8), (19.6, 4.25), (19.2, 4.4)], (0, 2, 4, 6)), "gloss", at=at, axis="x", bevel=0, smooth=60, marks=0.1)
    m.turn([(19.2, 4.2), (19.2, 12.2)], "gloss", at=at, axis="x", bevel=0, marks=0.1)
    m.turn([(19.3, 4.35), (19.45, 4.45), (19.45, 4.65), (19.15, 4.75)], "turned", at=at, axis="x", bevel=0, seen="hero")
    m.turn([(18.4, 11.8), (20.5, 12.0), (20.5, 18.1), (20.1, 18.45), (18.3, 18.45)], "turned", at=at, axis="x", bevel=0, teeth=(50, 0.75, 12.05, 18.4, "flat"), marks=0.4)
    m.turn(coarse(m, [(18.4, 18.2), (18.4, 19.1), (18.1, 19.8), (17.4, 20.4), (16.7, 20.6), (16.3, 20.4), (16.0, 19.8)], (0, 2, 4)), "gloss", at=at, axis="x", bevel=0, smooth=60, marks=0.1)
    m.turn([(16.1, 19.8), (15, 19.8), (0, 19.8)], "dark", at=at, axis="x", bevel=0)
    mesh = shapely.ops.unary_union([sg.Point(0, 0).buffer(15.6, 48 if m.hero else 6).intersection(b) for b in (sg.box(-20, 9.6, 20, 20), sg.box(-20, -20, 20, -10.2))])
    beside(m, ribbed(mesh) if m.hero else flat(mesh), 1, SIDE + 19.85, "dark", at=(z, y), shade="point")
    meter(m, y, z)
    if not m.hero:
        return
    # Metres. The angle goes with one over the distance
    for text in ("1", "1,1", "1,2", "1,3", "1,5", "1,8", "2", "2,5", "3", "4", "5", "7", "10", "20", "∞"):
        far = 0.0 if text == "∞" else 1 / float(text.replace(",", "."))
        a = 495.1 - 319.55 * far
        shape = brush([(-0.2, 0.5), (-0.75, 0.85), (-1.3, 0.5), (-1.3, -0.5), (-0.75, -0.85), (0.75, 0.85), (1.3, 0.5), (1.3, -0.5), (0.75, -0.85), (-0.2, 0.5)], 0.3) if text == "∞" else engraved(text, 2.4, 0.33, spacing=0.22)
        m.mesh(place(around(turned(shape, -90), 19.2, 7.7, at_angle=a), at=at, axis="x"), "ink", shade="point")
        m.mesh(place(around(sg.box(-0.14, -0.55, 0.14, 0.55), 19.2, 5.3, at_angle=a), at=at, axis="x"), "ink", shade="point")


def meter(m, y, z):
    """Box across the knob: a needle under a clear strip, and the wheel that sets it to zero."""
    front = lambda t: SIDE + 26.9 - (25 - math.sqrt(25**2 - t * t))
    t = np.linspace(-14.4, 14.4, 17 if m.hero else 5)
    bow = [(front(q), z + q) for q in t]

    def solid(y0, y1, grow=0.0):
        end = 14.4 + grow
        shape = sg.Polygon([(SIDE + 19.0, z - end), *[(x + grow, z + (q - z) * end / 14.4) for x, q in bow], (SIDE + 19.0, z + end)])
        return plan(rounding(shape.union(sg.box(SIDE + 14, z - end, SIDE + 19, z + end)), 1.7).intersection(sg.box(SIDE + 19, z - 20, 90, z + 20)).simplify(0.01 if m.hero else 0.2), y0, y1)

    top_edges = lambda part, y: [e for e in part.edges() if m.hero and abs(e.bounding_box().min.Y - y) < 0.02 and abs(e.bounding_box().max.Y - y) < 0.02 and e.bounding_box().max.X > SIDE + 19.2]
    box = solid(63.0, 76.2)
    m.add(soft(box, top_edges(box, 63.0), 0.7), "gloss")
    ledge = solid(75.9, 76.9, 0.3)
    m.add(soft(ledge, [*top_edges(ledge, 75.9), *top_edges(ledge, 76.9)], 0.35), "gloss")
    m.add(solid(76.8, 78.05, -0.12), "white")
    m.add(solid(78.0, 80.3, -0.12), "smoke")
    strip = solid(80.25, 81.25, -0.1)
    m.add(soft(strip, top_edges(strip, 81.25), 0.75), "clear")
    r = 25.0
    scale = lambda shape, a, v, zone, lift: m.mesh(place(around(shape, r + lift, v, at_angle=a), at=(SIDE + 1.9, 0, z), axis="y"), zone, shade="point")
    scale(sg.box(-13.0, -0.05, 13.0, 0.05), 0, 78.3, "inkgrey", -0.1)
    scale(sg.Polygon([(-2.6, -0.55), (0.0, -0.55), (0.0, 0.5), (-1.8, 0.5)]), 25, 77.4, "inkred", -0.1)
    scale(sg.Polygon([(-0.1, -0.5), (0.12, -0.5), (0.5, 0.6), (0.3, 0.6)]), -8, 77.45, "inkdark", -0.1)
    # Wheel in the middle, with the mark below it, and a screw on either side
    m.turn([(3.3, 26.4), (3.3, 27.0), (2.9, 27.9), (1.75, 28.0), (1.6, 27.8), (0, 27.8)], "bright", at=(SIDE, 69.8, z + 0.3), axis="x", bevel=0, teeth=(14, 0.85, 26.45, 27.95, "v") if m.hero else None, marks=0)
    scale(move(sector(4.0, 5.7, -128, -52, 12), 0, 69.8), 0, 0, "inkgold", 0.0)
    for s in (-1, 1):
        a = math.degrees(math.asin(10.9 / 25)) * s
        matrix = rotation(-a, (0, 1, 0)) @ AXES["x"]
        m.mesh(place(screw(1.1, height=0.25, turn=50 + 40 * s, dome=0.15), at=(front(10.9) - 0.05, 71.9, z + s * 10.9), matrix=matrix), "steel", shade="point")


def ribbed(shape, pitch=0.7, height=0.28):
    """Fine ridges that lie across a flat shape."""
    x0, y0, x1, y1 = shape.bounds
    out = [flat(shape, print=False)]
    for k in range(int((y1 - y0) / pitch)):
        y = y0 + (k + 0.5) * pitch
        cut = sg.LineString([(x0 - 1, y), (x1 + 1, y)]).intersection(shape)
        if cut.length > 1:
            a, _, b, _ = cut.bounds
            r = pitch * 0.42
            for sign in (-1, 1):
                v = np.array([(a, y + sign * r, 0), (b, y + sign * r, 0), (b - 0.2, y + sign * 0.08, height), (a + 0.2, y + sign * 0.08, height)])
                n = np.cross(v[1] - v[0], v[3] - v[0]) * -sign
                f = np.array([(0, 1, 2), (0, 2, 3)] if sign < 0 else [(0, 2, 1), (0, 3, 2)])
                out.append((v, np.tile(n / np.linalg.norm(n), (4, 1)), f))
    return merge(out)


def speed_dial(m):
    """Film speed, set with the small knob in its middle."""
    y, z = 38.4, -5.5
    at = (SIDE, y, z)
    spin(m, [(17.0, -0.3), (17.0, 1.2), (16.5, 1.6), (16.5, 5.6), (15.8, 6.3), (15.0, 6.4)], "gloss", at=at, axis="x", ease=0.2, marks=0.1)
    on = lambda shape, a, h=4.0: m.mesh(place(around(shape, 16.5, h, at_angle=a), at=at, axis="x"), "ink", shade="point")
    for k in range(25):
        on(sg.box(-0.52, -1.0, 0.52, 1.0), 177.3 + 7.6 * k, 3.7)
    for k, text in enumerate("3210"):
        a = 158.6 - 28.1 * k
        on(turned(engraved(text, 2.5, 0.34), -90), a)
        on(sg.box(-0.12, -0.45, 0.12, 0.45), a, 5.55)
        if k < 3:
            on(sg.Point(0, 0).buffer(0.27, 6), a - 14.6)
    spin(m, [(15.2, 6.0), (15.2, 6.9), (14.7, 7.5), (14.25, 7.5), (14.1, 7.1), (13.9, 6.3)], "turned", at=at, axis="x", marks=0.3)
    m.turn([(14.15, 6.9), (12.9, 5.9), (0, 5.9)], "dark", at=at, axis="x", bevel=0)
    m.turn([(6.7, 5.8), (6.7, 6.6), (6.0, 7.0), (4.6, 7.15), (4.5, 6.9)], "bright", at=at, axis="x", bevel=0, teeth=(34, 0.7, 5.85, 7.1, "v"), marks=0)
    pad(m, 4.55, (SIDE + 7.0, y, z), "x", segments=28)
    lay = lambda mesh, zone, lift=5.92: m.mesh(place(mesh, at=(SIDE + lift, y, z), axis="x"), zone, shade="point")
    lay(ring_text(spread("ASA", 2.0, 0.28, 6.0), 11.5, 0, at_angle=129), "ink")
    lay(ring_text(spread("DIN", 2.0, 0.28, 4.4), 8.15, 0, at_angle=-50, outward=False), "ink")
    for r0, r1, a, b, text, r, mid, tip in ((10.7, 13.0, 78, 110, "400", 11.9, 94, (10.7, 9.9)), (6.9, 8.95, -117, -80, "27", 7.9, -98.5, (8.95, 9.75))):
        lay(flat(sector(r0, r1, a, b, 10)), "inkgrey")
        lay(ring_text(engraved(text, 1.45, 0.22, spacing=0.18), r, 0, at_angle=mid, outward=r > 9), "inkdark", 5.96)
        for k in (-1, 1):
            q = math.radians(mid + k * (11.5 if r > 9 else 13))
            lay(flat(sg.Point(r * math.cos(q), r * math.sin(q)).buffer(0.26, 5)), "inkdark", 5.96)
        q = math.radians(mid)
        side = np.array([-math.sin(q), math.cos(q)]) * 0.45
        foot, point = (np.array([math.cos(q), math.sin(q)]) * v for v in tip)
        lay(flat(sg.Polygon([foot - side, foot + side, point])), "inkgrey")
    for a in (38, -142):
        lay(flat(turned(sg.box(13.7, -0.35, 15.3, 0.35), a), print=False), "gold", 7.53)


def film_knobs(m):
    """Pulled out to change the film. Leather in the ends, three screws in each flange."""
    for y, z in ((96.1, -19.7), (18.5, 17.6)):
        at = (SIDE, y, z)
        spin(m, [(8.9, -0.3), (8.9, 0.7), (8.5, 1.05), (6.4, 1.05), (6.4, 1.7)], "turned", at=at, axis="x", ease=0.15, marks=0.6)
        for k in range(3):
            a = math.radians(98 + 120 * k)
            beside(m, screw(1.15, height=0.22, turn=25 + 70 * k), 1, SIDE + 1.0, "bright", at=(z - 7.55 * math.cos(a), y + 7.55 * math.sin(a)), shade="point")
        m.turn([(6.2, 1.5), (6.2, 4.6)], "void", at=at, axis="x", bevel=0)
        for h in (1.6, 3.1):
            spin(m, [(6.2, h), (6.9, h + 0.1), (6.9, h + 0.7), (6.2, h + 0.9)], "turned", at=at, axis="x", marks=0.3, seen="hero")
        m.turn([(6.2, 4.4), (7.1, 4.55), (7.1, 10.3), (6.65, 10.85), (5.95, 10.85), (5.85, 10.5)], "turned", at=at, axis="x", bevel=0, teeth=(50, 0.36, 4.6, 10.4, "flat"), marks=0.2)
        pad(m, 5.9, (SIDE + 10.65, y, z), "x", segments=32)


def crank_side(m):
    s, y, z = -1, 63.5, 3.1
    at = (-SIDE, y, z)
    # Disc of the crank with its three rings
    m.turn(coarse(m, [(27.6, -0.3), (27.55, 0.6), (27.2, 1.35), (26.6, 1.95), (25.7, 2.3), (25.0, 2.35), (12.0, 2.35)], (0, 2, 5, 6)), "worn", at=at, axis="-x", bevel=0, smooth=60, marks=0.15)
    scuffed(m, [(24.95, 2.35), (25.7, 2.3), (26.6, 1.95), (27.2, 1.35), (27.55, 0.6), (27.6, -0.2)], at, seed=5)
    for r0, r1 in ((19.95, 22.0), (15.75, 17.65)):
        spin(m, [(r1, 2.25), (r1, 2.52), (r0, 2.52), (r0, 2.25)], "deck", at=at, axis="-x", ease=0.06, marks=0.4)
    spin(m, [(12.4, 2.2), (12.4, 2.9), (12.0, 3.2), (11.0, 3.3), (10.8, 3.1), (0, 3.1)], "deck", at=at, axis="-x", marks=0.35)
    crank(m, y, z)
    # Frame counter, at the bottom of a bright funnel
    spin(m, [(4.6, -0.2), (4.6, 0.25), (4.3, 0.45), (3.9, 0.4), (2.6, -0.42), (2.55, -0.6)], "bright", at=(-SIDE, 91.3, 22.4), axis="-x", ease=0.12, marks=0.2)
    m.turn([(2.7, -0.46), (2.2, -0.46), (0, -0.46)], "paper", at=(-SIDE, 91.3, 22.4), axis="-x", bevel=0, marks=0, segments=24)
    beside(m, flat(engraved("0", 2.5, 0.3)), s, SIDE - 0.42, "inkdark", at=(22.4, 91.3), shade="point")
    # Button for the counter, covered like the body
    spin(m, [(5.8, -0.2), (5.8, 1.3), (5.2, 1.75), (4.5, 1.8), (4.4, 1.6)], "worn", at=(-SIDE, 96.6, -19.7), axis="-x", ease=0.4)
    scuffed(m, [(4.45, 1.81), (5.0, 1.77), (5.35, 1.66), (5.75, 1.25), (5.8, 0.7), (5.8, 0.0)], (-SIDE, 96.6, -19.7), seed=2, zone="barebrass")
    pad(m, 4.5, (-SIDE - 1.68, 96.6, -19.7), "-x", segments=28)
    # Stepped button of the lock
    m.turn(beehive(2.7, 1.6, 4, tip=0.3), "bright", at=(-SIDE, 111.9, -27.9), axis="-x", bevel=0, segments=28)


def crank(m, y, z):
    """Folded down, with its grip in the notch of the corner. The arm is bent to clear the disc."""
    s = -1
    rear = [(-6.2, 67.0), (-5.6, 64.4), (-4.9, 61.0), (-5.2, 56.0), (-6.6, 52.2), (-8.7, 47.6), (-11.2, 42.2), (-14.6, 35.4), (-18.0, 29.2), (-20.7, 25.1), (-22.3, 21.3), (-22.4, 17.6), (-21.0, 15.7)]
    fore = [(-18.7, 16.4), (-16.6, 19.4), (-14.2, 22.9), (-12.0, 26.7), (-9.7, 30.8), (-6.8, 35.8), (-2.6, 42.7), (0.4, 48.0), (2.6, 51.7), (5.7, 54.6), (9.6, 57.0), (11.8, 58.4), (12.6, 59.2)]
    arm = rounding(hollows(sg.Polygon([*rear, *fore]), 0.8), 0.9).difference(sg.Point(2.2, 61.2).buffer(3.5, 20))
    ys = np.array([10.0, 16, 19, 23, 27, 31, 35.5, 42, 47.5, 52, 56, 60.5, 67])
    xs = np.array([41.1, 41.1, 41.15, 41.2, 41.6, 42.6, 44.0, 46.3, 47.3, 47.4, 46.9, 46.1, 45.4])
    line = PchipInterpolator(ys, xs - SIDE)
    m.mesh(place(bent(arm.simplify(0.03 if m.hero else 0.25), 1.5, 0.45, line, line.derivative(), reach=4.0 if m.hero else 12.0), at=(s * SIDE, 0, 0), axis="-x"), "deck")
    # Cross pin of the hinge, sunk in a slot of the hub
    a, b = np.array([-SIDE - 4.7, 67.1, -4.7]), np.array([-SIDE - 4.7, 59.3, 11.8])
    long = float(np.linalg.norm(b - a))
    along, side = (b - a) / long, np.array([1.0, 0, 0])
    matrix = np.column_stack([np.cross(side, along), side, along])
    for r, z0, z1, zone in ((2.45, 0.0, long * 0.33, "deck"), (2.3, long * 0.33, long * 0.67, "bright"), (2.45, long * 0.67, long, "deck")):
        m.mesh(place(lathe(eased([(0, z0), (r, z0), (r, z1), (0, z1)], 0.25), segments=36, bevel=0, smooth=50), at=a, matrix=matrix), zone)
    slot = turned(slot2d(long + 1.2, 5.6, 0.4 if m.hero else 0.05), math.degrees(math.atan2(along[1], along[2])))
    beside(m, flat(slot, print=False), s, SIDE + 3.14, "void", at=((a[2] + b[2]) / 2, (a[1] + b[1]) / 2))
    beside(m, screw(1.5, height=0.35, turn=60, dome=0.2), s, SIDE + 3.2, "gold", at=(2.4, 59.0), shade="point")
    # Pawl of the hub
    spin(m, [(1.15, 0), (1.15, 0.8), (0.9, 1.0), (0, 1.0)], "bright", at=(-SIDE - 3.1, 70.6, 6.8), axis="-x")
    beside(m, flat(sg.Point(5.3, 67.4).buffer(2.0, 12).difference(sg.Point(6.4, 67.9).buffer(2.0, 12)), print=False), s, SIDE + 3.15, "void", shade="point", seen="hero")
    spin(m, [(1.35, 0), (1.35, 0.15), (1.05, 0.2), (0.8, 0.05), (0, 0.05)], "bright", at=(-41.25, 22.0, -19.4), axis="-x", ease=0.05, marks=0)
    # Grip, lying in the notch
    beside(m, flat(disc2d(5.35), print=False), s, SIDE + 0.03, "void", at=(-18.7, 20.1))
    spin(m, [(4.4, -0.2), (4.4, 0.9)], "dark", at=(-SIDE, 20.1, -18.9), axis="-x", teeth=(28, 0.3, -0.1, 0.85, "v"))
