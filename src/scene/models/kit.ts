import { BufferGeometry, Float32BufferAttribute, Matrix4, Vector3 } from "three";

/**
 * A tiny modelling kit. Every part is a loft: an outline swept along an axis
 * through a list of rings, where a ring can pull the outline in or push it out.
 * Boxes, barrels, knobs, prisms and lens caps all come from that one idea, and
 * each model ends up as a single merged geometry, so one item is one draw call.
 */

/** Material zones. A finish assigns colour and surface to each one. */
export const SLOT = {
  plate: 0,
  base: 1,
  skin: 2,
  barrel: 3,
  ring: 4,
  trim: 5,
  rubber: 6,
  glass: 7,
  window: 8,
  mark: 9,
  signal: 10,
  sleeve: 11,
} as const;
export type Slot = keyof typeof SLOT;
export const SLOT_COUNT = Object.keys(SLOT).length;

/** "rack" is what sits on the shelves, "hero" is the lifted item. */
export type Detail = "rack" | "hero";

export type Axis = "x" | "y" | "z";
type P2 = readonly [number, number];
type P3 = readonly [number, number, number];

export interface Outline {
  points: P2[];
  normals: P2[];
  faceted: boolean;
}

export function circle(radius: number, segments: number): Outline {
  const points: P2[] = [];
  const normals: P2[] = [];
  for (let i = 0; i < segments; i++) {
    const a = (i / segments) * Math.PI * 2;
    const n: P2 = [Math.cos(a), Math.sin(a)];
    normals.push(n);
    points.push([n[0] * radius, n[1] * radius]);
  }
  return { points, normals, faceted: false };
}

export function roundRect(w: number, h: number, radius: number, segments: number): Outline {
  const r = Math.min(radius, w / 2, h / 2);
  const points: P2[] = [];
  const normals: P2[] = [];
  const corners: [number, number, number][] = [
    [w / 2 - r, h / 2 - r, 0],
    [-w / 2 + r, h / 2 - r, 1],
    [-w / 2 + r, -h / 2 + r, 2],
    [w / 2 - r, -h / 2 + r, 3],
  ];
  for (const [cx, cy, q] of corners) {
    for (let i = 0; i <= segments; i++) {
      const a = (q + i / segments) * (Math.PI / 2);
      const n: P2 = [Math.cos(a), Math.sin(a)];
      normals.push(n);
      points.push([cx + n[0] * r, cy + n[1] * r]);
    }
  }
  return { points, normals, faceted: false };
}

/** Straight edged outline, counter clockwise. Normals are mitred so insets stay parallel. */
export function polygon(points: P2[]): Outline {
  const n = points.length;
  const edge = (i: number): P2 => {
    const a = points[i % n];
    const b = points[(i + 1) % n];
    const dx = b[0] - a[0];
    const dy = b[1] - a[1];
    const len = Math.hypot(dx, dy) || 1;
    return [dy / len, -dx / len];
  };
  const normals = points.map((_, i): P2 => {
    const a = edge(i + n - 1);
    const b = edge(i);
    const k = 1 + a[0] * b[0] + a[1] * b[1];
    return [(a[0] + b[0]) / k, (a[1] + b[1]) / k];
  });
  return { points, normals, faceted: true };
}

/** Knurled ring outline. */
export function gear(radius: number, depth: number, teeth: number, land = 0.5): Outline {
  const points: P2[] = [];
  const step = (Math.PI * 2) / teeth;
  const slope = 0.12;
  for (let i = 0; i < teeth; i++) {
    const a = i * step;
    const at = (t: number, r: number): P2 => [Math.cos(a + t * step) * r, Math.sin(a + t * step) * r];
    points.push(at(0, radius));
    points.push(at(land - slope, radius));
    points.push(at(land, radius - depth));
    points.push(at(1 - slope, radius - depth));
  }
  return polygon(points);
}

/** [position along the axis, inset] */
export type Ring = readonly [number, number];

interface LoftOptions {
  axis?: Axis;
  at?: P3;
  /** Extra transform applied before the part is moved into place. */
  tilt?: Matrix4;
  cap?: "both" | "top" | "bottom" | "none";
  /** Blend shading across rings instead of keeping each edge crisp. */
  smooth?: boolean;
  /** Radius that maps the outline to a unit disc, so glass can shade its own depth. */
  disc?: number;
}

interface PartOptions {
  axis?: Axis;
  at?: P3;
  tilt?: Matrix4;
  cap?: LoftOptions["cap"];
}

const AXIS: Record<Axis, Matrix4> = {
  // Columns are where the outline's u, v and the sweep axis land.
  x: new Matrix4().makeBasis(new Vector3(0, 1, 0), new Vector3(0, 0, 1), new Vector3(1, 0, 0)),
  y: new Matrix4().makeBasis(new Vector3(1, 0, 0), new Vector3(0, 0, -1), new Vector3(0, 1, 0)),
  z: new Matrix4(),
};

export class Mold {
  private position: number[] = [];
  private normal: number[] = [];
  private slot: number[] = [];
  private disc: number[] = [];
  private index: number[] = [];

  constructor(readonly detail: Detail) {}

  get hero() {
    return this.detail === "hero";
  }

  /** Segment count for a round part of this radius. */
  seg(radius: number): number {
    if (this.hero) return radius > 0.2 ? 72 : radius > 0.08 ? 40 : 20;
    return radius > 0.2 ? 32 : radius > 0.08 ? 16 : 8;
  }

  private corner() {
    return this.hero ? 8 : 3;
  }

  loft(slot: Slot, outline: Outline, rings: Ring[], options: LoftOptions = {}) {
    const { axis = "z", at = [0, 0, 0], cap = "both", smooth = false, tilt, disc } = options;
    const matrix = new Matrix4().makeTranslation(...at);
    if (tilt) matrix.multiply(tilt);
    matrix.multiply(AXIS[axis]);

    const { points, normals, faceted } = outline;
    const n = points.length;
    const v = new Vector3();
    const start = () => this.position.length / 3;

    const vertex = (px: number, py: number, pz: number, nx: number, ny: number, nz: number) => {
      v.set(px, py, pz).applyMatrix4(matrix);
      this.position.push(v.x, v.y, v.z);
      v.set(nx, ny, nz).transformDirection(matrix);
      this.normal.push(v.x, v.y, v.z);
      this.slot.push(SLOT[slot]);
      this.disc.push(disc ? px / disc : 0, disc ? py / disc : 0);
    };

    // Profile slope of each band as [outward, along].
    const slopes = rings.slice(1).map((ring, i): P2 => {
      const along = ring[0] - rings[i][0];
      const inward = ring[1] - rings[i][1];
      const len = Math.hypot(along, inward) || 1;
      return [along / len, inward / len];
    });
    const slopeAt = (ring: number, band: number): P2 => {
      if (!smooth) return slopes[band];
      const a = slopes[Math.max(0, ring - 1)];
      const b = slopes[Math.min(slopes.length - 1, ring)];
      const len = Math.hypot(a[0] + b[0], a[1] + b[1]) || 1;
      return [(a[0] + b[0]) / len, (a[1] + b[1]) / len];
    };

    for (let band = 0; band < slopes.length; band++) {
      const base = start();
      if (faceted) {
        for (let j = 0; j < n; j++) {
          const k = (j + 1) % n;
          const dx = points[k][0] - points[j][0];
          const dy = points[k][1] - points[j][1];
          const len = Math.hypot(dx, dy) || 1;
          const fx = dy / len;
          const fy = -dx / len;
          for (const ring of [band, band + 1]) {
            const [w, inset] = rings[ring];
            const s = slopeAt(ring, band);
            for (const p of [j, k]) {
              vertex(
                points[p][0] - normals[p][0] * inset,
                points[p][1] - normals[p][1] * inset,
                w,
                fx * s[0],
                fy * s[0],
                s[1],
              );
            }
          }
          const o = base + j * 4;
          this.index.push(o, o + 1, o + 3, o, o + 3, o + 2);
        }
      } else {
        for (const ring of [band, band + 1]) {
          const [w, inset] = rings[ring];
          const s = slopeAt(ring, band);
          for (let j = 0; j < n; j++) {
            vertex(
              points[j][0] - normals[j][0] * inset,
              points[j][1] - normals[j][1] * inset,
              w,
              normals[j][0] * s[0],
              normals[j][1] * s[0],
              s[1],
            );
          }
        }
        for (let j = 0; j < n; j++) {
          const k = (j + 1) % n;
          this.index.push(base + j, base + k, base + n + k, base + j, base + n + k, base + n + j);
        }
      }
    }

    const cx = points.reduce((sum, q) => sum + q[0], 0) / n;
    const cy = points.reduce((sum, q) => sum + q[1], 0) / n;
    const close = (ring: Ring, direction: 1 | -1) => {
      const base = start();
      vertex(cx, cy, ring[0], 0, 0, direction);
      for (let j = 0; j < n; j++) {
        vertex(
          points[j][0] - normals[j][0] * ring[1],
          points[j][1] - normals[j][1] * ring[1],
          ring[0],
          0,
          0,
          direction,
        );
      }
      for (let j = 0; j < n; j++) {
        const a = base + 1 + j;
        const b = base + 1 + ((j + 1) % n);
        if (direction === 1) this.index.push(base, a, b);
        else this.index.push(base, b, a);
      }
    };
    if (cap === "both" || cap === "bottom") close(rings[0], -1);
    if (cap === "both" || cap === "top") close(rings[rings.length - 1], 1);
  }

  /** Box with a rounded cross section and chamfered ends. Size is [across, up, along the axis]. */
  box(
    slot: Slot,
    [w, h, d]: P3,
    { radius = 0.02, chamfer = 0.012, ...rest }: PartOptions & { radius?: number; chamfer?: number } = {},
  ) {
    const c = Math.min(chamfer, w / 2.1, h / 2.1, d / 2.1);
    this.loft(
      slot,
      roundRect(w, h, radius, radius > 0.05 ? this.corner() : this.hero ? 4 : 1),
      [
        [-d / 2, c],
        [-d / 2 + c, 0],
        [d / 2 - c, 0],
        [d / 2, c],
      ],
      rest,
    );
  }

  /** Solid of revolution from [along the axis, radius] pairs. */
  turn(slot: Slot, profile: P2[], options: LoftOptions = {}) {
    const radius = Math.max(...profile.map((p) => p[1]));
    this.loft(
      slot,
      circle(radius, this.seg(radius)),
      profile.map(([w, r]): Ring => [w, radius - r]),
      options,
    );
  }

  /** Short cylinder with a chamfered top edge. */
  knob(
    slot: Slot,
    radius: number,
    height: number,
    { knurl = 0, chamfer = 0.012, ...rest }: PartOptions & { knurl?: number; chamfer?: number } = {},
  ) {
    const c = Math.min(chamfer, height / 2.1);
    const outline =
      knurl && this.hero ? gear(radius, radius * 0.07, knurl) : circle(radius, this.seg(radius));
    this.loft(
      slot,
      outline,
      [
        [0, 0],
        [height - c, 0],
        [height, c],
      ],
      { cap: "top", ...rest },
    );
  }

  /** Shallow spherical cap, used for front elements. */
  dome(slot: Slot, radius: number, height: number, options: PartOptions = {}) {
    const steps = this.hero ? 9 : 4;
    const profile: P2[] = [];
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      profile.push([Math.sin((t * Math.PI) / 2) * height, Math.cos((t * Math.PI) / 2) * radius]);
    }
    this.turn(slot, profile, { cap: "none", smooth: true, disc: radius, ...options });
  }

  build(): BufferGeometry {
    const geometry = new BufferGeometry();
    geometry.setAttribute("position", new Float32BufferAttribute(this.position, 3));
    geometry.setAttribute("normal", new Float32BufferAttribute(this.normal, 3));
    geometry.setAttribute("slot", new Float32BufferAttribute(this.slot, 1));
    geometry.setAttribute("disc", new Float32BufferAttribute(this.disc, 2));
    geometry.setIndex(this.index);
    geometry.computeBoundingBox();
    geometry.computeBoundingSphere();
    return geometry;
  }
}
