//! What a player sees: the camera over the right shoulder. Walls push it closer.

use libm::{cosf, sinf};

use crate::numbers::{ROOM, SOLID, camera, walking};

/// Where a camera is, and how much room it had.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct View {
    /// x, height, z.
    pub at: [f32; 3],
    /// Metres between the shoulder and the camera.
    pub back: f32,
}

/// The camera of someone who stands at `at` and looks towards `turn`, and up by `tilt`, both in radians.
pub fn view(at: [f32; 2], turn: f32, tilt: f32) -> View {
    let tilt = tilt.clamp(-camera::DOWN.to_radians(), camera::UP.to_radians());
    let (s, c) = (sinf(turn), cosf(turn));
    let neck = [at[0], camera::HEIGHT, at[1]];
    // First to the shoulder, then back. Each time only as far as there is room
    let right = [-c, 0.0, s];
    let side = room(neck, right, camera::SHOULDER);
    let shoulder = go(neck, right, side);
    let back = [-s * cosf(tilt), -sinf(tilt), -c * cosf(tilt)];
    let far = room(shoulder, back, camera::DISTANCE);
    View {
        at: go(shoulder, back, far),
        back: far,
    }
}

fn go(from: [f32; 3], way: [f32; 3], far: f32) -> [f32; 3] {
    [
        from[0] + way[0] * far,
        from[1] + way[1] * far,
        from[2] + way[2] * far,
    ]
}

/// How far one can go that way, `most` at most, without coming near anything.
fn room(from: [f32; 3], way: [f32; 3], most: f32) -> f32 {
    let off = camera::OFF_WALLS.min(walking::BODY - 0.05);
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
