//! What the CPU sees and hears, and what it knows from that. It gets nothing that a player wouldn't get.

use hatch_rules::body::{Act, around, towards};
use hatch_rules::emotes::Emote;
use hatch_rules::events::{Event, What};
use hatch_rules::items::Kind;
use hatch_rules::view::view;
use hatch_rules::{Game, far, ticks};
use libm::fabsf;

/// What the rival does, as far as one can see it.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Does {
    /// Stands or walks.
    Nothing,
    /// Pulls the hatch open.
    Opens,
    /// Jumps.
    Jumps,
    /// Can't move, or is busy with a locker.
    Busy,
    /// Sleeps, or pretends to.
    Dozes,
}

/// The rival, seen at one moment.
#[derive(Clone, Copy, Debug)]
pub struct Rival {
    /// Where.
    pub at: [f32; 2],
    /// Metres per second.
    pub speed: [f32; 2],
    /// Where the head turns to.
    pub look: f32,
    /// What it does.
    pub does: Does,
}

/// What eyes and ears got in one tick.
#[derive(Clone, Debug, Default)]
pub struct Seen {
    rival: Option<Rival>,
    /// Open, and who uses it.
    hatch: Option<(bool, Option<usize>)>,
    items: Option<Vec<([f32; 2], Kind)>>,
    sweeps: Vec<[f32; 2]>,
    shines: Option<[bool; 2]>,
    heard: Vec<Event>,
}

/// Half of what a screen shows from left to right, in radians.
const HALF: f32 = 0.82;

impl Seen {
    /// Looks around with the camera of player `me`. Whoever is `away` with their thoughts sees nothing.
    pub fn now(game: &Game, me: usize, look: [f32; 2], away: bool) -> Self {
        let heard = game
            .events
            .iter()
            .filter(|e| e.heard[me] && loud(e, me))
            .copied()
            .collect();
        if away {
            return Self {
                heard,
                ..Self::default()
            };
        }
        let body = &game.bodies[me];
        let v = view(body.at, look[0], look[1], body.person);
        let eye = [v.at[0], v.at[2]];
        let sees = |at: [f32; 2]| fabsf(around(towards(eye, at) - look[0])) < HALF;
        // Through the blur of a snowball, only what is near has a shape
        let clear = |at: [f32; 2]| sees(at) && (body.blur == 0 || far(body.at, at) < 1.3);
        let other = &game.bodies[1 - me];
        let rival = (clear(other.at) && !matches!(other.act, Act::Gone)).then(|| Rival {
            at: other.at,
            speed: other.speed,
            look: other.look[0],
            does: match other.act {
                Act::Open { .. } => Does::Opens,
                Act::Jump { .. } => Does::Jumps,
                Act::Free if matches!(other.emote, Some((Emote::Doze, _))) => Does::Dozes,
                Act::Free => Does::Nothing,
                _ => Does::Busy,
            },
        });
        let items = game
            .floor
            .lying
            .iter()
            .filter(|i| clear(i.at))
            .map(|i| (i.at, i.kind))
            .collect();
        Self {
            rival,
            hatch: clear([0.0; 2]).then_some((game.hatch.open, game.hatch.user)),
            items: Some(items),
            sweeps: game
                .floor
                .sweeps
                .iter()
                .map(|s| s.at)
                .filter(|at| clear(*at))
                .collect(),
            // The light flickers over the whole floor
            shines: Some([0, 1].map(|i| game.lockers.shines[i] > 0)),
            heard,
        }
    }
}

/// Whether a sound says something that is worth knowing.
fn loud(e: &Event, me: usize) -> bool {
    match e.what {
        What::HatchOpens | What::Jumps | What::LockerOpens | What::Throws | What::Creaks => {
            e.who != me
        }
        What::HatchPops
        | What::HatchUp
        | What::HatchSlams
        | What::Catches
        | What::Misses
        | What::LetsGo
        | What::SweepGoes
        | What::SweepLaid
        | What::Hit
        | What::LockerShines
        | What::FakePaid => true,
        _ => false,
    }
}

/// What it believes. Some of it may be old, or wrong.
#[derive(Clone, Debug)]
pub struct Knows {
    /// The rival, when last seen.
    pub rival: Rival,
    /// The tick in which that was.
    pub when: u32,
    /// Since when the rival has been at the hatch.
    pub since: u32,
    /// Whether the hatch is open.
    pub open: bool,
    /// The tick in which it learned that.
    pub open_since: u32,
    /// Items on the floor.
    pub items: Vec<([f32; 2], Kind)>,
    /// Sweeps on the floor.
    pub sweeps: Vec<[f32; 2]>,
    /// Lockers that shine.
    pub shines: [bool; 2],
    /// The rival can't do much until this tick.
    pub weak_until: u32,
    /// How often the rival grabbed at air right after a fake, and how often not.
    pub falls: [u32; 2],
    /// How often the rival let go, and how often not.
    pub fakes: [u32; 2],
    /// Until when the last own fake can still work.
    fake_until: u32,
}

impl Knows {
    /// At the start of a round, both stand where they always stand.
    pub fn new(game: &Game, me: usize) -> Self {
        let other = &game.bodies[1 - me];
        Self {
            rival: Rival {
                at: other.at,
                speed: [0.0; 2],
                look: other.look[0],
                does: Does::Nothing,
            },
            when: game.tick,
            since: 0,
            open: false,
            open_since: 0,
            items: Vec::new(),
            sweeps: Vec::new(),
            shines: [false; 2],
            weak_until: 0,
            falls: [0; 2],
            fakes: [0; 2],
            fake_until: 0,
        }
    }

    /// The same rival, but a new round.
    pub fn again(&self, game: &Game, me: usize) -> Self {
        Self {
            falls: self.falls,
            fakes: self.fakes,
            ..Self::new(game, me)
        }
    }

    /// Learns from what eyes and ears got a moment ago.
    pub fn learn(&mut self, seen: Seen, now: u32, me: usize) {
        if let Some(rival) = seen.rival {
            if matches!(rival.does, Does::Opens | Does::Jumps) && !self.at_hatch() {
                self.since = now;
            }
            self.rival = rival;
            self.when = now;
        }
        if let Some((open, user)) = seen.hatch {
            if open && !self.open {
                self.open_since = now;
            }
            self.open = open;
            if user != Some(1 - me) && self.at_hatch() && seen.rival.is_none() {
                self.rival.does = Does::Nothing;
            }
        }
        if let Some(items) = seen.items {
            // What is out of sight stays in mind until something else is known
            self.items
                .retain(|old| items.iter().any(|new| far(new.0, old.0) < 0.1));
            for item in items {
                if !self.items.iter().any(|old| far(old.0, item.0) < 0.1) {
                    self.items.push(item);
                }
            }
        }
        for at in seen.sweeps {
            if !self.sweeps.iter().any(|old| far(*old, at) < 0.1) {
                self.sweeps.push(at);
            }
        }
        if let Some(shines) = seen.shines {
            self.shines = shines;
        }
        for e in seen.heard {
            self.hears(&e, now, me);
        }
    }

    fn hears(&mut self, e: &Event, now: u32, me: usize) {
        match e.what {
            What::HatchOpens => {
                self.rival.does = Does::Opens;
                self.rival.at = e.at;
                self.since = now;
                self.when = now;
            }
            What::Jumps => {
                if self.rival.does == Does::Opens {
                    self.fakes[1] += 1;
                }
                self.rival.does = Does::Jumps;
                self.rival.at = e.at;
                self.when = now;
                self.since = now;
            }
            What::HatchPops | What::HatchUp => {
                self.open = true;
                self.open_since = now;
            }
            What::HatchSlams => self.open = false,
            What::LetsGo if e.who != me => {
                self.rival.does = Does::Nothing;
                self.fakes[0] += 1;
            }
            What::LetsGo => {
                self.falls[1] += 1;
                self.fake_until = now + ticks(1.0);
            }
            What::Catches => {
                self.rival.does = Does::Busy;
                self.weak_until = now + ticks(1.0);
                self.open = false;
            }
            What::Misses if e.who != me => {
                self.weak_until = now + ticks(0.3);
                if now < self.fake_until {
                    self.falls[0] += 1;
                    self.fake_until = 0;
                }
            }
            What::Hit if e.who != me => self.weak_until = now + ticks(3.0),
            What::SweepGoes => {
                self.sweeps.retain(|s| far(*s, e.at) > 0.1);
                if e.who != me {
                    self.weak_until = now + ticks(0.8);
                }
            }
            What::LockerOpens | What::Creaks | What::Throws => {
                self.rival.at = e.at;
                self.when = now;
            }
            _ => {}
        }
    }

    /// Whether the rival opens the hatch or jumps.
    pub fn at_hatch(&self) -> bool {
        matches!(self.rival.does, Does::Opens | Does::Jumps)
    }
}
