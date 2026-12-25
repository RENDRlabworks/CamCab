"use client";

import { invalidate, useFrame, useThree } from "@react-three/fiber";
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  CanvasTexture,
  InstancedBufferAttribute,
  InstancedBufferGeometry,
  LinearFilter,
  Mesh,
  MeshBasicMaterial,
  PlaneGeometry,
  SRGBColorSpace,
  type BufferGeometry,
  type WebGLRenderer,
} from "three";
import type { Entry } from "@/lib/catalogue";
import { hides } from "@/lib/library";
import { useStore } from "@/lib/store";
import { THEME_COLOR } from "@/lib/theme";
import { surfacesOf } from "./finishes";
import { bodyOf, footprint, lift, middleOf, press, shelfSpot, shelfYaw, standing, unitOf } from "./items";
import {
  BAY,
  COLUMNS,
  measure,
  ORDER,
  PITCH,
  RackCamera,
  RAIL,
  shelfY,
  SIZE_SCALE,
  view,
} from "./layout";
import { follow, prefersReducedMotion, spring, step, type Spring } from "./motion";
import { buildGrain } from "./photo/grain";
import { light, PhotoMaterial } from "./photo/material";
import { heroModel, shelfModel } from "./photo/models";
import { buildStudio, DARK_STUDIO, GEL_STUDIO, LIGHT_STUDIO } from "./photo/studio";
import { drawPlacards, loadPlacardFonts } from "./placard";
import { pool } from "./pool";
import { crownGeometry, storeyGeometry } from "./rack-geometry";
import { RackMaterial } from "./rack-material";

/** Storeys kept in the scene at once: a screenful plus one above and below. */
const STOREYS = 14;
const ROOF = PITCH - RAIL + 0.04;

/** Draws textures now, and again if a phone drops the graphics context in the background. */
function prepared(gl: WebGLRenderer, draw: () => { dispose: () => void }[]) {
  const canvas = gl.domElement;
  let made = draw();
  invalidate();
  const lost = (event: Event) => event.preventDefault();
  const again = () => {
    made = draw();
    invalidate();
  };
  canvas.addEventListener("webglcontextlost", lost);
  canvas.addEventListener("webglcontextrestored", again);
  return () => {
    canvas.removeEventListener("webglcontextlost", lost);
    canvas.removeEventListener("webglcontextrestored", again);
    for (const item of made) item.dispose();
  };
}

/** Camera, light pool and reflections. */
export function Studio() {
  const { gl, size } = useThree();
  const theme = useStore((s) => s.theme);
  const nextPattern = useRef<(() => boolean) | null>(null);

  useLayoutEffect(() => {
    view.metrics = measure(size.width, size.height);
    invalidate();
  }, [size]);

  // Surface patterns and the accent lights are the same in both themes
  useEffect(() => prepared(gl, () => {
    const grain = buildGrain(gl);
    const gel = buildStudio(gl, GEL_STUDIO, 64);
    light.uGrain.value = grain.texture;
    light.uGel.value = gel.texture;
    light.uGelTop.value = gel.top;
    nextPattern.current = grain.next;
    return [grain, gel];
  }), [gl]);

  useEffect(() => prepared(gl, () => {
    const studio = buildStudio(gl, theme === "dark" ? DARK_STUDIO : LIGHT_STUDIO);
    light.uEnv.value = studio.texture;
    light.uEnvTop.value = studio.top;
    light.uGap.value = studio.gap;
    return [studio];
  }), [gl, theme]);

  useFrame(({ camera, gl: renderer, viewport }) => {
    // Text on the placards is sharpest when the page rests on whole pixels
    const ratio = viewport.dpr;
    if (camera instanceof RackCamera) camera.place(view.metrics, Math.round(view.scroll * ratio) / ratio);
    renderer.getDrawingBufferSize(pool.uScreen.value);
    pool.uSpan.value = view.metrics.rackPx * ratio;

    // One pattern a frame, so that the rack is there before the last of them
    if (nextPattern.current?.()) invalidate();
    else nextPattern.current = null;
  }, ORDER.view);

  return (
    <>
      <color attach="background" args={[THEME_COLOR[theme]]} />
    </>
  );
}

function instanced(base: BufferGeometry, count: number) {
  const geometry = new InstancedBufferGeometry();
  geometry.index = base.index;
  for (const [name, attribute] of Object.entries(base.attributes)) geometry.setAttribute(name, attribute);
  geometry.setAttribute("shelf", new InstancedBufferAttribute(new Float32Array(count * 2), 2));
  for (const name of ["wide", "tall", "solid"]) {
    geometry.setAttribute(name, new InstancedBufferAttribute(new Float32Array(count * 4), 4));
  }
  geometry.instanceCount = count;
  return geometry;
}

function firstRow() {
  return Math.max(0, Math.floor((view.scroll - view.head) / view.metrics.rowPx) - 1);
}

export function Shelves() {
  const entries = useStore((s) => s.entries);
  const theme = useStore((s) => s.theme);
  const { storeys, crown, material } = useMemo(
    () => ({
      storeys: instanced(storeyGeometry(), STOREYS),
      crown: instanced(crownGeometry(), 1),
      material: new RackMaterial(),
    }),
    [],
  );
  const drawn = useRef("");

  useLayoutEffect(() => material.setTheme(theme), [material, theme]);
  useLayoutEffect(() => {
    drawn.current = "";
  }, [entries]);
  useEffect(
    () => () => {
      storeys.dispose();
      crown.dispose();
      material.dispose();
    },
    [storeys, crown, material],
  );

  useFrame(() => {
    const first = firstRow();
    const m = view.metrics;
    const key = [first, view.head, m.unit, lift.id, lift.id ? lift.amount : 0, standing.stamp].join();
    if (key === drawn.current) return;
    drawn.current = key;

    const { shelf, wide, tall, solid } = storeys.attributes;
    for (let i = 0; i < STOREYS; i++) {
      const row = first + i;
      // The top storey is cut to the height of its roof
      shelf.setXY(i, shelfY(row, view.head, m), row === 0 ? ROOF : PITCH);
      for (let column = 0; column < COLUMNS; column++) {
        const entry = entries[row * COLUMNS + column];
        const { half, tall: height } = entry ? footprint(entry) : { half: 0, tall: 0 };
        wide.setComponent(i, column, half);
        tall.setComponent(i, column, height);
        const share = entry ? (standing.share.get(entry.id) ?? 0) : 0;
        solid.setComponent(i, column, entry?.id === lift.id ? share * (1 - lift.amount) : share);
      }
    }
    for (const attribute of [shelf, wide, tall, solid]) attribute.needsUpdate = true;
    crown.attributes.shelf.setXY(0, shelfY(0, view.head, m) + ROOF, PITCH);
    crown.attributes.shelf.needsUpdate = true;
  }, ORDER.rack);

  return (
    <>
      <mesh geometry={storeys} material={material} frustumCulled={false} />
      <mesh geometry={crown} material={material} frustumCulled={false} />
    </>
  );
}

interface Strip {
  mesh: Mesh<PlaneGeometry, MeshBasicMaterial>;
  canvas: HTMLCanvasElement;
  key: string;
}

export function Placards() {
  const entries = useStore((s) => s.entries);
  const theme = useStore((s) => s.theme);
  const [ready, setReady] = useState(false);

  const strips = useMemo(
    () =>
      Array.from({ length: STOREYS }, (): Strip => {
        const canvas = document.createElement("canvas");
        const material = new MeshBasicMaterial({ transparent: true, toneMapped: false, depthWrite: false });
        const mesh = new Mesh(new PlaneGeometry(BAY * COLUMNS, RAIL), material);
        mesh.position.z = 0.014;
        mesh.visible = false;
        return { mesh, canvas, key: "" };
      }),
    [],
  );

  useEffect(() => {
    let live = true;
    void loadPlacardFonts().then(() => {
      if (live) setReady(true);
    });
    return () => {
      live = false;
    };
  }, []);
  useEffect(() => {
    invalidate();
  }, [ready, entries, theme]);

  useEffect(
    () => () => {
      for (const { mesh } of strips) {
        mesh.geometry.dispose();
        mesh.material.map?.dispose();
        mesh.material.dispose();
      }
    },
    [strips],
  );

  useFrame(() => {
    if (!ready) return;
    const m = view.metrics;
    const ratio = Math.min(window.devicePixelRatio || 1, 3);
    const first = firstRow();
    for (let i = 0; i < STOREYS; i++) {
      const row = first + i;
      const strip = strips[row % STOREYS];
      const cells = Array.from({ length: COLUMNS }, (_, c) => entries[row * COLUMNS + c]);
      strip.mesh.visible = cells[0] !== undefined;
      if (!strip.mesh.visible) continue;
      strip.mesh.position.y = shelfY(row, view.head, m) - RAIL / 2;
      const key = [theme, ratio, m.unit, ...cells.map((e) => (e ? `${e.make}|${e.model}|${e.year}` : ""))].join("/");
      if (key === strip.key) continue;
      strip.key = key;
      drawPlacards(strip.canvas, cells, theme, m, ratio);
      // A texture cannot change size once uploaded, so each drawing gets a new one
      strip.mesh.material.map?.dispose();
      const map = new CanvasTexture(strip.canvas);
      map.colorSpace = SRGBColorSpace;
      map.generateMipmaps = false;
      map.minFilter = LinearFilter;
      strip.mesh.material.map = map;
      strip.mesh.material.needsUpdate = true;
    }
  }, ORDER.rack);

  return strips.map((strip, i) => <primitive key={i} object={strip.mesh} />);
}

interface Seat {
  x: Spring;
  scale: Spring;
  lean: Spring;
  row: number;
  /** What the mesh is dressed as. Empty until its model has arrived. */
  look: string;
}

/** Rows above and below the screen whose models are fetched ahead of the scroll. */
const AHEAD = 3;

/** Everything standing on the shelves. One mesh and one draw call per item. */
export function Items() {
  const entries = useStore((s) => s.entries);
  const landing = useStore((s) => s.landing);
  const meshes = useRef(new Map<string, Mesh>());
  const seats = useRef(new Map<string, Seat>());
  /** One per model, finish and lettering, shared by entries that look the same. */
  const materials = useRef(new Map<string, PhotoMaterial>());

  useEffect(() => {
    const made = materials.current;
    return () => {
      for (const material of made.values()) material.dispose();
      made.clear();
    };
  }, []);
  useEffect(() => {
    invalidate();
  }, [entries, landing]);

  /** Puts the right model on a mesh, as soon as there is one. */
  const dress = (mesh: Mesh, seat: Seat, entry: Entry) => {
    const { model: item, names } = bodyOf(entry);
    const look = `${item.id}/${entry.finish}/${names}`;
    if (seat.look === look) return;
    const model = shelfModel(item);
    if (!model) return;
    let material = materials.current.get(look);
    if (!material) {
      material = new PhotoMaterial("shelf");
      material.dress(model, surfacesOf(model, entry.finish), (zone) => hides(names, zone));
      materials.current.set(look, material);
    }
    mesh.geometry = model.geometry;
    mesh.material = material;
    seat.look = look;
  };

  useFrame((_, delta) => {
    const dt = step(delta);
    const still = prefersReducedMotion();
    const m = view.metrics;
    const top = (view.scroll - view.head) / m.rowPx;
    const bottom = top + m.height / m.rowPx;
    let moving = false;

    entries.forEach((entry, index) => {
      const mesh = meshes.current.get(entry.id);
      if (!mesh) return;
      const spot = shelfSpot(index);
      const size = SIZE_SCALE[entry.size];
      let seat = seats.current.get(entry.id);
      if (!seat) {
        seat = { x: spring(spot.x), scale: spring(0), lean: spring(0), row: spot.row, look: "" };
        seats.current.set(entry.id, seat);
      }
      if (spot.row > top - AHEAD && spot.row < bottom + AHEAD) dress(mesh, seat, entry);
      const { model } = bodyOf(entry);
      if (press.id === entry.id) heroModel(model);
      if (!seat.look) {
        mesh.visible = false;
        return;
      }
      if (seat.row !== spot.row) {
        // Sliding to another shelf would pass through the rack, so it reappears there
        seat.row = spot.row;
        seat.x = spring(spot.x);
        seat.scale = spring(0);
      }
      if (still) {
        seat.x.value = spot.x;
        seat.scale.value = size;
      }
      if (follow(seat.x, spot.x, 260, dt)) moving = true;
      if (follow(seat.scale, size, 260, dt)) moving = true;
      if (follow(seat.lean, press.id === entry.id ? 1 : 0, 700, dt)) moving = true;

      // Turned around the middle of the item, not of its body, so long lenses stay on the shelf
      const yaw = shelfYaw(entry);
      const scale = Math.max(0.0001, seat.scale.value) * unitOf(model);
      const [x, , z] = middleOf(model);
      mesh.position.set(
        seat.x.value - (Math.cos(yaw) * x + Math.sin(yaw) * z) * scale,
        shelfY(spot.row, view.head, m) + 0.002 + seat.lean.value * 0.03,
        spot.z + seat.lean.value * 0.16 - (Math.cos(yaw) * z - Math.sin(yaw) * x) * scale,
      );
      mesh.scale.setScalar(scale);
      mesh.rotation.y = yaw;
      mesh.visible = lift.id !== entry.id && landing !== entry.id;

      const share = Math.min(1, seat.scale.value / size);
      if (standing.share.get(entry.id) !== share) {
        standing.share.set(entry.id, share);
        standing.stamp++;
      }
    });

    for (const id of seats.current.keys()) {
      if (entries.some((e) => e.id === id)) continue;
      seats.current.delete(id);
      standing.share.delete(id);
      standing.stamp++;
    }
    const used = new Set([...seats.current.values()].map((seat) => seat.look));
    for (const [look, material] of materials.current) {
      if (used.has(look)) continue;
      material.dispose();
      materials.current.delete(look);
    }
    if (moving) invalidate();
  }, ORDER.items);

  return entries.map((entry: Entry) => (
    <mesh
      key={entry.id}
      visible={false}
      ref={(mesh: Mesh | null) => {
        if (mesh) meshes.current.set(entry.id, mesh);
        else meshes.current.delete(entry.id);
      }}
    />
  ));
}
