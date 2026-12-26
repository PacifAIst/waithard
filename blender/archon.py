"""The Archon that comes when nobody feeds the hatch: python blender/build.py archon. Tall, thin, without a face, and behind its head a
clock without numbers. The game draws it as light, so it has a shape and no paint. Centimetres, z up, it looks along +y."""
import bpy, numpy as np
from mathutils import Vector
from clay import *

HALO = np.array([0, -9.0, 209.0])                                            # the middle of the clock

def robe(p):
    x, y, z = p
    turn = np.arctan2(x, y)
    up = np.interp(z, (0, 40, 95, 135, 165, 182, 192), (36, 30, 20, 14.5, 17, 19.5, 6)).astype(F)
    deep = np.interp(z, (0, 40, 95, 135, 165, 182, 192), (34, 27, 16, 10, 11, 11, 5)).astype(F)
    down = step(165, 60, z)
    fold = 1 + down * (.13 * np.sin(turn * 9 + 1.2 * cloud(x * .05, y * .05, z * .02, 3)) + .06 * np.sin(turn * 17 + z * .02))
    r = np.sqrt((x / (up * fold)) ** 2 + ((y + 3 * down * step(60, 0, z)) / (deep * fold)) ** 2 + 1e-9)
    out = (r - 1) * np.minimum(up, deep) * .8
    rag = 9 + 16 * np.abs(np.sin(turn * 4.5 + 1)) + 7 * cloud(np.cos(turn) * 3, np.sin(turn) * 3, 0 * z, 5)       # a hem in tatters
    d = np.maximum(np.maximum(out, z - 191), rag - z)
    return np.maximum(d, -np.maximum(out + 1.8, z - 120))                    # hollow from below

def arm(p, side):
    a, b, c = (side * 19, -1, 180), (side * 27, 6, 146), (side * 17, 38, 139)
    sleeve = join(limb(p, a, b, 6.2, 6.8), limb(p, b, (side * 20, 29, 138), 6.6, 10.5), 5)
    sleeve = np.maximum(sleeve, -limb(p, (side * 21, 25, 139), (side * 17, 40, 137), 6.5, 11))
    bone = join(limb(p, b, c, 2.6, 1.7), egg(p, (side * 16.4, 42, 139), (3.0, 5.2, 1.7)), 2)
    for i, (dx, long_, low) in enumerate(((-2.6, 15, 2), (-.9, 19, 0), (.9, 18, 0), (2.6, 14, 2))):
        s = (side * 16.4 + dx, 45, 139)
        m = (s[0] + dx * .7, s[1] + long_ * .5, 141.5 - low)
        bone = join(bone, cord(p, (s, m, (m[0] + dx * .3, m[1] + long_ * .45, 134 - low)), (.95, .8, .35)), .8)
    thumb = cord(p, ((side * 13.5, 41, 138.5), (side * 10.5, 47, 138), (side * 9.6, 53, 134.5)), (1.0, .85, .4))
    return join(join(sleeve, bone, 1.2), thumb, .8)

def figure(p):
    x, y, z = p
    d = robe(p)
    for side in (-1, 1): d = join(d, arm(p, side), 4)
    neck = limb(p, (0, 0, 186), (0, 2.5, 200), 4.2, 3.6)
    head = egg(p, (0, 3.5, 211), (7.4, 8.8, 13.2))
    head = cut(head, egg(p, (0, 14.4, 209), (4.6, 4.6, 9.5)), 3.5)             # where a face would be, there is a hollow
    d = join(join(d, neck, 5), head, 3)
    for side in (-1, 1): d = join(d, egg(p, (side * 13, -1, 184), (9, 7, 5)), 5)
    return d

def ring(p):
    x, y, z = p[0] - HALO[0], p[1] - HALO[1], p[2] - HALO[2]
    d = np.sqrt((np.hypot(x, z) - 27) ** 2 + y * y + 1e-9) - .75
    d = np.minimum(d, np.sqrt((np.hypot(x, z) - 31.5) ** 2 + y * y + 1e-9) - .30)
    for h in range(12):
        a = h * np.pi / 6
        long_ = 8.5 if h % 3 == 0 else 4.0
        s, e = 24.5, 24.5 + long_ + 4
        d = np.minimum(d, limb((x, y, z), (s * np.sin(a), 0, s * np.cos(a)), (e * np.sin(a), 0, e * np.cos(a)), .75 if h % 3 == 0 else .45, .18))
    return d

def pointer(long_, wide):
    return lambda p: limb(p, (0, 0, -4), (0, 0, long_), wide, .25)

def solid(name, shape, low, high, h, most, at=(0, 0, 0)):
    v, f = net(shape, np.array(low, float), np.array(high, float), h)[:2]
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(v) * [-.01, -.01, .01]).tolist(), [], np.asarray(f).tolist())
    me.validate()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    if len(me.polygons) * 2 > most:
        m = o.modifiers.new("less", "DECIMATE"); m.ratio = most / (len(me.polygons) * 2); bpy.ops.object.modifier_apply(modifier=m.name)
    o.data.validate()
    for q in o.data.polygons: q.use_smooth = True
    o.location = Vector(at) * .01
    o.select_set(False)
    return o

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    at = (-HALO[0], -HALO[1], HALO[2])
    made = [solid("body", figure, (-48, -48, 0), (48, 68, 228), 1.25, 15000),
            solid("ring", ring, HALO - (40, 3, 40), HALO + (40, 3, 40), .42, 5000),
            solid("hour", pointer(12, .9), (-2, -2, -6), (2, 2, 14), .35, 300, at), solid("minute", pointer(20, .7), (-2, -2, -6), (2, 2, 22), .35, 300, at)]
    print("archon", {o.name: len(o.data.polygons) for o in made}, flush=True)
