//! Modes, rounds, clocks, and who wins.

use crate::body::{Act, Body};
use crate::events::What;
use crate::numbers::{points, quick, whole};
use crate::people::Person;
use crate::perks::Picks;
use crate::{Game, hatch, items, locker, ticks, troll, wind};

/// What kind of match it is.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Mode {
    /// One round, with a clock.
    Practice {
        /// How many minutes.
        minutes: f32,
    },
    /// Best of three, and everything that takes long comes ten times faster.
    Quick,
    /// Best of three, without a clock.
    Competition {
        /// Whether the wind blows.
        sudden_death: bool,
    },
}

/// What both have agreed on before the match.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Setup {
    /// What kind of match.
    pub mode: Mode,
    /// All chance comes from this number.
    pub seed: u64,
    /// Who plays.
    pub people: [Person; 2],
    /// And with which perks.
    pub picks: [Picks; 2],
}

impl Setup {
    /// How much sooner items, lockers, wind, shotgun and PESST come.
    pub fn times_faster(&self) -> f32 {
        if self.mode == Mode::Quick {
            quick::TIMES_FASTER
        } else {
            1.0
        }
    }

    /// Whether the wind blows.
    pub fn sudden_death(&self) -> bool {
        match self.mode {
            Mode::Practice { .. } => false,
            Mode::Quick => true,
            Mode::Competition { sudden_death } => sudden_death,
        }
    }

    /// Whether the shotgun can come.
    pub fn overtime(&self) -> bool {
        !matches!(self.mode, Mode::Practice { .. })
    }

    /// How many rounds one has to win.
    pub fn to_win(&self) -> u8 {
        (match self.mode {
            Mode::Practice { .. } => whole::PRACTICE_ROUNDS_TO_WIN,
            _ => whole::ROUNDS_TO_WIN,
        }) as u8
    }

    /// Ticks that a round lasts at most.
    pub fn clock(&self) -> Option<u32> {
        match self.mode {
            Mode::Practice { minutes } => Some(ticks(minutes * 60.0)),
            Mode::Quick => Some(ticks(quick::ROUND_MINUTES * 60.0)),
            Mode::Competition { .. } => None,
        }
    }
}

/// Where a match is.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Phase {
    /// The clock runs down before a round.
    Ready {
        /// Ticks.
        left: u32,
    },
    /// They play.
    Play,
    /// The round is over, and one sees how.
    Pause {
        /// Ticks.
        left: u32,
        /// Who has won it. Nobody, if it is played again.
        won: Option<usize>,
    },
    /// The match is over.
    Over {
        /// Who has won it. 2 if nobody has, or both.
        winner: usize,
    },
}

/// How a match ends.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Ending {
    /// With points, or because somebody has left.
    Played,
    /// An Archon has touched the loser.
    Taken,
    /// Both have broken the loop.
    Both,
    /// Nobody was there any more.
    Asleep,
}

impl Game {
    pub(crate) fn count_down(&mut self) {
        let Phase::Ready { left } = self.phase else {
            return;
        };
        let second = ticks(1.0);
        if left == 0 {
            self.phase = Phase::Play;
            self.event_at(What::RoundBegins, 2, [0.0; 2], i32::from(self.round));
            return;
        }
        if left.is_multiple_of(second) {
            self.event_at(What::Countdown, 2, [0.0; 2], (left / second) as i32);
        }
        self.phase = Phase::Ready { left: left - 1 };
    }

    /// Whether somebody has won the round.
    pub(crate) fn round_over(&mut self) {
        // An Archon was faster
        if self.phase != Phase::Play {
            return;
        }
        let [a, b] = self.points;
        let ahead = (a != b).then_some(usize::from(b > a));
        let enough = a.max(b) >= points::TO_WIN as u32;
        let mut time_is_up = false;
        if let Some(clock) = &mut self.clock {
            *clock = clock.saturating_sub(1);
            time_is_up = *clock == 0;
        }
        let won = match ahead {
            Some(_) if enough || time_is_up => ahead,
            // In Quick match, a tie goes on until the next point
            None if time_is_up && matches!(self.setup.mode, Mode::Practice { .. }) => None,
            _ => return,
        };
        if let Some(who) = won {
            self.wins[who] += 1;
        }
        self.lets_everything_go();
        self.phase = Phase::Pause {
            left: ticks(whole::PAUSE),
            won,
        };
        self.event_at(
            What::RoundOver,
            won.unwrap_or(2),
            [0.0; 2],
            i32::from(self.round),
        );
    }

    /// Hands leave the hatch and whatever else they hold.
    pub(crate) fn lets_everything_go(&mut self) {
        if let Some(who) = self.hatch.user {
            self.interrupt(who, None);
        }
        for body in &mut self.bodies {
            body.throwing = 0;
            if !matches!(body.act, Act::Gone | Act::Held { .. } | Act::Stun { .. }) {
                body.stop();
            }
        }
    }

    pub(crate) fn after_a_round(&mut self) {
        let Phase::Pause { left, won } = self.phase else {
            return;
        };
        if left > 0 {
            self.phase = Phase::Pause {
                left: left - 1,
                won,
            };
            return;
        }
        let by_wins = (0..2).find(|who| self.wins[*who] >= self.setup.to_win());
        let by_archon = (self.ending != Ending::Played).then(|| won.unwrap_or(2));
        if let Some(winner) = by_archon.or(by_wins) {
            self.phase = Phase::Over { winner };
            self.event_at(What::MatchOver, winner, [0.0; 2], 0);
            return;
        }
        if won.is_some() {
            self.round += 1;
        }
        self.new_round();
    }

    /// Everything as at the start, except for what belongs to perks and statistics.
    fn new_round(&mut self) {
        let faster = self.setup.times_faster();
        self.points = [0; 2];
        self.caught = [0; 2];
        self.clock = self.setup.clock();
        for who in 0..2 {
            let held = self.bodies[who].held;
            self.bodies[who] = Body::at_start(who, self.setup.people[who]);
            self.bodies[who].held = held;
            // Nobody drags a warning, a limp or a strike into the next round
            self.conduct[who] = troll::Conduct::default();
            self.perks[who].fooling = 0;
            self.perks[who].secret = false;
        }
        self.hatch = hatch::Hatch::new(&mut self.dice);
        self.floor = items::Floor::new(&mut self.dice, faster);
        self.lockers = locker::Lockers::new(&mut self.dice, faster);
        self.wind = wind::Wind::new(&mut self.dice, faster);
        self.archons.here.clear();
        self.phase = Phase::Ready {
            left: ticks(whole::COUNTDOWN),
        };
    }

    /// `who` has closed the page. The other one wins at once.
    pub fn leaves(&mut self, who: usize) {
        if !matches!(self.phase, Phase::Over { .. }) {
            self.stats[who].left = true;
            self.phase = Phase::Over { winner: 1 - who };
        }
    }

    /// Whom the match belongs to, once it is over.
    pub fn winner(&self) -> Option<usize> {
        match self.phase {
            Phase::Over { winner } => Some(winner),
            _ => None,
        }
    }
}
