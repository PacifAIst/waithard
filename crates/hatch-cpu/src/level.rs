//! The bar from 1 to 10. It changes how human the CPU is, never the rules.

use hatch_rules::numbers::cpu;
use libm::powf;

/// What a level means.
#[derive(Clone, Copy, Debug)]
pub struct Level {
    /// 1 to 10.
    pub n: f32,
    /// Seconds until it has understood what it sees.
    pub reaction: f32,
    /// Seconds between two moments in which it doesn't pay attention.
    pub away_every: f32,
    /// How long such a moment is.
    pub away_for: f32,
    /// Share of its decisions that are silly.
    pub mistakes: f32,
    /// How often it waits until an opening looks serious before it grabs.
    pub patience: f32,
    /// How often it jumps although the rival is near.
    pub dares: f32,
    /// How often it stamps on an open hatch instead of waiting for someone to grab.
    pub stomps: f32,
    /// Radians by which it misses.
    pub aims_off: f32,
    /// Radians per second.
    pub turns: f32,
}

impl Level {
    /// Between the first and the last level, everything grows by equal factors, and patience by equal steps.
    pub fn new(level: u8) -> Self {
        let n = f32::from(level).clamp(1.0, cpu::LEVELS);
        let k = (n - 1.0) / (cpu::LEVELS - 1.0);
        let grows = |[low, high]: [f32; 2]| low * powf(high / low, k);
        Self {
            n,
            reaction: grows(cpu::REACTION),
            away_every: grows(cpu::LOOKS_AWAY_EVERY),
            away_for: grows(cpu::LOOKS_AWAY_FOR),
            mistakes: grows(cpu::MISTAKES),
            patience: cpu::PATIENCE[0] + (cpu::PATIENCE[1] - cpu::PATIENCE[0]) * k,
            dares: grows(cpu::DARES),
            stomps: grows(cpu::STOMPS),
            aims_off: grows(cpu::AIMS_OFF).to_radians(),
            turns: grows(cpu::TURNS),
        }
    }

    /// In a match of full length, nobody is in a hurry.
    pub fn takes_its_time(&mut self) {
        self.dares *= cpu::LONG_MATCH;
        self.mistakes *= cpu::LONG_MATCH;
    }

    /// Whether it learns from its rival.
    pub fn remembers(&self) -> bool {
        self.n >= cpu::REMEMBERS_FROM
    }
}
