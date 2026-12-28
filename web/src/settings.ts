// What a player has set and chosen. It stays on this device, where the browser allows that.
import { config, people } from "./rules";

export type Settings = {
  brightness: number; music: number; effects: number; voice: number; silent: boolean; mouse: number; film: boolean;
  person: string; perks: number[]; level: number; long: boolean; name: string; seen: boolean;
  /** Empty: what the browser speaks. */
  lang: "" | "en" | "es" | "zh" | "ja";
  /** The new models, where there are any. Only a look: two players can each choose their own. */
  oldModels: boolean;
  /** Passes everything on where two networks don't let each other in. Most people need none. */
  relay: { url: string; user: string; password: string };
  /** Whether the relay is still there next time. Otherwise it lasts until the page is closed. */
  keepRelay: boolean;
};
const KEY = "waithard";
const usual: Settings = { brightness: 1, music: 1, effects: 1, voice: 1, silent: false, mouse: 1, film: false, person: "manolo", perks: [], level: config.cpu.starts_at, long: false, name: "", seen: false, lang: "", oldModels: false, relay: { url: "", user: "", password: "" }, keepRelay: true };

function load(): Settings {
  try {
    const kept = JSON.parse(localStorage.getItem(KEY) ?? "{}") as Partial<Settings>;
    return { ...usual, ...kept, person: people.some((p) => p.id === kept.person) ? kept.person! : usual.person };
  } catch { return { ...usual }; }
}
export const settings: Settings = load();
const listeners = new Set<() => void>();
export function change(some: Partial<Settings>): void {
  Object.assign(settings, some);
  try { localStorage.setItem(KEY, JSON.stringify(settings.keepRelay ? settings : { ...settings, relay: usual.relay })); } catch { /* then it lasts until the page is closed */ }
  for (const f of listeners) f();
}
/** Calls `f` now and after every change. */
export function watch(f: () => void): void { listeners.add(f); f(); }
