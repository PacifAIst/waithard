// Makes the pictures of the README, in assets/guide: node guide.mjs [names], after `cargo xtask build`.
// The bodies hang on strings, and `window.shack` puts them where a picture needs them.
import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { chromium } from "playwright-core";
import { scenes } from "./guide.scenes.mjs";
import { serve } from "./server.mjs";

const out = new URL("../assets/guide/", import.meta.url).pathname, only = process.argv.slice(2), raw = "/tmp/guide.png";
mkdirSync(out, { recursive: true });
const server = await serve({ page: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME ?? "/usr/bin/google-chrome", args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const wants = (name) => !only.length || only.includes(name);
const ready = (p) => p.waitForFunction(() => window.shack && !document.body.classList.contains("loading"), null, { timeout: 200_000 });
const keep = (name, wide = 1280) => { execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", raw, "-vf", `scale=${wide}:-2:flags=lanczos`, "-c:v", "libwebp", "-quality", "82", `${out}${name}.webp`]); console.log(name); };
async function page(more = {}) { const p = await (await browser.newContext({ viewport: { width: 1280, height: 720 }, locale: "en", ...more })).newPage(); p.setDefaultTimeout(180_000); p.on("pageerror", (e) => { console.log("page:", e.message); }); return p; }

// The pages around a match
if (["title", "lobby", "phone", "perks"].some(wants)) {
  const a = await page(); await a.goto(String(server.url)); await ready(a); await a.waitForTimeout(1500);
  if (wants("title")) { await a.screenshot({ path: raw, timeout: 120_000 }); keep("title"); }
  if (wants("lobby")) {
    await a.click(".mode:nth-child(3)"); await a.waitForFunction(() => /[A-Z0-9]{3}-/.test(document.querySelector("#two").textContent), null, { timeout: 60_000 });
    const code = await a.evaluate(() => /[A-Z0-9]{3}-[A-Z0-9]{3}-[A-Z0-9]{3}/.exec(document.querySelector("#two").textContent)[0]);
    const b = await page(); await b.goto(String(server.url)); await ready(b); await b.fill("#code input", code); await b.press("#code input", "Enter");
    await a.waitForFunction(() => !document.querySelector(".seat.them").classList.contains("empty"), null, { timeout: 120_000 });
    await b.click("#faces button:nth-child(8)"); await a.click("#caps button:nth-child(1)"); await a.click("#caps button:nth-child(5)"); await a.waitForTimeout(5000);
    await a.screenshot({ path: raw, timeout: 120_000 }); keep("lobby"); await b.context().close();
  }
  if (wants("perks")) for (const [id, svg] of await a.evaluate(() => { document.querySelector(".mode").click(); return [...document.querySelectorAll("#caps button svg")].map((o, i) => [i, o.outerHTML]); }))
    writeFileSync(`${out}perk-${id + 1}.svg`, svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" ').replace('class="lines"', 'fill="none" stroke="#fff6e4" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"'));
  await a.context().close();
  if (wants("phone")) {
    const p = await page({ viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true, deviceScaleFactor: 1.5 }); await p.goto(String(server.url)); await ready(p);
    await play(p, scenes.find((s) => s.name === "phone")); await p.context().close();
  }
}

/** Plays a scene up to its picture. With `cam` the camera is ours, without it the picture is what the player sees. */
async function play(p, scene) {
  const film = scene.film;
  await p.evaluate(async (scene) => {
    const k = window.shack; window.requestAnimationFrame = () => 0;
    await k.begin({ mode: 3, minutes: 0, seed: scene.seed ?? 1, people: scene.people, perks: [0, 0], cpu: 0 }, 0);
    const draw = k.stage.draw.render.bind(k.stage.draw), turn = [0, 0];
    window.go = (n, cam) => {
      k.stage.draw.render = () => {};
      for (let i = 0; i < n; i++) { if (i === n - 1 && !cam) k.stage.draw.render = draw; k.step(1 / 60, performance.now()); }
      k.stage.draw.render = () => {};
      if (cam) {
        const c = k.stage.camera, wide = c.fov;
        c.fov = cam[6] ?? 46; c.updateProjectionMatrix(); c.position.set(cam[0], cam[1], cam[2]); c.lookAt(cam[3], cam[4], cam[5]);
        draw(k.stage.scene, c); c.fov = wide; c.updateProjectionMatrix();
      }
      return k.stage.draw.domElement;
    };
    // Where somebody stands, and what they look at
    window.at = (who, x, z, ...to) => { k.play.match.stage("at", who, x, z); window.look(who, Math.atan2(to[0] - x, to[1] - z)); };
    window.look = (who, x) => { turn[who] = x; if (who === 0) k.input.turn = x; };
    // Keys: 1 run, 2 use, 4 grab, 8 throw
    window.hold = (who, keys, ahead = 0, emote = 0) => {
      if (who === 1) k.play.match.press(1, ahead ? 127 : 0, 0, keys, emote, Math.round(turn[1] / (2 * Math.PI) * 65536) & 65535, 0);
      else { for (const [name, bit] of [["run", 1], ["use", 2], ["grab", 4], ["throw", 8]]) k.input.press(name, !!(keys & bit)); k.input.press("up", ahead > 0); if (emote) k.input.say(emote); }
    };
    window.set = (what, who = 0, x = 0, z = 0) => { k.play.match.stage(what, who, x, z); };
    document.head.append(Object.assign(document.createElement("style"), { textContent: "#click { display: none !important }" }));
    window.go(200, [0, 1, 3, 0, 1, 0]);
  }, scene);
  let n = 0;
  for (const s of scene.steps) {
    await p.evaluate((s) => { if (s.do) (0, eval)(s.do); }, { do: s.do });
    const cam = s.cam ?? scene.cam;
    if (film && s.film) for (let i = 0; i < s.run; i += 60 / film) { const url = await p.evaluate(([n, cam]) => window.go(n, cam).toDataURL("image/jpeg", 0.95), [60 / film, cam]); writeFileSync(`/tmp/guide_${String(n++).padStart(3, "0")}.jpg`, Buffer.from(url.split(",")[1], "base64")); }
    else if (s.run) await p.evaluate(([n, cam]) => { window.go(n, cam); }, [s.run, cam ?? [0, 1, 3, 0, 1, 0]].slice(0, s.last ? 1 : 2));
  }
  if (film) { execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-framerate", String(film), "-i", "/tmp/guide_%03d.jpg", "-frames:v", String(n), "-vf", `scale=${scene.wide ?? 800}:-2:flags=lanczos`, "-c:v", "libwebp_anim", "-quality", "62", "-loop", "0", `${out}${scene.name}.webp`]); console.log(scene.name, n); return; }
  if (scene.cam || scene.steps.at(-1).cam) { const url = await p.evaluate((cam) => { const c = window.go(1, cam); return c.toDataURL("image/png"); }, scene.steps.at(-1).cam ?? scene.cam); writeFileSync(raw, Buffer.from(url.split(",")[1], "base64")); }
  else { await p.evaluate(() => { window.go(1); }); await p.waitForTimeout(600); await p.screenshot({ path: raw, timeout: 120_000 }); }
  keep(scene.name);
}
const todo = scenes.filter((s) => s.name !== "phone" && wants(s.name));
if (todo.length) { const p = await page(); for (const s of todo) { await p.goto(String(server.url)); await ready(p); await play(p, s); } }
await browser.close(); await server.stop(); process.exit(0);
