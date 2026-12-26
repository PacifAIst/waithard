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
const photo = (name) => { try { writeFileSync(`${LAB}/${name}.png`, adb("exec-out", "screencap", "-p")); } catch { /* the messages have to do */ } };
/** What Android says about our window. */
const window_ = () => shell(`dumpsys window windows`).split("Window #").find((w) => w.includes(`${PACKAGE}/`)) ?? "";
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
after(async () => { photo("end"); await browser?.close(); await server?.stop(); });

test("the app shows the shack", async () => {
  shell(`am start -W -n ${PACKAGE}/.MainActivity`);
  b = await inside();
  await b.waitForFunction(() => window.shack && !document.body.classList.contains("loading"), null, { timeout: 240_000 });
  console.log(await b.evaluate(() => `web view ${navigator.userAgent.match(/Chrome\/(\d+)/)[1]}, page ${innerWidth} by ${innerHeight}`));
  await wait(6_000);
  photo("title");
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

test("a voice from the phone arrives, and the match ends for both when one leaves", async () => {
  await b.evaluate(() => { document.querySelector("#call-mic").click(); });
  await a.waitForFunction(() => window.shack.room.them?.mic, null, { timeout: 30_000 });
  await a.close({ runBeforeUnload: false });
  await b.waitForFunction(() => document.body.dataset.page === "results", null, { timeout: 90_000 });
  await b.waitForFunction(() => innerWidth < innerHeight, null, { timeout: 30_000 });
  assert.doesNotMatch(window_(), /KEEP_SCREEN_ON/);
});
