//! The bridge between the rules and the page: keys go in, and what one player may see comes out as JSON.

// Small numbers that fit into everything they are turned into here
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_possible_wrap,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

mod show;

use hatch_cpu::Cpu;
use hatch_rules::events::Event;
use hatch_rules::people::Person;
use hatch_rules::perks::Picks;
use hatch_rules::rounds::{Mode, Setup};
use hatch_rules::{Game, Keys, view};
use wasm_bindgen::prelude::wasm_bindgen;

/// A match on this computer.
#[wasm_bindgen]
pub struct Match {
    game: Game,
    keys: [Keys; 2],
    cpu: Option<Cpu>,
    /// What happened since the page last asked.
    news: Vec<Event>,
}

#[wasm_bindgen]
impl Match {
    /// `mode` is 0 for Practice with a clock of so many minutes, 1 for Quick match, 2 for Competition, and 3 for
    /// Competition with sudden death. The perks are one bit each, in the order of `config.toml`.
    #[wasm_bindgen(constructor)]
    pub fn new(mode: u8, minutes: f32, seed: u32, a: u8, b: u8, perks_a: u8, perks_b: u8) -> Self {
        let mode = match mode {
            0 => Mode::Practice { minutes },
            1 => Mode::Quick,
            n => Mode::Competition {
                sudden_death: n == 3,
            },
        };
        let setup = Setup {
            mode,
            seed: u64::from(seed),
            people: [Person(a), Person(b)],
            picks: [Picks(perks_a), Picks(perks_b)],
        };
        Self {
            game: Game::new(setup),
            keys: [Keys::default(); 2],
            cpu: None,
            news: Vec::new(),
        }
    }

    /// The computer plays the second one from now on.
    pub fn with_cpu(&mut self, level: u8) {
        let seed = self.game.setup.seed;
        self.cpu = Some(Cpu::new(&self.game, 1, level, seed));
    }

    /// What player `who` presses from now on. `buttons`: 1 run, 2 hatch and locker, 4 grab, 8 throw.
    #[allow(clippy::too_many_arguments)]
    pub fn press(
        &mut self,
        who: usize,
        ahead: i8,
        side: i8,
        buttons: u8,
        emote: u8,
        turn: u16,
        tilt: i16,
    ) {
        self.keys[who & 1] = Keys {
            ahead,
            side,
            run: buttons & 1 != 0,
            using: buttons & 2 != 0,
            grab: buttons & 4 != 0,
            throw: buttons & 8 != 0,
            emote,
            turn,
            tilt,
        };
    }

    /// The next sixtieth of a second.
    pub fn tick(&mut self) {
        if let Some(cpu) = &mut self.cpu {
            self.keys[1] = cpu.keys(&self.game);
        }
        self.game.tick(self.keys);
        self.news.extend_from_slice(&self.game.events);
    }

    /// Everything that the page draws for player `who`, and what has happened since the last time.
    pub fn show(&mut self, who: usize) -> String {
        let news = core::mem::take(&mut self.news);
        show::json(&self.game, who & 1, &news)
    }

    /// Player `who` goes. The other one has won.
    pub fn leaves(&mut self, who: usize) {
        self.game.leaves(who & 1);
    }

    /// Puts someone or something somewhere, to look at it. Only for tests and pictures.
    pub fn stage(&mut self, what: &str, who: usize, x: f32, z: f32) {
        show::stage(&mut self.game, what, who & 1, [x, z]);
    }
}

/// Perks for the computer, by chance.
#[wasm_bindgen]
pub fn cpu_perks(seed: u32) -> u8 {
    Cpu::picks(u64::from(seed)).0
}

/// The camera of someone at `x` and `z`: x, height, z, and how far it is behind the shoulder.
#[wasm_bindgen]
pub fn camera(x: f32, z: f32, turn: f32, tilt: f32, person: u8) -> Vec<f32> {
    let v = view::view([x, z], turn, tilt, Person(person));
    vec![v.at[0], v.at[1], v.at[2], v.back]
}

#[cfg(test)]
mod tests {
    use super::Match;

    /// Only as much JSON as this needs: brackets that fit, and quotes in pairs.
    fn looks_like_json(text: &str) -> bool {
        let count = |c: char| text.matches(c).count();
        count('{') == count('}') && count('[') == count(']') && count('"').is_multiple_of(2)
    }

    #[test]
    fn the_page_always_gets_something_it_can_read() {
        let mut game = Match::new(1, 0.0, 5, 0, 5, 0, 0);
        game.with_cpu(3);
        for kind in ["snowball", "basketball", "sweep", "hatchpoint", "shotgun"] {
            game.stage(&format!("lying {kind}"), 0, 2.0, 1.0);
        }
        game.stage("slot sweep", 0, 0.0, 0.0);
        for _ in 0..900 {
            game.tick();
        }
        let text = game.show(0);
        assert!(looks_like_json(&text), "{text}");
        assert!(
            text.contains(r#""phase":"play""#) && text.contains("RoundBegins"),
            "{text}"
        );
        game.leaves(0);
        let text = game.show(0);
        assert!(
            looks_like_json(&text) && text.contains(r#""stats":[{"#) && text.contains(r#""won":1"#)
        );
    }
}
