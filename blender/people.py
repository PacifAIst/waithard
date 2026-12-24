"""The eight people. Everybody is made by the same formulas with other numbers.
Heads are modelled around the point between the eyes: x to the side, y forward, z up, in centimetres."""
import numpy as np
from clay import *

EYE = (3.3, 6.55, 0.0)                                 # middle of an eyeball
EYE_R = 1.35

PLAIN = dict(size=1.0, skull=1.0, face=1.0, jaw=1.0, chin=1.0, brow=1.0, nose=1.0, nose_wide=1.0, hump=0.0, lips=1.0, mouth=1.0,
             lid=.50, lower=.55, wide=1.0, slant=0.0, hood=1.0, bags=0.0, folds=.3, cheeks=1.0, full=0.0, ears=.95, neck=.98, apple=1.0,
             smirk=.10, lift=.08, brows=1.0, brow_line=0.0, line=0.0, lashes=.5, red=1.0, lipstick=(.84, .58, .58), beard=0.0, grey=0.0,
             freckles=0.0, tone=(.5, .25, .14), hair=(.03, .02, .013), iris=(.07, .03, .012), style="short", seed=1, fine=1.0, soft=1.0, muzzle=1.0, fill=0.0, round=0.0)

def person(**numbers): return {**PLAIN, **numbers}

def woman(**numbers):
    return person(**{**dict(size=.95, face=.96, jaw=.76, chin=.68, brow=.34, nose=.64, nose_wide=.82, fine=.72, soft=.72, muzzle=.90, fill=.95, round=1.0, line=-1.0, lips=1.02, mouth=.84, lid=.59, lower=.47, wide=1.15, hood=.55,
                            folds=.10, ears=.86, neck=.77, apple=0.0, brows=.72, brow_line=.12, lashes=1.0, red=.7, lipstick=(.86, .48, .50)), **numbers})

PEOPLE = {
    # A nod to the author of the game, at his wish.
    "manolo": person(skull=1.03, face=1.07, jaw=1.09, chin=1.05, brow=1.02, nose=.94, nose_wide=1.10, hump=.08, lips=.90, mouth=.95, lid=.42, hood=1.1,
                     bags=.75, folds=.7, cheeks=1.10, full=1.0, brows=1.15, brow_line=-.14, line=-.75, smirk=.18, tone=(.56, .29, .165), hair=(.014, .010, .008),
                     grey=.10, beard=.58, iris=(.050, .020, .009), style="thick", seed=1),
    "haruto": person(skull=1.0, face=.98, jaw=.97, brow=.86, nose=.88, nose_wide=1.0, hump=.05, lips=.80, lid=.36, lower=.44, slant=.10, hood=1.15, bags=.9, folds=1.35,
                     cheeks=.88, brows=.95, tone=(.52, .295, .165), hair=(.23, .215, .195), grey=.55, line=.35, beard=.12, iris=(.03, .015, .008), style="combed", seed=2),
    "tariq": person(face=.96, jaw=1.0, brow=1.08, nose=1.08, nose_wide=1.0, hump=.32, cheeks=.88, lid=.50, bags=.25, folds=.45, brows=1.25, tone=(.41, .20, .10),
                    hair=(.012, .009, .007), beard=.95, iris=(.075, .032, .012), style="curly", seed=3),
    "teo": person(face=1.0, jaw=1.10, chin=1.05, brow=1.0, nose=.88, nose_wide=1.28, lips=1.35, mouth=1.05, lid=.54, folds=.12, cheeks=1.0, tone=(.215, .092, .044),
                  hair=(.017, .011, .008), beard=.40, line=.2, iris=(.04, .016, .008), lipstick=(.92, .62, .62), smirk=.25, neck=1.08, style="dreads", seed=4),
    "amara": woman(jaw=.80, cheeks=1.02, nose_wide=1.10, fine=.84, lips=1.30, mouth=.93, tone=(.125, .050, .026), hair=(.012, .008, .007), iris=(.03, .013, .007),
                   lipstick=(1.0, .62, .66), line=-.6, style="braids", seed=5),
    "elena": woman(jaw=.75, face=.93, cheeks=.90, nose_wide=.76, lips=.86, fill=.8, chin=.72, lid=.56, tone=(.68, .43, .33), hair=(.17, .085, .040), iris=(.11, .17, .12), freckles=1.0, red=1.0,
                   style="ponytail", seed=6),
    "priya": woman(jaw=.78, face=.99, nose=.76, nose_wide=.88, hump=.12, cheeks=1.0, lips=1.16, folds=.2, bags=.15, brows=1.05, tone=(.33, .155, .080), hair=(.010, .007, .006),
                   iris=(.035, .015, .008), style="tail", seed=7),
    "ye": woman(face=1.02, jaw=.83, nose=.56, nose_wide=.90, cheeks=1.06, lips=.88, lid=.42, lower=.38, slant=.13, hood=.9, bags=.45, folds=.6, brows=.62,
                tone=(.60, .37, .235), hair=(.014, .011, .010), grey=.42, iris=(.03, .014, .008), style="loose", seed=8),
}

# ---------------------------------------------------------------- the head

def opening(x, z, w):
    """The almond between the lids: above zero outside of it."""
    u = (x - EYE[0] - .03) / (1.55 * w["wide"])
    s = np.maximum(1 - u * u, 0)
    top = w["lid"] * s ** .62 * (1 + .10 * u) + (.05 + w["slant"]) * u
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

def head(p, w):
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
    d = join(d, egg(q, (EYE[0], EYE[1], 0), (1.92, 1.57, 1.52)), .38)
    h = w["hood"]
    d = join(d, cord(q, [(1.85, 7.75, 1.05), (3.3, 8.0, 1.32), (5.05, 6.85, .62)], [.34 * h, .40 * h, .42 * h]), .30)
    if w["bags"]:
        d = join(d, cord(q, [(2.05, 7.75, -1.12), (3.35, 7.92, -1.52), (4.75, 6.95, -1.12)], [.22, .36, .26]), .55)
    d = cut(d, np.maximum(opening(x, z, w), 6.3 - y), .07)
    # lips
    m, l = w["mouth"], w["lips"]
    d = join(d, cord(q, [(0, 9.12, -6.98), (.95 * m, 9.0, -6.84), (2.62 * m, 7.62, -7.34)], [.47 * l, .48 * l, .14]), .35)
    d = join(d, cord(q, [(0, 9.0, -7.82), (1.2 * m, 8.68, -7.76), (2.55 * m, 7.6, -7.40)], [.62 * l, .54 * l, .14]), .35)
    d = join(d, ear(x, y, z, w), .5)
    # neck
    k = w["neck"]
    d = join(d, limb(q, (0, -2.1, -8.5), (0, -5.0, -23), 5.6 * k, 6.3 * k), 1.6)
    d = join(d, limb(q, (5.3, -2.4, -5.5), (1.7, 1.2, -20), .95, .85), 1.6)
    if w["apple"]:
        d = join(d, egg(q, (0, 2.2, -14.4), (.9, 1.05, 1.3)), 1.4)
    lifted = z - w["brow_line"]
    d = d - .13 * w["brows"] * step(.45, .0, cord([x, 0 * y, lifted], BROW, 0.0)) * step(4, 6, y)
    return d + lines(q, side, w)

def lines(q, side, w):
    """Folds and furrows: above zero goes into the skin."""
    x, y, z = q
    front = step(4, 7, y)
    o = 0
    mouth = -7.33 + .05 * np.cos(x * 3.2)
    o = o + .30 * bell(z - mouth, .10) * step(2.85 * w["mouth"], 2.4 * w["mouth"], x) * front         # between the lips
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
    for a in (-.45, 0.0, .5):                                                                           # beside the eye
        o = o + .05 * f * bell(z - .1 - a * (x - 4.7), .10) * step(5.0, 5.35, x) * step(6.6, 5.8, x)
    return o

# ---------------------------------------------------------------- skin and hair

BROW = [(1.15, 0, 1.72), (2.5, 0, 2.02), (4.1, 0, 2.22), (5.5, 0, 1.70)]          # seen from the front
# where the hair begins: height for each direction, 0 is the forehead and 180 the back of the head
LINE = ((0, 7.3), (18, 7.7), (33, 8.3), (45, 6.9), (53, 4.4), (60, 1.6), (66, -1.2), (73, -3.0), (82, -2.8), (90, 1.2), (106, 1.8), (116, -1.5), (126, -5.0), (142, -8.3), (180, -9.2))

def scalp(p, w):
    x, y, z = p
    turn = np.degrees(np.arctan2(np.abs(x), y))
    return z - np.interp(turn, [a for a, _ in LINE], [b for _, b in LINE]) - w["line"] * step(60, 30, turn) + w["round"] * (1.25 * bell(turn - 33, 15) + .45 * bell(turn - 52, 9))

def beard(p, w):
    x, y, z = np.abs(p[0]), p[1], p[2]
    line_ = -5.9 + np.clip(7.8 - y, 0, 7) * .52
    grows = step(.6, -.9, z - line_) * step(-15.5, -12, z) * step(-2.4, -.6, y)
    grows = grows * (1 - .8 * bell(cord([x, y, z], [(1.3, 9.3, -9.1), (2.4, 8.6, -8.6)], 0.0), .5))      # thin beside the chin
    lips = np.minimum(cord([x, y, z], [(0, 9.12, -6.95), (.95, 9.0, -6.84), (2.7, 7.62, -7.34)], [.5, .5, .1]),
                      cord([x, y, z], [(0, 9.0, -7.85), (1.2, 8.68, -7.8), (2.6, 7.6, -7.40)], [.66, .56, .1]))
    return grows * step(.05, .28, lips), step(.10, -.06, lips) * step(5, 7, y)

def skin(p, w):
    """Colour of the skin (light, not screen values) and how rough it is."""
    side, y, z = p
    x = np.abs(side)
    q = [x, y, z]
    def mix(c, to, k): return c * (1 - k[:, None]) + np.asarray(to) * k[:, None]
    tone = np.array(w["tone"])
    big, small = clouds(side * .32, y * .32, z * .32, 3, 1), clouds(side * 2.2, y * 2.2, z * 2.2, 4, 5)
    c = tone * (1 + .13 * big + .16 * small)[:, None]
    red = w["red"] * np.maximum.reduce([.60 * bell(ball(q, (0, 11.6, -4.0), 0), 2.1), .34 * bell(ball(q, (4.7, 7.0, -3.6), 0), 2.6), .5 * step(6.9, 7.7, x) * step(-6, -4, z),
                             .30 * bell(ball(q, (3.3, 8.1, .9), 0), 1.4), .22 * bell(ball(q, (0, 8.9, -10.6), 0), 1.8)])
    c = mix(c, tone * [1.02, .62, .62], np.clip(red * (1 + .5 * small), 0, 1))
    c = mix(c, tone * [.52, .42, .50], .62 * w["bags"] * bell(cord(q, [(1.9, 8.0, -.95), (3.3, 8.2, -1.35), (4.8, 7.1, -.95)], 0.0), .62))
    grows, lips = beard(p, w)
    c = mix(c, tone * np.array(w["lipstick"]), .8 * lips)
    c = c * (1 - .72 * bell(z + 7.33 - .05 * np.cos(x * 3.2) - w["smirk"] * step(.4, 2.8, side), .13) * step(2.75 * w["mouth"], 2.4 * w["mouth"], x) * step(5, 7, y))[:, None]      # between the lips
    deep = np.clip(lines(q, side, w), 0, .3)
    c = c * (1 - 1.7 * deep)[:, None]
    c = mix(c, [.018, .008, .006], .85 * step(.14, .02, np.abs(opening(x, z, w))) * step(6.8, 7.4, y) * step(-.1, .15, z))      # roots of the lashes
    dots = step(-.05, .45, cloud(side * 11, y * 11, z * 11, 9))
    hair = np.array(w["hair"])
    old = step(.25, .6, cloud(side * 9, y * 9, z * 9, 12)) * w["grey"] * 1.6
    c = mix(c, tone * [.40, .42, .52], w["beard"] * .55 * grows)
    c = mix(c, hair * 1.6 + np.array([.20, .19, .18]) * np.clip(old, 0, 1)[:, None], np.clip(w["beard"] * grows * dots * .95, 0, 1))
    lifted = z - w["brow_line"] - w["lift"] * step(-.5, -3.0, side) * bell(z - 2.6, 1.3) * step(3, 6, y)
    brow = cord([x, 0 * y, lifted], BROW, [.30, .38, .32, .10]) + .10 * (1 - w["brows"])
    hairs = cloud(side * 5 + z * 2, y * 3, z * 9 - x * 4.0, 15)
    c = mix(c, hair * 1.1 + tone * .12, .80 * step(.22, -.20, brow + .12 * hairs) * step(4, 6, y))       # the hairs themselves are ribbons
    if w["freckles"]:
        spots = step(.42, .62, cloud(side * 4.2, y * 4.2, z * 4.2, 40)) * np.clip(bell(ball(q, (2.6, 9.0, -2.2), 0), 3.4) * 1.2 + .15, 0, 1)
        c = mix(c, tone * [.62, .42, .34], .6 * w["freckles"] * spots)
    g = scalp(p, w) + .30 * clouds(side * 1.3, y * 1.3, z * 1.3, 3, 20)
    short = clouds(side * 5, y * 5 + z * 2, z * 1.6 - y * .6, 3, 30)
    c = mix(c, hair * (1.25 + .8 * short)[:, None], .95 * step(-.15, .75, g + .25 * short))
    rough = .52 - .12 * red - .10 * lips + .10 * grows + .06 * small
    return np.clip(c, 0, 1), np.clip(rough, .25, .9)
