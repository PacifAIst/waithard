//! The computer rival. A few times per second it compares what it could do now, and in between it walks, looks
//! around and presses keys like a person. It is ordinary code: no language model, no network.

// Ticks and steps are small numbers. They fit into everything they are turned into here
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

mod level;
mod senses;

use std::collections::VecDeque;

use hatch_rules::body::{Act, around, towards};
use hatch_rules::chance::Dice;
use hatch_rules::events::What;
use hatch_rules::hatch::SIDES;
use hatch_rules::items::Kind;
use hatch_rules::locker::DOORS;
use hatch_rules::numbers::perks::pwf;
use hatch_rules::numbers::{
    ROOM, camping, cpu, emotes, grab, hatch, locker, spots, sweep, walking,
};
use hatch_rules::perks::{Perk, Picks, Watch};
use hatch_rules::rounds::Phase;
use hatch_rules::view::view;
use hatch_rules::{AROUND, Game, Keys, far, room, ticks};
use libm::{atan2f, cosf, fabsf, hypotf, sinf};

pub use level::Level;
use senses::{Does, Knows, Seen};

/// What it is up to.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Plan {
    /// Stays close to the hatch and to the rival.
    Guard,
    /// Gets out.
    Escape,
    /// Stamps on the open hatch.
    Stomp,
    /// Pretends to, until this tick.
    Fake(u32),
    /// Goes to something on the floor.
    Fetch([f32; 2]),
    /// Goes to a locker.
    Locker(usize),
    /// Goes to the stove and lights the fire of PWF.
    Warm,
    /// Uses what it carries.
    Use,
    /// Strolls to some place for no good reason, until this tick.
    Stroll([f32; 2], u32),
    /// Sleeps, or pretends to, until this tick.
    Doze(u32),
}

/// Where it stands to warm its hands.
const STOVE: [f32; 2] = [spots::STOVE[0], spots::STOVE[1] - 0.8 * pwf::REACH];

/// The rival for people who have nobody to play with.
pub struct Cpu {
    me: usize,
    level: Level,
    dice: Dice,
    /// What it has seen and not yet understood.
    seen: VecDeque<(u32, Seen)>,
    knows: Knows,
    /// Where it looks, around and up.
    look: [f32; 2],
    plan: Plan,
    /// Next time it thinks.
    thinks: u32,
    /// Pays no attention until this tick, looks there meanwhile, and does it again at the third.
    away: (u32, f32, u32),
    /// Whether it waits until the opening looks serious this time. Decided once for each time that the rival starts.
    waits: Option<bool>,
    /// The last hatch that it has thought about jumping into.
    thought: u32,
    /// Where it likes to stand: how far from the hatch, on which side of the rival, and until when.
    stand: (f32, f32, u32),
    /// The next fake, the next emote for no reason, when it may use its item, and when it may do something silly.
    next: [u32; 4],
    /// Keeps away from the hatch for a moment, because of the Camping Police.
    backs_off: bool,
    /// An emote it wants to make.
    says: u8,
    /// How far it misses this time.
    off: [f32; 2],
    held: Keys,
}

impl Cpu {
    /// A rival for player `1 - me`.
    pub fn new(game: &Game, me: usize, level: u8, seed: u64) -> Self {
        let mut level = Level::new(level);
        if game.setup.times_faster() <= 1.0 {
            level.takes_its_time();
        }
        Self::with(game, me, level, seed)
    }

    /// The same with any strengths and weaknesses, for tests.
    pub fn with(game: &Game, me: usize, level: Level, seed: u64) -> Self {
        let mut dice = Dice::new(seed ^ 0x5bd1_e995);
        let first = ticks(level.away_every * dice.between([0.5, 1.5]));
        let look = game.bodies[me].look;
        Self {
            me,
            level,
            seen: VecDeque::new(),
            knows: Knows::new(game, me),
            look,
            plan: Plan::Guard,
            thinks: 0,
            away: (0, 0.0, game.tick + first),
            waits: None,
            thought: 0,
            stand: (0.95, 1.0, 0),
            next: [0; 4],
            backs_off: false,
            says: 0,
            off: [0.0; 2],
            held: Keys::default(),
            dice,
        }
    }

    /// Two small perks or a big one, by chance.
    pub fn picks(seed: u64) -> Picks {
        let all: Vec<Picks> = Picks::all().filter(|p| p.price() == 4).collect();
        all[Dice::new(seed).below(all.len())]
    }

    /// What it presses in this tick.
    pub fn keys(&mut self, game: &Game) -> Keys {
        let now = game.tick;
        self.pays_attention(game, now);
        if let Phase::Ready { left } = game.phase {
            if left < 2 {
                self.knows = self.knows.again(game, self.me);
                self.seen.clear();
                self.plan = Plan::Guard;
                self.waits = None;
            }
            self.look = game.bodies[self.me].look;
            return self.gives(Keys::default());
        }
        if game.phase != Phase::Play {
            return self.after(game);
        }
        if now >= self.thinks {
            self.thinks = now + 5 + self.dice.below(4) as u32;
            self.thinks_about(game, now);
        }
        let keys = self.acts(game, now);
        self.gives(keys)
    }

    fn gives(&mut self, mut keys: Keys) -> Keys {
        keys.turn = (self.look[0].rem_euclid(AROUND) / AROUND * 65536.0) as u32 as u16;
        keys.tilt = (self.look[1] / AROUND * 65536.0) as i16;
        self.held = keys;
        keys
    }

    /// Between the rounds it is glad, or angry.
    fn after(&mut self, game: &Game) -> Keys {
        let mut keys = Keys::default();
        if game
            .events
            .iter()
            .any(|e| e.what == What::RoundOver && e.who < 2)
        {
            let won = game
                .events
                .iter()
                .any(|e| e.what == What::RoundOver && e.who == self.me);
            keys.emote = if won { 2 } else { 4 };
        }
        self.gives(keys)
    }

    fn pays_attention(&mut self, game: &Game, now: u32) {
        let (until, _, next) = self.away;
        let away = now < until;
        if !away && now >= next {
            let long = ticks(self.level.away_for * self.dice.between([0.7, 1.3]));
            let aside =
                self.dice.between([1.1, 2.3]) * if self.dice.hits(0.5) { 1.0 } else { -1.0 };
            let again = ticks(self.level.away_every * self.dice.between([0.5, 1.5]));
            self.away = (now + long, around(self.look[0] + aside), now + long + again);
        }
        self.seen
            .push_back((now, Seen::now(game, self.me, self.look, away)));
        // Someone who dreams needs longer
        let late = ticks(self.level.reaction * if away { 1.5 } else { 1.0 });
        while self
            .seen
            .front()
            .is_some_and(|(then, _)| then + late <= now)
        {
            if let Some((_, seen)) = self.seen.pop_front() {
                self.knows.learn(seen, now, self.me);
            }
        }
    }

    /// Where the rival is by now, if they went on like that.
    fn rival(&self, now: u32) -> [f32; 2] {
        let r = &self.knows.rival;
        let since =
            (now.saturating_sub(self.knows.when) as f32 / 60.0 + self.level.reaction).min(0.6);
        [0, 1].map(|i| (r.at[i] + r.speed[i] * since * 0.7).clamp(-ROOM[i] + 0.3, ROOM[i] - 0.3))
    }

    /// Seconds until the rival can have their hands on someone at `side`.
    fn rival_needs(&self, side: [f32; 2], now: u32) -> f32 {
        let r = self.rival(now);
        let mut needs = (far(r, side) - grab::REACH).max(0.0) / walking::RUN + 0.3;
        if fabsf(around(towards(r, [0.0; 2]) - self.knows.rival.look)) > 1.0 {
            needs += 0.4;
        }
        if now < self.knows.weak_until {
            needs += (self.knows.weak_until - now) as f32 / 60.0 * 0.6;
        }
        // Nobody knows what someone does who hasn't been seen for a while
        needs - ((now - self.knows.when.min(now)) as f32 / 60.0 * 0.25).min(0.8)
    }

    /// Seconds until it is out, from where it stands.
    fn escape_takes(&self, game: &Game) -> f32 {
        let (me, perks) = (&game.bodies[self.me], &game.perks[self.me]);
        let walk = (far(me.at, [0.0; 2]) - hatch::REACH).max(0.0) / walking::RUN;
        let jump = hatch::JUMP * perks.jump_time(game.round) / perks.jumps();
        walk + jump
            + if self.knows.open {
                0.0
            } else {
                hatch::OPENING / perks.opens()
            }
    }

    fn my_side(&self, game: &Game) -> [f32; 2] {
        let me = game.bodies[self.me].at;
        SIDES
            .into_iter()
            .min_by(|a, b| far(*a, me).total_cmp(&far(*b, me)))
            .unwrap_or(SIDES[0])
    }

    /// Whether a trip to `to` and back is quick enough, if the rival starts at once.
    fn dares_trip(&self, game: &Game, to: [f32; 2], there: f32, now: u32) -> bool {
        if self.knows.open || self.knows.at_hatch() {
            return false;
        }
        let me = game.bodies[self.me].at;
        let back = (far(to, [0.0; 2]) - hatch::STANDS - grab::REACH).max(0.0);
        let trip = (far(me, to) + back) / walking::RUN + there;
        let start = (far(self.rival(now), [0.0; 2]) - hatch::REACH).max(0.0) / walking::RUN;
        trip + self.level.reaction < start + hatch::OPENING + hatch::JUMP - 0.3
    }

    /// Compares what it could do now.
    fn thinks_about(&mut self, game: &Game, now: u32) {
        let me = &game.bodies[self.me];
        if !me.free() {
            return;
        }
        if self.knows.at_hatch() {
            if self.waits.is_none() {
                let mut patience = self.level.patience;
                if self.level.remembers() {
                    let [fakes, real] = self.knows.fakes;
                    if fakes + real > 2 {
                        patience = patience.max(fakes as f32 / (fakes + real) as f32);
                    }
                }
                self.waits = Some(self.dice.hits(patience));
            }
            self.plan = Plan::Guard;
            return;
        }
        self.waits = None;
        match self.plan {
            Plan::Fake(_) => return,
            Plan::Stomp if self.knows.open => return,
            Plan::Stroll(_, until) | Plan::Doze(until) if now < until && !self.knows.open => return,
            Plan::Fetch(at)
                if self.knows.items.iter().any(|i| far(i.0, at) < 0.1)
                    && (self.dares_trip(game, at, 0.0, now) || far(me.at, at) < 1.0) =>
            {
                return;
            }
            Plan::Locker(i)
                if self.knows.shines[i]
                    && (self.dares_trip(game, DOORS[i], locker::LASTS, now)
                        || far(me.at, DOORS[i]) < 1.8) =>
            {
                return;
            }
            Plan::Warm
                if !game.perks[self.me].fire
                    && !self.knows.open
                    && (far(me.at, STOVE) < 0.6
                        || self.dares_trip(game, STOVE, emotes::POINT, now)) =>
            {
                return;
            }
            _ => {}
        }
        self.plan = self.decides(game, now);
    }

    fn decides(&mut self, game: &Game, now: u32) -> Plan {
        let me = &game.bodies[self.me];
        let side = self.my_side(game);
        let (takes, needs) = (self.escape_takes(game), self.rival_needs(side, now));
        if takes < needs {
            return Plan::Escape;
        }
        if self.knows.open && self.thought != self.knows.open_since {
            // Once for each time that it opens
            self.thought = self.knows.open_since;
            let near = takes < needs + 0.75;
            if self
                .dice
                .hits(self.level.dares * if near { 1.0 } else { 0.25 })
            {
                return Plan::Escape;
            }
            // An open hatch is a trap for the rival, or a danger. Slow ones don't trust their hands
            let conduct = &game.conduct[self.me];
            let may = me.limp == 0 && conduct.warned == 0 && !conduct.one_too_many(now);
            // With PWF, the fire makes a stomp worth more
            let pays = game.perks[self.me].fire && game.hatch.opener != Some(self.me);
            let likes = self.level.stomps * if pays { 1.5 } else { 1.0 };
            if may && self.dice.hits(likes) {
                return Plan::Stomp;
            }
        }
        let silly = now >= self.next[3];
        if silly {
            self.next[3] = now + ticks(cpu::SILLY_EVERY);
        }
        if silly && self.dice.hits(self.level.mistakes) {
            return match self.dice.below(3) {
                0 => Plan::Escape,
                1 => {
                    let at = [
                        self.dice.between([-3.0, 3.0]),
                        self.dice.between([-1.6, 1.6]),
                    ];
                    Plan::Stroll(at, now + ticks(self.dice.between([1.5, 4.0])))
                }
                _ => Plan::Doze(now + ticks(self.dice.between([2.0, 6.0]))),
            };
        }
        if me.slot.is_some() && now >= self.next[2] {
            self.off = [0, 1].map(|_| self.dice.between([-1.0, 1.0]) * self.level.aims_off);
            return Plan::Use;
        }
        for i in 0..2 {
            if self.knows.shines[i] && self.dares_trip(game, DOORS[i], locker::LASTS, now) {
                return Plan::Locker(i);
            }
        }
        let perks = &game.perks[self.me];
        if perks.picks.has(Perk::Pwf)
            && !perks.fire
            && self.dares_trip(game, STOVE, emotes::POINT, now)
        {
            return Plan::Warm;
        }
        let trip = self
            .knows
            .items
            .iter()
            .map(|i| i.0)
            .find(|at| self.dares_trip(game, *at, 0.0, now));
        if let Some(at) = trip {
            return Plan::Fetch(at);
        }
        let perks = &game.perks[self.me];
        if now >= self.next[0] && !self.knows.open && needs < 1.0 {
            let mut every = self.dice.between(cpu::FAKES_EVERY);
            if self.level.remembers() && self.knows.falls[1] > 2 {
                let [falls, fakes] = self.knows.falls;
                every *= if falls * 3 >= fakes { 0.6 } else { 2.5 };
            }
            self.next[0] = now + ticks(every);
            // Long enough to be seen, and gone before the hands come
            return Plan::Fake(now + ticks(self.dice.between([0.14, 0.38])));
        }
        // Whoever has been pointed at can't move without a sound
        if perks.picks.has(Perk::P1983)
            && perks.watch == Watch::Ready
            && self.knows.rival.does != Does::Busy
            && far(self.knows.rival.speed, [0.0; 2]) < 0.1
        {
            self.says = 1;
        }
        if now >= self.next[1] {
            let first = self.next[1] == 0;
            self.next[1] = now + ticks(self.dice.between(cpu::TALKS_EVERY));
            if !first {
                let n = self.dice.below(6);
                if n == 5 {
                    return Plan::Doze(now + ticks(self.dice.between([4.0, 12.0])));
                }
                self.says = [1, 2, 3, 3, 4][n];
            }
        }
        Plan::Guard
    }

    /// Turns the plan into keys.
    fn acts(&mut self, game: &Game, now: u32) -> Keys {
        let me = &game.bodies[self.me];
        let rival = self.rival(now);
        let away = now < self.away.0;
        let mut keys = Keys::default();
        // Its own hands and feet it knows at once
        if me.at_the_hatch() {
            self.turns_to(towards(me.at, rival), -0.12);
            match (self.plan, me.act) {
                (Plan::Fake(until), _) => keys.stomp = now >= until && !self.held.stomp,
                // The second click comes just before the lid is up
                (_, Act::Open { done, of, .. }) => {
                    keys.using = of - done < ticks(hatch::EARLY) as f32 && !self.held.using;
                }
                _ => {}
            }
            return keys;
        }
        if let Plan::Fake(until) = self.plan
            && now >= until
        {
            self.plan = Plan::Guard;
        }
        if !me.free() {
            self.turns_to(towards(me.at, rival), -0.12);
            return keys;
        }
        let looks = if away {
            self.away.1
        } else {
            towards(me.at, rival)
        };
        if self.knows.at_hatch() && !away {
            self.turns_to(looks, -0.12);
            return self.catches(game, now, rival);
        }
        match self.plan {
            Plan::Escape | Plan::Fake(_) => {
                self.turns_to(looks, -0.2);
                let side = self.my_side(game);
                if far(me.at, [0.0; 2]) <= hatch::REACH - 0.03 {
                    keys.using = !self.held.using;
                } else {
                    self.walks(game, &mut keys, side, true);
                }
            }
            Plan::Stomp => {
                self.turns_to(looks, -0.2);
                if !self.knows.open {
                    self.plan = Plan::Guard;
                } else if far(me.at, [0.0; 2]) <= hatch::REACH - 0.03 {
                    keys.stomp = !self.held.stomp;
                } else {
                    let side = self.my_side(game);
                    self.walks(game, &mut keys, side, true);
                }
            }
            Plan::Fetch(at) => {
                let turn = if far(me.at, at) > 1.5 {
                    towards(me.at, at)
                } else {
                    looks
                };
                self.turns_to(turn, -0.2);
                self.walks(game, &mut keys, at, true);
                if far(me.at, at) < 0.4 {
                    self.knows.items.retain(|i| far(i.0, at) > 0.1);
                    self.plan = Plan::Guard;
                }
            }
            Plan::Locker(i) => {
                let way = if i == 0 { 1.0 } else { -1.0 };
                let front = [DOORS[i][0] + way * 0.75, DOORS[i][1]];
                self.turns_to(towards(me.at, DOORS[i]), -0.1);
                if far(me.at, DOORS[i]) <= locker::REACH - 0.1 {
                    keys.using = !self.held.using;
                } else {
                    self.walks(game, &mut keys, front, true);
                }
            }
            Plan::Warm => self.warms(game, &mut keys, looks),
            Plan::Use => self.uses(game, now, &mut keys, rival),
            Plan::Stroll(at, _) => {
                self.turns_to(towards(me.at, at), -0.15);
                self.walks(game, &mut keys, at, false);
            }
            Plan::Doze(until) => {
                self.turns_to(looks, -0.3);
                if me.emote.is_none() && me.pace() < 0.1 {
                    keys.emote = 5;
                }
                if now >= until {
                    self.plan = Plan::Guard;
                }
            }
            Plan::Guard => {
                self.turns_to(looks, -0.15);
                self.guards(game, now, &mut keys, rival);
            }
        }
        keys
    }

    /// To the stove, and there an emote.
    fn warms(&mut self, game: &Game, keys: &mut Keys, looks: f32) {
        let me = &game.bodies[self.me];
        self.turns_to(looks, -0.15);
        if far(me.at, STOVE) > 0.3 {
            self.walks(game, keys, STOVE, true);
        } else if me.emote.is_none() && me.pace() < 0.1 {
            keys.emote = 1;
        }
    }

    /// The rival is at the hatch. Hands on, now or when they can't let go any more.
    fn catches(&mut self, game: &Game, now: u32, rival: [f32; 2]) -> Keys {
        let me = &game.bodies[self.me];
        let mut keys = Keys::default();
        let near = far(me.at, rival) <= grab::REACH - 0.04;
        let open_for = now.saturating_sub(self.knows.since) as f32 / 60.0 + self.level.reaction;
        let long = open_for > hatch::OPENING * 0.7;
        let wait = self.waits == Some(true) && self.knows.rival.does == Does::Opens && !long;
        if near {
            let off = fabsf(around(towards(me.at, rival) - self.look[0]));
            keys.grab = !wait && off < 0.9 && !self.held.grab;
        } else {
            self.walks(game, &mut keys, rival, true);
        }
        keys
    }

    /// Close to the hatch, and so close to the rival that the hands reach.
    fn guards(&mut self, game: &Game, now: u32, keys: &mut Keys, rival: [f32; 2]) {
        let me = &game.bodies[self.me];
        if now >= self.stand.2 {
            let side = if self.dice.hits(0.75) {
                self.stand.1
            } else {
                -self.stand.1
            };
            let long = ticks(self.dice.between([5.0, 25.0]));
            self.stand = (self.dice.between([0.84, 1.08]), side, now + long);
        }
        let (mut near, side, _) = self.stand;
        // The Camping Police counts. Now and then it steps back until that is forgotten
        let camps = game.conduct[self.me].camps as f32 / 60.0;
        self.backs_off = camps > camping::WARNS * if self.backs_off { 0.2 } else { 0.9 };
        if self.backs_off {
            near = camping::RADIUS + 0.15;
        }
        let there = atan2f(rival[0], rival[1]);
        let turned = if hypotf(rival[0], rival[1]) < 2.2 {
            side * 1.25
        } else {
            0.0
        };
        let mine = if turned == 0.0 {
            atan2f(me.at[0], me.at[1])
        } else {
            there + turned
        };
        let to = [sinf(mine) * near, cosf(mine) * near];
        let off = far(me.at, to);
        if off > if me.pace() > 0.1 { 0.12 } else { 0.35 } {
            self.walks(game, keys, to, off > 1.2);
        } else if self.says > 0 {
            keys.emote = core::mem::take(&mut self.says);
        }
    }

    /// Throws at the rival, or lays a sweep where they will walk.
    fn uses(&mut self, game: &Game, now: u32, keys: &mut Keys, rival: [f32; 2]) {
        let me = &game.bodies[self.me];
        match me.slot {
            None => self.plan = Plan::Guard,
            Some(Kind::Sweep) => {
                // Between the hatch and the end of the shack where the rival comes from
                let end = if self.me == 0 { 1.0 } else { -1.0 };
                let to = [end * (sweep::AWAY_FROM_HATCH + 0.35), 0.35];
                self.turns_to(towards(me.at, to), -0.4);
                let (spot, close) = game.sweep_spot(self.me);
                if close.is_none() && far(spot, to) < 0.75 {
                    keys.throw = !self.held.throw;
                } else if self.dares_trip(game, to, 0.2, now) {
                    self.walks(game, keys, [to[0] - end * 0.6, to[1]], false);
                } else {
                    self.next[2] = now + ticks(3.0);
                    self.plan = Plan::Guard;
                }
            }
            Some(_) => {
                let seen = now.saturating_sub(self.knows.when) < ticks(0.5);
                let near = far(me.at, rival);
                if !seen || near > 6.5 {
                    self.next[2] = now + ticks(1.0);
                    self.plan = Plan::Guard;
                    return;
                }
                let aim = aim(me.at, [rival[0], 1.05, rival[1]], me.person);
                let aim = [aim[0] + self.off[0], aim[1] + self.off[1] * 0.5];
                self.turns_to(aim[0], aim[1]);
                let there = fabsf(around(aim[0] - self.look[0])) + fabsf(aim[1] - self.look[1]);
                keys.throw = there < 0.03 && !self.held.throw;
                if keys.throw {
                    self.next[2] = now + ticks(self.dice.between([1.0, 3.0]));
                }
            }
        }
    }

    fn turns_to(&mut self, turn: f32, tilt: f32) {
        let most = self.level.turns / 60.0;
        let d = around(turn - self.look[0]);
        // Quick at first, then gently
        let step = (d * 0.22).clamp(-most, most);
        self.look[0] = around(self.look[0] + step);
        self.look[1] += ((tilt - self.look[1]) * 0.2).clamp(-most, most);
    }

    /// Goes there, around everything that is in the way.
    fn walks(&self, game: &Game, keys: &mut Keys, to: [f32; 2], run: bool) {
        let me = game.bodies[self.me].at;
        let want = towards(me, to);
        let rival = self.knows.rival.at;
        let near = far(me, to);
        let mut best = (want, f32::MIN);
        for i in 0..24 {
            let way = want + AROUND / 24.0 * i as f32;
            let mut score = cosf(way - want);
            for step in [0.2, 0.45, 0.8] {
                if step > near + 0.15 {
                    break;
                }
                let at = [me[0] + sinf(way) * step, me[1] + cosf(way) * step];
                let weight = 1.2 - step;
                if !room::clear(at, walking::BODY) {
                    score -= 2.0 * weight;
                }
                if self.knows.open && at[0].abs() < 0.74 && at[1] > -0.9 && at[1] < 0.74 {
                    score -= 2.0 * weight;
                }
                if far(at, rival) < 2.0 * walking::BODY {
                    score -= 1.5 * weight;
                }
                if self
                    .knows
                    .sweeps
                    .iter()
                    .any(|s| far(*s, at) < sweep::TRIGGER + 0.12)
                {
                    score -= 4.0 * weight;
                }
            }
            if score > best.1 {
                best = (way, score);
            }
        }
        let a = around(best.0 - self.look[0]);
        let (ahead, side) = (cosf(a), -sinf(a));
        keys.ahead = i8::from(ahead > 0.38) - i8::from(ahead < -0.38);
        keys.side = i8::from(side > 0.38) - i8::from(side < -0.38);
        keys.run = run;
    }
}

/// Where to look so that the middle of the screen is on something.
fn aim(me: [f32; 2], at: [f32; 3], person: hatch_rules::people::Person) -> [f32; 2] {
    let mut look = [towards(me, [at[0], at[2]]), 0.0];
    for _ in 0..4 {
        let v = view(me, look[0], look[1], person);
        let d = [at[0] - v.at[0], at[1] - v.at[1], at[2] - v.at[2]];
        look = [atan2f(d[0], d[2]), atan2f(d[1], hypotf(d[0], d[2]))];
    }
    look
}
