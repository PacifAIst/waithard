"""Colours, hair and clothes of the new people. The clothes are those of version 1, laid over the new bodies. The cap is new."""
import numpy as np
from scipy.spatial import cKDTree
from clay import *
import body, clothes, hair, human, people
from clothes import Piece, blend, cloth

HEAD = body.HEAD
base = {k: dict(v) for k, v in people.PEOPLE.items()}
def like(name, **k): return {**base[name], "pores": 1.0, "widths": None, "move": (), "long": 1.0, "high": 1.0, "eyes": 1.0, "crook": 0.0, "wide": 1.0, "slant": 0.0, "nose": 1.0, "cap": False, "brow_hair": None, **k}

LOOKS = {
    "manolo": like("manolo", tone=(.50, .265, .165), folds=.85, bags=.85, beard=.62, brows=1.15, brow_line=.35, lipstick=(.80, .52, .50), cap=True, cuts=[([(4.4, 7.6, -2.6), (5.6, 6.4, -3.5)], .10)]),
    "naoto": like("naoto", whiskers="", tone=(.47, .285, .175), folds=1.7, bags=1.4, brow_line=.5, brow_in=-.35, brow_out=.05, lipstick=(.80, .58, .56), pores=1.5, line=1.4, bald=.8, cuts=[([(-2.6, 8.7, 5.2), (-1.5, 9.1, 4.2)], .10)]),
    "tariq": like("tariq", tone=(.37, .195, .108), folds=1.0, bags=.6, brow_line=.15, brow_in=-.35, brow_out=.2, cuts=[([(3.9, 8.6, 3.6), (3.5, 8.8, 1.6)], .09), ([(0, 10.8, -2.2), (.9, 10.2, -2.6)], .09)]),
    "teo": like("teo", tone=(.205, .094, .048), folds=.35, beard=.35, brow_line=.35, lipstick=(.92, .60, .58), cuts=[([(-1.3, 9.1, -8.9), (-1.7, 8.8, -9.8)], .10)]),
    "amara": like("amara", tone=(.108, .046, .025), folds=.25, brow_line=.55, lipstick=(1.05, .62, .66), cuts=[([(-5.0, 6.8, 3.4), (-4.6, 7.4, 2.4)], .12)]),
    "elena": like("elena", tone=(.66, .43, .34), folds=.12, bags=.55, brow_line=.55, brow_in=.2, brow_out=-.05, brows=.6, lipstick=(.90, .50, .50), freckles=1.0, cuts=[([(.75, 9.6, -5.0), (.80, 9.4, -5.6)], .12), ([(-3.9, 7.6, -3.4), (-5.2, 6.2, -4.2)], .08)]),
    "priya": like("priya", hair=(.33, .180, .058), brow_hair=(.055, .028, .013), tone=(.36, .178, .100), folds=.10, bags=.15, brow_line=.55, brow_in=-.05, brow_out=.08, lipstick=(.98, .40, .42), pores=.7, grime=.5, cuts=[([(4.2, 7.6, -2.9), (5.2, 6.5, -3.6)], .07)]),
    "ye": like("ye", tone=(.56, .355, .235), folds=1.05, bags=.6, brow_line=.6, lipstick=(.86, .50, .50), pores=1.0, cuts=[([(-3.6, 8.0, -3.0), (-4.6, 7.0, -3.4)], .08)]),
}
BODY = {"naoto": dict(fat=0.0)}

def neck(low, wide=11.0): return lambda q: (q[:, 2] > low + .10 * np.maximum(q[:, 1], 0) * 0) & (np.abs(q[:, 0]) < wide + 1.2 * np.maximum(q[:, 2] - 146, 0)) & (q[:, 2] - .55 * np.abs(q[:, 0]) * 0 > low)
OPEN = {n: neck(137.0) for n in LOOKS} | {"teo": neck(141.0, 9.0), "priya": neck(141.0, 9.0), "ye": neck(133.0, 10.0), "elena": neck(144.0, 9.0), "naoto": neck(140.0)}

NONE = object()

# ---------------------------------------------------------------- Priya: a wrap blouse of emerald silk, a high pencil skirt with a slit, bare legs, tall boots, gold. It was an elegant evening once

GOLD = (.56, .36, .10)
def scraped(p, c, r):
    """Bare legs after weeks in a shack: dusty knees, scratches, some blood. Short dark trousers under the skirt."""
    side, y, z = p
    small = clouds(side * 1.5, y * 1.5, z * 1.5, 3, 5)
    dirt = step(-.05, .55, clouds(side * .24, y * .24, z * .24, 4, 70) + .45 * bell(z - 51, 5) * step(0, 4, y))
    c = blend(c, clothes.DIRT * .8, .45 * dirt * (.8 + .4 * small))
    scratch = step(.80, .93, 1 - np.abs(cloud(side * .50 + z * .35, y * .5, z * .12, 71)) * 6) * step(.02, .30, cloud(side * .15, y * .15, z * .15, 72))
    c = blend(c, clothes.BLOOD * 1.8 + c * .15, .8 * scratch)
    wet = step(.36, .52, clouds(side * .24, y * .24, z * .20, 3, 73) + .30 * bell(z - 53, 4) * (side > 0) * step(0, 4, y))
    c, r = blend(c, clothes.BLOOD, .82 * wet), r * (1 - .25 * wet)
    k = step(83.6, 84.2, z)
    return blend(c, (.012, .011, .012), k), np.where(k > .5, .85, r)

def evening(one):
    w, b = one.w, body.BODIES["priya"]
    open_ = lambda p: np.maximum(np.abs(p[0]) - .15 - .36 * np.maximum(p[2] - 126, 0), np.maximum(1 - p[1], 125 - p[2]))           # down to between the breasts
    def blouse(p): return clothes.cut(clothes.top(p, b, .42, 1.55, 98, 8.6, 0, .30, .55, seed=25, drape=0, over=0, worn=False), open_(p), .35)
    def silk(p, c, r):
        side, y, z = p
        fold = np.abs(side - .32 * (z - 126)) * step(126, 125, z) * (y > 0) + 9 * ((z > 126) | (y <= 0))                       # one side lies over the other
        c = c * (1 - .45 * bell(fold, .28))[:, None]
        k = bell(open_(p) - .45, .34) * (z > 124)
        cuffs = bell(clothes.sleeve_end([np.abs(side), y, z], 1.55) + .75, .28) * (np.abs(side) > 20)
        k = np.clip(k + cuffs, 0, 1)
        return blend(c, GOLD, k), r * (1 - .3 * k)
    out = [clothes.top_piece(blouse, cloth((.010, .105, .056), "smooth", .20, silk, .54, .10, 28, .62), 6000, .36)]
    A, B, F = clothes.A, clothes.B, clothes.F
    clothes.ruin(out[0], clothes.claws(F(-13, 113), F(-6, 103), (1.6, 1.8), .55) + [(A(1, 8, 20), A(1, 16, 10), 1.1), (A(-1, 30, 20), A(-1, 37, 40), .8)] + clothes.claws(B(8, 128), B(-3, 112), (2.6, 1.0), .55),
                 [(F(-9, 108), 3.0), (A(1, 14, 15), 2.4), (F(11, 121), 1.7), (B(2, 118), 3.0), (A(-1, 34, 30), 1.8)], np.array(w["tone"]), 16, .35)
    out += clothes.arms(w, b, 1.50)
    slit = lambda p: np.maximum(np.abs(p[0] - 8.2) - .17 * np.maximum(83 - p[2], 0), 1 - p[1])
    def outside(p):
        side, y, z = p
        wide, deep = body.blend_(z, (62, 76, 88, 96, 104), (15.6, 17.0, 17.4, 15.8, 11.0)), body.blend_(z, (62, 76, 88, 96, 104), (10.0, 11.0, 11.4, 10.2, 7.4))
        r_ = np.sqrt((side / wide) ** 2 + ((y + .4) / deep) ** 2 + 1e-9)
        d = join((r_ - 1) * np.minimum(wide, deep), body.trunk(p, b) - .62, 3.0)
        return join(d, body.leg(p, b, .75), 2.5) - .10 * creases_(p) * step(88, 98, z)
    def skirt(p):
        z = p[2]
        d = np.maximum(np.maximum(outside(p), z - 105.5), 63.5 + clothes.rag(p[0], p[1], 33, 2.2) - z)
        d = np.maximum(d, -np.maximum(outside(p) + .6, z - 90))                         # hollow below, for the legs
        return clothes.cut(d, slit(p), .2)
    def line_(p, c, r):
        side, y, z = p
        k = bell(slit(p) - .45, .20) * step(84, 82, z) * (y > 0) + bell(z - 105.0, .3)
        c = c * (1 - .5 * bell(np.abs(side) - 6.5, .2) * step(88, 92, z))[:, None]                # darts
        return blend(c, GOLD, np.clip(k, 0, 1)), r
    s = Piece("legs", skirt, ((-28, -24, 58), (28, 24, 109)), .30, 4200, cloth((.020, .018, .022), "smooth", .22, line_, .66, .12, 34, .55))
    s.skirt = True
    out.append(clothes.ruin(s, [(F(-9, 82), F(-5, 72), 1.2), (F(-12, 74), F(-13, 67), .8), (B(14, 80), B(12, 69), .9)], [(F(-7, 77), 2.8), (F(13, 88), 2.0), (B(-14, 74), 1.8)], np.array(w["tone"]) * .8, 35))
    shaft = lambda p: np.maximum(np.maximum(clothes.leg(p, b, .55) - .14 * bell(p[2] - 45.4, .8), p[2] - 46.2 - .10 * p[1]), 7 - p[2])
    out += [Piece("legs", shaft, ((-22, -16, 3), (22, 14, 50)), .3, 2200, cloth((.032, .017, .012), "leather", .12, None, .42, .15, 37, .4))]
    out += clothes.shoes("boot", (.032, .017, .012), (.02, .016, .014), 2200, .88, (.05, .03, .02), .15)
    strap = clothes.belt(b, (.030, .016, .012), 101.8, .85, 1.35, .3)
    strap[1].look = clothes.flat(GOLD, .3)
    chain = lambda p: clothes.patch(body.trunk(p, b), np.maximum(clothes.path2(np.abs(p[0]), p[2], [(7.6, 153), (5.6, 144), (.1, 134.5)], .13), 0 - p[1]), .16)
    drop = lambda p: clothes.patch(body.trunk(p, b), np.maximum(np.abs(p[0]) * 1.5 + np.abs(p[2] - 133.4) - 1.1, -p[1]), .32)
    out += strap + [Piece("torso", chain, ((-10, -2, 131), (10, 22, 156)), .13, 700, clothes.flat(GOLD, .3)), Piece("torso", drop, ((-3, 0, 130), (3, 22, 136)), .12, 160, clothes.flat((.02, .30, .14), .15))]
    return out

def dress(name, one, Skin, below):
    """The clothes of version 1. What was skin there is the real body here."""
    old = clothes.bare
    clothes.bare = lambda w, b, extra=None, hurt=1.0: (NONE, extra)
    out = evening(one) if name == "priya" else clothes.dress(name)
    clothes.bare = old
    keep, legs = [], None
    for p in out:
        if isinstance(p, Skin):
            if isinstance(p.look, tuple) and p.look[0] is NONE: p.look = None
            keep.append(p)
        elif p.look[0] is NONE or getattr(p.look[0], "of", None) is NONE: legs = p.look[1] if p.part == "legs" else legs
        else: keep.append(p)
    q = one.v[one.faces].mean(1)
    open_ = OPEN[name](q)
    arm = sum(one.parts[f"{n}{s}"] for n in ("arm", "fore", "hand") for s in "LR")[one.faces].mean(1)
    trunk = (one.parts["trunk"][one.faces].mean(1) > .2) & ~open_
    if name == "teo":
        keep = [p for p in keep if not isinstance(p, Skin)] + [Skin("torso", one, one.faces[~open_ & (((arm > .05) | trunk) & (q[:, 2] > 121) | (arm > .5))])]
    if name == "priya":
        keep.append(Skin("torso", one, one.faces[trunk & (arm < .5) & (q[:, 2] > 98) & (q[:, 2] < 152)]))
        s = Skin("legs", one, one.faces[(arm < .3) & (q[:, 2] > 15) & (q[:, 2] <= 99)])
        s.extra = scraped
        keep.append(s)
    if name == "manolo": keep += cap(one)
    return keep

# ---------------------------------------------------------------- Manolo's cap

def edge(p): return 3.0 + .27 * p[1]                   # low at the back, and just above the brows in front

def cap(one):
    """A worn cap with our three Z on it. Charcoal, with a rust-coloured peak."""
    skull = one.skull()
    local = lambda p: [p[i] - HEAD[i] for i in range(3)]
    def crown(p):
        x, y, z = p
        d = join(skull(p) - .95, egg(p, (0, -1.2, 3.4), (8.35, 10.7, 8.9)), 1.6)
        d = join(d, egg(p, (0, 3.6, 5.4), (6.6, 6.2, 6.3)), 2.0)                            # a stiff front
        t = np.arctan2(x, y + .8)
        seam = np.min([np.abs(np.sin(t - a)) * np.hypot(x, y + .8) for a in np.radians([0, 60, 120])], 0)
        d = d + .10 * bell(seam, .13) * step(12.6, 11, z) - .05 * bell(seam - .42, .10)
        d = d - .12 * creases_(p) * step(4, 9, z) * step(4, -2, y)
        d = both(d, edge(p) - z, .25)
        return np.minimum(d, egg(p, (0, -.9, 12.55), (.75, .75, .42)))
    def peak(p):
        x, y, z = p
        zb = edge([0, 8.6, 0]) + .35 - .17 * (y - 8.6) - .030 * x * x
        plan = (np.sqrt((x / 7.5) ** 2 + (np.maximum(y - 7.0, 0) / 9.4) ** 2 + 1e-9) - 1) * 7.5
        return both(both(plan, np.abs(z - zb) - .20, .15), 5.0 - y, .2) * .85
    def zs(p):
        """Distance to three Z, sewn on the front. Each is larger than the one before."""
        x, _, z = p
        d = 9 + 0 * x
        for cx, cz, s in ((-2.35, 7.0, .85), (-.35, 8.0, 1.25), (2.15, 9.3, 1.70)):
            d = np.minimum(d, cord([x, 0 * x, z], [(cx - s * .8, 0, cz + s * .8), (cx + s * .8, 0, cz + s * .8), (cx - s * .8, 0, cz - s * .8), (cx + s * .8, 0, cz - s * .8)], .13 * s + .05))
        return d
    def sewn(p, c, r):
        q = local(p)
        k = step(.06, -.05, zs(q)) * step(3, 5, q[1])
        c = blend(c, np.array([.66, .60, .48]), k)
        rim = bell(q[2] - edge(q) - 1.35, .07) + bell(q[2] - edge(q) - .55, .07)
        return blend(c, c * 2.0 + .02, .6 * np.clip(rim, 0, 1)), r
    def rows(p, c, r):
        x, y, z = local(p)
        plan = np.sqrt((x / 7.5) ** 2 + (np.maximum(y - 7.0, 0) / 9.4) ** 2)
        k = np.max([bell(plan - a, .008) for a in (.95, .86, .77, .68, .59)], 0)
        return blend(c, c * .45, .7 * k), r
    a = Piece("head", lambda p: crown(local(p)), (HEAD + [-10.5, -13.5, -2], HEAD + [10.5, 12, 15]), .24, 3000, cloth((.034, .036, .043), "weave", .18, sewn, .85, .35, 41, .55))
    b = Piece("head", lambda p: peak(local(p)), (HEAD + [-9.5, 3, -2], HEAD + [9.5, 18.5, 9]), .18, 1500, cloth((.30, .070, .020), "weave", .18, rows, .8, .3, 42, .55))
    for q in (a, b): q.bone, q.scale = "head", .8
    return [a, b]

def creases_(p): return clouds(p[0] * .35, p[1] * .35, p[2] * .35, 3, 88)

# ---------------------------------------------------------------- hair

_scalp, _grow, _comb = people.scalp, hair.grow, hair.comb
# Where hair begins, all around the head: close above the ear, a sideburn in front of it, and down behind it
LINE = ((0, 7.3), (18, 7.7), (33, 8.3), (45, 6.9), (53, 4.4), (60, 1.6), (66, -1.0), (73, -2.7), (81, -2.9), (86, -1.3), (90, .15), (95, .50), (102, .80), (108, .65), (113, 0), (117, -1.5), (121, -3.6), (126, -5.2), (142, -8.3), (180, -9.2))
def beside(p):
    """How close hair is to the top and the back of an ear, 0 to 1."""
    one = make_now()
    if not hasattr(one, "ears"): one.ears = cKDTree(one.v[:human.BODY][one.a["ear"][:human.BODY] > .5] - HEAD)
    return step(2.6, .5, one.ears.query(np.stack(p, 1))[0])
def comb(p, n, w):
    """Above the ears, hair goes back and not down, or it would hang over them."""
    d = _comb(p, n, w)
    if w["style"] in ("loose", "long"): return d
    k = beside([p[:, i] for i in range(3)])[:, None]
    back = np.array([0, -1.0, -.30]) - (n @ np.array([0, -1.0, -.30]))[:, None] * n
    return hair.unit(d * (1 - .85 * k) + hair.unit(back) * .85 * k)
def sides(p, top, w):
    k = beside([p[:, i] for i in range(3)])
    return (.62 + .38 * top) * (1 - .12 * k), (.60 + .40 * top) * (1 - .25 * k), (.80 + .20 * top) * (1 - .40 * k)
def scalp(p, w):
    q = people.bend(p, w)
    g = people._scalp(q, w)
    turn = np.degrees(np.arctan2(np.abs(q[0]), q[1]))
    g = g + w["nape"] * (step(98, 122, turn) - step(117, 132, turn))                  # a shaved neck begins behind the ear, not above it
    if w["cap"] and not getattr(people, "plain", False): g = np.where(p[2] > edge(p) + .9, -1.0, g)         # nothing grows through the cap
    return g

def hairs(root, way, long_, out, wide, bend_=0.0):
    """Single hairs: thin, pointed, two pieces each."""
    side = hair.unit(np.cross(way, out)) * wide / 2
    mid = root + way * long_[:, None] * .55
    tip = root + way * long_[:, None] + bend_ * long_[:, None]
    P = np.stack([root - side, root + side, mid - side * .7, mid + side * .7, tip - side * .1, tip + side * .1], 1)
    i = np.arange(len(root))[:, None] * 6
    F = np.concatenate([i + [0, 1, 3, 2], i + [2, 3, 5, 4]])
    U = np.tile(np.array([[3.4, .1], [3.6, .1], [3.4, .2], [3.6, .2], [3.4, .3], [3.6, .3]]) / [8, 1], (len(root), 1))
    return P.reshape(-1, 3), F, U, np.repeat(out, 6, 0)

def brows(one, w, skull, rng):
    """Brows, hair by hair: upright at the nose, and lying down towards the temple."""
    path = np.array(people.brow_path(w))
    out = []
    for s in (-1, 1):
        n = int(150 * (.55 + .45 * w["brows"]))
        t = rng.random(n) ** .9
        f = t * 3; k = np.minimum(f.astype(int), 2)
        c = path[k] + (path[k + 1] - path[k]) * (f - k)[:, None]
        thick = (.42 * np.interp(t, (0, .15, .6, 1), (.55, 1, .8, .15))) * (.55 + .45 * w["brows"])
        z = c[:, 2] + w["brow_line"] + (rng.random(n) - .5) * 2 * thick + (w["lift"] if s < 0 else 0)
        at = np.stack(one.place([s * c[:, 0], np.full(n, 8.4) - .10 * np.maximum(c[:, 0] - 2, 0) ** 2, z]), 1)
        y = np.linspace(-1.6, 1.6, 33)
        q = [np.repeat(at[:, i], 33).reshape(n, 33) + (y if i == 1 else 0) for i in range(3)]
        at[:, 1] += y[np.abs(skull(q)).argmin(1)]
        m = np.stack(slope(skull, [at[:, i] for i in range(3)], .3), 1)
        way = np.stack([s * (.35 + .9 * t), 0 * t, .95 * (1 - t) - .35 * t - 1.1 * (z - c[:, 2] - w["brow_line"]) * t], 1) + rng.normal(0, .13, (n, 3))
        way = hair.unit(way - (way * m).sum(1, keepdims=True) * m + .16 * m)
        out.append(hairs(at - .03 * m, way, rng.uniform(.45, .85, n) * (1 - .3 * t), m, .055 * w["brows"] ** .5, -.10 * m))
    return out

def lashes(one, w, rng):
    """Along the strips that the plugin's head has for them."""
    out = []
    for k, (side, row) in enumerate((s, i) for s in "lr" for i in (1, 2)):
        used = np.unique(one.F[np.array(one.names[f"helper-{side}-eyelashes-{row}"])])
        p, at = one.v[used] - HEAD, one.eye["lr".index(side)][0] - HEAD
        d = p - at
        far, t = np.linalg.norm(d, axis=1), np.arctan2(d[:, 0], d[:, 1])
        cells = np.linspace(t.min(), t.max(), 10)
        rows = [(np.abs(t - c) < (cells[1] - cells[0]) * .8) for c in cells]
        a = np.array([p[m][far[m].argmin()] for m in rows]); b = np.array([p[m][far[m].argmax()] for m in rows])
        upper = b[:, 2].mean() > 0 or a[:, 2].mean() > 0
        n = int((70 if upper else 34) * (.6 + .4 * w["lashes"]))
        u = np.sort(rng.random(n)) * 9
        i = np.minimum(u.astype(int), 8); f = (u - i)[:, None]
        root, tip = a[i] * (1 - f) + a[i + 1] * f, b[i] * (1 - f) + b[i + 1] * f
        way = tip - root + rng.normal(0, .05, root.shape)
        long_ = np.linalg.norm(way, axis=1) * rng.uniform(.65, 1.0, n) * (.75 + .25 * min(w["lashes"], 1.5)) * (1 if upper else .7)
        way = hair.unit(way)
        o = hair.unit(np.cross(way, np.gradient(root, axis=0)))
        out.append(hairs(root, way, long_, o * np.where(o[:, 2:] > 0, 1, -1), .030, np.array([0, 0, .18 if upper else -.1])))
    return out

def grow(w, trunk=None):
    """All hair. Brows and lashes are single hairs here."""
    one = make_now()
    under = trunk if w["style"] != "long" or trunk is None else lambda p: trunk(p) + .5        # her blouse is thin and has no collar
    v, f, uv, n = _grow(w, under)
    rng = np.random.default_rng(w["seed"] + 50)
    for P, F, U, N in brows(one, w, one.skull(), rng) + lashes(one, w, rng):
        f = np.concatenate([f, F + len(v)])
        v, uv, n = np.concatenate([v, P]), np.concatenate([uv, U]), np.concatenate([n, N])
    return v, f, uv, n

def no_face_hair(pile, w, skull, rng):
    hair.grow.face = pile.count
    return pile.all()

make_now = None
def patch(now):
    global make_now
    make_now = now
    people.scalp, hair.grow, hair._face_hair, hair.comb, hair.SIDES, people.LINE = scalp, grow, no_face_hair, comb, sides, LINE
