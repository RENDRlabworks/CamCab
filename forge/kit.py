"""
Modelling kit for the camera library.

Units are millimetres. A camera faces +Z, up is +Y, and +X is the viewer's right
when looking at the front. The base plate stands on y = 0, the body is centred on
x = 0 and z = 0 is the middle of the body's depth. A lens on its own stands on its
mount, with its axis along +Y and its front glass at the top.

A model is a list of parts. Each part has a zone, which says what it is made of.
Solids come from build123d, so edges are real fillets and shading is exact.
Turned parts, knurling and lettering are built directly as meshes.
"""

from __future__ import annotations

import functools
import math
import pathlib
from dataclasses import dataclass, field

import mapbox_earcut as earcut
import numpy as np
import shapely
import shapely.affinity
import shapely.geometry as sg
import shapely.ops
import shapely.prepared
from build123d import *  # noqa: F403  the whole CAD vocabulary, on purpose
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from nanocct.BRep import BRep_Tool
from nanocct.BRepAdaptor import BRepAdaptor_Surface
from nanocct.BRepMesh import BRepMesh_IncrementalMesh
from nanocct.GeomLProp import GeomLProp_SLProps
from nanocct.IMeshTools import IMeshTools_Parameters
from nanocct.TopAbs import TopAbs_REVERSED
from nanocct.TopLoc import TopLoc_Location

HERE = pathlib.Path(__file__).parent
FONTS = HERE / "fonts"

_shelf = False
"""
True while the small version for the rack is being built. There a camera is about 180
pixels wide, so outlines may be off by a tenth of a millimetre and the smallest print goes.
"""

# --------------------------------------------------------------------------
# Parts
# --------------------------------------------------------------------------


@dataclass
class Part:
    zone: str
    v: np.ndarray
    n: np.ndarray
    f: np.ndarray
    #: "both", "hero" (only when lifted) or "shelf" (only on the rack)
    seen: str = "both"
    #: "atlas" gets a baked texture, "point" is shaded per vertex (knurls, text, screws), and "calm"
    #: per vertex too, evened out over many small parts that lie in the same light
    shade: str = "atlas"
    #: For turned parts: a point on the axis, the axis itself and how visible the tool marks are
    turned: tuple | None = None
    #: Where each point lies once the surface is laid out flat, in millimetres. The baker fills this in
    uv: np.ndarray | None = None
    #: How much of the light reaches each point, from 0 to 1, where the baker cannot know, such as inside
    #: a moulded lens. Not for "atlas"
    dim: np.ndarray | None = None


@dataclass
class Glass:
    """A round lens the shader looks into. Everything is measured from the front vertex."""

    at: tuple[float, float, float]
    radius: float
    #: "z" for a lens on a camera, "y" for a lens standing on its mount
    axis: str = "z"
    #: Height of the dome in the middle of the front element
    bulge: float = 2.5
    #: Depth of the barrel you can see into
    depth: float = 22.0
    #: Radius of the open iris, and its blades. Half a blade more (5.5) stands for straight ones, as in a leaf shutter
    iris: float = 9.0
    blades: float = 6
    #: Reflection colours of the coatings, front to back
    coats: tuple[str, ...] = ("#8f7bd0", "#c98a4a", "#5f78c8")
    strength: float = 1.0
    #: How much of the barrel the iris fills. More than 1 where the blades reach the edge of the front glass
    wide: float = 1.0


@dataclass
class Model:
    id: str
    #: zone name -> material name, see materials.ts in the app
    zones: dict[str, str]
    parts: list[Part] = field(default_factory=list)
    glass: list[Glass] = field(default_factory=list)
    #: "hero" or "shelf": which version is being built right now
    detail: str = "hero"

    def __post_init__(self):
        global _shelf
        _shelf = self.detail == "shelf"

    # -- adding ------------------------------------------------------------

    def _wanted(self, seen: str) -> bool:
        return seen == "both" or seen == self.detail

    def add(self, shape, zone: str, *, seen="both", shade="atlas", fine=1.0):
        """A build123d solid, sketch or list of them. fine < 1 tessellates more finely."""
        if not self._wanted(seen):
            return
        self._check(zone)
        hero = self.detail == "hero"
        linear, angular, smallest = (0.03 * fine, 0.16, 0.22 * fine) if hero else (0.2 * fine, 0.62, 1.2 * fine)
        for one in shape if isinstance(shape, (list, tuple)) else [shape]:
            v, n, f = tessellate(one, linear, angular, smallest)
            if len(f) and not self._tiny(v):
                self.parts.append(Part(zone, *_joined(v, n, f), seen, shade))

    def mesh(self, mesh, zone: str, *, seen="both", shade="atlas", turned=None, dim=None):
        """A (vertices, normals, faces) triple, or a list of them. dim says how much light reaches each vertex of a triple."""
        if not self._wanted(seen):
            return
        self._check(zone)
        for v, n, f in mesh if isinstance(mesh, list) else [mesh]:
            if len(f) and not self._tiny(np.asarray(v)):
                v, n, f, *more = _joined(np.asarray(v, float), np.asarray(n, float), np.asarray(f, int), *([] if dim is None else [dim]))
                self.parts.append(Part(zone, v, n, f, seen, shade, turned, dim=more[0] if more else None))

    def turn(self, profile, zone: str, at=(0, 0, 0), axis="z", *, marks=0.5, seen="both", shade=None, segments=None, **options):
        """
        A turned part: an (r, z) profile spun about an axis through `at`. Takes every option
        of lathe(). marks is how visible the tool marks are, from 0 to 1.
        """
        if not self._wanted(seen):
            return
        teeth = options.get("teeth")
        if teeth is not None and not self.hero:
            # From a distance knurling is a texture, not a shape
            options["teeth"] = teeth if teeth[0] < 24 else None
        shade = shade or ("point" if options.get("teeth") is not None else "atlas")
        mesh = place(lathe(profile, segments=segments, **options), at=at, axis=axis)
        self.mesh(mesh, zone, seen=seen, shade=shade, turned=(np.asarray(at, float), AXES[axis][:, 2], marks))

    def lens(self, glass: Glass, segments=72):
        """The front element. Its inside is drawn by the shader, so add nothing behind it."""
        self.glass.append(glass)
        zone = f"glass{len(self.glass) - 1}"
        self.zones[zone] = "glass"
        rings = 10 if self.detail == "hero" else 3
        profile = [(glass.radius * i / rings, glass.bulge * (1 - (i / rings) ** 2)) for i in range(rings, -1, -1)]
        v, n, f = lathe(profile, segments=segments if self.detail == "hero" else 24, bevel=0, smooth=180)
        self.mesh(place((v, n, f), at=glass.at, axis=glass.axis), zone, shade="point")

    def _tiny(self, v) -> bool:
        """Too small to be seen on the rack."""
        return self.detail == "shelf" and float(np.linalg.norm(v.max(0) - v.min(0))) < 1.9

    def _check(self, zone):
        if zone not in self.zones:
            raise KeyError(f"{self.id}: zone {zone!r} has no material. Known: {', '.join(self.zones)}")

    @property
    def hero(self) -> bool:
        return self.detail == "hero"


# --------------------------------------------------------------------------
# Solids to meshes
# --------------------------------------------------------------------------


def tessellate(shape, linear: float, angular: float, smallest: float = 0.0):
    """Triangles with exact surface normals, so fillets shade smoothly into flats."""
    how = IMeshTools_Parameters()
    how.Deflection, how.Angle, how.InParallel = linear, angular, True
    # Tiny fillets need few facets, because their normals are exact
    how.MinSize = smallest
    BRepMesh_IncrementalMesh(shape.wrapped, how)
    vs, ns, fs = [], [], []
    base = 0
    for face in shape.faces():
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face.wrapped, loc)
        if tri is None:
            continue
        flip = face.wrapped.Orientation() == TopAbs_REVERSED
        trsf = loc.Transformation()
        count = tri.NbNodes()
        surface = BRep_Tool.Surface_s(face.wrapped)
        plane = BRepAdaptor_Surface(face.wrapped).GetType().name == "GeomAbs_Plane"
        v = np.empty((count, 3))
        for i in range(count):
            p = tri.Node(i + 1).Transformed(trsf)
            v[i] = p.X(), p.Y(), p.Z()
        f = np.empty((tri.NbTriangles(), 3), int)
        for i in range(tri.NbTriangles()):
            a, b, c = tri.Triangle(i + 1).Get()
            f[i] = (a, c, b) if flip else (a, b, c)
        f -= 1
        flat = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        if plane:
            total = flat.sum(0)
            n = np.tile(total / (np.linalg.norm(total) or 1), (count, 1))
        else:
            n = np.zeros((count, 3))
            for k in range(3):
                np.add.at(n, f[:, k], flat)
            for i in range(count):
                uv = tri.UVNode(i + 1)
                props = GeomLProp_SLProps(surface, uv.X(), uv.Y(), 1, 1e-6)
                if props.IsNormalDefined():
                    d = props.Normal()
                    exact = np.array([d.X(), d.Y(), d.Z()])
                    n[i] = exact if exact @ n[i] >= 0 else -exact
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        vs.append(v)
        ns.append(n)
        fs.append(f + base)
        base += count
    if not vs:
        return np.empty((0, 3)), np.empty((0, 3)), np.empty((0, 3), int)
    return np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)


# --------------------------------------------------------------------------
# Placing meshes
# --------------------------------------------------------------------------

#: Turns the +Z axis of a turned part to point another way.
AXES = {
    "z": np.eye(3),
    "-z": np.diag([-1.0, 1.0, -1.0]),
    "y": np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]),
    "-y": np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]),
    "x": np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]]),
    "-x": np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]]),
}


def rotation(degrees: float, axis=(0, 0, 1)) -> np.ndarray:
    a = math.radians(degrees)
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(a), math.sin(a)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * k + (1 - c) * (k @ k)


def place(mesh, at=(0, 0, 0), axis="z", turn=0.0, scale=1.0, matrix=None):
    """Moves a mesh. turn spins it about its own axis (degrees) before it is aimed."""
    if isinstance(mesh, list):
        return [place(m, at, axis, turn, scale, matrix) for m in mesh]
    v, n, f = mesh
    r = (AXES[axis] if matrix is None else np.asarray(matrix, float)) @ rotation(turn)
    if np.linalg.det(r) < 0:
        f = np.asarray(f)[:, ::-1]  # a mirror turns every triangle inside out
    return (np.asarray(v) * scale) @ r.T + np.asarray(at, float), np.asarray(n) @ r.T, f


def _joined(v, n, f, *more):
    """
    Makes one of all points that lie in the same place and face the same way. A surface that
    hangs together gets its light in one piece, and one that does not shows a seam at every triangle.
    More values for each point, from 0 to 1, have to agree as well.
    """
    key = np.round(np.column_stack([v * 5000, n * 200, *(m * 250 for m in more)])).astype(np.int64)
    _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
    f = back.reshape(-1)[f]
    whole = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return (v[first], n[first], f[whole], *(m[first] for m in more))


def merge(meshes):
    vs, ns, fs, base = [], [], [], 0
    for v, n, f in meshes:
        vs.append(v)
        ns.append(n)
        fs.append(np.asarray(f) + base)
        base += len(v)
    return np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)


# --------------------------------------------------------------------------
# Turned parts
# --------------------------------------------------------------------------


def rounded(profile, bevel: float, steps=3):
    """Rounds the corners of an open (r, z) profile, the way a lathe tool leaves them."""
    points = [np.asarray(p[:2], float) for p in profile]
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        ab, bc = b - a, c - b
        la, lc = np.linalg.norm(ab), np.linalg.norm(bc)
        if la < 1e-9 or lc < 1e-9:
            continue
        cos = float(np.clip(ab @ bc / la / lc, -1, 1))
        cut = min(bevel, la * 0.45, lc * 0.45)
        if bevel <= 0 or cos > 0.97 or cut < 1e-4:
            out.append(b)
            continue
        p, q = b - ab / la * cut, b + bc / lc * cut
        for i in range(steps + 1):
            t = i / steps
            out.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    out.append(points[-1])
    return np.array(out)


def _sides(radius: float, off: float, least: int, most: int) -> int:
    """How many sides a circle needs to stay within `off` millimetres of round."""
    return int(np.clip(math.pi / math.acos(max(1 - off / radius, 0.5)), least, most))


def lathe(profile, *, segments=None, bevel=0.15, smooth=32.0, teeth=None):
    """
    Spins an (r, z) profile about +Z. List the points so that the outside of the part
    is on the left as you walk along it: for a plain knob that is from the outer
    bottom edge up and in to the centre of the top.

    bevel rounds every corner by that much. Corners sharper than `smooth` degrees keep
    a crisp shading break.

    teeth = (count, depth, z0, z1[, shape]) cuts knurling into the outside between z0
    and z1. shape is "v" (sharp), "flat" (wide lands), "round" or "scallop" (few, deep).
    """
    largest = max(q[0] for q in profile)
    segments = segments or _sides(largest, 0.016, 28, 128)
    if _shelf and len(profile) > 1:
        segments = min(segments, _sides(largest, 0.12, 8, 48))
        bevel = 0
        profile = sg.LineString([q[:2] for q in profile]).simplify(0.16).coords if len(profile) > 2 else profile
    p = rounded(profile, bevel)
    if teeth is not None:
        return _knurled(p, segments, smooth, teeth)
    d = np.diff(p, axis=0)
    keep = np.concatenate([[True], np.linalg.norm(d, axis=1) > 1e-7])
    p = p[keep]
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    flat = np.stack([d[:, 1], -d[:, 0]], 1)  # outward normal of each profile segment
    limit = math.cos(math.radians(smooth))
    angle = np.linspace(0, 2 * math.pi, segments + 1)
    ca, sa = np.cos(angle), np.sin(angle)
    vs, ns, fs, base = [], [], [], 0
    for i in range(len(d)):
        ends = []
        for j, k in ((i, i - 1), (i + 1, i + 1)):
            normal = flat[i]
            if 0 <= k < len(flat) and flat[k] @ flat[i] > limit:
                normal = flat[i] + flat[k]
                normal = normal / np.linalg.norm(normal)
            r, z = p[j]
            ends.append((np.stack([r * ca, r * sa, np.full_like(ca, z)], 1), np.stack([normal[0] * ca, normal[0] * sa, np.full_like(ca, normal[1])], 1)))
        vs += [ends[0][0], ends[1][0]]
        ns += [ends[0][1], ends[1][1]]
        a = base + np.arange(segments)
        b = a + segments + 1
        if p[i][0] > 1e-6:
            fs.append(np.stack([a, a + 1, b], 1))
        if p[i + 1][0] > 1e-6:
            fs.append(np.stack([a + 1, b + 1, b], 1))
        base += 2 * (segments + 1)
    v, n, f = np.concatenate(vs), np.concatenate(ns), np.concatenate(fs)
    return _outward(v, n, f)


def _outward(v, n, f):
    """Makes the winding agree with the normals."""
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    wrong = np.einsum("ij,ij->i", face, n[f].mean(1)) < 0
    f = f.copy()
    f[wrong] = f[wrong][:, [0, 2, 1]]
    return v, n, f


_TOOTH = {
    # (position inside one tooth, how deep it is cut there)
    "v": [(0.0, 0.0), (0.12, 0.0), (0.5, 1.0), (0.62, 1.0), (1.0, 0.0)],
    "flat": [(0.0, 0.0), (0.58, 0.0), (0.68, 1.0), (0.9, 1.0), (1.0, 0.0)],
    "round": [(i / 8, 0.5 - 0.5 * math.cos(2 * math.pi * i / 8)) for i in range(9)],
    "scallop": [(0.0, 0.0), (0.42, 0.0), (0.48, 0.45), (0.56, 0.85), (0.71, 1.0), (0.86, 0.85), (0.94, 0.45), (1.0, 0.0)],
}


def _knurled(p, segments, smooth, teeth):
    count, depth, z0, z1, *rest = teeth
    shape = _TOOTH[rest[0] if rest else "v"]
    # Extra profile points where the cut begins and ends, with a short run-out
    run = min(depth * 0.7, abs(z1 - z0) * 0.2)
    marks = sorted([z0, z0 + run, z1 - run, z1])
    line = [p[0]]
    for a, b in zip(p, p[1:]):
        if abs(b[1] - a[1]) > 1e-9:
            cuts = [(m - a[1]) / (b[1] - a[1]) for m in marks]
            line += [a + (b - a) * t for t in sorted(cuts) if 1e-4 < t < 1 - 1e-4]
        line.append(b)
    line = np.array(line)
    outer = line[:, 0] >= line[:, 0].max() - depth * 1.6

    def cut(i):
        z = line[i, 1]
        if not outer[i] or z < marks[0] - 1e-6 or z > marks[3] + 1e-6:
            return 0.0
        return float(np.clip(min(z - marks[0], marks[3] - z) / run, 0, 1)) if run else 1.0

    around, sink = [], []
    for t in range(count):
        for at, deep in shape[:-1]:
            around.append((t + at) / count * 2 * math.pi)
            sink.append(deep)
    around.append(2 * math.pi)
    sink.append(shape[-1][1])
    around, sink = np.array(around), np.array(sink)
    rings = []
    for i, (r, z) in enumerate(line):
        rr = np.maximum(r - sink * depth * cut(i), 0)
        rings.append(np.stack([rr * np.cos(around), rr * np.sin(around), np.full_like(around, z)], 1))
    grid = np.array(rings)
    a, b = grid[:-1, :-1], grid[:-1, 1:]
    c, d = grid[1:, :-1], grid[1:, 1:]
    quads = np.stack([a, b, d, c], 2).reshape(-1, 4, 3)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-9
    quads, normal = quads[good], normal[good] / size[good][:, None]
    return _soften(quads, normal, smooth)


def _soften(quads, normal, smooth):
    """Splits quads into triangles and blends normals across edges flatter than `smooth`."""
    v = quads.reshape(-1, 3)
    key = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel()
    owner = np.repeat(np.arange(len(quads)), 4)
    order = np.argsort(key, kind="stable")
    limit = math.cos(math.radians(smooth))
    n = np.empty_like(v)
    starts = np.flatnonzero(np.r_[True, np.diff(key[order]) > 0])
    for s, e in zip(starts, np.r_[starts[1:], len(order)]):
        idx = order[s:e]
        faces = normal[owner[idx]]
        near = (faces @ faces.T) > limit
        n[idx] = near @ faces
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    q = np.arange(len(v)).reshape(-1, 4)
    f = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
    return _outward(v, n, f)


# --------------------------------------------------------------------------
# Flat shapes: lettering, logos, plates
# --------------------------------------------------------------------------


@functools.lru_cache(maxsize=None)
def _font(name: str, axes: tuple):
    font = TTFont(FONTS / f"{name}.ttf")
    if "fvar" in font:
        limits = {a.axisTag: a.defaultValue for a in font["fvar"].axes}
        limits.update({k: v for k, v in axes if k in limits})
        font = instancer.instantiateVariableFont(font, limits)
    return font, font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm


def _flatten(commands, steps):
    rings, ring = [], []
    for op, args in commands:
        if op == "moveTo":
            ring = [args[0]]
        elif op == "lineTo":
            ring.append(args[0])
        elif op == "qCurveTo":
            points = list(args)
            start = ring[-1]
            while len(points) > 1:
                ctrl = points.pop(0)
                end = points[0] if len(points) == 1 else ((ctrl[0] + points[0][0]) / 2, (ctrl[1] + points[0][1]) / 2)
                for i in range(1, steps + 1):
                    t = i / steps
                    ring.append(tuple((1 - t) ** 2 * start[k] + 2 * t * (1 - t) * ctrl[k] + t * t * end[k] for k in (0, 1)))
                start = end
                if len(points) == 1:
                    break
        elif op == "curveTo":
            a, (b, c, d) = ring[-1], args
            for i in range(1, steps + 1):
                t = i / steps
                ring.append(tuple((1 - t) ** 3 * a[k] + 3 * t * (1 - t) ** 2 * b[k] + 3 * t * t * (1 - t) * c[k] + t**3 * d[k] for k in (0, 1)))
        elif op in ("closePath", "endPath") and len(ring) > 2:
            rings.append(ring)
            ring = []
    return rings


def _polygon(rings):
    """Rings to a shape, holes by the even-odd rule."""
    shape = sg.Polygon()
    for ring in sorted((sg.Polygon(r).buffer(0) for r in rings), key=lambda p: -p.area):
        shape = shape.symmetric_difference(ring)
    return shape


def lettering(text: str, height: float, font="Barlow-Medium", *, spacing=0.0, align="center", steps=5, stretch=1.0, slant=0.0, bold=0.0, **axes):
    """
    A word as a flat shape, sized by the height of its capitals in millimetres and
    centred on y = 0. stretch widens it, bold thickens every stroke by that many mm,
    and font axes such as wght=500 can be given by name.
    """
    ttf, glyphs, cmap, em = _font(font, tuple(sorted(axes.items())))
    cap = getattr(ttf["OS/2"], "sCapHeight", 0) or 0.7 * em
    k = height / cap
    x, shapes = 0.0, []
    for ch in text:
        name = cmap.get(ord(ch))
        if name is None:
            raise KeyError(f"{font} has no glyph for {ch!r}")
        pen = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(pen)
        rings = _flatten(pen.value, steps)
        if rings:
            shapes.append(shapely.affinity.translate(_polygon(rings), x))
        x += glyphs[name].width + spacing / k
    shape = shapely.ops.unary_union(shapes) if shapes else sg.Polygon()
    wide = x - spacing / k
    dx = {"center": -wide / 2, "left": 0.0, "right": -wide}[align]
    shape = shapely.affinity.affine_transform(shape, [k * stretch, k * math.tan(math.radians(slant)), 0, k, dx * k * stretch, -height / 2])
    return shape.buffer(bold / 2, join_style=2) if bold else shape


def outline(path: str, height: float | None = None, width: float | None = None, steps=8):
    """A logo from SVG path data, centred on the origin and sized by height or width."""
    from fontTools.pens.recordingPen import RecordingPen
    from fontTools.svgLib.path import parse_path

    pen = RecordingPen()
    parse_path(path, pen)
    shape = shapely.affinity.scale(_polygon(_flatten(pen.value, steps)), 1, -1, origin=(0, 0))
    x0, y0, x1, y1 = shape.bounds
    k = height / (y1 - y0) if height else width / (x1 - x0)
    return shapely.affinity.affine_transform(shape, [k, 0, 0, k, -k * (x0 + x1) / 2, -k * (y0 + y1) / 2])


def flat(shape, *, reach=None, print=True):
    """
    Triangles of a flat shape in the xy plane, facing +Z. reach caps edge length for bending.
    Print too small to see is left out of the version for the rack.
    """
    if _shelf and print:
        x0, y0, x1, y1 = shape.bounds if not shape.is_empty else (0, 0, 0, 0)
        if min(x1 - x0, y1 - y0) < 1.75 and max(x1 - x0, y1 - y0) < 26:
            shape = sg.Polygon()
        else:
            shape = shape.simplify(0.09)
    if reach:
        shape = shapely.segmentize(shape, reach)
    vs, fs, base = [], [], 0
    for poly in getattr(shape, "geoms", [shape]):
        if poly.is_empty or poly.geom_type != "Polygon" or poly.area < 1e-7:
            continue
        rings = [np.array(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
        points = np.concatenate(rings)
        ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
        f = earcut.triangulate_float64(points, ends).reshape(-1, 3)
        vs.append(points)
        fs.append(f.astype(int) + base)
        base += len(points)
    if not vs:
        return np.empty((0, 3)), np.empty((0, 3)), np.empty((0, 3), int)
    xy, f = np.concatenate(vs), np.concatenate(fs)
    v = np.column_stack([xy, np.zeros(len(xy))])
    return _outward(v, np.tile([0.0, 0, 1], (len(v), 1)), f)


def _divide(v, f, reach):
    """Halves long edges until none is longer than reach, so flat shapes can bend."""
    for _ in range(8):
        e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
        e = np.unique(np.sort(e, axis=1), axis=0)
        long = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > reach
        if not long.any():
            break
        cut = {tuple(k): len(v) + i for i, k in enumerate(e[long])}
        v = np.concatenate([v, (v[e[long][:, 0]] + v[e[long][:, 1]]) / 2])
        out = []
        for a, b, c in f:
            ab, bc, ca = (cut.get((min(p, q), max(p, q))) for p, q in ((a, b), (b, c), (c, a)))
            if ab is None and bc is None and ca is None:
                out.append((a, b, c))
                continue
            loop, at = [], {}
            for p, m in ((a, ab), (b, bc), (c, ca)):
                loop.append(p)
                if m is not None:
                    at[p] = len(loop)
                    loop.append(m)
            if len(loop) == 6:
                out += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
            else:
                start = loop.index(next(m for m in (ab, bc, ca) if m is not None))
                loop = loop[start:] + loop[:start]
                out += [(loop[0], loop[i], loop[i + 1]) for i in range(1, len(loop) - 1)]
        f = np.array(out)
    return v, f


LIFT = 0.03
"""How far lettering floats above its surface, so it never flickers."""


def around(shape, radius: float, z: float = 0.0, *, slope=0.0, at_angle=90.0, inside=False):
    """
    Wraps a flat shape around a barrel whose axis is +Z. The shape's up becomes +Z.
    at_angle is where its centre sits, 90 being the top (+Y). slope (degrees) follows a
    cone that narrows toward +Z. inside reads from within the barrel, facing the axis.
    """
    v, _, f = flat(shape)
    if not len(f):
        return v, v.copy(), f
    v, f = _divide(v, f, max(radius * 0.09, 0.25))
    s = math.radians(slope)
    r = radius - v[:, 1] * math.sin(s) + (-LIFT if inside else LIFT)
    turn = (-v[:, 0] if inside else v[:, 0]) / radius
    a = math.radians(at_angle) + turn
    zz = z + v[:, 1] * math.cos(s)
    n = np.column_stack([np.cos(a) * math.cos(s), np.sin(a) * math.cos(s), np.full(len(a), math.sin(s))])
    out = np.column_stack([r * np.cos(a), r * np.sin(a), zz])
    return _outward(out, -n if inside else n, f)


def ring_text(shape, radius: float, z: float = 0.0, *, at_angle=90.0, outward=True, tilt=0.0):
    """
    Bends a flat shape around a ring that faces +Z, like the name on the front of a lens.
    outward puts the top of the letters away from the centre. tilt (degrees) follows a
    ring that slopes down toward the centre.
    """
    v, _, f = flat(shape)
    if not len(f):
        return v, v.copy(), f
    v, f = _divide(v, f, max(radius * 0.09, 0.25))
    sign = 1 if outward else -1
    r = radius + sign * v[:, 1]
    a = math.radians(at_angle) - sign * v[:, 0] / radius
    t = math.radians(tilt)
    n = np.column_stack([-np.cos(a) * math.sin(t), -np.sin(a) * math.sin(t), np.full(len(a), math.cos(t))])
    out = np.column_stack([r * np.cos(a), r * np.sin(a), z + LIFT + (r - radius) * math.tan(t)])
    return _outward(out, n, f)


def label(shape, at, facing="z", turn=0.0, lift=LIFT):
    """Lays a flat shape on a surface. facing is z (front), -z (back), y (top), x, -x or -y."""
    v, n, f = flat(shape)
    up = {
        "z": np.eye(3),
        "-z": np.diag([-1.0, 1.0, -1.0]),
        # Read from above by someone holding the camera: their right is the viewer's left
        "y": np.array([[-1.0, 0, 0], [0, 0, 1], [0, 1, 0]]),
        "-y": np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]),
        "x": np.array([[0.0, 0, 1], [0, 1, 0], [-1, 0, 0]]),
        "-x": np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]]),
    }[facing]
    r = up @ rotation(turn)
    out = v @ r.T
    normal = np.array(r @ [0, 0, 1])
    return _outward(out + np.asarray(at, float) + normal * lift, np.tile(normal, (len(v), 1)), f)


def slab(shape, thick: float, *, edge=0.15, steps=2):
    """
    A flat shape given thickness along +Z from 0, with softly rounded front edges.
    Quicker than a solid, for badges, plates and levers cut from sheet.
    """
    if _shelf:
        shape, steps = shape.simplify(0.1), 1
    layers = [(0.0, 0.0), (thick - edge, 0.0)]
    layers += [(thick - edge + edge * math.sin(a), edge * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, steps + 1)[1:]]
    out = []
    for poly in getattr(shape, "geoms", [shape]):
        if poly.is_empty:
            continue
        for ring, hole in [(poly.exterior, False), *((i, True) for i in poly.interiors)]:
            p = np.array(shapely.geometry.polygon.orient(sg.Polygon(ring)).exterior.coords)[:-1]
            if hole:
                p = p[::-1]
            before, after = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p
            unit = lambda e: e / np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-12)
            nb, na = (np.column_stack([u[:, 1], -u[:, 0]]) for u in (unit(before), unit(after)))
            mid = nb + na
            mid /= np.maximum((mid * mid).sum(1, keepdims=True) / 2, 0.35)
            quads = []
            for (z0, i0), (z1, i1) in zip(layers, layers[1:]):
                a = np.column_stack([p - mid * i0, np.full(len(p), z0)])
                b = np.column_stack([p - mid * i1, np.full(len(p), z1)])
                quads.append(np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1))
            quads = np.concatenate(quads)
            normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
            size = np.linalg.norm(normal, axis=1)
            good = size > 1e-10
            out.append(_soften(quads[good], normal[good] / size[good][:, None], 50))
        top = flat(poly.buffer(-edge, join_style=2) if edge else poly, print=False)
        if len(top[2]):
            out.append((top[0] + [0, 0, thick], top[1], top[2]))
    return merge(out)


# --------------------------------------------------------------------------
# Small parts every camera needs
# --------------------------------------------------------------------------


def screw(radius: float, *, height=0.35, slot=True, cross=False, turn=30.0, countersunk=False, dome=0.0, width=0.24):
    """
    A screw head facing +Z with a real slot: flat, flush when countersunk, or oval when dome
    says how much higher the middle is than the rim.
    """
    if _shelf:
        return lathe([(radius, 0), (radius, height), (0, height + dome)], segments=8, bevel=0, smooth=60)
    wide = radius * width
    disc = sg.Point(0, 0).buffer(radius, 9)
    bar = sg.box(-radius * 1.2, -wide / 2, radius * 1.2, wide / 2)
    cut = shapely.ops.unary_union([bar, shapely.affinity.rotate(bar, 90)]).intersection(sg.Point(0, 0).buffer(radius * 0.62)) if cross else bar
    cut = shapely.affinity.rotate(cut, turn, origin=(0, 0))
    head = disc.difference(cut) if slot or cross else disc
    top = height * 0.35 if countersunk else height
    v, n, f = slab(shapely.segmentize(head, radius * 0.5) if dome else head, top, edge=min(0.12, top * 0.5), steps=1)
    if dome:
        v, f = _divide(v, f, radius * 0.5)
        r2 = np.minimum((v[:, :2] ** 2).sum(1) / radius**2, 1)
        high = v[:, 2] > top - 1e-6
        # Normals of the curved top; walls of the slot keep theirs
        up = np.column_stack([v[:, 0] * 2 * dome / radius**2, v[:, 1] * 2 * dome / radius**2, np.ones(len(v))])
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        full = np.tile([0.0, 0, 1], (len(v), 1))
        full[: len(n)] = n
        v = v + np.column_stack([np.zeros((len(v), 2)), np.where(high, dome * (1 - r2), 0)])
        flat_top = np.zeros(len(v), bool)
        flat_top[np.unique(f[(high[f]).all(1)])] = True
        n = np.where((flat_top & (full[:, 2] > 0.9))[:, None], up, full)
    parts = [(v, n, f)]
    floor = flat(sg.Point(0, 0).buffer(radius * 0.96, 6), print=False)
    parts.append((floor[0] + [0, 0, top * 0.25], floor[1], floor[2]))
    return merge(parts)


def ticks(count: int, r0: float, r1: float, width: float, *, start=0.0, sweep=360.0, skip=()):
    """Radial marks for a dial, as one flat shape. Angles run anticlockwise from +X."""
    marks = []
    for i in range(count):
        if i in skip:
            continue
        a = start + sweep * i / (count if sweep >= 360 else max(count - 1, 1))
        marks.append(shapely.affinity.rotate(sg.box(r0, -width / 2, r1, width / 2), a, origin=(0, 0)))
    return shapely.ops.unary_union(marks)


def dial_text(items, radius: float, height: float, font="Barlow-Medium", *, start=90.0, sweep=-360.0, outward=True, steps=4, **axes):
    """Numbers set around a dial that faces +Z. items run from `start` through `sweep` degrees."""
    full = abs(sweep) >= 360
    out = []
    for i, item in enumerate(items):
        if not str(item):
            continue
        a = start + sweep * i / (len(items) if full else max(len(items) - 1, 1))
        out.append(ring_text(lettering(str(item), height, font, steps=steps, **axes), radius, at_angle=a, outward=outward))
    return out


def slot2d(width: float, height: float, radius: float | None = None, at=(0.0, 0.0), segments=12):
    """Rounded rectangle as a flat shape."""
    r = min(width, height) / 2 if radius is None else min(radius, width / 2 - 1e-6, height / 2 - 1e-6)
    x, y = at
    return sg.box(x - width / 2 + r, y - height / 2 + r, x + width / 2 - r, y + height / 2 - r).buffer(r, segments)


def disc2d(radius: float, at=(0.0, 0.0), inner=0.0, segments=48):
    shape = sg.Point(*at).buffer(radius, segments)
    return shape.difference(sg.Point(*at).buffer(inner, segments)) if inner else shape


# --------------------------------------------------------------------------
# Measuring from photos
# --------------------------------------------------------------------------


@dataclass
class View:
    """
    Turns pixels of a straight-on photo into millimetres. scale is pixels per mm at depth
    zero, distance is how far the lens of the photographer was from there, centre is the
    pixel it pointed at and origin the point of the model seen there.
    """

    centre: tuple[float, float]
    scale: float
    distance: float
    origin: tuple[float, float]
    #: -1 when the photo shows the model mirrored, such as a view of the back or from above
    side: int = 1

    def at(self, depth=0.0) -> float:
        return self.scale * self.distance / (self.distance - depth)

    def __call__(self, px, py, depth=0.0):
        s = self.at(depth)
        return self.origin[0] + self.side * (px - self.centre[0]) / s, self.origin[1] + (self.centre[1] - py) / s

    def mm(self, pixels, depth=0.0) -> float:
        return pixels / self.at(depth)


# --------------------------------------------------------------------------
# Grips and levers
# --------------------------------------------------------------------------


def diamonds(radius: float, z0: float, z1: float, count: int, depth: float, *, rows: int | None = None, flat_top=0.3):
    """Crossed knurling: small pyramids around a barrel whose axis is +Z."""
    if _shelf:
        return lathe([(radius - depth * 0.5, z0), (radius - depth * 0.5, z1)], segments=20, bevel=0)
    pitch = 2 * math.pi * radius / count
    rows = rows or max(1, round((z1 - z0) / pitch))
    dz = (z1 - z0) / (2 * rows)

    def point(u, v, r):
        a = u / count * 2 * math.pi
        return np.array([r * math.cos(a), r * math.sin(a), z0 + v * dz])

    quads = []
    for j in range(2 * rows + 1):
        for i in range(count):
            u = i + 0.5 * (j % 2)
            low, high = max(j - 1, 0), min(j + 1, 2 * rows)
            corners = [(u - 0.5, j), (u, low), (u + 0.5, j), (u, high)]
            base = [point(a, b, radius - depth) for a, b in corners]
            top = [point(u + (a - u) * flat_top, j + (b - j) * flat_top, radius) for a, b in corners]
            for k in range(4):
                m = (k + 1) % 4
                quads.append([base[k], base[m], top[m], top[k]])
            quads.append(top)
    quads = np.array(quads)
    normal = np.cross(quads[:, 2] - quads[:, 0], quads[:, 3] - quads[:, 1])
    size = np.linalg.norm(normal, axis=1)
    good = size > 1e-8
    return _soften(quads[good], normal[good] / size[good][:, None], 12)


def beehive(radius: float, height: float, steps=4, *, tip=0.32):
    """Profile of the stepped finger rest on levers, for turn(). Starts at z = 0."""
    out = [(radius, 0.0)]
    for i in range(steps):
        r0 = radius + (radius * tip - radius) * i / steps
        r1 = radius + (radius * tip - radius) * (i + 1) / steps
        z = height * (i + 1) / (steps + 1)
        out += [(r0, z), (r1 + (r0 - r1) * 0.25, z)]
    out += [(radius * tip, height), (0, height)]
    return out


def lever2d(a, ra: float, b, rb: float):
    """Outline of a lever: two round ends joined by straight sides."""
    return sg.Point(*a).buffer(ra, 24).union(sg.Point(*b).buffer(rb, 24)).convex_hull


def solid2d(shape, plane=Plane.XY):
    """A flat shape as a CAD sketch, for extruding into a solid."""
    faces = []
    for poly in getattr(shape, "geoms", [shape]):
        outer = Wire(Polyline(*[(x, y) for x, y in poly.exterior.coords[:-1]], close=True).edges())
        holes = [Wire(Polyline(*[(x, y) for x, y in ring.coords[:-1]], close=True).edges()) for ring in poly.interiors]
        faces.append(Face(outer, holes))
    out = Sketch() + faces if len(faces) > 1 else Sketch(faces[0].wrapped)
    return plane * out


def well(width: float, height: float, depth: float):
    """The inside of a box that is open toward +Z, for looking into a finder window. Its mouth is at z = 0."""
    x, y = width / 2, height / 2
    corners = {
        "back": [(-x, -y, -depth), (x, -y, -depth), (x, y, -depth), (-x, y, -depth)],
        "left": [(-x, -y, 0), (-x, -y, -depth), (-x, y, -depth), (-x, y, 0)],
        "right": [(x, -y, -depth), (x, -y, 0), (x, y, 0), (x, y, -depth)],
        "floor": [(-x, -y, 0), (x, -y, 0), (x, -y, -depth), (-x, -y, -depth)],
        "roof": [(-x, y, -depth), (x, y, -depth), (x, y, 0), (-x, y, 0)],
    }
    quads = np.array(list(corners.values()), float)
    normal = np.array([(0, 0, 1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)], float)
    v = quads.reshape(-1, 3)
    q = np.arange(len(v)).reshape(-1, 4)
    return _outward(v, np.repeat(normal, 4, 0), np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))


from strokes import brush, engraved  # noqa: E402,F401  lettering that belongs to the kit
