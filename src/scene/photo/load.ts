import {
  BufferAttribute,
  BufferGeometry,
  Data3DTexture,
  DataTexture,
  LinearFilter,
  LinearMipmapLinearFilter,
  RGBAFormat,
  Sphere,
  Vector3,
  type Texture,
} from "three";
import type { Field } from "./field";
import { unpack, type Head, type Unpacked } from "./unpack";

/** A model as it leaves the forge, ready for the graphics chip. */
export interface CameraModel extends Pick<Head, "id" | "zones" | "surfaces" | "glass" | "low" | "high"> {
  /** The finish the real camera has, and what each preset changes about it. */
  factory: Head["factory"];
  finishes: Head["finishes"];
  geometry: BufferGeometry;
  bent: Texture;
  shade: Texture;
  /** The item itself as a coarse volume, for reflections in its own parts. */
  field: { texture: Data3DTexture; low: Vector3; cell: number; size: Vector3 } | null;
}

/** Reads a .cam file here and now. `close` is for the one that is lifted. */
export const readModel = async (file: ArrayBuffer, close: boolean) => assemble(await unpack(file, close));

/** Reads a .cam file beside the page, so that motion does not stutter meanwhile. The file is used up. */
export async function openModel(file: ArrayBuffer, close: boolean): Promise<CameraModel> {
  const helper = helperFor();
  if (!helper) return readModel(file, close);
  const id = ++count;
  const parts = await new Promise<Unpacked>((resolve, reject) => {
    waiting.set(id, { resolve, reject });
    helper.postMessage({ id, file, close }, [file]);
  });
  return assemble(parts);
}

const waiting = new Map<number, { resolve: (parts: Unpacked) => void; reject: (reason: Error) => void }>();
let count = 0;
let helper: Worker | null | undefined;

function helperFor(): Worker | null {
  if (helper !== undefined) return helper;
  helper = null;
  // Safari before 16.4 cannot read pictures in a worker
  if (typeof OffscreenCanvas === "undefined") return null;
  try {
    const made = new Worker(new URL("./unpack.worker.ts", import.meta.url), { type: "module" });
    made.onmessage = ({ data }: MessageEvent<{ id: number; parts?: Unpacked; error?: string }>) => {
      const asked = waiting.get(data.id);
      waiting.delete(data.id);
      if (data.parts) asked?.resolve(data.parts);
      else asked?.reject(new Error(data.error));
    };
    // It could not start. From now on the page does it itself, the files in hand are asked for again
    made.onerror = () => {
      helper = null;
      for (const asked of waiting.values()) asked.reject(new Error("The worker stopped"));
      waiting.clear();
    };
    helper = made;
  } catch {
    // Workers are not allowed here
  }
  return helper;
}

function assemble({ head, position, normal, uv, zone, turn, index, shade, bent, field }: Unpacked): CameraModel {
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(position, 3));
  geometry.setAttribute("normal", new BufferAttribute(normal, 4, true));
  geometry.setAttribute("uv", new BufferAttribute(uv, 2, true));
  geometry.setAttribute("_zone", new BufferAttribute(zone, 4, true));
  geometry.setAttribute("_turn", new BufferAttribute(turn, 4, true));
  geometry.setIndex(new BufferAttribute(index, 1));
  const low = new Vector3(...head.low);
  const high = new Vector3(...head.high);
  geometry.boundingSphere = new Sphere(low.clone().add(high).multiplyScalar(0.5), low.distanceTo(high) / 2);
  const { id, zones, surfaces, glass, factory, finishes } = head;
  return {
    id, zones, surfaces, glass, factory, finishes, low: head.low, high: head.high, geometry,
    shade: texture(shade, head.size),
    bent: texture(bent, head.size / 2),
    field: field && { texture: volume(field), low: new Vector3(...field.low), cell: field.cell, size: new Vector3(...field.size) },
  };
}

function volume({ data, size }: Field): Data3DTexture {
  const map = new Data3DTexture(data, ...size);
  map.format = RGBAFormat;
  map.magFilter = LinearFilter;
  map.minFilter = LinearFilter;
  map.needsUpdate = true;
  return map;
}

function texture(data: Uint8Array<ArrayBuffer>, size: number): Texture {
  const map = new DataTexture(data, size, size, RGBAFormat);
  map.magFilter = LinearFilter;
  map.minFilter = LinearMipmapLinearFilter;
  map.generateMipmaps = true;
  map.needsUpdate = true;
  return map;
}
