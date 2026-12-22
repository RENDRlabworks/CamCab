"use client";

import { ImagePlus, NotebookText, X } from "lucide-react";
import { useRef } from "react";
import { entryName } from "@/lib/catalogue";
import { useEntry, useStore } from "@/lib/store";
import { Photo, usePhoto } from "./photo";
import { Button, IconButton, useLast, usePanelFocus } from "./ui";
import { useFreeArea } from "./use-free-area";

/** What surrounds a lifted item: its name, its photo and its record. */
export function Lifted() {
  const view = useStore((s) => s.view);
  const open = useStore((s) => s.open);
  const close = useStore((s) => s.close);
  const shown = view.name === "item";
  const entry = useLast(useEntry(shown ? view.id : null));
  const photo = useLast(usePhoto(entry, shown));

  const panel = useRef<HTMLElement>(null);
  const foot = useRef<HTMLDivElement>(null);
  usePanelFocus(panel, shown);
  useFreeArea(foot, shown);

  return (
    <section
      ref={panel}
      role="dialog"
      aria-modal="true"
      aria-label={entry ? entryName(entry) : undefined}
      tabIndex={-1}
      inert={!shown}
      data-open={shown}
      className="panel pointer-events-none absolute inset-0 outline-none"
    >
      <div className="pt-safe absolute top-0 right-0 p-1.5">
        <IconButton icon={X} label="Put back on the rack" className="pointer-events-auto" onClick={close} />
      </div>
      {entry && (
        <div
          ref={foot}
          className={`panel panel-up pb-safe absolute inset-x-0 bottom-0 mx-auto max-w-[560px] px-4`}
          data-open={shown}
        >
          {entry.model && entry.make && <p className="text-[15px] font-medium text-muted">{entry.make}</p>}
          <div className="flex items-baseline justify-between gap-4">
            <h2 className="min-w-0 text-[32px] leading-[1.08] font-semibold tracking-[-0.015em] text-balance break-words">
              {entry.model || entry.make}
            </h2>
            {entry.year !== null && <p className="shrink-0 font-mono text-[15px] text-muted">{entry.year}</p>}
          </div>
          <div className="pointer-events-auto mt-4 flex gap-2.5">
            {entry.hasPhoto ? (
              <button
                type="button"
                aria-label="Show the photo"
                className="size-[52px] shrink-0 overflow-hidden rounded-md border border-border bg-raised transition-transform duration-150 active:scale-95"
                onClick={() => open({ name: "photo", id: entry.id })}
              >
                {photo && <Photo src={photo} alt="" className="size-full object-cover" />}
              </button>
            ) : (
              <button
                type="button"
                aria-label="Add a photo"
                className="grid size-[52px] shrink-0 place-items-center rounded-md border border-dashed border-border bg-background/85 text-muted active:bg-raised"
                onClick={() => open({ name: "form", id: entry.id })}
              >
                <ImagePlus aria-hidden size={20} strokeWidth={2} />
              </button>
            )}
            <Button
              tone="accent"
              icon={NotebookText}
              className="h-[52px] flex-1 text-[16px]"
              onClick={() => open({ name: "record", id: entry.id })}
            >
              Record
            </Button>
          </div>
        </div>
      )}
    </section>
  );
}
