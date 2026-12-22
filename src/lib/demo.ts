import type { Entry, Finish, Size, Template } from "./catalogue";

/** Sample shelf for /?demo. It lives under its own storage keys. */

type Row = [make: string, model: string, year: number | null, Template, Finish, Size?];

const ROWS: Row[] = [
  ["Nikon", "FM2", 1982, "slr", "chrome"],
  ["Rollei", "Rolleiflex 2.8F", 1960, "tlr", "two-tone"],
  ["Leica", "M3", 1954, "rangefinder", "chrome"],
  ["Contax", "T2", 1990, "point-and-shoot", "chrome"],
  ["Nikon", "Nikkor-S 50mm f/1.4", 1962, "lens", "two-tone"],
  ["Olympus", "OM-1", 1973, "slr", "chrome"],
  ["Canon", "Canonet QL17 GIII", 1972, "rangefinder", "chrome"],
  ["Olympus", "Trip 35", 1967, "point-and-shoot", "chrome"],
  ["Yashica", "Mat-124 G", 1970, "tlr", "black"],
  ["Canon", "AE-1", 1976, "slr", "chrome"],
  ["Leica", "Summicron 50mm f/2", 1956, "lens", "chrome"],
  ["Voigtländer", "Bessa R", 2000, "rangefinder", "chrome"],
  ["Pentax", "K1000", 1976, "slr", "chrome"],
  ["Olympus", "mju-II", 1997, "point-and-shoot", "black"],
  ["Minolta", "Autocord", 1955, "tlr", "two-tone"],
  ["KMZ", "Helios 44-2", null, "lens", "black"],
  ["Leica", "M6", 1984, "rangefinder", "black"],
  ["Minolta", "SR-T 101", 1966, "slr", "chrome"],
  ["Zeiss", "Planar 50mm f/1.7", 1975, "lens", "black"],
  ["Yashica", "T4", 1990, "point-and-shoot", "black"],
  ["Mamiya", "C330", 1969, "tlr", "black"],
  ["Nikon", "F", 1959, "slr", "black"],
  ["Rollei", "35", 1966, "point-and-shoot", "chrome"],
  ["Canon", "FD 135mm f/2.5", 1971, "lens", "black"],
  ["Minolta", "CLE", 1980, "rangefinder", "black"],
  ["Praktica", "MTL 5", 1983, "slr", "chrome"],
];

export function demoEntries(): Entry[] {
  return ROWS.map(([make, model, year, template, finish, size = "medium"], i) => ({
    id: `demo-${i + 1}`,
    make,
    model,
    year,
    template,
    finish,
    size,
    hasPhoto: false,
  }));
}
