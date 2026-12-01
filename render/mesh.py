import os
import math, sys, time
import numpy as np
from skimage.measure import marching_cubes

t0 = time.time()
VOX = float(sys.argv[1]) if len(sys.argv) > 1 else 0.25
rng = np.random.RandomState(7)

GR = np.array([[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1]], np.float32)

def make_perm(seed):
    p = np.random.RandomState(seed).permutation(256).astype(np.int32)
    return np.concatenate([p, p])

def noise3(x, y, z, perm):
    xi = np.floor(x).astype(np.int32); yi = np.floor(y).astype(np.int32); zi = np.floor(z).astype(np.int32)
    xf = (x - xi).astype(np.float32); yf = (y - yi).astype(np.float32); zf = (z - zi).astype(np.float32)
    xi &= 255; yi &= 255; zi &= 255
    f = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
    u, v, w = f(xf), f(yf), f(zf)
    def g(ix, iy, iz, dx, dy, dz):
        h = perm[perm[perm[ix] + iy] + iz] % 12
        gg = GR[h]
        return gg[:, 0] * dx + gg[:, 1] * dy + gg[:, 2] * dz
    x1, y1, z1 = xi + 1, yi + 1, zi + 1
    n000 = g(xi, yi, zi, xf, yf, zf); n100 = g(x1, yi, zi, xf - 1, yf, zf)
    n010 = g(xi, y1, zi, xf, yf - 1, zf); n110 = g(x1, y1, zi, xf - 1, yf - 1, zf)
    n001 = g(xi, yi, z1, xf, yf, zf - 1); n101 = g(x1, yi, z1, xf - 1, yf, zf - 1)
    n011 = g(xi, y1, z1, xf, yf - 1, zf - 1); n111 = g(x1, y1, z1, xf - 1, yf - 1, zf - 1)
    a = n000 + u * (n100 - n000); b = n010 + u * (n110 - n010)
    c = n001 + u * (n101 - n001); d = n011 + u * (n111 - n011)
    e = a + v * (b - a); h2 = c + v * (d - c)
    return e + w * (h2 - e)

def fbm(x, y, z, freq, octaves, seed, gain=0.5):
    perm = make_perm(seed)
    tot = np.zeros(x.shape, np.float32); amp = 1.0; fr = freq; norm = 0.0
    for o in range(octaves):
        tot += amp * noise3(x * fr + 17.3 * o, y * fr - 9.1 * o, z * fr + 3.7 * o, perm)
        norm += amp; amp *= gain; fr *= 2.03
    return tot / norm

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)

def ellipsoid(px, py, pz, c, r):
    k = np.sqrt(((px - c[0]) / r[0]) ** 2 + ((py - c[1]) / r[1]) ** 2 + ((pz - c[2]) / r[2]) ** 2)
    return (k - 1.0) * min(r)

def pinnacle(px, py, pz, apex, n, slo, shi, seed, flat=None, bias=None):
    r = np.random.RandomState(seed)
    d = np.full(px.shape, -1e9, np.float32)
    base = r.uniform(0, 2 * math.pi)
    for i in range(n):
        phi = base + 2 * math.pi * i / n + r.uniform(-0.25, 0.25)
        s = math.radians(r.uniform(slo, shi))
        if bias is not None:
            s = math.radians(bias(phi, slo, shi, r))
        nx, ny, nz = math.sin(s) * math.cos(phi), math.sin(s) * math.sin(phi), math.cos(s)
        off = r.uniform(-0.35, 0.35)
        d = np.maximum(d, nx * (px - apex[0]) + ny * (py - apex[1]) + nz * (pz - apex[2]) - off)
    if flat is not None:
        d = np.maximum(d, pz - flat)
    return np.maximum(d, -(pz + 0.6))

xs = np.arange(-31, 31 + VOX, VOX, dtype=np.float32)
ys = np.arange(-26, 26 + VOX, VOX, dtype=np.float32)
zs = np.arange(-56, 21 + VOX, VOX, dtype=np.float32)
X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
print("grid", X.shape, round(time.time() - t0, 1), flush=True)

def steep_right(phi, slo, shi, r):
    c = math.cos(phi)
    return slo + (shi - slo) * (0.5 + 0.5 * c) + r.uniform(-6, 6)

def smax(a, b, k):
    return -smin(-a, -b, k)

def ridged(x, y, z, freq, octaves, seed):
    perm = make_perm(seed)
    tot = np.zeros(x.shape, np.float32); amp = 1.0; fr = freq; norm = 0.0
    for o in range(octaves):
        n = 1.0 - np.abs(noise3(x * fr + 5.1 * o, y * fr + 2.3 * o, z * fr - 7.7 * o, perm)) * 1.6
        tot += amp * n; norm += amp; amp *= 0.5; fr *= 2.1
    return tot / norm

tip = pinnacle(X, Y, Z, (-4.0, 1.0, 17.2), 12, 48, 76, 11, bias=steep_right)
p2 = pinnacle(X, Y, Z, (6.5, 2.0, 12.4), 10, 48, 70, 23)
p2 = np.maximum(p2, (Z - 10.0) - 0.20 * (X - 6.5) + 0.10 * (Y - 2.0))
tip = smin(tip, p2, 0.6)
del p2
tip = smin(tip, pinnacle(X, Y, Z, (-12.0, -0.5, 7.4), 9, 44, 66, 37), 0.7)
tip = smin(tip, pinnacle(X, Y, Z, (1.5, -3.0, 9.6), 9, 50, 70, 41), 0.5)
tip = smin(tip, pinnacle(X, Y, Z, (12.5, 0.0, 5.0), 8, 40, 62, 43), 0.7)
def block(cx, cy, zt, tilt, n, rx, ry, slo, shi, seed):
    r = np.random.RandomState(seed)
    d = np.full(X.shape, -1e9, np.float32)
    for i in range(n):
        phi = 2 * math.pi * i / n + r.uniform(-0.2, 0.2)
        sl = math.radians(r.uniform(slo, shi))
        nx, ny, nz = math.sin(sl) * math.cos(phi), math.sin(sl) * math.sin(phi), math.cos(sl)
        rr = (rx * abs(math.cos(phi)) + ry * abs(math.sin(phi))) * r.uniform(0.9, 1.05) * math.sin(sl)
        d = np.maximum(d, nx * (X - cx) + ny * (Y - cy) + nz * Z - rr)
    gx, gy = np.meshgrid(xs, ys, indexing="ij")
    hn = 1.6 * fbm(gx.ravel(), gy.ravel(), np.zeros(gx.size, np.float32), 0.11, 3, seed + 5).reshape(gx.shape)
    d = np.maximum(d, (Z - zt) - tilt * (X - cx) - hn[..., None])
    return np.maximum(d, -(Z + 0.6))

base = block(-0.5, 0.8, 2.6, 0.10, 15, 15.5, 7.5, 62, 82, 59)
tip = smin(tip, base, 0.9)
neck = (np.sqrt((X + 0.5) ** 2 + (Y - 0.5) ** 2) - (17.0 - 0.15 * np.maximum(Z, 0.0))) * 0.7
tip = smax(tip, neck, 0.6)
del base, neck
print("tip", round(time.time() - t0, 1), flush=True)

body = ellipsoid(X, Y, Z, (0, 0, -15.0), (21.0, 16.5, 17.5))
for c, r in [((-8.5, 2, -27), (13.0, 12, 14)), ((9.0, -2, -24.5), (11.5, 11, 13)),
             ((-6.5, 1, -40.0), (7.0, 7.5, 10.0)), ((7.5, 3, -37.5), (6.0, 6.5, 9.0)),
             ((-17.0, 0, -11.5), (8.5, 9, 9.0)), ((15.5, 2, -13.5), (7.5, 8, 8.0)),
             ((-2, -6, -20), (12, 9, 12)), ((1.0, 2.0, -44.5), (4.0, 4.5, 5.0))]:
    body = smin(body, ellipsoid(X, Y, Z, c, r), 4.0)
r2 = np.random.RandomState(77)
for i in range(11):
    phi = 2 * math.pi * i / 11 + r2.uniform(-0.2, 0.2)
    tl = math.radians(r2.uniform(-35, 45))
    nx, ny, nz = math.cos(tl) * math.cos(phi), math.cos(tl) * math.sin(phi), -math.sin(tl)
    off = r2.uniform(15.0, 19.5)
    body = smax(body, nx * X + ny * Y + nz * (Z + 20.0) - off, 2.2)
for c, r in [((-0.5, 0.5, -4.0), (18.0, 10.5, 6.0)), ((-9.5, -1.0, -6.5), (9.5, 8.5, 6.5)), ((9.0, 1.5, -6.0), (9.5, 8.5, 6.5))]:
    body = smin(body, ellipsoid(X, Y, Z, c, r), 4.0)
cone = (np.sqrt((X + 0.5) ** 2 + (Y - 0.5) ** 2) - (17.6 + 0.95 * np.maximum(-Z, 0.0))) * 0.7
body = smax(body, cone, 2.5)
body = np.maximum(body, Z + 0.2)
print("body", round(time.time() - t0, 1), flush=True)

band = np.abs(body) < 7.0
bx, by, bz = X[band], Y[band], Z[band]
disp = 2.6 * fbm(bx, by, bz, 0.045, 2, 101) + 0.75 * (0.55 - ridged(bx, by, bz, 0.07, 2, 606)) + 0.45 * fbm(bx, by, bz, 0.16, 2, 202)
body[band] += disp
print("body noise", round(time.time() - t0, 1), flush=True)

band = np.abs(tip) < 2.5
tx, ty, tz = X[band], Y[band], Z[band]
tip[band] += 0.38 * fbm(tx * 0.6, ty * 0.6, tz * 0.25, 0.5, 2, 404) + 0.09 * fbm(tx, ty, tz, 1.6, 2, 505)
print("tip noise", round(time.time() - t0, 1), flush=True)

sdf = smin(tip, body, 1.2)
sdf += 0.55 * np.exp(-((Z - 0.55) / 0.55) ** 2)
del X, Y, Z, tip, body

verts, faces, normals, _ = marching_cubes(sdf, level=0.0, spacing=(VOX, VOX, VOX))
verts += np.array([xs[0], ys[0], zs[0]], np.float32)
verts = verts.astype(np.float32)
faces = faces[:, ::-1].astype(np.int32)
np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), "iceberg_mesh.npz"), verts=verts, faces=faces)
print("verts", len(verts), "faces", len(faces), "z", verts[:, 2].min(), verts[:, 2].max(),
      "x", verts[:, 0].min(), verts[:, 0].max(), round(time.time() - t0, 1))
