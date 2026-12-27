"""
Parts that many cameras share. Functions that take a model add to it, the others return
a shape or a mesh. Everything is in millimetres, in the directions described in kit.py.
"""

from kit import *  # noqa: F403
from kit import _outward
from scipy.spatial import ConvexHull

# --------------------------------------------------------------------------
# Solids
# --------------------------------------------------------------------------


def edges_at(part, y, tol=0.02):
    """Edges that lie flat at one height."""
    return [e for e in part.edges() if abs(e.bounding_box().min.Y - y) < tol and abs(e.bounding_box().max.Y - y) < tol]


def edges_in(part, x=(None, None), y=(None, None), z=(None, None), tol=0.02):
    """Edges that lie completely inside a box. None leaves a side open."""
    out = []
    for e in part.edges():
        b = e.bounding_box()
        spans = ((b.min.X, b.max.X, x), (b.min.Y, b.max.Y, y), (b.min.Z, b.max.Z, z))
        if all((a is None or low >= a - tol) and (c is None or high <= c + tol) for low, high, (a, c) in spans):
            out.append(e)
    return out


def soft(part, edges, radius):
    """Rounds as many of the edges as will take it, never fails."""
    edges = list(edges)
    if not edges:
        return part
    for r in (radius, radius * 0.7, radius * 0.45):
        try:
            return fillet(edges, r)
        except Exception:
            continue
    for e in edges:
        try:
            part = fillet([x for x in part.edges() if (x.center() - e.center()).length < 1e-3], radius * 0.45)
        except Exception:
            pass
    return part


def plan(shape, y0, y1):
    """Extrudes a flat outline, drawn in (x, z) as seen from above, from height y0 to y1."""
    # A sketch on this plane has its second axis pointing to -z
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(solid2d(shapely.affinity.scale(shape, 1, -1, origin=(0, 0)), seen), amount=y1 - y0, dir=(0, 1, 0))


def face_on(shape, z0, z1):
    """Extrudes a flat outline, drawn in (x, y) as seen from the front, from depth z0 to z1."""
    return extrude(solid2d(shape, Plane(origin=(0, 0, z0))), amount=z1 - z0, dir=(0, 0, 1))


def block(x0, x1, y0, y1, z0, z1):
    """A box given by its limits."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def body(width, depth, y0, y1, corner, z=0.0):
    """A body with upright rounded ends: a rounded rectangle seen from above."""
    seen = Plane(origin=(0, y0, z), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(seen * RectangleRounded(width, depth, min(corner, depth / 2 - 0.02, width / 2 - 0.02)), amount=y1 - y0)


def hull(points):
    """The convex solid around some points: prisms, hoods, wedges. Its edges take fillets."""
    p = np.asarray(points, float)
    h = ConvexHull(p)
    faces = {}
    for row, corners in zip(h.equations, h.simplices):
        faces.setdefault(tuple(np.round(row, 4)), set()).update(corners)
    out = []
    for plane, corners in faces.items():
        n = np.array(plane[:3])
        q = p[list(corners)]
        mid = q.mean(0)
        u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
        u /= np.linalg.norm(u)
        w = np.cross(n, u)
        order = np.argsort(np.arctan2((q - mid) @ w, (q - mid) @ u))
        out.append(Face(Wire(Polyline(*[tuple(c) for c in q[order]], close=True).edges())))
    return Solid(Shell(out))


# --------------------------------------------------------------------------
# Fittings
# --------------------------------------------------------------------------


def lug_eye(m, at, side, zone="bright", *, radius=3.95, hole=1.55, thick=5.8, post=2.7, reach=2.9):
    """Strap lug like Leica's: a round eye seen from the front, on a short post. side is -1 or 1."""
    x, y, z = at
    t = thick / 2
    profile = [(hole, -t * 0.76), (hole + 0.55, -t), (radius * 0.76, -t * 0.95), (radius * 0.95, -t * 0.55), (radius, 0), (radius * 0.95, t * 0.55), (radius * 0.76, t * 0.95), (hole + 0.55, t), (hole, t * 0.76), (hole, -t * 0.76)]
    m.turn(profile, zone, at=at, bevel=0.5, marks=0.1, segments=40)
    m.turn([(post, 0), (post, reach * 0.76), (post * 0.85, reach * 1.1)], zone, at=(x - side * reach, y, z), axis="x" if side > 0 else "-x", bevel=0.2)


def lug_ring(m, at, side, zone="bright", *, plate=3.6, ring=4.6, wire=0.62, drop=1.6):
    """Strap lug of most Japanese cameras: a stud on the end of the body with a split ring hanging from it."""
    x, y, z = at
    m.turn([(plate, 0), (plate, 0.7), (plate * 0.62, 1.1), (plate * 0.62, 2.2), (plate * 0.85, 2.5), (plate * 0.85, 3.3), (0, 3.6)], zone, at=at, axis="x" if side > 0 else "-x", bevel=0.2)
    if not m.hero:
        return
    for shift in (-0.36, 0.36):
        m.mesh(place(torus(ring, wire), at=(x + side * 1.75 + shift * side, y - ring + drop, z), axis="x"), zone, shade="point")


def torus(radius, wire, segments=56, sides=10):
    """A ring of round wire around +Z."""
    a = np.linspace(0, 2 * math.pi, sides + 1)
    return lathe([(radius + wire * math.cos(t), wire * math.sin(t)) for t in a], segments=segments, bevel=0, smooth=180)


def hot_shoe(m, at, zone="chrome", *, width=21.4, depth=18.0, opening=18.6, contact=True, rail=1.9, screws=True, dark="black", bright="bright"):
    """
    Accessory shoe. at is the middle of its floor. Flashes slide in from the back (-Z).
    A cold shoe has contact=False.
    """
    x, y, z = at
    m.add(block(x - width / 2, x + width / 2, y - 1.0, y, z - depth / 2, z + depth / 2), zone)
    for side in (-1, 1):
        outer, inner = side * width / 2, side * opening / 2
        lip = side * (opening / 2 - 2.9)
        wall = block(x + min(outer, inner), x + max(outer, inner), y, y + 2.1 + rail * 0.6, z - depth / 2, z + depth / 2)
        roof = block(x + min(outer, lip), x + max(outer, lip), y + 2.1, y + 2.1 + rail * 0.6, z - depth / 2, z + depth / 2)
        one = wall + roof
        m.add(soft(one, edges_at(one, y + 2.1 + rail * 0.6), 0.3), zone)
        if m.hero:
            m.mesh(place(slab(slot2d(1.9, depth * 0.62, 0.4), 0.8, edge=0.3), at=(x + side * (opening / 2 - 1.7), y, z), axis="y"), bright)
        if screws:
            for k in (-1, 1):
                m.mesh(place(screw(1.25, height=0.18, cross=True, turn=30 * k * side), at=(x + side * 4.6, y, z + k * depth * 0.32), axis="y"), bright, shade="point")
    m.add(block(x - opening / 2, x + opening / 2, y, y + 1.6, z + depth / 2 - 1.0, z + depth / 2), zone)
    if contact:
        m.mesh(place(slab(disc2d(3.6), 0.25, edge=0.08), at=(x, y, z), axis="y"), dark, shade="point")
        m.turn([(1.5, 0), (1.5, 0.35), (0, 0.45)], bright, at=(x, y + 0.2, z), axis="y", bevel=0.1)


def tripod_socket(m, x, z, zone="bright", *, y=0.0, radius=5.6):
    """The threaded socket in the base plate, seen from below."""
    m.turn([(radius, 0), (radius, 0.25), (radius - 0.3, 0.4), (3.3, 0.4), (3.0, 0.1), (3.0, -4.5), (0, -4.5)], zone, at=(x, y, z), axis="-y", bevel=0.08)


def rewind_crank(m, at, zone="chrome", *, radius=10.5, height=5.2, neck=3.0, turn=0.0, arm="bright", knob="bright", teeth=(72, 0.3), well="black", recess=0.72):
    """
    Folding rewind crank seen on most SLRs. at is where its shaft meets the top plate. turn
    is where the arm points, seen from above: 0 toward +X, 90 toward the back.
    """
    x, y, z = at
    m.turn([(radius * 0.55, 0), (radius * 0.55, neck)], well, at=at, axis="y", bevel=0)
    grip = (*teeth, neck + 0.6, neck + height - 0.7, "flat") if teeth else None
    m.turn([(radius * 0.5, neck), (radius, neck), (radius, neck + height), (radius * recess + 0.6, neck + height)], zone, at=at, axis="y", bevel=0.25, teeth=grip)
    top = neck + height
    m.turn([(radius * recess + 0.62, top), (radius * recess, top - 0.5), (radius * recess, top - 1.3), (0, top - 1.3)], zone, at=at, axis="y", bevel=0.08)
    a = math.radians(turn)
    along = np.array([math.cos(a), math.sin(a)])
    end = along * radius * 0.72
    up = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])
    bar = lever2d(tuple(-along * radius * 0.42), 2.1, tuple(end), 2.5)
    m.mesh(place(slab(bar, 1.1, edge=0.25), at=(x, y + top - 0.9, z), matrix=up), arm)
    spot = (x + end[0], y + top + 0.2, z - end[1])
    m.turn([(2.5, 0), (2.5, 0.6), (2.0, 0.9), (2.0, 1.6), (2.7, 2.2), (2.7, 4.3), (2.3, 4.8), (0, 4.9)], knob, at=spot, axis="y", bevel=0.2)
    m.mesh(place(screw(1.3, height=0.3, turn=turn + 25), at=(x, y + top + 0.18, z), axis="y"), arm, shade="point")


def ribs(m, at, radius, z0, z1, arcs, pitch, zone, *, axis="z", height=0.34, width=0.56, round_end=0.12):
    """Straight raised ribs around part of a barrel. arcs are (from, to) in degrees, 90 is the top."""
    if not m.hero:
        return
    out = []
    for a0, a1 in arcs:
        count = max(int(round(math.radians(a1 - a0) * radius / pitch)), 1)
        rib = slab(slot2d(pitch * width, z1 - z0, round_end, segments=2), height, edge=min(0.1, height * 0.4), steps=1)
        for i in range(count):
            a = math.radians(a0 + (a1 - a0) * (i + 0.5) / count)
            side, outward, up = np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0]), np.array([0, 0, 1.0])
            out.append(place(rib, at=np.array([0, 0, (z0 + z1) / 2]) + outward * (radius - 0.06), matrix=np.column_stack([side, up, outward])))
    m.mesh(place(merge(out), at=at, axis=axis), zone, shade="point")


def figures(m, at, radius, z, items, height, zone, *, axis="z", stroke=None, slope=0.0, flip=False, **style):
    """
    Engraved figures around a barrel, as on focus and aperture rings. items are (angle, text),
    90 is the top and 0 the side toward +X. They read from the front of the camera with their
    feet toward the body, or the other way up with flip.
    """
    for angle, text in items:
        shape = engraved(str(text), height, stroke, **style)
        if flip:
            shape = shapely.affinity.rotate(shape, 180, origin=(0, 0))
        m.mesh(place(around(shape, radius, z, slope=slope, at_angle=angle), at=at, axis=axis), zone, shade="point")


def dashes(m, at, radius, z, angles, length, zone, *, axis="z", width=0.22, slope=0.0):
    """Short engraved lines along a barrel at the given angles."""
    for angle in angles:
        m.mesh(place(around(sg.box(-width / 2, -length / 2, width / 2, length / 2), radius, z, slope=slope, at_angle=angle), at=at, axis=axis), zone, shade="point")


# --------------------------------------------------------------------------
# Windows
# --------------------------------------------------------------------------


def finder(m, x, y, z, width, height, *, depth=12.0, dark="window", eye=None, ring="mask"):
    """
    What is seen through a clear window in the front: a dark box, with the glass of the finder at
    its end when eye gives its radius. x, y is the middle of the opening and z its depth. Cut the
    body open behind it first.
    """
    m.mesh(place(well(width, height, depth), at=(x, y, z)), dark)
    if eye:
        m.mesh(place(flat(disc2d(eye)), at=(x, y, z - depth + 0.6)), "eye")
        m.mesh(place(lathe([(eye + 0.5, 0), (eye + 0.5, 0.8), (eye, 0.8), (eye, 0)], segments=48), at=(x, y, z - depth + 0.4)), ring)


def pane(m, shape, z, zone="window"):
    """A flat window whose inside is not modelled: dark, with the reflection of its glass."""
    m.mesh(place(flat(shape), at=(0, 0, z)), zone)


def bubbles(shape, pitch=1.15, height=0.34, segments=10, rings=3):
    """
    The honeycomb of small lenses over a selenium light cell, filling a flat shape. Give the
    result a zone made of "cell". It faces +Z.
    """
    x0, y0, x1, y1 = shape.bounds
    inside = shapely.prepared.prep(shape.buffer(-pitch * 0.4))
    r = pitch * 0.56
    dome = lathe([(r * math.cos(t), height * math.sin(t)) for t in np.linspace(0, math.pi / 2, rings + 1)], segments=segments, bevel=0, smooth=180)
    out = [flat(shape)]
    step = pitch * math.sqrt(3) / 2
    for j in range(int((y1 - y0) / step) + 2):
        for i in range(int((x1 - x0) / pitch) + 2):
            cx, cy = x0 + (i + 0.5 * (j % 2)) * pitch, y0 + j * step
            if inside.contains(sg.Point(cx, cy)):
                out.append((dome[0] + [cx, cy, 0], dome[1], dome[2]))
    return merge(out)


def grooves(width, height, pitch=1.0, depth=0.3, upright=True):
    """The ridged plastic in front of a flash tube or a meter, facing +Z with its middle at the origin."""
    span, long = (width, height) if upright else (height, width)
    count = max(int(round(span / pitch)), 2)
    x = np.linspace(-span / 2, span / 2, count * 2 + 1)
    z = np.where(np.arange(len(x)) % 2 == 1, depth, 0.0)
    v, n, f = [], [], []
    for i in range(len(x) - 1):
        q = np.array([[x[i], -long / 2, z[i]], [x[i + 1], -long / 2, z[i + 1]], [x[i + 1], long / 2, z[i + 1]], [x[i], long / 2, z[i]]])
        normal = np.array([-(z[i + 1] - z[i]), 0, x[i + 1] - x[i]])
        v.append(q), n.append(np.tile(normal / np.linalg.norm(normal), (4, 1))), f.append(np.array([[0, 1, 2], [0, 2, 3]]) + 4 * i)
    out = _outward(np.concatenate(v), np.concatenate(n), np.concatenate(f))
    return out if upright else place(out, turn=90)


def rubbed(points, normals, width, seed, *, bare=0.9, corners=(), swell=1.6, lift=0.028, step=0.1):
    """
    The metal that shows along an edge which has lost its paint: a line as thin as a hair with ragged
    sides. It thins out where the paint has held, spreads at the corners and glints unevenly. normals
    say where the edge looks, bare how much of its length shows, corners at which of the points it
    spreads and swell how far.
    """
    p, n = np.asarray(points, float), np.asarray(normals, float)
    n = np.broadcast_to(n, p.shape)
    dice = np.random.default_rng(seed)
    along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    long = along[-1]
    s = np.arange(0, long, step) + dice.uniform(0, 0.6 * step, int(math.ceil(long / step)))
    s = np.unique(np.concatenate([s, along]))
    s = s[np.concatenate([[True], np.diff(s) > 0.02])]

    def wave(size):
        """Ups and downs along the edge, from -1 to 1, about as long as size."""
        knots = dice.uniform(-1, 1, int(long / size) + 3)
        return np.interp(s / size + dice.uniform(0, 1), np.arange(len(knots)), knots)

    spread = lambda values: np.column_stack([np.interp(s, along, values[:, k]) for k in range(3)])
    p, n = spread(p), spread(n)
    gone = 0.55 * wave(2.7) + 0.35 * wave(0.9) + 0.2 * wave(0.3)
    gone -= np.quantile(gone, 1 - min(bare, 1)) if bare < 1 else gone.min()
    near = sum((np.exp(-(((s - along[k]) / 0.22) ** 2)) for k in corners), np.zeros(len(s)))
    full = np.clip(gone / 0.3, 0, 1) ** 0.7 + near * (gone > -0.12)
    way = np.gradient(p, s, axis=0)
    side = np.cross(n, way)
    side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-9)
    sides = [width / 2 * (np.minimum(full, 1) * (0.75 + 0.5 * wave(0.16)) + (swell - 1) * near * (gone > -0.12) * (1 + 0.4 * wave(0.2))) for _ in range(2)]
    v = np.concatenate([p - side * sides[0][:, None], p + side * sides[1][:, None]]) + np.tile(n, (2, 1)) * lift
    glint = n + side * (0.28 * wave(0.5))[:, None]
    out = np.tile(glint / np.linalg.norm(glint, axis=1, keepdims=True), (2, 1))
    k = np.arange(len(s) - 1)
    k = k[np.maximum(full[:-1], full[1:]) > 0]
    f = np.concatenate([np.stack([k, k + 1, k + len(s)], 1), np.stack([k + 1, k + len(s) + 1, k + len(s)], 1)])
    return _outward(v, out, f)
