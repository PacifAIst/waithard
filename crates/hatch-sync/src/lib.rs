//! Two computers, one match. Each of them plays the whole game, and only the pressed keys travel.
//!
//! The keys of the other player are always a little late. Until they arrive, [`Duel`] guesses that nothing has
//! changed, and shows that. If it was wrong, it goes back and plays those ticks again with the real keys. So there
//! are two games in it: one that is sure, and one that is up to now.
//!
//! Points, sounds and the end of a round come from the sure one only. Nobody sees an escape that is taken back.

// Ticks, and how far two clocks are apart, are small numbers
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_possible_wrap,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

mod packet;

use std::collections::VecDeque;

use hatch_rules::body::Foot;
use hatch_rules::events::Event;
use hatch_rules::numbers::net;
use hatch_rules::rounds::Phase;
use hatch_rules::{Game, Keys};

pub use packet::Packet;

/// How many ticks a key waits before it counts, on both sides. So most keys arrive in time.
pub const DELAY: u32 = net::INPUT_DELAY as u32;
/// How many ticks can be guessed. After that, the match waits.
pub const MOST_GUESSED: u32 = net::MOST_ROLLBACK as u32;
/// How often both compare their games, in ticks.
const COMPARED_EVERY: u32 = net::TICKS_PER_SECOND as u32;
/// How many of these comparisons are kept for the other one.
const KEPT: usize = 5;
/// An honest page is never this far ahead with its keys.
const MOST_WAITING: usize = 600;
/// How much one packet says about which clock is ahead.
const TRUST: f32 = 0.06;

/// A match against someone at another computer.
#[derive(Clone, Debug)]
pub struct Duel {
    me: usize,
    /// As far as the keys of both are known.
    sure: Game,
    /// The same with guesses. This is what one sees.
    now: Game,
    /// How many ticks have been played here. `now` stops earlier if it would guess the end of a round.
    tick: u32,
    /// My keys, from tick `mine_from` on.
    mine: VecDeque<Keys>,
    mine_from: u32,
    /// How many of them the other one has.
    acked: u32,
    /// The other one's keys that the sure game hasn't used yet.
    theirs: VecDeque<Keys>,
    /// The last ones that are known, for guessing.
    last: Keys,
    /// What was guessed for each tick after the sure ones.
    guessed: VecDeque<Keys>,
    /// What has surely happened since the page last asked.
    news: Vec<Event>,
    feet: [Option<Foot>; 2],
    /// How far each body was from its right place after a wrong guess.
    slip: [[f32; 2]; 2],
    /// Fingerprints of the sure game.
    prints: VecDeque<(u32, u32)>,
    split: bool,
    /// By how many ticks this side seems to be ahead, as seen from here and from there.
    ahead: [f32; 2],
    heard: u32,
}

impl Duel {
    /// `me` is the player at this computer.
    pub fn new(game: Game, me: usize) -> Self {
        Self {
            me,
            now: game.clone(),
            tick: game.tick,
            mine: vec![Keys::default(); DELAY as usize].into(),
            mine_from: game.tick,
            acked: game.tick,
            theirs: VecDeque::new(),
            last: Keys::default(),
            guessed: VecDeque::new(),
            news: Vec::new(),
            feet: [None; 2],
            slip: [[0.0; 2]; 2],
            prints: VecDeque::new(),
            split: false,
            ahead: [0.0; 2],
            heard: 0,
            sure: game,
        }
    }

    /// The match that both are sure of.
    pub fn sure(&self) -> &Game {
        &self.sure
    }

    /// The match as it looks now.
    pub fn now(&self) -> &Game {
        &self.now
    }

    /// How many of the last ticks are guessed.
    pub fn guesses(&self) -> u32 {
        self.tick - self.sure.tick
    }

    /// Whether the match can't go on now: it is over, or nothing more can be guessed.
    pub fn waits(&self) -> bool {
        matches!(self.sure.phase, Phase::Over { .. }) || self.guesses() >= MOST_GUESSED
    }

    /// Plays one tick with the keys that are pressed now. Returns false if the match has to wait for the other one.
    pub fn tick(&mut self, keys: Keys) -> bool {
        if self.waits() {
            return false;
        }
        self.mine.push_back(keys);
        self.tick += 1;
        self.settle();
        true
    }

    /// Takes a packet of the other one. Returns false if it makes no sense.
    pub fn hear(&mut self, bytes: &[u8]) -> bool {
        let Some(packet) = Packet::read(bytes) else {
            return false;
        };
        let end = self.mine_from + self.mine.len() as u32;
        if packet.has > end || self.theirs.len() > MOST_WAITING {
            return false;
        }
        self.acked = self.acked.max(packet.has);
        let need = self.has();
        // Packets overlap, and a late one has nothing new
        let known = need.wrapping_sub(packet.from) as usize;
        if packet.from <= need && known < packet.keys.len() {
            self.theirs.extend(&packet.keys[known..]);
        }
        self.compare(&packet);
        self.clocks(&packet);
        self.settle();
        true
    }

    /// Everything that the other one may be missing.
    pub fn packet(&self) -> Vec<u8> {
        let skip = (self.acked - self.mine_from) as usize;
        Packet {
            from: self.acked,
            has: self.has(),
            tick: self.tick,
            ahead: self.ahead[0],
            print: self.prints.back().copied().unwrap_or_default(),
            keys: self.mine.iter().skip(skip).copied().collect(),
        }
        .write()
    }

    /// Whether the other one has every key that counts for the end of the match.
    pub fn is_through(&self) -> bool {
        self.acked >= self.sure.tick
    }

    /// By how many ticks this computer runs ahead of the other one.
    pub fn runs_ahead(&self) -> f32 {
        (self.ahead[0] - self.ahead[1]) / 2.0
    }

    /// How fast the clock of this computer should go. Whoever is ahead goes a little slower until the other one has
    /// caught up. Nobody can see that.
    pub fn pace(&self) -> f32 {
        1.0 - ((self.runs_ahead() - 0.4) * 0.03).clamp(0.0, 0.1)
    }

    /// Whether the two computers don't play the same game any more. That must never happen.
    pub fn is_split(&self) -> bool {
        self.split
    }

    /// Someone goes, and the other one has won.
    pub fn leaves(&mut self, who: usize) {
        self.sure.leaves(who);
        self.news.extend_from_slice(&self.sure.events);
        self.tick = self.sure.tick;
        self.guessed.clear();
        self.now = self.sure.clone();
    }

    /// What has happened since the last time: events, feet that came down, and how far bodies were put right.
    pub fn take_news(&mut self) -> (Vec<Event>, [Option<Foot>; 2], [[f32; 2]; 2]) {
        (
            core::mem::take(&mut self.news),
            core::mem::take(&mut self.feet),
            core::mem::take(&mut self.slip),
        )
    }

    /// How many ticks of the other one have arrived.
    fn has(&self) -> u32 {
        self.sure.tick + self.theirs.len() as u32
    }

    fn mine_at(&self, tick: u32) -> Keys {
        self.mine[(tick - self.mine_from) as usize]
    }

    /// The keys of both, in the order of the bodies.
    fn both(&self, mine: Keys, theirs: Keys) -> [Keys; 2] {
        if self.me == 0 {
            [mine, theirs]
        } else {
            [theirs, mine]
        }
    }

    /// Plays on with everything that is known, and guesses the rest.
    fn settle(&mut self) {
        let mut wrong = false;
        while self.sure.tick < self.tick {
            let Some(theirs) = self.theirs.pop_front() else {
                break;
            };
            let tick = self.sure.tick;
            // `now` can only be kept if every guess was right
            wrong |= self
                .guessed
                .pop_front()
                .is_some_and(|guess| guess != theirs);
            self.last = theirs;
            self.sure.tick(self.both(self.mine_at(tick), theirs));
            self.news.extend_from_slice(&self.sure.events);
            for (foot, body) in self.feet.iter_mut().zip(&self.sure.bodies) {
                *foot = body.landed.or(*foot);
            }
            self.note();
        }
        if wrong || self.now.tick < self.sure.tick {
            let before = self.now.bodies.each_ref().map(|body| body.at);
            let same_time = self.now.tick;
            self.now = self.sure.clone();
            self.guessed.clear();
            self.guess(same_time);
            if wrong && self.now.tick == same_time {
                for ((slip, body), before) in self.slip.iter_mut().zip(&self.now.bodies).zip(before)
                {
                    slip[0] += before[0] - body.at[0];
                    slip[1] += before[1] - body.at[1];
                }
            }
        }
        self.guess(self.tick);
        while self.mine_from < self.acked.min(self.sure.tick) {
            self.mine.pop_front();
            self.mine_from += 1;
        }
    }

    /// Plays on to tick `end`, as if the other one went on pressing the same keys. It never guesses that a round is
    /// over.
    fn guess(&mut self, end: u32) {
        while self.guessed.len() < end.saturating_sub(self.sure.tick) as usize {
            let tick = self.sure.tick + self.guessed.len() as u32;
            // An emote is chosen only once
            let theirs = Keys {
                emote: 0,
                ..self.last
            };
            self.guessed.push_back(theirs);
            if self.now.tick < tick {
                continue;
            }
            let mut next = self.now.clone();
            next.tick(self.both(self.mine_at(tick), theirs));
            let ends = self.now.phase == Phase::Play && next.phase != Phase::Play;
            if !ends {
                self.now = next;
            }
        }
    }

    /// Keeps a fingerprint of the sure game once in a while.
    fn note(&mut self) {
        if self.sure.tick.is_multiple_of(COMPARED_EVERY) {
            if self.prints.len() == KEPT {
                self.prints.pop_front();
            }
            self.prints
                .push_back((self.sure.tick, self.sure.fingerprint() as u32));
        }
    }

    fn compare(&mut self, packet: &Packet) {
        let (tick, print) = packet.print;
        self.split |= self.prints.iter().any(|(t, p)| *t == tick && *p != print);
    }

    /// Each side sees the other one late by the time that a packet travels. That is the same for both, so the
    /// difference between them is what the clocks are apart.
    fn clocks(&mut self, packet: &Packet) {
        if packet.tick < self.heard {
            return; // overtaken by a newer one
        }
        self.heard = packet.tick;
        let here = self.tick as f32 - packet.tick as f32;
        self.ahead[0] += (here - self.ahead[0]) * TRUST;
        self.ahead[1] += (packet.ahead - self.ahead[1]) * TRUST;
    }
}
