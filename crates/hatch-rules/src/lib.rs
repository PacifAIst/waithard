//! The rules of Wait Hard. [`Game::tick`] takes the keys of both players and moves the game on by one
//! sixtieth of a second. It knows no clock, no network and no screen, and gives the same result on every
//! computer, because both players' computers run it at the same time.
//!
//! Times are counted in ticks, points in hundredths. Section 5 of `PLAN.md` says what happens in which order.

// Ticks, stacks and hundredths are small numbers. They fit into everything they are turned into here.
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_possible_wrap,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

pub mod archon;
pub mod body;
pub mod chance;
pub mod eggs;
pub mod emotes;
pub mod events;
pub mod grab;
pub mod hatch;
pub mod items;
pub mod locker;
pub mod overtime;
pub mod people;
pub mod perks;
pub mod room;
pub mod rounds;
pub mod stats;
pub mod sweep;
pub mod troll;
pub mod view;
pub mod wind;

/// Every number of the game, from `config.toml`, and the walls, from `cabin.toml`.
#[allow(clippy::unreadable_literal, clippy::excessive_precision)]
pub mod numbers {
    include!(concat!(env!("OUT_DIR"), "/numbers.rs"));
}

use body::{Act, Body};
use chance::Dice;
use events::{Event, What};
use libm::hypotf;
use perks::Perks;
use rounds::{Phase, Setup};

/// What one player presses in one tick, and where they look.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
#[allow(clippy::struct_excessive_bools)]
pub struct Keys {
    /// 1 forward, -1 back.
    pub ahead: i8,
    /// 1 to the right, -1 to the left.
    pub side: i8,
    /// Left shift.
    pub run: bool,
    /// Hatch and locker.
    pub using: bool,
    /// Grab.
    pub grab: bool,
    /// Throw, fire or lay down.
    pub throw: bool,
    /// Stamp on the open hatch.
    pub stomp: bool,
    /// The emote that was chosen in this tick, 0 for none. See [`emotes::Emote`].
    pub emote: u8,
    /// Where the camera looks, once around in 65,536 steps. 0 looks along +z, and it grows towards +x.
    pub turn: u16,
    /// How far up it looks, in the same steps.
    pub tilt: i16,
}

/// One full turn, in radians.
pub const AROUND: f32 = core::f32::consts::TAU;

impl Keys {
    /// Where the camera looks, in radians.
    pub fn turn(self) -> f32 {
        f32::from(self.turn) / 65536.0 * AROUND
    }

    /// How far up the camera looks, in radians.
    pub fn tilt(self) -> f32 {
        f32::from(self.tilt) / 65536.0 * AROUND
    }

    /// Whether one of the four keys for walking is down.
    pub fn walks(self) -> bool {
        self.ahead != 0 || self.side != 0
    }
}

/// Seconds in ticks.
pub fn ticks(seconds: f32) -> u32 {
    (seconds * numbers::net::TICKS_PER_SECOND + 0.5) as u32
}

/// How far it is between two places.
pub fn far(a: [f32; 2], b: [f32; 2]) -> f32 {
    hypotf(a[0] - b[0], a[1] - b[1])
}

/// Everything there is to know about a match.
#[derive(Clone, Debug, PartialEq)]
pub struct Game {
    /// Ticks since the start.
    pub tick: u32,
    /// What was agreed on before.
    pub setup: Setup,
    /// All chance comes from here.
    pub dice: Dice,
    /// Before, in, between or after the rounds.
    pub phase: Phase,
    /// 1, 2 or 3.
    pub round: u8,
    /// Rounds that each has won.
    pub wins: [u8; 2],
    /// Hundredths in this round.
    pub points: [u32; 2],
    /// How many of them came from grabs. WH takes only these.
    pub caught: [u32; 2],
    /// Ticks until the round is over, where it has a clock.
    pub clock: Option<u32>,
    /// Both players.
    pub bodies: [Body; 2],
    /// Their perks.
    pub perks: [Perks; 2],
    /// The hatch.
    pub hatch: hatch::Hatch,
    /// What lies on the floor and flies through the air.
    pub floor: items::Floor,
    /// Both lockers.
    pub lockers: locker::Lockers,
    /// The gusts against people who only stand there.
    pub wind: wind::Wind,
    /// The shotgun of long matches without a point.
    pub overtime: overtime::Overtime,
    /// What comes if nobody touches the hatch for an hour.
    pub archons: archon::Archons,
    /// Who has annoyed whom.
    pub conduct: [troll::Conduct; 2],
    /// Ticks for which nobody has touched anything, not even the mouse.
    pub away: u32,
    /// How the match ends.
    pub ending: rounds::Ending,
    /// What nobody is told about.
    pub eggs: eggs::Eggs,
    /// What the results page shows.
    pub stats: [stats::Stats; 2],
    /// What happened in this tick.
    pub events: Vec<Event>,
}

impl Game {
    /// Both stand in front of their lockers and look at the hatch.
    pub fn new(setup: Setup) -> Self {
        let mut dice = Dice::new(setup.seed);
        let faster = setup.times_faster();
        Self {
            tick: 0,
            phase: Phase::Ready {
                left: ticks(numbers::whole::COUNTDOWN),
            },
            round: 1,
            wins: [0; 2],
            points: [0; 2],
            caught: [0; 2],
            clock: setup.clock(),
            bodies: [0, 1].map(|who| Body::at_start(who, setup.people[who])),
            perks: setup.picks.map(Perks::new),
            hatch: hatch::Hatch::new(&mut dice),
            floor: items::Floor::new(&mut dice, faster),
            lockers: locker::Lockers::new(&mut dice, faster),
            wind: wind::Wind::new(&mut dice, faster),
            overtime: overtime::Overtime::default(),
            archons: archon::Archons::default(),
            conduct: Default::default(),
            away: 0,
            ending: rounds::Ending::Played,
            eggs: eggs::Eggs::default(),
            stats: Default::default(),
            events: Vec::new(),
            dice,
            setup,
        }
    }

    /// The next sixtieth of a second.
    pub fn tick(&mut self, keys: [Keys; 2]) {
        self.events.clear();
        match self.phase {
            Phase::Ready { .. } => {
                self.count_down();
                self.look_only(keys);
            }
            Phase::Play => self.play(keys),
            Phase::Pause { .. } => {
                // Nobody walks any more. One can still look around, laugh or be angry
                let stand = keys.map(|k| Keys {
                    ahead: 0,
                    side: 0,
                    ..k
                });
                self.effects_run_down();
                self.walk_all(stand);
                self.emotes(stand);
                self.hands_go_on();
                self.archon_fades();
                self.hatch.lid_moves(&mut self.events);
                self.after_a_round();
            }
            Phase::Over { .. } => {}
        }
        for (body, keys) in self.bodies.iter_mut().zip(keys) {
            body.held = keys;
        }
        self.tick += 1;
    }

    /// One tick of a round, in the order of section 5.
    fn play(&mut self, keys: [Keys; 2]) {
        if self.nobody_there(keys) {
            return;
        }
        self.effects_run_down();
        for who in 0..2 {
            let faster = self.setup.times_faster();
            if self.perks[who].tick(keys[who].walks(), faster) {
                self.event(What::PesstPays, who, 0);
                self.score(who, numbers::perks::pesst::POINTS as u32, false);
            }
        }
        self.walk_all(keys);
        self.wind_blows(keys);
        self.camping_police();
        self.balls_fly();
        self.sweeps_go_off();
        self.pick_up();
        self.throws(keys);
        self.lockers(keys);
        self.emotes(keys);
        self.watches();
        self.grabs(keys);
        self.stomps(keys);
        self.at_the_hatch(keys);
        self.by_chance();
        self.archons();
        self.eggs.tick(self.tick, &self.bodies);
        for who in 0..2 {
            self.stats[who].tick(&self.bodies[who]);
        }
        self.round_over();
    }

    /// Before a round, one can look around.
    fn look_only(&mut self, keys: [Keys; 2]) {
        for (body, keys) in self.bodies.iter_mut().zip(keys) {
            body.look = [keys.turn(), keys.tilt()];
        }
    }

    fn effects_run_down(&mut self) {
        for body in &mut self.bodies {
            body.effects_run_down();
        }
    }

    /// Both walk. Who goes first changes with every tick, so that nobody has an advantage in the narrow places.
    fn walk_all(&mut self, keys: [Keys; 2]) {
        let hole = self.hatch.hole();
        let first = (self.tick % 2) as usize;
        for who in [first, 1 - first] {
            let other = &self.bodies[1 - who];
            let around = room::Around {
                hole,
                other: (!matches!(other.act, Act::Gone)).then_some(other.at),
            };
            self.bodies[who].tick(keys[who], &around);
            if let Some(board) = self.bodies[who].creaks() {
                self.event(What::Creaks, who, board);
            }
        }
        self.keep_apart(hole);
    }

    /// If the two are inside each other after all, because one was pushed off the hatch, they part again.
    fn keep_apart(&mut self, hole: bool) {
        let [a, b] = [self.bodies[0].at, self.bodies[1].at];
        let need = 2.0 * numbers::walking::BODY - far(a, b);
        if need < 2e-3 || self.bodies.iter().any(|b| matches!(b.act, Act::Gone)) {
            return;
        }
        let long = far(a, b);
        let way = if long > 1e-3 {
            [(b[0] - a[0]) / long, (b[1] - a[1]) / long]
        } else {
            [0.0, 1.0]
        };
        let step = need.min(numbers::walking::SQUEEZE * body::TICK);
        let fixed = [0, 1].map(|who| self.bodies[who].place.is_some());
        let share = match fixed {
            [true, false] => [0.0, 1.0],
            [false, true] => [1.0, 0.0],
            _ => [0.5, 0.5],
        };
        let around = room::Around { hole, other: None };
        for (body, k) in self
            .bodies
            .iter_mut()
            .zip([-step * share[0], step * share[1]])
        {
            body.at = room::walk(body.at, [way[0] * k, way[1] * k], &around);
        }
    }

    /// What nobody does: the hatch by itself, new items, shining lockers, the shotgun.
    fn by_chance(&mut self) {
        self.hatch_by_itself();
        self.items_come();
        self.lockers_shine();
        self.shotgun_comes();
    }

    /// Notes something that happened where `who` stands, for both to hear.
    pub(crate) fn event(&mut self, what: What, who: usize, n: i32) {
        self.event_at(what, who, self.bodies[who].at, n);
    }

    /// The same, but only `who` is told.
    pub(crate) fn tells(&mut self, what: What, who: usize, n: i32) {
        self.event(what, who, n);
        if let Some(event) = self.events.last_mut() {
            event.heard[1 - who] = false;
        }
    }

    /// 1983: a finger that points at the rival, and the first step they take after that.
    fn watches(&mut self) {
        for who in 0..2 {
            if !self.perks[who].picks.has(perks::Perk::P1983) {
                continue;
            }
            let (me, rival) = (&self.bodies[who], &self.bodies[1 - who]);
            let off = body::around(body::towards(me.at, rival.at) - me.wants);
            if me.emote == Some((emotes::Emote::Point, 0))
                && self.perks[who].watch == perks::Watch::Ready
                && off.abs() <= numbers::perks::p1983::AIM.to_radians()
            {
                self.perks[who].watch = perks::Watch::Looks(0);
                self.tells(What::Watches, who, 0);
            }
            let moves = !self.bodies[1 - who].free() || self.bodies[1 - who].pace() > 0.05;
            if self.perks[who].watches(moves) {
                self.tells(What::Alarm, who, 0);
            }
        }
    }

    /// The same for something that happened elsewhere.
    pub(crate) fn event_at(&mut self, what: What, who: usize, at: [f32; 2], n: i32) {
        self.events.push(Event {
            what,
            who,
            at,
            n,
            heard: [true; 2],
        });
    }

    /// `who` gets points. `counts` is whether they keep the shotgun away.
    pub fn score(&mut self, who: usize, hundredths: u32, counts: bool) {
        self.points[who] += hundredths;
        self.stats[who].points += hundredths;
        if counts {
            self.overtime.somebody_scored();
        }
        self.event(What::Points, who, hundredths as i32);
    }

    /// The points of both, as player `me` may know them. Nobody is told about the PESST of the rival before the
    /// round is over.
    pub fn points_for(&self, me: usize) -> [u32; 2] {
        let mut points = self.points;
        let rival = 1 - me;
        if self.phase == Phase::Play && self.perks[rival].secret {
            points[rival] = points[rival].saturating_sub(numbers::perks::pesst::POINTS as u32);
        }
        points
    }

    /// What two computers compare to see whether they still play the same game.
    pub fn fingerprint(&self) -> u64 {
        struct Hash(u64);
        impl core::fmt::Write for Hash {
            fn write_str(&mut self, s: &str) -> core::fmt::Result {
                for b in s.bytes() {
                    self.0 = (self.0 ^ u64::from(b)).wrapping_mul(0x0100_0000_01b3);
                }
                Ok(())
            }
        }
        let mut hash = Hash(0xcbf2_9ce4_8422_2325);
        // Writing into a number can't fail
        let _ = core::fmt::Write::write_fmt(&mut hash, format_args!("{self:?}"));
        hash.0
    }
}
