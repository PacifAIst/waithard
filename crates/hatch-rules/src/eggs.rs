//! Hidden things. They are part of the rules only so that both players see them at the same time.

use libm::{atan2f, fabsf};

use crate::body::{Body, TICK, around};
use crate::emotes::Emote;
use crate::numbers::{eggs, net, spots};

/// How many times someone has to point.
#[allow(clippy::cast_possible_truncation, clippy::cast_sign_loss)]
const POINTS: usize = eggs::POINTS as usize;

/// What the two have found so far.
#[derive(Clone, Debug, Default, PartialEq)]
pub struct Eggs {
    /// When each player last pointed at a locker, the latest first.
    pointed: [[Option<u32>; POINTS]; 2],
    /// Seconds for which the lamp still goes wild.
    pub wild: f32,
}

impl Eggs {
    /// Looks at both bodies after they have moved.
    #[allow(clippy::cast_precision_loss)]
    pub fn tick(&mut self, now: u32, bodies: &[Body; 2]) {
        self.wild = (self.wild - TICK).max(0.0);
        for (times, body) in self.pointed.iter_mut().zip(bodies) {
            if body.emote != Some((Emote::Point, 0)) || !at_a_locker(body) {
                continue;
            }
            times.rotate_right(1);
            times[0] = Some(now);
            if times[POINTS - 1]
                .is_some_and(|first| ((now - first) as f32) < eggs::WITHIN * net::TICKS_PER_SECOND)
            {
                self.wild = eggs::WILD;
                *times = [None; POINTS];
            }
        }
    }
}

fn at_a_locker(body: &Body) -> bool {
    [spots::LOCKER_SPOT_1, spots::LOCKER_SPOT_2]
        .into_iter()
        .any(|l| {
            let way = atan2f(l[0] - body.at[0], l[1] - body.at[1]);
            fabsf(around(way - body.wants)) < eggs::AIM.to_radians()
        })
}
