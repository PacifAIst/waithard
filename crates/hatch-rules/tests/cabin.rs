//! Walks through the cabin many thousand times, and looks around everywhere.

use hatch_rules::body::{Foot, TICK};
use hatch_rules::emotes::Emote;
use hatch_rules::numbers::{ROOM, SOLID, camera, spots, walking};
use hatch_rules::view::view;
use hatch_rules::{AROUND, Game, Keys, room};

/// Chance that is the same in every run.
struct Dice(u64);

impl Dice {
    fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0
    }
    #[allow(clippy::cast_precision_loss)]
    fn part(&mut self) -> f32 {
        (self.next() >> 40) as f32 / 16_777_216.0
    }
    #[allow(clippy::cast_possible_truncation)]
    fn keys(&mut self) -> Keys {
        let n = self.next();
        Keys {
            ahead: (n % 3) as i8 - 1,
            side: (n / 3 % 3) as i8 - 1,
            run: n & 256 != 0,
            turn: (n >> 32) as u16,
            emote: (n >> 20 & 7) as u8,
        }
    }
    fn place(&mut self) -> [f32; 2] {
        loop {
            let at = [
                (self.part() * 2.0 - 1.0) * ROOM[0],
                (self.part() * 2.0 - 1.0) * ROOM[1],
            ];
            if room::free(at) {
                return at;
            }
        }
    }
}

#[test]
fn nobody_leaves_the_room() {
    let mut dice = Dice(1);
    for _ in 0..10_000 {
        let mut game = Game::new([1.0, 1.0]);
        game.bodies[0].at = dice.place();
        for _ in 0..6 {
            let keys = [dice.keys(), dice.keys()];
            for _ in 0..40 {
                game.tick(keys);
                for body in &game.bodies {
                    assert!(room::free(body.at), "someone is in a wall at {:?}", body.at);
                }
            }
        }
    }
}

#[test]
fn the_camera_is_never_behind_a_wall() {
    let mut dice = Dice(2);
    for _ in 0..10_000 {
        let (at, turn, tilt) = (
            dice.place(),
            dice.part() * AROUND,
            (dice.part() - 0.5) * 2.4,
        );
        let [x, y, z] = view(at, turn, tilt).at;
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
    let seen = view([1.0, 0.0], AROUND / 4.0, 0.0);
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
        let mut game = Game::new([1.0, 1.0]);
        let keys = Keys {
            ahead: 1,
            run,
            turn: 16384,
            ..Keys::default()
        };
        let mut feet = Vec::new();
        for _ in 0..120 {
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
        #[allow(clippy::cast_precision_loss)]
        let took = (lefts[1] - lefts[0]) as f32 * TICK;
        assert!((took - pair).abs() < 0.03, "{took} instead of {pair}");
    }
}

#[test]
fn right_is_right() {
    let mut game = Game::new([1.0, 1.0]);
    // The one at the left end looks along +x. Their right hand is towards +z
    for _ in 0..30 {
        game.tick([
            Keys {
                side: 1,
                turn: 16384,
                ..Keys::default()
            },
            Keys::default(),
        ]);
    }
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
        assert!(room::free(at), "{at:?}");
    }
    let mut game = Game::new([1.0, 1.0]);
    for _ in 0..60 {
        game.tick([
            Keys {
                ahead: -1,
                turn: 16384,
                ..Keys::default()
            },
            Keys::default(),
        ]);
    }
    assert!(
        game.bodies[0].at[0] < -4.7,
        "the locker can be reached: {:?}",
        game.bodies[0].at
    );
}

#[test]
fn the_same_keys_give_the_same_game() {
    let play = || {
        let (mut dice, mut game) = (Dice(3), Game::new([0.9, 1.02]));
        for _ in 0..20_000 {
            game.tick([dice.keys(), dice.keys()]);
        }
        game
    };
    assert_eq!(play(), play());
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
    let mut game = Game::new([1.0, 1.0]);
    say(&mut game, 1, 16384, 149);
    assert!(game.bodies[0].emote.is_some());
    say(&mut game, 0, 16384, 2);
    assert!(game.bodies[0].emote.is_none());
    say(&mut game, 5, 16384, 6000);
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
}

#[test]
fn the_lamp_goes_wild_after_pointing_four_times_at_a_locker() {
    // The one at the left end looks at the other locker, along +x
    let after = |times: u32, pause: u32, turn: u16| {
        let (mut game, mut wild) = (Game::new([1.0, 1.0]), false);
        for _ in 0..times {
            say(&mut game, 1, turn, 1);
            wild |= game.eggs.wild > 0.0;
            say(&mut game, 0, turn, pause - 1);
        }
        wild
    };
    assert!(after(4, 60, 16384));
    assert!(!after(3, 60, 16384), "three times is not enough");
    assert!(!after(4, 60, 0), "the wall is no locker");
    assert!(after(4, 279, 16384), "3 x 4.65 seconds are just under 14");
    assert!(!after(4, 280, 16384), "14 seconds are too long");
}
