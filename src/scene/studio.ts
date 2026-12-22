import {
  BackSide,
  BoxGeometry,
  Color,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  PMREMGenerator,
  Scene,
  type Texture,
  type WebGLRenderer,
} from "three";
import type { Theme } from "@/lib/theme";

/**
 * Reflections come from a small room of light panels rendered once into an
 * environment map, so chrome and glass have something to reflect without
 * downloading an HDR file.
 */

/** Film orange red. The one accent, in the scene and in the interface. */
export const ACCENT = "#ff4b1f";

/** Key light from above and to the left, toward the shelves. */
export const KEY: Record<Theme, { power: number; from: [number, number, number] }> = {
  dark: { power: 2.6, from: [-4, 6, 7] },
  light: { power: 1.7, from: [-4, 6, 7] },
};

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

interface Panel {
  size: [number, number];
  at: [number, number, number];
  colour: string;
  power: number;
}

interface Room {
  walls: string;
  panels: Panel[];
}

const ROOMS: Record<Theme, Room> = {
  dark: {
    walls: "#0f0f12",
    panels: [
      // Overhead softbox, slightly in front
      { size: [6, 2.6], at: [0, 6, 2.2], colour: "#ffffff", power: 2.6 },
      // Strips that draw the edges of dark bodies
      { size: [1.2, 7], at: [-6, 1.5, 1.2], colour: "#eef3ff", power: 6.5 },
      { size: [0.9, 7], at: [6, 1.5, 0.2], colour: "#fff4ea", power: 4.6 },
      // Uneven front fill, so satin metal shifts as it turns
      { size: [2.8, 5], at: [-3.4, 1.6, 7], colour: "#e9eefa", power: 1.35 },
      { size: [3, 4], at: [0.4, 0.6, 7.6], colour: "#ffffff", power: 0.6 },
      // High front card, seen in the faces that lean back
      { size: [6, 3], at: [0.8, 5.4, 6.4], colour: "#f4f6fb", power: 1 },
      { size: [2.2, 5], at: [4, 1, 6.6], colour: "#fff3e8", power: 0.95 },
      { size: [8, 1.2], at: [0, -4.5, 5], colour: "#c9ccd4", power: 0.3 },
    ],
  },
  light: {
    walls: "#9da1a5",
    panels: [
      { size: [9, 5], at: [0, 6, 2], colour: "#ffffff", power: 2.1 },
      { size: [2.4, 7], at: [-6, 1.5, 1.5], colour: "#ffffff", power: 2.6 },
      { size: [2, 7], at: [6, 1.5, 0.5], colour: "#ffffff", power: 2 },
      { size: [4, 5], at: [0, 1.5, 7.4], colour: "#ffffff", power: 1.15 },
      // Dark flags so chrome keeps its contrast in a pale room
      { size: [1.2, 8], at: [-3.6, 0, 6], colour: "#26282b", power: 1 },
      { size: [1.2, 8], at: [3.6, 0, 6], colour: "#26282b", power: 1 },
      { size: [9, 2.2], at: [0, -5, 3], colour: "#4a4d51", power: 1 },
    ],
  },
};

export function buildEnvironment(renderer: WebGLRenderer, theme: Theme): Texture {
  const { walls, panels } = ROOMS[theme];
  const scene = new Scene();
  const box = new BoxGeometry(16, 14, 16);
  const plane = new PlaneGeometry(1, 1);

  scene.add(new Mesh(box, new MeshBasicMaterial({ color: walls, side: BackSide })));
  for (const { size, at, colour, power } of panels) {
    const material = new MeshBasicMaterial({ color: new Color(colour).multiplyScalar(power), side: 2 });
    const mesh = new Mesh(plane, material);
    mesh.scale.set(size[0], size[1], 1);
    mesh.position.set(...at);
    mesh.lookAt(0, 0, 0);
    scene.add(mesh);
  }

  const generator = new PMREMGenerator(renderer);
  const { texture } = generator.fromScene(scene, 0.02);
  generator.dispose();
  scene.traverse((o) => {
    if (o instanceof Mesh) (o.material as MeshBasicMaterial).dispose();
  });
  box.dispose();
  plane.dispose();
  return texture;
}
