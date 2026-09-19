"""Inspect a generated GLB in Blender, headless: size, loose parts, and a
turntable of Workbench renders with cavity shading, so plate edges read.

    D:\\Tools\\blender\\blender.exe -b --factory-startup --python blender_inspect.py -- <in.glb> <out_prefix>
"""
import sys, math
import bpy, bmesh
from mathutils import Vector

src, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    # loose parts by connectivity
    seen, parts = set(), []
    for v in bm.verts:
        if v.index in seen: continue
        stack, n = [v], 0
        seen.add(v.index)
        while stack:
            x = stack.pop(); n += 1
            for e in x.link_edges:
                w = e.other_vert(x)
                if w.index not in seen:
                    seen.add(w.index); stack.append(w)
        parts.append(n)
    parts.sort(reverse=True)
    dims = o.dimensions
    print(f"MESH {o.name}: verts {len(bm.verts)} faces {len(bm.faces)} dims {dims.x:.3f} {dims.y:.3f} {dims.z:.3f} parts {len(parts)} largest {parts[:5]}")
    bm.free()

# frame and render
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"; sh.color_type = "SINGLE"; sh.single_color = (0.62, 0.62, 0.64)
sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.cavity_ridge_factor = 1.5; sh.cavity_valley_factor = 1.5
scene.render.resolution_x = scene.render.resolution_y = 768
scene.world = bpy.data.worlds.new("w"); scene.world.color = (0.9, 0.9, 0.9)
mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
for o in objs:
    for c in o.bound_box:
        p = o.matrix_world @ Vector(c)
        mn = Vector(map(min, mn, p)); mx = Vector(map(max, mx, p))
ctr, r = (mn + mx) / 2, (mx - mn).length / 2
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = r * 2.1
for ang in (0, 45, 90, 180):
    a = math.radians(ang)
    # glTF import is Z-up in Blender; orbit around Z
    cam.location = ctr + Vector((math.sin(a), -math.cos(a), 0.15)) * r * 4
    d = ctr - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = f"{out}_{ang:03d}.png"
    bpy.ops.render.render(write_still=True)
print("DONE")
