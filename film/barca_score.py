"""Music and sound effects for the Barca film, generated from scratch (no licence to clear)."""
import numpy as np

SR = 24000


def band(x, lo, hi):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(fr, 1e-3)) ** 6) * 1 / (1 + (fr / hi) ** 6)
    return np.fft.irfft(f * g, len(x))


def make(spans, seed=5):
    rng = np.random.default_rng(seed)
    n = int(spans[-1][1] * SR) + 1
    t = np.arange(n) / SR
    out = np.zeros(n + 6 * SR)
    T = lambda d: np.arange(int(d * SR)) / SR
    s = lambda k: spans[k - 1]

    def add(at, sig, gain=1.0):
        i = int(at * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        m = min(len(sig), len(out) - i)
        if m > 0:
            out[i:i + m] += gain * sig[:m]

    def env(a, b, up=0.4, down=0.6):
        return np.clip((t - a) / up, 0, 1) * np.clip((b - t) / down, 0, 1)

    def noise(d, lo, hi):
        return band(rng.normal(size=int(d * SR)), lo, hi) * 2.0

    # ---- instruments
    def frame_drum(at, gain, f=82, tight=1.0):
        x = T(0.7)
        add(at, np.sin(2 * np.pi * (f * x + 26 / 9 * (1 - np.exp(-28 * x)))) * np.exp(-8.5 * tight * x) + 0.22 * noise(0.7, 300, 2600) * np.exp(-46 * x), gain)

    def slap(at, gain):
        x = T(0.16)
        add(at, noise(0.16, 700, 4200) * np.exp(-42 * x) + 0.4 * np.sin(2 * np.pi * 330 * x) * np.exp(-50 * x), gain)

    def shaker(at, gain):
        x = T(0.09)
        add(at, noise(0.09, 3500, 9000) * np.sin(np.pi * np.minimum(1, x / 0.09)) ** 2, gain)

    def pluck(at, f, gain, d=1.3):                              # lyre: string with a soft body
        p = int(SR / f)
        buf = band(np.tile(rng.uniform(-1, 1, p), 3), 60, 4200)[p:2 * p]
        m = int(d * SR)
        y = np.empty(m)
        y[:p] = buf
        for i in range(p, m, p):                                 # averaged loop, block by block
            q = y[i - p:i]
            z = 0.996 * (0.5 * q + 0.5 * np.concatenate(([y[i - p - 1] if i > p else q[-1]], q[:-1])))
            y[i:i + p] = z[:m - i]
        add(at, y * np.minimum(1, (m - np.arange(m)) / 2000), gain)

    def boom(at, gain=0.5):
        x = T(2.2)
        add(at, np.sin(2 * np.pi * (40 * x + 22 * (1 - np.exp(-9 * x)))) * np.exp(-2.6 * x) + 0.30 * noise(2.2, 60, 900) * np.exp(-9 * x), gain)

    def whoosh(at, gain=0.16):
        x = T(0.9)
        add(at - 0.45, noise(0.9, 300, 3600) * np.exp(-((x - 0.45) / 0.17) ** 2), gain)

    def pick(at, gain):                                          # iron into earth
        x = T(0.35)
        add(at, noise(0.35, 180, 1500) * np.exp(-26 * x) + 0.35 * np.sin(2 * np.pi * 1730 * x) * np.exp(-70 * x) + 0.6 * np.sin(2 * np.pi * 96 * x) * np.exp(-24 * x), gain)
        for _ in range(5):                                       # crumbs
            y = T(0.03)
            add(at + 0.08 + rng.uniform(0, 0.3), noise(0.03, 900, 5000) * np.exp(-150 * y), gain * rng.uniform(0.1, 0.35))

    def bronze(at, gain, d=2.6, base=392.0):                      # the ringing shield
        x = T(d)
        y = sum(a * np.sin(2 * np.pi * base * r * x * (1 + 0.0006 * np.sin(2 * np.pi * 5 * x)) + rng.uniform(0, 6)) * np.exp(-k * x)
                for r, a, k in ((0.5, 0.35, 1.0), (1, 1, 1.3), (1.003, 0.7, 1.3), (1.51, 0.5, 1.9), (2.09, 0.55, 2.3), (2.74, 0.4, 3.0), (3.9, 0.28, 4.6), (5.3, 0.18, 7.0)))
        add(at, y * np.minimum(1, x * 500), gain * 0.42)

    def thud(at, gain):                                          # shield edge set on dull ground
        x = T(0.25)
        add(at, np.sin(2 * np.pi * 118 * x) * np.exp(-30 * x) + 0.45 * noise(0.25, 150, 1100) * np.exp(-44 * x), gain)

    def step(at, gain):
        x = T(0.12)
        add(at, noise(0.12, 250, 2400) * np.exp(-40 * x), gain)

    def arrow(at, gain):
        x = T(0.42)
        add(at, noise(0.42, 1400, 5200) * np.exp(-((x - 0.17) / 0.075) ** 2), gain)
        add(at + 0.34, noise(0.08, 300, 2200) * np.exp(-60 * T(0.08)), gain * 1.1)

    def crack(at, gain):
        x = T(0.22)
        add(at, noise(0.22, 700, 5200) * np.exp(-30 * x) + 0.6 * np.sin(2 * np.pi * (210 * x - 160 * x * x)) * np.exp(-26 * x), gain)

    # ---- music: D Phrygian dominant, one mood per scene
    D3 = 146.83
    scale = [0, 1, 4, 5, 7, 8, 10, 12, 13, 16, 17, 19]
    hz = lambda st: D3 * 2 ** (st / 12)
    chords = [(-12, 0, 7), (-12, 0, 7), (-11, 1, 8), (-12, 0, 4), (-12, -5, 1), (-14, -2, 5), (-12, -5, 0), (-12, 0, 7), (-11, 1, 8), (-12, 0, 7), (-12, -5, 0)]
    for k, ((a, b), ch) in enumerate(zip(spans, chords)):
        x = T(b - a + 1.4)
        e = np.minimum(1, x / 0.7) * np.minimum(1, (x[-1] - x) / 1.3)
        pad = np.zeros(len(x))
        for st in ch:
            for d_ in (0.996, 1.0, 1.004):
                f = hz(st + 12) * d_
                pad += np.sin(2 * np.pi * f * x + rng.uniform(0, 6)) + 0.45 * np.sin(4 * np.pi * f * x) + 0.22 * np.sin(6 * np.pi * f * x) * (0.5 + 0.5 * np.sin(1.1 * x))
        add(a - 0.2, pad * e, 0.032 if k != 4 else 0.022)
        add(a - 0.2, np.sin(2 * np.pi * hz(ch[0]) * x) * e, 0.030)
    beat = 0.5
    lines = [[0, 4, 5, 7], [7, 5, 4, 1], [0, 1, 4, 1], [5, 7, 8, 7], [], [7, 8, 10, 12], [0, 1, 0, -2], [4, 5, 7, 12], [12, 8, 7, 5], [0, 4, 1, 0], [7, 5, 4, 0]]
    drums = {1: 0.8, 2: 1.0, 3: 1.25, 4: 0.7, 6: 1.25, 7: 0.45, 8: 0.6, 9: 1.35, 10: 0.5, 11: 0.35}
    for k, (a, b) in enumerate(spans, 1):
        cnt = int((b - a) / (beat / 2))
        for j in range(cnt):
            at = a + j * beat / 2
            g = drums.get(k, 0)
            if g:
                if j % 8 in (0, 3, 6):
                    frame_drum(at, 0.26 * g * (1.2 if j % 8 == 0 else 0.8), 104 if j % 8 == 0 else 128)
                if j % 8 in (4, 7) and g > 0.6:
                    slap(at, 0.13 * g)
                if g > 0.55:
                    shaker(at, 0.045 * g * (1.3 if j % 2 else 0.7))
            ln = lines[k - 1]
            if ln and j % (1 if k in (3, 9) else 2) == 0:
                q = ln[(j // (1 if k in (3, 9) else 2)) % len(ln)]
                pluck(at, hz(q + (12 if (j // 8) % 2 else 0)), 0.17)

    boom(0.0, 0.50)
    for k in range(2, 12):
        whoosh(s(k)[0], 0.13 if k != 5 else 0.06)

    # ---- effects, at the same moments as the pictures
    a, b = s(1)
    for i in range(4):
        h = a + 0.18 + 0.95 * i
        pick(h, 0.30)
        bronze(h + 0.80, 0.13, 1.5)
    a, b = s(2)
    wind = band(rng.normal(size=n), 180, 900) * 2
    crowd = band(rng.normal(size=n), 260, 1500) * 2
    out[:n] += wind * env(a, b, 0.8, 1.0) * 0.045 * (1 + 0.5 * np.sin(t * 1.3))
    for x in np.arange(a + 0.3, b - 0.2, 0.62):                   # marching feet
        for _ in range(5):
            step(x + rng.uniform(0, 0.05), 0.035)
    a, b = s(3)
    out[:n] += crowd * env(a, b, 0.2, 0.3) * 0.085 * (0.7 + 0.3 * np.sin(t * 9) * np.sin(t * 3.1))
    for x in np.arange(a + 0.1, b - 0.4, 0.24):
        arrow(x + rng.uniform(0, 0.12), 0.10)
    for i in range(8):
        pick(a + 0.1 + 0.62 * i, 0.17) if 0.1 + 0.62 * i < b - a else None
    a, b = s(4)
    for i in range(3):
        base = a + 1.75 * i
        for q in (0.12, 0.42, 0.72):
            step(base + q, 0.10)
        if base + 1.02 < b:
            thud(base + 1.02, 0.42)
            bronze(base + 1.02, 0.020, 0.35, 300)
    fire = (rng.random(n) > 0.9994) * rng.uniform(0.2, 1, n)
    crackle = band(np.convolve(fire, np.exp(-np.arange(400) / 60), "same"), 500, 5000)
    out[:n] += crackle * env(a, b) * 0.35
    a, b = s(5)                                                  # silence, silence, ringing
    out[:n] += band(rng.normal(size=n), 60, 240) * env(a, b, 0.2, 0.2) * 0.05
    thud(a + 0.03, 0.40)
    thud(a + 1.13, 0.40)
    thud(a + 2.55, 0.30)
    for i in range(5):
        h = a + 2.00 + 0.80 * i
        if h > a + 2.4 and h < b - 0.1:
            pick(h, 0.24)
        if a + 2.5 < h + 0.52 < b - 0.05:
            bronze(h + 0.52, 0.34 + 0.05 * i, 2.8)
    a, b = s(6)
    B = a + 1.95
    for i in range(3):
        pick(B - 0.65 * (3 - i), 0.30)
        pick(a + 0.2 + 0.75 * i, 0.12)
    boom(B, 0.60)
    x = T(1.5)
    add(B, noise(1.5, 90, 1300) * np.exp(-3.2 * x), 0.42)
    for _ in range(38):
        y = T(0.05)
        add(B + 0.05 + rng.exponential(0.35), noise(0.05, 300, 3000) * np.exp(-80 * y), rng.uniform(0.05, 0.20))
    for i in range(6):
        step(B + 0.45 + 0.19 * i, 0.14)
    a, b = s(7)                                                  # night: crickets, boards, loose earth
    chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0) * (np.sin(2 * np.pi * 1.55 * t) > 0.35)
    out[:n] += chirp * env(a, b, 0.5, 0.5) * 0.012
    for i in range(24):
        x = T(0.14)
        f = rng.uniform(260, 420)
        add(a + 0.30 + 1.85 * i / 24, np.sin(2 * np.pi * f * x) * np.exp(-34 * x) + 0.3 * noise(0.14, 500, 2600) * np.exp(-60 * x), 0.10 if i % 2 else 0.14)
    out[:n] += band(rng.normal(size=n), 900, 5200) * env(a + 2.4, b - 0.2, 0.3, 0.3) * (0.55 + 0.45 * np.sin(2 * np.pi * t / 0.42)) * 0.07
    a, b = s(8)                                                  # boards creak under the oath
    for at, f in ((1.3, 95), (2.7, 82), (3.7, 74), (4.6, 66)):
        x = T(0.75)
        saw = 2 * ((f * x * (1 + 0.12 * np.sin(5 * x))) % 1) - 1
        add(a + at, band(saw * np.exp(-((x - 0.35) / 0.20) ** 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * x)), 180, 1900), 0.24)
    out[:n] += band(rng.normal(size=n), 2200, 7000) * env(a + 1.5, b, 1.5, 0.3) * 0.018
    a, b = s(9)
    B = a + 2.30
    x = T(1.5)                                                   # gate
    add(a + 0.1, band((2 * ((46 * x) % 1) - 1) * np.sin(np.pi * x / 1.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * x)), 90, 900), 0.20)
    thud(a + 1.55, 0.35)
    crack(B - 1.24, 0.20); crack(B - 0.62, 0.34)
    boom(B, 0.72)
    for i in range(20):
        crack(B + 0.05 + 0.0235 * i, 0.34 * rng.uniform(0.5, 1))
    x = T(1.4)
    add(B, noise(1.4, 80, 1200) * np.exp(-3 * x), 0.36)
    out[:n] += crowd * env(B + 0.15, b, 0.35, 0.25) * 0.17 * (0.75 + 0.25 * np.sin(t * 13))
    for i in range(60):
        step(B + 0.35 + rng.uniform(0, max(0.2, b - B - 0.45)), 0.09)
    a, b = s(10)
    out[:n] += band(rng.normal(size=n), 40, 160) * env(a, b, 0.3, 0.4) * 0.10
    for x in (0.55, 1.9, 3.3, 4.4):                               # guns far away
        y = T(1.1)
        add(a + x, noise(1.1, 35, 170) * np.exp(-4 * y), 0.34)
    for i in range(6):
        pick(a + 0.2 + 0.85 * i, 0.16)
    a, b = s(11)
    out[:n] += crackle * env(a, b, 0.6, 0.5) * 0.65 + wind * env(a, b, 0.8, 0.5) * 0.05
    bronze(a + 1.62, 0.22, 3.0)
    boom(a + 3.35, 0.45)
    bronze(b - 0.75, 0.10, 0.75)

    out = out[:n]
    out *= np.minimum(1, (n - np.arange(n)) / (0.30 * SR))
    out = np.tanh(out * 1.15)
    out *= 0.8 / max(1e-6, np.abs(out).max())
    level = {1: 0.56, 3: 0.40, 5: 0.66, 6: 0.50, 9: 0.48}           # the voice stays clearly in front
    g = np.concatenate([np.full(int(round(b * SR)) - int(round(a * SR)), level.get(k, 0.62)) for k, (a, b) in enumerate(spans, 1)])
    g = np.interp(np.arange(n), np.arange(len(g))[::1200], np.convolve(np.pad(g[::1200], 2, "edge"), np.ones(5) / 5, "valid"))
    return (out * g).astype(np.float32)
