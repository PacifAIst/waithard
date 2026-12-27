//! The broken salt shotgun of long matches in which nobody has scored.

use crate::events::What;
use crate::items::Kind;
use crate::numbers::{shotgun, spots};
use crate::{Game, far, ticks};

/// How long the match has gone on without a point.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Overtime {
    /// Ticks of play so far.
    quiet: u32,
    /// Ticks at which it comes next. 0 for the first time.
    due: u32,
    /// Someone has a point. It never comes again.
    scored: bool,
}

impl Overtime {
    /// Someone has scored.
    pub(crate) fn somebody_scored(&mut self) {
        self.scored = true;
    }
}

/// The four corners of the shack where it can lie.
const PLACES: [[f32; 2]; 4] = [
    spots::SHOTGUN_1,
    spots::SHOTGUN_2,
    spots::SHOTGUN_3,
    spots::SHOTGUN_4,
];

impl Game {
    /// After an hour without a point, it lies there for some seconds, and again every few minutes.
    pub(crate) fn shotgun_comes(&mut self) {
        if !self.setup.overtime() || self.overtime.scored {
            return;
        }
        let faster = self.setup.times_faster();
        self.overtime.quiet += 1;
        let due = if self.overtime.due == 0 {
            ticks(shotgun::AFTER / faster)
        } else {
            self.overtime.due
        };
        if self.overtime.quiet < due {
            return;
        }
        self.overtime.due = self.overtime.quiet + ticks(self.dice.between(shotgun::AGAIN) / faster);
        // Whoever wants salt against an Archon has to have it before the bell rings
        if self.archon_in().is_some() || !self.archons.here.is_empty() {
            return;
        }
        let near = |at: [f32; 2]| {
            self.bodies
                .iter()
                .map(|b| far(b.at, at))
                .fold(f32::MAX, f32::min)
        };
        let at = PLACES
            .into_iter()
            .max_by(|a, b| near(*a).total_cmp(&near(*b)))
            .unwrap_or(PLACES[0]);
        let stays = ticks(self.dice.between(shotgun::STAYS));
        self.appears(Kind::Shotgun, Some(at), Some(stays));
        self.event_at(What::ShotgunThere, 2, at, 0);
    }
}
