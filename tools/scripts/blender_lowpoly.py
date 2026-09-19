"""Game mesh from a generated high-poly GLB, headless:

1. orient: principal horizontal axis -> Y (front-back), face towards -Y
   (flipped with --flip if the check render shows the back);
2. low-poly by collapse decimation to --faces triangles;
3. UV by Smart UV Project;
4. bake tangent-space normals and ambient occlusion high -> low (Cycles, CPU);
5. export the low-poly as OBJ plus the two PNGs, and a front/side check render.

    blender -b --factory-startup --python blender_lowpoly.py -- <in.glb> <out_dir> [--faces 5000] [--size 1024] [--flip]
"""
import sys, os, math
import numpy as np
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, outd = argv[0], argv[1]
faces = int(argv[argv.index("--faces") + 1]) if "--faces" in argv else 5000
size = int(argv[argv.index("--size") + 1]) if "--size" in argv else 1024
flip = "--flip" in argv
os.makedirs(outd, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
high = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
high.name = "high"
bpy.context.view_layer.objects.active = high
high.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# 1. orient
me = high.data
n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
xy = co[:, :2] - co[:, :2].mean(0)
w, v = np.linalg.eigh(xy.T @ xy)
ax = v[:, np.argmax(w)]                      # long horizontal axis
ang = math.atan2(ax[0], ax[1])               # rotate it onto +Y
R = Matrix.Rotation(ang, 4, "Z")
if flip:
    R = Matrix.Rotation(math.pi, 4, "Z") @ R
me.transform(R)
co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(n, 3)
ctr = (co.min(0) + co.max(0)) / 2
me.transform(Matrix.Translation(Vector((-ctr[0], -ctr[1], -co[:, 2].min()))))
me.update()
print(f"ORIENT rotated {math.degrees(ang):.1f} deg flip {flip}")

# 2. low-poly copy
low = high.copy(); low.data = high.data.copy(); low.name = "low"
bpy.context.scene.collection.objects.link(low)
tri = sum(len(p.vertices) - 2 for p in high.data.polygons)
mod = low.modifiers.new("dec", "DECIMATE"); mod.ratio = faces / tri
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = low; low.select_set(True)
bpy.ops.object.modifier_apply(modifier="dec")
bpy.ops.object.shade_smooth()
print(f"LOW verts {len(low.data.vertices)} faces {len(low.data.polygons)} from {tri}")

# 3. UV
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.008)
bpy.ops.object.mode_set(mode="OBJECT")

# 4. bake
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 32
mat = bpy.data.materials.new("bake"); mat.use_nodes = True
low.data.materials.clear(); low.data.materials.append(mat)
nodes = mat.node_tree.nodes
tex = nodes.new("ShaderNodeTexImage"); nodes.active = tex
dim = max(high.dimensions)

def bake(kind, name, colorspace):
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=False)
    img.colorspace_settings.name = colorspace
    tex.image = img
    bpy.ops.object.select_all(action="DESELECT")
    high.select_set(kind == "NORMAL"); low.select_set(True)
    bpy.context.view_layer.objects.active = low
    bpy.ops.object.bake(type=kind, use_selected_to_active=(kind == "NORMAL"),
                        cage_extrusion=dim * 0.012, max_ray_distance=dim * 0.03,
                        margin=8, normal_space="TANGENT")
    img.filepath_raw = os.path.join(outd, name + ".png"); img.file_format = "PNG"; img.save()
    print(f"BAKED {name}")

bake("NORMAL", "helm_n", "Non-Color")
# AO on the high mesh, transferred: bake AO of the low itself (cheap, reads the big shapes)
high.hide_render = True
bake("AO", "helm_ao", "Non-Color")
high.hide_render = False

# 5. export
bpy.ops.object.select_all(action="DESELECT")
low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.wm.obj_export(filepath=os.path.join(outd, "helm_low.obj"), export_selected_objects=True,
                      export_uv=True, export_normals=True, export_materials=False,
                      forward_axis="Y", up_axis="Z")

# check renders: low-poly, workbench, front (-Y) and side (+X)
scene.render.engine = "BLENDER_WORKBENCH"
high.hide_render = True
sh = scene.display.shading; sh.light = "STUDIO"; sh.show_cavity = True
scene.render.resolution_x = scene.render.resolution_y = 512
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = dim * 1.3
c = Vector((0, 0, low.dimensions.z / 2))
for tag, d in (("front", Vector((0, -1, 0))), ("side", Vector((1, 0, 0)))):
    cam.location = c + d * dim * 3
    cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(outd, f"check_{tag}.png")
    bpy.ops.render.render(write_still=True)
print("DONE")
