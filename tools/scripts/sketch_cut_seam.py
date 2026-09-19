import sys
from PIL import Image
sys.path.insert(0, r"C:\Users\faig3\AppData\Local\Temp\claude\D--Work-Morrowind-reborn\2695fded-5d56-47c9-b436-2835beeca8ee\scratchpad")
from retouch import fill

img = Image.open(sys.argv[1]).convert("RGB")
# front view, 6x zoom from (110, 400): the seam below the lightning notch, both sides
for z in ([(80, 372), (140, 372), (225, 545), (165, 545)],
          [(800, 372), (740, 372), (675, 545), (735, 545)]):
    img = fill(img, [(x / 6 + 110, y / 6 + 400) for x, y in z], iters=1500)
# three-quarter view, 6x zoom from (390, 430)
for z in ([(95, 190), (140, 190), (205, 360), (160, 360)],
          [(685, 205), (730, 205), (645, 362), (600, 362)]):
    img = fill(img, [(x / 6 + 390, y / 6 + 430) for x, y in z], iters=1500)
img.save(sys.argv[2])
