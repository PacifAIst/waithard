// A room for two: who is there, what both have agreed on, and when the match begins. Nobody sees the perks of the other
// one before both are bound to theirs, and the number that all chance comes from is made by both together.
import { t } from "./words";
import type { Setup } from "./game";
import { type Link, hash, hex, link, makeCode, online, random, secret, tab } from "./net";
import { BUDGET, bits, cost } from "./perks";
import { people } from "./rules";
import { settings } from "./settings";

declare const VERSION: string;
export type Where = "lobby" | "match" | "results";
export type Them = { name: string; person: string; mic: boolean; camera: boolean; where: Where; ready: boolean };
export type Kind = "quick" | "competition";
type Said =
  | { t: "hello"; v: string; mine: boolean; kind: Kind; sudden: boolean; name: string; person: string; mic: boolean; camera: boolean; where: Where }
  | { t: "me"; name: string; person: string } | { t: "media"; mic: boolean; camera: boolean } | { t: "where"; where: Where } | { t: "say"; text: string }
  | { t: "kind"; kind: Kind; sudden: boolean } | { t: "ready"; hash: string; kind: Kind; sudden: boolean } | { t: "wait" } | { t: "go"; n: number }
  | { t: "open"; perks: number; salt: string } | { t: "loaded" } | { t: "quit" };

/** Why there is no room, in plain words. */
const WHY: Record<string, string> = {
  full: "Two people are in this room already", elsewhere: "You opened this room in another tab", expired: "This room is a day old. Make a new one",
  noserver: "The server can't be reached. Are you online?", blocked: "Your networks don't let you two connect. Try mobile data on one side, or a relay in the settings",
  unsafe: "Somebody else was on the line, so this ended", nokeys: "This browser is too old for matches with friends. Chrome, Edge, Firefox and Safari of this year can do it",
  version: "One of you has an older version of the game. Reload the page, both of you",
};
export type On = {
  /** Something has changed that one can see. */
  change(): void;
  /** Both have shown their perks. Get everything ready, and say `loaded`. */
  begin(setup: Setup, me: 0 | 1): void;
  start(): void;
  keys(packet: Uint8Array): void;
  /** They have left, on purpose or not. */
  left(): void;
  lost(on: boolean): void;
  there(yes: boolean): void;
  said(text: string): void;
  arrived(): void;
};

export class Room {
  code = "";
  /** Made here, not opened by link. Whoever made it chooses the mode. */
  mine = false;
  kind: Kind = "quick";
  sudden = true;
  state: "off" | "opening" | "alone" | "meeting" | "both" | "failed" = "off";
  /** What to say about it. */
  text = "";
  /** Six digits. If both see the same, nobody sits in between. */
  digits = "";
  them: Them | null = null;
  ready = false;
  starting = false;
  where: Where = "lobby";
  mic = false;
  camera = false;
  link: Link | null = null;
  private first = false;
  private salt = "";
  private perks = 0;
  private theirHash = "";
  private loaded = [false, false];
  private setup: Setup | null = null;
  private n = 0;
  private turn = 0;

  constructor(private readonly on: On) {
    addEventListener("pagehide", () => { this.link?.goodbye(); });
  }
  get open(): boolean { return this.state !== "off" && this.state !== "failed"; }
  /** Whoever made the room leads. If both or nobody did, whoever was there first. */
  get leads(): boolean { return !this.them || this.theirsMine === this.mine ? (this.them ? this.first : this.mine) : this.mine; }
  private theirsMine = false;
  get me(): 0 | 1 { return this.leads ? 0 : 1; }

  /** Makes a room. */
  async make(kind: Kind): Promise<void> { this.kind = kind; this.sudden = true; await this.enter(makeCode(), true); }
  /** Goes into somebody's room, or back into the own one after a reload. */
  async enter(code: string, mine = false): Promise<void> {
    this.leave();
    const turn = ++this.turn;
    this.code = code; this.mine = mine;
    tab.set("room", JSON.stringify({ code, mine, kind: this.kind, sudden: this.sudden }));
    this.become("opening", "Opening the door");
    if (!online) { this.become("alone", "This private page can't connect two people. Online, it will"); return; }
    try {
      this.link ??= await link((what, more) => { this.news(what, more); }, settings.relay);
      const s = await secret(code);
      if (turn === this.turn) this.link.enter(s);
    } catch (error) { console.error(error); if (turn === this.turn) this.fail("nokeys"); }
  }
  leave(): void {
    if (this.state === "off") return;
    this.turn++;
    this.link?.leave();
    tab.set("room", "");
    this.reset(); this.them = null; this.code = "";
    this.become("off", "");
  }
  private fail(why: string): void { this.reset(); this.them = null; this.become("failed", WHY[why] ?? why); }
  private become(state: Room["state"], text: string): void { this.state = state; this.text = t(text); this.on.change(); }
  /** Nobody is ready any more. */
  private reset(): void { this.ready = this.starting = false; this.salt = this.theirHash = ""; this.loaded = [false, false]; this.setup = null; if (this.them) this.them.ready = false; }

  // ---- what the connection says
  private news(what: string, more: unknown): void {
    if (this.state === "off" || this.state === "failed") return;
    switch (what) {
      case "waiting": this.them = null; this.become("alone", this.mine ? "Waiting for your friend to open it" : "Nobody is here yet. They'll come"); break;
      case "connecting": this.become("meeting", ["", "Somebody is at the door", "Shaking hands", "Nearly there"][Number(more)] ?? ""); break;
      case "slow": this.become("meeting", "Still trying. Some networks are stubborn"); break;
      case "together": {
        const [first, digits] = more as [boolean, string];
        this.first = first; this.digits = digits;
        this.say({ t: "hello", v: VERSION, mine: this.mine, kind: this.kind, sudden: this.sudden, name: settings.name, person: settings.person, mic: this.mic, camera: this.camera, where: this.where });
        break;
      }
      case "alone": { const was = this.them !== null; this.reset(); this.them = null; this.become("alone", "They have left. The link still works"); if (was) this.on.left(); break; }
      case "bye": if (this.them) { this.reset(); this.them = null; this.become("alone", "They have left. The link still works"); this.on.left(); } break;
      case "lost": this.on.lost(true); break;
      case "found": this.on.lost(false); break;
      case "there": this.on.there(more === true); break;
      case "heard": { const p = more as Uint8Array; if (p[0] === this.n) this.on.keys(p.subarray(1)); break; }
      case "said": try { void this.hear(JSON.parse(new TextDecoder().decode(more as Uint8Array)) as Said); } catch (error) { console.error(error); } break;
      case "over": this.link?.patient(false); { const was = this.them !== null; this.fail(String(more)); if (was) this.on.left(); } break;
    }
  }
  private say(m: Said): void { this.link?.say(new TextEncoder().encode(JSON.stringify(m))); }

  // ---- what they say
  private async hear(m: Said): Promise<void> {
    if (m.t === "hello") {
      if (m.v !== VERSION) {
        this.fail("version");
        // The own hello may still be on its way, and the other page needs it to know the same
        const { turn } = this;
        setTimeout(() => { if (turn === this.turn) this.link?.leave(); }, 2000);
        return;
      }
      this.theirsMine = m.mine;
      this.them = { ...who(m), mic: m.mic === true, camera: m.camera === true, where: m.where, ready: false };
      this.reset();
      if (!this.leads) { this.kind = m.kind === "competition" ? "competition" : "quick"; this.sudden = m.sudden === true; }
      this.become("both", "");
      this.on.arrived();
      return;
    }
    const them = this.them;
    if (!them) return;
    switch (m.t) {
      case "me": Object.assign(them, who(m)); break;
      case "media": them.mic = m.mic === true; them.camera = m.camera === true; break;
      case "where": them.where = m.where; break;
      case "say": this.on.said(String(m.text).slice(0, MOST)); return;
      case "kind": if (!this.leads) { this.kind = m.kind === "competition" ? "competition" : "quick"; this.sudden = m.sudden === true; this.unready(); } break;
      case "ready":
        if (m.kind !== this.kind || m.sudden !== this.sudden) break; // it was for something else
        this.theirHash = String(m.hash); them.ready = true; this.agree(); break;
      case "wait": them.ready = false; this.theirHash = ""; this.starting = false; break;
      case "go": if (this.ready && !this.leads) { this.starting = true; this.n = m.n; this.show(); } break;
      case "open": await this.opened(m.perks, String(m.salt)); break;
      case "loaded": this.loaded[1] = true; this.both(); break;
      case "quit": this.on.left(); break;
    }
    this.on.change();
  }

  // ---- getting ready
  /** Binds this side to its perks. They stay a secret until both are bound. */
  async getReady(): Promise<void> {
    if (!this.them || this.ready || this.starting) return;
    const salt = hex(random(16)), perks = bits(settings.perks);
    this.salt = salt; this.perks = perks; this.ready = true;
    this.on.change();
    const bound = hex(await hash(`${perks} ${salt}`));
    if (this.salt !== salt) return; // taken back meanwhile
    this.say({ t: "ready", hash: bound, kind: this.kind, sudden: this.sudden });
    this.agree();
  }
  unready(): void { if (!this.ready || this.starting) return; this.ready = false; this.salt = ""; this.say({ t: "wait" }); this.on.change(); }
  /** The one who leads says when. */
  private agree(): void { if (this.leads && this.ready && this.them?.ready && !this.starting) { this.starting = true; this.n = 1 + (random(1)[0]! % 250); this.say({ t: "go", n: this.n }); this.on.change(); } }
  private show(): void { this.say({ t: "open", perks: this.perks, salt: this.salt }); }
  private async opened(perks: number, salt: string): Promise<void> {
    if (!this.starting || !this.them || this.setup) return;
    const honest = hex(await hash(`${perks} ${salt}`)) === this.theirHash && Number.isInteger(perks) && perks >= 0 && perks < 256 && cost(perks) <= BUDGET;
    if (!honest) { this.link?.leave(); this.fail("The other page sent something strange, so this ended"); return; }
    if (this.leads) this.show();
    const pair = <T>(mine: T, theirs: T): [T, T] => (this.leads ? [mine, theirs] : [theirs, mine]), seed = await hash(pair(this.salt, salt).join(" "));
    const place = (id: string) => Math.max(0, people.findIndex((p) => p.id === id));
    this.setup = { mode: this.kind === "quick" ? 1 : this.sudden ? 3 : 2, minutes: 0, seed: new DataView(seed.buffer).getUint32(0), people: pair(place(settings.person), place(this.them.person)), perks: pair(this.perks, perks), cpu: 0, friend: true };
    this.on.begin(this.setup, this.me);
  }
  /** This side has everything for the match. */
  hasLoaded(): void { this.loaded[0] = true; this.say({ t: "loaded" }); this.both(); }
  private both(): void { if (this.loaded[0] && this.loaded[1]) { this.loaded = [false, false]; this.link?.patient(true); this.on.start(); } }
  /** The match is over, or didn't begin. */
  done(where: Where): void { this.link?.patient(false); this.reset(); this.go(where); }

  /** Leaves the match and loses it, but stays in the room. */
  quit(): void { this.say({ t: "quit" }); }

  // ---- smaller things
  go(where: Where): void { if (this.where === where) return; this.where = where; if (this.them) this.say({ t: "where", where }); }
  introduce(): void { if (this.them) this.say({ t: "me", name: settings.name, person: settings.person }); }
  media(mic: boolean, camera: boolean): void { this.mic = mic; this.camera = camera; if (this.them) this.say({ t: "media", mic, camera }); }
  setSudden(on: boolean): void { this.sudden = on; this.unready(); if (this.them) this.say({ t: "kind", kind: this.kind, sudden: on }); this.on.change(); }
  talk(text: string): void { if (this.them) this.say({ t: "say", text: text.slice(0, MOST) }); }
  play(packet: Uint8Array): void { const p = new Uint8Array(packet.length + 1); p[0] = this.n; p.set(packet, 1); this.link?.play(p); }
}
/** Letters in one message. */
export const MOST = 200;
const who = (m: { name: string; person: string }) => ({ name: String(m.name ?? "").slice(0, 16), person: people.some((p) => p.id === m.person) ? m.person : people[0]!.id });
/** The room of this tab before a reload. */
export function before(): { code: string; mine: boolean; kind: Kind; sudden: boolean } | null { try { const r = JSON.parse(tab.get("room") || "null"); return r && typeof r.code === "string" ? r : null; } catch { return null; } }
