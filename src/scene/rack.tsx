"use client";

import { useFrame, useThree } from "@react-three/fiber";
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
} from "three";
import { FINISHES, type Entry, type Finish } from "@/lib/catalogue";
import { useStore } from "@/lib/store";
import { THEME_COLOR } from "@/lib/theme";
import { footprint, lift, press, shelfSpot, shelfYaw } from "./items";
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
import { modelGeometry } from "./models";
import { follow, prefersReducedMotion, spring, step, type Spring } from "./motion";
import { drawPlacards, loadPlacardFonts } from "./placard";
import { pool } from "./pool";
import { crownGeometry, storeyGeometry } from "./rack-geometry";
import { RackMaterial } from "./rack-material";
import { SlotMaterial } from "./slot-material";
import { buildEnvironment, KEY } from "./studio";

/** Storeys kept in the scene at once: a screenful plus one above and below. */
const STOREYS = 14;
const ROOF = PITCH - RAIL + 0.04;

/** Camera, light pool and reflections. */
export function Studio() {
  const { gl, scene, size, invalidate } = useThree();
  const theme = useStore((s) => s.theme);

  useLayoutEffect(() => {
    view.metrics = measure(size.width, size.height);
    invalidate();
  }, [size, invalidate]);

  useEffect(() => {
    const canvas = gl.domElement;
    const light = () => {
      scene.environment?.dispose();
      scene.environment = buildEnvironment(gl, theme);
      invalidate();
    };
    light();
    // A phone can drop the graphics context in the background
    const lost = (event: Event) => event.preventDefault();
    canvas.addEventListener("webglcontextlost", lost);
    canvas.addEventListener("webglcontextrestored", light);
    return () => {
      canvas.removeEventListener("webglcontextlost", lost);
      canvas.removeEventListener("webglcontextrestored", light);
    };
  }, [gl, scene, theme, invalidate]);

  useFrame(({ camera, gl: renderer, viewport }) => {
    // Text on the placards is sharpest when the page rests on whole pixels
    const ratio = viewport.dpr;
    if (camera instanceof RackCamera) camera.place(view.metrics, Math.round(view.scroll * ratio) / ratio);
    renderer.getDrawingBufferSize(pool.uScreen.value);
    pool.uSpan.value = view.metrics.rackPx * ratio;
  }, ORDER.view);

  return (
    <>
      <color attach="background" args={[THEME_COLOR[theme]]} />
      <directionalLight color="#ffffff" intensity={KEY[theme].power} position={KEY[theme].from} />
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
    const key = [first, view.head, m.unit, lift.id, lift.id ? lift.amount : 0].join();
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
        solid.setComponent(i, column, !entry ? 0 : entry.id === lift.id ? 1 - lift.amount : 1);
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
  const invalidate = useThree((s) => s.invalidate);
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
  }, [ready, entries, theme, invalidate]);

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
}

/** Everything standing on the shelves. One mesh and one draw call per item. */
export function Items() {
  const entries = useStore((s) => s.entries);
  const landing = useStore((s) => s.landing);
  const invalidate = useThree((s) => s.invalidate);
  const meshes = useRef(new Map<string, Mesh>());
  const seats = useRef(new Map<string, Seat>());

  const materials = useMemo(
    () => Object.fromEntries(FINISHES.map((f) => [f, new SlotMaterial(f)])) as Record<Finish, SlotMaterial>,
    [],
  );
  useEffect(
    () => () => {
      for (const material of Object.values(materials)) material.dispose();
    },
    [materials],
  );
  useEffect(() => {
    invalidate();
  }, [entries, landing, invalidate]);

  useFrame((_, delta) => {
    const dt = step(delta);
    const still = prefersReducedMotion();
    const m = view.metrics;
    const opening = seats.current.size === 0;
    let moving = false;

    entries.forEach((entry, index) => {
      const mesh = meshes.current.get(entry.id);
      if (!mesh) return;
      const spot = shelfSpot(index);
      const size = SIZE_SCALE[entry.size];
      let seat = seats.current.get(entry.id);
      if (!seat) {
        seat = { x: spring(spot.x), scale: spring(opening ? size : 0), lean: spring(0), row: spot.row };
        seats.current.set(entry.id, seat);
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

      mesh.position.set(
        seat.x.value,
        shelfY(spot.row, view.head, m) + 0.002 + seat.lean.value * 0.03,
        spot.z + seat.lean.value * 0.16,
      );
      mesh.scale.setScalar(Math.max(0.0001, seat.scale.value));
      mesh.rotation.y = shelfYaw(entry);
      mesh.visible = lift.id !== entry.id && landing !== entry.id;
    });

    for (const id of seats.current.keys()) {
      if (!entries.some((e) => e.id === id)) seats.current.delete(id);
    }
    if (moving) invalidate();
  }, ORDER.rack);

  return entries.map((entry: Entry) => (
    <mesh
      key={entry.id}
      ref={(mesh: Mesh | null) => {
        if (mesh) meshes.current.set(entry.id, mesh);
        else meshes.current.delete(entry.id);
      }}
      geometry={modelGeometry(entry.template, "rack")}
      material={materials[entry.finish]}
    />
  ));
}
