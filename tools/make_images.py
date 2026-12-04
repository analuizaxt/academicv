"""Procedural editorial imagery for the academic site (Atlas Motion style).

All images are generated from code: painted landscapes graded peach / blue-green,
macro EEG "material" study, stippled brain portrait and research plates.
Run:  python3 tools/make_images.py  (writes into site/assets/img)
"""
import os, sys
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "site/assets/img"
os.makedirs(OUT, exist_ok=True)
RNG = np.random.default_rng(7)

PEACH = np.array([0.93, 0.74, 0.60])
PEACH_HI = np.array([0.99, 0.88, 0.74])
TEAL = np.array([0.30, 0.42, 0.41])
TEAL_DK = np.array([0.14, 0.20, 0.21])
CREAM = np.array([1.0, 0.992, 0.878])
CHAR = np.array([0.094, 0.094, 0.094])

FONT_MED = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"


def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def fbm(h, w, seed, octaves=6, base=4, persistence=0.55, aniso=1.0):
    r = np.random.default_rng(seed)
    out = np.zeros((h, w)); amp = 1.0; tot = 0
    for o in range(octaves):
        gh = max(2, int(base * 2 ** o)); gw = max(2, int(base * 2 ** o * w / h * aniso))
        g = r.random((gh + 1, gw + 1))
        z = ndimage.zoom(g, ((h + 4) / (gh + 1), (w + 4) / (gw + 1)), order=3)[:h, :w]
        out += amp * z; tot += amp; amp *= persistence
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-9)


def fbm1d(n, seed, octaves=7, base=3, persistence=0.55):
    r = np.random.default_rng(seed)
    out = np.zeros(n); amp = 1; tot = 0
    for o in range(octaves):
        k = base * 2 ** o
        g = r.random(k + 3)
        z = ndimage.zoom(g, (n + 8) / (k + 3), order=3)[:n]
        out += amp * z; tot += amp; amp *= persistence
    out /= tot
    return (out - out.min()) / (out.max() - out.min() + 1e-9)


def grade(img, strength=0.55, sat=0.8):
    L = (img * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
    tone = TEAL_DK * (1 - L) ** 2 + TEAL * 2 * L * (1 - L) + PEACH_HI * L ** 2
    out = img * (1 - strength) + tone * strength
    L2 = (out * [0.3, 0.59, 0.11]).sum(-1, keepdims=True)
    return np.clip(L2 + (out - L2) * sat, 0, 1)


def finish(img, grain=0.028, canvas=0.018, seed=1, vignette=0.35):
    h, w, _ = img.shape
    r = np.random.default_rng(seed)
    g = r.normal(0, grain, (h, w, 1))
    g = ndimage.gaussian_filter(g, (0.6, 0.6, 0))
    y, x = np.mgrid[0:h, 0:w]
    weave = canvas * (np.sin(x * 2 * np.pi / 3.2) * np.sin(y * 2 * np.pi / 3.2) +
                      0.5 * np.sin((x + y) * 2 * np.pi / 7.0))
    cx, cy = (x / w - 0.5), (y / h - 0.5)
    vig = 1 - vignette * np.clip((cx ** 2 + cy ** 2) * 1.6, 0, 1)
    out = img * vig[..., None] + g + weave[..., None]
    return np.clip(out, 0, 1)


def painterly(img, size=5):
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    pil = pil.filter(ImageFilter.ModeFilter(size)).filter(ImageFilter.GaussianBlur(0.6))
    return np.asarray(pil).astype(float) / 255


def save(img, name, q=84):
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(
        os.path.join(OUT, name), quality=q, optimize=True, progressive=True)
    print("wrote", name)


# ---------------------------------------------------------------- landscapes
def landscape(w, h, seed, horizon=0.68, ridge=None, building=False, river=True, sun_x=0.62):
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    # sky gradient: dusty blue-green high, peach towards horizon
    t = np.clip(y / horizon, 0, 1)[..., None]
    sky = (TEAL * 1.25) * (1 - t) ** 1.6 + PEACH * (1 - (1 - t) ** 1.6)
    glow = np.exp(-(((x - sun_x) * 2.2) ** 2 + ((y - horizon * 0.95) * 4.5) ** 2))[..., None]
    sky = sky + glow * (PEACH_HI * [1.0, 0.86, 0.70] - sky) * 0.95
    # clouds: anisotropic fbm, lit from below
    n = fbm(h, w, seed, octaves=7, base=3, aniso=0.35)
    n2 = fbm(h, w, seed + 11, octaves=5, base=6, aniso=0.5)
    band = np.exp(-((y - horizon * 0.42) / 0.26) ** 2)
    cm = np.clip((n * 0.75 + n2 * 0.35 - 0.62 + 0.25 * band) * 3.2, 0, 1) * (y < horizon)
    shade = np.clip(ndimage.sobel(n, axis=0) * 6 + 0.5, 0, 1)
    ccol = PEACH_HI * shade[..., None] + (TEAL * 1.1 + PEACH * 0.35) * (1 - shade[..., None])
    sky = sky * (1 - cm[..., None] * 0.9) + ccol * cm[..., None] * 0.9
    img = sky.copy()
    # mountain layers (far -> near)
    layers = 4
    for i in range(layers):
        k = i / (layers - 1)
        if ridge is not None and i == layers - 2:
            ry = ridge
        else:
            prof = fbm1d(w, seed + 30 + i, octaves=8, base=2 + i)
            amp = 0.10 + 0.07 * (1 - k)
            ry = horizon - 0.02 - amp * prof - 0.06 * (1 - k) + 0.03 * k
        mask = (y > ry[None, :])
        tex = fbm(h, w, seed + 60 + i, octaves=6, base=8, aniso=0.6)
        far = PEACH * 0.55 + TEAL * 0.65
        near = TEAL_DK * 1.05
        col = far * (1 - k) + near * k
        lit = np.clip(1 - (y - ry[None, :]) * (3 + 4 * k), 0.45, 1)[..., None]
        c = col * (0.85 + 0.3 * tex[..., None]) * (0.75 + 0.35 * lit)
        haze = np.clip(1 - (y - ry[None, :]) * 6, 0, 1)[..., None] * (1 - k) * 0.35
        c = c * (1 - haze) + PEACH * haze
        img = np.where(mask[..., None], c, img)
    # river / plain with sky reflection
    if river:
        rv = y > horizon + 0.04
        flip = np.clip(2 * (horizon + 0.04) - y, 0, 0.999)
        yi = (flip * h).astype(int)
        refl = sky[yi, np.arange(w)[None, :]]
        ripple = fbm(h, w, seed + 90, octaves=5, base=24, aniso=0.08)
        refl = refl * (0.55 + 0.25 * ripple[..., None]) + TEAL_DK * 0.25
        img = np.where(rv[..., None], refl, img)
        # dark forest band at waterline (Amazon riverbank)
        bank = fbm1d(w, seed + 99, octaves=8, base=12)
        by = horizon + 0.04 - 0.012 - 0.03 * bank
        bmask = (y > by[None, :]) & (y <= horizon + 0.045)
        img = np.where(bmask[..., None], TEAL_DK * (0.8 + 0.4 * fbm(h, w, seed + 5, 4, 30)[..., None]), img)
    if building:
        bx0, bx1 = 0.18, 0.47
        by0 = horizon + 0.005
        bm = (x > bx0) & (x < bx1) & (y > by0 - 0.07) & (y < horizon + 0.045)
        bm |= (x > 0.30) & (x < 0.40) & (y > by0 - 0.11) & (y < horizon + 0.045)
        img = np.where(bm[..., None], TEAL_DK * 0.75, img)
        win = bm & (((x * w).astype(int) // 9) % 4 == 0) & (np.abs(y - (by0 - 0.035)) < 0.006)
        img = np.where(win[..., None], PEACH_HI, img)
        # reflection of windows
        wr = (x > bx0) & (x < bx1) & (np.abs(y - (horizon + 0.1)) < 0.03) & \
             (((x * w).astype(int) // 9) % 4 == 0)
        img = np.where(wr[..., None], img * 0.6 + PEACH * 0.4, img)
    img = painterly(img, 7)
    img = grade(img, 0.22, 1.05)
    return finish(img, seed=seed, vignette=0.25)


# ---------------------------------------------------------------- 1/f ridge
def spectrum_ridge(w, horizon):
    f = np.logspace(np.log10(1), np.log10(100), w)
    chi, off = 1.6, 0
    p = off - chi * np.log10(f)                      # aperiodic 1/f^chi in log power
    p += 0.55 * np.exp(-((f - 10) / 2.0) ** 2)        # alpha peak
    p += 0.22 * np.exp(-((f - 21) / 3.5) ** 2)        # beta bump
    p = (p - p.min()) / (p.max() - p.min())
    rough = fbm1d(w, 404, octaves=8, base=20) - 0.5
    return horizon - 0.04 - 0.42 * p - 0.012 * rough


# ---------------------------------------------------------------- hero EEG
def find_coeffs(pa, pb):
    m = []
    for p1, p2 in zip(pa, pb):
        m.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0] * p1[0], -p2[0] * p1[1]])
        m.append([0, 0, 0, p1[0], p1[1], 1, -p2[1] * p1[0], -p2[1] * p1[1]])
    A = np.array(m, float); B = np.array(pb).reshape(8)
    return np.linalg.solve(A, B)


def pink(n, r, chi=1.2):
    f = np.fft.rfftfreq(n); f[0] = f[1]
    s = (r.normal(size=f.size) + 1j * r.normal(size=f.size)) / f ** (chi / 2)
    x = np.fft.irfft(s, n); return x / x.std()


def hero(w=2400, h=1500):
    W, H = 3400, 2300
    r = np.random.default_rng(3)
    paper = Image.new("RGB", (W, H), (30, 28, 25))
    d = ImageDraw.Draw(paper)
    for gx in range(0, W, 40):
        d.line([(gx, 0), (gx, H)], fill=(38, 36, 32) if gx % 200 else (46, 43, 38), width=1)
    for gy in range(0, H, 40):
        d.line([(0, gy), (W, gy)], fill=(38, 36, 32) if gy % 200 else (46, 43, 38), width=1)
    nch = 23; n = W
    t = np.arange(n) / 256 * 1.2
    onset = int(W * 0.58)
    for c in range(nch):
        base = 120 + c * (H - 240) / (nch - 1)
        x = pink(n, r) * 7
        x += 6 * np.sin(2 * np.pi * 10 * t + r.random() * 6) * (fbm1d(n, c + 200, 5, 6) > 0.5)
        sw = np.zeros(n)
        idx = np.arange(onset, n)
        ph = 2 * np.pi * (2.8 + 0.4 * r.random()) * t[idx] + r.random() * 6
        spike = np.exp(-((np.mod(ph, 2 * np.pi) - 0.6) / 0.25) ** 2) * 2.6 - 0.9 * np.sin(np.mod(ph, 2 * np.pi) / 2) ** 2
        ramp = np.clip((idx - onset) / 160, 0, 1)
        sw[idx] = spike * ramp * (6 + 12 * r.random()) * (0.6 + 0.8 * fbm1d(idx.size, c + 500, 4, 3))
        x = x + sw
        y = base + x * 2.2
        pts = list(zip(np.arange(n), y))
        col = (236, 226, 196) if c % 5 else (214, 150, 104)
        d.line(pts, fill=col, width=3, joint="curve")
    # perspective tilt: sheet seen at a raking angle
    pa = [(0, 0), (w, 0), (w, h), (0, h)]
    pb = [(380, 250), (W - 60, -40), (W - 20, H + 20), (140, H - 160)]
    img = paper.transform((w, h), Image.PERSPECTIVE, find_coeffs(pa, pb), Image.BICUBIC)
    sharp = np.asarray(img).astype(float) / 255
    blur = np.asarray(img.filter(ImageFilter.GaussianBlur(16))).astype(float) / 255
    yy, xx = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    focus = np.clip(np.abs((yy * 0.55 + xx * 0.45) - 0.62) * 3.4, 0, 1) ** 1.3
    a = sharp * (1 - focus[..., None]) + blur * focus[..., None]
    light = np.exp(-(((xx - 0.72) * 1.5) ** 2 + ((yy - 0.45) * 1.9) ** 2))[..., None]
    a = a * (0.45 + 0.95 * light) + PEACH * 0.07 * light
    veil = np.clip(1 - np.exp(-(((xx - 0.30) * 2.2) ** 2 + ((yy - 0.55) * 2.0) ** 2)) * 0.55, 0.42, 1)
    a = a * veil[..., None]
    a = grade(a, 0.25, 0.75)
    return finish(a, grain=0.03, canvas=0.008, seed=9, vignette=0.55)


# ---------------------------------------------------------------- brain portrait
def brain(w=2400, h=1500):
    r = np.random.default_rng(12)
    S = 1100
    yy, xx = np.mgrid[0:S, 0:S] / S - 0.5
    warp = fbm(S, S, 77, 3, 2)
    gy = fbm(S, S, 78, 3, 3)
    # whole-brain egg outline (top view), wider posteriorly, then midline fissure
    ry = 0.44
    rx = 0.33 * (1 + 0.10 * (yy / ry))
    e = (np.abs(xx) / rx) ** 2.3 + (np.abs(yy) / ry) ** 2.1
    mask = np.clip((1 - e) * 14, 0, 1)
    fiss = 1 - np.exp(-(np.abs(xx + 0.004 * np.sin(yy * 30)) / 0.008) ** 2)
    mask *= fiss
    field = gy * 1.6 + 0.9 * warp + 0.55 * np.abs(xx) + 0.25 * yy
    sul = np.exp(-(np.sin(np.pi * 7 * field) ** 2) / 0.16)
    edge = np.clip(ndimage.gaussian_filter(mask, 2.5) * (1 - ndimage.gaussian_filter(mask, 2.5)) * 4, 0, 1)
    shade = np.clip(1 - (np.abs(xx) / rx) ** 6, 0.3, 1)
    dens = mask * (0.9 * (1 - sul) ** 2 + 0.03) * shade
    dens = np.clip(dens + edge * 0.9, 0, 1)
    light = np.clip(1.15 - np.sqrt(xx ** 2 + (yy + 0.1) ** 2) * 1.6, 0.2, 1)
    dens *= light
    N = 110000
    py = r.integers(0, S, N * 3); px = r.integers(0, S, N * 3)
    keep = r.random(N * 3) < dens[py, px]
    py, px = py[keep][:N], px[keep][:N]
    canvas = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(canvas)
    scale = h * 0.95 / S
    ox = (w - S * scale) / 2; oy = (h - S * scale) / 2
    for a, b in zip(px, py):
        X = ox + a * scale; Y = oy + b * scale
        d.point((X, Y), fill=int(150 + 80 * r.random()))
    pts = np.asarray(canvas.filter(ImageFilter.GaussianBlur(0.7))).astype(float) / 255
    bg = fbm(h, w, 5, 6, 4)
    Y, X = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    base = CHAR * (0.9 + 0.35 * bg[..., None])
    glow = np.exp(-(((X - 0.5) * 2.4) ** 2 + ((Y - 0.42) * 2.6) ** 2))[..., None]
    img = base + glow * 0.06 + pts[..., None] * (CREAM * 0.75) * (0.5 + 0.6 * glow)
    img *= np.clip(1.25 - Y * 0.9, 0.35, 1)[..., None]
    return finish(img, grain=0.025, canvas=0.0, seed=4, vignette=0.5)


# ---------------------------------------------------------------- plates (matplotlib)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
font_manager.fontManager.addfont(FONT_MED)
plt.rcParams.update({
    "font.family": "Inter", "font.size": 13, "text.color": "#fffde0",
    "axes.facecolor": "#181818", "figure.facecolor": "#181818", "axes.edgecolor": "#4a4a44",
    "axes.labelcolor": "#b9b8a6", "xtick.color": "#8f8e82", "ytick.color": "#8f8e82",
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8,
})
CM = LinearSegmentedColormap.from_list("atlas", ["#141414", "#22302f", "#3f5c59", "#b98466", "#f1c29c", "#fffde0"])
CR, PC, TL, PK = "#fffde0", "#e9b892", "#7fa19c", "#f65893"


def fig_to_arr(fig):
    fig.canvas.draw()
    a = np.asarray(fig.canvas.buffer_rgba())[..., :3].astype(float) / 255
    plt.close(fig); return a


def label(ax, txt, x=0.0, y=1.04):
    ax.text(x, y, txt.upper(), transform=ax.transAxes, fontsize=11, color="#b9b8a6")


def plate_diffusion():
    r = np.random.default_rng(1)
    fig, axes = plt.subplots(4, 5, figsize=(20.72, 12), dpi=100, sharex=True)
    n = 512; t = np.arange(n) / 256
    sigs = [pink(n, r) * 0.6 + np.sin(2 * np.pi * 9 * t + k) * 0.5 for k in range(4)]
    steps = [0, 0.25, 0.5, 0.75, 1.0]
    for j, s in enumerate(steps):
        for i in range(4):
            ax = axes[i, j]
            noise = r.normal(size=n)
            x = np.sqrt(1 - s ** 1.5) * sigs[i] + np.sqrt(s ** 1.5) * noise * 1.2
            ax.plot(t, x, color=CR if j < 4 else PK, lw=0.9)
            ax.set_yticks([]); ax.set_ylim(-4, 4)
            for sp in ax.spines.values(): sp.set_visible(False)
            ax.tick_params(length=0, labelsize=10)
            if i == 0: label(ax, f"t = {int(s*1000)}", y=1.12)
    fig.text(0.06, 0.95, "FORWARD PROCESS  ·  x₀ → x_T  ·  MULTICHANNEL EEG WINDOW (2 S, 256 HZ)", fontsize=13, color="#b9b8a6")
    fig.text(0.06, 0.03, "LEARN  pθ(x | state)          WEIGH  S(x) = log pθ(x | pre-ictal) − log pθ(x | baseline)", fontsize=13, color=PC)
    fig.subplots_adjust(0.06, 0.09, 0.97, 0.88, wspace=0.08, hspace=0.25)
    return fig_to_arr(fig)


def plate_dbs():
    r = np.random.default_rng(2)
    fig, axes = plt.subplots(2, 1, figsize=(20.72, 12), dpi=100)
    n = 24000; t = np.arange(n) / 24000
    out = pink(n, r, 0.8) * 4
    inn = pink(n, r, 0.6) * 9 + r.normal(size=n) * 4
    for k in r.choice(n - 40, 260, replace=False):
        inn[k:k + 24] += -60 * np.exp(-((np.arange(24) - 6) / 2.5) ** 2) + 25 * np.exp(-((np.arange(24) - 13) / 4) ** 2)
    for k in r.choice(n - 40, 30, replace=False):
        out[k:k + 24] += -35 * np.exp(-((np.arange(24) - 6) / 2.5) ** 2)
    for ax, x, name, c in [(axes[0], out, "Out-STN  ·  depth −6.0 mm  ·  quiet background", TL),
                           (axes[1], inn, "In-STN  ·  depth −1.5 mm  ·  dense multi-unit activity", PC)]:
        ax.plot(t * 1000, x, color=c, lw=0.6)
        ax.set_ylim(-80, 50); label(ax, name)
        ax.set_ylabel("µV")
    axes[1].set_xlabel("time (ms)")
    fig.text(0.06, 0.95, "MICROELECTRODE RECORDING  ·  SUBTHALAMIC NUCLEUS ENTRY  ·  ILLUSTRATIVE", fontsize=13, color="#b9b8a6")
    fig.subplots_adjust(0.06, 0.08, 0.97, 0.88, hspace=0.35)
    return fig_to_arr(fig)


def plate_hht():
    r = np.random.default_rng(3)
    fc = np.linspace(1, 40, 300); fa = np.linspace(0.1, 12, 220)
    F, A = np.meshgrid(fc, fa)
    Z = np.exp(-((F - 6.5) / 2.5) ** 2 - ((A - 3) / 1.3) ** 2) * 1.0
    Z += 0.7 * np.exp(-((F - 10) / 1.6) ** 2 - ((A - 1) / 0.8) ** 2)
    Z += 0.45 * np.exp(-((F - 22) / 4) ** 2 - ((A - 5) / 2) ** 2)
    Z += 0.08 * ndimage.gaussian_filter(r.random(Z.shape), 3) * 5
    fig, ax = plt.subplots(figsize=(20.72, 12), dpi=100)
    ax.imshow(Z, origin="lower", aspect="auto", extent=[fc[0], fc[-1], fa[0], fa[-1]], cmap=CM)
    ax.set_xlabel("carrier frequency (Hz)"); ax.set_ylabel("amplitude-modulation frequency (Hz)")
    fig.text(0.06, 0.95, "HOLO-HILBERT SPECTRAL ANALYSIS  ·  TEMPORAL LOBE EPILEPSY EEG  ·  ILLUSTRATIVE", fontsize=13, color="#b9b8a6")
    fig.subplots_adjust(0.07, 0.09, 0.97, 0.9)
    return fig_to_arr(fig)


def plate_not():
    r = np.random.default_rng(4)
    fig = plt.figure(figsize=(20.72, 12), dpi=100)
    ax = fig.add_axes([0.06, 0.35, 0.91, 0.53]); ax2 = fig.add_axes([0.06, 0.09, 0.91, 0.18], sharex=ax)
    T = 1000
    for i in range(80):
        left = i < 40
        base = 8
        for t0 in range(0, T, 1):
            stim = 200 <= t0 < 650
            rate = base
            if stim: rate = 45 if left else 2.5
            if r.random() < rate / 1000:
                ax.plot([t0], [i], "|", color=PC if left else TL, ms=7, mew=1.3)
    ax.axvspan(200, 650, color="#fffde0", alpha=0.04)
    ax.set_yticks([20, 60]); ax.set_yticklabels(["NOT contra", "NOT ipsi"])
    ax.text(205, 82, "MONOCULAR STIMULUS", color=CR, fontsize=11)
    v = -70 + np.cumsum(r.normal(0, 0.6, T)); v = ndimage.gaussian_filter1d(v, 4)
    v = -70 + (v - v.mean()) * 0.6
    v[200:650] -= 6 * (1 - np.exp(-np.arange(450) / 40))
    ax2.plot(np.arange(T), v, color=TL, lw=1.2); ax2.set_ylabel("Vm (mV)")
    ax2.set_xlabel("time (ms)")
    fig.text(0.06, 0.95, "LIF NETWORK  ·  NUCLEUS OF THE OPTIC TRACT, DIDELPHIS AURITA  ·  CROSSED INHIBITION", fontsize=13, color="#b9b8a6")
    return fig_to_arr(fig)


def plate_mu():
    r = np.random.default_rng(5)
    t = np.linspace(-1, 3, 400); f = np.linspace(4, 35, 200)
    T, F = np.meshgrid(t, f)
    Z = -1.2 * np.exp(-((F - 10.5) / 1.8) ** 2) * (1 / (1 + np.exp(-(T - 0.25) * 8))) * np.exp(-np.clip(T - 2.2, 0, None))
    Z += -0.6 * np.exp(-((F - 20) / 3) ** 2) * (1 / (1 + np.exp(-(T - 0.35) * 8)))
    Z += 0.15 * ndimage.gaussian_filter(r.normal(size=Z.shape), 4) * 4
    fig, ax = plt.subplots(figsize=(20.72, 12), dpi=100)
    ax.imshow(Z, origin="lower", aspect="auto", extent=[t[0], t[-1], f[0], f[-1]], cmap=CM.reversed())
    ax.axvline(0, color=CR, lw=0.8, ls=(0, (2, 4)))
    ax.text(0.04, 33, "ACTION OBSERVATION ONSET", color=CR, fontsize=11)
    ax.set_xlabel("time (s)"); ax.set_ylabel("frequency (Hz)")
    fig.text(0.06, 0.95, "MU RHYTHM (8–13 HZ) DESYNCHRONIZATION  ·  PARKINSON'S DISEASE  ·  ILLUSTRATIVE", fontsize=13, color="#b9b8a6")
    fig.subplots_adjust(0.07, 0.09, 0.97, 0.9)
    return fig_to_arr(fig)


def plate_amox():
    r = np.random.default_rng(6)
    t = np.linspace(0, 300, 400)
    k1, k2, k3 = 0.025, 0.006, 0.004
    S = np.exp(-k1 * t)
    P = (k1 / (k2 + k3 - k1)) * (np.exp(-k1 * t) - np.exp(-(k2 + k3) * t)) * 1.0
    P = P / P.max() * 0.62
    H = 1 - S - P
    fig, ax = plt.subplots(figsize=(20.72, 12), dpi=100)
    for y, c, n in [(S, TL, "6-APA (substrate)"), (P, PC, "amoxicillin"), (H, "#8f8e82", "hydrolysis products")]:
        ax.plot(t, y, color=c, lw=2.2, label=n)
        ts = np.linspace(10, 290, 12)
        ax.plot(ts, np.interp(ts, t, y) + r.normal(0, 0.02, 12), "o", color=c, ms=7, mfc="none", mew=1.5)
    ax.set_xlabel("time (min)"); ax.set_ylabel("normalized concentration")
    leg = ax.legend(frameon=False, loc="center right", fontsize=13)
    for tx in leg.get_texts(): tx.set_color(CR)
    fig.text(0.06, 0.95, "ENZYMATIC SYNTHESIS IN A BATCH REACTOR  ·  MODEL VS. EXPERIMENT  ·  ILLUSTRATIVE", fontsize=13, color="#b9b8a6")
    fig.subplots_adjust(0.07, 0.09, 0.97, 0.9)
    return fig_to_arr(fig)


def save_plate(arr, name):
    arr = finish(arr, grain=0.018, canvas=0.0, seed=hash(name) % 100, vignette=0.12)
    save(arr, name + ".jpg", 86)
    th = Image.fromarray((arr * 255).astype(np.uint8)).resize((134, 96), Image.LANCZOS)
    th.save(os.path.join(OUT, name + "-thumb.jpg"), quality=82)


if __name__ == "__main__":
    which = set(sys.argv[2:]) or {"hero", "land", "brain", "plates"}
    if "hero" in which:
        save(hero(), "hero-eeg.jpg", 82)
    if "land" in which:
        save(landscape(2400, 1300, 21, horizon=0.70, sun_x=0.5), "closing-landscape.jpg")
        save(landscape(1860, 1050, 33, horizon=0.66, building=True, sun_x=0.7), "argument-river.jpg")
        H = 1350; hz = 0.74
        ridge = spectrum_ridge(2400, hz)
        save(landscape(2400, H, 44, horizon=hz, ridge=ridge, river=True, sun_x=0.3), "aperiodic-landscape.jpg")
    if "brain" in which:
        save(brain(), "brain-portrait.jpg", 84)
    if "plates" in which:
        save_plate(plate_diffusion(), "plate-diffusion")
        save_plate(plate_not(), "plate-not")
        save_plate(plate_dbs(), "plate-dbs")
        save_plate(plate_hht(), "plate-hht")
        save_plate(plate_mu(), "plate-mu")
        save_plate(plate_amox(), "plate-amox")


# ---------------------------------------------------------------- neurons (brain imagery)
def grow(d, x, y, ang, length, width, depth, r, col, kind="dend", scale=1.0):
    if depth <= 0 or length < 3 * scale:
        return
    segs = max(3, int(length / (6 * scale)))
    px, py = x, y
    for i in range(segs):
        ang += r.normal(0, 0.12)
        nx = px + np.cos(ang) * length / segs
        ny = py - np.sin(ang) * length / segs
        w = max(1, width * (1 - 0.5 * i / segs))
        d.line([(px, py), (nx, ny)], fill=col, width=int(round(w)))
        if kind == "dend" and r.random() < 0.06:  # spines
            sa = ang + r.choice([-1, 1]) * 1.4
            d.line([(nx, ny), (nx + np.cos(sa) * 4 * scale, ny - np.sin(sa) * 4 * scale)], fill=col, width=1)
        px, py = nx, ny
    nb = 2 if r.random() < 0.85 else 3
    for k in range(nb):
        spread = r.uniform(0.25, 0.65)
        na = ang + (k - (nb - 1) / 2) * spread * 1.3 + r.normal(0, 0.1)
        grow(d, px, py, na, length * r.uniform(0.62, 0.82), width * 0.7, depth - 1, r, col, kind, scale)


def neuron(d, cx, cy, s, r, col):
    """Pyramidal neuron: apical dendrite + tuft, basal dendrites, axon."""
    tri = [(cx - 14 * s, cy + 10 * s), (cx + 14 * s, cy + 10 * s), (cx, cy - 20 * s)]
    d.polygon(tri, fill=col)
    d.ellipse([cx - 11 * s, cy - 8 * s, cx + 11 * s, cy + 12 * s], fill=col)
    # apical trunk
    px, py, ang = cx, cy - 18 * s, np.pi / 2
    trunk = int(34 + r.integers(0, 10))
    for i in range(trunk):
        ang = np.pi / 2 + r.normal(0, 0.05)
        nx, ny = px + np.cos(ang) * 8 * s, py - np.sin(ang) * 8 * s
        d.line([(px, py), (nx, ny)], fill=col, width=max(1, int(6 * s * (1 - i / trunk * 0.6))))
        if i > 6 and r.random() < 0.18:  # oblique dendrites
            sgn = r.choice([-1, 1])
            grow(d, nx, ny, np.pi / 2 + sgn * r.uniform(0.7, 1.2), r.uniform(40, 80) * s, 2.2 * s, 3, r, col, scale=s)
        px, py = nx, ny
    for k in range(5):  # tuft
        grow(d, px, py, np.pi / 2 + (k - 2) * 0.45 + r.normal(0, .1), r.uniform(60, 110) * s, 2.6 * s, 5, r, col, scale=s)
    for k in range(6):  # basal
        a = -np.pi / 2 + (k - 2.5) * 0.55 + r.normal(0, .15)
        grow(d, cx + np.cos(a) * 10 * s, cy - np.sin(a) * 10 * s, a, r.uniform(50, 95) * s, 3 * s, 4, r, col, scale=s)
    # axon with collaterals
    px, py, ang = cx, cy + 12 * s, -np.pi / 2
    for i in range(70):
        ang = -np.pi / 2 + r.normal(0, 0.08) + 0.15 * np.sin(i / 9)
        nx, ny = px + np.cos(ang) * 9 * s, py - np.sin(ang) * 9 * s
        d.line([(px, py), (nx, ny)], fill=col, width=max(1, int(1.6 * s)))
        if i % 17 == 9:
            grow(d, nx, ny, -np.pi / 2 + r.choice([-1, 1]) * 1.1, 60 * s, 1.2 * s, 3, r, col, "axon", s)
        px, py = nx, ny


def neural_layer(w, h, seed, items, blur):
    r = np.random.default_rng(seed)
    L = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(L)
    for (cx, cy, s, v) in items:
        neuron(d, cx * w, cy * h, s, r, int(v))
    arr = np.asarray(L.filter(ImageFilter.GaussianBlur(blur))).astype(float) / 255
    return arr


def neural_background(w, h, seed, horizon=0.72, glow_x=0.5):
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    t = np.clip(y / horizon, 0, 1)[..., None]
    base = TEAL_DK * 0.55 * (1 - t) + (TEAL * 0.9) * t
    glow = np.exp(-(((x - glow_x) * 1.6) ** 2 + ((y - horizon) * 3.2) ** 2))[..., None]
    base = base + glow * (PEACH * 1.02 - base) * 0.9
    tex = fbm(h, w, seed, 6, 3, aniso=0.5)[..., None]
    mist = fbm(h, w, seed + 3, 6, 2, aniso=0.3)[..., None]
    base = base * (0.82 + 0.3 * tex) + PEACH_HI * 0.12 * np.clip(mist - 0.5, 0, 1) * glow
    dark = np.clip((y - horizon) / (1 - horizon + 1e-6), 0, 1)[..., None]
    base = base * (1 - 0.55 * dark ** 1.3)
    return base, glow


def composite_neurons(base, glow, layers):
    img = base.copy()
    for arr, col, a, lit in layers:
        c = np.array(col)
        tone = c * (1 - lit) + PEACH_HI * lit
        img = img * (1 - arr[..., None] * a) + tone * arr[..., None] * a + glow * arr[..., None] * a * 0.25
    return img


def neuron_portrait(w=1860, h=1050):
    base, glow = neural_background(w, h, 501, horizon=0.78, glow_x=0.62)
    far = neural_layer(w, h, 11, [(0.12, 0.70, 0.9, 200), (0.30, 0.82, 0.7, 180), (0.86, 0.74, 0.8, 190), (0.95, 0.9, 0.6, 160)], 9)
    mid = neural_layer(w, h, 12, [(0.22, 0.86, 1.2, 230), (0.80, 0.88, 1.3, 230)], 3.5)
    hero = neural_layer(w, h, 13, [(0.55, 0.80, 2.0, 255)], 0.8)
    img = composite_neurons(base, glow, [(far, TEAL * 1.4, .55, .35), (mid, PEACH * 0.9, .7, .4), (hero, CREAM, .95, .5)])
    img = painterly(img, 3)
    img = grade(img, 0.18, 1.0)
    return finish(img, grain=0.03, canvas=0.012, seed=31, vignette=0.4)


def neural_forest(w=2400, h=1300):
    base, glow = neural_background(w, h, 777, horizon=0.80, glow_x=0.5)
    r = np.random.default_rng(5)
    far = [(x, 0.84 + r.uniform(-.02, .03), r.uniform(.55, .8), 170) for x in np.linspace(0.02, 0.98, 14) + r.normal(0, .015, 14)]
    mid = [(x, 0.90 + r.uniform(-.02, .03), r.uniform(1.0, 1.3), 220) for x in [0.08, 0.27, 0.46, 0.66, 0.88]]
    near = [(0.17, 1.02, 2.1, 255), (0.83, 1.04, 2.3, 255)]
    a = neural_layer(w, h, 21, far, 7)
    b = neural_layer(w, h, 22, mid, 3)
    c = neural_layer(w, h, 23, near, 1.0)
    img = composite_neurons(base, glow, [(a, TEAL * 1.5, .5, .45), (b, PEACH * 0.85, .65, .35), (c, TEAL_DK * 0.5, .9, .08)])
    img = painterly(img, 3)
    img = grade(img, 0.18, 1.0)
    return finish(img, grain=0.03, canvas=0.012, seed=41, vignette=0.35)


if __name__ == "__main__" and "neurons" in set(sys.argv[2:]):
    save(neuron_portrait(), "about-neuron.jpg", 84)
    save(neural_forest(), "closing-neurons.jpg", 84)


# ---------------------------------------------------------------- lateral brain engraving (About)
from scipy.interpolate import splprep, splev


def smooth_poly(pts, S, n=400):
    p = np.array(pts + [pts[0]], float)
    tck, _ = splprep([p[:, 0], p[:, 1]], s=0, per=True)
    x, y = splev(np.linspace(0, 1, n), tck)
    return [((xi + 0.5) * S, (yi + 0.5) * S) for xi, yi in zip(x, y)]


def poly_mask(pts, S):
    im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(im).polygon(smooth_poly(pts, S), fill=255)
    return np.asarray(im).astype(float) / 255


def brain_lateral(w=1860, h=1050):
    r = np.random.default_rng(88)
    S = 1000
    yy, xx = np.mgrid[0:S, 0:S] / S - 0.5
    cer = poly_mask([(-0.40, 0.02), (-0.38, -0.10), (-0.30, -0.20), (-0.18, -0.27), (-0.02, -0.30), (0.14, -0.28),
                     (0.27, -0.21), (0.36, -0.10), (0.40, 0.02), (0.38, 0.10), (0.30, 0.12), (0.18, 0.11), (0.08, 0.15),
                     (0.00, 0.18), (-0.10, 0.185), (-0.18, 0.15), (-0.225, 0.085), (-0.26, 0.065), (-0.33, 0.09), (-0.39, 0.07)], S)
    cb = poly_mask([(0.13, 0.14), (0.24, 0.115), (0.34, 0.125), (0.385, 0.185), (0.34, 0.255), (0.23, 0.28), (0.14, 0.245), (0.11, 0.19)], S)
    st = poly_mask([(0.03, 0.14), (0.12, 0.15), (0.135, 0.24), (0.11, 0.36), (0.06, 0.37), (0.04, 0.25)], S)
    cb *= 1 - cer; st *= (1 - cer) * (1 - cb)
    # volume shading from distance to the outline, lit from upper left
    dist = ndimage.distance_transform_edt(cer > 0.5) / 120
    vol = np.clip(dist, 0, 1) ** 0.5
    light = np.clip(0.75 - 1.3 * (xx * 0.35 + yy * 0.95), 0.25, 1)
    warp = fbm(S, S, 91, 3, 2); gy = fbm(S, S, 92, 4, 3)
    field = gy * 1.5 + 0.8 * warp + 0.6 * yy
    sul = np.exp(-(np.sin(np.pi * 12 * field) ** 2) / 0.09)
    syl_y = 0.065 - 0.30 * (xx + 0.24) + 0.05 * (xx + 0.24) ** 2 * 8 + 0.012 * np.sin(xx * 40)
    syl = np.exp(-((yy - syl_y) / 0.009) ** 2) * (xx > -0.25) * (xx < 0.12)
    cen_x = 0.03 - 0.30 * (yy + 0.30) + 0.014 * np.sin(yy * 55)
    cen = np.exp(-((xx - cen_x) / 0.006) ** 2) * (yy < 0.0) * (yy > -0.31)
    dens = cer * ((0.2 + 0.8 * vol) * light) ** 1.4 * (1 - 0.95 * sul) * (1 - 0.95 * syl) * (1 - 0.95 * cen)
    folia = 0.5 + 0.5 * np.sin(((xx - 0.25) ** 2 + (yy - 0.12) ** 2) ** 0.5 * 220)
    dens += cb * (0.2 + 0.65 * folia) * light * 0.85 + st * 0.5 * light
    outline = ndimage.gaussian_filter(np.maximum(cer, np.maximum(cb, st)), 1.6)
    dens = np.clip(dens + np.clip(outline * (1 - outline) * 4, 0, 1) * 0.8, 0, 1)
    N = 170000
    py = r.integers(0, S, N * 4); px = r.integers(0, S, N * 4)
    keep = r.random(N * 4) < dens[py, px]
    py, px = py[keep][:N], px[keep][:N]
    L = Image.new("L", (w, h), 0); d = ImageDraw.Draw(L)
    sc = h * 1.22 / S; ox = w * 0.57 - S * sc / 2; oy = h * 0.53 - S * sc / 2
    vals = r.integers(200, 256, px.size)
    for a2, b2, v in zip(px, py, vals):
        d.point((ox + a2 * sc, oy + b2 * sc), fill=int(v))
    pts = np.asarray(L.filter(ImageFilter.GaussianBlur(0.55))).astype(float) / 255
    Y, X = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    bg = fbm(h, w, 61, 6, 3)[..., None]
    glow = np.exp(-(((X - 0.42) * 1.3) ** 2 + ((Y - 0.35) * 1.5) ** 2))[..., None]
    base = (CHAR * 0.75 + TEAL_DK * 0.35) * (0.85 + 0.35 * bg) + glow * (PEACH * 0.35) * 0.6
    ink = PEACH_HI * (0.75 + 0.45 * glow)
    img = base * (1 - pts[..., None]) + ink * pts[..., None] * 1.05
    img = grade(img, 0.12, 1.0)
    return finish(img, grain=0.026, canvas=0.008, seed=52, vignette=0.5)


if __name__ == "__main__" and "lateral" in set(sys.argv[2:]):
    save(brain_lateral(), "about-brain.jpg", 85)


# ---------------------------------------------------------------- phase-space attractor (About)
def lorenz(n, dt=0.004, s=10.0, r=28.0, b=8 / 3):
    out = np.empty((n, 3)); v = np.array([1.0, 1.0, 20.0])
    f = lambda v: np.array([s * (v[1] - v[0]), v[0] * (r - v[2]) - v[1], v[0] * v[1] - b * v[2]])
    for i in range(n):
        k1 = f(v); k2 = f(v + dt / 2 * k1); k3 = f(v + dt / 2 * k2); k4 = f(v + dt * k3)
        v = v + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4); out[i] = v
    return out[2000:]


def attractor(w=1860, h=1050):
    P = lorenz(260000)
    P = P - P.mean(0)
    a = np.deg2rad(28)
    Q = np.stack([P[:, 0] * np.cos(a) + P[:, 1] * np.sin(a), P[:, 2], -P[:, 0] * np.sin(a) + P[:, 1] * np.cos(a)], 1)
    depth = (Q[:, 2] - Q[:, 2].min()) / np.ptp(Q[:, 2])
    sc = h * 0.80 / np.ptp(Q[:, 1])
    X = w * 0.60 + Q[:, 0] * sc
    Y = h * 0.50 - Q[:, 1] * sc
    # densify the path (sub-pixel accumulation of interpolated samples)
    t = np.linspace(0, 1, 6)[:-1]
    Xi = (X[:-1, None] * (1 - t) + X[1:, None] * t).ravel()
    Yi = (Y[:-1, None] * (1 - t) + Y[1:, None] * t).ravel()
    Di = np.repeat(depth[:-1], t.size)
    acc_n = np.zeros((h, w)); acc_f = np.zeros((h, w))
    xi = np.clip(Xi.astype(int), 0, w - 1); yi = np.clip(Yi.astype(int), 0, h - 1)
    np.add.at(acc_n, (yi, xi), Di)          # near strands
    np.add.at(acc_f, (yi, xi), 1 - Di)      # far strands
    acc_f = ndimage.gaussian_filter(acc_f, 1.6)
    acc_n = ndimage.gaussian_filter(acc_n, 0.55)
    tm = lambda a, k: 1 - np.exp(-a / k)
    near = tm(acc_n, 8.0); far = tm(acc_f, 14.0)
    Yg, Xg = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]
    bg = fbm(h, w, 71, 6, 3)[..., None]
    glow = np.exp(-(((Xg - 0.6) * 1.5) ** 2 + ((Yg - 0.5) * 1.8) ** 2))[..., None]
    base = CHAR * (0.9 + 0.25 * bg) + glow * (TEAL * 0.18)
    img = base + far[..., None] * (TEAL * 0.9 + PEACH * 0.25) * 0.55 + near[..., None] * (PEACH_HI * 0.55 + CREAM * 0.45) * 0.95
    # the signal it comes from: one coordinate as a faint time series along the lower left
    L = Image.new("L", (w, h), 0); d = ImageDraw.Draw(L)
    sig = P[:5200:4, 0]; sig = (sig - sig.mean()) / np.ptp(sig)
    xs = np.linspace(w * 0.06, w * 0.46, sig.size); ys = h * 0.86 - sig * h * 0.07
    d.line(list(zip(xs, ys)), fill=150, width=2)
    sl = np.asarray(L.filter(ImageFilter.GaussianBlur(0.6))).astype(float)[..., None] / 255
    img = img * (1 - sl * .6) + CREAM * sl * .6
    img = grade(img, 0.12, 1.0)
    return finish(img, grain=0.022, canvas=0.0, seed=73, vignette=0.45)


if __name__ == "__main__" and "attractor" in set(sys.argv[2:]):
    save(attractor(), "about-attractor.jpg", 86)
