//! The five emotes, and the one that Smart Masochist can't help. They move only the body, and walking ends them.

use crate::body::{TICK, around};
use crate::events::What;
use crate::numbers::perks::pwf;
use crate::numbers::{emotes, spots};
use crate::rounds::Phase;
use crate::{Game, Keys, far, ticks};

/// What a body can say.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Emote {
    /// Points to where the player looks.
    Point = 1,
    /// Laughs, holding the belly.
    Laugh,
    /// Waves the rival closer.
    Come,
    /// Stamps and shakes a fist.
    Angry,
    /// Falls asleep standing, or only pretends to.
    Doze,
    /// Wants more. It comes by itself after a hit, for the owner of Smart Masochist.
    More,
}

impl Emote {
    /// The one that a key press means.
    pub fn from_key(key: u8) -> Option<Self> {
        [
            Self::Point,
            Self::Laugh,
            Self::Come,
            Self::Angry,
            Self::Doze,
        ]
        .into_iter()
        .find(|e| *e as u8 == key)
    }

    /// Whether it is over after so many ticks. Dozing never is.
    pub fn over(self, ticks: u32) -> bool {
        let long = match self {
            Self::Point => emotes::POINT,
            Self::Laugh => emotes::LAUGH,
            Self::Come => emotes::COME,
            Self::Angry => emotes::ANGRY,
            Self::More => emotes::MORE,
            Self::Doze => return false,
        };
        ticks as f32 * TICK >= long
    }
}

impl Game {
    /// Emotes start, go on and end.
    pub(crate) fn emotes(&mut self, keys: [Keys; 2]) {
        for (who, keys) in keys.into_iter().enumerate() {
            let body = &mut self.bodies[who];
            let held = body.held;
            let game_key = keys.walks()
                || keys.using && !held.using
                || keys.grab && !held.grab
                || keys.throw && !held.throw
                || keys.stomp && !held.stomp;
            let quiet = body.free() && !keys.walks() && body.throwing == 0;
            // Whoever hasn't walked for a minute looks asleep. Nobody can tell whether they are
            body.idle = if quiet && !game_key {
                body.idle.saturating_add(1)
            } else {
                0
            };
            let tired = body.idle >= ticks(emotes::DOZE_AFTER) && self.phase == Phase::Play;
            let before = body.emote;
            body.emote = match before {
                _ if !quiet => None,
                Some((Emote::Doze, _)) if game_key => None,
                Some((emote, ticks)) => (!emote.over(ticks + 1)).then_some((emote, ticks + 1)),
                None => None,
            };
            // In front of the stove, a complete emote lights the fire of PWF. Dozing is never complete
            let at_the_stove =
                far(body.at, spots::STOVE) <= pwf::REACH && body.at[1] < spots::STOVE[1];
            let said_all = quiet && matches!(before, Some((e, t)) if e.over(t + 1));
            if body.at_the_hatch() {
                body.asks = false;
            }
            let sinks = tired && body.emote.is_none() && !body.asks && keys.emote == 0;
            if quiet && sinks {
                // The body stays as it was. Only the head sinks
                body.emote = Some((Emote::Doze, 0));
                if body.idle == ticks(emotes::DOZE_AFTER) {
                    self.tells(What::DozesOff, who, 0);
                }
                continue;
            }
            let new = Emote::from_key(keys.emote).or_else(|| body.asks.then_some(Emote::More));
            if quiet && let Some(new) = new {
                // Whoever says something looks at whom they say it to
                body.wants = around(keys.turn());
                body.emote = Some((new, 0));
                body.asks = false;
            }
            let dozed = |e: Option<(Emote, u32)>| matches!(e, Some((Emote::Doze, _)));
            if dozed(before) && !dozed(body.emote) {
                body.awake = 0;
                self.event(What::WakesUp, who, 0);
            }
            let plays = self.phase == Phase::Play;
            if plays && said_all && at_the_stove && self.perks[who].warms() {
                self.tells(What::FireLit, who, 0);
            }
        }
    }
}
