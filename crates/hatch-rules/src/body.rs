//! One player's body: where it is, where it goes, and when its feet touch the floor.

use libm::{atan2f, cosf, fabsf, hypotf, sinf};

use crate::emotes::Emote;
use crate::numbers::{net, walking};
use crate::{AROUND, Keys, room};

/// One tick in seconds.
pub const TICK: f32 = 1.0 / net::TICKS_PER_SECOND;

/// A foot that has just touched the floor.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Foot {
    /// The left one.
    Left,
    /// The right one.
    Right,
}

/// One player's body.
#[derive(Clone, Debug, PartialEq)]
pub struct Body {
    /// Metres from the middle of the cabin.
    pub at: [f32; 2],
    /// Metres per second.
    pub speed: [f32; 2],
    /// Where the body looks, in radians. 0 is along +z, and it grows towards +x.
    pub face: f32,
    /// How far the current pair of steps has come, 0 to 1. The left foot lands at 0, the right one at a half.
    pub stride: f32,
    /// The foot that landed in this tick.
    pub landed: Option<Foot>,
    /// Where the body turns to.
    pub wants: f32,
    /// What it says at the moment, and for how many ticks already.
    pub emote: Option<(Emote, u32)>,
    /// How tall this person is. Longer legs make fewer steps.
    pub size: f32,
}

impl Body {
    /// Someone who stands still.
    pub fn new(at: [f32; 2], face: f32, size: f32) -> Self {
        Self {
            at,
            speed: [0.0; 2],
            face,
            stride: 0.0,
            landed: None,
            wants: face,
            emote: None,
            size,
        }
    }

    /// Metres per second, whatever the direction.
    pub fn pace(&self) -> f32 {
        hypotf(self.speed[0], self.speed[1])
    }

    /// Moves on by one tick.
    pub fn tick(&mut self, keys: Keys) {
        let wish = wish(keys);
        for (speed, wish) in self.speed.iter_mut().zip(wish) {
            let most = walking::QUICKLY * TICK;
            *speed += (wish - *speed).clamp(-most, most);
        }
        let before = self.at;
        self.at = room::walk(self.at, [self.speed[0] * TICK, self.speed[1] * TICK]);
        // Whoever walks against a wall doesn't walk
        self.speed = [
            (self.at[0] - before[0]) / TICK,
            (self.at[1] - before[1]) / TICK,
        ];
        if keys.ahead != 0 || keys.side != 0 {
            self.wants = atan2f(wish[0], wish[1]);
            self.emote = None;
        } else if let Some(emote) = Emote::from_key(keys.emote) {
            // Whoever says something looks at whom they say it to
            self.wants = around(keys.turn());
            self.emote = Some((emote, 0));
        } else if let Some((emote, ticks)) = self.emote {
            self.emote = (!emote.over(ticks + 1)).then_some((emote, ticks + 1));
        }
        let most = walking::TURNS * TICK;
        self.face = around(self.face + around(self.wants - self.face).clamp(-most, most));
        self.step();
    }

    /// The feet: a pair of steps takes longer when walking than when running.
    fn step(&mut self) {
        let pace = self.pace();
        self.landed = None;
        if pace < 0.2 {
            self.stride = 0.0;
            return;
        }
        let k = ((pace - walking::WALK) / (walking::RUN - walking::WALK)).clamp(0.0, 1.0);
        let length =
            walking::WALK * walking::WALK_PAIR * (1.0 - k) + walking::RUN * walking::RUN_PAIR * k;
        let next = self.stride + pace * TICK / (length * self.size);
        if self.stride < 0.5 && next >= 0.5 {
            self.landed = Some(Foot::Right);
        } else if next >= 1.0 {
            self.landed = Some(Foot::Left);
        }
        self.stride = if next >= 1.0 { next - 1.0 } else { next };
    }
}

/// Where the keys want to go, in metres per second.
fn wish(keys: Keys) -> [f32; 2] {
    if keys.ahead == 0 && keys.side == 0 {
        return [0.0; 2];
    }
    let (ahead, side) = (
        f32::from(keys.ahead.signum()),
        f32::from(keys.side.signum()),
    );
    let pace = if keys.run {
        walking::RUN
    } else {
        walking::WALK
    };
    let k = pace / hypotf(ahead, side);
    let (s, c) = (sinf(keys.turn()), cosf(keys.turn()));
    // Someone who looks along +z has +x on their left
    [(ahead * s - side * c) * k, (ahead * c + side * s) * k]
}

/// The same direction between minus half a turn and half a turn.
pub fn around(mut a: f32) -> f32 {
    while a > AROUND / 2.0 {
        a -= AROUND;
    }
    while a <= -AROUND / 2.0 {
        a += AROUND;
    }
    debug_assert!(fabsf(a) <= AROUND / 2.0 + 1e-3);
    a
}
