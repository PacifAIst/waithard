//! The bridge between the rules and the page: keys go in, and what one player may see comes out as JSON.

// Small numbers that fit into everything they are turned into here
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_possible_wrap,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

mod qr;
mod show;

use hatch_cpu::Cpu;
use hatch_rules::body::Foot;
use hatch_rules::events::Event;
use hatch_rules::people::Person;
use hatch_rules::perks::Picks;
use hatch_rules::rounds::{Mode, Setup};
use hatch_rules::{Game, Keys, view};
use hatch_sync::Duel;
use wasm_bindgen::prelude::wasm_bindgen;

use crate::show::Seen;

/// A match, on this computer or with someone at another one.
#[wasm_bindgen]
pub struct Match {
    /// The whole match, if nobody sits at another computer.
    game: Game,
    keys: [Keys; 2],
    cpu: Option<Cpu>,
    /// The match with a friend, and who of the two plays here.
    duel: Option<(Duel, usize)>,
    /// What happened since the page last asked, and which feet came down.
    news: Vec<Event>,
    feet: [Option<Foot>; 2],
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
            duel: None,
            news: Vec::new(),
            feet: [None; 2],
        }
    }

    /// The computer plays the second one from now on.
    pub fn with_cpu(&mut self, level: u8) {
        let seed = self.game.setup.seed;
        self.cpu = Some(Cpu::new(&self.game, 1, level, seed));
    }

    /// The other one sits at another computer from now on. `me` plays here.
    pub fn with_friend(&mut self, me: usize) {
        self.duel = Some((Duel::new(self.game.clone(), me & 1), me & 1));
    }

    /// What player `who` presses from now on. `buttons`: 1 run, 2 hatch and locker, 4 grab, 8 throw,
    /// 16 stomp.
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
            stomp: buttons & 16 != 0,
            emote,
            turn,
            tilt,
        };
    }

    /// Whether nothing more can be guessed about the friend. Then the match waits.
    pub fn waits(&self) -> bool {
        self.duel.as_ref().is_some_and(|(d, _)| d.waits())
    }

    /// The next sixtieth of a second. Returns false if the match has to wait for the friend.
    pub fn tick(&mut self) -> bool {
        if let Some((duel, me)) = &mut self.duel {
            return duel.tick(self.keys[*me]);
        }
        if let Some(cpu) = &mut self.cpu {
            self.keys[1] = cpu.keys(&self.game);
        }
        self.game.tick(self.keys);
        self.news.extend_from_slice(&self.game.events);
        for (foot, body) in self.feet.iter_mut().zip(&self.game.bodies) {
            *foot = body.landed.or(*foot);
        }
        true
    }

    /// Everything that the page draws for player `who`, and what has happened since the last time.
    pub fn show(&mut self, who: usize) -> String {
        let (news, feet, slip) = match &mut self.duel {
            Some((duel, _)) => duel.take_news(),
            None => (
                core::mem::take(&mut self.news),
                core::mem::take(&mut self.feet),
                [[0.0; 2]; 2],
            ),
        };
        let [now, sure] = match &self.duel {
            Some((duel, _)) => [duel.now(), duel.sure()],
            None => [&self.game; 2],
        };
        let seen = Seen {
            now,
            sure,
            me: who & 1,
            news: &news,
            feet,
            slip,
        };
        show::json(&seen)
    }

    /// Player `who` goes. The other one has won.
    pub fn leaves(&mut self, who: usize) {
        match &mut self.duel {
            Some((duel, _)) => duel.leaves(who & 1),
            None => self.game.leaves(who & 1),
        }
    }

    /// What the friend's computer needs to know now.
    pub fn packet(&self) -> Vec<u8> {
        self.duel.as_ref().map_or(Vec::new(), |(d, _)| d.packet())
    }

    /// Something has come from the friend's computer.
    pub fn hear(&mut self, packet: &[u8]) {
        if let Some((duel, _)) = &mut self.duel {
            duel.hear(packet);
        }
    }

    /// How fast the clock should go here, so that both stay together. 1 is normal.
    pub fn pace(&self) -> f32 {
        self.duel.as_ref().map_or(1.0, |(d, _)| d.pace())
    }

    /// Whether the friend's computer has everything it needs to see the end of the match.
    pub fn is_through(&self) -> bool {
        self.duel.as_ref().is_none_or(|(d, _)| d.is_through())
    }

    /// Whether the two computers have come to different results. Then the match can't go on.
    pub fn is_split(&self) -> bool {
        self.duel.as_ref().is_some_and(|(d, _)| d.is_split())
    }

    /// Puts someone or something somewhere, to look at it. Only for tests and pictures.
    pub fn stage(&mut self, what: &str, who: usize, x: f32, z: f32) {
        show::stage(&mut self.game, what, who & 1, [x, z]);
    }
}

/// A link as a QR code: first how many squares it is wide, then the dark ones as one SVG path.
#[wasm_bindgen]
pub fn qr(text: &str) -> String {
    qr::draw(text).map_or(String::new(), |(path, size)| format!("{size} {path}"))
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
