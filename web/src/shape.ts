// Which way the page lies. A match always lies sideways: if a phone stands upright, or its turning is locked, the page
// turns itself. So style.css asks this file and not the browser how wide and how high everything is.
const root = document.documentElement, fingers = matchMedia("(pointer: coarse)");
/** `turned`: the page lies on its side inside of an upright window. */
export const shape = { w: innerWidth, h: innerHeight, turned: false, tall: false };
let match = false;
const listeners = new Set<() => void>();

function measure(): void {
  const { innerWidth: a, innerHeight: b } = window;
  shape.turned = match && fingers.matches && b > a;
  [shape.w, shape.h] = shape.turned ? [b, a] : [a, b];
  const { w, h } = shape;
  shape.tall = w <= h;
  root.style.setProperty("--w", `${w}px`); root.style.setProperty("--h", `${h}px`);
  for (const [name, on] of [["turned", shape.turned], ["fingers", fingers.matches], ["tall", w <= h && w <= 760], ["upright", w <= h], ["low", h <= 560], ["lap", h <= 720 && h > 560 && w >= h], ["mid", w <= 1100 && h > 560]] as const) root.classList.toggle(name, on);
  for (const f of listeners) f();
}
/** Whether a match is running. */
export function plays(on: boolean): void { if (on !== match) { match = on; measure(); } }
export function reshaped(f: () => void): void { listeners.add(f); }
/** Where a finger is, seen from the page and not from the phone. */
export const finger = (e: { clientX: number; clientY: number }): [number, number] => (shape.turned ? [e.clientY, innerWidth - e.clientX] : [e.clientX, e.clientY]);
addEventListener("resize", measure);
measure();
