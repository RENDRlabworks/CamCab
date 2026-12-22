/**
 * Photo handling. One upload becomes two images:
 *   stored  small enough that dozens fit in localStorage
 *   detail  sharper, held in memory only, so the AI can read engravings
 */

export interface PreparedPhoto {
  stored: string;
  detail: string;
}

const STORED_EDGE = 880;
/** Browsers give a site about 5 MB, which makes this roughly 75 photos. */
const STORED_BYTES = 48 * 1024;
const DETAIL_EDGE = 1568;

export class PhotoError extends Error {}

async function decode(file: Blob): Promise<HTMLImageElement> {
  const url = URL.createObjectURL(file);
  try {
    const image = new Image();
    await new Promise((resolve, reject) => {
      image.onload = resolve;
      image.onerror = reject;
      image.src = url;
    });
    return image;
  } catch {
    throw new PhotoError("That file could not be opened as a photo.");
  } finally {
    URL.revokeObjectURL(url);
  }
}

function draw(image: HTMLImageElement, edge: number): HTMLCanvasElement {
  const scale = Math.min(1, edge / Math.max(image.naturalWidth, image.naturalHeight));
  const canvas = document.createElement("canvas");
  canvas.width = Math.max(1, Math.round(image.naturalWidth * scale));
  canvas.height = Math.max(1, Math.round(image.naturalHeight * scale));
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new PhotoError("This browser could not process the photo.");
  ctx.fillStyle = "#fff";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas;
}

/** Bytes held by a base64 data URL. */
function weigh(dataUrl: string): number {
  return Math.floor(((dataUrl.length - dataUrl.indexOf(",") - 1) * 3) / 4);
}

/** WebP where the browser can write it, JPEG everywhere else (Safari). */
function encode(canvas: HTMLCanvasElement, quality: number): string {
  const webp = canvas.toDataURL("image/webp", quality);
  return webp.startsWith("data:image/webp") ? webp : canvas.toDataURL("image/jpeg", quality);
}

export async function preparePhoto(file: Blob): Promise<PreparedPhoto> {
  const image = await decode(file);
  if (!image.naturalWidth || !image.naturalHeight) {
    throw new PhotoError("That file could not be opened as a photo.");
  }

  let stored = "";
  shrink: for (const edge of [STORED_EDGE, 720, 560]) {
    const canvas = draw(image, edge);
    for (const quality of [0.82, 0.72, 0.62, 0.5]) {
      stored = encode(canvas, quality);
      if (weigh(stored) <= STORED_BYTES) break shrink;
    }
  }

  return { stored, detail: draw(image, DETAIL_EDGE).toDataURL("image/jpeg", 0.85) };
}
