"""The portraits for the cards: python blender/faces.py manolo …, after build.py"""
import math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy, numpy as np
from mathutils import Vector
from PIL import Image
import moves, people

def lamp(at, to, power, size, color):
    d = bpy.data.lights.new("lamp", "AREA")
    d.energy, d.size, d.color = power, size, color
    o = bpy.data.objects.new("lamp", d)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)

def portrait(name):
    bpy.ops.wm.open_mainfile(filepath=str(HERE.parent / "build" / f"{name}.blend"))
    s = bpy.context.scene
    r = next(o for o in s.objects if o.type == "ARMATURE")
    moves.keys(r, "idle", *moves.MOVES["idle"])
    s.frame_set(105)                                                     # looks straight ahead here
    k = r.scale[0]
    eye = r.matrix_world @ r.pose.bones["head"].matrix @ r.data.bones["head"].matrix_local.inverted() @ Vector((0, -.08, 1.665))
    at = eye + Vector((0, 0, -.035 * k))
    lamp(at + Vector((-.75, -1.0, .75)), at, 26, .45, (1, .80, .58))                # the lamp of the cabin
    lamp(at + Vector((.9, -.9, .0)), at, 6, .8, (.60, .74, 1))
    lamp(at + Vector((.75, 1.0, .7)), at, 34, .4, (.70, .82, 1))                    # cold light through the boards
    s.world = bpy.data.worlds.new("dark")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.020, .016, .013, 1)
    c = bpy.data.cameras.new("c")
    c.lens, c.sensor_width = 85, 36
    o = bpy.data.objects.new("c", c)
    turn = math.radians(14 if name in ("manolo", "teo", "elena", "ye") else -14)
    away = 1.0 * k
    o.location = at + Vector((math.sin(turn) * away, -math.cos(turn) * away, .02))
    o.rotation_euler = (at - o.location).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)
    s.camera = o
    g = s.render
    g.engine, g.resolution_x, g.resolution_y = "CYCLES", 512, 512
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 64, True, 4
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    file = HERE.parent / "build" / f"{name}_face.png"
    g.filepath = str(file)
    bpy.ops.render.render(write_still=True)
    out = HERE.parent / "web" / "models" / "faces"
    out.mkdir(parents=True, exist_ok=True)
    Image.open(file).convert("RGB").save(out / f"{name}.webp", quality=86, method=6)
    print(name, "portrait")

if __name__ == "__main__":
    for n in sys.argv[1:] or people.PEOPLE: portrait(n)
