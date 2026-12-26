// What one click does. The left one always does what is most urgent right now, so nobody has to think about keys. The
// right one throws, or stomps.
import { config } from "./rules";
import type { State } from "./state";

export type Offer = {
  main: "use" | "grab" | "throw" | null; side: "stomp" | "throw" | null;
  /** With TAIT, one click takes hold of the hatch, and the next one lets go. */
  holds: boolean; busy: boolean;
};
export const NOTHING: Offer = { main: null, side: null, holds: false, busy: false };

export class Offers {
  /** The last ticks in which one could grab, and in which the hatch was open. */
  private grab = -1e9;
  private open = -1e9;
  private readonly soon = config.click.grace * config.net.ticks_per_second;

  constructor(private readonly me: 0 | 1, private readonly tait: boolean) {}

  next(s: State): Offer {
    const my = s.bodies[this.me]!, other = s.bodies[1 - this.me]!, item = my.slot > 0;
    const far = Math.hypot(my.at[0] - other.at[0], my.at[1] - other.at[1]), tries = other.act === "open" || other.act === "jump";
    const near = tries && far < config.grab.reach + config.click.rushes;
    if (near) this.grab = s.tick;
    if (s.canHatch && s.hatch.open) this.open = s.tick;
    const ready = this.tait && s.perks.rest === 0, busy = my.act === "open" || my.act === "jump";
    if (my.act) return { main: null, side: null, holds: ready, busy }; // the hands are full
    let main: Offer["main"] = null;
    if (near || (s.tick - this.grab < this.soon && !s.hatch.open)) main = "grab"; // a moment late is still a grab. A fake only pays because of that
    else if (s.canLocker || (s.canHatch && s.hatch.open)) main = "use";
    else if (s.canHatch) main = s.tick - this.open < this.soon ? null : "use"; // it has just shut, and nobody wants to pull it up by mistake
    else if (item) main = "throw";
    return { main, side: s.canStomp ? "stomp" : item ? "throw" : null, holds: ready && !s.canLocker, busy };
  }
}
