//! The Archons live on time. If nobody touches the hatch for an hour, one of them comes for both, and only salt
//! helps against it: whoever has kept a shotgun has one shot. Three of them come for people who annoy.

use crate::body::{Act, TICK, towards};
use crate::events::What;
use crate::items::Ball;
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
    /// Which one of those that came together. It stays the same when another one is gone.
    pub id: u8,
}

/// What they know.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Archons {
    /// Ticks since somebody touched the hatch.
    quiet: u32,
    /// Those that are there.
    pub here: Vec<Archon>,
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
        (self.archons.here.is_empty() && quiet >= warns).then(|| comes.saturating_sub(quiet))
    }

    /// One tick of hunger, or of the hunt.
    pub(crate) fn archons(&mut self) {
        if !self.archons.here.is_empty() {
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

    /// One stands in some corner, for both. Or several stand in all corners but the nearest, for `hunts`.
    pub(crate) fn archon_comes(&mut self, hunts: Option<usize>) {
        if !self.archons.here.is_empty() {
            return;
        }
        let mut places = CORNERS;
        places.sort_by(|a, b| self.nearest(*b, hunts).total_cmp(&self.nearest(*a, hunts)));
        let mut many = archon::TROLL_ARCHONS as usize;
        if hunts.is_none() {
            many = 1;
            let any = CORNERS[self.dice.below(4)];
            if self.nearest(any, hunts) >= items::AWAY_FROM_PLAYERS {
                places[0] = any;
            }
        }
        self.archons.here = places
            .into_iter()
            .take(many)
            .zip(0..)
            .map(|(at, id)| Archon {
                at,
                face: towards(at, [0.0; 2]),
                age: 0,
                speed: archon::SPEED[0],
                hunts,
                dies: 0,
                id,
            })
            .collect();
        let count = self.archons.here.len() as i32;
        self.event_at(What::ArchonComes, hunts.unwrap_or(2), places[0], count);
    }

    /// Only for tests and pictures: one stands there now, for both.
    #[doc(hidden)]
    pub fn stage_archon(&mut self, at: [f32; 2]) {
        self.archon_comes(None);
        if let Some(one) = self.archons.here.first_mut() {
            one.at = at;
        }
    }

    /// Only for tests and pictures: they come for this one now.
    #[doc(hidden)]
    pub fn stage_archons(&mut self, who: usize) {
        self.archon_comes(Some(who));
    }

    fn archon_hunts(&mut self) {
        let mut here = core::mem::take(&mut self.archons.here);
        let mut caught = None;
        for one in &mut here {
            one.age += 1;
            let who = one.hunts.unwrap_or_else(|| {
                usize::from(far(self.bodies[1].at, one.at) < far(self.bodies[0].at, one.at))
            });
            one.speed = if one.hunts.is_some() {
                let waits = one.age < ticks(archon::TROLL_WAITS);
                if waits { 0.0 } else { archon::TROLL_SPEED }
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
            if long <= archon::TOUCHES {
                caught = Some(who);
            }
        }
        keep_apart(&mut here);
        self.archons.here = here;
        if let Some(who) = caught {
            self.archon_takes(who);
            return;
        }
        let tired = |one: &Archon| one.hunts.is_some() && one.age >= ticks(archon::TROLL_STAYS);
        if self.archons.here.iter().any(tired) {
            let gone = core::mem::take(&mut self.archons.here);
            for (one, left) in gone.iter().zip((0..gone.len() as i32).rev()) {
                self.event_at(What::ArchonGoes, one.hunts.unwrap_or(2), one.at, left);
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

    /// Through which of them salt flies.
    pub(crate) fn salt_meets_archon(&self, ball: &Ball) -> Option<usize> {
        self.archons
            .here
            .iter()
            .position(|one| far(one.at, [ball.at[0], ball.at[2]]) <= archon::HIT)
    }

    /// Salt was all that it needed. If it had come for both, both are free now. Those that came for somebody who
    /// annoys go one by one, and there is one shot in a shotgun.
    pub(crate) fn archon_dies(&mut self, by: usize, which: usize) {
        let Some(one) = self.archons.here.get_mut(which) else {
            return;
        };
        let (at, both) = (one.at, one.hunts.is_none());
        one.dies = 1;
        self.event_at(What::ArchonDies, by, at, i32::from(both));
        if !both {
            self.archons.here.remove(which);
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
        for one in &mut self.archons.here {
            one.age += 1;
            one.dies += u32::from(one.dies > 0);
        }
    }
}

/// Several of them don't become one: whoever is close to another one drifts aside.
fn keep_apart(here: &mut [Archon]) {
    for a in 1..here.len() {
        for b in 0..a {
            let long = far(here[a].at, here[b].at);
            if long < archon::APART && long > 1e-3 {
                let k = 0.5 * archon::DRIFTS * TICK / long;
                for i in 0..2 {
                    let by = (here[a].at[i] - here[b].at[i]) * k;
                    here[a].at[i] += by;
                    here[b].at[i] -= by;
                }
            }
        }
    }
}
