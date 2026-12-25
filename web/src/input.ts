// Keys, mouse and fingers. Nothing here decides anything: it only says what is pressed.
import { config } from "./rules";

const CODES: Record<string, "up" | "down" | "left" | "right" | "run"> = { KeyW: "up", KeyS: "down", KeyA: "left", KeyD: "right", ShiftLeft: "run" };

export class Input {
  /** Where the camera looks, in radians. */
  turn = 0;
  tilt = -0.12;
  on = false;
  private readonly held = new Set<string>();
  private emote = 0;
  private aim: [number, number] | null = null;
  private stick: { id: number; x: number; y: number; dx: number; dy: number } | null = null;
  private look: { id: number; x: number; y: number } | null = null;

  constructor(private readonly canvas: HTMLCanvasElement, private readonly ring: HTMLElement, private readonly leave: () => void, private readonly wheel: HTMLElement) {
    addEventListener("keydown", (e) => {
      const k = CODES[e.code];
      if (k && this.on) { this.held.add(k); e.preventDefault(); }
      if (e.code === "KeyQ" && this.on && !e.repeat) this.open(true);
      if (e.code === "Escape" && this.on && !document.pointerLockElement) this.leave();
    });
    addEventListener("keyup", (e) => { const k = CODES[e.code]; if (k) this.held.delete(k); if (e.code === "KeyQ" && this.aim) this.open(false); });
    addEventListener("blur", () => { this.held.clear(); });
    document.addEventListener("pointerlockchange", () => { if (!document.pointerLockElement && this.on && this.locked) { this.locked = false; this.leave(); } else this.locked = !!document.pointerLockElement; });
    addEventListener("mousemove", (e) => { if (this.on && document.pointerLockElement) this.move(e.movementX, e.movementY, 1); });
    canvas.addEventListener("pointerdown", (e) => {
      if (!this.on) return;
      if (e.pointerType === "mouse") { void this.lock(); this.look = { id: e.pointerId, x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); return; }
      canvas.setPointerCapture(e.pointerId);
      if (e.clientX < innerWidth * 0.45 && !this.stick) { this.stick = { id: e.pointerId, x: e.clientX, y: e.clientY, dx: 0, dy: 0 }; this.ring.hidden = false; this.ring.style.left = `${e.clientX}px`; this.ring.style.top = `${e.clientY}px`; this.knob(); }
      else if (!this.look) this.look = { id: e.pointerId, x: e.clientX, y: e.clientY };
    });
    canvas.addEventListener("pointermove", (e) => {
      if (this.stick?.id === e.pointerId) { this.stick.dx = e.clientX - this.stick.x; this.stick.dy = e.clientY - this.stick.y; this.knob(); }
      else if (this.look?.id === e.pointerId && !document.pointerLockElement) { this.move(e.clientX - this.look.x, e.clientY - this.look.y, 2.2); this.look.x = e.clientX; this.look.y = e.clientY; }
    });
    for (const name of ["pointerup", "pointercancel"] as const) canvas.addEventListener(name, (e) => {
      if (this.stick?.id === e.pointerId) { this.stick = null; this.ring.hidden = true; }
      if (this.look?.id === e.pointerId) this.look = null;
    });
  }
  private locked = false;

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
    const [x, y] = this.aim ?? [0, 0], n = this.wheel.children.length;
    return Math.hypot(x, y) < 24 ? 0 : (Math.round((Math.atan2(x, -y) / (2 * Math.PI)) * n + n) % n) + 1;
  }
  private mark(): void { const c = this.chosen(); [...this.wheel.children].forEach((b, i) => b.setAttribute("aria-pressed", String(i + 1 === c))); }
  /** The emote that was chosen since the last time somebody asked. */
  said(): number { const e = this.emote; this.emote = 0; return e; }

  private move(dx: number, dy: number, k: number): void {
    if (this.aim) { // while the wheel is open, the camera stands still
      this.aim[0] += dx; this.aim[1] += dy;
      const far = Math.hypot(...this.aim); if (far > 90) { this.aim[0] *= 90 / far; this.aim[1] *= 90 / far; }
      this.mark();
      return;
    }
    const c = config.camera, deg = Math.PI / 180;
    this.turn = (this.turn - dx * c.mouse * k * deg) % (2 * Math.PI);
    this.tilt = Math.min(c.up * deg, Math.max(-c.down * deg, this.tilt - dy * c.mouse * k * deg));
  }

  stop(): void { this.on = false; this.held.clear(); this.aim = null; this.emote = 0; this.wheel.hidden = true; this.stick = this.look = null; this.ring.hidden = true; if (document.pointerLockElement) document.exitPointerLock(); }

  /** ahead, side, run, and the direction as the rules want it. */
  keys(): [number, number, boolean, number] {
    let ahead = Number(this.held.has("up")) - Number(this.held.has("down")), side = Number(this.held.has("right")) - Number(this.held.has("left")), run = this.held.has("run");
    if (this.stick) {
      const { dx, dy } = this.stick, far = Math.hypot(dx, dy);
      if (far > 12) { const a = Math.round(Math.atan2(dx, -dy) / (Math.PI / 4)); ahead = [1, 1, 0, -1, -1, -1, 0, 1][(a + 8) % 8]!; side = [0, 1, 1, 1, 0, -1, -1, -1][(a + 8) % 8]!; run = far > 58; }
    }
    return [ahead, side, run, Math.round((this.turn / (2 * Math.PI)) * 65536) & 65535];
  }
}
