//! What the mini skills of the eight people change in the rules. The other five only change what someone sees or hears.

use crate::numbers::{SIZES, grab, skills};

/// One of the eight, as their place in `people.toml`.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Person(pub u8);

impl Person {
    /// Manolo Herrador.
    pub const MANOLO: Self = Self(0);
    /// Naoto Matsumoto.
    pub const NAOTO: Self = Self(1);
    /// Tariq Al-Mansoor.
    pub const TARIQ: Self = Self(2);
    /// Mateo "Téo" Ferreira.
    pub const TEO: Self = Self(3);
    /// Amara Osei.
    pub const AMARA: Self = Self(4);
    /// Elena Novak.
    pub const ELENA: Self = Self(5);
    /// Priya Nair.
    pub const PRIYA: Self = Self(6);
    /// Ye Park.
    pub const YE: Self = Self(7);

    /// How tall they are, 1 is ordinary. Longer legs make fewer steps.
    pub fn size(self) -> f32 {
        SIZES.get(usize::from(self.0)).copied().unwrap_or(1.0)
    }

    /// How fast they run, 1 is ordinary.
    pub fn runs(self) -> f32 {
        if self == Self::TEO {
            1.0 + skills::teo::FASTER / 100.0
        } else {
            1.0
        }
    }

    /// How long they can't move after a stun or a grab, 1 is ordinary.
    pub fn recovers(self) -> f32 {
        if self == Self::MANOLO {
            1.0 - skills::manolo::SOONER / 100.0
        } else {
            1.0
        }
    }

    /// Seconds with empty hands after a missed grab.
    pub fn misses(self) -> f32 {
        if self == Self::YE {
            skills::ye::MISSED
        } else {
            grab::MISSED
        }
    }
}
