"""Colours, hair and clothes of the new people. The clothes are those of version 1, laid over the new bodies. The cap is new."""
import numpy as np
from scipy.spatial import cKDTree
from clay import *
import body, clothes, hair, human, people
from clothes import Piece, blend, cloth

HEAD = body.HEAD
base = {k: dict(v) for k, v in people.PEOPLE.items()}
def like(name, **k): return {**base[name], "pores": 1.0, "widths": None, "move": (), "long": 1.0, "high": 1.0, "eyes": 1.0, "crook": 0.0, "wide": 1.0, "slant": 0.0, "nose": 1.0, "cap": False, **k}

LOOKS = {
    "manolo": like("manolo", tone=(.50, .265, .165), folds=.85, bags=.85, beard=.62, brows=1.15, brow_line=.35, lipstick=(.80, .52, .50), cap=True, cuts=[([(4.4, 7.6, -2.6), (5.6, 6.4, -3.5)], .10)]),
    "naoto": like("naoto", whiskers="", tone=(.47, .285, .175), folds=1.7, bags=1.4, brow_line=.5, brow_in=-.35, brow_out=.05, lipstick=(.80, .58, .56), pores=1.5, line=1.4, bald=.8, cuts=[([(-2.6, 8.7, 5.2), (-1.5, 9.1, 4.2)], .10)]),
    "tariq": like("tariq", tone=(.37, .195, .108), folds=1.0, bags=.6, brow_line=.15, brow_in=-.35, brow_out=.2, cuts=[([(3.9, 8.6, 3.6), (3.5, 8.8, 1.6)], .09), ([(0, 10.8, -2.2), (.9, 10.2, -2.6)], .09)]),
    "teo": like("teo", tone=(.205, .094, .048), folds=.35, beard=.35, brow_line=.35, lipstick=(.92, .60, .58), cuts=[([(-1.3, 9.1, -8.9), (-1.7, 8.8, -9.8)], .10)]),
    "amara": like("amara", tone=(.108, .046, .025), folds=.25, brow_line=.55, lipstick=(1.05, .62, .66), cuts=[([(-5.0, 6.8, 3.4), (-4.6, 7.4, 2.4)], .12)]),
    "elena": like("elena", tone=(.66, .43, .34), folds=.12, bags=.55, brow_line=.55, brow_in=.2, brow_out=-.05, brows=.6, lipstick=(.90, .50, .50), freckles=1.0, cuts=[([(.75, 9.6, -5.0), (.80, 9.4, -5.6)], .12), ([(-3.9, 7.6, -3.4), (-5.2, 6.2, -4.2)], .08)]),
    "priya": like("priya", tone=(.36, .178, .100), folds=.10, bags=.15, brow_line=.55, brow_in=-.05, brow_out=.08, lipstick=(.98, .40, .42), pores=.7, grime=.5, cuts=[([(4.2, 7.6, -2.9), (5.2, 6.5, -3.6)], .07)]),
    "ye": like("ye", tone=(.56, .355, .235), folds=1.05, bags=.6, brow_line=.6, lipstick=(.86, .50, .50), pores=1.0, cuts=[([(-3.6, 8.0, -3.0), (-4.6, 7.0, -3.4)], .08)]),
}
BODY = {"naoto": dict(fat=0.0)}

def neck(low, wide=11.0): return lambda q: (q[:, 2] > low + .10 * np.maximum(q[:, 1], 0) * 0) & (np.abs(q[:, 0]) < wide + 1.2 * np.maximum(q[:, 2] - 146, 0)) & (q[:, 2] - .55 * np.abs(q[:, 0]) * 0 > low)
OPEN = {n: neck(137.0) for n in LOOKS} | {"teo": neck(141.0, 9.0), "priya": neck(141.0, 9.0), "ye": neck(133.0, 10.0), "elena": neck(144.0, 9.0), "naoto": neck(140.0)}

NONE = object()

def dress(name, one, Skin, below):
    """The clothes of version 1. What was skin there is the real body here."""
    old = clothes.bare
    clothes.bare = lambda w, b, extra=None, hurt=1.0: (NONE, extra)
    out = clothes.dress(name)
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
        s.extra = legs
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
    g = people._scalp(people.bend(p, w), w)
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
    under = trunk if w["style"] != "long" or trunk is None else lambda p: trunk(p) - .8        # a collar is under long hair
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
