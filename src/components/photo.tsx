"use client";

import { useMemo } from "react";
import { loadPhoto } from "@/lib/storage";
import { useStore } from "@/lib/store";
import type { Entry } from "@/lib/catalogue";

/** Reads a stored photo only when something wants to show it. */
export function usePhoto(entry: Entry | null | undefined, wanted: boolean): string | null {
  const stamp = useStore((s) => s.photoStamp);
  const id = wanted && entry?.hasPhoto ? entry.id : null;
  // The stamp stands for the stored value, which React cannot see change
  // eslint-disable-next-line react-hooks/exhaustive-deps
  return useMemo(() => (id ? loadPhoto(id) : null), [id, stamp]);
}

/** Photos are data URLs of a few dozen kilobytes, so the image optimiser has nothing to add. */
export function Photo({ src, alt, className = "" }: { src: string; alt: string; className?: string }) {
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={src} alt={alt} draggable={false} className={className} />;
}
