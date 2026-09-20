"""Make the plates read sharp at the game budget, in the live Blender bridge.

The chain, in the order that matters: sharpen first, cut the polygon count
second, bevel the creases last.

    limited dissolve (soft joins become flat faces) -> decimate to the game
    budget -> drop the inner wall and cap the neck -> bevel by angle with
    hardened normals -> weighted normals -> smooth shading

Two things measured here on 2026-09-20, both worth keeping:
- `bpy.ops.object.modifier_apply` fails inside the bridge ("context is
  incorrect"), so modifiers are baked through the depsgraph instead, which
  needs no context at all;
- a decimated helm that looks like shattered glass is usually **flat shaded**,
  not broken. Set `use_smooth` before believing a render.

Parameters come from G["sharp"], all optional: faces, dissolve, bevel_angle,
bevel_width (fraction of the longest side), smooth, skip_bevel.
"""
import bpy, bmesh
import numpy as np
from mathutils import Vector

p = G.get("sharp", {})                                        # noqa: F821
faces = int(p.get("faces", 5000))
dissolve = float(p.get("dissolve", 4.0))
bevel_angle = float(p.get("bevel_angle", 30.0))
bevel_width = float(p.get("bevel_width", 0.0015))
smooth = float(p.get("smooth", 30.0))
skip_bevel = bool(p.get("skip_bevel", False))

obj = bpy.context.view_layer.objects.active or [o for o in bpy.data.objects if o.type == "MESH"][0]
size = max(obj.dimensions)


def bake(o):
    """Apply every modifier without an operator: the bridge has no context."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    old = o.data; o.data = me
    bpy.data.meshes.remove(old)


# 1. flat-ish joins become flat faces
bm = bmesh.new(); bm.from_mesh(obj.data)
# No welding here. Merging by distance joins the two walls of the shell where
# they nearly touch, and the inner-wall test below then misreads three quarters
# of the mesh as inner and eats the helm (measured 2026-09-20: 6112 of 7966
# faces dropped, against 2676 of 5000 without the weld).
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
if dissolve > 0:
    bmesh.ops.dissolve_limit(bm, angle_limit=np.radians(dissolve),
                             verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
before = len(bm.faces)
bm.to_mesh(obj.data); bm.free(); obj.data.update()

# 2. game budget
m = obj.modifiers.new("dec", "DECIMATE")
m.ratio = min(1.0, faces / max(len(obj.data.polygons), 1))
bake(obj)

# 3. the shell is double: drop the inward-facing wall, cap the neck
bm = bmesh.new(); bm.from_mesh(obj.data)
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
cen = Vector(np.array([v.co[:] for v in bm.verts]).mean(0).tolist())
inner = [f for f in bm.faces if f.normal.dot(f.calc_center_median() - cen) < 0]
bmesh.ops.delete(bm, geom=inner, context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
holes = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
dropped, filled = len(inner), len(holes["faces"])
bm.to_mesh(obj.data); bm.free(); obj.data.update()

# 4. crease the plate edges
if not skip_bevel:
    for poly in obj.data.polygons:
        poly.use_smooth = True
    b = obj.modifiers.new("bev", "BEVEL")
    b.limit_method = "ANGLE"; b.angle_limit = np.radians(bevel_angle)
    b.width = size * bevel_width; b.segments = 2; b.harden_normals = True
    w = obj.modifiers.new("wn", "WEIGHTED_NORMAL"); w.keep_sharp = True
    bake(obj)

for poly in obj.data.polygons:
    poly.use_smooth = True
obj.data.update()

result = {"faces_after_dissolve": before, "inner_dropped": dropped, "holes_filled": filled,
          "faces_final": len(obj.data.polygons), "verts_final": len(obj.data.vertices)}
