//! The hatch: shut, open, or in somebody's hands. Whoever jumps in wins the round.

use crate::body::{Act, Body, towards};
use crate::chance::Dice;
use crate::events::{Event, What};
use crate::numbers::perks::pwf;
use crate::numbers::{hatch, points, title, walking};
use crate::perks::Perk;
use crate::{Game, Keys, far, ticks};

/// The state of the hatch.
#[derive(Clone, Debug, PartialEq)]
pub struct Hatch {
    /// Whether one can jump in at once.
    pub open: bool,
    /// Ticks until it opens or shuts by itself. It waits while somebody uses it.
    pub left: u32,
    /// Who opens it or jumps in.
    pub user: Option<usize>,
    /// Who has pulled it open. Nobody, while it is shut or if it opened by itself.
    pub opener: Option<usize>,
    /// How far the lid is open, 0 to 1. Only for the picture, and for who stands in its way.
    pub lid: f32,
    /// Ticks since the lid began to fall, and from where.
    falls: Option<(u32, f32)>,
}

/// In the middle of the floor.
const MIDDLE: [f32; 2] = [0.0, 0.0];

impl Hatch {
    /// Shut.
    pub fn new(dice: &mut Dice) -> Self {
        Self {
            open: false,
            left: ticks(dice.between(hatch::OPENS_AFTER)),
            user: None,
            opener: None,
            lid: 0.0,
            falls: None,
        }
    }

    /// Whether nobody can stand on it now.
    pub fn hole(&self) -> bool {
        self.lid > 0.15
    }

    /// It falls shut and waits again.
    fn shuts(&mut self, dice: &mut Dice) {
        self.open = false;
        self.user = None;
        self.opener = None;
        self.left = ticks(dice.between(hatch::OPENS_AFTER));
        self.drops();
    }

    /// Only the lid falls.
    fn drops(&mut self) {
        if self.lid > 0.0 && self.falls.is_none() {
            self.falls = Some((0, self.lid));
        }
    }

    /// The lid is where the hands are, or springs open, or falls.
    pub(crate) fn lid_moves(&mut self, events: &mut Vec<Event>) {
        if let Some((t, from)) = &mut self.falls {
            *t += 1;
            let k = *t as f32 / ticks(hatch::FALLS) as f32;
            self.lid = *from * (1.0 - k * k).max(0.0);
            if k >= 1.0 {
                self.falls = None;
                self.lid = 0.0;
                events.push(Event {
                    what: What::HatchSlams,
                    who: 2,
                    at: MIDDLE,
                    n: 0,
                    heard: [true; 2],
                });
            }
        } else if self.open && self.lid < 1.0 {
            self.lid = (self.lid + 1.0 / ticks(hatch::SPRINGS) as f32).min(1.0);
        }
    }
}

/// The three sides from which one can use it. The hinges are on the fourth.
pub const SIDES: [[f32; 2]; 3] = [
    [-hatch::STANDS, 0.0],
    [hatch::STANDS, 0.0],
    [0.0, hatch::STANDS],
];

/// How far the lid is up when the opening has come this far, 0 to 1. First the hands have to find it.
pub fn lifted(part: f32) -> f32 {
    let k = ((part - 0.14) / 0.82).clamp(0.0, 1.0);
    k * k * (3.0 - 2.0 * k)
}

impl Game {
    /// Letting go, opening, jumping, and who starts.
    pub(crate) fn at_the_hatch(&mut self, keys: [Keys; 2]) {
        for who in 0..2 {
            if self.bodies[who].at_the_hatch() {
                self.goes_on(who, keys[who]);
            }
        }
        let wants = [0, 1].map(|who| {
            let body = &self.bodies[who];
            keys[who].using
                && !body.held.using
                && body.free()
                && far(body.at, MIDDLE) <= hatch::REACH
                && !self.foot_comes(1 - who)
        });
        if self.hatch.user.is_none() {
            let how_far = [0, 1].map(|who| far(self.bodies[who].at, MIDDLE));
            let who = match wants {
                [false, false] => return,
                [true, false] => 0,
                [false, true] => 1,
                _ if (how_far[0] - how_far[1]).abs() < 1e-4 => self.dice.below(2),
                _ => usize::from(how_far[1] < how_far[0]),
            };
            self.begins(who);
        }
    }

    /// One tick more at the hatch.
    fn goes_on(&mut self, who: usize, keys: Keys) {
        let held = self.bodies[who].held;
        let cancels = keys.stomp && !held.stomp;
        let clicks = keys.using && !held.using;
        let (opens, jumps) = (self.perks[who].opens(), self.perks[who].jumps());
        match &mut self.bodies[who].act {
            Act::Open { .. } if cancels => {
                self.bodies[who].stop();
                self.perks[who].lets_go();
                self.stats[who].fakes += 1;
                self.hatch.user = None;
                self.hatch.drops();
                self.event(What::LetsGo, who, 0);
            }
            Act::Open { done, of, eager } => {
                *done += opens;
                *eager |= clicks && *of - *done <= ticks(hatch::EARLY) as f32 * opens;
                self.hatch.lid = lifted(*done / *of);
                if *done >= *of {
                    let eager = *eager;
                    self.is_up(who);
                    if eager {
                        self.begins(who);
                    }
                }
            }
            Act::Jump { done, of } => {
                *done += jumps;
                if *done >= *of {
                    self.escapes(who);
                }
            }
            _ => {}
        }
    }

    /// `who` has pulled the lid all the way up. Now it stands open for both, and jumping takes a click of its own.
    fn is_up(&mut self, who: usize) {
        self.bodies[who].stop();
        self.hatch.open = true;
        self.hatch.opener = Some(who);
        self.hatch.lid = 1.0;
        self.hatch.user = None;
        self.hatch.left = ticks(self.dice.between(hatch::STAYS_OPEN));
        let silent = self.perks[who].picks.has(Perk::SmartMasochist);
        self.event_at(What::HatchUp, who, MIDDLE, self.hatch.left as i32);
        if let Some(event) = self.events.last_mut() {
            event.heard[1 - who] = !silent;
        }
    }

    /// Whether `who` stamps, and the foot has not landed yet.
    fn foot_comes(&self, who: usize) -> bool {
        matches!(self.bodies[who].act, Act::Stomp { done, .. } if done < ticks(hatch::STOMP_LANDS))
    }

    /// `who` takes hold of the lid, or jumps at once.
    fn begins(&mut self, who: usize) {
        let other = self.bodies[1 - who].at;
        let mine = self.bodies[who].at;
        let room = 2.0 * walking::BODY;
        let side = SIDES
            .into_iter()
            .filter(|s| far(*s, other) >= room)
            .min_by(|a, b| far(*a, mine).total_cmp(&far(*b, mine)))
            .unwrap_or(SIDES[0]);
        let body = &mut self.bodies[who];
        body.place = Some(side);
        body.wants = towards(side, MIDDLE);
        body.throwing = 0;
        self.hatch.user = Some(who);
        self.hatch.falls = None;
        self.archons.is_fed();
        if self.hatch.open {
            let of = ticks(hatch::JUMP) as f32 * self.perks[who].jump_time(self.round);
            self.bodies[who].act = Act::Jump { done: 0.0, of };
            self.event(What::Jumps, who, of as i32);
        } else {
            self.bodies[who].act = Act::Open {
                done: 0.0,
                of: ticks(hatch::OPENING) as f32,
                eager: false,
            };
            self.event(What::HatchOpens, who, 0);
            let silent = self.perks[who].picks.has(Perk::SmartMasochist);
            if let Some(event) = self.events.last_mut() {
                event.at = MIDDLE;
                event.heard[1 - who] = !silent;
            }
        }
    }

    /// Whoever stands at an open hatch can stamp it shut, so that nobody gets out. Whoever has already begun to jump
    /// is too far for a foot: then only hands help. And nobody begins to jump under a foot that comes down.
    pub(crate) fn stomps(&mut self, keys: [Keys; 2]) {
        for who in 0..2 {
            if keys[who].stomp && !self.bodies[who].held.stomp && self.can_stomp(who) {
                let body = &mut self.bodies[who];
                body.act = Act::Stomp {
                    done: 0,
                    of: ticks(hatch::STOMP),
                };
                body.wants = towards(body.at, MIDDLE);
                body.throwing = 0;
                self.archons.is_fed();
                self.has_stomped(who);
            }
        }
        for who in 0..2 {
            let Act::Stomp { done, of } = &mut self.bodies[who].act else {
                continue;
            };
            *done += 1;
            let (lands, over) = (*done == ticks(hatch::STOMP_LANDS), *done >= *of);
            if lands {
                let shut = self.hatch.open && self.hatch.user.is_none();
                // PWF pays only for a hatch that the rival has opened, or nobody
                let pays = shut && self.hatch.opener != Some(who) && self.perks[who].fire;
                if shut {
                    self.hatch.shuts(&mut self.dice);
                    self.stats[who].stomps += 1;
                }
                self.event_at(What::Stomps, who, MIDDLE, i32::from(shut));
                if pays {
                    self.perks[who].fire = false;
                    self.event(What::FirePays, who, pwf::POINTS as i32);
                    self.score(who, pwf::POINTS as u32, true);
                }
            }
            if over {
                self.bodies[who].stop();
            }
        }
    }

    /// Whether `who` can stamp on it now.
    pub fn can_stomp(&self, who: usize) -> bool {
        self.hatch.open && self.bodies[who].limp == 0 && self.can_use_hatch(who)
    }

    fn escapes(&mut self, who: usize) {
        self.bodies[who].act = Act::Gone;
        self.bodies[who].place = None;
        self.stats[who].escapes += 1;
        if self.bodies[who].awake <= ticks(title::ESCAPE_WITHIN) {
            self.stats[who].slept_well = true;
        }
        self.hatch.shuts(&mut self.dice);
        self.event_at(What::Escapes, who, MIDDLE, 0);
        self.score(who, points::ESCAPE as u32, true);
    }

    /// Somebody at the hatch was grabbed or stunned, `by` the other one or by their own fault. The lid falls.
    pub(crate) fn interrupt(&mut self, who: usize, by: Option<usize>) {
        if !self.bodies[who].at_the_hatch() {
            return;
        }
        self.bodies[who].stop();
        self.hatch.shuts(&mut self.dice);
        if by == Some(1 - who) {
            self.perks[who].interrupted();
        }
    }

    /// Nobody touches it, and it opens or shuts.
    pub(crate) fn hatch_by_itself(&mut self) {
        self.hatch.lid_moves(&mut self.events);
        if self.hatch.user.is_some() || (0..2).any(|who| self.foot_comes(who)) {
            return;
        }
        self.hatch.left = self.hatch.left.saturating_sub(1);
        if self.hatch.left > 0 {
            return;
        }
        if self.hatch.open {
            self.hatch.shuts(&mut self.dice);
            return;
        }
        self.hatch.open = true;
        self.hatch.falls = None;
        self.hatch.left = ticks(self.dice.between(hatch::STAYS_OPEN));
        let smart = [0, 1].map(|who| self.perks[who].picks.has(Perk::SmartMasochist));
        self.events.push(Event {
            what: What::HatchPops,
            who: 2,
            at: MIDDLE,
            n: self.hatch.left as i32,
            heard: [0, 1].map(|who| smart[who] || !smart[1 - who]),
        });
    }

    /// Whether `who` can use the hatch now, for the hint on the screen and for the CPU.
    pub fn can_use_hatch(&self, who: usize) -> bool {
        let body: &Body = &self.bodies[who];
        body.free() && self.hatch.user.is_none() && far(body.at, MIDDLE) <= hatch::REACH
    }
}
