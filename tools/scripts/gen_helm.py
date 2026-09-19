#!/usr/bin/env python3
"""A generated helmet into the game: Blender's low-poly OBJ + baked maps ->
a loose NIF and textures that override the Daedric Face of Terror.

    python tools/scripts/gen_helm.py <game_dir from blender_lowpoly.py> <out data dir>

Axes: blender_lowpoly.py leaves the helm Z-up, face towards -Y. A Morrowind
bodypart is Y-up with +Z forward (nif_write.fit), so (x, y, z) -> (x, z, -y),
a proper rotation. Blender writes OBJ texture V bottom-up; DDS rows run
top-down, so V is flipped.

Texture: silver-grey plate at 0.50 as the rest of the Zenaric set, darkened by
the baked occlusion. The baked tangent normals go beside it as `_n`, which the
play and dev profiles pick up (`auto use object normal maps = true`).
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from dds import write_bgra, write_dxt  # noqa: E402
from obj import read, write  # noqa: E402

# The Face of Terror carries more than one shape - its spiked mask survived
# the first build and showed through the new helm. The ebony helm is one shape,
# closed and head-sized, so it is both the file and the size reference.
DONOR = "meshes/a/a_ebony_helmet.nif"
TEX = "zenar_helm_gen"


def main():
    src, out = sys.argv[1], sys.argv[2]
    v, uv, t = read(os.path.join(src, "helm_low.obj"))
    v = np.column_stack([v[:, 0], v[:, 2], -v[:, 1]])
    uv = np.column_stack([uv[:, 0], 1.0 - uv[:, 1]])
    mw = os.path.join(src, "helm_low_mw.obj")
    write(mw, v, uv, t)

    tex_dir = os.path.join(out, "Textures")
    os.makedirs(tex_dir, exist_ok=True)
    ao = np.asarray(Image.open(os.path.join(src, "helm_ao.png")).convert("L"), np.float64) / 255
    base = np.array([0.50, 0.51, 0.53]) * 255
    shade = 0.55 + 0.45 * ao
    rgb = base[None, None, :] * shade[:, :, None]
    rgba = np.dstack([rgb, np.full(ao.shape, 255.0)]).clip(0, 255).astype(np.uint8)
    write_dxt(os.path.join(tex_dir, TEX + ".dds"), rgba, "dxt1")
    n = np.asarray(Image.open(os.path.join(src, "helm_n.png")).convert("RGB"))
    write_bgra(os.path.join(tex_dir, TEX + "_n.dds"), np.dstack([n, np.full(n.shape[:2], 255, np.uint8)]))

    nif = os.path.join(out, "Meshes", "a", "a_daedric_terrifying_h.nif")
    os.makedirs(os.path.dirname(nif), exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, "nif_write.py"), mw,
                    "--donor", DONOR, "--out", nif, "--uniform",
                    "--texture", TEX + ".dds"], check=True)
    print("wrote", nif)


if __name__ == "__main__":
    main()
