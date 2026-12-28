// What the rules tell the page, see crates/hatch-web/src/show.rs.

export type Body = {
  at: [number, number]; face: number; look: [number, number]; pace: number; stride: number; foot: number;
  act: "" | "open" | "jump" | "locker" | "grab" | "stomp" | "holds" | "caught" | "stun" | "burnt" | "gone" | "taken"; part: number; seconds: number;
  emote: number; since: number; slot: number; throwing: number; blur: number; red: number; slow: number; dizzy: number; limps: boolean; ran: number;
  /** How far the body stood from its right place, after a wrong guess about the friend's keys. */
  slip: [number, number];
};
export type Stats = {
  points: number; escapes: number; grabs: number; stomps: number; missed: number; fakes: number; fakesPaid: number; found: number; used: number; hits: number;
  hatchPoints: number; lockers: number; empty: number; walked: number; dozed: number; sleptWell: boolean; left: boolean;
};
/** What, who (2 is nobody), x, z, and a number. */
export type News = [string, number, number, number, number];
export type State = {
  tick: number; phase: "ready" | "play" | "pause" | "over"; ending: "Played" | "Taken" | "Both" | "Asleep"; left: number; won: number; round: number; toWin: number;
  wins: [number, number]; points: [number, number]; clock: number; bodies: [Body, Body];
  hatch: { open: boolean; lid: number; user: number };
  /** Kind, x, z, seconds there, seconds left or -1, and x and z from where it has rolled. */
  lying: [number, number, number, number, number, number, number][];
  /** Kind, x, height, z. */
  flying: [number, number, number, number][];
  /** x, z, owner, ready. */
  sweeps: [number, number, number, number][];
  /** Door, shines, shines soon. */
  lockers: [[number, boolean, boolean], [number, boolean, boolean]];
  wind: [number, number]; wild: number;
  /** x, z, where it looks, seconds since it came, seconds since it was shot, and for whom: 2 is both. */
  archons: [x: number, z: number, face: number, age: number, dies: number, hunts: number, id: number][];
  /** What runs out, in seconds, or -1: until the Camping Police pushes, the warning about stomping, how many more stomps until the limp, the limp, until an Archon comes, until the match ends because nobody is there. */
  warns: { camp: number; boot: number; more: number; limp: number; archon: number; away: number };
  /** `watch` is what 1983 does: -1 ready, -2 watching, or how many lockers it has. `fire` belongs to PWF, `healed` to WH, in hundredths. */
  perks: { watch: number; pmde: number; rm: number; hits: number; still: number; claimed: boolean; fire: boolean; healed: number };
  canHatch: boolean; canStomp: boolean; canLetGo: boolean; canLocker: boolean; canGrab: boolean; canTry: boolean;
  /** Where a sweep would lie, and why not: 0 is free. */
  spot?: [number, number, number];
  stats?: [Stats, Stats];
  news: News[];
};
export const ITEMS = ["", "snowball", "basketball", "sweep", "hatch_point", "shotgun"] as const;
export const ITEM_NAMES = ["", "Snowball", "Basketball", "Sweep", "Hatch point", "Salt shotgun"] as const;
