//! The Archons live on time. If nobody touches the hatch for an hour, one of them comes for both, and only salt
//! helps against it. A smaller visit is for people who annoy.

use crate::body::{Act, TICK, towards};
use crate::events::What;
use crate::items::{Ball, Kind};
use crate::numbers::{archon, items, spots};
use crate::rounds::{Ending, Phase};
use crate::{Game, far, ticks};

/// One that is there. Walls and people are nothing to it.
#[derive(Clone, Debug, PartialEq)]
pub struct Archon {
    /// Where.
    pub at: [f32; 2],
    /// Where it looks, in radians.
    pub face: f32,
    /// Ticks since it came.
    pub age: u32,
    /// Metres per second.
    speed: f32,
    /// Whom it has come for, if it isn't both.
    pub hunts: Option<usize>,
    /// Ticks since it was shot.
    pub dies: u32,
}

/// What they know.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Archons {
    /// Ticks since somebody touched the hatch.
    quiet: u32,
    /// The one that is there.
    pub here: Option<Archon>,
    /// Ticks without a shotgun, while one is there.
    unarmed: u32,
}

impl Archons {
    /// Somebody has touched the hatch.
    pub(crate) fn is_fed(&mut self) {
        self.quiet = 0;
    }

    /// Only for tests and pictures: so many ticks have been quiet.
    #[doc(hidden)]
    pub fn starve(&mut self, quiet: u32) {
        self.quiet = quiet;
    }
}

/// The four corners of the shack.
const CORNERS: [[f32; 2]; 4] = [
    spots::SHOTGUN_1,
    spots::SHOTGUN_2,
    spots::SHOTGUN_3,
    spots::SHOTGUN_4,
];

impl Game {
    /// Ticks of quiet until they warn, and until one of them comes.
    fn hunger(&self) -> [u32; 2] {
        let faster = self.setup.times_faster();
        let after = ticks(archon::AFTER / faster);
        [after, after + ticks(archon::WARNS / faster)]
    }

    /// Ticks until one comes, once they have warned.
    pub fn archon_in(&self) -> Option<u32> {
        let [warns, comes] = self.hunger();
        let quiet = self.archons.quiet;
        (self.archons.here.is_none() && quiet >= warns).then(|| comes.saturating_sub(quiet))
    }

    /// One tick of hunger, or of the hunt.
    pub(crate) fn archons(&mut self) {
        if self.archons.here.is_some() {
            self.archon_hunts();
            return;
        }
        if !self.setup.overtime() {
            return;
        }
        self.archons.quiet += 1;
        let [warns, comes] = self.hunger();
        if self.archons.quiet == warns {
            self.event_at(What::ArchonsHungry, 2, [0.0; 2], (comes - warns) as i32);
        }
        if self.archons.quiet >= comes {
            self.archons.quiet = 0;
            self.archon_comes(None);
        }
    }

    /// How far the nearest player is from `at`, or the one who is meant.
    fn nearest(&self, at: [f32; 2], only: Option<usize>) -> f32 {
        (0..2)
            .filter(|who| only.is_none_or(|o| o == *who))
            .map(|who| far(self.bodies[who].at, at))
            .fold(f32::MAX, f32::min)
    }

    /// It stands in some corner, for `hunts` or for both.
    pub(crate) fn archon_comes(&mut self, hunts: Option<usize>) {
        if self.archons.here.is_some() {
            return;
        }
        let mut at = CORNERS[self.dice.below(4)];
        if self.nearest(at, hunts) < items::AWAY_FROM_PLAYERS {
            at = CORNERS
                .into_iter()
                .max_by(|a, b| self.nearest(*a, hunts).total_cmp(&self.nearest(*b, hunts)))
                .unwrap_or(at);
        }
        self.archons.here = Some(Archon {
            at,
            face: towards(at, [0.0; 2]),
            age: 0,
            speed: archon::SPEED[0],
            hunts,
            dies: 0,
        });
        self.event_at(What::ArchonComes, hunts.unwrap_or(2), at, 0);
        if hunts.is_none() {
            self.salt_falls(at);
        }
    }

    /// Only for tests and pictures: one stands there now, for both.
    #[doc(hidden)]
    pub fn stage_archon(&mut self, at: [f32; 2]) {
        self.archon_comes(None);
        if let Some(one) = &mut self.archons.here {
            one.at = at;
        }
    }

    /// Something to defend oneself with, in the corner that is farthest from it.
    fn salt_falls(&mut self, away: [f32; 2]) {
        self.archons.unarmed = 0;
        let has = |b: &crate::body::Body| b.slot == Some(Kind::Shotgun);
        let lies = self.floor.lying.iter().any(|i| i.kind == Kind::Shotgun);
        if lies || self.bodies.iter().any(has) {
            return;
        }
        let at = CORNERS
            .into_iter()
            .max_by(|a, b| far(*a, away).total_cmp(&far(*b, away)))
            .unwrap_or(CORNERS[0]);
        self.appears(Kind::Shotgun, Some(at), None);
        self.event_at(What::ShotgunThere, 2, at, 0);
    }

    fn archon_hunts(&mut self) {
        let Some(mut one) = self.archons.here.take() else {
            return;
        };
        one.age += 1;
        let who = one.hunts.unwrap_or_else(|| {
            usize::from(far(self.bodies[1].at, one.at) < far(self.bodies[0].at, one.at))
        });
        one.speed = if one.hunts.is_some() {
            archon::TROLL_SPEED
        } else {
            (one.speed + archon::GROWS * TICK).min(archon::SPEED[1])
        };
        let to = self.bodies[who].at;
        let long = far(one.at, to);
        if long > 1e-3 {
            one.face = towards(one.at, to);
            let k = (one.speed * TICK / long).min(1.0);
            one.at = [0, 1].map(|i| one.at[i] + (to[i] - one.at[i]) * k);
        }
        let (at, hunts, age) = (one.at, one.hunts, one.age);
        self.archons.here = Some(one);
        if long <= archon::TOUCHES {
            self.archon_takes(who);
        } else if hunts.is_some() && age >= ticks(archon::TROLL_STAYS) {
            self.archons.here = None;
            self.event_at(What::ArchonGoes, who, at, 0);
        } else if hunts.is_none() {
            let armed = self.floor.flying.iter().any(|b| b.kind == Kind::Shotgun)
                || self.floor.lying.iter().any(|i| i.kind == Kind::Shotgun)
                || self.bodies.iter().any(|b| b.slot == Some(Kind::Shotgun));
            self.archons.unarmed = if armed { 0 } else { self.archons.unarmed + 1 };
            if self.archons.unarmed >= ticks(archon::SHOTGUN_AGAIN) {
                self.salt_falls(at);
            }
        }
    }

    /// The match is over for `who`, and the other one has survived.
    fn archon_takes(&mut self, who: usize) {
        self.lets_everything_go();
        let of = ticks(archon::TAKES);
        self.bodies[who].stop();
        self.bodies[who].emote = None;
        self.bodies[who].act = Act::Taken { done: 0, of };
        self.ending = Ending::Taken;
        self.phase = Phase::Pause {
            left: of,
            won: Some(1 - who),
        };
        self.event(What::ArchonTakes, who, 0);
    }

    /// Whether salt flies through it.
    pub(crate) fn salt_meets_archon(&self, ball: &Ball) -> bool {
        self.archons
            .here
            .as_ref()
            .is_some_and(|one| far(one.at, [ball.at[0], ball.at[2]]) <= archon::HIT)
    }

    /// Salt was all that it needed. If it had come for both, both are free now.
    pub(crate) fn archon_dies(&mut self, by: usize) {
        let Some(one) = &mut self.archons.here else {
            return;
        };
        let (at, both) = (one.at, one.hunts.is_none());
        one.dies = 1;
        self.event_at(What::ArchonDies, by, at, i32::from(both));
        if !both {
            self.archons.here = None;
            return;
        }
        self.lets_everything_go();
        self.ending = Ending::Both;
        self.phase = Phase::Pause {
            left: ticks(archon::DIES),
            won: None,
        };
    }

    /// Its end goes on while the match already stands still.
    pub(crate) fn archon_fades(&mut self) {
        if let Some(one) = &mut self.archons.here {
            one.age += 1;
            one.dies += u32::from(one.dies > 0);
        }
    }
}
