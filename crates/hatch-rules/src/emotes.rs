//! The five emotes. They move only the body, and walking ends them.

use crate::body::TICK;
use crate::numbers::emotes;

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
    #[allow(clippy::cast_precision_loss)]
    pub fn over(self, ticks: u32) -> bool {
        let long = match self {
            Self::Point => emotes::POINT,
            Self::Laugh => emotes::LAUGH,
            Self::Come => emotes::COME,
            Self::Angry => emotes::ANGRY,
            Self::Doze => return false,
        };
        ticks as f32 * TICK >= long
    }
}
