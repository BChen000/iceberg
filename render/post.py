import sys
import numpy as np
import bpy
from PIL import Image

SRC = sys.argv[1]
DST = sys.argv[2]
EXPO = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0

img = bpy.data.images.load(SRC + "_beauty.exr")
W, H = img.size
buf = np.empty(W * H * 4, np.float32)
img.pixels.foreach_get(buf)
rgb = buf.reshape(H, W, 4)[::-1, :, :3].copy()
mask = np.asarray(Image.open(SRC + "_mask.png").convert("L"), np.float32) / 255.0
mask = mask[:H, :W]
s = W / 964.0
y0 = int(round(0.2 * H))
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
rng = np.random.RandomState(5)

row = mask[min(y0 + max(2, int(4 * s)), H - 1)]
cols = np.where(row > 0.5)[0]
bx0, bx1 = (cols.min(), cols.max()) if len(cols) else (W, W)

TAN = 0.42
u = xx - (yy - y0) * TAN
span = np.arange(int(-H * TAN) - 40, W + 40)
prof = np.zeros(len(span), np.float32)
for _ in range(46):
    c = rng.uniform(span[0], span[-1])
    wdt = rng.uniform(3, 26) * s
    amp = rng.uniform(0.25, 1.0) ** 2
    prof += amp * np.exp(-0.5 * ((span - c) / wdt) ** 2)
prof /= prof.max()
blk = ((span >= bx0 + 6 * s) & (span <= bx1 - 6 * s)).astype(np.float32)
k = np.exp(-0.5 * (np.arange(-30, 31) / (10 * s)) ** 2); k /= k.sum()
blk = np.convolve(blk, k, mode="same")
prof *= 1.0 - 0.55 * blk
rays = np.interp(u, span, prof).astype(np.float32)
dep = np.clip((yy - y0) / H, 0, None)
fall = np.exp(-dep / 0.19) * np.clip((yy - y0) / (6 * s), 0, 1)
rays *= fall * (yy > y0)
rays *= 1.0 - 0.62 * mask
rcol = np.array([0.42, 0.78, 0.95], np.float32)
rgb += rays[..., None] * rcol * 0.13

glow = np.exp(-np.clip(yy - y0, 0, None) / (26 * s)) * (yy >= y0)
rgb += glow[..., None] * np.array([0.10, 0.26, 0.32], np.float32) * (1 - 0.6 * mask[..., None])

wave = 0.9 * s * np.sin(xx[0] / (21 * s)) + 0.6 * s * np.sin(xx[0] / (7.3 * s) + 1.3)
line = np.exp(-0.5 * ((yy - (y0 - 0.5 + wave[None, :])) / (0.75 * s)) ** 2)
rgb += line[..., None] * np.array([0.75, 0.88, 0.98], np.float32) * 0.9
mline = np.exp(-0.5 * ((yy - (y0 + 2.2 * s + wave[None, :] * 0.6)) / (1.6 * s)) ** 2)
rgb += mline[..., None] * np.array([0.10, 0.25, 0.30], np.float32)

x = np.clip(rgb * EXPO, 0, None)
a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
x = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
lum = (x * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
x = np.clip(lum + (x - lum) * 1.06, 0, 1)
x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)

vx = (xx / W - 0.5) * 1.6
vy = (yy / H - 0.42) * 1.15
vig = 1.0 - 0.22 * np.clip(vx ** 2 + vy ** 2, 0, 1)
x *= vig[..., None]
x += (rng.rand(H, W, 1).astype(np.float32) - 0.5) * (1.6 / 255.0)
out = (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(out).save(DST)
print("saved", DST, W, H, "berg x", bx0, bx1)
