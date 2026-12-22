"use client";

import { ImagePlus, Pencil, Trash2, X } from "lucide-react";
import { useRef, useState } from "react";
import { entryName, FINISH_LABEL, SIZE_LABEL, TEMPLATE_LABEL, type Entry } from "@/lib/catalogue";
import { useEntry, useStore } from "@/lib/store";
import { Photo, usePhoto } from "./photo";
import { Button, IconButton, Notice, useLast, usePanelFocus } from "./ui";
import { useFreeArea } from "./use-free-area";

function rows(entry: Entry): [label: string, value: string, mono?: boolean][] {
  return [
    ["Make", entry.make || "Not set"],
    ["Model", entry.model || "Not set"],
    ["Year", entry.year === null ? "Unknown" : String(entry.year), entry.year !== null],
    ["Type", TEMPLATE_LABEL[entry.template]],
    ["Finish", FINISH_LABEL[entry.finish]],
    ["Size", SIZE_LABEL[entry.size]],
  ];
}

export function RecordSheet() {
  const view = useStore((s) => s.view);
  const open = useStore((s) => s.open);
  const back = useStore((s) => s.back);
  const shown = view.name === "record";
  const entry = useLast(useEntry(shown ? view.id : null));
  const photo = usePhoto(entry, shown);

  const sheet = useRef<HTMLElement>(null);
  usePanelFocus(sheet, shown);
  useFreeArea(sheet, shown);

  return (
    <section
      ref={sheet}
      role="dialog"
      aria-modal="true"
      aria-labelledby="record-title"
      tabIndex={-1}
      inert={!shown}
      data-open={shown}
      className="panel panel-sheet absolute inset-x-0 bottom-0 mx-auto flex max-h-[68%] max-w-[560px] flex-col rounded-t-lg border border-b-0 border-border bg-card shadow-lift outline-none"
    >
      <div className="flex items-center justify-between pt-1.5 pr-1.5 pl-4">
        <h2 id="record-title" className="text-[17px] font-semibold">
          Record
        </h2>
        <IconButton icon={X} label="Close the record" onClick={back} />
      </div>

      {entry && (
        <>
          <div className="min-h-0 overflow-y-auto overscroll-contain px-4 pb-2">
            {entry.hasPhoto && photo ? (
              <button
                type="button"
                aria-label="Show the photo larger"
                className="block w-full overflow-hidden rounded-md border border-border"
                onClick={() => open({ name: "photo", id: entry.id })}
              >
                <Photo src={photo} alt={`Photo of ${entryName(entry)}`} className="aspect-[2/1] w-full object-cover" />
              </button>
            ) : (
              <button
                type="button"
                className="flex h-14 w-full items-center justify-center gap-2 rounded-md border border-dashed border-border text-[14px] font-medium text-muted active:bg-raised"
                onClick={() => open({ name: "form", id: entry.id })}
              >
                <ImagePlus aria-hidden size={18} strokeWidth={2} />
                Add a photo
              </button>
            )}
            <dl className="mt-1.5 grid grid-cols-[76px_1fr] text-[15px]">
              {rows(entry).map(([label, value, mono]) => (
                <div key={label} className="col-span-2 grid grid-cols-subgrid border-b border-border py-2 last:border-b-0">
                  <dt className="text-muted">{label}</dt>
                  <dd className={`min-w-0 font-medium break-words ${mono ? "font-mono" : ""}`}>{value}</dd>
                </div>
              ))}
            </dl>
          </div>
          <Actions key={`${entry.id}-${shown}`} entry={entry} />
        </>
      )}
    </section>
  );
}

function Actions({ entry }: { entry: Entry }) {
  const open = useStore((s) => s.open);
  const remove = useStore((s) => s.remove);
  const [asking, setAsking] = useState(false);
  const [failed, setFailed] = useState(false);

  return (
    <div className="pb-safe border-t border-border px-4 pt-3">
      {asking ? (
        <>
          <p className="mb-3 text-[14px] leading-snug" role="alert">
            Delete {entryName(entry)}
            {entry.hasPhoto ? " and its photo" : ""}? This cannot be undone.
          </p>
          <div className="flex gap-2.5">
            <Button className="flex-1" onClick={() => setAsking(false)}>
              Keep it
            </Button>
            <Button tone="danger" icon={Trash2} className="flex-1" onClick={() => setFailed(remove(entry.id) !== null)}>
              Delete
            </Button>
          </div>
          {failed && (
            <div className="mt-2">
              <Notice tone="danger">The browser refused to change its storage. Try again.</Notice>
            </div>
          )}
        </>
      ) : (
        <div className="flex gap-2.5">
          <Button tone="danger" icon={Trash2} onClick={() => setAsking(true)}>
            Delete
          </Button>
          <Button icon={Pencil} className="flex-1" onClick={() => open({ name: "form", id: entry.id })}>
            Edit
          </Button>
        </div>
      )}
    </div>
  );
}
