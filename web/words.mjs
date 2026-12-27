// Looks for texts of the page that nobody has translated yet. The build stops at them.
import { readFile, readdir } from "node:fs/promises";
import { join } from "node:path";

export async function missing(here, people) {
  const table = await readFile(join(here, "src/table.ts"), "utf8"), has = new Set([...table.matchAll(/^ {2}("(?:[^"\\]|\\.)*"): \[/gm)].map((m) => JSON.parse(m[1]))), lost = new Set();
  const want = (text) => { if (/[a-z]{2}/i.test(text) && !has.has(text)) lost.add(text); };
  for (const f of await readdir(join(here, "src"))) if (f.endsWith(".ts") && f !== "table.ts") for (const m of (await readFile(join(here, "src", f), "utf8")).matchAll(/\bt\("((?:[^"\\]|\\.)*)"/g)) want(JSON.parse(`"${m[1]}"`));
  for (const p of people) { want(p.from); want(p.skill); want(p.bio); let n = 0; want(p.does.replace(/\{\w+\}/g, () => `{${n++}}`)); }
  const page = (await readFile(join(here, "index.html"), "utf8")).replace(/<(style|script|title)[\s\S]*?<\/\1>|<!--[\s\S]*?-->/g, "");
  for (const m of page.matchAll(/(?:aria-label|title|placeholder)="([^"]+)"|>([^<>]+)</g)) { const text = (m[1] ?? m[2]).trim(); if (text !== "Wait Hard" && !/^[A-Z0-9-]+$/.test(text)) want(text); }
  return [...lost];
}
