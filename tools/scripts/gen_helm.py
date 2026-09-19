#!/usr/bin/env python3
"""A generated helmet into the game: Blender's low-poly OBJ + baked maps ->
a NIF, its textures, and a small plugin that puts it on a vanilla helmet.

    python tools/scripts/gen_helm.py <game_dir from blender_lowpoly.py> <out data dir>
        [--armour "chitin helm"] [--depth 0.85]

Axes: blender_lowpoly.py leaves the helm Z-up, face towards -Y. A Morrowind
bodypart is Y-up with +Z forward (nif_write.fit), so (x, y, z) -> (x, z, -y),
a proper rotation. UV goes through as Blender wrote it. Flipping V (on the
theory that OBJ runs bottom-up and DDS top-down) was measured wrong on
19.09: the helm sampled the black gaps between UV islands and wore dark
blotches that neither the AO nor the normal map explained. Unflipped, clean.
`--vflip` is kept only to reproduce that.

`--depth` squeezes nose-to-nape before fitting. The generated helm came out
1.36 times deeper than wide and read as the ebony helm; a head is about 1.15.

Donor: the ebony helm. The Face of Terror carries two shapes - its spiked mask
survived the first build and showed through the new helm. The ebony helm is
one shape, closed and head-sized, so it is both the file and the size.

Plugin: a Bodypart record of our own and the chosen armour record repointed at
it, whole, as a plugin must. Faig, 2026-09-19: the new set goes on chitin for
now - the Daedric helms are the imported Zenaric set's on `new-armor`, and two
plugins repointing the same record would silently overwrite each other.

Texture: silver-grey plate at 0.50 as the rest of the Zenaric set, darkened by
the baked occlusion. The baked tangent normals go beside it as `_n`, which the
play and dev profiles pick up (`auto use object normal maps = true`).
"""
import argparse
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from dds import write_bgra, write_dxt  # noqa: E402
from obj import read, write  # noqa: E402

DONOR = "meshes/a/a_ebony_helmet.nif"
TEX = "zenar_helm_gen"
MESH = "zenar_gen\\helm.nif"
MESH_DIAG = "zenar_gen\\helm_diag.nif"
TEX_DIAG = "zenar_diag_grid"
BODY_ID = "zenar_gen_helm"
PLUGIN = "zenar_gen_helm.esp"
MASTER_JSON = os.path.join(ROOT, "..", "Morrowind reborn", "tools", "cache", "Morrowind.json")
ESM_DIR = os.path.join(ROOT, "..", "Morrowind reborn", "tools", "input")


def textures(src, tex_dir):
    os.makedirs(tex_dir, exist_ok=True)
    ao = np.asarray(Image.open(os.path.join(src, "helm_ao.png")).convert("L"), np.float64) / 255
    base = np.array([0.50, 0.51, 0.53]) * 255
    shade = 0.55 + 0.45 * ao
    rgb = base[None, None, :] * shade[:, :, None]
    rgba = np.dstack([rgb, np.full(ao.shape, 255.0)]).clip(0, 255).astype(np.uint8)
    write_dxt(os.path.join(tex_dir, TEX + ".dds"), rgba, "dxt1")
    n = np.asarray(Image.open(os.path.join(src, "helm_n.png")).convert("RGB"))
    write_bgra(os.path.join(tex_dir, TEX + "_n.dds"), np.dstack([n, np.full(n.shape[:2], 255, np.uint8)]))


def grid_texture(path, size=1024, cells=16):
    """Method 2 of CLAUDE.md: hue by column, lightness by row, an F in every
    cell - position and handedness readable off any patch on screen."""
    import colorsys
    from PIL import ImageDraw
    im = Image.new("RGB", (size, size)); d = ImageDraw.Draw(im); c = size // cells
    for i in range(cells):
        for j in range(cells):
            r, g, b = colorsys.hls_to_rgb(i / cells, 0.25 + 0.5 * j / (cells - 1), 0.9)
            d.rectangle([i * c, j * c, (i + 1) * c - 1, (j + 1) * c - 1], fill=(int(r * 255), int(g * 255), int(b * 255)))
            x, y, w = i * c + c // 4, j * c + c // 5, max(3, c // 10)
            d.rectangle([x, y, x + w, y + c * 3 // 5], fill=0)
            d.rectangle([x, y, x + c // 2, y + w], fill=0)
            d.rectangle([x, y + c // 4, x + c // 3, y + c // 4 + w], fill=0)
    write_dxt(path, np.dstack([np.asarray(im), np.full((size, size), 255, np.uint8)]), "dxt1")


def repointed(recs, armour_id, body_id, mesh):
    armour = next(r for r in recs if r.get("type") == "Armor" and r["id"].lower() == armour_id.lower())
    armour = json.loads(json.dumps(armour))
    armour["mesh"] = mesh
    for b in armour["biped_objects"]:
        if b["biped_object_type"] == "Head":
            b["male_bodypart"] = body_id
            b["female_bodypart"] = ""
    body = {"type": "Bodypart", "flags": "", "id": body_id, "race": "", "mesh": mesh,
            "data": {"part": "Head", "vampire": False, "flags": "", "bodypart_type": "Armor"}}
    return [body, armour]


def plugin(out, armour_id, diag_id):
    """Two copies, one launch (CLAUDE.md, testing a mesh, method 3): the real
    helm on `armour_id`, the same mesh in the diagnostic grid on `diag_id`."""
    with open(MASTER_JSON, encoding="utf-8") as f:
        recs = json.load(f)
    records = repointed(recs, armour_id, BODY_ID, MESH) + repointed(recs, diag_id, BODY_ID + "_diag", MESH_DIAG)
    header = {"type": "Header", "flags": "", "version": 1.3, "file_type": "Esp",
              "author": "Morrowind reborn",
              "description": f"Generated helm on {armour_id}, diagnostic copy on {diag_id}",
              "num_objects": len(records),
              "masters": [["Morrowind.esm", os.path.getsize(os.path.join(ESM_DIR, "Morrowind.esm"))]]}
    js = os.path.join(out, "zenar_gen_helm.json")
    with open(js, "w", encoding="utf-8") as f:
        json.dump([header] + records, f, indent=1)
    esp = os.path.join(out, PLUGIN)
    subprocess.run([os.path.join(ROOT, "tools", "bin", "tes3conv.exe"), js, esp], check=True)
    print("plugin", esp, "->", armour_id, "+ diagnostic on", diag_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--armour", default="chitin helm")
    ap.add_argument("--diag-armour", default="chitin_mask_helm",
                    help="a second free record of the same slot for the grid copy")
    ap.add_argument("--depth", type=float, default=0.85)
    ap.add_argument("--vflip", action="store_true")
    a = ap.parse_args()

    v, uv, t = read(os.path.join(a.src, "helm_low.obj"))
    v = np.column_stack([v[:, 0], v[:, 2], -v[:, 1] * a.depth])
    if a.vflip:
        uv = np.column_stack([uv[:, 0], 1.0 - uv[:, 1]])
    mw = os.path.join(a.src, "helm_low_mw.obj")
    write(mw, v, uv, t)
    ext = np.ptp(v, 0)
    print(f"depth/width {ext[2] / ext[0]:.2f}")

    textures(a.src, os.path.join(a.out, "Textures"))
    nif = os.path.join(a.out, "Meshes", *MESH.split("\\"))
    os.makedirs(os.path.dirname(nif), exist_ok=True)
    for path, tex in ((nif, TEX), (os.path.join(a.out, "Meshes", *MESH_DIAG.split("\\")), TEX_DIAG)):
        subprocess.run([sys.executable, os.path.join(HERE, "nif_write.py"), mw,
                        "--donor", DONOR, "--out", path, "--uniform",
                        "--texture", tex + ".dds"], check=True)
    grid_texture(os.path.join(a.out, "Textures", TEX_DIAG + ".dds"))
    plugin(a.out, a.armour, a.diag_armour)


if __name__ == "__main__":
    main()
