"use client";

import { invalidate } from "@react-three/fiber";
import { Moon, Plus, Sun } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { entryName } from "@/lib/catalogue";
import { useStore } from "@/lib/store";
import { press } from "@/scene/items";
import { COLUMNS, measure, POST, rowCount, view as eye, type Metrics } from "@/scene/layout";
import { Button, IconButton } from "./ui";

/** Room under the last shelf so the add button never covers a placard for good. */
const TAIL = 88;

function hold(id: string | null) {
  if (press.id === id) return;
  press.id = id;
  invalidate();
}

/**
 * The scroll surface. It is an ordinary list of buttons laid exactly over the
 * shelves, which gives the 3D rack native scrolling, taps and screen reader
 * support. The scene follows the scroll position.
 */
export function RackList({ plain }: { plain: boolean }) {
  const ready = useStore((s) => s.ready);
  const entries = useStore((s) => s.entries);
  const theme = useStore((s) => s.theme);
  const open = useStore((s) => s.open);
  const landing = useStore((s) => s.landing);
  const toggleTheme = useStore((s) => s.toggleTheme);
  const active = useStore((s) => s.view.name === "rack");

  const scroller = useRef<HTMLDivElement>(null);
  const header = useRef<HTMLElement>(null);
  const [layout, setLayout] = useState<{ m: Metrics; head: number } | null>(null);

  useLayoutEffect(() => {
    const box = scroller.current;
    if (!box) return;
    const read = () => {
      const head = header.current?.offsetHeight ?? 0;
      eye.head = head;
      eye.scroll = box.scrollTop;
      setLayout({ m: measure(box.clientWidth, box.clientHeight), head });
      invalidate();
    };
    read();
    const observer = new ResizeObserver(read);
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  // New items land on the first shelf
  useEffect(() => {
    if (landing) scroller.current?.scrollTo({ top: 0 });
  }, [landing]);

  const rows = layout ? rowCount(entries.length, layout.head, layout.m) : 0;
  const empty = ready && entries.length === 0;

  return (
    <div inert={!active} className="absolute inset-0">
      <div
        ref={scroller}
        className="no-scrollbar absolute inset-0 overflow-y-auto overscroll-contain"
        onScroll={(event) => {
          eye.scroll = event.currentTarget.scrollTop;
          invalidate();
        }}
      >
        <header ref={header} className="pt-safe mx-auto max-w-[580px]">
          <div
            className={`flex h-14 items-center justify-between pr-2 pl-4 transition-opacity duration-200 ${active ? "" : "opacity-0"}`}
          >
            <h1 className="text-[19px] font-bold tracking-[-0.01em] [font-stretch:115%]">CamCab</h1>
            <div className="flex items-center gap-1">
              {entries.length > 0 && (
                <p className="font-mono text-[13px] text-muted">
                  {entries.length}
                  <span className="sr-only"> {entries.length === 1 ? "item" : "items"} on the rack</span>
                </p>
              )}
              <IconButton
                icon={theme === "dark" ? Sun : Moon}
                label={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
                onClick={toggleTheme}
              />
            </div>
          </div>
        </header>

        {layout && (
          <ul
            aria-label="Your rack"
            className="mx-auto grid"
            style={{
              width: layout.m.rackPx,
              height: rows * layout.m.rowPx,
              marginBottom: TAIL,
              paddingInline: POST * layout.m.unit,
              gridTemplateColumns: `repeat(${COLUMNS}, minmax(0, 1fr))`,
              gridAutoRows: layout.m.rowPx,
            }}
          >
            {entries.map((entry) => (
              <li key={entry.id}>
                <button
                  type="button"
                  className="flex size-full select-none flex-col justify-end rounded-md p-2 text-left text-[11px] leading-tight -outline-offset-2 [-webkit-touch-callout:none]"
                  aria-label={[entryName(entry), entry.year].filter(Boolean).join(", ")}
                  onPointerDown={() => hold(entry.id)}
                  onPointerUp={() => hold(null)}
                  onPointerCancel={() => hold(null)}
                  onPointerLeave={() => hold(null)}
                  onContextMenu={(event) => event.preventDefault()}
                  onClick={() => open({ name: "item", id: entry.id })}
                >
                  {plain && (
                    <span aria-hidden>
                      {entryName(entry)} <span className="font-mono text-muted">{entry.year}</span>
                    </span>
                  )}
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {empty && (
        <div className="absolute inset-x-0 top-[38%] mx-auto w-[min(300px,84%)] rounded-lg border border-border bg-card/92 p-5 text-center">
          <p className="text-[17px] font-semibold">Your rack is empty</p>
          <p className="mt-1.5 text-[14px] leading-snug text-muted">
            Start with one camera or lens. A single photo is enough.
          </p>
          <Button tone="accent" icon={Plus} className="mt-4 w-full" onClick={() => open({ name: "form", id: null })}>
            Add the first one
          </Button>
        </div>
      )}

      {ready && !empty && (
        <div
          className={`pb-safe pointer-events-none absolute inset-x-0 bottom-0 mx-auto flex max-w-[580px] justify-end px-4 transition-[opacity,transform] duration-200 ${active ? "" : "translate-y-3 opacity-0"}`}
        >
          <Button
            tone="accent"
            icon={Plus}
            className="pointer-events-auto h-[52px] pr-5 pl-4 text-[16px]"
            onClick={() => open({ name: "form", id: null })}
          >
            Add
          </Button>
        </div>
      )}
    </div>
  );
}
