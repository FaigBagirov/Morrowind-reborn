"""Taper the free edges of plates: smooth only in a narrow band around sharp
steps, so a plate thins out towards the line where it ends, and the overall
form (brow, cheeks, jaw) is left untouched. Faig's trick with Gemini, in 3D.

Steps are found as vertices with a large umbrella Laplacian (sharp local
curvature), then dilated by `rings`. Inside the band the mesh is Taubin-
smoothed `iters` times, weight falling to zero at the band's edge.

    blender -b --factory-startup --python blender_taper.py -- <in.glb> <out_prefix> <angles> <rings1,rings2,...> [pct] [iters] [save.glb]
"""
import sys, math
import numpy as np
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src, out = args[0], args[1]
angles = [float(a) for a in args[2].split(",")]
ringset = [int(r) for r in args[3].split(",")]
pct = float(args[4]) if len(args) > 4 else 90
iters = int(args[5]) if len(args) > 5 else 40
save = args[6] if len(args) > 6 else ""

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = obj.data
n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
ed = np.empty(len(me.edges) * 2, dtype=np.int64); me.edges.foreach_get("vertices", ed); ed = ed.reshape(-1, 2)
a, b = np.concatenate([ed[:, 0], ed[:, 1]]), np.concatenate([ed[:, 1], ed[:, 0]])
deg = np.bincount(a, minlength=n).astype(np.float64); deg[deg == 0] = 1
elen = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1).mean()

def lap(x):
    s = np.stack([np.bincount(a, weights=x[b, i], minlength=n) for i in range(3)], 1)
    return s / deg[:, None] - x

curv = np.linalg.norm(lap(co), axis=1) / elen
seed = curv > np.percentile(curv, pct)
print(f"EDGE_LEN {elen:.5f} seed {seed.sum()} of {n}")

def dilate(m, k):
    d = m.astype(np.float64)
    for _ in range(k):
        d = np.maximum(d, np.bincount(a, weights=d[b], minlength=n) > 0)
    return d > 0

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

def render(tag):
    for ang in angles:
        t = math.radians(ang)
        cam.location = ctr + Vector((math.sin(t), -math.cos(t), 0.15)) * r * 4
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = f"{out}_{tag}_a{int(ang):03d}.png"
        bpy.ops.render.render(write_still=True)

render("r00")
for rings in ringset:
    band = dilate(seed, rings)
    # weight: 1 in the core, fading over the outer third of the band
    w = np.zeros(n); inner = dilate(seed, max(1, rings * 2 // 3)); w[band] = 0.5; w[inner] = 1.0
    x = co.copy()
    for _ in range(iters):
        x += (0.5 * w)[:, None] * lap(x)
        x -= (0.53 * w)[:, None] * lap(x)
    me.vertices.foreach_set("co", x.ravel()); me.update()
    print(f"RINGS {rings} band {band.sum()} moved_mean {np.linalg.norm(x - co, axis=1)[band].mean():.5f}")
    render(f"r{rings:02d}")
    if save and rings == ringset[-1]:
        bpy.ops.export_scene.gltf(filepath=save, export_format="GLB")
print("DONE")
