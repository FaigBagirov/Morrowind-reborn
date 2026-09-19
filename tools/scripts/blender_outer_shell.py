"""Keep only the outer surface of a generated double-shell mesh (UDF output:
outer and inner skin joined at the rim). A face is outer if a ray from just
outside it, along its normal, escapes without hitting the mesh again; the
normal is flipped first when it points inward.

    blender -b --factory-startup --python blender_outer_shell.py -- <in.glb> <out.glb>
"""
import sys
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

src, dst = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(obj.data)
bm.faces.ensure_lookup_table()
tree = BVHTree.FromBMesh(bm)
size = max(obj.dimensions)
eps = size * 1e-4
dirs = []
keep = set()
for f in bm.faces:
    c, n = f.calc_center_median(), f.normal
    if n.length == 0:
        continue
    # escapes along +n or along -n: the escaping side is outside
    out_p = tree.ray_cast(c + n * eps, n, size * 3)[0] is None
    out_m = tree.ray_cast(c - n * eps, -n, size * 3)[0] is None
    if out_p or out_m:
        keep.add(f.index)
drop = [f for f in bm.faces if f.index not in keep]
print(f"FACES {len(bm.faces)} keep {len(keep)} drop {len(drop)}")
bmesh.ops.delete(bm, geom=drop, context="FACES")
# drop tiny islands left behind
bm.verts.ensure_lookup_table()
seen, islands = set(), []
for v in bm.verts:
    if v in seen: continue
    comp, stack = [], [v]; seen.add(v)
    while stack:
        x = stack.pop(); comp.append(x)
        for e in x.link_edges:
            w = e.other_vert(x)
            if w not in seen: seen.add(w); stack.append(w)
    islands.append(comp)
islands.sort(key=len, reverse=True)
small = [v for comp in islands[1:] if len(comp) < len(islands[0]) * 0.01 for v in comp]
bmesh.ops.delete(bm, geom=small, context="VERTS")
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
print(f"ISLANDS {[len(c) for c in islands[:6]]} removed_small_verts {len(small)} final_verts {len(bm.verts)}")
bm.to_mesh(obj.data); bm.free()
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=False)
print("DONE")
