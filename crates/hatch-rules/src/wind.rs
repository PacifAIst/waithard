//! A gust for two people who only stand there. It needs sudden death.

use libm::{cosf, sinf};

use crate::body::{Act, TICK};
use crate::chance::Dice;
use crate::events::What;
use crate::numbers::wind;
use crate::{AROUND, Game, Keys, room, ticks};

/// The wind.
#[derive(Clone, Debug, PartialEq)]
pub struct Wind {
    /// Ticks for which both have been motionless.
    still: u32,
    /// How many it takes this time.
    due: u32,
    /// Ticks for which it still blows.
    pub blows: u32,
    /// Metres per second, while it blows.
    pub push: [f32; 2],
}

impl Wind {
    /// Calm.
    pub fn new(dice: &mut Dice, faster: f32) -> Self {
        Self {
            still: 0,
            due: ticks(dice.between(wind::AFTER) / faster),
            blows: 0,
            push: [0.0; 2],
        }
    }
}

impl Game {
    /// Pushes both the same way, or waits for them to stand still.
    pub(crate) fn wind_blows(&mut self, keys: [Keys; 2]) {
        if self.wind.blows > 0 {
            self.wind.blows -= 1;
            // Strong at first, then weaker
            let k = 2.0 * self.wind.blows as f32 / ticks(wind::LASTS) as f32;
            let by = self.wind.push.map(|p| p * k * TICK);
            let hole = self.hatch.hole();
            for who in 0..2 {
                let other = &self.bodies[1 - who];
                let around = room::Around {
                    hole,
                    other: (!matches!(other.act, Act::Gone)).then_some(other.at),
                };
                let body = &mut self.bodies[who];
                if body.place.is_none() && !matches!(body.act, Act::Gone) {
                    body.at = room::walk(body.at, by, &around);
                }
            }
            return;
        }
        if !self.setup.sudden_death() {
            return;
        }
        if (0..2).any(|who| !self.bodies[who].motionless(keys[who])) {
            if self.wind.still > 0 {
                self.wind = Wind::new(&mut self.dice, self.setup.times_faster());
            }
            return;
        }
        self.wind.still += 1;
        if self.wind.still >= self.wind.due {
            let way = self.dice.part() * AROUND;
            let far = self.dice.between(wind::PUSH);
            let speed = far / wind::LASTS;
            self.wind = Wind::new(&mut self.dice, self.setup.times_faster());
            self.wind.blows = ticks(wind::LASTS);
            self.wind.push = [sinf(way) * speed, cosf(way) * speed];
            self.event_at(What::Wind, 2, [0.0; 2], (way.to_degrees()) as i32);
        }
    }
}
