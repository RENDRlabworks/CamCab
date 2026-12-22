"use client";

import { invalidate } from "@react-three/fiber";
import { useEffect, useRef, type PointerEvent } from "react";
import { useStore } from "@/lib/store";
import { spin, spot, turn } from "@/scene/stage-state";

/** Radians per pixel. A swipe across the screen is a little over half a turn. */
const RATE = 0.0092;
const TILT = 0.0068;
const TOP_SPEED = 14;

interface Drag {
  id: number;
  x: number;
  y: number;
  time: number;
  travel: number;
  started: number;
}

/** Catches drags on the lifted item. A tap beside it puts it back. */
export function SpinSurface() {
  const name = useStore((s) => s.view.name);
  const back = useStore((s) => s.back);
  const drag = useRef<Drag | null>(null);
  const active = name === "item" || name === "record" || name === "form";

  useEffect(() => {
    if (!active) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        back();
        return;
      }
      if (name !== "item") return;
      const by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
      if (!by) return;
      event.preventDefault();
      spin.yawSpeed += by[0] * 2.4;
      spin.pitchSpeed += by[1] * 1.6;
      spin.idle = 0;
      invalidate();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [active, name, back]);

  const down = (event: PointerEvent<HTMLDivElement>) => {
    if (drag.current) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drag.current = {
      id: event.pointerId,
      x: event.clientX,
      y: event.clientY,
      time: event.timeStamp,
      travel: 0,
      started: event.timeStamp,
    };
    spin.held = true;
    spin.yawSpeed = 0;
    spin.pitchSpeed = 0;
    spin.idle = 0;
    invalidate();
  };

  const move = (event: PointerEvent<HTMLDivElement>) => {
    const d = drag.current;
    if (!d || d.id !== event.pointerId) return;
    const dx = event.clientX - d.x;
    const dy = event.clientY - d.y;
    const dt = Math.max(1, event.timeStamp - d.time) / 1000;
    turn(dx * RATE, dy * TILT);
    // Recent movement counts most, so a flick keeps the speed the finger left with
    const keep = Math.exp(-dt / 0.045);
    const cap = (v: number) => Math.max(-TOP_SPEED, Math.min(TOP_SPEED, v));
    spin.yawSpeed = cap(spin.yawSpeed * keep + ((dx * RATE) / dt) * (1 - keep));
    spin.pitchSpeed = cap(spin.pitchSpeed * keep + ((dy * TILT) / dt) * (1 - keep));
    d.x = event.clientX;
    d.y = event.clientY;
    d.time = event.timeStamp;
    d.travel += Math.abs(dx) + Math.abs(dy);
    invalidate();
  };

  const up = (event: PointerEvent<HTMLDivElement>) => {
    const d = drag.current;
    if (!d || d.id !== event.pointerId) return;
    drag.current = null;
    spin.held = false;
    // A finger that stopped before letting go means stop
    if (event.timeStamp - d.time > 90) {
      spin.yawSpeed = 0;
      spin.pitchSpeed = 0;
    }
    invalidate();
    const tapped = event.type === "pointerup" && d.travel < 8 && event.timeStamp - d.started < 350;
    const beside = Math.hypot(d.x - spot.x, d.y - spot.y) > spot.reach * 1.15;
    if (tapped && beside && name !== "form") back();
  };

  return (
    <div
      aria-hidden
      className={`absolute inset-0 cursor-grab touch-none select-none active:cursor-grabbing ${active ? "" : "pointer-events-none"}`}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
    />
  );
}
