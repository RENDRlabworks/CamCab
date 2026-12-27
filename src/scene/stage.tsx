"use client";

import { useFrame, useThree } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef } from "react";
import { Mesh, NoBlending, Raycaster, Vector3, type Group } from "three";
import type { Finish, Size, Template } from "@/lib/catalogue";
import { hides, type LibraryModel } from "@/lib/library";
import { useEntry, useStore } from "@/lib/store";
import { BackdropMaterial } from "./backdrop";
import { approach, farther, glass, isNear, looked, pin, place, readout, startWhole } from "./closer";
import { surfacesOf } from "./finishes";
import { bodyOf, extent, lift, middleOf, shelfSpot, shelfYaw, unitOf, type Named } from "./items";
import { distanceFor, fromScreen, ORDER, shelfY, SIZE_SCALE, toScreen, view, type Metrics } from "./layout";
import { clamp, follow, mix, prefersReducedMotion, smooth, spring, step, type Spring } from "./motion";
import type { CameraModel } from "./photo/load";
import { InsideMaterial, PhotoMaterial } from "./photo/material";
import { heroModel, shelfModel } from "./photo/models";
import { area, coast, present, spin, spot } from "./stage-state";

interface Look extends Named {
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
  /** The spot on the item that a turn goes around when it is seen from close by, in millimetres. */
  hinge: Vector3 | null;
  turns: number;
  /** The model on stage right now, and what it is dressed as. */
  shown: { item: LibraryModel; model: CameraModel; as: string } | null;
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
  if (!look) return null;
  const { make, model, year, template, finish, size } = look;
  return { id, make, model, year, template, finish, size };
}

/** Fits an item into the free part of the screen, whichever way it is turned. */
function framing(item: LibraryModel, m: Metrics) {
  const [wide, tall, deep] = extent(item);
  const across = Math.max(wide, deep * 1.1);
  const unit = unitOf(item);
  const free = area.bottom - area.top;
  // Pixels per millimetre, so a lens may come closer than a camera but not without limit
  const close = Math.min((Math.min(m.width, 560) * 0.74) / across, (free * 0.66) / tall, 4.2);
  return {
    y: (area.top + area.bottom) / 2,
    zoom: close / unit,
    reach: (Math.max(across, tall) * unit) / 2,
  };
}

const ray = new Raycaster();
/** The model from the shelf has the same shape with a tenth of the triangles, which is quick to search. */
const probe = new Mesh();
const seen = new Vector3();

/** The spot on a model that is seen at a point of the screen, in millimetres. Beside the model, one level with its middle. */
function spotAt(point: { x: number; y: number }, shown: Mesh, rough: CameraModel | null, m: Metrics): Vector3 {
  const eye = fromScreen(point.x, point.y, 0, view.scroll, m);
  const far = fromScreen(point.x, point.y, 10, view.scroll, m);
  ray.ray.origin.set(eye.x, eye.y, eye.z);
  ray.ray.direction.set(far.x, far.y, far.z).sub(ray.ray.origin).normalize();
  probe.geometry = rough?.geometry ?? shown.geometry;
  probe.matrixWorld.copy(shown.matrixWorld);
  const hit = ray.intersectObject(probe, false)[0];
  if (hit) return shown.worldToLocal(hit.point.clone());
  seen.copy(probe.geometry.boundingSphere!.center).applyMatrix4(shown.matrixWorld);
  return shown.worldToLocal(ray.ray.closestPointToPoint(seen, new Vector3()));
}

/** Where a spot of the model is on the screen at normal size, standing as in the last picture or as placed for the next. */
function onScreen(spot: Vector3, shown: Mesh, m: Metrics) {
  seen.copy(spot).applyMatrix4(shown.matrixWorld);
  return toScreen(seen.x, seen.y, seen.z, view.scroll, m);
}

export function Stage() {
  const subject = useSubject();
  const inspecting = useStore((s) => s.view.name === "item");
  const theme = useStore((s) => s.theme);
  const landing = useStore((s) => s.landing);
  const entries = useStore((s) => s.entries);
  const landed = useStore((s) => s.landed);
  const { gl, scene, camera, invalidate } = useThree();

  const group = useRef<Group>(null);
  const model = useRef<Mesh>(null);
  const inner = useRef<Mesh>(null);
  const layer = useRef<Mesh>(null);
  const act = useRef<Act | null>(null);

  const material = useMemo(() => {
    const m = new PhotoMaterial("hero");
    // Drawn after the backdrop, still tested against the rack in front of it. Nothing shines through it,
    // and knowing that lets a phone skip the parts that are hidden behind others
    m.transparent = true;
    m.blending = NoBlending;
    return m;
  }, []);
  const inside = useMemo(() => {
    const m = new InsideMaterial();
    m.transparent = true;
    m.blending = NoBlending;
    return m;
  }, []);
  const backdrop = useMemo(() => new BackdropMaterial(), []);

  useLayoutEffect(() => backdrop.setTheme(theme), [backdrop, theme]);
  useEffect(
    () => () => {
      material.dispose();
      inside.dispose();
      backdrop.dispose();
    },
    [material, inside, backdrop],
  );

  // Builds the shaders ahead of the first tap
  useEffect(() => {
    const timer = window.setTimeout(() => void gl.compileAsync(scene, camera).catch(() => undefined), 400);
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
      const frame = framing(bodyOf(subject).model, view.metrics);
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
        hinge: null,
        turns: spin.turns,
        shown: returning ? now.shown : null,
      };
      present(pose.yaw, pose.pitch, still ? 0 : fromShelf ? 0.9 : 1.4);
      if (!returning) startWhole();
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
    }
    now.look = subject;
    spin.idle = 0;
    invalidate();
  }, [subject, invalidate]);

  useFrame(({ viewport, clock }, delta) => {
    const now = act.current;
    if (!group.current || !model.current || !inner.current || !layer.current) return;
    group.current.visible = now?.shown != null;
    layer.current.visible = now !== null;
    if (!now) return;

    const dt = step(delta);
    const m = view.metrics;
    const still = prefersReducedMotion();
    const { look, phase } = now;
    const { model: item, names } = bodyOf(look);
    let moving = false;

    if (!inspecting || phase !== "up") farther();
    const looking = isNear();
    if (looking !== useStore.getState().near) useStore.setState({ near: looking });

    // The full model as soon as it is here, the one from the shelf until then
    const best = heroModel(item) ?? shelfModel(item);
    const as = `${item.id}/${names}`;
    if (best && (now.shown?.model !== best || now.shown.as !== as)) {
      if (now.shown && now.shown.item !== item && !still) now.here.value = Math.min(now.here.value, 0.82);
      now.shown = { item, model: best, as };
      material.dress(best, surfacesOf(best, look.finish), (zone) => hides(names, zone));
      inside.dress(best);
      model.current.geometry = inner.current.geometry = best.geometry;
      group.current.visible = true;
    }
    const { shown } = now;
    const standIn = shown?.item ?? item;
    const frame = framing(standIn, m);
    if (now.turns !== spin.turns) {
      // A turn seen from close by goes around what is in view, or it would swing out of sight. The spot is
      // picked in the last picture, before the turn moves anything
      now.turns = spin.turns;
      now.hinge = looking ? spotAt(looked(), model.current, shelfModel(standIn), m) : null;
      pin(null);
      pin(now.hinge && onScreen(now.hinge, model.current, m));
    }
    const go = (s: Spring, target: number, stiffness: number, rest?: number) => {
      if (still) {
        s.value = target;
        s.velocity = 0;
      } else if (follow(s, target, stiffness, dt, rest)) moving = true;
    };
    go(now.out, phase === "back" ? 0 : 1, phase === "back" ? 130 : 105);
    go(now.here, phase === "gone" || !shown ? 0 : 1, 240);
    go(now.dim, phase === "up" ? 1 : 0, phase === "up" ? 110 : 160, 0.002);
    go(now.size, SIZE_SCALE[look.size], 240);
    go(now.y, frame.y, 170, 0.1);
    go(now.zoom, frame.zoom, 170, 0.1);
    if (shown && material.approach(surfacesOf(shown.model, look.finish), still ? 1 : 1 - Math.exp(-dt * 13))) moving = true;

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
    const floating = phase === "up" && !still && !looking && spin.idle < REST_AFTER;
    now.bob = mix(now.bob, floating ? 1 : 0, 1 - Math.exp(-dt * (floating ? 1.6 : 2.4)));
    if (now.bob > 0.004) moving = true;
    const drift = Math.sin(clock.elapsedTime * 1.35) * now.bob * 5;

    // Path: clear of the shelf first, then up to the middle of the screen
    const out = now.out.value;
    const flight = Math.pow(clamp((out - 0.05) / 0.95, 0, 1), 1.25);
    const unit = unitOf(standIn);
    const middle = middleOf(standIn);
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
        shelfY(seat.row, view.head, m) + middle[1] * unit * size + clear * 0.14,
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
    y += drift * flight + entrance;
    const at = fromScreen(x, y, distance, view.scroll, m);
    group.current.position.set(at.x, at.y, at.z);
    group.current.scale.setScalar(Math.max(0.0001, size * now.here.value * mix(1, near / ideal, flight)));
    const pitch = spin.pitch * flight;
    group.current.rotation.set(pitch, yaw, 0);
    model.current.scale.setScalar(unit);
    model.current.position.set(-middle[0] * unit, -middle[1] * unit, -middle[2] * unit);

    const scale = zoom * unit;
    const [wide, tall, deep] = extent(standIn).map((mm) => (mm * scale) / 2);
    const [c, s] = [Math.abs(Math.cos(yaw)), Math.abs(Math.sin(yaw))];
    const half = { x: c * wide + s * deep, y: Math.cos(pitch) * tall + Math.abs(Math.sin(pitch)) * (s * wide + c * deep) };
    place({ x, y }, half, { x: m.width / 2, y: (area.top + m.height) / 2 }, scale);
    group.current.updateMatrixWorld();
    pin(now.hinge && onScreen(now.hinge, model.current, m));
    if (approach(dt, still)) moving = true;
    const { zoom: closer, shift } = glass();
    for (const { uniforms } of [material, inside])
      uniforms.uCloser.value.set(closer, closer - 1 + (2 * shift.x) / m.width, 1 - closer - (2 * shift.y) / m.height);
    readout.write?.(closer);

    const glow = smooth(0.12, 0.95, out) * now.dim.value * now.here.value;
    material.grounded = 1 - smooth(0, 0.3, out);
    material.glow = glow * (theme === "light" ? 0.14 : 0.4);
    // Only the light studio is dark where the viewer stands. Rings and barrels need that shade to look round
    const facing = Math.max(Math.abs(Math.sin(pitch)), Math.cos(pitch) * Math.max(Math.abs(Math.sin(yaw)), Math.abs(Math.cos(yaw))));
    material.card = theme === "light" && look.template !== "lens" ? flight * smooth(0.885, 0.97, facing) : 0;
    if (lift.id !== null) lift.amount = smooth(0, 0.3, out);

    const ratio = viewport.dpr;
    const u = backdrop.uniforms;
    const reach = Math.max(40, frame.reach * now.zoom.value);
    spot.x = closer * x + shift.x;
    spot.y = closer * y + shift.y;
    spot.reach = reach * closer;
    u.uAt.value.set(spot.x * ratio, (m.height - spot.y) * ratio);
    u.uReach.value = reach * Math.sqrt(closer) * ratio;
    u.uDim.value = now.dim.value * (theme === "light" ? 0.93 : 0.92);
    u.uGlow.value = glow * (1 - 0.45 * smooth(1, 2.2, closer));

    if (moving) invalidate();
  }, ORDER.stage);

  return (
    <>
      <mesh ref={layer} material={backdrop} renderOrder={10} frustumCulled={false} visible={false}>
        <planeGeometry args={[2, 2]} />
      </mesh>
      <group ref={group} visible={false}>
        <mesh ref={model} material={material} renderOrder={11}>
          <mesh ref={inner} material={inside} renderOrder={12} />
        </mesh>
      </group>
    </>
  );
}
