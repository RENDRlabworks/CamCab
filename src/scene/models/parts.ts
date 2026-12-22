import { Matrix4 } from "three";
import { circle, gear, type Mold, type Slot } from "./kit";

type P3 = readonly [number, number, number];

export const turnY = (angle: number) => new Matrix4().makeRotationY(angle);
export const turnZ = (angle: number) => new Matrix4().makeRotationZ(angle);
export const flip = () => new Matrix4().makeRotationX(Math.PI);

/** Engraved strokes around a barrel that points at the viewer. */
export function ticks(
  m: Mold,
  slot: Slot,
  {
    at,
    radius,
    from,
    to,
    count,
    length = 0.03,
    width = 0.008,
  }: {
    at: P3;
    radius: number;
    from: number;
    to: number;
    count: number;
    length?: number;
    width?: number;
  },
) {
  if (!m.hero) return;
  for (let i = 0; i < count; i++) {
    const t = count === 1 ? 0.5 : i / (count - 1);
    const a = from + (to - from) * t;
    m.box(slot, [width, 0.006, length], {
      at: [at[0] + Math.cos(a) * radius, at[1] + Math.sin(a) * radius, at[2]],
      tilt: turnZ(a - Math.PI / 2),
      radius: 0.001,
      chamfer: 0.001,
    });
  }
}

/** Grip ring that is knurled up close and plain on the shelf. */
export function grip(
  m: Mold,
  slot: Slot,
  radius: number,
  from: number,
  to: number,
  teeth: number,
  options: { at?: P3; axis?: "x" | "y" | "z"; depth?: number; land?: number } = {},
) {
  const { at, axis = "z", depth = radius * 0.06, land = 0.55 } = options;
  const outline = m.hero ? gear(radius, depth, teeth, land) : circle(radius, m.seg(radius));
  const c = 0.012;
  m.loft(
    slot,
    outline,
    [
      [from, c],
      [from + c, 0],
      [to - c, 0],
      [to, c],
    ],
    { axis, at },
  );
}

/** A front element with its recess and name ring, seated in a barrel. */
export function frontElement(
  m: Mold,
  { at, z, radius, depth = 0.06 }: { at: P3; z: number; radius: number; depth?: number },
) {
  const inner = radius * 0.72;
  m.turn(
    "rubber",
    [
      [z, radius],
      [z - depth, radius * 0.95],
      [z - depth, inner],
    ],
    { at, cap: "none" },
  );
  m.dome("glass", inner, inner * 0.34, { at: [at[0], at[1], at[2] + z - depth] });
}
