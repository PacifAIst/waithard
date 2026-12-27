// The moments of a match, once more: an escape, a grab, or a fake that paid. During the match, the last seconds are
// kept. Afterwards they are played again from a camera that shows both, and can become an upright video.
import { t } from "./words";
import { type PerspectiveCamera, Vector3 } from "three";
import type { Sound } from "./audio";
import { Noise } from "./noise";
import type { Figure } from "./person";
import { config, people, short } from "./rules";
import type { Stage } from "./stage";
import type { Body, News, State } from "./state";
import type { World } from "./world";

const TICKS = config.net.ticks_per_second, EVERY = Math.round(TICKS / config.clip.rate);
const mix = (a: number, b: number, k: number) => a + (b - a) * k;
const around = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const WHAT = ["Escapes", "Catches", "FakePaid"] as const;

type Frame = { s: State; news: News[]; feet: Body[] };
export type Film = { what: (typeof WHAT)[number]; who: number; round: number; tick: number; frames: Frame[]; until: number };

/** Keeps the last seconds while the match goes on. */
export class Reel {
  private readonly last: Frame[] = [];
  private next: Frame = { s: null as unknown as State, news: [], feet: [] };
  readonly films: Film[] = [];

  add(s: State): void {
    this.next.s = s;
    this.next.news.push(...s.news);
    for (const b of s.bodies) if (b.foot) this.next.feet.push(b);
    for (const [what, who] of s.news) {
      const w = WHAT.find((x) => x === what);
      if (w) this.films.push({ what: w, who, round: s.round, tick: s.tick, frames: [], until: s.tick + config.clip.after * TICKS });
    }
    if (s.tick % EVERY === 0) this.keep(s);
    for (const f of this.films) if (!f.frames.length && s.tick >= f.until) this.cut(f);
    if (this.films.length > config.clip.most) { const fake = this.films.findIndex((f) => f.what === "FakePaid"); this.films.splice(Math.max(0, fake), 1); }
  }
  private keep(s: State): void {
    this.next.s = s;
    this.last.push(this.next);
    this.next = { s, news: [], feet: [] };
    if (this.last.length > config.clip.seconds * config.clip.rate) this.last.shift();
  }
  /** A clip never begins in the round before. */
  private cut(f: Film): void { f.frames = this.last.filter(({ s }) => s.round === f.round && s.phase !== "ready"); }
  /** The match is over, also for a moment that has just been. */
  end(): void {
    if (this.next.news.length) this.keep(this.next.s);
    for (const f of this.films) if (!f.frames.length) this.cut(f);
  }
}

/** What happened, without the names that people gave themselves: a clip may travel far. */
export function title(f: Film, both: [number, number]): string {
  const [a, b] = [both[f.who]!, both[1 - f.who]!].map((i) => short(people[i]!)) as [string, string];
  return f.what === "Escapes" ? t("{0} gets out", a) : f.what === "Catches" ? t("{0} catches {1}", a, b) : t("{0} fools {1}", a, b);
}

// ---- the camera. It stands by a wall, where both fit into an upright picture, and never far from the middle of things
const [LONG, WIDE] = [4.62, 2.66], places: Vector3[] = [];
for (const y of [1.55, 2.05]) {
  for (let x = -LONG; x <= LONG + 0.01; x += LONG / 4) for (const z of [-WIDE, WIDE]) places.push(new Vector3(x, y, z));
  for (const x of [-LONG, LONG]) for (const z of [-WIDE / 2, 0, WIDE / 2]) places.push(new Vector3(x, y, z));
}
const CLOSEST = 26, WIDEST = 80;
type Shot = { from: number; at: Vector3; fov: number };
const to = new Vector3(), right = new Vector3(), up = new Vector3(), UP = new Vector3(0, 1, 0);

/** Where both bodies are in this picture: feet and heads. Whoever is in the hole is at its edge. */
function points(s: State): Vector3[] {
  return s.bodies.flatMap((b) => [new Vector3(b.at[0], 0.02, b.at[1]), new Vector3(b.at[0], b.act === "gone" ? 0.5 : 1.86, b.at[1])]);
}
const middle = (all: Vector3[]): Vector3 => all.reduce((sum, p) => sum.add(p), new Vector3()).divideScalar(all.length);

/** How wide a camera at this place has to see, and how bad the picture would be. */
function look(at: Vector3, some: State[], aspect: number): { fov: number; bad: number } {
  let need = 0, bad = 0;
  for (const s of some) {
    const all = points(s), m = middle(all);
    to.copy(m).sub(at).normalize(); right.crossVectors(to, UP).normalize(); up.crossVectors(right, to);
    const seen = all.map((p) => { const d = p.clone().sub(at), deep = d.dot(to); return { x: d.dot(right) / deep, y: d.dot(up) / deep, deep }; });
    if (seen.some(({ deep }) => deep < 0.9)) return { fov: 0, bad: Infinity };
    for (const { x, y } of seen) need = Math.max(need, Math.abs(y) * 1.3, (Math.abs(x) + 0.32 / seen[0]!.deep) / aspect);
    // One of them hides the other
    if (Math.abs(seen[0]!.x - seen[2]!.x) < 0.16) bad += 14;
    bad += 6 * Math.abs(Math.log(seen[0]!.deep / seen[2]!.deep));
  }
  const fov = (2 * Math.atan(need) * 180) / Math.PI;
  return { fov, bad: bad / some.length + Math.max(0, fov - 50) * 1.6 + fov * 0.5 };
}
/** One place for every few seconds, so that it feels like a film. The last cut comes well before the moment. */
function shots(frames: Frame[], aspect: number): Shot[] {
  const long = frames.length, cuts = [0, Math.round(long * 0.36), Math.round(long * 0.68)]
    .reduce<number[]>((all, c) => (all.length && c - all.at(-1)! < config.clip.rate * 1.6 ? all : [...all, c]), []);
  const out: Shot[] = [];
  cuts.forEach((from, i) => {
    const part = frames.slice(from, cuts[i + 1] ?? long), some = [0, 0.25, 0.5, 0.75, 1].map((k) => part[Math.round(k * (part.length - 1))]!.s);
    const ways = places.map((at) => ({ at, ...look(at, some, aspect) })).sort((a, b) => a.bad - b.bad), was = out.at(-1);
    const best = (was && ways.find((w) => w.at.distanceTo(was.at) > 2.4 && w.bad < ways[0]!.bad + 25)) ?? ways[0]!;
    out.push({ from, at: best.at, fov: best.fov });
  });
  return out;
}

/** Plays a film again, on a canvas of its own with words on it. */
export class Replay {
  private readonly pen: CanvasRenderingContext2D;
  private readonly noise: Noise;
  private readonly cuts: Shot[];
  private readonly aim = new Vector3();
  private at = 0;
  private done = -1;
  private readonly long: number;
  private readonly words: string;

  constructor(readonly film: Film, who: [number, number], private readonly stage: Stage, private readonly world: World, private readonly both: [Figure, Figure], private readonly sound: Sound,
    readonly canvas: HTMLCanvasElement, private readonly logo: HTMLImageElement, private readonly address: string, wide: number) {
    const [w, h] = config.clip.size as [number, number];
    canvas.width = wide; canvas.height = Math.round((wide * h) / w);
    this.pen = canvas.getContext("2d", { alpha: false })!;
    this.long = film.frames.length / config.clip.rate;
    this.cuts = shots(film.frames, w / h);
    this.words = title(film, who);
    this.noise = new Noise(sound, who, (i) => { both[i]?.lays(); });
    stage.size(canvas.width, canvas.height, 1);
    stage.dim = 1; stage.soft.intensity = 0;
    for (const f of both) { f.fade(1); f.line(null); f.scene.visible = true; stage.scene.add(f.scene); }
    this.start();
  }
  /** From the beginning. */
  start(): void { this.at = 0; this.done = -1; this.world.clear(this.both); this.sound.still(); }
  /** How much of it has been, end card included. */
  get part(): number { return Math.min(1, this.at / (this.long + config.clip.end_card)); }

  /** Moves everything on. Call `paint` after the stage has drawn. */
  frame(seconds: number): void {
    this.at += seconds;
    const { frames } = this.film, t = Math.min(this.at * config.clip.rate, frames.length - 1), i = Math.floor(t), k = t - i, a = frames[i]!.s, b = frames[Math.min(i + 1, frames.length - 1)]!.s;
    const quiet = this.at > this.long;
    for (let n = this.done + 1; n <= i; n++) {
      const f = frames[n]!;
      for (const one of f.news) { this.world.news(one, f.s); this.noise.news(one, f.s, -1); }
      for (const foot of f.feet) this.noise.foot(foot);
      this.noise.goes(frames[Math.max(0, n - 1)]!.s, f.s);
    }
    this.done = Math.max(this.done, i);
    this.noise.over = quiet;
    if (quiet) this.noise.goes(a, a);
    this.sound.keep("rain", !quiet, config.sound.rain);
    this.both.forEach((f, n) => {
      const p = a.bodies[n]!, q = b.bodies[n]!;
      f.show(q, mix(p.at[0], q.at[0], k), mix(p.at[1], q.at[1], k), p.face + around(q.face - p.face) * k, (q.stride < p.stride ? mix(p.stride, q.stride + 1, k) : mix(p.stride, q.stride, k)) % 1, seconds);
    });
    this.world.update({ ...b, spot: undefined }, seconds, this.both, false);
    this.stage.wild = b.wild;
    this.sees(this.stage.camera, a, i, seconds);
  }
  private sees(cam: PerspectiveCamera, s: State, i: number, seconds: number): void {
    const n = this.cuts.filter((c) => c.from <= i).length - 1, cut = this.cuts[n]!, m = middle(points(s)), t = (i - cut.from) / config.clip.rate;
    const fresh = this.cut !== n || i === 0;
    if (fresh) { this.cut = n; this.aim.copy(m); } else this.aim.lerp(m, 1 - Math.exp(-seconds * 2.5));
    // It comes a little closer all the time
    cam.position.copy(cut.at).lerp(m, Math.min(0.05, t * 0.008));
    cam.position.y = cut.at.y + 0.02 * Math.sin(t * 0.7);
    cam.up.copy(UP); cam.lookAt(this.aim);
    // As close as both allow. The words are below their feet
    const need = look(cam.position, [s], cam.aspect).fov, fov = need ? Math.min(WIDEST, Math.max(CLOSEST, need)) : cut.fov;
    cam.fov = fresh ? fov : mix(cam.fov, fov, 1 - Math.exp(-seconds * 1.8)); cam.updateProjectionMatrix();
    cam.rotateX(-0.09 * cam.fov * (Math.PI / 180));
    this.stage.clear(cam.position.distanceTo(m));
    const way = cam.getWorldDirection(to);
    this.sound.listen(cam.position.x, cam.position.y, cam.position.z, way.x, way.y, way.z);
  }
  private cut = -1;

  /** The picture of the stage, and the words over it. The logo comes last. */
  paint(from: HTMLCanvasElement, grey: boolean): void {
    const { pen, canvas: { width: w, height: h } } = this, u = w / 1080, end = Math.max(0, this.at - this.long);
    pen.filter = grey ? "grayscale(1)" : "none";
    pen.drawImage(from, 0, 0, w, h);
    pen.filter = "none";
    pen.textAlign = "center"; pen.textBaseline = "alphabetic";
    if (end <= 0) {
      const g = pen.createLinearGradient(0, h * 0.74, 0, h); g.addColorStop(0, "rgba(13,9,7,0)"); g.addColorStop(1, "rgba(13,9,7,.86)");
      pen.fillStyle = g; pen.fillRect(0, h * 0.74, w, h * 0.26);
      this.write(this.words, h - 190 * u, 128 * u, "#f1ece2", w - 90 * u);
      this.write(`${config.game.name}, ${t("Round {0}", this.film.round)}`, h - 112 * u, 50 * u, "#ffc24b", w);
      return;
    }
    pen.fillStyle = `rgba(13,9,7,${Math.min(1, end * 5)})`; pen.fillRect(0, 0, w, h);
    pen.globalAlpha = Math.min(1, end * 5);
    const wide = w * 0.86, high = (wide * this.logo.naturalHeight) / this.logo.naturalWidth;
    if (this.logo.complete && high) pen.drawImage(this.logo, (w - wide) / 2, h * 0.44 - high / 2, wide, high);
    if (this.address) this.write(this.address, h * 0.44 + high / 2 + 120 * u, 62 * u, "#ffc24b", w - 90 * u);
    pen.globalAlpha = 1;
  }
  private write(text: string, y: number, size: number, color: string, most: number): void {
    const { pen, canvas: { width: w } } = this;
    pen.font = `400 ${size}px "Wait Hard Sign", sans-serif`; pen.fillStyle = color;
    pen.shadowColor = "rgba(0,0,0,.7)"; pen.shadowBlur = size * 0.2;
    pen.fillText(text, w / 2, y, most);
    pen.shadowBlur = 0;
  }
  end(): void { this.world.clear(this.both); this.sound.still(); this.stage.wild = 0; }
}

// ---- the video
const KINDS = ["video/mp4;codecs=avc1.4D0028,mp4a.40.2", "video/mp4;codecs=avc1.42E01E,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm"];
export type Tape = { stop(): Promise<Blob>; cancel(): void; ending: string };
/** Records what the canvas shows from now on, with the sound of the shack. Null where the browser can't. Voices are never in it. */
export function tape(canvas: HTMLCanvasElement, sound: MediaStream | null): Tape | null {
  if (typeof MediaRecorder === "undefined" || !("captureStream" in canvas)) return null;
  const kind = KINDS.find((k) => MediaRecorder.isTypeSupported(k));
  if (!kind) return null;
  const stream = canvas.captureStream(config.clip.rate), parts: Blob[] = [];
  for (const t of sound?.getAudioTracks() ?? []) stream.addTrack(t);
  const r = new MediaRecorder(stream, { mimeType: kind, videoBitsPerSecond: canvas.width > 720 ? 9_000_000 : 5_000_000, audioBitsPerSecond: 160_000 });
  r.addEventListener("dataavailable", (e) => { if (e.data.size) parts.push(e.data); });
  r.start(1000);
  const off = () => { for (const t of stream.getVideoTracks()) t.stop(); };
  return {
    ending: kind.startsWith("video/mp4") ? "mp4" : "webm",
    stop: () => new Promise((resolve) => { r.addEventListener("stop", () => { off(); resolve(new Blob(parts, { type: kind.split(";")[0]! })); }); r.stop(); }),
    cancel: () => { if (r.state !== "inactive") r.stop(); off(); },
  };
}
