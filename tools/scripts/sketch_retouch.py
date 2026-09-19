"""Smooth over a polygon of an image: harmonic (Laplace) fill from the polygon's
boundary, plus grain matched to the surroundings. Used to erase the face seams
below the cheekbones on the helm sketch."""
import sys
import numpy as np
from PIL import Image, ImageDraw

def fill(img, poly, iters=4000):
    a = np.asarray(img, dtype=np.float64).copy()
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon(poly, fill=255)
    mask = np.asarray(m) > 0
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min() - 2, ys.max() + 3, xs.min() - 2, xs.max() + 3
    sub = a[y0:y1, x0:x1]
    mk = mask[y0:y1, x0:x1]
    # start from the mean of the boundary ring, then relax
    ring = np.zeros_like(mk)
    ring[1:-1, 1:-1] = (~mk[1:-1, 1:-1]) & (mk[:-2, 1:-1] | mk[2:, 1:-1] | mk[1:-1, :-2] | mk[1:-1, 2:])
    sub[mk] = sub[ring].mean(axis=0)
    for _ in range(iters):
        avg = (np.roll(sub, 1, 0) + np.roll(sub, -1, 0) + np.roll(sub, 1, 1) + np.roll(sub, -1, 1)) / 4
        sub[mk] = avg[mk]
    # grain: std of a high-pass of the ring's neighbourhood
    rng = np.random.default_rng(0)
    orig = np.asarray(img, dtype=np.float64)[y0:y1, x0:x1]
    hp = orig - (np.roll(orig, 1, 0) + np.roll(orig, -1, 0) + np.roll(orig, 1, 1) + np.roll(orig, -1, 1)) / 4
    sigma = hp[ring].std(axis=0) * 0.35
    n = rng.normal(0, 1, mk.shape)
    n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1) + np.roll(np.roll(n, 1, 0), 1, 1)) / 2
    sub[mk] += n[mk][:, None] * sigma
    a[y0:y1, x0:x1] = sub
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    img = Image.open(src).convert("RGB")
    # front view, lower face; zoom coords /4 + (110, 420)
    z = [(40,175),(575,175),(560,330),(520,420),(470,500),(420,520),(260,525),(190,505),(130,440),(70,340)]
    img = fill(img, [(x / 4 + 110, y / 4 + 420) for x, y in z])
    # three-quarter view, lower face; zoom coords /4 + (380, 380)
    q = [(165,335),(520,335),(545,400),(545,560),(480,635),(350,665),(200,600),(165,540)]
    img = fill(img, [(x / 4 + 380, y / 4 + 380) for x, y in q])
    img.save(dst)
