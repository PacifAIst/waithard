//! Whole matches between two computers with a bad line in between: packets come late, in the wrong order, twice or
//! not at all. Both computers must always play the same match.

#![allow(
    clippy::cast_precision_loss,
    clippy::cast_possible_truncation,
    clippy::cast_sign_loss
)]

use std::collections::VecDeque;

use hatch_cpu::Cpu;
use hatch_rules::events::What;
use hatch_rules::people::Person;
use hatch_rules::perks::Picks;
use hatch_rules::rounds::{Mode, Phase, Setup};
use hatch_rules::{Game, Keys};
use hatch_sync::{Duel, MOST_GUESSED};

/// Milliseconds one way, how much more it can be, and how many of a hundred packets get lost.
#[derive(Clone, Copy)]
struct Line {
    late: f64,
    more: f64,
    lost: u32,
}

struct Side {
    duel: Duel,
    cpu: Cpu,
    /// When its next tick is due, and how long its seconds are.
    due: f64,
    speed: f64,
    /// Packets on their way to this side.
    coming: Vec<(f64, Vec<u8>)>,
    waited: u32,
    guessed: u64,
    ticks: u64,
    slips: f32,
    keys: VecDeque<Keys>,
    said: Vec<(What, usize, i32)>,
}

struct Chance(u64);

impl Chance {
    fn next(&mut self) -> f64 {
        self.0 = self
            .0
            .wrapping_mul(6_364_136_223_846_793_005)
            .wrapping_add(1_442_695_040_888_963_407);
        (self.0 >> 33) as f64 / f64::from(1_u32 << 31)
    }
}

fn setup(seed: u64) -> Setup {
    Setup {
        mode: Mode::Quick,
        seed,
        people: [Person(3), Person(5)],
        picks: [Picks(1), Picks(64)],
    }
}

/// Two sides of the same match. The second one starts later, and its clock is a little faster.
fn sides(seed: u64) -> [Side; 2] {
    let game = Game::new(setup(seed));
    [0, 1].map(|me| Side {
        duel: Duel::new(game.clone(), me),
        cpu: Cpu::new(&game, me, 7, seed ^ me as u64),
        due: me as f64 * 90.0,
        speed: if me == 0 { 1.0 } else { 1.000_4 },
        coming: Vec::new(),
        waited: 0,
        guessed: 0,
        ticks: 0,
        slips: 0.0,
        keys: VecDeque::new(),
        said: Vec::new(),
    })
}

/// Plays until both know who has won, or `minutes` are over. Returns how long it took, in milliseconds.
fn play(sides: &mut [Side; 2], line: impl Fn(f64) -> Line, minutes: f64, seed: u64) -> f64 {
    let mut chance = Chance(seed);
    let mut time = 0.0;
    while time < minutes * 60_000.0 {
        time += 1.0;
        for me in 0..2 {
            let mut here: Vec<Vec<u8>> = Vec::new();
            sides[me].coming.retain(|(when, packet)| {
                let there = *when <= time;
                if there {
                    here.push(packet.clone());
                }
                !there
            });
            for packet in here {
                assert!(sides[me].duel.hear(&packet), "a good packet was refused");
            }
            if time < sides[me].due {
                continue;
            }
            let side = &mut sides[me];
            let pace = f64::from(side.duel.pace()) * side.speed;
            side.due = time + 1_000.0 / 60.0 / pace;
            let keys = side.cpu.keys(side.duel.now());
            if side.duel.tick(keys) {
                side.ticks += 1;
                side.keys.push_back(keys);
            } else {
                side.waited += 1;
            }
            side.guessed += u64::from(side.duel.guesses());
            let (news, _, slip) = side.duel.take_news();
            side.said.extend(news.iter().map(|e| (e.what, e.who, e.n)));
            side.slips = side.slips.max(slip[1 - me][0].hypot(slip[1 - me][1]));
            assert!(side.duel.guesses() <= MOST_GUESSED);
            let packet = side.duel.packet();
            let Line { late, more, lost } = line(time);
            let copies = if chance.next() < 0.01 { 2 } else { 1 };
            for _ in 0..copies {
                if chance.next() * 100.0 >= f64::from(lost) {
                    let when = time + late + chance.next() * more;
                    sides[1 - me].coming.push((when, packet.clone()));
                }
            }
        }
        for side in sides.iter() {
            assert!(!side.duel.is_split(), "two different matches at {time} ms");
        }
        let over = |side: &Side| matches!(side.duel.sure().phase, Phase::Over { .. });
        if sides
            .iter()
            .all(|side| over(side) && side.duel.is_through())
        {
            return time;
        }
    }
    time
}

/// Both have seen the same, and it is what one computer alone makes of these keys.
fn check(sides: &[Side; 2], seed: u64) {
    let [a, b] = sides;
    let ticks = a.duel.sure().tick.min(b.duel.sure().tick);
    let mut alone = Game::new(setup(seed));
    let delay = hatch_sync::DELAY as usize;
    for tick in 0..ticks as usize {
        let keys = [a, b].map(|side| {
            tick.checked_sub(delay)
                .map_or(Keys::default(), |at| side.keys[at])
        });
        alone.tick(keys);
    }
    for side in sides {
        if side.duel.sure().tick == ticks {
            assert_eq!(side.duel.sure().fingerprint(), alone.fingerprint());
        }
    }
    let short = a.said.len().min(b.said.len());
    assert_eq!(a.said[..short], b.said[..short], "both hear the same");
}

fn report(name: &str, sides: &[Side; 2], time: f64) {
    for (me, side) in sides.iter().enumerate() {
        println!(
            "{name}, player {me}: {:.1} minutes, waited {:.2} % of the ticks, {:.1} guessed on average, largest jump of the rival {:.2} m",
            time / 60_000.0,
            f64::from(side.waited) * 100.0 / side.ticks as f64,
            side.guessed as f64 / side.ticks as f64,
            side.slips
        );
    }
}

fn whole_matches(name: &str, line: Line, most_waiting: f64) {
    for seed in 1..=4 {
        let mut pair = sides(seed);
        let time = play(&mut pair, |_| line, 30.0, seed);
        check(&pair, seed);
        if seed == 1 {
            report(name, &pair, time);
        }
        assert!(
            matches!(pair[0].duel.sure().phase, Phase::Over { .. }),
            "{name}: no winner after half an hour"
        );
        assert_eq!(pair[0].duel.sure().phase, pair[1].duel.sure().phase);
        for side in &pair {
            let waited = f64::from(side.waited) * 100.0 / side.ticks as f64;
            assert!(waited < most_waiting, "{name}: waited {waited:.2} %");
        }
    }
}

#[test]
fn the_same_town() {
    let line = Line {
        late: 8.0,
        more: 4.0,
        lost: 0,
    };
    whole_matches("8 ms", line, 0.5);
}

#[test]
fn a_hundred_milliseconds_and_some_loss() {
    let line = Line {
        late: 45.0,
        more: 15.0,
        lost: 3,
    };
    whole_matches("50 ms, 3 % lost", line, 0.5);
}

#[test]
fn the_other_end_of_the_world() {
    let line = Line {
        late: 125.0,
        more: 20.0,
        lost: 2,
    };
    whole_matches("135 ms, 2 % lost", line, 3.0);
}

#[test]
fn a_terrible_line() {
    let line = Line {
        late: 60.0,
        more: 80.0,
        lost: 25,
    };
    whole_matches("100 ms, 25 % lost", line, 15.0);
}

#[test]
fn half_a_minute_without_a_line() {
    let mut pair = sides(9);
    let line = |time: f64| Line {
        late: 30.0,
        more: 10.0,
        lost: if (20_000.0..50_000.0).contains(&time) {
            100
        } else {
            1
        },
    };
    let time = play(&mut pair, line, 30.0, 9);
    check(&pair, 9);
    report("a hole of 30 s", &pair, time);
    assert_eq!(pair[0].duel.sure().phase, pair[1].duel.sure().phase);
}

#[test]
fn clocks_find_together() {
    let mut pair = sides(3);
    let line = Line {
        late: 40.0,
        more: 5.0,
        lost: 0,
    };
    // The match is far from over after 20 seconds
    play(&mut pair, |_| line, 20.0 / 60.0, 3);
    let apart = f64::from(pair[0].duel.sure().tick) - f64::from(pair[1].duel.sure().tick);
    assert!(apart.abs() <= 3.0, "{apart} ticks apart");
    let ahead = pair[0].duel.runs_ahead();
    assert!(ahead.abs() < 1.5, "{ahead} ticks ahead");
}

#[test]
fn whoever_leaves_has_lost() {
    let mut pair = sides(4);
    let line = Line {
        late: 20.0,
        more: 5.0,
        lost: 0,
    };
    play(&mut pair, |_| line, 0.2, 4);
    pair[0].duel.leaves(1);
    assert_eq!(pair[0].duel.sure().phase, Phase::Over { winner: 0 });
    assert_eq!(pair[0].duel.now(), pair[0].duel.sure());
    assert!(!pair[0].duel.tick(Keys::default()));
}
