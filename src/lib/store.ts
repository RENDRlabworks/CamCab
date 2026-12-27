import { create } from "zustand";
import {
  EMPTY_DRAFT,
  entryName,
  parseYear,
  type Draft,
  type Entry,
} from "./catalogue";
import { demoEntries } from "./demo";
import { recognise } from "./library";
import {
  commit,
  entriesKey,
  loadEntries,
  loadPhoto,
  noteSamples,
  samplesGiven,
  setNamespace,
  StorageFullError,
} from "./storage";
import { applyTheme, readTheme, type Theme } from "./theme";

/**
 * What the screen shows. Every step in pushes a history entry, so the phone's
 * back gesture closes a photo, a record or a lifted camera like any other page.
 */
export type View =
  | { name: "rack" }
  | { name: "item"; id: string }
  | { name: "record"; id: string }
  | { name: "photo"; id: string }
  | { name: "form"; id: string | null };

export type SaveProblem = "name" | "year" | "full" | "blocked";

interface Store {
  ready: boolean;
  theme: Theme;
  /** Newest first. */
  entries: Entry[];
  /** Goes up when a stored photo changes, so open views read it again. */
  photoStamp: number;
  view: View;
  /** The lifted item is being looked at from close by. */
  near: boolean;
  draft: Draft | null;
  /** Sharper copy of the draft photo for the AI. Never stored. */
  detail: string | null;
  /** The entry on its way from the form to its shelf. */
  landing: string | null;

  start: () => () => void;
  toggleTheme: () => void;
  open: (view: View) => void;
  /** One step back. */
  back: () => void;
  /** All the way back to the rack. */
  close: () => void;
  edit: (change: Partial<Draft>) => void;
  setPhoto: (photo: string | null, detail: string | null) => void;
  save: () => SaveProblem | null;
  remove: (id: string) => SaveProblem | null;
  landed: () => void;
}

interface Step {
  view: View;
  depth: number;
}

const RACK: View = { name: "rack" };

function currentStep(): Step {
  const step = (window.history.state as { camcab?: Step } | null)?.camcab;
  return step ?? { view: RACK, depth: 0 };
}

function writeStep(step: Step, how: "push" | "replace") {
  const state = { ...window.history.state, camcab: step };
  if (how === "push") window.history.pushState(state, "");
  else window.history.replaceState(state, "");
}

const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);

function draftFrom(entry: Entry): Draft {
  return {
    make: entry.make,
    model: entry.model,
    year: entry.year === null ? "" : String(entry.year),
    template: entry.template,
    finish: entry.finish,
    size: entry.size,
    photo: entry.hasPhoto ? loadPhoto(entry.id) : null,
  };
}

const problem = (error: unknown): SaveProblem => (error instanceof StorageFullError ? "full" : "blocked");

export const useStore = create<Store>((set, get) => {
  /** A new entry left half filled comes back the next time the form opens. */
  let unsaved: Pick<Store, "draft" | "detail"> | null = null;

  /** Everything that goes with a view. An entry that is gone leads back to the rack. */
  const arrive = (view: View, entries = get().entries): Partial<Store> => {
    const { view: from, draft, detail } = get();
    if (from.name === "form" && from.id === null && draft) unsaved = { draft, detail };

    if (view.name === "rack") return { view, draft: null, detail: null };
    if (view.name === "form" && view.id === null) {
      return { view, ...(unsaved ?? { draft: { ...EMPTY_DRAFT }, detail: null }) };
    }
    const entry = entries.find((e) => e.id === view.id);
    if (!entry) return { view: RACK, draft: null, detail: null };
    return { view, draft: view.name === "form" ? draftFrom(entry) : null, detail: null };
  };

  /** Another tab may have written since this one last read. */
  const fresh = () => {
    const stored = loadEntries();
    return stored.length ? stored : get().entries;
  };

  const leave = (steps: number) => {
    const { depth } = currentStep();
    const n = Math.min(steps, depth);
    if (n > 0) window.history.go(-n);
  };

  return {
    ready: false,
    theme: "dark",
    entries: [],
    photoStamp: 0,
    view: RACK,
    near: false,
    draft: null,
    detail: null,
    landing: null,

    start() {
      const demo = new URLSearchParams(window.location.search).has("demo");
      if (demo) {
        setNamespace("camcab:demo");
        try {
          // A rack from an earlier visit gets what was added to the samples since
          const given = samplesGiven();
          const added = demoEntries(given);
          if (added.length) {
            noteSamples(given + added.length);
            commit([...added, ...loadEntries()]);
          }
        } catch {
          // Storage is off, so the demo starts empty like the real rack
        }
      }
      const entries = loadEntries();
      set({ ready: true, theme: readTheme(), entries, ...arrive(currentStep().view, entries) });

      const onPop = () => {
        const next = currentStep().view;
        if (JSON.stringify(next) !== JSON.stringify(get().view)) set(arrive(next));
      };
      const onStorage = (event: StorageEvent) => {
        if (event.key !== null && event.key !== entriesKey()) return;
        const list = loadEntries();
        const { view } = get();
        const gone = view.name !== "rack" && view.id !== null && !list.some((e) => e.id === view.id);
        set((s) => ({
          entries: list,
          photoStamp: s.photoStamp + 1,
          ...(gone ? { view: RACK, draft: null, detail: null } : {}),
        }));
      };
      window.addEventListener("popstate", onPop);
      window.addEventListener("storage", onStorage);
      return () => {
        window.removeEventListener("popstate", onPop);
        window.removeEventListener("storage", onStorage);
      };
    },

    toggleTheme() {
      const theme = get().theme === "dark" ? "light" : "dark";
      applyTheme(theme);
      set({ theme });
    },

    open(view) {
      const { depth } = currentStep();
      writeStep({ view, depth: depth + 1 }, "push");
      set(arrive(view));
    },

    back() {
      if (currentStep().depth > 0) window.history.back();
      else set(arrive(RACK));
    },

    close() {
      set(arrive(RACK));
      leave(Infinity);
    },

    edit(change) {
      const { draft } = get();
      if (!draft) return;
      const next = { ...draft, ...change };
      // A name the library knows brings the type and the finish of the real camera with it
      const known = recognise(next);
      if (known && known.id !== recognise(draft)?.id) {
        next.template = known.template;
        next.finish = change.finish ?? known.factory;
      }
      set({ draft: next });
    },

    setPhoto(photo, detail) {
      const { draft } = get();
      if (draft) set({ draft: { ...draft, photo }, detail });
    },

    save() {
      const { draft, view } = get();
      if (!draft || view.name !== "form") return null;
      const make = draft.make.trim();
      const model = draft.model.trim();
      if (!entryName({ make, model })) return "name";
      const year = parseYear(draft.year);
      if (year === "invalid") return "year";

      const list = fresh();
      const existing = view.id === null ? undefined : list.find((e) => e.id === view.id);
      const entry: Entry = {
        id: existing?.id ?? newId(),
        make,
        model,
        year,
        template: draft.template,
        finish: draft.finish,
        size: draft.size,
        hasPhoto: draft.photo !== null,
      };
      const entries = existing ? list.map((e) => (e.id === entry.id ? entry : e)) : [entry, ...list];
      try {
        commit(entries, { id: entry.id, data: draft.photo });
      } catch (error) {
        return problem(error);
      }
      // Asks the browser not to clear the collection when space runs low
      void navigator.storage?.persist?.().catch(() => undefined);

      const photoStamp = get().photoStamp + 1;
      if (existing) {
        // Without a draft a second tap on Save does nothing while history steps back
        set({ entries, photoStamp, draft: null, detail: null });
        get().back();
      } else {
        set({ entries, photoStamp, ...arrive(RACK), landing: entry.id });
        unsaved = null;
        leave(Infinity);
      }
      return null;
    },

    remove(id) {
      const entries = fresh().filter((e) => e.id !== id);
      try {
        commit(entries, { id, data: null });
      } catch (error) {
        return problem(error);
      }
      set({ entries, ...arrive(RACK) });
      leave(Infinity);
      return null;
    },

    landed() {
      set({ landing: null });
    },
  };
});

export function useEntry(id: string | null): Entry | undefined {
  return useStore((s) => (id === null ? undefined : s.entries.find((e) => e.id === id)));
}
