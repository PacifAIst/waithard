//! What the results page shows.

use crate::body::{Body, TICK};
use crate::emotes::Emote;

/// What one player has done in a match.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Stats {
    /// Hundredths in all rounds together.
    pub points: u32,
    /// Jumps through the hatch.
    pub escapes: u32,
    /// Rivals caught at the hatch.
    pub grabs: u32,
    /// Grabs at air.
    pub missed: u32,
    /// Times that they stamped the hatch shut.
    pub stomps: u32,
    /// Times that they let go of the hatch with TAIT.
    pub fakes: u32,
    /// Fakes for which the rival fell.
    pub fakes_paid: u32,
    /// Items found, on the floor and in lockers.
    pub found: u32,
    /// Items thrown, fired or laid.
    pub used: u32,
    /// Items that hit the rival.
    pub hits: u32,
    /// Hatch points taken.
    pub hatch_points: u32,
    /// Lockers opened.
    pub lockers: u32,
    /// Of these, the empty ones.
    pub empty: u32,
    /// Metres walked.
    pub walked: f32,
    /// Seconds asleep.
    pub dozed: f32,
    /// "Did a pretty good job at least": escaped soon after waking up.
    pub slept_well: bool,
    /// Closed the page.
    pub left: bool,
}

impl Stats {
    pub(crate) fn tick(&mut self, body: &Body) {
        self.walked += body.pace() * TICK;
        if matches!(body.emote, Some((Emote::Doze, _))) {
            self.dozed += TICK;
        }
    }
}
