"use client";

import { X } from "lucide-react";
import { useEffect, useRef } from "react";
import { entryName } from "@/lib/catalogue";
import { useEntry, useStore } from "@/lib/store";
import { Photo, usePhoto } from "./photo";
import { IconButton, useLast, usePanelFocus } from "./ui";

/** The photo on its own. A tap anywhere closes it. */
export function PhotoView() {
  const view = useStore((s) => s.view);
  const back = useStore((s) => s.back);
  const shown = view.name === "photo";
  const entry = useLast(useEntry(shown ? view.id : null));
  const photo = useLast(usePhoto(entry, shown));
  const panel = useRef<HTMLElement>(null);
  usePanelFocus(panel, shown);

  useEffect(() => {
    if (!shown) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") back();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [shown, back]);

  return (
    <section
      ref={panel}
      role="dialog"
      aria-modal="true"
      aria-label={entry ? `Photo of ${entryName(entry)}` : undefined}
      tabIndex={-1}
      inert={!shown}
      data-open={shown}
      className="panel absolute inset-0 flex flex-col bg-background outline-none"
      onClick={back}
    >
      <div className="pt-safe flex items-center justify-between py-1.5 pr-1.5 pl-4">
        <p className="min-w-0 truncate text-[15px] font-semibold">
          {entry && entryName(entry)}
          {entry?.year != null && <span className="ml-2 font-mono text-[14px] font-normal text-muted">{entry.year}</span>}
        </p>
        <IconButton icon={X} label="Close the photo" />
      </div>
      <div className="pb-safe grid min-h-0 flex-1 place-items-center px-3">
        {photo && entry && (
          <Photo src={photo} alt={`Photo of ${entryName(entry)}`} className="max-h-full max-w-full rounded-md object-contain" />
        )}
      </div>
    </section>
  );
}
