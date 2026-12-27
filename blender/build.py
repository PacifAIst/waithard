"""Makes the game's files: python blender/build.py manolo naoto …, or `people` for all eight, `moves`, `cabin`, `hatch`, `locker`, `sign`, `items`, `archon`."""
import os, pathlib, sys, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy, numpy as np
from PIL import Image
from clay import *
import bake, body, clothes, glb, hair, people, rig

OUT, WORK = HERE.parent / "web" / "models", HERE.parent / "build"
SIZE = {"head": 2048, "torso": 2048, "legs": 1024}
if os.environ.get("QUICK"): SIZE = dict.fromkeys(SIZE, 1024)                      # for a first look

def head_pieces(name, w=None):
    w = w or people.PEOPLE[name]
    k = body.head_size(w)
    local = lambda p: [(p[i] - body.HEAD[i]) / k for i in range(3)]
    low, high = np.array([-12.5, -13.5, -22.5]) * k + body.HEAD, np.array([12.5, 14.5, 14.5]) * k + body.HEAD
    face = clothes.Piece("head", lambda p: people.head(local(p), w) * k, (low, high), .115, 10000,
                         (lambda p: people.skin(local(p), w), lambda p: .010 * clouds(p[0] * 5, p[1] * 5, p[2] * 5, 3, 3) + .006 * cloud(p[0] * 14, p[1] * 14, p[2] * 14, 6)))
    eye_ = np.array([a[0] for a in people.place(people.EYE, w)])
    def eye(p):
        q = local(p)
        d = np.stack([np.abs(q[0]) - eye_[0], q[1] - eye_[1], q[2] - eye_[2]], 1) / (people.EYE_R * w["eyes"])
        g = np.array([.02, 1, 0]) / np.linalg.norm([.02, 1, 0])
        a = np.degrees(np.arccos(np.clip(d @ g, -1, 1)))
        a = a * (1 if w["size"] == 1 else .89)                                # women have a larger iris here
        turn = np.arctan2(d[:, 2], d[:, 0])
        fibre = clouds(np.cos(turn) * 9, np.sin(turn) * 9 + a * .10, 0 * a, 3, 4)
        c = np.array([.60, .53, .47]) * (1 - .22 * np.clip(a / 60, 0, 1))[:, None]
        c = c * (1 - np.outer((.35 + .45 * min(w["bags"], 1.2)) * step(.25, .5, cloud(np.cos(turn) * 7, np.sin(turn) * 7, a * .06, 8)) * step(30, 60, a), [.1, .8, .8]))
        k_ = step(27.5, 25.5, a)[:, None]
        c = c * (1 - k_) + np.array(w["iris"]) * ((.55 + 1.1 * step(26, 12, a)) * (1 + .4 * fibre))[:, None] * k_
        c = c * (1 - .8 * bell(a - 26.3, 1.8))[:, None] * (1 - step(12, 10.5, a))[:, None]
        return c, np.full(len(a), .07)
    at = eye_ * k + body.HEAD
    ball_ = clothes.Piece("head", lambda p: ball(p, at, people.EYE_R * w["eyes"] * k), (at - 2, at + 2), .12, 420, (eye, lambda p: 0 * p[0]), True, rigid=True)
    face.sheet, ball_.sheet, ball_.scale = "one", "disc", 1.8
    face.bone, ball_.bone = "face", "eye"
    out = [face, ball_]
    mid = np.array([a[0] for a in people.place((0, 6.5, -7.5), w)]) * k + body.HEAD
    for upper in (True, False):
        def look(p, upper=upper):
            d, gap = people.teeth(local(p), w, upper)
            c = np.array([.46, .37, .23]) * (1 - .55 * step(.68, 1, gap))[:, None] * (1 + .35 * cloud(p[0] * 1.9, p[1] * 1.9, p[2] * .8, 7))[:, None]
            z = people.bend(local(p), w)[2]
            gum = step(-6.75, -6.45, z) if upper else step(-8.35, -8.65, z)
            c = c * (1 - gum[:, None]) + np.array([.17, .035, .028]) * gum[:, None]
            return c, np.full(len(d), .60)
        t = clothes.Piece("head", lambda p, upper=upper: people.teeth(local(p), w, upper)[0] * k, (mid - [4.2, 4.0, 2.6], mid + [4.2, 4.0, 2.6]), .10, 520, (look, lambda p: 0 * p[0]))
        t.bone, t.scale = "head" if upper else "jaw", .9
        out.append(t)
    return out

def keep_face(p, w, size):
    x, y, z = people.bend([(p[i] - body.HEAD[i]) / size for i in range(3)], w)
    x = np.abs(x)
    k = np.maximum.reduce([bell(ball([x, y, z], (3.3, 7.8, 0), 0), 2.6), .9 * bell(ball([x, y, z], (1.4, 9.2, -7.2), 0), 2.6), .8 * bell(ball([x, y, z], (.8, 10.5, -4), 0), 2.4), .5 * bell(ball([x, y, z], (8, 0, -1), 0), 3.2)])
    return .12 + .88 * k

def shade(dark, shine, part):
    """Dark corners, painted into the colour. Gentle in the face, or bags under the eyes look like glasses from afar. Eyeballs stay clear."""
    if part != "head": return .42 + .58 * dark ** .8
    return np.where(shine < .12, 1, .62 + .38 * dark ** .8)

def picture(pic, file, quality):
    pic = (np.clip(pic, 0, 1) * 255 + .5).astype(np.uint8)[::-1]
    Image.fromarray(pic).save(file, quality=quality, method=5)
    im = bpy.data.images.load(str(file))
    return im

def occlusion_node():
    g = bpy.data.node_groups.get("glTF Material Output")
    if not g:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        g.nodes.new("NodeGroupInput")
    return g

def material(name, color, bump=None, orm=None, see=False, rough=.55):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF")
    def tex(im, data):
        t = N.new("ShaderNodeTexImage")
        t.image = im
        if data: im.colorspace_settings.name = "Non-Color"
        return t
    t = tex(color, False)
    L.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if see:
        b.inputs["Specular IOR Level"].default_value = .22
        cut_ = N.new("ShaderNodeMath")                       # the exporter reads this as alpha cut at 0.4
        cut_.operation = "GREATER_THAN"
        cut_.inputs[1].default_value = .40
        L.new(t.outputs["Alpha"], cut_.inputs[0])
        L.new(cut_.outputs[0], b.inputs["Alpha"])
    m.use_backface_culling = not see
    if bump:
        n = N.new("ShaderNodeNormalMap")
        L.new(tex(bump, True).outputs["Color"], n.inputs["Color"])
        L.new(n.outputs[0], b.inputs["Normal"])
    if orm:
        s = N.new("ShaderNodeSeparateColor")
        L.new(tex(orm, True).outputs["Color"], s.inputs[0])
        L.new(s.outputs["Green"], b.inputs["Roughness"])
        o = N.new("ShaderNodeGroup")
        o.node_tree = occlusion_node()
        L.new(s.outputs["Red"], o.inputs[0])
    return m

def mirrored(ob, n):
    """The other hand, shoe or eye, with the same place in the picture."""
    me = ob.data
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v)
    f = np.empty(len(me.loops), "i"); me.loops.foreach_get("vertex_index", f)
    u = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", u)
    new = bpy.data.meshes.new("mirror")
    new.from_pydata((v.reshape(-1, 3) * [-1, 1, 1]).tolist(), [], f.reshape(-1, 3)[:, ::-1].tolist())
    new.uv_layers.new(name="uv").data.foreach_set("uv", u.reshape(-1, 3, 2)[:, ::-1].ravel())
    out = bpy.data.objects.new("mirror", new)
    bpy.context.scene.collection.objects.link(out)
    return out, n * [-1, 1, 1]

def soft(ob, n):
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    ob.data.normals_split_custom_set_from_vertices(n.tolist())

def person(name, pieces=None, parts=("head", "torso", "legs"), suffix="1", w=None):
    start = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    w, b = w or people.PEOPLE[name], body.BODIES[name]
    WORK.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    skeleton = rig.skeleton(w=w)
    pieces = (head_pieces(name) + clothes.dress(name)) if pieces is None else pieces
    done, report = {}, {}
    made = {}
    for part in parts:
        mine = [p for p in pieces if p.part == part]
        obs = [bake.thin(p, (lambda q: keep_face(q, w, body.head_size(w))) if i == 0 and part == "head" else None, [o for o in mine if o is not p] if part != "head" else []) for i, p in enumerate(mine)]
        bake.unfold(obs, mine)
        for ob, p in zip(obs, mine): soft(ob, bake.normals_from(ob, p))
        made[part] = (mine, obs)
    print(name, "meshes", round(time.time() - start), "s", flush=True)
    pics = {}
    for part, (mine, obs) in made.items():
        size = SIZE[part]
        color, bump, shine, seen = np.zeros((size * size, 3), "f"), np.tile(np.array([0, 0, 1], "f"), (size * size, 1)), np.full(size * size, .8, "f"), np.zeros(size * size, bool)
        for ob, p in zip(obs, mine): seen[bake.paint(ob, p, size, color, bump, shine)] = True
        pics[part] = [a.reshape(size, size, -1) for a in (color, bump, shine)] + [seen.reshape(size, size)]
        print(name, part, "painted", round(time.time() - start), "s", flush=True)
    whole = {}
    for part, (mine, obs) in made.items():                     # one mesh for each part, with its weights
        everything = []
        for ob, p in zip(obs, mine):
            n = bake.normals_from(ob, p)
            twins = [(ob, n)] + ([mirrored(ob, n)] if p.mirror else [])
            for o, m in twins:
                if o is not ob: soft(o, m)
                v = bake.corners(o)
                weights = rig.weights(v, b, getattr(p, "skirt", False))
                if p.rigid: weights[:] = rig.weights(v.mean(0, keepdims=True), b)
                bone = getattr(p, "bone", None)
                if bone == "face": weights = rig.face(v, w, weights)
                elif bone:
                    weights[:] = 0
                    weights[:, rig.NAMES.index(bone + ("" if bone in ("head", "jaw", "hips") else "_L" if v[:, 0].mean() > 0 else "_R"))] = 1
                rig.bind(o, skeleton, weights)
                everything.append(o)
        bpy.ops.object.select_all(action="DESELECT")
        for o in everything: o.select_set(True)
        bpy.context.view_layer.objects.active = everything[0]
        bpy.ops.object.join()
        whole[part] = bpy.context.view_layer.objects.active
        whole[part].name = whole[part].data.name = f"{part}_{suffix}"
    for part, dark in zip(whole, bake.dark_corners([whole[p] for p in whole], 1024)):
        color, bump, shine, seen = pics[part]
        size = SIZE[part]
        big = np.repeat(np.repeat(dark, size // 1024, 0), size // 1024, 1)[..., None]
        color = bake.bleed(color * shade(big, shine, part), seen)
        bump, shine = bake.bleed(bump, seen), bake.bleed(shine, seen)
        half = lambda a: (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4 if size == 2048 else a
        orm = np.dstack([dark, half(shine)[..., 0], 0 * dark])
        b2 = bump if part == "head" else half(bump)
        b2 = b2 / np.linalg.norm(b2, axis=2, keepdims=True)
        file = WORK / f"{name}_{part}_{suffix}"
        m = material(f"{name}_{part}_{suffix}", picture(bake.screen(color), f"{file}_color.webp", 82), picture(b2 * .5 + .5, f"{file}_bump.webp", 78), picture(orm, f"{file}_shine.webp", 80))
        whole[part].data.materials.clear()
        whole[part].data.materials.append(m)
    if "head" in whole: whole["head"] = add_hair(name, w, b, whole["head"], skeleton, suffix)
    skeleton.scale = [b["tall"]] * 3
    skeleton["person"] = name
    for part, ob in whole.items(): report[part] = len(ob.data.polygons)
    print(name, "triangles", report, "sum", sum(report.values()), round(time.time() - start), "s", flush=True)
    return skeleton, whole

def add_hair(name, w, b, head, skeleton, suffix):
    k = body.head_size(w)
    pic, see = hair.strands()
    away = lambda p: (body.trunk([p[i] * k + body.HEAD[i] for i in range(3)], b) - 1.9) / k
    v, f, uv, n = hair.grow(w, away)
    c = np.array(w["hair"])
    img = pic[..., :1] * (c * 1.25 * (1 - pic[..., 1:]) + .20 * pic[..., 1:])
    if w.get("brow_hair") is not None:                           # dyed hair: brows and lashes have a strip of their own
        n8 = img.shape[1] // 8
        img[:, 3 * n8:4 * n8] = pic[:, 3 * n8:4 * n8, :1] * np.array(w["brow_hair"]) * 1.25
    im = picture(np.dstack([bake.screen(img), see])[::1], WORK / f"{name}_hair_{suffix}.webp", 84)
    v = v * k + body.HEAD
    ob = bake._object("hair", v, f)
    order = np.empty(len(ob.data.loops), "i"); ob.data.loops.foreach_get("vertex_index", order)
    ob.data.uv_layers.new(name="uv").data.foreach_set("uv", uv[order].ravel())
    soft(ob, n * [1, -1, 1])
    m = ob.modifiers.new("t", "TRIANGULATE"); m.keep_custom_normals = True if hasattr(m, "keep_custom_normals") else False
    bake._only(ob); bpy.ops.object.modifier_apply(modifier="t")
    ob.data.materials.append(material(f"{name}_hair_{suffix}", im, see=True, rough=.62))
    weights = np.zeros((len(v), len(rig.NAMES)))
    z = v[:, 2] - .3 * np.minimum(v[:, 1] + 8, 0) * 0
    stay = np.interp(z, (136, 158), (0, 1))                                      # long hair lies on the shoulders while the head turns
    for n, k_ in (("head", stay), ("chest", 1 - stay)): weights[:, rig.NAMES.index(n)] = k_
    part = np.r_[np.arange(0, hair.grow.beard), np.arange(hair.grow.face, len(v))]
    weights[part] = 0
    weights[part, rig.NAMES.index("head")] = 1
    weights[part] = rig.face(v[part], w, weights[part])
    rig.bind(ob, skeleton, weights)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True); head.select_set(True)
    bpy.context.view_layer.objects.active = head
    bpy.ops.object.join()
    return head

def export(file, **more):
    bpy.ops.export_scene.gltf(filepath=str(file), export_format="GLB", export_image_format="AUTO", export_yup=True, export_skins=True, export_def_bones=False,
                              export_morph=False, export_extras=True, export_apply=False, **{**dict(export_animations=False), **more})
    glb.small(file)
    print(pathlib.Path(file).name, round(pathlib.Path(file).stat().st_size / 1e6, 2), "MB", flush=True)

if __name__ == "__main__":
    ask = sys.argv[1:] or ["people", "moves"]
    if "people" in ask: ask = list(people.PEOPLE) + [a for a in ask if a != "people"]
    for name in ask:
        if name == "moves":
            import moves
            moves.build(OUT / "moves.glb")
        elif name == "archon":
            import archon
            archon.build()
            export(OUT / "archon.glb", export_texcoords=False, export_materials="NONE")
        elif name in ("hatch", "locker", "sign", "items"):
            import cabin
            cabin.alone(name)
        elif name == "cabin":                                                  # with its light, about 10 minutes
            import cabin
            cabin.walls(); cabin.make(); cabin.light("QUICK" in os.environ); cabin.export()
        else:
            person(name)
            bpy.ops.wm.save_as_mainfile(filepath=str(WORK / f"{name}.blend"), compress=True)
            export(OUT / f"{name}.glb")
