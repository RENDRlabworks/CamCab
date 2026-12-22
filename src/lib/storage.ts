import { reviveEntry, type Entry } from "./catalogue";

/**
 * localStorage layout
 *   <ns>:entries        JSON array of records, newest first
 *   <ns>:photo:<id>     one compressed photo as a data URL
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
export const hasEntries = () => read(entriesKey()) !== null;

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
