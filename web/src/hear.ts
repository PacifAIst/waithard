// A page to hear every sound, with the places where the songs begin again.
import type { Sound } from "./audio";
import { people, short } from "./rules";

const SONGS = [["title", "Title and waiting"], ["practice", "Practice and quick match"], ["competition", "Competition"], ["end", "Results"], ["rain", "Rain in the match"]] as const;
const EFFECTS: [string, [string, string][]][] = [
  ["Hatch", [["hatch_open", "Opens"], ["hatch_spirit", "Stands open"], ["hatch_slam", "Slams shut"], ["jump_in", "Jump in"], ["escaped", "Escaped"]]],
  ["Locker", [["locker_open", "Opens"], ["locker_close", "Closes"]]],
  ["Items and hits", [["item_there", "Item appears"], ["power_up", "Power-up taken"], ["throw", "Throw"], ["snow_hit", "Snowball hits"], ["ball_hit", "Basketball hits"], ["ball_bounce", "Ball on the floor"], ["sweep", "Sweep"], ["body_hit", "Hit"], ["grab", "Grab"], ["grab_missed", "Grab misses"], ["shotgun_there", "Shotgun appears"], ["shotgun", "Shotgun"], ["shotgun_bursts", "Shotgun explodes"]]],
  ["Match", [["round_begins", "Round begins"], ["heartbeat", "Heartbeat"], ["score", "Points"], ["splash_won", "Results: won"], ["splash_lost", "Results: lost"]]],
  ["Body and shack", [["breath_calm", "Breathing"], ["breath_fast", "Out of breath"], ["creak_1", "Board 1"], ["creak_2", "Board 2"], ["creak_3", "Board 3"], ["creak_4", "Board 4"], ["shack_1", "Shack 1"], ["shack_2", "Shack 2"], ["wind", "Wind"], ["lamp_wild", "Loose bulb"]]],
  ["Menu", [["click", "Click"], ["hover", "Point at"], ["back", "Back"], ["chosen", "Chosen"], ["no", "Not possible"], ["rival_there", "Rival is there"], ["message", "Message"], ["countdown", "Countdown"]]],
];

export function hear(box: HTMLElement, sound: Sound, back: () => void): void {
  const make = (tag: string, text: string) => Object.assign(document.createElement(tag), { textContent: text });
  const set = () => Object.assign(document.createElement("div"), { className: "set" });
  const button = (text: string, f: () => void) => { const b = make("button", text) as HTMLButtonElement; b.addEventListener("click", f); return b; };
  box.append(make("h2", "Hear all sounds"), make("p", "“The join” starts four seconds before the song begins again. If you can't tell where that is, it works."));
  const marks: [string, HTMLButtonElement][] = [];
  const mark = () => { for (const [n, b] of marks) b.setAttribute("aria-pressed", String(sound.playing === n)); };
  box.append(make("h3", "Songs and rain, all loops"));
  const songs = set();
  for (const [name, text] of SONGS) {
    const long = name === "rain" ? 52 : 32, b = button(text, () => { void sound.music(sound.playing === name ? null : name).then(mark); });
    marks.push([name, b]);
    songs.append(b, button("The join", () => { void sound.music(name, long - 4).then(mark); }));
  }
  box.append(songs, make("h3", "Steps, the same recording cut into 16 single steps"));
  const steps = set();
  for (const [text, every, pace] of [["Walk", 383, 2], ["Run", 333, 3]] as const) steps.append(button(text, () => { for (let i = 0; i < 10; i++) setTimeout(() => void sound.step([i % 2 ? 0.1 : -0.1, 0, 0], pace), i * every); }));
  box.append(steps, make("h3", "Ouch, two for each"));
  const cries = set();
  for (const p of people) for (const i of [1, 2]) cries.append(button(`${short(p)} ${i}`, () => void sound.play(`ouch_${p.id}_${i}`)));
  box.append(cries);
  for (const [title, all] of EFFECTS) { const s = set(); for (const [name, text] of all) s.append(button(text, () => void sound.play(name))); box.append(make("h3", title), s); }
  const end = Object.assign(document.createElement("div"), { className: "more" });
  end.append(button("Return to title", back));
  box.append(end);
  mark();
}
