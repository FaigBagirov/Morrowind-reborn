"""Take the puff out of generated plates: find the flat-ish regions and pull
each one onto its own best-fit plane, so a plate reads as a plate and the line
between two plates becomes a crease.

Faig, 2026-09-20: "у всех моделей одна проблема - слишком пухлые пластины".

Method (deterministic, no neural anything, runs on the CPU):
1. region-grow faces while the angle between neighbours stays under `--angle`;
2. drop regions smaller than `--min-faces` (noise, rims, tiny chamfers);
3. per region fit a plane through its vertices, area-weighted (SVD);
4. move every vertex a fraction `--strength` of the way onto that plane. A
   vertex shared by several regions gets the mean of their targets, which is
   what puts the crease exactly between two plates instead of inside one.

    blender -b --factory-startup --python blender_flatten.py -- <in.glb> <out.glb>
        [--angle 14] [--min-faces 40] [--strength 1.0] [--rounds 2]
"""
import sys, math
import numpy as np
import bpy, bmesh

a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
def opt(name, default, cast=float):
    return cast(a[a.index(name) + 1]) if name in a else default
angle = math.radians(opt("--angle", 14.0))
min_faces = opt("--min-faces", 40, int)
strength = opt("--strength", 1.0)
rounds = opt("--rounds", 2, int)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(obj.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

for r in range(rounds):
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
    seen = set(); regions = []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, reg = [f], []
        seen.add(f.index)
        while stack:
            x = stack.pop(); reg.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g.index in seen or g is x:
                        continue
                    if x.normal.angle(g.normal) < angle:
                        seen.add(g.index); stack.append(g)
        if len(reg) >= min_faces:
            regions.append(reg)
    total = np.zeros((len(bm.verts), 3)); count = np.zeros(len(bm.verts))
    for reg in regions:
        idx = sorted({v.index for f in reg for v in f.verts})
        pts = np.array([bm.verts[i].co[:] for i in idx])
        c = pts.mean(0)
        n = np.linalg.svd(pts - c)[2][2]
        target = pts - np.outer((pts - c) @ n, n)
        total[idx] += target; count[idx] += 1
    moved = count > 0
    co = np.array([v.co[:] for v in bm.verts])
    goal = np.where(moved[:, None], total / np.maximum(count, 1)[:, None], co)
    new = co + strength * (goal - co)
    for i, v in enumerate(bm.verts):
        v.co = new[i]
    print(f"ROUND {r + 1}: regions {len(regions)}, vertices moved {int(moved.sum())} "
          f"of {len(bm.verts)}, mean shift {np.linalg.norm(new - co, axis=1)[moved].mean():.5f}")

bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
bm.to_mesh(obj.data); bm.free(); obj.data.update()
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB")
print("DONE", dst)
