"""
Lays coverings flat. Every corner of a leather gets its place on the sheet it was cut from, in
millimetres, so that the pattern runs round the ends of a body without joints.
"""

import heapq
from collections import defaultdict

import numpy as np
from scipy.sparse import coo_matrix, identity
from scipy.sparse.linalg import splu


def frames(n):
    """Which way the sheet runs on faces that look along n: level, and up. The shader does the same."""
    level = np.column_stack([n[:, 2], np.zeros(len(n)), -n[:, 0]])
    level[np.hypot(n[:, 0], n[:, 2]) < 0.25] = (1, 0, 0)
    up = np.cross(n, level)
    up /= np.maximum(np.linalg.norm(up, axis=1, keepdims=True), 1e-12)
    return np.cross(up, n), up


def unroll(v, n, f):
    """
    Returns for every triangle corner which vertex it is (T, 3), for every vertex which old one it
    comes from, and its place on the sheet. Where the sheet has to be cut, vertices are doubled.
    """
    spot = np.unique(np.round(v / 0.02).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)
    corner = spot[f]
    p = v[f]
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    size = np.linalg.norm(cross, axis=1)
    looks = n[f].mean(1)
    # Slivers have no direction of their own and take that of their corners
    face = np.where((size > 1e-7)[:, None], cross / np.maximum(size, 1e-12)[:, None], looks)
    face *= np.where((face * looks).sum(1) < 0, -1.0, 1.0)[:, None]
    face /= np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
    level, up = frames(face)
    own = np.stack([np.einsum("ijk,ik->ij", p, level), np.einsum("ijk,ik->ij", p, up)], 2)
    middle = p.mean(1)

    beside = defaultdict(list)
    for t, (a, b, c) in enumerate(corner.tolist()):
        for i, j in ((a, b), (b, c), (c, a)):
            if i != j:
                beside[(i, j) if i < j else (j, i)].append(t)

    piece = np.full(len(f), -1)
    flat = np.zeros((len(f), 3, 2))
    # Start on large faces at the front, so that cuts end up at the back
    order = np.argsort(-size * np.where(face[:, 2] > 0.7, 4.0, 1.0))
    count = 0
    corners = corner.tolist()
    for seed in order.tolist():
        if piece[seed] >= 0:
            continue
        place: dict[int, np.ndarray] = {}
        for k in range(3):
            place[corners[seed][k]] = own[seed, k]
        queue = [(0.0, seed)]
        seen = {seed}
        while queue:
            far, t = heapq.heappop(queue)
            known = [k for k in range(3) if corners[t][k] in place]
            shift = np.array([place[corners[t][k]] - own[t, k] for k in known])
            spread = float(np.abs(shift - shift.mean(0)).max())
            reach = float(np.linalg.norm(p[t][known].max(0) - p[t][known].min(0)))
            if spread > 0.03 + 0.1 * reach:
                seen.discard(t)
                continue
            piece[t] = count
            for k in range(3):
                place.setdefault(corners[t][k], own[t, k] + shift.mean(0))
            a, b, c = corners[t]
            for i, j in ((a, b), (b, c), (c, a)):
                for other in beside.get((i, j) if i < j else (j, i), ()):
                    if piece[other] < 0 and other not in seen:
                        seen.add(other)
                        heapq.heappush(queue, (far + float(np.linalg.norm(middle[other] - middle[t])), other))
        mine = np.flatnonzero(piece == count)
        flat[mine] = _settle(corner[mine], p[mine], size[mine], face[mine], level[mine], up[mine], place)
        # Pieces side by side in one plane share its millimetres
        weight = size[mine] * ((face[mine] @ face[seed]) > 0.98)
        flat[mine] += ((own[mine] - flat[mine]).mean(1) * weight[:, None]).sum(0) / max(weight.sum(), 1e-12)
        count += 1

    key, source, index = np.unique(piece[:, None] * len(v) + f, return_index=True, return_inverse=True)
    return index.reshape(f.shape), key % len(v), flat.reshape(-1, 2)[source], count


def _settle(corner, p, size, face, level, up, place):
    """Spreads what is left of the errors evenly over a piece."""
    ids, local = np.unique(corner, return_inverse=True)
    local = local.reshape(corner.shape)
    start = np.array([place[i] for i in ids.tolist()])
    good = size > 1e-5
    if good.sum() < 8:
        return start[local]
    local_, p, size, face = local[good], p[good], size[good], face[good]
    # How a value at each corner tilts the plane through all three
    tilt = np.stack([np.cross(face, p[:, (k + 2) % 3] - p[:, (k + 1) % 3]) / size[:, None] for k in range(3)], 1)
    rows, cols, values = [], [], []
    for i in range(3):
        for j in range(3):
            rows.append(local_[:, i]), cols.append(local_[:, j])
            values.append(0.5 * size * (tilt[:, i] * tilt[:, j]).sum(1))
    count = len(ids)
    system = coo_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))), (count, count)).tocsc()
    hold = 1e-4 * max(float(system.diagonal().mean()), 1e-9)
    solve = splu((system + hold * identity(count)).tocsc())
    out = np.empty((count, 2))
    for k, along in enumerate((level[good], up[good])):
        pull = hold * start[:, k]
        for i in range(3):
            np.add.at(pull, local_[:, i], 0.5 * size * (tilt[:, i] * along).sum(1))
        out[:, k] = solve.solve(pull)
    return out[local]


def coded(sheet):
    """Millimetres as four bytes: two numbers of 16 bits in steps of 1/128 mm, high bytes first."""
    whole = np.clip(np.round((sheet + 256) * 128), 0, 65535).astype(np.int64)
    return np.column_stack([whole[:, 0] >> 8, whole[:, 0] & 255, whole[:, 1] >> 8, whole[:, 1] & 255])
