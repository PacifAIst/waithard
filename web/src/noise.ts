// What a match sounds like: every piece of news from the rules, every foot, and what comes out of the open hatch.
import type { Sound } from "./audio";
import { config, people } from "./rules";
import type { Body, News, State } from "./state";

/** The part of a jump in which one still crouches. */
const LEAPS = 0.22;

export class Noise {
  private readonly stops: Record<string, (() => void) | undefined> = {};
  private popped = false;
  private opened = true;
  private wasOpen = false;
  over = false;

  /** `who` is which two people play, and `lays` moves whoever puts down a sweep. */
  constructor(private readonly sound: Sound, private readonly who: [number, number], private readonly lays: (who: number) => void) {}

  /** `me` hears some things louder. In a replay, that is nobody. */
  news([what, who, x, z, k]: News, s: State, me: number): void {
    const { sound } = this, mine = who === me, at = [x, 1, z] as const, floor = [x, 0.05, z] as const;
    switch (what) {
      // It swells for a second and a half, and is loudest when the round starts
      case "Countdown": sound.play("countdown", undefined, 0.9, k === 1 ? 1.12 : 1); if (k === 2) setTimeout(() => { if (!this.over) sound.play("round_begins"); }, 500); break;
      case "RoundBegins": if (k === 3) { for (let i = 0; i < 6; i++) setTimeout(() => { if (!this.over) sound.play("heartbeat", undefined, 0.9 - i * 0.12); }, 900 + i * 950); } break;
      // After the sound of whoever got out
      case "RoundOver": if (me >= 0 && who === 1 - me) setTimeout(() => { if (!this.over) sound.play("round_lost"); }, 700); break;
      case "HatchOpens": this.stops.open = sound.play("hatch_open", [0, 0.2, 0]); break;
      case "HatchUp": this.popped = true; break;
      case "HatchPops": this.popped = true; sound.play("hatch_pops", [0, 0.2, 0]); break;
      case "HatchSlams": this.stops.open?.(); sound.play("hatch_slam", [0, 0.05, 0]); break;
      case "Stomps": setTimeout(() => { if (!this.over) sound.play("stomp", [0, 0.05, 0]); }, config.hatch.falls * 1000 - 30); break;
      case "LetsGo": this.stops.open?.(); break;
      case "Catches": this.stops.open?.(); this.stops.jump?.(); sound.play(k ? "jump_grabbed" : "grab", at); if (me >= 0 && who === 1 - me) sound.play("1983"); break;
      case "Misses": sound.play("grab_missed", at, 0.8); break;
      case "Escapes": sound.play("escaped"); break;
      case "ItemThere": if (k !== 5) sound.play("item_there", floor); break;
      case "ItemTaken": sound.play(k === 4 ? "score" : "power_up", floor, mine ? 1 : 0.7); break;
      case "Throws": sound.play("throw", at); break;
      case "Hit": sound.play(k === 1 ? "snow_hit" : k === 2 ? "ball_hit" : "body_hit", at); break;
      case "HitsWall": if (k === 1) sound.play("snow_hit", at, 0.6, 0.9); else if (k === 2) for (const [i, w] of [0, 420, 740, 980].entries()) setTimeout(() => { sound.play("ball_bounce", floor, 0.8 / (i + 1), 1 + i * 0.03); }, w); break;
      case "SweepLaid": sound.play("chosen", floor, 0.8); this.lays(who); break;
      case "SweepRefused": if (mine) sound.play("no"); break;
      case "SweepGoes": sound.play("sweep", floor); break;
      case "LockerOpens": this.stops.locker = sound.play("locker_open", at); break;
      case "LockerShuts": this.stops.locker?.(); sound.play("locker_close", at); break;
      case "LockerEmpty": if (mine) sound.play("no", undefined, 0.6); break;
      case "ShotgunThere": sound.play("shotgun_there", floor); break;
      case "Shot": sound.play("shotgun", at); break;
      case "ShotgunBursts": sound.play("shotgun_bursts", at); break;
      case "Wind": case "Pushed": sound.play("wind"); break;
      // Only whoever is meant gets these at all
      case "Alarm": case "TooManyStomps": case "CampingPolice": sound.play("1983"); break;
      case "Limps": if (mine) sound.play("1983"); break;
      case "AnybodyThere": case "ArchonsHungry": case "ArchonComes": sound.play("bell"); break;
      case "ArchonTakes": sound.play("archon_takes", at); break;
      case "ArchonDies": case "ArchonGoes": if (what === "ArchonDies" || !k) sound.play("archon_dies", at, what === "ArchonDies" ? 1 : 0.4); break;
      case "FakePaid": sound.play("score", undefined, mine ? 0.8 : 0.4, mine ? 1.1 : 0.8); break;
      case "FireLit": sound.play("chosen"); break;
      case "FirePays": sound.play("score", undefined, mine ? 1 : 0.5); break;
      case "Heals": sound.play("score", undefined, mine ? 0.7 : 0.4, mine ? 1.25 : 0.7); break;
      case "PesstPays": if (mine) sound.play("score"); break;
      case "Creaks": { const loud = people[this.who[who]!]!.id === "amara" ? config.skills.amara.boards_louder : config.boards.louder; sound.play(`creak_${k}`, floor, loud * 0.4, 0.96 + Math.random() * 0.08); break; }
      case "Jumps": if (s.hatch.open) this.stops.open?.(); break;
    }
  }

  foot(b: Body): void {
    const left = b.foot === 1 ? 0.1 : -0.1;
    void this.sound.step([b.at[0] + left * Math.cos(b.face), 0.05, b.at[1] - left * Math.sin(b.face)], b.pace);
  }

  /** What goes on: the open hatch, and the fall into it. */
  goes(before: State, s: State): void {
    // Whoever has Smart Masochist opens it in silence, and then nothing comes out of it either
    if (s.hatch.open && !this.wasOpen) { this.opened = this.popped; this.popped = false; }
    this.wasOpen = s.hatch.open;
    this.sound.keep("hatch_spirit", s.hatch.open && !this.over && this.opened, 0.75, [0, 0.1, 0]);
    const a = s.archons[0];
    this.sound.keep("archon", !!a && a[4] === 0 && !this.over, 0.6, a ? [a[0], 1.6, a[1]] : [0, 1.6, 0]);
    // When the feet leave the floor
    s.bodies.forEach((b, i) => { const was = before.bodies[i]!; if ((b.act === "jump" && b.part > LEAPS && !(was.act === "jump" && was.part > LEAPS)) || (b.act === "gone" && was.act !== "gone" && was.part <= LEAPS)) this.stops.jump = this.sound.play("jump_in", [0, 0, 0]); });
  }
}
