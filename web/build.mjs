// Puts the page together in dist/. Called by `cargo xtask web`. With `--plain`, the rules also go in as JavaScript,
// for places that forbid WebAssembly, and matches for two stay out.
import { cp, mkdir, readFile, readdir, rm, writeFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { build, transform } from "esbuild";
import { parse } from "smol-toml";
import { squeeze } from "./squeeze.mjs";
import { missing } from "./words.mjs";
import { guides } from "./guide.mjs";

const here = dirname(fileURLToPath(import.meta.url)), root = join(here, ".."), dist = join(root, "dist"), rules = join(root, "build", "rules");
const plain = process.argv.includes("--plain");
await rm(dist, { recursive: true, force: true });
await mkdir(dist, { recursive: true });

// every number and every text comes from the two files at the top of the project
const config = parse(await readFile(join(root, "config.toml"), "utf8")), people = parse(await readFile(join(root, "people.toml"), "utf8"));
const lost = await missing(here, people.person);
if (lost.length) throw new Error(`Not translated yet, see src/table.ts:\n${lost.join("\n")}`);
// `missed_by_others` is what everybody else has, so it isn't written down twice
const others = { missed_by_others: config.grab.missed };
const fill = (p) => ({ ...p, does: p.does.replace(/\{(\w+)\}/g, (all, k) => { const n = config.skills?.[p.id]?.[k] ?? others[k]; if (n === undefined) throw new Error(`people.toml: nobody knows ${all} of ${p.id}`); return n; }) });
const sounds = (await readdir(join(here, "sounds"))).filter((f) => f.endsWith(".mp3")).map((f) => f.replace(".mp3", ""));
await writeFile(join(rules, "numbers.json"), JSON.stringify({ config, people: people.person.map(fill), sounds }));
if (plain) {
  const tool = (name, ...how) => execFileSync(join(here, "node_modules/.bin", name), how, { maxBuffer: 2 ** 28 }), low = join(rules, "low.wasm"), F = ["--enable-bulk-memory", "--enable-bulk-memory-opt", "--enable-mutable-globals", "--enable-nontrapping-float-to-int", "--enable-sign-ext"];
  tool("wasm-opt", ...F, "--llvm-nontrapping-fptoint-lowering", "--llvm-memory-copy-fill-lowering", "--signext-lowering", "-O2", join(rules, "hatch_web_bg.wasm"), "-o", low);
  // the converter knows only one table, and the second one is empty: nothing here hands over objects
  const text = tool("wasm-opt", "--all-features", low, "--print").toString().split("\n").filter((l) => !/externref|__wbindgen_externrefs|__wbindgen_start/.test(l)).join("\n");
  await writeFile(join(rules, "low.wat"), text);
  tool("wasm2js", "-O2", join(rules, "low.wat"), "-o", join(rules, "plain.js"));
}
else await writeFile(join(rules, "plain.js"), "export default null;\n");

// Two computers can only play the same match if they have the same rules, numbers and walls
const program = await readFile(join(rules, "hatch_web_bg.wasm")), version = createHash("sha256").update(program).digest("hex").slice(0, 12);
const v2 = join(root, "V2_Models/web"), news = (await readdir(v2, { recursive: true })).filter((f) => /\.(glb|webp)$/.test(f)).map((f) => f.replaceAll("\\", "/"));
const done = await build({
  entryPoints: [join(here, "src/main.ts")], outfile: join(dist, "game.js"), bundle: true, format: "esm", target: "es2022", minify: true, metafile: true, legalComments: "none",
  alias: { rules }, define: { VERSION: JSON.stringify(version), ONLINE: String(!plain), V2: JSON.stringify(news) },
});
await writeFile(join(dist, "rules.wasm"), program);
if (!plain) {
  for (const f of ["hatch_net.js", "hatch_net_bg.wasm", "tz_cipher.js", "tz_cipher_bg.wasm"]) await cp(join(root, "build/net", f), join(dist, f));
  for (const f of ["keys.js", "clock.js", "_headers", "privacy.html", ".well-known"]) await cp(join(here, f), join(dist, f), { recursive: true });
}
// The page is one file: style and letters go into it, so it stands there at once and nothing jumps
let style = await readFile(join(here, "style.css"), "utf8");
for (const [all, name] of style.matchAll(/url\((\w+\.woff2)\)/g)) style = style.replace(all, `url(data:font/woff2;base64,${(await readFile(join(here, "fonts", name))).toString("base64")})`);
style = (await transform(style, { loader: "css", minify: true })).code;
await writeFile(join(dist, "index.html"), (await readFile(join(here, "index.html"), "utf8")).replace("/* style.css */", () => style));
await cp(join(here, "sounds"), join(dist, "sounds"), { recursive: true });
await mkdir(join(dist, "models"), { recursive: true });
for (const f of await readdir(join(here, "models"))) if (!/_\d\.glb$/.test(f)) await cp(join(here, "models", f), join(dist, "models", f), { recursive: true });
await cp(join(here, "how"), join(dist, "how"), { recursive: true });
// The new models lie beside the old ones, and the page chooses
for (const f of news) await cp(join(v2, f), join(dist, "models-v2", f));
// Private pages forbid the program that unpacks them
if (!plain) for (const folder of ["models", "models-v2"]) for (const f of await readdir(join(dist, folder)).catch(() => [])) if (f.endsWith(".glb")) await writeFile(join(dist, folder, f), await squeeze(await readFile(join(dist, folder, f))));
await cp(join(root, "brand/logo.webp"), join(dist, "logo.webp"));
await cp(join(root, "brand/icon-small.svg"), join(dist, "icon.svg"));
if (!plain) await guides({ here, root, dist, config, people: people.person.map(fill) });
console.log(`game.js: ${Math.round(done.metafile.outputs[Object.keys(done.metafile.outputs).find((k) => k.endsWith("game.js"))].bytes / 1024)} KB`);
