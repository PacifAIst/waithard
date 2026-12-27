"""Hair: ribbons that grow out of the head, follow a direction and fall. Strands are painted on them."""
import numpy as np
from clay import *
import people

def strands(seed=3, size=1024):
    """One picture with 8 ribbons, the last 4 with some grey: brightness, how grey, and what is seen through."""
    rng = np.random.default_rng(seed)
    pic, see = np.zeros((size, size, 2)), np.zeros((size, size))
    wide = size // 8
    v = np.arange(size) / size                                    # 0 is the root, 1 the tip
    rows = np.arange(size)
    for r in range(8):
        for _ in range(105):
            u0, u1 = rng.uniform(.06, .94), rng.uniform(-.08, .08)
            end = rng.uniform(.6, 1.0) if rng.random() < .8 else rng.uniform(.3, .7)
            mid = .5 + (u0 - .5) * (1 - .5 * v ** 1.7) + u1 * v + rng.uniform(-.035, .035) * np.sin(v * 5 + rng.random() * 6)
            thick = rng.uniform(.7, 1.9) * np.clip((end - v) / .3, 0, 1) ** .6
            light, grey = rng.uniform(.4, 1.8), float(r >= 4 and rng.random() < .33)
            for o in range(-2, 3):
                hit = (np.abs(o) <= thick) & (thick > .15)
                col = np.clip((mid * wide + o).astype(int), 2, wide - 3) + r * wide
                pic[rows[hit], col[hit]] = (light * (1 - .18 * abs(o)), grey)
                see[rows[hit], col[hit]] = 1
        if r == 3:                                              # one ribbon without gaps, for ropes
            empty = see[:, r * wide:(r + 1) * wide] == 0
            pic[:, r * wide:(r + 1) * wide][empty] = (.5, 0)
            see[:, r * wide:(r + 1) * wide] = 1
    return pic, see

SIDES = None                                                   # the new people: (closer, thinner, shorter) for hair at the sides

TIE = dict(ponytail=(0, -10.6, 2.6), tail=(0, -10.4, 4.2), dreads=(0, -10.6, 5.0), braids=(0, -10.6, 1.5))

def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)

def split(p): return [p[:, i] for i in range(3)]

def comb(p, n, w):
    """Where hair wants to go at this place, along the head."""
    x, y, z = split(p)
    top, style = step(5.0, 9.0, z), w["style"]
    side = np.where(x >= 0, 1.0, -1.0)
    if style in TIE:
        d = np.array(TIE[style]) - p
    elif style == "combed":
        d = np.stack([.75 * top + .1 * side * (1 - top), -.75 * top - .9 * (1 - top), -.25 * top - .7 * (1 - top)], 1)
    elif style in ("loose", "long"):
        if style == "long": side = np.where(x >= 1.4, 1.0, -1.0)                 # parted beside the middle
        d = np.stack([side * (.95 * top + (.25 if style == "loose" else .25 * step(-7, -1, y))), -.35 * top - .10 * (1 - top), -.25 * top - 1.0 * (1 - top)], 1)
    else:                                                      # thick, short, curly: forward on top, down at the sides
        d = np.stack([.60 * top + .10 * side * (1 - top), .95 * top * step(-7, -3, y) - .45 * (1 - top), -1.0 * (1 - top) - .1 * top], 1)
        d[:, 2] += top * step(3.5, 6.5, y) * 1.2
        d[:, 1] -= top * step(4.5, 7.5, y) * 1.0
    return unit(d - (d * n).sum(1)[:, None] * n)

class Pile:
    """Collects ribbons and ropes. `lean` are soft normals, so that hair is lit like one mass."""
    def __init__(self): self.points, self.faces, self.uv, self.lean, self.count = [], [], [], [], 0

    def ribbon(self, line_, out, wide, kind, taper=.55, dome=.3):
        m = len(line_)
        along_ = unit(np.gradient(line_, axis=0))
        a = unit(np.cross(along_, out))
        up = unit(np.cross(a, along_))
        half = (wide * (1 - taper * (np.arange(m) / (m - 1)) ** 2))[:, None]
        rows = np.stack([line_ - a * half - up * half * dome, line_ + up * half * dome * .4, line_ + a * half - up * half * dome], 1)
        soft = unit(out)[:, None] + np.stack([-a * .35, 0 * a, a * .35], 1)
        v = np.arange(m) / (m - 1)
        uv = np.stack([np.stack([np.full(m, (kind + t) / 8), v], 1) for t in (.02, .5, .98)], 1)
        i = np.arange(m - 1)[:, None] * 3 + self.count
        self.faces += [np.concatenate([i, i + 1, i + 4, i + 3], 1), np.concatenate([i + 1, i + 2, i + 5, i + 4], 1)]
        self._add(rows, uv, soft)

    def rope(self, line_, radius, kind=8, sides=6, knots=0):
        m = len(line_)
        along_ = unit(np.gradient(line_, axis=0))
        ref = np.array([0, 0, 1.0]) if abs(along_[:, 2]).mean() < .8 else np.array([0, 1.0, 0])
        a = unit(np.cross(along_, ref))
        b = np.cross(along_, a)
        t = np.arange(sides + 1) / sides * 2 * np.pi
        r = np.broadcast_to(radius, m) * (1 + (.16 * np.abs(np.sin(np.arange(m) * np.pi / 2)) if knots else 0))
        ring = np.cos(t)[None, :, None] * a[:, None] + np.sin(t)[None, :, None] * b[:, None]
        rows = line_[:, None] + ring * r[:, None, None]
        rows[-1] = line_[-1]
        v = np.linspace(0, m / 16, m) % 1.0 if m > 16 else np.linspace(0, .6, m)
        uv = np.stack([np.broadcast_to((3.08 + .84 * np.arange(sides + 1) / sides) / 8, (m, sides + 1)), np.broadcast_to(np.linspace(.02, .55, m)[:, None], (m, sides + 1))], 2)
        i, j = np.meshgrid(np.arange(m - 1), np.arange(sides), indexing="ij")
        q = (i * (sides + 1) + j).ravel() + self.count
        self.faces.append(np.stack([q, q + 1, q + sides + 2, q + sides + 1], 1))
        self._add(rows, uv, ring)

    def _add(self, rows, uv, soft):
        self.points.append(rows.reshape(-1, 3)); self.uv.append(uv.reshape(-1, 2)); self.lean.append(unit(soft.reshape(-1, 3)))
        self.count += rows.shape[0] * rows.shape[1]

    def all(self): return tuple(np.concatenate(v) for v in (self.points, self.faces, self.uv, self.lean))

def spread(points, near, rng):
    """Keeps points that are at least `near` apart."""
    kept, cell = [], {}
    for i in rng.permutation(len(points)):
        p, d = points[i], near[i]
        k = tuple(np.floor(p / 1.4).astype(int))
        if all(((p - q) ** 2).sum() > d * d for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for q in cell.get((k[0] + a, k[1] + b, k[2] + c), ())):
            cell.setdefault(k, []).append(p)
            kept.append(i)
    return np.array(kept)

def grow(w, trunk=None):
    """All hair of a person: points, faces, places in the picture, soft normals. `trunk` keeps long hair out of the shoulders."""
    rng = np.random.default_rng(w["seed"])
    skull = lambda p: people.head(p, w)
    body = (lambda p: np.minimum(skull(p), trunk(p))) if trunk else skull
    pile, style = Pile(), w["style"]
    v, _ = net(skull, (-12, -12, -17), (12, 13, 14), .4)
    if w["whiskers"]: _whiskers(pile, v, w, skull, rng)
    grow.beard = pile.count                                      # up to here the hair follows the jaw
    v = v[people.scalp(split(v), w) > .05]
    v = v[np.abs(people.bend(split(v), w)[0]) < 8.3]
    top = step(5.0, 8.5, v[:, 2])
    near = {"dreads": 1.75 + 0 * top, "braids": 1.55 + 0 * top, "curly": .82 - .1 * top}.get(style, (1.02 if style == "loose" else .92 if style in TIE else .80) + 0 * top)
    if style == "long": near = near * 1.12
    if SIDES and style not in (*TIE, "loose", "long"): near = near * SIDES(v, top, w)[0]
    root = v[spread(v, near, rng)]
    n = np.stack(slope(skull, split(root)), 1)
    top = step(5.0, 8.8, root[:, 2])
    front = step(3.0, 6.5, root[:, 1]) * top
    count = len(root)
    dice = rng.uniform(.8, 1.2, count)
    grey = w["grey"] * (1.4 * (1 - top) + .5)
    kind = lambda i: int(rng.integers(3)) + (4 if rng.random() < grey[i] else 0)
    if style in ("dreads", "braids"):
        tie = np.array(TIE[style])
        for i in range(count):
            line_ = [root[i] - .15 * n[i]]
            for k in range(60):
                to = tie - line_[-1]
                far = np.linalg.norm(to)
                if far < .9: break
                at = line_[-1] + to / far * min(.85, far)
                p = [at[None, j] for j in range(3)]
                m = np.array([g[0] for g in slope(skull, p)])
                gap = (.42 if style == "dreads" else .28) + .5 * step(7, 2, far)
                at = at + m * max(gap - float(skull(p)[0]), 0)
                line_.append(at)
            line_ = np.array(line_)
            if len(line_) > 3: pile.rope(line_[::2] if len(line_) > 8 else line_, (.44 if style == "dreads" else .30) * dice[i], knots=1)
        for i in range(17 if style == "dreads" else 13):           # behind the band, they hang down
            a = rng.uniform(0, 6.28)
            start = tie + np.array([np.cos(a) * 1.1, -.3 + .3 * np.sin(a), np.sin(a) * .9])
            _fall(pile, body, start, np.array([np.cos(a) * .5, -1.0, .25]), rng.uniform(13, 21) if style == "dreads" else rng.uniform(16, 24),
                  .46 if style == "dreads" else .36, rng, rope=True)
        _band(pile, tie)
        return _face_hair(pile, w, skull, rng)
    long_ = style in ("ponytail", "tail", "loose", "long")
    length_ = {"thick": 2.0 + 3.2 * top + .6 * front, "combed": 1.9 + 4.4 * top, "curly": 1.3 + 1.6 * top, "short": 1.4 + 3 * top, "crop": (1.5 + 2.6 * top) * rng.uniform(.45, 1.35, len(top))}.get(style, 6.0 + 0 * top) * dice
    if style == "loose": length_ = (24 + 4 * top) * rng.uniform(.88, 1.05, count)
    if style == "long": length_ = (43 + 5 * top) * rng.uniform(.80, 1.05, count)
    if w["nape"]: length_ = length_ * (.45 + .55 * step(-7, -2.5, root[:, 2]))
    swing, phase = np.where(root[:, 0] > 1.4, 1.0, -1.0), rng.uniform(-.7, .7, count)
    wide = (.50 + .16 * top) * rng.uniform(.85, 1.2, count) * (1.75 if style == "long" else 1.45 if long_ else 1)
    if SIDES and not long_: wide, length_ = wide * SIDES(root, top, w)[1], length_ * SIDES(root, top, w)[2]
    lift = {"thick": .42 + .55 * top + .35 * front, "combed": .14 + .25 * top, "curly": .8 + 0 * top, "crop": .50 + .25 * top}.get(style, .02 + .05 * top)
    parts = {"loose": 9, "long": 12, "curly": 4, "ponytail": 6, "tail": 6}.get(style, 5)
    if style in TIE: length_ = np.linalg.norm(root - np.array(TIE[style]), axis=1) * 1.02
    way = unit(comb(root, n, w) + rng.normal(0, .06 if long_ or style == "combed" else .42 if style == "crop" else .20, root.shape) + n * lift[:, None])
    lines_, outs = [root - .12 * n], [n]
    for k in range(parts):
        if style == "long" and k > 2:                       # waves, wider towards the tips
            across = unit(np.cross(way, outs[-1]))
            way = unit(way + across * (.34 * np.sin(k * 1.15 + phase + swing) * min(1, (k - 2) / 4))[:, None])
        at = lines_[-1] + way * (length_ / parts * (.45 + 1.1 * k / (parts - 1) if style == "long" else 1))[:, None]        # short pieces over the crown, or it looks like a tent
        m = np.stack(slope(body, split(at)), 1)
        gap = .14 + .10 * dice if style in TIE else .12 + (.05 + .10 * top) * min(k, 4) * (1.6 if style == "thick" else .8)
        far = body(split(at))
        at = at + m * (gap * dice - far if style in TIE else np.maximum(gap * dice - far, 0))[:, None]
        lines_.append(at); outs.append(m)
        if style == "curly":
            way = unit(way * .35 + unit(np.cross(way, m)) * .9 * np.where(rng.random(count) < .5, 1, -1)[:, None] - .25 * m)
        else:
            pull = .55 if at[:, 2].mean() > -4 else 0
            on = step(-9.5, -5, at[:, 2])[:, None] if style in ("loose", "long") else 1.0
            hold = .15 if style in TIE else .60
            way = unit(way * hold + comb(at, m, w) * (.45 if hold > .5 else .85) * on + np.array([0, 0, -.12 if style not in ("loose", "long") else -.45]) * (1 if style not in TIE else 0) + rng.normal(0, .035, way.shape))
    lines_, outs = np.stack(lines_, 1), np.stack(outs, 1)
    for i in range(count):
        if style in ("loose", "long"):                     # nothing hangs into the face
            x, y, z = np.abs(lines_[i][:, 0]), lines_[i][:, 1], lines_[i][:, 2]
            if ((z < 4.5) & (y > 3.5) & (x < 6.6)).any(): continue
        if style in TIE and (np.abs(people.bend(split(lines_[i]), w)[0]) > 7.9).any(): continue
        pile.ribbon(lines_[i], outs[i], wide[i], kind(i), .55 if not long_ else .25)
    if style in TIE:
        tie = np.array(TIE[style])
        for i in range(34):
            a, r = rng.uniform(0, 6.28), rng.uniform(.2, 1.0)
            start = tie + np.array([np.cos(a) * r, -.2, np.sin(a) * r])
            _fall(pile, body, start, np.array([np.cos(a) * .25, -1.0, .5 + .3 * np.sin(a)]), rng.uniform(15, 20) if style == "ponytail" else rng.uniform(22, 28), .95, rng, kind=int(rng.integers(3)), round_=np.array([np.cos(a), -.35 + .4 * np.sin(a), .25]))
        _band(pile, tie)
    return _face_hair(pile, w, skull, rng)

def _fall(pile, body, start, way, long_, wide, rng, rope=False, kind=0, round_=None):
    parts = 9
    round_ = np.array([0, -.4, 0]) if round_ is None else round_             # a tail is lit like a round thing
    line_, outs, way = [start], [unit(np.array([0, -.5, 0]) + round_)], unit(way)
    for _ in range(parts):
        at = line_[-1] + way * long_ / parts
        p = [at[None, j] for j in range(3)]
        m = np.array([g[0] for g in slope(body, p)])
        at = at + m * max(.6 - float(body(p)[0]), 0)
        line_.append(at); outs.append(unit(m * .4 + round_))
        way = unit(way * .72 + np.array([0, 0, -.42]) + rng.normal(0, .05, 3))
    if rope: pile.rope(np.array(line_), wide * np.linspace(1.05, .7, parts + 1), knots=1)
    else: pile.ribbon(np.array(line_), np.array(outs), wide, kind, .45)

def _whiskers(pile, v, w, skull, rng):
    """A beard or a moustache, hair by hair."""
    t = people.bend(split(v), w)
    x, y, z = np.abs(t[0]), t[1], t[2]
    grows, _ = people.beard([x, y, z], {**w, "beard": 1.0})
    lip = (x < 2.9) & (z < -5.35) & (z > -6.9) & (y > 6.8)
    on = people.full_beard(x, y, z, w) > .55 if w["whiskers"] == "full" else lip
    root = v[on]
    near = np.full(len(root), .43 if w["whiskers"] == "full" else .40)
    root = root[spread(root, near, rng)]
    n = np.stack(slope(skull, split(root)), 1)
    x, y, z = people.bend(split(root), w)
    s = np.where(x >= 0, 1.0, -1.0)
    above = ((np.abs(x) < 2.9) & (z > -7.0) & (y > 6.8))[:, None]
    way = np.where(above, np.stack([s * (.35 + .35 * np.abs(x)), 0 * x + .1, -.75 + 0 * x], 1), np.stack([-.10 * x, .10 + 0 * x, -1.0 + 0 * x], 1))
    way = unit(way - (way * n).sum(1)[:, None] * n + n * (.24 if w["whiskers"] == "full" else .22) + rng.normal(0, .13, n.shape))
    long_ = np.where(above[:, 0], .75 if w["whiskers"] == "full" else 1.75, .9 + .8 * step(-7.5, -10.5, z)) * rng.uniform(.75, 1.2, len(root))
    for i in range(len(root)):
        a = root[i] - .1 * n[i]
        line_ = np.array([a, a + way[i] * long_[i] * .5 + n[i] * .05, a + way[i] * long_[i] + np.array([0, 0, -.12 * long_[i]])])
        pile.ribbon(line_, np.array([n[i]] * 3), .30 * rng.uniform(.8, 1.25), int(rng.integers(3)) + (4 if rng.random() < w["grey"] else 0), .55)

def _band(pile, tie):
    t = np.linspace(0, 2 * np.pi, 15)
    pile.rope(tie + np.stack([1.25 * np.cos(t), 0 * t - .1, 1.25 * np.sin(t)], 1), .34)

def _face_hair(pile, w, skull, rng):
    """Brows and lashes, hair by hair."""
    grow.face = pile.count                                       # from here on it follows brows and lids
    path = np.array(people.brow_path(w))
    long_ = np.linspace(0, 1, 23)
    for s in (-1, 1):
        for row in range(2):
            for t in long_:
                f = t * 3
                k = min(int(f), 2)
                c = path[k] + (path[k + 1] - path[k]) * (f - k)
                x = c[0] + rng.normal(0, .06)
                z = c[2] + w["brow_line"] + (row - .5) * .34 * w["brows"] * (1 - .6 * t) + rng.normal(0, .04) + w["lift"] * (s < 0) * step(.5, 3, x)
                x, z = (float(a[0]) for a in (lambda q: (q[0], q[2]))(people.place([x, 8.2, z], w)))
                y = np.linspace(4, 11, 71)
                d = skull([np.full(71, s * x), y, np.full(71, z)])
                at = np.array([s * x, y[np.nonzero(d < 0)[0][-1]] if (d < 0).any() else 8, z])
                n = np.array([g[0] for g in slope(skull, [at[None, j] for j in range(3)])])
                go = unit(np.array([s * (.75 + .5 * t), 0, .42 * (1 - t) - .30 * t + (.22 if row == 0 else -.15)]) + rng.normal(0, .10, 3))
                go = unit(go - (go @ n) * n + .22 * n)
                size = (.85 - .15 * t) * (.8 + .2 * w["brows"])
                pile.ribbon(np.array([at - .03 * n, at + go * size * .5 + .02 * n, at + go * size - .03 * n]), np.array([n] * 3), .13 * w["brows"], 3, .85, .15)
        if w["lashes"]:
            u = np.linspace(-.90, .99, 13)                                    # one fine dark strip on the edge of the lid
            x = people.EYE[0] + .03 + u * 1.55 * w["wide"]
            z = w["lid"] * np.maximum(1 - u * u, 0) ** .62 * (1 + .10 * u) + (.05 + w["slant"]) * u - w["glare"] * w["lid"] * .62 * step(.75, -.7, u)
            y = people.EYE[1] + 1.55 * np.sqrt(np.maximum(1 - ((x - people.EYE[0]) / 1.92) ** 2 - (z / 1.52) ** 2, 0)) - .02
            go = unit(np.stack([s * .45 * np.clip(u, -.3, 1), .8 + 0 * u, .55 + 0 * u], 1))
            size = (.12 + .10 * np.clip(u, 0, 1)) * (.35 + .65 * w["lashes"])
            edge = np.stack(people.place([s * x, y, z + .02], w), 1) + go * size[:, None]
            out = unit(np.cross(unit(np.gradient(edge, axis=0)), go))
            pile.ribbon(edge, out * np.where(out[:, 2:] > 0, 1, -1), size.mean(), 3, .5, .1)
    return pile.all()
