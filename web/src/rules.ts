// Loads the rules, which are written in Rust, and the numbers from config.toml and people.toml.
import * as glue from "rules/hatch_web_bg.js";
import numbers from "rules/numbers.json";
import * as plain from "rules/plain.js";

export const config = numbers.config;
export const people = numbers.people;
/** Which sounds there are. The others will come. */
export const sounds = numbers.sounds;
export type Person = (typeof people)[number];
/** What friends call them: Téo, not Mateo. */
export const short = (p: Person): string => p.name.split('"')[1] ?? p.name.split(" ")[0]!;
export const { Match, camera, cpu_perks: cpuPerks, qr } = glue;
export type Match = InstanceType<typeof glue.Match>;

/** Has to be done once before anything else here is used. */
export async function loadRules(): Promise<void> {
  try {
    const bytes = await (await fetch("rules.wasm")).arrayBuffer();
    const { instance } = await WebAssembly.instantiate(bytes, { "./hatch_web_bg.js": glue as unknown as WebAssembly.ModuleImports });
    glue.__wbg_set_wasm(instance.exports);
    (instance.exports.__wbindgen_start as (() => void) | undefined)?.();
  } catch (error) {
    if (!("memory" in plain)) throw error;
    glue.__wbg_set_wasm(plain); // the same rules as JavaScript, where WebAssembly is forbidden
    (plain as { __wbindgen_start?: () => void }).__wbindgen_start?.();
  }
}
