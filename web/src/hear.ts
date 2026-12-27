// A page to hear every sound, with one line about what it is for. The user chose some of them.
import { lang, t } from "./words";
import type { Sound } from "./audio";
import { config } from "./rules";

const HIS = "Yours";
type Row = [name: string, what: string, whose?: string];
const GROUPS: [string, Row[]][] = [
  ["Songs and rain", [["title", "Title page and wherever one waits"], ["practice", "Choosing for practice and quick match"], ["competition", "Choosing for competition"], ["end", "Results"], ["rain", "The whole match, outside of the shack"]]],
  ["Hatch", [
    ["hatch_open", "Someone pulls the lid up by hand", HIS], ["hatch_pops", "The hatch opens by itself", HIS], ["hatch_spirit", "While it stands open, from far below", HIS],
    ["hatch_slam", "The lid falls shut", HIS], ["jump_in", "Leaps in and falls", HIS], ["jump_grabbed", "Grabbed in the middle of the jump", HIS], ["escaped", "Someone is out and has won the point", HIS]]],
  ["Locker", [["locker_open", "Handle, then door", HIS], ["locker_close", "The door falls shut", HIS]]],
  ["Body and shack", [
    ["breath_calm", "The rival breathes right behind you", HIS], ["breath_fast", "The same after a run", HIS],
    ["creak_1", "Creaky board 1", HIS], ["creak_2", "Creaky board 2", HIS], ["creak_3", "Creaky board 3", HIS], ["creak_4", "Creaky board 4", HIS],
    ["1983", "Every warning, and the perk of the same name", HIS], ["bell", "The Archons are hungry, or nobody seems to be there", HIS], ["shack_1", "The old shack moves a little", HIS], ["shack_2", "The same, another one", HIS], ["wind", "The gust that pushes two who only stand there, and whoever camps on the hatch", HIS], ["lamp_wild", "Loose bulb"], ["archon", "An Archon is near"], ["archon_takes", "It has touched somebody"], ["archon_dies", "Salt has hit it"]]],
  ["Items and hits", [["item_there", "An item appears"], ["power_up", "Picked up"], ["throw", "Thrown"], ["snow_hit", "Snowball hits"], ["ball_hit", "Basketball hits"], ["ball_bounce", "Ball on the floor"], ["sweep", "Someone steps on a sweep"], ["body_hit", "Hit by the shotgun"], ["stomp", "The boot on the lid"], ["grab", "Grabbed"], ["grab_missed", "Grabbed at air"], ["shotgun_there", "The shotgun appears"], ["shotgun", "Fired"], ["shotgun_bursts", "Blows up"]]],
  ["Match", [["round_begins", "Every round starts", HIS], ["round_lost", "You have lost the round", HIS], ["heartbeat", "Round 3 begins"], ["score", "Points"], ["splash_won", "Results: won"], ["splash_lost", "Results: lost"]]],
  ["Menu", [["click", "Click"], ["hover", "Point at"], ["back", "Back"], ["chosen", "Chosen"], ["no", "Not possible"], ["rival_there", "The rival is there"], ["message", "Message"], ["countdown", "Countdown"]]],
];

export function hear(box: HTMLElement, sound: Sound): void {
  const make = (tag: string, text = "", name = "") => Object.assign(document.createElement(tag), { textContent: text, className: name });
  const marks: [string, HTMLElement][] = [];
  const mark = () => { for (const [n, b] of marks) b.setAttribute("aria-pressed", String(sound.playing === n)); };
  const row = (text: string, what: string, f: (() => void) | null, whose?: string) => {
    const b = make("button", "", "row") as HTMLButtonElement;
    b.append(make("b", text), make("span", lang === "en" ? what : ""));
    if (whose) b.append(make("i", "yours"));
    if (f) b.addEventListener("click", f); else b.disabled = true;
    return b;
  };
  box.replaceChildren();
  for (const [title, rows] of GROUPS) {
    const list = make("div", "", "rows");
    for (const [name, what, whose] of rows) {
      const song = title === "Songs and rain", b = row(name, what, sound.has(name) ? () => { if (song) void sound.music(sound.playing === name ? null : name).then(mark); else sound.play(name); } : null, whose);
      if (song) marks.push([name, b]);
      list.append(b);
    }
    if (title === "Body and shack") for (const [text, every, pace] of [["walk", 383, config.move.walk], ["run", 333, config.move.run]] as const) list.prepend(row(text, text === "run" ? "The same recorded steps, closer together" : "Recorded steps, never twice the same", () => { for (let i = 0; i < 10; i++) setTimeout(() => void sound.step([i % 2 ? 0.1 : -0.1, 0, 0], pace), i * every); }));
    box.append(make("h3", t(title)), list);
  }
  mark();
}
