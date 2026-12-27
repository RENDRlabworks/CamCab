import { PerspectiveCamera } from "three";
import type { Size } from "@/lib/catalogue";

/**
 * One world unit is tied to screen pixels at the front lip of the rack (z = 0),
 * so the tap targets in the page and the shelves in the scene share one ruler.
 * World y = 0 is the top of the scrolled content and shelves run downward.
 */

export const COLUMNS = 4;
export const BAY = 1.74;
export const POST = 0.12;
export const RACK_WIDTH = COLUMNS * BAY + POST * 2;
/** Shelf to shelf. */
export const PITCH = 2.36;
/** Front strip that carries the placards, hanging from the shelf edge. */
export const RAIL = 0.68;
export const SHELF_DEPTH = 1.5;
export const WALL_Z = -1.8;
export const ITEM_Z = -0.76;

/** On wide screens the rack stops growing and stands in the middle. */
export const MAX_RACK_PX = 580;

const CAMERA_DISTANCE = 34;
/** Eye height as a share of the screen, from the top. Most shelves are seen slightly from above. */
const EYE = 0.34;
const NEAR = 1;
const FAR = 60;

/** Frame order: the eye, the lifted item, the items left on the rack, then the rack under them. */
export const ORDER = { pace: -5, view: -4, stage: -3, items: -2, rack: -1 } as const;

export const SIZE_SCALE: Record<Size, number> = { small: 0.78, medium: 0.92, large: 1.06 };

export interface Metrics {
  width: number;
  height: number;
  /** Pixels per world unit at z = 0. */
  unit: number;
  rackPx: number;
  rackLeft: number;
  rowPx: number;
}

export function measure(width: number, height: number): Metrics {
  const rackPx = Math.min(width, MAX_RACK_PX);
  const unit = rackPx / RACK_WIDTH;
  return { width, height, unit, rackPx, rackLeft: (width - rackPx) / 2, rowPx: PITCH * unit };
}

export const rowOf = (index: number) => Math.floor(index / COLUMNS);
export const bayX = (column: number) => -RACK_WIDTH / 2 + POST + BAY * (column + 0.5);

/** Height of a shelf surface, given the pixels reserved above the rack. */
export function shelfY(row: number, headPx: number, m: Metrics): number {
  return -(headPx / m.unit) - row * PITCH - (PITCH - RAIL);
}

/** Rows to stand on the page: every item, and always enough to fill the screen. */
export function rowCount(items: number, headPx: number, m: Metrics): number {
  const filled = Math.ceil(items / COLUMNS);
  const screen = Math.ceil((m.height - headPx) / m.rowPx);
  return Math.max(filled, screen);
}

/** The live view, read every frame. Scrolling must not go through React. */
export const view = {
  scroll: 0,
  head: 0,
  metrics: measure(390, 844),
};

/** A camera with its lens shifted, so posts stay vertical while the eye sits above centre. */
export class RackCamera extends PerspectiveCamera {
  /** Tells react-three-fiber to leave the projection alone. */
  manual = true;

  place(m: Metrics, scroll: number) {
    const k = NEAR / CAMERA_DISTANCE / m.unit;
    const half = (m.width / 2) * k;
    this.projectionMatrix.makePerspective(
      -half,
      half,
      m.height * EYE * k,
      -m.height * (1 - EYE) * k,
      NEAR,
      FAR,
    );
    this.projectionMatrixInverse.copy(this.projectionMatrix).invert();
    this.position.set(0, -(scroll + m.height * EYE) / m.unit, CAMERA_DISTANCE);
    this.updateMatrixWorld();
  }
}

/** World position of a screen point at a given distance from the eye. */
export function fromScreen(x: number, y: number, distance: number, scroll: number, m: Metrics) {
  const k = distance / CAMERA_DISTANCE / m.unit;
  return {
    x: (x - m.width / 2) * k,
    y: -(scroll + m.height * EYE) / m.unit + (m.height * EYE - y) * k,
    z: CAMERA_DISTANCE - distance,
  };
}

/** Screen point and distance from the eye of a world position. */
export function toScreen(x: number, y: number, z: number, scroll: number, m: Metrics) {
  const distance = CAMERA_DISTANCE - z;
  const k = (CAMERA_DISTANCE / distance) * m.unit;
  return {
    x: m.width / 2 + x * k,
    y: m.height * EYE - (y + (scroll + m.height * EYE) / m.unit) * k,
    distance,
  };
}

/** Distance from the eye at which one world unit covers this many pixels. */
export function distanceFor(pixelsPerUnit: number, m: Metrics): number {
  return (CAMERA_DISTANCE * m.unit) / pixelsPerUnit;
}
