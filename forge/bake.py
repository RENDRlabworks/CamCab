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
from dataclasses import replace

import numba
import numpy as np
import xatlas
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene
from PIL import Image
from scipy.spatial import cKDTree

from kit import HERE, Model
from unroll import coded, unroll

#: How far light is blocked from, in millimetres.
REACH = 55.0

#: From how many sides a finished model is looked at to find the surfaces that show.
VIEWS = 96

#: Zones that never block light: lettering lies on a surface, glass lets light through.
def _blocks(zone: str) -> bool:
    return not zone.startswith(("ink", "glass", "mark"))


def _luminance(colour: str) -> float:
    channels = [int(colour[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c < 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _returns(surfaces) -> tuple[dict[str, float], dict[str, bool]]:
    """
    How much light each surface returns, and whether it is smooth bright metal or glossy lacquer. Read from the table the app uses.
    "name@size*depth~shine#rrggbb" is a variation of it.
    """
    table = (HERE.parent / "src/scene/photo/surfaces.ts").read_text()
    known = {name: (colour, rest) for name, colour, rest in re.findall(r'^  "?([\w-]+)"?: \{ colour: "#(\w{6})"(.*)\},$', table, re.M)}
    out, shiny = {}, {}
    for full in surfaces:
        plain, _, other = full.partition("#")
        name = re.split(r"[@*~]", plain)[0]
        if name not in known:
            raise KeyError(f"No surface called {name!r} in surfaces.ts")
        colour, rest = known[name]
        out[full] = _luminance(other or colour) + (0 if "metal: 1" in rest else 0.04)
        lacquer = re.search(r"coatRough: (0?\.\d+)", rest)
        shiny[full] = (out[full] > 0.2 and ("grain:" not in rest or '"satin"' in rest or '"cast"' in rest)) or (lacquer is not None and float(lacquer[1]) < 0.1)
    return out, shiny


def _coverings(meta) -> list[int]:
    """Zones that carry a pressed pattern without being metal, in any finish. Their vertices store a place on the sheet."""
    table = (HERE.parent / "src/scene/photo/surfaces.ts").read_text()
    pressed = set(re.findall(r'^  "?([\w-]+)"?: \{ (?!.*metal: (?:1|0\.[5-9]))(?=.*grain: ).*\},$', table, re.M))
    names = [{s} | {f[z] for f in meta["finishes"].values() if z in f} for z, s in zip(meta["zones"], meta["surfaces"])]
    return [i for i, all_ in enumerate(names) if any(re.split(r"[@*~#]", s)[0] in pressed for s in all_)]


def _wearing(meta) -> list[int]:
    """Zones whose paint is worn from the edges. Their vertices store how close they are to the crest of one."""
    table = (HERE.parent / "src/scene/photo/surfaces.ts").read_text()
    worn = set(re.findall(r'^  "?([\w-]+)"?: \{ .*wear: .*\},$', table, re.M))
    return [i for i, s in enumerate(meta["surfaces"]) if re.split(r"[@*~#]", s)[0] in worn]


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
    """Mean open direction (3), openness (1), the brightness of what is in the way (1) and how much of it is seen from the inside (1)."""
    p, n, rays, seed = job
    rng = np.random.default_rng(seed)
    x, y = _frame(n)
    spin = rng.uniform(0, 2 * np.pi, len(p))
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    x, y = x * c + y * s, y * c - x * s
    start = (p + n * 0.05).astype(np.float32)
    total, bent = np.zeros(len(p)), np.zeros((len(p), 3))
    near, glow, within = np.zeros(len(p)), np.zeros(len(p)), np.zeros(len(p))
    for d in _hemisphere(rays):
        ray = x * d[0] + y * d[1] + n * d[2]
        found = _scene.run(start, ray.astype(np.float32), output=1)
        hit, what = found["tfar"], found["primID"]
        blocked = (what >= 0) & (hit < REACH)
        weight = blocked * np.clip(1 - hit / REACH, 0, 1)
        near += weight
        glow += weight * _bright[np.maximum(what, 0)]
        within += (what >= 0) & ((found["Ng"] * ray).sum(1) > 0)
        # Far blockers count for less, and a table below the item closes the lowest directions
        free = np.where(blocked, np.clip(hit / REACH, 0, 1) ** 1.5 * 0.7, 1.0)
        if _table is not None:
            down = ray[:, 1] < -0.02
            away = np.where(down, (p[:, 1] - _table) / np.maximum(-ray[:, 1], 0.02), 1e9)
            free = np.minimum(free, np.clip(away / 90.0, 0, 1) * 0.6 + 0.4)
        total += free
        bent += ray * free[:, None]
    bent /= np.maximum(np.linalg.norm(bent, axis=1, keepdims=True), 1e-9)
    return np.column_stack([bent, total / rays, np.where(near > 0.01, glow / np.maximum(near, 0.01), 0.3), within / rays])


def _shown(job):
    """Which spots see the open in at least one direction."""
    p, n, rays, seed = job
    rng = np.random.default_rng(seed)
    x, y = _frame(n)
    spin = rng.uniform(0, 2 * np.pi, len(p))
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    x, y = x * c + y * s, y * c - x * s
    start = (p + n * 0.03).astype(np.float32)
    left = np.arange(len(p))
    for d in _hemisphere(rays):
        if not len(left):
            break
        ray = x[left] * d[0] + y[left] * d[1] + n[left] * d[2]
        left = left[_scene.run(start[left], ray.astype(np.float32), query="OCCLUDED") >= 0]
    out = np.ones(len(p), bool)
    out[left] = False
    return out


def _views(job):
    """Which faces somebody walking around the model gets to see, from one direction after another."""
    low, high, first, step = job
    middle, far = (low + high) / 2, np.linalg.norm(high - low)
    rng = np.random.default_rng(first)
    out = []
    for i in range(first, VIEWS, 8):
        # Spread evenly over a sphere
        up = 1 - (2 * i + 1) / VIEWS
        side, turn = math.sqrt(1 - up * up), i * math.pi * (3 - math.sqrt(5))
        d = np.array([[side * math.cos(turn), up, side * math.sin(turn)]])
        x, y = _frame(d)
        grid = np.arange(-far / 2, far / 2, step)
        u, v = np.meshgrid(grid, grid)
        spot = middle + (u.reshape(-1, 1) + rng.uniform(0, step)) * x + (v.reshape(-1, 1) + rng.uniform(0, step)) * y
        # Only rays that enter the box around the model
        with np.errstate(divide="ignore", invalid="ignore"):
            t0, t1 = (low - spot) / d, (high - spot) / d
        near, last = np.nanmax(np.minimum(t0, t1), 1), np.nanmin(np.maximum(t0, t1), 1)
        spot = (spot[near < last] + d * far).astype(np.float32)
        out.append(np.unique(_scene.run(spot, np.repeat(-d, len(spot), 0).astype(np.float32))))
    return np.unique(np.concatenate(out))


def _halve(p, sides):
    """
    Cuts the marked sides of faces in half. Every face at that edge is cut with it, also
    across a crease, where both have points of their own, so no gaps open. Returns the part
    and which face each new one came from.
    """
    v, n, f, uv = p.v, p.n, p.f, p.uv
    pairs = np.stack([f, np.roll(f, -1, 1)], axis=2).reshape(-1, 2)
    spot = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].reshape(-1)
    where = np.sort(spot[pairs], axis=1)
    where = where[:, 0] * (len(v) + 1) + where[:, 1]
    cut = np.isin(where, where[sides.reshape(-1)])
    own, back = np.unique(np.sort(pairs[cut], axis=1), axis=0, return_inverse=True)
    a, b = own.T
    turn = n[a] + n[b]
    middle = np.full(len(pairs), -1)
    middle[cut] = len(v) + back.reshape(-1)
    v = np.concatenate([v, (v[a] + v[b]) / 2])
    n = np.concatenate([n, turn / np.maximum(np.linalg.norm(turn, axis=1, keepdims=True), 1e-9)])
    uv = np.concatenate([uv, (uv[a] + uv[b]) / 2])
    m, cut = middle.reshape(-1, 3), cut.reshape(-1, 3)
    every = np.arange(len(f))
    out, source = [f[~cut.any(1)]], [every[~cut.any(1)]]

    def add(rows, *corners):
        out.append(np.column_stack(corners))
        source.append(rows)

    # Turn each face until its whole sides come last, then there is one pattern for each count
    for r in range(3):
        g, h, c = np.roll(f, -r, 1), np.roll(m, -r, 1), np.roll(cut, -r, 1)
        one = every[c[:, 0] & ~c[:, 1] & ~c[:, 2]]
        (A, B, C), x = g[one].T, h[one, 0]
        add(one, A, x, C)
        add(one, x, B, C)
        two = every[c[:, 0] & c[:, 1] & ~c[:, 2]]
        (A, B, C), x, y = g[two].T, h[two, 0], h[two, 1]
        short = np.linalg.norm(v[A] - v[y], axis=1) < np.linalg.norm(v[x] - v[C], axis=1)
        add(two, x, B, y)
        add(two, A, x, np.where(short, y, C))
        add(two, np.where(short, A, x), y, C)
    whole = every[cut.all(1)]
    (A, B, C), (x, y, z) = f[whole].T, m[whole].T
    for corners in ((A, x, z), (x, B, y), (z, y, C), (x, y, z)):
        add(whole, *corners)
    return replace(p, v=v, n=n, f=np.concatenate(out), uv=uv), np.concatenate(source)


def _beside(p, keep):
    """A small face that touches one that shows stays too, as a sliver of it may show as well."""
    a, b, c = (p.v[p.f[:, k]] for k in range(3))
    small = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 < 4
    spot = np.unique(np.round(p.v, 4), axis=0, return_inverse=True)[1].reshape(-1)[p.f]
    near = np.zeros(len(p.v) + 1, bool)
    near[spot[keep]] = True
    return keep | (small & near[spot].any(1))


def _strip(pool, parts, longest):
    """
    Drops what nobody can see: the insides of walls, and whatever lies buried in another part.
    A face that is hidden in part is cut up first, until its pieces are about this long.
    """
    rng = np.random.default_rng(7)

    def look(p, which, turns):
        """How many of a few spots on each face see the open, and how many were tried."""
        corners = p.v[p.f[which]]
        a, b = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
        normal = np.cross(a, b)
        area = np.linalg.norm(normal, axis=1) / 2
        normal /= np.maximum(2 * area, 1e-12)[:, None]
        tries = np.clip(area * 3, 8, turns).astype(int)
        row = np.repeat(np.arange(len(which)), tries)
        u = rng.uniform(size=(len(row), 2))
        u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u)
        spot = corners[row, 0] + a[row] * u[:, :1] + b[row] * u[:, 1:]
        return np.bincount(row, _spread(pool, _shown, spot, normal[row], 48), len(which)), tries

    def cut(p, state):
        """Looks at every new face and cuts up those that are open in part. 0 is new, 1 open, 2 hidden, 3 open in part."""
        for _ in range(8):
            new = np.flatnonzero(state == 0)
            if len(new):
                open_, tries = look(p, new, 400)
                state[new] = np.where(open_ == 0, 2, np.where(open_ == tries, 1, 3))
            length = np.linalg.norm(p.v[p.f] - p.v[np.roll(p.f, -1, 1)], axis=2)
            sides = (state == 3)[:, None] & (length > longest)
            if p.shade != "atlas" or not sides.any():
                break
            p, source = _halve(p, sides)
            changed = np.bincount(source, minlength=len(state))[source] > 1
            state = np.where(changed & (state[source] == 3), 0, state[source])
        return p, state

    done = [cut(p, np.zeros(len(p.f), int)) if _blocks(p.zone) else (p, np.ones(len(p.f), int)) for p in parts]
    # Look at the whole from all around as well, for spots that show and were missed
    solid = [i for i, (p, _) in enumerate(done) if _blocks(p.zone)]
    for again in (True, False):
        corners = np.concatenate([done[i][0].v[done[i][0].f] for i in solid]).astype(np.float32)
        low, high = corners.min((0, 1)).astype(float), corners.max((0, 1)).astype(float)
        with mp.Pool(os.cpu_count(), _load, (corners, None, None)) as other:
            seen = np.concatenate(other.map(_views, [(low, high, i, 0.45) for i in range(8)], chunksize=1))
        found = np.zeros(len(corners) + 1, bool)
        found[seen[seen >= 0]] = True
        at = 0
        for i in solid:
            p, state = done[i]
            saved = found[at : at + len(p.f)] & (state == 2)
            at += len(p.f)
            done[i] = cut(p, np.where(saved, 3, state)) if again else (p, np.where(saved, 3, state))
    done = [(p, _beside(p, state != 2)) for p, state in done]
    for p, keep in done:
        if keep.any():
            f = p.f[keep]
            used = np.unique(f)
            order = np.full(len(p.v), -1)
            order[used] = np.arange(len(used))
            yield replace(p, v=p.v[used], n=p.n[used], f=order[f], uv=None if p.uv is None else p.uv[used], dim=None if p.dim is None else p.dim[used])


def _edges(job):
    """How much of the inside is missing just below the surface: 0 on flats, 1 on sharp edges."""
    p, n, rays, seed = job
    size = 1.6
    rng = np.random.default_rng(seed)
    x, y = _frame(-n)
    spin = rng.uniform(0, 2 * np.pi, len(p))
    c, s = np.cos(spin)[:, None], np.sin(spin)[:, None]
    x, y = x * c + y * s, y * c - x * s
    start = (p - n * 0.04).astype(np.float32)
    near = np.zeros(len(p))
    for d in _hemisphere(rays):
        ray = (x * d[0] + y * d[1] - n * d[2]).astype(np.float32)
        found = _scene.run(start, ray, output=1)
        # Other parts inside do not count, only the way out, and not through the far side of a thin plate
        side = found["Ng"] / np.maximum(np.linalg.norm(found["Ng"], axis=1, keepdims=True), 1e-12)
        out = np.flatnonzero((found["primID"] >= 0) & (found["tfar"] < size) & ((side * ray).sum(1) > 0) & ((side * n).sum(1) > -0.35))
        if not len(out):
            continue
        # Nor does a way out that leads into the next part, across a seam
        beyond = _scene.run(start[out] + ray[out] * (found["tfar"][out, None] + 0.003), ray[out], output=1)
        near[out] += ~((beyond["primID"] >= 0) & (beyond["tfar"] < 0.4) & ((beyond["Ng"] * ray[out]).sum(1) < 0))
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


def _place(uv, faces, v, n, size):
    """The spot on the model that each texel shows, the way it faces, and which texels are in use: 1 beside a surface, 2 on it."""
    pos, nor = np.zeros((size, size, 3)), np.zeros((size, size, 3))
    mask = np.zeros((size, size), np.uint8)
    _paint(uv * size, faces.astype(np.int64), v, n, size, pos, nor, mask)
    nor /= np.maximum(np.linalg.norm(nor, axis=2, keepdims=True), 1e-9)
    return pos, nor, mask


@numba.njit(cache=True, parallel=True)
def _calm(img, mask, pos, nor, reach):
    """
    Evens out noise between texels that lie next to each other on the same surface. Near the
    edge of a piece most neighbours lie to one side. The average then follows the slope of
    the light, or two pieces of one plate would not meet at the same level.
    """
    h, w, channels = img.shape
    out = img.copy()
    for y in numba.prange(h):
        total, along, down = np.zeros(channels), np.zeros(channels), np.zeros(channels)
        low, high = np.zeros(channels), np.zeros(channels)
        for x in range(w):
            if mask[y, x] == 0:
                continue
            total[:], along[:], down[:] = 0, 0, 0
            low[:], high[:] = img[y, x], img[y, x]
            weight = a = b = aa = ab = bb = 0.0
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
                    p, q = i - x, j - y
                    g = np.exp(-(p * p + q * q) / 5.0)
                    weight += g
                    a, b, aa, ab, bb = a + g * p, b + g * q, aa + g * p * p, ab + g * p * q, bb + g * q * q
                    for k in range(channels):
                        one = img[j, i, k]
                        total[k] += g * one
                        along[k] += g * one * p
                        down[k] += g * one * q
                        low[k], high[k] = min(low[k], one), max(high[k], one)
            a, b = a / weight, b / weight
            aa, bb, ab = aa / weight - a * a + 0.3, bb / weight - b * b + 0.3, ab / weight - a * b
            size = aa * bb - ab * ab
            for k in range(channels):
                mean = total[k] / weight
                p, q = along[k] / weight - mean * a, down[k] / weight - mean * b
                level = mean - ((p * bb - q * ab) * a + (q * aa - p * ab) * b) / size
                out[y, x, k] = min(max(level, low[k]), high[k])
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


def _unwrap(parts, size):
    """
    Lays every surface out flat, at one scale, on a single square page. For each part: which
    of its points to use, the faces, and where the points lie, from 0 to 1. Parts that were
    laid out before are only packed again. Also returns how many millimetres the page is wide.
    """
    charts = xatlas.ChartOptions()
    charts.max_iterations = 1
    charts.max_cost = 4.0
    pack = xatlas.PackOptions()
    # The page comes out a little larger than asked for and is scaled to fit
    pack.resolution = size
    pack.padding = 2
    pack.bilinear = True
    pack.create_image = False
    box = xatlas.Atlas()
    # It reads these only once all are in, and takes two at the same address for copies, so they must stay in memory
    held = [None if p.uv is None else (p.uv.astype(np.float32), p.f.astype(np.uint32)) for p in parts]
    for p, flat in zip(parts, held):
        if flat is None:
            box.add_mesh(p.v.astype(np.float32), p.f.astype(np.uint32), p.n.astype(np.float32))
        else:
            box.add_uv_mesh(*flat)
    box.generate(charts, pack)
    del held
    if box.atlas_count != 1:
        raise RuntimeError(f"The surfaces need {box.atlas_count} pages")
    page = np.array([box.width, box.height])
    laid = [box[i] for i in range(len(parts))]
    return [(keep, f, uv * page / page.max()) for keep, f, uv in laid], page.max() / box.texels_per_unit


# --------------------------------------------------------------------------
# Baking
# --------------------------------------------------------------------------


def bake(model: Model, size: int, rays: int, extra: int = 0, longest: float | None = None) -> dict:
    """
    One mesh with everything the app needs. size is the texture's width in pixels, rays how
    many are sent out for each of them, and extra how many more for bright metal beside
    something that shades it. With longest, hidden surfaces are left out, see _strip.
    """
    zones = list(model.zones)
    solid = [p for p in model.parts if _blocks(p.zone)]
    blockers = np.concatenate([p.v[p.f] for p in solid]).astype(np.float32)
    returns, shiny = _returns(model.zones.values())
    bright = np.concatenate([np.full(len(p.f), returns[model.zones[p.zone]]) for p in solid])
    floor = float(blockers[..., 1].min())
    with mp.Pool(os.cpu_count(), _load, (blockers, bright, floor)) as pool:
        parts = model.parts
        if longest:
            # Laid out while still whole, as small pieces would each end up on their own
            atlas = [p for p in parts if p.shade == "atlas" and _blocks(p.zone)]
            laid, wide = _unwrap(atlas, size)
            whole = {id(p): replace(p, v=p.v[keep], n=p.n[keep], f=f.astype(np.int64), uv=uv * wide) for p, (keep, f, uv) in zip(atlas, laid)}
            parts = list(_strip(pool, [whole.get(id(p), p) for p in parts], longest))
        return _bake(pool, zones, parts, [shiny[s] for s in model.zones.values()], size, rays, extra)


def _bake(pool, zones, parts, shiny, size, rays, extra):
    atlas = [p for p in parts if p.shade == "atlas" and _blocks(p.zone)]
    point = [p for p in parts if not (p.shade == "atlas" and _blocks(p.zone))]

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

    V, N, F, Z, T, uv = gather(atlas, _unwrap(atlas, size)[0])
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    pos, nor, mask = _place(uv, F, V, N, size)
    live = mask > 0
    # Every texel is an average over a few spots, or thin grooves would turn into dashes
    fine = 2 if size >= 512 else 4
    where, facing, own = _place(uv, F, V, N, size * fine)
    y, x = np.nonzero(own)
    texel, inside = y // fine * size + x // fine, own[y, x] == 2
    # Spots beside the surface only count where a texel has no others
    whole = np.zeros(size * size, bool)
    whole[texel[inside]] = True
    use = (inside | ~whole[texel]) & live.reshape(-1)[texel]
    y, x, texel = y[use], x[use], texel[use]
    bare = np.flatnonzero(live.reshape(-1) & (np.bincount(texel, minlength=size * size) == 0))
    texel = np.concatenate([texel, bare])
    where = np.concatenate([where[y, x], pos.reshape(-1, 3)[bare]])
    facing = np.concatenate([facing[y, x], nor.reshape(-1, 3)[bare]])
    # At borders a texel has fewer spots, which are then tried more than once
    _, first, count = np.unique(texel, return_index=True, return_counts=True)
    again = np.repeat(first, fine**2 - count)
    texel, where, facing = (np.concatenate([a, a[again]]) for a in (texel, where, facing))

    def look(work, chosen, rays):
        """
        Averages of what the spots of the chosen texels see, with this many rays for each texel.
        A spot that lies buried in another part only counts where a texel has no others.
        """
        k = chosen.reshape(-1)[texel]
        got = _spread(pool, work, where[k], facing[k], max(rays // fine**2, 4), batch=50000)
        got = got.reshape(len(got), -1)
        good = got[:, -1] < 0.5 if work is _sky else np.ones(len(got), bool)
        weight = good | (np.bincount(texel[k], good, size * size) == 0)[texel[k]]
        count = np.maximum(np.bincount(texel[k], weight, size * size), 1)
        out = np.stack([np.bincount(texel[k], got[:, c] * weight, size * size) / count for c in range(got.shape[1])], 1)
        return out.reshape(size, size, -1)[chosen]

    PV, PN, PF, PZ, PT, _ = gather(point)
    field, buried = np.zeros((size, size, 6)), np.zeros((size, size), bool)
    seen = look(_sky, live, rays)
    field[live, :5], field[live, 5:], buried[live] = seen[:, :5], look(_edges, live, 16), seen[:, 5] >= 0.5
    spots = _corners(pool, PV, PN, PF, max(rays // 2, 16)) if len(PV) else np.zeros((0, 5))
    calm = np.concatenate([np.full(len(p.v), p.shade == "calm") for p in point] or [np.zeros(0, bool)])
    if calm.any():
        spots[calm] = _evened(PV[calm], spots[calm], 1.0)
    if len(PV):
        spots[:, 3:] *= np.concatenate([np.ones(len(p.v)) if p.dim is None else p.dim for p in point])[:, None]
    if extra:
        # What reflects sharply shows every error. Where something stands in its light, look again, harder
        plain = _place(uv, F, np.repeat(np.array(shiny, float)[Z][:, None], 3, 1), N, size)[0][..., 0] > 0.5
        again = plain & (field[..., 3] > 0.03) & (field[..., 3] < 0.96)
        if again.any():
            field[again, :5] = (field[again, :5] * rays + look(_sky, again, extra)[:, :5] * extra) / (rays + extra)
    field[live, :3] /= np.maximum(np.linalg.norm(field[live, :3], axis=1, keepdims=True), 1e-9)
    # What lies buried in another part is dark, and must not leak into what shows beside it
    open_ = np.where(buried, 0, mask).astype(np.uint8)
    field = _calm(field, open_, pos, nor, 4.0)
    # With few rays the clouds need more than that. It flattens the light a little, so only a draft gets it
    for step in (2, 4, 6) if rays < 96 else ():
        field[..., :3] /= np.maximum(np.linalg.norm(field[..., :3], axis=2, keepdims=True), 1e-9)
        edges = field[..., 5].copy()
        field = _iron(field, open_, pos, nor, step)
        field[..., 5] = edges
    field[..., :3] /= np.maximum(np.linalg.norm(field[..., :3], axis=2, keepdims=True), 1e-9)
    _bleed(field, open_, 6)
    field[(open_ == 0) & (mask == 0)] = (0, 0, 1, 1, 0.3, 0)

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


def _corners(pool, v, n, f, rays):
    """What the corners of small parts see. One that sits under another part takes over what the middle of its faces sees."""
    got = _spread(pool, _sky, v, n, rays)
    lost = got[:, 5] >= 0.5
    rows = f[lost[f].any(1)]
    if len(rows):
        turn = n[rows].mean(1)
        middle = _spread(pool, _sky, v[rows].mean(1), turn / np.maximum(np.linalg.norm(turn, axis=1, keepdims=True), 1e-9), rays)
        good = middle[:, 5] < 0.5
        total, count = np.zeros((len(v), 6)), np.zeros(len(v))
        for k in range(3):
            np.add.at(total, rows[good, k], middle[good])
            np.add.at(count, rows[good, k], 1)
        use = lost & (count > 0)
        got[use] = total[use] / count[use, None]
        got[use, :3] /= np.maximum(np.linalg.norm(got[use, :3], axis=1, keepdims=True), 1e-9)
    return got[:, :5]


def _evened(places, values, reach):
    """Averages over everything within reach."""
    pairs = cKDTree(places).query_pairs(reach, output_type="ndarray")
    total, count = values.copy(), np.ones(len(values))
    for a, b in (pairs.T, pairs.T[::-1]):
        total += np.stack([np.bincount(a, column[b], len(values)) for column in values.T], 1)
        count += np.bincount(a, minlength=len(values))
    return total / count[:, None]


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


def write(path, baked: dict, meta: dict, quality=82, exact=96):
    """
    A header in JSON, the geometry packed with gzip, then two pictures:
    open sky, worn edges and light from neighbouring parts at full size, and the open
    direction at half size. That one is packed with more care, as chrome shows its errors.
    """
    whole = dict(
        v=baked["v"],
        n=baked["n"],
        uv=np.round(np.clip(baked["uv"], 0, 1) * 8191).astype(np.int64),
        zone=np.column_stack([baked["zone"], np.round(baked["open"] * 255), np.round(baked["bounce"] * 255)]).astype(np.int64),
        turn=np.round(baked["turn"] * 127 + 128).astype(np.int64),
        f=baked["f"],
    )
    body, shape = _packed(_crested(_spread_out(whole, _coverings(meta)), meta["zones"], _wearing(meta)))
    field = baked["field"]
    size = len(field)
    half = field.reshape(size // 2, 2, size // 2, 2, 6).mean((1, 3))
    direction = half[..., :3] / np.maximum(np.linalg.norm(half[..., :3], axis=2, keepdims=True), 1e-9) * 0.5 + 0.5
    shade = _webp(np.concatenate([field[..., 3], field[..., 5], field[..., 4]]), quality)
    bent = _webp(np.concatenate([direction[..., k] for k in range(3)]), exact)
    _save(path, {**meta, **shape, "size": size, "parts": [len(body), len(shade), len(bent)]}, body + shade + bent)
    return dict(vertices=shape["vertices"], triangles=shape["triangles"], geometry=len(body), shade=len(shade), bent=len(bent))


def _spread_out(mesh: dict, coverings) -> dict:
    """Gives the vertices of coverings their place on the sheet, in the four bytes that hold the lathe marks of metal."""
    mesh = dict(mesh)
    for zone in coverings:
        f = mesh["f"]
        mine = np.flatnonzero(mesh["zone"][f[:, 0], 0] == zone)
        if not len(mine):
            continue
        used, local = np.unique(f[mine], return_inverse=True)
        corner, source, sheet, _ = unroll(mesh["v"][used], mesh["n"][used], local.reshape(-1, 3))
        first = len(mesh["v"])
        for key in ("v", "n", "uv", "zone", "turn"):
            mesh[key] = np.concatenate([mesh[key], mesh[key][used[source]]])
        mesh["turn"][first:] = coded(sheet)
        mesh["f"] = f.copy()
        mesh["f"][mine] = corner + first
    return mesh


#: How far beside a point the baker looks whether the surface falls away, in millimetres.
BESIDE = 0.6


def _crested(mesh: dict, zones: list[str], wearing) -> dict:
    """
    Lets the shader find the crests of painted edges, where the paint wears through first. Every corner of a
    rounding stores how far the surface falls away beside it, and to which side. Halfway between two corners
    that fall to opposite sides lies the crest. Flats store nothing and have corners of their own.
    It all goes where the lathe marks of metal are, whose last two numbers are never both 0.
    """
    f = mesh["f"]
    which = mesh["zone"][f[:, 0], 0]
    worn = np.flatnonzero(np.isin(which, wearing))
    if not len(worn):
        return mesh
    corners = mesh["n"][f[worn]]
    curved = worn[np.minimum.reduce([(corners[:, i] * corners[:, i - 1]).sum(1) for i in range(3)]) < math.cos(math.radians(4))]
    mine, local = np.unique(f[curved], return_inverse=True)
    out = {key: np.concatenate([mesh[key], mesh[key][mine]]) for key in ("v", "n", "uv", "zone", "turn")}
    out["turn"][np.unique(f[worn])] = (0, 128, 0, 0)
    out["f"] = f.copy()
    out["f"][curved] = local.reshape(-1, 3) + len(mesh["v"])
    if not len(mine):
        return {**mesh, **out}
    solid = f[np.isin(which, [i for i, z in enumerate(zones) if _blocks(z)])]
    scene = EmbreeScene()
    TriangleMesh(scene, mesh["v"][solid].astype(np.float32))
    p, n = mesh["v"][mine], mesh["n"][mine]
    x, y = _frame(n)
    ways = [x * math.cos(k * math.pi / 8) + y * math.sin(k * math.pi / 8) for k in range(16)]
    falls = np.empty((len(mine), 16))
    for k, aside in enumerate(ways):
        found = scene.run((p + (aside + n) * BESIDE).astype(np.float32), (-n).astype(np.float32), output=1)
        # Wide roundings and shallow folds hardly wear, folds of 60 degrees and more all do
        falls[:, k] = np.clip(2.4 * (np.where(found["primID"] >= 0, found["tfar"], 9.0) / BESIDE - 1.2), 0, 1)
    # The edge runs where the surface falls least, and its two sides are told apart by one rule everywhere
    along = np.argmin(falls[:, :8] + falls[:, 8:], axis=1)
    rows = np.arange(len(mine))
    edge = np.stack(ways, 1)[rows, along]
    flip = (edge @ np.array([0.36, 0.8, 0.48])) < 0
    left, right = falls[rows, (along + 4) % 16], falls[rows, (along + 12) % 16]
    left, right = np.where(flip, right, left), np.where(flip, left, right)
    out["turn"][len(mesh["v"]) :] = np.round(np.column_stack([np.maximum(left, right) * 255, 128 + 127 * (left - right), 0 * left, 0 * left])).astype(np.int64)
    return {**mesh, **out}


def _packed(mesh: dict):
    """The geometry as bytes, and what the header says about it. Vertices no triangle uses are left out."""
    order, f = _reorder(mesh["f"], len(mesh["v"]))
    v = mesh["v"][order]
    low, high = v.min(0), v.max(0)
    fields = [
        _delta(np.round((v - low) / np.maximum(high - low, 1e-6) * 65535)),
        _delta(np.round(_octahedral(mesh["n"][order]) * 4095)),
        _delta(mesh["uv"][order]),
        _delta(mesh["zone"][order], 8),
        _delta(mesh["turn"][order], 8),
        _indices(f),
    ]
    shape = {"low": [round(float(x), 4) for x in low], "high": [round(float(x), 4) for x in high], "vertices": len(v), "triangles": len(f)}
    return gzip.compress(b"".join(fields), 9, mtime=0), shape


def _unpacked(body: bytes, head: dict) -> dict:
    """The way back from _packed()."""
    raw = np.frombuffer(gzip.decompress(body), np.uint8)
    n, m, at = head["vertices"], head["triangles"] * 3, 0

    def column(size):
        nonlocal at
        z = sum(raw[at + n * k : at + n * (k + 1)].astype(np.int64) << (8 * k) for k in range(size))
        at += n * size
        return np.cumsum(np.where(z & 1, -(z >> 1) - 1, z >> 1)) % (1 << (8 * size))

    low, high = np.array(head["low"]), np.array(head["high"])
    v = np.column_stack([column(2) for _ in range(3)]) / 65535 * np.maximum(high - low, 1e-6) + low
    x, y = (column(2) / 4095 * 2 - 1 for _ in range(2))
    z = 1 - np.abs(x) - np.abs(y)
    fold = z < 0
    x, y = np.where(fold, (1 - np.abs(y)) * np.where(x >= 0, 1, -1), x), np.where(fold, (1 - np.abs(x)) * np.where(y >= 0, 1, -1), y)
    normal = np.column_stack([x, y, z])
    uv, zone, turn = (np.column_stack([column(size) for _ in range(count)]) for size, count in ((2, 2), (1, 3), (1, 4)))
    back = sum(raw[at + m * k : at + m * (k + 1)].astype(np.int64) << (8 * k) for k in range(3))
    fresh = np.cumsum(back == 0)
    return dict(v=v, n=normal / np.linalg.norm(normal, axis=1, keepdims=True), uv=uv, zone=zone, turn=turn, f=(np.where(back == 0, fresh - 1, fresh - back)).reshape(-1, 3))


def _save(path, head: dict, rest: bytes):
    head = json.dumps(head, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    with open(path, "wb") as out:
        out.write(struct.pack("<4sI", b"CAM1", len(head)) + head + rest)


def repaint(path, meta: dict):
    """Gives a finished file new surfaces, glass and finishes, and lays its coverings out anew. Its shape and its light stay as they are."""
    with open(path, "rb") as file:
        data = file.read()
    size = struct.unpack("<I", data[4:8])[0]
    head = json.loads(data[8 : 8 + size])
    if head["zones"] != meta["zones"]:
        raise ValueError(f"{path.name} has other zones than its camera file: build it anew")
    body = data[8 + size : 8 + size + head["parts"][0]]
    pictures = data[8 + size + len(body) :]
    body, shape = _packed(_crested(_spread_out(_unpacked(body, head), _coverings(meta)), meta["zones"], _wearing(meta)))
    _save(path, {**head, **meta, **shape, "parts": [len(body), *head["parts"][1:]]}, body + pictures)
