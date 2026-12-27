// Four languages. Every text of the page is written in English where it is used, and looked up here for the others.
// {0} and {1} are filled in. `cargo xtask web` stops if a text is missing.
import { settings } from "./settings";
import { TABLE } from "./table";

export type Lang = "en" | "es" | "zh" | "ja";
export const LANGS: [Lang, string][] = [["en", "English"], ["es", "Español"], ["zh", "中文"], ["ja", "日本語"]];
const own = (): Lang => { for (const l of navigator.languages ?? [navigator.language]) { const k = l.slice(0, 2).toLowerCase(); if (LANGS.some(([n]) => n === k)) return k as Lang; } return "en"; };
export const lang: Lang = settings.lang || own();
const row = ["es", "zh", "ja"].indexOf(lang);

export function t(text: string, ...fill: (string | number)[]): string {
  const said = (row >= 0 && TABLE[text]?.[row]) || text;
  return fill.length ? said.replace(/\{(\d)\}/g, (all, n: string) => String(fill[Number(n)] ?? all)) : said;
}
/** The numbers in a text come from config.toml. They stay, and only the words around them change. */
export function around(text: string): string {
  if (row < 0) return text;
  const found: string[] = [], key = text.replace(/\d+(?:\.\d+)?/g, (n) => `{${found.push(n) - 1}}`);
  return t(key, ...found);
}
/** What stands in the page from the beginning. */
export function translate(root: ParentNode): void {
  document.documentElement.lang = lang;
  if (row < 0) return;
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) { const n = walk.currentNode, s = n.nodeValue!.trim(); if (s && TABLE[s]) n.nodeValue = n.nodeValue!.replace(s, t(s)); }
  for (const o of root.querySelectorAll("[aria-label], [title], [placeholder]")) for (const a of ["aria-label", "title", "placeholder"]) { const s = o.getAttribute(a); if (s && TABLE[s]) o.setAttribute(a, t(s)); }
}
