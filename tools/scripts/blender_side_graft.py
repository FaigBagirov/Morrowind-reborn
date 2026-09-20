"""Graft one generated helm's sides onto another's face.

Faig, 2026-09-20: the helm generated from a clean side view has better sides
and back; the two-view helm has the better face. Keep the base mesh's own
topology and pull only its flanks onto the donor's surface, so nothing has to
be cut or stitched.

1. both meshes are centred and scaled to the same bounding box;
2. the donor is tried in eight placements (four yaws, with and without a
   mirror) and the one with the smallest mean distance to the base wins -
   measured, not assumed, because a model generated from a profile faces the
   camera it was given;
3. every base vertex moves onto the nearest point of the donor by a weight
   that is 1 on the flanks and 0 on the face and the back, so the face stays
   the base's own. `--keep-front` / `--keep-back` set how much is protected.

    blender -b --factory-startup --python blender_side_graft.py --
        <base.glb> <donor.glb> <out.glb> [--strength 1.0] [--keep-front 0.45]
        [--keep-back 0.25] [--report <dir>]
"""
import sys, math, os
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--") + 1:]
base_p, donor_p, out_p = a[0], a[1], a[2]
def opt(n, d, c=float): return c(a[a.index(n) + 1]) if n in a else d
strength = opt("--strength", 1.0)
keep_front = opt("--keep-front", 0.45)
keep_back = opt("--keep-back", 0.25)


def load(path, name):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def verts(o):
    n = len(o.data.vertices)
    co = np.empty(n * 3); o.data.vertices.foreach_get("co", co)
    return co.reshape(n, 3)


def normalise(o):
    """Centre on the bounding box and scale the longest side to 1."""
    co = verts(o)
    ctr = (co.min(0) + co.max(0)) / 2
    s = 1.0 / float(np.ptp(co, 0).max())
    o.data.transform(Matrix.Translation(Vector(-ctr)) )
    o.data.transform(Matrix.Diagonal(Vector((s, s, s, 1.0))))
    o.data.update()


def drop_small_islands(o, share=0.05):
    bm = bmesh.new(); bm.from_mesh(o.data)
    seen, comps = set(), []
    for v in bm.verts:
        if v in seen: continue
        comp, stack = [], [v]; seen.add(v)
        while stack:
            x = stack.pop(); comp.append(x)
            for e in x.link_edges:
                w = e.other_vert(x)
                if w not in seen: seen.add(w); stack.append(w)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    junk = [v for c in comps[1:] if len(c) < len(comps[0]) * share for v in c]
    if junk:
        bmesh.ops.delete(bm, geom=junk, context="VERTS")
    print(f"ISLANDS {[len(c) for c in comps[:5]]} dropped {len(junk)} verts")
    bm.to_mesh(o.data); bm.free(); o.data.update()


bpy.ops.wm.read_factory_settings(use_empty=True)
base = load(base_p, "base")
donor = load(donor_p, "donor")
drop_small_islands(donor)
normalise(base); normalise(donor)

# 2. find the donor's placement by measurement
base_co = verts(base)
sample = base_co[np.random.default_rng(0).choice(len(base_co), size=min(4000, len(base_co)), replace=False)]
best = None
for yaw in (0, 90, 180, 270):
    for mirror in (False, True):
        M = Matrix.Rotation(math.radians(yaw), 4, "Z")
        if mirror:
            M = M @ Matrix.Diagonal(Vector((-1.0, 1.0, 1.0, 1.0)))
        d = donor.data.copy()
        d.transform(M)
        bm = bmesh.new(); bm.from_mesh(d)
        tree = BVHTree.FromBMesh(bm)
        dist = np.array([tree.find_nearest(Vector(p))[3] or 0.0 for p in sample])
        bm.free(); bpy.data.meshes.remove(d)
        score = float(dist.mean())
        print(f"PLACEMENT yaw {yaw} mirror {mirror}: mean distance {score:.4f}")
        if best is None or score < best[0]:
            best = (score, M)
print(f"CHOSEN mean distance {best[0]:.4f}")
donor.data.transform(best[1]); donor.data.update()

# 3. blend the flanks
bm = bmesh.new(); bm.from_mesh(donor.data)
tree = BVHTree.FromBMesh(bm)
co = verts(base)
ext = np.ptp(co, 0)
x = np.abs(co[:, 0]) / (ext[0] / 2)                     # 0 centre line, 1 at the ear
y = (co[:, 1] - co[:, 1].min()) / ext[1]                # 0 at one end, 1 at the other
front = y < keep_front                                   # the face end, left alone
back = y > 1.0 - keep_back                               # the nape, left alone
ramp = np.clip((x - 0.3) / 0.4, 0, 1) ** 2               # flanks only
ends = np.clip((y - keep_front) / 0.15, 0, 1) * np.clip((1.0 - keep_back - y) / 0.15, 0, 1)
w = ramp * np.clip(ends, 0, 1)
w[front | back] = 0.0
target = np.empty_like(co)
for i, p in enumerate(co):
    hit = tree.find_nearest(Vector(p))[0] if w[i] > 0.01 else None
    target[i] = hit[:] if hit else p
new = co + (strength * w)[:, None] * (target - co)

# The pull alone crumples the flank: neighbouring vertices land on different
# parts of a differently shaped donor (measured 2026-09-20, the first graft
# came out in folds). Relax the moved band afterwards, weighted the same way,
# which keeps the donor's large form and loses the creases the pull invented.
relax = opt("--relax", 12, int)
if relax:
    bm2 = bmesh.new(); bm2.from_mesh(base.data)
    ed = np.array([[e.verts[0].index, e.verts[1].index] for e in bm2.edges])
    bm2.free()
    a_i = np.concatenate([ed[:, 0], ed[:, 1]]); b_i = np.concatenate([ed[:, 1], ed[:, 0]])
    deg = np.bincount(a_i, minlength=len(co)).astype(float); deg[deg == 0] = 1
    lam = 0.5 * np.clip(w, 0, 1)
    for _ in range(relax):
        avg = np.stack([np.bincount(a_i, weights=new[b_i, k], minlength=len(co)) for k in range(3)], 1) / deg[:, None]
        new += lam[:, None] * (avg - new)
    print(f"RELAX {relax} passes over the moved band")
base.data.vertices.foreach_set("co", new.ravel()); base.data.update()
print(f"GRAFT moved {(w > 0.01).sum()} of {len(co)} vertices, mean shift "
      f"{np.linalg.norm(new - co, axis=1)[w > 0.01].mean():.5f}")
bm.free()

bpy.ops.object.select_all(action="DESELECT")
base.select_set(True); bpy.context.view_layer.objects.active = base
bpy.ops.export_scene.gltf(filepath=out_p, export_format="GLB", use_selection=True)
print("DONE", out_p)
