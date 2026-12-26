import type { Entry, Template } from "./catalogue";
import { recognise } from "./library";

/** Sample shelf for /?demo. It lives under its own storage keys. Newest first: a new sample goes on top. */

type Row = [make: string, model: string, year: number | null, Template];

const ROWS: Row[] = [
  ["Minolta", "X-370", 1984, "slr"],
  ["Nikon", "FM2", 1982, "slr"],
  ["Rollei", "Rolleiflex 2.8F", 1960, "tlr"],
  ["Leica", "M3", 1954, "rangefinder"],
  ["Contax", "T2", 1990, "point-and-shoot"],
  ["Nikon", "Nikkor-S 50mm f/1.4", 1962, "lens"],
  ["Olympus", "OM-1", 1973, "slr"],
  ["Canon", "Canonet QL17 GIII", 1972, "rangefinder"],
  ["Olympus", "Trip 35", 1967, "point-and-shoot"],
  ["Yashica", "Mat-124 G", 1970, "tlr"],
  ["Canon", "AE-1", 1976, "slr"],
  ["Leica", "Summicron 50mm f/2", 1956, "lens"],
  ["Voigtländer", "Bessa R", 2000, "rangefinder"],
  ["Pentax", "K1000", 1976, "slr"],
  ["Olympus", "mju-II", 1997, "point-and-shoot"],
  ["Minolta", "Autocord", 1955, "tlr"],
  ["KMZ", "Helios 44-2", null, "lens"],
  ["Leica", "M6", 1984, "rangefinder"],
  ["Minolta", "SR-T 101", 1966, "slr"],
  ["Zeiss", "Planar 50mm f/1.7", 1975, "lens"],
  ["Yashica", "T4", 1990, "point-and-shoot"],
  ["Mamiya", "C330", 1969, "tlr"],
  ["Nikon", "F", 1959, "slr"],
  ["Rollei", "35", 1966, "point-and-shoot"],
  ["Canon", "FD 135mm f/2.5", 1971, "lens"],
  ["Minolta", "CLE", 1980, "rangefinder"],
  ["Praktica", "MTL 5", 1983, "slr"],
];

/** The samples this rack was not given yet, going by how many it had before. */
export function demoEntries(given: number): Entry[] {
  return ROWS.slice(0, Math.max(ROWS.length - given, 0)).map(([make, model, year, template], i) => ({
    id: `demo-${ROWS.length - i}`,
    make,
    model,
    year,
    template,
    // As it left the factory
    finish: recognise({ make, model })?.factory ?? "black",
    size: "medium",
    hasPhoto: false,
  }));
}
