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
use hatch_rules::perks::{Perk, Picks};
use hatch_rules::rounds::{Mode, Phase};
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
fn until(game: &mut Game, keys: [Keys; 2], what: What) -> u32 {
    for i in 1..400_000 {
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
    assert_eq!(until(&mut game, [E, NO], What::Jumps), ticks(2.0) + 1);
    assert_eq!(until(&mut game, [NO, NO], What::Escapes), ticks(1.0));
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
fn a_foot_is_too_late_for_someone_who_jumps() {
    let mut game = at_the_hatch(&[], &[]);
    until(&mut game, NOTHING, What::HatchPops);
    run(&mut game, [STOMP, NO], 6);
    let all = run(&mut game, [STOMP, E], ticks(1.0) + 1);
    assert!(all.iter().any(|e| e.1 == What::Stomps && e.3 == 0));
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
    run(&mut game, [NO, Keys { turn: WEST, ..E }], 150);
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
    run(&mut game, [E, NO], ticks(3.0));
    assert!(!game.points.contains(&100), "not yet");
    let all = run(&mut game, [E, GRAB_WEST], 1);
    assert!(has(&all, What::Catches) && !has(&all, What::Escapes));
    // In the same tick in which TAIT lets go
    let mut game = at_the_hatch(&[Perk::Tait], &[]);
    run(&mut game, [E, NO], 60);
    let all = run(&mut game, [NO, GRAB_WEST], 1);
    assert!(has(&all, What::Catches) && !has(&all, What::LetsGo));
}

#[test]
fn a_grab_at_air_costs_a_moment_and_needs_the_right_direction() {
    let mut game = at_the_hatch(&[], &[]);
    run(&mut game, [GRAB_EAST, NO], 1);
    assert_eq!(
        game.points,
        [0, 0],
        "someone who isn't at the hatch can't be caught"
    );
    run(&mut game, [NO, NO], ticks(0.7));
    assert!(!game.bodies[0].free());
    run(&mut game, [NO, NO], ticks(0.12));
    assert!(game.bodies[0].free());
    assert_eq!(game.stats[0].missed, 1);
    // Looking away
    run(&mut game, [NO, E], 60);
    run(&mut game, [GRAB_WEST, E], 30);
    assert_eq!(game.points, [0, 0]);
}

#[test]
fn tait_lets_go_and_pays_when_the_rival_falls_for_it() {
    let mut game = at_the_hatch(&[Perk::Tait], &[]);
    run(&mut game, [E, NO], 60);
    let all = run(&mut game, [NO, NO], 10);
    assert!(has(&all, What::LetsGo) && game.bodies[0].free());
    let all = run(&mut game, [NO, GRAB_WEST], 1);
    assert!(has(&all, What::FakePaid) && has(&all, What::Grabs));
    assert_eq!(game.points, [5, 0]);
    // Right away would be too soon: the hands of the rival are still out
    run(&mut game, [NO, NO], 60);
    // While it rests, letting go does nothing
    run(&mut game, [E, NO], 5);
    run(&mut game, [NO, NO], 60);
    assert!(game.bodies[0].at_the_hatch());
    // Too late, the grab is only a grab
    let mut game = at_the_hatch(&[Perk::Tait], &[]);
    run(&mut game, [E, NO], 60);
    run(&mut game, [NO, NO], ticks(0.5) + 1);
    run(&mut game, [NO, GRAB_WEST], 1);
    assert_eq!(game.points, [0, 0]);
    // The long jump can't be cancelled
    let mut game = at_the_hatch(&[Perk::Tait], &[]);
    run(&mut game, [E, NO], ticks(2.0) + 5);
    until(&mut game, [NO, NO], What::Escapes);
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
    assert_eq!(until(&mut game, [E, NO], What::Jumps), ticks(2.0) + 1);
    assert_eq!(until(&mut game, [NO, NO], What::Escapes), ticks(0.5));
    let mut game = at_the_hatch(&[Perk::Nowe], &[Perk::Rm]);
    game.perks[1].rm = 4;
    let took = until(&mut game, [NO, E], What::Jumps);
    assert_eq!(took, (120.0_f32 / 1.32).ceil() as u32 + 1);
    assert_eq!(
        until(&mut game, NOTHING, What::Escapes),
        ticks(1.0),
        "the long jump stays as it is"
    );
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
fn a_basketball_slows_and_et_and_stml_change_it() {
    for (a, b, by) in [
        (vec![], vec![], 0.25),
        (vec![Perk::Et], vec![], 0.375),
        (vec![], vec![Perk::Stml], 0.125),
        (vec![Perk::Et], vec![Perk::Stml], 0.25),
    ] {
        let mut game = playing(LONG, &a, &b);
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
        assert!((game.bodies[1].slow[0].by - by).abs() < 1e-6, "{a:?} {b:?}");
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
fn a_stun_interrupts_at_the_hatch_but_not_with_stml() {
    for (perks, goes_on) in [
        (vec![Perk::Pmde], false),
        (vec![Perk::Stml, Perk::Pmde], true),
    ] {
        let mut game = at_the_hatch(&perks, &[]);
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
            assert_eq!(test.bodies[0].at_the_hatch(), goes_on);
            assert_eq!(test.perks[0].pmde, u32::from(!goes_on));
            let by = if goes_on { 0.1 } else { 0.2 };
            assert!((test.bodies[0].slow[1].by - by).abs() < 1e-6);
        }
        assert!(fired);
    }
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
    });
    game.floor.lying.push(Lying {
        kind: Kind::HatchPoint,
        at: [3.0, 0.4],
        age: 0,
        left: Some(60),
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
    for _ in 0..ticks(3600.0 * 20.0) {
        game.tick(NOTHING);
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
    assert!(!Picks::of(&[Perk::Nowe, Perk::Tait]).allowed());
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
