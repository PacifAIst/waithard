"""The movements, on the skeleton alone. Everything stays in place: the rules move the body.
In Blender's directions: x to the person's left, -y forward, z up, in metres."""
import pathlib, tomllib
import bpy, numpy as np
import body, rig

FPS = 30
P = {n: np.array(rig.put(a)) for n, (_, a, _, _) in body.BONES.items()}
END = {n: np.array(rig.put(b)) for n, (_, _, b, _) in body.BONES.items()}
UP = {n: p for n, (p, *_) in body.BONES.items()}
X, FWD, Z = np.array([1.0, 0, 0]), np.array([0, -1.0, 0]), np.array([0, 0, 1.0])
wave = lambda t, at=0.0: np.cos(2 * np.pi * (t - at))
ease = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))

def turn(axis, deg):
    a, t = np.asarray(axis, float), np.radians(deg)
    a = a / np.linalg.norm(a)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * k + (1 - np.cos(t)) * k @ k

def lean(deg): return turn(X, deg)                 # forward
def yaw(deg): return turn(Z, deg)                  # to the left
def tilt(deg): return turn(FWD, -deg)              # sinks towards the left

def frame(way, side):
    w = way / np.linalg.norm(way)
    s = side - (side @ w) * w
    s = s / np.linalg.norm(s)
    return np.stack([w, s, np.cross(w, s)], 1)

def aim(way, side, rest_way, rest_side): return frame(way, side) @ frame(rest_way, rest_side).T

class Pose:
    """For each bone, how far it is turned away from standing still, and where it begins."""
    def __init__(self): self.r, self.at, self.miss = {"root": np.eye(3)}, {"root": P["root"].copy()}, 0.0
    def set(self, name, turned, shift=None):
        up = UP[name]
        self.r[name] = turned
        self.at[name] = self.at[up] + self.r[up] @ (P[name] - P[up]) + (0 if shift is None else np.asarray(shift))
    def on(self, name, turned): self.set(name, self.r[UP[name]] @ turned)

    def back(self, hips, shift, spine, chest, neck, head):
        self.set("hips", hips, shift); self.set("spine", spine); self.set("chest", chest); self.set("neck", neck); self.set("head", head)

    def leg(self, s, ankle, foot, out=6):
        """Bends hip and knee so that the ankle comes to `ankle`. The knee looks a little outward."""
        k = 1 if s == "L" else -1
        t, h, f = f"thigh_{s}", f"shin_{s}", f"foot_{s}"
        self.on(t, np.eye(3))
        a, b = np.linalg.norm(P[h] - P[t]), np.linalg.norm(P[f] - P[h])
        d = ankle - self.at[t]
        far = np.linalg.norm(d)
        self.miss = max(self.miss, far - (a + b) * .9985)
        far_ = min(far, (a + b) * .9985)
        d = d / far
        ahead = yaw(out * k) @ self.r["hips"] @ FWD
        ahead = ahead - (ahead @ d) * d
        ahead /= np.linalg.norm(ahead)
        c = (a * a + far_ * far_ - b * b) / (2 * a * far_)
        knee = d * a * c + ahead * a * np.sqrt(max(0, 1 - c * c))
        side = np.cross(d, ahead)
        rest_side = np.cross(-Z, FWD)
        self.r[t] = aim(knee, side, P[h] - P[t], rest_side)
        self.set(h, aim(d * far_ - knee, side, P[f] - P[h], rest_side))
        self.set(f, foot)

    def arm(self, s, swing, out, bend, twist=0, wrist=0, curl=18, point=None, lift=0, across=0, roll=0):
        """`swing` forward and `out` to the side, both from hanging down. `bend` the elbow, `curl` the fingers."""
        k = 1 if s == "L" else -1
        c = self.r["chest"]
        out = out + WIDE[0] * max(0, np.cos(np.radians(swing))) ** .5
        self.set(f"shoulder_{s}", c @ turn(FWD, lift * k))
        u, l, h = f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"
        side = np.array([1.0, 0, 0])
        base = c @ yaw(across * k)
        down = turn(FWD, out * k) @ lean(-swing) @ -Z
        hinge = turn(down, twist * k) @ turn(FWD, out * k) @ side
        self.set(u, base @ aim(down, hinge, P[l] - P[u], side))
        low = turn(hinge, -bend - 8) @ down
        self.set(l, base @ aim(low, hinge, P[h] - P[l], side))
        over = (P[h] - P[l]) / np.linalg.norm(P[h] - P[l])                     # palm up is above zero
        self.r[l] = self.r[l] @ turn(over, -.35 * roll * k)
        self.on(h, turn(FWD, (9 if WIDE[0] else 0) * k) @ turn(over, -.65 * roll * k) @ lean(wrist))          # thick arms stand out, and the hand goes on in their direction
        way = P[f"fingers_{s}"] - P[h]
        way = way / np.linalg.norm(way)
        palm = np.cross(way, FWD) * k
        bend_ = np.cross(way, palm)
        self.on(f"fingers_{s}", turn(bend_, curl)); self.on(f"pointer_{s}", turn(bend_, curl * .8 if point is None else point))

    def face(self, jaw=-2.8, eyes=(0, 0), blink=0.0, brows=(0, 0), ribs=0.0):
        """`jaw` open, `eyes` to the left and down, `brows` up and pressed together, `ribs` swollen: all in degrees. `blink` from 0 to 1."""
        self.on("ribs", lean(-ribs)); self.on("jaw", lean(jaw))
        for s, k in (("L", 1), ("R", -1)):
            self.on(f"eye_{s}", yaw(eyes[0]) @ lean(eyes[1]))
            self.on(f"lid_{s}", lean(44 * blink + .5 * eyes[1]))
            self.on(f"brow_{s}", lean(-brows[0] * .8) @ turn(FWD, brows[1] * k))

def standing(s, wide=1.0, ahead=0.0, open_=8):
    k = 1 if s == "L" else -1
    p = P[f"foot_{s}"].copy()
    p[0] += .01 * wide * k; p[1] -= ahead * .01
    return p, yaw(open_ * k)

WIDE = [0.0]                                       # how many degrees farther out the arms hang, beside a heavy body

def keyed(t, *points):
    """Goes softly from value to value: (when, value), …"""
    for (a, u), (b, v) in zip(points[:-1], points[1:]):
        if t <= b: return u + (v - u) * float(ease((t - a) / max(1e-6, b - a)))
    return points[-1][1]

ARM = dict(swing=1, out=14, bend=15, twist=-6, wrist=0, curl=26, point=None, lift=.5, roll=0)
CALM = dict(hip=(0, 0, -.012), hips=(3, 0, 1), spine=(2, 0, 4), chest=(0, 0, 5.5), neck=(-1, 0, 9), head=(-2, 0, 3),      # each (to the left, sinks to the left, forward)
            L=ARM, R=ARM, jaw=-1.5, eyes=(0, 0), blink=0.0, brows=(0, 0), ribs=0.0, step=(0, 0), wide=(1.5, 1.0))

def mix(a, b, k):
    """Between two attitudes. What `b` doesn't say stays as in `a`."""
    if isinstance(a, dict): return {n: mix(a[n], b[n], k) if n in b else a[n] for n in a}
    if isinstance(a, tuple): return tuple(mix(u, v, k) for u, v in zip(a, b))
    if a is None or b is None: return b if k > .5 else a
    return a + (b - a) * k

def turned(v): return yaw(v[0]) @ tilt(v[1]) @ lean(v[2])

def attitude(d):
    p = Pose()
    p.back(turned(d["hips"]), list(d["hip"]), turned(d["spine"]), turned(d["chest"]), turned(d["neck"]), turned(d["head"]))
    for s, at, open_, w, up in (("L", 3, 12, d["wide"][0], d["step"][0]), ("R", -3, 9, d["wide"][1], d["step"][1])):
        a, f = standing(s, w, at, open_)
        p.leg(s, a + Z * up + FWD * up * .5, f @ lean(up * 90))
        p.arm(s, **d[s])
    p.face(d["jaw"], d["eyes"], d["blink"], d["brows"], d["ribs"])
    return p

def idle(t):
    """Eight seconds: breathes twice, and looks over both shoulders. The eyes go first, the head follows, the neck and the chest a little."""
    breath, sway = wave(2 * t, .3), np.sin(2 * np.pi * t)
    look = keyed(t, (0, 0), (.09, 0), (.17, 40), (.31, 36), (.40, 0), (.50, 0), (.58, -42), (.73, -37), (.82, 0), (1, 0))
    eyes = keyed(t, (0, 0), (.075, 0), (.10, 24), (.17, 5), (.22, 12), (.28, 6), (.315, -16), (.41, 0), (.485, 0), (.51, -25), (.58, -5), (.65, -12), (.70, -5), (.735, 16), (.83, 0), (1, 0))
    nod = keyed(t, (0, 0), (.17, 3), (.31, -2), (.45, 0), (.60, 4), (.72, 0), (1, 0))
    blink = max(float(bell_(t - a, .0085)) for a in (.05, .085, .325, .47, .50, .745, .93))
    d = mix(CALM, {}, 0)
    d["hips"], d["hip"] = (3 + .03 * look, .9 * sway, 1), (.007 * sway, 0, -.012 - .001 * breath)
    d["spine"], d["chest"] = (2 + .06 * look, -.6 * sway, 4 + .3 * breath), (.14 * look, -.5 * sway, 5.5 - 1.3 * breath)
    d["neck"], d["head"] = (-1 + .52 * look, -.04 * look, 9 + .3 * nod), (-2 + 1.0 * look, .8 * sway - .07 * look, 3 + .7 * breath + nod)
    for s, late in (("L", 0), ("R", .06)):
        b = wave(2 * t, .36 + late)
        d[s] = dict(ARM, swing=1 + .8 * b, out=14 + .5 * b, bend=15 + 1.2 * b, curl=26 + 3 * b, lift=.5 + 1.2 * b)
    d["jaw"], d["eyes"], d["blink"], d["ribs"], d["brows"] = -1.4 + .3 * breath, (eyes, 0), blink, .8 + 1.0 * breath, (.05 * abs(eyes), 0)
    return attitude(d)

def bell_(d, w): return np.exp(-(d / w) ** 2)

# ---------------------------------------------------------------- the five emotes

def point(t):
    """An arm shoots out at the rival, and stabs twice."""
    k = keyed(t, (0, 0), (.04, -.12), (.17, 1.06), (.22, 1), (.82, 1), (1, 0))
    stab = sum(bell_(t - a, .035) for a in (.40, .56))
    there = dict(hip=(0, -.05, -.030), hips=(16, 0, 3), spine=(20, 0, 7), chest=(26, 0, 9 + 5 * stab), neck=(12, 0, 8), head=(2, 0, 1 + 4 * stab), jaw=1.5 + 8 * stab, brows=(-3, 13), ribs=1.5,
                 R=dict(swing=88 + 3 * stab, out=2, bend=10 - 14 * stab, twist=0, wrist=0, curl=100, point=-34, lift=4, roll=-65), L=dict(swing=-14, out=20, bend=34, twist=0, curl=80, lift=1))
    return attitude(mix(CALM, there, k))

def laugh(t):
    """Throws the head back, holds the belly, and shakes."""
    k = keyed(t, (0, 0), (.13, 1), (.84, 1), (1, 0))
    ha = np.sin(2 * np.pi * 13 * t) * keyed(t, (0, 0), (.13, 1), (.80, .7), (1, 0))
    bow = keyed(t, (0, 0), (.45, 0), (.60, 1), (.80, .7), (1, 0))                              # then bends over with it
    there = dict(hip=(0, .03 - .05 * bow, -.035 + .008 * ha - .03 * bow), hips=(3, 0, -2 + 9 * bow), spine=(2, 0, -5 + 20 * bow + 1.5 * ha), chest=(0, 2 * ha * .3, -11 + 38 * bow + 2.5 * ha),
                 neck=(0, 0, -10 + 44 * bow + 2 * ha), head=(0, 3, -22 + 58 * bow + 3 * ha), jaw=15 + 4 * ha, blink=.62, brows=(9, -5), ribs=2.5 + 2.5 * ha,
                 L=dict(swing=20 + 8 * bow, out=12, bend=88, twist=52, curl=22, lift=3 + 2.5 * ha), R=dict(swing=16 + 8 * bow, out=14, bend=96, twist=56, curl=22, lift=3 + 2.5 * ha))
    return attitude(mix(CALM, there, k))

def come(t):
    """Both hands wave the rival closer."""
    k = keyed(t, (0, 0), (.16, 1), (.84, 1), (1, 0))
    beck = .5 - .5 * np.cos(2 * np.pi * np.clip((t - .16) / .68, 0, 1) * 3)
    there = dict(hip=(.012, .015, -.025), hips=(3, 2, -1), spine=(2, -1, 0), chest=(0, -2, -3 - 3 * beck), neck=(0, 4, 3 - 4 * beck), head=(-4, 9, -5 - 6 * beck), jaw=-1 + 4 * beck, blink=.12, brows=(7, 3), ribs=1.5,
                 L=dict(swing=46 + 6 * beck, out=22, bend=42 + 34 * beck, twist=-8, wrist=0, curl=6 + 78 * beck, lift=3, roll=88), R=dict(swing=46 + 6 * beck, out=22, bend=42 + 34 * beck, twist=-8, curl=6 + 78 * beck, lift=3, roll=88))
    return attitude(mix(CALM, there, k))

def angry(t):
    """Stamps twice and shakes a fist, shouting."""
    k = keyed(t, (0, 0), (.12, 1), (.86, 1), (1, 0))
    foot = lambda at: keyed(t, (0, 0), (at - .13, 0), (at - .04, .17), (at, 0), (1, 0))
    land = bell_(t - .36, .03) + bell_(t - .62, .03)
    shake = np.sin(2 * np.pi * 15 * t)
    there = dict(hip=(-.02 * (t < .45), 0, -.035 - .022 * land), hips=(0, 0, 6), spine=(0, 0, 9 + 5 * land), chest=(4 * shake * .3, 0, 15 + 8 * land), neck=(0, 0, 14), head=(3 * shake, 0, 2 + 6 * land), jaw=11 + 8 * abs(np.sin(2 * np.pi * 2.6 * t)),
                 blink=0, brows=(-6, 15), ribs=3 + 1.5 * shake, step=(foot(.36), foot(.62)),
                 L=dict(swing=-8, out=30, bend=58, twist=-10, curl=104, lift=9), R=dict(swing=86 + 8 * shake, out=24, bend=66 + 14 * shake, twist=6, curl=104, lift=9, roll=-10))
    return attitude(mix(CALM, there, k))

ASLEEP = dict(hip=(.01, .03, -.075), hips=(0, 2, 5), spine=(0, 3, 13), chest=(0, 4, 26), neck=(0, 6, 46), head=(6, 10, 62), jaw=5, blink=1.0, brows=(3, -4), ribs=1.0, wide=(2.5, 2.0),
              L=dict(swing=9, out=9, bend=4, twist=2, curl=16, lift=-7), R=dict(swing=11, out=9, bend=4, twist=2, curl=14, lift=-7))

def doze(t):
    """Fights it for a moment, and falls asleep on two feet."""
    k = keyed(t, (0, 0), (.30, .42), (.42, .20), (1, 1))
    d = mix(CALM, ASLEEP, k)
    d["blink"] = keyed(t, (0, 0), (.25, .8), (.40, .2), (.62, .9), (.75, 1), (1, 1))
    return attitude(d)

def doze_on(t):
    """Breathes deeply. Once it starts up, and sinks again."""
    breath, up = wave(t, .2), keyed(t, (0, 0), (.52, 0), (.56, 1), (.62, .85), (.86, 0), (1, 0))
    d = mix(mix(CALM, ASLEEP, 1), dict(hip=(0, 0, -.03), chest=(0, 0, 10), neck=(0, 0, 16), head=(0, 0, 14), blink=.45, jaw=-1, brows=(8, 0), spine=(0, 0, 6)), .62 * up)
    d["ribs"], d["chest"] = 1.2 + 1.6 * breath, tuple(np.array(d["chest"]) + [0, .8 * np.sin(2 * np.pi * t), -1.6 * breath])
    d["hip"] = tuple(np.array(d["hip"]) + [.012 * np.sin(2 * np.pi * t), 0, 0])
    return attitude(d)

# ---------------------------------------------------------------- what the rules ask for

def hands(p, d, L=None, R=None, k=1.0):
    """Brings the hands of a pose to places: (to the left, forward, up) in metres. `k` says how much. Searches for the angles."""
    for s, to in (("L", L), ("R", R)):
        if to is None or k <= 0: continue
        side = 1 if s == "L" else -1
        goal, v = np.array([to[0], -to[1], to[2]]), np.array([d[s]["swing"], d[s]["out"], d[s]["bend"]], float)
        more = {n: a for n, a in d[s].items() if n not in ("swing", "out", "bend")}
        def off(v):
            p.arm(s, v[0], v[1], v[2], **more)
            wrist = p.at[f"hand_{s}"] + p.r[f"hand_{s}"] @ (P[f"fingers_{s}"] - P[f"hand_{s}"]) * .8
            return wrist - goal
        start = v.copy()
        for _ in range(14):
            e = off(v)
            J = np.stack([(off(v + np.eye(3)[i] * 1.5) - e) / 1.5 for i in range(3)], 1)
            v = v - np.linalg.solve(J.T @ J + 2e-6 * np.eye(3), J.T @ e)
            v = np.clip(v, (-70, -35, 0), (175, 110, 135))
        v = start + (v - start) * k
        p.arm(s, v[0], v[1], v[2], **more)
    return p

def moved(p, ahead, up):
    """The whole body somewhere else. Only the hips carry that."""
    p.at["hips"] = p.at["hips"] + FWD * ahead + Z * up
    return p

LID = np.radians(110)                              # as far as the lid goes, and how the rules move it: `lifted` in hatch.rs
def lid(t): return LID * float(ease((t - .14) / .82))

def open_(t):
    """Three seconds. Grips the edge of the lid, tears at it, lifts it past the shoulder, and pushes it over."""
    down = keyed(t, (0, 0), (.12, 1), (.20, .95), (.40, .56), (.54, .34), (.66, .36), (.84, .10), (1, .22))
    tug = bell_(t - .165, .022) + .8 * bell_(t - .235, .03)
    push = keyed(t, (0, 0), (.44, 0), (.60, 1), (.80, .12), (1, 0))
    peek = keyed(t, (0, 0), (.80, 0), (1, 1))
    low = dict(hip=(0, .10, -.45), hips=(0, 0, 42), spine=(0, 0, 62), chest=(0, 0, 76), neck=(0, 0, 52), head=(0, 0, 34), jaw=-2.4, brows=(-4, 10), wide=(7, 7), step=(0, 0),
               L=dict(swing=70, out=6, bend=16, twist=6, curl=78, lift=2), R=dict(swing=70, out=6, bend=16, twist=6, curl=78, lift=2))
    d = mix(CALM, low, down)
    d["hip"] = tuple(np.array(d["hip"]) + [0, -.08 * push + .04 * tug, .04 * tug])
    d["hips"], d["spine"], d["chest"] = (0, 0, d["hips"][2] + 6 * push - 8 * tug), (0, 0, d["spine"][2] + 12 * push - 11 * tug), (0, 0, d["chest"][2] + 18 * push - 12 * tug)
    d["jaw"], d["blink"] = -2.4 + 8 * push + 3 * tug, .75 * min(1, tug + .4 * push)
    d["neck"], d["head"] = (0, 0, d["neck"][2] + 14 * peek), (0, 0, d["head"][2] - 6 * push + 34 * peek)
    d["brows"] = (-4 + 8 * peek, 10 - 9 * peek)
    p = attitude(d)
    a = lid(t)
    ahead, up = .76 + .395 - .79 * np.cos(a), .05 + .79 * np.sin(a)
    hold = keyed(t, (0, 0), (.115, 1), (.545, 1), (.70, 0), (1, 0))
    if hold > 0: hands(p, d, (.17, ahead, up), (-.17, ahead, up), hold)
    return p

DROP = 2.0 / 2.5                                   # the rules end the jump here. What comes after is only the fall
def jump_in(t):
    """Two seconds: crouches, hops over the edge, hangs on straight arms for a moment, and lets go. Half a second of falling follows."""
    u = t / DROP
    crouch = keyed(u, (0, .25), (.16, 1), (.30, .1), (1, 0))
    air = keyed(u, (0, 0), (.22, 0), (.34, 1), (.50, .55), (.62, 0), (2, 0))
    rest = keyed(u, (0, 0), (.44, 0), (.58, 1), (.84, 1), (.95, 0), (2, 0))
    fall = keyed(u, (0, 0), (.84, 0), (.98, 1), (2, 1))
    ahead = .76 * keyed(u, (0, 0), (.20, .04), (.50, 1), (2, 1))
    up = .05 * np.sin(np.pi * np.clip((u - .22) / .30, 0, 1)) - .70 * keyed(u, (0, 0), (.40, 0), (.60, 1), (2, 1))
    if u > .84: up -= 4.9 * ((u - .84) * 2.0) ** 2 * 1.0
    low = dict(hip=(0, .10, -.30), hips=(0, 0, 34), spine=(0, 0, 47), chest=(0, 0, 57), neck=(0, 0, 44), head=(0, 0, 40), brows=(2, 6), jaw=-2,
               L=dict(swing=-48, out=16, bend=18, curl=60, lift=2), R=dict(swing=-48, out=16, bend=18, curl=60, lift=2))
    fly = dict(hip=(0, 0, 0), hips=(0, 0, 12), spine=(0, 0, 24), chest=(0, 0, 33), neck=(0, 0, 30), head=(0, 0, 36), jaw=6, brows=(9, 0), step=(.0, .0),
               L=dict(swing=72, out=32, bend=40, curl=30, lift=6), R=dict(swing=64, out=36, bend=46, curl=30, lift=6))
    hang = dict(hip=(0, 0, 0), hips=(0, 0, 5), spine=(0, 0, 10), chest=(0, 0, 15), neck=(0, 0, 22), head=(0, 0, 38), jaw=-2, brows=(3, 5),
                L=dict(swing=6, out=30, bend=8, curl=8, lift=11), R=dict(swing=6, out=30, bend=8, curl=8, lift=11))
    drop = dict(hips=(0, 0, 0), spine=(0, 0, -2), chest=(0, 0, -7), neck=(0, 0, -14), head=(0, 0, -26), jaw=15, brows=(12, -4), blink=0,
                L=dict(swing=165, out=16, bend=12, curl=14, lift=12), R=dict(swing=158, out=18, bend=16, curl=14, lift=12))
    d = mix(CALM, low, crouch)
    d = mix(mix(mix(d, fly, air), hang, rest), drop, fall)
    p = Pose()
    p.back(turned(d["hips"]), list(d["hip"]), turned(d["spine"]), turned(d["chest"]), turned(d["neck"]), turned(d["head"]))
    ground = 1 - keyed(u, (0, 0), (.20, 0), (.27, 1), (2, 1))
    kick = np.sin(2 * np.pi * 2.6 * u) * rest
    for s, k in (("L", 1), ("R", -1)):
        a, f = standing(s, 2, 3 * k, 9)
        tuck = np.array([a[0] * .9, -.16 - .05 * k + .10 * kick * k, a[2] + .30 + .05 * k])                             # knees up over the edge
        down = np.array([a[0] * .75, .02 + .09 * kick * k + .05 * fall * k, a[2] + .05 + .06 * k * fall])                 # legs hang into the hole
        free = tuck + (down - tuck) * keyed(u, (0, 0), (.36, 0), (.56, 1), (2, 1))
        p.leg(s, a * ground + free * (1 - ground), f @ lean((26 * air + 34 * rest + 40 * fall) * (1 - ground)), 6)
        p.arm(s, **d[s])
    p.face(d["jaw"], d["eyes"], d["blink"], d["brows"], d["ribs"])
    if rest > 0:                                    # the hands rest on the frame, which is half a metre wide and three centimetres high
        hands(p, d, (.40, .02, .06 - up), (-.40, .02, .06 - up), rest)
    return moved(p, ahead, up)

def grab(t):
    """Lunges with both hands, which close after a quarter. Nobody there: stumbles, and looks at the empty hands."""
    k = keyed(t, (0, 0), (.05, -.12), (.20, 1), (.30, 1), (.52, .45), (1, 0))
    shut = keyed(t, (0, 0), (.16, 0), (.25, 1), (.60, .6), (1, 0))
    look = keyed(t, (0, 0), (.34, 0), (.52, 1), (.80, .8), (1, 0))
    there = dict(hip=(0, -.20, -.12), hips=(0, 0, 21), spine=(0, 0, 33), chest=(0, 0, 41), neck=(0, 0, 28), head=(0, 0, 14), jaw=5, brows=(-5, 13), ribs=2, wide=(3, 3),
                 L=dict(swing=122, out=7, bend=8, twist=10, curl=8, lift=6), R=dict(swing=122, out=7, bend=8, twist=10, curl=8, lift=6))
    d = mix(CALM, there, k)
    for s in "LR": d[s] = dict(d[s], curl=d[s]["curl"] + 74 * shut)
    d["neck"], d["head"] = tuple(np.array(d["neck"]) + [0, 0, 16 * look]), tuple(np.array(d["head"]) + [0, 0, 36 * look])
    d["brows"] = (d["brows"][0] + 9 * look, d["brows"][1] - 8 * look)
    p = attitude(d)
    return p

def hold(t):
    """Has caught the other one at the shoulders, 0.6 metres away, and drags them back from the hatch."""
    yank = keyed(t, (0, 0), (.22, 1), (.34, .55), (.55, 1.05), (.74, .7), (1, 0))
    grip = keyed(t, (0, 1), (.74, 1), (.90, 0), (1, 0))
    there = dict(hip=(0, -.12, -.08), hips=(0, 0, 13), spine=(0, 0, 21), chest=(0, 0, 27), neck=(0, 0, 21), head=(0, 0, 12), jaw=4, brows=(-6, 15), ribs=2, wide=(5, 5),
                 L=dict(swing=78, out=4, bend=20, twist=12, curl=88, lift=6), R=dict(swing=78, out=4, bend=20, twist=12, curl=88, lift=6))
    d = mix(CALM, there, max(grip, keyed(t, (0, 0), (.8, .8), (1, 0))))
    d["hip"] = tuple(np.array(d["hip"]) + [0, .16 * yank, -.03 * yank])
    d["hips"], d["spine"], d["chest"] = (7 * np.sin(2 * np.pi * 2 * t) * grip, 0, d["hips"][2] - 18 * yank), (0, 0, d["spine"][2] - 26 * yank), (0, 0, d["chest"][2] - 31 * yank)
    d["neck"], d["jaw"] = (0, 0, d["neck"][2] - 12 * yank), d["jaw"] + 6 * yank
    p = attitude(d)
    if grip > 0: hands(p, d, (.17, .52 - .06 * yank, 1.37 - .04 * yank), (-.17, .52 - .06 * yank, 1.37 - .04 * yank), grip)
    return p

def grabbed(t):
    """Is torn away by the shoulders, throws up the arms, and shakes it off."""
    jerk = keyed(t, (0, 0), (.10, 1), (.30, .5), (.52, .9), (.72, .4), (1, 0))
    shake = np.sin(2 * np.pi * 5 * t) * keyed(t, (0, 0), (.15, 1), (.75, .8), (1, 0))
    there = dict(hip=(0, .04, -.12), hips=(0, 0, 16), spine=(0, 0, 20), chest=(0, 0, 17), neck=(0, 0, -6), head=(0, 0, -27), jaw=17, brows=(12, -5), ribs=3, wide=(5, 6),
                 L=dict(swing=52, out=62, bend=72, twist=0, curl=16, lift=12), R=dict(swing=62, out=54, bend=64, twist=0, curl=16, lift=12))
    d = mix(CALM, there, jerk)
    d["hips"], d["chest"], d["head"] = (6 * shake, 3 * shake, d["hips"][2]), (9 * shake, 0, d["chest"][2]), (-8 * shake, 0, d["head"][2])
    d["blink"] = .8 * bell_(t - .06, .05)
    return attitude(d)

def stun(t):
    """Sees stars: the head goes round, the knees are soft, the arms hang and swing after it. A loop."""
    a = 2 * np.pi * t
    c, s_ = np.cos(a), np.sin(a)
    d = mix(CALM, dict(hip=(.030 * c, .02 * s_, -.075 + .012 * np.cos(2 * a)), hips=(4 * s_, 3 * c, 7 + 2 * s_), spine=(3 * s_, 5 * c, 15 + 4 * s_), chest=(5 * s_, 8 * c, 23 + 6 * s_), neck=(8 * s_, 16 * c, 36 + 11 * s_), head=(12 * s_, 24 * c, 38 + 17 * s_),
                       jaw=7, blink=.55 + .1 * c, brows=(8, -6), eyes=(16 * c, 9 * s_), ribs=1.5, wide=(5, 4),
                       L=dict(swing=16 + 7 * s_, out=22 + 6 * c, bend=26, curl=24, lift=-3), R=dict(swing=16 + 7 * s_, out=22 - 6 * c, bend=26, curl=24, lift=-3)), 1)
    return attitude(d)

def stomp(t):
    """0.8 seconds: pulls the right knee up, meets the lid with the boot at 0.30, and is down with it at 0.58."""
    s = t * .8
    up = keyed(s, (0, 0), (.24, 1), (.80, 1))
    down = float(np.clip((s - .30) / .28, 0, 1)) ** 2                      # falls like the lid does
    back = keyed(s, (0, 0), (.62, 0), (.80, 1))
    high = dict(hip=(.055, .03, -.02), hips=(-6, 3, -4), spine=(-3, 3, -5), chest=(4, 2, -3), neck=(3, 0, 12), head=(0, 0, 20), jaw=3, brows=(-7, 16), ribs=2, wide=(2, 2),
                L=dict(swing=40, out=44, bend=46, twist=0, curl=62, lift=5), R=dict(swing=-34, out=46, bend=40, twist=0, curl=62, lift=5))
    low = dict(hip=(.02, -.15, -.13), hips=(5, 0, 13), spine=(3, 0, 24), chest=(6, 0, 31), neck=(2, 0, 30), head=(0, 0, 27), jaw=12, brows=(-6, 15), ribs=1, wide=(2, 2),
               L=dict(swing=-26, out=40, bend=34, twist=0, curl=70, lift=4), R=dict(swing=30, out=38, bend=52, twist=0, curl=70, lift=4))
    d = mix(mix(mix(CALM, high, up), low, down), CALM, back)
    p = Pose()
    p.back(turned(d["hips"]), list(d["hip"]), turned(d["spine"]), turned(d["chest"]), turned(d["neck"]), turned(d["head"]))
    for side, ahead, open_, wide in (("L", 3, 12, d["wide"][0]), ("R", -3, 9, d["wide"][1])):
        a, f = standing(side, wide, ahead, open_)
        if side == "R":
            lifted, there = a + Z * .50 + FWD * .30, a + Z * .035 + FWD * .44
            at = a + (lifted - a) * up
            at = at + (there - at) * down
            stride = Z * .12 * np.sin(np.pi * back)
            at = at + (a - at) * back + stride
            f = f @ lean((-20 * up * (1 - down) - 4 * down) * (1 - back))
            a = at
        p.leg(side, a, f)
        p.arm(side, **d[side])
    p.face(d["jaw"], d["eyes"], d["blink"], d["brows"], d["ribs"])
    return p

def throw(t):
    """The right arm goes back and shoots forward. The ball leaves at 0.15 of 0.4 seconds. Only the upper body counts."""
    back = keyed(t, (0, 0), (.20, 1), (.34, 0), (1, 0))
    out = keyed(t, (0, 0), (.20, 0), (.40, 1), (.62, .8), (1, 0))
    d = mix(mix(CALM, dict(spine=(-10, 0, -2), chest=(-26, 0, -6), neck=(-6, 0, 2), head=(0, 0, 1), brows=(-3, 10), jaw=0,
                           R=dict(swing=58, out=62, bend=104, twist=-40, curl=52, lift=8), L=dict(swing=58, out=18, bend=36, curl=30, lift=2)), back),
            dict(spine=(10, 0, 15), chest=(24, 0, 26), neck=(4, 0, 16), head=(0, 0, 6), brows=(-4, 13), jaw=7,
                 R=dict(swing=96, out=2, bend=8, twist=0, curl=10, lift=6), L=dict(swing=-18, out=22, bend=42, curl=60, lift=1)), out)
    return attitude(d)

def lay(t):
    """Bends down and puts something on the floor. Only the upper body counts."""
    k = keyed(t, (0, 0), (.42, 1), (.60, 1), (1, 0))
    d = mix(CALM, dict(spine=(5, 0, 38), chest=(12, 0, 62), neck=(6, 0, 54), head=(2, 0, 50), brows=(0, 6),
                       R=dict(swing=66, out=8, bend=6, curl=40 - 34 * float(t > .45), lift=3), L=dict(swing=-12, out=26, bend=40, curl=40, lift=2)), k)
    return attitude(d)

def locker(t):
    """One second: takes the handle with the left hand, pulls the door open and looks inside."""
    k = keyed(t, (0, 0), (.22, 1), (.84, 1), (1, .55))
    pull = keyed(t, (0, 0), (.26, 0), (.80, 1), (1, 1))
    peek = keyed(t, (0, 0), (.45, 0), (.80, 1), (1, .8))
    grip = keyed(t, (0, 0), (.22, 1), (.80, 1), (.94, 0), (1, 0))
    d = mix(CALM, dict(hip=(.02 - .05 * pull, .04 * pull - .05, -.045), hips=(-6 + 14 * pull, 0, 6), spine=(2 + 5 * pull, 0, 8 + 4 * peek), chest=(4 + 9 * pull, 0, 11 + 11 * peek), neck=(2, 0, 14 + 12 * peek), head=(2 - 8 * pull, 6 * peek, 10 + 9 * peek), brows=(3 + 6 * peek, 4), jaw=-1 + 4 * peek, wide=(4, 3),
                       L=dict(swing=62, out=10, bend=44, twist=8, curl=80, lift=4), R=dict(swing=12, out=20, bend=42, curl=40, lift=1)), k)
    p = attitude(d)
    if grip > 0: hands(p, d, (.12 + .44 * pull, .50 - .30 * pull ** 1.6, 1.06), None, grip)
    return p

def more(t):
    """Smart Masochist: two blows on the own chest, chin up, and both hands say: again!"""
    k = keyed(t, (0, 0), (.10, 1), (.88, 1), (1, 0))
    beat = bell_(t - .16, .030) + bell_(t - .29, .030)
    open__ = keyed(t, (0, 0), (.36, 0), (.48, 1), (.90, 1), (1, 1))
    beck = (.5 - .5 * np.cos(2 * np.pi * 4 * np.clip((t - .48) / .42, 0, 1))) * open__
    fists = dict(hip=(0, .0, -.03), hips=(0, 0, -3), spine=(0, 0, -5), chest=(0, 0, -9 + 7 * beat), neck=(0, 0, -6), head=(0, 0, -16 + 6 * beat), jaw=9, brows=(-2, 10), ribs=4 - 2 * beat, wide=(5, 5),
                 R=dict(swing=34 - 8 * beat, out=30 - 8 * beat, bend=112 + 14 * beat, twist=58, curl=100, lift=5), L=dict(swing=20, out=34, bend=50, twist=0, curl=90, lift=5))
    again = dict(hip=(0, -.02, -.05), chest=(0, 0, -7 - 5 * beck), head=(4 * np.sin(2 * np.pi * 2 * t), 6, -15 - 5 * beck), jaw=13, brows=(8, 8), ribs=4,
                 L=dict(swing=48 + 6 * beck, out=36, bend=44 + 38 * beck, twist=-8, curl=8 + 84 * beck, lift=6, roll=88), R=dict(swing=48 + 6 * beck, out=36, bend=44 + 38 * beck, twist=-8, curl=8 + 84 * beck, lift=6, roll=88))
    d = mix(mix(CALM, dict(mix(CALM, fists, 1)), k), mix(mix(CALM, fists, 1), again, 1), k * open__)
    return attitude(d)

HEEL, TIP = .070, -.183                            # from the ankle, along the foot: the edge of the heel, and the tip of the shoe

def step_(phase, speed, pair, stance, first, strike, off, high, tuck):
    """Where one foot is. On the ground it goes back exactly as fast as the body goes forward."""
    down = np.array([0, 0, P["foot_L"][2]])
    def rolled(pitch, ground):                     # turned over the heel or over the tip
        r = lean(-pitch)
        y = HEEL if pitch > 0 else TIP
        pivot = np.array([0, y, 0])
        return np.array([0, ground, 0]) + pivot + r @ (down - pivot), pitch
    def on(u):                                     # 0 touches the ground, 1 leaves it
        pitch = strike * (1 - ease(u / .20)) - off * ease((u - .48) / .52) ** 1.25
        return rolled(pitch, first + speed * u * stance * pair)
    if phase < stance: return on(phase / stance)
    u = (phase - stance) / (1 - stance)
    (a, pa), (b, pb) = on(1.0), on(0.0)
    e = 1e-3
    va, vb = (a - on(1 - e)[0]) / (e * stance) * (1 - stance), (on(e)[0] - b) / (e * stance) * (1 - stance)
    h = lambda x: (2 * x ** 3 - 3 * x ** 2 + 1, x ** 3 - 2 * x ** 2 + x, -2 * x ** 3 + 3 * x ** 2, x ** 3 - x ** 2)
    k = h(u)
    at = k[0] * a + k[1] * va * .8 + k[2] * b + k[3] * vb * .6
    at = at + Z * high * np.sin(np.pi * u ** .85) ** 1.5
    return at, pa + (pb - pa) * ease(u * 1.15) + tuck * np.sin(np.pi * u) ** 2 * (1 - u)

def go(t, speed, pair, stance, first, strike, off, high, tuck, drop, bob, sway, leaned, twist, arms, elbow, out, wide, curl, pant=0.0):
    p = Pose()
    feet = {}
    for s, shift in (("L", 0.0), ("R", .5)): feet[s] = step_((t + shift) % 1, speed, pair, stance, first, strike, off, high, tuck)
    mid = stance / 2                                                      # the left foot carries the body
    side = wave(t, mid)
    gasp = wave(t, .18)                                                   # one gasp in each pair of steps
    wide = wide - .0016 * WIDE[0]
    w = -twist * wave(t, .02)                                             # the left hip goes forward with the left foot
    up = -drop + bob * wave(2 * t, 2 * mid) * 1.0
    hips = yaw(w) @ tilt(-2.4 * side) @ lean(leaned * .5)
    p.back(hips, [.01 * sway * side, 0, up], yaw(w * .2) @ tilt(1.0 * side) @ lean(leaned * .9 - .8 * pant * gasp), yaw(-w * 1.1) @ tilt(1.2 * side) @ lean(leaned * 1.15 - 2.6 * pant * gasp),
           yaw(-w * .5) @ lean(leaned * 1.1 + 2), yaw(-w * .12) @ tilt(.4 * side) @ lean(leaned * .35 + 1.2 * wave(2 * t, 2 * mid + .1) - pant * (3 + 3.0 * gasp)))
    for s, (at, pitch) in feet.items():
        k = 1 if s == "L" else -1
        p.leg(s, at + X * k * (P["foot_L"][0] - wide), yaw(5 * k) @ lean(-pitch), 5)
    for s, k in (("L", 1), ("R", -1)):
        a = -k * wave(t, .06)                                             # against the leg of the same side
        p.arm(s, arms[0] + arms[1] * a, out, elbow[0] + elbow[1] * max(-.4, a) + 0 * k, twist=-8, curl=curl, lift=1.0 + .8 * a + 4.5 * pant * (.5 + .5 * gasp), across=0)
    p.face(-1.2 + pant * (12 + 6.5 * gasp), blink=.10 * pant, brows=(5 * pant, 2 * pant), ribs=.8 + pant * (3.2 + 3.2 * gasp))
    return p

def speeds():
    c = tomllib.loads((pathlib.Path(__file__).parent.parent / "config.toml").read_text())
    def find(d, name):
        for k, v in d.items():
            if k == name: return v
            if isinstance(v, dict) and (r := find(v, name)) is not None: return r
    return find(c, "walk"), find(c, "run")

WALK, RUN = speeds()

def walk(t): return go(t, WALK, 23 / FPS, .56, -.40, 20, 46, .045, -12, .047, .013, 1.8, 4.5, 6, (3, 22), (22, 12), 13, .035, 30)
def run(t): return go(t, RUN, 20 / FPS, .42, -.30, 4, 46, .165, -26, .070, -.030, 1.2, 9, 7, (4, 28), (84, 14), 15, .045, 62, 1.0)

MOVES = {"idle": (idle, 240), "walk": (walk, 23), "run": (run, 20), "emote_point": (point, 75), "emote_laugh": (laugh, 90), "emote_come": (come, 84), "emote_angry": (angry, 90),
         "emote_doze": (doze, 45), "emote_doze_on": (doze_on, 120), "emote_more": (more, 60), "open": (open_, 90), "jump_in": (jump_in, 75), "grab": (grab, 24), "hold": (hold, 30), "grabbed": (grabbed, 30),
         "stun": (stun, 30), "throw": (throw, 12), "lay": (lay, 15), "locker": (locker, 30), "stomp": (stomp, 24)}
ONCE = ("emote_point", "emote_laugh", "emote_come", "emote_angry", "emote_doze", "emote_more", "open", "jump_in", "grab", "hold", "grabbed", "throw", "lay", "locker", "stomp")        # these don't end where they began

def keys(r, name, make, frames):
    """Writes one movement as an action on its own track."""
    from mathutils import Matrix, Vector
    act = bpy.data.actions.new(name)
    r.animation_data_create()
    r.animation_data.action = act
    rest = {b.name: b.matrix_local.to_3x3() for b in r.data.bones}
    worst, before = 0, {}
    for i in range(frames + 1):
        p = make(i / frames if name.removesuffix("_wide") in ONCE else (i / frames) % 1.0)
        worst = max(worst, p.miss)
        for b in r.pose.bones:
            n = b.name
            up = UP[n]
            mine = Matrix(p.r[n].tolist()) @ rest[n]
            local = rest[n] if up is None else rest[up].inverted() @ rest[n]
            above = Matrix.Identity(3) if up is None else Matrix(p.r[up].tolist()) @ rest[up]
            q = (local.inverted() @ above.inverted() @ mine).to_quaternion()
            if n in before and before[n].dot(q) < 0: q.negate()
            before[n] = q
            b.rotation_mode = "QUATERNION"
            b.rotation_quaternion = q
            b.keyframe_insert("rotation_quaternion", frame=i)
            if n == "hips":
                b.location = rest[n].inverted() @ Vector((p.at[n] - P[n]).tolist())
                b.keyframe_insert("location", frame=i)
    r.animation_data.action = None
    track = r.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 0, act)
    print(name, frames / FPS, "s, legs too short by", round(worst * 100, 2), "cm")

def build(file):
    import build as b
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    r = rig.skeleton()
    for wide in (0, 12):                                 # everything twice: for heavy people with the arms farther out
        WIDE[0] = wide
        for name, (make, frames) in MOVES.items(): keys(r, name + ("_wide" if wide else ""), make, frames)
    WIDE[0] = 0
    b.export(file, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True)
