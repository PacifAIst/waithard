"""Makes every sound effect of the game out of nothing: python sound/effects.py [name …], needs ffmpeg and numpy.
Iron is a set of ringing tones, wood a shorter one, wind is noise, and the eight voices are a throat made of harmonics."""
import sys
import numpy as np
from make import OUT, RATE, fade, save

rng = np.random.default_rng(3)
T = lambda s: np.arange(int(s * RATE)) / RATE

# ---------------------------------------------------------------- tools

def noise(s): return rng.normal(size=int(s * RATE))

def band(a, low, high, soft=.35):
    """Keeps what lies between two pitches."""
    f = np.fft.rfftfreq(len(a), 1 / RATE) + 1e-6
    g = 1 / (1 + (low / f) ** (2 / soft)) / (1 + (f / high) ** (2 / soft))
    return np.fft.irfft(np.fft.rfft(a) * np.sqrt(g), len(a))

def moving(a, pitch, wide):
    """A band whose pitch moves. `pitch` has one value for each sample."""
    out, low, mid = np.zeros(len(a)), 0.0, 0.0
    f = 2 * np.sin(np.pi * np.minimum(pitch, RATE / 6.5) / RATE)
    q = np.broadcast_to(wide, a.shape)
    for i in range(len(a)):
        low += f[i] * mid
        high = a[i] - low - q[i] * mid
        mid += f[i] * high
        out[i] = mid
    return out

def ring(s, tones, seed=0):
    """What a struck thing does: (pitch, loudness, seconds until it is quiet)."""
    t, r = T(s), np.random.default_rng(seed)
    return sum(a * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-6.9 * t / d) for f, a, d in tones)

def plate(low, many, long_, seed, bright=.6, spread=1.5):
    """The tones of a piece of sheet iron: many, and none of them in tune."""
    r = np.random.default_rng(seed)
    f = low * (1 + np.arange(many) * spread * r.uniform(.55, 1.2, many)) ** 1.08
    return [(x, bright ** (i * .28) * r.uniform(.4, 1), long_ * (low / x) ** .45 * r.uniform(.6, 1.2)) for i, x in enumerate(f) if x < 15000]

def hit(s, attack, tail, low, high):
    t = T(s)
    return band(noise(s), low, high) * np.minimum(t / attack, 1) * np.exp(-6.9 * t / tail)

def thud(s, start, end, tail):
    t = T(s)
    return np.sin(2 * np.pi * np.cumsum(end + (start - end) * np.exp(-t * 28)) / RATE) * np.exp(-6.9 * t / tail) * np.minimum(t / .002, 1)

def room(a, much=.25, tail=.45, low=180, high=4200, s=None):
    """The shack around it: short, dull, wooden."""
    s = s or tail
    r = np.random.default_rng(12)
    t = T(tail)
    echo = band(r.normal(size=len(t)), low, high) * np.exp(-6.9 * t / tail) * np.minimum(t / .006, 1)
    for at, k in ((.011, 3), (.017, 2.4), (.026, 1.8), (.039, 1.3)): echo[int(at * RATE)] += k * 8
    echo /= np.sqrt((echo ** 2).sum())
    n = len(a) + int(s * RATE)
    return np.concatenate([a, np.zeros(n - len(a))]) + much * np.fft.irfft(np.fft.rfft(a, 2 * n) * np.fft.rfft(echo, 2 * n))[:n]

def put(out, a, at, k=1.0):
    i = int(at * RATE)
    n = min(len(a), len(out) - i)
    if n > 0: out[i:i + n] += k * a[:n]
    return out

def env(s, *points):
    x, y = zip(*points)
    return np.interp(T(s), x, y)

def drift(s, speed, seed=0):
    """Slow chance between -1 and 1."""
    r = np.random.default_rng(seed)
    n = int(s * speed) + 3
    y = r.uniform(-1, 1, n)
    x = T(s) * speed
    i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u)
    return y[i] * (1 - u) + y[i + 1] * u

def scrape(s, pitch, tones, force, seed=0, rough=.35):
    """Two dry things that slip and stick: pushes at an uneven rhythm, and what they set ringing."""
    r = np.random.default_rng(seed)
    n = int(s * RATE)
    phase = np.cumsum(pitch * (1 + rough * drift(s, 34, seed + 1) + rough * .5 * drift(s, 170, seed + 2)) / RATE)
    push = np.zeros(n)
    at = np.flatnonzero(np.diff(np.floor(phase)) > 0)
    push[at] = r.uniform(.5, 1, len(at)) * force[at]
    push = np.convolve(push, np.hanning(9), "same") + band(r.normal(size=n), 900, 7000) * force * .010
    body = ring(.35, tones, seed)
    return np.fft.irfft(np.fft.rfft(push, 2 * n) * np.fft.rfft(body, 2 * n))[:n]

def level(a, top=.80):
    a = a - a.mean()
    # The first thousandth of a second is far louder than the rest. Without this, one would hear a tick and no iron
    loud = np.sqrt(np.convolve(a * a, np.ones(882) / 882, "same")).max()
    a = np.tanh(a / (3.0 * loud))
    a = a / (np.abs(a).max() + 1e-9)
    k = int(.004 * RATE); a[-k * 5:] *= np.linspace(1, 0, k * 5)
    return a * top

# ---------------------------------------------------------------- the hatch

IRON = plate(142, 26, 1.6, 4, .72)
HINGE = [(311, 1, .10), (523, .8, .12), (847, .9, .10), (1290, .7, .08), (1874, .6, .07), (2630, .45, .05), (3790, .25, .04)]

def hatch_open():
    """3 seconds, as long as the opening: the bolt, the groan of the hinges that gets higher, and the lid falls back."""
    s = 3.0
    out = np.zeros(int((s + 1.2) * RATE))
    put(out, hit(.12, .0005, .05, 600, 9000), 0, .5); put(out, ring(.5, plate(420, 12, .28, 9)), .004, .28)
    put(out, hit(.10, .0005, .04, 900, 9000), .13, .35); put(out, ring(.4, plate(610, 10, .20, 10)), .134, .20)
    long_ = s - .25
    t = T(long_) / long_
    pitch = 26 + 62 * t ** 1.3 + 16 * np.sin(2 * np.pi * (1.1 * t + 2.1 * t * t))
    force = env(long_, (0, 0), (.10, .8), (.55, .5), (.75, .95), (1.35, .55), (1.6, 1), (2.2, .75), (2.55, 1), (long_, 0))
    groan = scrape(long_, pitch, HINGE, force, 21)
    low = scrape(long_, pitch * .5, [(96, 1, .30), (143, .9, .26), (211, .8, .22), (330, .5, .16)], force, 22)
    squeal = moving(noise(long_) * force ** 2, 900 + 760 * t + 190 * np.sin(2 * np.pi * 3.1 * t + 4 * t * t), .035)
    n = lambda a: a / np.abs(a).max()
    put(out, n(groan) * .62 + n(low) * .55 + n(squeal) * .13, .22)
    put(out, ring(1.2, IRON), s - .06, .16); put(out, thud(.5, 150, 62, .30), s - .06, .55); put(out, hit(.2, .001, .08, 200, 5000), s - .06, .30)
    return room(out, .30, .55)

def hatch_slam():
    s = 1.9
    out = np.zeros(int(s * RATE))
    put(out, thud(.7, 190, 44, .42), 0, 1.0); put(out, hit(.25, .0004, .07, 150, 9000), 0, .85)
    put(out, ring(s, IRON), 0, .30); put(out, ring(s, plate(97, 14, 1.9, 6, .8)), 0, .26)
    put(out, hit(.15, .0004, .05, 300, 8000), .085, .28); put(out, ring(.7, plate(350, 12, .4, 7)), .085, .12)          # it bounces once
    put(out, hit(.10, .0004, .03, 900, 9000), .15, .12)
    return np.tanh(room(out, .42, .8) * 1.5)

VOWEL = {"a": (760, 1220, 2600, 3500), "e": (480, 1850, 2600, 3500), "i": (300, 2250, 3000, 3600), "o": (520, 920, 2500, 3400), "u": (330, 820, 2350, 3300), "@": (560, 1450, 2500, 3500), "ae": (700, 1650, 2500, 3500)}

def hatch_spirit(s=12.0):
    """While it stands open: far voices from below. Every tone fits into the loop a whole number of times."""
    t, out = T(s), 0
    whole = lambda f: round(f * s) / s
    r = np.random.default_rng(8)
    n = len(t)
    for note, loud, vowel in ((110, .55, "u"), (164.8, .5, "o"), (220, .6, "u"), (261.6, .42, "a"), (329.6, .34, "o"), (493.9, .16, "u"), (659.3, .10, "a")):
        for voice in range(3):
            f0 = whole(note * 2 ** (r.uniform(-9, 9) / 1200))
            slow, at = r.integers(1, 4), r.uniform(0, 6.28)
            swell = .55 + .45 * np.sin(2 * np.pi * slow * t / s + at)
            wave = .0035 * np.sin(2 * np.pi * whole(r.uniform(3.8, 5.2)) * t + r.uniform(0, 6.28)) * f0
            phase = 2 * np.pi * f0 * t + wave / whole(4.5) * 1.0
            tone = 0
            for h in range(1, int(4200 / f0) + 1):
                f = f0 * h
                a = sum(g / (1 + ((f - v) / w) ** 2) for v, w, g in zip(VOWEL[vowel], (90, 110, 150, 200), (1, .5, .12, .04))) * h ** -.95
                tone = tone + a * np.sin(h * phase + r.uniform(0, 6.28))
            out = out + loud * swell * tone
    air = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * np.exp(-((np.log(np.fft.rfftfreq(n, 1 / RATE) + 1) - np.log(900)) / .55) ** 2), n)       # noise from a circle fits too
    out = out / np.abs(out).max() + .10 * air / air.std() * (.6 + .4 * np.sin(2 * np.pi * 2 * t / s))
    tail = 3.0                                                              # a large, cold room below, also around the seam
    e = r.normal(size=n) * np.exp(-6.9 * t / tail) * (t < tail * 1.2)
    f = np.fft.rfftfreq(n, 1 / RATE)
    wet = np.fft.irfft(np.fft.rfft(out) * np.fft.rfft(e) / (1 + (f / 2600) ** 2), n)
    return .45 * out / np.abs(out).max() + .75 * wet / np.abs(wet).max()

def jump_in():
    """Someone falls down the shaft."""
    s = 1.3
    t = T(s)
    whoosh = moving(noise(s), 1500 * np.exp(-t * 2.2) + 160, .5) * env(s, (0, 0), (.10, 1), (.5, .5), (s, 0))
    out = .8 * whoosh / np.abs(whoosh).max()
    put(out, thud(.4, 110, 48, .3), .82, .6); put(out, hit(.2, .002, .10, 100, 1800), .82, .3)
    return room(out, .75, 1.3, 120, 2600)

# ---------------------------------------------------------------- the locker

TIN = plate(255, 24, .55, 14, .78)

def locker_open():
    out = np.zeros(int(1.15 * RATE))
    put(out, hit(.08, .0004, .025, 900, 10000), 0, .6); put(out, ring(.5, plate(820, 10, .16, 15)), 0, .20); put(out, ring(.5, TIN), .02, .10)
    t = T(.72) / .72
    sq = scrape(.72, 48 + 70 * t + 25 * np.sin(9 * t), [(720, 1, .05), (1180, .9, .05), (1960, .7, .04), (2870, .5, .03)], env(.72, (0, 0), (.08, .9), (.4, .45), (.6, .8), (.72, 0)), 31)
    put(out, sq / np.abs(sq).max(), .12, .42)
    put(out, ring(.4, TIN), .84, .15); put(out, hit(.1, .001, .05, 200, 4000), .84, .22)
    return room(out, .25, .35)

def locker_close():
    out = np.zeros(int(1.0 * RATE))
    put(out, hit(.15, .0004, .05, 200, 9000), .03, .8); put(out, ring(.9, plate(205, 24, 1.1, 14, .80)), .03, 1.1); put(out, thud(.3, 210, 95, .20), .03, .9)
    put(out, hit(.06, .0003, .02, 1200, 10000), .10, .35); put(out, ring(.3, plate(900, 8, .12, 16)), .10, .10)
    return room(out, .32, .45)

# ---------------------------------------------------------------- things that fly and hurt

def whoosh(s, low, high, wide=.55, at=.4):
    t = T(s) / s
    a = moving(noise(s), low + (high - low) * np.exp(-((t - at) / .28) ** 2), wide)
    return a * np.exp(-((t - at) / .24) ** 2)

def throw(): return whoosh(.34, 350, 2300)
def grab():
    out = np.zeros(int(.55 * RATE)); w = whoosh(.22, 400, 1500); put(out, w / np.abs(w).max(), 0, .4)
    put(out, thud(.2, 150, 80, .12), .15, .7); put(out, hit(.25, .002, .11, 300, 3800), .15, .55)
    c = band(noise(.3), 1200, 6500) * env(.3, (0, 0), (.02, 1), (.08, .3), (.13, .9), (.3, 0)); put(out, c / np.abs(c).max(), .17, .30)
    return room(out, .15, .25)
def grab_missed(): return whoosh(.30, 300, 1250, .7, .45)

def snow_hit():
    out = np.zeros(int(.6 * RATE))
    put(out, thud(.15, 230, 110, .08), 0, .55); put(out, hit(.3, .001, .09, 400, 6000), 0, .9)
    for i in range(26): put(out, hit(.03, .0005, rng.uniform(.008, .02), 1500, 9000), .02 + abs(rng.normal()) * .10, .26 * rng.uniform(.3, 1))
    return room(out, .12, .2)

def ball_hit():
    out = np.zeros(int(.7 * RATE))
    put(out, thud(.3, 260, 118, .17), 0, 1); put(out, ring(.35, [(236, .5, .16), (472, .35, .11), (1010, .28, .13), (1650, .16, .08), (2480, .10, .06)]), 0, .7); put(out, hit(.08, .0005, .03, 400, 5000), 0, .4)
    return room(out, .22, .35)

def ball_bounce():
    out = np.zeros(int(.5 * RATE))
    put(out, thud(.25, 190, 92, .14), 0, 1); put(out, ring(.3, [(205, .4, .14), (930, .16, .10), (1540, .08, .06)]), 0, .8); put(out, ring(.2, [(140, .6, .10), (310, .4, .07)]), 0, .5)
    return room(out, .3, .4)

def sweep():
    out = np.zeros(int(.8 * RATE))
    for at, k in ((0, .8), (.10, 1)): w = whoosh(.28, 900, 4200, .9); put(out, w / np.abs(w).max(), at, .5 * k)
    put(out, thud(.35, 130, 52, .24), .32, 1); put(out, ring(.3, [(118, .7, .14), (243, .5, .09), (415, .3, .06)]), .32, .6); put(out, hit(.15, .001, .06, 200, 3000), .32, .4)
    return room(out, .3, .4)

def shotgun():
    s = 1.4
    out = np.zeros(int(s * RATE))
    put(out, hit(.05, .0001, .012, 1500, 16000), 0, 1.6); put(out, hit(.6, .0002, .16, 60, 5200), 0, 1.7); put(out, hit(1.2, .001, .65, 40, 900), 0, .9)
    put(out, thud(.8, 160, 33, .5), 0, 1.6); put(out, ring(.5, plate(520, 10, .2, 17)), .002, .05)
    return np.tanh(room(out, .85, 1.5, 70, 3500) * 1.7)

def shotgun_bursts():
    s = 1.6
    out = np.zeros(int(s * RATE))
    put(out, hit(.05, .0001, .02, 1500, 16000), 0, 1.4); put(out, hit(.8, .0002, .30, 80, 7000), 0, 1.5); put(out, thud(.7, 130, 38, .45), 0, 1.2)
    put(out, ring(1.4, plate(330, 24, 1.0, 18, .85)), 0, .30)
    for i in range(16): put(out, ring(.3, plate(rng.uniform(900, 2600), 6, .16, 40 + i)), .15 + rng.uniform(0, .9), .09 * rng.uniform(.3, 1))
    return np.tanh(room(out, .7, 1.2, 80, 5000) * 1.6)

def shotgun_there():
    """The slide, back and forth. Everybody knows what it means."""
    out = np.zeros(int(.8 * RATE))
    for at, low in ((0, 700), (.21, 560)):
        put(out, band(noise(.09), 1400, 8000) * env(.09, (0, .1), (.07, 1), (.09, 0)), at, .10); put(out, hit(.09, .0004, .03, 500, 9000), at + .08, .8); put(out, ring(.3, plate(low, 12, .14, int(low))), at + .08, .26); put(out, thud(.1, 240, 130, .05), at + .08, .4)
    return room(out, .25, .4)

def body_hit():
    """Whatever it was, it hurt."""
    out = np.zeros(int(.5 * RATE))
    put(out, thud(.3, 175, 58, .18), 0, 1); put(out, hit(.2, .0008, .06, 180, 3500), 0, .75); put(out, hit(.06, .0003, .015, 1200, 9000), 0, .35)
    return np.tanh(room(out, .14, .22) * 1.3)

# ---------------------------------------------------------------- body and shack

def heartbeat():
    out = np.zeros(int(.75 * RATE))
    for at, k, f in ((0, 1, 62), (.24, .72, 74)): put(out, thud(.28, f * 1.7, f * .72, .20), at, k); put(out, thud(.2, f * 3.6, f * 2.5, .12), at, .38 * k); put(out, band(noise(.06), 60, 420) * env(.06, (0, 0), (.008, 1), (.06, 0)), at, .10 * k)
    return band(out, 28, 900)

def breath(s, into, fast):
    t = T(s) / s
    a = noise(s)
    f = 1.25 if into else 1.0
    a = sum(k * band(a, v * f * .86, v * f * 1.16, .22) for v, k in ((620, 1.0), (1350, .8), (2500, .5), (3900, .22)))
    return a * np.sin(np.pi * np.clip(t, 0, 1) ** (.75 if into else .5)) ** (1.3 if fast else 1.7)
def breath_calm(): out = np.zeros(int(3.4 * RATE)); put(out, breath(1.25, True, False), 0, .7); put(out, breath(1.7, False, False), 1.45, 1); return out
def breath_fast(): out = np.zeros(int(1.0 * RATE)); put(out, breath(.40, True, True), 0, .9); put(out, breath(.50, False, True), .44, 1); return out

def plank(seed, s, low, high, tones):
    t = T(s) / s
    r = np.random.default_rng(seed)
    f = low + (high - low) * t ** r.uniform(.6, 1.6) + (high - low) * .3 * np.sin(2 * np.pi * r.uniform(.5, 1.4) * t + r.uniform(0, 6))
    p = env(s, (0, 0), (.05, .9), (s * .4, r.uniform(.3, .6)), (s * .75, 1), (s, 0))
    return room(scrape(s, np.abs(f) + 12, tones, p, seed, .45), .28, .4)
def creak_1(): return plank(51, .62, 34, 88, [(287, 1, .06), (512, .9, .05), (934, .7, .04), (1610, .35, .03)])
def creak_2(): return plank(52, .50, 92, 41, [(236, 1, .07), (447, .9, .05), (781, .7, .04), (1390, .3, .03)])
def creak_3(): return plank(53, .72, 28, 61, [(342, 1, .05), (603, .9, .05), (1120, .6, .03), (1950, .3, .02)])
def creak_4(): return plank(54, .56, 58, 122, [(264, 1, .06), (568, .8, .05), (1015, .7, .04), (1730, .35, .03)])
def shack_1(): return plank(61, 1.5, 9, 22, [(143, 1, .12), (262, .9, .09), (431, .6, .07), (760, .3, .04)])
def shack_2(): return plank(62, 1.1, 24, 12, [(118, 1, .14), (221, .9, .10), (388, .6, .07), (690, .25, .04)])

def lamp_wild():
    """A bulb with a loose contact."""
    s = 4.0
    t = T(s)
    hum = sum(np.sin(2 * np.pi * 100 * h * t + h) * h ** -.8 for h in (1, 2, 3, 4, 6, 8, 11, 14))
    on = (np.sin((s - t) * 2 * np.pi * 2.5) <= 0) * (.7 + .3 * drift(s, 20, 5))
    out = band(hum * np.convolve(on, np.ones(200) / 200, "same"), 90, 5000) * .10
    for i in range(20):
        at = i * .2
        for _ in range(3): put(out, hit(.03, .0002, rng.uniform(.004, .012), 1800, 12000), at + rng.uniform(0, .035), rng.uniform(.3, 1))
        put(out, ring(.12, [(2100, .5, .05), (3400, .4, .04), (5200, .3, .03)], i), at, .18)
    return room(out, .15, .3)

def wind(s=8.0):
    """A gust through the cracks. It fits its own beginning."""
    n = int(s * RATE); t = T(s)
    r = np.random.default_rng(71)
    f = np.fft.rfftfreq(n, 1 / RATE)
    out = 0
    for mid, wide, loud, turns, at in ((210, .8, 1, 1, 0), (480, .35, .7, 2, 1.3), (760, .16, .42, 3, 2.2), (1130, .11, .26, 2, 4.0), (2600, .7, .16, 3, .7)):
        a = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * np.exp(-(np.log((f + 1) / mid) / wide) ** 2), n)
        out = out + loud * a / a.std() * (.55 + .45 * np.sin(2 * np.pi * turns * t / s + at))
    return out

# ---------------------------------------------------------------- signs: things that tell you something

def bell(s, f, k=1.0): return k * ring(s, [(f, 1, s * .9), (f * 2.0, .45, s * .6), (f * 3.01, .22, s * .4), (f * 4.2, .12, s * .25), (f * 5.43, .07, s * .16)], int(f)) * np.minimum(T(s) / .002, 1)

def power_up():
    out = np.zeros(int(1.2 * RATE))
    for at, f in ((0, 659.3), (.085, 987.8), (.17, 1318.5)): put(out, bell(.9, f), at, .7)
    air = band(noise(.8), 5000, 13000) * env(.8, (0, 0), (.18, 1), (.8, 0)) ; put(out, air / np.abs(air).max(), .05, .10)
    return room(out, .20, .6, 400, 7000)

def item_there():
    """Something appeared on the floor, somewhere."""
    out = np.zeros(int(.9 * RATE))
    put(out, bell(.8, 523.3), 0, .5); put(out, bell(.7, 784), .11, .42)
    return room(out, .35, .8, 300, 5000)

def score():
    out = np.zeros(int(1.5 * RATE))
    for at, f in ((0, 392), (.10, 523.3), (.20, 659.3), (.32, 784)): put(out, bell(1.1, f), at, .6)
    put(out, thud(.4, 120, 65, .3), 0, .5)
    return room(out, .3, .8, 200, 6000)

def escaped():
    out = np.zeros(int(2.4 * RATE))
    rise = moving(noise(.7), 300 * 9 ** (T(.7) / .7), .4) * env(.7, (0, 0), (.62, 1), (.7, 0)); put(out, rise / np.abs(rise).max(), 0, .4)
    for f, k in ((196, .7), (293.7, .6), (392, .6), (587.3, .45), (784, .3)): put(out, bell(1.7, f), .62, k)
    put(out, thud(.8, 120, 40, .6), .62, 1)
    return room(out, .4, 1.2, 150, 6000)

def splash(good):
    """The results come in: a breath backwards, a blow, and what stays in the air."""
    s, at = 3.6, .85
    out = np.zeros(int(s * RATE))
    back = band(noise(at), 300, 7000) * (T(at) / at) ** 3.2; put(out, back / np.abs(back).max(), 0, .45)
    put(out, thud(1.4, 150, 31, 1.1), at, 1.5); put(out, hit(1.0, .0004, .35, 60, 4500), at, .9); put(out, ring(2.5, plate(88, 18, 2.6, 81, .8)), at, .20)
    notes = (130.8, 196, 261.6, 329.6, 392, 523.3) if good else (110, 155.6, 220, 261.6, 311.1)
    pad = 0
    t = T(s - at)
    for i, f in enumerate(notes):
        for d in (-.12, .13): pad = pad + sum(np.sin(2 * np.pi * (f + d) * h * t + i + h) * h ** -1.7 for h in range(1, 7 if good else 5)) / len(notes)
    pad *= env(s - at, (0, 0), (.05, 1), (1.0, .55), (s - at, 0)); put(out, pad / np.abs(pad).max(), at, .55)
    if good:
        for i, f in enumerate((1046.5, 1318.5, 1568, 2093)): put(out, bell(1.2, f), at + .16 + i * .09, .16)
    return np.tanh(room(out, .35, 1.6, 90, 5000) * 1.1)
def splash_won(): return splash(True)
def splash_lost(): return splash(False)

def round_begins():
    """An old clock strikes once."""
    out = np.zeros(int(2.8 * RATE))
    put(out, ring(2.7, [(147, .9, 2.6), (220.7, .6, 2.0), (294.6, .8, 2.2), (441, .5, 1.5), (623, .35, 1.0), (893, .2, .7), (1240, .12, .4)], 3), 0, .7); put(out, hit(.05, .0005, .02, 500, 5000), 0, .4)
    return room(out, .3, 1.0, 100, 4000)

# the page. Small sounds of wood and iron, so that the menu belongs to the shack
def click():
    out = np.zeros(int(.12 * RATE)); put(out, ring(.09, [(1180, .8, .07), (2240, .5, .045), (560, .6, .09)]), 0, 1); put(out, hit(.02, .0002, .006, 1500, 9000), 0, .5); return out
def hover():
    out = np.zeros(int(.07 * RATE)); put(out, ring(.06, [(1750, .6, .05), (2900, .3, .03)]), 0, 1); return out
def back():
    out = np.zeros(int(.16 * RATE)); put(out, ring(.12, [(690, .9, .09), (1310, .4, .06), (340, .6, .11)]), 0, 1); put(out, hit(.02, .0002, .008, 700, 6000), 0, .4); return out
def chosen():
    """A bolt goes home: person, perk or ready."""
    out = np.zeros(int(.45 * RATE)); put(out, hit(.05, .0003, .015, 900, 9000), 0, .5); put(out, ring(.35, plate(480, 10, .22, 91)), .0, .35); put(out, thud(.12, 210, 120, .07), .055, .8); put(out, ring(.3, plate(640, 8, .16, 92)), .055, .3); return room(out, .15, .3)
def no():
    out = np.zeros(int(.35 * RATE))
    for at in (0, .11): put(out, thud(.12, 150, 104, .08), at, 1); put(out, ring(.1, [(208, .5, .06), (311, .3, .04)]), at, .6)
    return out
def rival_there():
    """Two knocks on the door, and one more: the other one has come."""
    out = np.zeros(int(1.1 * RATE))
    for at, k in ((0, .8), (.17, .75), (.44, 1)): put(out, ring(.3, [(172, 1, .10), (318, .8, .07), (547, .5, .05), (890, .25, .03)]), at, .8 * k); put(out, hit(.05, .0004, .02, 200, 4000), at, .5 * k); put(out, thud(.15, 140, 88, .09), at, .6 * k)
    return room(out, .4, .5)
def message():
    out = np.zeros(int(.4 * RATE)); put(out, bell(.3, 880), 0, .5); put(out, bell(.3, 1174.7), .06, .4); return out
def countdown():
    out = np.zeros(int(.3 * RATE)); put(out, ring(.25, [(820, .8, .07), (1640, .4, .04), (410, .5, .09)]), 0, 1); put(out, hit(.02, .0002, .006, 1500, 9000), 0, .4); return room(out, .2, .3)

# ---------------------------------------------------------------- eight voices

# pitch, length of the throat (1 is a man), roughness, breath, and two cries: vowels with their times, how the pitch runs, seconds
VOICES = {
    "manolo": (172, 1.00, .30, .16, [("a a i i", (0, .45, .75, 1), (1.0, 1.32, .86), .46), ("a a @", (0, .6, 1), (1.18, 1.0, .72), .34)]),
    "haruto": (138, .97, .55, .26, [("@ u u", (0, .5, 1), (1.1, 1.0, .78), .38), ("i a a e", (0, .25, .7, 1), (1.0, 1.25, .80), .50)]),
    "tariq": (150, .95, .42, .20, [("a a a", (0, .6, 1), (.95, 1.18, .70), .52), ("o a @", (0, .4, 1), (1.2, .98, .76), .36)]),
    "teo": (196, 1.02, .22, .15, [("a a i", (0, .5, 1), (1.05, 1.38, 1.05), .42), ("u u o", (0, .5, 1), (1.25, 1.0, .74), .33)]),
    "amara": (262, 1.12, .20, .17, [("a a u u", (0, .4, .8, 1), (1.05, 1.22, .78), .50), ("@ @ u", (0, .55, 1), (1.15, .96, .74), .36)]),
    "elena": (372, 1.20, .10, .22, [("a a a", (0, .5, 1), (1.05, 1.30, .92), .36), ("ae o u", (0, .5, 1), (1.22, 1.05, .80), .40)]),
    "priya": (318, 1.16, .12, .20, [("a a a @", (0, .35, .75, 1), (.92, 1.28, .84), .48), ("u u @", (0, .5, 1), (1.28, 1.05, .78), .34)]),
    "ye": (344, 1.18, .15, .16, [("a i a a", (0, .30, .55, 1), (1.0, 1.36, .82), .56), ("e e i", (0, .55, 1), (1.24, 1.08, .86), .32)]),
}

def ouch(name, which):
    f0, short, rough, air, cries = VOICES[name]
    vowels, at, bend, s = cries[which]
    seed = list(VOICES).index(name) * 10 + which
    r = np.random.default_rng(seed)
    t = T(s); u = t / s
    k = np.interp(u, [0, .32, 1], bend)
    pitch = f0 * k * (1 + .010 * drift(s, 60, seed) + .018 * drift(s, 14, seed + 1)) * (1 + .05 * np.exp(-u * 18))
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    v = np.array([VOWEL[x] for x in vowels.split()]) * short
    F = [np.interp(u, at, v[:, i]) * (1.06 if i == 0 else 1) for i in range(4)]                       # a shout opens the mouth wider
    loud = env(s, (0, 0), (.018, 1), (s * .45, .9), (s * .8, .45), (s, 0))
    push = np.clip(loud * 1.1, .2, 1)
    def throat(f): return sum(g / (1 + ((f - c) / w) ** 2) for c, w, g in zip(F, (95 * short, 115 * short, 160 * short, 230 * short), (1.0, .80, .42, .26)))
    out = 0
    for h in range(1, int(7500 / (f0 * k.min())) + 1):
        f = h * pitch
        slope = h ** (-1.05 + .45 * push)                                    # louder is brighter
        out = out + slope * throat(f) * np.sin(h * phase + .7 * h ** .5) * (f < 9000)
    crackle = 1 + rough * .8 * drift(s, f0 * .5, seed + 3) * (0.4 + .6 * u)                       # a hoarse voice trembles at half its pitch
    out = out * crackle
    n = r.normal(size=len(t))
    hiss = sum(g * moving(n, np.asarray(c, float), .22) for c, g in zip(F[:3], (.5, .7, .5)))
    out = out / np.abs(out).max() + air * hiss / np.abs(hiss).max() * (.6 + .8 * np.exp(-u * 14) + .7 * u)
    out = out * loud
    end = np.zeros(int((s + .16) * RATE)); put(end, out, 0)
    if which == 0 and name == "amara": c = band(r.normal(size=int(.12 * RATE)), 2300, 6500) * env(.12, (0, 0), (.02, 1), (.12, 0)); put(end, c / np.abs(c).max(), s - .03, .22)       # ouCH
    tired = band(r.normal(size=int(.15 * RATE)), 700, 3200) * env(.15, (0, 0), (.03, 1), (.15, 0)); put(end, tired / np.abs(tired).max(), s - .02, .05)
    return room(np.tanh(end * 1.25), .10, .22, 250, 4500)

# ---------------------------------------------------------------- all of them

EFFECTS = {f.__name__: f for f in (hatch_open, hatch_slam, jump_in, locker_open, locker_close, throw, grab, grab_missed, snow_hit, ball_hit, ball_bounce, sweep, shotgun, shotgun_bursts, shotgun_there, body_hit,
           heartbeat, breath_calm, breath_fast, creak_1, creak_2, creak_3, creak_4, shack_1, shack_2, lamp_wild, power_up, item_there, score, escaped, splash_won, splash_lost, round_begins, click, hover, back, chosen, no, rival_there, message, countdown)}
for who in VOICES:
    for i in (0, 1): EFFECTS[f"ouch_{who}_{i + 1}"] = lambda who=who, i=i: ouch(who, i)
LOOPS = {"hatch_spirit": hatch_spirit, "wind": wind}                           # with a second more on both sides, like the songs
SOFT = dict(hover=.25, click=.5, back=.5, message=.45, breath_calm=.35, breath_fast=.45, countdown=.5, grab_missed=.5, throw=.6, item_there=.5, shack_1=.4, shack_2=.4, no=.6, lamp_wild=.6)

if __name__ == "__main__":
    want = sys.argv[1:] or [*EFFECTS, *LOOPS]
    for name in want:
        if name in LOOPS:
            a = LOOPS[name](); a = a / np.abs(a).max() * .7
            a = np.concatenate([a[-RATE:], a, a[:RATE]])
            save(name, np.stack([a, np.roll(a, 311)], 1) if name == "hatch_spirit" else a[:, None], 96)
        else:
            a = level(EFFECTS[name](), .85 * SOFT.get(name, 1))
            last = np.flatnonzero(np.abs(a) > .0012)[-1]
            a = a[:last + 1]; k = min(len(a), 400); a[-k:] *= np.linspace(1, 0, k)
            save(name, a[:, None], 96)
        print(f"{name:16} {len(a) / RATE:5.2f} s", flush=True)
