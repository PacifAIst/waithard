// Two people in two browser windows: they meet, talk, play whole matches, and one of them goes in every way there is.
// Needs `cargo xtask build` first. The pages run at full speed, only without drawing the shack.
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { networkInterfaces } from "node:os";
import { after, before, test } from "node:test";
import { setTimeout as wait } from "node:timers/promises";
import { arrived, launch, meet, open, person, play, playing, state, together } from "./browser.mjs";
import { serve } from "./server.mjs";

let server, browser;
before(async () => { server = await serve({ page: true }); browser = await launch(["--no-sandbox", "--no-proxy-server"]); });
after(async () => { await browser.close(); await server.stop(); });

const until = (page, f, more, timeout = 30_000) => page.waitForFunction(f, more, { timeout });
const people = [];
/** Where a TURN server is on this computer: `apt install coturn`. */
const relayServer = () => spawnSync("which", ["turnserver"], { encoding: "utf8" }).stdout.trim();
/** Two people in one room. */
async function two({ mode = "quick", a = {}, b = {} } = {}) {
  const first = await person(browser, server.url, { name: "Ana", who: "elena", ...a });
  const { b: second, link } = await meet(first, (link) => person(browser, link, { name: "Ben", who: "teo", ...b }), mode);
  people.push(first, second);
  return { a: first, b: second, link };
}
/** Nothing went wrong in any page, and they are closed. */
async function done(...allowed) {
  for (const page of people.splice(0)) {
    if (page.isClosed()) continue;
    assert.deepEqual(page.problems.filter((text) => !allowed.some((some) => some.test(text))), []);
    await page.context().close({ runBeforeUnload: false });
  }
}
const room = (page) => page.evaluate(() => { const { state, text, them, ready, starting, leads, kind, sudden, digits } = window.shack.room; return { state, text, them, ready, starting, leads, kind, sudden, digits }; });
const page_ = (page) => page.evaluate(() => document.body.dataset.page);
const says = (page) => page.evaluate(() => ["#who-won", "#big"].map((id) => document.querySelector(id).textContent));
/** Walks to the hatch, opens it and jumps in, as often as it takes to win. Only the keys of this side. */
const escape = (page) => page.evaluate(() => { const k = window.shack, i = k.input; clearInterval(window.going); window.going = setInterval(() => {
  const s = k.play?.state;
  if (!s) { clearInterval(window.going); return; }
  const b = s.bodies[k.play.me], [x, z] = b.at, far = Math.hypot(x, z);
  i.turn = Math.atan2(-x, -z); i.press("up", s.phase === "play" && far > 0.95); i.press("run", far > 1.5);
  i.press("use", s.canHatch && Math.floor(s.tick / 10) % 2 === 0);
}, 30); });

test("they meet by link, and nobody asks for a microphone", async () => {
  const { a, b, link } = await two();
  assert.match(link, /#[2-9A-HJ-NP-Z]{9}$/);
  const [x, y] = [await room(a), await room(b)];
  assert.deepEqual([x.leads, y.leads], [true, false]);
  assert.equal(x.digits, y.digits);
  assert.match(x.digits, /^\d{3} \d{3}$/);
  assert.deepEqual([x.them.name, x.them.person, y.them.name, y.them.person], ["Ben", "teo", "Ana", "elena"]);
  assert.equal(new URL(b.url()).hash, "", "the code is no longer in the address");
  for (const page of [a, b]) assert.deepEqual(await page.evaluate(() => window.seen.asked), []);
  await done();
});

test("they meet every time, not only nearly every time", async () => {
  const [a, b] = [await person(browser, server.url, { name: "Ana" }), await person(browser, server.url, { name: "Ben" })];
  people.push(a, b);
  for (let i = 0; i < 40; i++) {
    const code = await a.evaluate(async () => { await window.shack.room.make("quick"); return window.shack.room.code; });
    await until(a, () => window.shack.room.state === "alone");
    await b.evaluate((code) => window.shack.room.enter(code), code);
    for (const page of [a, b]) await until(page, () => window.shack.room.state === "both", null, 10_000);
    for (const page of [a, b]) await page.evaluate(() => { window.shack.room.leave(); });
    await wait(100);
  }
  await done();
});

test("chat arrives, and nothing readable leaves the page", async () => {
  const { a, b } = await two();
  await a.fill("#words", "A <b>secret</b> 猫"); await a.keyboard.press("Enter");
  await until(b, () => document.querySelector("#said p"));
  assert.equal(await b.textContent("#said"), "AnaA <b>secret</b> 猫");
  assert.equal(await b.evaluate(() => document.querySelectorAll("#said p b").length), 1, "only the name is bold");
  const sent = (await a.evaluate(() => window.seen.sent)).join("");
  assert.ok(sent.length > 500);
  for (const word of ["secret", "Ana", "hello", "elena", "candidate"]) assert.ok(!sent.includes(word), word);
  await done();
});

test("voice and picture, only after a tap, and off again", async () => {
  const { a, b } = await two();
  await b.click("#mic"); await b.click("#camera");
  await until(a, () => window.shack.room.them.mic && window.shack.room.them.camera);
  await until(a, () => document.querySelector("#two .them").classList.contains("speaks"));
  const one = await arrived(a);
  await wait(1500);
  const next = await arrived(a);
  assert.ok(next.pictures > one.pictures + 5 && next.sound > one.sound, JSON.stringify([one, next]));
  assert.equal(await a.evaluate(() => { const v = document.querySelector("#two .them video"); return v.videoWidth > 0 && !v.paused; }), true);
  assert.deepEqual(await a.evaluate(() => window.seen.asked), [], "A was never asked");
  await b.click("#mic"); await b.click("#camera");
  await until(a, () => !window.shack.room.them.mic && !window.shack.room.them.camera);
  await wait(500);
  const off = await arrived(a);
  await wait(1200);
  assert.ok((await arrived(a)).pictures <= off.pictures + 1, "no more pictures");
  await done();
});

test("a refused microphone changes nothing else", async () => {
  const { a, b } = await two({ b: { before: () => { navigator.mediaDevices.getUserMedia = () => Promise.reject(new DOMException("", "NotAllowedError")); } } });
  await b.click("#mic");
  await until(b, () => /microphone/.test(document.querySelector("#toast").textContent));
  await play(a, b);
  await done();
});

test("ready can be taken back, and perks stay a secret", async () => {
  const { a, b } = await two({ a: { picks: [6] }, b: { picks: [0, 1] } });
  await a.click("#go");
  await until(b, () => window.shack.room.them.ready);
  assert.ok(!JSON.stringify(await room(b)).includes("perks"));
  await a.click("#go");
  await until(b, () => !window.shack.room.them.ready);
  await a.click("#go");
  await a.click("#caps button:nth-child(1)");
  await until(b, () => !window.shack.room.them.ready);
  assert.equal((await room(a)).ready, false, "another perk takes it back too");
  await play(a, b);
  const [x, y] = await Promise.all([a, b].map((page) => page.evaluate(() => window.shack.play.setup)));
  assert.deepEqual(x, y, "both play the same match");
  assert.deepEqual(x.perks, [1, 3], "with the perks that both had at the end");
  await done();
});

test("whoever made the room decides about sudden death", async () => {
  const { a, b } = await two({ mode: "competition" });
  assert.deepEqual([(await room(b)).kind, (await room(b)).sudden], ["competition", true]);
  assert.equal(await b.isDisabled("#wind"), true);
  await b.click("#go");
  await until(a, () => window.shack.room.them.ready);
  await a.click("#sudden .switch");
  await until(b, () => !window.shack.room.sudden && !window.shack.room.ready);
  await play(a, b);
  assert.equal(await b.evaluate(() => window.shack.play.setup.mode), 2);
  await done();
});

test("a whole match over a bad line, and another one", async () => {
  const { a, b } = await two();
  for (const page of [a, b]) await page.evaluate(() => { window.line = { late: 45, more: 15, lost: 3 }; });
  await play(a, b);
  // What is typed doesn't move anybody
  await b.keyboard.press("Enter"); await b.keyboard.type("wwwwdddd");
  const here = (await state(b)).bodies[1].at;
  await wait(400);
  assert.deepEqual((await state(b)).bodies[1].at, here);
  await b.keyboard.press("Enter");
  await escape(a);
  for (const page of [a, b]) await until(page, () => document.body.dataset.page === "results", null, 90_000);
  assert.deepEqual((await says(a))[1], "You're out!");
  assert.deepEqual((await says(b))[1], "Still in here");
  assert.match((await says(a))[0], /^2 to 0/);
  assert.match((await says(b))[0], /^0 to 2/);
  assert.deepEqual(await a.evaluate(() => [...document.querySelectorAll("#stats tr")].map((r) => [...r.children].map((c) => c.textContent)).find((r) => r.includes("Escapes"))), ["2", "Escapes", "0"]);
  // The way back and a second match
  await a.click("#again"); await b.click("#again");
  for (const page of [a, b]) assert.equal((await room(page)).state, "both");
  await play(a, b);
  await wait(2000);
  const [x, y] = [await state(a), await state(b)];
  assert.ok(Math.abs(x.tick - y.tick) < 12 && !x.split && !y.split, `${x.tick} ${y.tick}`);
  await done();
});

test("half a minute of fighting looks the same on both sides", async () => {
  const { a, b } = await two({ a: { picks: [1, 2] }, b: { picks: [0, 4] } });
  for (const page of [a, b]) await page.evaluate(() => { window.line = { late: 60, more: 40, lost: 8 }; });
  await play(a, b);
  // Both press whatever comes into their fingers
  for (const page of [a, b]) await page.evaluate(() => { const i = window.shack.input, keys = ["up", "down", "left", "right", "run", "use", "grab", "throw"]; window.going = setInterval(() => { i.press(keys[Math.floor(Math.random() * 8)], Math.random() < 0.5); i.turn += (Math.random() - 0.5) * 1.5; if (Math.random() < 0.02) i.say(1 + Math.floor(Math.random() * 5)); }, 60); });
  let most = 0;
  for (let i = 0; i < 30; i++) {
    await wait(1000);
    for (const page of [a, b]) { const s = await state(page); if (!s) continue; assert.equal(s.split, false); most = Math.max(most, s.waited); }
  }
  assert.ok(most < 0.5, `waited ${most} s`);
  await done();
});

test("a hole in the line, and the match goes on", async () => {
  const { a, b } = await two();
  await play(a, b);
  await a.evaluate(() => { window.line.dead = true; });
  await until(b, () => !document.querySelector("#lost").hidden);
  assert.match(await b.textContent("#lost"), /Waiting for Ana/);
  const stopped = (await state(b)).tick;
  await wait(1500);
  assert.equal((await state(b)).tick, stopped, "the match stands still");
  await a.evaluate(() => { window.line.dead = false; });
  await until(b, (t) => window.shack.play.state.tick > t + 60, stopped);
  assert.equal(await b.isHidden("#lost"), true);
  assert.equal((await state(a)).split, false);
  await done();
});

test("nobody can stop a match by looking elsewhere", async () => {
  const { a, b } = await two();
  await play(a, b);
  await b.evaluate(() => { Object.defineProperty(document, "hidden", { get: () => true }); window.requestAnimationFrame = () => 0; });
  await wait(500);
  const now = (await state(a)).tick;
  await wait(3000);
  const later = (await state(a)).tick;
  assert.ok(later - now > 160, `${later - now} ticks in 3 seconds`);
  await done();
});

test("whoever closes the page has lost", async () => {
  const { a, b, link } = await two();
  await play(a, b);
  const start = Date.now();
  await b.close({ runBeforeUnload: false });
  await until(a, () => document.body.dataset.page === "results");
  assert.ok(Date.now() - start < 3000, "at once");
  assert.deepEqual(await says(a), ["Ben has left", "You're out!"]);
  // The link still works
  const again = await person(browser, link, { name: "Ben", who: "teo" });
  people.push(again);
  await together(a, again);
  await a.click("#again");
  await play(a, again);
  await done();
});

test("whoever leaves has lost, but stays in the room", async () => {
  const { a, b } = await two();
  await play(a, b);
  await b.evaluate(() => { document.exitPointerLock(); window.shack.menu.settings(() => {}); window.shack.menu.close(); });
  await b.keyboard.press("Escape");
  await b.evaluate(() => { if (document.querySelector("#cover").hidden) document.querySelector("#menu").click(); });
  await b.click("text=Leave and lose");
  await until(a, () => document.body.dataset.page === "results");
  assert.deepEqual([(await says(a))[1], (await says(b))[1]], ["You're out!", "Still in here"]);
  assert.deepEqual([(await room(a)).state, (await room(b)).state], ["both", "both"]);
  await done();
});

test("a computer that stands still for too long has lost", async () => {
  const { a, b } = await two();
  for (const page of [a, b]) await page.evaluate(() => { window.shack.config.net.lost_after = 36; });
  await play(a, b);
  const cdp = await b.context().newCDPSession(b);
  await cdp.send("Debugger.enable");
  await cdp.send("Debugger.pause");
  void b.evaluate(() => 0).catch(() => {}); // it stops at the next thing it does
  await until(a, () => document.body.dataset.page === "results", null, 60_000);
  assert.deepEqual(await says(a), ["Ben has left", "You're out!"]);
  await cdp.send("Debugger.resume").catch(() => {});
  await cdp.send("Debugger.disable").catch(() => {});
  await until(b, () => document.body.dataset.page === "results", null, 60_000);
  assert.notEqual((await says(b))[1], "You're out!", "never both");
  await done();
});

test("the line is gone, but nobody has closed anything", async () => {
  const { a, b } = await two();
  for (const page of [a, b]) await page.evaluate(() => { window.shack.config.net.lost_after = 5; });
  await play(a, b);
  for (const page of [a, b]) await page.evaluate(() => { window.line.dead = true; });
  for (const page of [a, b]) { await until(page, () => document.body.dataset.page === "results", null, 20_000); assert.equal((await says(page))[1], "Nobody wins"); }
  await done();
});

test("a third one is sent away", async () => {
  const { a, b, link } = await two();
  const c = await person(browser, link, { name: "Cem", who: "ye" });
  await until(c, () => window.shack.room.state === "failed");
  assert.match(await c.textContent("#state"), /Two people are in this room already/);
  for (const page of [a, b]) assert.equal((await room(page)).state, "both");
  await c.context().close();
  await done();
});

test("two versions of the game don't play together", async () => {
  const a = await person(browser, server.url, { name: "Ana" });
  await a.click("#mode-quick");
  await until(a, () => window.shack.room.state === "alone");
  const code = await a.evaluate(() => window.shack.room.code);
  const context = await browser.newContext();
  await context.route("**/game.js", async (route) => { const r = await route.fetch(); await route.fulfill({ response: r, body: (await r.text()).replace(/"[0-9a-f]{12}"/g, '"000000000000"') }); });
  const b = await context.newPage();
  await b.goto(`${server.url}#${code}`);
  await open(b);
  for (const page of [a, b]) { await until(page, () => window.shack.room.state === "failed"); assert.match(await page.textContent("#state"), /older version/); }
  await context.close(); await a.context().close();
});

test("codes: typed in small letters, and with a mistake", async () => {
  const { a, b } = await (async () => {
    const a = await person(browser, server.url, { name: "Ana" });
    await a.click("#mode-quick");
    await until(a, () => window.shack.room.state === "alone");
    const code = await a.textContent("#two .them > b"), b = await person(browser, server.url, { name: "Ben" });
    assert.match(code, /^...-...-...$/);
    const wrong = (code[0] === "A" ? "B" : "A") + code.slice(1);
    await b.fill("#typed", wrong); await b.keyboard.press("Enter");
    await until(b, () => /mistake/.test(document.querySelector("#toast").textContent));
    assert.equal(await page_(b), "title");
    await b.fill("#typed", ` ${code.toLowerCase()} `); await b.keyboard.press("Enter");
    return { a, b };
  })();
  people.push(a, b);
  await together(a, b);
  await done();
});

test("the same person twice", async () => {
  const { a, b } = await two({ b: { who: "elena" } });
  await until(a, () => window.shack.here && window.shack.other && window.shack.here !== window.shack.other);
  await play(a, b);
  const same = await a.evaluate(() => { const [x, y] = window.shack.play.both; return x === y; });
  assert.equal(same, false);
  await playing(b);
  await done();
});

test("after a reload in the lobby, both find each other again", async () => {
  const { a, b } = await two();
  await b.reload();
  await open(b);
  await together(a, b);
  await a.reload();
  await open(a);
  await together(a, b);
  assert.deepEqual([(await room(a)).leads, (await room(b)).leads], [true, false]);
  await play(a, b);
  await done();
});

test("in the Android app, the page asks the phone for what a browser would do", async () => {
  const before = () => { window.told = []; window.waithardApp = Object.fromEntries(["share", "copy", "full", "busy", "came"].map((what) => [what, (...more) => { window.told.push([what, ...more]); }])); };
  const { a, b, link } = await two({ b: { before } });
  await until(b, () => window.told.some(([what, more]) => what === "busy" && more === 1));
  await play(a, b);
  assert.ok(await b.evaluate(() => window.told.some(([what, on]) => what === "full" && on)));
  assert.deepEqual(await b.evaluate(() => { const { shack } = window, open = [shack.back(), shack.menu.open]; return [...open, shack.back(), shack.menu.open, !!shack.play]; }), [true, true, true, false, true]);
  await b.evaluate(() => { window.shack.over("left"); });
  await until(b, () => document.body.dataset.page === "results");
  assert.deepEqual(await b.evaluate(() => window.told.filter(([what]) => what === "full").at(-1)), ["full", false]);
  assert.deepEqual(await b.evaluate(() => [window.shack.back(), document.body.dataset.page, window.shack.back()]), [true, "title", false]);
  await until(b, () => window.told.at(-1)[0] === "busy" && window.told.at(-1)[1] === 0);
  // Alone in a new room, the big button hands the link over to the phone
  await b.click("#mode-quick"); await until(b, () => window.shack.room.state === "alone");
  await b.click("#go");
  assert.match(await b.evaluate(() => window.told.find(([what]) => what === "share")?.[1] ?? ""), /#[2-9A-HJ-NP-Z]{9}$/);
  assert.ok(link);
  await done();
});

test("whoever stands at the open hatch can stomp it shut, and both see the same", async () => {
  const { a, b } = await two();
  await play(a, b);
  for (const page of [a, b]) await page.evaluate(() => { const k = window.shack, i = k.input; window.told = []; window.going = setInterval(() => {
    const s = k.play?.state; if (!s) return;
    const [x, z] = s.bodies[k.play.me].at;
    i.turn = Math.atan2(-x, -z); i.press("up", Math.hypot(x, z) > 0.95);
    if (k.play.me === 1) i.press("stomp", s.canStomp);
    const act = s.bodies[1].act; if (act && window.told.at(-1) !== act) window.told.push(act);
  }, 15); });
  await until(b, () => !document.querySelector("#prompt").hidden && document.querySelector("#prompt").textContent.includes("Stomp") || window.told.includes("stomp"), null, 60_000);
  for (const page of [a, b]) await until(page, () => window.told.includes("stomp"), null, 60_000);
  for (const page of [a, b]) await until(page, () => !window.shack.play.state.hatch.open && window.shack.play.state.hatch.lid === 0);
  await until(a, () => document.querySelector("#news").textContent.includes("Ben stomped it shut"));
  for (const page of [a, b]) { const s = await state(page); assert.deepEqual([s.split, s.points], [false, [0, 0]]); }
  await done();
});

test("one click does what is possible right now", async () => {
  const a = await person(browser, server.url, { name: "Ana" });
  people.push(a);
  const told = await a.evaluate(async () => {
    const k = window.shack, out = [];
    window.requestAnimationFrame = () => 0;
    await new Promise((done) => setTimeout(done, 200));
    const begin = async (perks) => { await k.begin({ mode: 2, minutes: 0, seed: 1, people: [0, 6], perks: [perks, 0], cpu: 0 }, 0); run(190); };
    const run = (n) => { for (let i = 0; i < n; i++) k.step(1 / 60, 0); }, click = (which) => { k.input.click(which, true); run(2); k.input.click(which, false); };
    const at = (who, x, z) => k.play.match.stage("at", who, x, z), act = (who = 0) => k.play.state.bodies[who].act, item = (name) => k.play.match.stage(`slot ${name}`, 0, 0, 0);
    await begin(0);
    // Far from everything: nothing, or what one carries
    run(1); click(0); out.push(["nothing", act(), k.play.state.flying.length]);
    item("snowball"); run(1); click(0); run(12); out.push(["throws", k.play.state.bodies[0].slot]);
    // At the shut hatch it opens, and goes on without holding
    at(0, -0.9, 0); at(1, 3, 0); run(2); click(0); run(100); out.push(["opens", act()]);
    run(30); out.push(["open for both", act(), k.play.state.hatch.open, document.querySelector("#prompt").textContent]);
    click(0); run(70); out.push(["gets out", k.play.state.points[0]]);
    await begin(0);
    at(0, -0.9, 0); at(1, 3, 0); k.play.match.stage("pop", 0, 0, 0); run(5); click(1); run(10); out.push(["stomps", act()]);
    run(60); click(0); run(5); out.push(["it has shut long ago", act()]);
    await begin(0);
    at(0, -0.9, 0); at(1, 3, 0); k.play.match.stage("pop", 0, 0, 0); run(5); click(0); run(5); out.push(["jumps in", act()]);
    await begin(0);
    k.input.turn = Math.PI * 0.75; at(0, 0, 0.8); at(1, 0.8, 0); run(2); k.play.match.press(1, 0, 0, 2, 0, 0, 0); run(30); click(0); run(5); out.push(["grabs", act(), act(1)]);
    // Nobody is at the hatch, so there is nothing to grab
    await begin(0);
    k.input.turn = Math.PI * 0.75; at(0, 0, 0.8); at(1, 0.8, 0); run(2); k.input.press("grab", true); run(5); k.input.press("grab", false); out.push(["no reason", act()]);
    // While the lid comes up, the other button lets go of it, as often as one likes
    await begin(1);
    at(0, -0.9, 0); at(1, 3, 0); run(2); click(0); run(60); click(0); run(2); const before = act(); click(1); run(3); out.push(["fakes", before, act()]);
    run(40); click(0); run(30); click(1); run(3); out.push(["and again", act()]);
    // 1983: pointing, and then the first step
    at(1, 3, 0); k.input.turn = Math.PI / 2; run(120); k.input.say(1); run(3); const watch = k.play.state.perks.watch;
    run(60); k.play.match.press(1, 1, 0, 0, 0, 0, 0); run(20); out.push(["1983", watch, k.play.state.perks.watch, document.querySelector("#news").textContent.includes("has moved")]);
    k.over("left");
    return out;
  });
  assert.deepEqual(told, [["nothing", "", 0], ["throws", 0], ["opens", "open"], ["open for both", "", true, "Jump in!Stomp it shut"], ["gets out", 100], ["stomps", "stomp"], ["it has shut long ago", "open"], ["jumps in", "jump"], ["grabs", "holds", "caught"], ["no reason", ""], ["fakes", "open", ""], ["and again", ""], ["1983", -2, 0, true]]);
  await done();
});

test("a relay is saved only with the tick", async () => {
  const a = await person(browser, server.url, { name: "Ana" });
  people.push(a);
  const kept = () => a.evaluate(() => JSON.parse(localStorage.getItem("waithard")).relay.url);
  const types = () => a.evaluate(() => {
    window.shack.menu.relay();
    const set = document.querySelector("form.set.wide"), fields = [...set.querySelectorAll("input:not([type=checkbox])")];
    ["turn:one.example:3478", "ana", "word"].forEach((v, i) => { fields[i].value = v; });
    set.requestSubmit();
  });
  const tick = () => a.evaluate(() => { window.shack.menu.relay(); document.querySelector("#keep-relay").click(); const f = document.querySelector("form.set.wide input"); return [document.querySelector("#keep-relay").checked, f.value]; });
  await types(); assert.equal(await kept(), "turn:one.example:3478");
  // Without the tick it is gone from the device at once, and works until the page is closed
  assert.deepEqual(await tick(), [false, "turn:one.example:3478"]); assert.equal(await kept(), "");
  await types(); assert.equal(await kept(), "");
  await a.reload(); await until(a, () => window.shack);
  assert.deepEqual(await tick(), [true, ""]);
  await types(); assert.equal(await kept(), "turn:one.example:3478");
  await a.reload(); await until(a, () => window.shack);
  assert.equal(await a.evaluate(() => { window.shack.menu.relay(); return document.querySelector("form.set.wide input").value; }), "turn:one.example:3478");
  await done();
});

test("a relay can be tried out", { skip: relayServer() ? false : "no turnserver here" }, async () => {
  const at = Object.values(networkInterfaces()).flat().find((n) => n.family === "IPv4" && !n.internal).address;
  const turn = spawn(relayServer(), ["-n", "--no-cli", "--no-tls", "--no-dtls", "-L", at, "-E", at, "-p", "34780", "-a", "-r", "shack", "-u", "ana:word", "--log-file", "stdout", "--pidfile", "/tmp/waithard-turn.pid"], { stdio: "ignore" });
  const a = await person(browser, server.url, { name: "Ana" });
  people.push(a);
  const says = async (url, user, password) => {
    await a.evaluate(([...values]) => {
      if (!document.querySelector("#test-relay")) window.shack.menu.relay();
      const set = document.querySelector("form.set.wide"), fields = [...set.querySelectorAll("input:not([type=checkbox])")];
      values.forEach((v, i) => { fields[i].value = v; fields[i].dispatchEvent(new Event("input", { bubbles: true })); });
      document.querySelector("#test-relay").click();
    }, [url, user, password]);
    await until(a, () => document.querySelector("#relay-said").matches(".good, .bad"));
    return a.evaluate(() => document.querySelector("#relay-said").textContent);
  };
  try {
    await new Promise((r) => setTimeout(r, 1500));
    assert.equal(await says(`${at}:34780`, "ana", "word"), "Works!");
    assert.equal(await says(`turn:${at}:34780?transport=tcp`, "ana", "word"), "Works!");
    assert.equal(await says(`turn:${at}:34780`, "ana", "wrong"), "Doesn't work: user or password refused");
    assert.equal(await says(`turn:${at}:34781`, "ana", "word"), "Doesn't work: no answer from this address");
    assert.equal(await says("turn:", "ana", "word"), "Doesn't work: this address isn't right");
    // Trying out saves nothing
    assert.equal(await a.evaluate(() => JSON.parse(localStorage.getItem("waithard") ?? "{}").relay?.url ?? ""), "");
  } finally { turn.kill(); }
  await done();
});

test("warnings, and what comes after them", async () => {
  const a = await person(browser, server.url, { name: "Ana" });
  people.push(a);
  const told = await a.evaluate(async () => {
    const k = window.shack, out = [], alarm = () => document.querySelector("#alarm").hidden ? "" : document.querySelector("#alarm b").textContent;
    window.requestAnimationFrame = () => 0;
    const run = (n) => { for (let i = 0; i < n; i++) k.step(1 / 60, 0); }, stage = (what, who = 0, x = 0, z = 0) => k.play.match.stage(what, who, x, z);
    const begin = async () => { await k.begin({ mode: 2, minutes: 0, seed: 5, people: [0, 6], perks: [0, 0], cpu: 0 }, 0); run(190); };
    await begin();
    stage("at", 0, -0.9, 0); stage("at", 1, 3, 1.5); stage("camps 49.9"); run(20); out.push(alarm());
    run(660); const [x, z] = k.play.state.bodies[0].at; out.push(Math.hypot(x, z) > 2, alarm());
    stage("limp 100"); run(2); out.push(k.play.state.bodies[0].limps, document.querySelector("#marks").textContent);
    stage("idle 59.9"); run(20); out.push(k.play.state.bodies[0].emote);
    stage("away 479"); run(80); out.push(alarm());
    run(3700); out.push(document.body.dataset.page, document.querySelector("#big").textContent);
    // Nobody has touched the hatch for an hour, and then nobody does anything
    await begin();
    stage("quiet 3601"); run(2); out.push(alarm());
    stage("quiet 3899.9"); run(20); out.push(alarm(), k.play.state.lying.some(([kind]) => kind === 5));
    // Salt helps
    const [ax, az] = k.play.state.archons[0]; stage("at", 0, 0, 1.2); stage("at", 1, Math.sign(-ax) * 4.2, 0); stage("slot shotgun"); run(2);
    k.input.turn = Math.atan2(ax, az - 1.2) + 0.08; k.input.tilt = 0; run(2); k.input.press("throw", true); run(30); out.push(k.play.state.ending); run(220);
    out.push(document.querySelector("#big").textContent);
    // The text of a warning says what the number says, and nothing of it is left in the next match
    await begin();
    stage("at", 0, -0.9, 0); stage("at", 1, 3, 1.5); stage("camps 52.5"); run(2);
    { const text = document.querySelector("#alarm span").textContent, big = document.querySelector("#alarm i").textContent; out.push(big, text.includes(`within ${big},`)); }
    stage("limp 100"); run(2);
    await begin(); out.push(alarm(), document.querySelector("#marks").textContent, document.querySelector("#news").childElementCount);
    // Three come for a troll
    await begin();
    stage("trolled"); run(30); out.push(alarm(), k.play.state.archons.length);
    return out;
  });
  assert.deepEqual(told, ["Camping Police", true, "", true, "You limp. No stomping for 1:40", 5, "Is anybody there?", "results", "Nobody wins", "Archons are not satisfied", "An Archon is here", false, "Both", "You both broke the loop and escaped!", "8 s", true, "", "", 0, "3 Archons want you", 3]);
  await done();
});

test("when the friend goes, microphone and camera go off", async () => {
  const { a, b } = await two();
  await a.click("#mic"); await a.click("#camera");
  await until(b, () => { const { them } = window.shack.room; return them?.mic && them.camera; });
  await b.close({ runBeforeUnload: false }); people.pop();
  await until(a, () => window.shack.room.state === "alone");
  assert.deepEqual(await a.evaluate(() => [window.shack.room.mic, window.shack.room.camera, ...[...document.querySelectorAll("#two video")].map((v) => v.srcObject)]), [false, false, null, null]);
  await done();
});

test("after a match, both can watch its clips and save one", async () => {
  const { a, b } = await two();
  await play(a, b);
  await escape(a);
  for (const page of [a, b]) await until(page, () => document.body.dataset.page === "results", null, 120_000);
  for (const page of [a, b]) {
    const films = await page.evaluate(() => window.shack.films.match.films.map(({ what, who, round, frames }) => [what, who, round, frames.length]));
    assert.deepEqual(films.map(([what, who, round]) => [what, who, round]), [["Escapes", 0, 2], ["Escapes", 0, 1]]);
    assert.ok(films.every(([, , , long]) => long > 100 && long <= 450), JSON.stringify(films));
  }
  await a.evaluate(() => { window.shack.films.wide = 180; });
  await a.click("#clips");
  assert.deepEqual(await a.locator("#films button").allTextContents(), ["Elena gets outRound 2", "Elena gets outRound 1"]);
  const [file] = await Promise.all([a.waitForEvent("download", { timeout: 90_000 }), a.click("#reel-save")]);
  assert.match(file.suggestedFilename(), /^wait-hard-elena-gets-out\.(mp4|webm)$/);
  await a.keyboard.press("Escape");
  assert.deepEqual(await a.evaluate(() => [document.querySelector("#reel").hidden, document.body.dataset.page, window.shack.films.replay]), [true, "results", null]);
  // The next match throws them away
  for (const page of [a, b]) await page.click("#again");
  await play(a, b);
  assert.equal(await a.evaluate(() => window.shack.films.match), null);
  await done();
});
