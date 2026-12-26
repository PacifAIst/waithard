//! The eight perks: what they cost, and what they remember during a match.

use crate::numbers::perks::{BUDGET, et};
use crate::numbers::perks::{nowe, p1983, pesst, pmde, rm, smart_masochist, stml};
use crate::numbers::{grab, hatch};
use crate::ticks;

/// One of the eight.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Perk {
    /// 1983: whoever was pointed at can't move without being heard.
    P1983,
    /// Short-Term Memory Loss: items do half as much to its owner.
    Stml,
    /// Essential Tremor: the owner's items do more.
    Et,
    /// Purple Monkey Dishwasher: interrupted openings bring hatch points.
    Pmde,
    /// Resilience Matters: empty lockers make faster.
    Rm,
    /// No One Waits Eternally: quick jumps in round 3.
    Nowe,
    /// A silent hatch, and an outline for the rival.
    SmartMasochist,
    /// Pushing Every Single Second Through: half a point for half an hour without a step.
    Pesst,
}

impl Perk {
    /// All of them, in the order of `config.toml`.
    pub const ALL: [Self; 8] = [
        Self::P1983,
        Self::Stml,
        Self::Et,
        Self::Pmde,
        Self::Rm,
        Self::Nowe,
        Self::SmartMasochist,
        Self::Pesst,
    ];

    /// What it costs in the draft.
    pub fn price(self) -> u32 {
        (match self {
            Self::P1983 => p1983::PRICE,
            Self::Stml => stml::PRICE,
            Self::Et => et::PRICE,
            Self::Pmde => pmde::PRICE,
            Self::Rm => rm::PRICE,
            Self::Nowe => nowe::PRICE,
            Self::SmartMasochist => smart_masochist::PRICE,
            Self::Pesst => pesst::PRICE,
        }) as u32
    }
}

/// What a player has chosen: one bit for each perk.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Picks(pub u8);

impl Picks {
    /// With these.
    pub fn of(all: &[Perk]) -> Self {
        Self(all.iter().fold(0, |bits, p| bits | 1 << *p as u8))
    }

    /// Whether it is among them.
    pub fn has(self, perk: Perk) -> bool {
        self.0 & 1 << perk as u8 != 0
    }

    /// What they cost together.
    pub fn price(self) -> u32 {
        Perk::ALL
            .iter()
            .filter(|p| self.has(**p))
            .map(|p| p.price())
            .sum()
    }

    /// Whether the budget is enough.
    pub fn allowed(self) -> bool {
        self.price() <= BUDGET as u32
    }

    /// Every choice that the budget allows.
    pub fn all() -> impl Iterator<Item = Self> {
        (0..=255).map(Self).filter(|p| p.allowed())
    }
}

/// What the perk 1983 is doing.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Watch {
    /// Waits for a finger that points at the rival.
    Ready,
    /// Counts for how many ticks the rival has stood still. After that, one step is enough.
    Looks(u32),
    /// Has given its alarm. So many lockers were opened since.
    Empty(u32),
}

/// The perks of one player during a match.
#[derive(Clone, Debug, PartialEq)]
pub struct Perks {
    /// What was chosen.
    pub picks: Picks,
    /// What the rival has chosen. Only for STML and ET, which cancel each other.
    rival: Picks,
    /// Ticks in which one can't let go of the lid again. This one needs no perk.
    pub rest: u32,
    /// Ticks in which the last fake can still fool the rival.
    pub fooling: u32,
    /// 1983.
    pub watch: Watch,
    /// Stacks of PMDE.
    pub pmde: u32,
    /// Stacks of RM.
    pub rm: u32,
    /// Hits that Smart Masochist has taken.
    pub hits: u32,
    /// PESST: ticks without a step.
    pub still: u32,
    /// PESST has paid already.
    pub claimed: bool,
    /// And it was in this round, so the rival doesn't know yet.
    pub secret: bool,
}

impl Perks {
    /// At the start of a match.
    pub fn new(picks: Picks, rival: Picks) -> Self {
        Self {
            picks,
            rival,
            rest: 0,
            fooling: 0,
            watch: Watch::Ready,
            pmde: 0,
            rm: 0,
            hits: 0,
            still: 0,
            claimed: false,
            secret: false,
        }
    }

    /// Whether the player has it and it does something.
    pub fn works(&self, perk: Perk) -> bool {
        self.picks.has(perk)
            && match perk {
                Perk::Stml => !self.rival.has(Perk::Et),
                Perk::Et => !self.rival.has(Perk::Stml),
                _ => true,
            }
    }

    /// How much of what an item does arrives here. `rival` are the perks of the one it came from.
    pub fn suffers(&self) -> f32 {
        if self.works(Perk::Stml) {
            stml::TIMES
        } else {
            1.0
        }
    }

    /// How much more the player's items do to the rival.
    pub fn inflicts(&self) -> f32 {
        if self.works(Perk::Et) { et::TIMES } else { 1.0 }
    }

    /// How much faster this player opens the hatch. 1 is ordinary.
    pub fn opens(&self) -> f32 {
        1.0 + self.rm as f32 * rm::FASTER_PER_STACK
            + self.hits as f32 * smart_masochist::FASTER_PER_HIT
    }

    /// The same for the jump.
    pub fn jumps(&self) -> f32 {
        1.0 + self.rm as f32 * rm::FASTER_PER_STACK
    }

    /// How long the jumps take in this round, 1 is ordinary.
    pub fn jump_time(&self, round: u8) -> f32 {
        if self.nowe(round) {
            nowe::JUMP_TIMES
        } else {
            1.0
        }
    }

    /// Whether NOWE is on.
    pub fn nowe(&self, round: u8) -> bool {
        self.picks.has(Perk::Nowe) && round >= nowe::FROM_ROUND as u8
    }

    /// The rival has interrupted this player at the hatch.
    pub fn interrupted(&mut self) {
        if self.picks.has(Perk::Pmde) {
            self.pmde = (self.pmde + 1).min(pmde::MOST_STACKS as u32);
        }
    }

    /// This player has looked into a locker, whatever was inside.
    pub fn opened_one(&mut self) {
        if let Watch::Empty(n) = &mut self.watch {
            *n += 1;
            if *n >= p1983::LOCKERS as u32 {
                self.watch = Watch::Ready;
            }
        }
    }

    /// 1983: one tick more. `moves` is whether the rival does. Says whether that is the alarm.
    pub fn watches(&mut self, moves: bool) -> bool {
        let Watch::Looks(still) = &mut self.watch else {
            return false;
        };
        if !moves {
            *still += 1;
            return false;
        }
        let alarm = *still >= ticks(p1983::STILL_FIRST);
        self.watch = if alarm {
            Watch::Empty(0)
        } else {
            Watch::Looks(0)
        };
        alarm
    }

    /// This player has opened an empty locker.
    pub fn found_nothing(&mut self) {
        if self.picks.has(Perk::Rm) {
            self.rm = (self.rm + 1).min(rm::MOST_STACKS as u32);
        }
    }

    /// The rival has hit this player, with whatever. Says whether the body asks for more.
    pub fn hit(&mut self) -> bool {
        let more = self.picks.has(Perk::SmartMasochist);
        self.hits += u32::from(more);
        more
    }

    /// One tick later. `stepped` is whether one of the four keys for walking is down. Says whether PESST pays now.
    pub fn tick(&mut self, stepped: bool, times_faster: f32) -> bool {
        self.rest = self.rest.saturating_sub(1);
        self.fooling = self.fooling.saturating_sub(1);
        if !self.picks.has(Perk::Pesst) || self.claimed {
            return false;
        }
        self.still = if stepped { 0 } else { self.still + 1 };
        self.claimed = self.still >= ticks(pesst::STILL_FOR / times_faster);
        self.secret = self.claimed;
        self.claimed
    }

    /// Lets go of the hatch: the rest begins, and for a moment the rival can fall for it.
    pub fn lets_go(&mut self) {
        self.rest = ticks(hatch::REST);
        self.fooling = ticks(grab::FOOLED_WITHIN) + 1;
    }
}

/// Which two perks cancel each other, for the page.
pub fn cancels(mine: Picks, theirs: Picks) -> bool {
    (mine.has(Perk::Stml) && theirs.has(Perk::Et)) || (mine.has(Perk::Et) && theirs.has(Perk::Stml))
}
