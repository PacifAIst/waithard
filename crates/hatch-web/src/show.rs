//! The state of the game as JSON, with only as many digits as a picture needs.

use std::fmt::Write;

use hatch_rules::body::{Act, Body, Foot, TICK};
use hatch_rules::events::{Event, What};
use hatch_rules::items::{Kind, Lying};
use hatch_rules::perks::Watch;
use hatch_rules::rounds::Phase;
use hatch_rules::{Game, ticks};

/// One moment of a match, for one player.
pub struct Seen<'a> {
    /// The match as it looks now. A little of it may be guessed.
    pub now: &'a Game,
    /// The match as far as it is certain. Points and results come from here.
    pub sure: &'a Game,
    /// Who looks.
    pub me: usize,
    /// What has surely happened since the last time.
    pub news: &'a [Event],
    /// Whose foot came down since then.
    pub feet: [Option<Foot>; 2],
    /// How far each body stood from its right place, after a wrong guess.
    pub slip: [[f32; 2]; 2],
}

/// What player `me` gets to see and hear.
pub fn json(seen: &Seen) -> String {
    let mut out = String::with_capacity(2048);
    // Writing into text can't fail
    let _ = write(&mut out, seen);
    out
}

fn write(out: &mut String, seen: &Seen) -> std::fmt::Result {
    score(out, seen.sure, seen.me)?;
    for (i, body) in seen.now.bodies.iter().enumerate() {
        out.push_str(if i > 0 { "," } else { "" });
        person(out, body, seen.feet[i], seen.slip[i])?;
    }
    things(out, seen.now)?;
    own(out, seen.now, seen.me)?;
    if matches!(seen.sure.phase, Phase::Over { .. }) {
        stats(out, seen.sure)?;
    }
    happened(out, seen.me, seen.news)
}

/// Clock and points.
fn score(out: &mut String, game: &Game, me: usize) -> std::fmt::Result {
    let (phase, left, won) = match game.phase {
        Phase::Ready { left } => ("ready", left, None),
        Phase::Play => ("play", 0, None),
        Phase::Pause { left, won } => ("pause", left, won),
        Phase::Over { winner } => ("over", 0, Some(winner)),
    };
    write!(
        out,
        r#"{{"tick":{},"phase":"{phase}","ending":"{:?}","left":{},"won":{},"round":{},"toWin":{},"wins":{:?},"points":{:?},"clock":{},"bodies":["#,
        game.tick,
        game.ending,
        short(left as f32 * TICK),
        won.map_or(-1, |w| w as i32),
        game.round,
        game.setup.to_win(),
        game.wins,
        game.points_for(me),
        game.clock.map_or(-1, |c| (c / 60) as i32),
    )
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
        // A ball that nobody caught rolls from somewhere
        let [fx, fz] = l.from.unwrap_or(l.at).map(short);
        write!(
            out,
            "{comma}[{},{x},{z},{},{},{fx},{fz}]",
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
            // Whoever is pushed by the Camping Police feels the same air
            let [a, b] = [game.pushes(0), game.pushes(1)];
            [short(a[0] + b[0]), short(a[1] + b[1])]
        },
        short(game.eggs.wild),
    )?;
    out.push_str(r#""archons":["#);
    for (i, one) in game.archons.here.iter().enumerate() {
        let [x, z] = one.at.map(short);
        write!(
            out,
            "{}[{x},{z},{},{},{},{},{}]",
            if i > 0 { "," } else { "" },
            short(one.face),
            short(one.age as f32 * TICK),
            short(one.dies as f32 * TICK),
            one.hunts.map_or(2, |who| who as i32),
            one.id
        )?;
    }
    out.push_str("],");
    Ok(())
}

/// What only player `me` may know.
fn own(out: &mut String, game: &Game, me: usize) -> std::fmt::Result {
    let p = &game.perks[me];
    write!(
        out,
        r#""perks":{{"watch":{},"pmde":{},"rm":{},"hits":{},"still":{},"claimed":{},"fire":{},"healed":{}}},"#,
        match p.watch {
            Watch::Ready => -1,
            Watch::Looks(_) => -2,
            Watch::Empty(n) => n as i32,
        },
        p.pmde,
        p.rm,
        p.hits,
        short(p.still as f32 * TICK),
        p.claimed,
        p.fire,
        p.healed,
    )?;
    // Everything that runs out, in seconds, and -1 for what isn't so
    let conduct = &game.conduct[me];
    let left = |t: Option<u32>| t.map_or(-1.0, |t| short(t as f32 * TICK));
    let some = |t: u32| left((t > 0).then_some(t));
    write!(
        out,
        r#""warns":{{"camp":{},"boot":{},"more":{},"limp":{},"archon":{},"away":{}}},"#,
        left(conduct.pushed_in()),
        some(conduct.warned),
        conduct.stomps_left(game.tick),
        some(game.bodies[me].limp),
        left(game.archon_in()),
        left(game.ends_in()),
    )?;
    let playing = game.phase == Phase::Play;
    write!(
        out,
        r#""canHatch":{},"canStomp":{},"canLetGo":{},"canLocker":{},"canGrab":{},"canTry":{},"#,
        playing && game.can_use_hatch(me),
        playing && game.can_stomp(me),
        playing && matches!(game.bodies[me].act, Act::Open { .. }),
        playing && game.can_open_locker(me).is_some(),
        playing && game.bodies[1 - me].at_the_hatch() && game.bodies[me].free() && {
            let [a, b] = [game.bodies[me].at, game.bodies[1 - me].at];
            hatch_rules::far(a, b) <= hatch_rules::numbers::grab::REACH
        },
        playing && game.bodies[me].free() && game.can_try_to_grab(me),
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
            r#"{comma}{{"points":{},"escapes":{},"grabs":{},"stomps":{},"missed":{},"fakes":{},"fakesPaid":{},"found":{},"used":{},"hits":{},"hatchPoints":{},"lockers":{},"empty":{},"walked":{},"dozed":{},"sleptWell":{},"left":{}}}"#,
            s.points,
            s.escapes,
            s.grabs,
            s.stomps,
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
    let secret =
        |e: &Event| e.who == 1 - me && (e.what == What::PesstPays || e.what == What::Points);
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

fn person(out: &mut String, b: &Body, foot: Option<Foot>, slip: [f32; 2]) -> std::fmt::Result {
    let part = |done: f32, of: f32| [done / of, done * TICK];
    let (act, [part, seconds]) = match b.act {
        Act::Free => ("", [0.0; 2]),
        Act::Open { done, of, .. } => ("open", part(done, of)),
        Act::Jump { done, of, .. } => ("jump", part(done, of)),
        Act::Locker { done, of, .. } => ("locker", part(done as f32, of as f32)),
        Act::Grab { done, of } => ("grab", part(done as f32, of as f32)),
        Act::Stomp { done, of } => ("stomp", part(done as f32, of as f32)),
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
        Act::Taken { done, of } => ("taken", part(done as f32, of as f32)),
    };
    let foot = match foot {
        None => 0,
        Some(Foot::Left) => 1,
        Some(Foot::Right) => 2,
    };
    let (emote, since) = b.emote.map_or((0, 0), |(e, t)| (e as u8, t));
    let secs = |t: u32| short(t.min(60_000) as f32 * TICK);
    write!(
        out,
        r#"{{"at":{:?},"face":{},"look":{:?},"pace":{},"stride":{},"foot":{foot},"act":"{act}","part":{},"seconds":{},"emote":{emote},"since":{},"slot":{},"throwing":{},"blur":{},"red":{},"slow":{},"dizzy":{},"limps":{},"ran":{},"slip":{:?}}}"#,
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
        b.limp > 0,
        secs(b.ran),
        slip.map(short),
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
                    from: None,
                });
            }
        }
        Some(("shine", n)) => game.lockers.shines[usize::from(n == "1")] = 600,
        Some(("points", n)) => game.points[who] = n.parse().unwrap_or(0),
        Some(("wins", n)) => game.wins[who] = n.parse().unwrap_or(0),
        Some(("round", n)) => game.round = n.parse().unwrap_or(1),
        Some(("camps", n)) => game.conduct[who].camps = ticks(n.parse().unwrap_or(0.0)),
        Some(("limp", n)) => game.bodies[who].limp = ticks(n.parse().unwrap_or(0.0)),
        Some(("idle", n)) => game.bodies[who].idle = ticks(n.parse().unwrap_or(0.0)),
        Some(("away", n)) => game.away = ticks(n.parse().unwrap_or(0.0)),
        Some(("quiet", n)) => game.archons.starve(ticks(n.parse().unwrap_or(0.0))),
        _ => match what {
            "at" => game.bodies[who].at = at,
            "pop" => game.hatch.left = 1,
            "sweep" => game.floor.sweeps.push(hatch_rules::sweep::Laid {
                owner: who,
                at,
                age: 60,
            }),
            "archon" => game.stage_archon(at),
            "trolled" => game.stage_archons(who),
            "play" => game.phase = Phase::Play,
            "over" => game.phase = Phase::Over { winner: who },
            _ => {}
        },
    }
}
