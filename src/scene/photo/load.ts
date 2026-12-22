import {
  BufferAttribute,
  BufferGeometry,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RGBAFormat,
  Sphere,
  Vector3,
  type Texture,
} from "three";
import type { Finish } from "@/lib/catalogue";
import type { GlassSpec } from "./material";
import type { SurfaceName } from "./surfaces";

/** A model as it leaves the forge, ready for the graphics chip. */
export interface CameraModel {
  id: string;
  geometry: BufferGeometry;
  zones: string[];
  surfaces: SurfaceName[];
  glass: GlassSpec[];
  /** The finish the real camera has, and what each preset changes about it. */
  factory: Finish;
  finishes: Record<Finish, Record<string, SurfaceName>>;
  bent: Texture;
  shade: Texture;
  /** Bounding box in millimetres. */
  low: [number, number, number];
  high: [number, number, number];
}

interface Head {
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

/** Reads a .cam file. See write() in forge/bake.py for the layout. */
export async function readModel(file: ArrayBuffer): Promise<CameraModel> {
  const view = new DataView(file);
  if (view.getUint32(0, false) !== 0x43414d31) throw new Error("Not a camera model");
  const headSize = view.getUint32(4, true);
  const head = JSON.parse(new TextDecoder().decode(new Uint8Array(file, 8, headSize))) as Head;
  let at = 8 + headSize;
  const [body, shade, bent] = head.parts.map((size) => file.slice(at, (at += size)));
  const [geometry, shadeMap, bentMap] = await Promise.all([
    unpack(body).then((raw) => buildGeometry(raw, head)),
    picture(shade).then((grey) => tiles(grey, head.size)),
    picture(bent).then((grey) => tiles(grey, head.size / 2)),
  ]);
  const { id, zones, surfaces, glass, factory, finishes, low, high } = head;
  return { id, zones, surfaces, glass, factory, finishes, low, high, geometry, shade: shadeMap, bent: bentMap };
}

async function unpack(data: ArrayBuffer): Promise<Uint8Array> {
  const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

function buildGeometry(raw: Uint8Array, head: Head): BufferGeometry {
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

  // Zone, openness, and light returned by the parts around it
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

  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(position, 3));
  geometry.setAttribute("normal", new BufferAttribute(normal, 4, true));
  geometry.setAttribute("uv", new BufferAttribute(uv, 2, true));
  geometry.setAttribute("_zone", new BufferAttribute(zone, 4, true));
  geometry.setAttribute("_turn", new BufferAttribute(turn, 4, true));
  geometry.setIndex(new BufferAttribute(n > 65535 ? index : new Uint16Array(index), 1));
  const low = new Vector3(...head.low);
  const high = new Vector3(...head.high);
  geometry.boundingSphere = new Sphere(low.clone().add(high).multiplyScalar(0.5), low.distanceTo(high) / 2);
  return geometry;
}

/** Pixels of a picture as RGBA bytes. */
async function picture(data: ArrayBuffer): Promise<Uint8ClampedArray> {
  const image = await createImageBitmap(new Blob([data], { type: "image/webp" }), { colorSpaceConversion: "none" });
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext("2d", { willReadFrequently: true })!;
  context.drawImage(image, 0, 0);
  image.close();
  return context.getImageData(0, 0, canvas.width, canvas.height).data;
}

/** Three grey tiles stacked from top to bottom become the channels of one texture. */
function tiles(grey: Uint8ClampedArray, size: number): Texture {
  const area = size * size;
  const out = new Uint8Array(area * 4).fill(255);
  for (let k = 0; k < 3; k++) for (let i = 0; i < area; i++) out[i * 4 + k] = grey[(k * area + i) * 4];
  const texture = new DataTexture(out, size, size, RGBAFormat);
  texture.magFilter = LinearFilter;
  texture.minFilter = LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}
