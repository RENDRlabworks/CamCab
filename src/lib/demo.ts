import type { Entry, Finish, Size, Template } from "./catalogue";

/** Sample shelf for /?demo. It lives under its own storage keys. */

type Row = [make: string, model: string, year: number | null, Template, Finish, Size?];

const ROWS: Row[] = [
  ["Nikon", "FM2", 1982, "slr", "black"],
  ["Rollei", "Rolleiflex 2.8F", 1960, "tlr", "two-tone"],
  ["Leica", "M3", 1954, "rangefinder", "chrome"],
  ["Contax", "T2", 1990, "point-and-shoot", "chrome", "small"],
  ["Nikon", "Nikkor 50mm f/1.4", 1977, "lens", "black"],
  ["Olympus", "OM-1", 1973, "slr", "tan"],
  ["Canon", "Canonet QL17 GIII", 1972, "rangefinder", "two-tone"],
  ["Olympus", "Trip 35", 1967, "point-and-shoot", "oxblood"],
  ["Yashica", "Mat-124 G", 1970, "tlr", "black"],
  ["Canon", "AE-1", 1976, "slr", "two-tone"],
  ["Leica", "Summicron 50mm f/2", 1969, "lens", "chrome", "small"],
  ["Voigtländer", "Bessa R", 2000, "rangefinder", "forest"],
  ["Pentax", "K1000", 1976, "slr", "chrome"],
  ["Olympus", "mju-II", 1997, "point-and-shoot", "black", "small"],
  ["Minolta", "Autocord", 1955, "tlr", "chrome"],
  ["KMZ", "Helios 44-2", null, "lens", "black"],
  ["Leica", "M6", 1984, "rangefinder", "black"],
  ["Minolta", "SR-T 101", 1966, "slr", "navy"],
  ["Zeiss", "Planar 50mm f/1.7", 1975, "lens", "black"],
  ["Yashica", "T4", 1990, "point-and-shoot", "black"],
  ["Mamiya", "C330", 1969, "tlr", "black", "large"],
  ["Nikon", "F", 1959, "slr", "black", "large"],
  ["Rollei", "35", 1966, "point-and-shoot", "two-tone", "small"],
  ["Canon", "FD 135mm f/2.5", 1971, "lens", "two-tone", "large"],
  ["Minolta", "CLE", 1980, "rangefinder", "navy", "small"],
  ["Praktica", "MTL 5", 1983, "slr", "oxblood"],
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
