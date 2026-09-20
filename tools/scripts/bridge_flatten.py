"""Bilateral normal filtering, for the live Blender bridge.

Faig: the generated plates are too puffy. Flattening by region-fitting planes
was too slow in pure Python (a region grow over 200k faces). This is the
standard mesh-denoising answer instead, and it is all numpy:

1. filter the face normals - each face takes the weighted mean of its
   neighbours' normals, weighted by area, by distance, and by how similar the
   normals already are (`sigma_r`). Similar neighbours pull, a neighbour
   across a crease does not, so flat areas flatten and creases stay;
2. move the vertices to fit those filtered normals (Sun et al.'s update);
3. repeat `--rounds` times.

Run through the bridge:
    blender_exec.py --file bridge_flatten.py
with G["args"] set beforehand, or edit the defaults below.
"""
import numpy as np
import bmesh
import bpy

args = G.get("flatten", {}) if "G" in dir() else {}          # noqa: F821
rounds = int(args.get("rounds", 5))
sigma_r = float(args.get("sigma_r", 0.35))
vertex_iters = int(args.get("vertex_iters", 20))
obj = bpy.context.view_layer.objects.active or [o for o in bpy.data.objects if o.type == "MESH"][0]

me = obj.data
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
tri = np.array([[v.index for v in f.verts] for f in bm.faces])
pairs = np.array([[f.index for f in e.link_faces] for e in bm.edges if len(e.link_faces) == 2])
co = np.array([v.co[:] for v in bm.verts])
bm.free()

fa, fb = pairs[:, 0], pairs[:, 1]
adj_a = np.concatenate([fa, fb]); adj_b = np.concatenate([fb, fa])
vf = tri.ravel()                                    # vertex index per face-corner
fi = np.repeat(np.arange(len(tri)), 3)

for r in range(rounds):
    p0, p1, p2 = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
    n = np.cross(p1 - p0, p2 - p0)
    area = np.linalg.norm(n, axis=1) / 2
    n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    c = (p0 + p1 + p2) / 3
    d = np.linalg.norm(c[adj_a] - c[adj_b], axis=1)
    sigma_s = max(d.mean(), 1e-9)
    w = area[adj_b] * np.exp(-(d / sigma_s) ** 2) * np.exp(-((1 - (n[adj_a] * n[adj_b]).sum(1)) / sigma_r) ** 2)
    acc = np.zeros_like(n)
    for k in range(3):
        acc[:, k] = np.bincount(adj_a, weights=w * n[adj_b, k], minlength=len(n))
    acc += area[:, None] * n                        # the face's own normal
    nf = acc / np.maximum(np.linalg.norm(acc, axis=1), 1e-12)[:, None]
    turn = np.degrees(np.arccos(np.clip((nf * n).sum(1), -1, 1)))
    for _ in range(vertex_iters):
        disp = np.zeros_like(co)
        proj = (nf[fi] * (c[fi] - co[vf])).sum(1)[:, None] * nf[fi]
        for k in range(3):
            disp[:, k] = np.bincount(vf, weights=proj[:, k], minlength=len(co))
        cnt = np.bincount(vf, minlength=len(co))
        co = co + disp / np.maximum(cnt, 1)[:, None] / 3
        p0, p1, p2 = co[tri[:, 0]], co[tri[:, 1]], co[tri[:, 2]]
        c = (p0 + p1 + p2) / 3
    print(f"ROUND {r + 1}: mean normal turn {turn.mean():.2f} deg, max {turn.max():.1f}")

me.clear_geometry()
me.from_pydata(co.tolist(), [], tri.tolist())
me.update()
result = {"verts": len(co), "faces": len(tri), "rounds": rounds}
