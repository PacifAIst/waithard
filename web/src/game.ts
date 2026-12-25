// A match on the screen: asks the rules sixty times per second, and shows and plays what they say.
import type { Sound } from "./audio";
import type { Hud } from "./hud";
import type { Input } from "./input";
import type { Figure } from "./person";
import { Match, camera, config, people } from "./rules";
import type { Stage } from "./stage";
import type { Body, News, State } from "./state";
import type { World } from "./world";

const TICK = 1 / config.net.ticks_per_second;
const mix = (a: number, b: number, k: number) => a + (b - a) * k;
const around = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export type Setup = { mode: number; minutes: number; seed: number; people: [number, number]; perks: [number, number]; cpu: number; friend?: boolean };
/** Between two packets to the friend, in milliseconds. */
const PACKETS = 15;
/** A larger mistake than this is no mistake, but a new round. */
const SLIP = 1;

/** The keys of one player in one tick. */
export type Keys = [number, number, number, number, number, number];

export class Play {
  readonly match: Match;
  state: State;
  private before: State;
  private rest = 0;
  private far = 9;
  private sway = 0;
  private stops: Record<string, () => void> = {};
  private beat = 0;
  private wood = 12;
  over = false;
  /** For how long the match has been waiting for the friend, in seconds. */
  waited = 0;
  private sent = 0;
  private readonly slips: [[number, number], [number, number]] = [[0, 0], [0, 0]];

  /** `send` brings a packet to the friend's computer. */
  constructor(readonly setup: Setup, readonly me: 0 | 1, private readonly stage: Stage, private readonly world: World, readonly both: [Figure, Figure], private readonly input: Input, private readonly sound: Sound, private readonly hud: Hud, private readonly ends: (s: State) => void, private readonly send?: (packet: Uint8Array) => void) {
    const { mode, minutes, seed, people: [a, b], perks: [pa, pb], cpu } = setup;
    this.match = new Match(mode, minutes, seed, a, b, pa, pb);
    if (send) this.match.with_friend(me);
    if (cpu) this.match.with_cpu(cpu);
    this.state = this.before = JSON.parse(this.match.show(me)) as State;
    input.turn = this.state.bodies[me].look[0]; input.tilt = -0.12;
    this.world.clear(both);
  }

  /** One picture. */
  frame(seconds: number): void { if (this.advance(seconds)) this.show(seconds); }

  /** Plays the ticks that are due, also while nobody looks at the page. False when the match is over. */
  advance(seconds: number): boolean {
    this.rest = Math.min(this.rest + seconds * this.match.pace(), 0.25);
    let keys: Keys | null = null, played = false;
    while (this.rest >= TICK) {
      if (this.match.waits()) { this.rest = TICK * 0.99; this.waited += seconds; break; }
      this.rest -= TICK; this.waited = 0; played = true;
      keys = this.input.on ? this.input.keys() : [0, 0, 0, 0, ...this.aim()];
      this.match.press(this.me, ...keys);
      this.match.tick();
      if (this.moment()) return false;
    }
    // While it waits, news can still come in
    if (!played && this.send && this.moment()) return false;
    const now = performance.now();
    if (this.send && (played || now - this.sent > PACKETS)) { this.sent = now; this.send(this.match.packet()); }
    return true;
  }
  /** Asks the rules how things are now. True if the match is over. */
  private moment(): boolean {
    this.before = this.state;
    const s = this.state = JSON.parse(this.match.show(this.me)) as State;
    // After a wrong guess about the friend's keys, bodies glide to their right place instead of jumping
    s.bodies.forEach((b, i) => {
      const [x, z] = b.slip, was = this.before.bodies[i]!.at;
      if ((!x && !z) || Math.hypot(x, z) > SLIP) return;
      this.slips[i]![0] += x; this.slips[i]![1] += z; was[0] -= x; was[1] -= z;
    });
    for (const n of s.news) this.news(n);
    s.bodies.forEach((b, who) => { if (b.foot) this.foot(b, who); });
    if (s.phase === "over") { this.over = true; this.ends(s); }
    return this.over;
  }
  private aim(): [number, number] { const all = 65536 / (2 * Math.PI); return [Math.round(this.input.turn * all) & 65535, Math.round(this.input.tilt * all)]; }

  private show(seconds: number): void {
    const s = this.state, k = this.rest / TICK, places: [number, number][] = [];
    // A new round puts everybody somewhere else. Nobody flies there
    const jump = s.bodies.some((b, i) => Math.hypot(b.at[0] - this.before.bodies[i]!.at[0], b.at[1] - this.before.bodies[i]!.at[1]) > 0.5);
    if (jump) this.before = s;
    this.both.forEach((f, i) => {
      const a = this.before.bodies[i]!, b = s.bodies[i]!;
      const off = this.slips[i]!, soft = Math.exp(-seconds * 14);
      off[0] *= soft; off[1] *= soft;
      const x = mix(a.at[0], b.at[0], k) + off[0], z = mix(a.at[1], b.at[1], k) + off[1], stride = b.stride < a.stride ? mix(a.stride, b.stride + 1, k) % 1 : mix(a.stride, b.stride, k);
      places.push([x, z]);
      const mine = i === this.me ? { ...b, look: [this.input.turn, this.input.tilt] as [number, number] } : b;
      f.show(mine, x, z, a.face + around(b.face - a.face) * k, stride, seconds);
    });
    const rival = s.bodies[1 - this.me]!, line = this.outlined ? (rival.pace > 0.05 ? config.perks.smart_masochist.moving : config.perks.smart_masochist.standing) : null;
    this.both[1 - this.me]!.line(line);
    const [px, pz] = places[this.me]!, b = s.bodies[this.me]!;
    this.sees(px, pz, b, seconds);
    const priya = people[this.setup.people[this.me]]!.id === "priya";
    this.world.update(s, seconds, this.both, priya);
    this.stage.wild = s.wild;
    this.hears(s, seconds);
    this.hud.update(s, this.me, seconds);
  }
  /** Whether the rival has Smart Masochist. Only their outline gives that away. */
  private get outlined(): boolean { return (this.setup.perks[1 - this.me]! & 64) !== 0 && this.state.phase !== "over"; }

  /** The camera over the shoulder. Whoever jumps in looks down into the hole. */
  private sees(x: number, z: number, b: Body, seconds: number): void {
    const { turn, tilt } = this.input, cam = this.stage.camera, person = this.setup.people[this.me]!;
    const [cx, cy, cz, back] = camera(x, z, turn, tilt, person) as unknown as [number, number, number, number];
    // A wall pushes the camera at once, but it comes back softly. Closer is always free
    this.far = back < this.far ? back : Math.min(back, this.far + seconds * 5);
    const lx = Math.sin(turn) * Math.cos(tilt), ly = Math.sin(tilt), lz = Math.cos(turn) * Math.cos(tilt), nearer = back - this.far;
    cam.position.set(cx + lx * nearer, cy + ly * nearer, cz + lz * nearer);
    cam.rotation.set(tilt, turn + Math.PI, 0);
    const down = b.act === "gone" ? 1 : b.act === "jump" ? Math.max(0, b.part - 0.62) / 0.38 : 0;
    this.sink += (down - this.sink) * Math.min(1, seconds * 5);
    if (this.sink > 0.01) {
      const q = this.sink * this.sink * (3 - 2 * this.sink);
      cam.position.set(mix(cam.position.x, cam.position.x * 0.45, q), mix(cam.position.y, 1.95, q), mix(cam.position.z, cam.position.z * 0.45 + 0.05, q));
      const to = Math.atan2(-cam.position.x, -cam.position.z) + Math.PI;
      cam.rotation.set(mix(tilt, -1.15, q), turn + Math.PI + around(to - turn - Math.PI) * q, 0);
    }
    // After the shotgun, the room doesn't stand still
    this.sway += ((b.dizzy > 0 ? Math.min(1, b.dizzy / 0.8) : 0) - this.sway) * Math.min(1, seconds * 4);
    if (this.sway > 0.005) {
      const t = performance.now() / 1000;
      cam.rotation.z += 0.13 * this.sway * Math.sin(t * 1.5); cam.rotation.y += 0.07 * this.sway * Math.sin(t * 1.1 + 1); cam.rotation.x += 0.04 * this.sway * Math.sin(t * 1.9);
    }
    const fov = config.camera.wide * (1 + 0.05 * this.sway * Math.sin(performance.now() / 700));
    if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = fov; cam.updateProjectionMatrix(); }
    const c = config.camera.closest;
    this.both[this.me]!.fade(this.far > c + 0.15 || this.sink > 0.3 ? 1 : Math.max(0, Math.round(((this.far - c * 0.55) / (c * 0.45 + 0.15)) * 20) / 20));
    this.stage.clear(this.far);
    this.sound.listen(cam.position.x, cam.position.y, cam.position.z, lx, ly, lz);
  }
  private sink = 0;

  /** Loops that belong to something that goes on. */
  private hears(s: State, seconds: number): void {
    const { sound, me } = this, my = s.bodies[me]!, other = s.bodies[1 - me]!;
    sound.keep("rain", !this.over, config.sound.rain);
    // Whoever has Smart Masochist opens it in silence, and then nothing comes out of it either
    if (s.hatch.open && !this.wasOpen) { this.opened = this.popped; this.popped = false; }
    this.wasOpen = s.hatch.open;
    sound.keep("hatch_spirit", s.hatch.open && !this.over && this.opened, 0.75, [0, 0.1, 0]);
    this.beat = Math.max(0, this.beat - seconds);
    // Breath is heard only from behind, and only when it is close
    const dx = other.at[0] - my.at[0], dz = other.at[1] - my.at[1], far = Math.hypot(dx, dz), t = this.input.turn;
    const behind = dx * Math.sin(t) + dz * Math.cos(t) < 0, ids = this.setup.people.map((i) => people[i]!.id);
    const within = ids[me] === "haruto" ? config.skills.haruto.heard_within : config.breathing.heard_within;
    const ran = other.ran < (ids[1 - me] === "elena" ? config.skills.elena.after_run : config.breathing.faster_after_run);
    const near = behind && far < within && other.act !== "gone" && s.phase === "play" && (ids[1 - me] !== "elena" || ran), at = [other.at[0], 1.5, other.at[1]] as const;
    sound.keep("breath_calm", near && !ran, 0.8, at); sound.keep("breath_fast", near && ran, 0.9, at);
    this.wood -= seconds;
    if (this.wood < 0) { this.wood = 18 + Math.random() * 40; sound.play(Math.random() < 0.5 ? "shack_1" : "shack_2", [(Math.random() - 0.5) * 9, 2.4, (Math.random() - 0.5) * 5], 0.6, 0.85 + Math.random() * 0.3); }
    // The fall belongs to letting go of the edge, not to the first step
    s.bodies.forEach((b, i) => { const was = this.before.bodies[i]!; if ((b.act === "jump" && b.part > 0.84 && !(was.act === "jump" && was.part > 0.84)) || (b.act === "gone" && was.act !== "gone" && was.part <= 0.84)) this.stops.jump = sound.play("jump_in", [0, 0, 0]); });
  }
  private opened = true;
  private popped = false;
  private wasOpen = false;

  private news(n: News): void {
    const [what, who, x, z, k] = n, { sound, me, state: s } = this, mine = who === me, at = [x, 1, z] as const, floor = [x, 0.05, z] as const;
    this.world.news(n, s);
    this.hud.news(n, s, me);
    switch (what) {
      case "Countdown": sound.play("countdown", undefined, 0.9, k === 1 ? 1.12 : 1); break;
      case "RoundBegins": sound.play("round_begins", undefined, 0.8); if (k === 3) { this.beat = config.heartbeat.lasts; for (let i = 0; i < 6; i++) setTimeout(() => { if (!this.over) sound.play("heartbeat", undefined, 0.9 - i * 0.12); }, 900 + i * 950); } break;
      case "HatchOpens": this.stops.open = sound.play("hatch_open", [0, 0.2, 0]); break;
      case "HatchPops": this.popped = true; sound.play("hatch_pops", [0, 0.2, 0]); break;
      case "HatchSlams": this.stops.open?.(); sound.play("hatch_slam", [0, 0.05, 0]); break;
      case "LetsGo": this.stops.open?.(); break;
      case "Catches": this.stops.open?.(); this.stops.jump?.(); sound.play("grab", at); break;
      case "Misses": sound.play("grab_missed", at, 0.8); break;
      case "Escapes": sound.play("escaped"); break;
      case "ItemThere": if (k !== 5) sound.play("item_there", floor); break;
      case "ItemTaken": sound.play(k === 4 ? "score" : "power_up", floor, mine ? 1 : 0.7); break;
      case "Throws": sound.play("throw", at); break;
      case "Hit": sound.play(k === 1 ? "snow_hit" : k === 2 ? "ball_hit" : "body_hit", at); break;
      case "HitsWall": if (k === 1) sound.play("snow_hit", at, 0.6, 0.9); else if (k === 2) for (const [i, w] of [0, 420, 740, 980].entries()) setTimeout(() => { sound.play("ball_bounce", floor, 0.8 / (i + 1), 1 + i * 0.03); }, w); break;
      case "SweepLaid": sound.play("chosen", floor, 0.8); this.both[who]?.lays(); break;
      case "SweepRefused": if (mine) sound.play("no"); break;
      case "SweepGoes": sound.play("sweep", floor); break;
      case "LockerOpens": this.stops.locker = sound.play("locker_open", at); break;
      case "LockerShuts": this.stops.locker?.(); sound.play("locker_close", at); break;
      case "LockerEmpty": if (mine) sound.play("no", undefined, 0.6); break;
      case "ShotgunThere": sound.play("shotgun_there", floor); break;
      case "Shot": sound.play("shotgun", at); break;
      case "ShotgunBursts": sound.play("shotgun_bursts", at); break;
      case "Wind": sound.play("wind"); break;
      case "FakePaid": sound.play("score", undefined, mine ? 0.8 : 0.4, mine ? 1.1 : 0.8); break;
      case "PesstPays": if (mine) sound.play("score"); break;
      case "Creaks": { const loud = people[this.setup.people[who]!]!.id === "amara" ? config.skills.amara.boards_louder : config.boards.louder; sound.play(`creak_${k}`, floor, loud * 0.4, 0.96 + Math.random() * 0.08); break; }
      case "Jumps": if (this.state.hatch.open) this.stops.open?.(); break;
    }
  }

  private foot(b: Body, who: number): void {
    const left = b.foot === 1 ? 0.1 : -0.1;
    void this.sound.step([b.at[0] + left * Math.cos(b.face), 0.05, b.at[1] - left * Math.sin(b.face)], b.pace);
    void who;
  }

  /** Tidies up. The rules themselves may still be needed, so that the friend sees the end too. */
  end(): void {
    this.sound.still();
    this.world.clear(this.both);
    this.both.forEach((f) => { f.line(null); f.fade(1); f.scene.visible = true; });
    this.stage.wild = 0;
    this.stage.camera.fov = config.camera.wide; this.stage.camera.updateProjectionMatrix();
    if (this.send) this.linger(this.send, performance.now()); else this.match.free();
  }
  private linger(send: (packet: Uint8Array) => void, since: number): void {
    if (this.match.is_through() || performance.now() - since > 8000) { this.freed = true; this.match.free(); return; }
    send(this.match.packet());
    setTimeout(() => { this.linger(send, since); }, 50);
  }
  private freed = false;
  /** Something has come from the friend's computer. */
  hear(packet: Uint8Array): void { if (!this.freed) this.match.hear(packet); }
}
