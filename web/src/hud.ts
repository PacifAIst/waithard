// What stands on the screen during a match: points, clock, hints, what one carries, and the own perks.
import { t } from "./words";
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
/** What is left of a time, the same in the text and as the big number. */
const span = (s: number): string => { const n = Math.ceil(s); return n < 60 ? `${n} s` : clock(n); };
const WHY = ["", t("Too close to the wall"), t("Too close to the hatch"), t("Too close to your rival"), t("Too close to another sweep")];
/** Changes the page only where something is new. */
const put = (o: HTMLElement, text: string) => { if (o.textContent !== text) o.textContent = text; };
const say = (o: HTMLElement, html: string) => { if (o.dataset.now !== html) { o.dataset.now = html; o.innerHTML = html; } };

export class Hud {
  private readonly sides = [...document.querySelectorAll<HTMLElement>("#score .who")] as [HTMLElement, HTMLElement];
  private readonly touch = matchMedia("(pointer: coarse)").matches;
  private readonly buttons = [...document.querySelectorAll<HTMLElement>("#touch [data-click]")] as [HTMLElement, HTMLElement];
  private setup: Setup | null = null;
  private rivalName = "";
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
    // Nothing of the last match stays on the screen
    $("news").replaceChildren(); $("loud").replaceChildren();
    for (const id of ["alarm", "marks", "mine", "prompt"]) say($(id), "");
    $("alarm").hidden = $("prompt").hidden = $("bar").hidden = true; $("struck").classList.remove("now"); $("hurt").className = "";
    $("hud").hidden = false;
  }
  end(): void { $("hud").hidden = true; this.view.style.filter = ""; $("hurt").className = ""; $("lost").hidden = true; }

  /** The friend can't be reached. The match waits, for so many seconds at most. */
  lost(left: number | null): void {
    const box = $("lost");
    box.hidden = left === null;
    if (left !== null) { put(box.querySelector("b")!, t("Waiting for {0}", this.rivalName)); put(box.querySelector("span")!, t("The match stands still. {0} s", Math.max(0, Math.ceil(left)))); }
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
    put(c.querySelector("small")!, s.toWin > 1 ? t("Round {0}", s.round) : t("One round"));
    put(c.querySelector("b")!, s.clock >= 0 ? (s.clock || s.phase !== "play" ? clock(s.clock) : t("Next point wins")) : clock(s.tick * (1 / config.net.ticks_per_second)));
    c.classList.toggle("late", s.clock >= 0 && s.clock < 30);

    // What one could do now. Only one thing at a time, the most urgent one
    const prompt = $("prompt");
    let hint = "", hot = false;
    if (s.canGrab) { hint = `${this.key("left", "hand")}${t("Grab!")}`; hot = true; }
    else if (s.canHatch && s.hatch.open) { hint = `${this.key("left", "hatch")}${t("Jump in!")}${s.canStomp ? `<i></i>${this.key("right", "boot")}${t("Stomp it shut")}` : ""}`; hot = true; }
    else if (s.canLocker) { hint = `${this.key("left", "locker")}${t("Open the locker")}`; hot = true; }
    else if (s.canHatch) hint = `${this.key("left", "hatch")}${t("Open the hatch")}`;
    else if (s.canLetGo) hint = `${this.key("right", "hand")}${t("Let go")}`;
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
    const doing: Record<string, string> = { open: t("Opening the hatch"), jump: t("Jumping in"), locker: t("Opening the locker"), stun: t("You can't move"), burnt: t("It blew up in your hands"), caught: t("They got you") };
    const bar = $("bar"), what = doing[my.act];
    bar.hidden = !what;
    if (what) { put(bar.querySelector("span")!, what); (bar.firstElementChild as HTMLElement).style.width = `${(["stun", "burnt", "caught"].includes(my.act) ? 1 - my.part : my.part) * 100}%`; bar.classList.toggle("theirs", ["stun", "burnt", "caught"].includes(my.act)); }

    const slot = $("slot"), kind = my.slot;
    if (slot.dataset.kind !== String(kind)) {
      slot.dataset.kind = String(kind);
      slot.hidden = !kind;
      if (kind) { slot.querySelector("img")!.src = place(`items/${ITEMS[kind]}.webp`); slot.querySelector("img")!.alt = t(ITEM_NAMES[kind]!); say(slot.querySelector("span")!, this.touch ? "" : icon("right", 24)); slot.style.animation = "none"; void slot.offsetWidth; slot.style.animation = ""; }
    }
    $("cross").classList.toggle("armed", kind === 1 || kind === 2 || kind === 5);
    this.perks(s, me);
    this.warns(s, me);

    const marks: [number, string][] = [[my.blur, t("Snow in your eyes")], [my.slow, t("Slower")], [my.dizzy, t("Dizzy")]];
    const limp = s.warns.limp > 0 ? `<span>${t("You limp. No stomping for {0}", span(s.warns.limp))}</span>` : "";
    say($("marks"), marks.filter(([t]) => t > 0).map(([t, text]) => `<span>${text} ${Math.ceil(t)} s</span>`).join("") + limp);
    $("hurt").className = my.red > 0 ? "red" : my.dizzy > 0 ? "dizzy" : my.slow > 0 ? "slow" : my.blur > 0 ? "cold" : "";
    const blur = my.blur > 0 ? `blur(${(Math.min(1, my.blur / 0.7) * 0.85).toFixed(2)}rem)` : "";
    if (this.view.style.filter !== blur) this.view.style.filter = blur;
  }

  /** What runs out while one doesn't change something: the most urgent one, for as long as it is so. */
  private warns(s: State, me: 0 | 1): void {
    const { camp, boot, more, archon, away } = s.warns, here = s.archons.find((a) => a[4] === 0), many = s.archons.length, playing = s.phase === "play";
    let now: [string, string, number] | null = null;
    if (!playing) now = null;
    else if (away >= 0) now = [t("Is anybody there?"), t("Move within {0}, or the match ends without a winner", span(away)), away];
    else if (here && here[5] === 2) now = [t("An Archon is here"), t("One touch is the end. Only the salt shotgun helps"), -1];
    else if (here && here[5] === me) now = [many > 1 ? t("{0} Archons want you", many) : t("An Archon wants you"), t("You annoyed too much. Don't let them touch you"), -1];
    else if (camp >= 0) now = [t("Camping Police"), t("Step back from the hatch within {0}, or you are blown off", span(camp)), camp];
    else if (archon >= 0) now = [t("Archons are not satisfied"), t("Keep feeding us or perish! Somebody has to touch the hatch within {0}", span(archon)), archon];
    else if (boot >= 0) now = [t("Easy with that boot"), more === 1 ? t("One more stomp within {0}, and you limp", span(boot)) : t("{0} more stomps within {1}, and you limp", more, span(boot)), boot];
    say($("alarm"), now ? `<b>${now[0]}</b><span>${now[1]}</span>${now[2] >= 0 ? `<i>${span(now[2])}</i>` : ""}` : "");
    $("alarm").hidden = !now;
  }

  /** The own perks, with what they are up to. */
  private perks(s: State, me: 0 | 1): void {
    const p = s.perks, picks = this.setup!.perks[me]!, faster = this.setup!.mode === 1 ? config.quick.times_faster : 1;
    const rows = PERKS.filter((_, i) => picks & (1 << i)).map((q) => {
      let text = "", off = false;
      switch (q.id) {
        case "p1983": off = p.watch >= 0; text = off ? t("{0} of {1} lockers", p.watch, config.perks.p1983.lockers) : p.watch === -1 ? t("point at them") : t("listening"); break;
        case "wh": text = p.healed ? `−${points(p.healed)}` : t("open lockers"); break;
        case "pwf": off = !p.fire; text = off ? t("emote at the stove") : t("stomp now"); break;
        case "pmde": text = t("{0} of {1}", p.pmde, config.perks.pmde.most_stacks); off = !p.pmde; break;
        case "rm": text = t("{0} of {1}", p.rm, config.perks.rm.most_stacks); off = !p.rm; break;
        case "nowe": off = s.round < config.perks.nowe.from_round; text = off ? t("round 3") : t("on"); break;
        case "smart_masochist": text = p.hits ? t("{0} hits", p.hits) : ""; break;
        case "pesst": text = p.claimed ? t("claimed") : clock(Math.max(0, config.perks.pesst.still_for / faster - p.still)); off = p.claimed; break;
      }
      return `<div class="${off ? "off" : ""}">${text}${cap(q.id)}</div>`;
    });
    say($("mine"), rows.join(""));
  }

  /** Somebody has got hold of you, or something has hit you: a red frame for a second. It fades, and never blinks. */
  private struck(): void { const o = $("struck"); o.classList.remove("now"); void o.offsetWidth; o.classList.add("now"); }

  private tell(big: string, text: string, bad = false): void {
    const box = $("news"), p = document.createElement("p");
    // The same again takes the place of the first one, and beside a warning there is room for two
    for (const old of [...box.children]) if (old.textContent === big + text) old.remove();
    if (bad) p.className = "bad";
    if (big) p.append(Object.assign(document.createElement("b"), { textContent: big }));
    p.append(text);
    box.append(p);
    const most = $("alarm").hidden ? 3 : document.documentElement.classList.contains("low") ? 1 : 2;
    while (box.children.length > most) box.firstElementChild!.remove();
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
      case "RoundBegins": this.loud(s.toWin > 1 ? (n === 3 ? t("Last round") : t("Round {0}", n)) : t("Go"), "", 1.2, 1.6); break;
      case "RoundOver": {
        const out = s.bodies.some((b) => b.act === "gone");
        if (who === 2) this.loud(t("A tie"), t("The round starts again"), 1.2, 0.8);
        else this.loud(mine ? (out ? t("You're out!") : t("Round won")) : (out ? t("{0} is out", them) : t("Round lost")), mine ? "" : out ? t("And you are still in here") : "", 1.2, 0.8);
        break;
      }
      case "Catches": if (!mine) this.struck(); this.tell(`+${half}`, mine ? t("You grabbed {0}", them) : t("for {0}. They grabbed you", them), !mine); break;
      case "FakePaid": this.tell(`+${points(config.points.fake)}`, mine ? t("{0} fell for it", them) : t("for {0}. It was a fake", them), !mine); break;
      case "FireLit": this.tell("", t("The fire is with you. Your next stomp can pay")); break;
      case "FirePays": this.tell(`+${points(n)}`, mine ? t("Play with fire") : t("for {0}. They played with fire", them), !mine); break;
      case "Heals": this.tell(`−${points(n)}`, mine ? t("for {0}. You heal", them) : t("{0} heals. Your grabs are worth less", them), !mine); break;
      case "PesstPays": if (mine) this.tell(`+${points(config.perks.pesst.points)}`, t("Not a single step")); break;
      case "ItemTaken": if (n === 4) this.tell(`+${points(config.points.hatch_point)}`, mine ? t("Hatch point") : t("for {0}. Hatch point", them), !mine); else if (mine) this.tell("", n === 3 ? t("Sweep. Lay it where they walk") : t(ITEM_NAMES[n]!)); break;
      case "LockerEmpty": if (mine) this.tell("", t("Empty")); break;
      case "SweepRefused": if (mine) this.tell("", WHY[n]!, true); break;
      case "SweepGoes": this.tell("", mine ? t("You stepped on a sweep") : t("{0} stepped on a sweep", them), mine); break;
      case "Hit": if (mine) this.struck(); if (!mine) this.tell("", n === 1 ? t("Snow in {0}'s eyes", them) : n === 2 ? t("{0} is slower now", them) : t("You shot {0}", them)); break;
      case "HatchPops": this.tell("", t("The hatch is open")); break;
      case "Stomps": if (n) this.tell("", mine ? t("You stomped it shut") : t("{0} stomped it shut", them), !mine); break;
      case "ShotgunThere": this.tell("", t("Something fell down in a corner")); break;
      case "Wind": this.tell("", t("The wind doesn't like people who only stand there")); break;
      case "DozesOff": this.tell("", t("You look asleep now. Nobody knows if you are")); break;
      case "Watches": this.tell("1983", t("You will hear it when {0} moves", them)); break;
      case "Alarm": this.tell("1983", t("{0} has moved!", them), true); break;
      case "Limps": this.tell("", mine ? t("That was one stomp too many. You limp") : t("{0} stomped too much, and limps now", them), mine); break;
      case "Pushed": this.tell(t("Camping Police"), mine ? t("Off the hatch with you") : t("{0} was blown off the hatch", them), mine); break;
      case "ArchonComes": if (who === 1 - me) this.tell("", t("{0} Archons have come for {1}", n, them)); break;
      case "ArchonGoes": if (!n) this.tell("", mine ? t("The Archons let go of you. Behave") : t("The Archons let go of {0}", them)); break;
      case "ArchonTakes": this.loud(mine ? t("It has you") : t("You survived"), mine ? "" : t("The Archon has taken {0}", them), 1.6, 0.9); break;
      case "ArchonDies": if (n) this.loud(t("At last"), t("The Archon smiles"), 2.2, 0.8); else this.tell("", s.archons.length ? t("One less. {0} left", s.archons.length) : t("Salt was all it needed")); break;
    }
  }
}
