"""
Leica M3 (1954 to 1966), silver chrome, with the collapsible Elmar 50 mm f/2.8.

Measured from three photos of one camera (front, top and angle).
"""

from kit import *
from parts import edges_at, lug_eye, soft

ZONES = {
    "chrome": "chrome#d9d9df",
    "bright": "chrome-bright#e3e4ec",
    "turned": "chrome-turned#c8c8cd",
    "knurl": "chrome-turned#9e9d9d",
    "skin": "vulcanite@0.75*0.92~0.84#08080b",
    "doorskin": "vulcanite@0.85*1.4#151318",
    "lens": "chrome-turned",
    "tube": "chrome-bright",
    "black": "matte-black",
    "inner": "anodised",
    "screw": "gloss-black",
    "dial": "aluminium",
    "white": "enamel-white",
    "red": "enamel-red",
    "window": "window",
    "mask": "window-frame",
    "eye": "window-eye",
    "pane": "window-eye#6f7c8e",
    "gold": "window-gold",
    "frost": "frosted",
    "door": "satin-black~0.45#0b0b0e",
    "ring": "enamel~0.55#110b0b",
    "ivory": "plastic-smooth#cec4ab",
    "socket": "brass#cdbd92",
    "hollow": "void",
    "ink": "ink-black",
    "lensink": "ink-black",
    # Names and numbers, left out when the body stands in for another camera
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkmakerlens": "ink-black",
    "inkmodellens": "ink-black",
    "dialink": "ink-black",
    "inkred": "ink-red",
    "inkwhite": "ink-white",
}

FACTORY = "chrome"
ROLES = {"metal": ["chrome"], "base": [], "ink": ["ink", "inkmaker", "inkmodel"], "skin": ["skin", "doorskin"], "barrel": ["lens"], "barrel-ink": ["lensink", "inkmakerlens", "inkmodellens"]}

F = View(centre=(960, 640), scale=10.66, distance=800, origin=(2.58, 36.4))

W, BACK, FRONT = 138.0, -16.6, 16.0
MID, DEPTH = (FRONT + BACK) / 2, FRONT - BACK
LENS = (10.2, 32.5)


def stadium(width, depth, z, y0, y1):
    plane = Plane(origin=(0, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(plane * RectangleRounded(width, depth, depth / 2 - 0.02), amount=y1 - y0)


def build(m):
    shell(m)
    windows(m)
    top_controls(m)
    front_controls(m)
    back(m)
    underneath(m)
    lens(m)


# -- Body ------------------------------------------------------------------


def shell(m):
    # Base plate with its round tongue at the left end
    base = stadium(W, DEPTH, MID, 0, 5.5)
    base = fillet(edges_at(base, 0), 1.1)
    base = fillet(edges_at(base, 5.5), 0.18)
    from_below = Plane(origin=(KEY[0], -1, KEY[1]), x_dir=(1, 0, 0), z_dir=(0, -1, 0))
    ring = list(key_well().exterior.coords)[:-1]
    base -= extrude(from_below * make_face(Polyline(*[(px, pz) for px, pz in ring], close=True)), amount=-3.3)
    base -= Pos(SOCKET, 0, 0) * Rot(90, 0, 0) * Cylinder(5.5, 20)
    m.add(base, "chrome")
    tongue = stadium(W + 0.5, DEPTH + 0.5, MID, 0.8, 16) & Pos(-W / 2, 5.2, MID) * Rot(0, 90, 0) * Cylinder(7.6, 14)
    m.add(tongue, "chrome")
    for side, y, r, h in ((-1, 7.4, 2.5, 1.7), (1, 8.7, 1.9, 2.5)):
        x = side * (W / 2 - 0.4)
        m.turn([(r, 0), (r, h), (r - 0.3, h + 0.3), (0, h + 0.3)], "bright", at=(x, y, MID), axis="x" if side > 0 else "-x", bevel=0.1)

    # Covering, a hair below the metal around it
    m.add(stadium(W - 0.3, DEPTH - 0.3, MID, 5.4, 53.8), "skin")

    # Top plate in three steps: wind side, housing, rewind side
    low = stadium(W, DEPTH, MID, 53.6, 71.2) & (Pos(-5, 60, 0) * Box(128, 40, 60) + Pos(60, 60, 0) * Box(40, 17.4, 60))
    top = low + housing(60, 76.7)
    top = soft(top, [e for e in edges_at(top, 76.7)], 0.9)
    top = soft(top, [e for e in edges_at(top, 71.2) if e.bounding_box().max.X < -8.6], 0.9)
    top = soft(top, [e for e in edges_at(top, 68.7) if e.bounding_box().max.X > 68], 0.8)
    # The proud panel around the rangefinder window fades into the round end
    seen = Plane(origin=(0, 62.7, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    front = Line((6.7, -17.0), (-45.0, -17.0))
    fade = Spline((-45.0, -17.0), (-54.0, -16.35), (-60.5, -13.9), tangents=((-1, 0), (-0.75, 0.66)))
    outline = Wire([Line((6.7, -5.0), (6.7, -17.0)), front, fade, Line((-60.5, -13.9), (-60.5, -5.0)), Line((-60.5, -5.0), (6.7, -5.0))])
    panel = extrude(seen * Face(outline), amount=71.2 - 62.7, dir=(0, 1, 0))
    panel = soft(panel, [e for e in panel.edges() if e.bounding_box().min.Z > 16.9 or (e.bounding_box().max.Z > 16.9 and e.bounding_box().max.X < -44)], 0.45)
    # Notch for the accessory shoe
    notch = extrude(Plane(origin=(0, 72.0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0)) * Polygon((-9.2, 20), (-9.2, -1.3), (8.6, -1.3), (12.1, 2.4), (12.1, 20), align=None), amount=9)
    top = top - notch - Pos(45.8, 66.85, 9) * Box(18.6, 12.5, 18) - Pos(-23.05, 67.05, 10) * Box(8.1, 5.1, 16)
    # Openings behind the eyepiece and in the flash socket
    top = top - Pos(46.3, 66.5, BACK + 5) * Cylinder(4.62, 12) - Pos(2.1, 65.5, BACK + 4) * Cylinder(3.3, 10)
    m.add(panel - Pos(-23.05, 67.05, 10) * Box(8.1, 5.1, 16), "chrome")
    # The chrome shield around the mount
    shield = Pos(LENS[0] - 0.6, 44, FRONT - 4) * Box(50.3, 22, 8.0)
    m.add([top, shield], "chrome")
    shoe(m)

    for side in (-1, 1):
        lug_eye(m, (side * (W / 2 + 1.5), 49.3, MID), side)


def housing(y0, y1):
    """The high part of the top plate, with the bay for the rewind knob."""
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    plan = Pos((-8.5 + 59.0) / 2, 0) * Rectangle(67.5, 60)
    plan &= Pos(0, -MID) * RectangleRounded(W, DEPTH, DEPTH / 2 - 0.02)
    plan -= Pos(62.05, 0) * Circle(7.5)
    plan = fillet([v for v in plan.vertices() if v.X > 55], 0.9)
    return extrude(seen * plan, amount=y1 - y0)


def shoe(m):
    x, y = 1.0, 73.1
    m.add(Pos(x, y - 0.75, -7.6) * Box(20.6, 1.5, 17.9), "chrome")
    for side in (-1, 1):
        wall = Pos(x + side * 9.6, 74.6, -7.6) * Box(1.4, 3.6, 17.9)
        lip = Pos(x + side * 8.75, 76.0, -7.6) * Box(3.1, 0.95, 17.9)
        m.add(soft(wall + lip, [e for e in (wall + lip).edges() if e.bounding_box().min.Y > 76.4], 0.22), "chrome")
        m.mesh(place(slab(slot2d(1.8, 7.6, 0.4), 0.8, edge=0.3), at=(x + side * 6.0, y, -8.9), axis="y"), "bright")
        m.mesh(place(slab(slot2d(2.6, 8.4, 0.3), 0.1, edge=0.05), at=(x + side * 6.0, y, -8.9), axis="y"), "black")
        for z in (-3.0, -14.4):
            m.mesh(place(screw(1.4, height=0.15, turn=40 * side + z * 7, dome=0.3), at=(x + side * 6.0, y, z), axis="y"), "bright", shade="point")
    m.turn([(0.95, 0), (0.95, 1.9), (0, 1.9)], "turned", at=(x, y, -0.6), axis="y", bevel=0.15)


# -- Windows ---------------------------------------------------------------


def frame(m, box, inner, opening, depth, base, kind, *, rim=0.75):
    """A raised window frame. Boxes are pixels in the front photo: left, top, right, bottom."""

    def rect(b, z):
        (x0, y1), (x1, y0) = F(b[0], b[1], z), F(b[2], b[3], z)
        return (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0

    z = base + depth
    x, y, w, h = rect(box, z)
    solid = Pos(x, y, base - 3) * extrude(RectangleRounded(w, h, 1.4), amount=3 + depth)
    ix, iy, iw, ih = rect(inner, z)
    floor = base + 0.15 if kind == "frost" else base - 4
    solid -= Pos(ix, iy, floor) * extrude(RectangleRounded(iw, ih, 0.35), amount=9)
    front = [e for e in solid.edges() if e.bounding_box().min.Z > z - 0.01]
    solid = soft(solid, front, rim)
    m.add(solid, "chrome")
    ox, oy, ow, oh = rect(opening, z - 0.6)
    lip = Pos(ix, iy, base + 0.1) * extrude(Rectangle(iw - 0.1, ih - 0.1) - Pos(ox - ix, oy - iy) * Rectangle(ow, oh), amount=0.75)
    m.add(soft(lip, [e for e in lip.edges() if e.bounding_box().min.Z > base + 0.84], 0.14), "turned")
    if kind == "frost":
        pane = flat(sg.box(ox - ow / 2 - 0.05, oy - oh / 2 - 0.05, ox + ow / 2 + 0.05, oy + oh / 2 + 0.05))
        m.mesh(place(pane, at=(0, 0, base + 0.6)), kind)
    return ox, oy, ow, oh


def windows(m):
    x, y, w, h = frame(m, (613, 258, 747, 356), (629, 273, 735, 346), (637, 281, 727, 336), 0.9, 17.0, "window", rim=0.6)
    m.mesh(place(well(w, h, 13), at=(x, y, 17.4)), "window")
    m.mesh(place(slab(sg.box(-w / 2, -h / 2, -w * 0.16, h / 2).union(sg.box(w * 0.1, -h / 2, w * 0.22, h / 2)), 0.4), at=(x, y, 9)), "gold")
    frame(m, (1038, 221, 1258, 398), (1064, 243, 1235, 373), (1070, 251, 1228, 367), 1.25, FRONT, "frost")
    x, y, w, h = frame(m, (1300, 210, 1562, 406), (1323, 232, 1539, 385), (1330, 240, 1532, 376), 1.25, FRONT, "window")
    m.mesh(place(well(w, h, 15), at=(x, y, FRONT + 0.4)), "window")
    inner = sg.box(-w / 2, -h / 2, w / 2, h / 2).difference(slot2d(w * 0.78, h * 0.82, 0.2))
    m.mesh(place(slab(inner, 0.4), at=(x, y, FRONT - 6)), "mask")
    m.mesh(place(flat(disc2d(4.9)), at=(x - 0.9, y - 0.5, FRONT - 14)), "eye")
    m.mesh(place(lathe([(5.3, 0), (5.3, 0.8), (4.9, 0.8), (4.9, 0)], segments=48), at=(x - 0.9, y - 0.5, FRONT - 14.4)), "mask")
    x, y = F(968, 308, 17)
    m.mesh(place(screw(1.85, height=0.25, turn=-12, dome=0.6), at=(x, y, 17.0)), "bright", shade="point")


# -- Top -------------------------------------------------------------------


def ring_button(m, at, profile, zone="bright", **options):
    m.turn(profile, zone, at=at, axis="y", **options)


def top_controls(m):
    deck = 71.2
    # Frame counter
    x, z = -59.0, 5.0
    ring_button(m, (x, deck, z), [(5.95, 0), (5.95, 1.0), (5.5, 1.6), (4.5, 1.75), (4.3, 1.2), (4.2, 0.5)], bevel=0.12)
    m.mesh(place(flat(disc2d(4.3)), at=(x, deck + 0.75, z), axis="y"), "white")
    dial = ticks(9, 2.6, 3.5, 0.16, start=35, sweep=110)
    m.mesh(label(dial, (x, deck + 0.78, z - 1.6), "y"), "dialink", shade="point")
    m.mesh(label(engraved("5", 1.7), (x + 0.2, deck + 0.78, z - 0.9), "y"), "dialink", shade="point")
    m.mesh(label(engraved("10", 1.6), (x + 3.0, deck + 0.78, z - 0.3), "y", turn=20), "dialink", shade="point")
    m.mesh(label(brush([(-0.9, 1), (0, -0.9), (0.9, 1)], 0.2, smooth=False), (x, deck + 0.78, z + 2.9), "y"), "dialink", shade="point")

    # Wind lever with the shutter release in its hub
    x, z = -44.0, 5.1
    ring_button(m, (x, deck, z), [(8.25, 0), (8.25, 0.9), (7.9, 1.35), (7.3, 1.35)], bevel=0.2)
    ring_button(m, (x, deck, z), [(7.4, 1.2), (7.4, 5.0)], "black", bevel=0)
    m.mesh(place(slab(lever_outline(x, z), 2.0, edge=0.3, steps=3), at=(0, deck + 1.75, 0), matrix=UP), "chrome")
    ring_button(m, (x, deck, z), [(7.95, 4.0), (7.95, 4.55), (7.5, 5.05), (5.6, 5.1), (5.45, 4.9), (3.95, 4.9), (3.85, 5.1)], bevel=0.15)
    ring_button(m, (x, deck, z), [(3.65, 4.4), (3.65, 5.95), (3.35, 6.25), (1.55, 6.3), (1.4, 6.05), (1.2, 6.05), (1.15, 4.6), (0, 4.6)], "turned", bevel=0.1)
    grip = shapely.affinity.translate(sg.Polygon([(-10.0, -8.4), (-16.6, -19.4), (-15.7, -19.8), (-9.2, -9.0)]), 0, 0)
    m.mesh(place(slab(grip, 0.35, edge=0.12), at=(0, deck + 3.72, 0), matrix=UP), "chrome")

    # Shutter speeds
    x, z = -17.9, 0.5
    ring_button(m, (x, deck, z), [(8.75, 0), (8.75, 0.75), (8.45, 1.0), (8.45, 2.5), (8.2, 2.7)], "turned", bevel=0.12)
    if m.hero:
        m.mesh(place(diamonds(8.65, 2.7, 5.35, 46, 0.42), at=(x, deck, z), axis="y"), "knurl", shade="point")
    else:
        ring_button(m, (x, deck, z), [(8.55, 2.7), (8.55, 5.35)], "knurl")
    ring_button(m, (x, deck, z), [(8.3, 2.6), (8.3, 5.4), (8.05, 5.65), (0, 5.65)], "dial", bevel=0.1, marks=0.25)
    m.mesh(place(flat(disc2d(2.0)), at=(x, deck + 5.68, z), axis="y"), "turned", shade="point")
    speeds = [("B", 128), ("1", 101), ("2", 74), ("4", 48), ("8", 18), ("15", -13), ("30", -43), ("60", -70), ("125", -100), ("250", -130), ("500", -157), ("1000", -184)]
    for text, a in speeds:
        # Read from the rim toward the middle. Angles run clockwise from the front, seen from above
        t = math.radians(a)
        length = {1: 6.3, 2: 6.05, 3: 5.7, 4: 5.35}[len(text)]
        px, pz = x - length * math.sin(t), z + length * math.cos(t)
        m.mesh(label(engraved(text, 1.65, 0.24, spacing=0.2), (px, deck + 5.65, pz), "y", turn=-a - 90), "dialink", shade="point")
    m.mesh(label(brush([(1.4, 0.5), (0.35, -0.3), (0.35, 0.6), (-1.5, -0.6)], 0.2, smooth=False), (x + 4.4, deck + 5.66, z + 3.6), "y", turn=-25), "inkred", shade="point")
    m.mesh(place(screw(1.35, height=0.25, turn=15), at=(x - 4.1, deck + 5.6, z - 2.9), axis="y"), "bright", shade="point")

    # Rewind knob
    x, z, foot = 62.05, 0.0, 68.7
    ring_button(m, (x, foot, z), [(5.9, 0), (5.9, 0.9), (6.2, 1.0)], "turned")
    if m.hero:
        m.mesh(place(diamonds(6.45, 0.9, 7.75, 36, 0.42), at=(x, foot, z), axis="y"), "knurl", shade="point")
    else:
        ring_button(m, (x, foot, z), [(6.35, 0.9), (6.35, 7.75)], "knurl")
    ring_button(m, (x, foot, z), [(6.1, 7.6), (6.1, 7.95), (5.85, 8.2), (0, 8.2)], "turned", bevel=0.1, marks=0.9)
    m.mesh(label(disc2d(3.55, inner=3.25), (x, foot + 8.2, z), "y"), "dialink", shade="point")
    for side in (-1, 1):
        m.mesh(label(disc2d(0.8), (x + side * 1.75, foot + 8.21, z), "y"), "red", shade="point")
    m.mesh(label(engraved("R", 1.9, 0.24), (x, foot + 8.2, z + 4.75), "y"), "dialink", shade="point")
    arrow = brush([(4.8 * math.sin(t), 4.8 * math.cos(t)) for t in np.linspace(0.45, 1.65, 8)], 0.24)
    head = brush([(3.75, 0.5), (4.75, -0.7), (5.6, 0.7)], 0.24, smooth=False)
    m.mesh(label(arrow.union(head), (x, foot + 8.2, z), "y"), "dialink", shade="point")

    engravings(m)


UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]]) @ np.diag([1.0, 1, 1])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""


def lever_outline(x, z):
    """The wind lever from above, in (x, z), traced from the top photo."""
    hub = sg.Point(x, z).buffer(7.9, 48)
    outer = [(-36.3, 3.0), (-37.0, -1.5), (-36.0, -6.0), (-51.6, 3.0), (-52.0, -1.0), (-49.0, -7.0), (-44.5, -11.8), (-38.0, -15.4), (-30.5, -18.0), (-22.0, -19.6), (-14.0, -20.3), (-11.2, -20.1), (-9.6, -18.8), (-9.4, -17.5)]
    far = [(-51.7, 3.0), (-51.3, 0.0), (-49.5, -4.0), (-46.0, -8.2), (-41.0, -11.8), (-34.0, -14.9), (-27.0, -17.1), (-19.5, -18.8), (-13.6, -19.9), (-11.6, -20.0), (-9.6, -18.6)]
    near = [(-9.3, -17.2), (-11.2, -13.6), (-14.2, -10.4), (-17.0, -8.8), (-18.4, -8.6), (-19.6, -9.4), (-21.4, -9.6), (-25.0, -8.2), (-29.5, -4.8), (-33.2, -0.4), (-35.4, 3.6), (-36.2, 6.0)]

    def curve(points):
        out, p = [], [points[0], *points, points[-1]]
        for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
            for i in range(5):
                t = i / 5
                out.append(tuple(0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t**3) for k in (0, 1)))
        return [*out, points[-1]]

    return hub.union(sg.Polygon(curve(far) + curve(near)).buffer(0)).buffer(0.4, 6).buffer(-0.4, 6)


def engravings(m):
    y = 76.7

    def top(px, py):
        """Millimetres from pixels of the top photo, at the height of the housing."""
        return 59.0 - (px - 376) / 9.84, 13.2 + (640 - py) / 9.84

    def write(shape, px, py, zone="inkmaker"):
        x, z = top(px, py)
        m.mesh(label(shape, (x, y, z), "y"), zone, shade="point")

    def trace(points, width=0.36):
        """A stroke of the script, in pixels of the top photo around the middle of the logo."""
        return brush([((px - 580) / 9.84, (704 - py) / 9.84) for px, py in points], width)

    script = shapely.ops.unary_union([
        trace([(511, 703), (520, 705.5), (532, 705.5), (544, 702), (554, 694), (561, 683), (562, 671), (557, 663), (549, 662), (541, 668), (534, 681), (529, 696), (525, 712), (520, 728), (512, 739), (503, 744), (494, 743), (488, 737), (489, 730), (497, 727), (508, 730), (522, 735), (540, 741), (565, 745.5), (592, 746.5), (620, 744.5), (648, 740), (670, 735)]),
        trace([(550, 718), (559, 715.5), (567, 709), (571, 703), (567, 700), (558, 703), (550, 711), (547.5, 721), (551, 728.5), (560, 730), (571, 726), (581, 716), (588.5, 702), (584, 714), (583, 724), (588, 729), (596, 727), (603, 719), (609, 709), (616, 702), (622, 701), (622.5, 704)]),
        trace([(603, 719), (602.5, 726), (608, 730), (617, 729), (626, 723), (634, 713), (643, 704), (652, 701), (659, 703), (658, 712), (651, 723), (642, 730), (635, 728), (634, 720), (640, 709)]),
        trace([(661, 701), (657, 714), (655.5, 724), (659, 729), (665, 726.5)]),
        trace([(591.5, 690), (593.5, 685)], 0.44),
    ])
    write(script, 580, 704)
    write(engraved("DBP", 1.6, 0.3, width=1.05), 580, 780)
    write(engraved("ERNST LEITZ", 1.95, 0.22, spacing=0.26, align="left"), 461, 843)
    write(engraved("GMBH", 1.5, 0.24, spacing=0.26, align="left"), 644, 844.5)
    write(engraved("WETZLAR", 1.95, 0.22, spacing=0.26, align="left"), 461, 883)
    write(engraved("GERMANY", 1.5, 0.24, spacing=0.22, align="left"), 605, 884.5)
    write(engraved("M3", 2.5, 0.27, align="left"), 779, 696, "inkmodel")
    write(brush([(0, 0), (1.5, 0)], 0.27, smooth=False), 840, 696, "inkmodel")
    write(engraved("1027", 2.4, 0.3, spacing=0.3, align="left"), 868, 696, "inkmodel")
    write(engraved("416", 2.4, 0.3, spacing=0.24, align="left"), 943, 695, "inkmodel")


# -- Front -----------------------------------------------------------------


def front_controls(m):
    z = FRONT + 0.1

    def lever(px, py, ra, tx, ty, rb, thick, lift):
        a, b = F(px, py, z), F(tx, ty, z)
        m.mesh(place(slab(lever2d(a, ra, b, rb), thick, edge=0.12, steps=2), at=(0, 0, z + lift)), "chrome")
        return a, b

    # Self-timer
    a, b = F(542, 742, z), F(541, 577, z)
    m.turn([(6.9, 0), (6.9, 0.25), (6.6, 0.8), (6.0, 1.3), (5.2, 1.6), (4.6, 1.65)], "turned", at=(*a, z), bevel=0.15)
    lever(542, 742, 3.9, 541, 577, 3.0, 1.5, 1.2)
    m.turn([(4.2, 0.8), (4.2, 3.6), (3.95, 3.9), (0, 3.9)], "turned", at=(*a, z), bevel=0.12, marks=0.8)
    for ex, ey in ((552, 712), (524, 771)):
        x, y = F(ex, ey, z)
        m.mesh(place(flat(disc2d(0.55)), at=(x, y, z + 3.93)), "black", shade="point")
    m.turn(beehive(2.95, 1.5, 4), "turned", at=(*b, z + 2.6), bevel=0.1, marks=0.3)

    # Lever for the frame lines
    a, b = F(1388, 678, z), F(1399, 578, z)
    m.turn([(4.8, 0), (4.8, 0.5), (4.5, 1.0), (4.1, 1.1)], "turned", at=(*a, z), bevel=0.15)
    lever(1388, 678, 3.9, 1399, 578, 2.4, 1.2, 0.9)
    m.turn([(3.55, 0.8), (3.55, 2.7), (3.3, 2.95), (0, 2.95)], "turned", at=(*a, z), bevel=0.12, marks=0.8)
    for ex, ey in ((1387, 650), (1386, 704)):
        x, y = F(ex, ey, z)
        m.mesh(place(flat(disc2d(0.5)), at=(x, y, z + 2.98)), "black", shade="point")
    m.turn(beehive(2.35, 1.2, 4), "turned", at=(*b, z + 2.05), bevel=0.08, marks=0.3)

    # Rewind release
    a, b = F(543, 465, z), F(541, 413, z)
    lever(543, 465, 3.05, 541, 413, 2.35, 1.3, 0.5)
    m.mesh(place(screw(1.95, height=0.25, turn=62, dome=0.6), at=(*a, z + 1.75)), "bright", shade="point")
    m.turn(beehive(2.25, 1.2, 4), "turned", at=(*b, z + 1.75), bevel=0.08, marks=0.3)
    m.mesh(label(engraved("R", 2.2, 0.34), (*F(600, 434, z), FRONT)), "ink", shade="point")
    swing = brush([F(558, 388, z), F(570, 389.5, z), F(581, 395, z), F(590, 404, z)], 0.3).union(brush([F(580, 407, z), F(592, 407, z), F(591, 394, z)], 0.3, smooth=False))
    m.mesh(label(swing, (0, 0, FRONT)), "ink", shade="point")

    # Lens release inside its guard
    a = F(705, 676, z)
    guard = disc2d(5.55, a, inner=4.2).difference(sg.box(a[0] + 3.2, a[1] - 9, a[0] + 9, a[1] + 9))
    m.mesh(place(slab(guard, 2.6, edge=0.6, steps=4), at=(0, 0, z - 0.4)), "bright")
    m.turn([(3.85, 0), (3.85, 1.9), (3.5, 2.5), (2.6, 3.05), (1.8, 3.25)], "bright", at=(*a, z), bevel=0.4)
    m.mesh(place(screw(1.75, height=0.3, turn=-68, dome=0.35), at=(*a, z + 3.3)), "bright", shade="point")

    for px, py, turn in ((440, 595, 30), (442, 884, 20), (1370, 885, 5), (1364, 590, 0)):
        m.mesh(place(screw(1.75, height=0.3, turn=turn, dome=0.55), at=(*F(px, py, z), FRONT - 0.2)), "screw", shade="point")


# -- Back ------------------------------------------------------------------

BACK_MID = -0.6


def clock(r, degrees):
    """A point on a dial, by clock angle: 0 at the top, turning clockwise."""
    a = math.radians(degrees)
    return r * math.sin(a), r * math.cos(a)


def sweep(r, a0, a1, width):
    return brush([clock(r, a) for a in np.linspace(a0, a1, max(int(abs(a1 - a0) / 4), 3))], width, smooth=False)


def wedge(r, a0, a1):
    return sg.Polygon([(0, 0), *(clock(r, a) for a in np.linspace(a0, a1, 40))])


def back(m):
    z = BACK
    # The hinged door over the pressure plate: a lacquered frame around a panel of leather
    seen = Plane(origin=(BACK_MID, 29.25, z + 0.4), x_dir=(-1, 0, 0), z_dir=(0, 0, -1))
    door = extrude(seen * (RectangleRounded(90.0, 47.6, 0.5) - RectangleRounded(78.4, 34.2, 1.3)), amount=1.3)
    outer = [e for e in door.edges() if e.bounding_box().max.Z < z - 0.88]
    door = soft(door, [e for e in outer if e.bounding_box().max.Y > 52.3 and e.bounding_box().min.Y > 52.3], 0.75)
    door = soft(door, [e for e in door.edges() if e.bounding_box().max.Z < z - 0.88], 0.22)
    m.add(door, "door")
    m.add(extrude(seen * RectangleRounded(78.6, 34.4, 1.3), amount=1.02), "doorskin")
    for side in (-1, 1):
        x = BACK_MID + side * 46.6
        m.mesh(place(slab(slot2d(2.0, 47.6, 0.8), 1.35, edge=0.9, steps=5), at=(x, 29.25, z + 0.3), axis="-z"), "door")
        m.mesh(place(lathe([(0.34, 0), (0.2, 0.2), (0, 0.24)], segments=16), at=(x, 6.4, z - 0.98), axis="-z"), "bright", shade="point")
        m.mesh(place(screw(1.45, height=0.1, turn=35 * side, dome=0.24, width=0.16), at=(BACK_MID + side * 41.9, 48.6, z - 0.9), axis="-z"), "door", shade="point")
    film_dial(m, BACK_MID, 29.4, z - 0.62)

    # Eyepiece, in four steps, with the finder shining through
    x, y = 46.3, 66.5
    steps = [(8.7, 0), (8.7, 1.35)]
    for i in range(4):
        r, h = 8.7 - i * 0.62, 1.35 + i * 0.36
        steps += [(r - 0.2, h + 0.2), (r - 0.5, h + 0.16), (r - 0.6, h + 0.3)]
    m.turn([*steps, (5.95, 2.75), (5.4, 2.6), (5.1, 1.6), (4.5, 1.4), (4.1, 0.9), (4.0, 0.2)], "ring", at=(x, y, z), axis="-z", bevel=0.05, marks=0.8)
    m.mesh(place(lathe([(4.05, 0.3), (4.05, -9.0), (0, -9.0)], segments=48, bevel=0), at=(x, y, z), axis="-z"), "window")
    m.mesh(place(slab(slot2d(4.6, 3.3, 0.25), 0.3), at=(x - 0.3, y - 0.3, z + 7.8), axis="-z"), "pane")

    # Flash sockets: the left one, for electronic flash, wears its ivory plug
    for x, y in ((18.8, 65.2), (2.1, 65.5)):
        m.turn([(5.3, 0), (5.3, 1.5), (5.0, 1.9), (4.3, 1.95), (4.0, 1.6), (4.0, 0.4)], "turned", at=(x, y, z), axis="-z", bevel=0.12)
    m.turn([(4.1, 1.0), (5.2, 1.9), (5.65, 2.2), (5.65, 3.0), (5.2, 3.45), (4.0, 3.62), (0, 3.7)], "ivory", at=(18.8, 65.2, z), axis="-z", bevel=0.25, marks=0)
    m.turn([(4.0, 0.5), (4.0, 1.15), (3.8, 1.3), (3.4, 1.3), (3.25, 1.1), (3.25, 0.5)], "socket", at=(x, y, z), axis="-z", bevel=0.08)
    m.mesh(place(lathe([(3.28, 0.55), (3.28, -7), (0, -7)], segments=48, bevel=0), at=(x, y, z), axis="-z"), "hollow")
    m.turn([(1.0, -7), (1.0, -2.6), (0.75, -2.2), (0, -2.1)], "socket", at=(x, y, z), axis="-z", bevel=0.15)
    bolt = sg.Polygon([(-0.1, 2.05), (0.5, 2.05), (-0.12, 0.08), (0.95, 0.55), (0.42, -1.0), (0.78, -0.92), (0.12, -2.05), (-0.22, -0.8), (0.1, -0.92), (0.32, -0.22), (-0.95, -0.72)])
    m.mesh(label(bolt, (18.1, 57.5, z), "-z"), "ink", shade="point")
    neck = [clock(1.12, a) for a in np.linspace(-152, 152, 30)]
    bulb = brush([(-0.42, -1.12), *[(px, py + 0.72) for px, py in neck], (0.42, -1.12)], 0.2, smooth=False).union(slot2d(0.95, 0.75, 0.2, at=(0, -1.5))).union(slot2d(0.5, 0.3, 0.12, at=(0, -1.95)))
    bulb = bulb.union(shapely.affinity.translate(sweep(0.72, 35, 105, 0.13), 0, 0.72))
    m.mesh(label(bulb, (1.6, 57.2, z), "-z"), "ink", shade="point")


def film_dial(m, x, y, z):
    """The reminder for film type and speed, set to daylight colour film."""

    def on(shape, height, zone):
        m.mesh(label(shape, (x, y, z - height), "-z"), zone, shade="point")

    def ring(text, r, a, height=1.3):
        m.mesh(place(ring_text(engraved(text, height, 0.19, spacing=0.17, width=0.84), r, at_angle=90 - a), at=(x, y, z - top), axis="-z"), "dialink", shade="point")

    top = 0.86
    m.turn([(13.25, 0), (13.25, 0.55), (12.95, top), (0, top)], "dial", at=(x, y, z), axis="-z", bevel=0.1, marks=0.5)
    for i, (asa, din) in enumerate((("4", "8"), ("10", "12"), ("25", "16"), ("60", "20"), ("160", "24"), ("400", "28"), ("1000", "32"))):
        a = (i - 3) * 19.3
        ring(asa, 11.85, a)
        ring(din, 10.1, a)
    scale = [disc2d(8.0, inner=7.87)]
    for i in range(25):
        a = (i - 12) * 19.3 / 4
        scale.append(sg.LineString([clock(7.95, a), clock(8.75 if i % 4 == 0 else 8.42, a)]).buffer(0.075, cap_style=2))
    for r in (11.8, 10.1):
        scale += [sweep(r, 73.5, 154, 0.16), sweep(r, -67.3, -149, 0.16)]
    on(shapely.ops.unary_union(scale), top, "dialink")
    m.mesh(label(engraved("10 DIN", 1.32, 0.19, spacing=0.27), (x - 0.25, y - 9.7, z - top), "-z"), "dialink", shade="point")
    m.mesh(label(brush([(-0.4, -0.68), (0.4, 0.68)], 0.18, smooth=False), (x + 3.65, y - 9.6, z - top), "-z"), "dialink", shade="point")
    m.mesh(label(engraved("ASA", 1.32, 0.19, spacing=0.6), (x, y - 11.6, z - top), "-z"), "dialink", shade="point")

    # The milled ring with three pointers
    m.turn([(6.2, top - 0.1), (6.2, top + 0.22), (4.6, top + 0.62), (4.25, top + 0.62), (4.1, top + 0.45)], "turned", at=(x, y, z), axis="-z", bevel=0.05)
    if m.hero:
        ribs = []
        for i in range(60):
            a = math.radians(i * 6)
            rib = slab(sg.Polygon([(4.7, -0.1), (6.3, -0.17), (6.3, 0.17), (4.7, 0.1)]), 0.3, edge=0.1, steps=1)
            tilt = math.atan2(0.4, 1.6)
            along = np.array([math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt), -math.sin(tilt)])
            across = np.array([-math.sin(a), math.cos(a), 0.0])
            rib = place(rib, at=np.array([0, 0, top + 1.62]), matrix=np.column_stack([along, across, np.cross(along, across)]))
            ribs.append(place(rib, at=(x, y, z), axis="-z"))
        m.mesh(merge(ribs), "turned", shade="point")
    for a in (-66, 52.5, 171):
        nib = sg.Polygon([clock(6.1, a - 5.5), clock(8.1, a - 0.5), clock(8.1, a + 0.5), clock(6.1, a + 5.5)])
        m.mesh(place(slab(nib, 0.3, edge=0.2, steps=2), at=(x, y, z - top), axis="-z"), "turned", shade="point")

    # Enamel badge: black and white film, daylight, lamp light
    face, disc = top + 0.5, disc2d(4.1)
    corner = wedge(12, -126, -6)
    on(disc2d(4.1), face - 0.02, "black")
    black = corner.buffer(-1.3, join_style=2).intersection(disc2d(4.0))
    on(corner.intersection(disc2d(4.0)).difference(black.buffer(0.04)), face, "white")
    split = [sg.LineString([(0, 0), clock(5, a)]).buffer(0.07) for a in (-6, 112, 234)]
    red = disc2d(4.0).difference(corner).difference(shapely.ops.unary_union(split))
    sun = wedge(1.45, -2, 108).difference(shapely.ops.unary_union(split))
    rays = [sg.LineString([clock(1.75, a), clock(3.75 if a in (18, 56, 88) else 2.6, a)]).buffer(0.13, cap_style=2) for a in (4, 18, 38, 56, 73, 88, 102)]
    middle, neck = clock(2.75, 173), clock(1.0, 173)
    lamp = sg.Point(*middle).buffer(0.95).union(sg.LineString([middle, neck]).buffer(0.42, cap_style=2))
    white = shapely.ops.unary_union([sun, *rays, lamp])
    on(red.difference(white.buffer(0.03)).difference(lamp.buffer(0.12)), face, "red")
    on(white, face, "white")
    on(brush([(middle[0] - 0.42, middle[1] + 0.1), (middle[0] - 0.2, middle[1] - 0.25), (middle[0], middle[1] + 0.1), (middle[0] + 0.2, middle[1] - 0.25), (middle[0] + 0.42, middle[1] + 0.1)], 0.09, smooth=False), face + 0.02, "black")


# -- Base plate ------------------------------------------------------------

KEY = (54.6, 0.0)
SOCKET = -55.1


def key_well():
    """The recess for the key, as (x, z) around its middle: round, with room for a thumbnail."""
    return disc2d(10.45).union(slot2d(7.4, 7.6, 1.6, at=(-8.3, -3.2)))


def underneath(m):
    """The key that locks the base plate, below the film, and the tripod socket at the other end."""
    thread = [(4.45 if i % 2 else 4.78, -0.35 - i * 0.4) for i in range(17 if m.hero else 1)]
    m.turn([(5.6, 0), (5.6, 0.06), (5.45, 0.12), (4.95, 0.12), *thread, (4.5, -7.6), (0, -7.6)], "turned", at=(SOCKET, 0, 0), axis="-y", bevel=0.04)

    x, z = KEY

    def on(shape, zone="ink", height=0.0):
        m.mesh(label(shape, (x, -height, z), "-y"), zone, shade="point")

    m.turn([(6.85, -2.3), (6.85, -0.12), (6.7, 0.02), (0, 0.02)], "chrome", at=(x, 0, z), axis="-y", bevel=0.05)
    handle = disc2d(9.75, inner=7.2).difference(sg.box(-12, 1.25, 12, 12)).union(slot2d(3.4, 4.2, 0.9, at=(-9.45, -4.3)).difference(disc2d(7.2)))
    m.mesh(place(slab(handle, 1.6, edge=0.25, steps=3), at=(x, 1.6, z), axis="-y"), "chrome")
    on(brush([(0, 2.1), (0, 5.9)], 0.2, smooth=False).union(brush([(-1.15, 4.35), (0, 5.95), (1.15, 4.35)], 0.2, smooth=False)), height=0.02)
    for text, middle, outward in (("close - zu", 19.7, False), ("open - auf", 157.9, True)):
        m.mesh(place(ring_text(engraved(text, 1.8, 0.2, spacing=0.17), 13.3, at_angle=90 - middle, outward=outward), at=(x, 0, z), axis="-y"), "ink", shade="point")
    for a0, r0, a1, r1 in ((-35, 12.9, -16, 12.9), (-148.3, 13.8, -166.2, 13.4)):
        tip, tail = np.array(clock(r1, a1)), np.array(clock(r0, a0))
        d = (tip - np.array(clock((r0 + r1) / 2, (a0 * 0.3 + a1 * 0.7)))); d /= np.linalg.norm(d); side = np.array([-d[1], d[0]])
        shaft = brush([tuple(tail), clock((r0 + r1) / 2 + 0.05, (a0 + a1) / 2), tuple(tip)], 0.2)
        head = brush([tuple(tip - d * 1.35 + side * 0.85), tuple(tip), tuple(tip - d * 1.35 - side * 0.85)], 0.2, smooth=False)
        on(shaft.union(head))


# -- Lens ------------------------------------------------------------------


def lens(m):
    x, y = LENS

    def turn(profile, zone="lens", **options):
        m.turn(profile, zone, at=(x, y, 0), **options)

    def on(mesh, zone="lensink"):
        m.mesh(place(mesh, at=(x, y, 0)), zone, shade="point")

    # Mount and the scale for depth of field
    turn([(26.0, 15.0), (26.0, 16.6), (25.7, 17.2), (24.75, 20.0), (24.75, 22.35), (24.3, 22.45), (23.6, 22.45)], bevel=0.12)
    slope = math.degrees(math.atan2(25.7 - 24.75, 2.8))
    stops = [(-31, "16"), (-22.4, "11"), (-16.9, "8"), (-11.6, "5.6"), (-6.0, "2.8"), (5.4, "2.8"), (10.9, "5.6"), (17.2, "8"), (22.0, "11"), (32, "16")]
    for a, t in stops:
        on(around(engraved(t, 1.45, 0.22, spacing=0.16, slant=-8 if a < 0 else 8), 25.25, 18.55, slope=slope, at_angle=90 + a))
    on(around(sg.Polygon([(-0.75, -1.4), (0.75, -1.4), (0.13, 0.6), (0.13, 3.8), (-0.13, 3.8), (-0.13, 0.6)]), 24.8, 18.6, at_angle=90))
    for a in (-31, -22.4, -16.9, -11.9, -5.8, 5.6, 11.4, 16.6, 22.3, 32.0):
        on(around(sg.box(-0.1, -0.95, 0.1, 0.95), 24.75, 21.35, at_angle=90 + a))
    for a in (-8.6, 8.2):
        on(around(sg.box(-0.08, -0.4, 0.08, 0.4), 24.75, 21.9, at_angle=90 + a))
    a = math.radians(150.6)
    m.mesh(place(lathe([(1.45, -1.2), (1.4, 0.3), (1.1, 0.95), (0.6, 1.3), (0, 1.42)], segments=32, bevel=0.3), at=(x + 25.3 * math.cos(a), y + 25.3 * math.sin(a), 18.7)), "red", shade="point")

    # Focusing ring and its scale
    turn([(23.85, 22.4), (23.85, 28.3), (23.45, 28.75), (21.6, 28.75), (21.5, 28.35), (21.2, 28.35), (21.1, 28.7), (18.8, 28.7), (18.7, 28.2), (18.35, 28.2), (18.3, 28.55), (15.7, 28.55), (15.6, 27.6), (15.0, 27.6)], bevel=0.1, marks=0.7)
    feet = [(0, "∞"), (14.4, "25"), (23.2, "15"), (32.6, "10"), (42.0, "8"), (52.0, "7"), (64.0, "6"), (80.0, "5"), (100.0, "4"), (124.0, "3 1/2")]
    metres = [(0, "∞"), (10.8, "10"), (22.0, "5"), (36.2, "3"), (50.0, "2.5"), (64.5, "2"), (84.0, "1.5"), (104.0, "1.2"), (124.0, "1")]
    for a, t in feet:
        on(around(engraved(t, 1.75, 0.2, spacing=0.18), 23.85, 26.9, at_angle=90 - a), "inkred")
    for a, t in metres:
        on(around(engraved(t, 1.75, 0.22, spacing=0.18), 23.85, 24.1, at_angle=90 - a))
    on(around(engraved("feet", 2.0, 0.2, spacing=0.34), 23.85, 26.8, at_angle=117), "inkred")
    on(around(engraved("m", 2.3, 0.26), 23.85, 24.2, at_angle=113.5))
    for a in (208, 28):
        r = 20.0
        on(place(screw(0.95, height=0.2, turn=a), at=(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 28.68)), "bright")

    # Infinity catch with its stepped button
    a = math.radians(219)
    bx, by = x + 26.6 * math.cos(a), y + 26.6 * math.sin(a)
    arm = sg.Point(bx, by).buffer(3.4, 24).union(sg.Point(x + 21 * math.cos(a), y + 21 * math.sin(a)).buffer(8.2, 24)).convex_hull.difference(sg.Point(x, y).buffer(23.7, 64))
    m.mesh(place(slab(arm, 2.2, edge=0.3, steps=3), at=(0, 0, 24.2)), "lens")
    m.turn([(2.3, 0), (2.3, 2.8), (3.35, 3.0), (3.2, 3.75), (2.75, 3.85), (2.6, 4.4), (2.15, 4.5), (2.0, 5.05), (1.55, 5.15), (1.4, 5.7), (0.95, 5.8), (0.75, 6.2), (0, 6.35)], "turned", at=(bx, by, 26.2), bevel=0.12, marks=0.3)

    # Sliding tube
    turn([(15.0, 27.0), (15.0, 48.5)], "tube", bevel=0, marks=0.3)

    # Aperture ring: half grip, half figures
    turn([(17.8, 47.7), (18.9, 47.7), (21.0, 49.4), (21.0, 52.6), (20.8, 52.8)], bevel=0.12)
    grips(m, x, y, 21.0, 49.5, 52.5, [(2, 94), (232, 330)], 0.72)
    for a, t in [(108.5, "2.8"), (133.5, "4"), (155, "5.6"), (172, "8"), (189, "11"), (206, "16")]:
        on(around(engraved(t, 1.95, 0.24, spacing=0.18), 21.0, 50.7, at_angle=a))
        on(around(sg.box(-0.1, -0.4, 0.1, 0.4), 21.0, 52.3, at_angle=a))
    turn([(20.85, 52.85), (20.85, 55.0), (20.6, 55.1)], bevel=0.08)
    on(around(disc2d(0.32), 20.85, 53.9, at_angle=148))

    # Knurled ring and the front ring with the maker's name
    turn([(20.9, 55.15), (21.6, 55.35), (21.6, 58.8), (21.2, 59.0)], bevel=0.1, teeth=(184, 0.34, 55.5, 58.7, "flat"))
    turn([(21.15, 59.1), (21.15, 63.6), (20.7, 64.1), (20.2, 64.1), (19.5, 63.5), (19.3, 63.2), (15.4, 62.9), (14.95, 62.75)], bevel=0.12, marks=0.12)
    grips(m, x, y, 21.15, 59.4, 63.4, [(58, 126), (252, 352)], 0.72)
    on(around(engraved("ERNST LEITZ GMBH WETZLAR", 1.75, 0.24, spacing=0.3), 21.15, 61.4, at_angle=184), "inkmakerlens")
    on(around(engraved("GERMANY", 1.75, 0.24, spacing=0.3), 21.15, 61.4, at_angle=26), "inkmakerlens")
    on(around(engraved("GERMANY", 1.6, 0.26, spacing=0.4), 25.2, 18.7, slope=slope, at_angle=-62))
    # Starts at the lower left and reads clockwise around the glass
    for t, a, gap in [("LEITZ WETZLAR", 158, 0.72), ("2184906", 54, 0.7), ("ELMAR", -15.5, 1.0), ("1:2.8/50", -88, 0.62)]:
        zone = "inkmakerlens" if t.startswith("LEITZ") else "inkmodellens"
        on(ring_text(engraved(t, 1.95, 0.34, spacing=gap), 16.85, 63.02, at_angle=a, tilt=4), zone)

    # Black funnel with its ridges, then the glass
    funnel, r, z = [], 14.95, 62.8
    for _ in range(9):
        funnel += [(r, z), (r - 0.12, z - 0.5)]
        r, z = r - 0.34, z - 0.62
    funnel += [(11.7, 57.0), (11.7, 56.2), (10.3, 55.9), (10.2, 54.6)]
    turn(funnel, "inner", bevel=0, marks=0.5, segments=96)
    m.lens(Glass(at=(x, y, 54.4), radius=10.3, bulge=1.7, depth=17, iris=3.2, blades=12, coats=("#5f5a7c", "#6b5f7a", "#8c7c6c"), strength=0.85))


def grips(m, x, y, radius, z0, z1, arcs, pitch):
    """Straight knurling over part of a ring."""
    if not m.hero:
        return
    out = []
    for a0, a1 in arcs:
        count = int(math.radians(a1 - a0) * radius / pitch)
        for i in range(count):
            a = math.radians(a0 + (a1 - a0) * (i + 0.5) / count)
            rib = slab(sg.box(-pitch * 0.28, (z0 - z1) / 2, pitch * 0.28, (z1 - z0) / 2), 0.34, edge=0.1, steps=1)
            side, outward, up = np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0]), np.array([0, 0, 1.0])
            out.append(place(rib, at=np.array([x, y, (z0 + z1) / 2]) + outward * (radius - 0.06), matrix=np.column_stack([side, up, outward])))
    m.mesh(merge(out), "lens", shade="point")
