"""What the eight people wear. Every piece is a shape, a colour and a fine relief. Colours are light, not screen values."""
import numpy as np
from clay import *
from body import *
from body import _go
import people

class Piece:
    def __init__(self, part, shape, box, h, tris, look, mirror=False, rigid=False):
        self.part, self.shape, self.box, self.h, self.tris, self.look, self.mirror, self.rigid = part, shape, box, h, tris, look, mirror, rigid

def blend(c, to, k): return c * (1 - k[:, None]) + np.asarray(to) * k[:, None]

DIRT = np.array([.085, .058, .036])
TOP_BOX, PANTS_BOX = ((-56, -30, 80), (56, 40, 158)), ((-36, -30, 2), (36, 38, 106))

def around(p):
    """A flat page wrapped around body and arms: how far around, and how far down."""
    side, y, z = p
    x = np.abs(side)
    q = [x, y, z]
    t, d = along(q, S, E)
    u, e = along(q, E, W)
    far = np.where(u > 0, 29 + 26 * u, 29 * t)
    axis = np.where(u > 0, E[0] + (W[0] - E[0]) * u, S[0] + (E[0] - S[0]) * t)
    on = (x > 17) & (np.minimum(d, e) < 9) & (z < 146)
    return np.where(on, np.arctan2(y + 1.5, x - axis) * 5.5, np.arctan2(side, y + 1) * 15), np.where(on, far, -z), on

def filthy(p, c, r, seed, much=1.0):
    """Weeks on the floor of a shack: mud that dried, dust in the folds, grease from hands, scrapes."""
    if not much: return c, r
    side, y, z = p
    wide, mid = clouds(side * .085, y * .085, z * .085, 4, seed + 40), clouds(side * .38, y * .38, z * .38, 4, seed + 41)
    fine = clouds(side * 2.3, y * 2.3, z * 2.3, 3, seed + 42)
    mud = step(-.12, .50, wide + .30 * mid + .55 * bell(z - 2, 20) + .30 * bell(z - 50, 8) * step(0, 4, y) + .20 * bell(z - 92, 8))
    c = blend(c, DIRT * .62, np.clip(much * .86 * mud * (.80 + .35 * fine), 0, 1))
    dust = step(.02, .55, mid + .35 * fine - .25 * wide + .25 * bell(z - 146, 6))
    c = blend(c, (.235, .180, .120), np.clip(much * .60 * dust * (.75 + .5 * fine), 0, 1))
    grease = step(.30, .55, clouds(side * .20, y * .20, z * .20, 3, seed + 43))
    c = c * (1 - .45 * much * grease)[:, None]
    scrape = step(.42, .62, cloud(side * 1.1 + z * .5, y * 1.1, z * .22 - side * .25, seed + 44)) * step(.0, .4, cloud(side * 3.1, y * 3.1, z * 3.1, seed + 45))
    c = blend(c, c * 1.9 + .035, .55 * much * scrape)
    return c, np.clip(r + much * (.10 * dust + .08 * mud), .2, .96)

BLOOD = np.array([.085, .0045, .0035])

def cloth(color, kind="weave", dirt=.35, marks=None, rough=.85, worn=0.0, seed=0, filth=1.0):
    color = np.array(color, float)
    def paint(p):
        side, y, z = p
        c = np.tile(color, (len(z), 1)) * (1 + .20 * clouds(side * .13, y * .13, z * .13, 3, seed) + .12 * clouds(side * 1.7, y * 1.7, z * 1.7, 3, seed + 5))[:, None]
        r = np.full(len(z), rough)
        if kind == "denim":
            c = blend(c, color * 2.6 + .035, np.clip(.42 * bell(z - 68, 22) * step(-2, 6, y) + .35 * bell(z - 50, 7) * step(0, 5, y), 0, 1))
            c = c * (1 + .20 * cloud(side * 5, y * 5, z * 1.2, seed + 7))[:, None]
        if kind == "knit":
            u, v, _ = around(p)
            c = c * (.80 + .28 * np.abs(np.sin(np.pi * u / 1.1)))[:, None]
        if worn: c = blend(c, color * 1.7 + .03, worn * step(.1, .7, clouds(side * .6, y * .6, z * .6, 4, seed + 3)))
        if marks: c, r = marks(p, c, r)
        d = step(.05, .75, clouds(side * .11, y * .11, z * .11, 5, seed + 11) + .55 * bell(z - 4, 16) + .22 * bell(z - 51, 6) * step(0, 4, y))
        return filthy(p, blend(c, DIRT, dirt * d), np.clip(r + .08 * d, .2, .95), seed, filth)
    def relief(p):
        side, y, z = p
        if kind == "knit":
            u, v, _ = around(p)
            k = np.abs(((u / 1.1) % 1) - .5) * 2
            return .055 * np.sin(np.pi * ((u / 1.1) % 1)) * (.65 + .35 * np.sin(2 * np.pi * (v / .85 + .42 * k)))
        if kind == "denim": return .022 * clouds(side * 1.8, y * 1.8, z * .8, 2, seed)
        if kind == "leather": return .030 * clouds(side * 3, y * 3, z * 3, 3, seed)
        if kind == "smooth": return .006 * clouds(side * 3, y * 3, z * 3, 2, seed)
        return .016 * clouds(side * 2, y * 2, z * 2, 2, seed)
    return paint, relief

def bare(w, b, extra=None):
    """Skin of arms and hands."""
    tone = np.array(w["tone"])
    def paint(p):
        side, y, z = p
        small, big = clouds(side * 1.5, y * 1.5, z * 1.5, 3, 5), clouds(side * .2, y * .2, z * .2, 3, 2)
        c = np.tile(tone, (len(z), 1)) * (1 + .15 * small + .12 * big)[:, None]
        r = .56 + .06 * small
        m = .90 + .10 * b["arm"] if b["arm"] >= 1 else .62 + .38 * b["arm"]
        q = [v / m for v in hand_places(p)]
        red = 0 * z
        for line_, f in FINGERS + [([(2.0, 2.8, .5), (4.9, 4.9, 1.2), (7.2, 5.8, 2.0), (9.2, 5.9, 2.9)], [1.3, .98, .87, .72])]:
            for i in (0, 1, 2): red = np.maximum(red, .5 * bell(ball(q, line_[i], 0), 1.0) * step(.2, -.3, q[2] - line_[i][2]))
            a, e = np.array(line_[-2]), np.array(line_[-1])
            go = (e - a) / np.linalg.norm(e - a)
            back = np.array([go[2], 0, -go[0]]); back = back / np.linalg.norm(back)
            nail = egg(q, e + back * f[-1] * .75 + go * .15, (.62, .50, .40))
            k = step(.10, -.08, nail)
            c, r = blend(c, tone * [1.12, .98, .98] + .05, .75 * k), r * (1 - .45 * k)
        c = blend(c, tone * [.98, .60, .58], red)
        smear = step(-.05, .55, clouds(side * .28, y * .28, z * .28, 4, 50) + .35 * step(98, 84, z))
        c = blend(c, DIRT * .8, .55 * smear * (.8 + .4 * small))
        scratch = step(.80, .93, 1 - np.abs(cloud(side * .55 + z * .4, y * .55, z * .13, 51)) * 6) * step(.05, .35, cloud(side * .16, y * .16, z * .16, 52))
        c = blend(c, BLOOD * 1.8 + tone * .15, .75 * scratch)
        wet = step(.34, .52, clouds(side * .24, y * .24, z * .24, 3, 53) + .16 * step(100, 90, z))
        c, r = blend(c, BLOOD, .80 * wet), r * (1 - .25 * wet)
        if extra: c, r = extra(p, c, r)
        return c, r
    return paint, lambda p: .008 * clouds(p[0] * 2.2, p[1] * 2.2, p[2] * 2.2, 2, 8)

def flat(color, rough=.5, relief=0.0):
    return (lambda p: (np.tile(np.array(color, float), (len(p[0]), 1)) * (1 + .12 * clouds(p[0] * 1.1, p[1] * 1.1, p[2] * 1.1, 3, 4))[:, None], np.full(len(p[0]), rough))), (lambda p: relief * clouds(p[0] * 4, p[1] * 4, p[2] * 4, 3, 2))

def arms(w, b, start, extra=None, tris=3000, glove=None):
    s = lambda p: join(np.maximum(arm(p, b), -sleeve_end([np.abs(p[0]), p[1], p[2]], start)), hand(p, b), 1.4)
    if glove is None: return [Piece("torso", s, ((12, -14, 70), (62, 20, 150)), .21, tris, bare(w, b, extra), True)]
    g = lambda p: np.maximum(hand(p, b, .16), -plane([np.abs(p[0]), p[1], p[2]], _wrist(), HAND))
    return [Piece("torso", lambda p: np.maximum(np.maximum(arm(p, b), -sleeve_end([np.abs(p[0]), p[1], p[2]], start)), plane([np.abs(p[0]), p[1], p[2]], W, HAND) - 1), ((30, -10, 90), (52, 12, 122)), .3, 300, bare(w, b), True),
            Piece("torso", g, ((34, -14, 70), (62, 20, 104)), .22, 2000, glove, True)]

def _wrist(): return tuple(np.array(W) - 1.5 * HAND)

def shoes(kind, color, sole, tris=2300, grow=1.0, lace=(.55, .53, .48), dirt=.35):
    high = {"sneaker": 2.7, "boot": 3.0, "clog": 3.2, "fine": 1.8, "neo": 1.2}[kind]
    def marks(p, c, r):
        z = p[2]
        c = blend(c, sole, step(high + .42, high + .22, z))
        turn = np.radians(6)
        X, Y = np.abs(p[0]) - ANKLE[0], p[1] - ANKLE[1]
        f, s = Y * np.cos(turn) + X * np.sin(turn), X * np.cos(turn) - Y * np.sin(turn)
        if kind in ("sneaker", "boot"):
            c = c * (1 - .45 * step(.2, -.2, np.abs(s) - 1.5 - .05 * (12 - f)) * step(12.2, 11.8, f) * step(5, 6, z) * (f > 1))[:, None]
            c = blend(c, lace, step(.10, -.02, lace_mask(f / grow, s / grow, z / grow, kind)))
            c = blend(c, np.asarray(sole) * .8, .7 * step(14.3, 14.5, f + .12 * s * s) * step(high, high + .2, z) * step(6.5, 5.5, z))
        return c, np.where(z < high, .8, r)
    return [Piece("legs", lambda p: shoe([np.abs(p[0]), p[1], p[2]], kind, grow), ((2, -10, -1.4), (23, 21, 20)), .20, tris,
                  cloth(color, "leather", dirt, marks, .45 if kind == "fine" else .7, .35, 31), True)]

def top_piece(shape, look, tris=6500, h=.42): return Piece("torso", shape, TOP_BOX, h, tris, look)
def pants_piece(shape, look, tris=5200): return Piece("legs", shape, PANTS_BOX, .42, tris, look)

def seams(color=.55, stripe=None):
    def marks(p, c, r):
        side, y, z = p
        line_ = bell(y + .4 - .02 * (z - 50), .22) * step(6, 9, np.abs(side)) + bell(z - 100.5, .2)
        c = c * (1 - (1 - color) * np.clip(line_, 0, 1))[:, None]
        if stripe is not None: c = blend(c, stripe, step(1.5, 1.2, np.abs(y + .4)) * step(12, 13, np.abs(side)) * step(101, 100, z))
        return c, r
    return marks

def badge(base, z=112, color=(.75, .74, .70)):
    """A card on a string around the neck."""
    front = lambda p: -p[1]
    string = lambda p: patch(base(p), np.maximum(path2(np.abs(p[0]), p[2], [(8.2, 157), (6.8, 147), (.2, z + 5)], .55), -4 - p[1]), .28)
    card = lambda p: patch(base(p), np.maximum(np.maximum(np.abs(p[0]) - 3.0, np.abs(p[2] - z) - 4.3), front(p)), .55)
    def paint(p, c, r):
        x, h = p[0], p[2] - z
        c = blend(c, (.02, .16, .15), step(2.2, 2.3, h) * 1.0)
        c = blend(c, (.12, .08, .06), step(.05, -.05, np.maximum(np.abs(x + 1.3) - 1.0, np.abs(h - .3) - 1.3)))
        for i in range(3): c = blend(c, (.08, .08, .08), step(.05, -.05, np.maximum(np.abs(x - 1.2) - (1.2 - .3 * i), np.abs(h - 1.0 + i * .9) - .16)))
        return c, np.full(len(h), .3)
    return [Piece("torso", string, ((-11, -8, z), (11, 36, 160)), .22, 420, cloth((.02, .12, .11), "smooth", .1, None, .6)),
            Piece("torso", card, ((-4, 0, z - 6), (4, 38, z + 6)), .18, 180, cloth(color, "smooth", .08, paint, .3), rigid=True)]

def belt(b, color, z=99.5, half=1.9, ease=1.6, thick=.35, seed=0):
    base = lambda p: trunk(p, b) - ease
    s = lambda p: patch(base(p), np.abs(p[2] - z) - half, thick)
    buckle = lambda p: patch(base(p), np.maximum(np.maximum(np.abs(p[0]) - 2.4, np.abs(p[2] - z) - 2.1), -p[1]), thick + .35)
    return [Piece("legs", s, ((-36, -30, z - 4), (36, 38, z + 4)), .32, 500, cloth(color, "leather", .2, None, .55, .3, seed)),
            Piece("legs", buckle, ((-4, 0, z - 4), (4, 38, z + 4)), .2, 120, flat((.30, .27, .22), .35), rigid=True)]

def boxes(base, places, color, thick=1.6, part="legs", kind="weave"):
    """Pockets and pouches: (side, y, z, half width, half height), seen from the side where `side` is above zero."""
    out = []
    for x, y, z, a, h in places:
        s = lambda p, x=x, y=y, z=z, a=a, h=h: patch(base(p), join(np.maximum(np.abs((p[1] - y) if abs(x) > 11 else (p[0] - x)) - a, np.abs(p[2] - z) - h), np.maximum(np.abs((p[1] - y) if abs(x) > 11 else (p[0] - x)) - a - .3, np.abs(p[2] - z - h + 1.4) - 1.6), .1)
                                                 + 0 * p[0], thick + .35 * step(h - 3.1, h - 2.9, p[2] - z))
        if abs(x) > 11: s = lambda p, s=s, x=x: np.maximum(s(p), 5 - p[0] * np.sign(x))
        else: s = lambda p, s=s, y=y: np.maximum(s(p), -p[1] * np.sign(y))
        lo, hi = (min(x - 14, x + 26 * np.sign(x)), y - a - 3 if abs(x) > 11 else min(0, y * 4), z - h - 2), (max(x + 14, x + 26 * np.sign(x)), y + a + 3 if abs(x) > 11 else max(0, y * 4), z + h + 2)
        out.append(Piece(part, s, (lo, hi), .3, 260, cloth(color, kind, .3, None, .85, .2, int(abs(x) + z)), rigid=thick > 2))
        if thick > 2: out[-1].bone = "hips"
    return out

def vest(b, ease=2.4, hem=94, gap=2.0, vee=22, armhole=12.4, neck=7.6):
    def s(p):
        d = top(p, b, ease, 0, hem, neck, 0, .5, armhole=armhole, seed=21, over=2.8)
        side, y, z = p
        open_ = np.maximum(np.abs(side) - gap - .30 * np.maximum(z - (152 - vee), 0) - .02 * np.maximum(118 - z, 0) * (gap > .5), -y)
        inner = top(p, b, ease - 1.0, 0, hem - 9, neck - 2, 0, 0, armhole=armhole - 2, seed=21, over=2.0)
        return np.maximum(cut(d, open_, .3), -inner)
    return s

def bands(places, color, half=2.4, edge=None):
    """Bright strips of a safety vest."""
    def marks(p, c, r):
        side, y, z = p
        k = 0 * z
        for h in places: k = np.maximum(k, step(half + .1, half - .1, np.abs(z - h)))
        k = np.maximum(k, step(half + .1, half - .1, np.abs(np.abs(side) - 9.5)) * step(places[0] - 1, places[0], z))
        if edge is not None:
            e = 0 * z
            for h in places: e = np.maximum(e, step(half + 1.1, half + .9, np.abs(z - h)))
            c = blend(c, edge, np.clip(e - k, 0, 1))
        return blend(c, color, k), r * (1 - .55 * k)
    return marks

# ---------------------------------------------------------------- the fights

def F(x, z): return (x, 0, z), (0, 1, 0)               # on the front, on the back, on an arm, on a leg
def B(x, z): return (x, 0, z), (0, -1, 0)
def A(side, s, ahead=0.0):
    a, b, t = (S, E, s / 29) if s < 29 else (E, W, (s - 29) / 26)
    at = np.array(a) + (np.array(b) - np.array(a)) * t
    way = np.array([.87 * np.cos(np.radians(ahead)), np.sin(np.radians(ahead)), .5 * np.cos(np.radians(ahead))])
    return tuple(at * [side, 1, 1]), tuple(way * [side, 1, 1])
def L(side, z, out=0.0):
    x = np.interp(z, (ANKLE[2], KNEE[2], HIP[2]), (ANKLE[0], KNEE[0], HIP[0]))
    return (side * x, 0, z), (side * np.sin(np.radians(out)), np.cos(np.radians(out)), 0)

def hit(shape, place):
    """Where one touches the cloth, coming from outside."""
    at, way = np.array(place[0], float), np.array(place[1], float)
    t = np.linspace(45, 0, 361) if abs(at[0]) < 15 or at[2] < 80 else np.linspace(12, 0, 121)
    d = shape([at[i] + way[i] * t for i in range(3)])
    k = np.nonzero(d < 0)[0]
    return at + way * (t[k[0]] if len(k) else 8.0)

def ruin(piece, tears=(), blood=(), under=(.3, .15, .08), seed=0, deep=.55):
    """Tears: (from, to, half width). One sees `under` in them. Blood: (place, size)."""
    old, (paint, relief) = piece.shape, piece.look
    cuts = [(hit(old, a), hit(old, b), w) for a, b, w in tears]
    spots = [(hit(old, a), r) for a, r in blood]
    under = np.array(under)
    def gash(p):
        d = np.full(np.shape(p[0]), 9.0)
        for a, b, w in cuts: d = np.minimum(d, limb(p, a, b, w, w * .55))
        near = d < 3
        if near.any():
            q = [p[i][near] for i in range(3)]
            d[near] = d[near] + .42 * cloud(q[0] * .9, q[1] * .9, q[2] * .9, seed + 70) + .20 * cloud(q[0] * 2.6, q[1] * 2.6, q[2] * 2.6, seed + 71)
        return d
    def shape(p):
        if not cuts: return old(p)
        g = gash(p)
        return old(p) + deep * step(.12, -.22, g) - .14 * bell(g - .30, .24)
    def colour(p):
        c, r = paint(p)
        side, y, z = p
        if cuts:
            g = gash(p)
            fray = bell(g - .10, .16) * (.5 + .5 * cloud(side * 6, y * 6, z * 6, seed + 72))
            c = blend(c, c * 1.8 + .06, .8 * np.clip(fray, 0, 1))
            skin_ = under * (.50 + .50 * step(-.05, -.75, g))[:, None] * (1 + .15 * clouds(side * 1.5, y * 1.5, z * 1.5, 3, 5))[:, None]
            skin_ = blend(skin_, BLOOD * 1.3, .55 * step(.15, .5, cloud(side * .9, y * .9, z * .9, seed + 73)))
            c = blend(c, skin_, step(.05, -.08, g))
            thread = step(.60, .85, np.abs(cloud(side * .55, y * .55, z * 4.2, seed + 74))) * step(.0, -.15, g)       # a few threads still hold
            c = blend(c, c * .4 + .16, .8 * thread)
        for i, (a, size) in enumerate(spots):
            d = ball(p, a, 0) / size
            near = d < 3.2
            if not near.any(): continue
            q, e = [v[near] for v in (side, y, z)], d[near]
            k = 1 / size
            n = clouds(q[0] * k * 1.6, q[1] * k * 1.6, q[2] * k * 1.1, 4, seed + 80 + i)
            wet = step(.12, -.10, e - .72 - .75 * n)
            run = step(.55, .75, cloud(q[0] * 1.5, q[1] * 1.5, q[2] * .10, seed + 90 + i)) * step(0, -.2, (q[2] - a[2]) / size) * step(2.6, 1.0, e)      # it ran down
            drops = step(.50, .60, cloud(q[0] * 1.35, q[1] * 1.35, q[2] * 1.35, seed + 95 + i)) * step(3.0, 1.2, e)
            all_ = np.maximum(np.maximum(wet, .85 * run), drops)
            tint = BLOOD * (.55 + .8 * step(-.3, .5, n))[:, None]
            c[near] = c[near] * (1 - .90 * all_)[:, None] + tint * (.90 * all_)[:, None]
            r[near] = r[near] * (1 - .45 * all_)
        return c, r
    piece.shape, piece.look = shape, (colour, relief)
    return piece

def claws(a, b, gap=(3.2, 0), width=.55, many=3):
    """Three cuts beside each other."""
    out = []
    for i in range(many):
        k = i - (many - 1) / 2
        o = np.array([gap[0] * k, 0, gap[1] * k])
        out.append(((tuple(np.array(a[0]) + o), a[1]), (tuple(np.array(b[0]) + o), b[1]), width * (1.15 if i == 1 else .9)))
    return out

def fights(name, out):
    """What happened to whom."""
    tops, pants_ = [p for p in out if p.box is TOP_BOX], [p for p in out if p.box is PANTS_BOX]
    skin_ = np.array(people.PEOPLE[name]["tone"])
    if name == "manolo":
        ruin(tops[0], claws(F(5, 124), F(-4, 108)) + [(A(-1, 27, -60), A(-1, 32, -60), 2.0), (F(-11, 97), F(-9, 90), .9)], [(F(3, 114), 4.5), (A(1, 14, 40), 3.6), (F(-7, 136), 2.0)], skin_, 1)
        ruin(pants_[0], [(L(1, 54), L(1, 49, 12), 2.9), (L(-1, 69, 25), L(-1, 62, 10), 1.2), (L(-1, 50), L(-1, 47), 1.5)], [(L(-1, 64, 20), 2.8), (L(1, 80, 10), 1.6)], skin_, 2)
    elif name == "haruto":
        ruin(tops[0], [(A(1, 36, 20), A(1, 46, 60), 1.3), (A(-1, 8, 20), A(-1, 16, 40), 1.1)], [(A(1, 42, 40), 3.0), (A(-1, 50, 30), 2.4), (F(1, 140), 1.6)], skin_, 3)
        ruin(tops[1], claws(F(-8, 118), F(-13, 103), (3.0, 1.0)) + [(B(6, 128), B(-2, 112), .9)], [(F(-9, 108), 3.2)], (.42, .36, .26), 4)
        ruin(pants_[0], [(L(-1, 53), L(-1, 48), 2.0), (L(1, 34, 40), L(1, 24, 30), 1.0)], [(L(-1, 45), 1.8)], skin_, 5)
    elif name == "tariq":
        ruin(tops[0], [(A(1, 10, 10), A(1, 20, 30), 1.4), (A(-1, 25, -50), A(-1, 30, -50), 1.6)], [(A(1, 16, 20), 2.6), (F(0, 138), 2.2)], skin_, 6)
        ruin(tops[1], claws(B(9, 134), B(-4, 112)) + [(F(-12, 112), F(-8, 97), 1.1), (F(12, 100), F(13, 93), 1.0)], [(F(8, 112), 3.4), (F(-9, 98), 2.4), (B(2, 120), 3.0)], (.055, .058, .032), 7)
        ruin(pants_[0], [(L(1, 53), L(1, 47), 2.5), (L(-1, 74, 5), L(-1, 65, 25), 1.1), (L(-1, 30, 20), L(-1, 22, 30), .9)], [(L(1, 44), 2.2), (L(-1, 80), 2.0)], skin_, 8)
    elif name == "teo":
        ruin(tops[0], claws(F(9, 134), F(-7, 112), (2.7, 2.7), .62) + [(F(11, 98), F(8, 91), 1.0), (B(-6, 126), B(3, 110), 1.0)], [(F(-2, 118), 5.0), (F(8, 136), 2.4), (B(0, 116), 2.6)], skin_, 9)
        ruin(pants_[0], [(L(-1, 54), L(-1, 47, 10), 2.8), (L(1, 78, 15), L(1, 70, 5), 1.2)], [(L(-1, 42), 2.2), (L(1, 72), 2.6)], skin_, 10)
    elif name == "amara":
        ruin(tops[0], [(A(-1, 26, -60), A(-1, 33, -50), 2.0), (A(1, 38, 20), A(1, 46, 40), 1.0)], [(A(-1, 34, 10), 2.8)], skin_, 11)
        ruin(tops[1], claws(F(14, 126), F(6, 104), (3.0, 1.2)) + [(B(-8, 118), B(-2, 98), 1.1)], [(F(10, 112), 3.4), (F(-12, 134), 2.4)], (.045, .045, .05), 12)
        ruin(pants_[0], [(L(1, 78, 20), L(1, 67, 8), 1.6), (L(-1, 36, 10), L(-1, 26, 25), 1.2)], [(L(1, 66, 10), 2.8), (L(-1, 78), 1.8)], skin_, 13)
    elif name == "elena":
        ruin(tops[0], claws(F(-3, 122), F(-12, 106), (2.4, 1.6), .50) + [(A(1, 8, 30), A(1, 19, 10), 1.0), (A(-1, 40, 20), A(-1, 48, 50), .8), (B(6, 132), B(0, 112), .9)], [(F(-8, 110), 3.0), (A(1, 15, 20), 2.4)], skin_, 14, .35)
        ruin(pants_[0], claws(L(1, 78, 10), L(1, 60, 30), (2.2, .8), .55) + [(L(-1, 53), L(-1, 47), 1.7)], [(L(1, 64, 20), 3.4), (L(-1, 40), 1.8)], skin_, 15, .35)
    elif name == "priya":
        ruin(tops[0], [], [(F(0, 118), 4.6), (F(-2, 132), 2.2)], skin_, 16)
        ruin(tops[1], [(A(1, 3, 30), A(1, 13, 10), 1.7), (A(-1, 26, -60), A(-1, 33, -40), 2.0), (F(-17, 108), F(-13, 92), 1.3)] + claws(B(10, 130), B(-6, 108), (3.4, 0)), [(F(-14, 114), 3.4), (A(1, 44, 40), 3.0), (B(3, 116), 3.0)], (.40, .33, .24), 17)
        ruin(pants_[0], [(L(-1, 54), L(-1, 47), 2.8), (L(1, 74, 25), L(1, 64, 12), 1.2)], [(L(-1, 44), 2.4), (L(1, 62), 2.6)], skin_, 18)
    elif name == "ye":
        ruin(tops[0], claws(F(12, 116), F(7, 100), (2.4, .8), .5) + [(F(-13, 92), F(-11, 83), 1.2), (B(4, 134), B(-3, 118), .9)], [(F(-3, 108), 6.0), (F(6, 126), 3.0), (F(-9, 136), 1.8), (A(-1, 10, 30), 2.2)], skin_, 19)
        ruin(pants_[0], [(L(1, 53), L(1, 47), 2.2), (L(-1, 70, 20), L(-1, 62, 10), 1.0)], [(L(-1, 76), 3.4), (L(1, 60), 2.0), (L(1, 24), 1.8)], skin_, 20)
    return out

# ---------------------------------------------------------------- who wears what

def dress(name): return fights(name, _dress(name))

def _dress(name):
    w, b = people.PEOPLE[name], BODIES[name]
    plug = lambda p: np.maximum(np.maximum(trunk(p, b) + .4, 134 - p[2]), np.abs(p[0]) - 10.5 + .2 * np.maximum(140 - p[2], 0))
    out = [] if name == "teo" else [Piece("torso", plug, ((-13, -16, 131), (13, 17, 161)), .4, 420, bare(w, b))]      # neck and chest below the collar
    if name == "manolo":                               # a rust-coloured sweater over a white collar, a visitor's badge, jeans
        t = lambda p: top(p, b, 1.5, 1.28, 90, 7.2, 0, 1.0, 1.1, cuff=.30, band=.35, seed=1)
        out += [top_piece(t, cloth((.225, .052, .022), "knit", .18, None, .9, .15, 1), 7000)]
        out += [Piece("torso", lambda p: collar(p, 7.0, 147.0, 152.8, 2.2), ((-14, -15, 140), (14, 15, 158)), .2, 900, cloth((.66, .64, .58), "weave", .15))]
        out += badge(t) + arms(w, b, .95)
        out += [pants_piece(lambda p: pants(p, b, 1.0, 101), cloth((.030, .042, .068), "denim", .4, seams(), .9, 0, 2))] + shoes("sneaker", (.33, .31, .28), (.62, .59, .52))
    elif name == "haruto":                             # shirt, dark waistcoat and white gloves of a taxi driver
        t = lambda p: top(p, b, .7, 1.93, 92, 7.6, 0, .9, .8, cuff=.18, seed=4)
        v = vest(b, 1.7, 93, .12, 23, 12.6, 8.0)
        def buttons(p, c, r):
            for h in (101, 107, 113, 119, 125): c = blend(c, (.42, .36, .22), step(.75, .6, np.hypot(p[0] - .9, p[2] - h)) * step(0, 2, p[1]))
            return c, r
        out += [top_piece(t, cloth((.60, .52, .38), "weave", .12, None, .8, 0, 5), 6000), Piece("torso", lambda p: collar(p, 7.6, 147.2, 153.0, .9), ((-14, -15, 140), (14, 15, 158)), .2, 900, cloth((.62, .55, .42), "weave", .1))]
        out += [top_piece(v, cloth((.030, .029, .033), "weave", .12, buttons, .7, .1, 6), 3600)]
        out += arms(w, b, 1.85, glove=cloth((.74, .72, .67), "smooth", .15, None, .7, 0, 7))
        out += [pants_piece(lambda p: pants(p, b, .9, 102, 4.0, 1.0, .55, .7, 7), cloth((.060, .056, .054), "weave", .2, seams(.6), .8, 0, 8))] + shoes("fine", (.018, .015, .014), (.015, .012, .01), dirt=.2)
    elif name == "tariq":                              # orange field vest over an olive shirt, cargo trousers, boots
        t = lambda p: top(p, b, .8, 1.10, 91, 7.0, 7, 1.0, .9, cuff=.35, seed=9)
        v = vest(b, 2.0, 93, 1.4, 20, 12.2, 7.8)
        scar = lambda p, c, r: (blend(c, np.array(w["tone"]) * 1.5 + .06, .7 * np.maximum.reduce([bell(cord([np.abs(p[0]), p[1], p[2]], q, 0.0), .28) for q in ([_go(E, (.42, .16, -.89), 6 + k), _go(_go(E, (.42, .16, -.89), 12 + k), (.6, .5, 0), 3)] for k in (0, 4, 8))]) * step(-1, 2, p[1]) * (p[0] > 0)), r)
        def scars(p, c, r):
            q = [np.abs(p[0]), p[1], p[2]]
            u, _ = along(q, E, W)
            k = np.maximum.reduce([bell(u * 26 - a - .9 * (p[1] - 1) - .5 * np.sin(p[1] * 2), .22) for a in (7, 10.5, 14, 19)]) * step(-3.0, -1.5, p[1]) * step(3.6, 2.4, p[1])
            return blend(c, np.array(w["tone"]) * [1.45, 1.25, 1.2] + .05, .75 * k), r - .1 * k
        out += [top_piece(t, cloth((.082, .084, .045), "weave", .25, None, .85, .15, 10), 5600), Piece("torso", lambda p: collar(p, 7.1, 146.6, 152.4, 3.2), ((-14, -15, 140), (14, 15, 158)), .2, 800, cloth((.088, .090, .048), "weave", .2))]
        out += [top_piece(v, cloth((.62, .135, .012), "weave", .22, bands((104,), (.55, .56, .55), 2.0, (.80, .62, .05)), .75, .1, 11), 4000)]
        out += boxes(lambda p: top(p, b, 2.0, 0, 93, 7.8, 0, .5, armhole=12.2, seed=21), [(8.5, 9, 126, 3.8, 4.2), (-8.5, 9, 126, 3.8, 4.2)], (.56, .12, .012), 1.0, "torso") + arms(w, b, .80, scars)
        base = lambda p: pants(p, b, 1.5, 102, 9.5, 1.6, 1.1, 1.0, 12)
        out += [pants_piece(base, cloth((.215, .155, .085), "weave", .4, seams(), .9, .15, 12))] + boxes(base, [(18, 0, 66, 6.0, 7.5), (-18, 0, 66, 6.0, 7.5)], (.20, .145, .08), 1.2)
        out += belt(b, (.05, .035, .02), 99.5, 1.8, 1.9) + shoes("boot", (.115, .062, .030), (.03, .025, .02), 2700, lace=(.16, .11, .05))
    elif name == "teo":                                # tank top, headphones around the neck, joggers
        t = lambda p: top(p, b, .55, 0, 90, 8.2, 11, .8, armhole=15.6, seed=14)
        def pattern(p, c, r):
            side, y, z = p
            k = step(-.1, .1, np.sin((z + 2.2 * np.abs(((side / 6) % 2) - 1)) * 2 * np.pi / 7)) * step(12, 11, np.abs(z - 121))
            return blend(c, (.60, .42, .035), k), r
        skin_ = lambda p: join(join(join(trunk(p, b), limb(p, (0, -2.4, 144), (0, -1.0, 153.5), 5.9, 5.5), 3), arm(p, b), 4.5), hand(p, b), 1.4)
        out += [Piece("torso", lambda p: np.maximum(skin_(p), 118 - p[2] + 200 * step(22, 25, np.abs(p[0])) * -1), ((-62, -22, 70), (62, 26, 162)), .36, 7600, bare(w, b))]
        out += [top_piece(t, cloth((.012, .175, .125), "weave", .18, pattern, .8, .1, 15), 4600)]
        ring = lambda p: join(cord([np.abs(p[0]), p[1], p[2]], [(0, -9.6, 152.2), (5.0, -8.6, 151.4), (8.8, -4.6, 151.2), (9.2, 0.2, 151.0)], .75), egg([np.abs(p[0]), p[1], p[2]], (8.3, 3.0, 150.4), (3.0, 1.9, 3.5), axes(-35)), 1.0)
        def cans(p, c, r):
            k = step(.4, 0, np.abs(egg([np.abs(p[0]), p[1], p[2]], (8.3, 3.0, 150.4), (2.2, 2.9, 2.6), axes(-35))))
            return blend(c, (.60, .42, .035), k), r
        out += [Piece("torso", ring, ((-15, -14, 140), (15, 12, 158)), .25, 1500, cloth((.030, .030, .032), "smooth", .1, cans, .4))]
        base = lambda p: pants(p, b, 1.3, 101, 8.5, .4, 1.0, 1.2, 16)
        out += [pants_piece(base, cloth((.050, .050, .055), "weave", .3, seams(.7, (.60, .42, .035)), .85, .1, 16))] + shoes("sneaker", (.60, .40, .035), (.70, .68, .62))
    elif name == "amara":                              # safety vest, work trousers with knee pads, boots
        t = lambda p: top(p, b, .8, 1.95, 90, 6.4, 0, 1.0, .8, cuff=.22, seed=17)
        v = vest(b, 2.0, 88, .25, 18, 12.2, 7.2)
        out += [top_piece(t, cloth((.055, .055, .062), "weave", .22, None, .9, .1, 18), 5600), top_piece(v, cloth((.36, .60, .018), "weave", .22, bands((99, 111), (.58, .59, .58), 2.3, (.62, .15, .012)), .7, .05, 19), 4200)]
        out += arms(w, b, 1.86)
        base = lambda p: pants(p, b, 1.4, 101, 9.5, 1.6, 1.0, 1.0, 20)
        out += [pants_piece(base, cloth((.105, .066, .036), "weave", .45, seams(), .9, .2, 20))]
        out += [Piece("legs", lambda p: patch(base(p), np.maximum(join(np.maximum(np.abs(np.abs(p[0]) - 10.3) - 5.2, np.abs(p[2] - 51.5) - 7.0), 0 * p[0] + 9, .1), -p[1]), 1.3 - .25 * step(.2, .8, np.sin(p[2] * 1.6))), ((-18, 0, 42), (18, 18, 61)), .3, 900, cloth((.022, .021, .021), "leather", .3, None, .7, .2))]
        out += belt(b, (.16, .085, .035), 98.5, 2.1, 1.9) + boxes(lambda p: trunk(p, b) - 1.9, [(17, -2, 94, 4.4, 5.0)], (.15, .08, .033), 3.0, "legs", "leather") + shoes("boot", (.26, .15, .058), (.04, .03, .02), 2700, .94, (.05, .04, .03))
    elif name == "elena":                              # wetsuit
        def panels(p, c, r):
            side, y, z = p
            x = np.abs(side)
            k = np.maximum(step(-.3, .3, x - 9.2 - .012 * (z - 118) ** 2 * (z > 88)) * (z > 95) * (x < 17.5) * step(4, 0, z - 143), step(.5, 0, np.abs(y + .5) - 2.6) * (z < 95))
            q = [x, y, z]
            u, _ = along(q, E, W)
            k = np.maximum(k, step(.02, .05, u) * (x > 24))
            c = blend(c, (.016, .015, .018), np.clip(k, 0, 1))
            edge = bell(np.abs(x - 9.2 - .012 * (z - 118) ** 2), .22) * (z > 90) * (z < 143) * (x < 17)
            c = blend(c, (.42, .30, .50), .8 * edge)
            zip_ = step(.42, .3, x) * step(4, 6, y) * (z > 118)
            return blend(c, (.35, .34, .33), zip_), r
        suit = cloth((.150, .028, .265), "smooth", .15, panels, .52, .08, 22)
        t = lambda p: top(p, b, .22, 1.90, 95, 6.0, 0, .35, .22, cuff=.14, seed=23, drape=0, over=0)
        out += [top_piece(lambda p: np.minimum(t(p), np.maximum(np.abs(neck_tube(p, 6.3)) - .35, np.maximum(p[2] - 153.4 - .10 * -p[1], 146 - p[2]))), suit, 6200)] + arms(w, b, 1.82)
        watch = lambda p: join(np.maximum(np.abs(arm(p, b, .55)) - .28, np.abs(sleeve_end([np.abs(p[0]), p[1], p[2]], 1.78)) - 1.3), np.maximum(egg(p, _go(_go(E, (.42, .16, -.89), 20.3), (.95, 0, .3), 3.3), (1.3, 2.4, 2.4)), -p[0]), .3)
        out += [Piece("torso", lambda p: np.maximum(watch(p), 20 - p[0]), ((34, -8, 92), (52, 14, 112)), .2, 500, flat((.03, .03, .03), .35), rigid=True)]
        out += [pants_piece(lambda p: np.maximum(pants(p, b, .25, 97, 9.0, .1, .45, .5, 24), -500), suit, 5000)] + belt(b, (.022, .021, .024), 96.0, 2.2, .6, .7) + shoes("neo", (.022, .021, .025), (.05, .05, .05), 1500, .92)
    elif name == "priya":                              # field jacket, strap and pouches
        inner = lambda p: top(p, b, .5, 0, 92, 8.0, 6, .6, armhole=12.0, seed=25, over=1.2)
        t0 = lambda p: top(p, b, 1.7, 1.90, 86, 8.2, 0, 1.15, 1.1, cuff=.30, seed=26, over=2.4)
        def jacket(p):
            side, y, z = p
            gap = np.maximum(np.abs(side) - 1.2 - .20 * np.maximum(z - 122, 0) - .10 * np.maximum(104 - z, 0), -y)
            return np.maximum(cut(t0(p), gap, .3), -np.maximum(trunk(p, b) - .75, -400))
        out += [top_piece(inner, cloth((.58, .50, .38), "weave", .12, None, .85, 0, 27), 2600), top_piece(jacket, cloth((.030, .105, .040), "weave", .25, None, .85, .15, 28), 7000)]
        out += [Piece("torso", lambda p: collar(p, 8.4, 145.6, 152.4, 4.2, .5, .4), ((-16, -16, 138), (16, 16, 158)), .22, 1000, cloth((.033, .113, .043), "weave", .2))] + arms(w, b, 1.82)
        strap = lambda p: patch(t0(p), path2(p[0], p[2], [(-11, 150), (15, 97)], 1.5), .4)
        out += [Piece("torso", strap, ((-16, -28, 92), (26, 40, 154)), .34, 900, cloth((.10, .055, .025), "leather", .2, None, .6, .3))]
        out += boxes(t0, [(8.4, 9, 128, 3.4, 3.6), (-8.4, 9, 128, 3.4, 3.6)], (.027, .096, .037), .8, "torso") + boxes(lambda p: trunk(p, b) - 2.4, [(17, -2, 94, 6.0, 6.5)], (.115, .064, .030), 4.2, "torso", "leather")
        out += [pants_piece(lambda p: pants(p, b, 1.1, 101, 9.5, 1.2, 1.0, 1.0, 29), cloth((.25, .19, .115), "weave", .4, seams(), .9, .15, 29))] + shoes("boot", (.085, .046, .024), (.03, .025, .02), 2700, .90, (.20, .14, .07))
    elif name == "ye":                                 # a nurse's tunic
        t = lambda p: top(p, b, 1.9, .62, 82, 7.0, 13, 1.1, 2.0, cuff=.15, seed=30)
        def tunic(p, c, r):
            side, y, z = p
            hole = join(neck_hole(p, 7.0), limb(p, (0, 8, 153), (0, 13, 140), 5.25, .8), 1.5)
            return blend(c, (.62, .72, .66), step(1.5, 1.2, hole) * step(140, 141, z + 5)), r
        out += [top_piece(t, cloth((.200, .430, .345), "weave", .15, tunic, .85, 0, 31), 6200)] + boxes(t, [(8, 9, 93, 4.6, 5.0), (-8, 9, 93, 4.6, 5.0)], (.19, .415, .33), .55, "torso")
        out += arms(w, b, .50, tris=2600)
        pen = lambda p: patch(t(p), np.maximum(np.maximum(np.abs(p[0] - 7.6) - 1.9, np.abs(p[2] - 129) - 2.3), -p[1]), .6)
        out += [Piece("torso", pen, ((3, 0, 124), (12, 30, 134)), .18, 160, flat((.72, .71, .66), .35), rigid=True)]
        watch = lambda p: np.maximum(np.maximum(np.abs(arm(p, b, .35)) - .3, np.abs(sleeve_end([np.abs(p[0]), p[1], p[2]], 1.80)) - 1.0), 20 - p[0])
        out += [Piece("torso", watch, ((34, -8, 92), (52, 14, 112)), .2, 400, flat((.11, .06, .03), .5), rigid=True)]
        out += [pants_piece(lambda p: pants(p, b, 1.3, 101, 4.2, 1.8, .9, .8, 33), cloth((.185, .400, .320), "weave", .3, seams(.75), .85, 0, 33))] + shoes("clog", (.66, .64, .60), (.60, .58, .53), 1500, .90)
    return out
