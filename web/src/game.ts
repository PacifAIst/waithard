// A match on the screen: asks the rules sixty times per second, and shows and plays what they say.
import type { Sound } from "./audio";
import { Reel } from "./clip";
import type { Hud } from "./hud";
import type { Input } from "./input";
import { Noise } from "./noise";
import { NOTHING, Offers } from "./offer";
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
  private readonly noise: Noise;
  private readonly offers: Offers;
  private offer = NOTHING;
  /** What the clips are made of. */
  readonly reel = new Reel();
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
    this.offers = new Offers(me);
    this.noise = new Noise(sound, setup.people, (who) => { both[who]?.lays(); });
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
    for (const b of s.bodies) if (b.foot) this.noise.foot(b);
    this.reel.add(s);
    this.offer = this.offers.next(s);
    if (this.input.on) this.input.offers(this.offer);
    if (s.phase === "over") { this.over = this.noise.over = true; this.reel.end(); this.ends(s); }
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
    this.stage.wild = s.wild; this.stage.lit = s.perks.fire;
    this.hears(s, seconds);
    this.hud.update(s, this.me, seconds, this.offer);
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
    this.noise.goes(this.before, s);
    // Breath is heard only from behind, and only when it is close
    const dx = other.at[0] - my.at[0], dz = other.at[1] - my.at[1], far = Math.hypot(dx, dz), t = this.input.turn;
    const behind = dx * Math.sin(t) + dz * Math.cos(t) < 0, ids = this.setup.people.map((i) => people[i]!.id);
    const within = ids[me] === "naoto" ? config.skills.naoto.heard_within : config.breathing.heard_within;
    const ran = other.ran < (ids[1 - me] === "elena" ? config.skills.elena.after_run : config.breathing.faster_after_run);
    const near = behind && far < within && other.act !== "gone" && s.phase === "play" && (ids[1 - me] !== "elena" || ran), at = [other.at[0], 1.5, other.at[1]] as const;
    sound.keep("breath_calm", near && !ran, 0.8, at); sound.keep("breath_fast", near && ran, 0.9, at);
    this.wood -= seconds;
    if (this.wood < 0) { this.wood = 18 + Math.random() * 40; sound.play(Math.random() < 0.5 ? "shack_1" : "shack_2", [(Math.random() - 0.5) * 9, 2.4, (Math.random() - 0.5) * 5], 0.6, 0.85 + Math.random() * 0.3); }
  }

  private news(n: News): void {
    const { state: s, me } = this;
    this.world.news(n, s);
    this.hud.news(n, s, me);
    this.noise.news(n, s, me);
  }

  /** Tidies up. The rules themselves may still be needed, so that the friend sees the end too. */
  end(): void {
    this.sound.still();
    this.world.clear(this.both);
    this.both.forEach((f) => { f.line(null); f.fade(1); f.scene.visible = true; });
    this.stage.wild = 0; this.stage.lit = false;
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
