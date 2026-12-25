import { invalidate } from "@react-three/fiber";
import type { LibraryModel } from "@/lib/library";
import { openModel, type CameraModel } from "./load";

/**
 * Loads models as they come into view. Each one has a light version for the shelf and a
 * full one for when it is lifted. The light ones stay, of the full ones only the last few.
 */

type Detail = "shelf" | "hero";

interface Copy {
  model: CameraModel | null;
  /** When a failed download may be tried again. */
  retryAt: number;
  tries: number;
  busy: boolean;
}

const AT_ONCE = 5;
const KEEP_HEROES = 4;

const copies = new Map<string, Copy>();
const queue: (() => Promise<void>)[] = [];
let running = 0;

async function download(item: LibraryModel, detail: Detail): Promise<CameraModel> {
  const response = await fetch(`models/${item.id}.${detail}.cam?v=${item[detail]}`);
  if (!response.ok) throw new Error(`${response.status} for ${item.id}`);
  return openModel(await response.arrayBuffer(), detail === "hero");
}

function next() {
  while (running < AT_ONCE && queue.length) {
    running++;
    void queue.shift()!().finally(() => {
      running--;
      next();
    });
  }
}

function request(item: LibraryModel, detail: Detail): Copy {
  const key = `${item.id}.${detail}`;
  let copy = copies.get(key);
  if (!copy) copies.set(key, (copy = { model: null, retryAt: 0, tries: 0, busy: false }));
  if (copy.model || copy.busy || performance.now() < copy.retryAt) return copy;

  const mine = copy;
  mine.busy = true;
  const load = async () => {
    try {
      mine.model = await download(item, detail);
      if (detail === "hero") tidy(key);
    } catch {
      // Most likely offline. Asks again after a while, for as long as someone is looking
      const wait = Math.min(1000 * 2 ** mine.tries++, 20_000);
      mine.retryAt = performance.now() + wait;
      window.setTimeout(invalidate, wait + 50);
    }
    mine.busy = false;
    invalidate();
  };
  // Someone is waiting for the lifted one, so it does not queue
  if (detail === "hero") void load();
  else {
    queue.push(load);
    next();
  }
  return mine;
}

/** Lets go of full models that have not been lifted for the longest time. */
function tidy(latest: string) {
  const heroes = [...copies].filter(([key, c]) => key.endsWith(".hero") && c.model && key !== latest);
  for (const [key, copy] of heroes.slice(0, Math.max(0, heroes.length - KEEP_HEROES + 1))) {
    copy.model?.geometry.dispose();
    copy.model?.bent.dispose();
    copy.model?.shade.dispose();
    copy.model?.field?.texture.dispose();
    copies.delete(key);
  }
}

/** The light version, or null while it is on its way. */
export const shelfModel = (item: LibraryModel) => request(item, "shelf").model;

/** The full version, or null while it is on its way. Asking for it keeps it. */
export function heroModel(item: LibraryModel) {
  const copy = request(item, "hero");
  const key = `${item.id}.hero`;
  copies.delete(key);
  copies.set(key, copy);
  return copy.model;
}
