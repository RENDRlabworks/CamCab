import { unpack } from "./unpack";

/** Unpacks one file at a time and hands the arrays over without copying them. */
self.onmessage = async ({ data }: MessageEvent<{ id: number; file: ArrayBuffer; close: boolean }>) => {
  try {
    const parts = await unpack(data.file, data.close);
    const arrays = [...Object.values(parts), parts.field?.data].filter((part) => ArrayBuffer.isView(part));
    self.postMessage({ id: data.id, parts }, { transfer: arrays.map((array) => array.buffer) });
  } catch (error) {
    self.postMessage({ id: data.id, error: error instanceof Error ? error.message : "It could not be read" });
  }
};
