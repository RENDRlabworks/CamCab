/** The vocabulary shared by the rack, the forms and the AI fill route. */

export const TEMPLATES = [
  "slr",
  "rangefinder",
  "tlr",
  "point-and-shoot",
  "lens",
] as const;
export type Template = (typeof TEMPLATES)[number];

export const TEMPLATE_LABEL: Record<Template, string> = {
  slr: "SLR",
  rangefinder: "Rangefinder",
  tlr: "TLR",
  "point-and-shoot": "Point and shoot",
  lens: "Lens",
};

export const FINISHES = [
  "black",
  "chrome",
  "two-tone",
  "tan",
  "oxblood",
  "forest",
  "navy",
] as const;
export type Finish = (typeof FINISHES)[number];

export const FINISH_LABEL: Record<Finish, string> = {
  black: "Black",
  chrome: "Chrome",
  "two-tone": "Two-tone",
  tan: "Tan leatherette",
  oxblood: "Oxblood leatherette",
  forest: "Forest leatherette",
  navy: "Navy leatherette",
};

export const SIZES = ["small", "medium", "large"] as const;
export type Size = (typeof SIZES)[number];

export const SIZE_LABEL: Record<Size, string> = {
  small: "Small",
  medium: "Medium",
  large: "Large",
};

export interface Entry {
  id: string;
  make: string;
  model: string;
  year: number | null;
  template: Template;
  finish: Finish;
  size: Size;
  /** The photo itself lives under its own storage key and is read on demand. */
  hasPhoto: boolean;
}

/** Everything the form can change. */
export interface Draft {
  make: string;
  model: string;
  year: string;
  template: Template;
  finish: Finish;
  size: Size;
  photo: string | null;
}

export const EMPTY_DRAFT: Draft = {
  make: "",
  model: "",
  year: "",
  template: "slr",
  finish: "black",
  size: "medium",
  photo: null,
};

export const FIRST_CAMERA_YEAR = 1826;

export const MAX_NAME_LENGTH = 60;

export function parseYear(input: string): number | null | "invalid" {
  const text = input.trim();
  if (!text) return null;
  if (!/^\d{4}$/.test(text)) return "invalid";
  const year = Number(text);
  const latest = new Date().getFullYear() + 1;
  return year >= FIRST_CAMERA_YEAR && year <= latest ? year : "invalid";
}

export function entryName(entry: Pick<Entry, "make" | "model">): string {
  return [entry.make, entry.model].filter(Boolean).join(" ");
}

function oneOf<T extends string>(list: readonly T[], value: unknown): value is T {
  return typeof value === "string" && (list as readonly string[]).includes(value);
}

/** Reads one stored record. Unknown looks fall back to defaults, never to a lost entry. */
export function reviveEntry(raw: unknown): Entry | null {
  if (typeof raw !== "object" || raw === null) return null;
  const r = raw as Record<string, unknown>;
  if (typeof r.id !== "string" || !r.id) return null;
  return {
    id: r.id,
    make: typeof r.make === "string" ? r.make : "",
    model: typeof r.model === "string" ? r.model : "",
    year: typeof r.year === "number" && Number.isInteger(r.year) ? r.year : null,
    template: oneOf(TEMPLATES, r.template) ? r.template : "slr",
    finish: oneOf(FINISHES, r.finish) ? r.finish : "black",
    size: oneOf(SIZES, r.size) ? r.size : "medium",
    hasPhoto: r.hasPhoto === true,
  };
}
