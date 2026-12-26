import type { Finish, Template } from "./catalogue";
import files from "./models.json";

/**
 * The real cameras and lenses the app has a model of. An entry whose name fits one is
 * shown as exactly that camera. Any other entry borrows the closest body of its type,
 * without the lettering that would give it the wrong name.
 */

interface Known {
  /** Name of its files in /models. */
  id: string;
  /** As a collector writes it. */
  make: string;
  model: string;
  year: number;
  template: Template;
  /** Words that name the maker, see plain(). */
  makers: string[];
  /** Fits what is left of the name without the maker. */
  fits: RegExp;
  /** The maker is clear from the model name alone. */
  famous?: boolean;
  /** Focal length of a lens in mm. */
  focal?: number;
  /** Stands in first when nothing is known but the type. */
  typical?: boolean;
}

const LEITZ = ["ernstleitz", "leitz", "wetzlar", "leica"];
const ZEISS = ["carlzeiss", "zeiss", "contax", "yashica", "kyocera"];
const PENTAX = ["asahi", "pentax"];

const ALL: Known[] = [
  { id: "nikon-fm2", make: "Nikon", model: "FM2", year: 1982, template: "slr", makers: ["nikon"], fits: /^fm2n?$/ },
  { id: "nikon-f", make: "Nikon", model: "F", year: 1959, template: "slr", makers: ["nikon"], fits: /^f(eyelevel|apollo)?$/ },
  { id: "canon-ae1", make: "Canon", model: "AE-1", year: 1976, template: "slr", makers: ["canon"], fits: /^ae1$/ },
  { id: "olympus-om1", make: "Olympus", model: "OM-1", year: 1973, template: "slr", makers: ["olympus"], fits: /^om1n?(md)?$/ },
  { id: "pentax-k1000", make: "Pentax", model: "K1000", year: 1976, template: "slr", makers: PENTAX, fits: /^k1000(se)?$/, typical: true },
  { id: "minolta-srt-101", make: "Minolta", model: "SR-T 101", year: 1966, template: "slr", makers: ["minolta"], fits: /^srt101b?$/ },
  { id: "minolta-x-370", make: "Minolta", model: "X-370", year: 1984, template: "slr", makers: ["minolta"], fits: /^x370$/ },
  { id: "praktica-mtl5", make: "Praktica", model: "MTL 5", year: 1983, template: "slr", makers: ["pentacon", "praktica"], fits: /^mtl5b?$/ },
  { id: "leica-m3", make: "Leica", model: "M3", year: 1954, template: "rangefinder", makers: LEITZ, fits: /^m3(ss|ds|singlestroke|doublestroke)?$/ },
  { id: "leica-m6", make: "Leica", model: "M6", year: 1984, template: "rangefinder", makers: LEITZ, fits: /^m6(classic|ttl)?$/ },
  { id: "canonet-ql17", make: "Canon", model: "Canonet QL17 GIII", year: 1972, template: "rangefinder", makers: ["canon"], fits: /^et(new)?(ql17(giii|g3|3)?|(giii|g3)(ql)?17)$/, famous: true, typical: true },
  { id: "bessa-r", make: "Voigtländer", model: "Bessa R", year: 2000, template: "rangefinder", makers: ["voigtlander", "voigtlaender", "cosina"], fits: /^bessar$/ },
  { id: "minolta-cle", make: "Minolta", model: "CLE", year: 1980, template: "rangefinder", makers: ["minolta"], fits: /^cle$/ },
  { id: "rolleiflex-28f", make: "Rollei", model: "Rolleiflex 2.8F", year: 1960, template: "tlr", makers: ["frankeheidecke", "frankeundheidecke", "rollei"], fits: /^(flex)?28f(planar|xenotar)?$/ },
  { id: "minolta-autocord", make: "Minolta", model: "Autocord", year: 1955, template: "tlr", makers: ["minolta"], fits: /^autocord(l|lmx|mxs|ra|i|ii|iii|1|2|3)?$/, famous: true, typical: true },
  { id: "yashica-mat-124g", make: "Yashica", model: "Mat-124 G", year: 1970, template: "tlr", makers: ["yashica"], fits: /^mat124g$/ },
  { id: "mamiya-c330", make: "Mamiya", model: "C330", year: 1969, template: "tlr", makers: ["mamiya"], fits: /^c330(professional|pro)?f?$/ },
  { id: "olympus-trip-35", make: "Olympus", model: "Trip 35", year: 1967, template: "point-and-shoot", makers: ["olympus"], fits: /^trip35$/ },
  { id: "olympus-mju-2", make: "Olympus", model: "mju-II", year: 1997, template: "point-and-shoot", makers: ["olympus"], fits: /^mju(ii|2)(stylusepic)?$|^stylusepic(mjuii|mju2|dlx)?$/ },
  { id: "contax-t2", make: "Contax", model: "T2", year: 1990, template: "point-and-shoot", makers: ["contax", "kyocera"], fits: /^t2$/ },
  { id: "yashica-t4", make: "Yashica", model: "T4", year: 1990, template: "point-and-shoot", makers: ["yashica", "kyocera"], fits: /^t4$/, typical: true },
  { id: "rollei-35", make: "Rollei", model: "35", year: 1966, template: "point-and-shoot", makers: ["rollei"], fits: /^35$/ },
  { id: "nikkor-50-14", make: "Nikon", model: "Nikkor-S 50mm f/1.4", year: 1962, template: "lens", makers: ["nikon", "nipponkogaku"], fits: /^(?!.*(af|zoom)).*nikkor.*50.*14/, focal: 50, famous: true },
  { id: "summicron-50", make: "Leica", model: "Summicron 50mm f/2", year: 1956, template: "lens", makers: LEITZ, fits: /^(?!summicronr).*summicron.*50/, focal: 50, famous: true },
  { id: "helios-44-2", make: "KMZ", model: "Helios 44-2", year: 1958, template: "lens", makers: ["kmz", "zenit", "mmz", "valdai", "jov"], fits: /^helios442/, focal: 58, famous: true },
  { id: "planar-50", make: "Zeiss", model: "Planar 50mm f/1.7", year: 1975, template: "lens", makers: ZEISS, fits: /planar.*50.*17|planar.*17.*50/, focal: 50, typical: true },
  { id: "canon-fd-135", make: "Canon", model: "FD 135mm f/2.5", year: 1971, template: "lens", makers: ["canon"], fits: /^(lens)?fd135.*25/, focal: 135 },
];

interface File {
  factory: Finish;
  low: [number, number, number];
  high: [number, number, number];
  shelf: string;
  hero: string;
}

const FILES = files as unknown as Record<string, File | undefined>;

/** Everything the app knows about one model before it has loaded. Sizes are millimetres. */
export interface LibraryModel extends Known, File {}

export const LIBRARY: LibraryModel[] = ALL.flatMap((known) => {
  const file = FILES[known.id];
  return file ? [{ ...known, ...file }] : [];
});

/** Lower case letters and digits only, so "SR-T 101" and "srt101" are the same name. */
function plain(text: string): string {
  return text
    .replace(/[µμ]/g, "mju")
    .replace(/mju\s*\[\s*mju:?\s*\]/gi, "mju")
    .normalize("NFKD")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

interface Name {
  make: string;
  model: string;
}

/** What is left of a name without its maker, or null if it names another one. */
function without(makers: string[], text: string): string | null {
  const rest = makers.reduce((t, maker) => t.replaceAll(maker, ""), text);
  return rest === text ? null : rest;
}

/** The model this name stands for, if the library has it. */
export function recognise(name: Name): LibraryModel | null {
  const text = plain(`${name.make} ${name.model}`);
  if (!text) return null;
  return (
    LIBRARY.find((m) => {
      const rest = without(m.makers, text);
      if (rest === "") return false;
      return rest !== null ? m.fits.test(rest) : m.famous === true && m.fits.test(text);
    }) ?? null
  );
}

/** How an entry is shown: which model, and how much of its lettering still fits. */
export interface Body {
  model: LibraryModel;
  names: "all" | "maker" | "none";
}

const focalLength = (text: string) => {
  const mm = /(\d{2,4})\s*mm/i.exec(text) ?? /\b(\d{2,4})\s*\//.exec(text);
  return mm ? Number(mm[1]) : null;
};

/** How alike two model names start. A series shares the letters in front, like X-300 and X-370. */
function alike(a: string, b: string): number {
  const [x, y] = [a, b].map((name) => /^[a-z]*/.exec(name)![0]);
  if (!x || x[0] !== y[0]) return 0;
  return x === y ? 1 : 0.5;
}

export function bodyFor(entry: Name & { template: Template; year: number | string | null }): Body {
  const known = recognise(entry);
  if (known?.template === entry.template) return { model: known, names: "all" };

  const text = plain(`${entry.make} ${entry.model}`);
  const year = Number(entry.year) || null;
  const focal = focalLength(entry.model);
  let best: Body | null = null;
  let most = -Infinity;
  for (const model of LIBRARY) {
    if (model.template !== entry.template) continue;
    const rest = without(model.makers, text);
    const related = rest !== null;
    let score = (related ? 3 + alike(rest, plain(model.model)) : 0) + (model.typical ? 1.6 : 0);
    if (year) score -= Math.min(Math.abs(year - model.year) / 9, 3);
    if (focal && model.focal) score -= 4 * Math.abs(Math.log2(focal / model.focal));
    if (score > most) {
      most = score;
      best = { model, names: related ? "maker" : "none" };
    }
  }
  return best ?? { model: LIBRARY[0], names: "none" };
}

/** Zones a body leaves out when it stands in for another camera. */
export function hides(names: Body["names"], zone: string): boolean {
  if (names === "all") return false;
  return /^(ink|mark)model/.test(zone) || (names === "none" && /^(ink|mark)maker/.test(zone));
}
