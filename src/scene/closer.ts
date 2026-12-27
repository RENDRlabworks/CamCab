import { clamp, follow, mix, smooth, spring } from "./motion";

/**
 * Looking closer at the lifted item. It magnifies the picture of the item, like cropping into a sharp
 * photo. Walking up to it instead would bend the perspective.
 *
 * Parts of the item are named by where they are at normal size, in pixels from the middle of the item.
 * The part being looked at is shown in the middle of the screen, everything else around it.
 *
 * The page reports fingers through the functions here, the stage moves the glass once per frame.
 */
interface Point {
  x: number;
  y: number;
}

/** Pixels per millimetre at the closest, twice life size on a phone. Lettering and leather are drawn that fine. */
const FINEST = 12.6;
/** Every item can be brought at least this much closer. */
const LEAST = 3;
/** How close a double tap goes. */
const JUMP = 2.6;
/** From here on it counts as close, and below the second it no longer does. */
const NEAR = 1.14;
const FAR = 1.06;

/** The set as the stage last drew it, in pixels. */
const set = {
  /** Middle of the item, and half its width and height the way it is turned now. */
  item: { x: 0, y: 0 },
  half: { x: 0, y: 0 },
  /** Middle of the whole screen. */
  middle: { x: 0, y: 0 },
  most: LEAST,
};

/** Natural logarithm of the zoom, so that every step in feels as large as the one before. */
const level = spring(0);
/** The part being looked at. */
const x = spring(0);
const y = spring(0);
/** Where all three are heading. */
const goal = { level: 0, x: 0, y: 0 };

/** Two fingers on the item: the part between them, and how close it was when they came down. */
let grip: { part: Point; zoom: number; at: Point } | null = null;
/** The spot the item turns around while it is looked at closely, as last seen from its middle. */
let hinge: Point | null = null;

let near = false;

export const zoomNow = () => Math.exp(level.value);

/** True while looking closely. Fingers that hover around the limit do not make it flicker. */
export function isNear() {
  near = Math.exp(grip ? level.value : goal.level) > (near ? FAR : NEAR);
  return near;
}

/** Where on the screen the part being looked at is shown. Panels leave when it gets close, which frees the whole screen. */
function centre(zoom: number): Point {
  const t = smooth(1, 1.7, zoom);
  return { x: mix(set.item.x, set.middle.x, t), y: mix(set.item.y, set.middle.y, t) };
}

/** The part of the item under a point of the screen. */
function under(point: Point, zoom: number, look: Point): Point {
  const c = centre(zoom);
  return { x: look.x + (point.x - c.x) / zoom, y: look.y + (point.y - c.y) / zoom };
}

/** Where to look so that a part shows up at a point of the screen. */
function aim(part: Point, point: Point, zoom: number): Point {
  const c = centre(zoom);
  return { x: part.x - (point.x - c.x) / zoom, y: part.y - (point.y - c.y) / zoom };
}

/**
 * Keeps the item in view. From twice as close on, any part of it may be in the middle of the screen, less
 * before that. It may also stay where it was at normal size, so fingers can leave it there.
 */
function bounded(look: Point, zoom: number, give = 0): Point {
  const c = centre(zoom);
  const hold = (v: number, half: number, off: number) => {
    const reach = half * clamp(2 - 2 / zoom, 0, 1);
    const held = clamp(v, Math.min(0, off / zoom) - reach, Math.max(0, off / zoom) + reach);
    return held + (v - held) * give;
  };
  return { x: hold(look.x, set.half.x, c.x - set.item.x), y: hold(look.y, set.half.y, c.y - set.item.y) };
}

function head(zoom: number, look: Point) {
  goal.level = Math.log(zoom);
  goal.x = look.x;
  goal.y = look.y;
}

/** Two fingers came down with this point between them. */
export function grab(at: Point) {
  const zoom = zoomNow();
  grip = { part: under(at, zoom, { x: x.value, y: y.value }), zoom, at };
}

/** They moved, and are `by` times as far apart as in the beginning. The part between them stays between them. */
export function stretch(at: Point, by: number) {
  if (!grip) return;
  grip.at = at;
  let zoom = grip.zoom * by;
  // Gives a little beyond either end
  if (zoom > set.most) zoom = set.most * Math.pow(zoom / set.most, 0.3);
  if (zoom < 1) zoom = Math.pow(zoom, 0.4);
  const look = bounded(aim(grip.part, at, zoom), zoom, 0.35);
  head(zoom, look);
  level.value = goal.level;
  x.value = look.x;
  y.value = look.y;
  level.velocity = x.velocity = y.velocity = 0;
}

export function release() {
  if (!grip) return;
  const { part, at } = grip;
  const zoom = Math.min(zoomNow(), set.most);
  grip = null;
  if (zoom < NEAR) farther();
  else head(zoom, bounded(aim(part, at, zoom), zoom));
}

/** Double tap: brings the part under it to the middle, or goes back to the whole item. */
export function jump(at: Point) {
  if (isNear()) return farther();
  const zoom = Math.min(JUMP, set.most);
  head(zoom, bounded(under(at, zoomNow(), { x: x.value, y: y.value }), zoom));
}

/** One step of a mouse wheel or a key. */
export function nudge(by: number, at: Point = set.middle) {
  const from = Math.exp(goal.level);
  const zoom = clamp(from * by, 1, set.most);
  if (by < 1 && zoom < NEAR) farther();
  else head(zoom, bounded(aim(under(at, from, goal), at, zoom), zoom));
}

/** Back to the whole item. */
export function farther() {
  grip = null;
  goal.level = goal.x = goal.y = 0;
}

/** Another item comes up: starts whole, without a trace of the last one. */
export function startWhole() {
  farther();
  hinge = null;
  for (const s of [level, x, y]) s.value = s.velocity = 0;
}

/** The stage tells where the item is and how it is turned, before each picture. */
export function place(item: Point, half: Point, middle: Point, scale: number) {
  set.item = item;
  set.half = half;
  set.middle = middle;
  set.most = Math.max(LEAST, FINEST / scale);
}

/**
 * While the item turns, the spot it turns around stays where it is on the screen. Takes where that spot
 * would be at normal size, and null to forget it.
 */
export function pin(spot: Point | null) {
  const next = spot && { x: spot.x - set.item.x, y: spot.y - set.item.y };
  if (next && hinge) {
    const [dx, dy] = [next.x - hinge.x, next.y - hinge.y];
    x.value += dx;
    y.value += dy;
    goal.x += dx;
    goal.y += dy;
  }
  hinge = next;
}

/** Moves the glass. Returns true while it is moving by itself. */
export function approach(dt: number, still: boolean): boolean {
  if (grip) return false;
  Object.assign(goal, bounded(goal, Math.exp(goal.level)));
  if (still) {
    level.value = goal.level;
    x.value = goal.x;
    y.value = goal.y;
    return false;
  }
  const moving = [follow(level, goal.level, 190, dt), follow(x, goal.x, 190, dt, 0.02), follow(y, goal.y, 190, dt, 0.02)];
  return moving.includes(true);
}

/** Where on the screen the part being looked at would be at normal size. */
export const looked = (): Point => ({ x: set.item.x + x.value, y: set.item.y + y.value });

/** What would be at `p` on the screen at normal size is shown at `zoom * p + shift`. */
export function glass() {
  const zoom = zoomNow();
  const c = centre(zoom);
  const at = looked();
  return { zoom, shift: { x: c.x - zoom * at.x, y: c.y - zoom * at.y } };
}

/** The page shows the zoom as a number. That changes with every picture, so it goes past React. */
export const readout = { write: null as ((zoom: number) => void) | null };
