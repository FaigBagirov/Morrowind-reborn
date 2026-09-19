import sys, math
from PIL import Image
sys.path.insert(0, r"C:\Users\faig3\AppData\Local\Temp\claude\D--Work-Morrowind-reborn\2695fded-5d56-47c9-b436-2835beeca8ee\scratchpad")
from retouch import fill

def band(pts, w):
    """Quads of half-width w around each segment of a polyline."""
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy)
        ex, ey = dx / n * w * 0.6, dy / n * w * 0.6
        nx, ny = -dy / n * w, dx / n * w
        out.append([(x0 - ex + nx, y0 - ey + ny), (x1 + ex + nx, y1 + ey + ny),
                    (x1 + ex - nx, y1 + ey - ny), (x0 - ex - nx, y0 - ey - ny)])
    return out

img = Image.open(sys.argv[1]).convert("RGB")
# front view, 4x zoom from (40, 330): the branch from the notch out to the side plate
for line in ([(398, 468), (365, 515), (245, 468)],
             [(768, 468), (800, 515), (915, 468)]):
    for q in band(line, 26):
        img = fill(img, [(x / 4 + 40, y / 4 + 330) for x, y in q], iters=1200)
# three-quarter view, 5x zoom from (380, 380): branch to the side plate, and the old seam's residue
for line, w in (([(622, 414), (835, 345)], 22), ([(618, 425), (572, 545)], 18)):
    for q in band(line, w):
        img = fill(img, [(x / 5 + 380, y / 5 + 380) for x, y in q], iters=1200)
img.save(sys.argv[2])
