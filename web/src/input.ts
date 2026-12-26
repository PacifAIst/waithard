// Keys, mouse and fingers. Nothing here decides anything: it only says what is pressed.
import { NOTHING, type Offer } from "./offer";
import { config } from "./rules";
import { settings } from "./settings";

type Key = "up" | "down" | "left" | "right" | "run" | "use" | "grab" | "throw" | "stomp";
const CODES: Record<string, Key> = { KeyW: "up", ArrowUp: "up", KeyS: "down", ArrowDown: "down", KeyA: "left", ArrowLeft: "left", KeyD: "right", ArrowRight: "right", ShiftLeft: "run", ShiftRight: "run", KeyE: "use", KeyF: "grab", KeyR: "stomp", Space: "throw" };
const BITS: [Key, number][] = [["run", 1], ["use", 2], ["grab", 4], ["throw", 8], ["stomp", 16]];
const typing = () => /^(INPUT|TEXTAREA)$/.test(document.activeElement?.tagName ?? "");

export class Input {
  /** Where the camera looks, in radians. */
  turn = 0;
  tilt = -0.12;
  on = false;
  private readonly held = new Set<Key>();
  /** Pressed since the last time somebody asked, even if it is up again. */
  private readonly tapped = new Set<Key>();
  private emote = 0;
  private aim: [number, number] | null = null;
  private stick: { id: number; x: number; y: number; dx: number; dy: number } | null = null;
  private look: { id: number; x: number; y: number } | null = null;
  private locked = false;
  /** What a click does now. The match says it again in every tick. */
  private offer = NOTHING;
  private readonly clicked: [Key | null, Key | null] = [null, null];
  /** For how many ticks a click has been holding the hatch by itself, or null. */
  private holding: number | null = null;

  /** `menu` is called when somebody wants out of the game for a moment, and `extra` for the keys of talking. */
  constructor(private readonly canvas: HTMLCanvasElement, private readonly ring: HTMLElement, private readonly wheel: HTMLElement, private readonly menu: () => void, extra: (key: "chat" | "mic" | "camera") => void) {
    addEventListener("keydown", (e) => {
      if (!this.on || typing()) return;
      const k = CODES[e.code];
      if (k) { this.press(k, true); e.preventDefault(); }
      if (e.code === "KeyQ" && !e.repeat) this.open(true);
      if (e.code === "Escape" && !document.pointerLockElement) this.menu();
      const talk = { Enter: "chat", NumpadEnter: "chat", KeyM: "mic", KeyV: "camera" }[e.code] as "chat" | "mic" | "camera" | undefined;
      if (talk && !e.repeat) { extra(talk); e.preventDefault(); }
    });
    addEventListener("keyup", (e) => { const k = CODES[e.code]; if (k) this.press(k, false); if (e.code === "KeyQ" && this.aim) this.open(false); });
    addEventListener("blur", () => { this.held.clear(); });
    document.addEventListener("pointerlockchange", () => {
      const was = this.locked;
      this.locked = !!document.pointerLockElement;
      if (this.locked && !this.on) { document.exitPointerLock(); return; } // it came too late
      if (was && !this.locked && this.on && !typing()) this.menu(); // the browser takes the first Escape for itself
    });
    addEventListener("mousemove", (e) => { if (this.on && this.locked) this.move(e.movementX, e.movementY, 1); });
    addEventListener("mousedown", (e) => { if (this.on && this.locked && !this.aim) { if (e.button === 0) this.click(0, true); if (e.button === 2) this.click(1, true); } if (this.on && this.locked && e.button === 1) { this.open(true); e.preventDefault(); } });
    addEventListener("mouseup", (e) => { if (e.button === 0) this.click(0, false); if (e.button === 2) this.click(1, false); if (e.button === 1 && this.aim) this.open(false); });
    canvas.addEventListener("contextmenu", (e) => { e.preventDefault(); });
    canvas.addEventListener("pointerdown", (e) => {
      if (!this.on || this.locked) return;
      if (e.pointerType === "mouse") { void this.lock(); this.look = { id: e.pointerId, x: e.clientX, y: e.clientY }; this.hold(e.pointerId); return; }
      this.hold(e.pointerId);
      if (e.clientX < innerWidth * 0.45 && !this.stick) { this.stick = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 }; this.ring.hidden = false; this.ring.style.left = `${e.clientX}px`; this.ring.style.top = `${e.clientY}px`; this.knob(); }
      else if (!this.look) this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    });
    canvas.addEventListener("pointermove", (e) => {
      if (this.stick?.id === e.pointerId) { this.stick.dx = e.clientX - this.stick.x; this.stick.dy = e.clientY - this.stick.y; this.knob(); }
      else if (this.look?.id === e.pointerId && !this.locked) { this.move(e.clientX - this.look.x, e.clientY - this.look.y, 2.2); this.look.x = e.clientX; this.look.y = e.clientY; }
    });
    for (const name of ["pointerup", "pointercancel"] as const) canvas.addEventListener(name, (e) => {
      if (this.stick?.id === e.pointerId) { this.stick = null; this.ring.hidden = true; }
      if (this.look?.id === e.pointerId) this.look = null;
    });
  }

  /** A key, or a button on the screen of a phone. */
  press(k: Key, down: boolean): void { if (down) { this.held.add(k); if (this.on) this.tapped.add(k); } else this.held.delete(k); }

  /** The left button of the mouse, or the big one on a phone: 0. The right one, or the small one: 1. */
  click(which: 0 | 1, down: boolean): void {
    if (!down) { const k = this.clicked[which]; this.clicked[which] = null; if (k) this.press(k, false); return; }
    if (which === 0 && this.holding !== null) { this.holding = null; this.press("use", false); return; }
    const k = which === 0 ? this.offer.main : this.offer.side;
    if (!k) return;
    this.press(k, true);
    if (k === "use" && this.offer.holds) this.holding = 0; else this.clicked[which] = k;
  }
  /** What is possible now. */
  offers(o: Offer): void {
    this.offer = o;
    if (this.holding === null) return;
    // The hatch is no longer in one's hands
    if (!o.busy && this.holding > 12) { this.holding = null; this.press("use", false); } else this.holding = o.busy ? 13 : this.holding + 1;
  }

  /** Whoever lets go outside of the window is noticed too. A mouse that is locked can't be held, and needn't be. */
  private hold(id: number): void { try { this.canvas.setPointerCapture(id); } catch { /* it is locked */ } }
  /** Hides the mouse and gives it to the camera. Where that is forbidden, one looks around by dragging. */
  async lock(): Promise<boolean> {
    if (document.pointerLockElement) return true;
    try { await this.canvas.requestPointerLock(); return true; } catch { return false; }
  }

  private knob(): void { const s = this.stick!, k = Math.min(1, 46 / Math.max(1, Math.hypot(s.dx, s.dy))); (this.ring.firstElementChild as HTMLElement).style.transform = `translate(${s.dx * k}px, ${s.dy * k}px)`; }

  /** The emotes stand in a circle. The mouse, or a finger, chooses one. */
  open(on: boolean): void {
    if (!on && this.aim) { const i = this.chosen(); if (i) this.emote = i; }
    this.aim = on ? [0, 0] : null;
    this.wheel.hidden = !on;
    this.mark();
  }
  get opened(): boolean { return this.aim !== null; }
  say(i: number): void { this.emote = i; this.aim = null; this.wheel.hidden = true; }
  private chosen(): number {
    const [x, y] = this.aim ?? [0, 0], n = this.wheel.querySelectorAll("button").length;
    return Math.hypot(x, y) < 24 ? 0 : (Math.round((Math.atan2(x, -y) / (2 * Math.PI)) * n + n) % n) + 1;
  }
  private mark(): void { const c = this.chosen(); this.wheel.querySelectorAll("button").forEach((b, i) => { b.setAttribute("aria-pressed", String(i + 1 === c)); }); }

  private move(dx: number, dy: number, k: number): void {
    if (this.aim) { // while the wheel is open, the camera stands still
      this.aim[0] += dx; this.aim[1] += dy;
      const far = Math.hypot(...this.aim); if (far > 90) { this.aim[0] *= 90 / far; this.aim[1] *= 90 / far; }
      this.mark();
      return;
    }
    const c = config.camera, deg = Math.PI / 180, fast = c.mouse * k * deg * settings.mouse;
    this.turn = (this.turn - dx * fast) % (2 * Math.PI);
    this.tilt = Math.min(c.up * deg, Math.max(-c.down * deg, this.tilt - dy * fast));
  }

  /** Lets go of every key, because the hands are busy with something else. */
  release(): void { this.held.clear(); this.tapped.clear(); this.holding = null; }

  /** Hands off. The game goes on without keys. */
  stop(): void {
    this.on = false; this.release(); this.offer = NOTHING; this.aim = null; this.emote = 0; this.wheel.hidden = true; this.stick = this.look = null; this.ring.hidden = true;
    if (document.pointerLockElement) document.exitPointerLock();
  }

  /** ahead, side, buttons, emote, turn and tilt, as the rules want them. */
  keys(): [number, number, number, number, number, number] {
    let ahead = Number(this.held.has("up")) - Number(this.held.has("down")), side = Number(this.held.has("right")) - Number(this.held.has("left")), run = false;
    if (this.stick) {
      const { dx, dy } = this.stick, far = Math.hypot(dx, dy);
      if (far > 12) { const a = Math.round(Math.atan2(dx, -dy) / (Math.PI / 4)); ahead = [1, 1, 0, -1, -1, -1, 0, 1][(a + 8) % 8]!; side = [0, 1, 1, 1, 0, -1, -1, -1][(a + 8) % 8]!; run = far > 58; }
    }
    let buttons = run ? 1 : 0;
    for (const [k, bit] of BITS) if (this.held.has(k) || this.tapped.has(k)) buttons |= bit;
    this.tapped.clear();
    const emote = this.emote, all = 65536 / (2 * Math.PI);
    this.emote = 0;
    return [ahead, side, buttons, emote, Math.round(this.turn * all) & 65535, Math.round(this.tilt * all)];
  }
}
