//! What lies on the floor, what flies through the air, and what it does to people.

use libm::{ceilf, cosf, sinf, sqrtf};

use crate::body::{Act, Slow, TICK};
use crate::chance::Dice;
use crate::events::What;
use crate::numbers::{
    ROOM, SOLID, basketball, hatch_point, items, perks::pmde, points, shotgun, snowball, throw,
};
use crate::sweep::Laid;
use crate::{Game, Keys, far, room, ticks, view};

/// What someone can find.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Kind {
    /// Blurs the rival's screen.
    Snowball = 1,
    /// Makes the rival slower.
    Basketball,
    /// Lies on the floor and stuns.
    Sweep,
    /// A tenth of a point, at once.
    HatchPoint,
    /// The broken salt shotgun of long matches.
    Shotgun,
}

/// Something on the floor.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Lying {
    /// What it is.
    pub kind: Kind,
    /// Where.
    pub at: [f32; 2],
    /// For how long already.
    pub age: u32,
    /// Ticks until it is gone, if it doesn't wait forever.
    pub left: Option<u32>,
    /// From where it rolls here, if it has just been thrown.
    pub from: Option<[f32; 2]>,
}

/// Something in the air.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Ball {
    /// What it is.
    pub kind: Kind,
    /// Who threw it.
    pub owner: usize,
    /// x, height, z.
    pub at: [f32; 3],
    /// Metres per second.
    pub speed: [f32; 3],
}

/// Everything that lies and flies.
#[derive(Clone, Debug, PartialEq)]
pub struct Floor {
    /// Ticks until the next item.
    next: u32,
    /// Items to pick up.
    pub lying: Vec<Lying>,
    /// Items in the air.
    pub flying: Vec<Ball>,
    /// Sweeps that wait for a foot.
    pub sweeps: Vec<Laid>,
}

impl Floor {
    /// Empty, and the first item is on its way.
    pub fn new(dice: &mut Dice, faster: f32) -> Self {
        Self {
            next: ticks(dice.between(items::EVERY) / faster),
            lying: Vec::new(),
            flying: Vec::new(),
            sweeps: Vec::new(),
        }
    }
}

/// One of the items, or nothing, with the chances from the brief. A locker leaves the nothing out, because it has
/// its own chance for that.
pub(crate) fn draw(dice: &mut Dice, or_nothing: bool) -> Option<Kind> {
    use items::chance::{BASKETBALL, EMPTY, HATCH_POINT, SNOWBALL, SWEEP};
    let all = SNOWBALL + BASKETBALL + SWEEP + HATCH_POINT + if or_nothing { EMPTY } else { 0.0 };
    let mut n = dice.part() * all;
    for (often, kind) in [
        (SNOWBALL, Kind::Snowball),
        (BASKETBALL, Kind::Basketball),
        (SWEEP, Kind::Sweep),
        (HATCH_POINT, Kind::HatchPoint),
    ] {
        if n < often {
            return Some(kind);
        }
        n -= often;
    }
    if or_nothing {
        None
    } else {
        Some(Kind::Snowball)
    }
}

impl Game {
    /// Very rarely, something new lies there.
    pub(crate) fn items_come(&mut self) {
        self.floor.next = self.floor.next.saturating_sub(1);
        if self.floor.next > 0 {
            return;
        }
        self.floor.next = ticks(self.dice.between(items::EVERY) / self.setup.times_faster());
        // Whoever was interrupted at the hatch often has a better chance for hatch points
        let stacks = (self.perks[0].pmde + self.perks[1].pmde) as f32;
        let mut kind = None;
        if stacks > 0.0 && self.dice.hits(stacks * pmde::HATCH_POINT_PER_STACK) {
            if self.dice.hits(stacks * pmde::IN_LOCKER_PER_STACK) {
                let which = self.dice.below(2);
                self.lockers.hides[which] = true;
                return;
            }
            kind = Some(Kind::HatchPoint);
        }
        match kind.or_else(|| draw(&mut self.dice, true)) {
            None => self.event_at(What::ItemEmpty, 2, [0.0; 2], 0),
            Some(Kind::HatchPoint) => {
                let stays = ticks(self.dice.between(hatch_point::STAYS));
                self.appears(Kind::HatchPoint, None, Some(stays));
            }
            Some(kind) => {
                if self.floor.lying.len() < items::MOST_ON_FLOOR as usize {
                    self.appears(kind, None, None);
                }
            }
        }
    }

    /// Only for tests: time goes by for new items and for nothing else.
    #[doc(hidden)]
    pub fn items_come_now(&mut self) {
        self.items_come();
    }

    /// Something lies there from now on, far from both, if nobody says where.
    pub(crate) fn appears(&mut self, kind: Kind, at: Option<[f32; 2]>, left: Option<u32>) {
        let at = at.unwrap_or_else(|| self.free_spot());
        self.floor.lying.push(Lying {
            kind,
            at,
            age: 0,
            left,
            from: None,
        });
        self.event_at(What::ItemThere, 2, at, kind as i32);
    }

    /// Some place far from both players. If there is none, the one that is farthest.
    fn free_spot(&mut self) -> [f32; 2] {
        let mut best = ([0.0, items::AWAY_FROM_HATCH], -1.0);
        for _ in 0..60 {
            let at = [
                (self.dice.part() * 2.0 - 1.0) * ROOM[0],
                (self.dice.part() * 2.0 - 1.0) * ROOM[1],
            ];
            let crowded = self
                .floor
                .lying
                .iter()
                .map(|i| i.at)
                .chain(self.floor.sweeps.iter().map(|s| s.at))
                .any(|other| far(at, other) < items::AWAY_FROM_OTHERS);
            if crowded || !room::clear(at, 0.35) || far(at, [0.0; 2]) < items::AWAY_FROM_HATCH {
                continue;
            }
            let near = self
                .bodies
                .iter()
                .map(|b| far(b.at, at))
                .fold(f32::MAX, f32::min);
            if near >= items::AWAY_FROM_PLAYERS {
                return at;
            }
            if near > best.1 {
                best = (at, near);
            }
        }
        best.0
    }

    /// A basketball that hit nobody rolls back a little and lies there. Anybody can take it.
    fn rolls(&mut self, ball: &Ball) {
        let hit = [
            ball.at[0].clamp(-ROOM[0] + 0.2, ROOM[0] - 0.2),
            ball.at[2].clamp(-ROOM[1] + 0.2, ROOM[1] - 0.2),
        ];
        let back = sqrtf(ball.speed[0].powi(2) + ball.speed[2].powi(2)).max(0.1);
        let way = [-ball.speed[0] / back, -ball.speed[2] / back];
        let fits =
            |at: [f32; 2]| room::clear(at, 0.35) && far(at, [0.0; 2]) >= items::AWAY_FROM_HATCH;
        // The way it came, until there is room for it. Somewhere on that way, somebody stood
        let at = (3..80_u8)
            .map(|i| f32::from(i) * 0.1)
            .map(|k| [hit[0] + way[0] * k, hit[1] + way[1] * k])
            .find(|at| fits(*at))
            .unwrap_or([0.0, items::AWAY_FROM_HATCH + 0.2]);
        self.floor.lying.push(Lying {
            kind: Kind::Basketball,
            at,
            age: 0,
            left: None,
            from: Some(hit),
        });
    }

    /// Whoever walks over something has it.
    pub(crate) fn pick_up(&mut self) {
        let mut i = 0;
        while i < self.floor.lying.len() {
            let item = self.floor.lying[i];
            let how_far = [0, 1].map(|who| {
                let body = &self.bodies[who];
                if body.free() {
                    far(body.at, item.at)
                } else {
                    f32::MAX
                }
            });
            let who = usize::from(how_far[1] < how_far[0]);
            let rolls = item.from.is_some() && item.age < ticks(items::ROLLS);
            if how_far[who] <= items::PICK_UP && !rolls {
                self.floor.lying.remove(i);
                self.gets(who, item.kind);
                continue;
            }
            let item = &mut self.floor.lying[i];
            item.age += 1;
            if let Some(left) = &mut item.left {
                *left = left.saturating_sub(1);
                if *left == 0 {
                    let (at, kind) = (item.at, item.kind);
                    self.floor.lying.remove(i);
                    self.event_at(What::ItemGone, 2, at, kind as i32);
                    continue;
                }
            }
            i += 1;
        }
    }

    /// `who` has found something. It takes the place of what they had.
    pub(crate) fn gets(&mut self, who: usize, kind: Kind) {
        self.event(What::ItemTaken, who, kind as i32);
        self.stats[who].found += 1;
        if kind == Kind::HatchPoint {
            self.stats[who].hatch_points += 1;
            self.score(who, points::HATCH_POINT as u32, true);
        } else {
            self.bodies[who].slot = Some(kind);
        }
    }

    /// The key for what one carries.
    pub(crate) fn throws(&mut self, keys: [Keys; 2]) {
        for who in 0..2 {
            let body = &mut self.bodies[who];
            if body.throwing > 0 {
                body.throwing += 1;
                if body.throwing == ticks(throw::LEAVES_HAND_AFTER) + 1 {
                    self.leaves_the_hand(who, keys[who]);
                } else if body.throwing > ticks(throw::LASTS) {
                    body.throwing = 0;
                }
                continue;
            }
            if !keys[who].throw || body.held.throw || !body.free() {
                continue;
            }
            match body.slot {
                None => {}
                Some(Kind::Sweep) => self.lays_a_sweep(who),
                Some(Kind::Shotgun) => self.fires(who, keys[who]),
                Some(kind) => {
                    body.throwing = 1;
                    body.emote = None;
                    self.event(What::Throws, who, kind as i32);
                }
            }
        }
    }

    fn leaves_the_hand(&mut self, who: usize, keys: Keys) {
        let Some(kind @ (Kind::Snowball | Kind::Basketball)) = self.bodies[who].slot else {
            return;
        };
        self.bodies[who].slot = None;
        self.stats[who].used += 1;
        self.flies(who, keys, kind, throw::SPEED);
    }

    fn fires(&mut self, who: usize, keys: Keys) {
        self.bodies[who].slot = None;
        self.bodies[who].emote = None;
        self.stats[who].used += 1;
        if self.dice.hits(shotgun::EXPLODES) {
            self.event(What::ShotgunBursts, who, 0);
            let less = self.perks[who].suffers();
            let body = &mut self.bodies[who];
            body.slow[0] = Slow {
                left: ticks(basketball::LASTS),
                by: basketball::SLOWER * less,
            };
            body.red = ticks(basketball::LASTS);
            self.stun(who, shotgun::LOCKED * less, None, true);
        } else {
            self.bodies[who].throwing = ticks(throw::LEAVES_HAND_AFTER) + 2;
            self.event(What::Shot, who, 0);
            self.flies(who, keys, Kind::Shotgun, shotgun::SPEED);
        }
    }

    /// Off it goes, to where the middle of the screen points.
    fn flies(&mut self, owner: usize, keys: Keys, kind: Kind, speed: f32) {
        let (s, c) = (sinf(keys.turn()), cosf(keys.turn()));
        let me = self.bodies[owner].at;
        let hand = [
            me[0] - c * 0.22 + s * 0.2,
            throw::HAND,
            me[1] + s * 0.22 + c * 0.2,
        ];
        let aim = self.aims(owner, keys);
        let d = [aim[0] - hand[0], aim[1] - hand[1], aim[2] - hand[2]];
        let long = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).max(0.1);
        let mut way = d.map(|d| d / long * speed);
        // So much higher that it arrives where one looks, although it falls on the way
        way[1] += 0.5 * throw::DROP * long / speed;
        self.floor.flying.push(Ball {
            kind,
            owner,
            at: hand,
            speed: way,
        });
    }

    /// The first thing behind the middle of the screen.
    pub fn aims(&self, who: usize, keys: Keys) -> [f32; 3] {
        let v = view::view(
            self.bodies[who].at,
            keys.turn(),
            keys.tilt(),
            self.bodies[who].person,
        );
        let way = view::ahead(keys.turn(), keys.tilt());
        // Nothing between the camera and the own shoulder counts
        let from = view::go(v.at, way, v.back + 0.3);
        let mut most = view::room(from, way, 20.0, 0.0);
        let rival = &self.bodies[1 - who];
        if !matches!(rival.act, Act::Gone) {
            let (dx, dz) = (rival.at[0] - from[0], rival.at[1] - from[2]);
            let flat = sqrtf(way[0] * way[0] + way[2] * way[2]).max(1e-3);
            let along = (dx * way[0] + dz * way[2]) / flat;
            let beside = (dx * way[2] - dz * way[0]) / flat;
            let there = along / flat;
            let height = from[1] + way[1] * there;
            if along > 0.0 && beside.abs() < throw::BODY && height > 0.0 && height < throw::TALL {
                most = most.min(there);
            }
        }
        view::go(from, way, most)
    }

    /// Balls fly and hit.
    pub(crate) fn balls_fly(&mut self) {
        let mut i = 0;
        while i < self.floor.flying.len() {
            let mut ball = self.floor.flying[i];
            let [x, y, z] = ball.speed;
            let steps = ceilf(sqrtf(x * x + y * y + z * z) * TICK / 0.1).max(1.0);
            let dt = TICK / steps;
            let (mut end, mut salted) = (None, None);
            for _ in 0..steps as u32 {
                for k in 0..3 {
                    ball.at[k] += ball.speed[k] * dt;
                }
                ball.speed[1] -= throw::DROP * dt;
                end = self.meets(&ball);
                if ball.kind == Kind::Shotgun {
                    salted = self.salt_meets_archon(&ball);
                }
                if salted.is_some() {
                    end = Some(3);
                }
                if end.is_some() {
                    break;
                }
            }
            self.floor.flying[i] = ball;
            match end {
                None => i += 1,
                Some(who) => {
                    self.floor.flying.remove(i);
                    let at = [ball.at[0], ball.at[2]];
                    if who < 2 {
                        self.is_hit(who, &ball);
                    } else if let Some(which) = salted {
                        self.archon_dies(ball.owner, which);
                    } else {
                        self.event_at(What::HitsWall, ball.owner, at, ball.kind as i32);
                        if ball.kind == Kind::Basketball {
                            self.rolls(&ball);
                        }
                    }
                }
            }
        }
    }

    /// Whom a ball touches, or 2 for the shack. An Archon is 3, but only for salt.
    fn meets(&self, ball: &Ball) -> Option<usize> {
        let [x, y, z] = ball.at;
        let other = 1 - ball.owner;
        let body = &self.bodies[other];
        if !matches!(body.act, Act::Gone)
            && y > 0.0
            && y < throw::TALL
            && far(body.at, [x, z]) <= throw::BODY
        {
            return Some(other);
        }
        let out = x.abs() > ROOM[0] || z.abs() > ROOM[1] || !(0.0..=ROOM[2]).contains(&y);
        let inside = |s: &[f32; 5]| x > s[0] && x < s[1] && z > s[2] && z < s[3] && y < s[4];
        (out || SOLID.iter().any(inside)).then_some(2)
    }

    fn is_hit(&mut self, who: usize, ball: &Ball) {
        let less = self.perks[who].suffers();
        let much = less * self.perks[ball.owner].inflicts();
        self.stats[ball.owner].hits += 1;
        self.event(What::Hit, who, ball.kind as i32);
        self.hurts(who);
        let body = &mut self.bodies[who];
        match ball.kind {
            Kind::Snowball => body.blur = ticks(snowball::BLUR * much),
            Kind::Basketball => {
                body.slow[0] = Slow {
                    left: ticks(basketball::LASTS),
                    by: basketball::SLOWER * much,
                };
            }
            Kind::Shotgun => {
                body.slow[1] = Slow {
                    left: ticks(shotgun::DIZZY),
                    by: shotgun::SLOWER * less,
                };
                self.stun(who, shotgun::STUN * less, Some(ball.owner), false);
            }
            Kind::Sweep | Kind::HatchPoint => {}
        }
    }
}
