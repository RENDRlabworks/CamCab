"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import type { Group, Mesh } from "three";
import { TEMPLATES, type Finish, type Size, type Template } from "@/lib/catalogue";
import { useEntry, useStore } from "@/lib/store";
import { BackdropMaterial } from "./backdrop";
import { lift, shelfSpot, shelfYaw } from "./items";
import { distanceFor, fromScreen, ORDER, shelfY, SIZE_SCALE, toScreen, view, type Metrics } from "./layout";
import { modelGeometry } from "./models";
import { clamp, follow, mix, prefersReducedMotion, smooth, spring, step, type Spring } from "./motion";
import { SlotMaterial } from "./slot-material";
import { area, coast, present, spin, spot } from "./stage-state";

interface Look {
  template: Template;
  finish: Finish;
  size: Size;
}

/** The item off the shelf, from the moment it is tapped until it is back. */
interface Act {
  /** Its place on the rack. A draft has none until it is saved. */
  id: string | null;
  look: Look;
  phase: "up" | "back" | "gone";
  /** 0 on the shelf, 1 under the spotlight. */
  out: Spring;
  /** 0 absent, 1 full size. For items with no shelf to come from or return to. */
  here: Spring;
  dim: Spring;
  size: Spring;
  y: Spring;
  /** Pixels per model unit. */
  zoom: Spring;
  bob: number;
}

/** Radians. Lenses lean toward the viewer so the glass shows. */
const POSE: Record<Template, { yaw: number; pitch: number }> = {
  slr: { yaw: -0.55, pitch: 0.2 },
  rangefinder: { yaw: -0.5, pitch: 0.2 },
  tlr: { yaw: -0.55, pitch: 0.22 },
  "point-and-shoot": { yaw: -0.45, pitch: 0.18 },
  lens: { yaw: -0.5, pitch: 0.72 },
};

/** Seconds after the last touch before the item stops bobbing and drawing stops. */
const REST_AFTER = 14;
/** An item shown small has to shrink instead of moving away, or it would end up behind the rack. */
const FARTHEST = 31;

function useSubject(): (Look & { id: string | null }) | null {
  const current = useStore((s) => s.view);
  const draft = useStore((s) => s.draft);
  const id = current.name === "rack" ? null : current.id;
  const entry = useEntry(id);
  if (current.name === "rack") return null;
  const look = (current.name === "form" && draft) || entry;
  return look ? { id, template: look.template, finish: look.finish, size: look.size } : null;
}

/** Fits an item into the free part of the screen, whichever way it is turned. */
function framing(template: Template, m: Metrics) {
  const box = modelGeometry(template, "hero").boundingBox;
  const across = box ? Math.max(box.max.x - box.min.x, (box.max.z - box.min.z) * 1.1) : 1.4;
  const tall = box ? box.max.y : 1;
  const free = area.bottom - area.top;
  return {
    y: (area.top + area.bottom) / 2,
    zoom: Math.min((Math.min(m.width, 560) * 0.72) / across, (free * 0.66) / tall, 260),
    reach: Math.max(across, tall) / 2,
  };
}

export function Stage() {
  const subject = useSubject();
  const theme = useStore((s) => s.theme);
  const landing = useStore((s) => s.landing);
  const entries = useStore((s) => s.entries);
  const landed = useStore((s) => s.landed);
  const { gl, scene, camera, invalidate } = useThree();

  const group = useRef<Group>(null);
  const model = useRef<Mesh>(null);
  const layer = useRef<Mesh>(null);
  const act = useRef<Act | null>(null);

  const material = useMemo(() => {
    const m = new SlotMaterial("black", true);
    // Drawn after the backdrop, still tested against the rack in front of it
    m.transparent = true;
    return m;
  }, []);
  const backdrop = useMemo(() => new BackdropMaterial(), []);

  useLayoutEffect(() => backdrop.setTheme(theme), [backdrop, theme]);
  useEffect(
    () => () => {
      material.dispose();
      backdrop.dispose();
    },
    [material, backdrop],
  );

  // Builds shaders and close-up models ahead of the first tap
  useEffect(() => {
    let next = 0;
    let timer = 0;
    const warm = () => {
      if (next === 0) void gl.compileAsync(scene, camera).catch(() => undefined);
      if (next < TEMPLATES.length) {
        modelGeometry(TEMPLATES[next++], "hero");
        timer = window.setTimeout(warm, 60);
      }
    };
    timer = window.setTimeout(warm, 400);
    return () => window.clearTimeout(timer);
  }, [gl, scene, camera]);

  const key = subject ? (subject.id ?? "draft") : "";
  useLayoutEffect(() => {
    const now = act.current;
    if (subject) {
      if (now?.phase === "up" && now.id === subject.id) return;
      const returning = now !== null && now.id === subject.id && now.phase === "back";
      const fromShelf = subject.id !== null;
      const still = prefersReducedMotion();
      const frame = framing(subject.template, view.metrics);
      const pose = POSE[subject.template];
      act.current = {
        id: subject.id,
        look: subject,
        phase: "up",
        out: returning ? now.out : spring(fromShelf ? 0 : 1),
        here: spring(fromShelf ? 1 : 0),
        dim: now?.dim ?? spring(0),
        size: spring(SIZE_SCALE[subject.size]),
        y: spring(frame.y),
        zoom: spring(frame.zoom),
        bob: 0,
      };
      present(pose.yaw, pose.pitch, still ? 0 : fromShelf ? 0.9 : 1.4);
      material.setFinish(subject.finish);
      lift.id = subject.id;
    } else if (now) {
      if (landing) now.id = landing;
      now.phase = now.id !== null && entries.some((e) => e.id === now.id) ? "back" : "gone";
      if (landing) lift.id = landing;
      spin.held = false;
    } else if (landing) {
      // Saved before the scene had loaded, so there is nothing to fly in
      landed();
    }
    invalidate();
    // The look of the subject is tracked below. Here only its identity matters.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, landing]);

  useLayoutEffect(() => {
    const now = act.current;
    if (!now || !subject) return;
    if (now.look.template !== subject.template) {
      const pose = POSE[subject.template];
      present(pose.yaw, pose.pitch, prefersReducedMotion() ? 0 : 1.1);
      now.here.value = Math.min(now.here.value, 0.82);
    }
    now.look = subject;
    spin.idle = 0;
    invalidate();
  }, [subject, invalidate]);

  useFrame(({ viewport, clock }, delta) => {
    const now = act.current;
    if (!group.current || !model.current || !layer.current) return;
    group.current.visible = now !== null;
    layer.current.visible = now !== null;
    if (!now) return;

    const dt = step(delta);
    const m = view.metrics;
    const still = prefersReducedMotion();
    const { look, phase } = now;
    const frame = framing(look.template, m);
    let moving = false;
    const go = (s: Spring, target: number, stiffness: number, rest?: number) => {
      if (still) {
        s.value = target;
        s.velocity = 0;
      } else if (follow(s, target, stiffness, dt, rest)) moving = true;
    };
    go(now.out, phase === "back" ? 0 : 1, phase === "back" ? 130 : 105);
    go(now.here, phase === "gone" ? 0 : 1, 240);
    go(now.dim, phase === "up" ? 1 : 0, phase === "up" ? 110 : 160, 0.002);
    go(now.size, SIZE_SCALE[look.size], 240);
    go(now.y, frame.y, 170, 0.1);
    go(now.zoom, frame.zoom, 170, 0.1);
    if (material.approachFinish(look.finish, 1 - Math.exp(-dt * 13))) moving = true;

    const index = now.id === null ? -1 : entries.findIndex((e) => e.id === now.id);
    const home = phase === "back" ? now.out.value === 0 : phase === "gone" && now.here.value === 0;
    if (home && landing) {
      // Stays in place until React has handed the shelf its new item
      landed();
    } else if (home) {
      group.current.visible = false;
      lift.id = null;
      lift.amount = 0;
      if (now.dim.value === 0) {
        act.current = null;
        layer.current.visible = false;
        invalidate();
        return;
      }
    }

    // Spin and float
    if (coast(dt)) moving = true;
    spin.idle += dt;
    const floating = phase === "up" && !still && spin.idle < REST_AFTER;
    now.bob = mix(now.bob, floating ? 1 : 0, 1 - Math.exp(-dt * (floating ? 1.6 : 2.4)));
    if (now.bob > 0.004) moving = true;
    const drift = Math.sin(clock.elapsedTime * 1.35) * now.bob * 5;

    // Path: clear of the shelf first, then up to the middle of the screen
    const out = now.out.value;
    const flight = Math.pow(clamp((out - 0.05) / 0.95, 0, 1), 1.25);
    const box = modelGeometry(look.template, "hero").boundingBox;
    const middle = (box?.max.y ?? 1) / 2;
    const size = now.size.value;
    const zoom = now.zoom.value * (size / SIZE_SCALE.medium);
    const ideal = distanceFor(zoom, m) * size;
    const near = Math.min(ideal, FARTHEST);
    let x = m.width / 2;
    let y = now.y.value;
    let distance = near;
    let yaw = spin.yaw;
    if (index >= 0) {
      const seat = shelfSpot(index);
      const clear = smooth(0, 0.3, out);
      const from = toScreen(
        seat.x,
        shelfY(seat.row, view.head, m) + middle * size + clear * 0.14,
        seat.z + clear * 1.5,
        view.scroll,
        m,
      );
      x = mix(from.x, x, flight);
      y = mix(from.y, y, flight) - Math.sin(Math.PI * flight) * 26;
      // Even growth on screen, instead of rushing at the viewer
      distance = 1 / mix(1 / from.distance, 1 / near, flight);
      const rest = shelfYaw({ id: now.id ?? "", template: look.template });
      const turns = Math.round((spin.yaw - rest) / (Math.PI * 2));
      yaw = mix(rest + turns * Math.PI * 2, spin.yaw, flight);
    }
    const entrance = (1 - now.here.value) * (phase === "gone" ? 0 : 60);
    const at = fromScreen(x, y + drift * flight + entrance, distance, view.scroll, m);
    group.current.position.set(at.x, at.y, at.z);
    group.current.scale.setScalar(Math.max(0.0001, size * now.here.value * mix(1, near / ideal, flight)));
    group.current.rotation.set(spin.pitch * flight, yaw, 0);
    model.current.geometry = modelGeometry(look.template, "hero");
    model.current.position.y = -middle;

    const glow = smooth(0.12, 0.95, out) * now.dim.value * now.here.value;
    material.grounded = 1 - smooth(0, 0.3, out);
    material.glow = glow * (theme === "light" ? 0.3 : 1);
    if (lift.id !== null) lift.amount = smooth(0, 0.3, out);

    const ratio = viewport.dpr;
    const u = backdrop.uniforms;
    spot.x = x;
    spot.y = y;
    spot.reach = Math.max(40, frame.reach * now.zoom.value);
    u.uAt.value.set(x * ratio, (m.height - y) * ratio);
    u.uReach.value = spot.reach * ratio;
    u.uDim.value = now.dim.value * (theme === "light" ? 0.93 : 0.92);
    u.uGlow.value = glow;

    if (moving) invalidate();
  }, ORDER.stage);

  return (
    <>
      <mesh ref={layer} material={backdrop} renderOrder={10} frustumCulled={false} visible={false}>
        <planeGeometry args={[2, 2]} />
      </mesh>
      <group ref={group} visible={false}>
        <mesh ref={model} material={material} renderOrder={11} geometry={modelGeometry("slr", "rack")} />
      </group>
    </>
  );
}
