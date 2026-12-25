//! The bridge between the rules and the page.

use hatch_rules::body::{Foot, TICK};
use hatch_rules::{Game, Keys, view};
use wasm_bindgen::prelude::wasm_bindgen;

/// A match on this computer.
#[wasm_bindgen]
pub struct Match {
    game: Game,
    keys: [Keys; 2],
}

#[wasm_bindgen]
impl Match {
    /// `size_a` and `size_b` say how tall the two are.
    #[wasm_bindgen(constructor)]
    pub fn new(size_a: f32, size_b: f32) -> Self {
        Self {
            game: Game::new([size_a, size_b]),
            keys: [Keys::default(); 2],
        }
    }

    /// What player `who` presses from now on.
    pub fn press(&mut self, who: usize, ahead: i8, side: i8, run: bool, turn: u16, emote: u8) {
        self.keys[who & 1] = Keys {
            ahead,
            side,
            run,
            turn,
            emote,
        };
    }

    /// The next sixtieth of a second.
    pub fn tick(&mut self) {
        self.game.tick(self.keys);
    }

    /// x, z, where the body looks, metres per second, how far the pair of steps has come, and the foot that
    /// just landed: 0 none, 1 left, 2 right. Then the emote, 0 for none, and for how many seconds already.
    pub fn body(&self, who: usize) -> Vec<f32> {
        let b = &self.game.bodies[who & 1];
        let foot = match b.landed {
            None => 0.0,
            Some(Foot::Left) => 1.0,
            Some(Foot::Right) => 2.0,
        };
        let (emote, ticks) = b.emote.map_or((0, 0), |(e, t)| (e as u8, t));
        #[allow(clippy::cast_precision_loss)]
        let seconds = ticks as f32 * TICK;
        vec![
            b.at[0],
            b.at[1],
            b.face,
            b.pace(),
            b.stride,
            foot,
            f32::from(emote),
            seconds,
        ]
    }

    /// Seconds for which the lamp still goes wild.
    pub fn wild(&self) -> f32 {
        self.game.eggs.wild
    }
}

/// The camera of someone at `x` and `z`: x, height, z, and how far it is behind the shoulder.
#[wasm_bindgen]
pub fn camera(x: f32, z: f32, turn: f32, tilt: f32) -> Vec<f32> {
    let v = view::view([x, z], turn, tilt);
    vec![v.at[0], v.at[1], v.at[2], v.back]
}
