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
def tilt(deg): return turn(FWD, deg)               # sinks towards the left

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

    def arm(self, s, swing, out, bend, twist=0, wrist=0, curl=18, point=None, lift=0, across=0):
        """`swing` forward and `out` to the side, both from hanging down. `bend` the elbow, `curl` the fingers."""
        k = 1 if s == "L" else -1
        c = self.r["chest"]
        self.set(f"shoulder_{s}", c @ turn(FWD, -lift * k))
        u, l, h = f"upper_arm_{s}", f"forearm_{s}", f"hand_{s}"
        side = np.array([1.0, 0, 0])
        base = c @ yaw(across * k)
        down = turn(FWD, -out * k) @ lean(-swing) @ -Z
        hinge = turn(down, twist * k) @ turn(FWD, -out * k) @ side
        self.set(u, base @ aim(down, hinge, P[l] - P[u], side))
        low = turn(hinge, -bend - 8) @ down
        self.set(l, base @ aim(low, hinge, P[h] - P[l], side))
        self.on(h, lean(wrist))
        way = P[f"fingers_{s}"] - P[h]
        way = way / np.linalg.norm(way)
        palm = np.cross(way, FWD) * k
        bend_ = np.cross(way, palm)
        self.on(f"fingers_{s}", turn(bend_, curl)); self.on(f"pointer_{s}", turn(bend_, curl * .8 if point is None else point))

def standing(s, wide=1.0, ahead=0.0, open_=8):
    k = 1 if s == "L" else -1
    p = P[f"foot_{s}"].copy()
    p[0] += .01 * wide * k; p[1] -= ahead * .01
    return p, yaw(open_ * k)

def idle(t):
    p = Pose()
    breath, sway = wave(t, .3), np.sin(2 * np.pi * t)
    p.back(yaw(3) @ tilt(.9 * sway) @ lean(1), [.007 * sway, 0, -.012 - .001 * breath], yaw(2) @ tilt(-.6 * sway) @ lean(4 + .3 * breath), tilt(-.5 * sway) @ lean(5.5 - 1.1 * breath),
           yaw(-1) @ lean(9), yaw(-2 + 1.6 * np.sin(2 * np.pi * t + 1)) @ lean(3 + .7 * breath) @ tilt(.8 * sway))
    p.leg("L", *standing("L", 1.5, 3, 12)); p.leg("R", *standing("R", 1.0, -3, 9))
    for s, d in (("L", 0), ("R", .12)):
        b = wave(t, .36 + d)
        p.arm(s, 1 + .8 * b, 14 + .5 * b, 15 + 1.2 * b, twist=-6, curl=26 + 2 * b, lift=.5 + 1.0 * b)
    return p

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

def go(t, speed, pair, stance, first, strike, off, high, tuck, drop, bob, sway, leaned, twist, arms, elbow, out, wide, curl):
    p = Pose()
    feet = {}
    for s, shift in (("L", 0.0), ("R", .5)): feet[s] = step_((t + shift) % 1, speed, pair, stance, first, strike, off, high, tuck)
    mid = stance / 2                                                      # the left foot carries the body
    side = wave(t, mid)
    w = -twist * wave(t, .02)                                             # the left hip goes forward with the left foot
    up = -drop + bob * wave(2 * t, 2 * mid) * 1.0
    hips = yaw(w) @ tilt(-2.4 * side) @ lean(leaned * .5)
    p.back(hips, [.01 * sway * side, 0, up], yaw(w * .2) @ tilt(1.0 * side) @ lean(leaned * .9), yaw(-w * 1.1) @ tilt(1.2 * side) @ lean(leaned * 1.15),
           yaw(-w * .5) @ lean(leaned * 1.1 + 2), yaw(-w * .12) @ tilt(.4 * side) @ lean(leaned * .35 + 1.2 * wave(2 * t, 2 * mid + .1)))
    for s, (at, pitch) in feet.items():
        k = 1 if s == "L" else -1
        p.leg(s, at + X * k * (P["foot_L"][0] - wide), yaw(5 * k) @ lean(-pitch), 5)
    for s, k in (("L", 1), ("R", -1)):
        a = -k * wave(t, .06)                                             # against the leg of the same side
        p.arm(s, arms[0] + arms[1] * a, out, elbow[0] + elbow[1] * max(-.4, a) + 0 * k, twist=-8, curl=curl, lift=1.0 + .8 * a, across=0)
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
def run(t): return go(t, RUN, 20 / FPS, .42, -.30, 4, 46, .165, -26, .070, -.030, 1.2, 9, 7, (4, 28), (84, 14), 15, .045, 62)

MOVES = {"idle": (idle, 90), "walk": (walk, 23), "run": (run, 20)}

def keys(r, name, make, frames):
    """Writes one movement as an action on its own track."""
    from mathutils import Matrix, Vector
    act = bpy.data.actions.new(name)
    r.animation_data_create()
    r.animation_data.action = act
    rest = {b.name: b.matrix_local.to_3x3() for b in r.data.bones}
    worst, before = 0, {}
    for i in range(frames + 1):
        p = make((i / frames) % 1.0)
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
    for name, (make, frames) in MOVES.items(): keys(r, name, make, frames)
    b.export(file, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_size=True)
