"""Ground, cut earth and stone walls painted with numpy once, then used as pictures: far quicker to draw than live noise."""
import numpy as np
from lib import *


def cloud(h, w, beta=1.8, seed=0, lo=0.0, stretch=1.0):
    """Repeating cloud pattern, 0-1, mean 0.5."""
    rng = np.random.default_rng(seed)
    f = np.fft.rfft2(rng.normal(size=(h, w)))
    fy, fx = np.fft.fftfreq(h)[:, None] * h * stretch, np.fft.rfftfreq(w)[None] * w * (h / w)
    r = np.hypot(fy, fx)
    g = np.where(r > lo, 1 / np.maximum(r, 1) ** beta, 0)
    x = np.fft.irfft2(f * g, (h, w))
    x = (x - x.mean()) / x.std()
    return np.clip(0.5 + x * 0.18, 0, 1)


def picture(name, rgb, data=False):
    h, w = rgb.shape[:2]
    if rgb.ndim == 2:
        rgb = np.repeat(rgb[..., None], 3, 2)
    img = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px.reshape(-1))
    img.update()
    img.pack()
    return img


def pictured(name, col, hgt, size, mode, bump=0.7, dist=0.05, rough=0.94, space="world", tint=None):
    """Material from a colour and a height picture. size: metres covered; mode: xy, xz, wall or cave."""
    m, n = new_mat(name)
    c = n("ShaderNodeNewGeometry").outputs["Position"] if space == "world" else n("ShaderNodeTexCoord").outputs["Object"]
    s = n("ShaderNodeSeparateXYZ", {0: c})
    X, Y, Z = (s.outputs[k] for k in "XYZ")
    a, b = {"xy": (X, Y), "xz": (X, Z), "wall": (n.math("ADD", X, Y), Z), "cave": (n.math("ADD", X, n.math("MULTIPLY", Y, 0.6)), n.math("ADD", Z, n.math("MULTIPLY", Y, 0.7)))}[mode]
    v = n("ShaderNodeCombineXYZ", {"X": n.math("DIVIDE", a, size[0]), "Y": n.math("DIVIDE", b, size[1])}).outputs[0]
    t = lambda im: n("ShaderNodeTexImage", {"Vector": v}, image=im, interpolation="Linear").outputs["Color"]
    colour = t(picture(name + "c", col))
    if tint:
        colour = n("ShaderNodeMix", {6: colour, 7: (*tint, 1), 0: 1.0}, data_type="RGBA", blend_type="MULTIPLY").outputs[2]
    bm = n("ShaderNodeBump", {"Strength": bump, "Distance": dist, "Height": t(picture(name + "h", hgt, True))}).outputs[0]
    return finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": colour, "Roughness": rough, "Normal": bm}).outputs[0])


def bands(d, stops):
    p = [s[0] for s in stops]
    return np.stack([np.interp(d, p, [s[1][k] for s in stops]) for k in range(3)], -1)


def scatter(col, hgt, count, rmin, rmax, colours, seed, zfade=None):
    """Half-buried stones, drawn with their own shading and height."""
    rng = np.random.default_rng(seed)
    h, w = hgt.shape
    for _ in range(count):
        r = rmin + (rmax - rmin) * rng.random() ** 3
        a, th = rng.uniform(0.55, 0.95), rng.uniform(0, math.pi)
        cx, cy = rng.integers(0, w), rng.integers(0, h)
        k = int(r * 1.4) + 2
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
        u, v = xx * math.cos(th) + yy * math.sin(th), (-xx * math.sin(th) + yy * math.cos(th)) / a
        an = np.arctan2(v, u)
        rr = r * (1 + 0.10 * np.sin(an * 3 + th * 5) + 0.06 * np.sin(an * 5 + th * 11))
        q = np.hypot(u, v) / rr
        m = np.clip((1 - q) * r * 0.6, 0, 1)
        iy, ix = (cy + yy) % h, (cx + xx) % w
        c = np.array(colours[rng.integers(len(colours))]) * rng.uniform(0.7, 1.25)
        ring_ = np.clip(1 - np.abs(q - 1.05) * r * 0.35, 0, 1) * 0.55                  # dark gap around the stone
        base = col[iy, ix] * (1 - ring_[..., None])
        col[iy, ix] = base * (1 - m[..., None]) + c * m[..., None] * (0.8 + 0.4 * hgt[iy, ix][..., None])
        hgt[iy, ix] = np.maximum(hgt[iy, ix] * (1 - 0.6 * ring_), m * (0.55 + 0.75 * np.sqrt(np.clip(1 - q * q, 0, 1))))


def strata(chalk=False, name="strata"):
    """Cut earth, 16 m wide and 8 m deep, layer upon layer."""
    H_, W_ = 1024, 2048
    z = (1 - (np.arange(H_) + 0.5) / H_)[:, None] * 8.0                               # depth in metres; row 0 is the bottom
    d = z + (cloud(H_, W_, 2.6, 1) - 0.5) * 1.5 + (cloud(H_, W_, 1.7, 2) - 0.5) * 0.25
    if not chalk:
        stops = [(0.0, (0.115, 0.062, 0.030)), (0.22, (0.150, 0.080, 0.038)), (0.30, (0.330, 0.185, 0.085)), (0.80, (0.400, 0.235, 0.110)), (0.86, (0.215, 0.112, 0.055)),
                 (1.25, (0.250, 0.130, 0.062)), (1.32, (0.470, 0.305, 0.155)), (1.62, (0.430, 0.270, 0.135)), (1.70, (0.275, 0.150, 0.075)), (2.45, (0.330, 0.190, 0.095)),
                 (2.55, (0.200, 0.105, 0.055)), (3.10, (0.260, 0.145, 0.075)), (3.2, (0.400, 0.255, 0.135)), (4.2, (0.300, 0.180, 0.095)), (8, (0.16, 0.095, 0.055))]
    else:
        stops = [(0.0, (0.50, 0.435, 0.325)), (0.9, (0.56, 0.495, 0.375)), (1.0, (0.42, 0.355, 0.255)), (1.15, (0.58, 0.51, 0.39)), (2.6, (0.52, 0.455, 0.34)), (2.7, (0.38, 0.32, 0.23)), (2.9, (0.55, 0.485, 0.365)), (5.0, (0.48, 0.415, 0.31)), (6.2, (0.56, 0.495, 0.375)), (8, (0.50, 0.435, 0.325))]
    grain, mid = cloud(H_, W_, 0.9, 3, 20), cloud(H_, W_, 1.5, 4, 4)
    col = bands(d, stops) * (0.45 + 0.65 * grain + 0.45 * mid)[..., None]
    hgt = 0.12 * grain + 0.45 * mid
    if not chalk:
        scatter(col, hgt, 900, 2, 7, [(0.34, 0.27, 0.19), (0.25, 0.19, 0.13), (0.42, 0.34, 0.24)], 5)
        scatter(col, hgt, 130, 7, 26, [(0.36, 0.29, 0.21), (0.27, 0.21, 0.15), (0.45, 0.37, 0.27)], 6)
    else:
        scatter(col, hgt, 160, 4, 20, [(0.055, 0.055, 0.060), (0.09, 0.09, 0.095)], 5)
    return pictured(name, col, hgt, (16, 8), "xz", 0.85, 0.045)


def cave(chalk=False, name="cave"):
    a, b = cloud(512, 512, 1.4, 11, 2), cloud(512, 512, 0.8, 12, 14)
    base = np.array((0.36, 0.205, 0.105) if not chalk else (0.50, 0.44, 0.33))
    col = base * (0.35 + 0.75 * a + 0.55 * b)[..., None]
    hgt = 0.6 * a + 0.4 * b
    scatter(col, hgt, 140, 2, 12, [(0.33, 0.26, 0.18), (0.24, 0.18, 0.12)] if not chalk else [(0.07, 0.07, 0.075)], 13)
    return pictured(name, col, hgt, (3.2, 3.2), "cave", 0.6 if chalk else 0.8, 0.05)


def earth(light=(0.46, 0.315, 0.185), dark=(0.235, 0.145, 0.080), name="earth", size=6.0, stones=260, seed=21, bump=0.7):
    a, b = cloud(1024, 1024, 1.9, seed), cloud(1024, 1024, 1.0, seed + 1, 12)
    k = np.clip((a - 0.25) / 0.5, 0, 1)[..., None]
    col = (np.array(dark) * (1 - k) + np.array(light) * k) * (0.55 + 0.9 * b)[..., None]
    hgt = 0.5 * a + 0.4 * b
    scatter(col, hgt, stones, 2, 9, [tuple(c * 1.1 for c in light), tuple(c * 0.8 for c in light)], seed + 2)
    return pictured(name, col, hgt, (size, size), "xy", bump, 0.04)


def masonry(a=(0.50, 0.365, 0.225), name="masonry", row=0.46, wide=(0.6, 1.15), seed=31, tint=None):
    """Rough stone blocks, 8 m wide and 8 rows high, repeating."""
    rows, W_, H_ = 8, 1280, int(8 * row * 160)
    rng = np.random.default_rng(seed)
    grain, big, fine = cloud(H_, W_, 1.3, seed, 3), cloud(H_, W_, 2.2, seed + 1), cloud(H_, W_, 0.8, seed + 2, 20)
    col, hgt = np.zeros((H_, W_, 3)), np.zeros((H_, W_))
    y = (np.arange(H_) + 0.5) / 160
    x = (np.arange(W_) + 0.5) / 160
    wob = (cloud(H_, W_, 1.6, seed + 3, 3) - 0.5) * 0.045
    for r in range(rows):
        cuts = [rng.uniform(0, 0.8)]
        while cuts[-1] < cuts[0] + 8 - wide[1] - wide[0]:
            cuts.append(cuts[-1] + rng.uniform(*wide))
        cuts.append(cuts[0] + 8)
        y0, y1 = r * row, (r + 1) * row
        j = (y >= y0) & (y < y1)
        for c0, c1 in zip(cuts, cuts[1:]):
            xs = (x - c0) % 8
            i = xs < c1 - c0
            ed = np.minimum(np.minimum(xs[i][None], (c1 - c0) - xs[i][None]), np.minimum(y[j] - y0, y1 - y[j])[:, None]) + wob[np.ix_(j, i)]
            q = np.clip((ed - 0.006) / 0.045, 0, 1)
            q = q * q * (3 - 2 * q)
            t = rng.uniform(0.66, 1.18) * np.array([1, rng.uniform(0.94, 1.04), rng.uniform(0.84, 1.08)])
            body = np.array(a) * t * (0.55 + 0.50 * grain[np.ix_(j, i)] + 0.40 * fine[np.ix_(j, i)])[..., None]
            col[np.ix_(j, i)] = body * (0.22 + 0.78 * q)[..., None]
            hgt[np.ix_(j, i)] = q * (0.62 + rng.uniform(0, 0.16)) + 0.28 * grain[np.ix_(j, i)] * q
    col *= (0.65 + 0.7 * big)[..., None]
    return pictured(name, col, hgt, (8, rows * row), "wall", 0.9, 0.06, space="object", tint=tint)


def plaster(colour, name="plaster", seed=41):
    a, b = cloud(512, 512, 1.8, seed), cloud(512, 512, 1.0, seed + 1, 8)
    col = np.array(colour) * (0.55 + 0.6 * a + 0.35 * b)[..., None]
    return pictured(name, col, 0.5 * a + 0.5 * b, (3, 3), "wall", 0.6, 0.04, space="object")
