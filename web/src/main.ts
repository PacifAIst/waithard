// Where everything starts: loads the shack, stands the chosen person under the lamp, and begins and ends matches.
import { MathUtils, Vector3 } from "three";
import { Sound } from "./audio";
import { Play, type Setup } from "./game";
import { Hud } from "./hud";
import { icon } from "./icons";
import { Input } from "./input";
import { onProgress } from "./load";
import { Menu } from "./menu";
import { bits } from "./perks";
import { Figure } from "./person";
import { config, cpuPerks, loadRules, people, short } from "./rules";
import { settings } from "./settings";
import { Stage } from "./stage";
import type { State } from "./state";
import { World } from "./world";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const canvas = $<HTMLCanvasElement>("view"), narrow = matchMedia("(max-aspect-ratio: 1/1)");
const sound = new Sound(), stage = new Stage(canvas), hud = new Hud(canvas);
const input = new Input(canvas, $("stick"), $("wheel"), () => { if (play && !menu.open) menu.settings(leave); });
let world: World | null = null, play: Play | null = null, ready = false, starting = false;

const menu: Menu = new Menu(sound, {
  person: (id) => { void stand(id, true); },
  lobby: () => { label(); void stand(settings.person); },
  title: () => { home(); },
  go: () => { void go(); },
  again: () => { tidy(); menu.enter(menu.mode); },
  code: () => { menu.toast("Codes will work as soon as two players can meet. That comes next"); },
  sheet: (open) => { if (!play) return; if (open) input.stop(); else { input.on = true; void input.lock(); } },
});

// ---- people. Each file is loaded once
const figures = new Map<string, Promise<Figure>>();
function figure(id: string): Promise<Figure> {
  let f = figures.get(id);
  if (!f) { f = Figure.get(id).then((p) => { p.lit(stage.room, 5.5); return p; }); figures.set(id, f); f.catch(() => figures.delete(id)); }
  return f;
}
const index = (id: string) => Math.max(0, people.findIndex((p) => p.id === id));

// ---- the menu: somebody stands under the lamp and waits
let here: Figure | null = null, other: Figure | null = null, wanted = "", spin = 0, pushed = 0, said = 0, since = 0, theirs = 0;
async function stand(id: string, greets = false): Promise<void> {
  wanted = id;
  if (!ready) return;
  const button = $(`who-${id}`);
  let f: Figure;
  if (!figures.has(id)) { button.classList.add("getting"); onProgress((n) => { button.style.setProperty("--got", String(n)); }); }
  try { f = await figure(id); } catch (error) { console.error(error); return; } finally { button.classList.remove("getting"); onProgress(null); }
  if (wanted !== id || play || here === f) { if (here === f && greets) greet(); return; }
  alone();
  here = f;
  stage.scene.add(f.scene);
  f.scene.position.set(0, 0, SPOT); f.scene.rotation.y = 0; f.scene.visible = true; f.fade(1);
  spin = 0;
  if (greets) greet();
}
const greet = () => { said = 1 + Math.floor(Math.random() * 4); since = 0; };
/** Nobody is there any more. */
function alone(): void { for (const f of [here, other]) f?.scene.removeFromParent(); here = other = null; }
canvas.addEventListener("pointerdown", (e) => { if (menu.page) { pushed = e.clientX; canvas.setPointerCapture(e.pointerId); } });
canvas.addEventListener("pointermove", (e) => { if (menu.page && e.buttons) { spin += (e.clientX - pushed) * 0.011; pushed = e.clientX; } });

const SPOT = -0.78, eye = new Vector3(-0.2, 1.42, 2.36), at = new Vector3(-0.9, 1.02, SPOT);
const toEye = new Vector3(), toAt = new Vector3();
function booth(seconds: number, now: number): void {
  const cam = stage.camera, t = now / 1000, page = menu.page;
  if (narrow.matches) { toEye.set(0, 1.5, 2.42); toAt.set(0, page === "title" ? 1.5 : 0.62, SPOT); }
  else if (page === "title") { toEye.set(-0.25, 1.46, 2.40); toAt.set(-1.02, 1.02, SPOT); }
  else if (page === "results") { toEye.set(-0.1, 1.42, 2.40); toAt.set(-0.96, 1.0, SPOT); }
  else { toEye.set(0.02, 1.40, 2.30); toAt.set(0.03, 0.90, SPOT); }
  const k = 1 - Math.exp(-seconds * 3.2);
  eye.lerp(toEye, k); at.lerp(toAt, k);
  cam.position.set(eye.x + 0.025 * Math.sin(t * 0.43), eye.y + 0.018 * Math.sin(t * 0.61), eye.z);
  cam.lookAt(at);
  const fov = narrow.matches ? 48 : 37;
  if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = fov; cam.updateProjectionMatrix(); }
  stage.dim = 0.5; stage.soft.intensity = 4.2; stage.soft.position.set(0.85, 1.62, 1.5);
  if (here) {
    since += seconds;
    here.scene.rotation.y += Math.atan2(Math.sin(spin - here.scene.rotation.y), Math.cos(spin - here.scene.rotation.y)) * Math.min(1, seconds * 9);
    if (said && said !== 5 && since > [0, config.emotes.point, config.emotes.laugh, config.emotes.come, config.emotes.angry][said]!) said = 0;
    here.poses(seconds, said, since);
  }
  if (other) { theirs += seconds; other.poses(seconds, 5, theirs); }
}

// ---- into a match and out of it
const label = () => { if (menu.mode.friend) menu.label("Make the link", "go", ready); else menu.label(ready ? "Start" : "Loading", "go", ready); };
async function go(): Promise<void> {
  if (!ready || starting) return;
  if (menu.mode.friend) { sound.play("no"); menu.toast("Two players can't meet yet: that part comes next. Try Practice"); return; }
  sound.play("chosen");
  const locked = input.lock(); // has to be asked for during the click
  starting = true;
  menu.label("Loading", "go", false);
  onProgress((n) => { menu.progress(n); });
  try {
    const me = index(settings.person), rest = people.map((_, i) => i).filter((i) => i !== me), rival = rest[Math.floor(Math.random() * rest.length)]!, seed = Math.floor(Math.random() * 2 ** 32);
    const setup: Setup = { mode: settings.long ? 3 : 1, minutes: 0, seed, people: [me, rival], perks: [bits(settings.perks), cpuPerks(seed)], cpu: settings.level };
    await begin(setup, 0);
    void locked;
  } catch (error) { console.error(error); menu.toast("That didn't load. Try again"); if (document.pointerLockElement) document.exitPointerLock(); }
  finally { onProgress(null); starting = false; menu.progress(0); label(); }
}
async function begin(setup: Setup, me: 0 | 1): Promise<void> {
  const both = await Promise.all(setup.people.map((i) => figure(people[i]!.id))) as [Figure, Figure];
  world ??= await World.get(stage);
  alone();
  for (const f of both) stage.scene.add(f.scene);
  stage.soft.intensity = 0; stage.dim = 1;
  menu.show(null);
  void sound.music(null);
  hud.begin(setup, me);
  input.on = true;
  play = new Play(setup, me, stage, world, both, input, sound, hud, (s) => { ended(s); });
  if (narrow.matches && matchMedia("(pointer: coarse)").matches) menu.toast("Hold your phone sideways, and you will see more");
}
function ended(s: State): void {
  const p = play!, me = p.me, ids = [p.setup.people[me], p.setup.people[1 - me]!].map((i) => people[i]!.id) as [string, string];
  input.stop(); menu.close();
  const won = s.won === me;
  menu.verdict(s, me, ids, ids.map((id) => short(people[index(id)]!)) as [string, string], s.tick / config.net.ticks_per_second);
  stop();
  menu.show("results", "end");
  sound.play(won ? "splash_won" : "splash_lost");
  // Whoever is out laughs, and the other one has fallen asleep
  void Promise.all(ids.map(figure)).then(([a, b]) => {
    if (menu.page !== "results") return;
    alone();
    here = won ? a! : b!; other = won ? b! : a!;
    here.scene.position.set(-0.12, 0, SPOT + 0.2); other.scene.position.set(0.72, 0, SPOT - 0.45);
    for (const f of [here, other]) { f.fade(1); f.scene.visible = true; stage.scene.add(f.scene); }
    here.scene.rotation.y = 0.1; other.scene.rotation.y = -0.35; spin = 0.1; said = 2; since = theirs = 0;
  });
}
/** The match is over, and the shack is empty. */
function stop(): void {
  if (!play) return;
  const p = play;
  play = null;
  p.end(); hud.end(); input.stop();
  for (const i of p.setup.people) void figure(people[i]!.id).then((f) => { if (here !== f && other !== f) f.scene.removeFromParent(); });
}
function tidy(): void { stop(); alone(); }
function home(): void { tidy(); menu.show("title", "title"); void stand(settings.person); }
function leave(): void {
  if (!play) return;
  const p = play;
  p.match.leaves(p.me);
  ended(JSON.parse(p.match.show(p.me)) as State);
}

// ---- the emotes, and the buttons on a phone
["Point", "Laugh", "Come here", "Angry", "Doze off"].forEach((name, i) => {
  const b = document.createElement("button"), a = (i / 5) * 2 * Math.PI;
  b.textContent = name; b.dataset.quiet = "1";
  b.style.left = `${50 + 41 * Math.sin(a)}%`; b.style.top = `${50 - 41 * Math.cos(a)}%`;
  b.addEventListener("click", () => { input.say(i + 1); });
  $("wheel").append(b);
});
for (const b of document.querySelectorAll<HTMLElement>("#touch [data-key]")) {
  const k = b.dataset.key as "use" | "grab" | "throw";
  b.addEventListener("pointerdown", (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); input.press(k, true); });
  for (const up of ["pointerup", "pointercancel"]) b.addEventListener(up, () => { input.press(k, false); });
}
$("say").addEventListener("click", () => { input.open(!input.opened); });
$("menu").addEventListener("click", () => { menu.settings(leave); });
for (const kind of ["pointerdown", "keydown"] as const) addEventListener(kind, () => { const first = !sound.awake; sound.wake(); if (first && menu.page) void sound.music(menu.page === "lobby" ? menu.mode.song : menu.page === "results" ? "end" : "title"); }, { capture: true });

// ---- how sharp the picture is. Slow computers get a softer one instead of a slow one
const SHARP = [Math.min(devicePixelRatio, 2), Math.min(devicePixelRatio, 1.5), 1, 0.8, 0.65].filter((v, i, a) => i === 0 || v < a[i - 1]!);
let sharp = 0, slow = 0;
const fit = () => { stage.size(innerWidth, innerHeight, SHARP[sharp]!); };
addEventListener("resize", fit);

let last = performance.now(), frames = 0, counted = last;
function loop(now: number): void {
  requestAnimationFrame(loop);
  const seconds = Math.min(0.1, (now - last) / 1000);
  last = now;
  step(seconds, now);
  frames++;
  if (now - counted > 1000) {
    const fps = (frames * 1000) / (now - counted);
    slow = document.hidden || fps > 50 ? 0 : slow + 1;
    if (slow >= 3 && sharp < SHARP.length - 1) { sharp++; slow = 0; fit(); }
    frames = 0; counted = now;
  }
}
function step(seconds: number, now: number): void {
  if (play) play.frame(seconds); else booth(seconds, now);
  stage.frame(seconds);
}

// ---- start
menu.show("title");
label();
onProgress((n) => { menu.progress(n); });
try {
  await loadRules();
  fit();
  await Promise.all([stage.build(), document.fonts.ready]);
  ready = true;
  await stand(settings.person);
  document.body.classList.remove("loading");
  requestAnimationFrame(loop);
} catch (error) {
  console.error(error);
  menu.toast("The shack could not be opened. Reload the page", 60_000);
} finally { onProgress(null); menu.progress(0); label(); }
void MathUtils; void icon;
Object.assign(window, { shack: { stage, input, sound, menu, step, get play() { return play; }, get world() { return world; }, begin, ended } });
