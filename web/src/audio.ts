// Everything one hears. Songs and rain are loops that fit into themselves anywhere, see sound/make.py.
import lengths from "../sounds/loops.json";
import { config, sounds } from "./rules";
import { settings, watch } from "./settings";

/** How long each loop is, in seconds. sound/take.py keeps the list. */
const LOOPS: Record<string, number> = lengths;
const STEPS = 16, STEP_ROOM = 0.5;

type Loop = { node: AudioBufferSourceNode; gain: GainNode; name: string; panner?: PannerNode };
export type Place = readonly [number, number, number];

export class Sound {
  private context: AudioContext | null = null;
  private all!: GainNode;
  private songs!: GainNode;
  private effects!: GainNode;
  /** All effects before the slider in the settings, for clips. */
  private raw!: GainNode;
  private readonly got = new Map<string, Promise<AudioBuffer>>();
  private song: Loop | null = null;
  private readonly going = new Map<string, Promise<Loop> | Loop>();
  private stepsStart = 0;
  private last = -1;

  private quiet = 1;

  constructor() { watch(() => { this.level(); }); }

  /** Whether one can hear anything. Browsers allow that only after the first click or key, and `woke` is told. */
  awake = false;
  woke = (): void => {};
  wake(): void {
    this.prepare();
    if (this.context!.state !== "running") void this.context!.resume();
    this.up();
  }
  private up(): void { if (!this.awake) { this.awake = true; this.woke(); } }
  /** Before that click. A song that is asked for from here on waits, and starts together with it. */
  prepare(): void {
    if (this.context) return;
    const c = this.context = new AudioContext({ latencyHint: "interactive" });
    this.all = c.createGain(); this.songs = c.createGain(); this.effects = c.createGain(); this.raw = c.createGain();
    const limit = c.createDynamicsCompressor(); // two loud things at once don't crackle
    limit.threshold.value = -6; limit.ratio.value = 12; limit.attack.value = 0.002; limit.release.value = 0.12; limit.knee.value = 4;
    this.songs.connect(this.all); this.raw.connect(this.effects).connect(this.all);
    this.all.connect(limit).connect(c.destination);
    this.level();
    c.addEventListener("statechange", () => { if (c.state === "running") this.up(); }); // some pages may at once, and the Android app
  }
  get playing(): string | null { return this.song?.name ?? null; }
  has(name: string): boolean { return sounds.includes(name); }

  private level(): void {
    if (!this.context) return;
    const t = this.context.currentTime;
    this.all.gain.setTargetAtTime(settings.silent ? 0 : 1, t, 0.04);
    this.songs.gain.setTargetAtTime(settings.music * this.quiet, t, 0.15);
    this.effects.gain.setTargetAtTime(settings.effects, t, 0.04);
  }

  /** Songs make room while people talk. */
  duck(on: boolean): void { const q = on ? config.sound.while_talking : 1; if (q !== this.quiet) { this.quiet = q; this.level(); } }
  /** What the shack sounds like, for a clip. No songs, and no voices: those never come through here. */
  tap(): { stream: MediaStream; end: () => void } | null {
    if (!this.context) return null;
    const c = this.context, limit = c.createDynamicsCompressor(), to = c.createMediaStreamDestination();
    limit.threshold.value = -6; limit.ratio.value = 12; limit.attack.value = 0.002; limit.release.value = 0.12;
    this.raw.connect(limit).connect(to);
    return { stream: to.stream, end: () => { this.raw.disconnect(limit); limit.disconnect(); } };
  }
  /** Tells how loud a voice is, from 0 to 1. Plays nothing. */
  meter(voice: MediaStream): (() => number) | null {
    if (!this.context || !voice.getAudioTracks().length) return null;
    const from = this.context.createMediaStreamSource(voice), ear = this.context.createAnalyser(), wave = new Float32Array(512);
    ear.fftSize = 512; from.connect(ear);
    return () => { ear.getFloatTimeDomainData(wave); let sum = 0; for (const w of wave) sum += w * w; return Math.sqrt(sum / wave.length); };
  }

  load(name: string): Promise<AudioBuffer> {
    let p = this.got.get(name);
    if (!p) {
      p = (async () => {
        const r = await fetch(`sounds/${name}.mp3`);
        if (!r.ok) throw new Error(`${name}: ${r.status}`);
        return this.context!.decodeAudioData(await r.arrayBuffer());
      })();
      this.got.set(name, p);
      p.catch(() => this.got.delete(name));
    }
    return p;
  }

  private async loop(name: string, loud: number, at = 0, place?: Place): Promise<Loop> {
    const buffer = await this.load(name), c = this.context!, long = LOOPS[name]!;
    const node = c.createBufferSource(), gain = c.createGain();
    node.buffer = buffer; node.loop = true;
    node.loopStart = 0.5; node.loopEnd = 0.5 + long; // any stretch of the right length fits
    gain.gain.value = 0;
    gain.gain.setTargetAtTime(loud, c.currentTime, config.sound.fade / 3);
    node.connect(gain);
    const song = name in { title: 0, practice: 0, competition: 0, end: 0 }, panner = place && this.panner(place);
    if (panner) gain.connect(panner).connect(this.raw); else gain.connect(song ? this.songs : this.raw);
    node.start(0, 0.5 + 0.5 + (at % long)); // the song itself begins one second into the file
    return { node, gain, name, panner };
  }
  private stop(l: Loop | null): void {
    if (!l || !this.context) return;
    l.gain.gain.cancelScheduledValues(this.context.currentTime);
    l.gain.gain.setTargetAtTime(0, this.context.currentTime, config.sound.fade / 3);
    l.node.stop(this.context.currentTime + config.sound.fade * 2);
  }

  private wish: string | null = null;
  /** Changes to another song, or to silence. `at` is where in the song it starts, in seconds. */
  async music(name: string | null, at = 0): Promise<void> {
    if (!this.context || (this.song?.name === name && at === 0)) return;
    this.wish = name;
    const next = name ? await this.loop(name, config.sound.music, at) : null;
    if (this.wish !== name) { this.stop(next); return; } // somebody was faster
    this.stop(this.song);
    this.song = next;
  }

  /** A loop that goes on for as long as something is so: rain, the open hatch, somebody's breath. */
  keep(name: string, on: boolean, loud = 1, place?: Place): void {
    if (!this.context || !this.has(name)) return;
    const now = this.going.get(name);
    if (!on) {
      if (now) { this.going.delete(name); void Promise.resolve(now).then((l) => { this.stop(l); }); }
      return;
    }
    if (!now) {
      const p = this.loop(name, loud, 0, place);
      this.going.set(name, p);
      p.then((l) => { if (this.going.get(name) === p) this.going.set(name, l); }, () => this.going.delete(name));
    } else if (!(now instanceof Promise)) {
      now.gain.gain.setTargetAtTime(loud, this.context.currentTime, 0.1);
      if (place && now.panner) { now.panner.positionX.value = place[0]; now.panner.positionY.value = place[1]; now.panner.positionZ.value = place[2]; }
    }
  }
  /** Ends all of them. */
  still(): void { for (const name of [...this.going.keys()]) this.keep(name, false); }

  /** An effect, everywhere or at a place in the cabin. Calling the answer stops it. A sound that isn't there yet is silent. */
  play(name: string, at?: Place, loud = 1, pitch = 1): () => void {
    if (!this.awake || !this.has(name)) return () => {};
    let node: AudioBufferSourceNode | null = null, gain: GainNode | null = null, over = false;
    void this.load(name).then((buffer) => {
      if (over) return;
      const c = this.context!;
      node = c.createBufferSource(); gain = c.createGain();
      node.buffer = buffer; node.playbackRate.value = pitch; gain.gain.value = loud * config.sound.effects;
      node.connect(gain);
      this.out(gain, at);
      if (name in LOOPS) node.start(0, 0.5, LOOPS[name]! / 2); else node.start(0, first(buffer));
    }, () => {});
    return () => {
      over = true;
      if (!node || !gain) return;
      gain.gain.setTargetAtTime(0, this.context!.currentTime, 0.03);
      node.stop(this.context!.currentTime + 0.2);
    };
  }

  /** One foot. Never the same recording twice in a row, and never quite the same pitch. */
  async step(at: Place, pace: number): Promise<void> {
    if (!this.context || !this.awake) return;
    const buffer = await this.load("steps"), c = this.context;
    if (!this.stepsStart) this.stepsStart = first(buffer, 0.004) + 1e-6;
    let i = this.last;
    while (i === this.last) i = Math.floor(Math.random() * STEPS);
    this.last = i;
    const node = c.createBufferSource(), gain = c.createGain(), any = () => Math.random() * 2 - 1;
    node.buffer = buffer;
    node.playbackRate.value = 1 + any() * config.steps.pitch;
    const hard = 0.75 + 0.45 * Math.min(1, Math.max(0, (pace - config.move.walk) / (config.move.run - config.move.walk)));
    gain.gain.value = config.sound.steps * hard * (1 + any() * config.steps.loudness);
    node.connect(gain);
    this.out(gain, at);
    node.start(0, Math.max(0, this.stepsStart + i * STEP_ROOM - 0.004), STEP_ROOM - 0.06);
  }

  private panner(at: Place): PannerNode {
    return new PannerNode(this.context!, { panningModel: "HRTF", distanceModel: "inverse", refDistance: 2.2, rolloffFactor: 1.1, positionX: at[0], positionY: at[1], positionZ: at[2] });
  }
  private out(from: AudioNode, at?: Place): void {
    if (at) from.connect(this.panner(at)).connect(this.raw); else from.connect(this.raw);
  }
  /** The ears are where the camera is. */
  listen(x: number, y: number, z: number, fx: number, fy: number, fz: number): void {
    const l = this.context?.listener;
    if (!l) return;
    if (l.positionX) { l.positionX.value = x; l.positionY.value = y; l.positionZ.value = z; l.forwardX.value = fx; l.forwardY.value = fy; l.forwardZ.value = fz; }
    else { l.setPosition(x, y, z); l.setOrientation(fx, fy, fz, 0, 1, 0); } // Firefox
  }
}

/** Where a sound really begins. Some browsers leave the silence in that MP3 adds. */
function first(b: AudioBuffer, least = 0.002): number {
  const a = b.getChannelData(0);
  for (let i = 0; i < a.length; i++) if (Math.abs(a[i]!) > least) return Math.max(0, i / b.sampleRate - 0.001);
  return 0;
}
