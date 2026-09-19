"""Scale the fine relief of a generated mesh (plate steps, chamfers, seams)
without changing its overall form, and render the variants side by side.

Base form = Taubin-smoothed copy (no shrinkage). Relief = mesh - base.
Variant k = base + k * relief.

    blender -b --factory-startup --python blender_relief.py -- <in.glb> <out_prefix> <angles> <k1,k2,...> [iters]
"""
import sys, math
import numpy as np
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src, out = args[0], args[1]
angles = [float(a) for a in args[2].split(",")]
ks = [float(k) for k in args[3].split(",")]
iters = int(args[4]) if len(args) > 4 else 150

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = obj.data
n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
ed = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
a, b = np.concatenate([ed[:, 0], ed[:, 1]]), np.concatenate([ed[:, 1], ed[:, 0]])
deg = np.bincount(a, minlength=n).astype(np.float64); deg[deg == 0] = 1

def lap(x):
    s = np.stack([np.bincount(a, weights=x[b, i], minlength=n) for i in range(3)], 1)
    return s / deg[:, None] - x

base = co.copy()
for _ in range(iters):
    base += 0.5 * lap(base)
    base -= 0.53 * lap(base)
relief = co - base
# only the component along the base surface's normal is relief; the rest is
# the smoothing's tangential drift and must be left alone, or the scaled
# variants crumple
me.vertices.foreach_set("co", base.ravel()); me.update()
nb = np.empty(n * 3); me.vertices.foreach_get("normal", nb); nb = nb.reshape(n, 3)
h = (relief * nb).sum(1)
me.vertices.foreach_set("co", co.ravel()); me.update()
print(f"RELIEF mean {np.linalg.norm(relief, axis=1).mean():.5f} p99 {np.percentile(np.linalg.norm(relief, axis=1), 99):.5f} size {np.ptp(co, 0)}")

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"; sh.color_type = "SINGLE"; sh.single_color = (0.62, 0.62, 0.64)
sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.cavity_ridge_factor = 1.5; sh.cavity_valley_factor = 1.5
scene.render.resolution_x = scene.render.resolution_y = 640
scene.world = bpy.data.worlds.new("w"); scene.world.color = (0.85, 0.85, 0.85)
ctr = Vector(co.mean(0)); r = float(np.linalg.norm(np.ptp(co, 0))) / 2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = float(np.ptp(co, 0).max()) * 1.2
for k in ks:
    me.vertices.foreach_set("co", (co - (1 - k) * h[:, None] * nb).ravel()); me.update()
    for ang in angles:
        t = math.radians(ang)
        cam.location = ctr + Vector((math.sin(t), -math.cos(t), 0.15)) * r * 4
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{out}_k{int(k * 100):03d}_a{int(ang):03d}.png"
        bpy.ops.render.render(write_still=True)
print("DONE")
