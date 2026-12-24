"""Modelling with formulas: simple shapes that melt into each other, and a net that is pulled over the result.
Every shape gives the distance to its surface, below zero inside. Lengths are centimetres."""
import numpy as np

F = np.float32

def length(x, y, z): return np.sqrt(x * x + y * y + z * z)

def ball(p, c, r): return length(p[0] - c[0], p[1] - c[1], p[2] - c[2]) - r

def egg(p, c, r, turn=None):
    """An ellipsoid. `turn` is a 3x3 matrix whose rows are its own axes."""
    x, y, z = p[0] - c[0], p[1] - c[1], p[2] - c[2]
    if turn is not None:
        x, y, z = (turn[i][0] * x + turn[i][1] * y + turn[i][2] * z for i in range(3))
    k0 = length(x / r[0], y / r[1], z / r[2])
    k1 = length(x / r[0] ** 2, y / r[1] ** 2, z / r[2] ** 2)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-4)

def along(p, a, b):
    """How far along the line from a to b (0 to 1), and the distance to it."""
    bx, by, bz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    x, y, z = p[0] - a[0], p[1] - a[1], p[2] - a[2]
    t = np.clip((x * bx + y * by + z * bz) / (bx * bx + by * by + bz * bz), 0, 1)
    return t, length(x - t * bx, y - t * by, z - t * bz)

def limb(p, a, b, ra, rb):
    t, d = along(p, a, b)
    return d - (ra + (rb - ra) * t)

def cord(p, points, radii):
    """A string of limbs. One radius, or one for each point."""
    r = [radii] * len(points) if np.isscalar(radii) else radii
    out = None
    for i in range(len(points) - 1):
        d = limb(p, points[i], points[i + 1], r[i], r[i + 1])
        out = d if out is None else np.minimum(out, d)
    return out

def block(p, c, r, round_=0.0, turn=None):
    x, y, z = p[0] - c[0], p[1] - c[1], p[2] - c[2]
    if turn is not None:
        x, y, z = (turn[i][0] * x + turn[i][1] * y + turn[i][2] * z for i in range(3))
    x, y, z = np.abs(x) - r[0] + round_, np.abs(y) - r[1] + round_, np.abs(z) - r[2] + round_
    return length(np.maximum(x, 0), np.maximum(y, 0), np.maximum(z, 0)) + np.minimum(np.maximum(x, np.maximum(y, z)), 0) - round_

def join(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * .25

def cut(a, b, k):
    """a without b."""
    return -join(-a, b, k)

def both(a, b, k): return -join(-a, -b, k)

def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def bell(d, w): return np.exp(-(d / w) ** 2)

def axes(yaw=0.0, pitch=0.0, roll=0.0):
    """Rows are the own axes of something turned by these angles, in degrees, about z, x and y."""
    a, b, c = np.radians([yaw, pitch, roll])
    rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    ry = np.array([[np.cos(c), 0, np.sin(c)], [0, 1, 0], [-np.sin(c), 0, np.cos(c)]])
    return (rz @ rx @ ry).T

# ---------------------------------------------------------------- clouds

_rng = np.random.default_rng(7)
_table = _rng.random((64, 64, 64), F)

def cloud(x, y, z, seed=0):
    """Smooth chance between -1 and 1, one bump per unit."""
    x, y, z = x + 11.3 * seed + 640, y + 7.9 * seed + 640, z + 5.1 * seed + 640
    i, j, k = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    u, v, w = x - i, y - j, z - k
    u, v, w = (t * t * (3 - 2 * t) for t in (u, v, w))
    i, j, k = i & 63, j & 63, k & 63
    i1, j1, k1 = (i + 1) & 63, (j + 1) & 63, (k + 1) & 63
    T = _table
    a = T[i, j, k] * (1 - u) + T[i1, j, k] * u
    b = T[i, j1, k] * (1 - u) + T[i1, j1, k] * u
    c = T[i, j, k1] * (1 - u) + T[i1, j, k1] * u
    d = T[i, j1, k1] * (1 - u) + T[i1, j1, k1] * u
    return ((a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w) * 2 - 1

def clouds(x, y, z, octaves=4, seed=0, fall=.5):
    total, amp, norm = 0, 1.0, 0
    for o in range(octaves):
        total = total + amp * cloud(x, y, z, seed + 3 * o)
        norm += amp
        amp *= fall
        x, y, z = x * 2.03, y * 2.03, z * 2.03
    return total / norm

# ---------------------------------------------------------------- the net

_corner = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0], [0, 0, 1], [1, 0, 1], [0, 1, 1], [1, 1, 1]])
_edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]

def net(shape, low, high, h, coarse=5, slack=1.9):
    """Pulls a net of squares over `shape(p)` inside the box. First a rough look, then only where the surface is."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    n = np.maximum(np.ceil((high - low) / (h * coarse)).astype(int), 2)
    big = h * coarse
    axis = [low[a] + big * (np.arange(n[a]) + .5) for a in range(3)]
    g = np.meshgrid(*axis, indexing="ij")
    rough = shape([v.ravel().astype(F) for v in g]).reshape(n)
    f = np.repeat(np.repeat(np.repeat(np.sign(rough) * 9, coarse, 0), coarse, 1), coarse, 2).astype(F)
    live = np.argwhere(np.abs(rough) < big * slack)
    off = np.stack(np.meshgrid(*[np.arange(coarse)] * 3, indexing="ij"), -1).reshape(-1, 3)
    for part in np.array_split(live, max(1, len(live) * len(off) // 1500000)):
        ids = (part[:, None, :] * coarse + off[None]).reshape(-1, 3)
        p = [(low[a] + h * (ids[:, a] + .5)).astype(F) for a in range(3)]
        f[ids[:, 0], ids[:, 1], ids[:, 2]] = shape(p)
    inside = f < 0
    cells = np.zeros(tuple(s - 1 for s in f.shape), np.int8)
    for c in _corner:
        cells += inside[c[0]:f.shape[0] - 1 + c[0], c[1]:f.shape[1] - 1 + c[1], c[2]:f.shape[2] - 1 + c[2]]
    where = np.argwhere((cells > 0) & (cells < 8))
    v = np.stack([f[where[:, 0] + c[0], where[:, 1] + c[1], where[:, 2] + c[2]] for c in _corner], 1)
    place, count = np.zeros((len(where), 3)), np.zeros(len(where))
    for a, b in _edges:
        hit = (v[:, a] < 0) != (v[:, b] < 0)
        t = v[hit, a] / (v[hit, a] - v[hit, b])
        place[hit] += _corner[a] + t[:, None] * (_corner[b] - _corner[a])
        count[hit] += 1
    points = low + h * (where + .5 + place / count[:, None])
    number = np.full(cells.shape, -1, np.int64)
    number[where[:, 0], where[:, 1], where[:, 2]] = np.arange(len(where))
    faces = []
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        lo = [slice(1, -1)] * 3
        lo[a] = slice(0, f.shape[a] - 1)
        hi = list(lo)
        hi[a] = slice(1, f.shape[a])
        s0, s1 = inside[tuple(lo)], inside[tuple(hi)]
        for change, flip in ((s0 & ~s1, False), (~s0 & s1, True)):
            at = np.argwhere(change)
            at[:, b] += 1
            at[:, c] += 1
            q = []
            for db, dc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
                r = at.copy()
                r[:, b] += db
                r[:, c] += dc
                q.append(number[r[:, 0], r[:, 1], r[:, 2]])
            q = np.stack(q[::-1] if flip else q, 1)
            faces.append(q[(q >= 0).all(1)])
    return points, np.concatenate(faces)

def slope(shape, p, e=.02):
    """The direction away from the surface."""
    x, y, z = p
    g = [shape([x + e, y, z]) - shape([x - e, y, z]), shape([x, y + e, z]) - shape([x, y - e, z]), shape([x, y, z + e]) - shape([x, y, z - e])]
    n = np.maximum(length(*g), 1e-6)
    return [v / n for v in g]
