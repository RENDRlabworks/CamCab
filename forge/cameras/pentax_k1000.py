"""
Pentax K1000 (1976), satin chrome, with the SMC Pentax-M 50 mm f/2.

Measured from studio photos of two cameras (front left and right, back, base, from above behind), a
straight front photo and a straight photo from above. Where they were taken from was solved together
with the main sizes of the body. The lens is measured from studio photos of the lens on its own.
"""

from kit import *
from parts import *

ZONES = {
    "chrome": "chrome",
    "bright": "chrome-bright",
    "turned": "chrome-turned",
    "sheet": "chrome-clean",
    "cast": "satin-black",
    "skin": "bark*0.6#222628",
    "black": "matte-black",
    "knob": "satin-black",
    "gloss": "enamel-new",
    "plastic": "plastic-smooth",
    "void": "void",
    "barrel": "anodised",
    "grip": "rubber",
    "rim": "chrome-bright",
    "nickel": "nickel",
    "inner": "lens-black",
    "nameplate": "plastic-smooth",
    "bead": "enamel-white#d8cf86",
    "contact": "enamel-white#bfb3a2",
    "eye": "window#17181c",
    "ink": "ink-black",
    "inkmaker": "ink-black",
    "inkmodel": "ink-black",
    "inkmakermark": "ink-black#3c3a38",
    "inkrust": "ink-red#9a3a2c",
    "inkorange": "ink-orange#e8541f",
    "inkbarrel": "ink-white",
    "inkblue": "ink-blue#74aee6",
    "inkyellow": "ink-yellow#e6cf62",
    "inkred": "ink-red#e03a22",
    "inkmakerlens": "ink-white",
    "inkmodellens": "ink-white",
    "dialink": "ink-white",
    "dialorange": "ink-orange#e8541f",
    "dialgreen": "ink-green#6fa877",
    "dialsilver": "aluminium",
    "dialblack": "ink-black",
}

FACTORY = "chrome"
ROLES = {
    "metal": ["chrome"],
    "base": [],
    "ink": ["ink", "inkmaker", "inkmodel", "inkmakermark"],
    "skin": ["skin"],
    "barrel": ["barrel"],
    "barrel-ink": ["inkbarrel", "inkmakerlens", "inkmodellens"],
}

# The body seen from above: a long box whose corners are cut off
HALF, FLAT, FLAT_BACK = 69.9, 59.6, 59.7  # half the width, and half of the straight front and back
FRONT, BACK = 15.25, -15.05
CUT, CUT_BACK = 7.95, -7.9  # where the cut corners meet the ends
BASE, STRIP, COVER, PLATE, TOP = 4.55, 7.95, 54.35, 58.95, 72.2  # heights of the layers
AX, AY = 6.35, 32.3  # lens axis
FACE, NOSE, FLANGE = 30.3, 31.2, 32.0  # depth of the front around the mount, of the name plate, of the lens flange
UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])  # lays a slab drawn in (x, z) flat, thickness upwards


def build(m):
    shell(m)
    housing(m)
    mount(m)
    lettering_front(m)
    front_controls(m)
    shoe(m)
    wind_side(m)
    rewind_side(m)
    back(m)
    underneath(m)
    lens(m)


# -- Helpers ---------------------------------------------------------------


def outline(inset=0.0, corner=2.4):
    """The body from above, in (x, z)."""
    shape = sg.Polygon([(-FLAT, FRONT), (FLAT, FRONT), (HALF, CUT), (HALF, CUT_BACK), (FLAT_BACK, BACK), (-FLAT_BACK, BACK), (-HALF, CUT_BACK), (-HALF, CUT)])
    shape = shape.buffer(-inset, join_style=2)
    return shape.buffer(-corner, join_style=2).buffer(corner, 6) if corner else shape


def tube(path, radius, sides=8, closed=True):
    """Round wire along a path."""
    p = np.asarray(path, float)
    ahead = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    if not closed:
        ahead[0], ahead[-1] = p[1] - p[0], p[-1] - p[-2]
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    side = np.cross(ahead[0], [0.3, 0.9, 0.2])
    rings, normals = [], []
    for q, t in zip(p, ahead):
        side = side - t * (side @ t)
        side /= np.linalg.norm(side)
        up = np.cross(t, side)
        a = np.linspace(0, 2 * math.pi, sides, endpoint=False)[:, None]
        n = np.cos(a) * side + np.sin(a) * up
        rings.append(q + n * radius)
        normals.append(n)
    count = len(p)
    faces = []
    for i in range(count if closed else count - 1):
        j = (i + 1) % count
        for k in range(sides):
            l = (k + 1) % sides
            faces += [(i * sides + k, j * sides + k, j * sides + l), (i * sides + k, j * sides + l, i * sides + l)]
    v, n, f = np.concatenate(rings), np.concatenate(normals), np.array(faces)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    wrong = np.einsum("ij,ij->i", face, n[f].mean(1)) < 0
    f[wrong] = f[wrong][:, [0, 2, 1]]
    return v, n, f


def flush_screw(m, at, facing="y", radius=1.4, turn=30.0, zone="bright"):
    """A cross head let into a plate, with the thin dark line around it."""
    m.mesh(label(disc2d(radius + 0.14), at, facing, lift=0.02), "black", shade="point")
    m.mesh(place(screw(radius, height=0.24, cross=True, turn=turn, countersunk=True, width=0.3), at=at, axis=facing), zone, shade="point")


def words(m, text, zone, *, at, facing="y", turn=0.0, height=2.0, stroke=0.26, width=1.0, spacing=0.24):
    m.mesh(label(engraved(text, height, stroke, width=width, spacing=spacing), at, facing, turn=turn), zone, shade="point")


# -- Body ------------------------------------------------------------------


def shell(m):
    # Base plate. Its front edge is cut away left and right of the mirror box, with a scooped end
    base = plan(outline(), 0, BASE)

    def cut(x, down):
        """The three corners of the cut at x, as deep as `down` says"""
        return [(x, -0.2, FRONT + 0.3 - 3.65 * down), (x, -0.2 + 2.45 * down, FRONT + 0.27), (x, -0.2, FRONT + 0.3)]

    run_out = ((0.0, 1.0), (0.3, 0.9), (0.55, 0.6), (0.78, 0.24), (1.0, 0.03)) if m.hero else ((0.0, 1.0), (1.0, 0.03))
    for side in (-1, 1):
        inner, outer = AX + side * 30.0, side * (FLAT - 4.6)
        base -= hull(cut(inner, 1) + cut(outer, 1))
        for start, way, reach in ((inner, -side, 3.0), (outer, side, 4.4)):  # both ends run out in a soft curve
            for (a, da), (b, db) in zip(run_out, run_out[1:]):
                base -= hull(cut(start + way * (reach * a - 0.01), da) + cut(start + way * reach * b, db))
    base = soft(base, edges_at(base, BASE), 0.2)
    base = soft(base, [e for e in edges_at(base, 0) if e.bounding_box().max.Z < 12.5], 0.45)
    m.add(base, "chrome")

    # Dark core that shows in the seams
    m.add(plan(outline(1.3, 1.0), BASE - 0.3, PLATE + 0.3), "black")

    # Black strips of the casting and the door, and the covering between them
    hole = face_on(mount_shape(-1.5), 5, 60)
    hinge, latch = block(-80, -68.2, 0, 80, -4.7, -2.1), block(68.6, 80, 0, 80, -4.9, -2.5)
    for y0, y1 in ((BASE + 0.3, STRIP), (COVER, PLATE - 0.35)):
        strip = plan(outline(0.12), y0, y1)
        if m.hero:
            strip = soft(strip, edges_at(strip, y0) + edges_at(strip, y1), 0.55)
        m.add(strip - hole - hinge, "cast")
    if m.hero:
        m.add(plan(outline(1.0, 1.8), STRIP - 0.1, COVER + 0.1) - hole - hinge - latch, "black")
        covering(m)
    else:
        m.add(plan(outline(0.22), STRIP + 0.08, COVER - 0.08) - hole - hinge - latch, "skin")
    m.mesh(place(tube([(-69.5, 5.1, -3.4), (-69.5, 58.6, -3.4)], 1.0, 12, closed=False)), "cast", shade="point")
    m.turn([(1.0, 0), (0, 0.4)], "cast", at=(-69.5, 58.5, -3.4), axis="y", bevel=0)
    bar = block(67.5, 69.75, BASE + 0.4, PLATE - 0.4, -4.8, -2.6)
    m.add(soft(bar, bar.edges(), 0.35), "cast")


def covering(m):
    """The covering: a loose weave of upright cords, about two millimetres wide, crossed by shallower furrows."""
    dice = np.random.default_rng(7)
    edge = outline(0.22).exterior
    around_ = np.array(shapely.segmentize(edge, 0.25).coords)[:-1]
    if sg.LinearRing(around_).is_ccw:
        around_ = around_[::-1]
    low, high = STRIP + 0.06, COVER - 0.06

    def run(start, end):
        """The outline from start to end, clockwise as seen in (x, z)."""
        i, j = (int(np.argmin(np.linalg.norm(around_ - np.array(p), axis=1))) for p in (start, end))
        return around_[np.arange(i, j if j > i else j + len(around_)) % len(around_)]

    for line in (run((-69.7, -2.1), (AX - 23.5, FRONT)), run((AX + 23.5, FRONT), (69.7, -2.5)), run((69.7, -4.9), (-69.7, -4.7))):
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        ahead = np.gradient(line, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        cords = max(int(round(length[-1] / 2.03)), 1)
        rows = int(round((high - low) / 2.25))
        # Furrows between the cords wander a little, so do the rows
        bound = np.linspace(0, length[-1], cords + 1)
        height = np.linspace(low, high, rows + 1)
        level = np.sort(np.concatenate([[low], (height[1:-1, None] + [-0.2, 0.2]).ravel(), [high]]))
        steps = np.cumsum(dice.normal(0, 0.10, (len(level), cords + 1)), axis=0)
        steps -= np.linspace(0, 1, len(level))[:, None] * steps[-1]
        sway = np.clip(steps, -0.32, 0.32)
        sway[:, [0, -1]] = 0
        bob = np.repeat(dice.normal(0, 0.24, (rows + 1, cords)), 2, axis=0)[1:-1]
        bob[[0, -1]] = 0
        s, v, sink, side, rise = [], [], [], [], []
        tilt = np.radians(19) * dice.uniform(0.6, 1.25, (len(level), cords))
        lean = np.radians(15) * np.repeat(dice.uniform(0.1, 1.5, (rows + 1, cords)), 2, axis=0)[1:-1]
        lean *= np.where(np.arange(len(level)) % 2 == 0, -1, 1)[:, None]  # lower edge of a pad looks down, upper edge up
        lean[[0, -1]] = 0
        for c in range(cords):
            left, right = bound[c] + sway[:, c], bound[c + 1] + sway[:, c + 1]
            for at, deep, turn in ((left, 0.44, 0.0), (left + 0.4, 0.0, -1.0), (right - 0.4, 0.0, 1.0)):
                s.append(at)
                v.append(level + bob[:, c])
                sink.append(np.full(len(level), deep))
                side.append(tilt[:, c] * turn)
                rise.append(lean[:, c])
        s.append(np.full(len(level), length[-1])), v.append(level), sink.append(np.zeros(len(level))), side.append(np.zeros(len(level))), rise.append(np.zeros(len(level)))
        s, v, sink, side, rise = (np.array(q) for q in (s, v, sink, side, rise))
        x, z = np.interp(s, length, line[:, 0]), np.interp(s, length, line[:, 1])
        tx, tz = np.interp(s, length, ahead[:, 0]), np.interp(s, length, ahead[:, 1])
        size = np.hypot(tx, tz)
        tx, tz = tx / size, tz / size
        nx, nz = -tz, tx  # outwards, as the line runs clockwise from the left end over the front
        p = np.stack([x - nx * sink, v, z - nz * sink], -1)
        n = np.stack([nx + tx * np.tan(side), np.tan(rise), nz + tz * np.tan(side)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        a, b = p.shape[:2]
        k = np.arange(a * b).reshape(a, b)
        quads = np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4)
        faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        points, normals = p.reshape(-1, 3), n.reshape(-1, 3)
        face = np.cross(points[faces[:, 1]] - points[faces[:, 0]], points[faces[:, 2]] - points[faces[:, 0]])
        wrong = np.einsum("ij,ij->i", face, normals[faces].mean(1)) < 0
        faces[wrong] = faces[wrong][:, [0, 2, 1]]
        m.mesh((points, normals, faces), "skin", shade="point")


# -- Top plate with the housing of the prism --------------------------------


def through(a, b, c):
    """The plane through three points, as (normal, distance)."""
    a, b, c = (np.asarray(p, float) for p in (a, b, c))
    n = np.cross(b - a, c - a)
    return n, float(n @ a)


def meet(*planes):
    return tuple(np.linalg.solve(np.array([p[0] for p in planes]), np.array([p[1] for p in planes])))


GAP, FALL = 71.35, 3.65 / 15.95
"""Height of the lower edge of the housing at the name plate, and how fast it falls toward the back."""


def housing(m):
    # One half, seen from the lens axis: name plate, slope with the emblem, roof, flank, side wall
    corner, crest, foot = (16.4, 82.2, NOSE), (6.6, 92.4, 19.5), (19.4, TOP, BACK)
    flank = through(corner, crest, foot)
    slope = through(corner, crest, (0, 82.2, NOSE))
    roof = through(crest, (0, 92.4, 19.5), (0, 92.4 - 0.309 * 10, 9.5))
    wall = through((21.44, 77, NOSE), (23.5, GAP, NOSE), (23.91, TOP, FRONT))
    front, rear = through((0, 0, NOSE), (1, 0, NOSE), (0, 1, NOSE)), through((0, 0, BACK), (1, 0, BACK), (0, 1, BACK))
    floor = through((0, GAP, NOSE), (1, GAP, NOSE), (0, GAP - FALL * (NOSE - FRONT), FRONT))
    low = through((0, 62, 0), (1, 62, 0), (0, 62, 1))
    half = [corner, crest, meet(flank, wall, front), meet(floor, wall, front), meet(flank, wall, rear), meet(roof, flank, rear), meet(low, wall, rear), meet(low, wall, floor)]
    points = [(AX + s * x, y, z) for x, y, z in half for s in (-1, 1)]
    top = plan(outline(), PLATE, TOP)
    top = soft(top, edges_at(top, TOP), 1.0)
    top = soft(top, edges_at(top, PLATE), 0.15)
    prism = hull(points)

    def near(part, a, b, tol=0.05):
        """Edges whose ends lie on the line from a to b, on either side of the axis."""
        out = []
        for e in part.edges():
            ends = [np.array([abs(v.X - AX), v.Y, v.Z]) for v in e.vertices()]
            a_, b_ = np.asarray(a, float), np.asarray(b, float)
            along = (b_ - a_) / np.linalg.norm(b_ - a_)
            if all(np.linalg.norm(np.cross(p - a_, along)) < tol for p in ends):
                out.append(e)
        return out

    prism = soft(prism, near(prism, half[2], half[4]), 2.5)
    prism = soft(prism, [e for e in prism.edges() if e.bounding_box().min.Y > GAP - 0.1 and e.bounding_box().min.Z > NOSE - 0.1 and e.bounding_box().max.Y - e.bounding_box().min.Y > 1], 1.3)
    prism = soft(prism, [e for e in prism.edges() if e.bounding_box().min.Y > 82 and e.bounding_box().max.Z > NOSE - 0.1], 0.5)
    prism = soft(prism, near(prism, crest, half[5]), 1.2)
    prism = soft(prism, near(prism, corner, crest), 0.9)
    prism = soft(prism, [e for e in prism.edges() if e.bounding_box().max.Z < BACK + 0.1 and e.bounding_box().max.Y > 72], 0.9)
    m.add(top + prism, "chrome")
    flush_screw(m, (58.6, TOP, 11.8), radius=1.15, turn=10)
    flush_screw(m, (31.6, TOP, -12.1), radius=1.15, turn=55)
    flush_screw(m, (-67.4, TOP, 0.4), radius=1.15, turn=25)

    # A satin black strip lies between the name plate and the front of the mount, back to the top plate
    def level(w, y0, y1, z):
        return [(AX + s * w, y, z) for s in (-1, 1) for y in (y0, y1)]

    strip = hull(level(24.2, 69.6, GAP, NOSE + 0.4) + level(26.6, 65.15, 66.6, 13.0))
    strip = soft(strip, [e for e in strip.edges() if e.bounding_box().min.Z > NOSE and e.bounding_box().max.Y - e.bounding_box().min.Y > 1], 0.8)
    strip = soft(strip, [e for e in strip.edges() if e.bounding_box().max.Z > 14], 0.2)
    m.add(strip, "cast")


SIDE = [(69.9, 24.5), (64.9, 25.4), (61.7, 26.0), (57.1, 27.4), (52.0, 28.6), (47.2, 29.5), (42, 30.3), (37.2, 30.9), (32.3, 31.2), (27, 31.0), (21.3, 30.2), (16, 28.6), (11.2, 26.7), (7.2, 24.4), (4.4, 21.6), (2.6, 18.2), (1.7, 14.5)]
"""Half the width of the chrome front, by height."""


def mount_shape(grow=0.0):
    """The chrome front around the lens mount, in (x, y)."""
    left = [(AX - w, y) for y, w in SIDE]
    right = [(AX + w, y) for y, w in reversed(SIDE)]
    shape = sg.Polygon(left + right)
    return shape.buffer(grow, 8) if grow else shape


def mount_face(z, grow=0.0):
    """The same outline as one smooth curve on either side, at depth z."""
    right = Spline(*[(AX + w + grow, y, z) for y, w in SIDE])
    left = Spline(*[(AX - w - grow, y, z) for y, w in reversed(SIDE)])
    below = Line((AX + SIDE[-1][1] + grow, SIDE[-1][0], z), (AX - SIDE[-1][1] - grow, SIDE[-1][0], z))
    above = Line((AX - SIDE[0][1] - grow, SIDE[0][0], z), (AX + SIDE[0][1] + grow, SIDE[0][0], z))
    return Face(Wire([right, below, left, above]))


def mount(m):
    # Black mirror box behind the chrome
    m.add(face_on(mount_shape(-0.35), 12, 25.2), "cast")
    # The chrome front: flat around the lens, rising to a beam below the name plate that runs back to the top plate
    solid = loft([mount_face(13.0, 0.55), mount_face(33.0, -0.1)], ruled=True)
    side = Plane(origin=(-40, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    points = [(24.6, -1), (FACE, -1), (FACE, 59.4), (31.62, 61.3), (31.9, 65.9), (NOSE, 69.7), (NOSE, GAP - 0.9), (13.0, GAP - 0.9 - FALL * (NOSE - 13.0)), (13.0, PLATE - 0.15), (24.6, PLATE - 0.15)]
    solid = solid & extrude(side * Polygon(*points, align=None), amount=-100)

    def across(y, z):
        return [e for e in solid.edges() if abs(e.center().Y - y) < 0.03 and abs(e.center().Z - z) < 0.03]

    solid = soft(solid, across(59.4, FACE), 1.2)
    solid = soft(solid, across(61.3, 31.62), 0.4)
    solid = soft(solid, across(65.9, 31.9), 0.8)
    rim = [e for e in solid.edges() if e.bounding_box().min.Z > FACE - 0.6 and abs(e.center().X - AX) > 12 and e.bounding_box().max.Y - e.bounding_box().min.Y > 0.3 and abs(e.bounding_box().max.X - AX) > 13]
    solid = soft(solid, rim, 0.55)
    m.add(solid, "chrome", fine=0.6)
    # Raised ring and the flange of the bayonet
    m.turn([(30.4, FACE - 1.0), (30.4, FACE + 0.45), (29.75, FACE + 0.6)], "chrome", at=(AX, AY, 0), bevel=0.12)
    m.turn([(29.75, FACE + 0.6), (29.75, FACE + 0.1), (29.45, FACE + 0.1), (29.45, FLANGE - 0.05), (24, FLANGE - 0.05)], "rim", at=(AX, AY, 0), bevel=0.1)
    # Round cap of a screw on the mirror box, and the mark for the flash contact
    x, y = AX + 27.9, 13.2
    out = np.array([0.93, -0.37, 0])
    m.mesh(place(lathe([(1.9, 0), (1.9, 0.35), (1.6, 0.5), (0, 0.6)], segments=28), at=(x, y, 20.0), matrix=np.column_stack([np.cross([0, 0, 1.0], out), [0, 0, 1.0], out])), "gloss", shade="point")
    cross = brush([(-1.0, 0), (1.0, 0)], 0.22, smooth=False).union(brush([(-0.45, -1.0), (0.45, 1.0)], 0.22, smooth=False))
    v, n, f = flat(cross)
    m.mesh(place((v, n, f), at=np.array([AX + 28.75, 15.2, 27.3]) + out * 0.2, matrix=np.column_stack([np.cross([0, 0, 1.0], out), [0, 0, 1.0], out])), "inkorange", shade="point")


# -- Lettering on the front --------------------------------------------------


def soft_corners(shape, r=0.12):
    return shape.buffer(-r, join_style=1).buffer(2 * r, join_style=1).buffer(-r, join_style=1)


def pentax_name():
    """PENTAX as cut into the prism, traced from the photo: heavy uprights, thinner bars."""
    x0, y0, s = -11.05, 73.33, 3.52
    p = slot2d(5.05, 2.4, 0.75, at=(x0 + 2.53, y0 + 2.32)).union(sg.box(x0, y0, x0 + 2.4, y0 + s))
    p = p.difference(slot2d(2.62, 1.06, 0.2, at=(x0 + 2.53, y0 + 2.36))).difference(sg.box(x0 + 1.24, y0 - 1, x0 + 5, y0 + 1.14))
    e = sg.box(-5.16, y0, -3.98, y0 + s).union(sg.box(-5.16, y0, -0.19, y0 + 0.65)).union(sg.box(-5.16, y0 + 1.4, -0.73, y0 + 2.0)).union(sg.box(-5.16, y0 + 2.8, -0.23, y0 + s))
    n = sg.box(0.82, y0, 2.05, y0 + s).union(sg.box(5.0, y0, 6.15, y0 + s)).union(sg.Polygon([(0.9, y0 + s), (2.3, y0 + s), (6.1, y0), (4.7, y0)]))
    t = sg.box(6.88, y0 + 2.8, 12.16, y0 + s).union(sg.box(8.92, y0, 10.14, y0 + s))
    a = sg.Polygon([(11.8, y0), (14.3, y0 + s), (15.65, y0 + s), (18.08, y0), (16.63, y0), (14.97, y0 + 2.5), (13.3, y0)]).union(sg.box(13.5, y0 + 0.55, 16.4, y0 + 1.15))
    x = sg.Polygon([(18.45, y0), (22.75, y0 + s), (24.2, y0 + s), (19.95, y0)]).union(sg.Polygon([(18.6, y0 + s), (20.1, y0 + s), (24.32, y0), (22.8, y0)]))
    word = shapely.ops.unary_union([p, e, n, t, a, x])
    return soft_corners(word, 0.1)


def model_name():
    """The K with its long arms, then 1000 in a narrow slab face."""
    stem = sg.box(-47.95, 62.8, -46.85, 67.28).union(sg.box(-48.9, 62.8, -47.4, 63.3)).union(sg.box(-48.9, 66.86, -47.4, 67.3))
    arm = sg.Polygon([(-46.72, 65.07), (-44.35, 67.38), (-41.28, 67.36), (-41.28, 66.93), (-43.45, 66.95), (-45.25, 65.12), (-43.3, 63.33), (-41.3, 63.32), (-41.3, 62.88), (-44.4, 62.92)])
    one = sg.box(-39.72, 62.92, -39.0, 65.88).union(sg.box(-40.47, 65.5, -39.2, 65.9)).union(sg.box(-40.48, 62.92, -38.44, 63.3))
    zeros = [slot2d(2.05, 3.06, 0.7, at=(x, 64.46)).difference(slot2d(0.72, 2.1, 0.3, at=(x, 64.46))) for x in (-37.02, -34.33, -31.68)]
    return soft_corners(shapely.ops.unary_union([stem, arm, one, *zeros]), 0.09).buffer(0.05, 3)


def emblem():
    """The mark of the Asahi Optical Company, drawn in mm with its foot at y = 0."""

    def at(px, py):
        return (px - 568) * 0.01122, (636 - py) * 0.0155

    w = 0.16
    frame = sg.Polygon([at(195, 490), at(378, 183), at(618, 183), at(925, 483), at(835, 633), at(362, 640)])
    lines = [
        [(405, 232), (258, 485)], [(405, 232), (480, 585)], [(290, 425), (446, 430)],
        [(535, 585), (455, 226), (560, 226), (632, 585)],
        [(683, 585), (600, 228), (750, 375)],
        [(675, 408), (785, 408), (815, 548), (715, 552), (692, 425)],
    ]
    strokes = [brush([at(*p) for p in l], w, smooth=False) for l in lines]
    return shapely.ops.unary_union([frame.exterior.buffer(w / 2, 3), *strokes])


def lettering_front(m):
    m.mesh(label(pentax_name(), (0, 0, NOSE)), "inkmaker", shade="point")
    letters = engraved("ASAHI", 1.5, 0.36, width=1.9, spacing=1.0)
    m.mesh(label(letters, (AX + 0.25, 79.3, NOSE)), "inkmaker", shade="point")
    m.mesh(label(model_name(), (0, 0, FRONT)), "inkmodel", shade="point")
    # On the slope that runs from the name plate to the crest
    lean = math.atan2(NOSE - 19.5, 92.4 - 82.2)
    up, out = np.array([0, math.cos(lean), -math.sin(lean)]), np.array([0, math.sin(lean), math.cos(lean)])
    at = np.array([AX + 0.25, 82.2, NOSE]) + up * 2.9 + out * 0.03
    m.mesh(place(flat(emblem()), at=at, matrix=np.column_stack([[1, 0, 0], up, out])), "inkmakermark", shade="point")


# -- Front -----------------------------------------------------------------


def front_controls(m):
    # Lens release: a plastic key on the side of the mirror box, with three rounded ridges that step outwards
    lean = math.radians(12.6)
    along = np.array([-math.sin(lean), math.cos(lean), 0])  # follows the edge of the chrome, upwards
    out = np.array([-math.cos(lean), -math.sin(lean), 0])
    middle = np.array([-23.35, 19.85, 0])
    ridges = [(-1.5, 19.6), (0.9, 19.8), (3.3, 21.9), (4.75, 23.1), (4.7, 24.3), (3.6, 24.55), (3.15, 24.0), (3.0, 25.3), (1.75, 25.75), (1.45, 25.1), (1.3, 26.4), (0.2, 26.75), (0.15, 24.0), (-1.5, 24.0)]
    shape = sg.Polygon(ridges).buffer(-0.22).buffer(0.44, 5).buffer(-0.22, 5)
    for sign in (-1, 1):  # drawn in (distance from the wall, depth), given length both ways from the middle
        key = slab(shape, 4.65, edge=0.45, steps=3)
        m.mesh(place(key, at=middle, matrix=np.column_stack([out, [0, 0, 1.0], along * sign])), "plastic")

    # Flash contact
    m.turn([(3.15, 0), (3.15, 1.6), (3.0, 1.9), (2.55, 1.9), (2.45, 0.6), (1.35, 0.6)], "nickel", at=(42.4, 18.2, FRONT - 0.2), bevel=0.1, segments=56)
    m.turn([(1.35, 0.5), (1.35, 1.5), (1.05, 1.5), (1.0, 0.7)], "nickel", at=(42.4, 18.2, FRONT - 0.2), bevel=0.06, segments=40)
    m.turn([(2.5, 0.65), (0, 0.65)], "void", at=(42.4, 18.2, FRONT - 0.2), bevel=0)
    lugs(m)


def lugs(m):
    """Posts on the slanted corners with a hole across them, and their folded wire rings."""
    post = Pos(0, 0, 2.4) * Sphere(3.35) & block(-1.85, 1.85, -5, 5, -0.2, 9)  # a ball with two flat sides
    if m.hero:
        post = soft(post, [e for e in post.edges() if abs(abs(e.center().X) - 1.85) < 0.01 and e.length > 9], 0.2)
    post -= Pos(0, 0, 2.7) * Rot(0, 90, 0) * Cylinder(1.25, 8)
    body = tessellate(post, 0.02 if m.hero else 0.3, 0.22 if m.hero else 1.1, 0.2)
    for side in (-1, 1):
        n = np.array([side * (FRONT - CUT), 0, HALF - FLAT])
        n /= np.linalg.norm(n)
        across = np.cross([0, 1.0, 0], n)
        frame = np.column_stack([across, [0, 1, 0], n])
        foot = np.array([side * 64.6, 62.9, FRONT - (64.6 - FLAT) * (FRONT - CUT) / (HALF - FLAT)])
        m.mesh(place(lathe([(3.7, -0.4), (3.7, 0.35), (3.4, 0.65), (2.4, 0.9)], segments=48, bevel=0.1), at=foot, matrix=frame), "bright", shade="point")
        m.mesh(place(body, at=foot, matrix=frame), "bright", shade="point")
        # Two turns of wire, bent to five sides
        corners = np.array([(-2.4, 1.2), (2.4, 1.2), (6.7, -5.6), (3.3, -11.9), (-3.3, -11.9), (-6.7, -5.6)])
        path = sg.Polygon(corners).buffer(-1.0, join_style=2).buffer(1.0, 5).exterior
        count = 48 if m.hero else 18
        loop = np.array([path.interpolate(i / count, normalized=True).coords[0] for i in range(count)])
        loop = np.array([(x * math.cos(0.1) - y * math.sin(0.1) * side, y * math.cos(0.1) + x * math.sin(0.1) * side) for x, y in loop]) + [0, -0.3]
        for k, shift in enumerate((2.66, 3.5)):
            tilt = -0.06 + 0.05 * k
            p = foot + np.outer(loop[:, 0], across) + np.outer(loop[:, 1], [0, 1.0, 0]) + np.outer(shift + loop[:, 1] * tilt, n)
            m.mesh(tube(p, 0.44, 8 if m.hero else 3), "turned", shade="point")


# -- Accessory shoe ----------------------------------------------------------


def shoe(m):
    x, floor = AX + 0.15, 89.45

    def pair(w, y, z):
        return [(x - w, y, z), (x + w, y, z)]

    # Black wedge that carries it
    wedge = hull(pair(9.9, 88.05, 3.2) + pair(9.9, 88.05, -13.0) + pair(11.2, 81.35, BACK - 0.55) + pair(9.0, 86.4, 3.2) + pair(11.2, 80.6, BACK + 1.0))
    wedge = soft(wedge, [e for e in wedge.edges() if e.bounding_box().max.Y - e.bounding_box().min.Y > 4], 0.9)
    m.add(soft(wedge, edges_at(wedge, 88.05), 0.3), "cast")
    m.add(block(x - 8.6, x + 8.6, 87.9, floor - 0.7, -12.0, 2.4), "void")

    # Folded sheet: a floor with a keyhole, and two rails whose lips stop short at the back
    front, rear, half, wall = 4.1, -13.0, 10.25, 0.65
    keyhole = disc2d(4.1, (x, -5.4)).union(sg.box(x - 2.6, rear - 1, x + 2.6, -5.4))
    plate = sg.box(x - half + 0.5, rear, x + half - 0.5, front - 0.6).difference(keyhole)
    m.mesh(place(slab(plate, 0.75, edge=0.12), at=(0, floor - 0.75, 0), matrix=UP), "sheet")
    m.mesh(place(slab(keyhole.intersection(sg.box(-50, rear + 0.1, 50, 20)).buffer(-0.07), 0.6, edge=0.05), at=(0, floor - 0.65, 0), matrix=UP), "plastic")
    m.turn([(2.45, 0), (2.45, 0.12), (0, 0.16)], "contact", at=(x - 0.05, floor - 0.06, -5.5), axis="y", bevel=0.05)
    slant = hull([(x + s * 20, y, z) for s in (-1, 1) for y, z in ((floor - 0.4, rear - 0.05), (94, rear - 0.05), (94, rear + 4.75))])
    for side in (-1, 1):
        r, low, high = 0.9 - wall / 2, floor - wall / 2, 92.45 - wall / 2
        edge = half - wall / 2
        bend = [(edge - r + r * math.cos(a), high - r + r * math.sin(a)) for a in np.linspace(math.pi / 2, 0, 5 if m.hero else 2)]
        foot = [(edge - r + r * math.cos(a), low + r + r * math.sin(a)) for a in np.linspace(0, -math.pi / 2, 5 if m.hero else 2)]
        line = [(6.75, high), *bend, *foot, (half - 2.4, low)]
        profile = sg.LineString([(side * u, v) for u, v in line]).buffer(wall / 2, 4 if m.hero else 1, cap_style=2, join_style=1)
        rail = extrude(solid2d(profile, Plane(origin=(x, 0, rear))), amount=front - 0.4 - rear, dir=(0, 0, 1)) - slant
        m.add(soft(rail, [e for e in rail.edges() if e.bounding_box().max.Z - e.bounding_box().min.Z < 0.01], 0.1) if m.hero else rail, "sheet")
        # Spring below the lip, and the piece of floor that is bent down beside the stop
        spring = sg.LineString([(side * 9.5, 91.45), (side * 8.6, 91.4), (side * 7.4, 90.9), (side * 6.6, 90.35), (side * 5.9, 90.15), (side * 5.5, 90.3)]).buffer(0.17, 4, cap_style=2)
        m.add(extrude(solid2d(spring, Plane(origin=(x, 0, rear + 4.2))), amount=front - rear - 5.0, dir=(0, 0, 1)), "sheet", seen="hero")
        lip = block(x + min(side * 3.4, side * 9.4), x + max(side * 3.4, side * 9.4), 88.7, floor, front - 0.75, front - 0.05)
        m.add(soft(lip, [e for e in lip.edges() if e.center().Z > front - 0.1], 0.25), "sheet")
    m.mesh(place(slab(slot2d(5.8, 2.2, 0.8, segments=6), 0.7, edge=0.16), at=(x + 0.05, 89.6, 3.9)), "sheet")
    cross = brush([(-0.95, -0.8), (0.95, 0.8)], 0.42, smooth=False).union(brush([(-0.95, 0.8), (0.95, -0.8)], 0.42, smooth=False))
    m.mesh(label(cross, (x, floor, 0.75), "y"), "inkrust", shade="point")


# -- Winding, speeds, release ------------------------------------------------


def wind_side(m):
    # Hub of the lever: a chrome plate that carries the lever, a black drum with set screws, the counter
    x, z = -55.6, 0.05
    m.turn([(10.6, 0), (10.6, 1.4)], "void", at=(x, TOP, z), axis="y", bevel=0)
    arm = sg.Polygon([(-44.75, 1.0), (-44.35, -2.2), (-43.5, -5.2), (-42.3, -8.0), (-40.9, -10.2), (-38.0, -12.4), (-46.5, -14.2), (-52.3, -14.35), (-54.6, -13.15), (-57.3, -11.6), (-59.5, -10.05), (x, z)])
    arm = sg.Point(x, z).buffer(10.9, 48).union(arm.buffer(-0.3).buffer(0.3, 6))
    m.mesh(place(slab(arm, 2.35, edge=0.3, steps=3), at=(0, TOP + 1.25, 0), matrix=UP), "turned")
    m.turn([(9.95, 3.5), (9.95, 5.5), (9.75, 5.62), (9.75, 5.72), (9.9, 5.85), (9.85, 6.5), (9.6, 7.0), (9.3, 7.2), (8.1, 7.22)], "knob", at=(x, TOP, z), axis="y", bevel=0.08)
    m.turn([(8.1, 7.15), (8.1, 7.32), (7.55, 7.32), (7.5, 7.0)], "rim", at=(x, TOP, z), axis="y", bevel=0.05)
    for sx, sz in ((-54.3, 8.85), (-64.9, -2.0), (-49.4, -6.5)):
        out = np.array([sx - x, 0, sz - z])
        out /= np.linalg.norm(out)
        frame = np.column_stack([np.cross([0, 1.0, 0], out), [0, 1, 0], out])
        at = np.array([x, TOP + 4.5, z]) + out * 9.93
        m.mesh(place(flat(disc2d(0.62, segments=8)), at=at + out * 0.04, matrix=frame), "void", shade="point")
        m.mesh(place(flat(slot2d(0.2, 0.95, 0.05)), at=at + out * 0.07, matrix=frame), "rim", shade="point")
    counter(m, x, z)

    # Black tip of the lever: low where it grips the plate, high at its end
    tip = sg.Polygon([(-52.4, -14.1), (-52.0, -13.85), (-49.3, -13.1), (-46.5, -12.2), (-43.7, -11.25), (-40.4, -10.5), (-38.3, -11.2), (-37.0, -12.2), (-35.4, -13.3), (-33.0, -14.15), (-29.5, -14.3), (-25.0, -14.0), (-22.6, -13.8), (-21.1, -14.7), (-20.6, -16.3), (-22.2, -17.9), (-26.2, -18.6), (-35.2, -19.0), (-42.4, -18.2), (-48.8, -16.3), (-52.1, -15.0)])
    tip = tip.buffer(-0.5).buffer(1.0, 6).buffer(-0.5, 6)
    solid = plan(tip, TOP + 0.9, TOP + 8)
    # Its upper face bends upwards, later along the front edge than along the rear edge
    lines = []
    for z0 in (-8.0, -21.0):
        high = -34.5 - 0.364 * (z0 + 17.5)
        rows = [(-60, 3.85), (high - 11, 3.85), (high - 7.2, 4.1), (high - 3.6, 5.35), (high, 6.55), (high + 4, 6.7), (-10, 6.6)]
        points = [(u, TOP + v, z0) for u, v in rows]
        ends = [(-10, TOP - 1, z0), (-60, TOP - 1, z0)]
        lines.append(Face(Wire([Spline(*points), Line(points[-1], ends[0]), Line(ends[0], ends[1]), Line(ends[1], points[0])])))
    solid = solid & loft(lines, ruled=True)
    m.add(soft(solid, [e for e in solid.edges() if e.bounding_box().max.Y > TOP + 2 and e.bounding_box().max.X - e.bounding_box().min.X > 0.4], 0.7), "plastic")

    # Release in its collar
    x, z = -41.9, 10.3
    m.turn([(5.0, 0), (5.0, 0.4), (4.85, 0.5), (4.85, 5.0), (4.76, 5.1), (4.76, 5.25), (4.45, 8.1), (4.1, 8.5), (3.3, 8.5), (3.25, 7.6)], "turned", at=(x, TOP, z), axis="y", bevel=0.14)
    m.turn([(3.3, 7.9), (0, 7.9)], "void", at=(x, TOP, z), axis="y", bevel=0)
    m.turn([(2.95, 7.8), (2.95, 10.6), (2.65, 10.9), (1.85, 10.9), (1.6, 10.7), (1.5, 9.0)], "bright", at=(x, TOP, z), axis="y", bevel=0.12)
    m.turn([(1.55, 9.2), (0, 9.2)], "void", at=(x, TOP, z), axis="y", bevel=0)
    # Small window beside it that shows whether the shutter is cocked
    m.mesh(label(disc2d(1.0), (-48.65, TOP, 10.1), "y"), "bright", shade="point")
    m.mesh(label(disc2d(0.82), (-48.65, TOP, 10.1), "y", lift=0.05), "void", shade="point")
    speeds(m)


def counter(m, x, z):
    """The frame counter behind its window, a slice of a ring that opens toward the front."""
    y = TOP + 7.2
    angle = np.radians(np.linspace(228, 312, 15))
    window = sg.Polygon([(math.cos(t) * 7.55, -math.sin(t) * 7.55) for t in angle] + [(math.cos(t) * 4.05, -math.sin(t) * 4.05) for t in angle[::-1]])
    plate = sg.Point(0, 0).buffer(7.52, 48).difference(window)
    m.mesh(place(slab(plate, 0.35, edge=0.06), at=(x, y - 0.33, z), matrix=UP), "knob")
    m.mesh(label(shapely.affinity.scale(window, -1, 1, origin=(0, 0)), (x, y - 0.14, z), "y"), "black", shade="point")

    def on(shape, zone, dy=-0.09):
        m.mesh(place(shape, at=(x, y + dy, z), matrix=np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])), zone, shade="point")

    # Angles below are as read from above with the front of the camera at the top
    marks = [shapely.affinity.rotate(sg.box(7.1 if i % 5 else 6.75, -0.09, 7.5, 0.09), 91 + 7.4 * i, origin=(0, 0)) for i in (-2, 1, 2, 3, 4, 5)]
    on(flat(shapely.ops.unary_union([*marks, sg.Point(7.2 * math.cos(math.radians(91 - 18)), 7.2 * math.sin(math.radians(91 - 18))).buffer(0.26, 8)])), "dialink")
    on(ring_text(engraved("0", 1.75, 0.24), 5.45, at_angle=91), "dialorange")
    on(flat(shapely.affinity.rotate(sg.box(6.3, -0.1, 7.55, 0.1), 91, origin=(0, 0))), "dialorange")
    index = sg.Polygon([(8.0, 0), (9.35, 0.72), (9.35, -0.72)])
    on(flat(shapely.affinity.rotate(index, 90, origin=(0, 0))), "dialorange", dy=0.06)


def speeds(m):
    """Shutter speeds and film speed. The figures read from the rim inwards."""
    x, z = -31.75, -1.4
    top = TOP + 8.2
    m.turn([(9.7, 0), (9.7, 1.3)], "void", at=(x, TOP, z), axis="y", bevel=0)
    m.turn([(10.3, 1.2), (10.3, 1.75), (10.1, 1.85)], "bright", at=(x, TOP, z), axis="y", bevel=0.08)
    m.turn([(10.1, 1.8), (10.1, 5.4)], "knob", at=(x, TOP, z), axis="y", bevel=0)
    m.turn([(10.1, 5.3), (10.1, 6.86), (10.02, 6.9), (10.1, 6.94), (10.1, 7.85)], "knob", at=(x, TOP, z), axis="y", bevel=0, teeth=(36, 0.42, 5.3, 9.2, "flat"))
    # Bare metal shows on the bevel above the ribs
    m.turn([(10.1, 7.82), (9.72, 8.28)], "sheet", at=(x, TOP, z), axis="y", bevel=0, teeth=(36, 0.42, 6.5, 9.2, "flat"))
    m.turn([(9.75, 8.26), (9.68, 8.32), (9.38, 8.32), (9.32, 8.2), (0, 8.2)], "knob", at=(x, TOP, z), axis="y", bevel=0)
    out = np.array([math.sin(math.radians(35)), 0, math.cos(math.radians(35))])
    m.mesh(place(screw(1.05, height=0.12, cross=True, turn=20), at=np.array([x, TOP + 4.0, z]) + out * 10.07, matrix=np.column_stack([np.cross([0, 1.0, 0], out), [0, 1, 0], out])), "gloss", shade="point")
    m.turn([(3.0, 8.2), (3.0, 8.42), (0, 8.5)], "sheet", at=(x, TOP, z), axis="y", bevel=0.08)
    for a in (52, 232):
        t = math.radians(a)
        m.mesh(label(disc2d(0.42, segments=10), (x - 2.0 * math.cos(t), top + 0.27, z + 2.0 * math.sin(t)), "y"), "void", shade="point")

    def on(shape, zone, lift=0.0):
        m.mesh(place(shape, at=(x, top + lift, z), matrix=np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])), zone, shade="point")

    def radial(text, angle, outer, zone, height=1.98, width=0.88, stroke=0.33, gap=0.17):
        shape = engraved(text, height, stroke, width=width, spacing=gap, align="left")
        shape = shapely.affinity.translate(shape, -outer, 0)
        v, n, f = flat(shape)
        on(place((v + [0, 0, LIFT], n, f), turn=angle - 180), zone)

    names = ["60", "30", "15", "8", "4", "2", "1", "B", "", "1000", "500", "250", "125"]
    for i, name in enumerate(names):
        angle = 180 + 27.4 * i if i < 8 else 180 - 27.4 * (13 - i)
        if name:
            radial(name, angle, 9.0 if name != "1" else 9.2, "dialgreen" if name == "B" else "dialink")
    radial("X", 180, 5.35, "dialorange", height=1.5, width=0.95, stroke=0.3)
    middle = 180 + 27.4 * 5.9
    on(ring_text(engraved("ASA", 1.35, 0.27, width=1.1, spacing=0.3), 4.3, at_angle=middle), "dialorange")
    span = np.radians(np.linspace(middle - 17.5, middle + 17.5, 9))
    opening = sg.Polygon([(math.cos(t) * 8.15, math.sin(t) * 8.15) for t in span] + [(math.cos(t) * 5.5, math.sin(t) * 5.5) for t in span[::-1]])
    on(flat(opening), "dialsilver", 0.03)
    on(ring_text(engraved("200", 1.5, 0.2, width=0.8, spacing=0.22), 6.45, at_angle=middle), "dialblack", 0.03)
    for d in (-10, 0, 10):
        t = math.radians(middle + d)
        on(flat(sg.Point(7.65 * math.cos(t), 7.65 * math.sin(t)).buffer(0.17, 5)), "dialblack", 0.06)
    pointer = sg.Polygon([(7.95, 0.32), (8.55, 0), (7.95, -0.32)])
    on(flat(shapely.affinity.rotate(pointer, math.degrees(math.radians(middle)), origin=(0, 0))), "dialorange", 0.06)
    # Orange mark on the plate that the speeds are set to
    m.mesh(label(sg.Polygon([(2.3, 0), (0, 1.15), (0, -1.15)]).buffer(-0.1).buffer(0.1), (-18.4, TOP, -1.35), "y"), "inkorange", shade="point")


# -- Rewinding ----------------------------------------------------------------


def rewind_side(m):
    x, z = 53.4, -0.7
    at = (x, TOP, z)
    m.turn([(12.7, 0), (12.7, 0.7), (12.9, 0.8), (10.95, 4.1), (10.6, 4.25), (10.2, 4.1), (10.2, 2.5), (0, 2.5)], "plastic", at=at, axis="y", bevel=0.2)
    m.turn([(9.2, 2.4), (9.2, 4.6), (9.8, 4.7), (9.8, 6.15), (9.6, 6.25), (9.6, 6.45)], "gloss", at=at, axis="y", bevel=0.1)
    # The knob: notched at the front, where the crank is bent over its rim, and at the back, where it turns
    turn = 3.0
    side = Polygon((0, 6.4), (9.95, 6.4), (9.95, 7.25), (9.8, 7.9), (9.5, 8.8), (9.15, 9.55), (8.95, 9.75), (7.62, 9.75), (7.6, 9.5), (0, 9.5), align=None)
    knob = revolve(side, axis=Axis.Y)
    for sign in (-1, 1):
        knob -= block(-2.5, 2.5, 6.9, 12, min(sign * 6.6, sign * 12), max(sign * 6.6, sign * 12))
    knob -= block(-2.3, 2.3, 9.0, 12, -12, 12)
    spin = rotation(turn, (0, 1, 0))
    m.mesh(place(tessellate(knob, 0.02 if m.hero else 0.2, 0.14 if m.hero else 0.6, 0.2), at=at, matrix=spin), "gloss")
    # Bare edges: the rim of the knob, and the outline of both notches
    arc = lathe([(9.2, 9.5), (9.14, 9.62), (8.96, 9.79), (8.86, 9.79)], bevel=0, segments=128)
    keep = np.abs(arc[0][arc[2]].mean(1)[:, 0]) > 2.35
    arc = (arc[0], arc[1], arc[2][keep])
    m.mesh(place(place(arc, axis="y"), at=at, matrix=spin), "sheet", shade="point")
    for sign in (-1, 1):
        r = [9.15, 9.6, 9.93, 9.97]
        h = [9.6, 8.6, 7.6, 6.88]
        line = [(-2.5, b, math.sqrt(a * a - 6.25)) for a, b in zip(r, h)] + [(u, 6.88, math.sqrt(9.97**2 - u * u)) for u in (-1.2, 0, 1.2)] + [(2.5, b, math.sqrt(a * a - 6.25)) for a, b in zip(r[::-1], h[::-1])]
        m.mesh(place(tube([(u, b, sign * c) for u, b, c in line], 0.1, 6, closed=False), at=at, matrix=spin), "sheet", shade="point", seen="hero")
    # Crank: a bar over the whole top, bent down in the front notch
    bar = sg.Point(0, 0).buffer(9.2, 48).intersection(sg.box(-2.2, -10, 2.2, 10))
    m.mesh(place(place(slab(bar, 0.7, edge=0.14), matrix=UP), at=(x, TOP + 9.12, z), matrix=spin), "sheet")
    tab = place(slab(slot2d(4.4, 2.3, 0.3).difference(sg.box(-0.09, -0.9, 0.09, 1.0)), 0.6, edge=0.15), at=(0, 8.65, 8.62))
    m.mesh(place(tab, at=at, matrix=spin), "sheet", shade="point")
    m.mesh(place(tube([(-2.4, 7.75, -7.9), (2.4, 7.75, -7.9)], 0.55, 10, closed=False), at=at, matrix=spin), "sheet", shade="point", seen="hero")

    def on(shape, zone):
        m.mesh(place(flat(shape), at=(x, TOP + 9.53, z), matrix=np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])), zone, shade="point")

    # A bright step around the sunken middle, a white arrow and a green R. Read from above, front at the top
    step = lathe([(7.68, 9.72), (7.66, 9.79), (7.45, 9.79), (7.42, 9.72)], bevel=0, segments=112)
    keep = np.abs(step[0][step[2]].mean(1)[:, 0]) > 2.35
    m.mesh(place(place((step[0], step[1], step[2][keep]), axis="y"), at=at, matrix=spin), "sheet", shade="point")
    arrow = brush([(-3.6, -4.3), (-5.0, -2.4), (-5.7, 0.1), (-5.5, 1.9), (-4.8, 3.6)], 0.26).union(brush([(-6.0, 2.9), (-4.8, 3.6), (-4.4, 2.2)], 0.26, smooth=False))
    on(arrow, "dialink")
    letter = shapely.affinity.rotate(engraved("R", 1.75, 0.26), 90, origin=(0, 0))
    on(shapely.affinity.translate(letter, 5.5, 0), "dialgreen")


# -- Back ------------------------------------------------------------------


def barrel2d(w, h, bow_x, bow_y, r):
    """A rounded rectangle whose sides swell outwards."""
    x, y = w / 2 - bow_x, h / 2 - bow_y
    t = np.linspace(-1, 1, 13)[:-1]
    ring = [(x * s, -y - bow_y * (1 - s * s)) for s in t] + [(x + bow_x * (1 - s * s), y * s) for s in t] + [(-x * s, y + bow_y * (1 - s * s)) for s in t] + [(-x - bow_x * (1 - s * s), -y * s) for s in t]
    return sg.Polygon(ring).buffer(-r).buffer(r, 6)


def back(m):
    # Eyepiece: a black frame, grooved on both sides for accessories
    x, y = AX - 0.25, 68.25
    look = np.diag([-1.0, 1.0, -1.0])
    opening = barrel2d(17.7, 12.2, 0.25, 0.2, 0.7)
    front, rear = barrel2d(23.4, 15.4, 1.0, 0.7, 2.0), barrel2d(25.3, 17.0, 1.1, 0.7, 2.4)
    neck = front.buffer(-0.02).intersection(sg.box(-10.4, -20, 10.4, 20))
    for shape, z0, thick, edge in ((rear, 0, 1.95, 0.35), (neck, 1.9, 1.7, 0.03), (front, 3.35, 2.5, 0.4)):
        m.mesh(place(slab(shape.difference(opening), thick, edge=edge, steps=3), at=(x, y, BACK - z0), matrix=look), "plastic")
    m.mesh(place(well(17.9, 12.4, 5.4), at=(x, y, BACK - 5.6), matrix=look), "void")
    m.mesh(place(flat(slot2d(15.4, 10.6, 0.6), print=False), at=(x, y, BACK - 0.9), matrix=look), "eye")
    for text, at, gap in (("ASAHI", -28.75, 0.32), ("OPT.", -36.67, 0.25), ("CO.", -42.37, 0.28)):
        words(m, text, "inkmaker", at=(at, 63.88, BACK), facing="-z", height=1.45, stroke=0.25, width=1.0, spacing=gap)


# -- Underneath --------------------------------------------------------------


def underneath(m):
    # Tripod socket with its bush, screws
    m.turn([(3.95, 0), (3.95, 0.12), (3.6, 0.2), (3.15, 0.05), (3.0, -0.6), (3.0, -5.0), (0, -5.0)], "bright", at=(6.9, 0, 0.1), axis="-y", bevel=0.05)
    m.mesh(label(disc2d(4.12), (6.9, 0, 0.1), "-y", lift=0.02), "black", shade="point")
    flush_screw(m, (0.6, 0, 0.3), "-y", 1.25, turn=8)
    flush_screw(m, (-67.6, 0, -0.2), "-y", 1.45, turn=0)
    flush_screw(m, (67.6, 0, 0.1), "-y", 1.45, turn=45)

    # Battery cover
    x, z = 22.0, 0.1
    m.mesh(label(disc2d(8.4), (x, 0, z), "-y", lift=0.02), "black", shade="point")
    m.turn([(8.22, 0), (8.22, 0.14), (0, 0.14)], "sheet", at=(x, 0, z), axis="-y", bevel=0.05)

    def on(mesh, zone):
        m.mesh(place(mesh, at=(x, -0.14, z), axis="-y"), zone, shade="point", seen="hero")

    on(ring_text(engraved("BATTERY", 1.95, 0.24, width=1.12, spacing=0.36), 5.6, at_angle=53), "ink")
    on(ring_text(engraved("OPEN", 1.95, 0.24, width=1.12, spacing=0.36), 5.6, at_angle=-124), "ink")
    arrow = brush([(-0.95, 0), (0.95, 0)], 0.22, smooth=False).union(brush([(-0.15, 0.55), (-0.95, 0), (-0.15, -0.55)], 0.22, smooth=False))
    on(ring_text(arrow, 5.6, at_angle=-79), "ink")
    on(ring_text(sg.box(-0.9, -0.1, 0.9, 0.1), 5.6, at_angle=-172), "ink")
    lean = -36.0
    slot = shapely.affinity.rotate(slot2d(9.6, 1.5, 0.7), lean, origin=(0, 0))
    on(flat(slot), "dialsilver")
    on(place(flat(shapely.affinity.rotate(slot2d(8.6, 0.75, 0.35), lean, origin=(0, 0))), at=(0, 0, 0.03)), "black")
    for side in (-1, 1):
        t = math.radians(lean) + (math.pi if side < 0 else 0)
        spot = np.array([3.9 * math.cos(t), 3.9 * math.sin(t)]) + np.array([-math.sin(t), math.cos(t)]) * 1.05 * side * -1
        on(flat(sg.Point(*spot).buffer(0.42, 8)), "ink")

    # Rewind button in its dish
    x, z = -36.4, -6.8
    m.turn([(4.4, 0.02), (3.9, 0.06), (3.3, -0.2), (3.1, -1.4), (0, -1.4)], "sheet", at=(x, 0, z), axis="-y", bevel=0.1)
    m.turn([(2.6, -1.4), (2.6, -0.15), (2.3, 0.05), (0, 0.05)], "sheet", at=(x, 0, z), axis="-y", bevel=0.12)
    m.mesh(label(disc2d(0.3, segments=8), (x + 0.7, -0.06, z - 1.2), "-y"), "inkred", shade="point")
    # Serial number, stamped without paint
    words(m, "7214608", "inkmodel", at=(-31.0, 0, 8.8), facing="-y", height=1.7, stroke=0.13, width=1.05, spacing=0.75)


# -- Lens ------------------------------------------------------------------


def arc_word(text, start, end, radius, height, stroke, z, spacing=0.34):
    """An engraved word that fills the arc from start to end, tops outward."""
    want = abs(math.radians(start - end)) * radius
    low, high = 0.4, 3.0
    for _ in range(24):
        width = (low + high) / 2
        x0, _, x1, _ = engraved(text, height, stroke, width=width, spacing=spacing).bounds
        low, high = (width, high) if x1 - x0 < want else (low, width)
    shape = engraved(text, height, stroke, width=width, spacing=spacing, steps=8)
    shape = shapely.affinity.translate(shape, -(shape.bounds[0] + shape.bounds[2]) / 2, 0)
    return ring_text(shape, radius, z, at_angle=(start + end) / 2)


def lens(m):
    f = FLANGE

    def turn(profile, zone="barrel", **options):
        m.turn([(r, z + f) for r, z in profile], zone, at=(AX, AY, 0), **options)

    def on(mesh, zone="inkbarrel"):
        m.mesh(place(mesh, at=(AX, AY, f)), zone, shade="point")

    # Aperture ring: smooth cone at the camera, then flutes that make way for the figures
    turn([(29.3, 0.1), (29.3, 0.9), (29.9, 1.5), (30.9, 2.9), (31.25, 4.4), (31.25, 5.4)], bevel=0.3)
    turn([(31.25, 5.35), (31.45, 5.5), (31.45, 10.4), (30.6, 10.6), (29.0, 10.6)], teeth=(72, 0.55, 5.3, 12, "flat"))
    patch = around(slot2d(math.radians(64.5) * 31.4, 5.0, 0.4), 31.5, 8.0, at_angle=90 - 25.0)
    on(patch, "barrel")
    for angle, text in ((0.4, "2"), (-5.0, "2.8"), (-12.2, "4"), (-19.4, "5.6"), (-26.5, "8"), (-33.6, "11"), (-40.7, "16"), (-48.3, "22")):
        on(around(engraved(text, 2.45, 0.34, width=0.88, spacing=0.2), 31.53, 8.35, at_angle=90 + angle))

    # Fixed ring with the scale for depth of field and the window over the distances
    turn([(30.0, 10.6), (29.7, 10.7), (29.7, 11.6), (30.0, 11.9), (30.0, 14.6), (28.8, 14.6)], bevel=0.12)
    turn([(29.15, 14.4), (29.15, 18.8)], bevel=0)
    cover = [(90 + 27.2, 90 + 38.0), (90 + 38.3, 360 + 90 - 38.3), (90 - 38.0, 90 - 27.2)]
    for a0, a1 in cover:
        on(arc_wall(29.0, 30.0, 14.5, 18.6, a0, a1), "barrel")
    for k, d in enumerate((3.95, 5.6, 7.85, 11.2, 15.5, 22.0)):
        for side in (-1, 1):
            red = k == 1 and side < 0
            on(around(sg.box(-0.12, -0.65, 0.12, 0.65), 30.0, 13.95, at_angle=90 + side * d), "inkred" if red else "inkbarrel")
    for d, text in ((2.8, "4"), (9.1, "8"), (18.1, "16"), (24.9, "22")):
        for side in (-1, 1):
            on(around(engraved(text, 1.75, 0.2, width=0.9, spacing=0.2), 30.0, 12.35, at_angle=90 + side * d))
    on(around(sg.Polygon([(0, 1.5), (0.52, 0), (0, -1.5), (-0.52, 0)]), 30.0, 12.85), "inkred")
    for d, text, zone, z in ((-0.6, "∞", "inkblue", 17.0), (3.9, "15", "inkyellow", 16.4), (8.4, "25", "inkblue", 17.45), (13.4, "5", "inkyellow", 16.4), (19.1, "12", "inkblue", 17.45), (23.4, "3", "inkyellow", 16.4)):
        on(around(engraved(text, 2.6 if text == "∞" else 1.9, 0.27, width=0.86, spacing=0.2), 29.15, z, at_angle=90 + d), zone)
    on(around(engraved("ft", 1.75, 0.22), 30.0, 17.1, at_angle=90 - 34.8))
    on(around(engraved("m", 1.9, 0.26, width=0.9), 30.0, 15.9, at_angle=90 - 30.2), "inkyellow")
    bead(m, f)

    # Focusing ring: rubber with three rows of studs, then a smooth sloping lip
    turn([(28.9, 18.5), (28.9, 18.75), (29.6, 18.95), (29.6, 27.0)], "grip")
    studs(m, f)
    turn([(29.6, 26.6), (29.75, 26.9), (29.5, 27.3), (27.35, 27.85), (27.05, 27.8)], bevel=0.12)
    turn([(27.1, 27.6), (27.0, 28.05), (26.45, 28.25), (26.2, 28.0), (26.2, 27.0)], "rim", bevel=0.08, shade="point")
    # Front ring that carries the filter thread
    thread = []
    for i in range(5):
        thread += [(24.75, 30.15 - i * 0.42), (24.35, 29.94 - i * 0.42)]
    turn([(26.3, 27.0), (25.65, 27.1), (25.65, 30.6), (25.3, 31.0), (24.95, 31.0), (24.7, 30.5), *thread, (24.2, 28.0), (24.2, 27.5), (22.85, 27.5)], bevel=0.05)
    turn([(22.75, 27.4), (22.75, 27.75), (22.6, 27.85), (18.95, 27.85), (18.75, 27.6)], "nameplate", bevel=0.05, marks=0.1)
    funnel, r, z = [(18.75, 27.6), (18.35, 27.25), (18.35, 26.6)], 18.2, 26.5
    for _ in range(9):
        funnel += [(r, z), (r - 0.12, z - 0.42)]
        r, z = r - 0.36, z - 0.52
    turn([*funnel, (14.9, 21.6)], "inner", bevel=0, marks=0.5, segments=112)
    m.lens(Glass(at=(AX, AY, f + 21.4), radius=15.0, bulge=2.0, depth=17, iris=11.0, blades=6, coats=("#a8704c", "#8a5f58", "#a98468"), strength=1.0))

    # Name ring
    face, h, s, r = 27.85, 2.0, 0.3, 20.75
    for text, a, b in (("ASAHI", 144, 113), ("OPTICAL", 108, 66), ("CO.", 61, 46), ("PENTAX", -20.2, -65.8), ("-", -67.0, -70.6), ("M", -73.0, -81.0)):
        on(arc_word(text, a, b, r, h, s, face), "inkmakerlens")
    # The mark smc has letters of its own: square, and an m with round arches
    mark = [
        [(2.75, 1.72), (2.55, 1.95), (0.55, 1.95), (0.1, 1.75), (0.1, 1.2), (0.45, 1.0), (2.4, 1.0), (2.78, 0.8), (2.78, 0.25), (2.35, 0.04), (0.35, 0.04), (0.08, 0.3)],
        [(3.7, 0.0), (3.7, 1.95)], [(3.7, 1.55), (4.05, 1.92), (4.75, 1.92), (5.05, 1.6), (5.05, 0.0)], [(5.05, 1.55), (5.4, 1.92), (6.1, 1.92), (6.4, 1.6), (6.4, 0.0)],
        [(9.75, 1.72), (9.5, 1.95), (7.7, 1.95), (7.3, 1.6), (7.3, 0.4), (7.7, 0.04), (9.5, 0.04), (9.78, 0.28)],
    ]
    shape = shapely.ops.unary_union([brush(l, 0.36, smooth=False) for l in mark])
    shape = shapely.affinity.translate(shapely.affinity.scale(shape, 0.88, 1.0, origin=(0, 0)), -4.33, -1.0)
    on(ring_text(shape, r, face, at_angle=-2.2), "inkmakerlens")
    for text, a, b in (("1:2", -86, -102), ("50mm", -108, -137)):
        on(arc_word(text, a, b, r, h, s, face, spacing=0.3))
    on(arc_word("4361872", 191, 152, r, h, s, face, spacing=0.3), "inkmodellens")


def arc_wall(r0, r1, z0, z1, a0, a1):
    """A piece of a ring, from angle a0 to a1, that faces outward, forward and to both ends."""
    a = np.radians(np.linspace(a0, a1, max(int(abs(a1 - a0) / 3), 2) + 1))
    c, s = np.cos(a), np.sin(a)
    e = 0.12
    rows = [(r1, z0, 1, 0), (r1, z1 - e, 1, 0), (r1 - e, z1, 0, 1), (r0, z1, 0, 1)]
    v, n, f = [], [], []
    for (ra, za, _, _), (rb, zb, _, _) in zip(rows, rows[1:]):
        base = sum(len(p) for p in v)
        dr, dz = rb - ra, zb - za
        k = math.hypot(dr, dz)
        nr, nz = dz / k, -dr / k
        for r, z in ((ra, za), (rb, zb)):
            v.append(np.column_stack([r * c, r * s, np.full_like(a, z)]))
            n.append(np.column_stack([nr * c, nr * s, np.full_like(a, nz)]))
        i = np.arange(len(a) - 1)
        f += [np.column_stack([base + i, base + i + 1, base + i + 1 + len(a)]), np.column_stack([base + i, base + i + 1 + len(a), base + i + len(a)])]
    for t, side in ((a[0], 1), (a[-1], -1)):
        base = sum(len(p) for p in v)
        ct, st = math.cos(t), math.sin(t)
        v.append(np.array([[r0 * ct, r0 * st, z0], [r1 * ct, r1 * st, z0], [r1 * ct, r1 * st, z1], [r0 * ct, r0 * st, z1]]))
        n.append(np.tile([st * side, -ct * side, 0], (4, 1)))
        f.append(np.array([[0, 1, 2], [0, 2, 3]]) + base)
    v, n, f = np.concatenate(v), np.concatenate(n), np.concatenate(f)
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    wrong = np.einsum("ij,ij->i", face, n[f].mean(1)) < 0
    f[wrong] = f[wrong][:, [0, 2, 1]]
    return v, n, f


def studs(m, f):
    """Rubber blocks with sloping sides, 48 around and three deep."""
    if not m.hero:
        return
    count, out = 48, []
    w0, h0, w1, h1, high = 1.72, 1.17, 1.12, 0.52, 1.05
    base = np.array([(-w0, -h0, 0), (w0, -h0, 0), (w0, h0, 0), (-w0, h0, 0)])
    top = np.array([(-w1, -h1, high), (w1, -h1, high), (w1, h1, high), (-w1, h1, high)])
    quads = [np.array([base[k], base[(k + 1) % 4], top[(k + 1) % 4], top[k]]) for k in range(4)] + [top]
    v = np.concatenate(quads)
    n = np.concatenate([np.tile(np.cross(q[1] - q[0], q[3] - q[0]) / np.linalg.norm(np.cross(q[1] - q[0], q[3] - q[0])), (4, 1)) for q in quads])
    t = np.arange(20).reshape(-1, 4)
    faces = np.concatenate([t[:, [0, 1, 2]], t[:, [0, 2, 3]]])
    for i in range(count):
        a = 2 * math.pi * (i + 0.5) / count
        side, outward = np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])
        for z in (20.6, 23.17, 25.74):
            out.append(place((v, n, faces), at=outward * 29.5 + np.array([0, 0, z]), matrix=np.column_stack([side, [0, 0, 1.0], outward])))
    m.mesh(place(merge(out), at=(AX, AY, f)), "grip", shade="point")


def bead(m, f):
    """The raised mark that is felt when a lens is changed in the dark."""
    a = math.radians(90 + 44.7)
    outward = np.array([math.cos(a), math.sin(a), 0])
    side = np.array([-math.sin(a), math.cos(a), 0])
    dome = lathe([(2.2 * math.cos(t), 1.15 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 7)], segments=36, bevel=0, smooth=180)
    m.mesh(place(dome, at=np.array([AX, AY, f + 13.2]) + outward * 29.75, matrix=np.column_stack([side, [0, 0, 1.0], outward])), "bead", shade="point")
