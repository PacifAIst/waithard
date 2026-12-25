//! The walls and the furniture.

use libm::sqrtf;

use crate::numbers::{ROOM, SOLID, walking};

/// Whether someone can stand here.
pub fn free(at: [f32; 2]) -> bool {
    let r = walking::BODY - 1e-3;
    at[0].abs() <= ROOM[0] - r
        && at[1].abs() <= ROOM[1] - r
        && SOLID.iter().all(|s| away(at, s).0 >= r)
}

/// Goes one small step and slides along whatever is in the way.
pub fn walk(from: [f32; 2], by: [f32; 2]) -> [f32; 2] {
    // Both ways at once first, and if that doesn't fit, one after the other
    for by in [by, [by[0], 0.0], [0.0, by[1]]] {
        let to = push([from[0] + by[0], from[1] + by[1]]);
        if free(to) {
            return to;
        }
    }
    from
}

/// Out of the walls and round the corners.
fn push(mut at: [f32; 2]) -> [f32; 2] {
    let r = walking::BODY;
    for _ in 0..4 {
        for (at, half) in at.iter_mut().zip(ROOM) {
            *at = at.clamp(r - half, half - r);
        }
        for s in &SOLID {
            let (far, way) = away(at, s);
            if far < r {
                at = [at[0] + way[0] * (r - far), at[1] + way[1] * (r - far)];
            }
        }
    }
    at
}

/// How far it is to a box, below zero inside of it, and the shortest way out.
fn away(at: [f32; 2], s: &[f32; 5]) -> (f32, [f32; 2]) {
    let near = [at[0].clamp(s[0], s[1]), at[1].clamp(s[2], s[3])];
    let d = [at[0] - near[0], at[1] - near[1]];
    let far = sqrtf(d[0] * d[0] + d[1] * d[1]);
    if far > 0.0 {
        return (far, [d[0] / far, d[1] / far]);
    }
    let out = [
        (at[0] - s[0], [-1.0, 0.0]),
        (s[1] - at[0], [1.0, 0.0]),
        (at[1] - s[2], [0.0, -1.0]),
        (s[3] - at[1], [0.0, 1.0]),
    ];
    let (deep, way) = out.into_iter().fold((f32::MAX, [0.0; 2]), |best, one| {
        if one.0 < best.0 { one } else { best }
    });
    (-deep, way)
}
