// The page with the clips of a match: choose one, watch it, save it.
import { t } from "./words";
import type { Sound } from "./audio";
import { type Film, Replay, type Tape, tape, title } from "./clip";
import { icon } from "./icons";
import { place } from "./load";
import type { Figure } from "./person";
import { app } from "./phone";
import { config, people } from "./rules";
import { settings } from "./settings";
import type { Stage } from "./stage";
import type { World } from "./world";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
/** What a clip needs from its match. */
export type Match = { films: Film[]; who: [number, number]; both: [Figure, Figure] };

export class Films {
  replay: Replay | null = null;
  private match: Match | null = null;
  private tape: Tape | null = null;
  private ear: { stream: MediaStream; end: () => void } | null = null;
  private wide = matchMedia("(pointer: coarse)").matches ? 720 : config.clip.size[0]!;
  private file: File | null = null;
  private slow = 0;
  private readonly logo = document.querySelector<HTMLImageElement>("#logo img")!;

  /** `closed` puts the results back on the screen. */
  constructor(private readonly stage: Stage, private readonly world: () => World, private readonly sound: Sound, private readonly say: (text: string) => void, private readonly closed: () => void) {
    $("clips").addEventListener("click", () => { this.open(); });
    $("reel-shut").innerHTML = `${icon("back")}Back`;
    $("reel-shut").addEventListener("click", () => { this.close(); });
    $("reel-share").innerHTML = `${icon("send")}${t("Share it")}`;
    $("reel-share").addEventListener("click", () => { if (this.file) void navigator.share({ files: [this.file], title: config.game.name }).catch(() => { /* changed their mind */ }); });
    $("reel-save").addEventListener("click", () => { if (this.tape) this.stop(); else this.save(); });
    addEventListener("keydown", (e) => { if (e.key === "Escape" && this.replay) { e.stopImmediatePropagation(); this.close(); } }, true);
    document.addEventListener("visibilitychange", () => { if (document.hidden && this.tape) { this.stop(); this.say(t("Stay here while your clip is made")); } });
  }

  /** The clips of the match that has just ended, the newest first. */
  offer(match: Match): void {
    this.match = { ...match, films: match.films.filter((f) => f.frames.length > 1.5 * config.clip.rate).reverse() };
    const n = this.match.films.length;
    $("clips").hidden = !n;
    $("clips").innerHTML = `${icon("clip")}${n === 1 ? t("Watch the clip") : t("Watch {0} clips", n)}`;
  }
  private open(): void {
    const m = this.match;
    if (!m?.films.length) return;
    $("films").replaceChildren(...m.films.map((f) => {
      const b = document.createElement("button"), img = document.createElement("img"), words = document.createElement("span"), what = document.createElement("b"), round = document.createElement("small");
      img.src = place(`faces/${people[m.who[f.who]!]!.id}.webp`); img.alt = "";
      what.textContent = title(f, m.who); round.textContent = t("Round {0}", f.round);
      words.append(what, round); b.append(img, words);
      b.addEventListener("click", () => { this.watch(f); });
      return b;
    }));
    $("reel").hidden = false;
    void this.sound.music(null);
    this.watch(m.films[0]!);
    $("reel-save").focus({ preventScroll: true });
  }
  private watch(film: Film): void {
    const m = this.match!;
    this.stop(); this.replay?.end(); this.file = null; this.slow = 0;
    this.replay = new Replay(film, m.who, this.stage, this.world(), m.both, this.sound, $<HTMLCanvasElement>("reel-view"), this.logo, location.protocol === "https:" && !location.host.includes("claude") ? location.host : "", this.wide);
    [...$("films").children].forEach((b, i) => { b.setAttribute("aria-pressed", String(m.films[i] === film)); });
    this.label();
  }
  close(): void {
    if (!this.replay) return;
    this.stop(); this.replay.end(); this.replay = null; this.file = null;
    $("reel").hidden = true;
    this.closed();
  }
  /** The match is long over. */
  forget(): void { this.close(); this.match = null; $("clips").hidden = true; }

  private label(): void {
    const b = $("reel-save");
    $("reel").classList.toggle("busy", this.tape !== null);
    b.innerHTML = this.tape ? `${icon("close")}<span>${t("Stop")}</span>` : this.file ? `${icon("check")}<span>${t("Saved")}</span>` : `${icon("save")}<span>${t("Save clip")}</span>`;
    b.style.setProperty("--got", "0");
    $("reel-share").hidden = !this.file || app !== null || !navigator.canShare?.({ files: [this.file] });
  }
  /** Plays it from the beginning, and records it meanwhile. */
  private save(): void {
    const r = this.replay!;
    this.ear = this.sound.tap();
    r.start();
    this.tape = tape(r.canvas, this.ear?.stream ?? null);
    if (!this.tape) { this.ear?.end(); this.ear = null; this.say(t("This browser can't make videos")); }
    this.label();
  }
  /** Ends a recording that isn't complete. */
  private stop(): void { this.tape?.cancel(); this.ear?.end(); this.tape = this.ear = null; this.label(); }
  private async done(): Promise<void> {
    const { tape, ear } = this, name = `${config.game.name} ${title(this.replay!.film, this.match!.who)}`.normalize("NFD").replace(/[\u0300-\u036f]/g, "").normalize("NFC").replace(/[^\p{L}\p{N} ]/gu, "").toLowerCase().replaceAll(" ", "-");
    if (!tape) return;
    this.tape = this.ear = null;
    const blob = await tape.stop(), file = new File([blob], `${name}.${tape.ending}`, { type: blob.type });
    ear?.end();
    if (!this.replay) return;
    if (app) { if (!await keep(file)) { this.say(t("There is no room for the clip on this phone")); this.label(); return; } this.say(t("Your clip is with the other videos of this phone")); } else {
      const a = document.createElement("a"), url = URL.createObjectURL(file);
      a.href = url; a.download = file.name; a.click();
      setTimeout(() => { URL.revokeObjectURL(url); }, 60_000);
    }
    this.sound.play("power_up");
    this.file = file; this.label();
  }

  /** Before the stage draws. */
  frame(seconds: number): void {
    const r = this.replay!;
    if (r.part >= 1) { if (this.tape) void this.done(); r.start(); }
    r.frame(seconds);
    if (this.tape) $("reel-save").style.setProperty("--got", String(r.part));
    // Slow computers get a smaller video
    this.slow = seconds > 1 / 22 ? this.slow + seconds : Math.max(0, this.slow - seconds);
    if (this.slow > 2.5 && this.wide > 540 && !this.tape) { this.wide = this.wide > 720 ? 720 : 540; this.watch(r.film); }
  }
  /** After it. */
  paint(from: HTMLCanvasElement): void { this.replay?.paint(from, settings.film); }
}

/** Hands a file over to the app, piece by piece. */
async function keep(file: File): Promise<boolean> {
  const n = app!.begin(file.name, file.type);
  if (n < 0) return false;
  const bytes = new Uint8Array(await file.arrayBuffer());
  for (let i = 0; i < bytes.length; i += 48_000) if (!app!.write(n, btoa(String.fromCharCode(...bytes.subarray(i, i + 48_000))))) return false;
  return app!.end(n);
}
