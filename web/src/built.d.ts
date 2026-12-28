// What `cargo xtask web` puts into build/rules
declare module "rules/hatch_web_bg.js" {
  export class Match {
    /** Mode 0 is Practice, 1 Quick match, 2 Competition, 3 Competition with sudden death. */
    constructor(mode: number, minutes: number, seed: number, a: number, b: number, perksA: number, perksB: number);
    with_cpu(level: number): void;
    /** Buttons: 1 run, 2 hatch and locker, 4 grab, 8 throw. */
    press(who: number, ahead: number, side: number, buttons: number, emote: number, turn: number, tilt: number): void;
    /** False if the match has to wait for the friend. */
    tick(): boolean;
    waits(): boolean;
    /** The friend sits at another computer, and `me` plays here. */
    with_friend(me: number): void;
    packet(): Uint8Array;
    hear(packet: Uint8Array): void;
    pace(): number;
    is_through(): boolean;
    is_split(): boolean;
    show(who: number): string;
    leaves(who: number): void;
    stage(what: string, who: number, x: number, z: number): void;
    free(): void;
  }
  export function cpu_perks(seed: number): number;
  export function qr(text: string): string;
  export function camera(x: number, z: number, turn: number, tilt: number, person: number): Float32Array;
  export function __wbg_set_wasm(exports: unknown): void;
}
declare module "rules/plain.js" {
  const nothing: unknown;
  export default nothing;
}
declare module "rules/numbers.json" {
  type Two = [number, number];
  const numbers: {
    config: {
      game: { relay: string; relay_gb: number; name: string; address: string; android: string; again: string };
      match: { rounds_to_win: number; countdown: number; pause: number };
      quick: { times_faster: number; round_minutes: number };
      cpu: { levels: number; starts_at: number };
      points: { to_win: number; grab: number; hatch_point: number; fake: number };
      net: { ticks_per_second: number; lost_after: number };
      move: { walk: number; run: number; body: number };
      click: { grace: number; rushes: number };
      grab: { reach: number };
      clip: { seconds: number; after: number; most: number; rate: number; end_card: number; size: number[] };
      camera: { closest: number; wide: number; up: number; down: number; mouse: number };
      lamps: { flickers_every: Two; lasts: Two; darkest: number };
      sound: { music: number; rain: number; steps: number; effects: number; voice: number; fade: number; while_talking: number };
      eggs: { logo: number };
      emotes: { point: number; laugh: number; come: number; angry: number };
      steps: { pitch: number; loudness: number };
      boards: { radius: number; louder: number };
      breathing: { heard_within: number; faster_after_run: number };
      heartbeat: { lasts: number };
      hatch: { opening: number; jump: number; falls: number; rest: number };
      items: { rolls: number };
      troll: { stomps: number; within: number; limps: number };
      camping: { warns: number; pushes: number };
      away: { after: number };
      archon: { dies: number; takes: number; troll_archons: number };
      snowball: { blur: number };
      basketball: { lasts: number };
      shotgun: { dizzy: number };
      sweep: { trigger: number };
      screen: { brightness: Two; mouse: Two; messages: number };
      skills: { naoto: { heard_within: number }; amara: { boards_louder: number }; elena: { after_run: number } };
      perks: {
        budget: number;
        p1983: { price: number; lockers: number }; wh: { price: number; takes: number }; pwf: { price: number; points: number };
        pmde: { price: number; most_stacks: number }; rm: { price: number; most_stacks: number; faster_per_stack: number };
        nowe: { price: number; from_round: number }; smart_masochist: { price: number; standing: string; moving: string; outline: number }; pesst: { price: number; still_for: number; points: number };
      };
    };
    people: { id: string; name: string; from: string; age: number; size: number; skill: string; does: string; bio: string }[];
    sounds: string[];
  };
  export default numbers;
}
