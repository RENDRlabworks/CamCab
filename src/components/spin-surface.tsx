"use client";

import { invalidate } from "@react-three/fiber";
import { useEffect, useRef, type PointerEvent } from "react";
import { useStore } from "@/lib/store";
import { farther, grab, isNear, jump, nudge, release, stretch, zoomNow } from "@/scene/closer";
import { clamp } from "@/scene/motion";
import { hold, push, spin, spot, turn } from "@/scene/stage-state";

/** Radians per pixel. A swipe across the screen is a little over half a turn. */
const RATE = 0.0092;
const TILT = 0.0068;
const TOP_SPEED = 14;
/** Milliseconds and pixels between the two taps of a double tap. */
const SOON = 320;
const THERE = 40;
/** What the finger left over from a pinch may slip before it turns the item. */
const SLIP = 12;

interface Point {
  x: number;
  y: number;
}

interface Drag extends Point {
  id: number;
  time: number;
  travel: number;
  started: number;
  /** Pixels still to go before the item turns. */
  slip: number;
}

const stop = () => {
  spin.yawSpeed = 0;
  spin.pitchSpeed = 0;
  spin.idle = 0;
};

/** Slower from close by, where a small turn shows a lot. */
const ease = () => 1 / Math.sqrt(zoomNow());

/**
 * Catches fingers on the lifted item. One turns it, two bring it closer or move it, a double tap goes
 * close and back. A tap beside it puts it back.
 */
export function SpinSurface() {
  const name = useStore((s) => s.view.name);
  const back = useStore((s) => s.back);
  const surface = useRef<HTMLDivElement>(null);
  const fingers = useRef(new Map<number, Point>());
  const drag = useRef<Drag | null>(null);
  /** How far apart two fingers were when the second came down. */
  const spread = useRef(0);
  const lastTap = useRef<(Point & { time: number }) | null>(null);
  /** This touch has put the item back already. */
  const spent = useRef(false);
  const active = name === "item" || name === "record" || name === "form";

  useEffect(() => {
    if (!active) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        if (isNear()) farther();
        else back();
        invalidate();
        return;
      }
      if (name !== "item" || event.ctrlKey || event.metaKey) return;
      const by = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key];
      const step = { "+": 1.4, "=": 1.4, "-": 1 / 1.4, "0": 0 }[event.key];
      if (!by && step === undefined) return;
      event.preventDefault();
      if (by) push(by[0] * 2.4 * ease(), by[1] * 1.6 * ease());
      else if (step) nudge(step);
      else farther();
      invalidate();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [active, name, back]);

  // A wheel, or two fingers on a trackpad. The page itself must not zoom, which React's own handlers cannot prevent
  useEffect(() => {
    const element = surface.current;
    if (!element || name !== "item") return;
    const keep = (event: Event) => event.preventDefault();
    const onWheel = (event: WheelEvent) => {
      event.preventDefault();
      const lines = event.deltaMode === 1 ? 16 : 1;
      const by = Math.exp(-event.deltaY * lines * (event.ctrlKey ? 0.01 : 0.002));
      nudge(clamp(by, 1 / 1.5, 1.5), { x: event.clientX, y: event.clientY });
      invalidate();
    };
    element.addEventListener("wheel", onWheel, { passive: false });
    element.addEventListener("touchmove", keep, { passive: false });
    // Only Safari has this one
    element.addEventListener("gesturestart", keep, { passive: false });
    return () => {
      element.removeEventListener("wheel", onWheel);
      element.removeEventListener("touchmove", keep);
      element.removeEventListener("gesturestart", keep);
    };
  }, [name]);

  const between = () => {
    const [a, b] = [...fingers.current.values()];
    return { at: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 }, apart: Math.max(24, Math.hypot(a.x - b.x, a.y - b.y)) };
  };

  const startDrag = (id: number, at: Point, time: number, slip = 0) => {
    drag.current = { id, ...at, time, travel: 0, started: time, slip };
    stop();
    if (slip === 0) hold();
    else spin.held = false;
  };

  const down = (event: PointerEvent<HTMLDivElement>) => {
    // The first finger of a new touch. Any that got lost on the way must not count
    if (event.isPrimary && fingers.current.size > 0) {
      fingers.current.clear();
      release();
    }
    spent.current = false;
    const count = fingers.current.size;
    if (count > 1 || (count === 1 && name !== "item")) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    const at = { x: event.clientX, y: event.clientY };
    fingers.current.set(event.pointerId, at);
    if (count === 0) startDrag(event.pointerId, at, event.timeStamp);
    else {
      drag.current = null;
      lastTap.current = null;
      spin.held = false;
      stop();
      const { at: middle, apart } = between();
      spread.current = apart;
      grab(middle);
    }
    invalidate();
  };

  const move = (event: PointerEvent<HTMLDivElement>) => {
    const finger = fingers.current.get(event.pointerId);
    if (!finger) return;
    finger.x = event.clientX;
    finger.y = event.clientY;
    invalidate();
    if (fingers.current.size > 1) {
      const { at, apart } = between();
      stretch(at, apart / spread.current);
      return;
    }
    const d = drag.current;
    if (!d || d.id !== event.pointerId) return;
    const dx = event.clientX - d.x;
    const dy = event.clientY - d.y;
    const dt = Math.max(1, event.timeStamp - d.time) / 1000;
    d.x = event.clientX;
    d.y = event.clientY;
    d.time = event.timeStamp;
    d.travel += Math.abs(dx) + Math.abs(dy);
    if (d.slip > 0) {
      d.slip -= Math.hypot(dx, dy);
      if (d.slip <= 0) hold();
      return;
    }
    const slow = ease();
    const yaw = dx * RATE * slow;
    const pitch = dy * TILT * slow;
    turn(yaw, pitch);
    // Recent movement counts most, so a flick keeps the speed the finger left with
    const keep = Math.exp(-dt / 0.045);
    const cap = (v: number) => clamp(v, -TOP_SPEED * slow, TOP_SPEED * slow);
    spin.yawSpeed = cap(spin.yawSpeed * keep + (yaw / dt) * (1 - keep));
    spin.pitchSpeed = cap(spin.pitchSpeed * keep + (pitch / dt) * (1 - keep));
  };

  const up = (event: PointerEvent<HTMLDivElement>) => {
    if (!fingers.current.delete(event.pointerId)) return;
    invalidate();
    const [left] = fingers.current;
    if (left) {
      // One finger of a pinch is still down
      release();
      startDrag(left[0], left[1], event.timeStamp, SLIP);
      return;
    }
    const d = drag.current;
    if (!d || d.id !== event.pointerId) return;
    drag.current = null;
    spin.held = false;
    // A finger that stopped before letting go means stop
    if (event.timeStamp - d.time > 90) stop();

    const tapped = event.type === "pointerup" && d.slip === 0 && d.travel < 8 && event.timeStamp - d.started < 350;
    if (!tapped || name === "form") return;
    const before = lastTap.current;
    const twice = before !== null && d.started - before.time < SOON && Math.hypot(d.x - before.x, d.y - before.y) < THERE;
    lastTap.current = twice ? null : { x: d.x, y: d.y, time: event.timeStamp };
    if (Math.hypot(d.x - spot.x, d.y - spot.y) > spot.reach * 1.15) {
      if (isNear()) farther();
      else if (!twice) {
        spent.current = true;
        back();
      }
    } else if (twice && name === "item") jump(d);
  };

  return (
    <div
      ref={surface}
      aria-hidden
      className={`absolute inset-0 cursor-grab touch-none select-none active:cursor-grabbing ${active ? "" : "pointer-events-none"}`}
      onPointerDown={down}
      onPointerMove={move}
      onPointerUp={up}
      onPointerCancel={up}
      onLostPointerCapture={up}
      onTouchEnd={(event) => {
        // The browser makes a click of the same tap, and by then it can land on the rack and lift what is there
        if (spent.current) event.preventDefault();
      }}
    />
  );
}
