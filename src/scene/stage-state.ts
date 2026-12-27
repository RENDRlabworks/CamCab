import { clamp, prefersReducedMotion } from "./motion";

/**
 * Shared between the page and the lifted item. The page writes gestures and
 * the free area of the screen, the scene reads them every frame.
 */

/** Where on the screen the lifted item may float, in pixels. */
export const area = { top: 0, bottom: 600 };

/** Where the lifted item is on screen right now, in pixels. */
export const spot = { x: 0, y: 0, reach: 0 };

/** Turntable: a drag adds angle directly, a release leaves it coasting. */
export const spin = {
  yaw: 0,
  pitch: 0,
  yawSpeed: 0,
  pitchSpeed: 0,
  held: false,
  /** Counts the turns begun by hand. Seen from close by, each goes around what is in view at that moment. */
  turns: 0,
  /** Seconds since the last touch, used to let the scene come to rest. */
  idle: 0,
};

const PITCH_LIMIT = 1.45;
/** Seconds for a coasting spin to lose about two thirds of its speed. */
const GLIDE = 0.85;

/** A finger takes hold of the item. */
export function hold() {
  spin.held = true;
  spin.turns += 1;
}

/** A push without a finger. It coasts like a flick. */
export function push(yaw: number, pitch: number) {
  spin.yawSpeed += yaw;
  spin.pitchSpeed += pitch;
  spin.turns += 1;
  spin.idle = 0;
}

export function turn(dx: number, dy: number) {
  spin.yaw += dx;
  spin.pitch = clamp(spin.pitch + dy, -PITCH_LIMIT, PITCH_LIMIT);
  spin.idle = 0;
}

/** Advances the coasting spin. Returns true while it is still turning. */
export function coast(dt: number): boolean {
  if (spin.held) return true;
  const decay = Math.exp(-dt / GLIDE);
  // Exact distance covered while the speed decays, so it feels the same at any frame rate
  const travelled = GLIDE * (1 - decay);
  spin.yaw += spin.yawSpeed * travelled;
  const pitch = spin.pitch + spin.pitchSpeed * travelled;
  spin.pitch = clamp(pitch, -PITCH_LIMIT, PITCH_LIMIT);
  if (spin.pitch !== pitch) spin.pitchSpeed = 0;
  spin.yawSpeed *= decay;
  spin.pitchSpeed *= decay;
  if (Math.abs(spin.yawSpeed) + Math.abs(spin.pitchSpeed) < 0.015) {
    spin.yawSpeed = 0;
    spin.pitchSpeed = 0;
    return false;
  }
  return true;
}

/** Sets a resting pose, arriving at it with a small turn that shows it can spin. */
export function present(yaw: number, pitch: number, lead: number) {
  spin.held = false;
  spin.idle = 0;
  spin.yaw = yaw + lead;
  spin.yawSpeed = -lead / GLIDE;
  spin.pitch = pitch;
  spin.pitchSpeed = 0;
}

/** One full turn, ending where it began. */
export function flourish() {
  if (prefersReducedMotion()) return;
  spin.yawSpeed += (Math.PI * 2) / GLIDE;
  spin.idle = 0;
}
