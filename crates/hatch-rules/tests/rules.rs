//! Section 5 of the plan, sentence by sentence.

// Ticks and choices by chance are small numbers. They fit into everything they are turned into here
#![allow(
    clippy::cast_possible_truncation,
    clippy::cast_precision_loss,
    clippy::cast_sign_loss
)]

mod common;

use common::{EAST, LONG, NOTHING, WEST, has, keys, playing, put, run, using};
use hatch_rules::body::Act;
use hatch_rules::chance::Dice;
use hatch_rules::events::What;
use hatch_rules::items::{Kind, Lying};
use hatch_rules::numbers::{hatch, locker, sweep, walking};
use hatch_rules::perks::{Perk, Picks, Watch};
use hatch_rules::rounds::{Ending, Mode, Phase};
use hatch_rules::sweep::Close;
use hatch_rules::{Game, Keys, far, ticks};

const E: Keys = Keys {
    using: true,
    grab: false,
    throw: false,
    stomp: false,
    ahead: 0,
    side: 0,
    run: false,
    emote: 0,
    turn: EAST,
    tilt: 0,
};
const GRAB_EAST: Keys = Keys {
    using: false,
    grab: true,
    ..E
};
const GRAB_WEST: Keys = Keys {
    turn: WEST,
    ..GRAB_EAST
};
const NO: Keys = Keys { using: false, ..E };

/// On two neighbouring sides of the hatch. From the opposite side, nobody reaches the other one.
fn at_the_hatch(a: &[Perk], b: &[Perk]) -> Game {
    let mut game = playing(LONG, a, b);
    put(&mut game, [-0.8, 0.0], [0.0, 0.8]);
    game
}

/// Presses once and holds, until something happens. Returns after how many ticks.
fn until(game: &mut Game, mut keys: [Keys; 2], what: What) -> u32 {
    for i in 1..400_000 {
        // Somebody is there, or the match would end after some minutes
        keys[1].tilt = i16::from(i % 1200 < 600);
        game.tick(keys);
        if game.events.iter().any(|e| e.what == what) {
            return i;
        }
    }
    panic!("{what:?} never happened");
}

#[test]
fn an_escape_takes_three_seconds_and_wins_the_round() {
    let mut game = at_the_hatch(&[], &[]);
    assert_eq!(until(&mut game, [E, NO], What::HatchUp), ticks(2.0) + 1);
    assert!(
        game.bodies[0].free() && game.hatch.open,
        "now it is open for both"
    );
    run(&mut game, [E, NO], 30);
    assert!(
        game.bodies[0].free(),
        "a click that goes on is no second one"
    );
    run(&mut game, [NO, NO], 1);
    assert_eq!(until(&mut game, [E, NO], What::Escapes), ticks(1.0) + 1);
    assert_eq!((game.points, game.wins), ([100, 0], [1, 0]));
    assert!(matches!(game.phase, Phase::Pause { won: Some(0), .. }));
    until(&mut game, NOTHING, What::RoundBegins);
    assert_eq!((game.round, game.points), (2, [0, 0]));
    assert!(
        (game.bodies[0].at[0] + game.bodies[1].at[0]).abs() < 1e-6,
        "same distance from the hatch"
    );
    assert!(!game.hatch.open && game.hatch.lid == 0.0);
}

#[test]
fn a_second_click_just_before_the_lid_is_up_counts() {
    // Too early, it does nothing
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [E, NO], 60);
    run(&mut game, [NO, NO], 1);
    run(&mut game, [E, NO], 1);
    let all = run(&mut game, [NO, NO], 80);
    assert!(has(&all, What::HatchUp) && !has(&all, What::Jumps));
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [E, NO], 60);
    run(&mut game, [NO, NO], 50);
    run(&mut game, [E, NO], 1);
    let all = run(&mut game, [NO, NO], 80);
    assert!(has(&all, What::HatchUp) && has(&all, What::Jumps));
}

#[test]
fn an_open_hatch_takes_one_second() {
    let mut game = at_the_hatch(&[], &[]);
    let waited = until(&mut game, NOTHING, What::HatchPops);
    assert!(
        (ticks(12.0) - 1..=ticks(30.0)).contains(&waited),
        "{waited}"
    );
    assert_eq!(until(&mut game, [E, NO], What::Escapes), ticks(1.0) + 1);
}

#[test]
fn an_open_hatch_falls_shut_again() {
    let mut game = playing(LONG, &[], &[]);
    for _ in 0..20 {
        until(&mut game, NOTHING, What::HatchPops);
        let stays = until(&mut game, NOTHING, What::HatchSlams);
        assert!((ticks(3.0)..=ticks(8.0) + 20).contains(&stays), "{stays}");
    }
}

const STOMP: Keys = Keys { stomp: true, ..NO };

#[test]
fn a_foot_shuts_the_open_hatch() {
    let mut game = at_the_hatch(&[], &[]);
    // On a shut one, it does nothing
    run(&mut game, [STOMP, NO], 5);
    assert!(game.bodies[0].free());
    until(&mut game, NOTHING, What::HatchPops);
    let all = run(&mut game, [STOMP, NO], ticks(hatch::STOMP_LANDS));
    assert!(has(&all, What::Stomps) && !game.hatch.open);
    assert!(!game.bodies[0].free() && game.points == [0, 0]);
    assert_eq!(game.stats[0].stomps, 1);
    let all = run(&mut game, [STOMP, NO], ticks(hatch::STOMP));
    assert!(has(&all, What::HatchSlams) && game.bodies[0].free());
    // And it waits as long as ever before it opens again
    let waited = until(&mut game, NOTHING, What::HatchPops);
    assert!(
        waited >= ticks(hatch::OPENS_AFTER[0]) - ticks(hatch::STOMP),
        "{waited}"
    );
}

#[test]
fn whoever_is_first_wins_foot_or_jump() {
    // Nobody jumps under a foot that is already coming down
    let mut game = at_the_hatch(&[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    run(&mut game, [STOMP, NO], 6);
    let all = run(&mut game, [STOMP, E], ticks(1.0) + 1);
    assert!(all.iter().any(|e| e.1 == What::Stomps && e.3 == 1));
    assert!(!has(&all, What::Jumps) && !has(&all, What::Escapes));
    // And no foot even begins while someone jumps
    let mut game = at_the_hatch(&[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    run(&mut game, [NO, E], 6);
    let all = run(&mut game, [STOMP, E], ticks(1.0) + 1);
    assert!(!has(&all, What::Stomps) && game.stats[0].stomps == 0);
    assert!(has(&all, What::Escapes), "only hands stop a jump");
    // From too far away, it does nothing
    let mut game = playing(LONG, &[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    run(&mut game, [STOMP, NO], 3);
    assert!(game.bodies[0].free() && game.hatch.open);
}

#[test]
fn a_grab_at_the_hatch_gives_half_a_point_and_shuts_it() {
    let mut game = at_the_hatch(&[], &[Perk::Pmde]);
    run(&mut game, [NO, Keys { turn: WEST, ..E }], 100);
    assert!(game.bodies[1].at_the_hatch());
    let all = run(&mut game, [GRAB_EAST, E], 1);
    assert!(has(&all, What::Catches));
    assert_eq!(game.points, [50, 0]);
    assert_eq!(game.perks[1].pmde, 1);
    assert!(game.hatch.user.is_none());
    run(&mut game, [NO, NO], ticks(1.0) - 2);
    assert!(
        !game.bodies[0].free() && !game.bodies[1].free(),
        "both stand still for a second"
    );
    run(&mut game, [NO, NO], 3);
    assert!(game.bodies[0].free() && game.bodies[1].free());
    let d = far(game.bodies[0].at, game.bodies[1].at);
    assert!((0.54..0.7).contains(&d), "{d}");
}

#[test]
fn grabs_come_before_escapes_and_before_letting_go() {
    // In the last tick of the jump
    let mut game = at_the_hatch(&[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    run(&mut game, [E, NO], ticks(1.0));
    assert!(!game.points.contains(&100), "not yet");
    let all = run(&mut game, [E, GRAB_WEST], 1);
    assert!(has(&all, What::Catches) && !has(&all, What::Escapes));
    // In the same tick in which one lets go
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [E, NO], 60);
    let all = run(&mut game, [STOMP, GRAB_WEST], 1);
    assert!(has(&all, What::Catches) && !has(&all, What::LetsGo));
}

#[test]
fn hands_reach_out_only_for_someone_at_the_hatch() {
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [GRAB_EAST, NO], 5);
    assert!(game.bodies[0].free() && game.stats[0].missed == 0);
    // Looking away, they stay empty, and that costs a moment
    run(&mut game, [NO, E], 20);
    run(&mut game, [GRAB_WEST, NO], 30);
    assert_eq!((game.points, game.stats[0].missed), ([0, 0], 1));
    assert!(!game.bodies[0].free());
    run(&mut game, [NO, NO], ticks(0.8) - 30);
    assert!(game.bodies[0].free());
}

#[test]
fn everybody_can_let_go_and_that_pays_when_the_rival_falls_for_it() {
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [E, NO], 60);
    // Only another key lets go
    run(&mut game, [NO, NO], 5);
    assert!(game.bodies[0].at_the_hatch());
    let all = run(&mut game, [STOMP, NO], 10);
    assert!(has(&all, What::LetsGo) && game.bodies[0].free() && !game.hatch.open);
    let all = run(&mut game, [NO, GRAB_WEST], 1);
    assert!(has(&all, What::FakePaid) && has(&all, What::Grabs));
    assert_eq!(game.points, [5, 0]);
    run(&mut game, [NO, NO], 60);
    // And again at once, as often as one likes
    for _ in 0..5 {
        run(&mut game, [E, NO], 5);
        assert!(game.bodies[0].at_the_hatch());
        let all = run(&mut game, [STOMP, NO], 1);
        assert!(has(&all, What::LetsGo) && game.bodies[0].free());
        run(&mut game, [NO, NO], 5);
    }
    // After half a second, nobody grabs any more
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [E, NO], 60);
    run(&mut game, [STOMP, NO], 1);
    run(&mut game, [NO, NO], ticks(0.5) + 1);
    let all = run(&mut game, [NO, GRAB_WEST], 1);
    assert!(game.points == [0, 0] && !has(&all, What::Grabs));
    // Nobody lets go in the middle of a jump
    let mut game = at_the_hatch(&[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    run(&mut game, [E, NO], 5);
    let all = run(&mut game, [STOMP, NO], ticks(1.0));
    assert!(has(&all, What::Escapes) && !has(&all, What::LetsGo));
}

/// Points at the rival, who stands in the east.
const POINT: Keys = Keys { emote: 1, ..NO };

#[test]
fn nineteen_eighty_three_hears_the_first_step() {
    let step = Keys { ahead: 1, ..NO };
    let mut game = playing(LONG, &[Perk::P1983], &[]);
    put(&mut game, [-3.0, 0.0], [3.0, 0.0]);
    assert!(has(&run(&mut game, [POINT, NO], 1), What::Watches));
    assert!(!has(&run(&mut game, NOTHING, 600), What::Alarm));
    let all = run(&mut game, [NO, step], 20);
    assert!(has(&all, What::Alarm));
    run(&mut game, NOTHING, 1);
    // It is used up until two lockers have been opened
    assert!(!has(&run(&mut game, [POINT, NO], 1), What::Watches));
    for left in [true, false] {
        put(&mut game, [-4.0, 0.0], [3.0, 0.0]);
        game.lockers.shines[0] = 100;
        run(&mut game, [NO, NO], 1);
        run(&mut game, [E, NO], ticks(locker::LASTS) + 1);
        run(&mut game, [NO, NO], 20);
        assert_eq!(game.perks[0].watch == Watch::Empty(1), left);
    }
    assert_eq!(game.perks[0].watch, Watch::Ready);
    // Pointing elsewhere does nothing, and without the perk nothing happens either
    let away = Keys { turn: 0, ..POINT };
    assert!(!has(&run(&mut game, [away, NO], 1), What::Watches));
    let mut game = playing(LONG, &[], &[]);
    assert!(!has(&run(&mut game, [POINT, step], 60), What::Watches));
}

#[test]
fn only_one_can_use_the_hatch() {
    let (mut first, mut second) = (0, 0);
    for seed in 0..200 {
        let mut game = playing(LONG, &[], &[]);
        game.dice = Dice::new(seed);
        put(&mut game, [-0.8, 0.0], [0.8, 0.0]);
        run(&mut game, [E, E], 1);
        let n = game.bodies.iter().filter(|b| b.at_the_hatch()).count();
        assert_eq!(n, 1);
        if game.bodies[0].at_the_hatch() {
            first += 1;
        } else {
            second += 1;
        }
    }
    assert!(first > 70 && second > 70, "{first} {second}");
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-0.8, 0.0], [0.7, 0.0]);
    run(&mut game, [E, E], 1);
    assert!(game.bodies[1].at_the_hatch(), "the nearer one gets it");
}

#[test]
fn nowe_and_rm_make_faster() {
    let mut game = at_the_hatch(&[Perk::Nowe], &[Perk::Rm]);
    game.round = 3;
    assert_eq!(until(&mut game, [E, NO], What::HatchUp), ticks(2.0) + 1);
    run(&mut game, [NO, NO], 1);
    assert_eq!(until(&mut game, [E, NO], What::Escapes), ticks(0.5) + 1);
    let mut game = at_the_hatch(&[Perk::Nowe], &[Perk::Rm]);
    game.perks[1].rm = 4;
    let took = until(&mut game, [NO, E], What::HatchUp);
    assert_eq!(took, (120.0_f32 / 1.32).ceil() as u32 + 1);
    run(&mut game, [NO, NO], 1);
    let took = until(&mut game, [NO, E], What::Escapes);
    assert_eq!(took, (60.0_f32 / 1.32).ceil() as u32 + 1);
}

#[test]
fn balls_hit_where_one_looks() {
    for (kind, far_away) in [
        (Kind::Snowball, 1.0),
        (Kind::Basketball, 4.0),
        (Kind::Snowball, 8.0),
    ] {
        let mut game = playing(LONG, &[], &[]);
        put(&mut game, [-4.2, 0.0], [-4.2 + far_away, 0.0]);
        game.bodies[0].slot = Some(kind);
        // The camera is over the right shoulder, so one looks a little to the left at someone who is near
        let aim = (0.45_f32 / (far_away + 2.2)).atan();
        let turn = (f32::from(EAST) + aim / std::f32::consts::TAU * 65536.0) as u16;
        let keys = Keys {
            throw: true,
            turn,
            tilt: -800,
            ..Keys::default()
        };
        let all = run(&mut game, [keys, NO], 90);
        assert!(has(&all, What::Hit), "{kind:?} over {far_away} m: {all:?}");
        assert_eq!(game.bodies[0].slot, None);
        match kind {
            Kind::Snowball => assert!(game.bodies[1].blur > 0),
            _ => assert!((game.bodies[1].slow[0].by - 0.25).abs() < 1e-6),
        }
    }
    let mut game = playing(LONG, &[], &[]);
    game.bodies[0].slot = Some(Kind::Snowball);
    let all = run(
        &mut game,
        [
            Keys {
                throw: true,
                turn: 0,
                ..Keys::default()
            },
            NO,
        ],
        90,
    );
    assert!(has(&all, What::HitsWall) && !has(&all, What::Hit));
}

#[test]
fn a_basketball_slows() {
    {
        let by = 0.25;
        let mut game = playing(LONG, &[], &[]);
        put(&mut game, [-2.0, 0.0], [0.0, 0.0]);
        game.bodies[0].slot = Some(Kind::Basketball);
        let turn = EAST + 1100;
        run(
            &mut game,
            [
                Keys {
                    throw: true,
                    turn,
                    tilt: -800,
                    ..Keys::default()
                },
                NO,
            ],
            60,
        );
        assert!((game.bodies[1].slow[0].by - by).abs() < 1e-6);
        put(&mut game, [-4.0, 1.0], [0.0, 0.0]);
        run(
            &mut game,
            [
                NO,
                Keys {
                    ahead: 1,
                    turn: EAST,
                    ..Keys::default()
                },
            ],
            40,
        );
        assert!((game.bodies[1].pace() - walking::WALK * (1.0 - by)).abs() < 0.02);
    }
}

#[test]
fn a_sweep_needs_room() {
    let lay = |at: [f32; 2], rival: [f32; 2], turn: u16, more: &[[f32; 2]]| {
        let mut game = playing(LONG, &[], &[]);
        for other in more {
            game.floor.sweeps.push(hatch_rules::sweep::Laid {
                owner: 1,
                at: *other,
                age: 0,
            });
        }
        put(&mut game, at, rival);
        game.bodies[0].slot = Some(Kind::Sweep);
        let all = run(
            &mut game,
            [
                Keys {
                    throw: true,
                    turn,
                    ..Keys::default()
                },
                NO,
            ],
            1,
        );
        let refused = all.iter().find(|e| e.1 == What::SweepRefused).map(|e| e.3);
        assert_eq!(
            refused.is_some(),
            game.bodies[0].slot.is_some(),
            "a refused sweep stays in the hand"
        );
        assert_eq!(refused.is_none(), has(&all, What::SweepLaid));
        refused
    };
    let far_off = [4.0, 1.5];
    assert_eq!(lay([-3.0, 0.0], far_off, EAST, &[]), None);
    assert_eq!(
        lay([-4.4, 0.0], far_off, WEST, &[]),
        Some(Close::Wall as i32)
    );
    assert_eq!(
        lay([-1.5, 0.0], far_off, EAST, &[]),
        Some(Close::Hatch as i32)
    );
    assert_eq!(
        lay([-3.0, 0.0], [-1.6, 0.0], EAST, &[]),
        Some(Close::Rival as i32)
    );
    assert_eq!(
        lay([-3.0, 0.0], far_off, EAST, &[[-2.4, 1.2]]),
        Some(Close::Sweep as i32)
    );
    assert_eq!(lay([-3.0, 0.0], far_off, EAST, &[[-2.4, 1.7]]), None);
}

#[test]
fn no_sweep_can_catch_someone_who_uses_the_hatch() {
    for side in hatch_rules::hatch::SIDES {
        let near = sweep::AWAY_FROM_HATCH - far(side, [0.0; 2]);
        assert!(near > sweep::TRIGGER, "{near}");
    }
}

#[test]
fn a_sweep_stuns_everyone_after_a_second() {
    let mut game = playing(LONG, &[], &[Perk::SmartMasochist]);
    put(&mut game, [-3.0, 0.0], [3.0, 0.0]);
    game.bodies[0].slot = Some(Kind::Sweep);
    run(
        &mut game,
        [
            Keys {
                throw: true,
                turn: EAST,
                ..Keys::default()
            },
            NO,
        ],
        1,
    );
    assert_eq!(game.floor.sweeps.len(), 1);
    // The one who laid it stands too far away. Then they walk into it themselves
    let east = Keys {
        ahead: 1,
        turn: EAST,
        ..Keys::default()
    };
    run(&mut game, [NO, NO], 90);
    let all = run(&mut game, [east, NO], 30);
    assert!(has(&all, What::SweepGoes));
    assert!(matches!(game.bodies[0].act, Act::Stun { .. }) && game.floor.sweeps.is_empty());
    let before = game.bodies[0].at;
    run(&mut game, [east, NO], 30);
    assert_eq!(game.bodies[0].at, before, "nobody moves in a stun");
    run(&mut game, [east, NO], 60);
    assert!(game.bodies[0].at[0] > before[0] + 0.3);
    assert_eq!(
        game.perks[1].hits, 0,
        "the own sweep is no hit for the rival"
    );
}

#[test]
fn a_stun_interrupts_at_the_hatch() {
    {
        let mut game = at_the_hatch(&[Perk::Pmde], &[]);
        run(&mut game, [E, NO], 60);
        // Shot from behind the hatch
        put(&mut game, [-0.76, 0.0], [2.6, 0.0]);
        game.bodies[1].slot = Some(Kind::Shotgun);
        let mut fired = false;
        for seed in 0..50 {
            game.dice = Dice::new(seed);
            let mut test = game.clone();
            let turn = (f32::from(WEST) + 950.0) as u16;
            let all = run(
                &mut test,
                [
                    E,
                    Keys {
                        throw: true,
                        turn,
                        tilt: -700,
                        ..Keys::default()
                    },
                ],
                12,
            );
            if has(&all, What::ShotgunBursts) {
                continue;
            }
            fired = true;
            assert!(has(&all, What::Hit), "{all:?}");
            assert!(!test.bodies[0].at_the_hatch());
            assert_eq!(test.perks[0].pmde, 1);
            assert!((test.bodies[0].slow[1].by - 0.2).abs() < 1e-6);
        }
        assert!(fired);
    }
}

/// The first player opens the left locker once, whatever is inside.
fn opens_a_locker(game: &mut Game) -> Vec<(u32, What, usize, i32)> {
    put(game, [-4.0, 0.0], [2.0, 0.0]);
    game.lockers.shines[0] = 300;
    let all = run(game, [E, NO], ticks(1.0));
    run(game, NOTHING, 5);
    assert!(has(&all, What::LockerOpens));
    all
}

#[test]
fn wait_healing_takes_back_what_grabs_brought_and_nothing_else() {
    let mut game = playing(LONG, &[Perk::Wh], &[]);
    // Nothing to heal yet
    assert!(!has(&opens_a_locker(&mut game), What::Heals));
    // The rival has a hatch point and a grab
    game.score(1, 10, true);
    put(&mut game, [-0.8, 0.0], [0.0, 0.8]);
    run(&mut game, [E, NO], 30);
    let turn = 32768 + 8192;
    let all = run(&mut game, [E, Keys { turn, ..GRAB_EAST }], 20);
    assert!(has(&all, What::Catches), "{all:?}");
    assert_eq!(game.points[1], 60);
    run(&mut game, NOTHING, ticks(1.5));
    for left in [55, 50, 45] {
        assert!(has(&opens_a_locker(&mut game), What::Heals));
        // Now and then there is a hatch point in the locker, for the one who opens it
        assert_eq!((game.points[1], game.stats[1].points), (left, left));
    }
    for _ in 0..12 {
        opens_a_locker(&mut game);
    }
    assert_eq!(game.points[1], 10, "the hatch point stays");
    assert_eq!(game.perks[0].healed, 50);
    // Without the perk, a locker is only a locker
    let mut game = playing(LONG, &[], &[]);
    game.score(1, 50, true);
    game.caught[1] = 50;
    opens_a_locker(&mut game);
    assert_eq!(game.points[1], 50);
}

const POINTS_AT: Keys = Keys {
    emote: 1,
    turn: 0,
    ..NO
};

/// The first player lights the fire at the stove.
fn at_the_stove(game: &mut Game) -> Vec<(u32, What, usize, i32)> {
    put(game, [3.4, 1.5], [-2.0, 0.0]);
    run(game, [POINTS_AT, NO], 1);
    run(game, NOTHING, ticks(3.0))
}

#[test]
fn play_with_fire_pays_for_the_next_stomp() {
    let pays = |game: &mut Game| {
        put(game, [-0.8, 0.0], [2.0, 0.0]);
        has(&stomps(game), What::FirePays)
    };
    let mut game = playing(LONG, &[Perk::Pwf], &[]);
    assert!(!pays(&mut game), "no fire yet");
    assert!(has(&at_the_stove(&mut game), What::FireLit));
    assert!(
        !has(&at_the_stove(&mut game), What::FireLit),
        "it burns already"
    );
    assert!(pays(&mut game), "a hatch that opened by itself");
    assert_eq!(game.points[0], 10);
    run(&mut game, NOTHING, ticks(61.0));
    assert!(!pays(&mut game), "once for each time");
    // Not for the own hatch, and the fire goes on burning. But for the one of the rival
    at_the_stove(&mut game);
    run(&mut game, NOTHING, ticks(61.0));
    for (opener, points) in [(0, 10), (1, 20)] {
        put(&mut game, [-0.8, 0.0], [2.0, 0.0]);
        game.hatch.open = true;
        game.hatch.left = 600;
        game.hatch.opener = Some(opener);
        run(&mut game, [STOMP, NO], ticks(1.0));
        assert_eq!(game.points[0], points);
        assert_eq!(game.perks[0].fire, opener == 0);
        run(&mut game, NOTHING, ticks(1.0));
    }
}

#[test]
fn only_a_complete_emote_in_front_of_the_stove_lights_the_fire() {
    let tries = |perks: &[Perk], at: [f32; 2], emote: u8, then: Keys| {
        let mut game = playing(LONG, perks, &[]);
        put(&mut game, at, [-2.0, 0.0]);
        run(&mut game, [Keys { emote, ..POINTS_AT }, NO], 1);
        run(&mut game, NOTHING, 20);
        run(&mut game, [then, NO], 10);
        run(&mut game, NOTHING, ticks(4.0));
        game.perks[0].fire
    };
    let front = [3.4, 1.5];
    for emote in 1..=4 {
        assert!(tries(&[Perk::Pwf], front, emote, NO), "{emote}");
    }
    assert!(!tries(&[Perk::Pwf], front, 5, NO), "dozing never ends");
    assert!(
        !tries(&[Perk::Pwf], front, 1, Keys { side: 1, ..NO }),
        "walked off"
    );
    assert!(!tries(&[Perk::Pwf], [0.0, 1.5], 1, NO), "too far away");
    assert!(!tries(&[Perk::Rm], front, 1, NO), "without the perk");
}

#[test]
fn nobody_drags_a_warning_into_the_next_round_or_match() {
    let mut game = at_the_hatch(&[], &[]);
    for left in [3, 2, 1] {
        assert_eq!(game.conduct[0].stomps_left(game.tick), left);
        stomps(&mut game);
    }
    assert!(game.conduct[0].warned > 0);
    // The warning says three more, then two, then one
    for left in [3, 2, 1] {
        assert_eq!(game.conduct[0].stomps_left(game.tick), left);
        stomps(&mut game);
    }
    assert!(game.bodies[0].limp > 0 && game.conduct[0].strikes == 1);
    game.conduct[1].warned = 100;
    game.score(1, 100, true);
    until(&mut game, NOTHING, What::RoundBegins);
    assert_eq!(game.round, 2);
    assert_eq!(game.bodies.each_ref().map(|b| b.limp), [0; 2]);
    assert_eq!(game.conduct, <[hatch_rules::troll::Conduct; 2]>::default());
    // A new match starts from nothing anyway
    let new = Game::new(game.setup);
    assert_eq!(new.conduct, <[hatch_rules::troll::Conduct; 2]>::default());
    assert_eq!((new.bodies[0].limp, new.away), (0, 0));
}

#[test]
fn the_shotgun_bursts_in_fourteen_percent() {
    let mut bursts = 0;
    let mut game = playing(LONG, &[], &[]);
    game.bodies[0].slot = Some(Kind::Shotgun);
    for seed in 0..20_000 {
        game.dice = Dice::new(seed);
        let mut test = game.clone();
        test.tick([
            Keys {
                throw: true,
                ..Keys::default()
            },
            NO,
        ]);
        bursts += u32::from(test.events.iter().any(|e| e.what == What::ShotgunBursts));
        if test.bodies[0].red > 0 {
            assert!(matches!(
                test.bodies[0].act,
                Act::Stun {
                    of: 120,
                    burnt: true,
                    ..
                }
            ));
            assert!((test.bodies[0].slow[0].by - 0.25).abs() < 1e-6);
        }
    }
    assert!((2600..3000).contains(&bursts), "{bursts} of 20000");
}

#[test]
fn the_shotgun_comes_after_an_hour_without_a_point() {
    let mut game = playing(LONG, &[], &[]);
    let hour = until(&mut game, NOTHING, What::ShotgunThere);
    assert_eq!(hour, ticks(3600.0));
    let mut game = playing(LONG, &[], &[]);
    run(&mut game, [E, NO], 1);
    game.points = [0, 0];
    put(&mut game, [-0.8, 0.0], [0.0, 0.8]);
    run(&mut game, [NO, NO], 2);
    run(&mut game, [E, NO], 30);
    run(&mut game, [E, GRAB_WEST], 1);
    assert_eq!(game.points, [0, 50]);
    let all = run(&mut game, NOTHING, ticks(4000.0));
    assert!(!has(&all, What::ShotgunThere), "somebody has scored");
}

#[test]
fn items_are_rare_and_far_from_both() {
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-1.0, 0.0], [1.0, 0.0]);
    let all = run(&mut game, NOTHING, ticks(3600.0 * 10.0));
    let came: Vec<_> = all
        .iter()
        .filter(|e| matches!(e.1, What::ItemThere | What::ItemEmpty) && e.3 != 5)
        .collect();
    // Only three lie there at a time, and nobody picks them up
    assert_eq!(
        game.floor
            .lying
            .iter()
            .filter(|i| i.kind != Kind::Shotgun)
            .count(),
        3
    );
    assert!(came.len() >= 3);
    for item in &game.floor.lying {
        for body in &game.bodies {
            assert!(far(item.at, body.at) >= 2.9, "{item:?}");
        }
    }
    // How often, and what
    let mut game = playing(LONG, &[], &[]);
    let mut seen = [0_u32; 5];
    let mut times = 0;
    for _ in 0..ticks(3600.0) * 400 {
        game.items_come_now();
        for e in &game.events {
            match e.what {
                What::ItemThere => seen[e.n as usize] += 1,
                What::ItemEmpty => seen[0] += 1,
                _ => continue,
            }
            times += 1;
        }
        game.events.clear();
        game.floor.lying.clear();
    }
    let every = 400.0 * 3600.0 / f64::from(times);
    assert!((430.0..470.0).contains(&every), "one every {every} seconds");
    let part = |i: usize| f64::from(seen[i]) / f64::from(times);
    assert!(
        (0.57..0.63).contains(&part(1)) && (0.17..0.23).contains(&part(2)),
        "{seen:?}"
    );
    assert!(
        (0.11..0.17).contains(&part(3)) && part(4) < 0.02 && (0.035..0.065).contains(&part(0)),
        "{seen:?}"
    );
}

#[test]
fn a_new_item_takes_the_place_of_the_old_one() {
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-2.0, 0.0], [3.0, 0.0]);
    game.bodies[0].slot = Some(Kind::Sweep);
    game.floor.lying.push(Lying {
        kind: Kind::Snowball,
        at: [-1.6, 0.0],
        age: 0,
        left: None,
        from: None,
    });
    game.floor.lying.push(Lying {
        kind: Kind::HatchPoint,
        at: [3.0, 0.4],
        age: 0,
        left: Some(60),
        from: None,
    });
    run(&mut game, NOTHING, 1);
    assert_eq!(game.bodies[0].slot, Some(Kind::Snowball));
    assert_eq!(
        (game.points, game.bodies[1].slot),
        ([0, 10], None),
        "hatch points count at once"
    );
    assert_eq!(game.floor.lying.len(), 0);
}

#[test]
fn a_locker_opens_only_while_it_shines() {
    let mut game = playing(LONG, &[Perk::Rm], &[]);
    put(&mut game, [-4.2, 0.0], [3.0, 0.0]);
    run(&mut game, [E, NO], 5);
    assert!(game.bodies[0].free());
    run(&mut game, [NO, NO], 1);
    let (mut empty, mut found) = (0, 0);
    for seed in 0..400 {
        let mut test = game.clone();
        test.dice = Dice::new(seed);
        test.lockers.shines[0] = 100;
        let all = run(&mut test, [E, NO], ticks(locker::OPENING) + 1);
        assert!(has(&all, What::LockerOpens) && !test.bodies[0].free());
        assert!(test.lockers.door[0] > 0.9, "wide open, and one has it");
        if has(&all, What::LockerEmpty) {
            empty += 1;
            assert_eq!(test.perks[0].rm, 1);
        } else {
            found += 1;
            assert!(test.bodies[0].slot.is_some() || test.points[0] == 10);
        }
        // It shuts in the same go
        let all = run(&mut test, [NO, NO], ticks(locker::LASTS - locker::OPENING));
        assert!(has(&all, What::LockerShuts) && test.lockers.door[0] == 0.0);
        assert!(test.bodies[0].free() && test.lockers.shines[0] == 0);
    }
    assert!((210..270).contains(&empty), "{empty} empty, {found} not");
}

#[test]
fn lockers_shine_every_few_minutes_and_never_both() {
    let mut game = playing(LONG, &[], &[]);
    let (mut times, mut which) = (0, [0; 2]);
    for i in 0..ticks(3600.0 * 20.0) {
        let mut keys = NOTHING;
        keys[1].tilt = i16::from(i % 1200 < 600);
        game.archons.starve(0);
        game.tick(keys);
        assert!(!(game.lockers.shines[0] > 0 && game.lockers.shines[1] > 0));
        for e in game.events.iter().filter(|e| e.what == What::LockerShines) {
            times += 1;
            which[e.n as usize] += 1;
        }
    }
    let every = 72000.0 / f64::from(times);
    assert!((270.0..345.0).contains(&every), "one every {every} seconds");
    assert!(which[0] > times / 3 && which[1] > times / 3, "{which:?}");
}

#[test]
fn the_wind_blows_only_for_two_who_stand_still() {
    let mut game = playing(Mode::Competition { sudden_death: true }, &[], &[]);
    put(&mut game, [-0.8, 0.2], [2.0, 1.0]);
    let before = [game.bodies[0].at, game.bodies[1].at];
    let waited = until(&mut game, NOTHING, What::Wind);
    assert!((ticks(60.0)..=ticks(300.0)).contains(&waited), "{waited}");
    // The hatch may be open in their way, so only the second one is measured
    run(&mut game, NOTHING, 70);
    let moved = far(game.bodies[1].at, before[1]);
    assert!((0.35..0.85).contains(&moved), "{moved}");
    // One who walks a step now and then keeps it away from both
    let mut game = playing(Mode::Competition { sudden_death: true }, &[], &[]);
    for i in 0..60 {
        let step = Keys {
            side: if i % 2 == 0 { 1 } else { -1 },
            turn: EAST,
            ..Keys::default()
        };
        let mut all = run(&mut game, [step, NO], 10);
        all.extend(run(&mut game, NOTHING, ticks(50.0)));
        assert!(!has(&all, What::Wind));
    }
    let mut game = playing(LONG, &[], &[]);
    assert!(
        !has(&run(&mut game, NOTHING, ticks(2000.0)), What::Wind),
        "only with sudden death"
    );
}

#[test]
fn pesst_pays_once_after_half_an_hour_without_a_step() {
    let mut game = playing(LONG, &[Perk::Pesst], &[]);
    run(
        &mut game,
        [
            Keys {
                side: 1,
                ..Keys::default()
            },
            NO,
        ],
        1,
    );
    let waited = until(&mut game, NOTHING, What::PesstPays);
    assert_eq!(waited, ticks(1800.0));
    assert_eq!(game.points, [50, 0]);
    assert_eq!(
        (game.points_for(0), game.points_for(1)),
        ([50, 0], [0, 0]),
        "the rival isn't told"
    );
    assert!(!has(
        &run(&mut game, NOTHING, ticks(1900.0)),
        What::PesstPays
    ));
    let mut game = playing(Mode::Quick, &[Perk::Pesst], &[]);
    assert_eq!(
        until(&mut game, NOTHING, What::PesstPays),
        ticks(180.0),
        "ten times sooner in Quick match"
    );
}

#[test]
fn smart_masochist_is_silent_and_wants_more() {
    let mut game = at_the_hatch(&[Perk::SmartMasochist], &[]);
    run(&mut game, [E, NO], 1);
    let e = game
        .events
        .iter()
        .find(|e| e.what == What::HatchOpens)
        .copied();
    assert_eq!(e.map(|e| e.heard), Some([true, false]));
    run(&mut game, [E, GRAB_WEST], 1);
    assert_eq!(game.perks[0].hits, 1);
    let mut wanted = false;
    for _ in 0..80 {
        game.tick([NO, NO]);
        wanted |= matches!(
            game.bodies[0].emote,
            Some((hatch_rules::emotes::Emote::More, _))
        );
    }
    assert!(wanted);
    until(&mut game, NOTHING, What::HatchPops);
    let e = game
        .events
        .iter()
        .find(|e| e.what == What::HatchPops)
        .copied();
    assert_eq!(e.map(|e| e.heard), Some([true, false]));
}

#[test]
fn practice_has_one_round_and_plays_a_tie_again() {
    let mode = Mode::Practice { minutes: 1.0 };
    let mut game = playing(mode, &[], &[]);
    until(&mut game, NOTHING, What::RoundOver);
    assert_eq!((game.wins, game.round), ([0, 0], 1));
    until(&mut game, NOTHING, What::RoundBegins);
    assert_eq!(game.round, 1);
    put(&mut game, [-0.8, 0.0], [0.8, 0.0]);
    until(&mut game, [E, NO], What::HatchUp);
    run(&mut game, NOTHING, 1);
    until(&mut game, [E, NO], What::Escapes);
    until(&mut game, NOTHING, What::MatchOver);
    assert_eq!(game.winner(), Some(0));
}

#[test]
fn quick_match_ends_after_the_clock_or_with_the_next_point() {
    let mut game = playing(Mode::Quick, &[], &[]);
    put(&mut game, [-0.8, 0.0], [0.0, 0.8]);
    run(&mut game, [E, NO], 60);
    run(&mut game, [E, GRAB_WEST], 1);
    assert_eq!(game.points, [0, 50]);
    let left = until(&mut game, NOTHING, What::RoundOver);
    assert!(left <= ticks(240.0), "{left}");
    assert_eq!(game.wins, [0, 1]);
    until(&mut game, NOTHING, What::RoundBegins);
    let all = run(&mut game, NOTHING, ticks(300.0));
    assert!(
        !has(&all, What::RoundOver) && game.clock == Some(0),
        "a tie goes on"
    );
}

#[test]
fn a_match_is_best_of_three() {
    let mut game = playing(LONG, &[], &[]);
    for (winner, wins) in [(0, [1, 0]), (1, [1, 1]), (1, [1, 2])] {
        put(&mut game, [-0.8, 0.0], [0.8, 0.0]);
        let keys = if winner == 0 { [E, NO] } else { [NO, E] };
        until(&mut game, keys, What::HatchUp);
        run(&mut game, NOTHING, 1);
        until(&mut game, keys, What::Escapes);
        assert_eq!(game.wins, wins);
        if winner == 1 && wins[1] == 2 {
            until(&mut game, NOTHING, What::MatchOver);
        } else {
            until(&mut game, NOTHING, What::RoundBegins);
        }
    }
    assert_eq!((game.winner(), game.round), (Some(1), 3));
}

#[test]
fn whoever_leaves_loses() {
    let mut game = playing(LONG, &[], &[]);
    game.wins = [1, 0];
    game.leaves(0);
    assert_eq!(game.winner(), Some(1));
}

#[test]
fn four_points_buy_one_big_or_two_small_perks() {
    let all: Vec<Picks> = Picks::all().collect();
    // Nothing, eight alone, and two of the five small ones
    assert_eq!(all.len(), 1 + 8 + 10);
    assert!(!Picks::of(&[Perk::Nowe, Perk::P1983]).allowed());
}

#[test]
fn whatever_they_press_nothing_breaks() {
    let mut dice = Dice::new(11);
    let picks: Vec<Picks> = Picks::all().collect();
    let mut over = 0;
    for i in 0..60 {
        let mode = [
            Mode::Quick,
            Mode::Practice { minutes: 2.0 },
            Mode::Competition { sudden_death: true },
        ][i % 3];
        let setup = hatch_rules::rounds::Setup {
            mode,
            seed: i as u64,
            people: [0, 1].map(|_| hatch_rules::people::Person(dice.below(8) as u8)),
            picks: [0, 1].map(|_| picks[dice.below(picks.len())]),
        };
        let mut game = Game::new(setup);
        let mut both = NOTHING;
        for t in 0..20_000 {
            for keys_ in &mut both {
                if dice.below(20) == 0 {
                    *keys_ = keys(&mut dice);
                }
            }
            game.tick(both);
            assert!(game.points.iter().all(|p| *p < 260));
            assert!(game.wins.iter().all(|w| *w <= 2));
            for b in &game.bodies {
                assert!(b.at[0].is_finite() && b.at[1].is_finite() && b.face.abs() < 3.2);
                assert!(!(b.at_the_hatch() && game.hatch.user.is_none()), "tick {t}");
            }
            let users = game.bodies.iter().filter(|b| b.at_the_hatch()).count();
            assert!(users <= 1);
            assert_eq!(
                users == 1,
                game.hatch.user.is_some(),
                "tick {t} {:?}",
                game.phase
            );
            if game.winner().is_some() {
                over += 1;
                break;
            }
        }
    }
    assert!(over > 20, "only {over} of 60 matches came to an end");
}

#[test]
fn holding_everything_down_does_nothing_twice() {
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [using(), Keys::default()], 1);
    let all = run(
        &mut game,
        [
            using(),
            Keys {
                grab: true,
                turn: WEST,
                ..Keys::default()
            },
        ],
        300,
    );
    assert_eq!(all.iter().filter(|e| e.1 == What::Grabs).count(), 1);
}

/// Waits until the hatch is open, and stamps it shut. Says what happened from then on.
fn stomps(game: &mut Game) -> Vec<(u32, What, usize, i32)> {
    game.hatch.open = true;
    game.hatch.left = 600;
    run(game, NOTHING, 1);
    let all = run(game, [STOMP, NO], ticks(1.0));
    run(game, NOTHING, ticks(1.0));
    all
}

#[test]
fn whoever_only_stomps_is_warned_and_then_limps() {
    let mut game = at_the_hatch(&[], &[]);
    let count = |game: &mut Game| (0..3).map(|_| stomps(game)).collect::<Vec<_>>();
    let all = count(&mut game);
    assert!(!has(&all[1], What::TooManyStomps) && has(&all[2], What::TooManyStomps));
    // Behaves for a minute, and it is forgotten
    put(&mut game, [-2.0, 0.0], [2.0, 0.0]);
    run(&mut game, NOTHING, ticks(61.0));
    assert_eq!(game.conduct[0].warned, 0);
    put(&mut game, [-0.8, 0.0], [2.0, 0.0]);
    let all = count(&mut game);
    assert!(has(&all[2], What::TooManyStomps));
    let all = count(&mut game);
    assert!(has(&all[2], What::Limps));
    assert!(game.bodies[0].limp > ticks(230.0));
    // No stomp for four minutes, and slower on foot
    assert!(!has(&stomps(&mut game), What::Stomps));
    put(&mut game, [-4.0, 1.5], [4.0, 0.0]);
    let walks = Keys { ahead: 1, ..NO };
    run(&mut game, [walks, NO], 60);
    let limps = game.bodies[0].pace();
    assert!((1.65..1.75).contains(&limps), "{limps}");
    run(&mut game, NOTHING, ticks(240.0));
    assert_eq!(game.bodies[0].limp, 0);
    put(&mut game, [-0.8, 0.0], [2.0, 0.0]);
    assert!(has(&stomps(&mut game), What::Stomps));
}

#[test]
fn the_camping_police_pushes_after_a_minute() {
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-0.9, 0.0], [3.0, 0.0]);
    let warned = until(&mut game, NOTHING, What::CampingPolice);
    assert_eq!(warned, ticks(50.0));
    let pushed = until(&mut game, NOTHING, What::Pushed);
    assert_eq!(pushed, ticks(10.0));
    run(&mut game, NOTHING, ticks(1.1));
    let far_away = far(game.bodies[0].at, [0.0; 2]);
    assert!((2.3..4.2).contains(&far_away), "{far_away}");
    assert_eq!(game.bodies[1].at, [3.0, 0.0], "only whoever camps");
    // Ten steps away for some seconds, and it starts nearly from the beginning
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-0.9, 0.0], [3.0, 0.0]);
    run(&mut game, NOTHING, ticks(49.0));
    put(&mut game, [-1.5, 0.0], [3.0, 0.0]);
    run(&mut game, NOTHING, ticks(13.0));
    put(&mut game, [-0.9, 0.0], [3.0, 0.0]);
    assert_eq!(until(&mut game, NOTHING, What::CampingPolice), ticks(50.0));
}

#[test]
fn whoever_goes_on_like_that_meets_an_archon() {
    let mut game = playing(LONG, &[], &[]);
    let mut all = Vec::new();
    for _ in 0..3 {
        put(&mut game, [-0.9, 0.0], [4.0, 0.0]);
        until(&mut game, NOTHING, What::Pushed);
        all = game
            .events
            .iter()
            .map(|e| (0, e.what, e.who, e.n))
            .collect();
        run(&mut game, NOTHING, 70);
    }
    assert!(all.iter().any(|e| e.1 == What::ArchonComes && e.2 == 0));
    // Three of them, and from different corners
    assert_eq!(game.archons.here.len(), 3);
    // They take only that one, and the other one has won
    let mut other = game.clone();
    until(&mut game, NOTHING, What::ArchonTakes);
    until(&mut game, NOTHING, What::MatchOver);
    assert_eq!((game.winner(), game.ending), (Some(1), Ending::Taken));
    // Whoever keeps away from it for long enough is left alone
    for i in 0..ticks(60.0) {
        let near = |at: [f32; 2], game: &Game| {
            let all = game.archons.here.iter().map(|one| far(one.at, at));
            all.fold(f32::MAX, f32::min)
        };
        if other.archons.here.is_empty() {
            break;
        }
        assert!(i < ticks(46.0));
        if near(other.bodies[0].at, &other) < 1.0 {
            let places = [[-4.2, 1.8], [4.2, 1.8], [-4.2, -1.8], [4.2, -1.8]];
            let to = places
                .into_iter()
                .max_by(|a, b| near(*a, &other).total_cmp(&near(*b, &other)))
                .unwrap();
            put(&mut other, to, [0.0, -2.0]);
        }
        other.tick(NOTHING);
    }
    assert!(other.archons.here.is_empty() && other.phase == Phase::Play);
}

#[test]
fn two_shotguns_are_not_enough_for_three_archons() {
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-2.0, 0.0], [4.0, 1.5]);
    game.stage_archons(0);
    let places = game.archons.here.clone();
    for (a, b) in [(0, 1), (0, 2), (1, 2)] {
        assert!(far(places[a].at, places[b].at) > 2.0);
    }
    let shot = Keys {
        throw: true,
        turn: EAST + 1100,
        ..NO
    };
    for left in [2, 1] {
        game.archons.here[0].at = [0.8, 0.0];
        game.bodies[0].slot = Some(Kind::Shotgun);
        game.dice = Dice::new(6);
        run(&mut game, NOTHING, 1);
        let all = run(&mut game, [shot, NO], 30);
        assert!(has(&all, What::ArchonDies), "{all:?}");
        assert_eq!(game.archons.here.len(), left);
        assert_eq!(game.phase, Phase::Play);
        put(&mut game, [-2.0, 0.0], [4.0, 1.5]);
        for one in &mut game.archons.here {
            one.at = [4.0, -1.8];
        }
        run(&mut game, NOTHING, 60);
        for one in &mut game.archons.here {
            one.at = [4.0, -1.8];
        }
    }
    until(&mut game, NOTHING, What::ArchonTakes);
}

#[test]
fn no_shotgun_comes_while_archons_wait() {
    let mut game = playing(LONG, &[], &[]);
    // The last chance is just before the bell
    waits(&mut game, What::ArchonsHungry);
    assert!(game.floor.lying.iter().any(|i| i.kind == Kind::Shotgun));
    let mut all = Vec::new();
    for _ in 0..ticks(300.0) {
        game.tick(NOTHING);
        all.extend(game.events.iter().map(|e| (0, e.what, e.who, e.n)));
    }
    assert!(has(&all, What::ArchonComes));
    assert!(!has(&all, What::ShotgunThere), "{all:?}");
    assert!(game.floor.lying.iter().all(|i| i.kind != Kind::Shotgun));
    put(&mut game, [-4.0, -1.8], [-4.0, 1.8]);
    game.archons.here[0].at = [4.0, 0.0];
    let hunt = run(&mut game, NOTHING, ticks(4.0));
    assert!(!has(&hunt, What::ShotgunThere));
}

/// Only stands there and moves the mouse, until something happens.
fn waits(game: &mut Game, what: What) -> u32 {
    until(game, NOTHING, what)
}

#[test]
fn an_hour_without_touching_the_hatch_brings_an_archon() {
    let mut game = playing(LONG, &[], &[]);
    assert_eq!(waits(&mut game, What::ArchonsHungry), ticks(3600.0));
    assert_eq!(game.archon_in(), Some(ticks(300.0)));
    // One try is enough to feed them
    let mut fed = game.clone();
    put(&mut fed, [-0.8, 0.0], [3.0, 0.0]);
    run(&mut fed, [E, NO], 2);
    assert_eq!(fed.archon_in(), None);
    assert_eq!(waits(&mut game, What::ArchonComes), ticks(300.0));
    // Salt breaks the loop, for whoever has kept some
    let mut free = game.clone();
    until(&mut game, NOTHING, What::ArchonTakes);
    until(&mut game, NOTHING, What::MatchOver);
    assert!(game.winner().is_some_and(|w| w < 2) && game.ending == Ending::Taken);
    put(&mut free, [-2.0, 0.0], [4.0, 1.5]);
    if let Some(one) = free.archons.here.first_mut() {
        one.at = [1.0, 0.0];
    }
    free.bodies[0].slot = Some(Kind::Shotgun);
    free.dice = Dice::new(6);
    let shot = Keys {
        throw: true,
        turn: EAST + 1100,
        ..NO
    };
    let all = run(&mut free, [shot, NO], 30);
    assert!(has(&all, What::ArchonDies), "{all:?}");
    until(&mut free, NOTHING, What::MatchOver);
    assert_eq!((free.winner(), free.ending), (Some(2), Ending::Both));
}

#[test]
fn a_match_that_both_have_left_ends() {
    let mut game = playing(LONG, &[], &[]);
    let mut there = None;
    for i in 1..=ticks(540.0) + 2 {
        game.tick(NOTHING);
        if game.events.iter().any(|e| e.what == What::AnybodyThere) {
            there = Some(i);
        }
    }
    assert_eq!(there, Some(ticks(480.0)));
    assert_eq!((game.winner(), game.ending), (Some(2), Ending::Asleep));
    // The mouse of one of them is enough
    let mut game = playing(LONG, &[], &[]);
    run(&mut game, NOTHING, ticks(700.0));
    assert_eq!(game.phase, Phase::Play);
}

#[test]
fn whoever_stands_for_a_minute_looks_asleep() {
    use hatch_rules::emotes::Emote;
    let mut game = playing(LONG, &[], &[]);
    let all = run(&mut game, NOTHING, ticks(60.0) + 1);
    assert!(has(&all, What::DozesOff));
    assert!(matches!(game.bodies[0].emote, Some((Emote::Doze, _))));
    // The mouse alone doesn't give anybody away
    run(&mut game, [Keys { turn: 9000, ..NO }, NO], 30);
    assert!(matches!(game.bodies[0].emote, Some((Emote::Doze, _))));
    run(&mut game, [Keys { ahead: 1, ..NO }, NO], 1);
    assert!(game.bodies[0].emote.is_none());
}

#[test]
fn a_basketball_that_misses_can_be_taken_again() {
    let mut game = playing(LONG, &[], &[]);
    put(&mut game, [-2.0, 1.0], [4.0, 1.0]);
    game.bodies[0].slot = Some(Kind::Basketball);
    let past = Keys {
        throw: true,
        turn: EAST + 9000,
        ..NO
    };
    let all = run(&mut game, [past, NO], 90);
    assert!(has(&all, What::HitsWall));
    let ball = *game.floor.lying.first().expect("it lies there");
    assert!(ball.kind == Kind::Basketball && hatch_rules::room::clear(ball.at, 0.3));
    run(&mut game, NOTHING, ticks(1.0));
    put(&mut game, [-2.0, 1.0], ball.at);
    run(&mut game, NOTHING, 2);
    assert_eq!(game.bodies[1].slot, Some(Kind::Basketball));
    assert_eq!(game.floor.lying.len(), 0);
}

#[test]
fn nobody_walks_after_the_end_of_a_round() {
    let mut game = at_the_hatch(&[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    until(&mut game, [E, NO], What::RoundOver);
    let before = game.bodies[1].at;
    let runs = Keys {
        ahead: 1,
        run: true,
        ..NO
    };
    let next = until(&mut game, [NO, runs], What::Countdown);
    assert!(next <= ticks(2.3), "{next}");
    assert!(far(before, [0.0, 0.8]) < 0.1);
}
