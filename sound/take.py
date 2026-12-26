"""Takes in the sounds that the user made: python sound/take.py FILES… (or name=file), needs ffmpeg and numpy.

Any file type, any loudness, and names that are only nearly right. It cuts the silence, brings each sound to its length,
makes loops that fit into themselves, and says what is still missing. Without files, it makes all of them again from sound/originals.
"""
import difflib, json, pathlib, re, shutil, subprocess, sys
import numpy as np
from effects import EFFECTS, level
from make import EDGE, LOUD, RATE, around, fade, finish, load, loudness, save, shift, song, steps

HERE = pathlib.Path(__file__).resolve().parent
KEPT, OUT = HERE / "originals", HERE.parent / "web" / "sounds"
# seconds from, to. "exact" ones belong to a movement, so they are stretched a little. `loop` goes round and round
ONCE = {"hatch_open": (3, 3), "hatch_pops": (.2, 1.2), "hatch_slam": (.6, 2.5), "jump_in": (.6, 2.5), "escaped": (1, 4), "locker_open": (1, 1), "locker_close": (.2, 1.2),
        "creak_1": (.15, 1.2), "creak_2": (.15, 1.2), "creak_3": (.15, 1.2), "creak_4": (.15, 1.2), "shack_1": (.5, 3), "shack_2": (.5, 3), "wind": (1.5, 4), "round_begins": (.3, 4)}
HIS = [*ONCE]                                                           # what sound/LIST.md asks him for
ONCE |= {n: (.02, 4) for n in EFFECTS if n not in ONCE}                       # and any other one that he makes himself
MINE = [*EFFECTS]                                                       # these exist without him
SONGS = ("title", "practice", "competition", "end")
LOOP = {"hatch_spirit": (6, 20), "breath_calm": (2, 6), "breath_fast": (.8, 4), "rain": (20, 60)}
SOFT = {"creak_1": .6, "creak_2": .6, "creak_3": .6, "creak_4": .6, "shack_1": .6, "shack_2": .6, "wind": .8}
AIM = {"hatch_spirit": -20, "breath_calm": -22, "breath_fast": -20, "rain": LOUD["rain"]}     # LUFS
ALSO = {"hatch_opens": "hatch_open", "hatch_opening": "hatch_open", "hatch_pop": "hatch_pops", "hatch_auto": "hatch_pops", "spirit": "hatch_spirit", "hatch_close": "hatch_slam", "slam": "hatch_slam", "jump": "jump_in",
        "escape": "escaped", "locker_shut": "locker_close", "locker_slam": "locker_close", "calm_breath": "breath_calm", "breathing_calm": "breath_calm", "breath_slow": "breath_calm", "fast_breath": "breath_fast",
        "breathing_fast": "breath_fast", "wind_gust": "wind", "gust": "wind", "creak": "creak_1", "shack": "shack_1", "round_start": "round_begins", "round_starts": "round_begins", "new_round": "round_begins", "round_begin": "round_begins", "start_round": "round_begins", "start_of_round": "round_begins",
        "title_page": "title", "practice_cpu_or_quick_match": "practice", "competitive_match": "competition", "competitive": "competition", "end_of_match": "end", "results": "end", "gameplay": "rain", "footsteps": "steps",
        "heart_beat": "heartbeat", "stomp_hatch": "stomp", "pisoton": "stomp"}

def called(file):
    """Which sound a file is, going by its name."""
    n = re.sub(r"^[0-9a-f]{8}-", "", pathlib.Path(file).stem.lower())
    n = re.sub(r"[^a-z0-9]+", "_", re.sub(r"\(\d+\)|mp3cut|\bnet\b|final|loop|copy", " ", n)).strip("_")
    n = re.sub(r"(?<=[a-z])(\d)$", r"_\1", re.sub(r"_0(\d)$", r"_\1", n))
    names = {**{k: k for k in (*ONCE, *LOOP, *SONGS, "steps")}, **ALSO}
    if n in names: return names[n]
    inside = [k for k in names if k in n]
    if inside: return names[max(inside, key=len)]
    near = difflib.get_close_matches(n, names, 1, .75)
    return names[near[0]] if near else None

def cut(a, both=True):
    """Without the silence around it."""
    w = int(.005 * RATE); e = np.sqrt(np.convolve((a ** 2).mean(1), np.ones(w) / w, "same"))
    loud = np.flatnonzero(e > max(e.max() * 10 ** (-42 / 20), 2e-4))
    if not len(loud): raise SystemExit("There is nothing to hear in it")
    lo, hi = max(0, loud[0] - int(.004 * RATE)), min(len(a), loud[-1] + int(.03 * RATE))
    return a[lo:hi if both else len(a)].copy()

def stretch(a, by):
    """Slower or faster, at the same pitch. `by` is how much faster."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(RATE), "-ac", str(a.shape[1]), "-i", "-", "-af", f"atempo={by:.5f}", "-f", "f32le", "-"], input=a.astype("f4").tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(r, "f4").reshape(-1, a.shape[1]).astype(float)

def once(name, a):
    least, most = ONCE[name]; a, said = cut(a), ""
    long = len(a) / RATE
    if least == most and long != most:
        by = min(1.35, max(.8, long / most))                             # more than that sounds wrong
        a, said = stretch(a, by), f"made {'shorter' if by > 1 else 'longer'} to fit {most} s"
        if long / most < .8: said += f", still short: it was {long:.1f} s"
    if len(a) > most * RATE:
        if least != most or long / most > 1.35: said = f"cut from {long:.1f} s to {most} s"
        a = a[:int(most * RATE)]
        k = int(min(.35, most * .2) * RATE); a[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    elif long < least: said = said or f"short: {long:.2f} s"
    k = int(.006 * RATE); a[-k:] *= np.linspace(1, 0, k)[:, None]
    a = a.mean(1)                                                        # it comes from one place in the shack
    return level(a, .85 * SOFT.get(name, 1))[:, None], said

def loop(name, a):
    least, most = LOOP[name]; a, said = cut(a, False), ""
    if len(a) > (most + 2) * RATE: a, said = a[:int((most + 2) * RATE)], f"the first {most} s of {len(a) / RATE:.0f}"
    # the end goes over into the start, moved to where the two are most alike
    soft = int(min(len(a) / RATE * .15, 2.0) * RATE)
    s, _ = shift(a, 0, len(a) - soft, soft // 2) if soft > 4000 else (0, 0)
    s = max(0, s)
    out = a[s:len(a) - soft].copy(); out[:soft] = fade(a[-soft:], a[s:s + soft])
    if len(out) < least * RATE: said = f"short: {len(out) / RATE:.1f} s"
    if name.startswith("breath"): out = out.mean(1, keepdims=True)
    many = int(np.ceil(2 * EDGE * RATE / len(out)))                      # a loop shorter than its own edges goes round more than once
    if many > 1: out = np.concatenate([out] * many)
    out = out * 10 ** ((AIM[name] - loudness(np.concatenate([out] * int(np.ceil(4 * RATE / len(out))), 0))) / 20)
    top = np.abs(out).max()
    if top > .84: out = np.where(np.abs(out) > .6, np.sign(out) * (.6 + .24 * np.tanh((np.abs(out) - .6) / .24)), out)
    return out, said

if __name__ == "__main__":
    unknown, new = [], {}
    for f in sys.argv[1:]:
        name, _, file = f.rpartition("=")
        name = name or called(file)
        if name not in (*ONCE, *LOOP, *SONGS, "steps"): unknown.append(file); continue
        if name in new: print(f"{pathlib.Path(file).name} is a second {name}, left out"); continue
        new[name] = file
        for old in KEPT.glob(f"{name}.*"): old.unlink()
        shutil.copy(file, KEPT / (name + pathlib.Path(file).suffix.lower()))
    lengths = json.loads((OUT / "loops.json").read_text())
    for name in (*ONCE, *LOOP, *SONGS, "steps"):
        found = [*KEPT.glob(f"{name}.*")]
        if not found or (name in ("rain", "steps", *SONGS) and name not in new) or (new and name not in new): continue
        if name == "steps": save(name, steps(load(found[0], 1)), 96); continue
        a, said = (finish(name, song(load(found[0]))), "") if name in SONGS else (once if name in ONCE else loop)(name, load(found[0], 2))
        if name in LOOP or name in SONGS: lengths[name] = len(a) / RATE; save(name, around(a), 128)
        else: save(name, a, 96)
        print(f"{name:13} {len(a) / RATE:5.2f} s  {'from ' + pathlib.Path(new[name]).name if name in new else ''}  {said}", flush=True)
    (OUT / "loops.json").write_text(json.dumps(lengths, indent=1) + "\n")
    left = [n for n in (*ONCE, *LOOP) if not any(KEPT.glob(f"{n}.*")) and (n not in MINE or n in HIS)]
    if left: print("Still missing:", ", ".join(left))
    if unknown: print("I don't know what these are:", ", ".join(unknown))
