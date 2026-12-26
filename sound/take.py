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
ONCE = {"hatch_open": (2, 2), "hatch_pops": (.2, 1.2), "hatch_slam": (.6, 2.5), "jump_in": (.6, 2.5), "escaped": (1, 4), "locker_open": (.2, .7), "locker_close": (.2, 2),
        "creak_1": (.15, 1.2), "creak_2": (.15, 1.2), "creak_3": (.15, 1.2), "creak_4": (.15, 1.2), "shack_1": (.5, 3), "shack_2": (.5, 3), "wind": (1.5, 4.4), "round_begins": (.3, 4), "jump_grabbed": (.3, 3), "round_lost": (.3, 4), "1983": (.3, 2.5), "bell": (.5, 4)}
FROM = {"rain": 197, "hatch_open": 1.05, "wind": .5}                                       # seconds to leave out: the steadiest minute of the rain, the slow start of the lid, and a gust that is there at once
HIS = [*ONCE]                                                           # what sound/LIST.md asks him for
ONCE |= {n: (.02, 4) for n in EFFECTS if n not in ONCE}                       # and any other one that he makes himself
MINE = [*EFFECTS]                                                       # these exist without him
SONGS = ("title", "practice", "competition", "end")
LOOP = {"hatch_spirit": (6, 20), "breath_calm": (2, 6), "breath_fast": (.8, 4), "rain": (20, 60)}
# how loud each one is at its loudest, as ears hear it (LUFS over 0.4 seconds). What matters most is loudest
LOUDEST = {"hatch_open": -15, "hatch_pops": -14, "hatch_slam": -12, "jump_in": -16, "jump_grabbed": -14, "escaped": -13, "locker_open": -16, "locker_close": -14, "round_begins": -14, "round_lost": -14, "wind": -16, "1983": -15, "bell": -13,
           "creak_1": -19, "creak_2": -19, "creak_3": -19, "creak_4": -19, "shack_1": -23, "shack_2": -23}
AIM = {"hatch_spirit": -22, "breath_calm": -22, "breath_fast": -20, "rain": LOUD["rain"]}     # LUFS
ALSO = {"hatch_opens": "hatch_open", "hatch_opening": "hatch_open", "hatch_pop": "hatch_pops", "hatch_auto": "hatch_pops", "spirit": "hatch_spirit", "hatch_close": "hatch_slam", "slam": "hatch_slam", "jump": "jump_in",
        "escape": "escaped", "locker_shut": "locker_close", "locker_slam": "locker_close", "calm_breath": "breath_calm", "breathing_calm": "breath_calm", "breath_slow": "breath_calm", "fast_breath": "breath_fast",
        "breathing_fast": "breath_fast", "wind_gust": "wind", "gust": "wind", "creak": "creak_1", "shack": "shack_1", "round_start": "round_begins", "round_starts": "round_begins", "new_round": "round_begins", "round_begin": "round_begins", "start_round": "round_begins", "start_of_round": "round_begins",
        "title_page": "title", "practice_cpu_or_quick_match": "practice", "competitive_match": "competition", "competitive": "competition", "end_of_match": "end", "results": "end", "gameplay": "rain", "footsteps": "steps",
        "heart_beat": "heartbeat", "stomp_hatch": "stomp", "pisoton": "stomp", "loser": "round_lost", "lost_round": "round_lost", "alert": "1983", "warning": "1983", "bells": "bell", "church_bell": "bell"}

def called(file):
    """Which sound a file is, going by its name."""
    n = re.sub(r"^[0-9a-f]{8}-", "", pathlib.Path(file).stem.lower())
    n = re.sub(r"[^a-z0-9]+", "_", re.sub(r"\(\d+\)|mp3cut|\bnet\b|final|loop|copy", " ", n)).strip("_")
    n = re.sub(r"(?<=[a-z])(\d)$", r"_\1", re.sub(r"_0(\d)$", r"_\1", n))
    names = {**{k: k for k in (*ONCE, *LOOP, *SONGS, "steps", "locker")}, **ALSO}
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

def parts(a):
    """Two sounds in one file, with silence between them: the locker opens, and shuts."""
    w = int(.02 * RATE); e = np.sqrt(np.convolve((a ** 2).mean(1), np.ones(w) / w, "same"))
    quiet = np.concatenate([[0], (e < e.max() * 10 ** (-42 / 20)).astype(int), [0]])
    gaps = [(b - s, s, b) for s, b in zip(np.flatnonzero(np.diff(quiet) == 1), np.flatnonzero(np.diff(quiet) == -1)) if s > 0 and b < len(a)]
    _, s, b = max(gaps)
    return a[:s], a[b:]

def bright(a, low):
    """Without the rumble below `low`, which would eat up all the loudness."""
    f = np.fft.rfftfreq(len(a), 1 / RATE)[:, None]
    return np.fft.irfft(np.fft.rfft(a, axis=0) / np.sqrt(1 + (low / np.maximum(f, 1e-3)) ** 8), len(a), axis=0)

def breaths(a, every=1.8):
    """Out and in again, from one single breath. The way in is shorter, higher and softer."""
    a = cut(a).mean(1, keepdims=True); k = int(.05 * RATE)
    a[:k] *= np.linspace(0, 1, k)[:, None]; a[-k:] *= np.linspace(1, 0, k)[:, None]
    n = int(len(a) / 1.18); back = np.interp(np.arange(n) * 1.18, np.arange(len(a)), a[:, 0])[:, None]
    out = np.zeros((int(2 * every * RATE), 1)); out[:len(a)] = a; at = int(every * RATE); out[at:at + n] = back * .55
    return out

def loudest(a):
    a = np.concatenate([a, np.zeros((RATE, a.shape[1]))])
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(RATE), "-ac", str(a.shape[1]), "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=a.astype("f4").tobytes(), capture_output=True).stderr.decode()
    return max(float(m) for m in re.findall(r" M:\s*(-?[\d.]+)", r))

def limit(a, soft=.66, top=.94):
    """Rounds off what is louder than MP3 can hold."""
    return np.where(np.abs(a) > soft, np.sign(a) * (soft + (top - soft) * np.tanh((np.abs(a) - soft) / (top - soft))), a)

def once(name, a):
    least, most = ONCE[name]; a, said = cut(bright(a, 45)), ""           # what no speaker plays only takes the room
    long = len(a) / RATE
    if least == most and long > most: a, said = stretch(a, min(1.35, long / most)), f"made shorter to fit {most} s"     # more than that sounds wrong
    if len(a) > most * RATE:
        if least != most or long / most > 1.35: said = f"cut from {long:.1f} s to {most} s"
        a = a[:int(most * RATE)]
        k = int(min(.35, most * .2) * RATE); a[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
    elif long < least: said = said or f"short: {long:.2f} s"
    k = int(.012 * RATE); a[:k // 6] *= np.linspace(0, 1, k // 6)[:, None]; a[-k:] *= np.linspace(1, 0, k)[:, None]
    a = a.mean(1)                                                        # it comes from one place in the shack
    a = level(a, .85)[:, None]
    for _ in range(3):                                                   # what gets soft edges gets a little quieter, so look again
        a = limit(a * 10 ** ((LOUDEST.get(name, -18) - loudest(a)) / 20))
    return a, said

def loop(name, a):
    least, most = LOOP[name]; said = ""
    if name == "rain": a = bright(a, 110)
    if name == "breath_calm" and len(a) < least * RATE: a, whole = breaths(a), True
    else: a, whole = cut(a, False), False
    if len(a) > (most + 2) * RATE: a, said = a[:int((most + 2) * RATE)], f"the first {most} s of {len(a) / RATE:.0f}"
    # the end goes over into the start, moved to where the two are most alike
    soft = int(min(len(a) / RATE * .15, 2.0) * RATE)
    s, _ = shift(a, 0, len(a) - soft, soft // 2) if soft > 4000 else (0, 0)
    s = max(0, s)
    if whole: out = a                                                    # it ends in silence, so it fits already
    else: out = a[s:len(a) - soft].copy(); out[:soft] = fade(a[-soft:], a[s:s + soft])
    if len(out) < least * RATE: said = f"short: {len(out) / RATE:.1f} s"
    if name.startswith("breath"): out = out.mean(1, keepdims=True)
    many = int(np.ceil(2 * EDGE * RATE / len(out)))                      # a loop shorter than its own edges goes round more than once
    if many > 1: out = np.concatenate([out] * many)
    out = out * 10 ** ((AIM[name] - loudness(np.concatenate([out] * int(np.ceil(4 * RATE / len(out))), 0))) / 20)
    return limit(out), said

if __name__ == "__main__":
    unknown, new = [], {}
    for f in sys.argv[1:]:
        name, _, file = f.rpartition("=")
        name = name or called(file)
        if name not in (*ONCE, *LOOP, *SONGS, "steps", "locker"): unknown.append(file); continue
        if name in new: print(f"{pathlib.Path(file).name} is a second {name}, left out"); continue
        new[name] = file
        for old in KEPT.glob(f"{name}.*"): old.unlink()
        shutil.copy(file, KEPT / (name + pathlib.Path(file).suffix.lower()))
    both = [*KEPT.glob("locker.*")]
    if both:                                                             # the user keeps both in one file
        for half, name in zip(parts(load(both[0], 2)), ("locker_open", "locker_close")):
            a, said = once(name, half); save(name, a, 96); print(f"{name:13} {len(a) / RATE:5.2f} s  from {both[0].name}  {said}")
    lengths = json.loads((OUT / "loops.json").read_text())
    for name in (*ONCE, *LOOP, *SONGS, "steps"):
        found = [*KEPT.glob(f"{name}.*")]
        if not found or (name in ("steps", *SONGS) and name not in new) or (new and name not in new): continue
        if name == "steps": save(name, steps(load(found[0], 1)), 96); continue
        raw = load(found[0], 2)[int(FROM.get(name, 0) * RATE):]
        a, said = (finish(name, song(raw)), "") if name in SONGS else (once if name in ONCE else loop)(name, raw)
        if name in LOOP or name in SONGS: lengths[name] = len(a) / RATE; save(name, around(a), 128)
        else: save(name, a, 96)
        print(f"{name:13} {len(a) / RATE:5.2f} s  {'from ' + pathlib.Path(new[name]).name if name in new else ''}  {said}", flush=True)
    (OUT / "loops.json").write_text(json.dumps(lengths, indent=1) + "\n")
    left = [n for n in (*ONCE, *LOOP) if not any(KEPT.glob(f"{n}.*")) and (n not in MINE or n in HIS) and not (both and n.startswith("locker"))]
    if left: print("Still missing:", ", ".join(left))
    if unknown: print("I don't know what these are:", ", ".join(unknown))
