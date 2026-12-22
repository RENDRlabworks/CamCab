import type { Finish } from "@/lib/catalogue";
import type { CameraModel } from "./photo/load";
import type { SurfaceName } from "./photo/surfaces";

/** What each zone of a model is made of in one of the finish presets. */
export function surfacesOf(model: CameraModel, finish: Finish): SurfaceName[] {
  const changes = model.finishes[finish];
  return model.zones.map((zone, i) => changes[zone] ?? model.surfaces[i]);
}

/** Swatch colours for the form: [upper half, lower half]. */
export const SWATCH: Record<Finish, readonly [string, string]> = {
  black: ["#2c2d31", "#1b1c1e"],
  chrome: ["#dcdee0", "#b4b7bb"],
  "two-tone": ["#dcdee0", "#1f2022"],
  tan: ["#dcdee0", "#9a6233"],
  oxblood: ["#dcdee0", "#7a2831"],
  forest: ["#dcdee0", "#2c5745"],
  navy: ["#dcdee0", "#2b4b7e"],
};
