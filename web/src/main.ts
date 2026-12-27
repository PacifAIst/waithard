// Where everything starts: loads the shack, stands the chosen person under the lamp, and begins and ends matches.
import { plays, reshaped, shape } from "./shape";
import { t, translate } from "./words";
import { Vector3 } from "three";
import { Sound } from "./audio";
import { copy } from "./clipboard";
import { Films } from "./films";
import { Play, type Setup } from "./game";
import { Hud } from "./hud";
import { Input } from "./input";
import { onProgress } from "./load";
import { MODES, Menu } from "./menu";
import { address, online, readCode } from "./net";
import { bits } from "./perks";
import { Figure } from "./person";
import { app, busy } from "./phone";
import { Room, before } from "./room";
import { config, cpuPerks, loadRules, people, short } from "./rules";
import { settings, watch } from "./settings";
import { Stage } from "./stage";
import type { State } from "./state";
import { Talk } from "./talk";
import { World } from "./world";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const canvas = $<HTMLCanvasElement>("view"), fingers = matchMedia("(pointer: coarse)");
translate(document.body);
/** Without 3D there is no game, and whoever lacks it has to read why. */
function shack(): Stage {
  try { return new Stage(canvas); } catch (error) {
    $("toast").textContent = t("This browser can't show 3D. Turn on hardware acceleration in its settings, or try another browser");
    $("toast").hidden = false;
    document.body.className = "flat";
    throw error;
  }
}
const sound = new Sound(), stage = shack(), hud = new Hud(canvas);
const input = new Input(canvas, $("stick"), $("wheel"), () => { if (play && !menu.open) menu.settings(leave); }, (key) => { if (!play?.setup.friend) return; if (key === "chat") talk.write(true); else void talk[key](); });
let world: World | null = null, play: Play | null = null, ready = false, starting = false;

const menu: Menu = new Menu(sound, {
  person: (id) => { room.unready(); room.introduce(); void stand(id); },
  lobby: () => { void lobby(); },
  back: () => { label(); talk.move(false); room.go("lobby"); void stand(settings.person); },
  title: () => { home(); },
  go: () => { void (menu.mode.friend ? friendly() : practice()); },
  again: () => { tidy(); if (menu.mode.friend) back(); else menu.enter(menu.mode); },
  code: (text) => { const code = readCode(text); if (code) join(code); else { sound.play("no"); menu.toast(t("That code has a mistake in it. It looks like KRM-4T9-XWP")); } },
  sudden: (on) => { room.setSudden(on); },
  relay: () => { room.link = null; },
  sheet: (open) => { if (!play) return; if (open) input.stop(); else { input.on = true; void input.lock(); } },
});

// ---- people. Each file is loaded once, and once more if both are the same person
const figures = new Map<string, Promise<Figure>>();
function figure(id: string, twin = false): Promise<Figure> {
  const key = twin ? `${id} 2` : id;
  let f = figures.get(key);
  if (!f) { f = Figure.get(id).then((p) => { p.lit(stage.room, 5.5, twin); return p; }); figures.set(key, f); f.catch(() => figures.delete(key)); }
  return f;
}
/** Both, where the second one wears another colour if they are the same person. */
const pair = ([a, b]: readonly [string, string]): Promise<[Figure, Figure]> => Promise.all([figure(a), figure(b, a === b)]);
const index = (id: string) => Math.max(0, people.findIndex((p) => p.id === id));

// ---- the menu: somebody stands under the lamp and waits, and the friend beside them
let here: Figure | null = null, other: Figure | null = null, wanted = "", spin = 0, pushed = 0, said = 0, since = 0, theirs = 0;
async function stand(id: string): Promise<void> {
  const them = menu.page === "lobby" && menu.mode.friend ? room.them : null, now = `${id} ${them?.person ?? ""}`;
  wanted = now;
  if (!ready) return;
  const button = $(`who-${id}`);
  let f: Figure, g: Figure | null = null;
  if (!figures.has(id)) { button.classList.add("getting"); onProgress((n) => { button.style.setProperty("--got", String(n)); }); }
  try { f = await figure(id); if (them) g = await figure(them.person, them.person === id); } catch (error) { console.error(error); return; } finally { button.classList.remove("getting"); onProgress(null); }
  if (wanted !== now || play || starting) return;
  if (here !== f || other !== g) {
    alone();
    here = f; other = g;
    for (const p of [f, g]) if (p) { stage.scene.add(p.scene); p.scene.visible = true; p.fade(1); }
    f.scene.rotation.y = 0; spin = 0;
    said = 0;
  }
  f.scene.position.set(g ? -0.46 : 0, 0, SPOT);
  if (g) { g.scene.position.set(0.52, 0, SPOT - 0.12); g.scene.rotation.y = -0.22; }
}
/** Nobody is there any more. */
function alone(): void { for (const f of [here, other]) f?.scene.removeFromParent(); here = other = null; }
canvas.addEventListener("pointerdown", (e) => { if (menu.page) { pushed = e.clientX; canvas.setPointerCapture(e.pointerId); } });
canvas.addEventListener("pointermove", (e) => { if (menu.page && e.buttons) { spin += (e.clientX - pushed) * 0.011; pushed = e.clientX; } });

const SPOT = -0.78, eye = new Vector3(-0.2, 1.42, 2.36), at = new Vector3(-0.9, 1.02, SPOT);
const toEye = new Vector3(), toAt = new Vector3(), long = [0, config.emotes.point, config.emotes.laugh, config.emotes.come, config.emotes.angry];
function booth(seconds: number, now: number): void {
  const cam = stage.camera, sec = now / 1000, page = menu.page, two = page === "lobby" && other !== null;
  if (shape.tall) { toEye.set(0, 1.5, two ? 2.75 : 2.42); toAt.set(0, page === "title" ? 1.5 : 0.62, SPOT); }
  else if (page === "title") { toEye.set(-0.25, 1.46, 2.40); toAt.set(-1.02, 1.02, SPOT); }
  else if (page === "results") { toEye.set(-0.1, 1.42, 2.40); toAt.set(-0.96, 1.0, SPOT); }
  else if (two) { toEye.set(0.02, 1.42, 2.52); toAt.set(0.03, 0.88, SPOT); }
  else { toEye.set(0.02, 1.40, 2.30); toAt.set(0.03, 0.90, SPOT); }
  const k = 1 - Math.exp(-seconds * 3.2);
  eye.lerp(toEye, k); at.lerp(toAt, k);
  cam.position.set(eye.x + 0.025 * Math.sin(sec * 0.43), eye.y + 0.018 * Math.sin(sec * 0.61), eye.z);
  cam.lookAt(at);
  const fov = shape.tall ? 48 : 37;
  if (Math.abs(cam.fov - fov) > 0.01) { cam.fov = fov; cam.updateProjectionMatrix(); }
  stage.dim = 0.5; stage.soft.intensity = 4.2; stage.soft.position.set(0.85, 1.62, 1.5);
  if (here) {
    since += seconds;
    here.scene.rotation.y += Math.atan2(Math.sin(spin - here.scene.rotation.y), Math.cos(spin - here.scene.rotation.y)) * Math.min(1, seconds * 9);
    if (said && since > long[said]!) said = 0;
    here.poses(seconds, said, since);
  }
  if (other) {
    theirs += seconds;
    if (page === "results") other.poses(seconds, free ? 2 : 5, free ? theirs % config.emotes.laugh : theirs); else other.poses(seconds);
  }
}

// ---- a room for two
const them = () => { const o = room.them; return o ? o.name || short(people[index(o.person)]!) : t("Your friend"); };
let had = false;
const room: Room = new Room({
  change: () => {
    const has = room.them !== null;
    if (had && !has) { had = false; talk.gone(); }
    had = has;
    talk.draw();
    busy(room.open, room.them !== null && talk.live);
    menu.wind(room.sudden, room.leads, them());
    if (menu.page === "lobby" && menu.mode.friend) {
      const m = MODES.find((q) => q.id === room.kind)!;
      if (room.state === "both" && m !== menu.mode) menu.become(m);
      if (!starting) void stand(settings.person);
    }
    label();
  },
  arrived: () => { if (document.hidden) app?.came(); sound.play("rival_there"); talk.arrived(); tap(t("{0} is here", them())); if (menu.page === "results") menu.toast(t("{0} is here again", them())); },
  begin: (setup, me) => { void prepare(setup, me); },
  start: () => { if (!prepared) return; const { setup, me, both } = prepared; prepared = null; starting = false; enter(setup, me, both); void input.lock(); },
  keys: (packet) => { (play ?? lingers)?.hear(packet); },
  left: () => {
    const name = names?.[1] ?? t("Your friend");
    if (play?.setup.friend) { over("left"); return; }
    if (starting) { starting = false; prepared = null; menu.progress(0); room.done("lobby"); void stand(settings.person); }
    if (menu.page === "lobby") { sound.play("back"); menu.toast(t("{0} has left", name)); }
  },
  lost: () => { /* the match itself notices when no keys come */ },
  there: (yes) => { answered = yes; },
  said: (text) => { talk.add(text, false); sound.play("message", undefined, 0.7); tap(`${them()}: ${text}`); if (menu.page === "results") menu.toast(`${them()}: ${text}`); },
});
const talk = new Talk(room, sound, (text) => { menu.toast(text); }, (on) => { if (on) input.release(); });
/** The clips of a match. When they close, the two stand under the lamp again. */
const films: Films = new Films(stage, () => world!, sound, (text) => { menu.toast(text); }, () => {
  fit();
  stage.camera.up.set(0, 1, 0);
  if (menu.page !== "results" || !bows) return;
  void sound.music("end");
  void bow(...bows);
});
let prepared: { setup: Setup; me: 0 | 1; both: [Figure, Figure] } | null = null, lingers: Play | null = null, answered: boolean | null = null, names: [string, string] | null = null;

/** The name of the page calls somebody who looks elsewhere. */
const TITLE = document.title;
function tap(text: string): void { if (document.hidden) document.title = `● ${text}`; }
document.addEventListener("visibilitychange", () => { if (!document.hidden) { document.title = TITLE; void awake(); } });

async function lobby(): Promise<void> {
  label();
  void stand(settings.person);
  if (menu.mode.friend) { talk.move(false); room.go("lobby"); if (!room.open) await room.make(menu.mode.id as "quick" | "competition"); }
}
/** From the results back into the room, which may be gone meanwhile. */
function back(): void { const { code, mine, open } = room; menu.enter(menu.mode, open || !!code); if (!open && code) void room.enter(code, mine); }
/** Goes into the room of a friend. */
function join(code: string, mine = false): void {
  const was = before();
  if (was?.code === code) { room.kind = was.kind; room.sudden = was.sudden; mine = was.mine; }
  menu.enter(MODES.find((m) => m.id === (was?.code === code ? was.kind : "quick"))!, true);
  void room.enter(code, mine);
}
async function friendly(): Promise<void> {
  if (!ready || starting) return;
  if (room.state === "both") { if (room.ready) { sound.play("back"); room.unready(); } else { sound.play("chosen"); await room.getReady(); } return; }
  if (room.state === "failed") { sound.play("chosen"); if (room.code && !room.mine) await room.enter(room.code); else await room.make(menu.mode.id as "quick" | "competition"); return; }
  const url = address(room.code), text = t("Wait Hard: come into my shack. Code {0}", room.code);
  sound.play("chosen");
  if (app) { app.share(`${text}\n${url}`); return; }
  if (fingers.matches && navigator.share) { try { await navigator.share({ title: config.game.name, text, url }); } catch { /* changed their mind */ } return; }
  if (await copy(url)) { menu.label(t("Copied"), "check"); setTimeout(label, 1800); } else prompt(t("Copy this link and send it to your friend"), url);
}
/** Both are ready. Loads what the match needs, and tells the friend. */
async function prepare(setup: Setup, me: 0 | 1): Promise<void> {
  starting = true;
  label();
  const wake = prepared = { setup, me, both: null as unknown as [Figure, Figure] };
  onProgress((n) => { menu.progress(n); });
  try {
    wake.both = await pair(setup.people.map((i) => people[i]!.id) as [string, string]);
    world ??= await World.get(stage);
    if (prepared === wake) room.hasLoaded();
  } catch (error) { console.error(error); if (prepared === wake) { prepared = null; starting = false; room.done("lobby"); menu.toast(t("That didn't load. Try again")); } } finally { onProgress(null); menu.progress(0); label(); }
}

// ---- into a match and out of it
function label(): void {
  if (!ready) { menu.label(t("Loading"), "wait", false); return; }
  if (starting) { menu.label(prepared?.both ? t("Waiting for {0}", them()) : t("Loading"), "wait", false); return; }
  if (!menu.mode.friend) { menu.label(t("Start"), "go"); return; }
  switch (room.state) {
    case "both": if (room.starting) menu.label(t("Here we go"), "wait", false); else if (room.ready) menu.label(t("Ready"), "check", true, t("Waiting for {0}", them())); else menu.label(t("Ready?"), "go"); break;
    case "alone": if (online) menu.label(app || (fingers.matches && "share" in navigator) ? t("Send the link") : t("Copy the link"), "link"); else menu.label(t("Copy the link"), "link", false); break;
    case "failed": menu.label(t("Try again"), "again"); break;
    default: menu.label(t("Connecting"), "wait", false);
  }
}
async function practice(): Promise<void> {
  if (!ready || starting) return;
  sound.play("chosen");
  void input.lock(); // has to be asked for during the click
  starting = true;
  label();
  onProgress((n) => { menu.progress(n); });
  try {
    const me = index(settings.person), rest = people.map((_, i) => i).filter((i) => i !== me), rival = rest[Math.floor(Math.random() * rest.length)]!, seed = Math.floor(Math.random() * 2 ** 32);
    await begin({ mode: settings.long ? 3 : 1, minutes: 0, seed, people: [me, rival], perks: [bits(settings.perks), cpuPerks(seed)], cpu: settings.level }, 0);
  } catch (error) { console.error(error); menu.toast(t("That didn't load. Try again")); if (document.pointerLockElement) document.exitPointerLock(); }
  finally { onProgress(null); starting = false; menu.progress(0); label(); }
}
async function begin(setup: Setup, me: 0 | 1): Promise<void> {
  const both = await pair(setup.people.map((i) => people[i]!.id) as [string, string]);
  world ??= await World.get(stage);
  enter(setup, me, both);
}
function enter(setup: Setup, me: 0 | 1, both: [Figure, Figure]): void {
  bows = null; films.forget(); alone();
  for (const f of both) stage.scene.add(f.scene);
  stage.soft.intensity = 0; stage.dim = 1;
  const ids = [setup.people[me], setup.people[1 - me]!].map((i) => people[i]!);
  names = [(setup.friend && settings.name) || short(ids[0]!), setup.friend ? them() : short(ids[1]!)];
  menu.show(null); plays(true);
  void sound.music(null);
  hud.begin(setup, me, names[1]);
  input.on = true; answered = null;
  if (setup.friend) { talk.move(true); room.go("match"); clock ??= time(); }
  play = new Play(setup, me, stage, world!, both, input, sound, hud, () => { over(); }, setup.friend ? (packet) => { room.play(packet); } : undefined);
  void awake();
  if (fingers.matches) whole();
  if (shape.turned) menu.toast(t("Hold your phone sideways"), 2600);
}
/** The match is over. `end` says how, if nobody has won it by playing. */
function over(end?: "left" | "offline" | "nobody" | "split"): void {
  if (!play) return;
  const p = play, me = p.me;
  if (end) p.match.leaves(end === "offline" ? me : 1 - me);
  const s = end ? JSON.parse(p.match.show(me)) as State : p.state, ids = [p.setup.people[me], p.setup.people[1 - me]!].map((i) => people[i]!.id) as [string, string];
  finish(s, p, ids, end);
}
function finish(s: State, p: Play, ids: [string, string], end?: "left" | "offline" | "nobody" | "split"): void {
  input.stop(); menu.close();
  const both = !end && s.ending === "Both", won = both || (s.won === p.me && end !== "nobody" && end !== "split");
  menu.verdict(s, p.me, ids, names!, s.tick / config.net.ticks_per_second, end);
  stop();
  if (p.setup.friend) { lingers = p; room.done("results"); }
  menu.show("results", "end");
  sound.play(won ? "splash_won" : "splash_lost");
  void bow(ids, won, both);
  p.reel.end();
  films.offer({ films: p.reel.films, who: p.setup.people, both: p.both });
}
let bows: [[string, string], boolean, boolean] | null = null, free = false;
/** Whoever is out laughs, and the other one has fallen asleep. If they got out together, both laugh. */
function bow(ids: [string, string], won: boolean, both: boolean): Promise<void> {
  bows = [ids, won, both]; free = both;
  return pair(ids).then(([a, b]) => {
    if (menu.page !== "results") return;
    alone();
    here = won ? a : b; other = won ? b : a;
    here.scene.position.set(-0.12, 0, SPOT + 0.2); other.scene.position.set(0.72, 0, SPOT - 0.45);
    for (const f of [here, other]) { f.fade(1); f.scene.visible = true; stage.scene.add(f.scene); }
    here.scene.rotation.y = 0.1; other.scene.rotation.y = -0.35; spin = 0.1; said = 2; since = theirs = 0;
  });
}
/** The match is over, and the shack is empty. */
function stop(): void {
  if (!play) return;
  const p = play;
  play = null; plays(false);
  p.end(); hud.end(); input.stop(); talk.move(false);
  void awake();
  for (const f of p.both) if (here !== f && other !== f) f.scene.removeFromParent();
}
function tidy(): void { bows = null; films.forget(); stop(); alone(); }
function home(): void { talk.hang(); room.leave(); tidy(); menu.show("title", "title"); void stand(settings.person); }
/** Leaves the match and loses it. */
function leave(): void {
  if (!play) return;
  const p = play, ids = [p.setup.people[p.me], p.setup.people[1 - p.me]!].map((i) => people[i]!.id) as [string, string];
  if (p.setup.friend) room.quit();
  p.match.leaves(p.me);
  finish(JSON.parse(p.match.show(p.me)) as State, p, ids);
}
/** No keys have come from the friend for a while. */
function patience(p: Play): void {
  const { waited } = p, most = config.net.lost_after;
  if (p.match.is_split()) { over("split"); return; }
  hud.lost(waited > 0.8 ? most - waited : null);
  if (waited < most) return;
  if (answered === null) { if (!asked) { asked = performance.now(); room.link?.ask(); } else if (performance.now() - asked > 6000) { asked = 0; over("offline"); } return; }
  asked = 0;
  over(answered ? "nobody" : "left");
}
let asked = 0;

// ---- the emotes, and the buttons on a phone
["Point", "Laugh", "Come here", "Angry", "Doze off"].forEach((name, i) => {
  const b = document.createElement("button"), a = (i / 5) * 2 * Math.PI;
  b.textContent = t(name); b.dataset.key = String(i + 1); b.dataset.quiet = "1";
  b.style.left = `${50 + 41 * Math.sin(a)}%`; b.style.top = `${50 - 41 * Math.cos(a)}%`;
  b.addEventListener("click", () => { input.say(i + 1); });
  $("wheel").append(b);
});
for (const b of document.querySelectorAll<HTMLElement>("#touch [data-click]")) {
  const k = Number(b.dataset.click) as 0 | 1;
  b.addEventListener("pointerdown", (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); input.click(k, true); });
  for (const up of ["pointerup", "pointercancel"]) b.addEventListener(up, () => { input.click(k, false); });
}
$("say").addEventListener("click", () => { input.open(!input.opened); });
$("menu").addEventListener("click", () => { menu.settings(leave); });
/** The song that belongs to the page one sees. */
function song(): void { if (menu.page) void sound.music(menu.page === "lobby" ? menu.mode.song : menu.page === "results" ? "end" : "title"); }
for (const kind of ["pointerdown", "keydown"] as const) addEventListener(kind, () => { const first = !sound.awake; sound.wake(); if (first) { if (room.them) talk.arrived(); song(); } }, { capture: true });
addEventListener("beforeunload", (e) => { if (play?.setup.friend) e.preventDefault(); });
let perks = settings.perks.join();
watch(() => { if (settings.perks.join() !== perks) { perks = settings.perks.join(); room.unready(); } });
addEventListener("hashchange", () => { const code = readCode(location.hash); if (code && !play) { clean(); join(code); } });
/** The code goes out of the address, where others could see it. */
function clean(): void { history.replaceState(null, "", location.pathname + location.search); }

// ---- phones: the whole screen, sideways, and it stays on
function whole(): void {
  if (app) return;
  const o = screen.orientation as ScreenOrientation & { lock?: (way: string) => Promise<void> };
  void document.documentElement.requestFullscreen?.({ navigationUI: "hide" }).then(() => o.lock?.("landscape")).catch(() => { /* not everywhere */ });
}
let wake: WakeLockSentinel | null = null;
async function awake(): Promise<void> {
  if (app) { app.full(play !== null); return; }
  if (!play) { void wake?.release(); wake = null; return; }
  if (document.hidden || (wake && !wake.released)) return;
  try { wake = await navigator.wakeLock.request("screen"); } catch { /* then it may go dark */ }
}

// ---- how sharp the picture is. Slow computers get a softer one instead of a slow one
const SHARP = [Math.min(devicePixelRatio, 2), Math.min(devicePixelRatio, 1.5), 1, 0.8, 0.65].filter((v, i, a) => i === 0 || v < a[i - 1]!);
let sharp = 0, slow = 0;
const fit = () => { if (!films.replay) stage.size(shape.w, shape.h, SHARP[sharp]!); };
reshaped(fit);

let last = performance.now(), frames = 0, counted = last;
function loop(now: number): void {
  requestAnimationFrame(loop);
  const seconds = Math.min(0.1, Math.max(0, now - last) / 1000);
  last = now;
  step(seconds, now);
  frames++;
  if (now - counted > 1000) {
    const fps = (frames * 1000) / (now - counted);
    slow = document.hidden || fps > 50 ? 0 : slow + 1;
    if (slow >= 3 && !films.replay && sharp < SHARP.length - 1) { sharp++; slow = 0; fit(); }
    frames = 0; counted = now;
  }
}
function step(seconds: number, now: number): void {
  if (films.replay) films.frame(seconds);
  else if (play) { const p = play; p.frame(seconds); if (play === p && p.setup.friend) patience(p); $("click").hidden = fingers.matches || !input.on || !!document.pointerLockElement; } else booth(seconds, now);
  if (room.them) { talk.frame(now); sound.duck(talk.live); }
  busy(room.open, room.them !== null && talk.live);
  stage.frame(seconds);
  films.paint(canvas);
}
/** Goes on while the page is hidden. Nobody can freeze a match for two by looking elsewhere. */
let clock: Worker | null = null;
function time(): Worker | null {
  if (!online) return null;
  const w = new Worker("clock.js");
  w.addEventListener("message", () => {
    if (!document.hidden || !play?.setup.friend) return;
    const now = performance.now(), p = play;
    p.advance(Math.min(0.1, (now - last) / 1000));
    last = now;
    if (play === p) patience(p);
  });
  return w;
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
  const code = readCode(location.hash) ?? before()?.code;
  if (location.hash) clean();
  if (code) join(code); else await stand(settings.person);
  document.body.classList.remove("loading");
  sound.prepare(); song();
  requestAnimationFrame(loop);
} catch (error) {
  console.error(error);
  menu.toast(t("The shack could not be opened. Reload the page"), 60_000);
} finally { onProgress(null); menu.progress(0); label(); }
/** The key "back" of a phone, see MainActivity.java. False if there is nothing to go back to. */
function goBack(): boolean {
  if (menu.open) menu.close();
  else if (films.replay) films.close();
  else if (play) menu.settings(leave);
  else if (menu.page === "title") return false;
  else if (!starting) { sound.play("back"); home(); }
  return true;
}
Object.assign(window, { shack: { back: goBack, films, config, stage, input, sound, menu, room, talk, step, get play() { return play; }, get world() { return world; }, get here() { return here; }, get other() { return other; }, begin, over } });
