"use client";

import { Canvas, useFrame } from "@react-three/fiber";
import { useRef, useState } from "react";
import { RackCamera } from "./layout";
import { Items, Placards, Shelves, Studio } from "./rack";
import { Stage } from "./stage";
import { TONE_MAPPING } from "./tone";

const SHARPEST = 3;
const SOFTEST = 1.5;
/** Seconds. Slower than the 30 frames a second that low power mode allows. */
const SLOW_FRAME = 1 / 27;

/** Reports the first frame, and any run of frames too slow to look smooth. */
function Pace({ onFirst, onSlow }: { onFirst: () => void; onSlow: () => void }) {
  const run = useRef({ frames: 0, time: 0, started: false });
  useFrame((_, delta) => {
    const r = run.current;
    if (!r.started) {
      r.started = true;
      requestAnimationFrame(onFirst);
    }
    // The first frame after a rest says nothing about speed
    if (delta > 0.2) {
      r.frames = 0;
      r.time = 0;
      return;
    }
    r.frames += 1;
    r.time += delta;
    if (r.frames < 30) return;
    if (r.time / r.frames > SLOW_FRAME) onSlow();
    r.frames = 0;
    r.time = 0;
  });
  return null;
}

/**
 * The rack behind the page. It only draws when something moves, and it never
 * takes input: the page above it owns scrolling, taps and drags.
 */
export default function Scene() {
  const [sharpness, setSharpness] = useState(SHARPEST);
  const [camera] = useState(() => new RackCamera());
  // An undrawn canvas is black, which would flash in light mode
  const [drawn, setDrawn] = useState(false);

  return (
    <Canvas
      aria-hidden
      className={`!fixed inset-0 !pointer-events-none transition-opacity duration-300 ${drawn ? "" : "opacity-0"}`}
      frameloop="demand"
      camera={camera}
      dpr={[1, sharpness]}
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
      <Pace
        onFirst={() => setDrawn(true)}
        onSlow={() => setSharpness((s) => Math.max(SOFTEST, Math.min(s, window.devicePixelRatio) - 0.5))}
      />
    </Canvas>
  );
}
