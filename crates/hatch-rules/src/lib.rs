//! The rules of Wait Hard. [`Game::tick`] takes the keys of both players and moves the game on by one
//! sixtieth of a second. It knows no clock, no network and no screen, and gives the same result on every
//! computer, because both players' computers run it at the same time.

pub mod body;
pub mod eggs;
pub mod emotes;
pub mod room;
pub mod view;

/// Every number of the game, from `config.toml`, and the walls, from `cabin.toml`.
#[allow(clippy::unreadable_literal, clippy::excessive_precision)]
pub mod numbers {
    include!(concat!(env!("OUT_DIR"), "/numbers.rs"));
}

use body::Body;

/// What one player presses in one tick, and where they look.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Keys {
    /// 1 forward, -1 back.
    pub ahead: i8,
    /// 1 to the right, -1 to the left.
    pub side: i8,
    /// Left shift.
    pub run: bool,
    /// Where the camera looks, once around in 65,536 steps. 0 looks along +z, and it grows towards +x.
    pub turn: u16,
    /// The emote that was chosen in this tick, 0 for none. See [`emotes::Emote`].
    pub emote: u8,
}

/// One full turn, in radians.
pub const AROUND: f32 = core::f32::consts::TAU;

impl Keys {
    /// Where the camera looks, in radians.
    pub fn turn(self) -> f32 {
        f32::from(self.turn) / 65536.0 * AROUND
    }
}

/// Everything there is to know about a match.
#[derive(Clone, Debug, PartialEq)]
pub struct Game {
    /// Ticks since the start.
    pub tick: u32,
    /// Both players.
    pub bodies: [Body; 2],
    /// What nobody is told about.
    pub eggs: eggs::Eggs,
}

impl Game {
    /// Both stand in front of their lockers and look at the hatch. `sizes` says how tall they are, 1 is ordinary.
    pub fn new(sizes: [f32; 2]) -> Self {
        let quarter = AROUND / 4.0;
        Self {
            tick: 0,
            eggs: eggs::Eggs::default(),
            bodies: [
                Body::new(numbers::spots::START_A, quarter, sizes[0]),
                Body::new(numbers::spots::START_B, 3.0 * quarter, sizes[1]),
            ],
        }
    }

    /// The next sixtieth of a second.
    pub fn tick(&mut self, keys: [Keys; 2]) {
        for (body, keys) in self.bodies.iter_mut().zip(keys) {
            body.tick(keys);
        }
        self.eggs.tick(self.tick, &self.bodies);
        self.tick += 1;
    }
}
