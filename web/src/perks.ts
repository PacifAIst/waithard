// The eight perks: names, prices and what they do, with the numbers from config.toml.
import { config } from "./rules";

const p = config.perks, points = (n: number) => (n / 100).toFixed(2);
export type Perk = { id: string; tag: string; name: string; price: number; does: (faster: number) => string; note?: (mode: string) => string };

/** In the order of the rules: the number in the list is the bit. */
export const PERKS: Perk[] = [
  { id: "tait", tag: "TAIT", name: "Think About It Twice", price: p.tait.price, does: () => `One click starts to open the hatch, and the next one lets go. If your rival then grabs at air, you get ${points(p.tait.pays)}. Rests ${p.tait.rest} seconds.` },
  { id: "stml", tag: "STML", name: "Short-Term Memory Loss", price: p.stml.price, does: () => "What items do to you is half as strong, and a stun can't tear you off the hatch.", note: () => "If your rival has ET, both do nothing." },
  { id: "et", tag: "ET", name: "Essential Tremor", price: p.et.price, does: () => `Your snowballs, basketballs and sweeps hit ${p.et.times} times as hard.`, note: () => "If your rival has STML, both do nothing." },
  { id: "pmde", tag: "PMDE", name: "Purple Monkey Dishwasher", price: p.pmde.price, does: () => `Each time you are torn off the hatch, hatch points get more likely. Up to ${p.pmde.most_stacks} times.` },
  { id: "rm", tag: "RM", name: "Resilience Matters", price: p.rm.price, does: () => `Each empty locker makes you ${Math.round(p.rm.faster_per_stack * 100)}% faster at the hatch. Up to ${p.rm.most_stacks} times.` },
  { id: "nowe", tag: "NOWE", name: "No One Waits Eternally", price: p.nowe.price, does: () => `In round ${p.nowe.from_round}, your jumps take half the time.` },
  { id: "smart_masochist", tag: "SM", name: "Smart Masochist", price: p.smart_masochist.price, does: () => "Your rival never hears the hatch. In return they see an outline around you: blue while you stand, red while you move." },
  { id: "pesst", tag: "PESST", name: "Pushing Every Single Second Through", price: p.pesst.price, does: (faster) => `${Math.round(p.pesst.still_for / faster / 60)} minutes without a single step give you ${points(p.pesst.points)}, once.` },
];
export const BUDGET = p.budget;
export const cost = (picks: number): number => PERKS.reduce((sum, q, i) => sum + (picks & (1 << i) ? q.price : 0), 0);

/** Takes a perk, or puts it back. If it is too expensive, what was taken first goes back. */
export function toggle(order: number[], i: number): number[] {
  if (order.includes(i)) return order.filter((n) => n !== i);
  const next = [...order, i], sum = () => next.reduce((s, n) => s + PERKS[n]!.price, 0);
  while (sum() > BUDGET) next.shift();
  return next;
}
export const bits = (order: number[]): number => order.reduce((b, i) => b | (1 << i), 0);
