//! One player's body: where it is, where it goes, what it does, and when its feet touch the floor.

use libm::{atan2f, cosf, fabsf, hypotf, sinf};

use crate::emotes::Emote;
use crate::items::Kind;
use crate::numbers::{net, spots, troll, walking};
use crate::people::Person;
use crate::room::{self, Around};
use crate::{AROUND, Keys};

/// One tick in seconds.
pub const TICK: f32 = 1.0 / net::TICKS_PER_SECOND;

/// A foot that has just touched the floor.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Foot {
    /// The left one.
    Left,
    /// The right one.
    Right,
}

/// What a body does with all of itself. All times are ticks, `done` out of `of`.
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Act {
    /// Nothing. It can walk.
    Free,
    /// Pulls the hatch open.
    Open {
        /// Grows faster with RM.
        done: f32,
        /// How much it takes.
        of: f32,
        /// Has clicked again just before the end, and jumps at once.
        eager: bool,
    },
    /// Jumps into the hatch.
    Jump {
        /// Grows faster with RM.
        done: f32,
        /// How much it takes.
        of: f32,
    },
    /// Opens a locker.
    Locker {
        /// So far.
        done: u32,
        /// How much it takes.
        of: u32,
        /// 0 is the one behind the first player.
        which: usize,
    },
    /// Reaches out for the other one, and then stands there with empty hands.
    Grab {
        /// So far.
        done: u32,
        /// How much it takes.
        of: u32,
    },
    /// Stamps on the open hatch.
    Stomp {
        /// So far.
        done: u32,
        /// How much it takes.
        of: u32,
    },
    /// Holds the other one, or is held.
    Held {
        /// So far.
        done: u32,
        /// How much it takes.
        of: u32,
        /// Whether this is the one who was caught.
        caught: bool,
    },
    /// Can't move, after a sweep or the shotgun.
    Stun {
        /// So far.
        done: u32,
        /// How much it takes.
        of: u32,
        /// Because the shotgun blew up in the own hands.
        burnt: bool,
    },
    /// Has left through the hatch.
    Gone,
    /// An Archon has touched it.
    Taken {
        /// So far.
        done: u32,
        /// How much it takes.
        of: u32,
    },
}

/// Something that makes slower for a while.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Slow {
    /// Ticks that are left.
    pub left: u32,
    /// How much slower, 0.25 is a quarter.
    pub by: f32,
}

/// One player's body.
#[derive(Clone, Debug, PartialEq)]
pub struct Body {
    /// Who it is.
    pub person: Person,
    /// Metres from the middle of the cabin.
    pub at: [f32; 2],
    /// Metres per second, as it really moves.
    pub speed: [f32; 2],
    /// Metres per second, as it would move if nothing were in its way.
    drive: [f32; 2],
    /// Where the body looks, in radians. 0 is along +z, and it grows towards +x.
    pub face: f32,
    /// Where the body turns to.
    pub wants: f32,
    /// Where the player looks, around and up. The head follows.
    pub look: [f32; 2],
    /// How far the current pair of steps has come, 0 to 1. The left foot lands at 0, the right one at a half.
    pub stride: f32,
    /// The foot that landed in this tick.
    pub landed: Option<Foot>,
    /// What it does.
    pub act: Act,
    /// Where it has to stand for that. It goes there by itself.
    pub place: Option<[f32; 2]>,
    /// Ticks since it began to throw, 0 for not throwing.
    pub throwing: u32,
    /// What it carries.
    pub slot: Option<Kind>,
    /// What it says at the moment, and for how many ticks already.
    pub emote: Option<(Emote, u32)>,
    /// Smart Masochist was hit and will ask for more.
    pub asks: bool,
    /// Ticks since it woke up from dozing. Large, if it never did.
    pub awake: u32,
    /// Ticks since it last ran. Large, if it never did.
    pub ran: u32,
    /// Ticks of blur that are left.
    pub blur: u32,
    /// Ticks of red that are left.
    pub red: u32,
    /// The slowdown of the basketball, and the one of the shotgun, which is also how long the screen sways.
    pub slow: [Slow; 2],
    /// Ticks of limping that are left. It goes on in the next round.
    pub limp: u32,
    /// Ticks since it last walked, or did anything else with its hands or feet.
    pub idle: u32,
    /// What was pressed in the last tick.
    pub held: Keys,
}

impl Body {
    /// Player `who` before a round.
    pub fn at_start(who: usize, person: Person) -> Self {
        let quarter = AROUND / 4.0;
        let (at, face) = if who == 0 {
            (spots::START_A, quarter)
        } else {
            (spots::START_B, -quarter)
        };
        Self {
            person,
            at,
            speed: [0.0; 2],
            drive: [0.0; 2],
            face,
            wants: face,
            look: [face, 0.0],
            stride: 0.0,
            landed: None,
            act: Act::Free,
            place: None,
            throwing: 0,
            slot: None,
            emote: None,
            asks: false,
            awake: u32::MAX,
            ran: u32::MAX,
            blur: 0,
            red: 0,
            slow: [Slow::default(); 2],
            limp: 0,
            idle: 0,
            held: Keys::default(),
        }
    }

    /// Metres per second, whatever the direction.
    pub fn pace(&self) -> f32 {
        hypotf(self.speed[0], self.speed[1])
    }

    /// Whether it opens the hatch or jumps in.
    pub fn at_the_hatch(&self) -> bool {
        matches!(self.act, Act::Open { .. } | Act::Jump { .. })
    }

    /// Whether it can start something new.
    pub fn free(&self) -> bool {
        matches!(self.act, Act::Free)
    }

    /// Whether it only stands there. Looking around, emotes and the chat don't change that.
    pub fn motionless(&self, keys: Keys) -> bool {
        self.free() && !keys.walks() && self.pace() < 0.05
    }

    /// Stops whatever it does, and stands there.
    pub fn stop(&mut self) {
        self.act = Act::Free;
        self.place = None;
    }

    /// How fast it can go now, 1 is ordinary.
    fn strength(&self) -> f32 {
        let slower = self
            .slow
            .iter()
            .filter(|s| s.left > 0)
            .fold(0.0_f32, |most, s| most.max(s.by));
        let limps = if self.limp > 0 { troll::SLOWER } else { 0.0 };
        (1.0 - slower) * (1.0 - limps)
    }

    /// Blur, slowdowns and the rest get weaker by one tick.
    pub fn effects_run_down(&mut self) {
        self.blur = self.blur.saturating_sub(1);
        self.red = self.red.saturating_sub(1);
        self.limp = self.limp.saturating_sub(1);
        for s in &mut self.slow {
            s.left = s.left.saturating_sub(1);
        }
        self.awake = self.awake.saturating_add(1);
        self.ran = self.ran.saturating_add(1);
        match &mut self.act {
            Act::Stun { done, of, .. } => {
                *done += 1;
                if done >= of {
                    self.stop();
                }
            }
            Act::Taken { done, of } => *done = (*done + 1).min(*of),
            _ => {}
        }
    }

    /// Moves on by one tick.
    pub fn tick(&mut self, keys: Keys, around_: &Around) {
        self.look = [keys.turn(), keys.tilt()];
        self.landed = None;
        if !self.free() {
            self.speed = [0.0; 2];
            self.drive = [0.0; 2];
            self.stride = 0.0;
            if let (None, Some(way)) = (self.place, around_.squeezes(self.at)) {
                let k = walking::SQUEEZE * TICK;
                self.at = [self.at[0] + way[0] * k, self.at[1] + way[1] * k];
            }
            if let Some(place) = self.place {
                let d = [place[0] - self.at[0], place[1] - self.at[1]];
                let long = hypotf(d[0], d[1]);
                let most = (walking::SQUEEZE * TICK).min(long);
                if long > 1e-4 {
                    self.at = [
                        self.at[0] + d[0] / long * most,
                        self.at[1] + d[1] / long * most,
                    ];
                }
            }
            self.turn();
            return;
        }
        if let Some(way) = around_.squeezes(self.at) {
            // The hatch opens under their feet
            let k = walking::SQUEEZE * TICK;
            self.at = [self.at[0] + way[0] * k, self.at[1] + way[1] * k];
            self.speed = [way[0] * walking::WALK, way[1] * walking::WALK];
            self.step();
            return;
        }
        let wish = wish(keys, self.strength(), self.person.runs());
        for (drive, wish) in self.drive.iter_mut().zip(wish) {
            let most = walking::QUICKLY * TICK;
            *drive += (wish - *drive).clamp(-most, most);
        }
        let before = self.at;
        self.at = room::walk(self.at, self.drive.map(|d| d * TICK), around_);
        // Whoever walks against a wall doesn't walk
        self.speed = [
            (self.at[0] - before[0]) / TICK,
            (self.at[1] - before[1]) / TICK,
        ];
        if keys.walks() {
            self.wants = atan2f(wish[0], wish[1]);
            if keys.run && self.pace() > walking::WALK {
                self.ran = 0;
            }
        }
        if self.throwing > 0 {
            // Whoever throws looks at whom they throw at
            self.wants = around(keys.turn());
        }
        self.turn();
        self.step();
    }

    fn turn(&mut self) {
        let most = walking::TURNS * TICK;
        self.face = around(self.face + around(self.wants - self.face).clamp(-most, most));
    }

    /// The feet: a pair of steps takes longer when walking than when running.
    fn step(&mut self) {
        let pace = self.pace();
        if pace < 0.2 {
            self.stride = 0.0;
            return;
        }
        let k = ((pace - walking::WALK) / (walking::RUN - walking::WALK)).clamp(0.0, 1.0);
        let length =
            walking::WALK * walking::WALK_PAIR * (1.0 - k) + walking::RUN * walking::RUN_PAIR * k;
        let next = self.stride + pace * TICK / (length * self.person.size());
        if self.stride < 0.5 && next >= 0.5 {
            self.landed = Some(Foot::Right);
        } else if next >= 1.0 {
            self.landed = Some(Foot::Left);
        }
        self.stride = if next >= 1.0 { next - 1.0 } else { next };
    }

    /// Where the foot that has just landed is.
    pub fn foot(&self) -> Option<[f32; 2]> {
        let left = match self.landed? {
            Foot::Left => 0.1,
            Foot::Right => -0.1,
        };
        Some([
            self.at[0] + left * cosf(self.face),
            self.at[1] - left * sinf(self.face),
        ])
    }

    /// Which of the four creaky boards the foot came down on, 1 to 4.
    pub fn creaks(&self) -> Option<i32> {
        let foot = self.foot()?;
        let boards = [
            spots::CREAK_1,
            spots::CREAK_2,
            spots::CREAK_3,
            spots::CREAK_4,
        ];
        let near = |b: &[f32; 2]| fabsf(foot[0] - b[0]) < 0.44 && fabsf(foot[1] - b[1]) < 0.10;
        boards.iter().position(near).map(|i| i as i32 + 1)
    }
}

/// Where the keys want to go, in metres per second.
fn wish(keys: Keys, strength: f32, runs: f32) -> [f32; 2] {
    if !keys.walks() {
        return [0.0; 2];
    }
    let (ahead, side) = (
        f32::from(keys.ahead.signum()),
        f32::from(keys.side.signum()),
    );
    let pace = if keys.run {
        walking::RUN * runs
    } else {
        walking::WALK
    };
    let k = pace * strength / hypotf(ahead, side);
    let (s, c) = (sinf(keys.turn()), cosf(keys.turn()));
    // Someone who looks along +z has +x on their left
    [(ahead * s - side * c) * k, (ahead * c + side * s) * k]
}

/// The same direction between minus half a turn and half a turn.
pub fn around(mut a: f32) -> f32 {
    while a > AROUND / 2.0 {
        a -= AROUND;
    }
    while a <= -AROUND / 2.0 {
        a += AROUND;
    }
    a
}

/// The direction from one place to another.
pub fn towards(from: [f32; 2], to: [f32; 2]) -> f32 {
    atan2f(to[0] - from[0], to[1] - from[1])
}
