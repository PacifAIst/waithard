//! The two lockers in the short walls. Now and then one of them shines, and whoever opens it may find something.

use crate::body::{Act, towards};
use crate::chance::Dice;
use crate::events::What;
use crate::items::{Kind, draw};
use crate::numbers::perks::wh;
use crate::numbers::{locker, spots, walking};
use crate::perks::Perk;
use crate::{Game, Keys, far, ticks};

/// Both of them. The first one is behind the first player.
#[derive(Clone, Debug, PartialEq)]
pub struct Lockers {
    /// Ticks until the next shine. It stands still while one of them shines or is open.
    pub next: u32,
    /// Which one is next.
    pub which: usize,
    /// Ticks for which each still shines.
    pub shines: [u32; 2],
    /// A hatch point that waits inside, from PMDE.
    pub hides: [bool; 2],
    /// How far each door is open, 0 to 1.
    pub door: [f32; 2],
    /// Who opens it.
    pub user: [Option<usize>; 2],
}

/// The middle of each door.
pub const DOORS: [[f32; 2]; 2] = [spots::LOCKER_SPOT_1, spots::LOCKER_SPOT_2];

impl Lockers {
    /// Both shut and dark.
    pub fn new(dice: &mut Dice, faster: f32) -> Self {
        Self {
            next: ticks(dice.between(locker::SHINES_EVERY) / faster),
            which: dice.below(2),
            shines: [0; 2],
            hides: [false; 2],
            door: [0.0; 2],
            user: [None; 2],
        }
    }
}

/// Where one stands to open it: beside the door on the side of its handle, or else on the other side.
fn stands(which: usize, other: [f32; 2]) -> [f32; 2] {
    let way = if which == 0 { 1.0 } else { -1.0 };
    let door = DOORS[which];
    let place = |side: f32| {
        [
            door[0] + way * locker::STANDS[0],
            door[1] + side * locker::STANDS[1],
        ]
    };
    let handle = place(-way);
    if far(handle, other) >= 2.0 * walking::BODY {
        handle
    } else {
        place(way)
    }
}

impl Game {
    /// The locker that `who` could open now.
    pub fn can_open_locker(&self, who: usize) -> Option<usize> {
        let body = &self.bodies[who];
        (0..2).find(|&which| {
            body.free()
                && self.lockers.shines[which] > 0
                && self.lockers.user[which].is_none()
                && far(body.at, DOORS[which]) <= locker::REACH
        })
    }

    /// Doors open, and what is inside is taken.
    pub(crate) fn lockers(&mut self, keys: [Keys; 2]) {
        for who in 0..2 {
            if keys[who].using
                && !self.bodies[who].held.using
                && let Some(which) = self.can_open_locker(who)
            {
                let place = stands(which, self.bodies[1 - who].at);
                let body = &mut self.bodies[who];
                body.act = Act::Locker {
                    done: 0,
                    of: ticks(locker::LASTS),
                    which,
                };
                body.place = Some(place);
                body.wants = towards(place, [DOORS[which][0], place[1] * 0.3]);
                body.throwing = 0;
                body.emote = None;
                self.lockers.user[which] = Some(who);
                self.event_at(What::LockerOpens, who, DOORS[which], which as i32);
            }
            if let Act::Locker { done, of, which } = &mut self.bodies[who].act {
                *done += 1;
                let (done, of, which) = (*done, *of, *which);
                let open = ticks(locker::OPENING);
                // First the handle, then the door, and back again
                let k = if done <= open {
                    (done as f32 / open as f32 - 0.3) / 0.7
                } else {
                    (of - done) as f32 / (of - open) as f32
                }
                .clamp(0.0, 1.0);
                self.lockers.door[which] = k * k * (3.0 - 2.0 * k);
                if done == open {
                    self.looks_inside(who, which);
                }
                if done >= of {
                    self.bodies[who].stop();
                    self.lockers.user[which] = None;
                    self.lockers.shines[which] = 0;
                    self.event_at(What::LockerShuts, 2, DOORS[which], which as i32);
                }
            }
        }
        for which in 0..2 {
            if self.lockers.user[which].is_none() && self.lockers.door[which] > 0.0 {
                let door = &mut self.lockers.door[which];
                *door = (*door - 1.0 / ticks(locker::FALLS) as f32).max(0.0);
                if *door <= 0.0 {
                    self.event_at(What::LockerShuts, 2, DOORS[which], which as i32);
                }
            }
        }
    }

    fn looks_inside(&mut self, who: usize, which: usize) {
        self.stats[who].lockers += 1;
        self.perks[who].opened_one();
        self.heals(who);
        if core::mem::take(&mut self.lockers.hides[which]) {
            self.gets(who, Kind::HatchPoint);
        } else if self.dice.hits(locker::EMPTY) {
            self.stats[who].empty += 1;
            self.perks[who].found_nothing();
            self.event_at(What::LockerEmpty, who, DOORS[which], which as i32);
        } else if let Some(kind) = draw(&mut self.dice, false) {
            self.gets(who, kind);
        }
    }

    /// WH: the rival loses some of what they got for grabs in this round, and never more than that.
    fn heals(&mut self, who: usize) {
        let rival = 1 - who;
        let takes = (wh::TAKES as u32).min(self.caught[rival]);
        if takes == 0 || !self.perks[who].picks.has(Perk::Wh) {
            return;
        }
        self.caught[rival] -= takes;
        self.points[rival] -= takes;
        self.stats[rival].points -= takes;
        self.perks[who].healed += takes;
        self.event(What::Heals, who, takes as i32);
    }

    /// Whoever opened it was stunned.
    pub(crate) fn locker_left_alone(&mut self, which: usize) {
        self.lockers.user[which] = None;
    }

    /// One of them begins to shine, or stops.
    pub(crate) fn lockers_shine(&mut self) {
        let busy = (0..2).any(|i| self.lockers.shines[i] > 0 || self.lockers.user[i].is_some());
        for i in 0..2 {
            if self.lockers.user[i].is_none() {
                self.lockers.shines[i] = self.lockers.shines[i].saturating_sub(1);
            }
        }
        if busy {
            return;
        }
        self.lockers.next = self.lockers.next.saturating_sub(1);
        if self.lockers.next == 0 {
            let which = self.lockers.which;
            self.lockers.shines[which] = ticks(self.dice.between(locker::SHINES_FOR));
            self.event_at(What::LockerShines, 2, DOORS[which], which as i32);
            self.lockers.next =
                ticks(self.dice.between(locker::SHINES_EVERY) / self.setup.times_faster());
            self.lockers.which = self.dice.below(2);
        }
    }
}
