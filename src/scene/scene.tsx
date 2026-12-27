"use client";

import { addTail, Canvas, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useRef, useState } from "react";
import { useStore } from "@/lib/store";
import { ORDER, RackCamera } from "./layout";
import { Items, Placards, Shelves, Studio } from "./rack";
import { Stage } from "./stage";
import { TONE_MAPPING } from "./tone";

/** Pixels drawn per pixel of the page. */
const SHARPEST = 3;
const SOFTEST = 1.5;
/** Seconds. Slower than the 30 frames a second that low power mode allows. */
const SLOW_FRAME = 1 / 27;
/** Milliseconds without movement before the picture is made sharp again. */
const SETTLE = 150;

/**
 * Keeps slower phones smooth. There, things are drawn softer while they move, and once more as sharp as the
 * screen allows when they have come to rest. An item seen from close by fills the screen, which is far more
 * work than the rack, so the two are judged apart.
 */
function Pace({ onFirst }: { onFirst: () => void }) {
  const invalidate = useThree((s) => s.invalidate);
  const run = useRef({
    started: false,
    limit: { rack: SHARPEST, near: SHARPEST },
    sight: "rack" as "rack" | "near",
    frames: 0,
    time: 0,
    rested: true,
    soft: false,
    /** Frames still to be drawn sharp, because nothing moves in them. */
    calm: 0,
    timer: 0,
  });

  useEffect(() => {
    const r = run.current;
    const off = addTail(() => {
      r.rested = true;
      if (!r.soft) return;
      window.clearTimeout(r.timer);
      r.timer = window.setTimeout(() => {
        // Changing the sharpness asks for a second frame
        r.calm = 2;
        invalidate();
      }, SETTLE);
    });
    return () => {
      off();
      window.clearTimeout(r.timer);
    };
  }, [invalidate]);

  useFrame(({ viewport, setDpr }, delta) => {
    const r = run.current;
    if (!r.started) {
      r.started = true;
      requestAnimationFrame(onFirst);
    }
    window.clearTimeout(r.timer);
    const sight = useStore.getState().near ? "near" : "rack";
    const near = sight === "near";
    const full = Math.min(Math.max(1, window.devicePixelRatio), SHARPEST);

    // The first frame after a rest says nothing about speed, and a single long one is only a hiccup
    if (r.rested || r.calm > 0 || r.sight !== sight || delta > (near ? 1 : 0.2)) r.frames = r.time = 0;
    else {
      r.frames += 1;
      r.time += delta;
      const each = r.time / r.frames;
      if (r.frames >= 30 || (near && r.frames >= 6 && each > SLOW_FRAME * 2)) {
        const now = Math.min(r.limit[sight], full);
        if (each > SLOW_FRAME) r.limit[sight] = Math.max(SOFTEST, Math.min(now - 0.5, now * Math.sqrt(SLOW_FRAME / each)));
        r.frames = r.time = 0;
      }
    }
    r.rested = false;
    r.sight = sight;

    const wanted = r.calm > 0 ? full : Math.min(full, r.limit.rack, r.limit[sight]);
    if (r.calm > 0) r.calm -= 1;
    r.soft = wanted < full;
    if (viewport.dpr !== wanted) setDpr(wanted);
  }, ORDER.pace);
  return null;
}

/**
 * The rack behind the page. It only draws when something moves, and it never
 * takes input: the page above it owns scrolling, taps and drags.
 */
export default function Scene() {
  const [camera] = useState(() => new RackCamera());
  // An undrawn canvas is black, which would flash in light mode
  const [drawn, setDrawn] = useState(false);

  return (
    <Canvas
      aria-hidden
      className={`!fixed inset-0 !pointer-events-none transition-opacity duration-300 ${drawn ? "" : "opacity-0"}`}
      frameloop="demand"
      camera={camera}
      dpr={[1, SHARPEST]}
      gl={{
        antialias: true,
        alpha: false,
        stencil: false,
        powerPreference: "high-performance",
        toneMapping: TONE_MAPPING,
      }}
    >
      <Studio />
      <Shelves />
      <Items />
      <Placards />
      <Stage />
      <Pace onFirst={() => setDrawn(true)} />
    </Canvas>
  );
}
