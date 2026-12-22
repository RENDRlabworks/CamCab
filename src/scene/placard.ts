import type { Entry } from "@/lib/catalogue";
import type { Theme } from "@/lib/theme";
import { BAY, COLUMNS, RAIL, type Metrics } from "./layout";

/**
 * Draws the placards of one shelf at device resolution. They are part of the
 * scene, not the page, so they stay glued to the rail while it scrolls.
 */

const INK: Record<Theme, { card: string; edge: string; shadow: string; text: string; muted: string }> = {
  dark: { card: "#0e0f10", edge: "rgba(255,255,255,0.09)", shadow: "rgba(0,0,0,0.4)", text: "#f3f1ec", muted: "#a19f9a" },
  light: { card: "#fdfdfd", edge: "rgba(20,24,28,0.12)", shadow: "rgba(20,24,28,0.12)", text: "#17181a", muted: "#5f6266" },
};

let families: { sans: string; mono: string } | null = null;

/** Resolves once the faces used on placards can be drawn. */
export async function loadPlacardFonts() {
  const css = getComputedStyle(document.documentElement);
  const sans = css.getPropertyValue("--font-archivo").trim() || "sans-serif";
  const mono = css.getPropertyValue("--font-jetbrains").trim() || "monospace";
  families = { sans, mono };
  await Promise.all([
    document.fonts.load(`500 12px ${sans}`, "Aé"),
    document.fonts.load(`600 12px ${sans}`, "Aé"),
    document.fonts.load(`400 12px ${mono}`, "19"),
  ]).catch(() => undefined);
}

/** Tried in order: narrower first, then a little smaller, so names stay readable as long as possible. */
const FITS: [stretch: string, scale: number][] = [
  ["normal", 1],
  ["semi-condensed", 1],
  ["condensed", 1],
  ["extra-condensed", 1],
  ["extra-condensed", 0.9],
];

function fitText(
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  room: number,
  weight: number,
  size: number,
  face: string,
) {
  for (const [stretch, scale] of FITS) {
    ctx.font = `${stretch} ${weight} ${size * scale}px ${face}`;
    if (ctx.measureText(text).width <= room) {
      ctx.fillText(text, x, y);
      return;
    }
  }
  let cut = text;
  while (cut.length > 1 && ctx.measureText(`${cut}…`).width > room) cut = cut.slice(0, -1).trimEnd();
  ctx.fillText(`${cut}…`, x, y, room);
}

export function placardSize(m: Metrics, ratio: number) {
  return {
    width: Math.round(BAY * COLUMNS * m.unit * ratio),
    height: Math.round(RAIL * m.unit * ratio),
  };
}

export function drawPlacards(
  canvas: HTMLCanvasElement,
  entries: (Entry | undefined)[],
  theme: Theme,
  m: Metrics,
  ratio: number,
) {
  const size = placardSize(m, ratio);
  if (canvas.width !== size.width) canvas.width = size.width;
  if (canvas.height !== size.height) canvas.height = size.height;
  const ctx = canvas.getContext("2d");
  if (!ctx || !families) return;
  const { sans, mono } = families;
  const ink = INK[theme];
  const snap = (v: number) => Math.round(v * ratio) / ratio;

  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, size.width, size.height);
  ctx.scale(ratio, ratio);
  ctx.textBaseline = "alphabetic";

  const s = m.unit / 54.17;
  const bay = BAY * m.unit;
  const top = snap(4 * s);
  const height = snap(RAIL * m.unit - 8.5 * s);
  const width = snap(bay - 6 * s);
  const pad = 5.5 * s;
  const hair = 1 / ratio;

  entries.forEach((entry, i) => {
    if (!entry) return;
    const x = snap(i * bay + 3 * s);

    ctx.beginPath();
    ctx.roundRect(x, top, width, height, 2.5 * s);
    ctx.save();
    ctx.shadowColor = ink.shadow;
    ctx.shadowBlur = 2.5 * s * ratio;
    ctx.shadowOffsetY = 1 * s * ratio;
    ctx.fillStyle = ink.card;
    ctx.fill();
    ctx.restore();
    ctx.beginPath();
    ctx.roundRect(x + hair / 2, top + hair / 2, width - hair, height - hair, 2.5 * s);
    ctx.lineWidth = hair;
    ctx.strokeStyle = ink.edge;
    ctx.stroke();

    const left = x + pad;
    const right = x + width - pad;
    const first = top + height * 0.42;
    const second = top + height * 0.84;

    let yearWidth = 0;
    if (entry.year !== null) {
      ctx.font = `400 ${9 * s}px ${mono}`;
      ctx.fillStyle = ink.muted;
      const year = String(entry.year);
      yearWidth = ctx.measureText(year).width + 4 * s;
      ctx.textAlign = "right";
      ctx.fillText(year, right, first);
      ctx.textAlign = "left";
    }

    // With only one name to show, it takes the strong line
    const strong = entry.model || entry.make;
    const quiet = entry.model ? entry.make : "";
    if (quiet) {
      ctx.fillStyle = ink.muted;
      fitText(ctx, quiet, left, first, right - left - yearWidth, 500, 9.5 * s, sans);
    }
    ctx.fillStyle = ink.text;
    fitText(ctx, strong, left, second, right - left, 600, 11.5 * s, sans);
  });
}
