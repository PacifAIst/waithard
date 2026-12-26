// The real Android app on an emulated phone, in a match with a browser on this computer. After tailzap's app.test.mjs.
//
// Needs a running emulator with the app on it, built for the certificate from android/test/certificate.sh. LAB_FOLDER says
// where that is. The job "phone" in .github/workflows/check.yml does all of this.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { after, before, test } from "node:test";
import { setTimeout as wait } from "node:timers/promises";
import { _android as android } from "playwright-core";
import { launch, open, person, playing, state, together } from "./browser.mjs";
import { serve } from "./server.mjs";

const PACKAGE = "io.github.pacifaist.waithard", PORT = 8443, LAB = process.env.LAB_FOLDER;
/** This computer, as the emulated phone sees it. */
const HERE = `10.0.2.2:${PORT}`;
const adb = (...words) => execFileSync("adb", words, { maxBuffer: 1 << 28, timeout: 60_000 });
const shell = (line) => adb("shell", line).toString();
const photos = {};
const photo = (name) => { try { writeFileSync(`${LAB}/${name}.png`, photos[name] = adb("exec-out", "screencap", "-p")); } catch { /* the messages have to do */ } };
/** What Android says about our window. */
const window_ = () => shell(`dumpsys window windows`).split("Window #").find((w) => w.includes(`${PACKAGE}/`)) ?? "";
const screen = (when) => console.log(`${when}: the screen ${/KEEP_SCREEN_ON/.test(window_()) ? "stays on" : "may go dark"}`);
const service = () => shell(`dumpsys activity services ${PACKAGE}`).includes("isForeground=true");

/** The page inside the app. */
async function inside() {
  const [phone] = await android.devices({ omitDriverInstall: true });
  return (await phone.webView({ pkg: PACKAGE })).page();
}
async function eventually(look, what, seconds = 25) {
  for (const end = Date.now() + seconds * 1_000; Date.now() < end; await wait(1_000)) if (await look()) return;
  assert.fail(what);
}

let server, browser, a, b;
before(async () => {
  const [key, certificate] = ["server.key", "server.pem"].map((name) => readFileSync(`${LAB}/${name}`, "utf8"));
  server = await serve({ page: true, host: "0.0.0.0", port: PORT, https: { key, certificate } });
  browser = await launch(["--ignore-certificate-errors", "--no-sandbox"]);
  for (const permission of ["CAMERA", "RECORD_AUDIO", "POST_NOTIFICATIONS"]) shell(`pm grant ${PACKAGE} android.permission.${permission}`);
  // On slow computers, other apps on the phone get stuck, and Android would show that in front of everything
  shell("settings put global hide_error_dialogs 1");
  shell("settings put secure immersive_mode_confirmations confirmed");
});
/** For someone who only sees the log. */
async function print() {
  const page = await browser.newPage();
  for (const [name, png] of Object.entries(photos)) {
    const small = await page.evaluate(async (from) => {
      const i = new Image(); i.src = from; await i.decode();
      const c = document.createElement("canvas"), k = 640 / Math.max(i.width, i.height); c.width = i.width * k; c.height = i.height * k;
      c.getContext("2d").drawImage(i, 0, 0, c.width, c.height); return c.toDataURL("image/jpeg", 0.6);
    }, `data:image/png;base64,${png.toString("base64")}`);
    console.log(`PHOTO ${name} ${small.split(",")[1]}`);
  }
}
after(async () => { photo("end"); if (process.env.PRINT_PHOTOS) await print().catch(() => {}); await browser?.close(); await server?.stop(); });

test("the app shows the shack", async () => {
  shell(`am force-stop ${PACKAGE}`);
  shell(`am start -W -n ${PACKAGE}/.MainActivity`);
  b = await inside();
  await b.waitForFunction(() => window.shack && !document.body.classList.contains("loading"), null, { timeout: 240_000 });
  console.log(await b.evaluate(() => `web view ${navigator.userAgent.match(/Chrome\/(\d+)/)[1]}, page ${innerWidth} by ${innerHeight}`));
  await wait(6_000);
  photo("title");
  screen("title");
  await open(b); // from here on it draws nothing, because the emulator needs all its time for the rest
});

test("a shared link leads into the friend's room, and it stays open in the background", async () => {
  a = await person(browser, `https://localhost:${PORT}/`, { name: "Ana", who: "elena" });
  await a.click("#mode-quick");
  await a.waitForFunction(() => window.shack.room.state === "alone", null, { timeout: 30_000 });
  const code = await a.evaluate(() => window.shack.room.code);
  shell(`am start -W -n ${PACKAGE}/.MainActivity -a android.intent.action.SEND -t text/plain --es android.intent.extra.TEXT 'Wait Hard: come into my shack https://${HERE}/#${code}'`);
  await together(a, b);
  await eventually(service, "Android knows about the room");
  photo("room");
  screen("room");
  shell("input keyevent KEYCODE_HOME");
  await wait(8_000);
  assert.equal((await a.evaluate(() => window.shack.room.state)), "both", "still there");
  shell(`am start -W -n ${PACKAGE}/.MainActivity`);
});

test("they play, sideways and on the whole screen, and the back key only opens the settings", async () => {
  await a.click("#go");
  await b.evaluate(() => { document.querySelector("#go").click(); });
  await playing(a, b);
  await b.waitForFunction(() => innerWidth > 1.5 * innerHeight, null, { timeout: 30_000 });
  assert.match(window_(), /KEEP_SCREEN_ON/);
  await b.evaluate(() => { const { stage, paint } = window.shack; stage.draw.render = paint; });
  await wait(8_000);
  photo("match");
  await b.evaluate(() => { window.shack.stage.draw.render = () => {}; });
  shell("input keyevent KEYCODE_BACK");
  await b.waitForFunction(() => window.shack.menu.open);
  shell("input keyevent KEYCODE_BACK");
  await b.waitForFunction(() => !window.shack.menu.open);
  const [x, y] = [await state(a), await state(b)];
  assert.deepEqual([x.split, y.split], [false, false]);
  assert.ok(y.tick > 60, `the phone is at ${y.tick}`);
});

test("a clip of the match is saved with the videos of the phone", async () => {
  // A grab, as the rules put it: the hands of the phone's player close on the other one at the hatch
  await b.evaluate(() => { const { reel, state } = window.shack.play; reel.films.push({ what: "Catches", who: 1, round: state.round, tick: state.tick, frames: [], until: state.tick + 60 }); });
  await b.waitForFunction(() => window.shack.play.reel.films[0].frames.length > 60, null, { timeout: 60_000 });
});

test("a voice from the phone arrives, and the match ends for both when one leaves", async () => {
  await b.evaluate(() => { document.querySelector("#call-mic").click(); });
  await a.waitForFunction(() => window.shack.room.them?.mic, null, { timeout: 30_000 });
  await a.close({ runBeforeUnload: false });
  await b.waitForFunction(() => document.body.dataset.page === "results", null, { timeout: 90_000 });
  await b.waitForFunction(() => innerWidth < innerHeight, null, { timeout: 30_000 });
  await wait(3_000);
  screen("after the match");
  await b.evaluate(() => window.shack.sound.context.suspend()); await wait(2_000); screen("without sound");
  await b.evaluate(() => { for (const v of document.querySelectorAll("video")) { v.pause(); v.srcObject = null; v.remove(); } }); await wait(2_000); screen("without videos");
  await eventually(() => !/KEEP_SCREEN_ON/.test(window_()), "the screen may go dark again");
});

test("the clip can be watched, and ends up with the other videos of the phone", async () => {
  await b.evaluate(() => { window.shack.films.wide = 180; document.querySelector("#clips").click(); const { stage, paint } = window.shack; stage.draw.render = paint; });
  await wait(4_000);
  photo("clip");
  await b.evaluate(() => { document.querySelector("#reel-save").click(); });
  await b.waitForFunction(() => document.querySelector("#reel-save").textContent === "Saved", null, { timeout: 120_000 });
  assert.match(shell("content query --uri content://media/external/video/media --projection _display_name:relative_path"), /_display_name=wait-hard-[a-z-]+\.(mp4|webm), relative_path=Movies\/Wait Hard\//);
  shell("input keyevent KEYCODE_BACK");
  await b.waitForFunction(() => document.querySelector("#reel").hidden && document.body.dataset.page === "results");
});
