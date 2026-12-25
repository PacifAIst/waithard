// The shack to walk through: the first page, the loop of the game, and what one hears and sees in it.
import { Sound } from "./audio";
import { hear } from "./hear";
import { Input } from "./input";
import { onProgress } from "./load";
import { Figure } from "./person";
import { Match, camera, config, loadRules, people, short } from "./rules";
import { Stage } from "./stage";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const canvas = $<HTMLCanvasElement>("view"), go = $<HTMLButtonElement>("go"), cover = $("cover"), hint = $("hint"), speed = $("speed"), menu = $("menu");
const TICK = 1 / config.net.ticks_per_second;
const sound = new Sound();
const stage = new Stage(canvas);
const input = new Input(canvas, $("stick"), leave, $("wheel"));
const figures = new Map<string, Promise<Figure>>();
const here: (Figure | null)[] = [null, null];
let me = "manolo", match: Match | null = null, inside = false, ready = false;
type Two = [Float32Array, Float32Array];
let bodies: Two | null = null, before: Two | null = null;

// ---- the first page
const names = people.map((p) => {
  const b = document.createElement("button");
  b.id = `who-${p.id}`;
  const face = Object.assign(new Image(), { src: `models/faces/${p.id}.webp`, alt: "" });
  b.append(face, short(p));
  b.addEventListener("click", () => { me = p.id; mark(); void sound.play("chosen"); });
  return b;
});
$("who").append(...names);
function mark(): void {
  names.forEach((b, i) => b.setAttribute("aria-pressed", String(people[i]!.id === me)));
  const p = people.find((q) => q.id === me)!;
  $("skill").textContent = `${p.name}, ${p.age}. ${p.skill}: ${p.does}`;
}
mark();
for (const kind of ["pointerdown", "keydown"] as const) addEventListener(kind, () => { const first = !sound.awake; sound.wake(); if (first && !inside) void sound.music("title"); }, { capture: true });
document.addEventListener("click", (e) => { const b = (e.target as Element).closest("button"); if (b && !b.closest("#hear, #who") && b.id !== "go" && b.id !== "look") void sound.play("click"); });
$("mute").addEventListener("click", () => { const off = $("mute").getAttribute("aria-pressed") !== "true"; $("mute").setAttribute("aria-pressed", String(off)); $("mute").textContent = off ? "Sound is off" : "Sound is on"; sound.mute(off); });

// ---- the way through the menu. Each page has its song: the title and every waiting page one, and two for choosing
type Page = "title" | "setup" | "wait" | "hear";
const MODES = [
  { id: "practice", name: "Practice with CPU", song: "practice", short: "Alone, one round", about: "One round against the computer. The rival only stands there for now: how it plays comes in a later step." },
  { id: "quick", name: "Quick match", song: "practice", short: "With a friend, about 10 minutes", about: "Best of three. Items, lockers and wind come ten times faster." },
  { id: "competition", name: "Competition", song: "competition", short: "With a friend, for hours", about: "Best of three, and nothing is in a hurry. Bring snacks." },
] as const;
let mode: (typeof MODES)[number] = MODES[0];
function page(to: Page, song: string = "title"): void {
  for (const id of ["title", "setup", "wait", "hear"]) $(id).hidden = id !== to;
  cover.scrollTop = 0;
  void sound.music(song);
}
$("modes").append(...MODES.map((m) => {
  const b = document.createElement("button");
  b.id = `mode-${m.id}`;
  b.append(m.name, Object.assign(document.createElement("small"), { textContent: m.short }));
  b.addEventListener("click", () => { mode = m; $("mode").textContent = m.name; $("about").textContent = m.about; label(); page("setup", m.song); });
  return b;
}));
for (const b of document.querySelectorAll(".home")) b.addEventListener("click", () => { page("title"); });
const label = () => { if (ready) { go.disabled = false; go.textContent = mode.id === "practice" ? "Go into the shack" : "Make the link"; } };
const wait = (title: string, why: string) => { $("waiting").textContent = title; $("why").textContent = why; page("wait"); };
$("code").addEventListener("click", () => { wait("Enter your code", "This is where you type the code from your friend. The connection between two players isn't built yet, so no code works so far."); });
$("sounds").addEventListener("click", () => {
  $("hear").replaceChildren();
  hear($("hear"), sound, () => { void sound.play("back"); page("title"); });
  page("hear");
});
go.addEventListener("click", () => {
  if (mode.id === "practice") void enter(go);
  else { void sound.play("chosen"); wait("Waiting for your friend", "Here you will get a link and a code to send. The connection between two players isn't built yet, so there is no link so far."); }
});
$("look").addEventListener("click", () => { void enter($<HTMLButtonElement>("look")); });
menu.addEventListener("click", leave);

function figure(id: string): Promise<Figure> {
  let f = figures.get(id);
  if (!f) { f = Figure.get(id).then((p) => { p.lit(stage.room, 5.5); return p; }); figures.set(id, f); f.catch(() => figures.delete(id)); }
  return f;
}

async function enter(button: HTMLButtonElement): Promise<void> {
  const said = button.textContent;
  if (!ready) return;
  void sound.play("chosen");
  const locking = input.lock(); // has to be asked for during the click
  button.disabled = true;
  onProgress((n) => { button.textContent = `${Math.round(n * 100)}%`; });
  try {
    const other = me === "priya" ? "ye" : "priya";
    const both = await Promise.all([figure(me), figure(other)]);
    for (const f of here) if (f) stage.scene.remove(f.scene);
    both.forEach((f, i) => { here[i] = f; stage.scene.add(f.scene); });
    match?.free();
    match = new Match(both[0].size, both[1].size);
    bodies = [match.body(0), match.body(1)]; before = bodies;
    input.turn = Math.PI / 2; input.tilt = -0.12; input.on = true;
    inside = true; far = 9;
    cover.hidden = true; menu.hidden = speed.hidden = hint.hidden = false; $("say").hidden = !matchMedia("(pointer: coarse)").matches;
    void sound.music(null); void sound.weather(true); void sound.play("round_begins", undefined, 0.7);
    const locked = await locking, touch = matchMedia("(pointer: coarse)").matches;
    hint.textContent = touch ? "Left thumb walks, pushed far it runs. Right thumb looks." : locked ? "W A S D walks, Shift runs, the mouse looks, hold Q for emotes, Esc leaves." : "W A S D walks, Shift runs. Hold the mouse button and move it to look.";
    hint.style.opacity = "1"; setTimeout(() => { hint.style.opacity = "0"; }, 9000);
  } catch (error) {
    console.error(error);
    button.textContent = "That didn't load. Try again";
    button.disabled = false;
    return;
  } finally { onProgress(null); }
  button.textContent = said; button.disabled = false;
}
function leave(): void {
  if (!inside) return;
  inside = false;
  input.stop();
  cover.hidden = false; menu.hidden = speed.hidden = hint.hidden = $("say").hidden = true;
  void sound.weather(false); page("title");
}

// ---- the emotes
["Point", "Laugh", "Come here", "Angry", "Doze off"].forEach((name, i) => {
  const b = document.createElement("button"), a = (i / 5) * 2 * Math.PI;
  b.textContent = name;
  b.style.left = `${50 + 40 * Math.sin(a)}%`; b.style.top = `${50 - 40 * Math.cos(a)}%`;
  b.addEventListener("click", () => { input.say(i + 1); });
  $("wheel").append(b);
});
$("say").addEventListener("click", () => { input.open(!input.opened); });

// ---- somebody clicks on the logo
let clicks = 0;
$("logo").addEventListener("click", () => {
  void sound.play(++clicks % config.eggs.logo ? "hover" : "escaped");
  if (clicks % config.eggs.logo) return;
  const t = $("toast");
  t.textContent = "Go click yourself! :) Made in Jaén, Spain";
  t.hidden = false;
  setTimeout(() => { t.hidden = true; }, 6000);
});

// ---- how sharp the picture is. Slow computers get a softer one instead of a slow one
const SHARP = [Math.min(devicePixelRatio, 2), Math.min(devicePixelRatio, 1.5), 1, 0.8, 0.65].filter((v, i, a) => i === 0 || v < a[i - 1]!);
let sharp = 0, slow = 0;
const fit = () => { stage.size(innerWidth, innerHeight, SHARP[sharp]!); };
addEventListener("resize", fit);

// ---- the loop
let last = performance.now(), rest = 0, frames = 0, since = last, wood = 20, far = 0;
function loop(now: number): void {
  requestAnimationFrame(loop);
  const seconds = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (inside && match) { play(match, seconds); shackSounds(seconds); }
  else {
    const t = now / 1000 * 0.05; // the first page looks around in the empty shack
    stage.camera.position.set(3.1 * Math.cos(t), 1.75, 1.7 * Math.sin(t));
    stage.camera.lookAt(0, 0.35, 0);
  }
  stage.frame(seconds);
  frames++;
  if (now - since > 1000) {
    const fps = (frames * 1000) / (now - since);
    speed.textContent = `${Math.round(fps)} pictures per second`;
    slow = document.hidden || fps > 50 ? 0 : slow + 1;
    if (slow >= 3 && sharp < SHARP.length - 1) { sharp++; slow = 0; fit(); }
    frames = 0; since = now;
  }
}
const mix = (a: number, b: number, k: number) => a + (b - a) * k;
function play(m: Match, seconds: number): void {
  rest += seconds;
  const [ahead, side, run, turn] = input.keys();
  while (rest >= TICK) {
    rest -= TICK;
    m.press(0, ahead, side, run, turn, input.said());
    m.tick();
    before = bodies;
    bodies = [m.body(0), m.body(1)];
    bodies.forEach((b, who) => { if (b[5]) foot(b, who); });
  }
  const wild = m.wild();
  if (wild > stage.wild) void sound.play("lamp_wild", [0, 2, 0]);
  stage.wild = wild;
  const k = rest / TICK;
  here.forEach((f, i) => {
    const a = before![i]!, b = bodies![i]!;
    let face = b[2]! - a[2]!; face = a[2]! + Math.atan2(Math.sin(face), Math.cos(face)) * k;
    const stride = b[4]! < a[4]! ? mix(a[4]!, b[4]! + 1, k) % 1 : mix(a[4]!, b[4]!, k);
    f?.show(mix(a[0]!, b[0]!, k), mix(a[1]!, b[1]!, k), face, b[3]!, stride, seconds, b[6]!, b[7]!);
  });
  const x = mix(before![0][0]!, bodies![0][0]!, k), z = mix(before![0][1]!, bodies![0][1]!, k);
  const [cx, cy, cz, back] = camera(x, z, input.turn, input.tilt) as unknown as [number, number, number, number];
  // A wall pushes the camera at once, but it comes back softly. Closer is always free
  far = back < far ? back : Math.min(back, far + seconds * 5);
  const lx = Math.sin(input.turn) * Math.cos(input.tilt), ly = Math.sin(input.tilt), lz = Math.cos(input.turn) * Math.cos(input.tilt), nearer = back - far;
  stage.camera.position.set(cx + lx * nearer, cy + ly * nearer, cz + lz * nearer);
  stage.camera.rotation.set(input.tilt, input.turn + Math.PI, 0);
  const c = config.camera.closest;
  here[0]?.fade(far > c + 0.15 ? 1 : Math.max(0, Math.round(((far - c * 0.55) / (c * 0.45 + 0.15)) * 20) / 20));
  stage.clear(far);
  sound.listen(stage.camera.position.x, stage.camera.position.y, stage.camera.position.z, lx, ly, lz);
}
const CREAKS = [-3.15, -1.75, 1.75, 3.15];
function foot(b: Float32Array, who: number): void {
  const left = b[5] === 1 ? 0.1 : -0.1, x = b[0]! + left * Math.cos(b[2]!), z = b[1]! - left * Math.sin(b[2]!);
  void sound.step([x, 0.05, z], b[3]!);
  CREAKS.forEach((c, i) => { if (Math.abs(x - c) < 0.44 && Math.abs(z) < 0.10) void sound.play(`creak_${i + 1}`, [x, 0, z], 0.55 + 0.1 * who, 0.96 + Math.random() * 0.08); });
}
function shackSounds(seconds: number): void {
  wood -= seconds;
  if (wood > 0) return;
  wood = 18 + Math.random() * 40;
  void sound.play(Math.random() < 0.5 ? "shack_1" : "shack_2", [(Math.random() - 0.5) * 9, 2.4, (Math.random() - 0.5) * 5], 0.6, 0.85 + Math.random() * 0.3);
}

// ---- start
onProgress((n) => { go.textContent = `Opening the shack … ${Math.round(n * 100)}%`; });
try {
  await loadRules();
  fit();
  await stage.build();
  ready = true;
  label();
  requestAnimationFrame(loop);
} catch (error) {
  console.error(error);
  go.textContent = "The shack could not be opened. Reload the page";
} finally { onProgress(null); }
Object.assign(window, { shack: { stage, input, here, sound, tick: play, get match() { return match; } } });
