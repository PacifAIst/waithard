"""Small pictures of the items, for the slot on the screen: python blender/icons.py, after build.py items."""
import math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy
from mathutils import Matrix, Vector
from PIL import Image

OUT, WORK = HERE.parent / "web" / "models" / "items", HERE.parent / "build"
SIZE = 192
VIEW = {"snowball": (12, 16, 13.5), "basketball": (24, 18, 27.5), "sweep": (14, 34, 33), "hatch_point": (-22, 8, 25.5), "shotgun": (18, 14, 53)}          # turned, seen from above, how many centimetres fit

def lamp(at, power, size, color):
    d = bpy.data.lights.new("l", "AREA"); d.energy, d.size, d.color = power, size, color
    o = bpy.data.objects.new("l", d); o.location = at; o.rotation_euler = (-Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (yaw, pitch, wide) in VIEW.items():
        bpy.ops.wm.open_mainfile(filepath=str(WORK / "items.blend"))
        s = bpy.context.scene
        for o in list(s.objects):
            if o.name != name: bpy.data.objects.remove(o)
        o = s.objects[name]
        c = [o.matrix_world @ Vector(b) for b in o.bound_box]
        mid = sum(c, Vector()) / 8
        turn = Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(yaw), 4, "Z")
        if name == "shotgun": turn = Matrix.Rotation(math.radians(-38), 4, "Y") @ turn
        o.matrix_world = turn @ Matrix.Translation(-mid) @ o.matrix_world
        k = wide * .01
        lamp((-.9 * k, -1.5 * k, 1.5 * k), 34 * k * k, .8 * k, (1, .80, .58)); lamp((1.6 * k, .7 * k, .9 * k), 40 * k * k, .5 * k, (.60, .78, 1)); lamp((-1.3 * k, .9 * k, .2 * k), 22 * k * k, .5 * k, (1, .62, .32))
        s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True; s.world.node_tree.nodes["Background"].inputs[0].default_value = (.12, .10, .09, 1)
        d = bpy.data.cameras.new("c"); d.type, d.ortho_scale = "ORTHO", k; cam = bpy.data.objects.new("c", d)
        cam.location, cam.rotation_euler = (0, -2, 0), (math.pi / 2, 0, 0); s.collection.objects.link(cam); s.camera = cam
        r = s.render; r.engine, s.cycles.samples, s.cycles.use_denoising = "CYCLES", 48, True
        r.film_transparent, r.resolution_x, r.resolution_y, r.filepath = True, SIZE, SIZE, str(WORK / f"icon_{name}.png")
        s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in [l.name for l in s.view_settings.bl_rna.properties["look"].enum_items] else "None"
        bpy.ops.render.render(write_still=True)
        Image.open(r.filepath).save(OUT / f"{name}.webp", quality=88, method=6)
        print(name, (OUT / f"{name}.webp").stat().st_size, "bytes", flush=True)
