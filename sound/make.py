"""Makes the sounds of the game from the recordings in sound/originals: python sound/make.py, needs ffmpeg and numpy.

The songs are 16 bars long and say the same thing twice, so the way from the end back to the start is taken from the
middle, where the song itself goes from one half to the other. Every loop is written with a bit of itself before and
behind. Whatever silence MP3 adds in front, the page can loop any stretch of the right length and it fits.
"""
import json, pathlib, subprocess, sys
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / "web" / "sounds"
RATE = 44100
EDGE = 1.0                                                              # seconds of the loop that are there twice, on both ends
LOUD = {"title": -16, "practice": -16, "competition": -16, "end": -16, "rain": -26}     # LUFS, so that no song jumps out

def load(name, channels=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(name), "-map", "0:a", "-f", "f32le", "-ac", str(channels), "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4").reshape(-1, channels).astype(float)

def save(name, a, kbps):
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", str(a.shape[1]), "-i", "-", "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", f"{kbps}k", str(OUT / f"{name}.mp3")],
                   input=a.astype("f4").tobytes(), check=True)

def loudness(a):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(RATE), "-ac", str(a.shape[1]), "-i", "-", "-af", "ebur128", "-f", "null", "-"], input=a.astype("f4").tobytes(), capture_output=True).stderr.decode()
    return float(r.rsplit("I:", 1)[1].split("LUFS")[0])

def fade(a, b):
    """From a to b, without a dip or a bump in loudness, however alike the two are."""
    k = np.linspace(0, 1, len(a))[:, None]
    k = k * k * (3 - 2 * k)
    like = np.clip((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum() + 1e-12), 0, 1)
    p, q = np.cos(k * np.pi / 2), np.sin(k * np.pi / 2)
    return (a * p + b * q) / np.sqrt(1 + 2 * p * q * like)

def shift(a, at, to, wide, most=.012):
    """By how many samples the sound around `at` has to move to lie on the sound around `to`."""
    m = a.mean(1)
    want, best = m[to:to + wide], (-2, 0)
    for s in range(-int(most * RATE), int(most * RATE) + 1):
        if at + s < 0 or at + s + wide > len(m): continue
        have = m[at + s:at + s + wide]
        best = max(best, ((want * have).sum() / np.sqrt((want ** 2).sum() * (have ** 2).sum() + 1e-12), s))
    return best[1], best[0]

def song(a):
    n, half = len(a), len(a) // 2
    away, back, soft = int(.300 * RATE), int(.250 * RATE), int(.120 * RATE)     # leave before the last drum, return after the first
    s1, like1 = shift(a, half - away, n - away, soft)
    s2, like2 = shift(a, half + back, back, soft)
    out = a.copy()
    # one piece of the middle for both sides of the seam. The two shifts are shared out over its length
    length = away + back + soft
    at = np.arange(length) + half - away + np.linspace(s1, s2, length)
    piece = np.stack([np.interp(at, np.arange(n), a[:, c]) for c in range(a.shape[1])], 1)
    out[n - away:] = piece[:away]
    out[:back + soft] = piece[away:]
    out[n - away:n - away + soft] = fade(a[n - away:n - away + soft], piece[:soft])
    out[back:back + soft] = fade(piece[away + back:], a[back:back + soft])
    print(f"   bridge: shifted {s1 / RATE * 1000:+.1f} and {s2 / RATE * 1000:+.1f} ms, alike {like1:.2f} and {like2:.2f}")
    return out

def rain(a):
    """The steadiest minute. Rain has no beat, so a long fade is all it needs."""
    a, soft = a[int(122.5 * RATE):int(179.5 * RATE)], int(5 * RATE)
    out = a[:-soft].copy()
    out[:soft] = fade(a[-soft:], a[:soft])
    return out

def around(a): e = int(EDGE * RATE); return np.concatenate([a[-e:], a, a[:e]])

def steps(a, many=16, room=.5):
    """Single steps instead of a loop: the game plays one whenever a foot comes down, and never the same twice."""
    m = np.abs(a[:, 0]); w = int(.010 * RATE)
    e = np.sqrt(np.convolve(m * m, np.ones(w) / w, "same"))
    gap, peaks = int(.17 * RATE), []
    for i in range(gap, len(e) - gap, 50):
        if e[i] >= e[i - gap:i + gap:50].max(): peaks.append(i)
    found = []
    for i, p in enumerate(peaks[1:-1], 1):
        lo = p - int(.055 * RATE)
        hi = min(p + int(.30 * RATE), peaks[i + 1] - int(.060 * RATE))
        one = a[lo:hi].copy()
        one[:int(.012 * RATE)] *= np.linspace(0, 1, int(.012 * RATE))[:, None] ** 2
        k = int(.080 * RATE); one[-k:] *= np.linspace(1, 0, k)[:, None] ** 2
        found.append((np.sqrt((one ** 2).mean()), one))
    found.sort(key=lambda x: -x[0])
    found = found[:many]                                                 # the clearest ones, the quiet ones are mostly leaves
    out = np.zeros((int(many * room * RATE), 1))
    for i, (r, one) in enumerate(found):
        at = int(i * room * RATE)
        out[at:at + len(one)] = one * (.055 / r) ** .8                   # nearly the same loudness, but not quite
    out *= min(1, .89 / np.abs(out).max())
    print(f"steps: {len(peaks)} in the recording, {len(found)} kept, peak {np.abs(out).max():.2f}")
    return out

def finish(name, a):
    a = a * 10 ** ((LOUD[name] - loudness(a)) / 20)
    top = np.abs(a).max()
    if top > .84: a = np.where(np.abs(a) > .6, np.sign(a) * (.6 + .24 * np.tanh((np.abs(a) - .6) / .24)), a)     # MP3 needs some room above
    return a

if __name__ == "__main__":
    kept = {}
    for name in ("title", "practice", "competition", "end"):
        a = finish(name, song(load(HERE / "originals" / f"{name}.wav")))
        kept[name] = a
        save(name, around(a), 128)
        print(name, len(a) / RATE, "s")
    if (HERE / "originals" / "rain.mp3").exists():
        a = finish("rain", rain(load(HERE / "originals" / "rain.mp3")))
        save("rain", around(a), 128)
        print("rain", len(a) / RATE, "s")
        save("steps", steps(load(HERE / "originals" / "steps.mp3", 1)), 96)
