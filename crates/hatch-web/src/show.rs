//! The state of the game as JSON, with only as many digits as a picture needs.

use std::fmt::Write;

use hatch_rules::body::{Act, Body, Foot, TICK};
use hatch_rules::events::{Event, What};
use hatch_rules::items::{Kind, Lying};
use hatch_rules::rounds::Phase;
use hatch_rules::{Game, ticks};

/// What player `me` gets to see and hear.
pub fn json(game: &Game, me: usize, news: &[Event]) -> String {
    let mut out = String::with_capacity(2048);
    // Writing into text can't fail
    let _ = write(&mut out, game, me, news);
    out
}

fn write(out: &mut String, game: &Game, me: usize, news: &[Event]) -> std::fmt::Result {
    score(out, game, me)?;
    things(out, game)?;
    own(out, game, me)?;
    if matches!(game.phase, Phase::Over { .. }) {
        stats(out, game)?;
    }
    happened(out, me, news)
}

/// Clock, points and both bodies.
fn score(out: &mut String, game: &Game, me: usize) -> std::fmt::Result {
    let (phase, left, won) = match game.phase {
        Phase::Ready { left } => ("ready", left, None),
        Phase::Play => ("play", 0, None),
        Phase::Pause { left, won } => ("pause", left, won),
        Phase::Over { winner } => ("over", 0, Some(winner)),
    };
    write!(
        out,
        r#"{{"tick":{},"phase":"{phase}","left":{},"won":{},"round":{},"toWin":{},"wins":{:?},"points":{:?},"clock":{},"bodies":["#,
        game.tick,
        short(left as f32 * TICK),
        won.map_or(-1, |w| w as i32),
        game.round,
        game.setup.to_win(),
        game.wins,
        game.points_for(me),
        game.clock.map_or(-1, |c| (c / 60) as i32),
    )?;
    for (i, body) in game.bodies.iter().enumerate() {
        out.push_str(if i > 0 { "," } else { "" });
        person(out, body)?;
    }
    Ok(())
}

/// The hatch, the lockers, and what lies and flies around.
fn things(out: &mut String, game: &Game) -> std::fmt::Result {
    let hatch = &game.hatch;
    write!(
        out,
        r#"],"hatch":{{"open":{},"lid":{},"user":{}}},"lying":["#,
        hatch.open,
        short(hatch.lid),
        hatch.user.map_or(-1, |u| u as i32)
    )?;
    for (i, l) in game.floor.lying.iter().enumerate() {
        let comma = if i > 0 { "," } else { "" };
        let left = l.left.map_or(-1.0, |t| t as f32 * TICK);
        let [x, z] = l.at.map(short);
        write!(
            out,
            "{comma}[{},{x},{z},{},{}]",
            l.kind as u8,
            short(l.age as f32 * TICK),
            short(left)
        )?;
    }
    out.push_str(r#"],"flying":["#);
    for (i, b) in game.floor.flying.iter().enumerate() {
        let comma = if i > 0 { "," } else { "" };
        let [x, y, z] = b.at.map(short);
        write!(out, "{comma}[{},{x},{y},{z}]", b.kind as u8)?;
    }
    out.push_str(r#"],"sweeps":["#);
    for (i, s) in game.floor.sweeps.iter().enumerate() {
        let comma = if i > 0 { "," } else { "" };
        let [x, z] = s.at.map(short);
        write!(out, "{comma}[{x},{z},{},{}]", s.owner, u8::from(s.ready()))?;
    }
    let l = &game.lockers;
    // Priya sees it a little earlier. The page knows who she is
    let soon = |i: usize| l.which == i && l.shines.iter().all(|s| *s == 0) && l.next <= ticks(0.5);
    write!(
        out,
        r#"],"lockers":[[{},{},{}],[{},{},{}]],"wind":{:?},"wild":{},"#,
        short(l.door[0]),
        l.shines[0] > 0,
        soon(0),
        short(l.door[1]),
        l.shines[1] > 0,
        soon(1),
        if game.wind.blows > 0 {
            game.wind.push.map(short)
        } else {
            [0.0; 2]
        },
        short(game.eggs.wild),
    )
}

/// What only player `me` may know.
fn own(out: &mut String, game: &Game, me: usize) -> std::fmt::Result {
    let p = &game.perks[me];
    write!(
        out,
        r#""perks":{{"rest":{},"pmde":{},"rm":{},"hits":{},"still":{},"claimed":{}}},"#,
        short(p.rest as f32 * TICK),
        p.pmde,
        p.rm,
        p.hits,
        short(p.still as f32 * TICK),
        p.claimed,
    )?;
    let playing = game.phase == Phase::Play;
    write!(
        out,
        r#""canHatch":{},"canLocker":{},"canGrab":{},"#,
        playing && game.can_use_hatch(me),
        playing && game.can_open_locker(me).is_some(),
        playing && game.bodies[1 - me].at_the_hatch() && game.bodies[me].free() && {
            let [a, b] = [game.bodies[me].at, game.bodies[1 - me].at];
            hatch_rules::far(a, b) <= hatch_rules::numbers::grab::REACH
        }
    )?;
    if game.bodies[me].slot == Some(Kind::Sweep) && playing {
        let (at, close) = game.sweep_spot(me);
        let [x, z] = at.map(short);
        write!(out, r#""spot":[{x},{z},{}],"#, close.map_or(0, |c| c as u8))?;
    }
    Ok(())
}

fn stats(out: &mut String, game: &Game) -> std::fmt::Result {
    out.push_str(r#""stats":["#);
    for (i, s) in game.stats.iter().enumerate() {
        let comma = if i > 0 { "," } else { "" };
        write!(
            out,
            r#"{comma}{{"points":{},"escapes":{},"grabs":{},"missed":{},"fakes":{},"fakesPaid":{},"found":{},"used":{},"hits":{},"hatchPoints":{},"lockers":{},"empty":{},"walked":{},"dozed":{},"sleptWell":{},"left":{}}}"#,
            s.points,
            s.escapes,
            s.grabs,
            s.missed,
            s.fakes,
            s.fakes_paid,
            s.found,
            s.used,
            s.hits,
            s.hatch_points,
            s.lockers,
            s.empty,
            short(s.walked),
            short(s.dozed),
            s.slept_well,
            s.left
        )?;
    }
    out.push_str("],");
    Ok(())
}

/// What `me` has seen or heard since the last time.
fn happened(out: &mut String, me: usize, news: &[Event]) -> std::fmt::Result {
    out.push_str(r#""news":["#);
    let mut first = true;
    // PESST pays in silence
    let secret = |e: &Event| e.who == 1 - me && (e.what == What::PesstPays || e.what == What::Points);
    for e in news.iter().filter(|e| e.heard[me] && !secret(e)) {
        let comma = if first { "" } else { "," };
        first = false;
        let [x, z] = e.at.map(short);
        write!(
            out,
            r#"{comma}["{:?}",{},{x},{z},{}]"#,
            e.what, e.who as i32, e.n
        )?;
    }
    out.push_str("]}");
    Ok(())
}

fn person(out: &mut String, b: &Body) -> std::fmt::Result {
    let part = |done: f32, of: f32| [done / of, done * TICK];
    let (act, [part, seconds]) = match b.act {
        Act::Free => ("", [0.0; 2]),
        Act::Open { done, of } => ("open", part(done, of)),
        Act::Jump { done, of, .. } => ("jump", part(done, of)),
        Act::Locker { done, of, .. } => ("locker", part(done as f32, of as f32)),
        Act::Grab { done, of } => ("grab", part(done as f32, of as f32)),
        Act::Held {
            done,
            of,
            caught: true,
        } => ("caught", part(done as f32, of as f32)),
        Act::Held {
            done,
            of,
            caught: false,
        } => ("holds", part(done as f32, of as f32)),
        Act::Stun { done, of, burnt } => (
            if burnt { "burnt" } else { "stun" },
            part(done as f32, of as f32),
        ),
        Act::Gone => ("gone", [1.0; 2]),
    };
    let foot = match b.landed {
        None => 0,
        Some(Foot::Left) => 1,
        Some(Foot::Right) => 2,
    };
    let (emote, since) = b.emote.map_or((0, 0), |(e, t)| (e as u8, t));
    let secs = |t: u32| short(t.min(60_000) as f32 * TICK);
    write!(
        out,
        r#"{{"at":{:?},"face":{},"look":{:?},"pace":{},"stride":{},"foot":{foot},"act":"{act}","part":{},"seconds":{},"emote":{emote},"since":{},"slot":{},"throwing":{},"blur":{},"red":{},"slow":{},"dizzy":{},"ran":{}}}"#,
        b.at.map(short),
        short(b.face),
        b.look.map(short),
        short(b.pace()),
        short(b.stride),
        short(part),
        short(seconds),
        secs(since),
        b.slot.map_or(0, |k| k as u8),
        secs(b.throwing),
        secs(b.blur),
        secs(b.red),
        secs(b.slow[0].left),
        secs(b.slow[1].left),
        secs(b.ran),
    )
}

/// Three digits after the point.
fn short(n: f32) -> f32 {
    (n * 1000.0).round() / 1000.0
}

/// Arranges the game for a picture.
pub fn stage(game: &mut Game, what: &str, who: usize, at: [f32; 2]) {
    let kinds = [
        Kind::Snowball,
        Kind::Basketball,
        Kind::Sweep,
        Kind::HatchPoint,
        Kind::Shotgun,
    ];
    let kind = |name: &str| {
        kinds
            .into_iter()
            .find(|k| format!("{k:?}").eq_ignore_ascii_case(name))
    };
    match what.split_once(' ') {
        Some(("slot", name)) => game.bodies[who].slot = kind(name),
        Some(("lying", name)) => {
            if let Some(kind) = kind(name) {
                game.floor.lying.push(Lying {
                    kind,
                    at,
                    age: 0,
                    left: None,
                });
            }
        }
        Some(("shine", n)) => game.lockers.shines[usize::from(n == "1")] = 600,
        Some(("points", n)) => game.points[who] = n.parse().unwrap_or(0),
        Some(("wins", n)) => game.wins[who] = n.parse().unwrap_or(0),
        Some(("round", n)) => game.round = n.parse().unwrap_or(1),
        _ => match what {
            "at" => game.bodies[who].at = at,
            "pop" => game.hatch.left = 1,
            "sweep" => game.floor.sweeps.push(hatch_rules::sweep::Laid {
                owner: who,
                at,
                age: 60,
            }),
            "play" => game.phase = Phase::Play,
            "over" => game.phase = Phase::Over { winner: who },
            _ => {}
        },
    }
}
