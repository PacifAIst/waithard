// What one click does. The left one always does what is most urgent right now, so nobody has to think about keys. The
// right one throws, stomps, or lets go of the lid.
import { config } from "./rules";
import type { State } from "./state";

export type Offer = {
  main: "use" | "grab" | "throw" | null; side: "stomp" | "throw" | null;
  /** The right one lets go of the lid, with the same key as the stomp. */
  lets: boolean;
};
export const NOTHING: Offer = { main: null, side: null, lets: false };

export class Offers {
  /** The last tick in which the hatch was open. */
  private open = -1e9;
  private readonly soon = config.click.grace * config.net.ticks_per_second;

  constructor(private readonly me: 0 | 1) {}

  next(s: State): Offer {
    const my = s.bodies[this.me]!, other = s.bodies[1 - this.me]!, item = my.slot > 0;
    const far = Math.hypot(my.at[0] - other.at[0], my.at[1] - other.at[1]), tries = other.act === "open" || other.act === "jump";
    const near = tries && far < config.grab.reach + config.click.rushes;
    if (s.canHatch && s.hatch.open) this.open = s.tick;
    // The hands are full. But whoever clicks again just before the lid is up jumps at once
    if (my.act) return { main: my.act === "open" ? "use" : null, side: s.canLetGo ? "stomp" : null, lets: s.canLetGo };
    let main: Offer["main"] = null;
    if (s.canTry && (near || (!tries && far < config.grab.reach + config.click.rushes))) main = "grab"; // a moment late is still a grab. A fake only pays because of that
    else if (s.canLocker || (s.canHatch && s.hatch.open)) main = "use";
    else if (s.canHatch) main = s.tick - this.open < this.soon ? null : "use"; // it has just shut, and nobody wants to pull it up by mistake
    else if (item) main = "throw";
    return { main, side: s.canStomp ? "stomp" : item ? "throw" : null, lets: false };
  }
}
