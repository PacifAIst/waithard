//! Grabbing the other one at the hatch: half a point. Grabbing at air: empty hands for a moment.

use libm::fabsf;

use crate::body::{Act, around, towards};
use crate::events::What;
use crate::numbers::{grab, points};
use crate::{Game, Keys, far, ticks};

impl Game {
    /// Hands reach out, catch somebody or stay empty.
    pub(crate) fn grabs(&mut self, keys: [Keys; 2]) {
        for who in 0..2 {
            let body = &self.bodies[who];
            if keys[who].grab && !body.held.grab && body.free() && self.can_try_to_grab(who) {
                let of = ticks(grab::ACTIVE) + ticks(body.person.misses());
                let turn = around(keys[who].turn());
                let body = &mut self.bodies[who];
                body.act = Act::Grab { done: 0, of };
                body.wants = turn;
                body.throwing = 0;
                self.event(What::Grabs, who, 0);
                // The rival has just let go of the hatch, and it was a fake
                if self.perks[1 - who].fooling > 0 && self.reaches(who) {
                    self.perks[1 - who].fooling = 0;
                    self.stats[1 - who].fakes_paid += 1;
                    self.event(What::FakePaid, 1 - who, 0);
                    self.score(1 - who, points::FAKE as u32, true);
                }
            }
        }
        for who in 0..2 {
            if let Act::Grab { done, .. } = self.bodies[who].act
                && done < ticks(grab::ACTIVE)
                && self.bodies[1 - who].at_the_hatch()
                && self.reaches(who)
            {
                self.catches(who);
            }
        }
        self.hands_go_on();
    }

    /// Hands that hold someone, or nobody, let go after a while.
    pub(crate) fn hands_go_on(&mut self) {
        for who in 0..2 {
            let empty = match &mut self.bodies[who].act {
                Act::Grab { done, of } => {
                    *done += 1;
                    if *done >= *of {
                        self.bodies[who].stop();
                        false
                    } else {
                        *done == ticks(grab::ACTIVE)
                    }
                }
                Act::Held { done, of, .. } => {
                    *done += 1;
                    if *done >= *of {
                        self.bodies[who].stop();
                    }
                    false
                }
                _ => false,
            };
            if empty {
                self.stats[who].missed += 1;
                self.event(What::Misses, who, 0);
            }
        }
    }

    /// Hands reach out only when there is a reason: the other one is at the hatch, or was a moment ago.
    pub fn can_try_to_grab(&self, who: usize) -> bool {
        self.bodies[1 - who].at_the_hatch() || self.perks[1 - who].fooling > 0
    }

    /// Whether the hands of `who` could hold the other one now.
    pub fn reaches(&self, who: usize) -> bool {
        let (me, other) = (&self.bodies[who], &self.bodies[1 - who]);
        let off = around(towards(me.at, other.at) - me.wants);
        far(me.at, other.at) <= grab::REACH && fabsf(off) <= grab::ANGLE.to_radians()
    }

    fn catches(&mut self, who: usize) {
        let other = 1 - who;
        let jumped = i32::from(matches!(self.bodies[other].act, Act::Jump { .. }));
        self.interrupt(other, Some(who));
        self.hurts(other);
        let (me, them) = (self.bodies[who].at, self.bodies[other].at);
        let long = far(me, them).max(1e-3);
        let k = grab::APART / long;
        let place = [
            them[0] + (me[0] - them[0]) * k,
            them[1] + (me[1] - them[1]) * k,
        ];
        let held = ticks(grab::HELD);
        let recovers = self.bodies[other].person.recovers();
        let (a, b) = (towards(place, them), towards(them, place));
        let body = &mut self.bodies[who];
        body.act = Act::Held {
            done: 0,
            of: held,
            caught: false,
        };
        body.place = Some(place);
        body.wants = a;
        let body = &mut self.bodies[other];
        body.act = Act::Held {
            done: 0,
            of: ticks(grab::HELD * recovers),
            caught: true,
        };
        body.place = Some(them);
        body.wants = b;
        self.stats[who].grabs += 1;
        self.event(What::Catches, who, jumped);
        self.score(who, points::GRAB as u32, true);
    }

    /// The rival has done something to `who`. Only Smart Masochist counts it.
    pub(crate) fn hurts(&mut self, who: usize) {
        if self.perks[who].hit() {
            self.bodies[who].asks = true;
        }
    }

    /// `who` can't move for a while. At the hatch, that interrupts, unless STML is stronger.
    pub(crate) fn stun(&mut self, who: usize, seconds: f32, by: Option<usize>, burnt: bool) {
        use crate::perks::Perk;
        if matches!(
            self.bodies[who].act,
            Act::Gone | Act::Held { .. } | Act::Taken { .. }
        ) {
            return;
        }
        if self.bodies[who].at_the_hatch() {
            if self.perks[who].works(Perk::Stml) {
                return;
            }
            self.interrupt(who, by);
        }
        if let Act::Locker { which, .. } = self.bodies[who].act {
            self.locker_left_alone(which);
        }
        let of = ticks(seconds * self.bodies[who].person.recovers());
        let body = &mut self.bodies[who];
        body.stop();
        body.throwing = 0;
        body.emote = None;
        body.act = Act::Stun { done: 0, of, burnt };
    }
}
