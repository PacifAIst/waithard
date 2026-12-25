//! The sweep: lies on the floor and stuns whoever comes near, also the one who laid it.

use libm::{cosf, sinf};

use crate::body::Act;
use crate::events::What;
use crate::numbers::sweep;
use crate::{Game, far, room, ticks};

/// A sweep that lies there.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Laid {
    /// Who laid it.
    pub owner: usize,
    /// Where.
    pub at: [f32; 2],
    /// Ticks since then. It needs a moment before it works.
    pub age: u32,
}

impl Laid {
    /// Whether it goes off when someone comes near.
    pub fn ready(&self) -> bool {
        self.age >= ticks(sweep::READY_AFTER)
    }
}

/// Why a sweep can't be laid somewhere.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Close {
    /// Too close to a wall or to furniture.
    Wall = 1,
    /// Too close to the hatch.
    Hatch,
    /// Too close to the rival.
    Rival,
    /// Too close to another sweep.
    Sweep,
}

impl Game {
    /// Where `who` would lay a sweep now, and what speaks against it.
    pub fn sweep_spot(&self, who: usize) -> ([f32; 2], Option<Close>) {
        let body = &self.bodies[who];
        let turn = body.look[0];
        let at = [
            body.at[0] + sinf(turn) * sweep::AHEAD,
            body.at[1] + cosf(turn) * sweep::AHEAD,
        ];
        let close = if room::to_walls(at) < sweep::AWAY_FROM_WALLS {
            Some(Close::Wall)
        } else if far(at, [0.0; 2]) < sweep::AWAY_FROM_HATCH {
            Some(Close::Hatch)
        } else if far(at, self.bodies[1 - who].at) < sweep::AWAY_FROM_RIVAL {
            Some(Close::Rival)
        } else if self
            .floor
            .sweeps
            .iter()
            .any(|s| far(at, s.at) < sweep::AWAY_FROM_SWEEPS)
        {
            Some(Close::Sweep)
        } else {
            None
        };
        (at, close)
    }

    /// Lays it down, or keeps it if the place is no good.
    pub(crate) fn lays_a_sweep(&mut self, who: usize) {
        let (at, close) = self.sweep_spot(who);
        if let Some(close) = close {
            self.event_at(What::SweepRefused, who, at, close as i32);
            return;
        }
        self.bodies[who].slot = None;
        self.bodies[who].emote = None;
        self.stats[who].used += 1;
        self.floor.sweeps.push(Laid {
            owner: who,
            at,
            age: 0,
        });
        self.event_at(What::SweepLaid, who, at, 0);
    }

    /// Someone steps on one.
    pub(crate) fn sweeps_go_off(&mut self) {
        let mut i = 0;
        while i < self.floor.sweeps.len() {
            self.floor.sweeps[i].age += 1;
            let laid = self.floor.sweeps[i];
            let on_it = (0..2).find(|who| {
                let body = &self.bodies[*who];
                laid.ready()
                    && !matches!(body.act, Act::Gone)
                    && far(body.at, laid.at) <= sweep::TRIGGER
            });
            let Some(who) = on_it else {
                i += 1;
                continue;
            };
            self.floor.sweeps.remove(i);
            self.event_at(What::SweepGoes, who, laid.at, 0);
            let mut long = sweep::STUN * self.perks[who].suffers();
            if laid.owner != who {
                long *= self.perks[laid.owner].inflicts();
                self.stats[laid.owner].hits += 1;
                self.hurts(who);
            }
            self.stun(who, long, Some(laid.owner), false);
        }
    }
}
