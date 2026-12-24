"""Makes the logo of Wait Hard: a rusty hatch that hangs askew in its frame, and the words behind it, eaten by time.
The wheel of the hatch is a clock, and someone sleeps below: Z Z Z.
Run: blender --background --python brand/make.py      (`-- quick` at the end makes a small, rough one)"""
import bpy, math, pathlib, sys
import numpy as np
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
QUICK = "quick" in sys.argv
CELL, WIDE, SAMPLES = (1 / 80, 1100, 24) if QUICK else (1 / 150, 2400, 80)
WHITE = np.array([.88, .86, .80])

SHAPES = {                                             # outline, then the hole. Hundredths of a unit, y goes down
    "W": ["0,0 52,0 66,200 80,55 110,55 124,200 138,0 190,0 166,300 117,300 95,205 73,300 24,300"],
    "A": ["46,0 102,0 148,300 94,300 87,246 61,246 54,300 0,300", "74,80 87,194 61,194"],
    "I": ["0,0 56,0 56,300 0,300"],
    "T": ["0,0 142,0 142,62 100,62 100,300 42,300 42,62 0,62"],
    "H": ["0,0 57,0 57,114 87,114 87,0 144,0 144,300 87,300 87,176 57,176 57,300 0,300"],
    "R": ["0,0 104,0 140,34 140,128 114,158 146,300 88,300 64,176 57,176 57,300 0,300",
          "57,54 78,54 86,62 86,116 78,124 57,124"],
    "D": ["0,0 96,0 144,50 144,250 96,300 0,300", "57,56 72,56 87,72 87,228 72,244 57,244"],
    "Z": ["0,0 110,0 110,38 52,92 110,92 110,130 0,130 0,92 58,38 0,38"],
}

# ---------------------------------------------------------------- fields

def noise(x, y, size, octaves, seed):
    """Clouds with an average of 0 and a spread of 1."""
    rng, total, amp = np.random.default_rng(seed), np.zeros_like(x), 1.0
    for _ in range(octaves):
        a = rng.random((256, 256)) * 2 * np.pi
        gx, gy = np.cos(a), np.sin(a)
        u, v = x * size + 50 + rng.random() * 99, y * size + 50 + rng.random() * 99
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        fu, fv = u - i, v - j
        def corner(p, q):
            s, t = (i + p) % 256, (j + q) % 256
            return gx[t, s] * (fu - p) + gy[t, s] * (fv - q)
        su, sv = fu ** 3 * (fu * (fu * 6 - 15) + 10), fv ** 3 * (fv * (fv * 6 - 15) + 10)
        total += amp * ((corner(0, 0) * (1 - su) + corner(1, 0) * su) * (1 - sv)
                        + (corner(0, 1) * (1 - su) + corner(1, 1) * su) * sv)
        amp, size = amp * .56, size * 2.03
    return (total - total.mean()) / (total.std() + 1e-9)

def step(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)

def mix(a, b, k):
    k = np.clip(k, 0, 1)[..., None]
    return a * (1 - k) + np.asarray(b) * k

def rust(x, y, seed):
    n = .47 + .17 * noise(x, y, 1.2, 8, seed) + .07 * noise(x, y, 9, 4, seed + 1)
    table = np.array([[.012, .007, .005], [.05, .017, .008], [.15, .043, .012], [.33, .095, .02], [.52, .18, .04], [.62, .30, .11]])
    return np.stack([np.interp(n, [0, .25, .45, .62, .8, 1], table[:, c]) for c in range(3)], -1)

def outline(polys, x, y):
    """Distance to the edge, above zero inside."""
    within, d = np.zeros(x.shape, bool), np.full(x.shape, 1e9)
    for p in polys:
        for (x0, y0), (x1, y1) in zip(p, np.roll(p, -1, 0)):
            if y0 != y1:
                within ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
            t = np.clip(((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
            d = np.minimum(d, np.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
    return np.where(within, d, -d)

def square(u, v, half, r):
    a, b = np.abs(u) - half + r, np.abs(v) - half + r
    return r - np.hypot(np.maximum(a, 0), np.maximum(b, 0)) - np.minimum(np.maximum(a, b), 0)

def ridge(z):
    q = max(1, round(.03 / CELL))
    return z - (np.roll(z, q, 0) + np.roll(z, -q, 0) + np.roll(z, q, 1) + np.roll(z, -q, 1)) / 4

# ---------------------------------------------------------------- one sheet of metal from its fields

def build(name, x, y, z, lift, f, color, rough, at, depth, turn=0.0, bends=(), skin="iron"):
    cells = (f[:-1, :-1] > 0) & (f[:-1, 1:] > 0) & (f[1:, 1:] > 0) & (f[1:, :-1] > 0)
    near = np.zeros(f.shape, int)
    for a in (slice(None, -1), slice(1, None)):
        for b in (slice(None, -1), slice(1, None)):
            near[a, b] += cells
    gy, gx = np.gradient(f, CELL)
    g = np.hypot(gx, gy) + 1e-6
    s = np.where((near > 0) & (near < 4), np.clip(f / g, 0, 1.4 * CELL), 0) / g
    x, y = x - s * gx, y - s * gy
    for ox, oy, deg, up, side in bends:
        c, q = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        t = np.clip((x - ox) * c + (y - oy) * q, 0, None) ** 2
        lift, x, y = lift + up * t, x - q * side * t, y + c * side * t
    n = f.size
    ids = np.arange(n).reshape(f.shape)
    a, b, c, d = ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1]
    p = np.pad(cells, 1)
    faces = [np.stack([a, b, c, d], -1)[cells]]
    for i, j, free in ((a, b, p[:-2, 1:-1]), (b, c, p[1:-1, 2:]), (c, d, p[2:, 1:-1]), (d, a, p[1:-1, :-2])):
        faces.append(np.stack([j, i, i + n, j + n], -1)[cells & ~free])
    used, faces = np.unique(np.concatenate(faces), return_inverse=True)
    places = np.concatenate([np.stack([x, y, z + lift], -1).reshape(-1, 3), np.stack([x, y, lift + 0 * x], -1).reshape(-1, 3)])
    rgba = np.concatenate([color.reshape(-1, 3), np.broadcast_to(rough, f.shape).reshape(-1, 1)], 1)
    me = bpy.data.meshes.new(name)
    me.from_pydata(places[used].tolist(), [], faces.reshape(-1, 4).tolist())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.color_attributes.new("Old", "FLOAT_COLOR", "POINT").data.foreach_set(
        "color", np.concatenate([rgba, rgba * (.5, .45, .45, 1)])[used].astype("f").ravel())
    me.materials.append(SKINS[skin])
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.rotation_euler.z = (*at, depth), math.radians(turn)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def letter(char, seed, at, turn=0.0, bends=(), size=1.0, wear=1.0, depth=-.68):
    polys = [np.array([q.split(",") for q in s.split()], float) for s in SHAPES[char]]
    tall = polys[0][:, 1].max()
    polys = [np.c_[p[:, 0], tall - p[:, 1]] * .01 * size for p in polys]
    w, h = polys[0].max(0)
    x, y = np.meshgrid(np.arange(-.02, w + .02, CELL), np.arange(-.02, h + .02, CELL))
    def n(s, o, k): return noise(x + seed * 3.7, y, s, o, seed * 100 + k)
    spots, scabs = n(1.25, 5, 1), n(2.4, 7, 5)
    f = outline(polys, x, y) - wear * (.008 + .014 * np.clip(n(3.2, 5, 2), 0, 3) + .055 * np.clip(n(.9, 4, 3) - 1.35, 0, 2))
    f = np.minimum(f, (1.95 + (1 - wear) - spots) * .1)
    f = np.minimum(f, (2.3 - n(8, 3, 4)) * .012 + np.clip(1.35 - spots, 0, 9) * .05)
    chip = step((scabs + 1.2 * np.exp(-np.maximum(f, 0) / .03) - 1.65) * 4)
    z = .2 * (.3 + .7 * size) - .05 * (1 - np.clip(f / .05, 0, 1)) ** 2 + .0035 * n(5, 5, 6) - .005 * np.clip(n(13, 3, 7) - 1, 0, 2) - .010 * chip
    color = mix(WHITE * np.ones((*x.shape, 1)), [.47, .38, .28], .05 + .12 * n(1.4, 6, 8))
    runs = np.clip(noise(x * 6 + seed, y * .5, 1, 5, seed * 100 + 9) - .5, 0, 2)
    color = mix(color, [.42, .22, .10], .16 * runs + .45 * step((spots - 1.2) * 1.4) + .30 * step((scabs - 1.0) * 1.5))
    color = mix(color, rust(x + seed, y, seed * 100 + 20), chip)
    color = mix(color, [.03, .02, .015], .75 * step(2 - np.abs(n(1.6, 5, 10)) / .012))
    return build(char, x, y, z, .03 * n(.6, 2, 11), f, color, .55 + .35 * chip, at, depth, turn, bends, "paint")

def knobs(z, u, v, places, r, up):
    for a, b in places:
        z = z + up * np.sqrt(np.clip(1 - ((u - a) ** 2 + (v - b) ** 2) / r ** 2, 0, 1))
    return z

def iron(u, v, z, d, seed, dark=1.0):
    """Rust, rests of old paint, bright edges and dirty corners."""
    r = ridge(z)
    color = rust(u, v, seed) * dark * 1.18
    paint = step((noise(u, v, .8, 8, seed + 5) - .35) * 4) * step(1 - r * 60) * (d > .05)
    color = mix(color, np.array([.062, .092, .092]) * (1 + .2 * np.clip(noise(u, v, 5, 5, seed + 6), -2, 2))[..., None], .9 * paint)
    color = mix(color, [.55, .23, .065], .75 * np.clip(r * 24, 0, 1))
    return color * (1 - .65 * np.clip(-r * 24, 0, 1))[..., None], .88 - .3 * paint

def lid(at, depth, turn):
    g = np.arange(-2.15, 1.75, CELL)
    u, v = np.meshgrid(g, g)
    d, rho = square(u, v, 1.65, .38), np.hypot(u, v)
    f = d - .01 - .018 * np.clip(noise(u, v, 3, 5, 42), 0, 3) - .08 * np.clip(noise(u, v, .9, 4, 43) - 1.3, 0, 2)
    f = np.minimum(f, (1.95 - noise(u, v, 1.0, 5, 41)) * .1 + np.clip(1.3 - rho, 0, 1) * .8)
    z = .10 + .085 * step((.30 - d) / .035 + .5)
    z = z + .05 * step(np.maximum(.08 - np.abs(u), .08 - np.abs(v)) / .025) * (rho > 1.06) * (d > .30)
    z = np.where(rho < .97, .06, z)
    t = .09 ** 2 - (rho - 1.03) ** 2
    z = np.where(t > 0, np.maximum(z, .11 + np.sqrt(np.maximum(t, 0))), z)
    row = np.linspace(-1.2, 1.2, 6)
    z = knobs(z, u, v, [(a, s) for a in row for s in (-1.5, 1.5)] + [(1.5, a) for a in row], .07, .055)
    for v0 in (-.95, .95):                             # two hinges
        away = np.abs(v - v0)
        s = np.minimum(np.minimum(.16 - away, u + 1.93), -.70 - u - away)
        z = np.where(s > 0, np.maximum(z, .24 - .03 * (1 - np.clip(s / .03, 0, 1)) ** 2), z)
        b = np.minimum(.30 - away, .13 - np.abs(u + 1.93))
        z = np.where(b > 0, np.maximum(z, .12 + np.sqrt(np.maximum(.13 ** 2 - (u + 1.93) ** 2, 0))), z)
        f = np.maximum(f, np.maximum(s, b))
        z = knobs(z, u, v, [(-1.42, v0), (-1.06, v0)], .065, .05)
    c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    across, up = u * c - v * q, u * q + v * c          # the clock stands upright, however the hatch hangs
    marks = np.zeros(u.shape)
    def mark(m, height, soft=.02):
        nonlocal z, marks
        z = np.where(m > 0, np.maximum(z, height - .03 * (1 - np.clip(m / soft, 0, 1)) ** 2), z)
        marks = np.maximum(marks, m > 0)
    for k in range(12):
        a, b = across * math.sin(k * math.pi / 6) + up * math.cos(k * math.pi / 6), across * math.cos(k * math.pi / 6) - up * math.sin(k * math.pi / 6)
        mark(np.minimum(.045 - np.abs(b), .105 - np.abs(a - .77)) if k % 3 == 0 else .046 - np.hypot(b, a - .81), .105)
    for along, side, long, wide, height in ((up, across, .64, .075, .19), (across, up, .44, .09, .165)):      # three o'clock
        mark(np.minimum(np.minimum(wide * (1 - .35 * along / long) - np.abs(side), long - along), along + .18), height, .03)
    z = np.where(rho < .115, .20 + .05 * np.sqrt(np.clip(1 - (rho / .115) ** 2, 0, 1)), z)
    marks = marks * (rho > .115)
    color, rough = iron(u, v, z, d, 51)
    color = np.where((rho < .97)[..., None], color * .55, color)
    old = noise(u, v, 4, 6, 71)
    color = mix(color, WHITE * (1 - .12 * np.clip(old, 0, 2))[..., None], marks * (1 - step((old - 1.15) * 4)))
    z = z + .006 * noise(u, v, 6, 5, 81) - .01 * np.clip(noise(u, v, 13, 3, 82) - 1, 0, 2) - .04 * (1 - np.clip(f / .04, 0, 1)) ** 2
    lift = .02 * noise(u, v, .6, 2, 83) - .07 * np.exp(-((u + .85) ** 2 + (v - 1.0) ** 2) / .10)
    return build("lid", u, v, z, lift, f, color, rough, at, depth, turn, [(.95, .95, 45, .55, .05), (1.05, -1.05, -45, -.12, 0)])

def frame(at, depth, turn):
    g = np.arange(-2.02, 2.02, CELL)
    u, v = np.meshgrid(g, g)
    d, hole = square(u, v, 1.975, .42), -square(u, v, 1.55, .22)
    f = np.minimum(d - .01 - .02 * np.clip(noise(u, v, 3, 5, 91), 0, 3), hole)
    z = .20 + .05 * step((.13 - hole) / .02)
    row = np.linspace(-1.35, 1.35, 5)
    z = knobs(z, u, v, [(a, s) for a in row for s in (-1.82, 1.82)] + [(s, a) for a in row for s in (-1.82, 1.82)], .06, .05)
    color, rough = iron(u, v, z, np.minimum(d, hole), 95, .62)
    z = z + .006 * noise(u, v, 6, 5, 96) - .04 * (1 - np.clip(f / .04, 0, 1)) ** 2
    return build("frame", u, v, z, 0 * u, f, color, rough, at, depth, turn)

# ---------------------------------------------------------------- the scene

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree.nodes, m.node_tree.links

def metal(name, grit):
    m, N, L = material(name)
    shade, end, col = N.new("ShaderNodeBsdfPrincipled"), N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeVertexColor")
    grain, where, bump = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeBump")
    col.layer_name = "Old"
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 26, 6
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = grit, .02
    for a, b in ((col.outputs["Color"], shade.inputs["Base Color"]), (col.outputs["Alpha"], shade.inputs["Roughness"]),
                 (where.outputs["Position"], grain.inputs["Vector"]), (grain.outputs[0], bump.inputs["Height"]),
                 (bump.outputs[0], shade.inputs["Normal"]), (shade.outputs[0], end.inputs["Surface"])):
        L.new(a, b)
    return m

SKINS = {"iron": metal("iron", .4), "paint": metal("paint", .12)}
GLOW, N, L = material("glow")                          # bright for the metal around it, just yellow for the camera
glow, end, path, power = N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeLightPath"), N.new("ShaderNodeMath")
glow.inputs["Color"].default_value = (1, .50, .07, 1)
power.operation = "MULTIPLY_ADD"
power.inputs[1].default_value, power.inputs[2].default_value = -15, 16
L.new(path.outputs["Is Camera Ray"], power.inputs[0]); L.new(power.outputs[0], glow.inputs["Strength"]); L.new(glow.outputs[0], end.inputs["Surface"])

left, right, words = -1.95 - 5.74, 2.05, []
for char, seed, x, y, turn, bends in (
        ("W", 1, left, 0, -1.5, [(.45, 2.2, 118, .55, .12)]), ("A", 2, left + 1.82, .02, 1, [(1.1, .75, -70, .50, .14)]),
        ("I", 3, left + 3.44, -.03, -2, [(.28, 1.1, -90, .35, .16)]), ("T", 4, left + 4.32, .03, 1.2, [(.5, 2.7, 180, 1.2, .22)]),
        ("H", 5, right, 0, -1, [(1.15, 2.0, 80, .45, -.12)]), ("A", 6, right + 1.54, .02, -1.5, [(.4, .7, -110, .50, .10)]),
        ("R", 7, right + 3.14, -.02, 1, [(1.0, .9, -72, .55, -.08)]), ("D", 8, right + 4.74, -.10, 4.5, [(.95, 2.2, 48, .9, 0)])):
    words.append(letter(char, seed, (x, y - 1.5), turn, bends))
sleep = [letter("Z", 11 + i, at, turn, (), size, .5, .05) for i, (at, turn, size) in enumerate(
    (((1.24, 1.92), 8, .385), ((1.91, 2.30), 12, .523), ((2.80, 2.50), 9, .73)))]
frame((0, .25), -.36, 45)
lid((-.226, -.005), -.12, 51)
me = bpy.data.meshes.new("light")
me.from_pydata([(-1.56, -1.56, 0), (1.56, -1.56, 0), (1.56, 1.56, 0), (-1.56, 1.56, 0)], [], [(0, 1, 2, 3)])
me.materials.append(GLOW)
ob = bpy.data.objects.new("light", me)
ob.location, ob.rotation_euler.z = (0, .25, -.42), math.radians(45)
scene.collection.objects.link(ob)

def lamp(kind, at, power, size, color):
    d = bpy.data.lights.new(kind, kind)
    d.energy, d.color = power, color
    if kind == "AREA": d.size = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(kind, d)
    o.location, o.rotation_euler = at, (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(o)

lamp("AREA", (-6.5, 7, 12), 2350, 3.5, (1, .97, .92))
lamp("AREA", (8, -1, 9), 380, 4, (.8, .88, 1))
lamp("POINT", (.3, 3.0, .7), 45, .3, (1, .6, .2))
scene.world = bpy.data.worlds.new("w")
scene.world.use_nodes = True
nodes = scene.world.node_tree.nodes
nodes.clear()
sky, end = nodes.new("ShaderNodeBackground"), nodes.new("ShaderNodeOutputWorld")
sky.inputs[0].default_value, sky.inputs[1].default_value = (.55, .65, .85, 1), .13
scene.world.node_tree.links.new(sky.outputs[0], end.inputs[0])
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
scene.render.engine = "CYCLES"
scene.cycles.samples, scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = SAMPLES, True, .015
scene.cycles.use_denoising, scene.cycles.max_bounces = True, 4
scene.render.film_transparent = True
scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
scene.view_settings.view_transform = "Standard"

# ---------------------------------------------------------------- pictures

def shoot(at, wide, w, h):
    raw = HERE / "_raw.png"
    cam.location, cam.data.lens = (*at, 26), 36 * 26.4 / wide
    scene.render.resolution_x, scene.render.resolution_y, scene.render.filepath = w, h, str(raw)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(raw))
    a = np.empty(w * h * 4, "f")
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    raw.unlink()
    a = a.reshape(h, w, 4).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    light = ((r > .97) & (g > .66) & (g < .9) & (b < .5) & (a[..., 3] > .9)).astype(float)
    shine = sum(k * blur(light, s * w / wide) for k, s in ((.40, .09), (.45, .30), (.45, .9)))[..., None]
    shine = np.clip(shine, 0, 1)
    color = np.clip(1 - (1 - a[..., :3]) * (1 - shine * np.array([1, .66, .24])), 0, 1)
    alpha = a[..., 3:] + (1 - a[..., 3:]) * shine
    color = np.where(a[..., 3:] > 0, color * a[..., 3:] + (1 - a[..., 3:]) * shine * np.array([1, .66, .24]), shine * np.array([1, .66, .24]))
    return np.concatenate([color, alpha], -1)          # already multiplied with alpha

def blur(a, s):
    h, w = a.shape
    H, W = h + int(6 * s), w + int(6 * s)
    fy, fx = np.fft.fftfreq(H)[:, None], np.fft.rfftfreq(W)[None]
    return np.fft.irfft2(np.fft.rfft2(a, (H, W)) * np.exp(-2 * (np.pi * s) ** 2 * (fx * fx + fy * fy)), (H, W))[:h, :w]

def half(a):
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a[:h * 2, :w * 2].reshape(h, 2, w, 2, -1).mean((1, 3))

def save(a, name, kind):
    a = np.concatenate([a[..., :3] / np.maximum(a[..., 3:], 1e-4), a[..., 3:]], -1)
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True)
    im.pixels.foreach_set(np.clip(a, 0, 1).astype("f").ravel())
    im.filepath_raw, im.file_format = str(HERE / name), kind
    im.save()

def ground(w, h, logo, corner=0):
    """The logo on the colour of the night, with a soft shadow."""
    y, x = np.mgrid[0:h, 0:w]
    far = np.clip(np.hypot((x - w / 2) / (w * .62), (y - h * .5) / (h * .85)), 0, 1)
    out = np.ones((h, w, 4))
    out[..., :3] = np.array([.055, .042, .033]) + np.array([.135, .092, .062]) * ((1 - far) ** 1.4)[..., None]
    a, b = (h - logo.shape[0]) // 2, (w - logo.shape[1]) // 2
    full = np.zeros((h, w, 4))
    full[a:a + logo.shape[0], b:b + logo.shape[1]] = logo
    out[..., :3] *= 1 - .75 * np.clip(blur(np.roll(full[..., 3], (-int(w * .008), int(w * .006)), (0, 1)), w * .009), 0, 1)[..., None]
    out[..., :3] = out[..., :3] * (1 - full[..., 3:]) + full[..., :3]
    if corner:
        out *= np.clip(square(x - w / 2 + .5, y - h / 2 + .5, w / 2, corner) + .5, 0, 1)[..., None]
    return out

high = round(WIDE * .43 / 2) * 2
logo = shoot((.27, .53), 16.5, WIDE, high)
card = ground(round(WIDE * 16 / 15 / 2) * 2, round(WIDE * 8 / 15 / 2) * 2, logo)
save(card if QUICK else half(card), "card.png", "PNG")
if not QUICK:
    save(logo, "logo.png", "PNG")
    save(half(logo), "logo.webp", "WEBP")
for o in words + sleep[2:]:
    o.hide_render = True
for o, at, size in zip(sleep, ((1.35, 1.85), (1.98, 2.36)), (1.25, 1.2)):
    o.location, o.scale = (*at, .05), (size, size, size)
side = 256 if QUICK else 1024
scene.cycles.samples = SAMPLES // 2
icon = ground(side, side, shoot((.28, .42), 6.5, side, side), side * .22)
save(icon if QUICK else half(icon), "icon.png", "PNG")

def flat(fill):
    out, x = [], 0
    for word, places, wide in (("WAIT", (0, 182, 346, 416), 558), ("HARD", (0, 156, 316, 476), 620)):
        for c, at in zip(word, places):
            out.append(f'<path transform="translate({x + at} 0)" d="' + " ".join("M" + " L".join(p.split()) + "Z" for p in SHAPES[c]) + '"/>')
        x += wide + 90
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {x - 90} 300" role="img" aria-label="Wait Hard"><title>Wait Hard</title>'
            f'<g fill="{fill}" fill-rule="evenodd">' + "".join(out) + "</g></svg>\n")

(HERE / "words.svg").write_text(flat("#f1ece2"))
(HERE / "words-dark.svg").write_text(flat("#15100c"))
(HERE / "icon-small.svg").write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><title>Wait Hard</title><rect width="64" height="64" rx="13" fill="#15100c"/>'
    '<rect x="13" y="13" width="38" height="38" rx="6" transform="rotate(41 32 32)" fill="#b4531f"/><path d="M32 19V33H42" fill="none" '
    'stroke="#f1ece2" stroke-width="6.5" stroke-linecap="round" stroke-linejoin="round"/></svg>\n')
