/** Small motion helpers. Everything is frame rate independent. */

export interface Spring {
  value: number;
  velocity: number;
}

export const spring = (value: number): Spring => ({ value, velocity: 0 });

/** Critically damped spring. Returns true while it is still moving. */
export function follow(s: Spring, target: number, stiffness: number, dt: number, rest = 0.0004): boolean {
  const w = Math.sqrt(stiffness);
  const x = s.value - target;
  const e = Math.exp(-w * dt);
  const b = s.velocity + w * x;
  s.value = target + (x + b * dt) * e;
  s.velocity = (b - w * (x + b * dt)) * e;
  if (Math.abs(s.value - target) < rest && Math.abs(s.velocity) < rest * 20) {
    s.value = target;
    s.velocity = 0;
    return false;
  }
  return true;
}

export const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
export const mix = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, v: number) => {
  const t = clamp((v - a) / (b - a), 0, 1);
  return t * t * (3 - 2 * t);
};

/** A dropped frame should slow things down, never make them jump. */
export const step = (dt: number) => Math.min(dt, 1 / 24);

export function prefersReducedMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
