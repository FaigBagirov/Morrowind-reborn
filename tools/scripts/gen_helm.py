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


def plugin(out, armour_id):
    with open(MASTER_JSON, encoding="utf-8") as f:
        recs = json.load(f)
    armour = next(r for r in recs if r.get("type") == "Armor" and r["id"].lower() == armour_id.lower())
    armour["mesh"] = MESH
    for b in armour["biped_objects"]:
        if b["biped_object_type"] == "Head":
            b["male_bodypart"] = BODY_ID
            b["female_bodypart"] = ""
    body = {"type": "Bodypart", "flags": "", "id": BODY_ID, "race": "", "mesh": MESH,
            "data": {"part": "Head", "vampire": False, "flags": "", "bodypart_type": "Armor"}}
    header = {"type": "Header", "flags": "", "version": 1.3, "file_type": "Esp",
              "author": "Morrowind reborn", "description": "Generated helm on " + armour_id,
              "num_objects": 2,
              "masters": [["Morrowind.esm", os.path.getsize(os.path.join(ESM_DIR, "Morrowind.esm"))]]}
    js = os.path.join(out, "zenar_gen_helm.json")
    with open(js, "w", encoding="utf-8") as f:
        json.dump([header, body, armour], f, indent=1)
    esp = os.path.join(out, PLUGIN)
    subprocess.run([os.path.join(ROOT, "tools", "bin", "tes3conv.exe"), js, esp], check=True)
    print("plugin", esp, "->", armour_id)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--armour", default="chitin helm")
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
    subprocess.run([sys.executable, os.path.join(HERE, "nif_write.py"), mw,
                    "--donor", DONOR, "--out", nif, "--uniform",
                    "--texture", TEX + ".dds"], check=True)
    plugin(a.out, a.armour)


if __name__ == "__main__":
    main()
