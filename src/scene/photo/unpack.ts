import type { Finish } from "@/lib/catalogue";
import { fieldOf, type Field } from "./field";
import type { GlassSpec } from "./material";
import type { SurfaceName } from "./surfaces";

/** Takes a .cam file apart into plain arrays. Runs in a worker, so nothing here may touch the page. */

export interface Head {
  id: string;
  zones: string[];
  surfaces: SurfaceName[];
  glass: GlassSpec[];
  factory: Finish;
  finishes: Record<Finish, Record<string, SurfaceName>>;
  low: [number, number, number];
  high: [number, number, number];
  vertices: number;
  triangles: number;
  size: number;
  parts: [number, number, number];
}

export interface Unpacked {
  head: Head;
  position: Float32Array<ArrayBuffer>;
  normal: Int16Array<ArrayBuffer>;
  uv: Uint16Array<ArrayBuffer>;
  /** Zone, openness, and light returned by the parts around it. */
  zone: Uint8Array<ArrayBuffer>;
  turn: Uint8Array<ArrayBuffer>;
  index: Uint16Array<ArrayBuffer> | Uint32Array<ArrayBuffer>;
  shade: Uint8Array<ArrayBuffer>;
  bent: Uint8Array<ArrayBuffer>;
  /** Only for models that are looked at closely. */
  field: Field | null;
}

/** Reads a .cam file. See write() in forge/bake.py for the layout. */
export async function unpack(file: ArrayBuffer, close: boolean): Promise<Unpacked> {
  const view = new DataView(file);
  if (view.getUint32(0, false) !== 0x43414d31) throw new Error("Not a camera model");
  const headSize = view.getUint32(4, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 8, headSize))) as Head;
  let at = 8 + headSize;
  const [body, shade, bent] = head.parts.map((size) => file.slice(at, (at += size)));
  const [arrays, shadeMap, bentMap] = await Promise.all([
    inflate(body).then((raw) => geometryOf(raw, head)),
    picture(shade).then((grey) => tiles(grey, head.size)),
    picture(bent).then((grey) => tiles(grey, head.size / 2)),
  ]);
  const parts = { head, ...arrays, shade: shadeMap, bent: bentMap };
  return { ...parts, field: close ? fieldOf(parts) : null };
}

async function inflate(data: ArrayBuffer): Promise<Uint8Array> {
  const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

function geometryOf(raw: Uint8Array, head: Head) {
  const n = head.vertices;
  let at = 0;
  /** One column of numbers, stored as differences from the row before. */
  const column = (wide: boolean) => {
    const out = new Uint16Array(n);
    const mask = wide ? 0xffff : 0xff;
    let last = 0;
    for (let i = 0; i < n; i++) {
      const z = wide ? raw[at + i] | (raw[at + n + i] << 8) : raw[at + i];
      last = (last + ((z >>> 1) ^ -(z & 1))) & mask;
      out[i] = last;
    }
    at += wide ? 2 * n : n;
    return out;
  };

  const position = new Float32Array(n * 3);
  for (let k = 0; k < 3; k++) {
    const c = column(true);
    const scale = (head.high[k] - head.low[k]) / 65535;
    for (let i = 0; i < n; i++) position[i * 3 + k] = head.low[k] + c[i] * scale;
  }

  const ox = column(true);
  const oy = column(true);
  const normal = new Int16Array(n * 4);
  for (let i = 0; i < n; i++) {
    let x = (ox[i] / 4095) * 2 - 1;
    let y = (oy[i] / 4095) * 2 - 1;
    const z = 1 - Math.abs(x) - Math.abs(y);
    if (z < 0) {
      const fold = (1 - Math.abs(y)) * (x >= 0 ? 1 : -1);
      y = (1 - Math.abs(x)) * (y >= 0 ? 1 : -1);
      x = fold;
    }
    const k = 32767 / Math.hypot(x, y, z);
    normal[i * 4] = x * k;
    normal[i * 4 + 1] = y * k;
    normal[i * 4 + 2] = z * k;
  }

  const uv = new Uint16Array(n * 2);
  for (let k = 0; k < 2; k++) {
    const c = column(true);
    for (let i = 0; i < n; i++) uv[i * 2 + k] = (c[i] * 65535) / 8191;
  }

  const zone = new Uint8Array(n * 4);
  for (let k = 0; k < 3; k++) {
    const c = column(false);
    for (let i = 0; i < n; i++) zone[i * 4 + k] = c[i];
  }

  const turn = new Uint8Array(n * 4);
  for (let k = 0; k < 4; k++) {
    const c = column(false);
    for (let i = 0; i < n; i++) turn[i * 4 + k] = c[i];
  }

  const m = head.triangles * 3;
  const index = new Uint32Array(m);
  let next = 0;
  for (let i = 0; i < m; i++) {
    const back = raw[at + i] | (raw[at + m + i] << 8) | (raw[at + 2 * m + i] << 16);
    index[i] = next - back;
    if (back === 0) next++;
  }

  return { position, normal, uv, zone, turn, index: n > 65535 ? index : new Uint16Array(index) };
}

/** Pixels of a picture as RGBA bytes. */
async function picture(data: ArrayBuffer): Promise<Uint8ClampedArray> {
  const image = await createImageBitmap(new Blob([data], { type: "image/webp" }), { colorSpaceConversion: "none" });
  const { width, height } = image;
  const canvas = typeof OffscreenCanvas === "undefined" ? Object.assign(document.createElement("canvas"), { width, height }) : new OffscreenCanvas(width, height);
  const context = canvas.getContext("2d", { willReadFrequently: true }) as CanvasRenderingContext2D | OffscreenCanvasRenderingContext2D;
  context.drawImage(image, 0, 0);
  image.close();
  return context.getImageData(0, 0, width, height).data;
}

/** Three grey tiles stacked from top to bottom become the channels of one texture. */
function tiles(grey: Uint8ClampedArray, size: number) {
  const area = size * size;
  const out = new Uint8Array(area * 4).fill(255);
  for (let k = 0; k < 3; k++) for (let i = 0; i < area; i++) out[i * 4 + k] = grey[(k * area + i) * 4];
  return out;
}
