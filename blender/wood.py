"""Old wood for the cabin: one picture with 16 boards in it, and boards as light meshes that take a piece of it.
Lengths are metres here. x runs along the long walls, y towards the south wall (+Z in the game), z up."""
import numpy as np
from clay import clouds, cloud, step, bell

SIZE, ROWS = 2048, 16
LONG, WIDE = 2.73, .17                                                         # what one row of the picture shows
KINDS = {"floor": range(0, 7), "wall": range(7, 13), "beam": range(13, 16)}

PALE = 1.3                                                                     # the boards are darkened one by one afterwards

def pictures():
    """Colour, height and shine of all rows. Colours are light, not screen values."""
    color, high, shine = np.zeros((SIZE, SIZE, 3)), np.zeros((SIZE, SIZE)), np.zeros((SIZE, SIZE))
    tall = SIZE // ROWS
    X, Y = np.meshgrid(np.arange(SIZE) / SIZE * LONG * 100, (np.arange(tall) + .5) / tall * WIDE * 100)      # centimetres
    x, y = X.ravel(), Y.ravel()
    for row in range(ROWS):
        kind = next(k for k, r in KINDS.items() if row in r)
        rng = np.random.default_rng(row + 5)
        s = row * 3.1
        # knots push the grain aside
        yy = y + .9 * clouds(x * .035, 0 * x + s, 0 * x, 3, row)
        knot = 0 * x
        for _ in range(rng.integers(1, 5)):
            kx, ky, r = rng.uniform(5, LONG * 100 - 5), rng.uniform(2, WIDE * 100 - 2), rng.uniform(.5, 1.5)
            d = np.hypot((x - kx) * .55, y - ky)
            yy = yy + np.sign(y - ky + 1e-6) * r * 1.6 * np.exp(-(d / (r * 2.4)) ** 2) * -1
            knot = np.maximum(knot, step(r * 1.15, r * .55, d + .15 * cloud(x * 2, y * 2, 0 * x, row)))
        ring = np.sin(yy * 3.1 + 5 * clouds(x * .012, yy * .32, 0 * x + s, 2, row + 1))
        grain = clouds(x * .10, yy * 4.2, 0 * x + s, 4, row + 2)
        fine = clouds(x * .55, yy * 17, 0 * x + s, 2, row + 3)
        big = clouds(x * .045, y * .10, 0 * x + s, 4, row + 4)
        crack = step(.86, .97, 1 - np.abs(cloud(x * .022, yy * .75, 0 * x + s, row + 5)) * 3.4) * step(-.05, .35, cloud(x * .03, y * .05, 0 * x + s, row + 6))
        edge = np.minimum(y, WIDE * 100 - y)
        if kind == "floor": dark, light, wear = np.array([.030, .0155, .0085]), np.array([.150, .083, .044]), 1.0
        elif kind == "wall": dark, light, wear = np.array([.026, .019, .0145]), np.array([.128, .096, .071]), .55
        else: dark, light, wear = np.array([.017, .0105, .0065]), np.array([.078, .049, .030]), .4
        tone = np.clip(.40 + .16 * ring + .34 * grain + .16 * fine + .34 * big, 0, 1)
        c = dark + (light - dark) * tone[:, None]
        worn = step(-.15, .55, big + .25 * grain) * step(0, 4, edge) * wear                                  # where feet and hands have been
        c = c * (1 + .38 * worn)[:, None]
        c = c * (1 - .72 * knot)[:, None] * (1 - .85 * crack)[:, None]
        c = c * (1 - .55 * step(1.3, 0, edge + .6 * fine))[:, None]                                          # dirt in the gaps
        wet = step(.30, .55, clouds(x * .06, y * .12, 0 * x + s, 4, row + 7))                                # old stains
        c = c * (1 - .42 * wet)[:, None]
        dust = step(.05, .6, clouds(x * .16, y * .2, 0 * x + s, 4, row + 8)) * (.30 if kind == "floor" else .22)
        c = c * (1 - dust)[:, None] + np.array([.115, .088, .062]) * dust[:, None]
        h = .035 * ring + .075 * grain + .035 * fine - .45 * crack - .10 * knot
        if kind == "beam":                                                                                    # hewn with an axe
            chop = cloud(x * .13, y * .16, 0 * x + s, row + 9)
            h = h + .28 * chop
            c = c * (1 + .25 * chop)[:, None]
        for end in (4.0, LONG * 100 - 4.0) if kind != "beam" else ():                                         # nails
            for ny in (4.0, 13.0):
                d = np.hypot(x - end, y - ny)
                k = step(.55, .42, d)
                c = c * (1 - k)[:, None] + np.array([.045, .022, .014]) * k[:, None]
                c = c * (1 - .5 * np.exp(-((d - .3) / 1.1) ** 2) * step(-1.5, 1, y - ny))[:, None]            # rust has run down
                h = h + .05 * k - .10 * bell(d - .62, .12)
        r = .80 - .10 * worn - .10 * wet + .10 * dust + .05 * fine
        at = slice(row * tall, (row + 1) * tall)
        color[at], high[at], shine[at] = c.reshape(tall, SIZE, 3), h.reshape(tall, SIZE), r.reshape(tall, SIZE)
    unit = SIZE / (LONG * 100)                                                                                # pixels per centimetre
    gx = (np.roll(high, -1, 1) - np.roll(high, 1, 1)) * unit / 2
    gy = (np.roll(high, -1, 0) - np.roll(high, 1, 0)) * unit * (tall / unit / (WIDE * 100)) / 2
    n = np.dstack([-gx * .9, -gy * .9, np.ones_like(gx)])
    return np.clip(color * PALE, 0, 1), n / np.linalg.norm(n, axis=2, keepdims=True), np.clip(shine, .3, .97)

class Heap:
    """Collects boards. Every face has its own corners, so that edges stay crisp and bevels are soft."""
    def __init__(self, seed=1):
        self.v, self.n, self.uv, self.c, self.f, self.count = [], [], [], [], [], 0
        self.rng = np.random.default_rng(seed)

    def grid(self, points, normals, uv, tint):
        """A net of rows x columns of corners."""
        a, b = points.shape[:2]
        i = np.arange(a * b).reshape(a, b) + self.count
        q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        self.v.append(points.reshape(-1, 3)); self.n.append(normals.reshape(-1, 3)); self.uv.append(uv.reshape(-1, 2))
        self.c.append(np.tile(tint, (a * b, 1))); self.f.append(np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]))
        self.count += a * b

    def board(self, start, end, up, wide, thick, kind="wall", tint=1.0, parts=2, warp=.004, bevel=.004, back=False, ends=True, row=None, sway=0.0):
        """From start to end, the good side towards `up`. The middle line of the good side goes through both points."""
        rng = self.rng
        a, b, up = (np.asarray(t, float) for t in (start, end, up))
        way = b - a
        length = np.linalg.norm(way)
        way = way / length
        up = up - way * (up @ way); up /= np.linalg.norm(up)
        side = np.cross(up, way)
        row = rng.choice(list(KINDS[kind])) if row is None else row
        u0 = rng.uniform(0, max(LONG - length, 0)) if length < LONG - .12 else 0
        flip = rng.random() < .5
        t = np.linspace(0, 1, parts + 1)
        lift = warp * (rng.normal(size=parts + 1)) + warp * rng.normal()
        off = sway * (4 * t * (1 - t)) * rng.normal() + rng.normal() * sway * .4
        w, k = wide / 2, min(bevel, thick * .4)
        # across: side edge, bevel, flat, bevel, side edge
        profile = [(-w, -thick, -1, 0, 0), (-w, -k, -1, 0, 0), None, (-w, -k, -1, .4, 0), (-w + k, 0, -.25, 1, k), None, (-w + k, 0, -.12, 1, k), (w - k, 0, .12, 1, wide - k), None,
                   (w - k, 0, .25, 1, wide - k), (w, -k, 1, .4, wide), None, (w, -k, 1, 0, wide), (w, -thick, 1, 0, wide)]
        if back: profile += [None, (w, -thick, 0, -1, wide), (-w, -thick, 0, -1, 0)]
        shade = np.clip((tint if np.ndim(tint) else np.array([tint] * 3)) * rng.uniform(.72, 1.18) * (1 + rng.normal(size=3) * .025) / PALE, 0, 1)
        strip = []
        for p in profile + [None]:
            if p is not None: strip.append(p); continue
            P = np.array([[a + way * length * t[i] + side * (q[0] + off[i]) + up * (q[1] + lift[i]) for q in strip] for i in range(parts + 1)])
            N = np.array([[side * q[2] + up * q[3] for q in strip] for _ in t]); N /= np.linalg.norm(N, axis=2, keepdims=True)
            v_ = [(q[4] if abs(q[3]) > .01 or q[1] == 0 else (0 if q[2] < 0 else wide) + (q[1] * np.sign(q[2]) * -1)) for q in strip]
            v_ = np.clip(np.array(v_) / wide, 0, 1) * .955 + .0225
            U = np.array([[(u0 + length * (1 - t[i] if flip else t[i])) / LONG, (row + q) / ROWS] for i in range(parts + 1) for q in v_]).reshape(parts + 1, -1, 2)
            U[..., 0] = np.clip(U[..., 0], .001, .999)
            self.grid(P, N, U, shade)
            strip = []
        if ends:
            for at, s in ((0, -1), (parts, 1)):
                o = a + way * length * t[at] + side * off[at] + up * lift[at]
                q = [(-w, 0), (w, 0)] if s < 0 else [(w, 0), (-w, 0)]
                P = np.array([[o + side * x + up * (0 if z == 0 else 0) - up * d for x, z in q] for d in (0, thick)])
                N = np.tile(way * s, (2, 2, 1))
                e = np.array([[[.3, (row + .1) / ROWS], [.3, (row + .9) / ROWS]], [[.3 + thick / LONG, (row + .1) / ROWS], [.3 + thick / LONG, (row + .9) / ROWS]]])
                self.grid(P, N, e, shade * .55)

    def done(self):
        return tuple(np.concatenate(a) for a in (self.v, self.n, self.uv, self.c, self.f))
