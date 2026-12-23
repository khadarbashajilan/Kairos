/** Connects a React component to a Three.js scene, which knows nothing about React. */
import { useEffect, useEffectEvent, useRef, useState } from "react";

/** What every scene offers, whatever it shows. */
export type SceneHandle = {
  /** Stop or resume background movement. */
  setPaused: (paused: boolean) => void;
  /** Stop drawing and free everything the scene holds. */
  dispose: () => void;
};

/** The canvas to draw on, and the element the scene should be centred on and sized to. */
export type SceneElements = { canvas: HTMLCanvasElement; stage: HTMLElement };

type SceneOptions<Module, Handle> = {
  /** Import the scene's code. Three.js is large, so it loads after the page's own content is on screen. */
  load: () => Promise<Module>;
  /** Build the scene from the imported code. It sees the latest props, however long loading took. */
  create: (module: Module, elements: SceneElements) => Handle;
  paused: boolean;
};

/**
 * Create a scene when the component mounts and free it on unmount.
 * Render a `SceneFrame` with the result, and use `scene` in effects to pass on later changes.
 */
export function useScene<Module, Handle extends SceneHandle>({ load, create, paused }: SceneOptions<Module, Handle>) {
  const [status, setStatus] = useState<"loading" | "ready" | "unavailable">("loading");
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const stageRef = useRef<HTMLDivElement>(null);
  const scene = useRef<Handle | null>(null);

  const loadScene = useEffectEvent(load);
  const start = useEffectEvent((module: Module) => {
    if (!canvasRef.current || !stageRef.current) return;
    scene.current = create(module, { canvas: canvasRef.current, stage: stageRef.current });
    setStatus("ready");
  });

  useEffect(() => {
    let cancelled = false;
    loadScene()
      .then(module => {
        if (!cancelled) start(module);
      })
      .catch(error => {
        if (cancelled) return;
        console.warn("The 3D scene could not start.", error);
        setStatus("unavailable");
      });
    return () => {
      cancelled = true;
      scene.current?.dispose();
      scene.current = null;
    };
  }, []);

  useEffect(() => {
    scene.current?.setPaused(paused);
  }, [paused]);

  return { scene, canvasRef, stageRef, status };
}
