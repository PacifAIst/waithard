// What `cargo xtask web` puts into build/rules
declare module "rules/hatch_web_bg.js" {
  export class Match {
    constructor(sizeA: number, sizeB: number);
    press(who: number, ahead: number, side: number, run: boolean, turn: number, emote: number): void;
    wild(): number;
    tick(): void;
    body(who: number): Float32Array;
    free(): void;
  }
  export function camera(x: number, z: number, turn: number, tilt: number): Float32Array;
  export function __wbg_set_wasm(exports: unknown): void;
}
declare module "rules/plain.js" {
  const nothing: unknown;
  export default nothing;
}
declare module "rules/numbers.json" {
  const numbers: {
    config: {
      game: { name: string };
      net: { ticks_per_second: number };
      move: { walk: number; run: number };
      camera: { closest: number; wide: number; up: number; down: number; mouse: number };
      lamps: { flickers_every: [number, number]; lasts: [number, number]; darkest: number };
      sound: { music: number; rain: number; steps: number; effects: number; fade: number };
      eggs: { logo: number };
      steps: { pitch: number; loudness: number };
      boards: { radius: number; louder: number };
    };
    people: { id: string; name: string; from: string; age: number; skill: string; does: string; bio: string }[];
  };
  export default numbers;
}
