// What stands on the screen during a match: points, clock, hints, what one carries, and the own perks.
import { cap, icon } from "./icons";
import type { Setup } from "./game";
import { PERKS } from "./perks";
import type { Offer } from "./offer";
import { config, people, short } from "./rules";
import { ITEMS, ITEM_NAMES, type News, type State } from "./state";
import { place } from "./load";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const points = (n: number) => (n / 100).toFixed(2);
export const clock = (s: number): string => { const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, r = Math.floor(s % 60).toString().padStart(2, "0"); return h ? `${h}:${m.toString().padStart(2, "0")}:${r}` : `${m}:${r}`; };
const WHY = ["", "Too close to the wall", "Too close to the hatch", "Too close to your rival", "Too close to another sweep"];
/** Changes the page only where something is new. */
const put = (o: HTMLElement, text: string) => { if (o.textContent !== text) o.textContent = text; };
const say = (o: HTMLElement, html: string) => { if (o.dataset.now !== html) { o.dataset.now = html; o.innerHTML = html; } };

export class Hud {
  private readonly sides = [...document.querySelectorAll<HTMLElement>("#score .who")] as [HTMLElement, HTMLElement];
  private readonly touch = matchMedia("(pointer: coarse)").matches;
  private readonly buttons = [...document.querySelectorAll<HTMLElement>("#touch [data-click]")] as [HTMLElement, HTMLElement];
  private setup: Setup | null = null;
  private rivalName = "Rival";
  private shown = [-1, -1];

  constructor(private readonly view: HTMLElement) {
    $("touch").hidden = !this.touch;
    $("say").innerHTML = icon("talk"); $("menu").innerHTML = icon("gear");
  }

  begin(setup: Setup, me: 0 | 1, rivalName = ""): void {
    this.setup = setup;
    const who = [setup.people[me], setup.people[1 - me]!] as const;
    this.rivalName = rivalName || short(people[who[1]]!);
    this.sides.forEach((side, i) => { side.querySelector("img")!.src = place(`faces/${people[who[i]!]!.id}.webp`); });
    this.shown = [-1, -1];
    $("news").replaceChildren(); $("loud").replaceChildren();
    $("hud").hidden = false;
  }
  end(): void { $("hud").hidden = true; this.view.style.filter = ""; $("hurt").className = ""; $("lost").hidden = true; }

  /** The friend can't be reached. The match waits, for so many seconds at most. */
  lost(left: number | null): void {
    const box = $("lost");
    box.hidden = left === null;
    if (left !== null) { put(box.querySelector("b")!, `Waiting for ${this.rivalName}`); put(box.querySelector("span")!, `The match stands still. ${Math.max(0, Math.ceil(left))} s`); }
  }

  /** The button for it: of the mouse, or the one on the screen with the same drawing. */
  private key(button: "left" | "right", touch: string): string { return icon(this.touch ? touch : button, 26); }

  update(s: State, me: 0 | 1, _seconds: number, offer: Offer): void {
    const my = s.bodies[me]!, order = [me, 1 - me];
    this.sides.forEach((side, i) => {
      const n = s.points[order[i]!]!, wins = s.wins[order[i]!]!, p = side.querySelector<HTMLElement>(".points")!;
      put(p, points(n));
      if (n !== this.shown[i]) {
        side.querySelector<SVGElement>(".full")!.style.strokeDasharray = `${Math.min(100, (n / config.points.to_win) * 100)} 100`;
        if (n > this.shown[i]! && this.shown[i]! >= 0) { p.classList.remove("pop"); void p.offsetWidth; p.classList.add("pop"); }
        this.shown[i] = n;
      }
      say(side.querySelector(".pips")!, Array.from({ length: s.toWin }, (_, k) => `<i class="${k < wins ? "won" : ""}"></i>`).join(""));
    });
    const c = $("clock");
    put(c.querySelector("small")!, s.toWin > 1 ? `Round ${s.round}` : "One round");
    put(c.querySelector("b")!, s.clock >= 0 ? (s.clock || s.phase !== "play" ? clock(s.clock) : "Next point wins") : clock(s.tick * (1 / config.net.ticks_per_second)));
    c.classList.toggle("late", s.clock >= 0 && s.clock < 30);

    // What one could do now. Only one thing at a time, the most urgent one
    const prompt = $("prompt");
    let hint = "", hot = false;
    if (s.canGrab) { hint = `${this.key("left", "hand")}Grab!`; hot = true; }
    else if (s.canHatch && s.hatch.open) { hint = `${this.key("left", "hatch")}Jump in!${s.canStomp ? `<i></i>${this.key("right", "boot")}Stomp it shut` : ""}`; hot = true; }
    else if (s.canLocker) { hint = `${this.key("left", "locker")}Open the locker`; hot = true; }
    else if (s.canHatch) hint = `${this.key("left", "hatch")}Open the hatch`;
    else if (s.canLetGo) hint = `${this.key("right", "hand")}Let go`;
    say(prompt, hint);
    prompt.hidden = !hint;
    prompt.classList.toggle("hot", hot);
    if (this.touch) {
      const [big, small] = this.buttons, does = offer.main === "use" ? (s.canLocker ? "locker" : "hatch") : offer.main === "grab" ? "hand" : offer.main === "throw" ? "ball" : "hatch";
      if (big.dataset.does !== does) { big.dataset.does = does; big.innerHTML = icon(does); }
      big.classList.toggle("lit", s.canGrab || s.canLocker || (s.canHatch && s.hatch.open)); big.classList.toggle("dim", !offer.main || my.act === "open");
      small.hidden = !offer.side;
      const also = offer.lets ? "hand" : offer.side === "stomp" ? "boot" : "ball";
      if (offer.side && small.dataset.does !== also) { small.dataset.does = also; small.innerHTML = icon(also); }
    }

    // How far it is
    const doing: Record<string, string> = { open: "Opening the hatch", jump: "Jumping in", locker: "Opening the locker", stun: "You can't move", burnt: "It blew up in your hands", caught: "They got you" };
    const bar = $("bar"), what = doing[my.act];
    bar.hidden = !what;
    if (what) { put(bar.querySelector("span")!, what); (bar.firstElementChild as HTMLElement).style.width = `${(["stun", "burnt", "caught"].includes(my.act) ? 1 - my.part : my.part) * 100}%`; bar.classList.toggle("theirs", ["stun", "burnt", "caught"].includes(my.act)); }

    const slot = $("slot"), kind = my.slot;
    if (slot.dataset.kind !== String(kind)) {
      slot.dataset.kind = String(kind);
      slot.hidden = !kind;
      if (kind) { slot.querySelector("img")!.src = place(`items/${ITEMS[kind]}.webp`); slot.querySelector("img")!.alt = ITEM_NAMES[kind]!; say(slot.querySelector("span")!, this.touch ? "" : icon("right", 24)); slot.style.animation = "none"; void slot.offsetWidth; slot.style.animation = ""; }
    }
    $("cross").classList.toggle("armed", kind === 1 || kind === 2 || kind === 5);
    this.perks(s, me);
    this.warns(s, me);

    const marks: [number, string][] = [[my.blur, "Snow in your eyes"], [my.slow, "Slower"], [my.dizzy, "Dizzy"]];
    const limp = s.warns.limp > 0 ? `<span>You limp, no stomping ${clock(Math.ceil(s.warns.limp))}</span>` : "";
    say($("marks"), marks.filter(([t]) => t > 0).map(([t, text]) => `<span>${text} ${Math.ceil(t)} s</span>`).join("") + limp);
    $("hurt").className = my.red > 0 ? "red" : my.dizzy > 0 ? "dizzy" : my.slow > 0 ? "slow" : my.blur > 0 ? "cold" : "";
    const blur = my.blur > 0 ? `blur(${(Math.min(1, my.blur / 0.7) * 0.85).toFixed(2)}rem)` : "";
    if (this.view.style.filter !== blur) this.view.style.filter = blur;
  }

  /** What runs out while one doesn't change something: the most urgent one, for as long as it is so. */
  private warns(s: State, me: 0 | 1): void {
    const { camp, boot, archon, away } = s.warns, here = s.archon, playing = s.phase === "play";
    let now: [string, string, number] | null = null;
    if (!playing) now = null;
    else if (away >= 0) now = ["Is anybody there?", "Move, or the match ends without a winner", away];
    else if (here && here[4] === 0 && here[5] === 2) now = ["An Archon is here", "One touch is the end. Only the salt shotgun helps", -1];
    else if (here && here[4] === 0 && here[5] === me) now = ["An Archon wants you", "You annoyed too much. Don't let it touch you", -1];
    else if (camp >= 0) now = ["Camping Police", "Step back from the hatch", camp];
    else if (archon >= 0) now = ["Archons are not satisfied", "Keep feeding us or perish! Somebody has to touch the hatch", archon];
    else if (boot >= 0) now = ["Easy with that boot", `${config.troll.stomps} more stomps, and you limp`, boot];
    say($("alarm"), now ? `<b>${now[0]}</b><span>${now[1]}</span>${now[2] >= 0 ? `<i>${clock(Math.ceil(now[2]))}</i>` : ""}` : "");
    $("alarm").hidden = !now;
  }

  /** The own perks, with what they are up to. */
  private perks(s: State, me: 0 | 1): void {
    const p = s.perks, picks = this.setup!.perks[me]!, faster = this.setup!.mode === 1 ? config.quick.times_faster : 1;
    const rows = PERKS.filter((_, i) => picks & (1 << i)).map((q) => {
      let text = "", off = false;
      switch (q.id) {
        case "p1983": off = p.watch >= 0; text = off ? `${p.watch} of ${config.perks.p1983.lockers} lockers` : p.watch === -1 ? "point at them" : "listening"; break;
        case "pmde": text = `${p.pmde} of ${config.perks.pmde.most_stacks}`; off = !p.pmde; break;
        case "rm": text = `${p.rm} of ${config.perks.rm.most_stacks}`; off = !p.rm; break;
        case "nowe": off = s.round < config.perks.nowe.from_round; text = off ? "round 3" : "on"; break;
        case "smart_masochist": text = p.hits ? `${p.hits} hits` : ""; break;
        case "pesst": text = p.claimed ? "claimed" : clock(Math.max(0, config.perks.pesst.still_for / faster - p.still)); off = p.claimed; break;
      }
      return `<div class="${off ? "off" : ""}">${text}${cap(q.id)}</div>`;
    });
    say($("mine"), rows.join(""));
  }

  private tell(big: string, text: string, bad = false): void {
    const box = $("news"), p = document.createElement("p");
    if (bad) p.className = "bad";
    if (big) p.append(Object.assign(document.createElement("b"), { textContent: big }));
    p.append(text);
    box.append(p);
    while (box.children.length > 3) box.firstElementChild!.remove();
    setTimeout(() => { p.remove(); }, config.screen.messages * 1000);
  }
  /** Large words for `long` seconds, and then they fade in `slow` more. Not by style, because without movement they would stay. */
  private loud(text: string, small = "", long = 1, slow = 1.4): void {
    const s = document.createElement("span");
    s.textContent = text;
    if (small) s.append(Object.assign(document.createElement("small"), { textContent: small }));
    $("loud").replaceChildren(s);
    s.animate([{ opacity: 1, translate: "0 0" }, { opacity: 0, translate: "0 -1.4rem" }], { delay: long * 1000, duration: slow * 1000, fill: "forwards", easing: "ease-in-out" });
    setTimeout(() => { s.remove(); }, (long + slow) * 1000);
  }

  news([what, who, , , n]: News, s: State, me: 0 | 1): void {
    const mine = who === me, them = this.rivalName, half = points(config.points.grab);
    switch (what) {
      case "Countdown": this.loud(String(n), "", 0.7, 0.4); break;
      case "RoundBegins": this.loud(s.toWin > 1 ? (n === 3 ? "Last round" : `Round ${n}`) : "Go", "", 1.2, 1.6); break;
      case "RoundOver": {
        const out = s.bodies.some((b) => b.act === "gone");
        if (who === 2) this.loud("A tie", "The round starts again", 1.2, 0.8);
        else this.loud(mine ? (out ? "You're out!" : "Round won") : (out ? `${them} is out` : "Round lost"), mine ? "" : out ? "And you are still in here" : "", 1.2, 0.8);
        break;
      }
      case "Catches": this.tell(`+${half}`, mine ? `You grabbed ${them}` : `for ${them}. They grabbed you`, !mine); break;
      case "FakePaid": this.tell(`+${points(config.points.fake)}`, mine ? `${them} fell for it` : `for ${them}. It was a fake`, !mine); break;
      case "PesstPays": if (mine) this.tell(`+${points(config.perks.pesst.points)}`, "Not a single step"); break;
      case "ItemTaken": if (n === 4) this.tell(`+${points(config.points.hatch_point)}`, mine ? "Hatch point" : `for ${them}. Hatch point`, !mine); else if (mine) this.tell("", n === 3 ? "Sweep. Lay it where they walk" : ITEM_NAMES[n]!); break;
      case "LockerEmpty": if (mine) this.tell("", "Empty"); break;
      case "SweepRefused": if (mine) this.tell("", WHY[n]!, true); break;
      case "SweepGoes": this.tell("", mine ? "You stepped on a sweep" : `${them} stepped on a sweep`, mine); break;
      case "Hit": if (!mine) this.tell("", n === 1 ? `Snow in ${them}'s eyes` : n === 2 ? `${them} is slower now` : `You shot ${them}`); break;
      case "HatchPops": this.tell("", "The hatch is open"); break;
      case "Stomps": this.tell("", `${mine ? "You" : them} stomped it shut`, !mine); break;
      case "ShotgunThere": this.tell("", "Something fell down in a corner"); break;
      case "Wind": this.tell("", "The wind doesn't like people who only stand there"); break;
      case "DozesOff": this.tell("", "You look asleep now. Nobody knows if you are"); break;
      case "Watches": this.tell("1983", `You will hear it when ${them} moves`); break;
      case "Alarm": this.tell("1983", `${them} has moved!`, true); break;
      case "Limps": this.tell("", mine ? "That was one stomp too many. You limp" : `${them} stomped too much, and limps now`, mine); break;
      case "Pushed": this.tell("Camping Police", mine ? "Off the hatch with you" : `${them} was blown off the hatch`, mine); break;
      case "ArchonComes": if (who === 1 - me) this.tell("", `An Archon has come for ${them}`); break;
      case "ArchonGoes": this.tell("", mine ? "The Archon lets go of you. Behave" : `The Archon lets go of ${them}`); break;
      case "ArchonTakes": this.loud(mine ? "It has you" : "You survived", mine ? "" : `The Archon has taken ${them}`, 1.6, 0.9); break;
      case "ArchonDies": if (n) this.loud("The loop is broken", "", 2, 1); else this.tell("", "Salt was all it needed"); break;
    }
  }
}
