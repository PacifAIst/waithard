//! What all tests need: a match that has begun, and keys by chance.

#![allow(dead_code)]

use hatch_rules::chance::Dice;
use hatch_rules::events::What;
use hatch_rules::numbers::ROOM;
use hatch_rules::perks::{Perk, Picks};
use hatch_rules::room::{self, Around};
use hatch_rules::rounds::{Mode, Phase, Setup};
use hatch_rules::{Game, Keys};

/// Looks along +x, as the first player does at the start.
pub const EAST: u16 = 16384;
/// Looks along -x.
pub const WEST: u16 = 49152;

pub const NOTHING: [Keys; 2] = [Keys {
    ahead: 0,
    side: 0,
    run: false,
    using: false,
    grab: false,
    throw: false,
    stomp: false,
    emote: 0,
    turn: 0,
    tilt: 0,
}; 2];

/// A match in which the first round has just begun.
pub fn playing(mode: Mode, a: &[Perk], b: &[Perk]) -> Game {
    let picks = [Picks::of(a), Picks::of(b)];
    let setup = Setup {
        mode,
        seed: 7,
        people: Default::default(),
        picks,
    };
    // Two who have nothing special
    let people = [hatch_rules::people::Person::PRIYA; 2];
    let mut game = Game::new(Setup { people, ..setup });
    while game.phase != Phase::Play {
        game.tick(NOTHING);
    }
    game
}

pub const LONG: Mode = Mode::Competition {
    sudden_death: false,
};

/// Puts both somewhere.
pub fn put(game: &mut Game, a: [f32; 2], b: [f32; 2]) {
    game.bodies[0].at = a;
    game.bodies[1].at = b;
}

/// Goes on for so many ticks, and says what happened. In a long time, somebody moves the mouse now and then, and
/// no Archon gets hungry.
pub fn run(game: &mut Game, mut keys: [Keys; 2], ticks: u32) -> Vec<(u32, What, usize, i32)> {
    let mut all = Vec::new();
    for i in 0..ticks {
        if i % 1200 == 1199 {
            keys[1].tilt ^= 1;
            game.archons.starve(0);
        }
        game.tick(keys);
        all.extend(game.events.iter().map(|e| (game.tick, e.what, e.who, e.n)));
    }
    all
}

pub fn using() -> Keys {
    Keys {
        using: true,
        ..Keys::default()
    }
}

pub fn has(all: &[(u32, What, usize, i32)], what: What) -> bool {
    all.iter().any(|e| e.1 == what)
}

pub fn keys(dice: &mut Dice) -> Keys {
    let n = dice.roll();
    Keys {
        ahead: (n % 3) as i8 - 1,
        side: (n / 3 % 3) as i8 - 1,
        run: n & 256 != 0,
        using: n & 512 != 0,
        grab: n & 0x1c00 == 0,
        throw: n & 0xe000 == 0,
        stomp: n >> 24 & 7 == 1,
        turn: (n >> 32) as u16,
        tilt: (n >> 48) as i16 / 8,
        emote: if n & 0xf_0000 == 0 {
            (n >> 20 & 7) as u8
        } else {
            0
        },
    }
}

pub fn place(dice: &mut Dice) -> [f32; 2] {
    loop {
        let at = [
            dice.between([-ROOM[0], ROOM[0]]),
            dice.between([-ROOM[1], ROOM[1]]),
        ];
        if room::free(at, &Around::default()) {
            return at;
        }
    }
}
