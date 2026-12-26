//! What has just happened, for eyes and ears. The rules themselves never read it.

/// Something that happened in this tick.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Event {
    /// What it was.
    pub what: What,
    /// Whom it is about, 0 or 1, and 2 for nobody.
    pub who: usize,
    /// Where.
    pub at: [f32; 2],
    /// A number that belongs to it. What it means stands with each kind.
    pub n: i32,
    /// Which of the two can hear it. Only Smart Masochist makes a difference.
    pub heard: [bool; 2],
}

/// Everything that can happen.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum What {
    /// The clock before a round shows `n`.
    Countdown,
    /// Round `n` begins.
    RoundBegins,
    /// `who` has won the round. Nobody, if a tie is played again.
    RoundOver,
    /// `who` has won the match.
    MatchOver,
    /// `who` got `n` hundredths.
    Points,
    /// `who` begins to pull the hatch open.
    HatchOpens,
    /// The hatch opens by itself.
    HatchPops,
    /// The lid lies on the floor again.
    HatchSlams,
    /// The foot of `who` comes down. `n` is 1 if that has shut the hatch.
    Stomps,
    /// `who` lets go of the hatch with TAIT.
    LetsGo,
    /// `who` jumps. `n` is how many ticks it takes.
    Jumps,
    /// `who` is out.
    Escapes,
    /// `who` reaches out for the other one.
    Grabs,
    /// `who` has caught the other one. `n` is 1 if that one was jumping already.
    Catches,
    /// The hands of `who` were empty.
    Misses,
    /// `who` has fooled the other one with a fake.
    FakePaid,
    /// Something lies on the floor. `n` is the kind.
    ItemThere,
    /// An item was due, and nothing came.
    ItemEmpty,
    /// `who` has picked something up. `n` is the kind.
    ItemTaken,
    /// It was there for too long. `n` is the kind.
    ItemGone,
    /// `who` throws. `n` is the kind.
    Throws,
    /// It hit `who`. `n` is the kind.
    Hit,
    /// It hit a wall. `n` is the kind.
    HitsWall,
    /// `who` has laid a sweep.
    SweepLaid,
    /// `who` couldn't lay it. `n` says why, see [`crate::sweep::Close`].
    SweepRefused,
    /// `who` stepped on one.
    SweepGoes,
    /// Locker `n` begins to shine.
    LockerShines,
    /// `who` opens locker `n`.
    LockerOpens,
    /// The door of locker `n` falls shut.
    LockerShuts,
    /// It was empty, and `who` looks into nothing.
    LockerEmpty,
    /// The shotgun lies there.
    ShotgunThere,
    /// `who` fires it.
    Shot,
    /// It blew up in the hands of `who`.
    ShotgunBursts,
    /// A gust blows.
    Wind,
    /// `who` has PESST, and their half hour is over.
    PesstPays,
    /// `who` steps on creaky board `n`.
    Creaks,
    /// `who` woke up from dozing.
    WakesUp,
}
