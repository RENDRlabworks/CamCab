import type { Theme } from "@/lib/theme";

/** Film orange red. The one accent, in the scene and in the interface. */
export const ACCENT = "#ff4b1f";

/** The rack is lit from above and to the left, like everything standing on it. */
export const KEY = [-4, 6, 7] as const;

/** Colours of the room and the rack, as they should appear on screen. */
export const SET: Record<
  Theme,
  {
    wall: string;
    metal: string;
    rail: string;
    /** What the rack fades to behind a lifted item. */
    veil: string;
    /** How much light is left toward the top and bottom of the screen. */
    edge: number;
    /** Strength of the shadows items throw. */
    shade: number;
  }
> = {
  dark: { wall: "#1f2023", metal: "#54565c", rail: "#191a1d", veil: "#060607", edge: 0.46, shade: 0.75 },
  light: { wall: "#e9ebec", metal: "#f6f7f7", rail: "#d9dcde", veil: "#d3d6d8", edge: 0.93, shade: 0.3 },
};
