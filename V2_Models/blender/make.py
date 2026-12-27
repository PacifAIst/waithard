"""Makes the new people: python V2_Models/blender/make.py manolo haruto …, or nothing for all of them.
The pictures, the hair, the shoes and the export come from /blender. The bodies come from the plugin's data, and the
clothes are laid over those bodies instead of over the simple ones of version 1."""
import os, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
TOP = HERE.parent.parent
sys.path[:0] = [str(HERE), str(TOP / "blender")]
import bpy, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from clay import *
import bake, body, build, clothes, hair, human, people, rig, skin
import looks, who

OUT, WORK = HERE.parent / "web", TOP / "build" / "v2"
PLAIN = dict(man=1.0, age=30, muscle=.5, weight=.5, face={}, **{"from": {"caucasian": 1 / 3, "african": 1 / 3, "asian": 1 / 3}})

class Field:
    """Distances to a part of the body, kept in a box of points. Outside of the box they grow on."""
    def __init__(self, one, mine, low, high, h, soft=0.0, close=0.0, at=0.0):
        self.low, self.h = np.array(low, float), h
        n = np.ceil((np.array(high) - low) / h).astype(int) + 1
        g = np.stack(np.meshgrid(*[self.low[i] + h * np.arange(n[i]) for i in range(3)], indexing="ij"), -1).reshape(-1, 3) + at
        P, N, tree = one.cloud
        d, i = tree.query(g, k=4, workers=-1)                       # the whole body is closed, so it knows what is inside
        w = 1 / (d + .05) ** 2
        away = (((g[:, None] - P[i]) * N[i]).sum(2) * w).sum(1) / w.sum(1)
        near, _ = cKDTree(P[mine]).query(g, workers=-1)
        near = np.where((near <= d[:, 0] + 1e-6) & (near < 1.0), np.abs(away), near)
        d = np.where((away < 0) & mine[i[:, 0]], -near, np.maximum(near, .02)).reshape(n)
        if close:                                     # cloth spans a hollow, it isn't painted into it
            out = distance_transform_edt(d < close, sampling=h) - distance_transform_edt(d >= close, sampling=h)
            d = np.minimum(d, np.maximum(close - out, -9))
        self.d = (gaussian_filter(d, soft / h) if soft else d).astype("f")
    def __call__(self, p):
        q = np.stack([(np.asarray(p[i], float) - self.low[i]) / self.h for i in range(3)])
        top = np.array(self.d.shape)[:, None] - 1.001
        shape = q[0].shape
        q = q.reshape(3, -1)
        k = np.clip(q, 0, top)
        return (map_coordinates(self.d, k, order=1, mode="nearest") + np.linalg.norm(q - k, axis=0) * self.h).reshape(shape)

class Skin:
    """A part of the body as it is, with everything the painter wants to know about each corner."""
    mirror = rigid = False
    bone, sheet, scale, extra = "face", None, 1.0, None
    box = ((-99, -99, -99), (99, 99, 999))
    def __init__(self, part, one, faces, look=None, grow=0.0):
        used, f = np.unique(faces, return_inverse=True)
        self.part, self.one, self.used, self.look, self.grow = part, one, used, look, grow
        self.f = f.reshape(-1, 4)
        self.v, self.n = one.v[used] + one.n[used] * grow, one.n[used]
        self.shape = lambda p: 0 * p[0] + 99
        self.tris = len(self.f) * 2
    def mesh(self):
        ob = bake._object("skin", self.v, np.concatenate([self.f[:, [0, 1, 2]], self.f[:, [0, 2, 3]]]))
        return ob

class Person:
    def __init__(self, name):
        global NOW
        NOW = self
        self.h, self.w = who.HUMANS[name], looks.LOOKS[name]
        v, self.parts, self.k = human.fit(self.h, human.shape(self.h))
        plain, _, _ = human.fit(PLAIN, human.shape(PLAIN))
        _, F, vt, ft, names = human.base()
        self.names, self.F = names, F
        self.v, self.c = v, plain - body.HEAD
        self.faces = F[np.array(names["body"])]
        self.n = human.normals(v, self.faces)
        uv = np.zeros((len(v), 2)); uv[F.ravel()] = vt[ft.ravel()]
        def mask(n):
            im = np.array(Image.open(human.DATA / "textures" / f"mpfb_{n}.jpg").convert("L")) / 255
            h, w = im.shape
            m = im[np.clip(((1 - uv[:, 1]) * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)].copy()
            m[human.BODY:] = 0
            return m
        self.a = {"lips": mask("lips"), "inner": mask("inside-mouth"), "ear": mask("ears"), "nail": mask("fingernails"), "face": step(-14, -11, self.c[:, 2]) * step(0, 4, self.c[:, 1])}
        g = human.groups()
        # the edge of the lids: skin that lies close to the eyeball
        self.eye = [human.ring(v, f"helper-{s}-eye") for s in "lr"]
        plain_eye = [human.ring(self.c, f"helper-{s}-eye") for s in "lr"]
        near = np.min([np.linalg.norm(self.c - e, axis=1) - r for e, r in plain_eye], 0)
        self.a["lids"] = step(.55, .05, near) * (self.c[:, 1] > 6)
        # hands: knuckles, creases, and the palm
        kn, cr, palm = np.zeros(len(v)), np.zeros(len(v)), np.zeros(len(v))
        for s, n in (("l", "L"), ("r", "R")):
            hand = human.share(f"wrist.{n}") + sum(q for m, q in human.pulls().items() if m.endswith(f".{n}") and m.startswith(("finger", "metacarpal")))
            j = lambda i: v[g[f"joint-{s}-finger-{i}"]].mean(0)
            thumb, small = j("2-1"), j("5-1")
            across, along_ = thumb - small, j("3-1") - v[g[f"joint-{s}-hand"]].mean(0)
            back = np.cross(across, along_) * (1 if s == "l" else -1)
            back /= np.linalg.norm(back)
            if (back @ np.array([1 if s == "l" else -1, 0, 0])) < 0: back = -back
            for i in range(1, 6):
                for k in (1, 2, 3):
                    J, K = j(f"{i}-{k}"), j(f"{i}-{k + 1}")
                    way = (K - J) / np.linalg.norm(K - J)
                    d = v - J
                    near = (np.linalg.norm(d, axis=1) < 1.5) * (hand > .3)
                    kn = np.maximum(kn, near * bell(np.linalg.norm(d, axis=1), 1.0) * step(-.1, .4, d @ back))
                    cr = np.maximum(cr, near * bell(d @ way, .10) * (k > 1))
            palm = np.maximum(palm, hand * step(.0, -.6, self.n @ back))
        self.a |= {"knuckle": kn, "crease": cr, "palm": palm}
        self.fields()
        P = self.cloud[0]
        ring_ = P[(np.abs(P[:, 2] - 70) < 2) & (P[:, 0] > 0) & (P[:, 0] < 24)]
        self.stout = np.clip((ring_[:, 0].max() - ring_[:, 0].min()) / 16.0, .85, 1.35)
        self.pull = self.weigh()
        self.tree = cKDTree(v[:human.BODY])
        keep = np.flatnonzero(self.parts["head"][:human.BODY] > .5)
        self.keep, self.htree, self.ctree = keep, cKDTree(v[keep]), cKDTree(self.c[keep])

    def dense(self, faces):
        """Many points on a surface, with the way out."""
        f = faces
        s = [(a, b) for a in (.17, .5, .83) for b in (.17, .5, .83)]
        P = [self.v[f[:, 0]] * (1 - a) * (1 - b) + self.v[f[:, 1]] * a * (1 - b) + self.v[f[:, 2]] * a * b + self.v[f[:, 3]] * (1 - a) * b for a, b in s]
        N = [self.n[f[:, 0]] * (1 - a) * (1 - b) + self.n[f[:, 1]] * a * (1 - b) + self.n[f[:, 2]] * a * b + self.n[f[:, 3]] * (1 - a) * b for a, b in s]
        P, N = np.concatenate(P), np.concatenate(N)
        return P, N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)

    def fields(self):
        q = self.parts
        P, N = self.dense(self.faces)
        self.cloud = P, N, cKDTree(P)
        f = np.tile(self.faces, (9, 1))
        of = lambda *names: sum(q[n][f].mean(1) for n in names)
        left = P[:, 0] > -.6
        arm = of("armL", "foreL")
        self.trunk = Field(self, left & (arm < .5) & (of("handL", "shinL", "footL", "head") < .5) & (P[:, 2] > 76), (-1, -30, 70), (34, 38, 164), .55, .8, 7.0)
        self.arm = Field(self, left & ((arm > .5) | (P[:, 0] > 13.5) & (P[:, 2] > 128) & (of("trunk") > .3)) & (P[:, 2] > 84), (6, -18, 70), (64, 20, 160), .5, .4)
        self.leg = Field(self, left & ((of("thighL", "shinL") > .5) | (P[:, 2] < 92) & (of("trunk") > .5)), (-3, -26, 2), (36, 32, 110), .55, .5)

    def weigh(self):
        """What our bones pull, for each corner of the body. Hands and face go by the plugin's own weights."""
        out = rig._weights(self.v, body.BODIES["manolo"])
        N, P = rig.NAMES, human.pulls()
        for n in "LR":
            hand = human.share(f"wrist.{n}") + sum(q for m, q in P.items() if m.endswith(f".{n}") and m.startswith(("finger", "metacarpal")))
            point, rest = sum(P[f"finger2-{i}.{n}"] for i in (1, 2, 3)), sum(P[f"finger{k}-{i}.{n}"] for k in (3, 4, 5) for i in (1, 2, 3))
            cols = [N.index(f"{b}_{n}") for b in ("hand", "fingers", "pointer")]
            total = out[:, cols].sum(1)
            on = hand > .5
            out[on] = 0
            fore = np.clip(1 - hand, 0, 1)
            out[on, N.index(f"forearm_{n}")] = fore[on]
            out[on, cols[1]], out[on, cols[2]] = rest[on], point[on]
            out[on, cols[0]] = np.clip(hand - rest - point, 0, 1)[on]
        head = self.parts["head"]
        on = np.r_[np.flatnonzero(head[:human.BODY] > .995), np.arange(human.BODY, len(self.v))]
        out[on] = 0
        out[on, N.index("head")] = 1
        jaw = np.clip(P["jaw"] + P["oris05"] + P["oris07.L"] + P["oris07.R"] + .35 * (P["risorius03.L"] + P["risorius03.R"]) + sum(q for m, q in P.items() if m.startswith("tongue")), 0, 1)
        g = human.groups()
        jaw[g["helper-lower-teeth"]] = jaw[g["helper-tongue"]] = 1; jaw[g["helper-upper-teeth"]] = 0
        h = out[:, N.index("head")].copy()
        lid = {n: P[f"orbicularis03.{n}"] for n in "LR"}
        up = {n: .9 * P[f"oculi01.{n}"] for n in "LR"}
        out[:, N.index("jaw")] = h * jaw
        for n in "LR": out[:, N.index(f"lid_{n}")], out[:, N.index(f"brow_{n}")] = h * lid[n], h * up[n]
        out[:, N.index("head")] = h * np.clip(1 - jaw - sum(lid.values()) - sum(up.values()), 0, 1)
        return rig.four(out)

    # what the old scripts ask a head
    def bend(self, p):
        q = np.stack([np.ravel(a) for a in p], 1) + body.HEAD
        d, i = self.htree.query(q, k=3)
        w = 1 / (d + .02) ** 2
        i = self.keep[i]
        c = ((self.c[i] + q[:, None] - self.v[i]) * w[:, :, None]).sum(1) / w.sum(1)[:, None]
        return [c[:, k].reshape(np.shape(p[0])) for k in range(3)]
    def place(self, p):
        q = np.stack(np.broadcast_arrays(*[np.atleast_1d(np.asarray(a, float)) for a in p]), 1)
        d, i = self.ctree.query(q, k=3)
        w = 1 / (d + .02) ** 2
        i = self.keep[i]
        v = ((self.v[i] - body.HEAD + q[:, None] - self.c[i]) * w[:, :, None]).sum(1) / w.sum(1)[:, None]
        return [v[:, k] for k in range(3)]
    def skull(self):
        if not hasattr(self, "_skull"):
            P = self.cloud[0]
            f = np.tile(self.faces, (9, 1))
            self._skull = Field(self, (P[:, 2] > body.HEAD[2] - 26) & (self.a["inner"][f].mean(1) < .5), (-14, -15, -24), (14, 15, 18), .3, at=body.HEAD)
        return self._skull

NOW: Person = None

# ---------------------------------------------------------------- the old scripts look at the new bodies

def patch():
    half = lambda p: [np.abs(p[0]), p[1], p[2]]
    trunk = lambda p, b: NOW.trunk(half(p))
    arm = lambda p, b, ease=0.0: NOW.arm(half(p)) - ease
    def leg(p, b, ease=0.0, wide=0.0):
        q = half(p)
        d = NOW.leg(q) - ease - wide * step(30, 8, p[2])
        if wide <= .3: return d
        t = NOW.stout                                 # trousers fall straight from the seat, they don't follow the calf
        return join(d, join(limb(q, body.HIP, body.KNEE, 8.8 * t + ease, 7.0 * t + ease), limb(q, body.KNEE, body.ANKLE, 7.0 * t + ease, 6.0 * t + ease), 2), 3)
    for m in (body, clothes, rig):
        m.trunk, m.arm, m.leg = trunk, arm, leg
        m.head_size = lambda w: 1.0
    body.head_size = lambda w: 1.0
    people.bend = lambda p, w: p if len(np.shape(p[0])) and getattr(people, "plain", False) else NOW.bend(p)
    people.place = lambda p, w: NOW.place(p)
    rig._weights = rig.weights
    def weights(v, b, skirt=False): return rig._weights(v, b, skirt)
    rig.weights = weights
    old_face = rig.face
    def face(v, w, out):
        """Skin has its own weights. What lies on it (hair, lashes) takes those of the nearest corner."""
        d, i = NOW.tree.query(v, k=2)
        k = 1 / (d + .01)
        k = (k / k.sum(1, keepdims=True))[:, :, None]
        return rig.four((NOW.pull[i] * k).sum(1))
    rig.face = face
    thin, soft_, paint_ = bake.thin, bake.normals_from, bake.paint
    bake.thin = lambda p, keep=None, others=(): p.mesh() if isinstance(p, Skin) else thin(p, None, [o for o in others if not isinstance(o, Skin)])
    bake.normals_from = lambda ob, p: p.n * [1, -1, 1] if isinstance(p, Skin) else soft_(ob, p)
    bake.paint = lambda ob, p, *a: paint_skin(ob, p, *a) if isinstance(p, Skin) else paint_(ob, p, *a)
    clothes.arms = lambda w, b, start, extra=None, tris=3000, glove=None: [Skin("torso", NOW, below(start), glove, .16 if glove else 0)]
    build.WORK = WORK

def below(start):
    """The arm from a place on: up to 1 is the upper arm, up to 2 the lower one."""
    q = NOW.v[NOW.faces].mean(1)
    h = [np.abs(q[:, 0]), q[:, 1], q[:, 2]]
    arm = sum(NOW.parts[f"{n}{s}"] for n in ("arm", "fore", "hand") for s in "LR")[NOW.faces].mean(1) > .5
    return NOW.faces[arm & (body.sleeve_end(h, start) > -3.0)]

def paint_skin(ob, piece, size, color, bump, shine):
    one, w = piece.one, piece.one.w
    ids, tri, k, vi = bake._texels(ob, size)
    corner = piece.used[vi[tri]]
    k = k[:, :, None]
    get = lambda a: (a[corner] * k).sum(1) if a.ndim == 2 else (a[corner] * k[..., 0]).sum(1)
    p, c = get(one.v), get(one.c)
    split = lambda a: [a[:, i] for i in range(3)]
    n = np.maximum(len(ids) // 300000, 1)
    C, R, H = np.zeros((len(ids), 3), "f"), np.zeros(len(ids), "f"), np.zeros(len(ids), "f")
    masks = {m: get(a) for m, a in one.a.items()}
    for part in np.array_split(np.arange(len(ids)), n):
        pp, cc = split(p[part]), split(c[part])
        if piece.look:
            C[part], R[part] = piece.look[0](pp)
            H[part] = piece.look[1](pp)
        else:
            people.plain = True
            C[part], R[part], H[part] = skin.paint(cc, pp, {m: a[part] for m, a in masks.items()}, w)
            people.plain = False
            if piece.extra: C[part], R[part] = piece.extra(pp, C[part], R[part])
    # from heights to slopes. How long is one point of the picture here?
    uv = np.empty(len(ob.data.loops) * 2); ob.data.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2) * size
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    flat = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])
    q = piece.v[vi]
    real = np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1)
    cm = np.sqrt(real / np.maximum(flat, 1e-9))[tri]
    pic, seen = np.zeros(size * size, "f"), np.zeros(size * size, bool)
    pic[ids], seen[ids] = H, True
    def go(o):
        i = np.clip(ids + o, 0, size * size - 1)
        j = np.clip(ids - o, 0, size * size - 1)
        return np.where(seen[i], pic[i], H) - np.where(seen[j], pic[j], H)
    s = np.stack([-go(1) / (2 * cm), -go(size) / (2 * cm), np.ones(len(ids))], 1)
    s[:, :2] = np.clip(s[:, :2], -1.2, 1.2)
    color[ids], shine[ids] = np.clip(C, 0, 1), np.clip(R, .04, 1)
    bump[ids] = s / np.linalg.norm(s, axis=1, keepdims=True)
    return ids

# ---------------------------------------------------------------- the head

def eyeball(one, side):
    """One eye, from the front. Wet, with an iris that isn't flat."""
    (at, r), w = one.eye[side], one.w
    def look(p):
        d = np.stack([(p[i] - at[i]) for i in range(3)], 1)
        d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
        s = 1 if side == 0 else -1
        g = np.array([.03 * s, 1, .0]); g /= np.linalg.norm(g)
        a = np.degrees(np.arccos(np.clip(d @ g, -1, 1))) * (r / 1.53)
        t = np.arctan2(d[:, 2], d[:, 0])
        fibre = clouds(np.cos(t) * 11, np.sin(t) * 11 + a * .06, 0 * a + side, 3, 4)
        c = np.array([.56, .50, .455]) * (1 - .30 * np.clip(a / 60, 0, 1))[:, None]
        vein = step(.86, .99, 1 - np.abs(clouds(np.cos(t) * 5, np.sin(t) * 5, a * .035, 3, 8)))
        c = c * (1 - np.outer((.25 + .5 * min(w["bags"], 1.2)) * vein * step(27, 50, a), [.12, .75, .75]))
        k = step(23.6, 22.0, a)[:, None]
        iris = np.array(w["iris"]) * (np.interp(a, (9, 13, 18, 23), (.75, 1.7, 1.25, .45)) * (1 + .55 * fibre))[:, None]
        c = c * (1 - k) + iris * k
        c = c * (1 - .75 * bell(a - 22.8, 1.5))[:, None] * (1 - .97 * step(9.6, 8.4, a))[:, None]
        up = d[:, 2]                                 # the lid throws a shadow on it
        c = c * (1 - .55 * step(.10, .42, up))[:, None]
        return c, np.full(len(a), .06)
    p = clothes.Piece("head", lambda p: ball(p, at, r * .985), (at - r - .4, at + r + .4), .13, 420, (look, lambda p: 0 * p[0]), False, rigid=True)
    p.sheet, p.scale, p.bone = "disc", 1.6, "eye"
    return p

class Helper(Skin):
    """Teeth and tongue, as the plugin has them."""
    def __init__(self, one, name, bone):
        super().__init__("head", one, one.F[np.array(one.names[name])])
        self.n = human.normals(one.v, one.F[np.array(one.names[name])])[self.used]
        self.bone, self.scale = bone, .55
        up = "upper" in name
        def paint(p):
            if "tongue" in name: return np.tile([.30, .075, .065], (len(p[0]), 1)) * (1 + .2 * clouds(p[0] * 3, p[1] * 3, p[2] * 3, 2, 3))[:, None], np.full(len(p[0]), .4)
            x, z = p[0], p[2] - self.v[:, 2].mean()
            c = np.array([.50, .42, .29]) * (1 + .18 * cloud(p[0] * 2, p[1] * 2, p[2], 7))[:, None]
            gum = step(.35, .75, z if up else -z)
            c = mixed(c, [.22, .05, .045], gum)
            return c, np.full(len(x), .38)
        self.look = (paint, lambda p: 0 * p[0])

def mixed(a, to, k): return a * (1 - k[:, None]) + np.asarray(to) * k[:, None]

def head_pieces(one, low):
    """The head and as much of neck and chest as the clothes leave open. `low` says for each place on the body whether it is seen."""
    q = one.v[one.faces].mean(1)
    f = one.faces[low(q) & ~deep(one)]
    face = Skin("head", one, f)
    face.sheet = "one"
    out = [face, eyeball(one, 0), eyeball(one, 1)]
    return out + [Helper(one, "helper-upper-teeth", "head"), Helper(one, "helper-lower-teeth", "jaw"), Helper(one, "helper-tongue", "jaw")]

def deep(one):
    """Throat and nose go far inside. Nobody sees that."""
    c = one.c[one.faces].mean(1)
    return (one.a["inner"][one.faces].mean(1) > .5) & (c[:, 1] < 3.5) | (np.linalg.norm(c - [0, 0, -4], axis=1) < 4.2)

def person(name):
    global NOW
    start = time.time()
    np.random.seed(1)
    NOW = one = Person(name)
    w = one.w
    people.PEOPLE[name] = w
    skull = one.skull()
    people.head = lambda p, w: skull(p)
    print(name, "body", round(time.time() - start), "s", flush=True)
    pieces = looks.dress(name, one, Skin, below)
    pieces = head_pieces(one, looks.OPEN[name]) + pieces
    build.SIZE = {"head": 2048, "torso": 2048, "legs": 1024} if not os.environ.get("QUICK") else dict.fromkeys(("head", "torso", "legs"), 1024)
    body.BODIES[name] = {**body.BODIES[name], "arm": 1.0, "fat": 0.0, **looks.BODY.get(name, {})}
    rig_, whole = build.person(name, pieces, w=w)
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f"{name}.blend"), compress=True)
    build.export(OUT / f"{name}.glb")
    print(name, "done", round(time.time() - start), "s", flush=True)

if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    rig._weights = rig.weights
    patch(); looks.patch(lambda: NOW)
    for n in sys.argv[1:] or [k for k in who.HUMANS]: person(n)
