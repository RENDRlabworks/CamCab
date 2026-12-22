import type { Entry } from "@/lib/catalogue";
import { bodyFor, type Body, type LibraryModel } from "@/lib/library";
import { bayX, COLUMNS, ITEM_Z, rowOf, SIZE_SCALE } from "./layout";

export type Named = Pick<Entry, "make" | "model" | "template"> & { year: number | string | null };

const bodies = new Map<string, Body>();

/** The model that stands for an entry. Remembered, since the scene asks on every frame. */
export function bodyOf(entry: Named): Body {
  const key = [entry.make, entry.model, entry.year, entry.template].join("|");
  let body = bodies.get(key);
  if (!body) {
    if (bodies.size > 400) bodies.clear();
    bodies.set(key, (body = bodyFor(entry)));
  }
  return body;
}

/** Width, height and depth in millimetres. */
export const extent = ({ low, high }: LibraryModel) => [high[0] - low[0], high[1], high[2] - low[2]] as const;

/** Shelf clearance in world units for the tallest item at the largest size. */
const HEADROOM = 1.55;

/**
 * World units per millimetre. Sizes stay in proportion to the real ones, with small things
 * pulled up a little so a lens is not lost between two twin lens reflexes.
 */
export function unitOf(model: LibraryModel): number {
  const [wide, tall] = extent(model);
  return Math.min(0.011 * Math.pow(140 / Math.max(wide, tall), 0.35), HEADROOM / SIZE_SCALE.large / tall);
}

/** Middle of a model in millimetres. Items turn around it. */
export const middleOf = ({ low, high }: LibraryModel) =>
  [(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, (low[2] + high[2]) / 2] as const;

/** Resting angle on the shelf: turned a little so each item shows its side. */
export function shelfYaw(entry: Pick<Entry, "id" | "template">): number {
  let hash = 0;
  for (let i = 0; i < entry.id.length; i++) hash = (hash * 31 + entry.id.charCodeAt(i)) | 0;
  const wobble = ((Math.abs(hash) % 100) / 100 - 0.5) * 0.12;
  return (entry.template === "lens" ? -0.1 : -0.4) + wobble;
}

/** Where an entry stands. Lenses and cameras alike are centred in their bay. */
export function shelfSpot(index: number) {
  return { x: bayX(index % COLUMNS), z: ITEM_Z, row: rowOf(index) };
}

/** Half width and height of an item as seen from the front, for its shadow. */
export function footprint(entry: Entry) {
  const { model } = bodyOf(entry);
  const [wide, tall, deep] = extent(model);
  const scale = unitOf(model) * SIZE_SCALE[entry.size];
  const yaw = shelfYaw(entry);
  const across = entry.template === "lens" ? wide : wide * Math.cos(yaw) + Math.min(deep, 45) * Math.abs(Math.sin(yaw));
  return { half: (across / 2) * scale, tall: tall * scale };
}

/** Shared by the rack and the stage: which item is off the shelf, and how far. */
export const lift = {
  id: null as string | null,
  /** 0 on the shelf, 1 under the spotlight. */
  amount: 0,
};

/** How much of each item stands on the shelf, from 0 while its model loads to 1. Its shadow follows. */
export const standing = { share: new Map<string, number>(), stamp: 0 };

/** The item under a finger. It leans out of the shelf before the tap completes. */
export const press = { id: null as string | null };
