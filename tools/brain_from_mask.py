"""Lateral brain: silhouette traced from a reference outline (work/brain_masks.npz),
filled with the stippled topographic-gyri engraving used across the site."""
import sys, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "tools")
from make_images import fbm, finish, grade, save, PEACH, PEACH_HI, TEAL_DK, CHAR

LOWER = [(288, 318), (350, 298), (420, 316), (482, 334), (500, 352), (486, 398), (422, 414), (394, 412),
         (396, 455), (360, 455), (336, 402), (296, 352)]

def render(w=1860, h=1050, maskfile="work/brain_masks.npz"):
    m = np.load(maskfile)
    sil0 = m["sil"].astype(float)
    H0, W0 = sil0.shape
    K = 3
    sil = ndimage.zoom(ndimage.gaussian_filter(sil0, 1.2), K, order=1) > 0.5
    yy, xx = np.mgrid[0:H0 * K, 0:W0 * K]
    # cerebellum: rotated ellipse traced on the reference
    cx, cy, rx, ry, th = 420 * K, 352 * K, 70 * K, 54 * K, np.deg2rad(-12)
    u = (xx - cx) * np.cos(th) + (yy - cy) * np.sin(th); v = -(xx - cx) * np.sin(th) + (yy - cy) * np.cos(th)
    cb = sil & ((u / rx) ** 2 + (v / ry) ** 2 < 1)
    # brainstem: smooth outline below the temporal lobe
    from scipy.interpolate import splprep, splev
    P = np.array([(304, 318), (352, 306), (372, 332), (370, 378), (386, 418), (392, 458), (362, 458), (346, 404), (320, 360), (304, 318)], float)
    tck, _ = splprep([P[:, 0], P[:, 1]], s=0, per=True); qx, qy = splev(np.linspace(0, 1, 300), tck)
    im = Image.new("L", (W0 * K, H0 * K), 0); ImageDraw.Draw(im).polygon([(a2 * K, b2 * K) for a2, b2 in zip(qx, qy)], fill=255)
    st = sil & (np.asarray(im) > 0) & ~cb
    cer = sil & ~cb & ~st
    cer = ndimage.binary_opening(cer, iterations=3)
    lower = sil & ~cer
    S = cer.shape
    Y, X = yy / S[0], xx / S[1]
    # topographic gyri (as in the earlier version)
    warp = fbm(S[0], S[1], 91, 3, 2); gy = fbm(S[0], S[1], 92, 3, 3)
    field = gy * 1.5 + 0.9 * warp + 0.3 * X
    sul = np.exp(-(np.sin(np.pi * 12 * field) ** 2) / 0.09)
    vol = np.clip(ndimage.distance_transform_edt(cer) / (60 * K), 0, 1) ** .5
    light = np.clip(1.25 - 0.9 * (X * 0.3 + Y * 0.7), 0.45, 1)
    dens = cer * ((0.2 + 0.8 * vol) * light) ** 1.4 * (1 - 0.95 * sul)
    rr = np.hypot(xx / K - 330, (yy / K - 300) * 1.25)
    folia = (0.5 + 0.5 * np.cos(rr / 5.0 * np.pi)) ** 2
    cvol = np.clip(ndimage.distance_transform_edt(cb) / (25 * K), 0, 1) ** .5
    dens += cb * (0.15 + 0.75 * folia) * (0.4 + 0.6 * cvol) * light * 0.95
    svol = np.clip(ndimage.distance_transform_edt(st) / (14 * K), 0, 1) ** .5
    dens += st * (0.3 + 0.55 * svol) * light * 0.8
    edge = ndimage.gaussian_filter(sil.astype(float), 1.3 * K)
    dens = np.clip(dens + np.clip(edge * (1 - edge) * 4, 0, 1) * 0.85, 0, 1)
    # separation line between cerebrum and cerebellum / stem
    sep = ndimage.binary_dilation(cer, iterations=3 * K) & lower
    dens[sep] = 0
    rim = ndimage.gaussian_filter(cer.astype(float), 1.1 * K)
    rim = np.clip(rim * (1 - rim) * 4, 0, 1) * ndimage.binary_dilation(lower, iterations=6 * K)
    dens = np.clip(dens + rim * 0.9, 0, 1)
    cbe = ndimage.gaussian_filter((cb & ~sep).astype(float), 1.1 * K)
    dens = np.clip(dens + np.clip(cbe * (1 - cbe) * 4, 0, 1) * 0.8 * (1 - cer), 0, 1)
    rng = np.random.default_rng(88)
    N = 200000
    py = rng.integers(0, S[0], N * 4); px = rng.integers(0, S[1], N * 4)
    keep = rng.random(N * 4) < dens[py, px]
    py, px = py[keep][:N], px[keep][:N]
    ys, xs = np.nonzero(sil); bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    sc = (h * 0.86) / (by1 - by0)
    ox = w * 0.54 - (bx0 + bx1) / 2 * sc; oy = h * 0.5 - (by0 + by1) / 2 * sc
    L = Image.new("L", (w, h), 0); dr = ImageDraw.Draw(L)
    for a, b, v in zip(px, py, rng.integers(200, 256, px.size)):
        dr.point((ox + a * sc, oy + b * sc), fill=int(v))
    pts = np.asarray(L.filter(ImageFilter.GaussianBlur(0.55))).astype(float) / 255
    Yo, Xo = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    bg = fbm(h, w, 61, 6, 3)[..., None]
    glow = np.exp(-(((Xo - 0.42) * 1.3) ** 2 + ((Yo - 0.35) * 1.5) ** 2))[..., None]
    base = (CHAR * 0.75 + TEAL_DK * 0.35) * (0.85 + 0.35 * bg) + glow * PEACH * 0.2
    ink = PEACH_HI * (0.75 + 0.45 * glow)
    img = base * (1 - pts[..., None]) + ink * pts[..., None] * 1.05
    img = grade(img, 0.12, 1.0)
    return finish(img, grain=0.026, canvas=0.008, seed=52, vignette=0.5)

if __name__ == "__main__":
    save(render(), "about-brain.jpg", 86)
