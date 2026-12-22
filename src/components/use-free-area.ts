"use client";

import { invalidate } from "@react-three/fiber";
import { useLayoutEffect, type RefObject } from "react";
import { area } from "@/scene/stage-state";

/**
 * Tells the scene how much of the screen is free above a panel, so the lifted
 * item floats in the middle of what is left. Reads layout, not the animation.
 */
export function useFreeArea(panel: RefObject<HTMLElement | null>, open: boolean) {
  useLayoutEffect(() => {
    const element = panel.current;
    if (!open || !element) return;
    const read = () => {
      const inset = Number.parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--inset-top")) || 0;
      area.top = inset + 8;
      area.bottom = element.offsetTop;
      invalidate();
    };
    read();
    const observer = new ResizeObserver(read);
    observer.observe(element);
    window.addEventListener("resize", read);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", read);
    };
  }, [panel, open]);
}
