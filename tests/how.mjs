// Makes the three small pictures of "How to play", in each language: node how.mjs, after `cargo xtask build`.
import { execFileSync } from "node:child_process";
import { mkdirSync } from "node:fs";
import { chromium } from "playwright-core";
import { serve } from "./server.mjs";

const out = new URL("../web/how/", import.meta.url).pathname;
mkdirSync(out, { recursive: true });
const server = await serve({ page: true });
const browser = await chromium.launch({ executablePath: process.env.CHROME ?? "/usr/bin/google-chrome", args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const ready = (p) => p.waitForFunction(() => window.shack && !document.body.classList.contains("loading"), null, { timeout: 200_000 });
/** A piece of the page, 16 to 9, around some of its parts, with a ring around what to press. */
async function take(p, name, around, press, wide) {
  const clip = await p.evaluate(([around, press, wide]) => {
    document.querySelectorAll(".ring-here").forEach((o) => o.remove());
    const r = document.querySelector(press).getBoundingClientRect(), o = document.createElement("div");
    o.className = "ring-here"; o.style.cssText = `position:fixed;z-index:99;pointer-events:none;left:${r.left - 7}px;top:${r.top - 7}px;width:${r.width + 14}px;height:${r.height + 14}px;border:4px solid #ffc24d;border-radius:22px;box-shadow:0 0 26px #ffc24d`;
    document.body.append(o);
    const a = document.querySelector(around).getBoundingClientRect(), w = wide, h = w * 9 / 16, x = a.left + a.width / 2 - w / 2, y = a.top + a.height / 2 - h / 2;
    return { x: Math.max(0, Math.min(innerWidth - w, x)), y: Math.max(0, Math.min(innerHeight - h, y)), width: w, height: h };
  }, [around, press, wide]);
  await p.screenshot({ path: `/tmp/how.png`, clip, timeout: 120_000 });
  execFileSync("ffmpeg", ["-loglevel", "error", "-y", "-i", "/tmp/how.png", "-vf", "scale=640:360:flags=lanczos", "-c:v", "libwebp", "-quality", "80", `${out}${name}.webp`]);
}
for (const lang of ["en", "es", "zh", "ja"]) {
  const c = await browser.newContext({ viewport: { width: 1440, height: 810 }, locale: lang }), p = await c.newPage();
  await p.goto(String(server.url)); await ready(p); await p.waitForTimeout(1500);
  await take(p, `${lang}-1`, "#modes", ".mode:nth-child(2)", 540);
  await p.evaluate(() => document.querySelector(".mode:nth-child(2)").click()); await p.waitForTimeout(6000);
  await take(p, `${lang}-2`, "#two", "#two .code, #two", 540);
  await p.evaluate(() => { location.reload(); }); 
  await c.close();
  const d = await browser.newContext({ viewport: { width: 1440, height: 810 }, locale: lang }), q = await d.newPage();
  await q.goto(String(server.url)); await ready(q); await q.waitForTimeout(1500);
  await q.fill("#code input", "KRM-4T9-XWP");
  await take(q, `${lang}-3`, "#code", "#code", 540);
  await d.close(); console.log(lang);
}
await browser.close(); await server.stop(); process.exit(0);
