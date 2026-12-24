"""The skeleton in Blender, and how much each bone pulls at each corner. It depends only on the place,
so clothes that lie on each other bend together, and any head fits any torso and any legs."""
import bpy, numpy as np
from mathutils import Vector
from clay import *
from body import *

NAMES = list(BONES)

def put(p): return Vector((p[0] * .01, -p[1] * .01, p[2] * .01))        # centimetres here, metres in Blender, looking towards -Y

def skeleton(name="rig"):
    arm = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, a, b, _) in BONES.items():
        e = arm.edit_bones.new(n)
        e.head, e.tail = put(a), put(b)
        e.align_roll(Vector((0, -1, 0)) if abs((e.tail - e.head).normalized().y) < .9 else Vector((0, 0, 1)))
        if parent: e.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig

def weights(v, b):
    """A row for each corner, a column for each bone."""
    p = [v[:, i].astype(float) for i in range(3)]
    side, y, z = p
    x = np.abs(side)
    q = [x, y, z]
    out = np.zeros((len(v), len(NAMES)))
    def add(name, w): out[:, NAMES.index(name)] += w
    left = step(-2.5, 2.5, side)
    # up the back
    levels = [("hips", 107, 7), ("spine", 122, 7), ("chest", 149.5, 3.5), ("neck", 156.5, 3.5)]
    rest, trunk_ = np.ones(len(v)), {}
    for n, top_, soft in levels:
        k = step(top_ + soft, top_ - soft, z + (.35 * y if n == "neck" else 0))
        trunk_[n] = rest * k
        rest = rest * (1 - k)
    trunk_["head"] = rest
    # out to the arm: where the arm is nearer than the trunk
    along_, _ = along(q, S, E)
    s = along_ * 29
    way = (np.array(E) - S) / 29
    s = sum((q[i] - S[i]) * way[i] for i in range(3))
    is_arm = step(-1.6, 2.2, trunk(p, b) - arm(p, b)) * step(-5, 6, s) * step(20, 26, x + .5 * np.maximum(z - 100, 0)) * step(72, 78, z)
    is_arm = np.maximum(is_arm, step(22, 27, x) * (z > 60))
    is_shoulder = (1 - is_arm) * step(5, 15, x) * step(131, 143, z) * .8
    w2 = (np.array(W) - E) / 26
    elbow = step(-4.5, 4.5, sum((q[i] - E[i]) * (way[i] + w2[i]) / np.linalg.norm(way + w2) for i in range(3)))
    wrist = step(-2.6, 2.2, sum((q[i] - W[i]) * w2[i] for i in range(3)))
    m = .90 + .10 * b["arm"] if b["arm"] >= 1 else .62 + .38 * b["arm"]
    h = [a / m for a in hand_places(p)]
    knuckle = step(7.0, 9.4, h[0]) * step(5.6, 4.6, h[1] - .10 * np.maximum(h[0] - 8, 0))
    point = step(1.75, 2.15, h[1])
    # down to the leg
    near_leg = step(96, 82, z + .25 * y * (y < 0)) * (1 - is_arm)
    knee = step(57.5, 44.5, z)
    ankle = step(13.5, 7.5, z)
    for n, k in trunk_.items(): add(n, k * (1 - is_arm) * (1 - is_shoulder) * (1 - near_leg))
    for n, own in (("L", left), ("R", 1 - left)):
        add(f"shoulder_{n}", is_shoulder * (1 - near_leg) * own)
        add(f"upper_arm_{n}", is_arm * (1 - elbow) * own)
        add(f"forearm_{n}", is_arm * elbow * (1 - wrist) * own)
        add(f"hand_{n}", is_arm * elbow * wrist * (1 - knuckle) * own)
        add(f"fingers_{n}", is_arm * elbow * wrist * knuckle * (1 - point) * own)
        add(f"pointer_{n}", is_arm * elbow * wrist * knuckle * point * own)
        add(f"thigh_{n}", near_leg * (1 - knee) * own)
        add(f"shin_{n}", near_leg * knee * (1 - ankle) * own)
        add(f"foot_{n}", near_leg * knee * ankle * own)
    order = np.argsort(out, 1)[:, :-4]
    np.put_along_axis(out, order, 0, 1)
    out[out < .01] = 0
    return out / out.sum(1, keepdims=True)

def bind(ob, rig, w):
    for i, n in enumerate(NAMES):
        g = ob.vertex_groups.new(name=n)
        for value in np.unique(np.round(w[:, i], 3)):
            if value > 0: g.add(np.flatnonzero(np.round(w[:, i], 3) == value).tolist(), float(value), "REPLACE")
    m = ob.modifiers.new("rig", "ARMATURE")
    m.object = rig
    ob.parent = rig
