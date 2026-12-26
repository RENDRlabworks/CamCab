import { reviveEntry, type Entry } from "./catalogue";

/**
 * localStorage layout
 *   <ns>:entries        JSON array of records, newest first
 *   <ns>:photo:<id>     one compressed photo as a data URL
 *   <ns>:samples        demo only: how many samples the rack was given
 *
 * Photos sit under their own keys so editing a name never rewrites megabytes.
 */

export class StorageFullError extends Error {
  constructor() {
    super("Storage is full");
    this.name = "StorageFullError";
  }
}

export class StorageBlockedError extends Error {
  constructor() {
    super("Storage is not available");
    this.name = "StorageBlockedError";
  }
}

let ns = "camcab:v1";

export function setNamespace(name: string) {
  ns = name;
}

export const entriesKey = () => `${ns}:entries`;
const photoKey = (id: string) => `${ns}:photo:${id}`;
const samplesKey = () => `${ns}:samples`;

function read(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key: string, value: string | null) {
  let store: Storage;
  try {
    store = window.localStorage;
  } catch {
    throw new StorageBlockedError();
  }
  if (value === null) {
    store.removeItem(key);
    return;
  }
  try {
    store.setItem(key, value);
  } catch {
    throw new StorageFullError();
  }
}

/** True once anything was saved, even if the list is empty again. */
const hasEntries = () => read(entriesKey()) !== null;

/** How many samples the demo rack was given so far. The first racks got 26 and did not note it. */
export function samplesGiven(): number {
  return hasEntries() ? Number(read(samplesKey())) || 26 : 0;
}

export function noteSamples(count: number) {
  write(samplesKey(), String(count));
}

export function loadEntries(): Entry[] {
  const text = read(entriesKey());
  if (!text) return [];
  try {
    const raw: unknown = JSON.parse(text);
    if (!Array.isArray(raw)) return [];
    return raw.map(reviveEntry).filter((e): e is Entry => e !== null);
  } catch {
    return [];
  }
}

export function loadPhoto(id: string): string | null {
  return read(photoKey(id));
}

/**
 * Writes the photo first, then the list, and puts the old photo back if the
 * list does not fit. Either both land or neither does.
 */
export function commit(entries: Entry[], photo?: { id: string; data: string | null }) {
  const before = photo ? read(photoKey(photo.id)) : null;
  if (photo) write(photoKey(photo.id), photo.data);
  try {
    write(entriesKey(), JSON.stringify(entries));
  } catch (error) {
    if (photo) write(photoKey(photo.id), before);
    throw error;
  }
}
