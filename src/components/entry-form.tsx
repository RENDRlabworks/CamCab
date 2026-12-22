"use client";

import { Camera, Sparkles, X } from "lucide-react";
import { useEffect, useRef, useState, type ChangeEvent, type FormEvent, type ReactNode } from "react";
import {
  FINISHES,
  FINISH_LABEL,
  MAX_NAME_LENGTH,
  SIZES,
  SIZE_LABEL,
  TEMPLATES,
  TEMPLATE_LABEL,
  type Draft,
} from "@/lib/catalogue";
import { identify, IdentifyError } from "@/lib/identify";
import { PhotoError, preparePhoto } from "@/lib/photo";
import { useStore, type SaveProblem } from "@/lib/store";
import { SWATCH } from "@/scene/finishes";
import { flourish } from "@/scene/stage-state";
import { Photo } from "./photo";
import { TypeIcon } from "./type-icon";
import { Button, Field, IconButton, Notice, useLast, usePanelFocus } from "./ui";
import { useFreeArea } from "./use-free-area";

/** Add and edit share one sheet. The model above it follows every choice. */
export function EntryForm() {
  const view = useStore((s) => s.view);
  const back = useStore((s) => s.back);
  const shown = view.name === "form";
  const draft = useLast(useStore((s) => s.draft));
  const editing = useLast(shown ? view.id !== null : null) ?? false;
  const [visit, setVisit] = useState(0);
  const [wasShown, setWasShown] = useState(false);
  if (shown !== wasShown) {
    setWasShown(shown);
    if (shown) setVisit(visit + 1);
  }

  const sheet = useRef<HTMLElement>(null);
  usePanelFocus(sheet, shown);
  useFreeArea(sheet, shown);

  return (
    <section
      ref={sheet}
      role="dialog"
      aria-modal="true"
      aria-labelledby="form-title"
      tabIndex={-1}
      inert={!shown}
      data-open={shown}
      className="panel panel-sheet absolute inset-x-0 top-[29%] bottom-0 mx-auto flex max-w-[560px] flex-col rounded-t-lg border border-b-0 border-border bg-card shadow-lift outline-none"
    >
      <div className="flex items-center justify-between pt-1.5 pr-1.5 pl-4">
        <h2 id="form-title" className="text-[17px] font-semibold">
          {editing ? "Edit" : "New on the rack"}
        </h2>
        <IconButton icon={X} label="Close without saving" onClick={back} />
      </div>
      {draft && <FormBody key={visit} draft={draft} editing={editing} shown={shown} />}
    </section>
  );
}

const PROBLEM: Record<SaveProblem, string> = {
  name: "Add a make or a model.",
  year: "Use four digits, like 1972.",
  full: "This browser has no room left for CamCab. Delete an entry or a photo, then save again.",
  blocked: "This browser is blocking storage, so nothing can be saved. Private browsing is the usual cause.",
};

function FormBody({ draft, editing, shown }: { draft: Draft; editing: boolean; shown: boolean }) {
  const edit = useStore((s) => s.edit);
  const save = useStore((s) => s.save);
  const [problem, setProblem] = useState<SaveProblem | null>(null);
  const [lit, setLit] = useState<{ fields: string[]; round: number }>({ fields: [], round: 0 });
  const make = useRef<HTMLInputElement>(null);
  const year = useRef<HTMLInputElement>(null);

  const change = (patch: Partial<Draft>) => {
    setProblem(null);
    edit(patch);
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    const trouble = save();
    setProblem(trouble);
    const field = trouble === "name" ? make : trouble === "year" ? year : null;
    field?.current?.focus();
  };

  // A new key restarts the highlight on each fill
  const glow = (field: string) => ({
    key: `${field}-${lit.fields.includes(field) ? lit.round : 0}`,
    className: lit.fields.includes(field) ? "just-filled" : "",
  });
  const { key: makeKey, ...makeGlow } = glow("make");
  const { key: modelKey, ...modelGlow } = glow("model");
  const { key: yearKey, ...yearGlow } = glow("year");

  return (
    <form noValidate className="flex min-h-0 flex-1 flex-col" onSubmit={submit}>
      <div className="min-h-0 flex-1 space-y-4 overflow-y-auto overscroll-contain px-4 pt-0.5 pb-5">
        <Fill
          draft={draft}
          shown={shown}
          onFilled={(patch) => {
            change(patch);
            flourish();
            setLit((l) => ({ fields: Object.keys(patch), round: l.round + 1 }));
          }}
        />

        <div className="grid grid-cols-[1fr_96px] gap-x-2.5 gap-y-3">
          <Field
            key={makeKey}
            {...makeGlow}
            ref={make}
            id="make"
            label="Make"
            value={draft.make}
            maxLength={MAX_NAME_LENGTH}
            autoComplete="off"
            autoCapitalize="words"
            spellCheck={false}
            error={problem === "name" ? PROBLEM.name : undefined}
            onChange={(e) => change({ make: e.target.value })}
          />
          <Field
            key={yearKey}
            {...yearGlow}
            className={`font-mono ${yearGlow.className}`}
            ref={year}
            id="year"
            label="Year"
            value={draft.year}
            maxLength={4}
            inputMode="numeric"
            autoComplete="off"
            error={problem === "year" ? PROBLEM.year : undefined}
            onChange={(e) => change({ year: e.target.value.replace(/\D/g, "") })}
          />
          <div className="col-span-2">
            <Field
              key={modelKey}
              {...modelGlow}
              id="model"
              label="Model"
              value={draft.model}
              maxLength={MAX_NAME_LENGTH}
              autoComplete="off"
              autoCapitalize="words"
              spellCheck={false}
              onChange={(e) => change({ model: e.target.value })}
            />
          </div>
        </div>

        <Choice legend="Type" value={TEMPLATE_LABEL[draft.template]} className="grid-cols-5">
          {TEMPLATES.map((template) => (
            <Option
              key={template}
              name="template"
              label={TEMPLATE_LABEL[template]}
              checked={draft.template === template}
              onSelect={() => change({ template })}
              className="h-12"
            >
              <TypeIcon template={template} />
            </Option>
          ))}
        </Choice>

        <Choice legend="Finish" value={FINISH_LABEL[draft.finish]} className="grid-cols-7">
          {FINISHES.map((finish) => (
            <Option
              key={finish}
              name="finish"
              label={FINISH_LABEL[finish]}
              checked={draft.finish === finish}
              onSelect={() => change({ finish })}
              className="h-11 overflow-hidden"
            >
              <span aria-hidden className="absolute inset-1 overflow-hidden rounded-sm">
                <span className="absolute inset-x-0 top-0 h-[36%]" style={{ background: SWATCH[finish][0] }} />
                <span className="absolute inset-x-0 top-[36%] bottom-0" style={{ background: SWATCH[finish][1] }} />
              </span>
            </Option>
          ))}
        </Choice>

        <Choice legend="Size" className="grid-cols-3">
          {SIZES.map((size) => (
            <Option
              key={size}
              name="size"
              label={SIZE_LABEL[size]}
              checked={draft.size === size}
              onSelect={() => change({ size })}
              className="h-11"
            >
              <span aria-hidden className="text-[14px] font-medium">
                {SIZE_LABEL[size]}
              </span>
            </Option>
          ))}
        </Choice>
      </div>

      <div className="pb-safe border-t border-border px-4 pt-3">
        {(problem === "full" || problem === "blocked") && (
          <div role="alert" className="mb-3">
            <Notice tone="danger">{PROBLEM[problem]}</Notice>
          </div>
        )}
        <Button type="submit" tone="accent" className="h-[52px] w-full text-[16px]">
          {editing ? "Save changes" : "Add to the rack"}
        </Button>
      </div>
    </form>
  );
}

/** One photo does two jobs: it belongs to the entry, and the AI can read it. */
function Fill({
  draft,
  shown,
  onFilled,
}: {
  draft: Draft;
  shown: boolean;
  onFilled: (patch: Partial<Draft>) => void;
}) {
  const detail = useStore((s) => s.detail);
  const setPhoto = useStore((s) => s.setPhoto);
  const [name, setName] = useState("");
  const [loading, setLoading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [note, setNote] = useState<{ text: string; bad: boolean } | null>(null);
  const request = useRef<AbortController | null>(null);

  useEffect(() => {
    if (!shown) request.current?.abort();
  }, [shown]);
  useEffect(() => () => request.current?.abort(), []);

  const pick = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setLoading(true);
    setNote(null);
    try {
      const photo = await preparePhoto(file);
      setPhoto(photo.stored, photo.detail);
    } catch (error) {
      setNote({ text: error instanceof PhotoError ? error.message : "That photo could not be read.", bad: true });
    } finally {
      setLoading(false);
    }
  };

  const ask = async () => {
    const controller = new AbortController();
    request.current?.abort();
    request.current = controller;
    setAsking(true);
    setNote(null);
    try {
      const found = await identify(detail ?? draft.photo, name.trim(), controller.signal);
      const patch: Partial<Draft> = {
        ...(found.make && { make: found.make }),
        ...(found.model && { model: found.model }),
        ...(found.year && { year: String(found.year) }),
        ...(found.template && { template: found.template }),
        ...(found.finish && { finish: found.finish }),
      };
      onFilled(patch);
      setNote(
        found.make || found.model
          ? { text: "Filled in below. Correct anything that looks off.", bad: false }
          : { text: "The AI could not tell which one this is. Fill in what you know.", bad: false },
      );
    } catch (error) {
      if (controller.signal.aborted) return;
      setNote({ text: error instanceof IdentifyError ? error.message : "Something went wrong. Fill it in by hand.", bad: true });
    } finally {
      if (request.current === controller) setAsking(false);
    }
  };

  const canAsk = !loading && (draft.photo !== null || name.trim() !== "");

  return (
    <div className="rounded-md border border-border bg-background/50 p-2.5">
      <div className="flex gap-2.5">
        <div className="relative size-24 shrink-0">
          <label
            className={`relative grid size-full place-items-center overflow-hidden rounded-md text-muted has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent ${draft.photo ? "border border-border" : "border border-dashed border-border active:bg-raised"}`}
          >
            <input
              type="file"
              accept="image/*"
              className="sr-only"
              aria-label={draft.photo ? "Replace the photo" : "Take or choose a photo"}
              onChange={pick}
            />
            {draft.photo ? (
              <Photo src={draft.photo} alt="" className={`size-full object-cover ${loading ? "opacity-40" : ""}`} />
            ) : (
              <span aria-hidden className="flex flex-col items-center gap-1.5 text-[13px] font-medium">
                <Camera size={24} strokeWidth={1.8} className={loading ? "animate-pulse" : ""} />
                {loading ? "Reading" : "Photo"}
              </span>
            )}
          </label>
          {draft.photo && (
            <button
              type="button"
              aria-label="Remove the photo"
              className="absolute -top-2 -right-2 grid size-9 place-items-center"
              onClick={() => setPhoto(null, null)}
            >
              <span className="grid size-6 place-items-center rounded-full border border-border bg-card text-foreground">
                <X aria-hidden size={14} strokeWidth={2.4} />
              </span>
            </button>
          )}
        </div>

        <div className="flex min-w-0 flex-1 flex-col justify-between">
          <input
            aria-label="Name to look up"
            placeholder="Or type a name"
            value={name}
            maxLength={MAX_NAME_LENGTH}
            autoComplete="off"
            spellCheck={false}
            enterKeyHint="go"
            className="h-11 w-full min-w-0 rounded-md border border-border bg-field px-3 text-base outline-none placeholder:text-muted focus:border-accent"
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => {
              if (e.key !== "Enter") return;
              e.preventDefault();
              if (canAsk && !asking) void ask();
            }}
          />
          <Button icon={Sparkles} busy={asking} disabled={!canAsk} onClick={ask} className="h-11 w-full [&>svg]:text-accent">
            {asking ? "Looking" : "Fill in with AI"}
          </Button>
        </div>
      </div>
      <div role="status" className={note ? "mt-2.5" : ""}>
        {note && <Notice tone={note.bad ? "danger" : "muted"}>{note.text}</Notice>}
      </div>
    </div>
  );
}

function Choice({
  legend,
  value,
  className,
  children,
}: {
  legend: string;
  value?: string;
  className: string;
  children: ReactNode;
}) {
  return (
    <fieldset className="min-w-0">
      <legend className="mb-1.5 text-[13px] font-medium text-muted">
        {legend}
        {value && <span className="ml-2 text-foreground">{value}</span>}
      </legend>
      <div className={`grid gap-1.5 ${className}`}>{children}</div>
    </fieldset>
  );
}

function Option({
  name,
  label,
  checked,
  onSelect,
  className = "",
  children,
}: {
  name: string;
  label: string;
  checked: boolean;
  onSelect: () => void;
  className?: string;
  children: ReactNode;
}) {
  return (
    <label
      className={`relative grid cursor-pointer place-items-center rounded-md border transition-colors duration-150 has-focus-visible:outline-2 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent ${
        checked ? "border-accent bg-raised text-foreground ring-1 ring-accent" : "border-border bg-field text-muted active:bg-raised"
      } ${className}`}
    >
      <input type="radio" name={name} aria-label={label} checked={checked} onChange={onSelect} className="sr-only" />
      {children}
    </label>
  );
}
