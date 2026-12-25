//! What a player sees: the camera over the right shoulder. Walls push it closer.

use libm::{cosf, sinf};

use crate::numbers::{ROOM, SOLID, camera, skills, walking};
use crate::people::Person;

/// Where a camera is, and how much room it had.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct View {
    /// x, height, z.
    pub at: [f32; 3],
    /// Metres between the shoulder and the camera.
    pub back: f32,
}

/// The camera of `person`, who stands at `at` and looks towards `turn`, and up by `tilt`, both in radians.
pub fn view(at: [f32; 2], turn: f32, tilt: f32, person: Person) -> View {
    let (distance, height) = if person == Person::TARIQ {
        (skills::tariq::DISTANCE, skills::tariq::HEIGHT)
    } else {
        (camera::DISTANCE, camera::HEIGHT)
    };
    let (s, c) = (sinf(turn), cosf(turn));
    let neck = [at[0], height, at[1]];
    // First to the shoulder, then back. Each time only as far as there is room
    let right = [-c, 0.0, s];
    let off = camera::OFF_WALLS.min(walking::BODY - 0.05);
    let side = room(neck, right, camera::SHOULDER, off);
    let shoulder = go(neck, right, side);
    let far = room(shoulder, ahead(turn, tilt).map(|w| -w), distance, off);
    let back = ahead(turn, tilt).map(|w| -w);
    View {
        at: go(shoulder, back, far),
        back: far,
    }
}

/// The way that someone looks, one metre long.
pub fn ahead(turn: f32, tilt: f32) -> [f32; 3] {
    let tilt = tilt.clamp(-camera::DOWN.to_radians(), camera::UP.to_radians());
    [sinf(turn) * cosf(tilt), sinf(tilt), cosf(turn) * cosf(tilt)]
}

/// So far that way.
pub fn go(from: [f32; 3], way: [f32; 3], far: f32) -> [f32; 3] {
    [
        from[0] + way[0] * far,
        from[1] + way[1] * far,
        from[2] + way[2] * far,
    ]
}

/// How far one can go that way, `most` at most, without coming nearer than `off` to anything.
pub fn room(from: [f32; 3], way: [f32; 3], most: f32, off: f32) -> f32 {
    let mut far = most;
    let (low, high) = (
        [-ROOM[0] + off, off, -ROOM[1] + off],
        [ROOM[0] - off, ROOM[2] - off, ROOM[1] - off],
    );
    for i in 0..3 {
        if way[i] > 0.0 {
            far = far.min((high[i] - from[i]) / way[i]);
        } else if way[i] < 0.0 {
            far = far.min((low[i] - from[i]) / way[i]);
        }
    }
    for s in &SOLID {
        let (low, high) = (
            [s[0] - off, -1.0, s[2] - off],
            [s[1] + off, s[4] + off, s[3] + off],
        );
        let (mut into, mut out) = (0.0_f32, far);
        for i in 0..3 {
            if way[i].abs() < 1e-6 {
                if from[i] <= low[i] || from[i] >= high[i] {
                    out = -1.0;
                }
                continue;
            }
            let (a, b) = ((low[i] - from[i]) / way[i], (high[i] - from[i]) / way[i]);
            into = into.max(a.min(b));
            out = out.min(a.max(b));
        }
        if into < out {
            far = into;
        }
    }
    far.max(0.0)
}
