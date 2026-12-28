"""The shack: python blender/build.py cabin hatch locker. Boards from wood.py, things from iron.py, and the light that
bounces around in it. Metres here: x along the long walls, y towards the south wall (+Z in the game), z up."""
import math, pathlib, sys, time, tomllib
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy, bmesh, numpy as np
from mathutils import Vector
import bake, build, glb, iron, wood
from wood import Heap

NUMBERS = tomllib.loads((HERE.parent / "config.toml").read_text())
X, Y = (s / 2 for s in NUMBERS["cabin"]["size"])
HIGH = NUMBERS["cabin"]["height"]
HOLE = .42                                                              # the floor stops here, under the frame of the hatch
WINDOW = (-.55, .55, 1.12, 1.92)                                        # in the middle of both long walls
DOORWAY = (-3.05, -2.15, 0, 2.02)                                       # south wall, nailed shut
NICHE = (.45, 2.05)                                                     # half as wide and as high as the hole for a locker
POSTS = (-4.93, -1.7, 1.7, 4.93)
LAMPS = [(-2.9, .22, 2.03), (0, -.18, 2.09), (2.9, .18, 2.02)]
LIT = LAMPS[1:2]                                                          # only the one over the hatch still burns
CREAKS = [-3.15, -1.75, 1.75, 3.15]                                      # on the straight way from the hatch to the lockers
SPOTS = {"hatch_spot": (0, 0, 0), "locker_spot_1": (-X, 0, 0), "locker_spot_2": (X, 0, 0), "start_a": (-3.6, 0, 0), "start_b": (3.6, 0, 0), "stove": (3.55, 2.24, 0),
         "shotgun_1": (-2.6, -1.6, 0), "shotgun_2": (2.4, -1.6, 0), "shotgun_3": (-2.6, 1.7, 0), "shotgun_4": (2.2, 1.7, 0)}

# what nobody walks through: x from, x to, y from, y to, height
SOLID = [(-3.95, -2.28, -Y, -2.40, .88), (1.93, 2.57, -2.95, -2.31, .87), (2.62, 3.26, -2.93, -2.29, .87), (3.42, 3.76, -2.95, -2.6, .27),
         (3.25, 3.85, 2.18, 2.82, 2.6), (4.18, 4.80, 2.52, Y, .52), (-4.78, -4.12, 2.33, Y, 1.22), (-4.05, -3.45, 2.42, Y, .60), (-.72, .72, 2.62, Y, .45)]
SOLID += [(x - .08, x + .08, s * Y - (.15 if s > 0 else 0), s * Y + (.15 if s < 0 else 0), HIGH) for x in POSTS[1:3] for s in (-1, 1)]

# ---------------------------------------------------------------- boards

def floor(h):
    rng = h.rng
    y = -Y
    while y < Y - .02:
        w = min(rng.uniform(.150, .185), Y - y)
        if Y - y - w < .06: w = Y - y
        m = y + w / 2
        if -.09 < m - w / 2 <= .09 and not any(k == "way" for k in getattr(h, "done_", [])):       # the straight way between the lockers
            h.done_ = ["way"]
            m, w = m, w
            cuts = sorted([-X] + [c + s * .48 for c in CREAKS for s in (-1, 1)] + [X])
            h.way = m
        else:
            cuts, x = [-X], -X + rng.uniform(.7, 2.4)
            while x < X - .5: cuts.append(x); x += rng.uniform(1.6, 2.6)
            cuts.append(X)
        for a, b in zip(cuts, cuts[1:]):
            creak = len(cuts) == 10 and any(abs((a + b) / 2 - c) < .1 for c in CREAKS)
            tint = np.array([1.28, 1.16, 1.02]) if creak else 1.0
            for p, q in ([(a, -HOLE), (HOLE, b)] if abs(m) < HOLE + w / 2 and a < HOLE and b > -HOLE else [(a, b)]):
                if q - p > .04: h.board((p + .002, m, .0), (q - .002, m, .0), (0, 0, 1), w - rng.uniform(.003, .009), .028, "floor", tint, 3 if q - p > 1 else 1, .0035 if creak else .0016)
        y += w

def wall(h, place, half, holes, kind="wall"):
    """`place(u, z, out)` gives the point: u along the wall, `out` into the room."""
    rng, u = h.rng, -half
    into = np.subtract(place(0, 0, 1), place(0, 0, 0))
    while u < half - .02:
        w = min(rng.uniform(.17, .25), half - u)
        if half - u - w < .08: w = half - u
        for edge in (e for hole in holes for e in hole[:2]):                                          # a joint at every opening
            if u + .001 < edge < u + w + .05: w = edge - u; break
        m = u + w / 2
        parts = [(0, HIGH)]
        for a, b, lo, hi in holes:
            if a < m < b: parts = [r for p, q in parts for r in ((p, min(q, lo)), (max(p, hi), q)) if r[1] - r[0] > .03]
        lean = rng.normal() * .004
        for p, q in parts:
            short = rng.uniform(.02, .10) if rng.random() < .10 and q == HIGH and p == 0 else 0      # some don't reach the floor any more
            h.board(place(m - lean, p + short, rng.uniform(-.004, .002)), place(m + lean, q, rng.uniform(-.004, .002)), into, w - rng.choice([.003, .006, .010, .016], p=[.45, .3, .17, .08]), .024, kind, 1.0, 3, .003)
        u += w

def frame_(h, place, hole, wide=.095, floor_=False):
    a, b, lo, hi = hole
    into = np.subtract(place(0, 0, 1), place(0, 0, 0))
    k = dict(kind="beam", tint=1.5, parts=1, warp=.002, back=True)
    h.board(place(a - .10, hi + .035, .03), place(b + .10, hi + .035, .03), into, wide, .05, **k)
    if not floor_: h.board(place(a - .12, lo - .03, .055), place(b + .12, lo - .03, .055), into, wide * .8, .075, **k)
    for u in (a - .035, b + .035): h.board(place(u, 0 if floor_ else lo, .028), place(u, hi, .028), into, wide, .05, **k)

def nailed(h, place, hole, how):
    """Boards that somebody nailed across in a hurry."""
    a, b, lo, hi = hole
    into = np.subtract(place(0, 0, 1), place(0, 0, 0))
    for z0, z1, w, out in how:
        h.board(place(a - .17, lo + (hi - lo) * z0, out), place(b + .17, lo + (hi - lo) * z1, out), into, w, .022, "wall", 1.25, 2, .004, back=True)

def beams(h, posts):
    for x in POSTS[1:3] + (0,):
        for s, up in ((0, (0, 0, -1)),): post4(h, (x, -Y, HIGH - .10), (x, Y, HIGH - .10), .15, .17, 3)
    for y in (-Y + .05, Y - .05): post4(h, (-X, y, HIGH - .06), (X, y, HIGH - .06), .10, .12, 4)
    for x in POSTS:
        for s in (-1, 1):
            post4(posts, (x, s * (Y - .07), 0), (x, s * (Y - .07), HIGH - .15), .13, .13, 2)
            if abs(x) < 4: post4(posts, (x, s * (Y - .10), HIGH - .62), (x, s * (Y - .62), HIGH - .15), .08, .08, 1)       # brace

def post4(h, a, b, w, d, parts):
    """A beam with four good sides."""
    a, b = np.array(a, float), np.array(b, float)
    way = (b - a) / np.linalg.norm(b - a)
    e = np.cross(way, [0, 0, 1]) if abs(way[2]) < .9 else np.array([1.0, 0, 0])
    e /= np.linalg.norm(e)
    f = np.cross(way, e)
    state = h.rng.bit_generator.state
    for n, wide, far in ((e, d, w / 2), (-e, d, w / 2), (f, w, d / 2), (-f, w, d / 2)):
        h.board(a + n * far, b + n * far, n, wide, .012, "beam", 1.15, parts, .0, .006, ends=False)
    del state

def table(h, x0, x1, y0, y1, top, boards, kind="floor", thick=.035, tint=.9, legs=.07, rail=True):
    wide = (y1 - y0) / boards
    for i in range(boards): h.board((x0, y0 + wide * (i + .5), top), (x1, y0 + wide * (i + .5), top), (0, 0, 1), wide - .005, thick, kind, tint, 1, .002, .005, back=True)
    for x in (x0 + .07, x1 - .07):
        for y in (y0 + .06, y1 - .06): post4(h, (x, y, 0), (x, y, top - thick), legs, legs, 1)
    if rail:
        for y in (y0 + .06, y1 - .06): h.board((x0 + .05, y + (.03 if y > (y0 + y1) / 2 else -.03), top - thick - .05), (x1 - .05, y + (.03 if y > (y0 + y1) / 2 else -.03), top - thick - .05), (0, 1 if y > (y0 + y1) / 2 else -1, 0), .09, .02, "wall", .9, 1, .001)

def crate(h, x, y, z, w, d, t, turn=0.0):
    """Slats on four corner posts."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    at = lambda u, v, e: (x + u * c - v * s, y + u * s + v * c, z + e)
    to = lambda u, v: (u * c - v * s, u * s + v * c, 0)
    n = 4
    for i in range(n):
        e = t * (i + .5) / n
        for v in (-1, 1): h.board(at(-w / 2, v * d / 2, e), at(w / 2, v * d / 2, e), to(0, v), t / n - .012, .014, "wall", 1.12, 1, .0015, .002, back=True)
        for u in (-1, 1): h.board(at(u * w / 2, -d / 2 + .012, e), at(u * w / 2, d / 2 - .012, e), to(u, 0), t / n - .012, .014, "wall", 1.12, 1, .0015, .002, back=True)
    for i in range(n): h.board(at(-w / 2, -d / 2 + d * (i + .5) / n, t), at(w / 2, -d / 2 + d * (i + .5) / n, t), (0, 0, 1), d / n - .010, .016, "wall", 1.1, 1, .0015, .002)
    for u in (-1, 1):
        for v in (-1, 1): post4(h, at(u * (w / 2 - .035), v * (d / 2 - .035), 0), at(u * (w / 2 - .035), v * (d / 2 - .035), t - .02), .04, .04, 1)

def boards():
    """All boards, sorted by the picture of light they belong to."""
    f, up, n, s, w, e, stuff = (Heap(i + 3) for i in range(7))
    floor(f)
    for side in range(4):                                                                                      # the shaft under the hatch
        a = side * math.pi / 2
        c, q = round(math.cos(a)), round(math.sin(a))
        for i in range(4):
            v = -.36 + .18 * (i + .5)
            f.board((c * .37 - q * v, q * .37 + c * v, -1.6), (c * .37 - q * v, q * .37 + c * v, -.03), (-c, -q, 0), .176, .02, "beam", .8, 1)
    for i in range(5): stuff.board((-.17, -.335, -.28 - i * .28), (.17, -.335, -.28 - i * .28), (0, .3, 1), .045, .03, "beam", 1.6, 1, back=True)
    for x in (-.18, .18): stuff.board((x, -.34, -1.6), (x, -.34, -.06), (0, 1, 0), .05, .035, "beam", 1.6, 1, back=True)
    y = -Y
    while y < Y - .02:                                                                                          # the roof
        wd = min(up.rng.uniform(.17, .23), Y - y)
        cuts = [-X, -1.7 + up.rng.uniform(-.8, 0), .4 + up.rng.uniform(-.4, .4), 2.7 + up.rng.uniform(-.3, .3), X]
        for a, b in zip(cuts, cuts[1:]):
            if b - a > 2.7: up.board((a, y + wd / 2, HIGH), ((a + b) / 2, y + wd / 2, HIGH), (0, 0, -1), wd - .008, .02, "wall", .8, 2, .003); a = (a + b) / 2
            up.board((a, y + wd / 2, HIGH), (b, y + wd / 2, HIGH), (0, 0, -1), wd - up.rng.choice([.004, .008, .016]), .02, "wall", .8, 2, .003)
        y += wd
    north, south = (lambda u, z, o: (u, -Y + o, z)), (lambda u, z, o: (u, Y - o, z))
    west, east = (lambda u, z, o: (-X + o, u, z)), (lambda u, z, o: (X - o, u, z))
    wall(n, north, X, [WINDOW]); wall(s, south, X, [WINDOW, DOORWAY])
    for h, side in ((w, west), (e, east)): wall(h, side, Y, [(-NICHE[0], NICHE[0], -.1, NICHE[1])])
    frame_(n, north, WINDOW); frame_(s, south, WINDOW); frame_(s, south, DOORWAY, .11, True)
    nailed(n, north, WINDOW, [(.18, .30, .17, .078), (.62, .50, .16, .098), (.86, .92, .15, .078)])
    nailed(s, south, WINDOW, [(.10, .16, .16, .078), (.48, .60, .18, .078), (.90, .72, .14, .10)])
    a, b, lo, hi = DOORWAY
    for i in range(5): s.board(south(a + (b - a) * (i + .5) / 5, .01, -.03), south(a + (b - a) * (i + .5) / 5, hi, -.03), (0, -1, 0), (b - a) / 5 - .006, .03, "floor", .75, 2, .002)
    for z in (.38, 1.62): s.board(south(a + .03, z, -.005), south(b - .03, z, -.005), (0, -1, 0), .13, .025, "floor", .65, 1, .001, back=True)
    nailed(s, south, DOORWAY, [(.36, .29, .17, .058), (.52, .66, .18, .058), (.80, .77, .15, .058)])
    for h, side in ((w, west), (e, east)):                                                                      # skirting on both sides of the lockers
        into = np.subtract(side(0, 0, 1), side(0, 0, 0))
        for p, q in ((-Y, -.50), (.50, Y)): h.board(side(p, .06, .018), side(q, .06, .018), into, .12, .018, "wall", .85, 2, .002, back=True)
    for p, q in ((-X, -2.6), (-2.6, 0), (0, 2.5), (2.5, X)): n.board(north(p, .06, .018), north(q, .06, .018), (0, 1, 0), .12, .018, "wall", .85, 2, .002)
    for p, q in ((-X, -3.17), (-2.03, .3), (.3, 2.6), (2.6, X)): s.board(south(p, .06, .018), south(q, .06, .018), (0, -1, 0), .12, .018, "wall", .85, 2, .002)
    beams(up, stuff)
    table(stuff, -3.92, -2.32, -Y + .02, -2.42, .86, 4)
    stuff.board((-3.85, -2.72, .22), (-2.39, -2.72, .22), (0, 0, 1), .42, .02, "wall", .9, 1, .003, back=True)
    for z in (1.42, 1.80): stuff.board((-3.8, -Y + .13, z), (-2.45, -Y + .13, z), (0, 0, 1), .20, .025, "floor", .95, 2, .003, back=True)
    for z in (1.42, 1.80):
        for x in (-3.55, -2.7): stuff.board((x, -Y + .02, z - .16), (x, -Y + .20, z - .03), (1, 0, 0), .035, .03, "beam", 1.4, 1, back=True)
    table(stuff, -.70, .70, 2.64, 2.96, .44, 2, "floor", .04, .95, .06, False)
    crate(stuff, -4.45, 2.66, 0, .62, .60, .62); crate(stuff, -4.43, 2.68, .625, .56, .52, .56, 9); crate(stuff, -3.75, 2.72, 0, .56, .52, .56, -6)
    return dict(floor=f, roof=up, north=n, south=s, west=w, east=e, stuff=stuff)

PLACES = [("barrel", 2.25, -2.63, 0, 20), ("barrel", 2.94, -2.61, 0, 140), ("bucket", 3.59, -2.78, 0, 40), ("stove", 3.55, 2.5, 0, 180), ("kettle", 3.50, 2.36, .795, 130),
          ("rope", -1.22, -Y + .012, 1.72, 0), ("rope", 4.25, -Y + .012, 1.66, 0), ("clock", 1.18, -Y + .012, 1.78, 0), ("hammer", -3.35, -2.66, .862, 24),
          ("bottle", -2.62, -2.78, .862, 0), ("bottle", -2.50, -2.70, .862, 80), ("bottle", -3.45, -2.90, 1.422, 30), ("bottle", -2.62, -2.87, 1.802, 200), ("bottle", .48, 2.80, .442, 10),
          ("can", -3.02, -2.80, .862, 0), ("can", -3.10, -2.88, 1.422, 60), ("can", -2.98, -2.89, 1.422, 190), ("can", -3.3, -2.88, 1.802, 0), ("can", -4.35, 2.60, 1.187, 0)]
PLACES += [("log", 4.38 + .19 * 0 + (.0 if r % 2 == 0 else .03), 2.60 + .125 * i + .06 * (r % 2), .066 + .112 * r, 90 * 0 + 3 * ((i * 7 + r * 5) % 5) - 6) for r in range(4) for i in range(3 - (r > 2))]
PLACES += [("shade", *at, 0) for at in LAMPS]

# ---------------------------------------------------------------- meshes

FLIP = np.array([1, -1, 1])

def mesh(name, v, n, uv, c, f, mat):
    me = bpy.data.meshes.new(name)
    me.from_pydata((v * FLIP).tolist(), [], f[:, ::-1].tolist())
    order = f[:, ::-1].ravel()
    me.uv_layers.new(name="uv").data.foreach_set("uv", uv[order].ravel())
    if c is not None: me.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[c, np.ones(len(c))].astype("f").ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.normals_split_custom_set_from_vertices((n * FLIP).tolist())
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

METRES = 17.4                                                            # the picture of light shows a square this wide
def flat(ob, how):
    """The place in the picture of light: every wall as one sheet, so that light runs across the boards."""
    me = ob.data
    i = np.empty(len(me.loops), "i"); me.loops.foreach_get("vertex_index", i)
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v)
    x, y, z = (v.reshape(-1, 3) * FLIP)[i].T
    z = np.clip(z, .0, HIGH)
    u, w = {"floor": (x + X, y + Y), "roof": (x + X, y + Y + 6.02), "north": (x + X, z + 12.06), "south": (x + X, z + 14.72), "west": (z + 10.04, y + Y), "east": (z + 10.04, y + Y + 6.02)}[how]
    me.uv_layers.new(name="light").data.foreach_set("uv", (np.stack([u, w], 1) / METRES).ravel())

def one(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob

def painted(pieces, size, name):
    """Thin nets with their pictures."""
    obs = [bake.thin(p) for p in pieces]
    bake.unfold(obs, pieces)
    for ob, p in zip(obs, pieces): build.soft(ob, bake.normals_from(ob, p))
    color, bump, shine, seen = np.zeros((size * size, 3), "f"), np.tile(np.array([0, 0, 1], "f"), (size * size, 1)), np.full(size * size, .8, "f"), np.zeros(size * size, bool)
    for ob, p in zip(obs, pieces): seen[bake.paint(ob, p, size, color, bump, shine)] = True
    square = lambda a: a.reshape(size, size, -1)
    seen = seen.reshape(size, size)
    dark = bake.dark_corners(obs, size) if len(obs) < 3 else None
    if dark: dark = np.minimum.reduce([np.where(d == 0, 1, d) for d in dark])[..., None]
    else: dark = np.ones((size, size, 1), "f")
    file = build.WORK / name
    color, shine = bake.bleed(square(color) * (.45 + .55 * dark), seen), bake.bleed(square(shine), seen)
    bump = bake.bleed(square(bump), seen); bump /= np.linalg.norm(bump, axis=2, keepdims=True)
    m = build.material(name, build.picture(bake.screen(color), f"{file}_color.webp", 82), build.picture(bump * .5 + .5, f"{file}_bump.webp", 80), build.picture(np.dstack([dark, shine, 0 * dark]), f"{file}_shine.webp", 80))
    for ob in obs: ob.data.materials.clear(); ob.data.materials.append(m)
    return dict(zip([p.part for p in pieces], obs))

def copy(ob, at, turn):
    o = bpy.data.objects.new(ob.name, ob.data.copy())
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler.z = Vector(np.multiply(at, FLIP)), -math.radians(turn)
    return o

def apply(ob):
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def plain(name, color, glow=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*(color if not glow else (0, 0, 0)), 1)
    b.inputs["Roughness"].default_value = 1
    if glow: b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*color, 1), glow
    return m

def tinted(m):
    """The colour of each board darkens the picture. In Blender it takes a node, in the game it comes by itself."""
    N, L = m.node_tree.nodes, m.node_tree.links
    t = next(n for n in N if n.type == "TEX_IMAGE" and n.outputs["Color"].links and n.outputs["Color"].links[0].to_socket.name == "Base Color")
    a, x = N.new("ShaderNodeVertexColor"), N.new("ShaderNodeMix")
    a.layer_name = "tint"
    x.data_type, x.blend_type = "RGBA", "MULTIPLY"
    x.inputs["Factor"].default_value = 1
    L.new(t.outputs["Color"], x.inputs[6]); L.new(a.outputs["Color"], x.inputs[7])
    L.new(x.outputs[2], N["Principled BSDF"].inputs["Base Color"])

def outside():
    """The night behind the cracks: one sheet around the shack, seen from within."""
    b = .30
    v, f = [], []
    for a, c in (((-X - .5, -Y - b), (X + .5, -Y - b)), ((X + .5, -Y - b), (X + .5, Y + b)), ((X + .5, Y + b), (-X - .5, Y + b)), ((-X - .5, Y + b), (-X - .5, -Y - b))):
        i = len(v)
        v += [(*a, -.05), (*c, -.05), (*c, HIGH + .1), (*a, HIGH + .1)]; f += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    i = len(v); v += [(-X, -Y, HIGH + .12), (X, -Y, HIGH + .12), (X, Y, HIGH + .12), (-X, Y, HIGH + .12)]; f += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
    v = np.array(v, float)
    return mesh("outside", v, np.tile([0, 0, 1.0], (len(v), 1)), np.c_[v[:, 0] + v[:, 1], v[:, 2]] * .05 + .5, None, np.array(f), plain("night", (.30, .46, .80), .16))

def below():
    v = np.array([(-X, -Y, -.05), (X, -Y, -.05), (X, Y, -.05), (-X, Y, -.05), (-.38, -.38, -1.6), (.38, -.38, -1.6), (.38, .38, -1.6), (-.38, .38, -1.6), (-.38, -.38, -.05), (.38, -.38, -.05), (.38, .38, -.05), (-.38, .38, -.05)], float)
    f = np.array([(0, 1, 9), (0, 9, 8), (1, 2, 10), (1, 10, 9), (2, 3, 11), (2, 11, 10), (3, 0, 8), (3, 8, 11), (4, 5, 6), (4, 6, 7)])
    return mesh("below", v, np.tile([0, 0, 1.0], (len(v), 1)), v[:, :2] * .05 + .5, None, f, plain("earth", (.004, .003, .0025)))

def make():
    t = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build.WORK.mkdir(exist_ok=True)
    c, n, r = wood.pictures()
    file = build.WORK / "wood"
    m = build.material("wood", build.picture(bake.screen(c), f"{file}_color.webp", 84), build.picture(n * .5 + .5, f"{file}_bump.webp", 80), build.picture(np.dstack([r * 0 + 1, r, r * 0]), f"{file}_shine.webp", 78))
    tinted(m)
    obs = {}
    for k, h in boards().items():
        obs[k] = mesh(k, *h.done(), m)
        if k != "stuff": flat(obs[k], k)
        print(k, len(obs[k].data.polygons), end="  ")
    print()
    made = painted(iron.things(), 2048, "things")
    small = [copy(made[k], (x, y, z), turn) for k, x, y, z, turn in PLACES]
    for ob in made.values(): bpy.data.objects.remove(ob)
    for ob in small:
        apply(ob)
        t_ = ob.data.color_attributes.new("tint", "FLOAT_COLOR", "POINT").data                             # iron isn't darkened
        t_.foreach_set("color", np.ones(len(t_) * 4, "f"))
    cords = Heap(1)
    for x, y, z in LAMPS:
        for a in range(4):
            q = a * math.pi / 2
            cords.board((x + .004 * math.cos(q), y + .004 * math.sin(q), z + .17), (x + .004 * math.cos(q), y + .004 * math.sin(q), HIGH), (math.cos(q), math.sin(q), 0), .009, .001, "beam", .5, 1, 0, 0, ends=False)
    things = one([obs.pop("stuff"), mesh("cords", *cords.done(), m)] + small, "things")
    things.data.uv_layers.new(name="light")
    things.data.uv_layers.active = things.data.uv_layers["light"]
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.2, island_margin=.0015, area_weight=0, correct_aspect=False, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    u = np.empty(len(things.data.loops) * 2); L = things.data.uv_layers["light"].data; L.foreach_get("uv", u)
    u = u.reshape(-1, 2); L.foreach_set("uv", ((np.array([12.72, .03]) + u * [METRES - 12.75, METRES - .06]) / METRES).ravel())
    room = one(list(obs.values()), "cabin")
    outside(); below()
    bulbs = []
    glass = plain("bulb", (1, .62, .30), 9.0)
    for at in LIT:
        o = bake.thin(iron.Piece("bulb", iron.bulb, ((-4, -4, -4), (4, 4, 6)), .4, 120, None))
        o.data.materials.append(glass); o.location = Vector(np.multiply(at, FLIP)); apply(o); bulbs.append(o)
        o.data.uv_layers.new(name="uv")
    one(bulbs, "bulbs")
    spots = {**SPOTS, "fire": (3.55, 2.5 - .263, .36), **{f"lamp_{i + 1}": at for i, at in enumerate(LIT)}, **{f"creak_{i + 1}": (x, obs_way, 0) for i, x in enumerate(CREAKS) for obs_way in (0,)}}
    for k, at in spots.items():
        o = bpy.data.objects.new(k, None); o.location = Vector(np.multiply(at, FLIP)); bpy.context.scene.collection.objects.link(o)
    print("cabin", {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"}, round(time.time() - t), "s", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(build.WORK / "cabin.blend"), compress=True)

POWER, ANGLE, WARM = 120.0, 81.0, (1, .64, .34)                            # watts, half a cone, colour. web/src/stage.ts gets them from cabin.glb
STOVE = (3.55, 2.02, .36)

def lamp(kind, at, power, color, **more):
    l = bpy.data.lights.new("bake", kind)
    l.energy, l.color = power, color
    for k, v in more.items(): setattr(l, k, v)
    o = bpy.data.objects.new("bake", l)
    o.location = Vector(np.multiply(at, FLIP))
    bpy.context.scene.collection.objects.link(o)
    return o

def bake_(obs, size, samples, what):
    """Light without the colour of the things it falls on, as the game wants it: watts per square metre."""
    s = bpy.context.scene
    s.render.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", samples, False
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.sample_clamp_indirect = 6, 5, 4
    im = bpy.data.images.new("light", size, size, float_buffer=True)
    nodes = []
    for m in {m for o in obs for m in o.data.materials}:
        t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im
        m.node_tree.nodes.active = t; nodes.append((m, t))
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
        o.data.uv_layers["uv"].active_render = True
        o.data.uv_layers.active = o.data.uv_layers["light"]
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter=what, margin=3, use_clear=True)
    a = np.empty(size * size * 4, "f"); im.pixels.foreach_get(a)
    for m, t in nodes: m.node_tree.nodes.remove(t)
    return a.reshape(size, size, 4)[..., :3] * math.pi, a.reshape(size, size, 4)[..., 3] > .5

def softer(a, seen, times):
    """Takes the grain out, but doesn't carry light over an edge of the picture."""
    k = seen[..., None].astype("f"); a = a * k
    for _ in range(times):
        four = lambda q: q * 4 + 2 * (np.roll(q, 1, 0) + np.roll(q, -1, 0) + np.roll(q, 1, 1) + np.roll(q, -1, 1)) + np.roll(np.roll(q, 1, 0) + np.roll(q, -1, 0), 1, 1) + np.roll(np.roll(q, 1, 0) + np.roll(q, -1, 0), -1, 1)
        a, k = four(a) / 16, four(k) / 16
    return np.where(seen[..., None], a / np.maximum(k, 1e-4), 0)

BRIGHTEST = 3.0                                                         # what white means in light.webp

def light(quick=False):
    """What the lamps of the game can't do: light that comes back from the boards, the moon in the cracks, the glow of the stove."""
    t = time.time()
    bpy.ops.wm.open_mainfile(filepath=str(build.WORK / "cabin.blend"))
    s = bpy.context.scene
    w = bpy.data.worlds.new("none"); w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0, 0, 0, 1); s.world = w
    room, things, out = (bpy.data.objects[k] for k in ("cabin", "things", "outside"))
    bpy.data.objects["bulbs"].hide_render = True
    for side in (-1, 1):                                                                                      # the lockers are other files, but nothing shines through them
        bpy.ops.mesh.primitive_cube_add(size=1, location=(side * (X + .2), 0, 1.0), scale=(.36, .94, 2.1))
        bpy.context.object.data.materials.append(plain("dark", (.05, .06, .045)))
    obs = [room, things]
    lamps = [lamp("SPOT", (x, y, z - .01), POWER, WARM, spot_size=math.radians(2 * ANGLE), spot_blend=.3, shadow_soft_size=.03) for x, y, z in LIT]
    lamps += [lamp("POINT", (x, y, z - .10), POWER * .05, WARM, shadow_soft_size=.05) for x, y, z in LIT]      # the bulb shines on the roof a little, so that it isn't black
    a, seen = bake_(obs, 512 if quick else 1024, 24 if quick else 224, {"INDIRECT"})
    a = softer(a, seen, 2)
    up = 4 if quick else 2
    a = np.repeat(np.repeat(a, up, 0), up, 1)
    for o in lamps: bpy.data.objects.remove(o)
    print("bounced", round(time.time() - t), "s", flush=True)
    out.hide_render = True
    roof = [lamp("POINT", (x, y, z + .22), POWER * .10, WARM, shadow_soft_size=.12) for x, y, z in LIT]
    moon = lamp("SUN", (0, 0, 5), 1.1, (.42, .60, 1), angle=math.radians(1.6))
    moon.rotation_euler = Vector((-.50, -.72, -.62)).to_track_quat("-Z", "Y").to_euler()
    for u, v, y, to in ((0, 1.5, -Y + .12, -1), (0, 1.5, Y - .12, 1)):                                        # the sky in both windows
        o = lamp("AREA", (u, y, v), 5.0, (.40, .58, 1), shape="RECTANGLE", size=1.0, size_y=.75)
        o.rotation_euler = Vector((0, to, -.25)).to_track_quat("-Z", "Y").to_euler()
    fire = [lamp("POINT", STOVE, 7.0, (1, .33, .07), shadow_soft_size=.10)]
    b, seen = bake_(obs, 2048, 16 if quick else 44, {"DIRECT", "INDIRECT"})
    b = softer(b, seen, 1)
    print("moon and fire", round(time.time() - t), "s", flush=True)
    a, b = (bake.bleed(np.where(seen[..., None], q, 0), seen) for q in (a, b))
    np.save(build.WORK / "light.npy", np.stack([a, b]).astype("f2"))
    print("light: bounced", np.median(a[seen]).round(4), "moon and fire", np.median(b[seen]).round(4))
    develop()

def hang():
    """The lamp becomes a thing of its own, because the game hides it when it hangs in front of the camera. The broken ones are thrown away."""
    ob = bpy.data.objects["things"]
    if "hanging" in bpy.data.objects: return
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    for at in LAMPS:
        c = np.empty(len(ob.data.polygons) * 3); ob.data.polygons.foreach_get("center", c); c = c.reshape(-1, 3) * FLIP
        near = (np.hypot(c[:, 0] - at[0], c[:, 1] - at[1]) < .24) & (c[:, 2] > at[2] - .08)
        bpy.context.scene.tool_settings.mesh_select_mode = (False, False, True)
        bpy.ops.object.mode_set(mode="EDIT")
        net = bmesh.from_edit_mesh(ob.data)
        for f, yes in zip(net.faces, near): f.select_set(bool(yes))
        bmesh.update_edit_mesh(ob.data)
        if at in LIT: bpy.ops.mesh.separate(type="SELECTED")
        else: bpy.ops.mesh.delete(type="FACE")
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in bpy.context.selected_objects:
            if o is not ob: o.name = o.data.name = "hanging"
        bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True)

MORE, LESS = 2.3, .85                                                     # the bounced light is stronger than it would be, or one would lose sight of the other in the corners

def develop():
    """Mixes the two pictures of light. Doesn't need a new bake."""
    from PIL import Image
    a, b = np.load(build.WORK / "light.npy").astype("f4")
    c = a * MORE + b * LESS
    pic = (bake.screen(np.clip(c / BRIGHTEST, 0, 1)) * 255 + np.random.default_rng(1).random(c.shape)).clip(0, 255).astype("u1")[::-1]
    Image.fromarray(pic).save(build.OUT / "light.webp", quality=88, method=5)

def export():
    bpy.ops.wm.open_mainfile(filepath=str(build.WORK / "cabin.blend"))
    hang()
    for o in bpy.data.objects:
        if o.type == "MESH" and "light" in o.data.uv_layers: o.data.uv_layers["uv"].active_render = True
        if o.type == "EMPTY" and o.name.startswith("lamp_"): o["power"], o["angle"], o["color"], o["brightest"] = POWER, ANGLE, (1, .70, .43), BRIGHTEST          # a little less yellow on faces than on the boards
    for m in bpy.data.materials: m.use_backface_culling = True
    build.export(build.OUT / "cabin.glb", export_vertex_color="MATERIAL")

def alone(name):
    """Hatch, locker, sign, or everything that one can find, each in its own file, because the game moves a part of it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build.WORK.mkdir(exist_ok=True)
    made = painted(getattr(__import__("items") if name == "items" else iron, name)(), 512 if name == "sign" else 1024, name)
    part, hinge = {"hatch": ("lid", iron.HINGE), "locker": ("door", iron.DOOR)}.get(name, (None, None))
    for k, o in made.items():
        o.name = o.data.name = k
        if k == part:
            at = Vector(np.multiply(hinge, FLIP) * .01)
            o.data.transform(__import__("mathutils").Matrix.Translation(-at)); o.location = at
    print(name, {k: len(o.data.polygons) for k, o in made.items()}, flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(build.WORK / f"{name}.blend"), compress=True)
    build.export(build.OUT / f"{name}.glb")

def walls():
    """The same walls for the rules."""
    lines = ["# The walls and the places of the cabin, written by blender/cabin.py. x and z of the game, metres.", "",
             f"room = [{X}, {Y}, {HIGH}]                       # half the length, half the width, the height", "", "# x from, x to, z from, z to, how high", "solid = ["]
    lines += ["    [" + ", ".join(f"{float(a):.2f}" for a in s) + "]," for s in SOLID] + ["]", "", "[spots]"]
    lines += [f"{k} = [{x:.2f}, {y:.2f}]" for k, (x, y, z) in SPOTS.items()] + [f"creak_{i + 1} = [{x:.2f}, 0.00]" for i, x in enumerate(CREAKS)] + [""]
    file = HERE.parent / "crates" / "hatch-rules" / "cabin.toml"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("\n".join(lines))
