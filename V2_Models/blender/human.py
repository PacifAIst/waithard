"""A real body from the CC0 data of MPFB 2: shapes from numbers, moved onto our own 32 joints.
MPFB's files are read directly, nothing of its program is copied. Where they are: MPFB=/path/to/mpfb2.
Centimetres, as in /blender: x to the person's left, y forward, z up."""
import functools, gzip, itertools, json, os, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "blender"))
import body

DATA = pathlib.Path(os.environ.get("MPFB", "/tmp/mh/mpfb2")) / "src" / "mpfb" / "data"
BODY = 13380                                           # the first corners are the body, the others are helpers

@functools.cache
def base():
    """Corners, squares, places in the picture (one for each corner of a square), and the squares by name."""
    v, vt, f, ft, names, cur = [], [], [], [], {}, None
    for line in open(DATA / "3dobjs" / "base.obj"):
        k = line.split()
        if not k: continue
        if k[0] == "v": v.append([float(a) for a in k[1:4]])
        elif k[0] == "vt": vt.append([float(a) for a in k[1:3]])
        elif k[0] == "g": cur = k[1]
        elif k[0] == "f":
            q = [a.split("/") for a in k[1:]]
            names.setdefault(cur, []).append(len(f))
            f.append([int(a[0]) - 1 for a in q]); ft.append([int(a[1]) - 1 for a in q])
    return np.array(v), np.array(f)[:, ::-1], np.array(vt), np.array(ft)[:, ::-1], names        # our axes are a mirror of theirs

@functools.cache
def target(name):
    file = DATA / "targets" / f"{name}.target.gz"
    if not file.exists(): return None
    rows = [l.split() for l in gzip.open(file, "rt") if l.strip() and l[0] != "#"]
    return np.array([int(r[0]) for r in rows], int), np.array([[float(a) for a in r[1:4]] for r in rows], float).reshape(-1, 3)

def parts(kind, value):
    """Which two files lie on both sides of a number, and how much of each."""
    for p in json.load(open(DATA / "targets" / "macrodetails" / "macro.json"))["macrotargets"][kind]["parts"]:
        if p["lowest"] <= value <= p["highest"]:
            t = np.clip((value - max(p["lowest"], 0)) / (min(p["highest"], 1) - max(p["lowest"], 0)), 0, 1)
            return [(n, k) for n, k in ((p["low"], 1 - t), (p["high"], t)) if n and k > 1e-3]
    return []

def shape(h):
    """All corners of a person, in the plugin's own units and pose."""
    v = base()[0].copy()
    def add(name, k):
        t = target(name)
        if t is None: raise FileNotFoundError(name)
        np.add.at(v, t[0], t[1] * k)
    gender, age = parts("gender", h["man"]), parts("age", .5 + (h["age"] - 25) / 130)
    muscle, weight = parts("muscle", h["muscle"]), parts("weight", h["weight"])
    for (g, a), (o, c) in itertools.product(gender, age):
        for race, r in h["from"].items(): add(f"macrodetails/{race}-{g}-{o}", a * c * r)
        for (m, x), (w, y) in itertools.product(muscle, weight):
            add(f"macrodetails/universal-{g}-{o}-{m}-{w}", a * c * x * y)
            for p, k in parts("proportions", h.get("ideal", .5)):
                add(f"macrodetails/proportions/{g}-{o}-{m}-{w}-{p}", a * c * x * y * k)
            if g == "female":
                for (cup, k), (firm, l) in itertools.product(parts("cupsize", h.get("cup", .5)), parts("firmness", h.get("firm", .6))):
                    if target(f"breast/{g}-{o}-{m}-{w}-{cup}-{firm}") is not None: add(f"breast/{g}-{o}-{m}-{w}-{cup}-{firm}", a * c * x * y * k * l)
    for name, k in h["face"].items():
        folder, rest = name.split("/")
        for n in ([f"{folder}/{s}-{rest}" for s in "lr"] if target(f"{folder}/l-{rest}") is not None else [name]): add(n, k)
    return v

@functools.cache
def groups():
    g = json.load(open(DATA / "mesh_metadata" / "basemesh_vertex_groups.json"))
    return {k: np.concatenate([np.arange(a, b + 1) for a, b in v]) for k, v in g.items() if len(v) and not isinstance(v[0], (int, float))}

@functools.cache
def pulls():
    """How much each of the plugin's own bones pulls at each corner."""
    out = {}
    for n, rows in json.load(open(DATA / "rigs" / "standard" / "weights.default.json"))["weights"].items():
        w = np.zeros(len(base()[0]))
        for i, k in rows: w[i] = k
        out[n] = w
    return out

def share(*names): return sum(w for n, w in pulls().items() if n.startswith(names))

def turn(a, b):
    """The shortest turn from one direction to another."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    c, d = np.cross(a, b), a @ b
    k = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]])
    return np.eye(3) + k + k @ k / (1 + d)

def fit(h, v):
    """Onto our joints. Every piece is turned and stretched along its bone, and grows by the same amount to the sides."""
    v = v[:, [0, 2, 1]] * 10                           # our axes and centimetres
    g = groups()
    j = lambda n: v[g[f"joint-{n}"]].mean(0)
    B = body.BONES
    ours = lambda n, end=1: np.array(B[n][end], float)
    k = (ours("upper_arm_L")[2] - ours("foot_L")[2]) / (j("l-shoulder")[2] - j("l-ankle")[2])
    size = k * h.get("head", 1.0)
    eyes = (j("l-eye") + j("r-eye")) / 2
    seat = np.array([0, 1.5 + 6.55 + h.get("ahead", 0), 168.5])                   # between the eyes
    seg = {}                                          # name: (from, to) there, (from, to) here, width
    for s, n in (("l", "L"), ("r", "R")):
        thick = k * h.get("thick", 1.0)
        seg[f"arm{n}"] = (j(f"{s}-shoulder"), j(f"{s}-elbow"), ours(f"upper_arm_{n}"), ours(f"upper_arm_{n}", 2), thick)
        seg[f"fore{n}"] = (j(f"{s}-elbow"), j(f"{s}-hand"), ours(f"forearm_{n}"), ours(f"forearm_{n}", 2), thick)
        hand = (j(f"{s}-finger-3-1") + j(f"{s}-finger-4-1") + j(f"{s}-finger-2-1")) / 3
        to = ours(f"forearm_{n}", 2)
        way = ours(f"hand_{n}", 2) - to
        seg[f"hand{n}"] = (j(f"{s}-hand"), hand, to, to + way, None)
        seg[f"thigh{n}"] = (j(f"{s}-upper-leg"), j(f"{s}-knee"), ours(f"thigh_{n}"), ours(f"thigh_{n}", 2), k)
        seg[f"shin{n}"] = (j(f"{s}-knee"), j(f"{s}-ankle"), ours(f"shin_{n}"), ours(f"shin_{n}", 2), k)
        seg[f"foot{n}"] = (j(f"{s}-ankle"), j(f"{s}-foot-1"), ours(f"foot_{n}"), ours(f"foot_{n}", 2), k)
    def move(a, b, c, d, w):
        long_ = np.linalg.norm(d - c) / np.linalg.norm(b - a)
        w = w or long_
        u = (b - a) / np.linalg.norm(b - a)
        S = w * np.eye(3) + (long_ - w) * np.outer(u, u)
        R = turn(b - a, d - c)
        return lambda p: (p - a) @ (R @ S).T + c
    moves = {n: move(*s) for n, s in seg.items()}
    # hands: also turned about the arm, until the thumb looks forward as ours does
    for s, n, m in (("l", "L", 1), ("r", "R", -1)):
        f = moves[f"hand{n}"]
        way = ours(f"hand_{n}", 2) - ours(f"forearm_{n}", 2); way /= np.linalg.norm(way)
        flat = lambda a: (lambda b: b / np.linalg.norm(b))(a - (a @ way) * way)
        now, want = flat(f(j(f"{s}-finger-2-1")) - f(j(f"{s}-finger-5-1"))), flat(np.array([-.10 * m, 1.0, .12]))
        a = np.arctan2(np.cross(now, want) @ way, now @ want)
        def spun(p, f=f, a=a, way=way, c=ours(f"forearm_{n}", 2)):
            q = f(p) - c
            return q * np.cos(a) + np.cross(way, q) * np.sin(a) + np.outer(q @ way, way) * (1 - np.cos(a)) + c
        moves[f"hand{n}"] = spun
    # the trunk: heights by joints, widths by the size
    there = [j("l-upper-leg")[2], j("spine-4")[2], j("spine-2")[2], j("l-shoulder")[2], j("neck")[2]]
    here = [ours("thigh_L")[2], 105.0, 125.0, ours("upper_arm_L")[2], 151.5]
    mid = j("l-shoulder")[1]
    def trunk(p):
        z = p[:, 2]
        o = p * k
        o[:, 2] = np.interp(z, there, here)
        o[:, 2] = np.where(z < there[0], here[0] + (z - there[0]) * k, np.where(z > there[-1], here[-1] + (z - there[-1]) * k, o[:, 2]))
        back = np.interp(z, [there[0], there[3]], [j("l-upper-leg")[1], mid]) * k
        o[:, 1] = p[:, 1] * k - back + np.interp(o[:, 2], [93, 146], [0, -2.0])
        o[:, 0] *= np.interp(o[:, 2], [100, 146], [1, ours("upper_arm_L")[0] / (j("l-shoulder")[0] * k)])
        return o
    head = lambda p: (p - eyes) * size + seat
    w = {"trunk": share("root", "pelvis", "spine", "breast", "clavicle", "shoulder01"), "head": share("head", "jaw", "oris", "levator", "risorius", "orbic", "oculi", "temporalis", "special", "tongue", "eye", "neck03") + share("neck02") * .65 + share("neck01") * .2}
    w["trunk"] = w["trunk"] + share("neck02") * .35 + share("neck01") * .8
    for n in "LR":
        at = lambda *names: sum(q for m, q in pulls().items() if m.endswith(f".{n}") and m.startswith(names))
        w |= {f"arm{n}": at("upperarm"), f"fore{n}": at("lowerarm"), f"hand{n}": at("wrist", "finger", "metacarpal"), f"thigh{n}": at("upperleg"), f"shin{n}": at("lowerleg"), f"foot{n}": at("foot", "toe")}
    # helpers have no weights of their own: they go with the head (eyes, teeth, tongue)
    for n in ("helper-l-eye", "helper-r-eye", "helper-upper-teeth", "helper-lower-teeth", "helper-tongue", *(f"helper-{a}-eyelashes-{b}" for a in "lr" for b in (1, 2))):
        for m in w: w[m][g[n]] = 0
        w["head"][g[n]] = 1
    total = np.maximum(sum(w.values()), 1e-9)
    moves |= {"trunk": trunk, "head": head}
    out = sum(moves[n](v) * (w[n] / total)[:, None] for n in w)
    return out, {n: q / total for n, q in w.items()}, size

def ring(v, name):
    """Middle and size of an eyeball."""
    p = v[groups()[name]]
    c = (p.min(0) + p.max(0)) / 2
    return c, (p.max(0) - p.min(0))[0] / 2

def normals(v, f):
    n = np.zeros_like(v)
    a = np.cross(v[f[:, 2]] - v[f[:, 0]], v[f[:, 3]] - v[f[:, 1]])
    for i in range(4): np.add.at(n, f[:, i], a)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
