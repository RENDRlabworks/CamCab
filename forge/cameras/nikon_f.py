"""
Nikon F (1959), black paint with the plain pointed finder and worn edges, with the
Nikkor-S Auto 50 mm f/1.4.

Measured from a straight front photo and from studio photos of two black bodies seen from
every side. The serial number is made up. The lens is the one in nikkor_50_14.py.
"""

from cameras.nikkor_50_14 import LENS_ZONES, nikkor, ribbon, slit
from kit import *
from parts import *

ZONES = LENS_ZONES | {
    "paint": "enamel-worn~0.98#28282a",
    "front": "enamel-deep~0.75#0a0c0a",
    "bottom": "enamel-worn",
    "door": "enamel-deep",
    "knob": "enamel-worn~0.84#403f3f",
    "dial": "matte-black",
    "skin": "leatherette@1.1*1.05~0.90#0d1113",
    "silver": "aluminium#b9bdbf",
    "levertop": "plastic-grey#c4c6cb",
    "bright": "chrome-bright",
    "turned": "chrome-turned#d3d6d8",
    "eye": "window-blue#0c1840",
    "ivory": "enamel-white#e6dfcb",
    "ink": "ink-white#e9e2cf",
    "inkmaker": "ink-white#efe9d8",
    "inkmakertop": "ink-white#e9e2cf",
    "inkmodel": "ink-white#e9e2cf",
    "dialink": "ink-white",
    "inkred": "ink-red#d8323a",
    "inkgreen": "ink-green#3d9a57",
    "inkdim": "ink-grey#a9a69c",
    "inkdeep": "ink-red#8f2530",
}

FACTORY = "black"
ROLES = {
    "metal": ["paint", "front", "bottom", "door"],
    "base": ["front", "bottom"],
    "ink": ["ink", "inkmaker", "inkmakertop", "inkmodel"],
    "skin": ["skin"],
}

# Height of the seam under the top plate, and of its deck
SEAM, DECK = 62.35, 71.85
# Middle of the lens, the front of its housing and the plane the lens rests on
AX, AY, FACE, FLANGE = 12.35, 33.75, 28.1, 35.6

UP = np.array([[1.0, 0, 0], [0, 0, 1], [0, 1, 0]])
"""Lays an outline drawn as (x, z) flat, with its thickness going up."""
UNDER = np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]])
"""The same with its thickness going down, for the base."""
LIFT = 0.07
"""How far print lies above its ground, so that it never flickers."""


def build(m):
    shell(m)
    housing(m)
    prism(m)
    name_plate(m)
    hub(m)
    wind_lever(m)
    release(m)
    speed_dial(m)
    rewind(m)
    lettering_on_top(m)
    front_controls(m)
    ends(m)
    back(m)
    nikkor(m, (AX, AY, FLANGE))
    if m.hero:
        underneath(m)
        wear(m)
    mend(m)


def mend(m):
    """Gives the few points that lost their direction where roundings meet the direction of their faces."""
    for part in m.parts:
        lost = ~(np.linalg.norm(part.n, axis=1) > 1e-6)
        if lost.any():
            face = np.cross(part.v[part.f[:, 1]] - part.v[part.f[:, 0]], part.v[part.f[:, 2]] - part.v[part.f[:, 0]])
            total = np.zeros_like(part.v)
            for k in range(3):
                np.add.at(total, part.f[:, k], face)
            size = np.linalg.norm(total, axis=1, keepdims=True)
            part.n[lost] = np.where(size > 1e-9, total / np.maximum(size, 1e-9), [0.0, 1.0, 0.0])[lost]


def fine(m, part, edges, radius):
    """Small roundings that cannot be seen from across the room are left out on the rack."""
    return soft(part, edges, radius) if m.hero else part


def eased(m, part, edges, size=0.12):
    """
    Takes the sharpness off edges along a seam. Small flat faces catch the light and keep their
    paint, where a rounding this small would show a dotted line of brass.
    """
    if not m.hero:
        return part
    try:
        return chamfer(edges, size)
    except Exception:
        return part


def closed(shape, thick, **options):
    """A slab that can be seen from behind as well."""
    v, n, f = flat(shape, print=False)
    return merge([slab(shape, thick, **options), (v, -n, f[:, ::-1])])


def worn_rim(m, corners, zone, x, z):
    """
    A turned part with an upright axis whose paint wears along its edges only. corners are (r, y, how
    far this corner is rounded), listed as for kit.lathe. Each rounding is one facet.
    """
    p = np.array([c[:2] for c in corners], float)
    along = np.diff(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    face = np.column_stack([along[:, 1], -along[:, 0]])
    start, pieces = p[0], []
    for i, way in enumerate(along):
        last = i == len(along) - 1
        cut = 0 if last else corners[i + 1][2] * math.tan(math.acos(np.clip(face[i] @ face[i + 1], -1, 1)) / 2)
        stop = p[i + 1] - way * cut
        pieces.append((start, face[i], stop, face[i]))
        start = stop
        if cut:
            start = p[i + 1] + along[i + 1] * cut
            pieces.append((stop, face[i], start, face[i + 1]))
    # So many steps around that the slopes between the edges count as flat
    q = np.linspace(0, 2 * math.pi, (100 if m.hero else 24) + 1)
    spin = lambda r, y: np.column_stack([r * np.cos(q), np.full(len(q), y), r * np.sin(q)])
    v, n, f = [], [], []
    for i, (a, na, b, nb) in enumerate(pieces):
        v += [spin(*a) + [x, 0, z], spin(*b) + [x, 0, z]]
        n += [spin(*na), spin(*nb)]
        low = 2 * i * len(q) + np.arange(len(q) - 1)
        high = low + len(q)
        f += [np.stack([low, high, low + 1], 1), np.stack([low + 1, high, high + 1], 1)]
    m.mesh((np.vstack(v), np.vstack(n), np.vstack(f)), zone)


def cut_edges(part, edges, size, high=None):
    """
    Cuts straight edges off flat. With high, the edges lie around the underside and the cut goes that far
    up the walls. Returns the solid and its new facets, each as (x, y, z, distance) of its plane.
    """
    planes = lambda solid: np.array([[*face.normal_at(), face.normal_at().dot(face.center())] for face in solid.faces() if face.geom_type == GeomType.PLANE])
    was = planes(part)
    for s in (size, size * 0.7, size * 0.45):
        try:
            cut = chamfer(edges, s, high, reference=part.faces().sort_by(Axis.Y)[0]) if high else chamfer(edges, s)
        except Exception:
            continue
        return cut, np.array([p for p in planes(cut) if not np.isclose(was, p, atol=1e-3).all(1).any()])
    return part, np.empty((0, 4))


def worn_paint(m, part, zone, facets, brass, worn=None):
    """
    Adds a painted solid whose worn edges were cut off flat. Light turns over each facet as over a
    rounding. brass says how wide the bare metal is there, in mm: a number, or a function of the place
    and of the direction the facet looks. Where the paint of the zone never wears, worn names another
    one for the facets with brass.
    """
    m.add(part, zone)
    mesh = m.parts[-1]
    corners = mesh.v[mesh.f]
    own = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    size = np.linalg.norm(own, axis=1)
    height = size / np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).max(1)
    own /= np.maximum(size, 1e-12)[:, None]
    far = np.einsum("ij,ij->i", own, corners[:, 0])
    which = np.full(len(own), -1)
    for i, p in enumerate(facets):
        which[(own @ p[:3] > 0.99999) & (np.abs(far - p[3]) < 0.01)] = i
    main = np.unique(mesh.f[which < 0])

    def beside(place, face):
        """Where the faces next to a facet look at a place."""
        n = mesh.n[main][np.linalg.norm(mesh.v[main] - place, axis=1) < 2e-3]
        return n[(n @ face > 0.2) & (n @ face < 0.999)]

    keep, v, n, f = np.ones(len(own), bool), [mesh.v], [mesh.n], [mesh.f]
    for i, p in enumerate(facets):
        mine = np.flatnonzero(which == i)
        loop = outline_of(corners[mine[height[mine] > 0.02]])
        if loop is not None:
            strip, bare_ = worn_strip(loop, p[:3], beside, brass if callable(brass) else lambda at, facing: brass, m.hero, worn is not None)
            if strip:
                keep[mine] = False
                if worn and bare_:
                    m.mesh(strip, worn, shade="point")
                    continue
                f.append(strip[2] + sum(map(len, v)))
                v.append(strip[0]), n.append(strip[1])
                continue
        # Corners where facets meet
        for k in np.unique(mesh.f[mine]):
            near = beside(mesh.v[k], p[:3])
            if len(near):
                mesh.n[k] = near.mean(0) / np.linalg.norm(near.mean(0))
    f[0] = mesh.f[keep]
    mesh.v, mesh.n, mesh.f = np.concatenate(v), np.concatenate(n), np.concatenate(f)


def outline_of(pair):
    """The four corners of two triangles in order, long side first, or None if they make no such face."""
    if len(pair) != 2:
        return None
    apart = lambda p, tri: np.linalg.norm(tri - p, axis=1).min() > 2e-3
    first, second = (np.array([apart(p, other) for p in tri]) for tri, other in (pair, pair[::-1]))
    if first.sum() != 1 or second.sum() != 1:
        return None
    k = int(np.argmax(first))
    a, b, d = (pair[0][(k + i) % 3] for i in range(3))
    c = pair[1][np.argmax(second)]
    if np.linalg.norm(a - b) < np.linalg.norm(b - c):
        a, b, c, d = b, c, d, a
    return a, b, c, d


def worn_strip(loop, face, beside, brass, detailed, sound):
    """
    A facet along an edge, in short pieces, and whether any of it is bare. The baker looks where the
    light turns from one side to the other, and the paint is gone over about 0.45 of that. So each piece
    turns quickly across the brass and slowly beside it. sound says that the paint beside it never wears.
    """
    a0, a1, b1, b0 = loop
    sides = []
    for q0, q1 in ((a0, a1), (b0, b1)):
        both = [n for n in beside(q0, face) if (beside(q1, face) @ n > 0.9999).any()]
        if not both:
            return None, False
        sides.append(both[0])
    reach = np.linalg.norm(a1 - a0)
    wide = np.linalg.norm(np.cross(a1 - a0, b0 - a0)) / reach
    d = [0.0, 0.7, 2.0, 4.0] + list(np.arange(9.0, reach / 2, 6.0)) if detailed else [0.0]
    s = np.array(sorted({x for q in d if q == 0 or q < reach / 2 - 0.4 for x in (q, reach - q)} | ({reach / 2} if reach > 3 else set()))) / reach
    spots = [(a0 + (a1 - a0) * q, b0 + (b1 - b0) * q) for q in s]
    share = [min(brass((p + q) / 2, face) / 0.45 / wide, 0.96) for p, q in spots]

    def turned(side, slope):
        side = side - (side @ face) * face
        out = face + slope * side / np.linalg.norm(side)
        return out / np.linalg.norm(out)

    one, two = sides
    v, n, f = [], [], []
    if sound and max(share) < 0.05:
        spots, share = [spots[0], spots[-1]], [0, 0]
    for (p0, q0), (p1, q1), g0, g1 in zip(spots, spots[1:], share, share[1:]):
        at = lambda p, q, g: [p, p + (q - p) * (0.5 - g / 2), p + (q - p) * (0.5 + g / 2), q]
        if sound and max(g0, g1) < 0.05:
            low, high, looks = [p0, q0], [p1, q1], [one, two]
        elif max(g0, g1) < 0.05:
            # Painted: the light turns from one side only
            low, high, looks = [p0, (p0 + q0) / 2, q0], [p1, (p1 + q1) / 2, q1], [one, turned(one, 0.63), face]
        else:
            low, high, looks = at(p0, q0, max(g0, 0.04)), at(p1, q1, max(g1, 0.04)), [one, turned(one, 0.63), turned(two, 0.63), two]
        k, w = sum(map(len, v)), len(low)
        v.append(np.array(low + high)), n.append(np.array(looks * 2))
        f += [tri for i in range(w - 1) for tri in ((k + i, k + i + 1, k + w + i), (k + i + 1, k + w + i + 1, k + w + i))]
    v, n, f = np.concatenate(v), np.concatenate(n), np.array(f)
    if np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ face < 0:
        f = f[:, ::-1]
    return (v, n, f), max(share) >= 0.05


def along(line, x, z):
    """The value beside the nearest place on a line of (x, z, value)."""
    p, best = np.array(line, float), (9e9, 0.0)
    for a, b in zip(p, p[1:]):
        way = b[:2] - a[:2]
        s = np.clip((np.array([x, z]) - a[:2]) @ way / (way @ way), 0, 1)
        best = min(best, (np.linalg.norm(a[:2] + s * way - [x, z]), a[2] + s * (b[2] - a[2])))
    return best[1]


def crisp_teeth(m, before, low, high):
    """The sides of teeth between two heights get a direction of their own, so that paint does not wear off along every one."""
    for part in m.parts[before:] if m.hero else []:
        corners = part.v[part.f]
        own = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        size = np.linalg.norm(own, axis=1)
        inside = (corners[..., 1] > low).all(1) & (corners[..., 1] < high).all(1) & (size > 1e-9)
        f = part.f.copy()
        f[inside] = np.arange(3 * inside.sum()).reshape(-1, 3) + len(part.v)
        part.f = f
        part.v = np.concatenate([part.v, corners[inside].reshape(-1, 3)])
        part.n = np.concatenate([part.n, np.repeat(own[inside] / size[inside, None], 3, axis=0)])


# -- Body ------------------------------------------------------------------

# Corners of one half of the body from above: (x, z) of the front, the end and the back
HALF = [(66.0, 14.9), (74.2, 7.0), (74.2, -9.0), (65.9, -17.6)]
# Direction the slanted faces look: at the front and at the back
FRONT_BEVEL = np.array([0.694, 0.0, 0.72])
BACK_BEVEL = np.array([0.72, 0.0, -0.694])


def uprights(part, low=-1.0):
    """The upright edges of a solid that reach above a height."""
    return [e for e in part.edges() if e.bounding_box().size.Y > 0.99 * e.length and e.bounding_box().max.Y > low]


def octagon(grow, y0, y1, *, radius=0.9):
    """The body from above: a long box with its four corners cut off. grow makes it larger all round."""
    shape = sg.Polygon(HALF + [(-x, z) for x, z in reversed(HALF)]).buffer(grow, join_style="mitre")
    seen = Plane(origin=(0, y0, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    drawn = Polygon(*[(x, -z) for x, z in list(shape.exterior.coords)[:-1]], align=None)
    return extrude(seen * (fillet(drawn.vertices(), radius) if radius else drawn), amount=y1 - y0, dir=(0, 1, 0))


def rounded_end(near, far, y0, y1, r):
    """A flat outline that ends in two round corners at x = far."""
    shape = Polygon((near, y0), (far, y0), (far, y1), (near, y1), align=None)
    return fillet([v for v in shape.vertices() if abs(v.X - far) < 0.01], r)


def on_bevel(side, corner, normal, reach, y0, y1, r):
    """
    A block standing on a slanted face, for cutting: it starts before the corner at (x, z), runs
    reach along the face and has round ends there. normal is that of the right side.
    """
    n = normal * [side, 1, 1]
    along = np.array([n[2], 0, -n[0]]) * np.sign(normal[2]) * side
    facing = np.cross(along, [0, 1.0, 0])
    x, z = corner
    at = np.array([side * x, 0, z]) - facing
    plane = Plane(origin=tuple(at), x_dir=tuple(along), z_dir=tuple(facing))
    return extrude(plane * rounded_end(-9, reach, y0, y1, r), amount=2)


def front_covering(gap):
    """The room for the covering on the front: along the front and round both slanted corners."""
    y0, y1 = 9.0 + gap, 56.6 - gap
    room = block(-66.1, 66.1, y0, y1, 13.9, 16)
    for side in (-1, 1):
        room += on_bevel(side, HALF[0], FRONT_BEVEL, 10.1 - gap, y0, y1, 1.5)
    # Open around the housing and around the two buttons beside it
    room -= extrude(Plane(origin=(0, 0, 10)) * trapezoid(0.25 + gap), amount=10)
    for x, y, r in ((-20.6, 49.4, 5.1), (47.2, 33.6, 6.3)):
        room -= Pos(x, y, 15) * Cylinder(r + gap, 10)
    return room


def back_covering(gap):
    """The room for the covering on the back: it runs round the slanted corners onto the ends."""
    # More of a gap at the top, below the rail
    y0, y1 = 9.0 + gap, 50.6 - 3 * gap
    room = block(-66.2, 66.2, y0, y1, -19, -16.6)
    for side in (-1, 1):
        room += on_bevel(side, HALF[3], BACK_BEVEL, 40, y0, y1, 0.01) & block(-74.6, 74.6, 0, 60, -40, -8.2)
        room += on_end(side, -10.5, -4.6 - gap, y0, y1, 2.2)
    return room


def on_end(side, z0, z1, y0, y1, r):
    """A block that cuts 1 mm into an end of the body, with round corners toward the front."""
    plane = Plane(origin=(side * 74.2 - 1, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
    return extrude(plane * rounded_end(z0, z1, y0, y1, r), amount=-2)


# How wide the brass shows round the deck, as (x, z, mm), read off the photos. There is none beside the housing and behind the finder
DECK_BRASS = [
    (58, 14.9, 0), (-28, 14.9, 0), (-36, 14.9, 0.2), (-46, 14.9, 0.42), (-61, 14.9, 0.5), (-66, 14.9, 0.64), (-70, 11.1, 0.5), (-74.2, 7, 0.45), (-74.2, 4, 0.3), (-74.2, -6, 0.3), (-74.2, -9, 0.5), (-70, -13.4, 0.45),
    (-65.9, -17.6, 0.6), (-63, -17.6, 0.25), (-57, -17.6, 0), (22, -17.6, 0), (31, -17.6, 0.2), (46, -17.6, 0.36), (58, -17.6, 0.45), (65.9, -17.6, 0.64), (70, -13.4, 0.5), (74.2, -9, 0.5), (74.2, -6, 0.3), (74.2, 4, 0.25),
    (74.2, 7, 0.25), (70, 11.1, 0.14), (66, 14.9, 0.25), (64, 14.9, 0.06), (61, 14.9, 0), (58, 14.9, 0),
]
# The same down the upright corners: mm below the deck and how wide
CORNER_BRASS = {(-66, 14.9): [(0, 0.7), (9.5, 0.7)], (-65.9, -17.6): [(0, 0.65), (2, 0.35), (5, 0)], (65.9, -17.6): [(0, 0.7), (2, 0.55), (9.5, 0.4)], (66, 14.9): [(0, 0.3), (2, 0)]}


def worn_top(at, facing):
    """How wide the brass is on an edge of the top plate."""
    x, y, z = at
    if abs(facing[1]) > 0.1:
        return along(DECK_BRASS, x, z)
    if abs(x - AX) < 40:
        return 0
    corner = min(HALF + [(-a, b) for a, b in HALF], key=lambda c: math.dist(c, (x, z)))
    return np.interp(DECK - y, *zip(*CORNER_BRASS.get(corner, [(0, 0.3), (2.5, 0)])))


def worn_band(at, facing):
    """Below the seam the paint is gone at the very top of the corners only, and in places down the front edge of the ends."""
    return np.interp(SEAM - at[1], (0, 1.2, 1.9), (0.45, 0.3, 0)) if abs(at[0]) < 70 or at[2] < 0 else 0.2


def shell(m):
    # Base plate
    base, corners = cut_edges(sharp := octagon(0, 0, 5.82, radius=0), uprights(sharp), 0.75)
    # Its lower edge leans in over 2 mm, where the brass shows, and is rounded below that
    base, below = cut_edges(base, edges_at(base, 0), 0.35, 2.0)
    base, _ = cut_edges(base, edges_at(base, 0), 0.4)
    base = eased(m, base, edges_at(base, 5.82))
    if m.hero:
        # Hollows for the film dial, the socket and the key
        for x, z, r, deep in ((*FILM, 7.62, 1.2), (*SOCKET, 5.5, 5), (57.9, KEY_Z, 8.6, 3)):
            base -= Pos(x, deep / 2 - 1, z) * Rot(90, 0, 0) * Cylinder(r, deep + 2)
        base -= Pos(SOCKET[0], 0, SOCKET[1]) * Rot(90, 0, 0) * Cylinder(7.0, 0.7)
        base -= plan(key_pocket(), -1, 3)
    worn_paint(m, base, "bottom", [*corners, *below], lambda at, facing: 0.9 if facing[1] < -0.05 else 0.5)

    # Body: the front with its covering, and the band that runs all the way round under the top plate
    whole = octagon(-0.12, 5.9, SEAM - 0.1, radius=0) & block(-90, 90, 0, 90, 0.45, 40)
    whole += octagon(-0.12, 55.0, SEAM - 0.1, radius=0)
    whole, corners = cut_edges(whole, [e for e in uprights(whole) if abs(e.center().Z - 0.45) > 0.1], 0.6)
    whole = eased(m, whole, edges_at(whole, 55.0) + edges_at(whole, 5.9))
    worn_paint(m, whole - front_covering(0), "paint", corners, worn_band)
    m.add(front_covering(0.28) & octagon(-0.2, 5, 60, radius=2.2), "skin")

    # Top plate, with a step at the back under the eyepiece. It is cut in two behind the finder,
    # because the paint is gone toward its ends only
    top, corners = cut_edges(sharp := octagon(0, SEAM, DECK, radius=0), uprights(sharp), 0.75)
    top += top_wings()
    top, hollow = cut_edges(top, [e for e in uprights(top) if abs(e.center().Z - 14.9) < 0.05 and abs(e.center().X - AX) < 40], 0.5)
    top, around = cut_edges(top, [e for e in edges_at(top, DECK) if e.center().Z < 21.7], 1.0)
    top -= block(1.9, 24.1, 60, 65.45, -20, -15)
    top = eased(m, top, edges_at(top, SEAM), 0.2)
    for x0, x1 in ((-90, AX), (AX, 90)):
        worn_paint(m, top & block(x0, x1, 60, 80, -40, 40), "paint", [*corners, *hollow, *around], worn_top)
    m.add(block(1.98, 24.02, 60, 65.35, -17.48, -12), "paint")
    # Dark behind the seams, just below the coverings
    m.add(octagon(-0.32, 5.0, 66.0, radius=2.2), "void")


def top_wings():
    """The top plate runs forward over the housing and lies flush with its leaning walls."""
    return extrude(Plane(origin=(0, 0, 5)) * trapezoid(low=SEAM), amount=16.8)


# -- Lens housing and mount --------------------------------------------------


# Height from which the walls of the housing lean in toward the finder
BEND = 45.0


def housing_sides(y):
    """Left and right wall of the housing at a height."""
    half = 29.7 - max(y - BEND, 0) * 0.0785
    return AX - half, AX + half


def trapezoid(grow=0.0, low=3.9, high=DECK, lower=0.0, upper=0.0):
    """The housing from the front. lower and upper round its corners."""
    heights = [low - grow, *([BEND] if low < BEND < high else []), high + grow]
    left, right = ([(housing_sides(y)[k] + s * grow, y) for y in heights] for k, s in ((0, -1), (1, 1)))
    shape = Polygon(*right, *left[::-1], align=None)
    for y, r in ((low, lower), (high, upper)):
        if r:
            shape = fillet([v for v in shape.vertices() if abs(v.Y - y) < 1 + grow], r)
    return shape


def worn_housing(at, facing):
    """Brass along the lower edge of the housing and at its lower corners only."""
    if at[1] > 14:
        return 0
    low = min(math.dist(at[:2], (x, 3.9)) for x in housing_sides(3.9))
    if facing[1] < -0.3:
        return 0.24 + 0.2 * math.exp(-low / 3)
    return 0.4 * math.exp(-low / 1.5)


def housing(m):
    # The rear half belongs to the body, with the sleeves of the two buttons
    rear = trapezoid(-0.05, high=SEAM - 0.05, lower=0.9)
    for x, y, r in ((-21.2, 49.85, 4.3), (47.2, 33.6, 5.95)):
        rear += Pos(x, y) * Circle(r)
    walls = [v for v in rear.vertices() if 20 < v.Y < 44 and abs(v.X - housing_sides(v.Y)[1]) < 0.1]
    rear = extrude(Plane(origin=(0, 0, 12)) * fillet(walls, 1.8), amount=9.75)
    rear = fine(m, rear, [e for e in rear.edges() if e.bounding_box().min.Z > 21.7 and e.center().X > 42.3], 0.3)
    m.add(rear, "front")
    # The sleeve of the upper button stands out further
    m.turn([(4.29, 12), (4.29, 22.85), (3.3, 22.85), (3.3, 22.0)], "front", at=(-21.2, 49.85, 0), bevel=0.25)
    m.add(extrude(Plane(origin=(0, 0, 20)) * trapezoid(-0.5), amount=3), "void")

    front = extrude(Plane(origin=(0, 0, 21.95)) * trapezoid(), amount=FACE - 21.95)
    front, corners = cut_edges(front, [e for e in front.edges() if e.bounding_box().size.Z > 6 and abs(e.center().Y - BEND) > 1], 0.65)
    front, around = cut_edges(front, [e for e in front.edges() if e.bounding_box().min.Z > FACE - 0.01], 0.6)
    front = eased(m, front, [e for e in front.edges() if e.bounding_box().max.Z < 21.96])
    worn_paint(m, front, "front", [*corners, *around], worn_housing, "paint")
    for x, y, z, turn, axis in ((housing_sides(10)[0], 10.1, 24.6, 70, "-x"), (housing_sides(10)[1], 10.4, 24.1, -20, "x")):
        m.mesh(place(screw(1.15, height=0.2, turn=turn), at=(x, y, z), axis=axis), "bright", shade="point")
        m.mesh(place(slit(1.15, 0.2, turn), at=(x, y, z), axis=axis), "inkdark", shade="point")
    m.mesh(label(disc2d(1.2), (39.1, 50.1, FACE), lift=LIFT), "ink", shade="point")

    # Steel ring of the mount, which shows beside the lens
    m.turn([(28.1, FACE - 0.2), (28.1, FLANGE - 0.1), (28.0, FLANGE), (26.0, FLANGE)], "steel", at=(AX, AY, 0), bevel=0.12, marks=0.8)


# -- Finder ------------------------------------------------------------------


# The faces of the finder as planes, ax + by + cz = d with x from its middle. The first three are for the right side
ROOF, WALL, WALL_BEHIND = (0.5640, 0.8208, -0.0909, 79.29), (1, 0.08, 0.0195, 32.87), (1, 0.08, -0.1130, 30.73)
FACET, SLOPE, BAND, REAR, FLOOR = (0, 0.6677, 0.7444, 78.50), (0, 0.9357, -0.3528, 86.13), (0, -0.037, 1, 25.788), (0, 0, 1, -16.3), (0, 1, 0, 70.6)


def pyramid():
    """The pointed finder: a front facet, two roof slopes and a third one that falls to the eyepiece."""

    def meet(*planes):
        p = np.array(planes, float)
        return np.linalg.solve(p[:, :3], p[:, 3])

    half = [(ROOF, FACET, BAND), (ROOF, WALL, BAND), (ROOF, WALL, WALL_BEHIND), (ROOF, WALL_BEHIND, REAR), (ROOF, SLOPE, REAR), (FLOOR, WALL, BAND), (FLOOR, WALL, WALL_BEHIND), (FLOOR, WALL_BEHIND, REAR)]
    corners = [meet(ROOF, (-ROOF[0], *ROOF[1:]), FACET)] + [meet(*planes) * [s, 1, 1] for planes in half for s in (-1, 1)]
    return hull([p + [AX, 0, 0] for p in corners])


def finder_panel(shrink=0.0):
    """Where the covering lies on the finder, as an upright block."""
    half = [(24.25, 26.75), (24.35, 16.0), (21.0, -13.95)]
    outline_ = sg.Polygon([(AX, 15.65)] + [(AX + x, z) for x, z in half] + [(AX - x, z) for x, z in reversed(half)]).buffer(-shrink, join_style="mitre")
    shape = Polygon(*[(x, -z) for x, z in list(outline_.exterior.coords)[:-1]], align=None)
    seen = Plane(origin=(0, 72, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    return extrude(seen * fillet(shape.vertices(), 1.4), amount=40, dir=(0, 1, 0))


def prism(m):
    plain = pyramid()
    # Its edges are rounded, but not the shallow fold in the middle of each wall
    ridges = [e for e in plain.edges() if e.bounding_box().max.Y > 78 and (e.bounding_box().min.Y > 71 or abs(e.center().Z - 16) > 5)]
    across = lambda e: e.length > 30 and e.center().Z > 27 and e.center().Y > 80
    body, worn = cut_edges(plain, [e for e in ridges if not across(e)], 0.55)
    body, crease = cut_edges(body, [e for e in body.edges() if across(e) and e.bounding_box().size.Y < 1], 0.35)
    frame = body & block(-60, 60, 60, plain.bounding_box().max.Y - 0.42, -60, 60)
    worn_paint(m, frame - (finder_panel() - Pos(0, -0.6, 0) * plain), "paint", [*worn, *crease], worn_finder)
    m.add(finder_panel(0.28) & Pos(0, -0.12, 0) * soft(plain, ridges, 0.8 if m.hero else 0.35), "skin")
    if m.hero:
        _, up, out, far = FACET
        slope = np.array([[1.0, 0, 0], [0, out, up], [0, -up, out]])
        # Middle of the letter on the front facet
        at = np.array([AX, 85.5, (far - up * 85.5) / out]) + slope[:, 2] * LIFT
        m.mesh(place(flat(letter_f()), at=at, matrix=slope), "inkmodel", shade="point")


def worn_finder(at, facing):
    """How wide the brass is on an edge of the finder: most of all at the front corner beside the release."""
    x, y, z = at - [AX, 0, 0]
    if z < 14:
        # The back, and the sides, which are still black
        return 0.22 if facing[2] < -0.3 else 0
    low = math.dist((abs(x), y, z), (31, 85, 28))
    if facing[1] < 0.2:
        return (0.5 if x < 0 else 0.25) * math.exp(-low / 5)
    if abs(facing[0]) < 0.1:
        return 0.1 + (0.4 * math.exp(-low / 2.5) if x < 0 else 0.05)
    if abs(facing[2]) < 0.3:
        return 0.4 * math.exp(-low / 1.2)
    return 0.22 + 0.24 * math.exp(-low / 9) if x < 0 else 0.22


def letter_f():
    """The outlined F on the finder, traced from the front photo: across from the middle, up along the slope."""
    path = [(130, 47), (432, 54), (442, 62), (439, 190), (425, 202), (410, 195), (398, 150), (380, 118), (355, 100), (325, 92), (264, 89), (262, 175), (270, 181), (300, 179), (316, 165), (323, 132), (338, 119), (352, 130), (351, 240), (338, 252), (325, 242), (317, 217), (300, 207), (262, 206), (260, 284), (272, 292), (302, 294), (309, 306), (304, 319), (292, 322), (130, 331), (118, 320), (117, 303), (130, 293), (162, 289), (173, 280), (174, 92), (166, 78), (130, 73), (121, 61)]
    points = [(6 + x / 45 - AX, 10 - y / 45) for x, y in path]
    return sg.LineString(points + points[:1]).buffer(0.2, 4)


# The name in round ended strokes, traced from the front photo: x and y on the plate
def name_strokes():
    """Centre lines of the five letters on the name plate."""
    bow = lambda cx, cy, r, a, b, n=20: [(cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))) for t in np.linspace(a, b, n)]
    return [
        [(-1.27, 69.8), (-1.27, 74.7), (3.62, 69.8), (3.62, 74.7)],
        [(7.0, 69.9), (7.0, 73.2)],
        [(10.42, 69.85), (10.42, 74.75)],
        [(13.5, 73.46), (10.65, 71.1)],
        [(11.5, 71.7), (13.8, 69.9)],
        bow(18.0, 71.77, 1.87, 0, 360, 40),
        [(22.69, 73.4), (22.69, 69.9)],
        [(22.69, 71.95), *bow(24.37, 71.95, 1.675, 180, 0), (26.04, 69.9)],
    ]


def pen_stroke(points, half, turns=20):
    """A round ended stroke as a mesh of even pieces, which stays clean where large letters would be cut into thin slivers."""
    p = np.array(points, float)
    v, f = [], []

    def put(corners, faces):
        n = sum(len(part) for part in v)
        v.append(corners)
        f.extend(np.array(faces) + n)

    def dot(at):
        q = 2 * math.pi * np.arange(turns) / turns
        put(np.vstack([at, at + half * np.column_stack([np.cos(q), np.sin(q)])]), [(0, 1 + i, 1 + (i + 1) % turns) for i in range(turns)])

    along = np.diff(p, axis=0)
    along /= np.linalg.norm(along, axis=1, keepdims=True)
    if len(p) == 1:
        dot(p[0])
    sharp = [0] + [i for i in range(1, len(along)) if along[i - 1] @ along[i] < 0.9] + [len(along)]
    closed_ = len(p) > 3 and np.linalg.norm(p[0] - p[-1]) < 0.01
    for i, j in zip(sharp, sharp[1:] if len(p) > 1 else []):
        run, ways = p[i : j + 1], along[i:j]
        # Straight runs in a few steps, bends with one joint per point
        if len(run) == 2:
            steps = np.linspace(0, 1, max(int(np.linalg.norm(run[1] - run[0]) / (2.2 * half)), 1) + 1)[:, None]
            run, ways = run[0] + (run[1] - run[0]) * steps, np.repeat(ways, len(steps) - 1, axis=0)
        before = np.vstack([ways[-1] if closed_ else ways[0], ways])
        after = np.vstack([ways, ways[0] if closed_ else ways[-1]])
        mean = before + after
        mean /= np.linalg.norm(mean, axis=1, keepdims=True)
        side = half * np.column_stack([-mean[:, 1], mean[:, 0]]) / np.einsum("ij,ij->i", mean, after)[:, None]
        n = len(run)
        put(np.vstack([run + side, run - side]), [q for k in range(n - 1) for q in ((k, n + k, k + 1), (k + 1, n + k, n + k + 1))])
    for i in [] if closed_ or len(p) == 1 else sharp:
        dot(p[i])
    v = np.concatenate(v)
    return np.column_stack([v, np.zeros(len(v))]), np.tile([0.0, 0, 1], (len(v), 1)), np.array(f)


def name_plate(m):
    """A sheet of metal that leans back a little, on a block that is set in at both ends."""
    lean = math.atan2(0.4, 12.4)
    tall = 12.4 / math.cos(lean)
    sheet = Plane(origin=(0, 66.0, 31.3), x_dir=(1, 0, 0), z_dir=(0, math.sin(lean), math.cos(lean)))
    shape = Polygon((-14.6, 0), (39.1, 0), (38.4, tall), (-14.2, tall), align=None)
    shape = chamfer([v for v in shape.vertices() if v.Y < 1], 0.25)
    shape = chamfer([v for v in shape.vertices() if v.Y > tall - 1e-3], 0.4)
    plate = extrude(sheet * shape, amount=-1.25)
    plate, worn = cut_edges(plate, [e for e in plate.edges() if (e.center() - sheet.origin).dot(sheet.z_dir) > -0.01], 0.42)
    # Brass down the left side and along the top, a little of it on the other two
    worn_paint(m, plate, "paint", worn, lambda at, facing: 0.27 if facing[0] < -0.3 else 0.12 if facing[0] > 0.3 else 0.24 if facing[1] > 0.2 else 0.14)
    m.add(block(-13.7, 38.2, 66.4, 78.0, 25, 30.2), "paint")
    tilt = np.array([[1.0, 0, 0], [0, math.cos(lean), math.sin(lean)], [0, -math.sin(lean), math.cos(lean)]])
    face = lambda y: 31.3 - (y - 66.0) * math.tan(lean)
    word = merge([pen_stroke(s, 0.65) for s in name_strokes()] + [pen_stroke([(7.0, 74.8)], 0.69)])
    m.mesh(place(word, at=(0, 72.0 - 72.0 * math.cos(lean), face(72.0) + 72.0 * math.sin(lean) + LIFT), matrix=tilt), "inkmaker", shade="point")
    for x, turn in ((-10.45, 60), (35.1, 25)):
        m.mesh(place(screw(1.5, height=0.15, turn=turn), at=(x, 69.4, face(69.4)), matrix=tilt), "bright", shade="point")
        m.mesh(place(slit(1.5, 0.15, turn), at=(x, 69.4, face(69.4)), matrix=tilt), "inkdark", shade="point")


# -- Top ---------------------------------------------------------------------


def seen_from_above(m, shape, x, y, z, zone, turn=0.0):
    m.mesh(label(shape, (x, y, z), "y", turn=turn, lift=LIFT), zone, shade="point")


def sector(r0, r1, a0, a1, step=6.0):
    """Part of a ring. Angles as in kit.label for a face that looks up: 0 toward -x, 90 toward the front."""
    t = np.radians(np.linspace(a0, a1, max(int(abs(a1 - a0) / step), 2) + 1))
    return sg.Polygon([(r1 * math.cos(q), r1 * math.sin(q)) for q in t] + [(r0 * math.cos(q), r0 * math.sin(q)) for q in t[::-1]])


def around_axis(x, z, r, degrees):
    """A place on a dial, seen from above: 0 toward -x, 90 toward the front."""
    t = math.radians(degrees)
    return x - r * math.cos(t), z + r * math.sin(t)


# Outlines on a dial that looks up are drawn with x to the left of the camera
OVER = np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]])


def hub(m):
    """The counter: a grooved hub on the axis of the lever, with two windows in its top."""
    x, z, top = -59.0, -1.6, 82.0

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(12.5, DECK - 0.1), (12.5, DECK + 0.15), (11.9, DECK + 0.2), (11.8, DECK + 0.6), (10.2, DECK + 0.65)], "black", bevel=0.05)
    grooved, y = [(10.3, 71.2), (10.3, 74.8)], 75.35
    while y < 78.6 and m.hero:
        grooved += [(10.4, y), (10.4, y + 0.5), (10.05, y + 0.56), (10.05, y + 0.76)]
        y += 0.82
    turn([*grooved, (10.4, 78.95), (10.4, 79.1), (10.0, 79.15), (10.0, 79.4)], "black", bevel=0, segments=112 if m.hero else None)
    worn_rim(m, [(10.0, 79.32, 0), (10.4, 79.32, 0.22), (9.45, top, 0.6), (7.5, top, 0), (7.5, 81.0, 0)], "knob", x, z)
    # The figures lie deeper than the grooved plate around them
    floor = 81.2
    turn([(7.55, floor), (0, floor)], "dial", bevel=0, marks=0.2)
    turn([(3.4, floor), (3.4, top - 0.12), (3.3, top), (0, top)], "black", bevel=0.05, marks=0.4)
    if m.hero:
        rings = []
        for i in range(6):
            r = 3.66 + i * 0.648
            for a0, a1 in ((138, 241), (-66, 42)):
                rings.append(slab(sector(r, r + 0.42, a0, a1, 7), 0.75, edge=0.06, steps=1))
        m.mesh(place(merge(rings), at=(x, top - 0.79, z), matrix=OVER), "black", shade="point")

    def mark(shape, r, a, zone, turn=0.0):
        px, pz = around_axis(x, z, r, a)
        seen_from_above(m, shape, px, floor, pz, zone, turn)

    # A new film stands three dots before the 0
    for a in (43, 50.8, 58.5):
        mark(disc2d(0.17), 7.0, a, "dialink")
    for a in (67, 107):
        mark(sg.box(-0.45, -0.17, 0.45, 0.17), 6.95, a, "inkred", a)
    mark(sg.box(-0.75, -0.1, 0.75, 0.1), 6.6, 122, "dialink", 122)
    mark(engraved("0", 1.55, 0.24, width=0.95), 5.1, 66, "dialink", -24)
    mark(engraved("5", 1.55, 0.24, width=0.95), 5.1, 109, "dialink", 19)
    mark(engraved("36", 1.72, 0.3, spacing=0.06, width=0.95), 5.1, 268, "ink")
    px, pz = around_axis(x, z, 6.75, 246)
    m.turn([(0.62, 0), (0.62, 1.15), (0.5, 1.3), (0, 1.33)], "ivory", at=(px, floor, pz), axis="y", bevel=0.06)
    px, pz = around_axis(x, z, 8.2, 90)
    seen_from_above(m, sg.Polygon([(-0.5, 0.62), (0.5, 0.62), (0.18, -0.62), (-0.18, -0.62)]), px, top, pz, "ivory")
    if m.hero:
        out = np.array([0.485, 0.0, 0.875])
        face = np.column_stack([np.cross([0, 1.0, 0], out), [0, 1.0, 0], out])
        m.mesh(place(screw(0.75, height=0.1, turn=60), at=np.array([x, 77.2, z]) + out * 10.4, matrix=face), "black", shade="point")


def wind_lever(m):
    """The silver lever: a flat piece with a ring round the hub, and a raised lip on its tip, which bends down a little."""
    x, z = -59.0, -1.6
    ring = sg.Point(x, z).buffer(12.2, 64)
    # Its back edge runs on along the tip, so that no line shows where the two meet
    arm = sg.Polygon([(-33.8, -14.6), (-38.0, -13.6), (-43.0, -12.0), (-47.2, -9.0), (-50, -4), (-60, -8), (-66.5, -11.4), (-63.2, -13.5), (-59.0, -15.6), (-55.5, -16.9), (-48.2, -19.6), (-43.0, -21.15), (-38.9, -22.04), (-36.9, -22.29), (-34.0, -22.34), (-31.0, -22.09), (-28.2, -21.64), (-28.2, -17.0)])
    # The tip, traced from above: round at its end, with a curved step where it meets the arm
    outline_ = [(-23.0, -19.2), (-23.2, -18.3), (-24.2, -17.3), (-26.0, -16.4), (-28.2, -15.75), (-31.0, -15.5), (-34.1, -15.9), (-34.9, -17.0), (-36.2, -18.8), (-37.6, -20.5), (-38.9, -22.0), (-36.9, -22.25), (-34.0, -22.3), (-31.0, -22.05), (-28.2, -21.6), (-25.8, -20.95), (-23.9, -20.2)]
    tip = sg.Polygon(brush([*outline_, outline_[0]], 0.002).buffer(0.001).exterior).buffer(-0.35, 6).buffer(0.35, 6).simplify(0.015)
    whole = ring.union(arm).buffer(1.2, 10).buffer(-1.2, 10).union(tip).difference(sg.Point(x, z).buffer(10.5, 64))
    drop = lambda px: 0.08 * np.maximum(px + 31, 0)

    def lay(mesh, y, zone="silver"):
        v, n, f = place(mesh, at=(0, y, 0), matrix=UP)
        m.mesh((v - np.column_stack([0 * v[:, 0], drop(v[:, 0]), 0 * v[:, 0]]), n, f), zone)

    whole = whole.simplify(0.02)
    lay(closed(whole, 2.2, edge=0.3, steps=3), 72.7)
    # The hub shuts out the light above the flat of the arm, where the real metal is too matt to turn dark
    lay(flat(whole.buffer(-0.28).difference(tip.buffer(0.05)).buffer(-0.1).buffer(0.1).simplify(0.02), reach=3.0, print=False), 74.92, "levertop")
    lay(closed(tip, 1.5, edge=0.4, steps=3), 74.6)
    if m.hero:
        # Fine ribs on the end, where the thumb pushes
        path = sg.LineString([(-23.6, -20.0), (-23.05, -19.2), (-23.25, -18.3), (-24.2, -17.3), (-26.0, -16.4), (-28.2, -15.75), (-30.5, -15.5)])
        ribs_ = []
        for i in range(18):
            p = path.interpolate(i / 17, normalized=True)
            ribs_.append(place(lathe([(0.23, 0), (0.23, 2.75), (0, 2.88)], segments=6, bevel=0), at=(p.x, 72.8 - drop(p.x), p.y), axis="y"))
        m.mesh(merge(ribs_), "silver", shade="point")


def knob(m):
    """The zone of a knurled rim. On the rack its few wide facets would wear to brass all over."""
    return "knob" if m.hero else "black"


def release(m):
    """The release with its collar, turned to A for normal use or to R to wind the film back."""
    x, z = -39.9, -8.2

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(6.3, DECK - 0.1), (6.3, 72.6), (5.9, 72.8), (5.9, 77.6)], "black", bevel=0.08)
    before = len(m.parts)
    turn([(6.0, 77.4), (6.7, 77.45), (6.7, 79.8), (6.55, 79.95), (6.2, 79.95), (6.0, 79.8), (5.3, 77.3)], knob(m), bevel=0, teeth=(60, 0.26, 77.45, 79.85, "v"))
    crisp_teeth(m, before, 77.4, 79.82)
    for part in m.parts[before:] if m.hero else []:
        # A gap in the rim toward the front
        q = np.degrees(np.arctan2(part.v[:, 0] - x, part.v[:, 2] - z))
        part.v[:, 1] -= np.where((q > 21) & (q < 42) & (part.v[:, 1] > 79.0), 0.68, 0)
    # Steel sleeve with the thread for a cable
    turn([(5.35, 77.2), (5.25, 77.3), (4.35, 77.3), (4.35, 77.6), (4.1, 77.75), (4.35, 77.95), (4.1, 78.15), (4.35, 78.35), (4.1, 78.55), (3.9, 78.65), (3.6, 78.65), (3.4, 78.4), (3.3, 76.0), (2.7, 76.0)], "turned", bevel=0.04, marks=0.7)
    turn([(2.92, 75.5), (2.92, 81.25), (2.7, 81.5), (0, 81.5)], "turned", bevel=0.1, marks=0.6)
    px, pz = around_axis(x, z, 1.6, 215)
    seen_from_above(m, disc2d(0.36), px, 81.5, pz, "inkred")
    px, pz = around_axis(x, z, 6.3, 129)
    seen_from_above(m, disc2d(0.27), px, 79.93, pz, "ink")
    for letter, lx, dx in (("A", -35.8, -34.8), ("R", -45.0, -46.2)):
        seen_from_above(m, engraved(letter, 1.9, 0.4), lx, DECK, 0.5, "ink")
        seen_from_above(m, disc2d(0.45), dx, DECK, -1.4, "ink")


# Shutter speeds with their place on the dial in degrees and their length in mm
SPEEDS = [("1", -7, 0.85), ("2", 20, 1.7), ("4", 47, 1.9), ("8", 74, 1.75), ("15", 100.5, 2.75), ("30", 127.5, 3.25), ("60", 154.5, 3.3), ("125", 181.5, 3.95), ("250", 208.5, 4.35), ("500", 235.5, 4.0), ("1000", 262, 4.65), ("T", -61, 2.0), ("B", -36, 1.9)]


def speed_dial(m):
    x, z = -23.3, -2.95

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(8.9, DECK - 0.1), (8.9, 73.1), (8.7, 73.3)], "black", bevel=0.06)
    turn([(8.55, 73.2), (8.55, 76.6)], "turned", bevel=0.05, marks=1.0)
    turn([(8.6, 76.35), (9.4, 76.45), (9.4, 78.3), (9.05, 78.36), (9.05, 78.44)], "silver", bevel=0, teeth=(84, 0.24, 76.45, 78.32, "v"))
    turn([(9.05, 78.42), (9.4, 78.5), (9.4, 80.2), (9.2, 80.42), (8.45, 80.42), (8.35, 80.3), (8.35, 80.1)], "silver", bevel=0, teeth=(84, 0.24, 78.5, 80.25, "v"))
    top = 80.3
    turn([(9.1, 76.6), (9.1, 80.3)], "silver", bevel=0)
    turn([(9.12, 80.2), (9.05, 80.38), (8.9, 80.44), (8.5, 80.44), (8.42, 80.38), (8.4, 80.25)], "bright", bevel=0)
    turn([(8.42, top), (2.1, top), (2.1, top - 0.7)], "dial", bevel=0, marks=0.35)
    # The end of the shaft lies in a hole in the middle
    turn([(2.12, top - 0.65), (0, top - 0.65)], "turned", bevel=0, marks=0.5)
    px, pz = around_axis(x, z, 0.9, 201)
    seen_from_above(m, disc2d(0.32), px, top - 0.65, pz, "inkdark")
    for text, a, length in SPEEDS:
        zone = "inkred" if text == "60" else "inkgreen" if text in ("125", "250", "500", "1000") else "ink"
        plain = engraved(text, 1.0, 0.001, spacing=0.0)
        glyphs = plain.bounds[2] - plain.bounds[0]
        gaps = len(text) - 1
        # Wider or narrower letters, so that the figure gets its length with strokes of the same width
        wide = max((length - 0.31 * len(text) - 0.1 * gaps) / (1.72 * max(glyphs, 0.2)), 0.6)
        shape = engraved(text, 1.72, 0.31, spacing=0.1 / 1.72, width=wide, align="left")
        shape = smaller_inward(shapely.affinity.translate(shape, -shape.bounds[0], 0))
        px, pz = around_axis(x, z, 8.05, a)
        seen_from_above(m, shape, px, top, pz, zone, a + 180)
    px, pz = around_axis(x, z, 7.9, -80.5)
    m.turn([(0.95, 0), (0.95, 1.55), (0.75, 1.75), (0, 1.8)], "bright", at=(px, top, pz), axis="y", bevel=0.1)
    for a, turned in ((95, 20), (-53, 75)):
        px, pz = around_axis(x, z, 4.0, a)
        m.mesh(place(screw(1.05, height=0.2, turn=turned), at=(px, top - 0.1, pz), axis="y"), "black", shade="point")


def smaller_inward(shape):
    """Long figures on the dial get a little lower toward its middle."""
    return shapely.transform(shape, lambda p: np.column_stack([p[:, 0], p[:, 1] * (1 - 0.035 * p[:, 0])]))


def lettering_on_top(m):
    word = engraved("Nikon", 3.2, 0.35, spacing=0.3, width=1.05)
    x0, _, x1, _ = word.bounds
    word = shapely.affinity.scale(word, 17.5 / (x1 - x0), 1)
    seen_from_above(m, word, -39.15, DECK, 10.3, "inkmakertop")
    # Small window for the flash setting, under glass
    seen_from_above(m, slot2d(5.0, 3.0, 0.55), -23.1, DECK - 0.02, 8.9, "dial")
    m.mesh(place(slab(slot2d(5.3, 3.3, 0.65).difference(slot2d(4.95, 2.95, 0.5)), 0.08, edge=0.03, steps=1), at=(-23.1, DECK, 8.9), axis="y"), "black", shade="point")
    seen_from_above(m, engraved("F", 1.35, 0.26), -22.35, DECK + 0.02, 8.9, "inkdim")
    seen_from_above(m, engraved("X", 1.35, 0.26), -24.05, DECK + 0.02, 8.9, "inkdeep")
    seen_from_above(m, disc2d(0.5), -12.75, DECK, -3.3, "ink")
    seen_from_above(m, engraved("6947215", 1.55, 0.27, spacing=0.22), 43.6, DECK, -15.3, "inkmodel")


def rewind(m):
    """The knob with its crank folded into a slot, on the raised plate that opens the back."""
    x, z = 58.2, -1.4

    def turn(profile, zone, **options):
        m.turn(profile, zone, at=(x, 0, z), axis="y", **options)

    turn([(14.2, DECK - 0.1), (14.2, 71.95), (14.05, 72.1), (0, 72.1)], "black", bevel=0.06, marks=0.2)
    # The plate has two flats, and its sides draw in below them
    plate = Pos(x, 73.72, z) * Rot(90, 0, 0) * Cylinder(13.2, 3.36) & block(48.2, 67.3, 70, 80, -30, 30)
    for edge, foot, far in ((67.3, 66.2, 72), (48.2, 49.3, 44)):
        side = extrude(Plane(origin=(0, 0, -20)) * Polygon((edge, 74.75), (foot, 71.9), (far, 71.9), (far, 74.75), align=None), amount=40)
        plate -= side
    top = edges_at(plate, 75.4)
    if m.hero:
        plate = chamfer(top, 0.45)
    m.add(plate, "black")
    for x0, x1 in ((67.45, 69.7), (46.2, 48.1)):
        rail = sg.box(x0, -5.8, x1, 3.7).buffer(-0.3, 4).buffer(0.3, 4)
        m.mesh(place(slab(rail, 1.6, edge=0.8, steps=5), at=(0, 72.05, 0), matrix=UP), "turned")

    # Knob, open where the crank lies
    crown, floor = 80.2, 77.6
    turn([(7.6, 75.3), (7.6, 76.0), (8.6, 76.1)], "knob", bevel=0)
    low, high = z - 2.72, z + 1.42
    whole = sg.Point(x, z).buffer(9.1, 90)
    if m.hero:
        whole = flutes(whole, x, z, 9.1, 0.26, 84)
    slot = sg.box(x - 10, low, x + 10, high)
    before = len(m.parts)
    for part in whole.difference(slot).geoms:
        m.mesh(place(closed(part, crown - 76.1, edge=0.3, steps=1), at=(0, 76.1, 0), matrix=UP), knob(m))
    crisp_teeth(m, before, 70, crown - 0.29)
    m.mesh(place(closed(whole.intersection(slot), floor - 76.1, edge=0.1), at=(0, 76.1, 0), matrix=UP), "black")
    # The crank with its slanted end, and the stepped knuckle at the other
    mid, half = (low + high) / 2, 1.98
    bar = extrude(Plane(origin=(0, 0, mid - half)) * Polygon((x - 7.2, 78.5), (x + 8.9, 78.5), (x + 8.9, 78.75), (x + 6.3, crown + 0.02), (x - 7.2, crown + 0.02), align=None), amount=2 * half)
    bar &= Pos(x - 5.2, 79, mid) * Rot(90, 0, 0) * Cylinder(half, 6) + block(x - 5.2, x + 12, 70, 90, -20, 20)
    m.add(fine(m, bar, edges_at(bar, crown + 0.02), 0.08), "silver")
    if m.hero:
        for i in range(5):
            r = half + 0.3 + i * 0.4
            rib = sector(r, r + 0.3, 125, 235, 10)
            rib = shapely.affinity.translate(rib, x - 5.2, mid).intersection(sg.box(0, low + 0.08, 99, high - 0.08)).intersection(sg.Point(x, z).buffer(9.0))
            m.mesh(place(slab(rib, 2.35 - 0.5 * i, edge=0.1, steps=1), at=(0, floor, 0), matrix=UP), "silver", shade="point")
        m.mesh(place(lathe([(0.85, 0), (0.85, 0.05), (0, 0.05)], bevel=0), at=(58.9, 78.4, z + 9.08)), "void", shade="point", seen="hero")
    # The arrow follows the rim
    bend = lambda points: [(x + r * math.sin(math.radians(q)), z - r * math.cos(math.radians(q))) for r, q in points]
    shaft = sg.LineString(bend([(6.2, q) for q in np.linspace(-32, 14, 14)])).buffer(0.17, 4)
    arrow = shaft.union(sg.Polygon(bend([(6.15, 29.5), (5.42, 13.2), (6.1, 15.2), (6.92, 14.4)])).buffer(0.05))
    arrow = shapely.affinity.scale(shapely.affinity.translate(arrow, -x, -z), -1, 1, origin=(0, 0))
    seen_from_above(m, arrow, x, crown, z, "ink")
    # White cap on the shaft that turns while the film moves
    m.turn([(2.4, 72.0), (2.4, 73.1), (2.15, 73.4), (1.9, 73.4)], "turned", at=(57.9, 0, -14.4), axis="y", bevel=0.12, segments=40 if m.hero else None)
    m.turn([(1.95, 73.3), (1.95, 75.1), (1.7, 75.4), (0, 75.4)], "ivory", at=(57.9, 0, -14.4), axis="y", bevel=0.15, segments=40 if m.hero else None)
    seen_from_above(m, disc2d(1.05), 58.1, 75.4, -14.4, "black")


def flutes(shape, x, z, radius, depth, count):
    """Cuts the flutes of a knob into a flat outline."""
    turns = 2 * math.pi * np.arange(count) / count
    return shape.difference(shapely.ops.unary_union([sg.Point(x + radius * math.cos(t), z + radius * math.sin(t)).buffer(depth, 2) for t in turns])).buffer(0)


# -- Front and ends ------------------------------------------------------------


def front_controls(m):
    # Button for the depth of field, in its sleeve
    m.turn([(3.45, 21.0), (3.25, 21.2), (3.25, 24.65), (3.0, 24.9), (0, 24.9)], "turned", at=(-21.2, 49.85, 0), bevel=0.12, marks=1.0)
    # Lens release
    m.turn([(5.63, 21.6), (5.63, 25.7), (5.35, 26.0), (4.6, 26.0), (4.45, 25.7), (4.45, 24.0)], "silver", at=(47.2, 33.6, 0), bevel=0.12, marks=0.5)
    m.turn([(4.25, 24.0), (4.25, 26.9), (3.95, 27.2), (0, 27.2)], "turned", at=(47.2, 33.6, 0), bevel=0.15, marks=1.0)

    # Self timer: a black flange with a bright rim, and the lever on a black neck
    x, y, z = -38.35, 19.1, 14.7
    m.turn([(7.05, z), (7.05, z + 0.9), (6.85, z + 1.1), (6.6, z + 1.1)], "black", at=(x, y, 0), bevel=0.1)
    m.turn([(6.62, z + 0.9), (6.62, z + 1.13), (6.48, z + 1.16)], "bright", at=(x, y, 0), bevel=0)
    m.turn([(6.4, z + 1.1), (6.4, z + 1.35), (4.95, z + 1.45), (4.95, z + 2.9)], "black", at=(x, y, 0), bevel=0.05)
    for a in (28, -8):
        t = math.radians(a)
        m.mesh(label(disc2d(0.3), (x + 6.72 * math.cos(t), y + 6.72 * math.sin(t), z + 1.12)), "ink", shade="point")
    side = lambda q: 3.35 - (q - 20.0) * 0.4 / 8.3 if q < 28.3 else 2.95 - (q - 28.3) * 0.65 / 7.9
    arm = sg.Polygon([(x - side(q), q) for q in (20.0, 28.3, 36.2)] + [(x + side(q), q) for q in (36.2, 28.3, 20.0)]).buffer(-0.7, 6).buffer(0.7, 6)
    step = 28.4
    m.mesh(place(closed(arm, 0.95, edge=0.1, steps=1), at=(0, 0, z + 2.7)), "silver")
    m.mesh(place(slab(arm.intersection(sg.box(x - 9, 0, x + 9, step)), 0.5, edge=0.12, steps=2), at=(0, 0, z + 3.5)), "silver")
    if m.hero:
        # Wide ribs with narrow grooves between them, which end at a straight step
        rib = lambda a, b: sg.Polygon([(x + a * side(step), step + 0.16), (x + b * side(step), step + 0.16), (x + b * side(36.2), 36.2), (x + a * side(36.2), 36.2)])
        edges = np.linspace(-1, 1, 9)
        for a, b in zip(edges, edges[1:]):
            shape = rib(a + 0.035, b - 0.035).intersection(arm.buffer(-0.06))
            m.mesh(place(slab(shape, 0.45, edge=0.12, steps=1), at=(0, 0, z + 3.5)), "silver", shade="point")
    m.turn([(4.9, z + 2.72), (5.25, z + 2.75), (5.25, z + 3.9), (5.1, z + 4.05), (4.5, z + 4.1), (4.35, z + 4.35), (4.35, z + 4.75), (4.2, z + 4.85), (0, z + 4.85)], "silver", at=(x, y, 0), bevel=0.08, marks=0.6)
    for a in (-13, 167):
        t = math.radians(a)
        m.mesh(label(disc2d(0.34), (x + 2.75 * math.cos(t), y + 2.75 * math.sin(t), z + 4.85)), "void", shade="point")
    m.mesh(label(sg.box(-0.09, -0.5, 0.09, 0.5), (x, y - 4.75, z + 4.08)), "inkdark", shade="point")
    # The button behind the end of the lever, on a wide foot
    m.turn([(2.15, z - 0.2), (2.15, z + 0.55), (2.0, z + 0.7), (1.5, z + 0.75), (1.45, z + 0.5), (1.3, z + 0.5), (1.3, z + 1.9), (1.15, z + 2.05), (0, z + 2.05)], "turned", at=(-38.0, 33.5, 0), bevel=0.06)

    # Knob that locks the mirror, on the left wall of the housing
    at = (housing_sides(21.5)[0], 21.5, 23.6)
    m.turn([(5.5, -0.2), (5.5, 1.7), (5.2, 2.0), (4.85, 2.0), (4.8, 1.75), (4.55, 1.75), (4.5, 2.1), (4.3, 2.3), (0, 2.3)], "bright", at=at, axis="-x", bevel=0.1, marks=0.8)
    if m.hero:
        # Its ridges run diagonally: drawn on a face that looks to the left, front of the camera to the left
        side = np.column_stack([[0, 0, -1.0], [0, 1.0, 0], [-1.0, 0, 0]])
        side[:, 0] = np.cross(side[:, 1], side[:, 2])
        for k in (-2.4, -0.8, 0.8, 2.4):
            ridge = shapely.affinity.rotate(slot2d(9, 1.0, 0.1, at=(0, k)), 38, origin=(0, 0)).intersection(sg.Point(0, 0).buffer(3.95, 24))
            m.mesh(place(slab(ridge, 1.5, edge=0.2), at=(at[0] - 2.2, at[1], at[2]), matrix=side), "silver", shade="point")


def ends(m):
    # Flash terminal on the right front corner
    out = FRONT_BEVEL
    turn_ = np.column_stack([np.cross([0, 1.0, 0], out), [0, 1.0, 0], out])
    at = np.array([70.95, 62.7, 11.21]) - out * 0.78
    rings = [(4.93, 0.9), (4.93, 1.35), (4.72, 1.55), (4.05, 1.5), (4.0, 1.1), (3.8, 1.1), (3.75, 1.38), (3.05, 1.2), (3.0, 0.85), (2.8, 0.85), (2.75, 1.08), (2.25, 0.95), (2.2, 0.4)]
    m.mesh(place(lathe([(5.05, -0.3), (5.05, 0.95), (4.8, 1.0)], bevel=0), at=at, matrix=turn_), "black", shade="point")
    m.mesh(place(lathe(rings, bevel=0, smooth=20, segments=64 if m.hero else 24), at=at, matrix=turn_), "turned", shade="point", turned=(at, out, 0.5))
    m.mesh(place(lathe([(2.25, 0.62), (0, 0.62)], bevel=0), at=at, matrix=turn_), "black", shade="point")
    if m.hero:
        m.mesh(place(lathe([(1.02, 0.6), (1.02, 0.78), (0.86, 0.78), (0.86, 0.6)], bevel=0), at=at, matrix=turn_), "ivory", shade="point")
        m.mesh(place(lathe([(0.86, 0.66), (0, 0.66)], bevel=0), at=at, matrix=turn_), "void", shade="point")

    for side in (-1, 1):
        x, y, z = side * 76.75, 62.35, 2.3
        eye = sg.Point(x, y).buffer(2.75, 28).union(sg.box(min(x, side * 74.1), y - 2.75, max(x, side * 74.1), y + 2.75))
        eye = eye.difference(sg.Point(x, y).buffer(1.62, 24))
        m.mesh(place(closed(eye, 2.7, edge=0.55 if m.hero else 0.3, steps=3 if m.hero else 1), at=(0, 0, z - 1.35)), "bright", shade="point")
        m.turn([(3.15, -0.1), (3.15, 0.35), (2.9, 0.6), (0, 0.6)], "bright", at=(side * 74.2, y, z), axis="x" if side > 0 else "-x", bevel=0.12)


# -- Back --------------------------------------------------------------------


def back(m):
    # Its upper rail is a flat band with a round bead above it
    behind = block(-90, 90, 0, 60, -40, 0.15)
    door = octagon(0.08, 6.05, 52.6, radius=1.4) & behind
    door = fine(m, door, [e for y in (6.05, 52.6) for e in edges_at(door, y) if e.center().Z < 0.1], 0.3)
    m.add(door - back_covering(0), "door")
    bead = octagon(0.1, 52.85, 54.2, radius=1.4) & behind
    bead = soft(bead, [e for e in edges_at(bead, 54.2) if e.center().Z < 0.1], 0.8)
    m.add(fine(m, bead, [e for e in edges_at(bead, 52.85) if e.center().Z < 0.1], 0.4), "door")
    m.add(back_covering(0.3) & octagon(-0.25, 5, 60), "skin")

    # Eyepiece
    x, y, z = 12.3, 74.55, -16.3
    frame = extrude(Plane(origin=(x + 0.22, y, z - 4.9)) * RectangleRounded(24.45, 18.3, 1.15), amount=5.9)
    frame = fine(m, frame, edges_in(frame, z=(z - 4.95, z - 4.85)), 0.35)
    inner = hull([(x + s * 7.65, y + t * 5.2, z - 5.0) for s in (-1, 1) for t in (-1, 1)] + [(x + s * 7.0, y + t * 4.5, z - 3.4) for s in (-1, 1) for t in (-1, 1)])
    m.add(frame - inner, "door")
    m.mesh(place(flat(slot2d(14.0, 9.0, 0.3)), at=(x, y, z - 3.45), axis="-z"), "eye")

    # Knob that lets go of the finder
    m.turn([(4.55, 0), (4.55, 0.75), (4.3, 1.0), (3.45, 1.0), (3.1, 0.75), (2.3, 0.3), (2.1, 0.25)], "turned", at=(43.5, 62.2, -17.45), axis="-z", bevel=0.12, marks=0.6)
    m.turn([(2.1, -0.2), (2.1, 0.85), (1.85, 1.1), (0, 1.1)], "turned", at=(43.5, 62.2, -17.45), axis="-z", bevel=0.12, marks=0.9)
    for sx in (51.7, 0.3, -51.3):
        m.mesh(place(screw(1.1, height=0.12, slot=False, dome=0.4), at=(sx, 3.1, -17.6), axis="-z"), "bright", shade="point")
    for side in (-1, 1):
        m.mesh(place(screw(1.0, height=0.12, slot=False, dome=0.3), at=(side * 74.2, 3.0, -4.0), axis="x" if side > 0 else "-x"), "bright", shade="point")


# -- Base --------------------------------------------------------------------

# Places on the base plate: the reminder for the film in use, the tripod socket, and the height of the key
FILM, SOCKET, KEY_Z = (-58.8, -2.0), (4.0, 0.55), -2.0


def key_grip():
    """The silver half of the key that opens the back: a crescent with two feet."""
    turns = np.radians(np.linspace(125.3, 234.7, 24))
    left = [(60.55 + 11.25 * math.cos(q), KEY_Z + 11.25 * math.sin(q)) for q in turns]
    feet = [(55.1, KEY_Z - 9.1), (57.0, KEY_Z - 7.75), (59.05, KEY_Z - 7.75), (59.05, KEY_Z + 7.75), (57.0, KEY_Z + 7.75), (55.1, KEY_Z + 9.1)]
    grip = sg.Polygon(left + feet).buffer(-0.25, 4).buffer(0.25, 4).buffer(0.25, 4).buffer(-0.25, 4)
    return grip.difference(sg.Point(57.9, KEY_Z).buffer(5.12, 32))


def key_pocket():
    """Room around the key, wider at the left for a fingernail."""
    grip = key_grip().buffer(0.35, 4).intersection(sg.box(0, -40, 57.6, 40))
    return sg.MultiPolygon([grip, shapely.affinity.translate(grip, -1.7, 0)]).convex_hull.intersection(sg.box(0, -40, 57.6, 40)).simplify(0.06)


def underneath(m):
    def under(shape, x, z, zone, turn=0.0, y=0.0):
        m.mesh(label(shape, (x, y, z), "-y", turn=turn, lift=LIFT), zone, shade="point")

    def turned(profile, x, z, zone, y=0.0, **options):
        m.turn(profile, zone, at=(x, y, z), axis="-y", **options)

    # Reminder for the film: figures, a serrated ring and the name in the middle
    x, z = FILM
    turned([(7.5, -1.1), (7.5, -0.35), (7.35, -0.2), (0, -0.2)], x, z, "black", bevel=0.06, marks=0.2)
    turned([(5.07, -0.2), (5.07, 0.02), (3.56, 0.02), (3.56, -0.2)], x, z, "turned", bevel=0.04, marks=0.4)
    groove = [sector(3.6, 5.03, a, a + 3.1, 3) for a in np.arange(0, 360, 8.0)]
    under(sg.MultiPolygon(groove), x, z, "inkdark", y=0.02)
    under(engraved("ASA", 1.5, 0.36, spacing=0.3, width=1.15), x, z, "ink", -8, y=0.2)
    for text, a in (("E", 147), ("25", 102.5), ("50", 58), ("100", 15), ("200", -32.5), ("400", -75.7), ("800", -122), ("1600", -169.7)):
        q = math.radians(a)
        under(engraved(text, 1.6, 0.25, spacing=0.13, width=0.82), x + 6.2 * math.cos(q), z + 6.2 * math.sin(q), "ink", a + 90, y=0.2)
    under(sg.Polygon([(-51.2, -0.75), (-49.1, 0.3), (-49.1, -1.17)]), 0, 0, "inkred")
    under(sg.Polygon([(-51.2, -4.3), (-49.25, -5.2), (-49.1, -3.8)]), 0, 0, "ink")

    # Socket for a tripod
    x, z = SOCKET
    thread = [(3.0 + 0.24 * (i % 2), -0.9 - 0.3 * i) for i in range(11)]
    turned([(5.35, -1.5), (5.35, -0.15), (5.2, 0.0), (3.35, 0.0), (3.0, -0.35), *thread], x, z, "turned", bevel=0.05, marks=0.6)
    m.mesh(place(flat(disc2d(3.3)), at=(x, 4.0, z), axis="-y"), "void")

    # Key that opens the back
    lay = lambda shape, y, thick, zone: m.mesh(place(slab(shape, thick, edge=0.12), at=(0, y + thick, 0), matrix=UNDER), zone)
    disc = sg.Point(57.9, KEY_Z).buffer(8.0, 64)
    lay(key_grip(), 0.02, 1.4, "silver")
    lay(disc.intersection(sg.box(59.17, -40, 90, 40)).difference(sg.Point(57.9, KEY_Z).buffer(5.12, 48)), 0.05, 1.4, "knob")
    lay(sg.Point(57.9, KEY_Z).buffer(5.0, 48), 0.05, 1.4, "knob")
    m.mesh(place(flat(sg.Point(57.0, KEY_Z).buffer(10.6, 24)), at=(0, 2.6, 0), matrix=UNDER), "void")
    under(sg.Polygon([(63.8, -1.5), (63.8, -2.85), (65.8, -2.25)]), 0, 0, "ink", y=0.05)
    for points, barbs in (
        ([(49.35, 8.65), (48.0, 7.6), (46.8, 6.15), (45.75, 4.6)], [(45.75, 6.3), (45.6, 4.35), (47.4, 5.5)]),
        ([(61.1, 8.65), (63.8, 7.65), (65.5, 6.3), (66.75, 4.95)], [(66.1, 6.85), (66.9, 4.75), (65.1, 5.1)]),
    ):
        under(brush(points, 0.4).union(brush(barbs, 0.4, smooth=False)), 0, 0, "ink")
    for text, long, x, z in (("open", 6.35, 44.05, -2.75), ("close", 6.6, 69.1, -2.25)):
        word = lettering(text, 2.0, "Jost", slant=0.2, bold=0.09)
        x0, _, x1, _ = word.bounds
        under(shapely.affinity.scale(word, long / (x1 - x0), 1), x, z, "ink", 90)
    words, x0 = [], 0.0
    for text in ("MADE", "IN", "JAPAN"):
        word = engraved(text, 1.75, 0.36, spacing=0.26, width=0.92, align="left")
        words.append(shapely.affinity.translate(word, x0 - word.bounds[0], 0))
        x0 = words[-1].bounds[2] + 1.55
    line = shapely.ops.unary_union(words)
    line = shapely.affinity.translate(line, -line.bounds[2] / 2, 0)
    under(shapely.affinity.scale(line, 18.2 / line.bounds[2] / 2, 1, origin=(0, 0)), 3.5, -14.8, "ink")


# -- Wear ----------------------------------------------------------------------


def uneven(s, seed):
    """Slow and quick ups and downs along an edge, about -0.7 to 0.7."""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(s))
    for size, share in ((11.0, 0.45), (3.1, 0.35), (1.1, 0.2)):
        knots = rng.uniform(-1, 1, int(s[-1] / size) + 3)
        out += share * np.interp(s / size, np.arange(len(knots)), knots)
    return out


def bare(m, path, first, second, r, *, amount=0.3, width=0.8, flare=0.5, seed=0, zone="markbare", step=0.55):
    """
    Bare metal along an edge that lost its paint. path runs along the edge as if it were sharp, first
    and second are the directions its two faces look (one for all points or one each) and r is how far
    the edge is rounded. amount says how much is gone on average, flare how much more at both ends.
    """
    path = np.array(path, float)
    cuts = np.linalg.norm(np.diff(path, axis=0), axis=1)
    along = np.concatenate([[0], np.cumsum(cuts)])
    s = np.linspace(0, along[-1], max(int(along[-1] / step), 4) + 1)

    def spread(values):
        values = np.broadcast_to(np.array(values, float), path.shape)
        out = np.column_stack([np.interp(s, along, values[:, k]) for k in range(3)])
        return out

    p = spread(path)
    a, b = (q / np.linalg.norm(q, axis=1, keepdims=True) for q in (spread(first), spread(second)))
    e = np.gradient(p, axis=0)
    e /= np.linalg.norm(e, axis=1, keepdims=True)
    away = []
    for n, other in ((a, b), (b, a)):
        d = np.cross(e, n)
        away.append(d * -np.sign(np.einsum("ij,ij->i", d, other))[:, None])
    cos = np.einsum("ij,ij->i", a, b)[:, None]
    half = np.arccos(np.clip(cos, -1, 1)) / 2
    centre = p - r * (a + b) / (1 + cos)
    gone = amount - 0.14 + uneven(s, seed) + flare * (np.exp(-s / 1.4) + np.exp(-(s[-1] - s) / 1.4))
    crest = np.clip(gone / 0.3, 0, 1)
    v, n = [], []
    for part in (-1, -0.4, 0.4, 1):
        turn = part * crest[:, None] * half
        middle = (a + b) / np.linalg.norm(a + b, axis=1, keepdims=True)
        side = (b - a) / np.maximum(np.linalg.norm(b - a, axis=1, keepdims=True), 1e-9)
        out = middle * np.cos(turn) + side * np.sin(turn)
        point = centre + out * (r + 0.045)
        if abs(part) == 1:
            wide = 0.7 * width * np.clip(gone - 0.3, 0, 1.2) * (0.6 + 0.6 * np.abs(uneven(s, seed + 7 + int(part))) / 0.4)
            point = point + away[0 if part < 0 else 1] * wide[:, None]
        v.append(point), n.append(out)
    count = len(s)
    live = np.flatnonzero((gone[:-1] > 0.02) & (gone[1:] > 0.02))
    f = []
    for k in range(3):
        i, j = live + k * count, live + (k + 1) * count
        f += [np.stack([i, i + 1, j], 1), np.stack([i + 1, j + 1, j], 1)]
    if not len(live):
        return
    v, n, f = np.concatenate(v), np.concatenate(n), np.concatenate(f)
    turned = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), n[f].mean(1)) < 0
    f[turned] = f[turned][:, ::-1]
    m.mesh((v, n, f), zone, shade="point")


def wear(m):
    """Bare steel on the back. Brass on the edges of the paint is drawn by the surface."""
    down = (0, -1, 0)
    ring = HALF + [(-x, z) for x, z in reversed(HALF)]
    sides = []
    for (x0, z0), (x1, z1) in zip(ring, ring[1:] + ring[:1]):
        n = np.array([z1 - z0, 0, x0 - x1], float)
        n *= np.sign(n @ [x0 + x1, 0, z0 + z1 + 2.7])
        sides.append((np.array([x0, z0]), np.array([x1, z1]), n / np.linalg.norm(n)))
    at = lambda q, y: (q[0], y, q[1])
    # Bare steel on the rails of the back, which stands out a little, and around the eyepiece
    for i in (2, 3, 4):
        a, b, n = sides[i]
        a, b = (q + 0.08 * (n + other)[[0, 2]] / (1 + n @ other) for q, other in ((a, sides[i - 1][2]), (b, sides[i + 1][2])))
        bare(m, [at(a, 6.05), at(b, 6.05)], n, down, 0.35, amount=0.3, width=0.3, flare=0.3, seed=170 + i)
        s = np.linspace(0, 1, int(np.linalg.norm(b - a) / 0.6) + 2)
        far = np.minimum(s, 1 - s) * np.linalg.norm(b - a)
        # Little of it along the rails, more at their corners
        for y, amount, wide in ((53.25, -0.5, 0.2), (50.85, -0.5, 0.2), (8.75, -0.55, 0.18)):
            gone = amount + 0.8 * uneven(s * np.linalg.norm(b - a), 180 + i + int(y)) + 0.95 * np.exp(-far / 1.3)
            line = np.column_stack([a[0] + s * (b[0] - a[0]), np.full(len(s), y), a[1] + s * (b[1] - a[1])]) + n * 0.02
            m.mesh(ribbon(line, np.tile(n, (len(s), 1)), wide * np.clip(0.5 + 1.6 * gone, 0.3, 1.6), gone > 0), "markbare", shade="point")
    path, out = [], []
    for cx, cy, a0 in ((23.6, 66.55, -90), (23.6, 82.55, 0), (1.45, 82.55, 90), (1.45, 66.55, 180)):
        for q in np.radians(np.linspace(a0, a0 + 90, 7)):
            out.append([math.cos(q), math.sin(q), 0])
            path.append([cx + 1.15 * out[-1][0], cy + 1.15 * out[-1][1], -21.2])
    bare(m, [*path, path[0]], (0, 0, -1), [*out, out[0]], 0.35, amount=0.62, width=0.45, flare=0, seed=190)
