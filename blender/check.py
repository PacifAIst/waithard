"""Tests the finished files: python blender/check.py. Says for each person what is wrong, or that nothing is."""
import io, json, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
import body, glb, moves, people, rig

OUT = HERE.parent / "web" / "models"
MOST = {"head": 40000, "torso": 24000, "legs": 16000, "person": 62000}
MEGABYTES, PIXELS = 3.6, 2048

def meshes(j, blob):
    for m in j["meshes"]:
        for p in m["primitives"]:
            a = {k: glb.array(j, blob, i) for k, i in p["attributes"].items()}
            yield m["name"], j["materials"][p["material"]], a, glb.array(j, blob, p["indices"]).reshape(-1, 3)

def person(name, bones):
    wrong = []
    file = OUT / f"{name}.glb"
    j, blob = glb.read(file)
    nodes = j["nodes"]
    skin = j["skins"][0]
    names = [nodes[i]["name"] for i in skin["joints"]]
    if sorted(names) != sorted(rig.NAMES): wrong.append(f"bones: {set(names) ^ set(rig.NAMES)}")
    back = glb.array(j, blob, skin["inverseBindMatrices"])
    size = next(n for n in nodes if n.get("name") == "rig").get("scale", [1])[0]
    mine = {n: back[i] * np.repeat([size, size, size, 1], 4) for i, n in enumerate(names)}       # without the size of the person
    same = [n for n in mine if n.split("_")[0] not in ("jaw", "eye", "lid", "brow")]                      # the face has its own places
    if bones and max(np.abs(mine[n] - bones[n]).max() for n in same) > 1e-4: wrong.append("the skeleton is not the one of the others")
    found = sorted(m["name"] for m in j["meshes"])
    if found != ["head_1", "legs_1", "torso_1"]: wrong.append(f"meshes {found}")
    count = {}
    for mesh, mat, a, f in meshes(j, blob):
        part = mesh.split("_")[0]
        count[part] = count.get(part, 0) + len(f)
        w = a["WEIGHTS_0"].astype(int)
        if (w.sum(1) != 255).any(): wrong.append(f"{mesh}: weights don't sum to one")
        if not np.isfinite(a["POSITION"]).all(): wrong.append(f"{mesh}: broken corners")
        if "hair" in mat["name"]: continue
        p, n = a["POSITION"], a["NORMAL"][:, :3] / 127
        face = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        size = np.linalg.norm(face, axis=1)
        same = (face * n[f].mean(1)).sum(1) > 0
        if size[~same].sum() > .01 * size.sum(): wrong.append(f"{mesh}: {100 * size[~same].sum() / size.sum():.1f}% of the surface looks inward")
    total = sum(count.values())
    for part, n in {**count, "person": total}.items():
        if n > MOST[part]: wrong.append(f"{part}: {n} triangles")
    for im in j["images"]:
        v = j["bufferViews"][im["bufferView"]]
        size = Image.open(io.BytesIO(blob[v["byteOffset"]:v["byteOffset"] + v["byteLength"]])).size
        if max(size) > PIXELS: wrong.append(f"picture {im['name']} {size}")
    big = file.stat().st_size / 1e6
    if big > MEGABYTES: wrong.append(f"{big:.1f} MB")
    holes, slide, deep = moving(name)
    wrong += holes
    if slide > .02: wrong.append(f"feet slide {slide * 100:.1f} cm in a step")
    if deep > .02: wrong.append(f"feet go {deep * 100:.1f} cm into the floor")
    print(f"{name:7} {total:6} triangles {big:.2f} MB  feet slide {slide * 100:.1f} cm, sink {deep * 100:.1f} cm  " + ("OK" if not wrong else "WRONG: " + "; ".join(wrong)), flush=True)
    return mine, not wrong

def moving(name):
    """Holes: whoever looks from outside must never see the inside of anything. And do the feet stay where they stand?"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(OUT / f"{name}.glb"))
    s = bpy.context.scene
    r = next(o for o in s.objects if o.type == "ARMATURE")
    k = r.scale[0]
    wrong, slide, deep = [], 0, 0
    obs = [o for o in s.objects if o.type == "MESH" and o.find_armature()]
    speed = dict(walk=moves.WALK, run=moves.RUN)
    r.animation_data_clear()
    moves.WIDE[0] = 12 if body.BODIES[name]["fat"] > .4 else 0
    for move, times in (("idle", (.1, .25)), ("walk", (0, .3)), ("run", (0, .3)), ("emote_point", (.4,)), ("emote_laugh", (.7,)), ("emote_come", (.27,)), ("emote_angry", (.3,)), ("emote_doze_on", (.2,))):
        make, frames = moves.MOVES[move]
        for t in r.animation_data.nla_tracks[:] if r.animation_data else []: r.animation_data.nla_tracks.remove(t)
        pose(r, make(0))
        for t in times:
            pose(r, make(t))
            v, f, _ = surface(obs, skip="hair")
            tree = BVHTree.FromPolygons(v.tolist(), f.tolist())
            normal = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
            inside = seen = 0
            for a in np.arange(0, 360, 30):
                for tilt in (-10, 12, 40):
                    way = np.array([np.sin(np.radians(a)) * np.cos(np.radians(tilt)), -np.cos(np.radians(a)) * np.cos(np.radians(tilt)), np.sin(np.radians(tilt))])
                    side = np.cross(way, [0, 0, 1]); side /= np.linalg.norm(side)
                    up = np.cross(side, way)
                    for x in np.arange(-.6, .6, .02):
                        for z in np.arange(-.98, .98, .02):
                            _, _, i, _ = tree.ray_cast(Vector(way * 3 + side * x + up * z + [0, 0, .9 * k]), Vector(-way), 6)
                            if i is None: continue
                            seen += 1
                            inside += (normal[i] @ way) < 0
            most = (.002 if move in ("idle", "walk", "run") else .015) * seen                           # a raised arm folds the cloth below it
            if inside > most: wrong.append(f"{move} at {t}: {100 * inside / seen:.2f}% of what one sees is an inside")
        if move not in speed: continue
        last = None
        for i in range(frames + 1):
            pose(r, make((i / frames) % 1))
            v, _, foot = surface(obs, part="legs")
            deep = max(deep, -v[:, 2].min())
            if last is not None:
                step = v[:, 1] - last[:, 1] - speed[move] * k / moves.FPS             # the floor passes with this speed
                both = (v[:, 2] < .006) & (last[:, 2] < .006)
                if both.sum() > 8: slide = max(slide, abs(np.median(step[both])) * 1.0)
            last = v
    return wrong, slide, deep

def pose(r, p):
    from mathutils import Matrix
    rest = {b.name: b.matrix_local.to_3x3() for b in r.data.bones}
    for b in r.pose.bones:
        n, up = b.name, moves.UP[b.name]
        # the importer turns the bones, so the turn is given from the person's own directions
        above = Matrix.Identity(3) if up is None else Matrix(p.r[up].tolist())
        local = above.inverted() @ Matrix(p.r[n].tolist())
        b.rotation_mode = "QUATERNION"
        b.rotation_quaternion = (rest[n].inverted() @ local @ rest[n]).to_quaternion()
        b.location = rest[n].inverted() @ Vector((p.at[n] - moves.P[n]).tolist()) if n == "hips" else (0, 0, 0)
    bpy.context.view_layer.update()

def surface(obs, skip=None, part=None):
    d = bpy.context.evaluated_depsgraph_get()
    V, F, n = [], [], 0
    for o in obs:
        if part and not o.name.startswith(part): continue
        e = o.evaluated_get(d)
        me = e.to_mesh()
        v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v)
        m = np.array(o.matrix_world)
        v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        f = np.empty(len(me.polygons) * 3, "i"); me.polygons.foreach_get("vertices", f)
        kind = np.empty(len(me.polygons), "i"); me.polygons.foreach_get("material_index", kind)
        hair = [i for i, s in enumerate(o.material_slots) if skip and skip in s.material.name]
        f = f.reshape(-1, 3)[~np.isin(kind, hair)]
        V.append(v); F.append(f + n); n += len(v)
        e.to_mesh_clear()
    return np.concatenate(V), np.concatenate(F), None

if __name__ == "__main__":
    ask = sys.argv[1:] or list(people.PEOPLE)
    bones, good = None, True
    for n in ask:
        mine, ok = person(n, bones)
        bones, good = bones or mine, good and ok
    print("all right" if good else "not yet right")
    sys.exit(not good)
