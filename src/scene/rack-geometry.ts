import { BufferAttribute, BufferGeometry } from "three";
import { COLUMNS, PITCH, POST, RACK_WIDTH, RAIL, SHELF_DEPTH, WALL_Z } from "./layout";

/**
 * One storey of the rack: wire deck, back grid, posts, placard rail and the
 * piece of wall behind it. It is drawn once per visible row by instancing.
 * Local y = 0 is the shelf surface.
 */

export const PART = { metal: 0, post: 1, rail: 2, wall: 3 } as const;

class Boxes {
  private position: number[] = [];
  private normal: number[] = [];
  private part: number[] = [];
  private index: number[] = [];

  add(part: number, [x0, x1]: number[], [y0, y1]: number[], [z0, z1]: number[]) {
    const faces: [number[], number[][]][] = [
      [[0, 0, 1], [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]]],
      [[1, 0, 0], [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]]],
      [[-1, 0, 0], [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]]],
      [[0, 1, 0], [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]]],
      [[0, -1, 0], [[x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1]]],
    ];
    for (const [normal, corners] of faces) this.quad(part, normal, corners);
  }

  quad(part: number, normal: number[], corners: number[][]) {
    const base = this.position.length / 3;
    for (const corner of corners) {
      this.position.push(...corner);
      this.normal.push(...normal);
      this.part.push(part);
    }
    this.index.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }

  build() {
    const geometry = new BufferGeometry();
    geometry.setAttribute("position", new BufferAttribute(new Float32Array(this.position), 3));
    geometry.setAttribute("normal", new BufferAttribute(new Float32Array(this.normal), 3));
    geometry.setAttribute("part", new BufferAttribute(new Float32Array(this.part), 1));
    geometry.setIndex(this.index);
    return geometry;
  }
}

const half = RACK_WIDTH / 2;
const inner = half - POST;
const back = -SHELF_DEPTH;
const around = (c: number, t: number) => [c - t / 2, c + t / 2];

const DECK_WIRES = COLUMNS * 6;
const GRID_COLUMNS = COLUMNS * 4;
const GRID_ROWS = 5;
/** Far past the edge of any screen. */
const WALL_HALF = 60;

function deck(b: Boxes) {
  for (let i = 1; i < DECK_WIRES; i++) {
    const x = -inner + (i / DECK_WIRES) * inner * 2;
    b.add(PART.metal, around(x, 0.026), [-0.03, 0], [back, -0.03]);
  }
  for (const z of [-0.5, -1]) b.add(PART.metal, [-inner, inner], [-0.075, -0.03], around(z, 0.05));
  b.add(PART.metal, [-inner, inner], [-0.09, 0.012], around(back, 0.05));
  for (const x of [-half + POST / 2, half - POST / 2]) {
    b.add(PART.metal, around(x, 0.05), [-0.12, 0], [back, -POST]);
  }
}

export function storeyGeometry(): BufferGeometry {
  const b = new Boxes();
  const top = PITCH;

  b.quad(PART.wall, [0, 0, 1], [
    [-WALL_HALF, -RAIL, WALL_Z],
    [WALL_HALF, -RAIL, WALL_Z],
    [WALL_HALF, top - RAIL, WALL_Z],
    [-WALL_HALF, top - RAIL, WALL_Z],
  ]);

  // Back grid
  for (let i = 1; i < GRID_COLUMNS; i++) {
    const x = -inner + (i / GRID_COLUMNS) * inner * 2;
    b.add(PART.metal, around(x, 0.02), [0, top - 0.09], around(back - 0.01, 0.02));
  }
  for (let i = 1; i < GRID_ROWS; i++) {
    b.add(PART.metal, [-inner, inner], around((i / GRID_ROWS) * top, 0.02), around(back + 0.01, 0.02));
  }

  // Posts
  for (const x of [-half + POST / 2, half - POST / 2]) {
    b.add(PART.post, around(x, POST), [0, top], [-POST, 0]);
    b.add(PART.metal, around(x, POST), [0, top], [back - POST / 2, back + POST / 2]);
  }

  deck(b);

  // Placard rail: a shallow channel with a folded lip along the top and bottom
  b.add(PART.rail, [-inner, inner], [-RAIL + 0.03, 0], [-0.05, -0.02]);
  b.add(PART.metal, [-inner, inner], [-0.035, 0.012], [-0.05, 0.012]);
  b.add(PART.metal, [-inner, inner], [-RAIL + 0.012, -RAIL + 0.055], [-0.05, 0.012]);

  return b.build();
}

/** The open top of the rack, with the wall rising above it. */
export function crownGeometry(): BufferGeometry {
  const b = new Boxes();
  // Starts below the roof and a touch further back, so no seam shows where the two walls meet
  const z = WALL_Z - 0.01;
  b.quad(PART.wall, [0, 0, 1], [
    [-WALL_HALF, -0.3, z],
    [WALL_HALF, -0.3, z],
    [WALL_HALF, 40, z],
    [-WALL_HALF, 40, z],
  ]);
  deck(b);
  b.add(PART.metal, [-inner, inner], [-0.1, 0.012], [-0.05, 0.012]);
  for (const x of [-half + POST / 2, half - POST / 2]) {
    b.add(PART.metal, around(x, POST + 0.02), [0, 0.05], [-POST - 0.01, 0.01]);
    b.add(PART.metal, around(x, POST + 0.02), [0, 0.05], [back - POST / 2 - 0.01, back + POST / 2 + 0.01]);
  }
  return b.build();
}
