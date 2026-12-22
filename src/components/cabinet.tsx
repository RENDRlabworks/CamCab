"use client";

import dynamic from "next/dynamic";
import { Component, useEffect, useState, type ReactNode } from "react";
import { useStore } from "@/lib/store";
import { EntryForm } from "./entry-form";
import { Lifted } from "./lifted";
import { PhotoView } from "./photo-view";
import { RackList } from "./rack-list";
import { RecordSheet } from "./record-sheet";
import { SpinSurface } from "./spin-surface";

const Scene = dynamic(() => import("@/scene/scene"), { ssr: false });

/** Without WebGL there is no rack to draw, but the catalogue still works as a list. */
class SceneGuard extends Component<{ children: ReactNode; onFail: () => void }, { failed: boolean }> {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch() {
    this.props.onFail();
  }

  render() {
    return this.state.failed ? null : this.props.children;
  }
}

export function Cabinet() {
  const start = useStore((s) => s.start);
  const ready = useStore((s) => s.ready);
  const [plain, setPlain] = useState(false);
  useEffect(() => start(), [start]);

  return (
    <main className="fixed inset-0 overflow-hidden">
      {ready && (
        <SceneGuard onFail={() => setPlain(true)}>
          <Scene />
        </SceneGuard>
      )}
      <RackList plain={plain} />
      <SpinSurface />
      <Lifted />
      <RecordSheet />
      <EntryForm />
      <PhotoView />
    </main>
  );
}
