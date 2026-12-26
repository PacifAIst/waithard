//! Lets the CPU play against itself. `cargo test -p hatch-cpu -- --ignored --nocapture` shows how strong each level is.

use hatch_cpu::{Cpu, Level};
use hatch_rules::events::What;
use hatch_rules::people::Person;
use hatch_rules::rounds::{Mode, Setup};
use hatch_rules::{Game, Keys, ticks};

struct Result {
    winner: Option<usize>,
    seconds: u32,
    counts: [[u32; 6]; 2],
}

fn play(levels: [u8; 2], seed: u64) -> Result {
    play_with(levels.map(Level::new), seed)
}

fn play_with(levels: [Level; 2], seed: u64) -> Result {
    let setup = Setup {
        mode: Mode::Quick,
        seed,
        people: [Person::PRIYA; 2],
        picks: [Cpu::picks(seed * 2), Cpu::picks(seed * 2 + 1)],
    };
    let mut game = Game::new(setup);
    let mut both = [0, 1].map(|who| Cpu::with(&game, who, levels[who], seed * 7 + who as u64));
    let mut counts = [[0; 6]; 2];
    for _ in 0..ticks(3600.0) {
        let keys: [Keys; 2] = [0, 1].map(|who| both[who].keys(&game));
        game.tick(keys);
        for e in &game.events {
            let i = match e.what {
                What::Escapes => 0,
                What::Catches => 1,
                What::Misses => 2,
                What::ItemTaken => 3,
                What::LockerOpens => 4,
                What::FakePaid => 5,
                _ => continue,
            };
            counts[e.who][i] += 1;
        }
        if game.winner().is_some() {
            break;
        }
    }
    Result {
        winner: game.winner(),
        seconds: game.tick / 60,
        counts,
    }
}

#[test]
fn a_match_comes_to_an_end() {
    for seed in 0..12 {
        let r = play([3, 3], seed);
        assert!(r.winner.is_some(), "match {seed} goes on after an hour");
    }
}

#[test]
fn a_better_one_wins_more_often() {
    let wins = (0..80_u64)
        .filter(|seed| {
            let first = (seed % 2) as usize;
            let levels = if first == 0 { [9, 2] } else { [2, 9] };
            play(levels, *seed).winner == Some(first)
        })
        .count();
    assert!(wins > 52, "level 9 won only {wins} of 80 against level 2");
}

#[test]
#[ignore = "only to look at the numbers"]
#[allow(clippy::cast_possible_truncation)]
fn how_strong_is_each_level() {
    for level in 2..=10 {
        let (mut wins, mut long) = (0, 0);
        let mut sum = [[0; 6]; 2];
        for seed in 0..200_u64 {
            let first = (seed % 2) as usize;
            let levels = if first == 0 {
                [level, level - 1]
            } else {
                [level - 1, level]
            };
            let r = play(levels, seed + 1000 * u64::from(level));
            wins += u32::from(r.winner == Some(first));
            long += r.seconds;
            for (i, n) in sum.iter_mut().enumerate() {
                for (a, b) in n.iter_mut().zip(r.counts[(i + first) % 2]) {
                    *a += b;
                }
            }
        }
        println!(
            "level {level:2} won {:3}% against {}, {:4.1} minutes. Escapes, grabs, misses, items, lockers, fakes: {:?}",
            wins / 2,
            level - 1,
            f64::from(long) / 200.0 / 60.0,
            sum.map(|n| n.map(|n| f64::from(n) / 200.0))
        );
    }
}

#[test]
#[ignore = "only to look at the numbers"]
fn what_changes_a_level() {
    type Change = fn(&mut Level);
    let change: [(&str, Change); 11] = [
        ("nothing", |_| {}),
        ("patience 0", |l| l.patience = 0.0),
        ("patience 0.5", |l| l.patience = 0.5),
        ("patience 1", |l| l.patience = 1.0),
        ("dares 0", |l| l.dares = 0.0),
        ("stomps 0", |l| l.stomps = 0.0),
        ("stomps 0.7", |l| l.stomps = 0.7),
        ("dares 0.3", |l| l.dares = 0.3),
        ("reaction 0.4", |l| l.reaction = 0.4),
        ("away 3 s every 15 s", |l| {
            (l.away_every, l.away_for) = (15.0, 3.0);
        }),
        ("mistakes 0.1", |l| l.mistakes = 0.1),
    ];
    for (name, change) in change {
        let mut wins = 0;
        for seed in 0..400_u64 {
            let first = (seed % 2) as usize;
            let mut levels = [Level::new(9); 2];
            change(&mut levels[first]);
            wins += u32::from(play_with(levels, seed + 5000).winner == Some(first));
        }
        println!("level 9 with {name}: {:.1}%", f64::from(wins) / 4.0);
    }
}
