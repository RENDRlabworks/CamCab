"""
Turns the parts of a model into one mesh, bakes how much light reaches each spot and
writes the file the app loads.

Large surfaces get textures: the direction of open sky, how open it is, how bright the
parts in the way are, and how exposed the edges are, where paint wears first. Small parts carry openness per vertex.
"""

from __future__ import annotations

import gzip
import io
import json
import math
import multiprocessing as mp
import os
import re
import struct

import numba
import numpy as np
import xatlas
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene
from PIL import Image

from kit import HERE, Model

#: How far light is blocked from, in millimetres.
REACH = 55.0

#: Zones that never block light: lettering lies on a surface, glass lets light through.
def _blocks(zone: str) -> bool:
    return not zone.startswith(("ink", "glass", "mark"))


def _luminance(colour: str) -> float:
    channels = [int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c < 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _returns(surfaces) -> dict[str, float]:
    """How much light each surface returns, read from the table the app uses. "name@size*depth#rrggbb" is a variation of it."""
    table = (HERE.parent / "src/scene/photo/surfaces.ts").read_text()
    known = {name: (colour, rest) for name, colour, rest in re.findall(r'^  "?([\w-]+)"?: \{ colour: "#(\w{6})"(.*)\},$', table, re.M)}
    out = {}
    for full in surfaces:
        plain, _, other = full.partition("#")
        name = re.split(r"[@*]", plain)[0]
        if name not in known:
            raise KeyError(f"No surface called {name!r} in surfaces.ts")
        colour, rest = known[name]
        out[full] = _luminance(other or colour) + (0 if "metal: 1" in rest else 0.04)
    return out


# --------------------------------------------------------------------------
# Rays
# --------------------------------------------------------------------------


def _hemisphere(count: int) -> np.ndarray:
    """Evenly spread directions, denser toward the pole, so each one weighs the same."""
    i = np.arange(count) + 0.5
    r, a = np.sqrt(i / count), i * np.pi * (3 - np.sqrt(5))
    return np.column_stack([r * np.cos(a), r * np.sin(a), np.sqrt(np.maximum(1 - r * r, 0))])


def _frame(n):
    up = np.where(np.abs(n[:, 2:3]) < 0.9, np.array([[0.0, 0, 1]]), np.array([[1.0, 0, 0]]))
    x = np.cross(up, n)
    x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9)
    return x, np.cross(n, x)


_scene = None
_table = None
_bright = None


def _load(blockers, bright, table):
    """Every worker keeps its own copy of the scene."""
    global _scene, _table, _bright
    _scene = EmbreeScene()
    TriangleMesh(_scene, blockers)
    _table = table
    _bright = bright


def _sky(job):
    """Mean open direction (3), openness (1) and the brightness of what is in the way (1)."""
    p, n, rays, seed = job
    rng = np.random.default_rng(seed)
    x, y = _frame(n)
    spin = rng.uniform(0, 2 * np.pi, len(p))
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    x, y = x * c + y * s, y * c - x * s
    start = (p + n * 0.05).astype(np.float32)
    total, bent = np.zeros(len(p)), np.zeros((len(p), 3))
    near, glow = np.zeros(len(p)), np.zeros(len(p))
    for d in _hemisphere(rays):
        ray = x * d[0] + y * d[1] + n * d[2]
        found = _scene.run(start, ray.astype(np.float32), output=1)
        hit, what = found["tfar"], found["primID"]
        blocked = (what >= 0) & (hit < REACH)
        weight = blocked * np.clip(1 - hit / REACH, 0, 1)
        near += weight
        glow += weight * _bright[np.maximum(what, 0)]
        # Far blockers count for less, and a table below the item closes the lowest directions
        free = np.where(blocked, np.clip(hit / REACH, 0, 1) ** 1.5 * 0.7, 1.0)
        if _table is not None:
            down = ray[:, 1] < -0.02
            away = np.where(down, (p[:, 1] - _table) / np.maximum(-ray[:, 1], 0.02), 1e9)
            free = np.minimum(free, np.clip(away / 90.0, 0, 1) * 0.6 + 0.4)
        total += free
        bent += ray * free[:, None]
    bent /= np.maximum(np.linalg.norm(bent, axis=1, keepdims=True), 1e-9)
    return np.column_stack([bent, total / rays, np.where(near > 0.01, glow / np.maximum(near, 0.01), 0.3)])


def _edges(job):
    """How much of the inside is missing just below the surface: 0 on flats, 1 on sharp edges."""
    p, n, rays, seed = job
    size = 0.8
    rng = np.random.default_rng(seed)
    x, y = _frame(-n)
    spin = rng.uniform(0, 2 * np.pi, len(p))
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    x, y = x * c + y * s, y * c - x * s
    start = (p - n * 0.04).astype(np.float32)
    near = np.zeros(len(p))
    for d in _hemisphere(rays):
        ray = (x * d[0] + y * d[1] - n * d[2]).astype(np.float32)
        hit = _scene.run(start, ray, query="DISTANCE")
        near += (hit > 0) & (hit < size)
    return near / rays


def _spread(pool, work, p, n, rays, batch=20000):
    jobs = [(p[i : i + batch], n[i : i + batch], rays, i) for i in range(0, len(p), batch)]
    return np.concatenate(pool.map(work, jobs, chunksize=1)) if jobs else np.zeros(0)


# --------------------------------------------------------------------------
# Texture space
# --------------------------------------------------------------------------


@numba.njit(cache=True)
def _paint(uv, tri, pos, nor, size, out_p, out_n, mask):
    for t in range(len(tri)):
        a, b, c = tri[t]
        ax, ay = uv[a]
        bx, by = uv[b]
        cx, cy = uv[c]
        area = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(area) < 1e-12:
            continue
        x0, x1 = max(int(min(ax, bx, cx) - 1.5), 0), min(int(max(ax, bx, cx) + 1.5), size - 1)
        y0, y1 = max(int(min(ay, by, cy) - 1.5), 0), min(int(max(ay, by, cy) + 1.5), size - 1)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + 0.5, y + 0.5
                wb = ((px - ax) * (cy - ay) - (cx - ax) * (py - ay)) / area
                wc = ((bx - ax) * (py - ay) - (px - ax) * (by - ay)) / area
                wa = 1 - wb - wc
                inside = wa >= 0 and wb >= 0 and wc >= 0
                if not inside:
                    # A one texel skirt, so edges do not pick up the empty colour
                    if mask[y, x] == 2:
                        continue
                    wa, wb, wc = max(wa, 0.0), max(wb, 0.0), max(wc, 0.0)
                    s = wa + wb + wc
                    wa, wb, wc = wa / s, wb / s, wc / s
                    qx, qy = wa * ax + wb * bx + wc * cx, wa * ay + wb * by + wc * cy
                    if (qx - px) ** 2 + (qy - py) ** 2 > 2.3:
                        continue
                for k in range(3):
                    out_p[y, x, k] = wa * pos[a, k] + wb * pos[b, k] + wc * pos[c, k]
                    out_n[y, x, k] = wa * nor[a, k] + wb * nor[b, k] + wc * nor[c, k]
                mask[y, x] = 2 if inside else 1


@numba.njit(cache=True, parallel=True)
def _calm(img, mask, pos, nor, reach):
    """Blurs noise between texels that lie next to each other on the same surface."""
    h, w, channels = img.shape
    out = img.copy()
    for y in numba.prange(h):
        total = np.zeros(channels)
        for x in range(w):
            if mask[y, x] == 0:
                continue
            total[:] = 0
            weight = 0.0
            for j in range(max(y - 3, 0), min(y + 4, h)):
                for i in range(max(x - 3, 0), min(x + 4, w)):
                    if mask[j, i] == 0:
                        continue
                    d = 0.0
                    dot = 0.0
                    for k in range(3):
                        d += (pos[j, i, k] - pos[y, x, k]) ** 2
                        dot += nor[j, i, k] * nor[y, x, k]
                    if d > reach * reach or dot < 0.92:
                        continue
                    g = np.exp(-((i - x) ** 2 + (j - y) ** 2) / 5.0)
                    for k in range(channels):
                        total[k] += img[j, i, k] * g
                    weight += g
            for k in range(channels):
                out[y, x, k] = total[k] / weight
    return out


@numba.njit(cache=True, parallel=True)
def _iron(img, mask, pos, nor, step):
    """
    A wider blur over flat ground, for the clouds that are left and would show on chrome. It
    stops at every real change in light. Channel 3 is how open the sky is.
    """
    h, w, channels = img.shape
    out = img.copy()
    tap = np.array([0.0625, 0.25, 0.375, 0.25, 0.0625])
    for y in numba.prange(h):
        total = np.zeros(channels)
        for x in range(w):
            if mask[y, x] == 0:
                continue
            total[:] = 0
            weight = 0.0
            for b in range(-2, 3):
                j = y + b * step
                if j < 0 or j >= h:
                    continue
                for a in range(-2, 3):
                    i = x + a * step
                    if i < 0 or i >= w or mask[j, i] == 0:
                        continue
                    far = 0.0
                    rise = 0.0
                    dot = 0.0
                    turn = 0.0
                    for k in range(3):
                        gap = pos[j, i, k] - pos[y, x, k]
                        far += gap * gap
                        rise += gap * nor[y, x, k]
                        dot += nor[j, i, k] * nor[y, x, k]
                        turn += img[j, i, k] * img[y, x, k]
                    if far > 64.0 or abs(rise) > 0.4 or dot < 0.96:
                        continue
                    change = (img[j, i, 3] - img[y, x, 3]) / 0.08
                    g = tap[a + 2] * tap[b + 2] * np.exp(-change * change - max(1.0 - turn, 0.0) / 0.02)
                    for k in range(channels):
                        total[k] += img[j, i, k] * g
                    weight += g
            for k in range(channels):
                out[y, x, k] = total[k] / weight
    return out


@numba.njit(cache=True)
def _bleed(img, mask, steps):
    """Grows the painted area outward, so smaller mipmaps stay clean."""
    h, w, channels = img.shape
    for _ in range(steps):
        grown = mask.copy()
        for y in range(h):
            for x in range(w):
                if mask[y, x]:
                    continue
                count = 0
                for j, i in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= j < h and 0 <= i < w and mask[j, i]:
                        if count == 0:
                            img[y, x] = 0
                        img[y, x] += img[j, i]
                        count += 1
                if count:
                    img[y, x] /= count
                    grown[y, x] = 1
        mask[:] = grown


def _unwrap(parts, size, padding):
    """Lays every surface out flat, at one scale, on a single square page."""
    charts = xatlas.ChartOptions()
    charts.max_iterations = 1
    charts.max_cost = 4.0
    pack = xatlas.PackOptions()
    # The page comes out a little larger than asked for and is scaled to fit
    pack.resolution = size
    pack.padding = padding
    pack.bilinear = True
    pack.create_image = False
    box = xatlas.Atlas()
    for p in parts:
        box.add_mesh(p.v.astype(np.float32), p.f.astype(np.uint32), p.n.astype(np.float32))
    box.generate(charts, pack)
    if box.atlas_count != 1:
        raise RuntimeError(f"The surfaces need {box.atlas_count} pages")
    return [box[i] for i in range(len(parts))], np.array([1.0, 1.0]) * max(box.width, box.height) / size


# --------------------------------------------------------------------------
# Baking
# --------------------------------------------------------------------------


def bake(model: Model, size: int, rays: int) -> dict:
    """One mesh with everything the app needs. size is the texture's width in pixels."""
    zones = list(model.zones)
    atlas = [p for p in model.parts if p.shade == "atlas" and _blocks(p.zone)]
    point = [p for p in model.parts if not (p.shade == "atlas" and _blocks(p.zone))]
    solid = [p for p in model.parts if _blocks(p.zone)]
    blockers = np.concatenate([p.v[p.f] for p in solid]).astype(np.float32)
    returns = _returns(model.zones.values())
    bright = np.concatenate([np.full(len(p.f), returns[model.zones[p.zone]]) for p in solid])
    floor = float(blockers[..., 1].min())

    def gather(parts, laid=None):
        V, N, F, Z, T, U, base = [], [], [], [], [], [], 0
        for i, p in enumerate(parts):
            keep, f, uv = laid[i] if laid else (np.arange(len(p.v)), p.f, np.zeros((len(p.v), 2)))
            V.append(p.v[keep]), N.append(p.n[keep]), F.append(f.astype(np.int64) + base), U.append(uv)
            Z.append(np.full(len(keep), zones.index(p.zone)))
            T.append(_marks(p)[keep])
            base += len(keep)
        if not V:
            return [np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3), int), np.zeros(0, int), np.zeros((0, 4)), np.zeros((0, 2))]
        return [np.concatenate(a) for a in (V, N, F, Z, T, U)]

    laid, shrink = _unwrap(atlas, size, 4 if size >= 512 else 3)
    V, N, F, Z, T, uv = gather(atlas, laid)
    uv = uv / shrink
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    pos, nor = np.zeros((size, size, 3)), np.zeros((size, size, 3))
    mask = np.zeros((size, size), np.uint8)
    _paint(uv * size, F.astype(np.int64), V, N, size, pos, nor, mask)
    live = mask > 0
    p, n = pos[live], nor[live]
    n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    nor[live] = n

    PV, PN, PF, PZ, PT, _ = gather(point)
    with mp.Pool(os.cpu_count(), _load, (blockers, bright, floor)) as pool:
        sky = _spread(pool, _sky, p, n, rays)
        edge = _spread(pool, _edges, p, n, 16)
        spots = _spread(pool, _sky, PV, PN, max(rays // 2, 16)) if len(PV) else np.zeros((0, 5))

    field = np.zeros((size, size, 6))
    field[live, :5], field[live, 5] = sky, edge
    field = _calm(field, mask, pos, nor, 4.0)
    for step in (2, 4, 6) if size >= 512 else (1, 2):
        field[..., :3] /= np.maximum(np.linalg.norm(field[..., :3], axis=2, keepdims=True), 1e-9)
        edges = field[..., 5].copy()
        field = _iron(field, mask, pos, nor, step)
        field[..., 5] = edges
    field[..., :3] /= np.maximum(np.linalg.norm(field[..., :3], axis=2, keepdims=True), 1e-9)
    grown = mask.copy()
    _bleed(field, grown, 6)
    field[grown == 0] = (0, 0, 1, 1, 0.3, 0)

    # Glass and inks on glass do not need shading of their own
    openness = np.concatenate([np.ones(len(V)), np.where([zones[z].startswith("glass") for z in PZ], 1.0, np.minimum(spots[:, 3], 0.995))]) if len(PV) else np.ones(len(V))
    return dict(
        v=np.concatenate([V, PV]),
        n=np.concatenate([N, PN / np.maximum(np.linalg.norm(PN, axis=1, keepdims=True), 1e-9)]) if len(PV) else N,
        f=np.concatenate([F, PF + len(V)]) if len(PV) else F,
        zone=np.concatenate([Z, PZ]),
        turn=np.concatenate([T, PT]),
        open=openness,
        bounce=np.concatenate([np.full(len(V), 0.3), spots[:, 4]]) if len(PV) else np.full(len(V), 0.3),
        uv=np.concatenate([uv, np.zeros((len(PV), 2))]),
        field=field,
    )


def _marks(part):
    """Direction and strength of the rings left by a lathe."""
    out = np.zeros((len(part.v), 4))
    if part.turned:
        at, axis, strength = part.turned
        around = np.cross(axis, part.v - at)
        size = np.linalg.norm(around, axis=1, keepdims=True)
        out[:, :3] = around / np.maximum(size, 1e-6)
        out[:, 3] = strength * (size[:, 0] > 0.05)
    return out


# --------------------------------------------------------------------------
# The file
# --------------------------------------------------------------------------


def _octahedral(n):
    """Two numbers from 0 to 1 per direction."""
    n = n / np.abs(n).sum(1, keepdims=True)
    xy = n[:, :2].copy()
    below = n[:, 2] < 0
    sign = np.where(xy >= 0, 1.0, -1.0)
    xy[below] = ((1 - np.abs(n[:, [1, 0]])) * sign)[below]
    return xy * 0.5 + 0.5


def _reorder(f, count):
    """Vertices in the order triangles first use them, so neighbours sit together."""
    flat = f.ravel()
    _, first = np.unique(flat, return_index=True)
    order = flat[np.sort(first)]
    place = np.full(count, -1)
    place[order] = np.arange(len(order))
    return order, place[f]


def _delta(values, bits=16):
    """Differences between neighbours, folded to small positive numbers, low bytes first."""
    out = b""
    for column in values.reshape(len(values), -1).T:
        d = np.diff(column.astype(np.int64), prepend=0)
        wrap = 1 << bits
        d = (d + wrap // 2) % wrap - wrap // 2
        z = np.where(d >= 0, d * 2, -d * 2 - 1).astype(np.uint32)
        for shift in range(0, bits, 8):
            out += ((z >> shift) & 255).astype(np.uint8).tobytes()
    return out


def _indices(f):
    """Triangles as distances below the highest vertex seen so far: mostly tiny numbers."""
    flat = f.ravel().astype(np.int64)
    high = np.maximum.accumulate(np.concatenate([[-1], flat]))[:-1] + 1
    d = (high - flat).astype(np.uint32)
    return b"".join(((d >> s) & 255).astype(np.uint8).tobytes() for s in (0, 8, 16))


def _webp(tiles, quality):
    """Grey tiles stacked into one picture. Colour would lose detail when compressed."""
    out = io.BytesIO()
    Image.fromarray(np.clip(tiles * 255 + 0.5, 0, 255).astype(np.uint8), "L").convert("RGB").save(out, "WEBP", quality=quality, method=6)
    return out.getvalue()


def write(path, baked: dict, meta: dict, quality=82):
    """
    A header in JSON, the geometry packed with gzip, then two pictures:
    open sky, worn edges and light from neighbouring parts at full size, and the open
    direction at half size.
    """
    order, f = _reorder(baked["f"], len(baked["v"]))
    v = baked["v"][order]
    low, high = v.min(0), v.max(0)
    span = np.maximum(high - low, 1e-6)
    fields = [
        _delta(np.round((v - low) / span * 65535)),
        _delta(np.round(_octahedral(baked["n"][order]) * 4095)),
        _delta(np.round(np.clip(baked["uv"][order], 0, 1) * 8191)),
        _delta(np.column_stack([baked["zone"][order], np.round(baked["open"][order] * 255), np.round(baked["bounce"][order] * 255)]), 8),
        _delta(np.round(baked["turn"][order] * 127 + 128), 8),
        _indices(f),
    ]
    body = gzip.compress(b"".join(fields), 9, mtime=0)
    field = baked["field"]
    size = len(field)
    half = field.reshape(size // 2, 2, size // 2, 2, 6).mean((1, 3))
    direction = half[..., :3] / np.maximum(np.linalg.norm(half[..., :3], axis=2, keepdims=True), 1e-9) * 0.5 + 0.5
    shade = _webp(np.concatenate([field[..., 3], field[..., 5], field[..., 4]]), quality)
    bent = _webp(np.concatenate([direction[..., k] for k in range(3)]), quality)
    head = json.dumps(
        {
            **meta,
            "low": [round(float(x), 4) for x in low],
            "high": [round(float(x), 4) for x in high],
            "vertices": len(v),
            "triangles": len(f),
            "size": size,
            "parts": [len(body), len(shade), len(bent)],
        },
        separators=(",", ":"),
    ).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as out:
        out.write(struct.pack("<4sI", b"CAM1", len(head)) + head + body + shade + bent)
    return dict(vertices=len(v), triangles=len(f), geometry=len(body), shade=len(shade), bent=len(bent))
