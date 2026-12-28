//! What happens to people who only annoy: too many stomps bring a limp, camping on the hatch brings the Camping
//! Police, and whoever goes on brings an Archon. And a match that both have left ends by itself.

use libm::hypotf;

use crate::body::{Act, TICK};
use crate::events::What;
use crate::numbers::{away, camping, troll, wind};
use crate::rounds::{Ending, Phase};
use crate::{AROUND, Game, Keys, far, room, ticks};

/// How many stomps are too many.
const STOMPS: usize = troll::STOMPS as usize;

/// How one player has behaved.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Conduct {
    /// When they last stomped, the latest first.
    stomped: [Option<u32>; STOMPS],
    /// Ticks for which the warning about it still counts.
    pub warned: u32,
    /// Ticks close to the hatch. It runs down again, faster, while they are away from it.
    pub camps: u32,
    /// Ticks for which the Camping Police still pushes.
    blows: u32,
    /// Metres per second, while it does.
    push: [f32; 2],
    /// Limps and pushes that aren't forgotten yet.
    pub strikes: u32,
    /// Ticks since the last one.
    calm: u32,
}

impl Conduct {
    /// Ticks until the Camping Police pushes, once it has said so.
    pub fn pushed_in(&self) -> Option<u32> {
        (self.camps >= ticks(camping::WARNS))
            .then(|| ticks(camping::PUSHES).saturating_sub(self.camps))
    }

    /// How many more stomps bring the limp, if they come before the warning is over.
    pub fn stomps_left(&self, now: u32) -> u32 {
        let recent = self
            .stomped
            .iter()
            .flatten()
            .filter(|t| now - **t < ticks(troll::WITHIN))
            .count();
        (STOMPS - recent.min(STOMPS)) as u32
    }

    /// Whether one more stomp now would have consequences. The CPU asks.
    pub fn one_too_many(&self, now: u32) -> bool {
        self.stomped[STOMPS - 2].is_some_and(|t| now - t < ticks(troll::WITHIN))
    }
}

impl Game {
    /// `who` stamps on the hatch once more.
    pub(crate) fn has_stomped(&mut self, who: usize) {
        let now = self.tick;
        let conduct = &mut self.conduct[who];
        conduct.stomped.rotate_right(1);
        conduct.stomped[0] = Some(now);
        if conduct.stomped[STOMPS - 1].is_none_or(|first| now - first >= ticks(troll::WITHIN)) {
            return;
        }
        conduct.stomped = [None; STOMPS];
        if conduct.warned == 0 {
            conduct.warned = ticks(troll::WARNED);
            self.tells(What::TooManyStomps, who, ticks(troll::WARNED) as i32);
            return;
        }
        conduct.warned = 0;
        self.bodies[who].limp = ticks(troll::LIMPS);
        self.event(What::Limps, who, ticks(troll::LIMPS) as i32);
        self.strike(who);
    }

    /// Nobody stands on the hatch for more than a minute.
    pub(crate) fn camping_police(&mut self) {
        for who in 0..2 {
            let conduct = &mut self.conduct[who];
            conduct.warned = conduct.warned.saturating_sub(1);
            conduct.calm += 1;
            if conduct.strikes > 0 && conduct.calm >= ticks(troll::FORGIVES) {
                conduct.strikes -= 1;
                conduct.calm = 0;
            }
            if conduct.blows > 0 {
                conduct.blows -= 1;
                let (push, blows) = (conduct.push, conduct.blows);
                self.is_blown(who, push, blows);
                continue;
            }
            let at = self.bodies[who].at;
            let long = far(at, [0.0; 2]);
            if long > camping::RADIUS || matches!(self.bodies[who].act, Act::Gone) {
                conduct.camps = conduct.camps.saturating_sub(camping::FORGETS as u32);
                continue;
            }
            conduct.camps += 1;
            let camps = conduct.camps;
            if camps == ticks(camping::WARNS) {
                let left = ticks(camping::PUSHES) - camps;
                self.tells(What::CampingPolice, who, left as i32);
            }
            // Whoever has their hands on the lid is pushed as soon as they let go
            if camps < ticks(camping::PUSHES) || self.bodies[who].place.is_some() {
                continue;
            }
            let way = if long > 1e-3 {
                [at[0] / long, at[1] / long]
            } else {
                let turn = self.dice.part() * AROUND;
                [libm::sinf(turn), libm::cosf(turn)]
            };
            let speed = self.dice.between(camping::PUSH) / wind::LASTS;
            let conduct = &mut self.conduct[who];
            conduct.camps = 0;
            conduct.blows = ticks(wind::LASTS);
            conduct.push = way.map(|w| w * speed);
            self.event(What::Pushed, who, 0);
            self.strike(who);
        }
    }

    /// What pushes `who` at the moment, for the picture.
    pub fn pushes(&self, who: usize) -> [f32; 2] {
        let conduct = &self.conduct[who];
        if conduct.blows > 0 {
            conduct.push
        } else {
            [0.0; 2]
        }
    }

    /// Air pushes `who`: strong at first, then weaker.
    pub(crate) fn is_blown(&mut self, who: usize, push: [f32; 2], left: u32) {
        let k = 2.0 * left as f32 / ticks(wind::LASTS) as f32;
        let other = &self.bodies[1 - who];
        let around = room::Around {
            hole: self.hatch.hole(),
            other: (!matches!(other.act, Act::Gone)).then_some(other.at),
        };
        let body = &mut self.bodies[who];
        if body.place.is_none() && !matches!(body.act, Act::Gone) {
            // In small steps, because one large step could end in a wall and not move at all
            let by = push.map(|p| p * k * TICK);
            let steps = (hypotf(by[0], by[1]) / 0.03).ceil().max(1.0);
            for _ in 0..steps as u32 {
                body.at = room::walk(body.at, by.map(|b| b / steps), &around);
            }
        }
    }

    fn strike(&mut self, who: usize) {
        let conduct = &mut self.conduct[who];
        conduct.strikes += 1;
        conduct.calm = 0;
        if conduct.strikes >= troll::STRIKES as u32 {
            conduct.strikes = 0;
            self.archon_comes(Some(who));
        }
    }

    /// Counts for how long nobody has touched anything, not even the mouse. Says whether that ends the match.
    pub(crate) fn nobody_there(&mut self, keys: [Keys; 2]) -> bool {
        let still = (0..2).all(|who| keys[who] == self.bodies[who].held && !keys[who].walks());
        self.away = if still { self.away + 1 } else { 0 };
        if self.away == ticks(away::AFTER) {
            self.event_at(What::AnybodyThere, 2, [0.0; 2], ticks(away::WARNS) as i32);
        }
        let over = self.away >= ticks(away::AFTER) + ticks(away::WARNS);
        if over {
            self.ending = Ending::Asleep;
            self.phase = Phase::Over { winner: 2 };
            self.event_at(What::MatchOver, 2, [0.0; 2], 0);
        }
        over
    }

    /// Ticks until the match ends because nobody is there.
    pub fn ends_in(&self) -> Option<u32> {
        (self.away >= ticks(away::AFTER))
            .then(|| (ticks(away::AFTER) + ticks(away::WARNS)).saturating_sub(self.away))
    }
}
