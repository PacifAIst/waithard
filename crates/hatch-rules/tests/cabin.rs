//! Walks through the cabin many thousand times, bumps into the other one, and looks around everywhere.

// Ticks and choices by chance are small numbers. They fit into everything they are turned into here
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

mod common;

use common::{EAST, LONG, NOTHING, keys, place, playing, put, run, using};
use hatch_rules::body::{Act, Foot, TICK};
use hatch_rules::chance::Dice;
use hatch_rules::emotes::Emote;
use hatch_rules::numbers::{ROOM, SOLID, camera, hatch, spots, walking};
use hatch_rules::people::Person;
use hatch_rules::room::{self, Around};
use hatch_rules::view::view;
use hatch_rules::{AROUND, Game, Keys, far};

#[test]
fn nobody_leaves_the_room_and_nobody_stands_in_the_other() {
    let mut dice = Dice::new(1);
    let mut closest = f32::MAX;
    for _ in 0..4_000 {
        let mut game = playing(LONG, &[], &[]);
        put(&mut game, place(&mut dice), place(&mut dice));
        if far(game.bodies[0].at, game.bodies[1].at) < 0.6 {
            continue;
        }
        for _ in 0..8 {
            let both = [keys(&mut dice), keys(&mut dice)];
            for _ in 0..40 {
                game.tick(both);
                let [a, b] = [&game.bodies[0], &game.bodies[1]];
                for body in [a, b] {
                    assert!(
                        room::clear(body.at, walking::BODY - 0.002),
                        "in a wall at {:?}",
                        body.at
                    );
                }
                if a.free() && b.free() && a.place.is_none() && b.place.is_none() {
                    closest = closest.min(far(a.at, b.at));
                }
            }
        }
    }
    assert!(
        closest > 2.0 * walking::BODY - 0.2,
        "they came as close as {closest}"
    );
}

#[test]
fn running_into_the_other_one_stops_and_pushes_nobody() {
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-2.0, 0.0], [-0.5, 0.0]);
    let run_east = Keys {
        ahead: 1,
        run: true,
        turn: EAST,
        ..Keys::default()
    };
    run(&mut game, [run_east, Keys::default()], 120);
    let [a, b] = [game.bodies[0].at, game.bodies[1].at];
    assert_eq!(b, [-0.5, 0.0], "the one who stands there isn't pushed");
    assert!(
        (far(a, b) - 2.0 * walking::BODY).abs() < 0.01,
        "{a:?} {b:?}"
    );
    // Not quite in the middle, one slides past
    put(&mut game, [-2.0, 0.12], [-0.5, 0.0]);
    run(&mut game, [run_east, Keys::default()], 150);
    assert!(game.bodies[0].at[0] > 0.0, "{:?}", game.bodies[0].at);
}

#[test]
fn nobody_can_block_the_hatch() {
    let mut dice = Dice::new(5);
    for _ in 0..3_000 {
        let mut game = playing(LONG, &[], &[]);
        let (way, near) = (dice.part() * AROUND, dice.between([0.55, 1.0]));
        let me = [way.sin() * near, way.cos() * near];
        let rival = loop {
            let at = [dice.between([-1.2, 1.2]), dice.between([-1.2, 1.2])];
            if far(at, me) >= 2.0 * walking::BODY {
                break at;
            }
        };
        put(&mut game, me, rival);
        // The rival leans against whoever opens it, all the time
        let mut won = false;
        for i in 0..400 {
            let turn = hatch_rules::body::towards(game.bodies[1].at, game.bodies[0].at);
            let lean = Keys {
                ahead: 1,
                run: true,
                turn: (turn.rem_euclid(AROUND) / AROUND * 65535.0) as u16,
                ..Keys::default()
            };
            // One click after the other
            let click = if i % 2 == 0 { using() } else { Keys::default() };
            game.tick([click, lean]);
            won |= matches!(game.bodies[0].act, Act::Gone);
        }
        assert!(
            won,
            "from {me:?} with the rival at {rival:?}: {:?}",
            game.bodies
        );
    }
}

#[test]
fn whoever_stands_on_the_hatch_is_moved_when_it_opens() {
    for at in [[0.0, 0.0], [0.2, -0.3], [-0.3, 0.1], [0.0, 0.35]] {
        let mut game = playing(LONG, &[], &[]);
        put(&mut game, at, [3.0, 0.0]);
        while !game.hatch.open {
            game.tick(NOTHING);
        }
        run(&mut game, NOTHING, 60);
        let after = game.bodies[0].at;
        let hole = Around {
            hole: true,
            other: None,
        };
        assert!(room::free(after, &hole), "{at:?} ended at {after:?}");
        assert!(
            far(after, [0.0; 2]) <= hatch::REACH,
            "{at:?} ended at {after:?}, out of reach"
        );
    }
}

#[test]
fn the_camera_is_never_behind_a_wall() {
    let mut dice = Dice::new(2);
    for i in 0..20_000 {
        let person = if i % 2 == 0 {
            Person::TARIQ
        } else {
            Person::MANOLO
        };
        let (at, turn, tilt) = (
            place(&mut dice),
            dice.part() * AROUND,
            dice.between([-1.2, 1.2]),
        );
        let [x, y, z] = view(at, turn, tilt, person).at;
        let off = 0.1;
        assert!(
            x.abs() <= ROOM[0] - off && z.abs() <= ROOM[1] - off && y >= off && y <= ROOM[2] - off,
            "{at:?} {turn} {tilt}: {x} {y} {z}"
        );
        for s in &SOLID {
            let inside = x > s[0] - 0.02
                && x < s[1] + 0.02
                && z > s[2] - 0.02
                && z < s[3] + 0.02
                && y < s[4];
            assert!(
                !inside,
                "in the furniture: {at:?} {turn} {tilt}: {x} {y} {z}"
            );
        }
    }
}

#[test]
fn with_room_behind_the_camera_is_as_far_as_the_plan_says() {
    let seen = view([1.0, 0.0], AROUND / 4.0, 0.0, Person::MANOLO);
    assert!(
        (seen.back - camera::DISTANCE).abs() < 1e-3 && (seen.at[1] - camera::HEIGHT).abs() < 1e-3
    );
    // Looking along +x, the right shoulder is towards +z
    assert!(
        (seen.at[2] - camera::SHOULDER).abs() < 1e-3,
        "{:?}",
        seen.at
    );
}

#[test]
fn walking_and_running_have_their_speed_and_steps() {
    for (run, pace, pair) in [
        (false, walking::WALK, walking::WALK_PAIR),
        (true, walking::RUN, walking::RUN_PAIR),
    ] {
        let mut game = playing(LONG, &[], &[]);
        let size = game.bodies[0].person.size();
        let keys = Keys {
            ahead: 1,
            run,
            turn: EAST,
            ..Keys::default()
        };
        let mut feet = Vec::new();
        for _ in 0..90 {
            game.tick([keys, Keys::default()]);
            if let Some(foot) = game.bodies[0].landed {
                feet.push((game.tick, foot));
            }
        }
        assert!(
            (game.bodies[0].pace() - pace).abs() < 1e-2,
            "{}",
            game.bodies[0].pace()
        );
        assert!(
            feet.windows(2).all(|two| two[0].1 != two[1].1),
            "left and right take turns"
        );
        let lefts: Vec<_> = feet
            .iter()
            .filter(|f| f.1 == Foot::Left)
            .map(|f| f.0)
            .collect();
        let took = (lefts[1] - lefts[0]) as f32 * TICK;
        assert!(
            (took - pair * size).abs() < 0.03,
            "{took} instead of {}",
            pair * size
        );
    }
}

#[test]
fn right_is_right() {
    let mut game = playing(LONG, &[], &[]);
    // The one at the left end looks along +x. Their right hand is towards +z
    run(
        &mut game,
        [
            Keys {
                side: 1,
                turn: EAST,
                ..Keys::default()
            },
            Keys::default(),
        ],
        30,
    );
    assert!(game.bodies[0].at[1] > 0.5 && (game.bodies[0].at[0] - spots::START_A[0]).abs() < 0.01);
}

#[test]
fn both_can_reach_every_place_that_matters() {
    for at in [
        spots::START_A,
        spots::START_B,
        spots::HATCH_SPOT,
        spots::SHOTGUN_1,
        spots::SHOTGUN_2,
        spots::SHOTGUN_3,
        spots::SHOTGUN_4,
        spots::CREAK_1,
        spots::CREAK_4,
    ] {
        assert!(room::free(at, &Around::default()), "{at:?}");
    }
    let mut game = playing(LONG, &[], &[]);
    run(
        &mut game,
        [
            Keys {
                ahead: -1,
                turn: EAST,
                ..Keys::default()
            },
            Keys::default(),
        ],
        60,
    );
    assert!(
        game.bodies[0].at[0] < -4.7,
        "the locker can be reached: {:?}",
        game.bodies[0].at
    );
}

#[test]
fn the_same_keys_give_the_same_game() {
    let play = || {
        let (mut dice, mut game) = (
            Dice::new(3),
            playing(hatch_rules::rounds::Mode::Quick, &[], &[]),
        );
        for _ in 0..30_000 {
            game.tick([keys(&mut dice), keys(&mut dice)]);
        }
        game
    };
    let [a, b] = [play(), play()];
    assert_eq!(a, b);
    assert_eq!(a.fingerprint(), b.fingerprint());
}

/// Presses an emote once, and then nothing for a while.
fn say(game: &mut Game, emote: u8, turn: u16, ticks: u32) {
    for i in 0..ticks {
        let keys = Keys {
            emote: if i == 0 { emote } else { 0 },
            turn,
            ..Keys::default()
        };
        game.tick([keys, Keys::default()]);
    }
}

#[test]
fn emotes_end_by_themselves_or_by_walking_and_sleep_goes_on() {
    let mut game = playing(LONG, &[], &[]);
    say(&mut game, 1, EAST, 149);
    assert!(game.bodies[0].emote.is_some());
    say(&mut game, 0, EAST, 2);
    assert!(game.bodies[0].emote.is_none());
    say(&mut game, 5, EAST, 6000);
    assert_eq!(game.bodies[0].emote.map(|e| e.0), Some(Emote::Doze));
    game.tick([
        Keys {
            ahead: 1,
            ..Keys::default()
        },
        Keys::default(),
    ]);
    assert!(
        game.bodies[0].emote.is_none(),
        "walking ends it in the same tick"
    );
    assert!(game.stats[0].dozed > 99.0);
}

#[test]
fn the_lamp_goes_wild_after_pointing_four_times_at_a_locker() {
    // The one at the left end looks at the other locker, along +x
    let after = |times: u32, pause: u32, turn: u16| {
        let (mut game, mut wild) = (playing(LONG, &[], &[]), false);
        for _ in 0..times {
            say(&mut game, 1, turn, 1);
            wild |= game.eggs.wild > 0.0;
            say(&mut game, 0, turn, pause - 1);
        }
        wild
    };
    assert!(after(4, 60, EAST));
    assert!(!after(3, 60, EAST), "three times is not enough");
    assert!(!after(4, 60, 0), "the wall is no locker");
    assert!(after(4, 279, EAST), "3 x 4.65 seconds are just under 14");
    assert!(!after(4, 280, EAST), "14 seconds are too long");
}
