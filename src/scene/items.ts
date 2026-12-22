import type { Entry } from "@/lib/catalogue";
import { bayX, COLUMNS, ITEM_Z, rowOf, SIZE_SCALE } from "./layout";
import { modelGeometry } from "./models";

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
export function footprint(entry: Pick<Entry, "template" | "size">) {
  const box = modelGeometry(entry.template, "rack").boundingBox;
  if (!box) return { half: 0.5, tall: 1 };
  const scale = SIZE_SCALE[entry.size];
  return {
    half: ((box.max.x - box.min.x) / 2) * scale,
    tall: box.max.y * scale,
  };
}

/** Shared by the rack and the stage: which item is off the shelf, and how far. */
export const lift = {
  id: null as string | null,
  /** 0 on the shelf, 1 under the spotlight. */
  amount: 0,
};

/** The item under a finger. It leans out of the shelf before the tap completes. */
export const press = { id: null as string | null };
