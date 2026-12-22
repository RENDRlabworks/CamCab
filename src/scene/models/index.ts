import type { BufferGeometry } from "three";
import type { Template } from "@/lib/catalogue";
import { Mold, type Detail } from "./kit";
import { lens } from "./lens";
import { pointAndShoot } from "./point-and-shoot";
import { rangefinder } from "./rangefinder";
import { slr } from "./slr";
import { tlr } from "./tlr";

const BUILD: Record<Template, (m: Mold) => void> = {
  slr,
  rangefinder,
  tlr,
  "point-and-shoot": pointAndShoot,
  lens,
};

const cache = new Map<string, BufferGeometry>();

/** Geometry is built once per template and detail level, then shared by every item. */
export function modelGeometry(template: Template, detail: Detail): BufferGeometry {
  const key = `${template}/${detail}`;
  let geometry = cache.get(key);
  if (!geometry) {
    const mold = new Mold(detail);
    BUILD[template](mold);
    geometry = mold.build();
    cache.set(key, geometry);
  }
  return geometry;
}
