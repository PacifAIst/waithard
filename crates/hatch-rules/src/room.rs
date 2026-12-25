//! The walls, the furniture, the open hatch and the other player: everything that one can walk into.

use libm::sqrtf;

use crate::numbers::{ROOM, SOLID, hatch, walking};

/// What is in the way besides walls and furniture.
#[derive(Clone, Copy, Debug, Default)]
pub struct Around {
    /// Whether the hatch is open. Nobody walks into it by accident.
    pub hole: bool,
    /// Where the other one stands.
    pub other: Option<[f32; 2]>,
}

/// The open hatch, with the lid that stands behind it.
const HOLE: [f32; 5] = [
    -hatch::HOLE[0],
    hatch::HOLE[0],
    -hatch::HOLE[1],
    hatch::HOLE[0],
    1.0,
];

/// How much closer than allowed still counts as free. Numbers on a computer are never quite exact.
const SLACK: f32 = 1e-3;

impl Around {
    /// The way out for someone under whose feet the hatch has just opened. Never into the arms of the other one.
    pub fn squeezes(&self, at: [f32; 2]) -> Option<[f32; 2]> {
        let r = walking::BODY;
        if !self.hole || away(at, &HOLE).0 >= r - 2.0 * SLACK {
            return None;
        }
        let ways = [
            ([HOLE[0] - r, at[1]], [-1.0, 0.0]),
            ([HOLE[1] + r, at[1]], [1.0, 0.0]),
            ([at[0], HOLE[2] - r], [0.0, -1.0]),
            ([at[0], HOLE[3] + r], [0.0, 1.0]),
        ];
        let taken = |to: [f32; 2]| {
            self.other
                .is_some_and(|other| crate::far(to, other) < 2.0 * r)
        };
        ways.into_iter()
            .filter(|(to, _)| !taken(*to))
            .min_by(|a, b| crate::far(a.0, at).total_cmp(&crate::far(b.0, at)))
            .map(|(_, way)| way)
    }
}

/// Whether someone can stand here, as far as walls and furniture are concerned.
pub fn clear(at: [f32; 2], r: f32) -> bool {
    at[0].abs() <= ROOM[0] - r
        && at[1].abs() <= ROOM[1] - r
        && SOLID.iter().all(|s| away(at, s).0 >= r)
}

/// Whether someone can stand here.
pub fn free(at: [f32; 2], around: &Around) -> bool {
    let r = walking::BODY - SLACK;
    clear(at, r)
        && (!around.hole || away(at, &HOLE).0 >= r)
        && around
            .other
            .is_none_or(|other| crate::far(at, other) >= 2.0 * r)
}

/// Goes one small step and slides along whatever is in the way.
pub fn walk(from: [f32; 2], by: [f32; 2], around: &Around) -> [f32; 2] {
    if by.iter().all(|b| b.abs() < 1e-6) {
        return from;
    }
    // Both ways at once first, and if that doesn't fit, one after the other
    for by in [by, [by[0], 0.0], [0.0, by[1]]] {
        let to = push([from[0] + by[0], from[1] + by[1]], around);
        if free(to, around) {
            return to;
        }
    }
    from
}

/// Out of the walls and round the corners.
fn push(mut at: [f32; 2], around: &Around) -> [f32; 2] {
    let r = walking::BODY;
    let hole = around.hole.then_some(&HOLE);
    for _ in 0..4 {
        for (at, half) in at.iter_mut().zip(ROOM) {
            *at = at.clamp(r - half, half - r);
        }
        for s in SOLID.iter().chain(hole) {
            let (far, way) = away(at, s);
            if far < r {
                at = [at[0] + way[0] * (r - far), at[1] + way[1] * (r - far)];
            }
        }
        if let Some(other) = around.other {
            let far = crate::far(at, other);
            if far < 2.0 * r && far > 1e-4 {
                let k = 2.0 * r / far;
                at = [
                    other[0] + (at[0] - other[0]) * k,
                    other[1] + (at[1] - other[1]) * k,
                ];
            }
        }
    }
    at
}

/// How far it is to a box, below zero inside of it, and the shortest way out.
pub fn away(at: [f32; 2], s: &[f32; 5]) -> (f32, [f32; 2]) {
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

/// How far it is to the nearest wall or piece of furniture.
pub fn to_walls(at: [f32; 2]) -> f32 {
    SOLID
        .iter()
        .map(|s| away(at, s).0)
        .fold((ROOM[0] - at[0].abs()).min(ROOM[1] - at[1].abs()), f32::min)
}
