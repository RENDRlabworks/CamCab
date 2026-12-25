"""
Minolta CLE (1980), black, with the M-Rokkor 40 mm f/2 set to infinity and f/5.6.

Measured from five photos of one camera (front, back, above, below and a close view of the mount) that
were solved together, and from five photos of the lens, four of it standing on its mount and one of its front.
"""

from kit import *
from kit import _outward, _soften
from parts import *

ZONES = {
    "plate": "satin-black#3e423f",
    "foot": "anodised#3e413d",
    "door": "satin-black#2f3636",
    "control": "satin-black#2a2a2c",
    "skin": "crumpled@1.1*1.2#3a4140",
    "trim": "matte-black",
    # Black plastic: smooth on the timer plate and the dial, polished on the lever and the frame behind
    "panel": "satin-black~0.60#2d3230",
    "gloss": "gloss-black#1d1e22",
    "void": "void",
    "chrome": "chrome-bright#e6e6e4",
    "silver": "aluminium#e3e8ef",
    "mount": "chrome-turned",
    "window": "window#141c3c",
    "mask": "matte-black#0c0c0f",
    "sky": "window-eye#eef1f8",
    "prism": "matte-black#5f6566",
    "eye": "window-eye#4a5788",
    "frost": "matte-black#8d9190",
    "lamp": "lamp-red~0.45#c73439",
    "red": "enamel-red",
    "cream": "plastic#b9b08c",
    "ink": "ink-white#efe6cf",
    "inkmaker": "ink-grey#b9b8b0",
    "inkmodel": "ink-grey#9b9b98",
    "inkmodelserial": "ink-grey#b9bbc0",
    # Lettering on parts that stay black in every finish
    "inkdial": "ink-white#efe6cf",
    "inkred": "ink-red",
    "inkcard": "ink-white",
    "inkmakercard": "ink-white",
    "inkblack": "ink-black",
    "barrel": "anodised#1a1a1c",
    "tube": "lens-black#111114",
    "plaque": "lens-black#3c4241",
    "flange": "chrome-clean",
    "inklens": "ink-white",
    "inkfeet": "ink-orange#e39a1e",
    "inkgold": "ink-white#e6d9b4",
    "inkmodellens": "ink-white#e6d9b4",
    "inkmakerlens": "ink-white",
}

FACTORY = "black"
BLACK = "satin-black#262628"
ROLES = {
    "metal": ["plate", "control"],
    "base": ["foot", "door"],
    "ink": ["ink", "inkmaker", "inkmodel"],
    "skin": ["skin"],
    "barrel": ["barrel"],
    "barrel-ink": ["inklens", "inkgold", "inkmodellens"],
}

FRONT, BACK = 16.0, -15.55
FOOT, SILL, SEAM, DECK, TOP = 1.72, 11.2, 57.25, 72.4, 76.6
LENS, MOUNT = (0.45, 34.8), 20.0
DIAL, HUB, BUTTON, CRANK = (-26.72, 3.17), (-48.3, 2.3), (-39.85, 12.25), (43.6, 0.2)

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def build(m):
    shell(m)
    windows(m)
    names(m)
    front(m)
    winding(m)
    speeds(m)
    deck(m)
    ends(m)
    back(m)
    underneath(m)
    lens(m)


# -- Body ------------------------------------------------------------------


def ground(y0, y1, grow=0.0):
    """The body between two heights: a flat front with small corners, bowed ends, wide round corners at the back."""
    bow, middle = 47.0 + grow, 15.25
    ease = 11.1 + grow
    edge = math.asin((FRONT + grow + 4.45) / bow)
    side = lambda a: (middle + bow * math.cos(a), 4.45 - bow * math.sin(a))
    rear = lambda a: (51.15 + ease * math.cos(a), 4.45 + ease * math.sin(a))
    flip = lambda p: (-p[0], p[1])
    a, b, c, d, e = side(edge), side(edge / 2), side(0), rear(math.pi / 4), rear(math.pi / 2)
    outline = [
        Line(flip(a), a),
        ThreePointArc(a, b, c),
        ThreePointArc(c, d, e),
        Line(e, flip(e)),
        ThreePointArc(flip(e), flip(d), flip(c)),
        ThreePointArc(flip(c), flip(b), flip(a)),
    ]
    face = make_face(Wire(outline))
    for x, y in (a, flip(a)):
        corner = min(face.vertices(), key=lambda v: math.hypot(v.X - x, v.Y - y))
        face = fillet(corner, 3.0 + grow if grow > -2.5 else 0.5)
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(seen * face, amount=y1 - y0)


def shell(m):
    m.add(top_plate(), "plate")
    m.add(base_plate(), "foot")

    m.add(ground(FOOT + 3, 59.4, grow=-0.35), "trim")
    door = ground(6.7, 58.7, grow=-0.05) - ground(0, 60, grow=-1.3)
    door &= block(-70, 0, 0, 60, -20, -0.85) + block(0, 70, 0, 60, -20, 2.3)
    door = soft(door, [e for e in door.edges() if (abs(e.center().Y - 6.7) < 0.02 or abs(e.center().Y - 58.7) < 0.02) and e.bounding_box().max.X - e.bounding_box().min.X > 5 and e.bounding_box().min.Z < BACK + 0.2], 0.35)
    door -= ground(11.0, 54.7, grow=1) - ground(0, 60, grow=-0.42)
    m.add(door, "door")

    # The covering in front runs from the hinge to the latch, the one behind lies on the door
    ahead = ground(SILL - 0.3, SEAM + 0.2, grow=-0.12) & (block(-70, 0, 0, 60, 1.75, 30) + block(0, 70, 0, 60, 6.35, 30))
    behind = ground(11.0, 54.7, grow=-0.1) & (block(-70, 0, 0, 60, -20, -0.9) + block(0, 70, 0, 60, -20, 2.25))
    for solid, way in ((ahead, 1), (behind, -1)):
        sheets = [f for f in solid.faces() if abs(f.normal_at().Y) < 0.1 and (f.normal_at().Z * way > 0.05 or abs(f.normal_at().X) > 0.5 and abs(f.center().X) > 50)]
        m.add(Compound(children=sheets), "skin")


def recess():
    """Plan of the part of the deck that lies lower: a bay around the dial, and a slanted end for the pad of the lever."""
    x, z = DIAL
    bay = [(x + 13.2 * math.cos(a), z + 13.2 * math.sin(a)) for a in np.radians(np.linspace(46, -51, 40))]
    return sg.Polygon([(-80, 20), (-17.6, 20), (-17.6, 14.2), *bay, (-19.1, -7.0), (-16.1, -14.8), (-15.9, -20), (-80, -20)])


def top_plate():
    rim = lambda e, y: abs(e.center().Y - y) < 0.02
    low = ground(SEAM, DECK)
    low = soft(low, edges_at(low, DECK), 1.2)
    high = ground(SEAM + 0.5, TOP) & plan(sg.box(-30, -25, 80, 25).difference(recess()), SEAM, 80)
    outer = lambda e: rim(e, TOP) and not (e.bounding_box().max.X < -13.4)
    high = soft(high, [e for e in high.edges() if outer(e)], 1.2)
    high = soft(high, [e for e in high.edges() if rim(e, TOP) and e.bounding_box().max.X < -13.4], 0.45)
    top = low + high

    # The door reaches a little higher behind than the covering in front
    top -= block(0, 80, 50, 58.85, -20, 2.35) + block(-80, 0, 50, 58.85, -20, 1.7)
    # Pocket of the accessory shoe
    top -= block(-10.2, 10.0, 74.35, 80, -20, -0.15)

    for (a, b, c, d), r, deep in ((RANGE, 0.75, 2.0), (FROST, 0.75, 1.45), (FINDER, 1.0, 1.35)):
        x, y = (a + c) / 2, (b + d) / 2
        top -= Pos(x, y, FRONT - deep) * extrude(RectangleRounded(c - a - 0.5, d - b - 0.5, r), amount=4)
        top -= Pos(x, y, FRONT - 0.3) * extrude(RectangleRounded(c - a - 0.1, d - b - 0.1, r + 0.1), amount=0.31, taper=-20)
    top -= block(FINDER[0] + 0.6, FINDER[2] - 0.6, FINDER[1] + 0.6, FINDER[3] - 0.6, 6.1, FRONT)
    # Holes for the flash socket and behind the eyepiece
    top -= Pos(61.5, 68.7, 1.95) * Rot(0, 90, 0) * Cylinder(3.6, 5)
    top -= block(36.4, 51.6, 63.1, 73.0, BACK - 1, -11.0)
    return top


def base_plate():
    base = ground(FOOT, SILL)
    base -= block(0, 80, 6.55, 20, -20, 2.35) + block(-80, 0, 6.55, 20, -20, 1.7)
    base = soft(base, edges_at(base, FOOT), 1.5)
    x, z = CRANK
    # Raised ring around the rewind crank
    ring = revolve(Plane.XZ * make_face(Polyline((0, 0), (13.05, 0), (14.3, 2.2), (0, 2.2), close=True)), axis=Axis.Z)
    base += Pos(x, 0, z) * Rot(-90, 0, 0) * ring
    base -= Pos(x, 1.5, z) * Rot(90, 0, 0) * Cylinder(12.35, 6)

    # Raised plate that carries the battery door and the tripod socket
    raised = ground(0, FOOT + 0.3, grow=-3.15) & block(-80, -8.7, -1, 5, -20, 20)
    raised = soft(raised, [e for e in raised.edges() if e.bounding_box().max.Y - e.bounding_box().min.Y > 1 and e.center().X > -10], 2.0)
    notch = plan(sg.Point(-34.5, -9.7).buffer(4.85, 40).union(sg.box(-39.35, -20, -29.65, -9.9)), -1, FOOT)
    raised -= notch
    raised = soft(raised, [e for e in edges_at(raised, 0)], 0.6)
    base += raised
    # Battery door, test button, rewind button, socket
    base -= plan(slot2d(28.45, 13.3, 1.7, (-22.3, 4.4)), -1, 0.8)
    base -= plan(slot2d(9.2, 3.3, 0.3, (-14.75, -8.0)), -1, 1.5)
    base -= Pos(-33.6, 1, -8.4) * Rot(90, 0, 0) * Cylinder(2.2, 8)
    base -= Pos(-46.1, 0, 0.6) * Rot(90, 0, 0) * Cylinder(3.75, 16)
    base -= Pos(-39.9, 0, 4.9) * Rot(90, 0, 0) * Cylinder(1.72, 1.3)
    return base


# -- Front -----------------------------------------------------------------


RANGE = (-8.35, 65.05, 0.0, 70.96)
FROST = (3.1, 62.9, 16.1, 74.35)
FINDER = (34.6, 60.8, 53.85, 74.65)


def windows(m):
    # Rangefinder: a grey prism with a darker face on it
    a, b, c, d = RANGE
    m.mesh(place(flat(sg.box(a, b, c, d), print=False), at=(0, 0, FRONT - 1.95)), "frost")
    m.mesh(place(flat(slot2d(5.7, 3.4, 0.5, (-2.75, 67.95)), print=False), at=(0, 0, FRONT - 1.9)), "prism")
    # The window that lights the frame lines
    a, b, c, d = FROST
    m.mesh(place(flat(sg.box(a, b, c, d), print=False), at=(0, 0, FRONT - 1.4)), "frost")

    # The finder: a deep box of blue glass, with the bright picture of the eyepiece at its far end
    a, b, c, d = FINDER
    x0, y0, x1, y1 = a + 0.65, b + 0.65, c - 0.65, d - 0.65
    near, end = FRONT - 1.3, 6.2
    m.mesh(sheet([[(x0, y0, end), (x1, y0, end)], [(x0, y1, end), (x1, y1, end)]]), "window")
    for px, up in ((x0, 1.0), (x1, -1.0)):
        m.mesh(sheet([[(px, y0, near), (px, y1, near)], [(px, y0, end), (px, y1, end)]], up=(up, 0, 0)), "window")
    for py, up in ((y0, 1.0), (y1, -1.0)):
        m.mesh(sheet([[(x0, py, near), (x1, py, near)], [(x0, py, end), (x1, py, end)]], up=(0, up, 0)), "window")
    m.mesh(place(flat(sg.box(42.0, 66.0, 50.2, 71.85), print=False), at=(0, 0, end + 0.1)), "sky", shade="point")


def sheet(rows, up=(0, 0, 1.0), smooth=40):
    """A thin surface through rows of points, seen from the side `up` points to."""
    grid = np.array(rows, float)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    normal[normal @ np.array(up) < 0] *= -1
    return _soften(quads, normal, smooth)


def names(m):
    """MINOLTA with its globe, cut into the front."""
    w = 0.52
    low, high = 62.3 + w / 2, 66.2 - w / 2
    stroke = lambda *points: sg.LineString(points).buffer(w / 2, cap_style="flat", join_style="mitre")
    top, foot = 66.2, 62.3
    parts = [
        # M, I, N
        stroke((-46.0, foot), (-46.0, top)), stroke((-45.85, top - 0.2), (-44.15, foot + 0.2)), stroke((-44.15, foot + 0.2), (-42.5, top - 0.2)), stroke((-42.35, foot), (-42.35, top)),
        sg.box(-46.26, 65.85, -45.72, top), sg.box(-42.61, 65.85, -42.09, top), sg.box(-44.47, foot, -43.83, 62.6),
        stroke((-41.03, foot), (-41.03, top)),
        stroke((-39.8, foot), (-39.8, top)), stroke((-37.08, foot), (-37.08, top)), stroke((-39.65, top - 0.15), (-37.23, foot + 0.15)),
        sg.box(-40.06, 65.8, -39.5, top), sg.box(-37.4, foot, -36.82, 62.7),
        # L, T
        stroke((-31.24, foot), (-31.24, top)), stroke((-31.5, low), (-29.2, low)),
        stroke((-30.4, high), (-27.2, high)), stroke((-28.75, foot), (-28.75, top)),
        # A
        stroke((-27.95, foot - 0.4), (-26.32, top)), stroke((-26.02, top), (-24.18, foot - 0.4)), stroke((-27.0, 64.47), (-25.3, 64.47)), sg.box(-26.5, 65.75, -25.85, top),
    ]
    name = shapely.ops.unary_union(parts).intersection(sg.box(-50, foot, -20, top))
    x, y = -34.12, 64.28
    disc = sg.Point(x, y).buffer(2.19, 40)
    globe = [disc.intersection(sg.box(-40, 65.17, -30, 70)), disc.intersection(sg.box(-40, 60, -30, 63.37))]
    globe += [sg.box(x - 2.27, v - 0.085, x + 2.27, v + 0.085) for v in (64.73, 64.25, 63.75)]
    m.mesh(label(shapely.ops.unary_union([name, *globe]), (0, 0, FRONT)), "inkmaker", shade="point")


def word(text, tall, stroke, width=1.0, fit=None, align="center", spacing=0.12):
    """Lettering cut with a round tool. tall is its height over all, fit its width over all."""
    shape = engraved(text, tall - stroke, stroke, spacing=spacing, width=width)
    a, _, b, _ = shape.bounds
    if fit:
        shape = shapely.affinity.scale(shape, fit / (b - a), 1.0, origin=((a + b) / 2, 0))
        a, _, b, _ = shape.bounds
    return shapely.affinity.translate(shape, {"center": -(a + b) / 2, "left": -a, "right": -b}[align], 0)


def front(m):
    x, y = LENS
    # Bayonet ring with its five screws
    m.turn([(25.3, 15.0), (25.3, 19.85), (25.15, MOUNT), (21.4, MOUNT), (21.1, 19.7), (20.6, 17.0)], "mount", at=(x, y, 0), bevel=0.05, marks=0.7)

    # Self timer: a plate with a lamp and a slide
    z = 17.1
    half, bow = 5.25, 14.4
    arc = lambda s, y0: [(half * t, y0 + s * (math.sqrt(bow**2 - (half * t) ** 2) - math.sqrt(bow**2 - half**2))) for t in np.linspace(-1, 1, 15)]
    plate = sg.Polygon([*arc(1, 48.75), *reversed(arc(-1, 20.35))]).buffer(-0.9).buffer(0.9, 6)
    plate = shapely.affinity.affine_transform(plate, [1, -0.012, 0, 1, 35.42 + 0.012 * 34.5, 0])
    slot = slot2d(5.95, 9.75, 0.55, (35.6, 30.05))
    m.mesh(place(slab(plate.difference(slot), 1.2, edge=0.2), at=(0, 0, z - 1.2)), "panel")
    m.mesh(place(flat(slot.buffer(0.2), print=False), at=(0, 0, z - 1.0)), "trim")
    m.mesh(place(slab(slot2d(5.7, 4.7, 0.5, (35.65, 27.6)), 0.7, edge=0.1), at=(0, 0, z - 0.95)), "panel")
    crest, hollow, pitch = z + 0.95, z + 0.5, 1.2
    flutes = [(33.25 + pitch * i + pitch * t, crest - (crest - hollow) * math.sin(math.pi * t) ** 0.8) for i in range(4) for t in np.linspace(0.06, 0.94, 7)]
    m.add(plan(sg.Polygon([(33.25, z - 0.4), (33.25, crest - 0.05), *flutes, (38.05, crest - 0.05), (38.05, z - 0.4)]), 26.8, 28.65), "cream")
    m.turn([(3.3, z - 0.15), (3.3, z + 0.02), (3.1, z + 0.02)], "void", at=(35.3, 44.4, 0), bevel=0)
    m.turn([(3.2, z - 0.1), (3.2, z + 0.12), (2.9, z + 0.5), (2.3, z + 0.82), (1.5, z + 1.02), (0.7, z + 1.1), (0, z + 1.12)], "lamp", at=(35.3, 44.4, 0), bevel=0.05, marks=0, smooth=60)
    say = lambda text, at, tall, fit: m.mesh(label(word(text, tall, 0.4, fit=fit), (*at, z)), "inkdial", shade="point")
    say("SELF", (35.42, 38.98), 1.78, 4.6)
    say("TIMER", (35.42, 36.9), 1.78, 6.15)
    say("ON", (35.75, 23.52), 1.75, 2.75)
    m.mesh(label(sg.Polygon([(38.75, 30.25), (40.2, 31.2), (40.2, 29.3)]).buffer(0.08), (0, 0, z)), "inkcard", shade="point")

    # Lens release on its collar
    x, y = -29.1, 35.4
    m.mesh(place(slab(slot2d(16.0, 10.9, 5.4, (x + 2.55, y)), 1.15, edge=0.25), at=(0, 0, 15.85)), "panel")
    m.turn([(4.05, 16.9), (4.05, 17.95), (3.95, 18.1), (0, 18.12)], "silver", at=(x, y, 0), bevel=0.06, marks=0.4)
    m.mesh(place(slab(slot2d(2.75, 0.85, 0.42, (-27.35, 35.3)), 0.06, edge=0.02), at=(0, 0, 18.1)), "red", shade="point")
    m.add(block(-25.8, -23.6, 33.7, 36.9, 17.0, 19.1), "chrome")


# -- Top -------------------------------------------------------------------


def on_deck(m, shape, x, y, z, turn=0.0, zone="ink"):
    """Lays print on a face that looks up. It reads toward -x, turned by the angle around the vertical."""
    m.mesh(label(shape, (x, y, z), "y", turn=turn), zone, shade="point")


def winding(m):
    x, z = HUB
    # Lever: a flat arm between two discs of the hub, and a tall polished pad behind the dial
    arm = sg.Polygon([(-40.1, 1.0), (-40.1, -7.4), (-39.75, -8.8), (-38.95, -9.85), (-37.7, -10.65), (-33.5, -12.0), (-33.5, -18.2), (-37.45, -18.6), (-40.0, -18.0), (-42.44, -16.64), (-45.2, -14.2), (-48.35, -10.8), (-50.5, -7.9), (-54.0, -2.7)]).union(sg.Point(x, z).buffer(7.5, 40))
    m.mesh(place(slab(arm, 1.75, edge=0.2, steps=2), at=(0, 73.15, 0), matrix=UP), "control")
    m.turn([(7.55, 72.3), (7.55, 73.1), (7.4, 73.25), (6.6, 73.25)], "control", at=(x, 0, z), axis="y", bevel=0.08, marks=0.4)
    m.turn([(7.1, 72.9), (7.1, 75.8)], "void", at=(x, 0, z), axis="y", bevel=0)
    m.turn([(7.45, 75.5), (7.55, 75.6), (7.55, 76.1), (7.3, 76.35), (0, 76.42)], "control", at=(x, 0, z), axis="y", bevel=0.1, marks=0.7)

    pad = [(-17.61, -15.57), (-18.57, -13.72), (-19.75, -12.4), (-20.98, -11.88), (-28.24, -10.55), (-36.2, -9.3), (-37.06, -9.59), (-37.55, -10.57), (-37.57, -14.77), (-37.49, -17.8), (-37.04, -18.8), (-36.04, -19.35), (-34.85, -19.4), (-28.05, -18.95), (-20.36, -18.7), (-18.75, -18.1), (-17.76, -17.26), (-17.38, -16.46)]
    solid = plan(sg.Polygon(pad).buffer(-0.5).buffer(0.5, 5), 72.75, 78.05)
    solid = soft(solid, edges_at(solid, 78.05), 0.5)
    m.add(solid, "gloss")

    # Window of the frame counter in the narrow strip beside the hub
    counter = slot2d(2.35, 5.0, 0.5, (-57.0, 2.0))
    m.mesh(place(flat(counter.buffer(0.18), print=False), at=(0, DECK + 0.012, 0), matrix=UP), "void")
    m.mesh(place(flat(counter, print=False), at=(0, DECK + 0.025, 0), matrix=UP), "panel")
    on_deck(m, word("S", 1.25, 0.2), -57.0, DECK + 0.03, 2.9, zone="inkred")

    x, z = BUTTON
    m.turn([(2.15, 72.3), (2.15, 73.2), (2.0, 73.35), (1.45, 73.35)], "control", at=(x, 0, z), axis="y", bevel=0.06)
    m.turn([(1.42, 73.2), (1.42, 74.65), (1.2, 74.88), (0, 74.95)], "chrome", at=(x, 0, z), axis="y", bevel=0.08, marks=0.3)


def speeds(m):
    x, z = DIAL
    m.turn([(12.35, 72.3), (12.45, 72.5), (12.45, 74.6), (12.3, 74.75), (11.4, 74.75)], "control", at=(x, 0, z), axis="y", bevel=0.08, marks=0.3)
    m.turn([(12.0, 74.6), (12.73, 74.75), (12.73, 76.25), (12.45, 76.6), (11.85, 76.65), (11.75, 76.5)], "control", at=(x, 0, z), axis="y", bevel=0.05, marks=0.2, teeth=(40, 0.4, 74.0, 76.62, "flat"))
    face = 76.75
    m.turn([(11.75, 76.2), (11.55, 76.2)], "void", at=(x, 0, z), axis="y", bevel=0)
    m.turn([(11.6, 76.2), (11.6, 76.65), (11.5, face), (6.5, face), (6.4, 76.55), (6.1, 76.5)], "panel", at=(x, 0, z), axis="y", bevel=0.03, marks=0.25)
    m.turn([(6.15, 76.45), (5.3, 76.45), (4.9, 76.5)], "trim", at=(x, 0, z), axis="y", bevel=0)
    m.turn([(4.95, 76.4), (4.95, 76.95), (4.8, 77.08), (3.55, 77.08), (3.5, 77.0)], "silver", at=(x, 0, z), axis="y", bevel=0.04, marks=0.5)
    m.turn([(3.5, 77.02), (0, 77.02)], "panel", at=(x, 0, z), axis="y", bevel=0, marks=0.3)

    def on(shape, a, r, zone="inkdial", at=face):
        """Everything on the dial reads toward its middle. Angles run from the index toward the back."""
        b = math.radians(a)
        on_deck(m, shape, x + r * math.cos(b), at, z - r * math.sin(b), a, zone)

    on(disc2d(0.95, segments=20), 0, 0.0, at=77.02)
    for text, a, fit in (("1000", 75, 3.65), ("500", 95, 2.65), ("250", 115, 2.65), ("125", 135, 2.45), ("60", 155, 1.8), ("30", 175, 1.8), ("15", 195, 1.6), ("8", 215, 0.88), ("4", 235, 0.95), ("2", 255, 0.88), ("1", 275, 0.52), ("B", 295, 0.9)):
        on(word(text, 1.72, 0.37, fit=fit, align="left"), a, 10.85, "inkred" if text == "60" else "inkdial")
    on(word("ASA", 1.25, 0.28, fit=1.95), 32, 9.75)
    on(disc2d(0.36, segments=12), 46, 7.22)
    on(slot2d(1.75, 2.1, 0.25), 44, 9.15, "prism")
    on(word("100", 0.95, 0.16, fit=1.45), 44, 9.15, "inkcard", at=face + 0.012)
    # The letter A in a box with a point toward the index
    box = sg.Polygon([(-1.05, -1.3), (1.25, -1.3), (1.25, 1.3), (-1.05, 1.3), (-2.45, 0)]).buffer(0.12)
    letter = sg.box(-0.78, -0.98, 0.98, 0.98).difference(shapely.affinity.translate(word("A", 1.6, 0.3, fit=1.35), 0.1, 0))
    on(box.difference(letter), 0, 8.25)
    for a in (0, 180):
        on(sg.box(-0.18, -0.45, 0.18, 0.45), a, 6.05, "void", at=face + 0.01)


def deck(m):
    # Cap over the adjusting screw
    m.turn([(3.0, TOP - 0.1), (3.0, 76.75), (2.85, 76.86), (0, 76.88)], "control", at=(-0.02, 0, 4.2), axis="y", bevel=0.05, marks=0.4)
    m.turn([(3.18, TOP + 0.012), (3.0, TOP + 0.012)], "void", at=(-0.02, 0, 4.2), axis="y", bevel=0)

    # CLE in wide letters
    w = 0.6
    line = lambda *points: brush(list(points), w, smooth=False)
    z0, z1, zm = -1.2 + w / 2, 1.95 - w / 2, 0.42
    c = [(-42.05, z0), (-46.0, z0), (-46.45, z0 + 0.18), (-46.6, z0 + 0.6), (-46.6, z1 - 0.6), (-46.45, z1 - 0.18), (-46.0, z1), (-42.05, z1)]
    model = [line(*c), line((-40.85, z1), (-40.85, z0), (-37.4, z0)), line((-32.7, z1), (-36.15, z1), (-36.15, z0), (-32.7, z0)), line((-36.15, zm), (-33.0, zm))]
    on_deck(m, shapely.ops.unary_union(model), 0, TOP, 0, zone="inkmodel")

    # Exposure compensation: a bar and four figures beside the dial, each set toward its middle
    on_deck(m, slot2d(3.05, 0.9, 0.3), -11.6, TOP, 2.93)
    for text, px, pz in (("-2", -15.72, 12.41), ("-1", -12.98, 7.99), ("+1", -12.35, -2.25), ("+2", -15.30, -6.65)):
        a = math.degrees(math.atan2(DIAL[1] - pz, px - DIAL[0]))
        on_deck(m, word(text, 1.55, 0.3, spacing=0.2), px, TOP, pz, a)

    shoe(m)


def shoe(m):
    """Accessory shoe let into the deck: two bright rails over a black floor with three contacts."""
    floor = 74.35
    m.mesh(place(flat(sg.box(-10.2, -15.4, 10.0, -0.15), print=False), at=(0, floor + 0.01, 0), matrix=UP), "trim")
    x, z = -0.24, -8.05
    bed = disc2d(4.05, (x, z)).union(sg.box(-3.55, -15.4, 3.4, z))
    m.mesh(place(slab(sg.box(-6.1, -15.42, 6.3, -0.2), 0.75, edge=0.08), at=(0, floor, 0), matrix=UP), "trim")
    m.mesh(place(slab(bed, 0.95, edge=0.1), at=(0, floor, 0), matrix=UP), "trim")
    m.mesh(place(flat(sg.box(x - 0.08, -15.35, x + 0.08, -10.9), print=False), at=(0, floor + 0.96, 0), matrix=UP), "void", shade="point")
    m.turn([(2.3, 0), (2.3, 0.12), (2.1, 0.22), (0, 0.24)], "chrome", at=(x, floor + 0.95, z), axis="y", bevel=0.04, marks=0.4)
    for px in (1.82, -2.17):
        m.turn([(0.8, 0), (0.8, 0.1), (0.6, 0.2), (0, 0.22)], "chrome", at=(px, floor + 0.95, -13.1), axis="y", bevel=0.04, segments=24)

    # Rails, bent from one sheet: a wall outside that turns over into the rail, whose corners are cut off
    for x0, x1, wall in ((6.5, 9.75, 1), (-10.45, -6.3, -1)):
        low, high, out, inner, thick = floor + 0.02, 77.6, x1 if wall > 0 else x0, x0 if wall > 0 else x1, 0.68
        q = np.radians(np.linspace(0, 90, 7))
        turn = [(out - wall * (0.95 - 0.95 * math.cos(a)), high - 0.95 + 0.95 * math.sin(a)) for a in q]
        turn_in = [(out - wall * (0.95 - 0.27 * math.cos(a)), high - 0.95 + 0.27 * math.sin(a)) for a in reversed(q)]
        rail = sg.Polygon([(out, low), *turn, (inner, high), (inner, high - thick), *turn_in, (out - wall * thick, low)])
        cut = 0.75
        top = sg.Polygon([(x0 + cut, 0.2), (x1 - cut, 0.2), (x1, 0.2 - cut), (x1, -14.5 + cut), (x1 - cut, -14.5), (x0 + cut, -14.5), (x0, -14.5 + cut), (x0, 0.2 - cut)])
        solid = face_on(rail, -14.5, 0.2) & plan(top, low - 1, high + 1)
        m.add(soft(solid, [e for e in edges_at(solid, high) if abs(e.center().X - out) > 0.5], 0.12), "silver")
        a, b = sorted((out - wall * 0.05, out - wall * thick))
        m.add(block(a, b, low, high - 0.9, -14.95, 0.6), "silver")
        # Spring below
        a, b = sorted((out - wall * 0.75, inner + wall * 0.3))
        q = np.linspace(-0.8, -13.5, 11)
        rise = lambda t: 75.3 + 1.1 * max(0.0, 1 - ((t + 7.5) / 6.0) ** 2)
        m.mesh(sheet([[(px, rise(t), t) for t in q] for px in (a, b)], up=(0, 1.0, 0)), "chrome", shade="point")
    m.mesh(label(shapely.affinity.rotate(engraved("1072846", 1.35, 0.13, spacing=0.4), 90, origin=(0, 0)), (-8.4, 77.6, -7.4), "y"), "inkmodelserial", shade="point")


# -- Ends ------------------------------------------------------------------


def ends(m):
    # Hinge: a rod half sunk into one end, with a slanted cap on either plate
    x, z = -62.15, 0.45
    m.turn([(1.28, 8.1), (1.28, 58.0), (0, 58.0)], "door", at=(x, 0, z), axis="y", bevel=0.05, marks=0.2)
    for y in (57.4, 8.7):
        m.turn([(1.3, y - 0.07), (1.3, y + 0.07)], "void", at=(x, 0, z), axis="y", bevel=0)
    for y0, y1, lean, zone in ((58.12, 63.6, 1, "plate"), (1.9, 7.95, -1, "foot")):
        cap = Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(1.3, y1 - y0)
        tip = y1 if lean > 0 else y0
        cut = Plane(origin=(-61.0, tip, z), x_dir=(0, 0, 1), z_dir=(-0.8, 0.6 * lean, 0))
        cap -= Location(cut) * Pos(0, 0, 5) * Box(20, 20, 10)
        m.add(cap, zone)

    # Latch of the door: a flat bar let into the other end
    bar = ground(6.95, 59.75, grow=0.12) - ground(0, 60, grow=-0.8)
    bar &= block(50, 70, 0, 60, 2.55, 6.15)
    m.add(bar, "control")
    m.add((ground(6.8, 59.9, grow=-0.3) - ground(0, 61, grow=-1.2)) & block(50, 70, 0, 61, 2.3, 6.4), "void")

    # Flash socket, flush with the end
    x, y, z = 61.75, 68.7, 1.95
    m.turn([(4.15, 0.13), (3.95, 0.13)], "void", at=(x, y, z), axis="x", bevel=0)
    m.turn([(3.95, 0), (3.95, 0.2), (2.25, 0.2), (2.15, 0.1), (2.15, -2.0)], "control", at=(x, y, z), axis="x", bevel=0.05, marks=0.3)
    m.turn([(2.2, -1.2), (0, -1.2)], "void", at=(x, y, z), axis="x", bevel=0)
    m.turn([(1.55, -1.2), (1.55, -0.45), (1.3, -0.35), (1.05, -0.45), (1.05, -1.1), (0, -1.1)], "chrome", at=(x, y, z), axis="x", bevel=0.03, segments=24)

    # Strap lugs: a drilled tongue on a black shoe that follows the end of the body
    for side, eye, dz in ((-1, 63.3, 0.0), (1, 62.1, -1.2)):
        y = 51.45
        on_end = Plane(origin=(0, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
        shape = lambda points, r: solid2d(sg.Polygon(points).buffer(-r).buffer(r, 6), on_end)
        rim = [(z + dz, h) for z, h in ((6.95, 48.9), (8.4, 47.6), (13.1, 47.6), (14.6, 48.9), (14.6, 54.1), (13.1, 55.4), (8.4, 55.4), (6.95, 54.1))]
        pad = ground(47, 56, grow=1.0) & extrude(shape(rim, 0.3), amount=70 * side)
        pad = soft(pad, [e for e in pad.edges() if abs(e.center().X) > 60.0 and e.bounding_box().max.X * side > 60.5], 0.3)
        m.add(pad, "gloss", fine=1.0 if m.hero else 2.0)

        flip = lambda shape: shapely.affinity.scale(shape, side, 1, origin=(0, 0))
        front = sg.Polygon([(59.0, y - 2.95), (eye, y - 2.9), (eye, y + 2.9), (59.0, y + 3.05)]).union(sg.Point(eye, y).buffer(2.95, 32))
        above = sg.Polygon([(59.0, 7.9), (61.0, 8.15), (eye, 9.9), *[(eye + 1.0 + 2.05 * math.cos(t), 11.7 + 1.62 * math.sin(t)) for t in np.radians(np.linspace(-85, 85, 19))], (eye, 13.35), (61.0, 14.05), (59.0, 14.3)])
        end = [(7.5, y - 2.0), (8.7, y - 2.7), (10.0, y - 3.0), (12.4, y - 3.0), (13.6, y - 2.7), (14.6, y - 2.0), (14.6, y + 2.0), (13.6, y + 2.7), (12.4, y + 3.0), (10.0, y + 3.0), (8.7, y + 2.7), (7.5, y + 2.0)]
        lug = face_on(flip(front), 5, 17) & plan(flip(above), y - 5, y + 5) & extrude(shape(end, 0.0), amount=70 * side)
        lug = Pos(0, 0, dz) * lug - Pos(side * eye, y, 11.7) * Cylinder(1.68, 12)
        lug = soft(lug, [e for e in lug.edges() if e.geom_type == GeomType.CIRCLE and abs(e.radius - 1.68) < 0.01] or [], 0.12)
        m.add(lug, "chrome", fine=0.6 if m.hero else 1.6)


# -- Back ------------------------------------------------------------------


def frame2d(x0, y0, x1, y1, r, z, n=6):
    """A closed outline with round corners at one depth, to be skinned with others."""
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        out += [(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in np.radians(np.linspace(a0, a0 + 90, n))]
    return [*out, out[0]]


def _loft(rings, smooth=40):
    """Skin over closed outlines that have the same number of points, seen from behind the camera."""
    grid = np.array(rings, float)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], -normal[good] / size[good][:, None], smooth)


def _behind(shape, z):
    """A flat shape drawn in (x, y) that faces the back of the camera."""
    v, n, f = flat(shape, print=False)
    return _outward(np.column_stack([v[:, :2], np.full(len(v), z)]), np.tile([0.0, 0, -1.0], (len(v), 1)), f)


def back(m):
    n = 7 if m.hero else 3
    ring = lambda *a: frame2d(*a, n=n)
    # Frame around the eyepiece and the tunnel to its glass
    x0, y0, x1, y1 = 34.4, 61.3, 53.45, 75.05
    m.mesh(_loft([ring(x0, y0, x1, y1, 1.3, BACK + 0.1), ring(x0, y0, x1, y1, 1.3, -17.45), ring(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1, 1.2, -17.65), ring(x0 + 0.32, y0 + 0.32, x1 - 0.32, y1 - 0.32, 1.0, -17.75), ring(x0 + 1.35, y0 + 1.25, x1 - 1.25, y1 - 1.45, 0.5, -17.75), ring(x0 + 1.5, y0 + 1.38, x1 - 1.38, y1 - 1.58, 0.4, -17.6), ring(x0 + 1.5, y0 + 1.38, x1 - 1.38, y1 - 1.58, 0.4, -11.9)]), "gloss")
    m.mesh(_behind(sg.box(35.8, 62.6, 52.2, 73.6), -11.95), "mask")
    m.mesh(_behind(sg.box(35.8, 62.6, 49.1, 73.6), -12.0), "eye")

    # Holder for the end of a film box: a sloping frame, a stepped edge, and a card with film speeds
    x0, y0, x1, y1 = -21.1, 14.6, 27.8, 48.4
    base = BACK + 0.12
    rings = [ring(x0, y0, x1, y1, 1.6, base), ring(x0 + 0.1, y0 + 0.1, x1 - 0.1, y1 - 0.1, 1.5, base - 0.55), ring(x0 + 0.5, y0 + 0.5, x1 - 0.5, y1 - 0.5, 1.2, base - 0.85)]
    rings += [ring(x0 + 2.45, y0 + 2.4, x1 - 2.45, y1 - 2.2, 1.6, -17.15), ring(x0 + 2.9, y0 + 2.8, x1 - 2.9, y1 - 2.6, 1.8, -17.4)]
    a0, b0, a1, b1 = -13.0, 21.0, 18.5, 44.4
    rings += [ring(a0 - 1.1, b0 - 1.0, a1 + 1.1, b1 + 0.9, 2.6, -17.4), ring(a0 - 0.7, b0 - 0.7, a1 + 0.7, b1 + 0.6, 2.4, -17.2), ring(a0 - 0.65, b0 - 0.65, a1 + 0.65, b1 + 0.55, 2.4, -16.7), ring(a0 - 0.1, b0 - 0.1, a1 + 0.1, b1 + 0.1, 2.1, -16.65), ring(a0, b0, a1, b1, 2.0, -16.5), ring(a0, b0, a1, b1, 2.0, BACK + 0.2)]
    m.mesh(_loft(rings, smooth=32), "gloss")
    card = -15.62
    m.mesh(_behind(sg.box(a0 - 0.1, b0 - 0.1, a1 + 0.1, b1 + 0.1), card), "panel")

    marks = []

    def put(shape, x, y):
        """Print on the card, mirrored since it is read from behind."""
        marks.append(shapely.affinity.translate(shapely.affinity.scale(shape, -1, 1, origin=(0, 0)), x, y))

    head = dict(tall=1.98, stroke=0.38)
    put(word("DIN", **head, fit=3.85, align="left"), 15.5, 41.45)
    put(word("ASA", **head, fit=4.15, align="right"), 5.12, 41.45)
    marks.append(slot2d(0.36, 15.6, 0.1, (4.0, 34.4)))
    row = [37.8, 34.4, 31.0, 27.6]
    fig = dict(tall=1.71, stroke=0.32)
    for y, din, asa in zip(row, ("12", "15", "18", "21"), ("12", "25", "50", "100")):
        put(word(din, **fig, fit=1.8, align="left"), 14.5, y)
        put(word(asa, **fig, fit=2.75 if asa == "100" else 1.8, align="right"), 6.48, y)
    right = [41.1, 37.75, 34.35, 31.0, 27.6]
    for y, din, asa in zip(right, ("24", "27", "30", "33", "36"), ("200", "400", "800", "1600", "3200")):
        put(word(din, **fig, fit=1.95, align="left"), 1.53, y)
        put(word(asa, **fig, fit=3.7 if len(asa) == 4 else 2.85, align="right"), -7.62, y)
    for x, rows, ends in ((10.58, row, -1), (-2.6, right, 1)):
        marks += [disc2d(0.37, (x, y), segments=14) for y in rows]
        step = abs(rows[1] - rows[0]) / 3
        small = [y - step * k for y in rows[:-1] for k in (1, 2)] + ([rows[-1] - step] if ends < 0 else [rows[0] + step])
        marks += [disc2d(0.2, (x, y), segments=10) for y in small]
    put(word("JAPAN", 1.41, 0.24, fit=5.87, align="left"), -1.74, 21.9)
    print_behind(m, marks, card, "inkcard")
    maker = []
    for text, x0, x1 in (("MINOLTA", 16.74, 9.0), ("CAMERA", 7.4, -0.45), ("CO.,", -1.9, -4.85), ("LTD.", -5.45, -9.2)):
        maker.append(shapely.affinity.translate(shapely.affinity.scale(word(text, 1.41, 0.26, fit=x0 - x1, align="left"), -1, 1, origin=(0, 0)), x0, 24.0))
    print_behind(m, maker, card, "inkmakercard")


def print_behind(m, shapes, z, zone):
    shape = shapely.affinity.scale(shapely.ops.unary_union(shapes), -1, 1, origin=(0, 0))
    m.mesh(label(shape, (0, 0, z), "-z"), zone, shade="point")


# -- Base ------------------------------------------------------------------


def underneath(m):
    # Rewind crank, folded flat into its disc
    x, z = CRANK
    m.turn([(12.28, -0.6), (12.28, -3.0), (11.0, -3.0)], "trim", at=(x, 0, z), axis="-y", bevel=0)
    m.turn([(12.6, -3.0), (0, -3.0)], "trim", at=(x, 0, z), axis="-y", bevel=0)
    along = np.array([-14.2, 6.5]) / math.hypot(14.2, 6.5)
    across = np.array([-along[1], along[0]])
    tip, end = np.array([51.0, -2.4]), np.array([36.8, 4.1])
    teeth = 110 if m.hero else 24
    rim = [(11.25 - (0.28 if (i // 2) % 2 else 0), 2 * math.pi * i / (teeth * 4)) for i in range(teeth * 4)]
    disc = sg.Polygon([(x + r * math.cos(a), z + r * math.sin(a)) for r, a in rim])
    for s in (-1, 1):
        disc = disc.difference(sg.Point(*(tip + across * s * 3.5 - along * 1.3)).buffer(3.4, 20))
    bed = sg.Polygon([tuple(p) for p in (tip + across * 2.6 - along * 5, tip - across * 2.6 - along * 5, end - across * 2.6 + along * 1.4, end + across * 2.6 + along * 1.4)])
    down = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1, 0]])
    v, n, f = slab(disc.difference(bed), 1.2, edge=0.12)
    lie = lambda mesh, y: _outward(mesh[0] @ down.T + [0, y, 0], mesh[1] @ down.T, mesh[2])
    m.mesh(lie((v, n, f), 2.2), "control")
    m.mesh(lie(flat(sg.Point(x, z).buffer(10.6, 24), print=False), 1.9), "void")
    arm = sg.Point(*tip).buffer(2.35, 24).union(sg.Polygon([tuple(p) for p in (tip + across * 2.35, tip - across * 2.35, end - across * 2.35, end + across * 2.35)]))
    m.mesh(lie(slab(arm, 1.0, edge=0.2, steps=3), 1.85), "silver")
    hinge = sg.Polygon([tuple(p) for p in (end + across * 2.35 + along * 0.15, end - across * 2.35 + along * 0.15, end - across * 2.35 + along * 1.35, end + across * 2.35 + along * 1.35)])
    m.mesh(lie(slab(hinge, 0.8, edge=0.2), 1.85), "gloss")
    bend = brush([(50.6, 4.6), (49.4, 6.0), (47.6, 7.3), (45.2, 8.05)], 0.62)
    head = sg.Polygon([(43.0, 8.1), (45.15, 9.05), (45.3, 7.05)]).buffer(0.1)
    m.mesh(lie(flat(bend.union(head)), 0.985), "inkdial", shade="point")

    # Battery door with grip grooves and one engraved stroke
    lid = slot2d(28.15, 13.0, 1.6, (-22.3, 4.4))
    slots = [sg.box(u - 0.33, 0.0, u + 0.33, 8.6) for u in np.linspace(-33.87, -17.65, 17)]
    m.mesh(lie(slab(lid.difference(shapely.ops.unary_union(slots)), 0.7, edge=0.08), 0.75), "panel")
    m.mesh(lie(flat(sg.box(-34.4, -0.2, -17.1, 8.8), print=False), 0.5), "void")
    m.mesh(lie(flat(brush([(-12.63, 4.05), (-15.11, 6.37)], 0.22, smooth=False)), 0.045), "void", shade="point")

    # Battery test button in its trough, and the letters beside it
    m.mesh(lie(flat(sg.box(-19.4, -9.7, -10.1, -6.3), print=False), 1.45), "trim")
    m.turn([(1.3, -1.6), (1.3, -0.3), (1.0, -0.05), (0, 0.0)], "silver", at=(-14.5, 0, -7.74), axis="-y", bevel=0.1, marks=0.2)
    m.mesh(label(engraved("B.C.", 1.4, 0.3, spacing=0.3), (-14.7, 0, -4.7), "-y"), "inkblack", shade="point")

    # Rewind button in its bay, a screw, and the tripod socket
    m.turn([(2.15, -3.5), (2.15, -1.6)], "void", at=(-33.6, 0, -8.4), axis="-y", bevel=0)
    m.turn([(1.55, -3.0), (1.55, -0.35), (1.25, -0.05), (0, 0.0)], "silver", at=(-33.5, 0, -8.2), axis="-y", bevel=0.1, marks=0.2)
    m.mesh(place(screw(1.5, height=0.3, slot=False, dome=0.12), at=(-39.9, 0.62, 4.9), axis="-y"), "gloss", shade="point")
    m.turn([(1.78, -0.62), (0, -0.62)], "void", at=(-39.9, 0, 4.9), axis="-y", bevel=0)
    if m.hero:
        bar = sg.box(-0.85, -0.17, 0.85, 0.17)
        m.mesh(label(bar.union(shapely.affinity.rotate(bar, 90)), (-39.9, 0.19, 4.9), "-y", turn=20), "void", shade="point")
    thread = [(3.0 - 0.28 * (i % 2), -1.0 - 0.32 * i) for i in range(20)] if m.hero else []
    m.turn([(3.72, -0.4), (3.72, 0.02), (3.62, 0.06), (3.5, 0.04), (2.95, -0.28), *thread, (2.8, -7.5), (0, -7.5)], "chrome", at=(-46.1, 0, 0.6), axis="-y", bevel=0, marks=0.2)


# -- Lens ------------------------------------------------------------------


def lens(m):
    """M-Rokkor 40 mm f/2. Heights are measured from its flange, angles from the index at the top."""
    x, y = LENS

    def turn(profile, zone="barrel", teeth=None, **options):
        teeth = teeth and (*teeth[:2], teeth[2] + MOUNT, teeth[3] + MOUNT, *teeth[4:])
        m.turn([(r, h + MOUNT) for r, h in tall(profile)], zone, at=(x, y, 0), teeth=teeth, **options)

    def on(mesh, zone="inklens"):
        m.mesh(place(mesh, at=(x, y, MOUNT)), zone, shade="point")

    def write(items, radius, height, tall, stroke, zone="inklens", width=1.0, spacing=0.12):
        for a, text in items:
            on(around(word(text, tall, stroke, width=width, spacing=spacing), radius, height, at_angle=90 + a), zone)

    # Flange, then the fixed ring with the scale for depth of field, ribbed at both sides
    turn([(24.6, -0.2), (24.6, 0.9), (24.45, 1.0), (23.5, 1.0)], "flange", bevel=0.05)
    turn([(23.9, 0.9), (23.9, 2.3)], "void", bevel=0)
    fixed = [(23.9, 2.0), (25.4, 2.0), (25.5, 2.1), (25.5, 9.75), (25.4, 9.85), (24.13, 10.0), (24.1, 9.6), (24.1, 7.0)]
    if m.hero:
        mesh = ribbed(tall(fixed), 25.5, 0.8, [(160.8, 219.5), (320.5, 360.0), (0.0, 19.2)], 2.95, duty=0.36)
        m.mesh(place(mesh, at=(x, y, MOUNT)), "barrel", shade="point", turned=(np.array([x, y, 0.0]), np.array([0, 0, 1.0]), 0.3))
    else:
        turn(fixed)
    write([(s * a, t) for a, t in ((23.5, "16"), (16.6, "11"), (11.8, "8"), (5.9, "4")) for s in (-1, 1)] + [(0, "2.8")], 25.5, 4.72, 1.6, 0.28, spacing=0.16)
    k = 25.5 * math.pi / 180
    at = lambda a, h: (a * k, h - 8.0)
    line = lambda *points: brush([at(*p) for p in points], 0.24, smooth=False)
    lines = [line((s * a, 9.9), (s * a, 6.05)) for a in (23.5, 16.6, 11.75, 5.9) for s in (-1, 1)]
    lines += [line((-8.25, 9.9), (-8.25, 7.3)), line((7.3, 9.9), (7.3, 7.3))]
    lines += [line((s * 4.15, 9.9), (s * 4.15, 7.45), (s * 2.9, 6.05)) for s in (-1, 1)]
    lines += [line((0, 9.9), (0, 8.8)), sg.Polygon([at(0, 9.5), at(-1.65, 6.68), at(1.65, 6.68)]).buffer(0.05)]
    on(around(shapely.ops.unary_union(lines).intersection(sg.box(-20, -4, 20, 1.72)), 25.5, 8.0))
    write([(8.0, "R")], 25.5, 6.08, 1.45, 0.24, "inkred")
    write([(-150.2 + 3.13 * (i - 3), ch) for i, ch in enumerate("2064159")], 25.5, 5.77, 1.5, 0.24, "inkmodellens", width=1.12)
    made = word("LENS MADE IN JAPAN", 1.56, 0.2, fit=45.5 * k, spacing=0.3)
    on(around(made, 25.5, 5.72, at_angle=90 - 197.4), "inkgold")
    ball(m)

    # Focusing ring
    turn([(23.7, 9.0), (23.7, 10.5), (23.87, 10.62), (23.87, 16.0), (23.7, 16.15), (22.35, 16.2), (22.3, 15.0)], bevel=0.05, marks=0.3)
    turn([(23.87, 10.25), (23.87, 10.45), (23.6, 10.5)], bevel=0.03, marks=0.2)
    turn([(24.15, 9.3), (23.6, 9.3)], "void", bevel=0)
    write([(-95.3, "2.7"), (-83.6, "3"), (-70.8, "3.5"), (-48.1, "5"), (-39.6, "6"), (-23.2, "10"), (-9.1, "25"), (20.0, "ft")], 23.87, 14.53, 1.92, 0.3, "inkfeet", width=1.2)
    write([(-96.8, "0.8"), (-84.9, "0.9"), (-75.9, "1"), (-62.1, "1.2"), (-48.8, "1.5"), (-36.0, "2"), (-23.7, "3"), (-13.9, "5"), (-6.9, "10"), (20.0, "m")], 23.87, 11.93, 1.84, 0.29, width=1.2)
    eight = [brush([(s * 0.64 + 0.62 * math.cos(t), 0.43 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 29)], 0.24, smooth=False) for s in (-1, 1)]
    on(around(shapely.ops.unary_union(eight), 23.87, 13.24))
    tab(m)

    # Fixed ring with the apertures, then the front tube that carries the index and the toothed grip
    turn([(22.35, 15.6), (21.8, 15.6)], "void", bevel=0)
    turn([(21.95, 15.0), (22.0, 16.5), (22.13, 16.6), (22.13, 21.4), (22.0, 21.53), (21.3, 21.55)], bevel=0.05, marks=0.3)
    write([(-49.2 + 16.4 * i, text) for i, text in enumerate(("2", "2.8", "4", "5.6", "8", "11", "16"))], 22.13, 20.0, 2.05, 0.27, width=1.2)
    spot(m, 180.0, 16.95)
    turn([(21.3, 21.2), (20.9, 21.2)], "void", bevel=0)
    turn([(20.97, 21.0), (20.97, 24.8), (20.75, 25.1), (20.45, 25.18), (20.25, 25.0)], bevel=0.08, marks=0.3)
    on(around(disc2d(0.68), 20.97, 22.9))
    grip(m)

    # Inside: the filter thread, a step with two notches, the ring with the names, and a ribbed cone down to the glass
    thread = []
    for i in range(6 if m.hero else 1):
        thread += [(20.25, 25.0 - i * 0.45), (19.95, 24.78 - i * 0.45)]
    turn([*thread, (19.95, 22.0), (18.05, 21.95), (17.95, 21.7), (17.95, 20.6), (17.6, 20.6)], "tube", bevel=0, segments=96, marks=0.2)
    turn([(17.55, 20.6), (17.55, 21.0), (17.45, 21.1), (13.75, 21.1), (13.65, 21.0)], "plaque", bevel=0.03, marks=0.3)
    on(place(flat(disc2d(16.95, inner=16.85, segments=96 if m.hero else 24), print=False), at=(0, 0, 21.112)), "void")
    cone = [(13.65, 21.0)]
    steps = 8 if m.hero else 1
    for i in range(steps):
        r, h, r1, h1 = 13.6 - 1.55 * i / steps, 20.9 - 3.1 * i / steps, 13.6 - 1.55 * (i + 1) / steps, 20.9 - 3.1 * (i + 1) / steps
        cone += [(r, h1 + 0.12), (r1, h1)]
    turn([*cone, (12.0, 17.6), (11.2, 17.45), (11.1, 16.8)], "tube", bevel=0, segments=96, marks=0.2)
    for c in (63.2, 243.2):
        notch = shapely.affinity.rotate(sg.box(18.5, -0.42, 19.95, 0.42), 90 - c, origin=(0, 0))
        on(place(flat(notch, print=False), at=(0, 0, 22.03)), "void")

    def name(items, zone, tall=1.62, stroke=0.23, radius=14.95):
        """Letters where they stand in the photo, clockwise from the index."""
        for c, ch, width in items:
            shape = engraved(ch, tall - stroke, stroke, width=width, slant=10 if ch == "m" else 0)
            a, _, b, _ = shape.bounds
            on(ring_text(shapely.affinity.translate(shape, -(a + b) / 2, 0), radius, 21.1, at_angle=90 - c), zone)

    name([(2.9, "M", 1.25), (9.4, "I", 1), (14.7, "N", 1.3), (22.7, "O", 1.6), (29.6, "L", 1.15), (35.3, "T", 1.2), (41.7, "A", 1.4)], "inkmakerlens")
    name([(120.0, "M", 1.25), (127.6, "-", 1.4), (134.2, "R", 1.2), (142.7, "O", 1.6), (150.4, "K", 1.2), (157.9, "K", 1.2), (165.6, "O", 1.6), (173.4, "R", 1.2)], "inkmakerlens")
    name([(191.6, "4", 1.3), (198.9, "0", 1.6), (206.6, "m", 1.15), (212.7, "m", 1.15), (222.8, "1", 1.0), (227.2, ":", 1.0), (233.4, "2", 1.25)], "inkcard")
    small = [(260.9, "4", 1.3), (266.8, "0", 1.6), (270.4, ".", 1.0), (273.4, "5", 1.25), (279.8, "m", 1.15), (285.2, "m", 1.15)]
    name(small, "inkcard", tall=1.36, stroke=0.2)
    phi = brush([(0.44 * math.cos(t), 0.44 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)], 0.2, smooth=False).union(brush([(-0.12, -0.6), (0.12, 0.6)], 0.2, smooth=False))
    on(ring_text(phi, 14.95, 21.1, at_angle=90 - 253.7), "inkcard")

    m.lens(Glass(at=(x, y, MOUNT + 17.4), radius=11.2, bulge=2.0, depth=26, iris=8.2, blades=8, coats=("#315962", "#cf9f6d", "#dda681"), strength=1.0))


def tall(profile, clear=0.75):
    """Adds points close to both ends of every long wall, so that paint wears thin at its edges and nowhere else."""
    out = [profile[0]]
    for a, b in zip(profile, profile[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        if length > 2:
            out += [tuple(p + (q - p) * t for p, q in zip(a, b)) for t in (clear / length, 1 - clear / length)]
        out.append(b)
    return out


def on_barrel(a, radius, height):
    """Place and frame of something that stands on a barrel: sideways, along the axis, outward."""
    a = math.radians(90 + a)
    outward, side = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
    return np.array([*LENS, MOUNT + height]) + outward * radius, np.column_stack([side, [0, 0, 1.0], outward])


def ball(m):
    """Red ball that marks how the lens goes on."""
    at, lie = on_barrel(60.3, 25.35, 4.5)
    m.mesh(place(lathe([(1.75, 0.16), (1.5, 0.18), (0, 0.18)], segments=30, bevel=0), at=at, matrix=lie), "void", shade="point")
    m.mesh(place(lathe([(1.52, -0.2), (1.52, 0.4), (1.38, 0.95), (1.0, 1.35), (0.5, 1.58), (0, 1.62)], segments=32, bevel=0.3, smooth=60), at=at, matrix=lie), "red", shade="point")


def spot(m, a, height):
    """Set screw in the ring behind the apertures."""
    at, lie = on_barrel(a, 22.05, height)
    m.mesh(place(lathe([(1.25, 0.11), (0, 0.11)], segments=24, bevel=0), at=at, matrix=lie), "void", shade="point")
    m.mesh(place(screw(0.85, height=0.2, turn=40, width=0.25), at=at, matrix=lie), "gloss", shade="point")


def grip(m):
    """Toothed ring of the aperture, cut away on both sides of the index."""
    x, y = LENS
    a0, a1, pitch = 90 + 58.6, 90 + 302.4, 3.75
    inner, land, sink = 21.25, 23.7, 0.45
    p = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    outer = []
    if m.hero:
        count = int((a1 - a0 - 6.5) / pitch)
        start = (a0 + a1 - count * pitch) / 2
        outer += [p(land, a) for a in np.linspace(a0, start, 3)]
        for i in range(count):
            t = start + (i + 0.5) * pitch
            outer += [p(land, t - 1.28), p(land - sink, t - 0.95), p(land - sink, t + 0.95), p(land, t + 1.28)]
        outer += [p(land, a) for a in np.linspace(start + count * pitch, a1, 3)]
    else:
        outer += [p(land - 0.2, a) for a in np.linspace(a0, a1, 40)]
    # The ends are cut at a slant, so that the inner edge reaches further round
    lip = [p(inner, a) for a in np.linspace(a1 + 3.0, a0 - 3.0, 90 if m.hero else 30)]
    ring = sg.Polygon([*outer, *lip])
    v, n, f = slab(ring, 1.72, edge=0.06, steps=1)
    # Its face falls away toward the rim
    v = np.array(v, float)
    out = np.hypot(v[:, 0], v[:, 1])
    v[:, 2] += np.where(v[:, 2] > 0.8, (land - out) / (land - inner) * 0.55, 0)
    m.mesh(place((v, n, f), at=(x, y, MOUNT + 22.17)), "barrel", turned=(np.array([x, y, 0.0]), np.array([0, 0, 1.0]), 0.3))
    band = [p(22.95, a) for a in np.linspace(a0, a1, 80 if m.hero else 24)] + [p(inner, a) for a in np.linspace(a1, a0, 80 if m.hero else 24)]
    m.mesh(place(slab(sg.Polygon(band), 0.55, edge=0.04), at=(x, y, MOUNT + 21.63)), "barrel")


def tab(m):
    """Finger rest of the focusing ring: a walled block, open toward the front, with a ribbed crest."""
    x, y = LENS
    middle = 90 + 126.9
    p = lambda r, a: (r * math.cos(math.radians(middle + a)), r * math.sin(math.radians(middle + a)))
    half = [(23.6, 21.6), (25.0, 20.2), (27.6, 17.6), (28.35, 16.2), (30.6, 5.4)]
    crest = [(30.75, a) for a in np.linspace(5.0, -5.0, 9)]
    outline = [*half, *crest, *[(r, -a) for r, a in reversed(half)]]
    foot = [(23.6, a) for a in np.linspace(-21.0, 21.0, 16)]
    block2d = sg.Polygon([p(*q) for q in outline + foot]).buffer(-0.45, 6).buffer(0.45, 6)
    hollow = sg.Polygon([p(*q) for q in [(24.3, 17.8), (27.0, 15.8), (28.6, 6.2), (28.6, -6.2), (27.0, -15.8), (24.3, -17.8), (24.3, -9), (24.3, 0), (24.3, 9)]]).buffer(-0.3).buffer(0.3, 4)
    m.mesh(place(slab(block2d.difference(hollow), 3.75, edge=0.35, steps=3), at=(x, y, MOUNT + 10.25)), "barrel")
    m.mesh(place(flat(hollow.buffer(0.2), print=False), at=(x, y, MOUNT + 12.2)), "barrel")
    under = flat(block2d, print=False)
    m.mesh(place(_outward(under[0], -under[1], under[2]), at=(x, y, MOUNT + 10.25)), "barrel")

    # Ribs that run up the outer wall and over the crest
    count = 7
    side = [(30.6, 10.4), (30.95, 11.2), (30.95, 15.6), (30.7, 16.3), (30.1, 16.75), (29.2, 16.75), (27.0, 16.35), (26.5, 16.1)]
    inside = [(26.5, 15.3), (28.6, 15.3), (28.9, 14.6), (28.9, 10.4)]
    for i in range(count):
        a = math.radians(middle + (i - (count - 1) / 2) * 1.88)
        outward, along = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        rib = sg.Polygon([(r, h) for r, h in side + inside])
        v, n, f = slab(rib.buffer(-0.02), 0.46, edge=0.2, steps=2)
        both = []
        for s in (1, -1):
            lie = np.column_stack([outward, [0, 0, 1.0], along * s])
            both.append(_outward(v @ lie.T, n @ lie.T, f))
        m.mesh(place(merge(both), at=(x, y, MOUNT)), "barrel")
    core = [(r - 0.3 if r > 28 else r, h - (0.3 if h > 16 else 0)) for r, h in side] + inside
    spread = np.radians(np.linspace(-6.0, 6.0, 7) + middle)
    ring = [(r, h) for r, h in core]
    grid = np.array([[(r * math.cos(a), r * math.sin(a), h) for r, h in [*ring, ring[0]]] for a in spread])
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    m.mesh(place(_soften(quads, normal, 32), at=(x, y, MOUNT)), "barrel")


def ribbed(profile, radius, depth, arcs, pitch, duty=0.6):
    """
    A turned ring with straight grooves cut into parts of it, all the way through its ends. arcs are (from, to)
    in degrees, pitch is the angle from rib to rib. The grooves go no deeper than radius - depth.
    """
    around, sink = [], []
    a = 0.0
    for a0, a1 in sorted(arcs):
        around += list(np.arange(a, a0 - 1e-6, 3.0)) if a0 > a else []
        sink += [0.0] * (len(around) - len(sink))
        count = max(int(round((a1 - a0) / pitch)), 1)
        step = (a1 - a0) / count
        for i in range(count):
            t = a0 + i * step
            gap = (1 - duty) * step
            around += [t, t + gap * 0.2, t + gap * 0.8, t + gap]
            sink += [0.0, 1.0, 1.0, 0.0]
        a = a1
    rest = list(np.arange(a, 360, 3.0)) + [360.0]
    around += rest
    sink += [0.0] * len(rest)
    around, sink = np.radians(np.array(around)), np.array(sink)
    rings = []
    for r, z in rounded(profile, 0.1):
        rr = np.where(sink > 0, np.minimum(r, radius - depth * sink), r)
        rings.append(np.stack([rr * np.cos(around), rr * np.sin(around), np.full_like(around, z)], 1))
    grid = np.array(rings)
    quads = np.stack([grid[:-1, :-1], grid[:-1, 1:], grid[1:, 1:], grid[1:, :-1]], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    return _soften(quads[good], normal[good] / size[good][:, None], 32)
