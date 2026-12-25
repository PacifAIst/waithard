"""The eight people. Everybody is made by the same formulas with other numbers.
Heads are modelled around the point between the eyes: x to the side, y forward, z up, in centimetres."""
import numpy as np
from clay import *

EYE = (3.3, 6.55, 0.0)                                 # middle of an eyeball
EYE_R = 1.35

PLAIN = dict(size=1.0, skull=1.0, face=1.0, jaw=1.0, chin=1.0, brow=1.0, nose=1.0, nose_wide=1.0, hump=0.0, lips=1.0, mouth=1.0,
             lid=.50, lower=.55, wide=1.0, slant=0.0, hood=1.0, bags=0.0, folds=.3, cheeks=1.0, full=0.0, ears=.95, neck=.98, apple=1.0,
             smirk=.10, lift=.08, brows=1.0, brow_line=0.0, line=0.0, lashes=.5, red=1.0, lipstick=(.84, .58, .58), beard=0.0, grey=0.0,
             freckles=0.0, tone=(.5, .25, .14), hair=(.03, .02, .013), iris=(.07, .03, .012), style="short", seed=1, fine=1.0, soft=1.0, muzzle=1.0, fill=0.0, round=0.0,
             long=1.0, high=1.0, widths=None, move=(), crook=0.0, eyes=1.0, jowl=0.0, double=0.0, glare=0.0, rage=0.0, sneer=0.0, parted=.24, brow_in=0.0, brow_out=0.0,
             bald=0.0, nape=0.0, lids=.38, sinews=1.0, whiskers=None, grime=1.0, cuts=())

def person(**numbers): return {**PLAIN, **numbers}

def woman(**numbers):
    return person(**{**dict(size=.95, face=.96, jaw=.76, chin=.68, brow=.34, nose=.64, nose_wide=.82, fine=.72, soft=.72, muzzle=.90, fill=.95, round=1.0, line=-1.0, lips=1.02, mouth=.84, lid=.59, lower=.47, wide=1.15, hood=.55,
                            folds=.10, ears=.86, neck=.77, apple=0.0, brows=.72, brow_line=.12, lashes=1.0, red=.7, lipstick=(.86, .48, .50)), **numbers})

PEOPLE = {
    # A nod to the author of the game, at his wish.
    "manolo": person(widths=dict(top=1.0, eyes=1.0, cheek=.97, jaw=.95, chin=1.0), nape=3.2, lids=.70, skull=1.02, face=.98, jaw=.98, chin=1.05, brow=1.02, nose=.94, nose_wide=1.10, hump=.08, lips=.90, mouth=.95, lid=.42, hood=1.1,
                     bags=.75, folds=.6, cheeks=.70, soft=.80, brows=1.15, brow_line=-.14, line=-.75, smirk=.18, tone=(.56, .29, .165), hair=(.014, .010, .008),
                     grey=.10, beard=.58, iris=(.050, .020, .009), style="thick", seed=1,
                     cuts=[([(4.4, 7.6, -2.6), (5.6, 6.4, -3.5)], .16)]),
    # Heavy and old: a pear of a face, jowls, a white moustache, and a cold look.
    "haruto": person(widths=dict(top=.98, eyes=1.02, cheek=1.05, jaw=1.17, chin=1.18), long=1.03, high=1.06, jaw=1.0, brow=.80, nose=1.0, nose_wide=1.30, lips=.72, mouth=1.06,
                     eyes=.90, lid=.36, lower=.36, slant=-.06, hood=1.5, bags=1.35, folds=1.6, cheeks=.98, jowl=1.0, double=.75, ears=1.22, neck=1.14, brows=1.25, brow_in=-.42, brow_out=.10,
                     glare=.75, rage=.7, move=[((0, 11, -4.2), 2.0, (0, .35, -.35)), ((2.6, 7.6, -7.4), 1.4, (0, 0, -.42))], tone=(.50, .285, .165), hair=(.36, .345, .32), grey=.75,
                     line=1.7, bald=1.0, nape=2.6, lids=.70, beard=.10, whiskers="moustache", iris=(.03, .015, .008), style="combed", seed=2, cuts=[([(-2.6, 8.7, 5.2), (-1.5, 9.1, 4.2)], .15)]),
    # A blade of a face: long, hollow, a hooked nose, a full beard, furious.
    "tariq": person(widths=dict(top=.95, eyes=.95, cheek=.94, jaw=.86, chin=.86), long=1.13, high=1.02, brow=1.22, nose=1.22, nose_wide=.90, hump=.75, soft=.55, cheeks=.66, eyes=.92, lid=.46,
                    lower=.42, hood=1.4, bags=.45, folds=.9, brows=1.55, brow_line=-.22, brow_in=-.50, brow_out=.28, glare=.9, rage=1.0, parted=.36, neck=.90,
                    move=[((0, 11.4, -4.2), 1.7, (0, .1, -.75)), ((2.3, 7.8, -7.4), 1.4, (0, 0, -.25))], crook=.28, nape=3.2, lids=.70, tone=(.40, .20, .105), hair=(.012, .009, .007), beard=1.0, whiskers="full",
                    iris=(.10, .045, .014), style="curly", line=-.1, seed=3, cuts=[([(3.9, 8.6, 3.6), (3.5, 8.8, 1.0)], .15), ([(0, 10.8, -2.2), (.9, 10.2, -2.6)], .14)]),
    # A block: wide jaw, wide nose, eyes far apart. The only one who enjoys this.
    "teo": person(widths=dict(top=1.0, eyes=1.07, cheek=1.07, jaw=1.13, chin=1.25), long=.95, high=.95, jaw=1.04, chin=1.22, brow=1.18, nose=.80, nose_wide=1.52, lips=1.45, mouth=1.18, eyes=1.02,
                  lid=.52, folds=.35, cheeks=.95, tone=(.215, .092, .044), hair=(.017, .011, .008), beard=.45, line=.2, iris=(.045, .018, .008), lipstick=(.92, .62, .62), smirk=.42, lids=.70, neck=1.10,
                  brow_line=.05, move=[((2.6, 7.6, -7.4), 1.4, (.1, 0, .28))], style="dreads", seed=4, cuts=[([(-1.3, 9.1, -7.7), (-1.6, 8.8, -8.6)], .16)]),
    # Round and full, large eyes, short broad nose, a high forehead.
    "amara": woman(widths=dict(top=1.0, eyes=1.04, cheek=1.03, jaw=1.02, chin=1.04), long=.95, high=1.08, lids=.70, jaw=.80, cheeks=.76, fill=.72, soft=.80, double=.42, nose=.52, nose_wide=1.38, fine=.92, lips=1.45, mouth=.98,
                   eyes=1.10, lid=.66, neck=.98, tone=(.125, .050, .026), hair=(.012, .008, .007), iris=(.03, .013, .007), lipstick=(1.0, .62, .66), line=-.2, style="braids", seed=5, cuts=[([(-5.0, 6.8, 3.4), (-4.6, 7.4, 2.4)], .20)]),
    # A small face with very large eyes that have not closed for days. Hair cut off with a knife.
    "elena": woman(widths=dict(top=1.03, eyes=1.02, cheek=.95, jaw=.95, chin=.86), long=.97, high=1.02, jaw=.77, cheeks=.90, fill=.95, chin=.80, nose=.50, nose_wide=.72, lips=.70, mouth=.86, eyes=1.15,
                   lid=.70, lower=.56, wide=1.10, bags=.60, rage=.25, brow_in=.42, brow_out=-.25, brow_line=.35, brows=.55, ears=1.05, parted=.40, tone=(.70, .47, .38), hair=(.23, .085, .030),
                   iris=(.15, .24, .20), freckles=1.0, red=1.25, line=.1, move=[((0, 10.2, -4.0), 1.6, (0, -.1, .55))], style="crop", seed=6, cuts=[([(.75, 9.6, -5.0), (.80, 9.4, -5.5)], .20), ([(-3.9, 7.6, -3.4), (-5.2, 6.2, -4.2)], .12)]),
    # The pretty one: a soft oval, large almond eyes, full lips, a small smile, and long dark waves.
    "priya": woman(widths=dict(top=1.0, eyes=1.02, cheek=.97, jaw=.93, chin=.86), long=.93, high=.98, lids=.60, jaw=.75, chin=.74, cheeks=.95, fill=1.0, soft=.98, nose=.46, nose_wide=.74, fine=.66, muzzle=.86,
                   lips=1.24, mouth=.90, sinews=0.0, eyes=1.15, lid=.58, lower=.44, wide=1.18, slant=.12, hood=.40, bags=0.0, folds=0.0, ears=.82, neck=.74, brows=.58, brow_line=.20, brow_in=-.05, brow_out=.06, lashes=1.5,
                   red=.8, lipstick=(1.0, .36, .40), smirk=.10, parted=.20, move=[((0, 10.6, -4.0), 1.6, (0, -.05, .28)), ((2.3, 7.7, -7.4), 1.3, (.08, 0, .42))], tone=(.37, .180, .096), hair=(.026, .012, .0075),
                   iris=(.075, .030, .010), style="long", line=-.1, seed=7, grime=.45, cuts=[([(4.2, 7.6, -2.9), (5.2, 6.5, -3.6)], .10)]),
    "ye": woman(face=1.02, jaw=.83, nose=.56, nose_wide=.90, cheeks=1.06, lips=.88, lid=.42, lower=.38, slant=.13, hood=.9, bags=.45, folds=.6, brows=.62,
                tone=(.60, .37, .235), hair=(.014, .011, .010), grey=.42, iris=(.03, .014, .008), style="loose", seed=8, grime=.8, cuts=[([(-3.6, 8.0, -3.0), (-4.6, 7.0, -3.4)], .10)]),
}

# ---------------------------------------------------------------- reshaping

def _smooth(z, at, value):
    """Through all values, without a kink."""
    out = np.full(np.shape(z), float(value[0]))
    for a, b, u, v in zip(at[:-1], at[1:], value[:-1], value[1:]): out = out + (v - u) * step(a, b, z)
    return out

def bend(p, w):
    """From a place on this person's head to the place on the plain head. So one head can become long, wide, pointed or heavy."""
    side, y, z = p
    if w["crook"]: side = side - w["crook"] * bell(length(side, (y - 10.5) * .7, z + 2.6), 2.1)                 # a nose that was broken
    s, x = np.where(side < 0, -1.0, 1.0), np.abs(side)
    low, high = w["long"], w["high"]
    if low != 1: z = np.where(z < -1.4, np.minimum(-1.4 + (z + 1.4) / low, z + 10.6 * (low - 1)) if low > 1 else np.maximum(-1.4 + (z + 1.4) / low, z + 10.6 * (low - 1)), z)
    if high != 1: z = np.where(z > 1.6, 1.6 + (z - 1.6) / high, z)
    if w["widths"]:
        k = w["widths"]
        x = x / _smooth(z, (-17, -11.2, -7.6, -3.2, .3, 6.5), (1.0, k["chin"], k["jaw"], k["cheek"], k["eyes"], k["top"]))
    if w["eyes"] != 1:
        k = 1 + (1 / w["eyes"] - 1) * bell(length(x - EYE[0], (y - 7) * .6, z), 2.9)
        x, z = EYE[0] + (x - EYE[0]) * k, z * k
    for c, wide, by in w["move"]:
        k = bell(length(x - c[0], y - c[1], z - c[2]), wide)
        x, y, z = x - by[0] * k * step(0, 1.5, x), y - by[1] * k, z - by[2] * k
    if w["sneer"]: z = z - w["sneer"] * bell(length(s * x - 1.9, y - 8.4, z + 6.7), 1.25)
    return [s * x, y, z]

def place(p, w):
    """The other way round: where a point of the plain head is on this one."""
    to = [np.atleast_1d(np.asarray(a, float)) for a in p]
    at = [a.copy() for a in to]
    for _ in range(25):
        now = bend(at, w)
        at = [a + .8 * (t - n) for a, t, n in zip(at, to, now)]
    return at

# ---------------------------------------------------------------- the head

def opening(x, z, w):
    """The almond between the lids: above zero outside of it."""
    u = (x - EYE[0] - .03) / (1.55 * w["wide"])
    s = np.maximum(1 - u * u, 0)
    top = w["lid"] * s ** .62 * (1 + .10 * u) + (.05 + w["slant"]) * u
    top = top - w["glare"] * w["lid"] * .62 * step(.75, -.7, u)              # the inner half pressed down by anger
    low = -w["lower"] * s ** .80 * (1 - .12 * u) + (.05 + w["slant"]) * u
    return np.maximum(np.maximum(z - top, low - z), (np.abs(u) - 1) * 1.5)

def ear(x, y, z, w):
    s = w["ears"]
    a, b, n = np.array([.52, -.854, 0]), np.array([.05, -.16, .986]), np.array([.854, .52, .06])
    X, Y, Z = x - 6.75, y - .1, z + 1.35
    q = [(a[0] * X + a[1] * Y + a[2] * Z) / s, (b[0] * X + b[1] * Y + b[2] * Z) / s, (n[0] * X + n[1] * Y + n[2] * Z) / s]
    rim = [(.55, .15), (.15, 1.0), (.35, 2.2), (1.15, 3.0), (2.2, 2.95), (3.0, 2.15), (3.22, .95), (2.98, -.4), (2.35, -1.6), (1.65, -2.45), (.95, -2.95), (.45, -2.6)]
    d = egg(q, (1.6, .15, -.05), (1.6, 2.95, .24))
    d = join(d, cord(q, [(i, j, .16) for i, j in rim], [.2, .28, .3, .3, .3, .3, .28, .27, .27, .3, .36, .34]), .22)
    d = join(d, egg(q, (.95, -2.55, .05), (.68, .75, .34)), .3)
    d = join(d, cord(q, [(1.75, 2.05, .22), (2.2, 1.1, .3), (2.1, -.2, .3), (1.55, -1.15, .28), (.95, -1.5, .25)], [.2, .26, .27, .25, .22]), .25)
    d = cut(d, egg(q, (1.15, -.05, .52), (.88, 1.15, .78)), .2)
    d = cut(d, cord(q, [(1.1, 2.35, .42), (2.1, 2.3, .42), (2.68, 1.3, .42), (2.55, -.2, .42)], .22), .15)
    d = join(d, ball(q, (.32, -.42, .25), .36), .3)
    return join(d, egg(q, (.9, 0, -.75), (1.1, 2.1, .75)), .6) * s

def mouth_line(x, w): return -7.33 + .05 * np.cos(x * 3.2)

def mouth(x, y, z, w):
    """The hollow behind the lips, and the slit between them. Below zero inside."""
    m = w["mouth"]
    u = x / (2.42 * m)
    high = w["parted"] * np.sqrt(np.maximum(1 - u * u, 0)) + .02
    slit = np.maximum(np.maximum(np.abs(z - mouth_line(x, w)) - high, (np.abs(u) - 1) * 1.5), 6.4 - y)
    return np.minimum(slit, egg([x, y, z], (0, 6.0, -7.45), (2.75 * m, 2.45, 1.75)))

def teeth(p, w, upper):
    """One row, from the plain head's directions."""
    x, y, z = bend(p, w)
    m = .55 + .45 * w["mouth"]
    r = length(x / (2.25 * m), (y - 4.9) / 2.75, 0 * z)
    each = np.arctan2(x / 2.25, (y - 4.9) / 2.75) * 5.2
    gap = np.abs(((each + (0 if upper else .5)) % 1) - .5) * 2                   # 1 between two teeth
    wall = np.abs(r - 1) * 2.4 - .30 + .10 * step(.72, 1, gap)
    edge = -7.62 if upper else -7.50
    uneven = .10 * np.sin(np.floor(each + (0 if upper else .5)) * 12.9 + w["seed"])
    d = np.maximum(wall, (edge + uneven - z) if upper else (z - edge - uneven))
    return np.maximum(np.maximum(d, (z + 5.9) if upper else (-9.2 - z)), 4.9 - y), gap

def head(p, w): return _head(bend(p, w), w)

def _head(p, w):
    side, y, z = p
    x = np.abs(side)
    # one corner of the mouth and one brow sit higher: nobody is the same on both sides
    z = z - w["smirk"] * step(.4, 2.8, side) * bell(z + 7.4, 1.7) * step(3, 6, y)
    z = z - w["lift"] * step(-.5, -3.0, side) * bell(z - 2.6, 1.3) * step(3, 6, y)
    q = [x, y, z]
    d = egg(q, (0, -1.0, 3.3), (7.55 * w["skull"], 9.4, 7.7))
    d = join(d, egg(q, (0, 2.7, 3.1), (6.4 * w["skull"], 6.2, 5.5)), 2.5)
    d = join(d, egg(q, (0, 2.3, -3.4), (6.1 * w["face"], 6.2, 7.2)), 2.5)
    # jaw, chin, cheeks
    j = w["jaw"]
    d = join(d, cord(q, [(5.95 * j, -.4, -2.4), (5.1 * j, .5, -7.6), (1.9 * j, 6.9, -10.9)], [1.1, 1.28, 1.35]), 2.0)
    d = join(d, egg(q, (0, 2.8, -9.8), (4.4 * j, 5.3, 1.8)), 1.8)
    d = join(d, egg(q, (0, 7.1, -10.7), (2.45 * w["chin"], 2.05 * w["chin"], 1.7)), 1.5)
    d = join(d, egg(q, (4.7, 4.95, -2.2), (2.25, 2.3, 1.45), axes(-32)), 1.6)
    d = join(d, limb(q, (5.6, 4.0, -2.1), (6.9, -.2, -1.2), .95, .75), 1.5)
    d = join(d, egg(q, (5.0 * j, 2.3, -5.4), (1.75 * w["soft"], 2.9 * w["soft"], 3.3)), 1.6)
    c = w["cheeks"]
    d = join(d, egg(q, (3.8, 5.7, -5.1), (2.5 * c, 2.45 * c, 2.9)), 1.6)
    if w["fill"]:                                      # soft where a tired man is hollow
        d = join(d, egg(q, (3.15, 3.7, -7.6), (2.2 * w["fill"], 3.1 * w["fill"], 2.5)), 2.6)
    if w["full"]:
        d = join(d, egg(q, (3.9 + .7 * w["full"], 4.6, -6.4), (2.3, 2.9, 2.9)), 2.0)
    if w["jowl"]:                                      # hangs over the edge of the jaw
        g = w["jowl"]
        d = join(d, egg(q, (4.35, 4.7, -9.2), (1.5 + .6 * g, 2.2 + .5 * g, 1.7 + .6 * g)), 1.5)
    if w["double"]:
        g = w["double"]
        d = join(d, egg(q, (0, 2.6 + .9 * g, -12.6), (4.2 + .8 * g, 4.0 + .5 * g, 1.6 + .9 * g)), 1.3)
    d = join(d, egg(q, (0, 6.0, -7.0), (3.35 * w["muzzle"], 3.0 * w["muzzle"], 3.0)), 1.5)
    # brow and the hollow of the eye
    b = w["brow"]
    d = join(d, cord(q, [(1.0, 8.35, 2.1), (3.3, 8.0, 2.65), (5.4, 6.1, 2.0)], [.92 * b, .92 * b, .75 * b]), 1.3)
    d = cut(d, egg(q, (3.35, 9.75, -.05), (2.35, 2.5, 1.45)), 1.3)
    # nose
    n = w["nose"]
    d = join(d, cord(q, [(0, 8.05, .85), (0, 8.1 + 1.65 * n + w["hump"], -1.3), (0, 8.1 + 2.85 * n, -3.45)], [.52 * w["fine"], .66 * w["fine"], .84 * w["fine"]]), .6)
    d = join(d, egg(q, (.80 * w["fine"], 8.95, -3.1), (.98 * w["fine"], 1.75 * n, 2.0)), .9)
    d = join(d, ball(q, (0, 8.1 + 3.05 * n, -3.85), .92 * w["fine"]), .5)
    nw = w["nose_wide"]
    d = join(d, egg(q, (1.22 * nw, 9.70 - .5 * (1 - n), -4.30), (.70 * nw, 1.15, .74)), .62)
    d = join(d, limb(q, (0, 9.3, -4.95), (0, 8.1 + 2.7 * n, -4.70), .32, .36), .3)
    d = cut(d, egg(q, (.70 * nw, 10.25 - 1.6 * (1 - n), -4.98), (.36 * nw, .72, .36), axes(18)), .16)
    # lids: a skin over the ball, and the almond cut out of it
    d = join(d, egg(q, (EYE[0], EYE[1], 0), (1.92, 1.57, 1.52)), w["lids"])
    h = w["hood"]
    d = join(d, cord(q, [(1.85, 7.75, 1.05), (3.3, 8.0, 1.32), (5.05, 6.85, .62)], [.34 * h, .40 * h, .42 * h]), .8 * w["lids"])
    if w["bags"]:
        d = join(d, cord(q, [(2.05, 7.75, -1.12), (3.35, 7.92, -1.52), (4.75, 6.95, -1.12)], [.22, .36, .26]), .55)
    d = cut(d, np.maximum(opening(x, z, w), 6.3 - y), .07)
    # lips
    m, l = w["mouth"], w["lips"]
    d = join(d, cord(q, [(0, 9.12, -6.98), (.95 * m, 9.0, -6.84), (2.62 * m, 7.62, -7.34)], [.47 * l, .48 * l, .14]), .35)
    d = join(d, cord(q, [(0, 9.0, -7.82), (1.2 * m, 8.68, -7.76), (2.55 * m, 7.6, -7.40)], [.62 * l, .54 * l, .14]), .35)
    if w["whiskers"] == "full":                        # a solid mass, the single hairs only break its edge
        d = join(d, egg(q, (0, 6.4, -11.9), (4.2, 3.4, 3.2)), 1.6)
        edge = step(.4, -2.4, z + 5.75 - np.clip(8.2 - y, 0, 8) * .60)
        d = d - full_beard(x, y, z, w) * (.10 + .90 * edge) * (.62 + .30 * step(-7, -11, z) + .16 * cloud(side * 1.5, y * 1.5, z * .55, 77))
    d = cut(d, mouth(x, y, z, w), .10)
    d = join(d, ear(x, y, z, w), .5)
    # neck
    k = w["neck"]
    d = join(d, limb(q, (0, -2.1, -8.5), (0, -5.0, -23), 5.6 * k, 6.3 * k), 1.6)
    if w["sinews"]: d = join(d, limb(q, (5.3, -2.4, -5.5), (1.7, 1.2, -20), .95, .85), 1.6)
    if w["apple"]:
        d = join(d, egg(q, (0, 2.2, -14.4), (.9, 1.05, 1.3)), 1.4)
    lifted = z - w["brow_line"]
    d = d - .13 * w["brows"] * step(.45, .0, cord([x, 0 * y, lifted], brow_path(w), 0.0)) * step(4, 6, y)
    return d + lines(q, side, w)

def lines(q, side, w):
    """Folds and furrows: above zero goes into the skin."""
    x, y, z = q
    front = step(4, 7, y)
    o = 0
    m = w["mouth"]
    o = o + .16 * bell(z - mouth_line(x, w), .12) * step(3.0 * m, 2.7 * m, x) * step(2.2 * m, 2.5 * m, x) * front         # the corners of the mouth
    o = o + .10 * bell(x, .30) * step(-6.6, -6.2, z) * step(-4.9, -5.4, z) * front                     # below the nose
    o = o + .16 * bell(z + 9.15 + .06 * x * x, .42) * step(2.4, 1.2, x) * front                        # above the chin
    f = w["folds"]
    fold = cord(q, [(1.95, 9.2, -4.0), (2.75, 8.7, -5.4), (3.35, 7.9, -7.0), (3.35, 7.5, -8.3)], 0.0)
    o = o + .17 * f * bell(fold, .30)                                                                   # nose to mouth
    ala = cord(q, [(1.25, 10.2, -3.45), (2.1, 9.6, -3.75), (2.3, 9.0, -4.5)], 0.0)
    o = o + .09 * w["fine"] * bell(ala, .20)
    if w["bags"]:
        t = cord(q, [(1.75, 8.3, -1.25), (3.1, 8.25, -2.12), (4.95, 7.0, -1.75)], 0.0)
        o = o + .13 * w["bags"] * bell(t, .26)
    for i, h in enumerate((4.3, 5.5, 6.6)):                                                             # forehead
        o = o + .055 * f * bell(z - h - .35 * np.cos(x * .55) - .1 * np.sin(side * 1.3 + i), .16) * step(5.2, 2.5, x) * front
    o = o + .07 * f * bell(x - .55 - .05 * z, .17) * step(1.0, 1.7, z) * step(3.6, 2.6, z) * front       # between the brows
    if w["rage"]:                                                                                       # brows pushed together, nose drawn up
        g = w["rage"]
        o = o + .17 * g * bell(x - .72 - .10 * (z - 2.4), .20) * step(.7, 1.5, z) * step(4.4, 3.0, z) * front
        o = o + .10 * g * bell(z - .55 + .45 * x, .15) * step(1.5, .9, x) * front
        for a in (-.75, -1.25): o = o + .09 * g * bell(z - a + .55 * (x - .8), .13) * step(.35, .7, x) * step(1.7, 1.2, x) * front
        o = o + .10 * g * bell(z - 3.55 - .30 * x, .20) * step(3.4, 1.6, x) * front
    for a in (-.45, 0.0, .5):                                                                           # beside the eye
        o = o + .05 * f * bell(z - .1 - a * (x - 4.7), .10) * step(5.0, 5.35, x) * step(6.6, 5.8, x)
    return o

# ---------------------------------------------------------------- skin and hair

BROW = [(1.15, 0, 1.72), (2.5, 0, 2.02), (4.1, 0, 2.22), (5.5, 0, 1.70)]          # seen from the front

def brow_path(w): return [(x, 0, z + a * w["brow_in"] + c * w["brow_out"]) for (x, _, z), a, c in zip(BROW, (1, .55, 0, 0), (0, .1, .7, 1))]

# where the hair begins: height for each direction, 0 is the forehead and 180 the back of the head
LINE = ((0, 7.3), (18, 7.7), (33, 8.3), (45, 6.9), (53, 4.4), (60, 1.6), (66, -1.2), (73, -3.0), (82, -2.8), (90, 1.2), (106, 1.8), (116, -1.5), (126, -5.0), (142, -8.3), (180, -9.2))

def scalp(p, w): return _scalp(bend(p, w), w)

def _scalp(p, w):
    x, y, z = p
    turn = np.degrees(np.arctan2(np.abs(x), y))
    return z - np.interp(turn, [a for a, _ in LINE], [b for _, b in LINE]) - w["line"] * step(60, 30, turn) + w["round"] * (1.25 * bell(turn - 33, 15) + .45 * bell(turn - 52, 9)) - w["bald"] * 2.2 * bell(turn - 36, 13) - w["nape"] * step(98, 122, turn)

def full_beard(x, y, z, w):
    """Where a grown beard covers the skin: cheeks, upper lip, chin, and what hangs below it."""
    line_ = -5.75 + np.clip(8.2 - y, 0, 8) * .60
    g = step(.45, -.45, z - line_) * step(-1.6, -.2, y) * step(-19, -17.5, z)
    g = g * (1 - step(-11.8, -13.2, z) * step(5.2, 3.2, y))                                  # not down the throat
    m, l = w["mouth"], w["lips"]
    lips = np.minimum(cord([x, y, z], [(0, 9.12, -6.98), (.95 * m, 9.0, -6.88), (2.5 * m, 7.8, -7.34)], [.42 * l, .42 * l, .1]), cord([x, y, z], [(0, 9.0, -7.80), (1.2 * m, 8.68, -7.76), (2.5 * m, 7.8, -7.40)], [.60 * l, .52 * l, .1]))
    return g * step(.02, .20, lips) * step(.0, .25, mouth(x, y, z, w))

def beard(p, w):
    x, y, z = np.abs(p[0]), p[1], p[2]
    line_ = -5.9 + np.clip(7.8 - y, 0, 7) * .52
    grows = step(.6, -.9, z - line_) * step(-15.5, -12, z) * step(-2.4, -.6, y)
    grows = grows * (1 - .8 * bell(cord([x, y, z], [(1.3, 9.3, -9.1), (2.4, 8.6, -8.6)], 0.0), .5))      # thin beside the chin
    m = w["mouth"]
    lips = np.minimum(cord([x, y, z], [(0, 9.12, -6.95), (.95 * m, 9.0, -6.84), (2.7 * m, 7.62, -7.34)], [.5 * w["lips"], .5 * w["lips"], .1]),
                      cord([x, y, z], [(0, 9.0, -7.85), (1.2 * m, 8.68, -7.8), (2.6 * m, 7.6, -7.40)], [.66 * w["lips"], .56 * w["lips"], .1]))
    return grows * step(.05, .28, lips), step(.10, -.06, lips) * step(5, 7, y)

def skin(p, w):
    """Colour of the skin (light, not screen values) and how rough it is."""
    side, y, z = p = bend(p, w)
    x = np.abs(side)
    q = [x, y, z]
    def mix(c, to, k): return c * (1 - k[:, None]) + np.asarray(to) * k[:, None]
    tone = np.array(w["tone"])
    big, small = clouds(side * .32, y * .32, z * .32, 3, 1), clouds(side * 2.2, y * 2.2, z * 2.2, 4, 5)
    c = tone * (1 + .13 * big + .16 * small)[:, None]
    red = w["red"] * np.maximum.reduce([.60 * bell(ball(q, (0, 11.6, -4.0), 0), 2.1), .34 * bell(ball(q, (4.7, 7.0, -3.6), 0), 2.6), .5 * step(6.9, 7.7, x) * step(-6, -4, z),
                             .30 * bell(ball(q, (3.3, 8.1, .9), 0), 1.4), .22 * bell(ball(q, (0, 8.9, -10.6), 0), 1.8)])
    c = mix(c, tone * [1.02, .62, .62], np.clip(red * (1 + .5 * small), 0, 1))
    c = mix(c, tone * [.52, .42, .50], .40 * w["bags"] * bell(cord(q, [(1.9, 8.0, -.95), (3.3, 8.2, -1.35), (4.8, 7.1, -.95)], 0.0), .62))
    grows, lips = beard(p, w)
    c = mix(c, tone * np.array(w["lipstick"]), .8 * lips)
    shifted = z - w["smirk"] * step(.4, 2.8, side) * bell(z + 7.4, 1.7) * step(3, 6, y)
    c = mix(c, [.040, .006, .005], step(.28, .10, mouth(x, y, shifted, w)) * step(8.95, 8.45, y + .10 * x * x))                    # inside the mouth
    deep = np.clip(lines(q, side, w), 0, .3)
    c = c * (1 - .85 * deep)[:, None]
    c = mix(c, [.018, .008, .006], .85 * step(.14, .02, np.abs(opening(x, z, w))) * step(6.8, 7.4, y) * step(-.1, .15, z))      # roots of the lashes
    dots = step(-.05, .45, cloud(side * 11, y * 11, z * 11, 9))
    hair = np.array(w["hair"])
    old = step(.25, .6, cloud(side * 9, y * 9, z * 9, 12)) * w["grey"] * 1.6
    c = mix(c, tone * [.40, .42, .52], w["beard"] * .55 * grows)
    c = mix(c, hair * 1.6 + np.array([.20, .19, .18]) * np.clip(old, 0, 1)[:, None], np.clip(w["beard"] * grows * dots * .95, 0, 1))
    if w["whiskers"] == "full":
        thick = step(.0, .16, full_beard(x, y, shifted, w))
        strand = clouds(side * 4.5, y * 4.5, z * 1.1, 3, 78)
        c = mix(c, hair * (.75 + .9 * step(-.5, .7, strand))[:, None], thick)
    lifted = z - w["brow_line"] - w["lift"] * step(-.5, -3.0, side) * bell(z - 2.6, 1.3) * step(3, 6, y)
    brow = cord([x, 0 * y, lifted], brow_path(w), [.30, .38, .32, .10]) + .10 * (1 - w["brows"])
    hairs = cloud(side * 5 + z * 2, y * 3, z * 9 - x * 4.0, 15)
    c = mix(c, hair * 1.1 + tone * .12, .80 * step(.22, -.20, brow + .12 * hairs) * step(4, 6, y))       # the hairs themselves are ribbons
    if w["freckles"]:
        spots = step(.42, .62, cloud(side * 4.2, y * 4.2, z * 4.2, 40)) * np.clip(bell(ball(q, (2.6, 9.0, -2.2), 0), 3.4) * 1.2 + .15, 0, 1)
        c = mix(c, tone * [.62, .42, .34], .6 * w["freckles"] * spots)
    g = scalp(p, w) + .30 * clouds(side * 1.3, y * 1.3, z * 1.3, 3, 20)
    short = clouds(side * 5, y * 5 + z * 2, z * 1.6 - y * .6, 3, 30)
    c = mix(c, hair * (.75 + .6 * short)[:, None], .95 * step(-.15, .75, g + .25 * short))
    ash = step(.0, .55, clouds(side * .24, y * .24, z * .24, 4, 60) + .25 * clouds(side * 1.6, y * 1.6, z * 1.6, 3, 61)) * step(.6, -.3, g)
    c = mix(c, [.050, .036, .024], .42 * w["grime"] * ash)
    for i, (points, wide) in enumerate(w["cuts"]):
        d = cord([side, y, z], points, 0.0)
        edge = clouds(side * 2.5, y * 2.5, z * 2.5, 2, 62 + i)
        c = mix(c, tone * [1.0, .45, .42], .6 * bell(d, wide * 3.2))
        c = mix(c, [.075, .004, .003], .95 * step(wide, wide * .35, d + wide * .6 * edge))
        low = points[-1]
        run = step(.16 + .08 * edge, .04, np.abs(side - low[0] - .10 * np.sin(z * 1.3))) * step(low[2] + .1, low[2] - .2, z) * step(low[2] - 3.4, low[2] - 2.6, z + .8 * edge) * step(4, 6, y)
        c = mix(c, [.095, .005, .004], .85 * run)
    rough = .52 - .12 * red - .10 * lips + .10 * grows + .06 * small
    return np.clip(c, 0, 1), np.clip(rough, .25, .9)
