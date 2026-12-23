"""Music and sound effects for the Antikythera film, generated from scratch (no licence to clear)."""
import numpy as np

SR = 24000


def band(x, lo, hi):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (lo / np.maximum(fr, 1e-3)) ** 6) * 1 / (1 + (fr / hi) ** 6)
    return np.fft.irfft(f * g, len(x))


def make(spans, seed=3):
    rng = np.random.default_rng(seed)
    n = int(spans[-1][1] * SR) + 1
    t = np.arange(n) / SR
    out = np.zeros(n + 6 * SR)

    def add(at, sig, gain=1.0):
        i = int(at * SR)
        if i < 0:
            sig, i = sig[-i:], 0
        m = min(len(sig), len(out) - i)
        out[i:i + m] += gain * sig[:m]

    def env(a, b, up=0.4, down=0.6):
        return np.clip((t - a) / up, 0, 1) * np.clip((b - t) / down, 0, 1)

    # slow minor chords with a moving pulse, one chord per scene
    root = 73.42
    chords = [(0, 7, 12, 15, 19), (-4, 3, 8, 12, 15), (0, 7, 12, 14, 15), (-5, 2, 7, 11, 14), (3, 10, 15, 19, 22),
              (-4, 3, 8, 15, 20), (-7, 0, 5, 12, 17), (0, 7, 12, 15, 24), (3, 10, 15, 19, 22), (-5, 2, 7, 14, 17)]
    for k, ((a, b), ch) in enumerate(zip(spans, chords)):
        m = int((b - a + 1.6) * SR)
        x = np.arange(m) / SR
        e = np.minimum(1, x / 0.9) * np.minimum(1, (x[-1] - x) / 1.5)
        pad = np.zeros(m)
        for s in ch:
            f = root * 2 ** (s / 12)
            for d in (0.997, 1.0, 1.0035):
                pad += np.sin(2 * np.pi * f * d * x + rng.uniform(0, 6)) + 0.60 * np.sin(4 * np.pi * f * d * x) * (0.5 + 0.5 * np.sin(0.8 * x))
        add(a - 0.2, pad * e, 0.021)
        sub = np.sin(2 * np.pi * root / 2 * 2 ** (ch[0] / 12) * x) * e
        add(a - 0.2, sub, 0.045)
        if k not in (7,):
            step = 0.25
            for j in range(int((b - a) / step)):
                f = root * 4 * 2 ** (ch[(j * 3) % len(ch)] / 12)
                y = np.arange(int(0.5 * SR)) / SR
                add(a + j * step, np.sin(2 * np.pi * f * y) * np.exp(-9 * y) + 0.4 * np.sin(2 * np.pi * 2.76 * f * y) * np.exp(-22 * y),
                    0.075 * (1.3 if j % 4 == 0 else 0.8))

    def boom(at, gain=0.5):
        x = np.arange(int(2.2 * SR)) / SR
        add(at, np.sin(2 * np.pi * (38 * x + 22 * (1 - np.exp(-9 * x)))) * np.exp(-2.6 * x) + 0.25 * band(rng.normal(size=len(x)), 60, 900) * np.exp(-9 * x), gain)

    def whoosh(at, gain=0.22):
        x = np.arange(int(0.9 * SR)) / SR
        add(at - 0.45, band(rng.normal(size=len(x)), 300, 3800) * np.exp(-((x - 0.45) / 0.17) ** 2), gain)

    def click(at, gain, f=2300):
        x = np.arange(int(0.05 * SR)) / SR
        add(at, (np.sin(2 * np.pi * f * x) + 0.6 * np.sin(2 * np.pi * f * 1.71 * x) + 0.5 * rng.normal(size=len(x))) * np.exp(-130 * x), gain)

    s = lambda k: spans[k - 1]
    boom(0.0, 0.55)
    for k in range(2, 11):
        whoosh(s(k)[0])
    for k, rate, g in ((1, 0.21, 0.055), (5, 0.17, 0.060), (6, 0.30, 0.050), (7, 0.24, 0.040), (9, 0.19, 0.050), (10, 0.5, 0.03)):
        a, b = s(k)
        for i, x in enumerate(np.arange(a + 0.05, b - 0.05, rate)):
            click(x, 2.4 * g * (1 if i % 2 else 0.7), 2500 if i % 2 else 1900)
    # under water: low rumble and bubbles
    water = band(rng.normal(size=n), 50, 420)
    air = band(rng.normal(size=n), 700, 2600)
    for k, g in ((2, 0.24), (8, 0.28)):
        a, b = s(k)
        out[:n] += water * env(a, b) * g
        breath = np.clip(np.sin(2 * np.pi * (t - a) / 2.6), 0, 1) ** 2 if k == 2 else 0.25
        out[:n] += air * env(a, b) * breath * 0.11
        for x in np.arange(a + 0.2, b - 0.3, 0.085):
            y = np.arange(int(0.09 * SR)) / SR
            f0 = rng.uniform(420, 1100)
            add(x + rng.uniform(0, 0.07), np.sin(2 * np.pi * (f0 * y + 2600 * y * y)) * np.exp(-42 * y) * np.minimum(1, y * 300), 0.095 * rng.uniform(0.3, 1))
    a, b = s(4)                                             # X-ray sweep
    out[:n] += (np.sin(2 * np.pi * (180 * (t - a) + 60 * (t - a) ** 2)) * 0.5 + 0.5 * band(rng.normal(size=n), 900, 2400)) * env(a, a + 0.75 * (b - a), 0.3, 0.8) * 0.055
    for i in range(30):
        click(a + 0.25 + i * 0.085, 0.10, 1400 + 60 * i)
    a, b = s(7)                                             # rise into totality
    hit = a + 0.772 * (b - a)
    out[:n] += band(rng.normal(size=n), 200, 2200) * np.clip((t - a - 0.8) / (hit - a - 0.8), 0, 1) ** 3 * (t < hit) * 0.26
    boom(hit, 0.75)
    boom(s(8)[0] + 0.05, 0.35)
    fire = (rng.random(n) > 0.9994) * rng.uniform(0.2, 1, n)
    out[:n] += band(np.convolve(fire, np.exp(-np.arange(400) / 60), "same"), 500, 5000) * env(*s(10)) * 0.5
    out = out[:n]
    out *= np.minimum(1, (n - np.arange(n)) / (0.35 * SR))
    return (out / max(1e-6, np.abs(out).max()) * 0.8).astype(np.float32)
