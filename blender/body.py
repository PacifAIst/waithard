"""Bones, bodies and clothes. The same skeleton for everybody, standing with the arms a little away.
Centimetres: x to the side (the person's left is above zero), y forward, z up from the floor."""
import numpy as np
from clay import *
import people

HEAD = np.array([0, 1.5, 168.5])                       # the point between the eyes

def _go(a, way, far):
    way = np.array(way, float)
    return tuple(np.array(a) + way / np.linalg.norm(way) * far)

S = (16.5, -2.0, 146.0)
E = _go(S, (.50, 0, -.866), 29)
W = _go(E, (.42, .16, -.893), 26)
HAND = np.array([.30, .14, -.94]) / np.linalg.norm([.30, .14, -.94])
K = _go(W, HAND, 8.6)                                  # knuckles
HIP, KNEE, ANKLE, TOE = (8.8, 0, 93), (10.3, .8, 51), (11.0, -2.0, 10), (12.4, 11.5, 3.2)

BONES = {                                              # name: parent, from, to, thickness for the skin
    "root": (None, (0, 0, 0), (0, 0, 10), 0), "hips": ("root", (0, 0, 96), (0, -.5, 107), 14), "spine": ("hips", (0, -.5, 107), (0, -1, 122), 13),
    "chest": ("spine", (0, -1, 122), (0, -2.5, 147), 14), "neck": ("chest", (0, -2.5, 147), (0, -.8, 157), 6), "head": ("neck", (0, -.8, 157), (0, .5, 180), 9),
}
# Leaves of the tree: the ribs, that swell when somebody breathes, and the face. The movements only turn them. Where they begin is each person's own.
BONES["ribs"] = ("chest", (0, -4, 146), (0, -4, 134), 0)
BONES["jaw"] = ("head", (0, 1.7, 165.5), (0, 8, 160), 0)
FACE = {"jaw": (0, .2, -2.8), "eye": (3.3, 6.55, 0.0), "lid": (3.3, 6.55, 0.0), "brow": (3.3, 2.0, 2.0)}              # on the plain head of people.py
for _n in ("eye_L", "eye_R", "lid_L", "lid_R", "brow_L", "brow_R"):
    _a = np.array(FACE[_n[:-2]]) * [1 if _n[-1] == "L" else -1, 1, 1] + HEAD
    BONES[_n] = ("head", tuple(_a), tuple(_a + np.array([0, 3, 0])), 0)
for _s, _n in ((1, "L"), (-1, "R")):
    def _m(p, s=_s): return (p[0] * s, p[1], p[2])
    BONES |= {f"shoulder_{_n}": ("chest", _m((3, -1.5, 145)), _m(S), 6), f"upper_arm_{_n}": (f"shoulder_{_n}", _m(S), _m(E), 5.2), f"forearm_{_n}": (f"upper_arm_{_n}", _m(E), _m(W), 4.2),
              f"hand_{_n}": (f"forearm_{_n}", _m(W), _m(K), 4), f"fingers_{_n}": (f"hand_{_n}", _m(K), _m(_go(K, HAND, 8)), 0), f"pointer_{_n}": (f"hand_{_n}", _m(_go(K, (0, 1, .15), 2.9)), _m(_go(_go(K, (0, 1, .15), 2.9), HAND, 7)), 0),
              f"thigh_{_n}": ("hips", _m(HIP), _m(KNEE), 8.6), f"shin_{_n}": (f"thigh_{_n}", _m(KNEE), _m(ANKLE), 5.8), f"foot_{_n}": (f"shin_{_n}", _m(ANKLE), _m(TOE), 5.5)}

# ---------------------------------------------------------------- bodies

def head_size(w): return 1.04 if w["size"] == 1 else 1.0            # a little larger than life

BODY = dict(chest=1.0, waist=1.0, hips=1.0, broad=1.0, bust=0.0, belly=0.0, fat=0.0, arm=1.0, leg=1.0, tall=1.0)
SHE = {**BODY, **dict(chest=.84, waist=.80, hips=1.0, broad=.84, bust=1.0, arm=.78, leg=.92, tall=.93)}
BODIES = {
    "manolo": {**BODY, **dict(waist=1.03, belly=.30, chest=1.0)},
    "haruto": {**BODY, **dict(fat=.60, chest=1.06, arm=1.0, leg=.98, broad=1.08, tall=.95)},                    # fat
    "tariq": {**BODY, **dict(chest=.88, waist=.80, hips=.90, arm=.80, leg=.82, broad=.95, tall=1.03)},                             # tall and thin
    "teo": {**BODY, **dict(chest=1.12, waist=1.03, hips=.90, arm=1.17, leg=1.06, broad=1.06, tall=1.01)},                                      # strong
    "amara": {**SHE, **dict(fat=.50, chest=.98, arm=.95, leg=1.0, broad=1.02, tall=.91)},          # fat
    "elena": {**SHE, **dict(bust=.28, chest=.90, waist=.92, hips=.98, broad=.90, arm=.88, leg=.98, tall=.82)},                       # an ordinary body, and the smallest of all
    "priya": {**SHE, **dict(bust=1.32, chest=.86, waist=.74, hips=.95, broad=.86, arm=.74, leg=.93, tall=.91)},                    # slim and womanly
    "ye": {**SHE, **dict(bust=.5, waist=.86, hips=1.02, tall=.86)},                                                                 # small
}

def barrel(q, f):
    """A heavy trunk: as wide at the hips as at the ribs, deep in front and behind, with flat sides. No waist and no curves."""
    x, y, z = q
    level = (80, 92, 104, 116, 130, 146)
    wide = blend_(z, level, np.array([11.5, 15.8, 16.6, 16.2, 15.6, 14.6]) + f * np.array([3.0, 7.0, 7.6, 7.0, 5.4, 3.0]))
    front = blend_(z, level, np.array([5.5, 9.6, 11.4, 11.4, 10.2, 7.0]) + f * np.array([1.0, 6.4, 9.2, 8.6, 6.0, 2.0]))
    back = blend_(z, level, np.array([6.5, 9.4, 10.0, 10.6, 11.2, 9.0]) + f * np.array([.4, 1.7, 2.4, 2.8, 2.4, 1.0]))
    deep = np.where(y > 0, front, back)
    n = 2.7                                                                              # 2 would be round, more is boxy
    r = ((np.abs(x) / wide) ** n + (np.abs(y) / deep) ** n + 1e-9) ** (1 / n)
    side = (r - 1) * np.minimum(wide, deep) * .9
    return both(side, np.abs(z - 113) - 34, 8)

def blend_(z, at, value):
    out = np.full(np.shape(z), float(value[0]))
    for a, b, u, v in zip(at[:-1], at[1:], value[:-1], value[1:]): out = out + (v - u) * step(a, b, z)
    return out

def trunk(p, b):
    x, y, z = np.abs(p[0]), p[1], p[2]
    q, c, f = [x, y, z], b["chest"], b["fat"]
    if f:
        d = join(barrel(q, f), limb(q, (0, -2, 143.5), (15.0 * b["broad"], -2, 143.6), 7.4 * c, 6.4 * c), 6)
        return join(d, limb(q, (2.5, -3.4, 152), (14.0 * b["broad"], -2.4, 147), 4.4 + f, 4.8), 5)
    d = egg(q, (0, -1.2, 129), (15.6 * c, 10.8 * c, 19))
    d = join(d, limb(q, (0, -2, 144), (14.6 * b["broad"], -2, 144.6), 6.6 * c, 5.9 * c), 6)
    d = join(d, limb(q, (2.5, -3.4, 152), (13.5 * b["broad"], -2.4, 146.5), 4.0, 4.2), 4)
    d = join(d, egg(q, (0, -.4, 110), (13.9 * b["waist"], 10.2 * b["waist"], 17)), 6)
    if b["belly"]: d = join(d, egg(q, (0, 3.6 + b["belly"], 107.5), (11.5, 8.8, 12)), 5)
    d = join(d, egg(q, (0, .2, 95.5), (15.9 * b["hips"], 9.9 * b["hips"], 11.5)), 6)
    d = join(d, egg(q, (0, -2.0, 92), (13.5 * b["hips"], 7.9 * b["hips"], 11)), 6)                  # a plain seat, one flat board as well
    if not b["bust"]: return join(d, egg(q, (0, 2.6, 130.5), (14.2 * c, 6.8 * c, 12)), 6)           # a man's chest is one flat board, never two hills
    d = join(d, egg(q, (6.8, 4.6 * c, 131.5), (7.4, 5.6 * c, 6.0)), 4)
    return join(d, egg(q, (6.9, (4.8 + 1.4 * b["bust"]) * c * (.86 if b["bust"] < .3 else 1), 128.0), np.array([6.5, 6.6, 6.3]) * (.82 + .18 * b["bust"])), 3.0)

def arm(p, b, ease=0.0):
    q, m = [np.abs(p[0]), p[1], p[2]], b["arm"]
    s = (S[0] * (.45 + .55 * b["broad"]), S[1], S[2] - .8)
    f = b["fat"]
    if f: return join(limb(q, s, E, 5.4 * m + 1.5 * f + ease, 4.4 * m + 1.5 * f + ease), limb(q, E, W, 4.3 * m + 1.3 * f + ease, 2.75 + .35 * f + ease), 2.5)      # thick, but it ends in a real wrist
    d = limb(q, s, E, 5.0 * m + ease, 3.8 * m + ease)
    d = join(d, egg(q, _go(s, (.55, 0, -.83), 12), (4.5 * m + ease, 5.1 * m + ease, 9.5), axes(0, 0, -30)), 2)
    d = join(d, limb(q, E, W, 3.9 * m + ease, 2.55 * (.4 + .6 * m) + ease), 1.6)
    return join(d, egg(q, _go(E, (.44, .1, -.88), 7), (4.0 * m + ease, 4.2 * m + ease, 8.5), axes(0, 0, -26)), 2)

def hand_places(p):
    """Along the hand, towards the thumb, and out of the palm."""
    x, y, z = np.abs(p[0]) - W[0], p[1] - W[1], p[2] - W[2]
    thumb = np.array([-.10, 1.0, .12]); thumb -= (thumb @ HAND) * HAND; thumb /= np.linalg.norm(thumb)
    palm = np.cross(thumb, HAND)
    if palm[0] > 0: palm = -palm
    return [v[0] * x + v[1] * y + v[2] * z for v in (HAND, thumb, palm)]

FINGERS = []
for _b, _l, _r in ((2.95, 7.1, .84), (1.0, 7.9, .87), (-.95, 7.3, .84), (-2.75, 5.8, .74)):
    _p, _a = [np.array([8.3, _b, 0.0])], 0
    for _part, _turn in ((.44, 14), (.31, 22), (.25, 16)):
        _a += np.radians(_turn)
        _p.append(_p[-1] + _l * _part * np.array([np.cos(_a), .012 * _b, np.sin(_a)]))
    FINGERS.append(([tuple(v) for v in _p], [_r * 1.10, _r, _r * .92, _r * .80]))

def hand(p, b, ease=0.0):
    m = .90 + .10 * b["arm"] if b["arm"] >= 1 else .62 + .38 * b["arm"]
    q = [v / m for v in hand_places(p)]
    d = block(q, (4.7, -.1, -.1), (4.6, 3.95, 1.45), 1.3)
    d = join(d, egg(q, (3.2, 2.3, .7), (3.2, 1.7, 1.4)), 1.2)
    for line_, r in FINGERS:
        f = cord(q, line_, r)
        for i in (1, 2): f = join(f, ball(q, line_[i], r[i] * 1.07), .3)
        d = join(d, f, .32)
    d = join(d, cord(q, [(2.0, 2.8, .5), (4.9, 4.9, 1.2), (7.2, 5.8, 2.0), (9.2, 5.9, 2.9)], [1.3, .98, .87, .72]), .8)
    return d * m - ease

def leg(p, b, ease=0.0, wide=0.0):
    q, m = [np.abs(p[0]), p[1], p[2]], b["leg"]
    f = b["fat"]
    if f:                                              # two columns, a little apart
        q[0] = q[0] - 3.0 * f * step(6, 75, q[2])
        return join(limb(q, HIP, KNEE, 8.5 * m + 1.5 * f + ease, 6.4 * m + 2.2 * f + ease), limb(q, KNEE, ANKLE, 6.4 * m + 2.2 * f + ease, 4.4 * m + 1.4 * f + ease + wide), 2)
    d = limb(q, HIP, KNEE, 8.1 * m + ease, 5.5 * m + ease)
    d = join(d, limb(q, KNEE, ANKLE, 5.3 * m + ease, 3.7 * m + ease + wide), 2)
    return join(d, egg(q, (10.8, -2.4, 37), (4.9 * m + ease, 5.0 * m + ease, 10)), 3)

def rag(a, b, seed, deep=1.7):
    """How far a worn edge is torn away."""
    return deep * step(.05, .55, cloud(a / 2.4, b / 2.4, 0 * a, seed + 60)) + .35 * deep * step(.1, .6, cloud(a / .8, b / .8, 0 * a, seed + 61))

def creases(a, b, c, size, seed):
    """Folds of cloth: sharp ridges with soft valleys between them. The folds follow each other along `c`."""
    bend = cloud(a / 16, b / 16, c / 16, seed + 9) * 2.4
    n = cloud(a / (size * 3.4), b / (size * 3.4), (c + bend) / size, seed)
    m = cloud(a / (size * 1.9), b / (size * 1.9), (c - bend) / (size * .6), seed + 4)
    return (1 - 2.6 * np.abs(n)) + .4 * (1 - 2.6 * np.abs(m))

def plane(p, at, way):
    way = np.array(way, float) / np.linalg.norm(way)
    return (p[0] - at[0]) * way[0] + (p[1] - at[1]) * way[1] + (p[2] - at[2]) * way[2]

def sleeve_end(q, sleeve):
    a, b, t = (S, E, sleeve) if sleeve <= 1 else (E, W, sleeve - 1)
    way = np.array(b) - np.array(a)
    return plane(q, np.array(a) + way * t, way)

def neck_hole(p, r):
    """The opening for the neck: lower in front than behind."""
    return both(neck_tube(p, r), 149.0 - .46 * p[1] - p[2], 1.0)

def neck_tube(p, r, more=0.0): return limb(p, (0, -3.0, 139), (0, -.4, 160), r + more, r + more)

def top(p, b, ease=1.0, sleeve=1.0, hem=90, neck=6.6, vee=0.0, folds=1.0, loose=1.0, armhole=12.4, cuff=0.0, band=0.0, seed=1, drape=.6, over=1.5, worn=True):
    """Everything worn above: sweater, shirt, jacket, vest."""
    side, y, z = p
    q = [np.abs(side), y, z]
    slack = {**b, "waist": b["waist"] + drape * max(0, 1.04 - b["waist"])}      # cloth hangs, it doesn't follow the waist
    d = trunk(p, slack) - ease - max(0, over - ease) * step(110, 101, z)         # lies over whatever the trousers do
    if over and hem < 99: d = join(d, leg(p, b, over + .3), 3)
    f = .50 * bell(z - hem - 9, 9) + .30 * bell(cord(q, [(13, 0, 136), (8, 6, 122)], 0.0), 9) + .12
    d = d - .75 * folds * f * creases(side, y, z + .30 * q[0], 5.0, seed)
    if sleeve > .12:
        a = arm(p, b, loose)
        t, _ = along(q, S, E)
        u, _ = along(q, E, W)
        s = t * 29 + u * 26
        g = .55 * bell(s - 28, 8) + .5 * bell(s - (sleeve * 28 - 4), 6) + .15
        a = a - .62 * folds * min(1, loose / 1.2) * g * creases(side + 40 * np.sign(side), y, s * 1.0, 3.6, seed + 2)
        end = sleeve_end(q, sleeve) + (rag(y + 30 * np.sign(side), z, seed + 5) if worn else 0)
        if cuff: a = a - cuff * step(-3.4, -3.0, end)
        d = join(d, np.maximum(a, end), 3.0)
    else: d = np.maximum(d, limb(q, (29, -2, 152), (27.6, -2, 136), 0, 0) * -1 + armhole) if sleeve == 0 else d
    if band: d = d - band * step(hem + 5.2, hem + 4.8, z)
    d = np.maximum(d, hem - z + (rag(side, y, seed) if worn else 0))
    hole = neck_hole(p, neck)
    if vee: hole = join(hole, limb(p, (0, 8, 153), (0, 13, 153 - vee), neck * .75, .8), 1.5)
    return cut(d, hole, .5)

def pants(p, b, ease=1.0, waist=103, end=4.5, wide=1.4, folds=1.0, stack=1.0, seed=3):
    side, y, z = p
    d = trunk(p, b) - ease * .7
    d = np.maximum(d, z - waist)
    d = np.maximum(d, 82 - z)
    l = leg(p, b, ease, wide)
    f = .55 * bell(z - 51, 7) + .75 * stack * bell(z - end - 5, 7) + .40 * bell(z - 86, 6) + .10
    l = l - .62 * folds * f * creases(side + 30 * np.sign(side), y, z - .25 * y, 4.2, seed)
    return np.maximum(join(d, l, 7.0 if b["fat"] else 3.0), end - z + rag(side, y, seed, 1.4))

def shoe(p, kind="sneaker", grow=1.0):
    """Only the left one, the other is its mirror."""
    turn = np.radians(6)
    X, Y, z = p[0] - ANKLE[0], p[1] - ANKLE[1], p[2]
    f, s = (Y * np.cos(turn) + X * np.sin(turn)) / grow, (X * np.cos(turn) - Y * np.sin(turn)) / grow
    q = [f, s, z / grow]
    flat = [f, s, 0 * f]
    print_ = join(limb(flat, (-3.4, 0, 0), (10, -.2, 0), 3.7, 4.7), limb(flat, (10, -.2, 0), (15.6, -.6, 0), 4.7, 3.2), 1.0)
    high = {"sneaker": 2.7, "boot": 3.0, "clog": 3.2, "fine": 1.8, "neo": 1.2}[kind]
    sole = both(print_ - (.35 if kind != "fine" else .1), np.abs(q[2] - high / 2 + .1) - high / 2, .5)
    sole = sole + .14 * bell(q[2] - high * .62, .22)
    up = egg(q, (11.2, -.3, 2.6), (8.4, 4.75, 4.6))
    up = join(up, egg(q, (3.5, 0, 4.0), (8.0, 4.1, 5.4)), 2)
    up = join(up, egg(q, (-2.6, 0, 4.0), (4.6, 3.75, 5.6)), 2)
    if kind == "boot": up = join(up, limb(q, (-.6, 0, 6), (-.2, 0, 17.5), 4.7, 5.1), 3)
    elif kind == "neo": up = join(up, limb(q, (-.4, 0, 6), (0, 0, 14), 4.0, 4.2), 3)
    elif kind != "clog": up = join(up, limb(q, (-1.2, 0, 6), (-.8, 0, 9.6), 4.2, 4.3), 2)
    up = np.maximum(up, {"boot": q[2] - 18, "neo": q[2] - 14, "clog": q[2] - 7.6 + .25 * np.maximum(f, 0)}.get(kind, q[2] - 9.2 + .10 * np.maximum(f - 1, 0)))
    if kind == "sneaker" or kind == "boot":
        up = up - .28 * step(14.2, 14.6, f + .12 * s * s) * step(6, 5, q[2])                          # cap over the toes
        up = up - .22 * step(-.2, .2, np.abs(s) - 1.5 - .05 * (12 - f)) * step(12.2, 11.8, f + .10 * s * s) * step(high, high + 1, q[2])      # the sides lie over the tongue
        up = up + .14 * bell(f - 3.0 - .55 * (q[2] - 3), .16) * step(2.2, 2.6, np.abs(s))              # a seam
    up = np.maximum(up, .3 - q[2])
    if kind in ("sneaker", "boot"): up = join(up, np.maximum(np.maximum(up - .42, -up - .4), lace_mask(f, s, q[2], kind)), .12)
    rim = {"sneaker": 8.3, "boot": 17.0, "fine": 8.6}.get(kind)
    if rim: up = up - .26 * bell(q[2] + .08 * np.maximum(f, 0) - rim, .8)
    up = cut(up, neck_low(q, kind), .3)
    return np.minimum(join(sole, up + .15, .15), up) * grow

ROWS = {"sneaker": (4.2, 5.9, 7.6, 9.3), "boot": (4.6, 6.1, 7.6, 9.1, 10.6)}

def lace_mask(f, s, z, kind):
    """Below zero where the laces lie."""
    d = np.min([np.abs(f - r - .16 * np.abs(s) * (-1) ** i) for i, r in enumerate(ROWS[kind])], 0) - .34
    d = np.maximum(d, np.maximum(np.abs(s) - 2.3, 4.5 - z))
    if kind == "boot": d = np.minimum(d, np.maximum(np.maximum(np.min([np.abs(z - r) for r in (11.6, 13.3, 15.0)], 0) - .34, np.abs(s) - 2.2), 2 - f))
    return d

def neck_low(q, kind):
    if kind in ("boot", "neo"): return limb(q, (-.2, 0, 15.0), (-.2, 0, 24), 3.6, 4.2)
    return limb(q, (-.2, 0, 9.0), (.2, 0, 17), 2.9, 3.7)

def collar(p, r=7.0, low=147.5, high=152.6, gap=2.6, flare=.35, thick=.32):
    side, y, z = p
    n = neck_tube(p, r) - flare * np.maximum(high - 1 - z, 0) * .9
    d = np.abs(n) - thick
    lean = z + .28 * np.maximum(y, 0) + .20 * np.minimum(y, 0)
    d = both(d, np.maximum(lean - high, low - lean - .22 * np.minimum(np.abs(side), 4)), .2)
    open_ = np.maximum(np.abs(side) - gap * step(high + 1, low - 4, lean) - .4, -y)
    return cut(d, open_, .15)

def patch(base, mask, thick):
    """Something flat that lies on `base`, where `mask` is below zero."""
    return np.maximum(np.maximum(base - thick, -base - .5), mask)

def path2(a, c, points, r):
    """Distance to a line drawn on a flat page, minus its half width."""
    return cord([a, 0 * a, c], [(x, 0, z) for x, z in points], r)
