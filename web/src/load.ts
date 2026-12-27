// Gets the models, and says how far it is.
import { type AnimationClip, LoadingManager } from "three";
import { type GLTF, GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { app } from "./phone";
import { settings } from "./settings";

/** The files that V2_Models/web has. They have the same names as the first ones. */
declare const V2: string[];
/** Whether this is the real page, where models are packed. */
declare const ONLINE: boolean;
/** Whether one can switch between new and old. The Android app only brings the new ones, to stay small. */
export const hasV2 = V2.length > 0 && !app;
/** Where a model or a picture of one is. Without a new one, the first one stays. */
export const place = (file: string): string => `${(!settings.oldModels || !hasV2) && V2.includes(file) ? "models-v2" : "models"}/${file}`;

// Pictures load as plain images, which every host allows. The other way fetches blobs, which some forbid
Reflect.set(globalThis, "createImageBitmap", undefined);
const loader = new GLTFLoader(new LoadingManager());
const sizes = new Map<string, [number, number]>();
let tell: ((part: number) => void) | null = null;

export function onProgress(f: ((got: number) => void) | null): void { tell = f; sizes.clear(); }

async function bytes(url: string, about: number): Promise<ArrayBuffer> {
  sizes.set(url, [0, about]);
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  if (!r.body) return r.arrayBuffer();
  const parts: Uint8Array<ArrayBuffer>[] = [], reader = r.body.getReader();
  let n = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value);
    n += value.length;
    sizes.set(url, [n, Math.max(n, about)]);
    let got = 0, all = 0;
    for (const [a, b] of sizes.values()) { got += a; all += b; }
    tell?.(got / all);
  }
  sizes.set(url, [n, n]);
  return new Blob(parts).arrayBuffer();
}

/** A GLB file. `about` is its size in bytes, for the bar. */
export async function model(name: string, about = 2.4e6): Promise<GLTF> {
  if (ONLINE && !loader.meshoptDecoder) loader.setMeshoptDecoder((await import("three/addons/libs/meshopt_decoder.module.js")).MeshoptDecoder);
  return loader.parseAsync(await bytes(place(`${name}.glb`), about), "");
}

let moves: Promise<AnimationClip[]> | null = null;
export function clips(): Promise<AnimationClip[]> { return (moves ??= model("moves", 6.4e5).then((g) => g.animations)); }
