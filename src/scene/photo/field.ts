import type { Unpacked } from "./unpack";

/**
 * A coarse picture of an item in space, so that polished parts can reflect the parts around
 * them. Each cell knows how far away the nearest surface is, which zone that belongs to and
 * how much of the studio it sees. Runs in a worker, right after a model is unpacked.
 */
export interface Field {
  /** Lowest corner, in mm. */
  low: [number, number, number];
  /** Edge of a cell, in mm. */
  cell: number;
  size: [number, number, number];
  data: Uint8Array<ArrayBuffer>;
}

/** About this many cells per item. */
const CELLS = 420_000;
/** Distances are stored from this many cells inside a part to this many in front of it. */
export const INSIDE = 2;
export const REACH = 14;

export function fieldOf({ head, position, normal, uv, zone, index, shade }: Omit<Unpacked, "field">): Field {
  const span = head.high.map((high, k) => high - head.low[k]);
  const cell = Math.max(Math.cbrt((span[0] * span[1] * span[2]) / CELLS), 0.6);
  const [nx, ny, nz] = span.map((s) => Math.ceil(s / cell) + 4);
  const [lx, ly, lz] = [nx, ny, nz].map((n, k) => head.low[k] - (n * cell - span[k]) / 2);
  const total = nx * ny * nz;
  const row = nx;
  const slab = nx * ny;

  // Every cell that a surface passes through keeps the point of it that lies closest to its middle.
  // Points are measured in cells from here on
  const nearest = new Int32Array(total).fill(-1);
  const reach = new Float32Array(total).fill(1e9);
  const room = total >> 1;
  const at = new Float32Array(room * 3);
  const facing = new Float32Array(room * 3);
  const of = new Uint8Array(room);
  const open = new Uint8Array(room);
  let points = 0;

  const skipped = head.surfaces.map((name) => name.startsWith("ink-"));
  const dark = head.surfaces.map((name) => name.startsWith("glass"));
  const last = head.size - 1;
  const px = (i: number) => (position[i * 3] - lx) / cell;
  const py = (i: number) => (position[i * 3 + 1] - ly) / cell;
  const pz = (i: number) => (position[i * 3 + 2] - lz) / cell;
  const openAt = (i: number) => {
    const own = zone[i * 4 + 1];
    if (own < 255) return own;
    return shade[(Math.round((uv[i * 2 + 1] / 65535) * last) * head.size + Math.round((uv[i * 2] / 65535) * last)) * 4];
  };

  for (let t = 0; t < index.length; t += 3) {
    let a = index[t];
    let b = index[t + 1];
    let c = index[t + 2];
    const z = zone[a * 4];
    if (skipped[z]) continue;
    let ax = px(a), ay = py(a), az = pz(a), bx = px(b), by = py(b), bz = pz(b), cx = px(c), cy = py(c), cz = pz(c);
    const ab = (bx - ax) ** 2 + (by - ay) ** 2 + (bz - az) ** 2;
    const bc = (cx - bx) ** 2 + (cy - by) ** 2 + (cz - bz) ** 2;
    const ca = (ax - cx) ** 2 + (ay - cy) ** 2 + (az - cz) ** 2;
    // Turned so that the first edge is the shortest, which keeps long slivers cheap
    if (bc < ab && bc <= ca) [a, b, c, ax, ay, az, bx, by, bz, cx, cy, cz] = [b, c, a, bx, by, bz, cx, cy, cz, ax, ay, az];
    else if (ca < ab) [a, b, c, ax, ay, az, bx, by, bz, cx, cy, cz] = [c, a, b, cx, cy, cz, ax, ay, az, bx, by, bz];
    const wide = Math.ceil(Math.sqrt(Math.min(ab, bc, ca)) * 1.3);
    const long = Math.ceil(Math.sqrt(Math.max(ab, bc, ca)) * 1.3);
    let fx = normal[a * 4] + normal[b * 4] + normal[c * 4];
    let fy = normal[a * 4 + 1] + normal[b * 4 + 1] + normal[c * 4 + 1];
    let fz = normal[a * 4 + 2] + normal[b * 4 + 2] + normal[c * 4 + 2];
    const f = Math.hypot(fx, fy, fz) || 1;
    fx /= f;
    fy /= f;
    fz /= f;
    const light = dark[z] ? 0 : (openAt(a) + openAt(b) + openAt(c)) / 3;
    for (let j = 0; j < long; j++) {
      const v = (j + 0.5) / long;
      for (let i = 0; i < wide; i++) {
        const u = ((i + 0.5) / wide) * (1 - v);
        const x = ax + u * (bx - ax) + v * (cx - ax);
        const y = ay + u * (by - ay) + v * (cy - ay);
        const w = az + u * (bz - az) + v * (cz - az);
        const ix = x | 0, iy = y | 0, iz = w | 0;
        const id = iz * slab + iy * row + ix;
        const d = (x - ix - 0.5) ** 2 + (y - iy - 0.5) ** 2 + (w - iz - 0.5) ** 2;
        if (d >= reach[id]) continue;
        let p = nearest[id];
        if (p < 0) {
          if (points === room) continue;
          nearest[id] = p = points++;
        }
        reach[id] = d;
        at[p * 3] = x;
        at[p * 3 + 1] = y;
        at[p * 3 + 2] = w;
        facing[p * 3] = fx;
        facing[p * 3 + 1] = fy;
        facing[p * 3 + 2] = fz;
        of[p] = z;
        open[p] = light;
      }
    }
  }

  // The others ask their neighbours, once in every direction
  const ask = (id: number, other: number, x: number, y: number, z: number) => {
    const p = nearest[other];
    if (p < 0 || p === nearest[id]) return;
    const d = (at[p * 3] - x) ** 2 + (at[p * 3 + 1] - y) ** 2 + (at[p * 3 + 2] - z) ** 2;
    if (d < reach[id]) {
      reach[id] = d;
      nearest[id] = p;
    }
  };
  for (const dz of [1, -1]) {
    for (let k = dz > 0 ? 0 : nz - 1; k >= 0 && k < nz; k += dz) {
      for (const dy of [1, -1]) {
        for (let j = dy > 0 ? 0 : ny - 1; j >= 0 && j < ny; j += dy) {
          const start = k * slab + j * row;
          const below = k - dz >= 0 && k - dz < nz;
          const beside = j - dy >= 0 && j - dy < ny;
          for (let i = 0; i < nx; i++) {
            const id = start + i;
            if (below && dy > 0) ask(id, id - dz * slab, i + 0.5, j + 0.5, k + 0.5);
            if (beside) ask(id, id - dy * row, i + 0.5, j + 0.5, k + 0.5);
            if (i > 0) ask(id, id - 1, i + 0.5, j + 0.5, k + 0.5);
          }
          for (let i = nx - 2; i >= 0; i--) ask(start + i, start + i + 1, i + 0.5, j + 0.5, k + 0.5);
        }
      }
    }
  }

  // Whatever can be seen from outside along an edge of the volume is not inside a part, even behind a loose sheet
  const outside = new Uint8Array(total);
  const look = (from: number, step: number, count: number) => {
    for (let id = from, n = 0; n < count && reach[id] > 0.81; id += step, n++) outside[id] = 1;
  };
  for (let k = 0; k < nz; k++) {
    for (let j = 0; j < ny; j++) {
      look(k * slab + j * row, 1, nx);
      look(k * slab + j * row + nx - 1, -1, nx);
    }
    for (let i = 0; i < nx; i++) {
      look(k * slab + i, row, ny);
      look(k * slab + (ny - 1) * row + i, -row, ny);
    }
  }
  for (let id = 0; id < slab; id++) {
    look(id, slab, nz);
    look((nz - 1) * slab + id, -slab, nz);
  }

  const data = new Uint8Array(total * 4);
  for (let k = 0, id = 0; k < nz; k++) {
    for (let j = 0; j < ny; j++) {
      for (let i = 0; i < nx; i++, id++) {
        const p = nearest[id];
        if (p < 0) continue;
        const x = i + 0.5 - at[p * 3], y = j + 0.5 - at[p * 3 + 1], z = k + 0.5 - at[p * 3 + 2];
        const up = x * facing[p * 3] + y * facing[p * 3 + 1] + z * facing[p * 3 + 2];
        // The surface goes on a little to all sides of the point, so beside it only what is beyond that counts
        const aside = Math.max(Math.sqrt(Math.max(reach[id] - up * up, 0)) - 0.6, 0);
        const far = Math.hypot(up, aside);
        const d = up < -0.5 * Math.sqrt(reach[id]) && !outside[id] ? -far : far;
        data[id * 4] = Math.round((Math.min(Math.max(d + INSIDE, 0), INSIDE + REACH) / (INSIDE + REACH)) * 255);
        data[id * 4 + 1] = of[p];
        data[id * 4 + 2] = open[p];
      }
    }
  }
  return { low: [lx, ly, lz], cell, size: [nx, ny, nz], data };
}
