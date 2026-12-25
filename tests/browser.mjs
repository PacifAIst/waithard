// Two people in two browser windows, with the cameras that Chromium makes up for tests. From tailzap.
import { chromium } from "playwright-core";
import { existsSync, readdirSync } from "node:fs";

export function findChromium() {
  if (process.env.CHROMIUM) return process.env.CHROMIUM;
  const root = "/opt/pw-browsers";
  const own = (existsSync(root) ? readdirSync(root) : [])
    .filter((name) => /^chromium-\d+$/.test(name))
    .flatMap((name) => readdirSync(`${root}/${name}`).map((folder) => `${root}/${name}/${folder}/chrome`));
  // Google Chrome lives there on every Linux.
  return [...own, "/opt/google/chrome/chrome", "/usr/bin/google-chrome"].find(existsSync);
}

export async function launch(more = [], executablePath = findChromium()) {
  return chromium.launch({
    executablePath,
    channel: executablePath ? undefined : "chrome",
    // Without this, file names could only have English letters.
    env: { ...process.env, LC_ALL: "C.UTF-8" },
    args: [
      "--use-fake-device-for-media-stream",
      "--use-fake-ui-for-media-stream",
      "--autoplay-policy=no-user-gesture-required",
      // Draws in 3D without a graphics card too.
      "--enable-unsafe-swiftshader",
      "--ignore-gpu-blocklist",
      // A window behind another one goes on as usual
      "--disable-backgrounding-occluded-windows",
      "--disable-renderer-backgrounding",
      ...more,
    ],
  });
}

/** Opens a page as a new person, and collects everything that goes wrong in it. */
export async function person(browser, url, { size = { width: 1280, height: 720 }, scale = 1, touch = false, calm = false, before, name = "", picks = [], who } = {}) {
  const context = await browser.newContext({
    viewport: size,
    deviceScaleFactor: scale,
    hasTouch: touch,
    reducedMotion: calm ? "reduce" : "no-preference",
    permissions: ["camera", "microphone", "clipboard-read", "clipboard-write"],
  });
  const page = await context.newPage();
  page.problems = [];
  page.on("console", (line) => {
    // Computers without a graphics card talk a lot about their speed.
    if (["error", "warning"].includes(line.type()) && !line.text().includes("GL Driver Message")) page.problems.push(line.text());
  });
  page.on("pageerror", (error) => page.problems.push(String(error)));
  await page.addInitScript(({ name, picks, who }) => { if (!localStorage.getItem("waithard")) localStorage.setItem("waithard", JSON.stringify({ name, perks: picks, ...(who && { person: who }) })); }, { name, picks, who });
  await page.addInitScript(spy);
  if (before) await page.addInitScript(before);
  await page.goto(String(url));
  await open(page);
  return page;
}

/** Waits until the shack is there. Then nothing is drawn any more, because computers without a graphics card need all
 * their time for that. Everything else goes on as always. */
export async function open(page) {
  await page.waitForFunction(() => window.shack && !document.body.classList.contains("loading"), null, { timeout: 120_000 });
  await page.evaluate(() => { const { draw } = window.shack.stage; window.shack.paint = draw.render.bind(draw); draw.render = () => {}; });
}

/** A makes a room, B opens the link. Returns when both see each other. */
export async function meet(a, open, mode = "quick") {
  await a.click(`#mode-${mode}`);
  await a.waitForFunction(() => window.shack.room.state === "alone", null, { timeout: 30_000 });
  const link = await a.evaluate(() => `${location.origin}/#${window.shack.room.code}`);
  const b = await open(link);
  await together(a, b);
  return { b, link };
}
export const together = (...pages) => Promise.all(pages.map((page) => page.waitForFunction(() => window.shack.room.state === "both", null, { timeout: 40_000 })));

/** Both are ready, and the match begins. */
export async function play(a, b) {
  for (const page of [a, b]) await page.click("#go");
  await playing(a, b);
}
export const playing = (...pages) => Promise.all(pages.map((page) => page.waitForFunction(() => window.shack.play?.state.phase === "play", null, { timeout: 90_000 })));

/** What the match looks like on this side. */
export const state = (page) => page.evaluate(() => { const p = window.shack.play; return p && { me: p.me, waited: p.waited, split: p.match.is_split(), ...p.state }; });

/** Keeps hold of the browser objects that the page creates, so that a test can look at them, and makes the line worse:
 * `line.late` in milliseconds, `line.lost` in percent, `line.dead` for nothing at all. */
export const spy = () => {
  window.seen = { calls: [], sockets: [], sent: [], packets: 0, asked: [] };
  window.line = { late: 0, more: 0, lost: 0, dead: false };
  const Call = window.RTCPeerConnection;
  window.RTCPeerConnection = class extends Call { constructor(...o) { super(...o); window.seen.calls.push(this); } };
  const Socket = window.WebSocket;
  window.WebSocket = class extends Socket {
    constructor(...o) { super(...o); window.seen.sockets.push(this); }
    send(data) { if (typeof data !== "string") window.seen.sent.push(new TextDecoder("latin1").decode(data)); super.send(data); }
  };
  const send = RTCDataChannel.prototype.send;
  RTCDataChannel.prototype.send = function (data) {
    if (this.label !== "keys") { window.seen.sent.push(new TextDecoder("latin1").decode(data)); return send.call(this, data); }
    window.seen.packets++;
    const { late, more, lost, dead } = window.line;
    if (dead || Math.random() * 100 < lost) return undefined;
    if (!late) return send.call(this, data);
    const copy = data.slice();
    setTimeout(() => { if (this.readyState === "open") send.call(this, copy); }, late + Math.random() * more);
    return undefined;
  };
  const ask = navigator.mediaDevices?.getUserMedia;
  if (ask) navigator.mediaDevices.getUserMedia = function (wish) { window.seen.asked.push(Object.keys(wish).join(" and ")); return ask.call(this, wish); };
};

/** What has arrived from the other person. */
export const arrived = (page) => page.evaluate(async () => {
  const stats = [...(await window.seen.calls.at(-1).getStats()).values()], of = (kind) => stats.find((e) => e.type === "inbound-rtp" && e.kind === kind) ?? {};
  return { pictures: of("video").framesDecoded ?? 0, sound: of("audio").totalAudioEnergy ?? 0, format: stats.find((e) => e.id === of("video").codecId)?.mimeType, wide: of("video").frameWidth };
});

