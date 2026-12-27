"""The new Archon: python V2_Models/blender/archon.py. Our own creature: dry cords twisted into something that once had a body, one
hand reaching out, no eyes, a mouth that hangs open, a plume of itself above the head, and still the clock without numbers behind it.
The game draws it as grey smoke, so there is no paint. The UV map holds how open a place lies to the air, and a number for each cord.
Centimetres, z up, it looks along +y."""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent.parent / "blender")]
import bpy, numpy as np
from clay import *
import archon as first, build

rng = np.random.default_rng(1983)
HALO = np.array([0, -4.0, 203.0])
V, FACES, UV = [], [], []

def add(v, f, u):
    FACES.append(np.asarray(f) + sum(len(x) for x in V)); V.append(np.asarray(v, float)); UV.append(np.asarray(u, float))

def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def smooth(points, n):
    """A soft line through some points."""
    P = np.array(points, float); k = len(P)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    t = np.linspace(0, k - 1 - 1e-6, n); i = t.astype(int); f = (t - i)[:, None]
    a, b, c, d = P[i], P[i + 1], P[i + 2], P[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

def frames(line):
    t = unit(np.gradient(line, axis=0))
    n = np.zeros_like(line); n[0] = unit(np.cross(t[0], [0, 1, .01]))
    for i in range(1, len(line)): n[i] = unit(n[i - 1] - t[i] * (n[i - 1] @ t[i]))
    return t, n, np.cross(t, n)

def tube(line, radius, away, sides=5, seed=0.0):
    """One cord. `away` points out of the body at each step: that side is in the open, the other one in the dark."""
    m = len(line); t, n, b = frames(line)
    a = np.arange(sides) / sides * 2 * np.pi
    ring = np.cos(a)[None, :, None] * n[:, None] + np.sin(a)[None, :, None] * b[:, None]
    v = line[:, None] + ring * np.broadcast_to(radius, m)[:, None, None]
    open_ = np.clip(.5 + .5 * (ring * unit(away)[:, None]).sum(2), 0, 1)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(sides), indexing="ij")
    q = i * sides; k = (j + 1) % sides
    f = np.stack([q + j, q + k, q + sides + k, q + sides + j], -1).reshape(-1, 4)
    add(v.reshape(-1, 3), f, np.stack([open_, np.full_like(open_, seed)], -1).reshape(-1, 2))

def rope(points, radii, cords, thick, twist=1.2, flat=(1, 1), loose=.12, steps=26, taper=(.25, .25), wander=.22):
    """Many cords wound around a line. A few of them come loose and hang away from the others."""
    line = smooth(points, steps); t, n, b = frames(line)
    s = np.linspace(0, 1, steps); R = np.interp(s, np.linspace(0, 1, len(radii)), radii)
    for c in range(cords):
        a = c / cords * 2 * np.pi + rng.normal(0, .12) + twist * 2 * np.pi * s * rng.uniform(.55, 1.25) * (1 if rng.random() < .82 else -1)
        a = a + wander * np.sin(s * rng.uniform(5, 13) + rng.uniform(0, 6))
        f = rng.uniform(.62, 1.02) + .10 * np.sin(s * rng.uniform(6, 16) + rng.uniform(0, 6))
        if rng.random() < loose: f = f + rng.uniform(.35, .95) * np.exp(-((s - rng.uniform(.25, .8)) / rng.uniform(.10, .22)) ** 2)
        out = np.cos(a)[:, None] * n * flat[0] + np.sin(a)[:, None] * b * flat[1]
        go = line + out * (R * f)[:, None]
        r = thick * rng.choice([.45, .7, 1.0, 1.45], p=[.34, .30, .24, .12]) * rng.uniform(.85, 1.15) * (1 + .22 * np.sin(s * rng.uniform(14, 30) + rng.uniform(0, 6))) * np.minimum(1, np.minimum((s + .02) / taper[0], (1.02 - s) / taper[1])) ** .6
        tube(go, np.maximum(r, .10), out, 5 if r.max() > 1.1 else 4 if r.max() > .55 else 3, rng.random())

def body():
    rope([(0, -2, 90), (1, -7, 116), (0, -9, 146), (0, -3, 172), (0, 9, 186), (0, 17, 194)], (9.5, 7.6, 14.5, 16.5, 8.5, 6.0), 62, 1.6, .55, (1.22, .80), .16, 34)
    for i in range(7):                                                                              # what is left of ribs
        z = 128 + i * 6.2; w = 15.5 + 2.2 * np.sin(i * .6)
        for s in (-1, 1): tube(smooth([(s * 1.5, -20, z + 3), (s * w, -11, z + 1), (s * (w - 1), 3, z - 4), (s * 5, 9.5, z - 9 - rng.uniform(0, 3))], 14), np.linspace(1.25, .45, 14), np.tile([s * .8, .4, 0], (14, 1)), 5, rng.random())
    rope([(0, -3, 96), (-2, -8, 58), (3, -20, 24), (-4, -40, 5)], (10.5, 13.5, 17, 27), 40, 1.5, .8, (1.15, .9), .30, 30, (.12, .75), .5)      # no legs: it trails off
    for s in (-1, 1): rope([(s * 3, -4, 178), (s * 13, -6, 181), (s * 23, -3, 173)], (6, 6.4, 5.4), 13, 1.3, .5, (1, 1), .2, 12)
    rope([(-23, -3, 174), (-33, 10, 150), (-27, 38, 151), (-20, 60, 158)], (5.6, 4.6, 3.8, 2.7), 18, 1.15, 1.1, (1, 1), .26, 30, (.1, .12))       # one arm reaches out,
    rope([(23, -3, 174), (37, -4, 141), (35, 14, 109), (31, 24, 88)], (5.6, 4.6, 3.7, 2.7), 18, 1.15, 1.1, (1, 1), .26, 30, (.1, .12))            # the other one hangs too low
    hand((-20, 60, 158), (.10, .97, .20), (.35, -.10, .93), -1); hand((31, 24, 88), (-.10, .50, -.86), (-.70, .60, .40), 1)

def hand(at, along, back, s):
    along, back = unit(np.array(along)), np.array(back); back = unit(back - along * (back @ along)); side = np.cross(along, back)
    at = np.array(at, float)
    rope([at - along * 2, at + along * 5, at + along * 9], (2.7, 3.8, 3.2), 9, .85, .5, (1.25, .6), 0, 8)
    for i, (x, long_, bend) in enumerate(((-3.4, 21, .55), (-1.2, 28, .40), (1.1, 26, .62), (3.3, 19, .35), (-4.6, 14, .75))):
        if i == 4: a, go = at + along * 2.5 + side * x * .7, unit(along * .55 + side * -.95 * 1)
        else: a, go = at + along * 8.5 + side * x, unit(along + side * x * .085)
        P = [a, a + go * long_ * .36 + back * long_ * .10, a + go * long_ * .70 - back * long_ * .02 * bend, a + go * long_ * .92 - back * long_ * .30 * bend]
        rope(P, (1.0, .78, .72, .20), 3, .62, .9, (1, 1), 0, 16, (.05, .3), .1)
        for k in (.36, .70):                                                                           # knuckles like knots
            c = smooth(P, 40)[int(k * 39)]
            tube(np.array([c - go * 1.3, c - go * .5, c + go * .5, c + go * 1.3]), np.array([.5, 1.25, 1.2, .5]), np.tile(back, (4, 1)), 6, rng.random())

TOP, TILT = np.array([0, 20.0, 206.0]), .13
def tip(q): return np.stack([q[..., 0], q[..., 1] + q[..., 2] * -TILT, q[..., 2] - q[..., 1] * TILT], -1) + TOP

def skull(q, mouth=True):
    """Gaunt and long. Blind hollows where eyes would be, and a jaw that has come loose a long time ago."""
    d = join(egg(q, (0, -1.5, 6), (7.0, 9.0, 9.2)), egg(q, (0, 2.2, -2.5), (5.7, 6.4, 8.2)), 4)
    for s in (-1, 1): d = join(d, join(egg(q, (s * 5.0, 4.0, -2.4), (1.9, 2.8, 1.6)), limb(q, (s * 4.9, -1.0, -5), (s * 3.3, 3.2, -16), 1.7, 1.3), 1.5), 2.2)
    d = join(d, egg(q, (0, 4.2, -17.2), (3.9, 4.2, 2.5)), 2.4)
    d = join(d, cord(q, [(-5.6, 5.4, 4.0), (-2.4, 7.9, 3.6), (0, 8.0, 2.6), (2.4, 7.8, 4.2), (5.6, 5.2, 4.4)], [.9, 1.2, .9, 1.3, .9]), 1.6)
    for s in (-1, 1): d = cut(d, egg(q, (s * 2.9, 8.6, .6 + .3 * s), (2.1, 2.7, 1.9)), 1.4)
    for s in (-1, 1): d = cut(d, egg(q, (s * 6.4, 4.6, -8.0), (1.9, 3.4, 4.2)), 2.0)
    return cut(d, egg(q, (.2, 8.4, -9.8), (3.0, 9.0, 6.0)), .8) if mouth else d

def head(p): return skull(p)

def strands_():
    """Cords over the skull. They run down from the crown and part around the mouth, and a few are wound across the eyes."""
    split = lambda q: [np.array([q[i]], F) for i in range(3)]
    n_at = lambda q: np.array([float(g[0]) for g in slope(skull, split(q), .25)])
    for c in range(118):
        across = c >= 96
        if across:
            s = rng.choice([-1, 1]); q = np.array([s * 6.5, 1.0, rng.uniform(-1.5, 5.5)]); fall = rng.uniform(-.28, .18)
        else:
            a = rng.uniform(-np.pi, np.pi) * .97; up = rng.uniform(.2, 1)
            q = np.array([np.sin(a) * 6 * up, np.cos(a) * 7 * up - 1.5, 15.0])
        r = rng.choice([.28, .42, .62, .85], p=[.3, .35, .25, .1]); line, outs = [], []
        for k in range(17 if across else 44):
            for _ in range(2): q = q - n_at(q) * (float(skull(split(q))[0]) - r * .35)
            n = n_at(q); line.append(q.copy()); outs.append(n)
            if across: go = np.array([-s, 0, fall])
            else:
                go = np.array([.10 * np.sin(k * .5 + c), .10, -1.0])
                e = np.hypot(q[0] / 3.5, (q[2] + 9.8) / 7.0)
                if q[1] > 1 and e < 1.75: go[0] += (np.sign(q[0]) or 1) * (1.75 - e) * 2.4
                if q[1] > 1 and e < 1.02: break
                if q[2] < -14 and abs(q[0]) < 3.4 and q[1] > 2: go[0] -= np.sign(q[0]) * .5
                if q[2] < -19: break
            go = go - n * (go @ n); q = q + go / max(np.linalg.norm(go), 1e-6) * .85
        if len(line) < 6: continue
        L = tip(smooth(np.array(line)[::3] if len(line) > 12 else np.array(line)[::2], 20)); O = np.array(outs)[np.linspace(0, len(outs) - 1, 20).astype(int)]
        t = np.linspace(0, 1, 20)
        tube(L, np.maximum(r * np.minimum(1, np.minimum(t + .05, 1.05 - t) * 7) ** .6 * (1 + .2 * np.sin(t * 25 + c)), .08), O, 5, rng.random())
    for i in range(9):                                                                       # what still holds the jaw
        x = rng.uniform(-2.5, 2.7)
        tube(tip(smooth([(x, 5.2, -4.2 - .25 * x * x), (x * .9 + rng.normal(0, .4), 5.0 + rng.uniform(-1, 1), -10), (x * .8, 5.4, -15.3 + .1 * x * x)], 10)), np.linspace(.22, .13, 10) * rng.uniform(.6, 1.6), np.tile([0, 1, 0], (10, 1)), 4, rng.random())

def teeth():
    y = np.linspace(0, 12, 97)
    for up in (1, -1):
        for x in np.linspace(-2.2, 2.5, 7):
            if rng.random() < .15: continue
            z = -9.8 + up * 6.0 * np.sqrt(max(0, 1 - ((x - .2) / 3.05) ** 2)) * .97
            d = skull([np.full(97, x), y, np.full(97, z)], False); front = y[d < 0].max() if (d < 0).any() else 6
            a = np.array([x, front - .9, z + up * .5]); e = a + [rng.normal(0, .22), .35, -up * rng.uniform(1.8, 3.6)]
            tube(tip(np.array([a, a * .55 + e * .45, e])), np.array([.50, .44, .12]), np.tile([0, 1, 0], (3, 1)), 6, 2.0)

def make():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body(); teeth(); strands_()
    for i in range(16):                                                                      # jaw and cheeks hang on the neck, and some of it is torn
        s = 1 if i % 2 else -1; a = rng.uniform(.2, 1)
        tube(smooth([(s * rng.uniform(3, 5.5), 19 - 6 * a, 197 + 5 * a), (s * rng.uniform(5, 9), 13, 189 + rng.uniform(-3, 3)), (s * rng.uniform(4, 13), 4, 178 + rng.uniform(-4, 3))], 14), np.linspace(.95, .55, 14), np.tile([s, .4, 0], (14, 1)), 5, rng.random())
    for i in range(15):                                                                       # the plume: it is coming undone upwards
        x = rng.uniform(-3.4, 3.4); y = rng.uniform(6, 14); h = rng.uniform(12, 30)
        tube(smooth([(x, y + 6, 213), (x * 1.3, y + 1, 220), (x * 1.6 + rng.normal(0, 3), y - 9, 222 + h * .5), (x * 2 + rng.normal(0, 6), y - 19, 220 + h)], 16), np.linspace(1.35, .12, 16), np.tile([x, .2, 1.0], (16, 1)), 5, rng.random())
    v, f = net(head, (-13, -17, -26), (13, 17, 24), .55)[:2]
    v = np.asarray(v, float)
    p = [v[:, i] for i in range(3)]; n = np.stack(slope(head, p, .3), 1)
    dig = np.mean([np.clip(head([p[i] + n[:, i] * r for i in range(3)]) / r, 0, 1) for r in (1.2, 2.6, 5.0)], 0) * .45      # the skull lies in the dark, below the cords
    v = tip(v)
    f = np.asarray(f); u = np.stack([dig, 0 * dig + 3.0], 1)
    v0, f0, u0 = np.concatenate(V), np.concatenate(FACES), np.concatenate(UV)
    def solid(name, v, f, u):
        me = bpy.data.meshes.new(name); me.from_pydata((v * [-.01, -.01, .01]).tolist(), [], f.tolist())
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        k = np.empty(len(me.loops), "i"); me.loops.foreach_get("vertex_index", k)
        me.uv_layers.new(name="uv").data.foreach_set("uv", u[k].ravel())
        for q in me.polygons: q.use_smooth = True
        return o
    made = [solid("body", v0, f0, u0), solid("body_head", v, f, u)]
    m = made[1].modifiers.new("less", "DECIMATE"); m.ratio = min(1, 9000 / (len(f) * 2)); bpy.context.view_layer.objects.active = made[1]; bpy.ops.object.modifier_apply(modifier="less")
    first.HALO = HALO
    at = (-HALO[0], -HALO[1], HALO[2])
    made += [first.solid("ring", first.ring, HALO - (40, 3, 40), HALO + (40, 3, 40), .42, 5000), first.solid("hour", first.pointer(12, .9), (-2, -2, -6), (2, 2, 14), .35, 300, at), first.solid("minute", first.pointer(20, .7), (-2, -2, -6), (2, 2, 22), .35, 300, at)]
    print("archon", {o.name: sum(len(q.vertices) - 2 for q in o.data.polygons) for o in made}, flush=True)
    build.export(HERE.parent / "web" / "archon.glb", export_texcoords=True, export_materials="NONE")

if __name__ == "__main__": make()
