"""3D scenes for scripts/004-barca-shield.json. Each scene function returns update(t, p): seconds and 0-1 progress."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from people import *
import textures as tx

OPT = {"samples": 32, "scale": 100}
WARM, COOL, FIRE = (1.0, 0.72, 0.42), (0.45, 0.65, 1.0), (1.0, 0.46, 0.13)


def reset_scene(exposure=0.0, **k):
    s = reset(OPT["samples"], OPT["scale"], exposure, **k)
    s.cycles.use_light_tree = False                         # few lamps, many glowing things: plain sampling is twice as fast
    return s


# ---------- materials ----------
class Waves:
    """Glowing rings that travel through the cut earth from one point; one sheet, moved by numbers only."""
    def __init__(self, x0, x1, z0, z1, y=-0.03, colour=(1.0, 0.42, 0.07), strength=2.0, count=6, width=0.020, ground=True, flat=None):
        m, n = new_mat("waves")
        g = n("ShaderNodeNewGeometry").outputs["Position"]
        self.src = n("ShaderNodeCombineXYZ")
        d = n("ShaderNodeVectorMath", {0: g, 1: self.src.outputs[0]}, operation="DISTANCE").outputs["Value"]
        d = n.math("ADD", d, n.math("MULTIPLY", n.math("SUBTRACT", n.noise(2.2, 2, 0.5, g).outputs["Fac"], 0.5), 0.10))
        self.r, self.a, tot = [], [], 0.0
        for _ in range(count):
            r, a = n("ShaderNodeValue"), n("ShaderNodeValue")
            q = n.math("DIVIDE", n.math("SUBTRACT", d, r.outputs[0]), width)
            band = n.math("MULTIPLY", n.math("EXPONENT", n.math("MULTIPLY", n.math("MULTIPLY", q, q), -1.0)), a.outputs[0])
            tot = n.math("ADD", tot, band)
            self.r.append(r); self.a.append(a)
        if ground:                                  # strongest straight up, towards the listener
            v = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeVectorMath", {0: n("ShaderNodeVectorMath", {0: g, 1: self.src.outputs[0]}, operation="SUBTRACT").outputs[0]}, operation="NORMALIZE").outputs[0]})
            tot = n.math("MULTIPLY", tot, n.math("ADD", 0.05, n.math("POWER", n.math("MAXIMUM", v.outputs["Z"], 0.0), 1.6)))
            z = n("ShaderNodeSeparateXYZ", {0: g}).outputs["Z"]
            tot = n.math("MULTIPLY", tot, n.math("LESS_THAN", z, 0.0))
        e = n("ShaderNodeEmission", {"Color": (*colour, 1), "Strength": n.math("MULTIPLY", tot, strength)}).outputs[0]
        n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeAddShader", {0: e, 1: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
        if flat is None:
            self.o = mesh("waves", [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], [(0, 1, 2, 3)], m)
        else:
            self.o = mesh("waves", [(x0, z0, flat), (x1, z0, flat), (x1, z1, flat), (x0, z1, flat)], [(0, 1, 2, 3)], m)
        for k in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            setattr(self.o, k, False)

    def set(self, src, t, strikes, speed=1.7, reach=3.4, gain=1.0):
        for i, k in enumerate("XYZ"):
            self.src.inputs[k].default_value = src[i]
        live = [s for s in strikes if 0 <= t - s and (t - s) * speed < reach][-len(self.r):]
        for i in range(len(self.r)):
            age = (t - live[i]) * speed if i < len(live) else 0.0
            self.r[i].outputs[0].default_value = age
            self.a[i].outputs[0].default_value = (gain * min(1, age * 6) * max(0.0, 1 - age / reach) ** 1.2) if i < len(live) else 0.0


# ---------- things ----------
def shield(R=0.46, emblem=True):
    """Round bronze shield, face towards local -Y, centre at the origin."""
    root = empty("shield")
    b = bronze("shieldbronze", (0.90, 0.53, 0.20), 0.20, 0.0, 0.20)
    d = bronze("shielddark", (0.52, 0.27, 0.10), 0.30, 0.0, 0.2)
    face = empty("face", parent=root)
    face.rotation_euler = (math.pi / 2, 0, 0)
    prof = [(0.0, 0.115)] + [(R * 0.86 * math.sin(a), 0.115 * (1 - (a / 1.42) ** 3.2)) for a in [k / 14 * 1.42 for k in range(1, 15)]]
    prof += [(R * 0.90, -0.004), (R * 0.985, 0.004), (R, -0.006), (R * 0.985, -0.020), (R * 0.86, -0.022)]
    lathe(prof, b, 96, face)
    lathe([(0.0, 0.085), (R * 0.5, 0.075), (R * 0.80, 0.02), (R * 0.88, -0.021)], simple("lining", (0.20, 0.10, 0.05), 0.8, 0, 0.3), 64, face)
    for i in range(28):                                    # hammered beads on the rim
        a = TAU * i / 28
        ball(0.0095, (R * 0.945 * math.cos(a), R * 0.945 * math.sin(a), 0.006), b, 10, parent=face)
    torus(R * 0.80, 0.006, (0, 0, 0.028), d, seg=96, sides=8, parent=face)
    if emblem:                                             # silphium, the plant on the city's coins
        h = lambda x, y: 0.113 * (1 - (math.asin(min(0.999, math.hypot(x, y) / (R * 0.86))) / 1.42) ** 3.2) + 0.004
        line = lambda pts, r, tp=None: tube([(x, y, h(x, y)) for x, y in pts], r, d, face, res=3, taper=tp)
        line([(0, -0.27 + 0.05 * i) for i in range(10)], 0.0125)
        for y, w in ((-0.17, 0.17), (-0.05, 0.15), (0.06, 0.12)):
            for s in (-1, 1):
                line([(s * w * q, y + 0.085 * math.sin(q * 2.3)) for q in (0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)], 0.0165, [0.5, 0.9, 1, 1, 0.9, 0.8, 0.6, 0.35])
        for x, y, r in ((0, 0.215, 0.042), (-0.075, 0.175, 0.028), (0.075, 0.175, 0.028)):
            ball(r, (x, y, h(x, y)), d, 20, (1, 0.85, 0.35), face)
    return root


def lamp(power=14, seed=0, body=True, parent=None, flame=1.0):
    """Clay oil lamp with a living flame."""
    root = empty("lamp", parent=parent)
    if body:
        clay = simple("clay", (0.34, 0.16, 0.08), 0.8, 0, 0.3)
        ball(0.075, (0, 0, 0.035), clay, 24, (1.0, 1.0, 0.48), root)
        ball(0.030, (0.080, 0, 0.040), clay, 16, (1.3, 0.8, 0.7), root)
    f = ball(0.020 * flame, (0.092, 0, 0.085), glow("flame", (1.0, 0.42, 0.08), 30), 14, (0.75, 0.75, 1.9), root)
    f.visible_shadow = False
    li = point((0, 0, 0), power, FIRE, 0.05)
    li.parent, li.location = root, (0.092, 0, 0.13)
    ph = seed * 1.7

    def flick(t):
        k = 1 + 0.10 * math.sin(t * 11 + ph) + 0.07 * math.sin(t * 17.3 + ph * 2) + 0.05 * math.sin(t * 29 + ph)
        li.data.energy = power * k
        f.scale = (0.75, 0.75, 1.9 * (0.75 + 0.35 * k))
    return root, flick


def flame_mat(name, colour, strength):
    """Soft flame: brightest in the middle, open at the edges."""
    m, n = new_mat(name)
    f = n.math("POWER", n.math("SUBTRACT", 1.0, n("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]), 1.4)
    z = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Generated"]}).outputs["Z"]
    k = n.math("MULTIPLY", f, n.math("SUBTRACT", 1.15, z))
    e = n("ShaderNodeEmission", {"Color": (*colour, 1), "Strength": n.math("MULTIPLY", k, strength)}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeAddShader", {0: e, 1: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
    return m


def torch(power=60, seed=0, parent=None, h=0.55):
    root = empty("torch", parent=parent)
    cyl(0.018, h, (0, 0, h / 2), wood("stick", axis=2), 12, parent=root)
    cyl(0.034, 0.10, (0, 0, h), simple("pitch", (0.03, 0.02, 0.015), 0.9), 14, r2=0.044, parent=root)
    fl = []
    for i, (r, z, st) in enumerate(((0.050, 0.09, 14), (0.036, 0.15, 24), (0.022, 0.22, 16))):
        o = ball(r, (0, 0, h + z), glow(f"fl{i}", (1.0, 0.36 + 0.10 * (i == 1), 0.06), st), 14, (0.9, 0.9, 1.7), root)
        o.visible_shadow = False
        fl.append((o, h + z))
    li = point((0, 0, 0), power, FIRE, 0.08)
    li.parent, li.location = root, (0, 0, h + 0.18)

    def flick(t):
        k = 1 + 0.12 * math.sin(t * 10 + seed) + 0.08 * math.sin(t * 19 + seed * 3)
        li.data.energy = power * k
        for i, (o, z) in enumerate(fl):
            o.location = (0.014 * i * math.sin(t * 9 + seed + i), 0.014 * i * math.cos(t * 7.3 + seed + i), z + 0.012 * math.sin(t * 13 + i * 2 + seed))
            o.scale = (0.9, 0.9, 1.5 + 0.4 * math.sin(t * 15 + i + seed))
    return root, flick


def pickaxe(parent=None):
    """Handle along local -Z from the hand, iron head at the far end pointing to local -Y."""
    root = empty("pick", parent=parent)
    cyl(0.017, 0.72, (0, 0, -0.22), wood("haft", axis=2), 12, parent=root)
    iron = simple("iron", (0.13, 0.125, 0.12), 0.45, 0.85, 0.3, 20)
    tube([(0, 0.11, -0.52), (0, 0.04, -0.555), (0, -0.04, -0.565), (0, -0.15, -0.545), (0, -0.25, -0.49)], 0.021, iron, root, taper=[0.9, 1.25, 1.35, 1.0, 0.25])
    return root


def spear(parent=None, L=2.2, tip=True):
    root = empty("spear", parent=parent)
    cyl(0.014, L, (0, 0, L * 0.5 - 0.75), wood("shaftwood", (0.16, 0.08, 0.035), (0.30, 0.17, 0.08), axis=2), 10, parent=root)
    if tip:
        lathe([(0, L - 0.55), (0.030, L - 0.68), (0.016, L - 0.76), (0.016, L - 0.82)], simple("ironhead", (0.42, 0.42, 0.44), 0.3, 0.9), 12, root)
    return root


def wicker(parent=None):
    """Tall Persian wicker shield."""
    m, n = new_mat("wicker")
    s = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Object"]})
    w = n.math("MULTIPLY", n.math("SINE", n.math("MULTIPLY", s.outputs["X"], 260)), n.math("SINE", n.math("MULTIPLY", s.outputs["Z"], 200)))
    col = n.ramp(n.math("ADD", 0.5, n.math("MULTIPLY", w, 0.5)), [(0.2, (0.20, 0.10, 0.04)), (0.8, (0.56, 0.34, 0.14))])
    finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.85}).outputs[0])
    o = box((0.52, 0.035, 0.95), (0, 0, 0), m, 0.012, parent)
    return o


def crowd(kind="persian", seeds=(1, 2, 3), poses=1, armed=True, moving=False, hold="spear"):
    """Baked figures: a list per seed of a list of poses."""
    out = []
    for s in seeds:
        looks = {"persian": ("persian", "persian2", "persian3"), "greek": ("greek", "greek2", "greek3")}[kind]
        man = Man(looks[s % 3], s)
        frames = []
        if armed:
            sp = spear(man.root)
            if kind == "persian":
                wk = wicker(man.root)
            else:
                wk = None
        for k in range(poses):
            if moving:
                run(man, k / poses)
                if armed:
                    c = math.cos(TAU * k / poses)
                    sp.location, sp.rotation_euler = (-0.27, -0.10 - 0.22 * c, 1.12), (1.15, 0, 0)
                    if wk:
                        wk.location, wk.rotation_euler = (0.24, -0.34 + 0.12 * c, 1.02), (0.12, 0, 0.1)
            else:
                man.pose(rh=(-0.33, -0.20, 1.12), lh=(0.25, -0.24, 1.02) if armed and wk else (0.27, -0.06, 0.80), look=(0.2 * math.sin(s * 5), 0))
                if armed:
                    sp.location, sp.rotation_euler = (-0.33, -0.23, 0.77), (0, 0, 0)
                    if wk:
                        wk.location = (0.20, -0.30, 0.86)
            frames.append(bake(man.root))
        drop(man.root)
        out.append(frames)
    return out


def merlons(x0, x1, y, z, mat, step=1.3, w=0.72, h=0.62, d=0.45, along="x"):
    k = int((x1 - x0) / step)
    for i in range(k + 1):
        c = x0 + (x1 - x0) * (i + 0.5) / (k + 1)
        box((w, d, h) if along == "x" else (d, w, h), (c, y, z + h / 2) if along == "x" else (y, c, z + h / 2), mat, 0.03)


def tower(x, y, w, h, mat, dark):
    box((w, w, h), (x, y, h / 2), mat, 0.05)
    box((w + 0.30, w + 0.30, 0.22), (x, y, h), mat, 0.04)
    for s in (-1, 1):
        merlons(x - w / 2 - 0.1, x + w / 2 + 0.1, y + s * w / 2, h + 0.1, mat, 1.0, 0.55, 0.55, 0.32)
        merlons(y - w / 2 - 0.1, y + w / 2 + 0.1, x + s * w / 2, h + 0.1, mat, 1.0, 0.55, 0.55, 0.32, "y")
        box((0.22, 0.10, 0.75), (x + s * w * 0.22, y - w / 2, h * 0.72), dark)


def house(x, y, w, d, h, mat, dark, beam, seed=0, yaw=0.0):
    root = empty("house", (x, y, 0))
    root.rotation_euler = (0, 0, yaw)
    rnd = random.Random(seed)
    box((w, d, h), (0, 0, h / 2), mat, 0.05, root)
    box((w + 0.12, d + 0.12, 0.14), (0, 0, h), mat, 0.03, root)
    box((0.62, 0.08, 1.35), (rnd.uniform(-0.25, 0.25) * w, -d / 2, 0.68), beam, 0.01, root)
    for i in range(rnd.randint(1, 3)):
        box((0.36, 0.08, 0.42), (rnd.uniform(-0.42, 0.42) * w, -d / 2, h * 0.72), dark, parent=root)
    for i in range(int(w / 0.55)):
        cyl(0.05, 0.42, (-w / 2 + 0.3 + i * 0.55, -d / 2 - 0.10, h - 0.22), beam, 8, rot=(math.pi / 2, 0, 0), parent=root)
    if rnd.random() < 0.5:
        box((w * 0.45, d * 0.6, h * 0.55), (rnd.choice((-1, 1)) * w * 0.24, 0.1, h * 1.27), mat, 0.05, root)
    return root


def tent(mat, mat2, seed=0):
    root = empty("tent")
    n_ = 12
    vs = [(0, 0, 2.5)] + [(1.75 * math.cos(TAU * i / n_), 1.75 * math.sin(TAU * i / n_), 1.10) for i in range(n_)] + [(1.95 * math.cos(TAU * i / n_), 1.95 * math.sin(TAU * i / n_), 0) for i in range(n_)]
    f1 = [(0, 1 + i, 1 + (i + 1) % n_) for i in range(n_)]
    f2 = [(1 + i, 1 + n_ + i, 1 + n_ + (i + 1) % n_, 1 + (i + 1) % n_) for i in range(n_)]
    o = mesh("tent", vs, f1 + f2, mat, False, root)
    o.data.materials.append(mat2)
    for i, p in enumerate(o.data.polygons):
        p.material_index = i % 2
    cyl(0.03, 0.7, (0, 0, 2.75), simple("pole", (0.10, 0.05, 0.025), 0.7), 8, parent=root)
    mesh("flag", [(0, 0, 3.05), (0.55, 0.05, 2.95), (0, 0, 2.80)], [(0, 1, 2)], mat2, parent=root)
    return root


def tree(seed=0, tall=False):
    root = empty("tree")
    rnd = random.Random(seed)
    leaf = simple("leaf", (0.055, 0.085, 0.030) if tall else (0.125, 0.150, 0.070), 0.9, 0, 1.0, 9, 0.5)
    tube([(0, 0, -0.1), (0.05, 0.02, 0.6), (-0.04, 0.05, 1.2), (0.05, 0, 1.8)], 0.13, simple("bark", (0.10, 0.065, 0.04), 0.95, 0, 0.8), root, taper=[1.4, 1, 0.8, 0.6])
    for i in range(1 if tall else 7):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1)
        for v in bm.verts:
            v.co *= 1 + 0.30 * noise.fractal(v.co * 2.6 + Vector((seed * 3 + i, 0, 0)), 1.0, 2.0, 4)
        o = from_bm(bm, "leaves", leaf, True, root)
        o.location, o.scale = ((0, 0, 3.0), (0.62, 0.62, 2.9)) if tall else ((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.7, 0.7), rnd.uniform(1.7, 2.7)), (rnd.uniform(0.6, 0.95),) * 3)
    return root


def puffs(count, seed, colour=(0.60, 0.44, 0.28), dens=0.55, size=0.5):
    """Dust clouds: soft balls that grow and fade."""
    m, n = new_mat("puff")
    f = n("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    nn = n.noise(2.2, 4, 0.65, n("ShaderNodeTexCoord").outputs["Object"]).outputs["Fac"]
    a = n.math("MULTIPLY", n.math("POWER", n.math("SUBTRACT", 1.0, f), 1.8), n.ramp(nn, [(0.35, (0, 0, 0)), (0.65, (1, 1, 1))]))
    a = n.math("MULTIPLY", a, n.math("MULTIPLY", n("ShaderNodeObjectInfo").outputs["Alpha"], dens))
    s = n("ShaderNodeMixShader", {0: a, 1: n("ShaderNodeBsdfTransparent").outputs[0], 2: n("ShaderNodeBsdfDiffuse", {"Color": (*colour, 1)}).outputs[0]}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": s})
    rnd, out = random.Random(seed), []
    for i in range(count):
        o = ball(size, (0, 0, -50), m, 20)
        o.visible_shadow = False
        out.append((o, [rnd.uniform(-1, 1) for _ in range(6)], rnd.uniform(0.6, 1.3)))

    def move(t, src, life=1.6, spread=(1, 1, 1), rise=0.5, start=0.0, loop=False):
        for i, (o, v, s) in enumerate(out):
            age = t - start - (0.35 * abs(v[5]) if not loop else 0)
            if loop:
                age = (t + life * (i / len(out))) % life
            if age <= 0 or age > life * 1.6:
                o.location = (0, 0, -50)
                continue
            q = age / (life * (1.6 if not loop else 1.0))
            e = 1 - (1 - min(1, q)) ** 2.2
            o.location = (src[0] + v[0] * spread[0] * (0.25 + e), src[1] + v[1] * spread[1] * (0.25 + e), src[2] + abs(v[2]) * spread[2] * 0.4 + rise * age * (0.6 + 0.4 * v[3]))
            k = s * (0.35 + 1.25 * e)
            o.scale, o.rotation_euler = (k, k, k * 0.85), (v[3] * 3, v[4] * 3, age * v[5] * 0.5)
            o.color = (1, 1, 1, min(1, q * 9) * (1 - min(1, q)) ** 1.1)
    return move


class Cut:
    """Earth sliced open along y=0: front face with a hollow whose shape is given by floor(x) and roof(x)."""
    def __init__(self, x0, x1, bottom, mat_face, mat_in, nx=220, back=1.5, seed=0, top=None, rows=10, arc=18):
        self.x = np.linspace(x0, x1, nx)
        self.bottom, self.back, self.rows, self.arc = bottom, back, rows, arc
        rng = np.random.default_rng(seed)
        q = lambda k: np.convolve(rng.normal(size=nx + 40), np.hanning(k) / np.hanning(k).sum(), "same")[20:-20]
        self.r1, self.r2 = q(9) * 1.1 + q(25) * 1.5, q(9) * 1.1 + q(25) * 1.5
        self.top = np.zeros(nx) if top is None else np.array([top(v) for v in self.x])
        faces = lambda rows_, off=0: [(j * rows_ + i, (j + 1) * rows_ + i, (j + 1) * rows_ + i + 1, j * rows_ + i + 1) for j in range(nx - 1) for i in range(rows_ - 1)]
        self.up = mesh("upper", np.zeros((nx * rows, 3)), faces(rows), mat_face, True)
        self.low = mesh("lower", np.zeros((nx * rows, 3)), faces(rows), mat_face, True)
        self.inn = mesh("inside", np.zeros((nx * arc, 3)), faces(arc), mat_in, True)
        ph = rng.uniform(0, 9, 3)
        xx, aa = np.meshgrid(self.x, np.linspace(0, 1, arc), indexing="ij")
        self.rough = 0.05 * np.sin(xx * 7 + aa * 9 + ph[0]) + 0.045 * np.sin(xx * 13 - aa * 14 + ph[1]) + 0.03 * np.sin(xx * 23 + aa * 21 + ph[2])

    def set(self, floor, roof):
        x, nx = self.x, len(self.x)
        lo, hi = np.array([floor(v) for v in x], float), np.array([roof(v) for v in x], float)
        h = np.clip(hi - lo, 0, None)
        k = np.clip(h * 1.6, 0, 1)
        hi = lo + h
        mid = (lo + hi) / 2
        hi, lo = np.where(h > 0, hi + 0.10 * self.r1 * k, mid), np.where(h > 0, lo + 0.05 * self.r2 * k, mid)
        hi = np.minimum(hi, self.top)
        for o, a, b in ((self.up, hi, self.top), (self.low, np.full(nx, self.bottom), lo)):
            s = np.linspace(0, 1, self.rows)[None]
            z = a[:, None] + (b - a)[:, None] * s
            co = np.stack([np.repeat(x[:, None], self.rows, 1), np.zeros_like(z), z], -1)
            o.data.vertices.foreach_set("co", co.reshape(-1).astype(np.float32))
            o.data.update()
        a = np.linspace(0, math.pi, self.arc)[None]
        c, r = ((hi + lo) / 2)[:, None], ((hi - lo) / 2)[:, None]
        dep = self.back * np.clip(h * 1.4, 0, 1)[:, None]
        sq = 1 + self.rough * np.sin(a)
        z = c - r * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.62 * (1 + 0.0 * a)
        y = dep * np.sin(a) ** 0.55 * sq
        co = np.stack([np.repeat(x[:, None], self.arc, 1), y, z], -1)
        self.inn.data.vertices.foreach_set("co", co.reshape(-1).astype(np.float32))
        self.inn.data.update()


def ground(x0, x1, y0, y1, mat, nx=90, ny=70, amp=0.10, seed=1, height=None, base=0.0):
    vs, fs = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * (j / ny) ** 1.5
            z = amp * noise.fractal(Vector((x * 0.35, y * 0.35, seed)), 1.0, 2.0, 4) + amp * 0.25 * noise.noise(Vector((x * 2.5, y * 2.5, seed)))
            z = z * min(1, max(0, (y - y0) * 0.8)) if height is None else height(x, y)
            vs.append((x, y, base + z))
            if i < nx and j < ny:
                a = j * (nx + 1) + i
                fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh("ground", vs, fs, mat, True)


def pebbles(count, rx, ry, seed, mat, size=0.035, z=0.0):
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
    for v in bm.verts:
        v.co *= 1 + 0.35 * noise.noise(v.co * 1.7)
    src = from_bm(bm, "pebble", mat, True)
    for _ in range(count):
        s = size * rnd.uniform(0.3, 1.0) * (2.2 if rnd.random() < 0.06 else 1)
        o = inst(src.data, (rnd.uniform(*rx), rnd.uniform(*ry), z + s * 0.25), rnd.uniform(0, 6))
        o.scale = (s, s * rnd.uniform(0.6, 1), s * rnd.uniform(0.4, 0.8))
    src.hide_render = True
    return src


def sunlight(energy, colour, rot, angle=0.02):
    d = bpy.data.lights.new("sun", "SUN")
    d.energy, d.color, d.angle = energy, colour, angle
    o = link(bpy.data.objects.new("sun", d))
    o.rotation_euler = rot
    return o


def listen(man, sh, x, y, bend=1.0):
    """Man kneeling behind the shield, hands on its rim, ear towards it. The shield stands on its edge at (x, y)."""
    man.place((x, y + 0.42, 0), 0.0)
    b = bend
    man.pose(pelvis=(-0.02, 0.10, mix(0.92, 0.47, b)), lean=mix(0.12, 0.42, b), side=mix(0, 0.10, b), lf=(0.20, -0.02, 0.085), rf=(-0.16, mix(0.05, 0.46, b), 0.085 + 0.02 * b),
             toes=(0, 1.1 * b), lh=(0.40, -0.33, 0.66), rh=(-0.40, -0.33, 0.66), knees=((0.35, -1, 0.3), (-0.45, -0.8, -0.5)), look=(-0.55 * b, 0.10 * b), roll=0.38 * b,
             elbows=((0.9, 0.5, -0.1), (-0.9, 0.5, -0.1)))


def dig(man, t, period=0.95, start=0.0, off=0.0):
    """Kneeling digger; the pick lands when (t - start) / period is a whole number."""
    u = ((t - start) / period + off) % 1.0
    k = 1 - ease(u, 0.0, 0.55) if u < 0.55 else ease(u, 0.62, 1.0) ** 2       # 1 at the strike, 0 when raised
    ang = mix(2.55, 1.18, k)                                                    # direction of the haft
    hx = Vector((0, mix(-0.10, -0.42, k), mix(1.02, 0.72, k)))
    d = Vector((0, -math.sin(ang), -math.cos(ang)))
    man.pose(pelvis=(0, 0.10, 0.50), lean=mix(0.10, 0.52, k), twist=mix(0.18, -0.12, k), lf=(0.14, -0.28, 0.085), rf=(-0.12, 0.42, 0.10), toes=(0, 1.2),
             lh=hx + d * 0.10 + Vector((0.03, 0, 0)), rh=hx - d * 0.20 + Vector((-0.03, 0, 0)), knees=((0.2, -1, 0.5), (-0.1, -1, -0.6)), look=(0, 0.05 - 0.2 * k))
    if hasattr(man, "tool"):
        man.tool.location = hx
        man.tool.rotation_euler = (math.pi - ang if False else -(ang), 0, 0)
    return k


# ---------- shared stage: the ground cut open, a tunnel below, the city above ----------
def stage(exposure=0.2, chalk=False):
    reset_scene(exposure=exposure)
    face, inn = tx.strata(chalk), tx.cave(chalk)
    return face, inn


def s1(D):
    face, inn = stage(0.15)
    world(light=(0.20, 0.20, 0.27), strength=0.42)
    c = Cut(-5, 5, -7, face, inn, 260, 1.25, 4)
    end = 0.62
    c.set(lambda x: -2.38 + 0.03 * math.sin(x * 2), lambda x: -2.38 + 1.66 * max(0.0, 1 - max(0, (x - end + 0.55) / 0.55) ** 2.4) ** 0.5 if x < end else -9)
    ground(-9, 9, 0, 16, tx.earth(), amp=0.06)
    st = simple("peb", (0.34, 0.26, 0.18), 0.9, 0, 0.4)
    pebbles(120, (-2.4, 2.4), (0.03, 2.5), 3, st)
    pebbles(60, (-2.0, 0.5), (0.1, 0.9), 5, simple("clod", (0.20, 0.115, 0.06), 0.95, 0, 0.6), 0.055, -2.36)
    wall = tx.masonry()
    box((18, 1.4, 6.44), (0, 4.6, 3.22), wall, 0.04)
    merlons(-7, 7, 3.95, 6.4, wall)
    sm = Man("smith", 1)
    sh = shield()
    dg = Man("persian", 4)
    dg.place((-0.36, 0.52, -2.36), math.pi / 2)
    dg.tool = pickaxe(dg.root)
    hl = Man("persian2", 8).place((-1.85, 0.62, -2.36), math.pi / 2 + 0.25)
    lr, fl1 = lamp(16, 1)
    lr.location = (-1.02, 0.30, -2.36)
    lr2, fl2 = lamp(13, 2)
    lr2.location = (0.10, 0.95, -2.36)
    w = Waves(-3, 3, -4, 0, strength=2.6)
    ring_ = Waves(-0.45, 1.05, -0.05, 1.0, y=0.10, strength=0.9, ground=False, width=0.016, count=4)
    sunlight(3.2, (1.0, 0.56, 0.28), (1.18, 0.0, -1.02), 0.03)
    area((-1.6, -2.2, 2.2), (0.2, 0.4, 0.6), 0.9, 95, (1.0, 0.74, 0.46))
    dust = specks(40, [(-1.6, 1.6), (-0.9, 1.2), (0.0, 2.2)], 0.0045, glow("dust", (1.0, 0.7, 0.4), 1.6), 6)
    crumbs = [ball(0.016 + 0.010 * (i % 3), (0, 0, -9), st, 8) for i in range(14)]
    per = 0.95
    strikes = [0.18 + per * i for i in range(-3, 9)]
    cam = camera(40)
    hit = Vector((0.55, 0.0, -1.62))

    def update(t, p):
        listen(sm, sh, 0.30, 0.40)
        near = max([math.exp(-((t - s - 0.75) * 3.2)) for s in strikes if t - s > 0.75] or [0])
        sh.location = (0.30, 0.40 + 0.010 * near * math.sin(t * 95), 0.46)
        sh.rotation_euler = (-0.16 + 0.022 * near * math.sin(t * 88), 0.030 * near * math.sin(t * 101), 0)
        dig(dg, t, per, 0.18)
        walk(hl, 0.4 * t, L=1.0, z=0.62, lean=0.75, knees=((0.15, -1, 0.4), (-0.15, -1, 0.4)), lh=(0.20, -0.52, 0.52), rh=(-0.20, -0.52, 0.52), look=(0, -0.5))
        fl1(t); fl2(t); dust(t, (0.05, 0, 0.05), 0.05)
        w.set(hit, t, [s + d for s in strikes for d in (0, 0.13)], 1.9, 2.5)
        ring_.set((0.30, 0.10, 0.46), t, [s + 0.85 for s in strikes], 0.9, 0.62)
        for i, o in enumerate(crumbs):
            s = max([q for q in strikes if q <= t] or [-9])
            a = t - s
            vx, vz = -0.5 - 0.09 * (i * 5 % 11), 1.0 + 0.16 * (i * 3 % 7)
            z = hit.z + vz * a - 4.9 * a * a
            o.location = (hit.x - 0.05 + vx * a, 0.35 + 0.03 * (i % 5) * a, z if z > -2.35 else -9)
        q = ease(p)
        aim(cam, mix((0.85, -4.6, 0.95), (0.05, -6.0, 0.10), q), mix((0.25, 0.3, 0.02), (0.02, 0.3, -0.62), q))
    return update


DUSK = [(0.0, (0.10, 0.06, 0.04)), (0.45, (0.62, 0.36, 0.19)), (0.62, (0.50, 0.36, 0.30)), (1.0, (0.13, 0.17, 0.30))]
NIGHT = [(0.0, (0.004, 0.006, 0.012)), (0.45, (0.016, 0.026, 0.055)), (1.0, (0.004, 0.007, 0.020))]


def stars(count=420, seed=2, dist=30):
    rnd, vs, fs = random.Random(seed), [], []
    for _ in range(count):
        x, z, k = rnd.uniform(-34, 34), rnd.uniform(2, 60), 0.055 * rnd.choice((1, 1, 1, 1.6, 2.2))
        b = len(vs)
        vs += [(x - k, dist, z), (x, dist, z - k), (x + k, dist, z), (x, dist, z + k)]
        fs.append((b, b + 1, b + 2, b + 3))
    return mesh("stars", vs, fs, glow("star", (0.85, 0.90, 1.0), 2.2))


def variants(count, fn):
    """Build a few versions of a thing, bake each and return the meshes."""
    out = []
    for i in range(count):
        o = fn(i)
        out.append(bake(o, "variant"))
        drop(o)
    return out


def gate_wall(y, wall, plank, half=1.7, h=5.2, reach=16):
    """City wall along x with a gate between two towers. Returns the two door hinges."""
    dark = simple("hole", (0.012, 0.008, 0.006), 1.0)
    for s in (-1, 1):
        L = reach - half
        box((L, 1.3, h), (s * (half + L / 2), y + 0.65, h / 2), wall, 0.04)
        merlons(*sorted((s * half, s * reach)), y + 0.25, h, wall)
        tower(s * (half + 1.35), y + 0.2, 2.5, h + 1.9, wall, dark)
    box((half * 2 + 0.6, 1.3, h - 3.7), (0, y + 0.65, 3.7 + (h - 3.7) / 2), wall, 0.04)
    box((half * 2 + 0.7, 0.35, 0.34), (0, y - 0.04, 3.72), plank, 0.03)
    merlons(-half, half, y + 0.25, h, wall)
    iron = simple("iron", (0.07, 0.065, 0.06), 0.5, 0.8, 0.3)
    doors = []
    for s in (-1, 1):
        e = empty("hinge", (s * half, y + 0.35, 0))
        for i in range(5):
            box((half / 5 - 0.012, 0.12, 3.55), (-s * (half / 5 * (i + 0.5)), 0, 1.80), plank, 0.012, e)
        for z in (0.7, 1.9, 3.0):
            box((half * 0.94, 0.03, 0.12), (-s * half * 0.5, -0.075, z), iron, 0.006, e)
            for i in range(6):
                ball(0.028, (-s * (0.18 + i * half * 0.155), -0.092, z), iron, 10, parent=e)
        doors.append((e, s))
    return doors


def town(y0, y1, half, wall_cols=((0.52, 0.42, 0.30), (0.58, 0.49, 0.37), (0.44, 0.33, 0.22)), seed=3, step=5.2, street=2.4):
    pl = [tx.plaster(c, f"pl{i}", 41 + i) for i, c in enumerate(wall_cols)]
    dark, beam = simple("window", (0.015, 0.010, 0.008), 1.0), wood("beam", (0.06, 0.03, 0.015), (0.16, 0.085, 0.04))
    rnd = random.Random(seed)
    v = variants(6, lambda i: house(0, 0, rnd.uniform(3.2, 4.6), rnd.uniform(3, 4), rnd.uniform(2.6, 4.2), pl[i % 3], dark, beam, i + seed))
    y = y0
    while y < y1:
        x = street + 1.6
        while x < half:
            for s in (-1, 1):
                inst(rnd.choice(v), (s * x + rnd.uniform(-0.4, 0.4), y + rnd.uniform(-0.6, 0.6), 0), rnd.uniform(-0.12, 0.12) + rnd.choice((0, 0, math.pi / 2)))
            x += step
        y += step


# ---------- 2. the army around the city ----------
def s2(D):
    FOG.update(k=0.0034, stops=DUSK)
    reset_scene(exposure=0.25)
    world(light=(0.36, 0.38, 0.50), strength=0.55)
    hill = lambda x, y: 0.25 * noise.fractal(Vector((x * 0.06, y * 0.06, 2)), 1.0, 2.0, 3) + (0 if y < 62 else ((y - 62) * 0.050) ** 1.5 * (0.7 + 0.5 * noise.noise(Vector((x * 0.022, y * 0.02, 7)))))
    ground(-150, 150, -70, 230, tx.earth((0.40, 0.30, 0.175), (0.20, 0.165, 0.085), "plain", 14, 200), 130, 150, 1.0, 1, hill)
    wall = tx.masonry()
    plank = wood("gate", (0.07, 0.035, 0.016), (0.19, 0.10, 0.045), 2, 0.7)
    gate_wall(0, wall, plank, reach=21)
    dark = simple("hole2", (0.012, 0.008, 0.006), 1.0)
    for s in (-1, 1):
        box((1.3, 38, 5.2), (s * 21, 19, 2.6), wall, 0.04)
        merlons(1, 37, s * 21, 5.2, wall, along="y")
        for y in (0.5, 19, 38):
            tower(s * 21, y, 3.0, 7.2, wall, dark)
    box((42, 1.3, 5.2), (0, 38, 2.6), wall, 0.04)
    town(5, 34, 19)
    # a small temple on the rise in the middle
    lime = tx.plaster((0.66, 0.60, 0.50), "lime", 51)
    box((11, 8, 3.2), (0, 27, 1.6), lime, 0.05)
    box((8, 5, 3.6), (0, 27.5, 5.0), lime, 0.03)
    for i in range(6):
        for y in (24.2, 30.2):
            cyl(0.30, 3.7, (-3.9 + i * 1.56, y, 5.05), lime, 20, r2=0.25)
    red = simple("roof", (0.42, 0.13, 0.06), 0.85, 0, 0.5, 5)
    mesh("roof", [(-4.9, 23.6, 6.9), (4.9, 23.6, 6.9), (4.9, 31, 6.9), (-4.9, 31, 6.9), (0, 23.6, 8.6), (0, 31, 8.6)], [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5), (0, 3, 2, 1)], red)
    rnd = random.Random(5)
    cloths = [((0.50, 0.11, 0.06), (0.62, 0.46, 0.25)), ((0.62, 0.45, 0.20), (0.24, 0.10, 0.17)), ((0.17, 0.22, 0.36), (0.60, 0.50, 0.34))]
    tents = variants(3, lambda i: tent(simple(f"ta{i}", cloths[i][0], 0.9, 0, 0.3, 4), simple(f"tb{i}", cloths[i][1], 0.9, 0, 0.3, 4), i))
    for i in range(90):
        a = rnd.uniform(0.0, 1.0)
        s = rnd.choice((-1, 1))
        x, y = (s * rnd.uniform(27, 52), rnd.uniform(-22, 44)) if a < 0.62 else (s * rnd.uniform(9, 40), rnd.uniform(-26, -13))
        inst(tents[i % 3], (x, y, hill(x, y)), rnd.uniform(0, 6), rnd.uniform(0.85, 1.25))
    men = [f[0] for f in crowd("persian", (1, 2, 3, 4, 5, 6))]
    for bx, by, nx, ny in ((-4.0, -27, 5, 5), (4.0, -27, 5, 5), (-11, -17, 7, 4), (11, -17, 7, 4), (0, -13.5, 6, 3)):
        for i in range(nx):
            for j in range(ny):
                x, y = bx + (i - (nx - 1) / 2) * 1.15 + rnd.uniform(-0.12, 0.12), by - j * 1.35 + rnd.uniform(-0.12, 0.12)
                inst(rnd.choice(men), (x, y, hill(x, y)), math.pi + rnd.uniform(-0.12, 0.12), rnd.uniform(0.95, 1.05))
    grk = [f[0] for f in crowd("greek", (1, 2, 3))]
    for i in range(22):
        inst(rnd.choice(grk), (-19.5 + i * 1.85, 0.75, 5.2), rnd.uniform(-0.3, 0.3))
    trees = variants(4, lambda i: tree(i, i == 3))
    for i in range(60):
        x, y = rnd.uniform(-75, 75), rnd.uniform(-20, 85)
        if abs(x) < 25 and y < 44 or abs(x) < 16:
            continue
        inst(trees[i % 4], (x, y, hill(x, y)), rnd.uniform(0, 6), rnd.uniform(1.0, 1.9))
    smoke = [(puffs(7, 60 + i, (0.42, 0.36, 0.33), 0.34, 1.3), pos) for i, pos in enumerate(((-15, -20, 1.0), (17, -22, 1.0), (-30, 2, 1.0), (31, 8, 1.0), (24, -14, 1)))]
    for _, pos in smoke:
        ball(0.32, (pos[0], pos[1], 0.35), glow("fire", (1.0, 0.36, 0.06), 9), 14, (1, 1, 1.4))
    sunlight(4.6, (1.0, 0.66, 0.38), (1.20, 0.0, 0.95), 0.02)
    cam = camera(40)

    def update(t, p):
        for mv, pos in smoke:
            mv(t + 20, pos, life=7.0, spread=(1.1, 0.8, 0.6), rise=1.0, loop=True)
        q = ease(p, -0.12, 1.02)
        aim(cam, mix((-26, -64, 31), (0.15, -38.8, 2.7), q), mix((0, 8, 2.0), (0.0, 0, 3.6), q), roll=mix(-0.05, 0, q))
    return update


# ---------- 3. attack above, tunnel below ----------
def s3(D):
    face, inn = stage(0.2)
    world((0.20, 0.30, 0.50), (0.70, 0.52, 0.36), (0.34, 0.38, 0.52), 0.55)
    bpy.context.scene.world.node_tree
    c = Cut(-7, 7, -8, face, inn, 300, 1.2, 8)
    ground(-14, 14, 0, 46, tx.earth(), 90, 90, 0.10)
    wall = tx.masonry()
    box((1.5, 30, 4.3), (2.95, 15.02, 2.15), wall, 0.03)
    merlons(0.3, 28, 2.40, 4.3, wall, along="y", d=0.35)
    for y in (9.0, 20):
        tower(2.95, y, 2.6, 6.0, wall, simple("slit", (0.012, 0.008, 0.006), 1))
    st = simple("peb", (0.34, 0.26, 0.18), 0.9, 0, 0.4)
    pebbles(80, (-4, 2), (0.05, 3), 3, st)
    runs = crowd("persian", (1, 2, 3, 4), poses=14, moving=True)
    rnd = random.Random(4)
    men = [(inst(runs[i % 4][0], (0, 0, 0), math.pi / 2), i % 4, rnd.uniform(0, 1), rnd.uniform(-7.5, 0.4), 0.7 + 0.75 * (i % 9) + rnd.uniform(0, 0.4), rnd.uniform(0.9, 1.1)) for i in range(26)]
    grk = [f[0] for f in crowd("greek", (1, 2, 3))]
    for i in range(9):
        inst(grk[i % 3], (2.85, 0.75 + i * 1.5, 4.3), -math.pi / 2 + rnd.uniform(-0.3, 0.3))
    lad = wood("ladder", axis=2)
    for y in (2.1, 5.2):
        L = empty("ladder", (0.95, y, 0))
        L.rotation_euler = (0, 0.225, 0)
        for s in (-1, 1):
            cyl(0.035, 5.2, (0, s * 0.24, 2.55), lad, 10, parent=L)
        for k in range(13):
            cyl(0.022, 0.5, (0, 0, 0.25 + k * 0.38), lad, 8, rot=(math.pi / 2, 0, 0), parent=L)
    climb = Man("persian2", 12)
    climb.root.rotation_euler = (0, 0, math.pi / 2)
    shaft_m, tip_m = simple("arrow", (0.24, 0.15, 0.07), 0.7), simple("fletch", (0.70, 0.62, 0.50), 0.8)
    arrows = []
    for i in range(26):
        a = empty("arrow")
        cyl(0.012, 0.75, (0, 0, 0), shaft_m, 6, parent=a, rot=(0, math.pi / 2, 0))
        box((0.16, 0.05, 0.004), (-0.32, 0, 0), tip_m, parent=a)
        arrows.append((a, i % 3 != 0, rnd.uniform(0, 1.5), rnd.uniform(0.4, 4), rnd.uniform(-0.8, 0.8)))
    dg = Man("persian", 4)
    dg.tool = pickaxe(dg.root)
    hl = Man("persian3", 9)
    lr, fl1 = lamp(22, 1)
    lr2, fl2 = lamp(18, 2)
    dust = puffs(9, 3, (0.62, 0.47, 0.32), 0.40, 0.8)
    sun = sunlight(4.2, (1.0, 0.80, 0.58), (0.9, 0, -0.8), 0.02)
    w = Waves(-5, 4, -4, 0, strength=1.3)
    cam = camera(40)
    fl = -2.25

    def update(t, p):
        end = mix(-2.2, 1.75, ease(p, -0.25, 1.05))
        c.set(lambda x: fl + 0.03 * math.sin(x * 2), lambda x: fl + 1.52 * max(0.0, 1 - max(0, (x - end + 0.5) / 0.5) ** 2.4) ** 0.5 if x < end else -9)
        dg.place((end - 0.98, 0.50, fl + 0.01), math.pi / 2)
        dig(dg, t, 0.62, 0.1)
        hl.place((end - 2.5, 0.60, fl + 0.01), math.pi / 2 + 0.2)
        walk(hl, end + 5, L=0.9, z=0.60, lean=0.78, knees=((0.15, -1, 0.4), (-0.15, -1, 0.4)), lh=(0.20, -0.52, 0.52), rh=(-0.20, -0.52, 0.52), look=(0, -0.5))
        lr.location, lr2.location = (end - 1.62, 0.25, fl), (end - 0.45, 0.85, fl)
        fl1(t); fl2(t)
        for o, k, ph, x0, y, sp in men:
            x = x0 + 2.3 * sp * t
            stop = 1.35 - 0.35 * (y % 1)
            if x > stop:
                x -= (stop + 7.5)
            o.location = (x, y, 0)
            o.data = runs[k][int((t * 1.55 * sp + ph) * 14) % 14]
        s = 0.45 * t
        z = 0.7 + 0.55 * s
        climb.root.location = (0.80 + 0.225 * z * 1.0, 2.1, z)
        u = math.sin(t * 5)
        climb.pose(lean=0.25, lh=(0.18, -0.36, 1.45 + 0.18 * u), rh=(-0.18, -0.36, 1.45 - 0.18 * u), lf=(0.11, -0.28, 0.32 + 0.16 * u), rf=(-0.11, -0.28, 0.32 - 0.16 * u), look=(0, -0.7))
        for a, up, off, y, v in arrows:
            q = ((t + off) % 1.5) / 1.1
            if q > 1:
                a.location = (0, 0, -40)
                continue
            x0, x1, z0, z1 = (-6.5 + v, 2.6 + v * 0.4, 1.4, 5.0 + v) if up else (2.5, -4 + v * 2, 5.4, 0.1)
            hh = 2.2 if up else 0.9
            X, Z = mix(x0, x1, q), mix(z0, z1, q) + 4 * hh * q * (1 - q)
            dX, dZ = x1 - x0, z1 - z0 + 4 * hh * (1 - 2 * q)
            a.location, a.rotation_euler = (X, y, Z), (0, -math.atan2(dZ, dX), 0)
        dust(t + 5, (-0.6, 2.2, 0.2), life=2.0, spread=(3.0, 1.4, 0.5), rise=0.25, loop=True)
        day = p * TAU * 1.5
        sun.rotation_euler = (0.85 + 0.12 * math.cos(day), 0, -0.75 + 0.85 * math.sin(day))
        sun.data.color = mix((1.0, 0.80, 0.58), (1.0, 0.55, 0.30), 0.5 - 0.5 * math.cos(day))
        w.set((end - 0.1, 0, fl + 0.7), t, [0.1 + 0.62 * i for i in range(-3, 9)], 2.0, 1.7)
        q = ease(p)
        aim(cam, mix((-1.3, -14.4, 1.7), (0.35, -13.2, 1.3), q), mix((-1.0, 0.5, 0.75), (0.25, 0.5, 0.45), q))
    return update


# ---------- 4. the metalworker goes from spot to spot ----------
def carry(man, sh, x, y, s, down, on=1.0):
    """Man facing +x at (x, y) with the shield on the camera side; down 0-1 sets its edge on the ground."""
    man.place((x, y, 0), math.pi / 2)
    d = down
    X = 0.12 + 0.14 * d                                   # shield centre in front of his body
    z = mix(0.80, 0.46, d)
    walk(man, s, L=1.25, on=on, pelvis=(0, 0.06 * d, mix(0.915, 0.60, d)), lean=mix(0.06, 0.72, d), twist=mix(-0.10, -0.30, d),
         rh=(-0.40, -X + 0.10, z + 0.40), lh=(-0.26, -X - 0.40, z + 0.12), look=(mix(0.0, -0.45, d), mix(0.0, 0.0, d)),
         lf=None if on else (0.12, -0.22 * d, 0.085), rf=None if on else (-0.10, 0.16 * d, 0.085))
    sh.location = (x + X, y - 0.40, z)
    sh.rotation_euler = (mix(0.0, -0.12, d), 0.05 * math.sin(s * 4) * (1 - d), 0)


def hops(t, x0, gap, move=0.95, hold=0.80, start=0.0):
    """Walk, stop, set down, lift: returns distance walked, how far down (0-1), walking amount."""
    T = move + hold
    k = max(0, math.floor((t - start) / T))
    u = (t - start) - k * T
    if t < start:
        return x0, 0.0, 0.0
    q = min(1, u / move)
    s = x0 + gap * (k + ease(q))
    down = ease(u, move * 0.82, move * 0.82 + 0.24) * (1 - ease(u, T - 0.20, T + 0.06)) if u > move * 0.5 else (1 - ease(u, -0.20, 0.06)) * (1 if k else 0)
    return s, down, min(1.0, 4 * q * (1 - q) * 1.4)


def s4(D):
    reset_scene(exposure=0.2)
    world((0.12, 0.16, 0.30), (0.62, 0.36, 0.19), (0.24, 0.24, 0.34), 0.5)
    ground(-9, 14, -7, 9, tx.earth(), 80, 60, 0.008)
    wall = tx.masonry()
    box((30, 1.4, 6.44), (3, 3.2, 3.22), wall, 0.04)
    merlons(-11, 17, 2.75, 6.4, wall)
    pebbles(170, (-4, 9), (-3.5, 2.2), 3, simple("peb", (0.34, 0.26, 0.18), 0.9, 0, 0.4))
    plank = wood("plank", axis=0)
    for x in (-2.6, 6.2):                                  # wooden stairs to the wall walk
        for i in range(9):
            box((0.42, 1.0, 0.10), (x + i * 0.42, 1.95, 0.35 + i * 0.46), plank, 0.01)
    watch = []
    for i, (x, look, yaw) in enumerate(((-1.3, "greek", 0.5), (1.15, "greek3", 0.0), (1.95, "greek2", -0.35), (4.7, "greek", -0.5), (5.5, "greek3", -0.7))):
        m = Man(look, i + 20, cloak=(0.30, 0.07, 0.045) if i % 2 else None).place((x, 1.55, 0), yaw)
        sp = spear(m.root)
        sp.location = (-0.33, -0.23, 0.77)
        watch.append((m, i))
    clay = simple("clayjar", (0.36, 0.17, 0.09), 0.85, 0, 0.5, 7, 0.4)
    for i, (x, y) in enumerate(((-0.2, 1.9), (0.25, 2.1), (3.3, 2.0), (3.75, 1.8))):
        o = lathe([(0, 0), (0.10, 0.0), (0.20, 0.20), (0.26, 0.45), (0.20, 0.68), (0.10, 0.78), (0.09, 0.90), (0.13, 0.94), (0.08, 0.93), (0.0, 0.8)], clay, 32)
        o.location = (x, y, 0)
    sm, sh = Man("smith", 1), shield()
    tfl = []
    for i, x in enumerate((-0.4, 2.6, 5.4)):
        tr, f = torch(55, i)
        tr.location, tr.rotation_euler = (x, 2.36, 2.15), (0.35, 0, 0)
        tfl.append(f)
    sunlight(2.6, (1.0, 0.56, 0.28), (1.12, 0, -0.95), 0.03)
    key = area((0, -3, 2.6), (0, 0, 0.8), 1.4, 120, (1.0, 0.76, 0.50))
    pf = [puffs(5, 70 + i, (0.60, 0.44, 0.28), 0.45, 0.16) for i in range(4)]
    dust = specks(40, [(-1, 5), (-1.5, 2), (0.0, 2.6)], 0.005, glow("dust", (1.0, 0.7, 0.4), 1.4), 6)
    cam = camera(46, 0.30)
    touch = [0.95 * 0.95 + 1.75 * k for k in range(4)]

    def update(t, p):
        x, down, on = hops(t, -0.5, 1.35)
        carry(sm, sh, x, -0.10, x + 0.5, down, on)
        for m, i in watch:
            dx = x - m.root.location.x
            yaw = m.root.rotation_euler.z
            m.pose(rh=(-0.33, -0.20, 1.12), lh=(0.25, -0.06, 0.82 + 0.01 * math.sin(t + i)), look=(max(-1.0, min(1.0, math.atan2(dx, 1.6) - yaw)), 0.12), lean=0.02 * math.sin(t * 1.3 + i))
        for k, f in enumerate(pf):
            f(t, (-0.5 + 1.35 * (k + 1) + 0.24, -0.50, 0.03), life=0.8, spread=(0.30, 0.15, 0.15), rise=0.10, start=touch[k])
        for f in tfl:
            f(t)
        dust(t, (0.06, 0, 0.03), 0.05)
        key.location = (x - 1.4, -3.0, 2.6)
        q = ease(p)
        cx = mix(0.4, x + 0.2, 0.8)
        aim(cam, (cx + mix(1.9, 0.9, q), mix(-5.2, -4.0, q), mix(1.45, 0.75, q)), (mix(cx + 0.05, x + 0.20, q), -0.1, mix(0.92, 0.80, q)), (x + 0.2, -0.45, 0.6))
    return update


# ---------- 5. silence, silence, and then the bronze rings ----------
def s5(D):
    face, inn = stage(0.12)
    world((0.12, 0.10, 0.13), (0.32, 0.17, 0.09), (0.20, 0.20, 0.27), 0.42)
    c = Cut(-7, 8, -7, face, inn, 320, 1.25, 14)
    fl, a0, a1 = -2.42, 1.35, 4.9
    c.set(lambda x: fl + 0.03 * math.sin(x * 2), lambda x: fl + 1.66 * max(0.0, 1 - max(0, (a0 + 0.55 - x) / 0.55) ** 2.4) ** 0.5 if x > a0 else -9)
    ground(-11, 12, 0, 16, tx.earth(), amp=0.06)
    st = simple("peb", (0.34, 0.26, 0.18), 0.9, 0, 0.4)
    pebbles(170, (-4.5, 4.5), (0.03, 2.5), 3, st)
    pebbles(60, (1.9, 4.5), (0.1, 0.9), 5, simple("clod", (0.20, 0.115, 0.06), 0.95, 0, 0.6), 0.055, fl + 0.02)
    wall = tx.masonry()
    box((26, 1.4, 6.44), (0, 4.6, 3.22), wall, 0.04)
    merlons(-11, 11, 3.95, 6.4, wall)
    sm, sh = Man("smith", 1), shield()
    dg = Man("persian", 4).place((2.45, 0.52, fl + 0.02), -math.pi / 2)
    dg.tool = pickaxe(dg.root)
    d2 = Man("persian3", 9).place((3.75, 0.62, fl + 0.02), -math.pi / 2 - 0.2)
    lr, fl1 = lamp(16, 1)
    lr.location, lr.rotation_euler = (3.15, 0.28, fl), (0, 0, math.pi)
    lr2, fl2 = lamp(13, 2)
    lr2.location = (1.85, 0.95, fl)
    hit = Vector((1.50, 0, fl + 0.76))
    spots = [-2.7, -0.55, 1.60]
    T3 = 2.55                                                # the third touch
    strikes = [T3 - 0.55 + 0.80 * i for i in range(0, 7)]
    w = Waves(-2.5, 5, -5, 0, strength=2.8)
    ring_ = Waves(0.6, 2.6, -0.05, 1.05, y=0.06, strength=2.6, ground=False, width=0.016, count=6)
    sunlight(3.2, (1.0, 0.56, 0.28), (1.18, 0.0, -1.02), 0.03)
    key = area((-1.6, -2.2, 2.2), (0.2, 0.4, 0.6), 0.9, 95, (1.0, 0.74, 0.46))
    grains = [(ball(0.008 + 0.006 * (i % 3), (0, 0, -9), st, 8), i) for i in range(46)]
    rnd = random.Random(8)
    gp = [(rnd.uniform(-0.55, 0.55), rnd.uniform(-0.32, 0.10), rnd.uniform(0.5, 1.3), rnd.uniform(0, 1)) for _ in grains]
    cam = camera(42)

    def update(t, p):
        # glide between the three spots
        if t < 0.72:
            x, up = spots[0], 0.0
        elif t < 1.12:
            q = (t - 0.72) / 0.40; x, up = mix(spots[0], spots[1], ease(q)), math.sin(math.pi * q)
        elif t < 1.95:
            x, up = spots[1], 0.0
        elif t < T3:
            q = (t - 1.95) / (T3 - 1.95); x, up = mix(spots[1], spots[2], ease(q)), math.sin(math.pi * q)
        else:
            x, up = spots[2], 0.0
        listen(sm, sh, x, 0.40, 1 - 0.75 * up)
        near = max([math.exp(-((t - s - 0.45) * 2.6)) for s in strikes if t - s > 0.45] or [0]) if t > T3 else 0
        sh.location = (x, 0.40 + 0.012 * near * math.sin(t * 95), 0.46 + 0.16 * up)
        sh.rotation_euler = (-0.16 + 0.030 * near * math.sin(t * 88), 0.035 * near * math.sin(t * 101), 0)
        dig(dg, t, 0.80, strikes[0])
        walk(d2, 0.3 * t, L=1.0, z=0.62, lean=0.75, knees=((0.15, -1, 0.4), (-0.15, -1, 0.4)), lh=(0.20, -0.52, 0.52), rh=(-0.20, -0.52, 0.52), look=(0, -0.5))
        fl1(t); fl2(t)
        w.set(hit, t, [s + d for s in strikes for d in (0, 0.12)], 2.9, 2.7)
        ring_.set((x, 0.06, 0.46), t, [s + 0.52 + d for s in strikes for d in (0, 0.14) if s + 0.52 > T3], 1.1, 0.95)
        for (o, i), (gx, gy, v, ph) in zip(grains, gp):
            hop = 0.0
            if t > T3:
                s = max([q for q in strikes if q + 0.52 <= t] or [-9])
                a = t - s - 0.52
                hop = max(0.0, 1.5 * v * a - 4.9 * a * a)
            o.location = (spots[2] + gx, 0.42 + gy, 0.012 + hop)
        key.location = (x - 1.6, -2.2, 2.2)
        g = ease(t, T3 - 0.45, T3 + 0.45)
        e = ease(t, T3 + 0.3, D)
        cx = mix(mix(spots[0], spots[1], ease(t, 0.6, 1.3)), 1.98, ease(t, 1.85, T3 + 0.25))
        dist = mix(mix(4.7, 6.5, g), 5.4, e)
        aim(cam, (cx + 0.15, -dist, mix(0.55, 0.15, g)), (cx + 0.05, 0.3, mix(0.10, -0.55, g)))
    return update


# ---------- 6. the counter-tunnel ----------
def s6(D):
    face, inn = stage(0.12)
    world((0.12, 0.10, 0.13), (0.32, 0.17, 0.09), (0.20, 0.20, 0.27), 0.42)
    c = Cut(-6, 6, -7, face, inn, 320, 1.25, 23)
    B, H_, F = 1.95, 1.66, -2.62                             # moment of the breakthrough, tunnel height, floor
    cup = lambda q: max(0.0, 1 - max(0.0, q) ** 2.4) ** 0.5 if q < 1 else 0.0
    slope = lambda x: F + 0.03 * math.sin(x * 2) + 0.42 * max(0.0, x - 1.5)

    def shape(t):
        gap = 0.62 * (1 - ease(t, 0, B) * 0.62)
        hole = ease(t, B, B + 0.35) * 0.94

        def h(x):
            left, right = cup((x + gap / 2 - 0.02 + 0.55) / 0.55), cup((0.55 - (x - gap / 2 - 0.02)) / 0.55)
            return H_ * max(left, right, hole)
        c.set(slope, lambda x: slope(x) + h(x))
    ground(-9, 9, 0, 16, tx.earth(), amp=0.06)
    st = simple("peb", (0.34, 0.26, 0.18), 0.9, 0, 0.4)
    clod = simple("clod", (0.23, 0.13, 0.068), 0.95, 0, 0.7, 7)
    pebbles(130, (-3, 3), (0.03, 2.5), 3, st)
    pebbles(60, (-3.0, -0.3), (0.1, 0.9), 5, clod, 0.055, F + 0.02)
    wall = tx.masonry()
    box((20, 1.4, 6.44), (0, 4.6, 3.22), wall, 0.04)
    sm, sh = Man("smith", 1), shield()
    p1, p2 = Man("persian", 4), Man("persian3", 9)
    p1.tool, g1 = pickaxe(p1.root), Man("greek2", 31)
    g1.tool = pickaxe(g1.root)
    g2 = Man("greek", 34)
    tr, tf = torch(26, 3, g2.root, 0.42)
    lr, fl1 = lamp(15, 1)
    lr.location = (-1.35, 0.30, F)
    lr2, fl2 = lamp(10, 2)
    lr2.location = (1.0, 0.95, F + 0.02)
    rnd = random.Random(6)
    chunks, lumps = [], []
    for i in range(46):
        if i < 5:
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
            for v in bm.verts:
                v.co *= 1 + 0.55 * noise.fractal(v.co * 1.5 + Vector((i * 3.0, 0, 0)), 1.0, 2.0, 4)
            base = from_bm(bm, f"lump{i}", clod if i % 4 else st, True)
            base.location = (0, 0, -50)
            lumps.append(base.data)
        o = inst(lumps[i % 5], (0, 0, -9))
        o.scale = [rnd.uniform(0.035, 0.105) for _ in range(3)]
        chunks.append((o, 0.02 + rnd.uniform(-0.16, 0.16), rnd.uniform(0.15, 0.95), F + rnd.uniform(0.15, 1.5), rnd.uniform(-2.4, 0.7), rnd.uniform(-0.3, 0.2), rnd.uniform(-0.3, 1.6), [rnd.uniform(-7, 7) for _ in range(3)], rnd.uniform(0, 0.16)))
    dust = puffs(16, 5, (0.62, 0.45, 0.29), 0.62, 0.42)
    w = Waves(-3, 3, -4, 0, strength=2.0)
    sunlight(3.0, (1.0, 0.56, 0.28), (1.18, 0.0, -1.02), 0.03)
    area((-1.6, -2.2, 2.2), (0.2, 0.4, 0.6), 0.9, 80, (1.0, 0.74, 0.46))
    burst = point((0.5, 0.35, F + 0.9), 0, (1.0, 0.62, 0.30), 0.1)
    cam = camera(40)
    per = 0.65

    def update(t, p):
        shape(t)
        listen(sm, sh, 0.05, 0.40, 1 - 0.35 * ease(t, B + 0.3, B + 0.9))
        near = max(0.0, 1 - abs(t - B) * 1.6)
        sh.location, sh.rotation_euler = (0.05, 0.40, 0.46), (-0.16 + 0.03 * near * math.sin(t * 88), 0.03 * near * math.sin(t * 101), 0)
        a = t - B
        # Persian diggers: work, then recoil and run
        if a < 0:
            p1.place((-1.28 + 0.05 * p, 0.50, F + 0.01), math.pi / 2)
            dig(p1, t, 0.75, 0.2)
        else:
            q = ease(a, 0.0, 0.35)
            back = 2.0 * max(0.0, a - 0.40) ** 1.35
            p1.tool.location = (0, 0, -30)
            yaw = mix(math.pi / 2, -math.pi / 2, ease(a, 0.35, 0.70))
            p1.place((-1.25 - 0.22 * q - back, 0.50, F + 0.01), yaw)
            if a < 0.55:
                p1.pose(pelvis=(0, 0.12 * q, mix(0.50, 0.62, q)), lean=mix(0.30, -0.25, q), lf=(0.14, -0.30, 0.085), rf=(-0.14, 0.34, 0.09), lh=(0.22, -0.40, mix(0.8, 1.32, q)), rh=(-0.22, -0.36, mix(0.7, 1.26, q)),
                        knees=((0.2, -1, 0.5), (-0.2, -1, 0.0)), look=(0, -0.1))
            else:
                run(p1, a * 1.7, pelvis=(0, 0, 0.72), lean=0.60)
        p2.place((-2.15 - 1.9 * max(0.0, a - 0.15) ** 1.2, 0.65, F + 0.01), mix(math.pi / 2, -math.pi / 2, ease(a, 0.1, 0.45)))
        if a < 0.15:
            walk(p2, 0.3 * t, L=1.0, z=0.62, lean=0.75, knees=((0.15, -1, 0.4), (-0.15, -1, 0.4)), lh=(0.20, -0.52, 0.52), rh=(-0.20, -0.52, 0.52), look=(0, -0.5))
        else:
            run(p2, a * 1.7 + 0.3, pelvis=(0, 0, 0.72), lean=0.60)
        # defenders come from the right
        adv = 0.95 * ease(a, 0.45, 1.7)
        if a < 0.30:
            g1.place((1.32 - 0.10 * p, 0.50, F + 0.01), -math.pi / 2)
            dig(g1, t, per, B - 3 * per)
        else:
            x = 1.28 - adv
            g1.place((x, 0.50, F + 0.01), -math.pi / 2)
            walk(g1, adv, L=0.95, z=0.74, on=min(1, a), lean=0.42, knees=((0.15, -1, 0.3), (-0.15, -1, 0.3)), lh=(0.12, -0.48, 0.95), rh=(-0.16, -0.18, 0.88), look=(0, -0.25))
            g1.tool.location, g1.tool.rotation_euler = (-0.02, -0.33, 0.92), (-1.75, 0, 0)
        x2 = 2.25 - 0.25 * p - 0.9 * adv
        g2.place((x2, 0.72, slope(x2) + 0.01), -math.pi / 2)
        walk(g2, 0.25 * p + 0.9 * adv, L=0.95, z=0.74, lean=0.38, knees=((0.15, -1, 0.3), (-0.15, -1, 0.3)), rh=(-0.20, -0.42, 1.10), lh=(0.22, -0.22, 0.72), look=(0, -0.25))
        tr.location, tr.rotation_euler = (-0.20, -0.42, 0.95), (0.30, 0, 0)
        tf(t); fl1(t); fl2(t)
        burst.data.energy = 32 * ease(a, 0, 0.15) * (1 - 0.6 * ease(a, 0.3, 1.2))
        for o, x, y, z, vx, vy, vz, spin, wait in chunks:
            b = a - wait
            if b < 0:
                o.location = (0, 0, -40)
                continue
            zz = z + vz * b - 4.9 * b * b
            land = F + 0.05
            if zz < land:
                b = (vz + math.sqrt(max(0.0, vz * vz + 19.6 * (z - land)))) / 9.8
                zz = land
            o.location, o.rotation_euler = (x + vx * b, y + vy * b, zz), [k * b for k in spin]
        dust(t, (-0.05, 0.40, F + 0.55), life=1.25, spread=(0.95, 0.35, 0.9), rise=0.35, start=B)
        hits = [B - 3 * per + per * i for i in range(-2, 4)]
        w.set((0.35, 0, F + 0.8), t, [h for h in hits if h <= B + 0.01], 2.2, 2.4)
        q = ease(p)
        shake = 0.03 * max(0.0, 1 - max(0.0, a) * 2.2) * (a > 0)
        aim(cam, (mix(0.55, 0.0, q) + shake * math.sin(t * 60), mix(-6.7, -6.1, q), mix(-0.4, -0.7, q)), (mix(0.18, 0.0, q), 0.3, mix(-0.82, -0.84, q) + shake * math.sin(t * 47)))
    return update


# ---------- the hidden trench ----------
HALF, DEEP = 1.55, 1.8


def trench_ground(y1=6.2, back=40.0, seed=2, face=None, bottom=-8.0, right=16.0):
    """Ground with a trench along y, cut open at y=0."""
    e = lambda u: u * u * (3 - 2 * u)
    xs = [-right + (right - HALF - 0.4) * k / 40 for k in range(40)]
    mid = [-HALF - 0.4 + (2 * HALF + 0.8) * k / 90 for k in range(91)]
    xs = xs + mid + [-v for v in xs[::-1]]
    ys = [y1 * 1.1 * k / 46 for k in range(46)] + [y1 * 1.1 + (back - y1 * 1.1) * (k / 40) ** 1.6 for k in range(41)]

    def z(x, y):
        n1 = noise.noise(Vector((x * 1.8, y * 1.8, seed)))
        side = min(1.0, max(0.0, (HALF - abs(x) + 0.10 * noise.noise(Vector((y * 1.3, seed * 3.0, x * 0.6)))) / 0.30))
        end = min(1.0, max(0.0, (y1 - y) / 0.35))
        return -DEEP * e(side) * e(end) + 0.05 * n1 * (0.35 + side) * min(1, 0.25 + y)
    vs = [(x, y, z(x, y)) for y in ys for x in xs]
    k = len(xs)
    fs = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(len(ys) - 1) for i in range(k - 1)]
    g = mesh("trenchground", vs, fs, tx.earth(), True)
    g.data.materials.append(tx.cave())
    for pl in g.data.polygons:
        if all(abs(vs[i][0]) < HALF + 0.05 and vs[i][1] < y1 for i in pl.vertices):
            pl.material_index = 1
    top = [z(x, 0.0) for x in xs]
    m = 12
    fv = [(x, 0, bottom + (t_ - bottom) * (q / (m - 1)) ** 0.6) for x, t_ in zip(xs, top) for q in range(m)]
    ff = [(i * m + q, (i + 1) * m + q, (i + 1) * m + q + 1, i * m + q + 1) for i in range(k - 1) for q in range(m - 1)]
    mesh("trenchface", fv, ff, face or tx.strata(), True)
    return z


class Cover:
    """Loose earth lying on the planks. amount(x, y) gives 0-1 of the full thickness."""
    def __init__(self, y1=6.0, thick=0.085, seed=4):
        self.nx, self.ny, self.y1, self.thick = 90, 60, y1, thick
        self.x = np.linspace(-HALF - 0.42, HALF + 0.42, self.nx)
        self.y = y1 * np.linspace(0, 1, self.ny) ** 1.3
        n_ = [[noise.fractal(Vector((x * 2.4, y * 2.4, seed)), 1.0, 2.0, 4) for y in self.y] for x in self.x]
        self.n = np.array(n_)
        X, Y = np.meshgrid(self.x, self.y, indexing="ij")
        self.X, self.Y = X, Y
        fs = [(i * self.ny + j, (i + 1) * self.ny + j, (i + 1) * self.ny + j + 1, i * self.ny + j + 1) for i in range(self.nx - 1) for j in range(self.ny - 1)]
        b = self.nx * self.ny
        fs += [(b + i, b + i + 1, (i + 1) * self.ny, i * self.ny) for i in range(self.nx - 1)]
        self.o = mesh("cover", np.zeros((b + self.nx, 3)), fs, tx.earth((0.40, 0.265, 0.150), (0.21, 0.125, 0.068), "loose", 3.0, 340, 61, 1.0), True)
        self.o.data.materials.append(tx.strata(name="layerface"))
        for pl in self.o.data.polygons[-(self.nx - 1):]:
            pl.material_index = 1
        self.set(1.0)

    def set(self, amount, sag=0.0, xmax=None, ymin=None):
        """xmax and ymin cut the layer off where nothing lies yet, or no longer."""
        a = np.broadcast_to(np.asarray(amount, float), self.X.shape)
        X = self.X if xmax is None else np.minimum(self.X, xmax)
        Y = self.Y if ymin is None else np.maximum(self.Y, ymin)
        h = np.clip(a, 0, 1) * (self.thick + 0.035 * self.n)
        edge = np.clip((self.x[-1] - np.abs(self.X)) / 0.30, 0, 1)
        z = 0.045 + h * edge - sag * np.clip(1 - (self.X / HALF) ** 2, 0, 1)
        co = np.concatenate([np.stack([X, Y - 0.004, z], -1).reshape(-1, 3),
                             np.stack([X[:, 0], Y[:, 0] - 0.004, np.minimum(z[:, 0], 0.048 - sag * np.clip(1 - (self.x / HALF) ** 2, 0, 1))], -1)])
        self.o.data.vertices.foreach_set("co", co.reshape(-1).astype(np.float32))
        self.o.data.update()


def planks(y1=6.0, seed=3, halves=False):
    """Weak boards across the trench: list of (object or two halves, y)."""
    rnd, out = random.Random(seed), []
    m = [wood(f"pk{i}", a, b, 0, 0.8) for i, (a, b) in enumerate((((0.13, 0.075, 0.036), (0.33, 0.21, 0.11)), ((0.10, 0.060, 0.032), (0.27, 0.175, 0.10)), ((0.16, 0.10, 0.052), (0.38, 0.26, 0.15))))]
    y, i = 0.115, 0
    while y < y1:
        w = rnd.uniform(0.17, 0.23)
        L = HALF * 2 + rnd.uniform(0.35, 0.65)
        if halves:
            cut_ = rnd.uniform(-0.45, 0.45)
            two = []
            for s in (-1, 1):
                ln = (L / 2 + cut_ * -s) if s < 0 else (L / 2 - cut_)
                ln = L / 2 - s * cut_
                e = empty("half", (s * L / 2, y, 0.022))
                n_ = 5                                       # splintered end
                vs, fs = [], []
                for zz in (-0.021, 0.021):
                    vs += [(0, -w / 2, zz), (0, w / 2, zz)] + [(-s * (ln + (0.13 if k % 2 else -0.05) * rnd.uniform(0.5, 1.2)), w / 2 - w * k / (n_ - 1), zz) for k in range(n_)]
                c_ = n_ + 2
                fs = [tuple(range(c_))[::-1], tuple(range(c_, 2 * c_))] + [(k, (k + 1) % c_, c_ + (k + 1) % c_, c_ + k) for k in range(c_)]
                o = mesh("board", vs, fs, m[i % 3], False, e)
                two.append(e)
            out.append((two, y, [rnd.uniform(-1, 1) for _ in range(5)]))
        else:
            o = box((L, w, 0.042), (0, y, 0.022), m[i % 3], 0.006)
            out.append((o, y, [rnd.uniform(-1, 1) for _ in range(5)]))
        y += w + rnd.uniform(0.012, 0.045)
        i += 1
    return out


def s7(D):
    reset_scene(exposure=0.75)
    world((0.006, 0.012, 0.036), (0.020, 0.032, 0.066), (0.07, 0.15, 0.42), 0.55)
    trench_ground()
    stars(300, 4, 60)
    wall = tx.masonry()
    plank = wood("gate", (0.05, 0.026, 0.013), (0.14, 0.075, 0.035), 2, 0.7)
    gate_wall(17, wall, plank)
    for i, x in enumerate((-3.6, 3.6)):
        t_, _ = torch(90, i)
        t_.location = (x, 17.0, 5.6)
    mo = ball(1.5, (-6.0, 60, 30), glow("moon", (0.86, 0.92, 1.0), 5.0), 32)
    pk = planks()
    cv = Cover()
    clod = simple("clod", (0.20, 0.115, 0.06), 0.95, 0, 0.6, 7)
    for s in (-1, 1):                                       # heaps of dug earth
        for i in range(3):
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
            for v in bm.verts:
                v.co *= 1 + 0.22 * noise.fractal(v.co * 2.2 + Vector((i, s, 0)), 1.0, 2.0, 5)
            o = from_bm(bm, "heap", tx.earth((0.34, 0.215, 0.12), (0.18, 0.105, 0.057), f"heap{s}{i}", 2.4, 200, 70 + i, 1.0) if (s, i) == (-1, 0) else bpy.data.materials["heap-10"], True)
            o.location, o.scale = (s * (3.55 + 0.4 * i), 1.8 + i * 1.7, -0.05), (0.95, 1.15, 0.62)
    pebbles(110, (-4, 4), (0.03, 3), 3, clod, 0.05)
    m1, m2, m3, m4 = Man("persian", 4), Man("persian3", 9), Man("persian2", 16), Man("persian", 25)
    boss = Man("amasis", 3, cloak=(0.26, 0.035, 0.075))
    lr, fl1 = lamp(34, 1)
    lr.location = (-2.05, 0.28, 0.0)
    lr2, fl2 = lamp(26, 2)
    lr2.location, lr2.rotation_euler = (2.10, 1.35, 0.0), (0, 0, math.pi)
    lr3, fl3 = lamp(14, 4)
    lr3.location = (-0.4, 5.6, 0.12)
    sunlight(2.3, (0.24, 0.45, 1.0), (0.95, 0.0, 0.55), 0.02)
    area((0, -5, 3.5), (0, 0.5, 0), 4, 60, (0.26, 0.45, 1.0))
    grains = [(ball(0.010 + 0.006 * (i % 3), (0, 0, -9), clod, 8), i) for i in range(70)]
    rnd = random.Random(2)
    gp = [(rnd.uniform(0, 1), rnd.uniform(0.05, 1.8), rnd.uniform(-0.18, 0.18)) for _ in grains]
    n_ = len(pk)
    cam = camera(40)

    def update(t, p):
        for i, (o, y, v) in enumerate(pk):                   # laid from the far end towards us
            q = ease(t, 0.05 + 1.85 * (n_ - 1 - i) / n_, 0.05 + 1.85 * (n_ - 1 - i) / n_ + 0.36)
            o.location = (1.3 * (1 - q) * (1 if i % 2 else -1), y, 0.022 + 0.75 * (1 - q) + 0.004 * v[0])
            o.rotation_euler = (0, (0.35 * (1 - q)) * (1 if i % 2 else -1), 0.012 * v[1])
            o.hide_render = q <= 0
        front = mix(-HALF - 0.9, HALF + 1.1, ease(t, 2.35, D - 0.35))
        cv.o.hide_render = front < -HALF - 0.4
        cv.set(np.clip((front - cv.X + 0.25 * cv.n) / 0.55, 0, 1), 0.0, front + 0.05)
        work = t < 2.3
        for k, (m, x, y, yaw, ph) in enumerate(((m1, -2.02, 0.95, math.pi / 2, 0.0), (m2, 2.02, 0.75, -math.pi / 2, 0.4), (m3, -2.05, 2.6, math.pi / 2, 0.7), (m4, 2.05, 3.0, -math.pi / 2, 0.2))):
            m.place((x, y, 0), yaw)
            u = 0.5 + 0.5 * math.sin(TAU * (t / (0.72 if work else 0.85) + ph))
            m.pose(pelvis=(0, 0.12, 0.47), lean=mix(0.62, 0.88, u), twist=0.12 * math.sin(t * 5 + ph * 6), lf=(0.14, -0.22, 0.085), rf=(-0.12, 0.42, 0.10), toes=(0, 1.2), knees=((0.2, -1, 0.5), (-0.1, -1, -0.6)),
                   lh=(0.24, mix(-0.38, -0.66, u), mix(0.24, 0.13, u)), rh=(-0.24, mix(-0.40, -0.68, 1 - u if not work else u), 0.17), look=(0, -0.25))
        boss.place((0.55, 6.9, 0), 0.06)
        boss.pose(rh=(-0.12, -0.34, 1.12), lh=(0.12, -0.34, 1.10), look=(0.25 * math.sin(t * 0.9), 0.10), wind=0.05 + 0.03 * math.sin(t * 2))
        fl1(t); fl2(t); fl3(t)
        for (o, i), (ph, y, dx) in zip(grains, gp):          # loose earth thrown ahead of the edge
            q = (t * 1.5 + ph) % 1
            if t < 2.5 or t > D - 0.4:
                o.location = (0, 0, -9)
                continue
            o.location = (front - 0.45 + 0.75 * q + dx, y, 0.10 + 1.0 * q * (1 - q) * 1.3)
        q = ease(p)
        aim(cam, (mix(-1.25, 0.55, q), mix(-7.0, -6.3, q), mix(1.5, 2.55, q)), (mix(-0.15, 0.05, q), 1.0, mix(0.10, 0.02, q)))
    return update


def s8(D):
    reset_scene(exposure=0.15)
    world((0.16, 0.30, 0.58), (0.72, 0.60, 0.46), (0.36, 0.42, 0.56), 0.55)
    trench_ground()
    wall = tx.masonry()
    plank = wood("gate", (0.07, 0.035, 0.016), (0.19, 0.10, 0.045), 2, 0.7)
    gate_wall(15, wall, plank)
    pk, cv = planks(), Cover()
    clod = simple("clod", (0.26, 0.155, 0.085), 0.95, 0, 0.6, 7)
    pebbles(110, (-4, 4), (0.03, 3), 3, clod, 0.045)
    a, b = Man("amasis", 3, cloak=(0.26, 0.035, 0.075)), Man("greek", 11, cloak=(0.55, 0.50, 0.42))
    a.place((-0.53, 0.62, 0.115), math.pi / 2)
    b.place((0.53, 0.62, 0.115), -math.pi / 2)
    side = []
    for i, (look, x, y, yaw) in enumerate((("persian", -1.35, 1.75, 1.15), ("persian3", -0.75, 2.75, 0.7), ("persian2", -1.75, 3.3, 0.9), ("greek2", 1.35, 1.75, -1.15), ("greek3", 0.75, 2.75, -0.7), ("greek2", 1.75, 3.3, -0.9))):
        m = Man(look, 40 + i, cloak=(0.36, 0.09, 0.05) if i == 3 else ((0.12, 0.17, 0.24) if i == 5 else None)).place((x, y, 0.115), yaw)
        side.append((m, i))
        if i < 3:
            sp = spear(m.root)
            sp.location = (-0.33, -0.23, 0.77)
    grk = [f[0] for f in crowd("greek", (1, 2, 3))]
    for i in range(11):
        inst(grk[i % 3], (-9 + i * 1.8, 15.3, 5.2), 0.1 * math.sin(i))
    sunlight(4.3, (1.0, 0.86, 0.66), (0.80, 0.0, -0.75), 0.02)
    area((0, -5, 2.5), (0, 0.5, 1), 3.0, 120, (1.0, 0.85, 0.68))
    under = area((0.0, -2.6, -1.0), (0, 2.0, -0.7), 1.4, 26, (1.0, 0.62, 0.36))
    grains = [(ball(0.007 + 0.004 * (i % 3), (0, 0, -9), clod, 8), i) for i in range(90)]
    rnd = random.Random(12)
    gp = [(rnd.choice((-0.72, -0.60, 0.58, 0.70, 0.05)) + rnd.gauss(0, 0.018), rnd.uniform(0.02, 0.9), rnd.random(), rnd.uniform(0.8, 1.1)) for _ in grains]
    cam = camera(40)

    def update(t, p):
        load = 0.035 + 0.030 * ease(p, 0.35, 1.0) + 0.004 * math.sin(t * 7)
        for i, (o, y, v) in enumerate(pk):
            o.location, o.rotation_euler = (0, y, 0.022 - load * 0.75 + 0.004 * v[0]), (0, 0, 0.012 * v[1])
        cv.set(1.0, load)
        q = ease(t, 0.15, 1.0)
        shake_ = 0.018 * math.sin(t * 6.5) * ease(t, 1.0, 1.3)
        lift = ease(t, 0.9, 1.7)
        hand = 1.13 + shake_
        a.root.location.z = b.root.location.z = 0.115 - load
        a.pose(lean=0.05, rh=(mix(-0.25, -0.02, q), mix(-0.15, -0.535, q), mix(0.85, hand, q)), lh=(0.27, mix(-0.06, -0.12, lift), mix(0.80, 1.86, lift)), look=(0.0, 0.02), lf=(0.10, -0.12, 0.085), rf=(-0.10, 0.10, 0.085), wind=0.03 + 0.02 * math.sin(t * 2))
        b.pose(lean=0.05, rh=(mix(-0.25, 0.02, q), mix(-0.15, -0.535, q), mix(0.85, hand, q)), lh=(0.27, mix(-0.06, -0.12, lift), mix(0.80, 1.86, lift)), look=(0.0, 0.0), lf=(0.10, -0.12, 0.085), rf=(-0.10, 0.10, 0.085), wind=0.03 + 0.02 * math.sin(t * 2 + 1))
        for m, i in side:
            up = ease(t, 1.1 + 0.12 * i, 1.8 + 0.12 * i) if i > 2 else 0
            m.pose(rh=(-0.33, -0.20, 1.12) if i < 3 else (-0.27, mix(-0.06, -0.14, up), mix(0.80, 1.82, up)), lh=(0.26, -0.06, 0.81 + 0.008 * math.sin(t * 2 + i)), look=(0, 0.02 * math.sin(t + i)))
        for (o, i), (x, y, ph, v) in zip(grains, gp):
            q2 = (t * 1.25 * v + ph) % 1
            z = -load - 4.9 * (q2 * 0.62) ** 2
            o.location = (x, y, z) if z > -DEEP + 0.02 and ph < 0.35 + 0.65 * p else (0, 0, -9)
        q = ease(p, 0.18, 0.92)
        aim(cam, (mix(0.55, -0.25, q), mix(-4.7, -6.9, q), mix(1.45, 0.35, q)), (mix(0.02, 0.0, q), 0.62, mix(1.18, 0.02, q)))
    return update


def s9(D):
    reset_scene(exposure=0.15)
    world((0.16, 0.28, 0.52), (0.74, 0.58, 0.42), (0.34, 0.39, 0.52), 0.55)
    zf = trench_ground(4.2)
    wall = tx.masonry()
    plank = wood("gate", (0.07, 0.035, 0.016), (0.19, 0.10, 0.045), 2, 0.7)
    GY = 10.0
    doors = gate_wall(GY, wall, plank)
    town(GY + 6, GY + 30, 14)
    box((3.4, 7, 0.02), (0, GY + 2, 0.005), tx.earth(name="lane"))
    pk, cv = planks(4.0, halves=True), Cover(4.05)
    clod = simple("clod", (0.26, 0.155, 0.085), 0.95, 0, 0.6, 7)
    pebbles(110, (-4, 4), (0.03, 4), 3, clod, 0.045)
    B = 2.30
    smash = []
    for i, (look, x, y) in enumerate((("persian", -2.0, 0.75), ("persian3", 2.0, 1.15))):
        m = Man(look, 4 + 5 * i).place((x, y, 0), math.pi / 2 if x < 0 else -math.pi / 2)
        m.tool = pickaxe(m.root)
        smash.append(m)
    folk = [Man(l, 50 + i, cloak=c_) for i, (l, c_) in enumerate((("greek", (0.55, 0.50, 0.42)), ("greek2", None), ("greek3", None)))]
    runs = crowd("persian", (1, 2, 3, 4), poses=14, moving=True)
    rnd = random.Random(14)
    men = []
    for i in range(34):
        s = -1 if i % 2 else 1
        men.append((inst(runs[i % 4][0], (0, 0, -40)), i % 4, rnd.random(), Vector((s * rnd.uniform(2.3, 5.4), rnd.uniform(-0.4, 5.5) if i > 7 else rnd.uniform(2.5, 5), 0)), Vector((rnd.uniform(-1.05, 1.05), GY + 0.5, 0)), rnd.uniform(3.3, 4.6), rnd.uniform(0, 0.45)))
    chunks = []
    for i in range(90):
        o = ball(rnd.uniform(0.02, 0.075), (0, 0, -9), clod, 8, (1, rnd.uniform(0.6, 1), rnd.uniform(0.5, 0.9)))
        chunks.append((o, rnd.uniform(-HALF, HALF), rnd.uniform(0.02, 3.8), rnd.uniform(-0.8, 0.8), rnd.uniform(0.2, 2.2)))
    dust, dust2 = puffs(15, 5, (0.66, 0.50, 0.34), 0.50, 0.55), puffs(7, 9, (0.66, 0.50, 0.34), 0.30, 0.7)
    sunlight(4.3, (1.0, 0.82, 0.60), (0.92, 0.0, -0.80), 0.02)
    area((0, -5, 2.5), (0, 0.5, 1), 3.0, 110, (1.0, 0.85, 0.68))
    cam = camera(40)
    fall = lambda y: B + 0.05 + 0.11 * y

    def update(t, p):
        op = ease(t, 0.10, 1.55)
        for e, s in doors:
            e.rotation_euler = (0, 0, s * -1.75 * op)
        for i, m in enumerate(folk):
            q = ease(t, 0.3, 1.9)
            back = ease(t, B + 0.25, D)
            x = (-0.55, 0.15, 0.80)[i]
            m.place((x, GY + 2.6 - 2.3 * q + 3.0 * back + 0.35 * i, 0), 0.0 if back < 0.1 else mix(0, math.pi * 0.9, ease(back, 0.1, 0.35)))
            if back > 0.1:
                run(m, t * 1.7 + i * 0.3)
            else:
                walk(m, 2.3 * q + i, on=min(1, 5 * q * (1 - q)), rh=(-0.32, -0.30, mix(0.85, 1.55, q) if i == 0 else 0.85), lh=(0.30, -0.18, 0.9))
        for i, m in enumerate(smash):                        # two men strike the boards
            per = 0.62
            u = t - (B - 2 * per) - 0.10 * i
            if t < B + 0.35:
                k_ = ((u / per) % 1.0) if u > -0.4 else 0.55
                k = (1 - ease(k_, 0, 0.55)) if k_ < 0.55 else ease(k_, 0.62, 1.0) ** 2
                hx = Vector((0, mix(-0.12, -0.55, k), mix(1.55, 0.72, k)))
                ang = mix(2.8, 0.75, k)
                d = Vector((0, -math.sin(ang), -math.cos(ang)))
                m.pose(pelvis=(0, 0.04, mix(0.93, 0.80, k)), lean=mix(-0.08, 0.62, k), lf=(0.16, -0.20, 0.085), rf=(-0.14, 0.24, 0.085), lh=hx + d * 0.10 + Vector((0.03, 0, 0)), rh=hx - d * 0.18 + Vector((-0.03, 0, 0)), look=(0, 0.1))
                m.tool.location, m.tool.rotation_euler = hx, (-ang, 0, 0)
            else:
                q = t - B - 0.35
                s = -1 if i == 0 else 1
                st = Vector((s * 2.0, 0.75 + 0.4 * i, 0))
                go = Vector((s * 1.0, GY, 0)) - st
                m.place(st + go.normalized() * 3.8 * q * min(1, q * 2.5), math.atan2(go.x, -go.y))
                run(m, t * 1.55 + i * 0.5)
                m.tool.location, m.tool.rotation_euler = (-0.26, -0.3, 1.1), (-2.2, 0, 0)
        jolt = 0.05 * max([max(0.0, 1 - abs(t - (B - 0.62 * k)) * 7) for k in (1, 2)])
        gone = (t - B - 0.05) / 0.11
        cv.o.hide_render = gone > 4.0
        cv.set(1.0, jolt * 0.4, None, max(0.0, gone))
        for two, y, v in pk:
            a = t - fall(y)
            for s, e in zip((-1, 1), two):
                if a <= 0:
                    e.location, e.rotation_euler = (e.location.x, y, 0.022), (0, s * 0.02 + s * jolt * 0.6, 0)
                    continue
                ang = min(1.12 + 0.18 * v[0], 6.5 * a * a + 1.5 * a)
                slip = 0.55 * ease(a, 0.35, 0.8)
                e.rotation_euler = (0.25 * v[1] * ease(a, 0, 0.5), s * -ang, 0.22 * v[2] * ease(a, 0, 0.5))
                e.location.z = 0.022 - slip * (0.7 + 0.5 * abs(v[3]))
                e.location.y = y
        for o, x, y, vx, vz in chunks:
            a = t - fall(y)
            if a < 0:
                o.location = (0, 0, -40)
                continue
            z = 0.05 + vz * a - 4.9 * a * a
            o.location = (x + vx * a, y, max(z, -DEEP + 0.08 + 0.12 * abs(vx)))
        dust(t, (0, 1.4, -0.45), life=1.05, spread=(1.30, 1.5, 0.9), rise=0.25, start=B)
        dust2(t, (0, GY - 3.0, 0.1), life=1.6, spread=(2.8, 1.6, 0.3), rise=0.2, start=B + 0.8)
        for o, k, ph, st, to, v, wait in men:
            a = t - B - 0.15 - wait
            d = to - st
            if a < 0:
                pos = st - d.normalized() * 0.0 + Vector((4.5 if st.x > 0 else -4.5, 0, 0))
                o.location = (pos.x, pos.y, -40)
                continue
            enter = ease(a, 0, 0.5)
            side = (1 - enter) * (2.6 if st.x > 0 else -2.6)
            L = d.length
            run_ = min(L + 8, v * a)
            q = min(1.0, run_ / L)
            pos = st + d * q + Vector((side, 0, 0)) + Vector((0, max(0, run_ - L), 0))
            o.location = pos
            o.rotation_euler = (0, 0, math.atan2(d.x, -d.y) if run_ < L else math.pi)
            o.data = runs[k][int((t * 1.6 + ph) * 14) % 14]
        q = ease(t, 0.7, B - 0.25)
        e = ease(t, B + 0.45, D)
        hit = 0.05 * max(0.0, 1 - max(0.0, t - B) * 2.5) * (t > B)
        aim(cam, (mix(0.9, 0.0, q) + hit * math.sin(t * 55), mix(-3.6, -7.0, q) - 0.4 * e, mix(1.75, 1.55, q) + 0.5 * e), (0.0, 4.0, mix(2.05, 0.35, q) + 0.45 * e + hit * math.sin(t * 43)))
    return update


# ---------- 10. the same trick in the First World War ----------
def s10(D):
    face, inn = stage(0.25, True)
    world((0.01, 0.01, 0.012), (0.01, 0.01, 0.012), (0.10, 0.12, 0.17), 0.45)
    fa, fb = -0.55, -3.05
    A = Cut(-5, 5, -1.10, face, inn, 240, 1.35, 3, top=lambda x: 5.0)
    B_ = Cut(-5, 5, -9, face, inn, 240, 1.25, 9, top=lambda x: -1.10)
    A.set(lambda x: fa + 0.02 * math.sin(x * 3), lambda x: fa + 1.62 * max(0.0, 1 - max(0, (x - 0.55) / 0.55) ** 2.4) ** 0.5 if x < 1.1 else -9)
    B_.set(lambda x: fb + 0.02 * math.sin(x * 3), lambda x: fb + 1.58 * max(0.0, 1 - max(0, (-0.10 - x) / 0.5) ** 2.4) ** 0.5 if x > -0.60 else -9)
    prop = wood("prop", (0.10, 0.065, 0.038), (0.27, 0.19, 0.11), 2, 0.8)
    beam = wood("beamx", (0.10, 0.065, 0.038), (0.27, 0.19, 0.11), 1, 0.8)
    for x in (-1.75, -0.62):
        cyl(0.060, 1.50, (x, 1.05, fa + 0.75), prop, 14)
        cyl(0.060, 1.50, (x, 0.10, fa + 0.75), prop, 14)
        cyl(0.065, 1.20, (x, 0.58, fa + 1.50), beam, 14, rot=(math.pi / 2, 0, 0))
    for x in (2.05,):
        cyl(0.060, 1.46, (x, 1.0, fb + 0.73), prop, 14)
        cyl(0.065, 1.15, (x, 0.55, fb + 1.46), beam, 14, rot=(math.pi / 2, 0, 0))
    tom = Man("tommy", 5, beard=False, hat="helmet", skin=(0.50, 0.31, 0.21))
    tom.place((-0.42, 0.58, fa + 0.01), math.pi / 2 - 0.45)
    foe = Man("tommy", 8, beard=False, hat="hair", skin=(0.47, 0.29, 0.20))
    for o in (foe.tunic, foe.legs[0], foe.legs[1], foe.arms[0], foe.arms[1]):
        o.o.data.materials.clear()
        o.o.data.materials.append(simple("feldgrau", (0.16, 0.185, 0.17), 0.92, 0, 0.35, 34, 0.16))
    foe.place((1.08, 0.52, fb + 0.01), -math.pi / 2)
    foe.tool = pickaxe(foe.root)
    # the listening set: two discs on the ground, rubber tubes to the ears
    dw, br = wood("disc", (0.16, 0.075, 0.032), (0.33, 0.17, 0.075), 0, 0.45), bronze("discbrass", (0.86, 0.58, 0.24), 0.22)
    rub = simple("rubber", (0.022, 0.020, 0.019), 0.5)
    discs = [Vector((0.24, 0.30, fa + 0.045)), Vector((0.42, 0.62, fa + 0.045))]
    for d in discs:
        cyl(0.088, 0.060, d, dw, 40, bevel=0.008)
        cyl(0.068, 0.012, d + Vector((0, 0, 0.034)), br, 40, bevel=0.003)
        cyl(0.014, 0.05, d + Vector((0, 0, 0.055)), br, 14)
    tubes = [tube([(0, 0, 0)] * 12, 0.0095, rub, res=2) for _ in (0, 1)]
    candle = empty("candle", (-1.05, 0.28, fa))
    cyl(0.026, 0.16, (0, 0, 0.08), simple("wax", (0.75, 0.68, 0.50), 0.5), 16, parent=candle)
    lb, flb = lamp(20, 3, body=False, parent=candle)
    lb.location = (-0.092, 0, 0.12)
    lr, fl1 = lamp(24, 1)
    lr.location, lr.rotation_euler = (1.72, 0.30, fb), (0, 0, math.pi)
    lr2, fl2 = lamp(18, 2)
    lr2.location = (0.20, 0.95, fb)
    st = simple("chalkbit", (0.50, 0.47, 0.40), 0.9, 0, 0.4)
    pebbles(60, (-2.4, 0.9), (0.08, 1.0), 3, st, 0.045, fa + 0.01)
    pebbles(70, (-0.1, 2.4), (0.08, 1.0), 4, st, 0.055, fb + 0.01)
    area((-1.2, -3.4, 1.8), (0, 0.4, 0.0), 1.6, 46, (1.0, 0.76, 0.50))
    area((1.0, -3.2, -1.2), (0.6, 0.4, -2.3), 1.6, 26, (0.75, 0.82, 1.0))
    area((0, -4.5, 3.5), (0, 0, -1), 3.0, 30, (0.50, 0.62, 0.95))
    w = Waves(-4, 4, -5, 5, strength=2.6, ground=True)
    cam = camera(40)
    hit = Vector((0.02, 0, fb + 0.75))
    strikes = [0.2 + 0.85 * i for i in range(-3, 9)]

    def update(t, p):
        near = max([math.exp(-((t - s - 0.75) * 3.0)) for s in strikes if t - s > 0.75] or [0])
        br_ = 0.006 * math.sin(t * 2.2)
        tom.pose(pelvis=(0, 0.10, 0.47 + br_), lean=0.52 + br_, lf=(0.18, -0.20, 0.085), rf=(-0.14, 0.44, 0.10), toes=(0, 1.2), knees=((0.35, -1, 0.4), (-0.1, -1, -0.6)),
                 lh=(0.33, -0.70, 0.20), rh=(-0.10, -0.64, 0.17), look=(0.10 * math.sin(t * 0.8), 0.10 - 0.22 * ease(t, 1.7, 2.2)), roll=0.10)
        bpy.context.view_layer.update()
        hd = tom.head.matrix_world
        for k, (cu, d) in enumerate(zip(tubes, discs)):
            ear = hd @ Vector((0.088 if k else -0.088, 0.008, -0.010))
            chin = hd @ Vector((0.045 if k else -0.045, -0.16, -0.19))
            s_ = d + Vector((0, 0, 0.08))
            up = d + Vector((-0.02, 0, 0.26))
            pts = []
            for i in range(12):
                q = i / 11
                pts.append(((1 - q) ** 3) * s_ + 3 * q * (1 - q) ** 2 * up + 3 * q * q * (1 - q) * chin + q ** 3 * ear)
            for sp_, q in zip(cu.data.splines[0].points, pts):
                sp_.co = (*q, 1)
        dig(foe, t, 0.85, 0.2)
        flb(t); fl1(t); fl2(t)
        w.set(hit, t, [s + d for s in strikes for d in (0, 0.13)], 2.1, 2.9)
        q = ease(p)
        aim(cam, (mix(0.10, 0.18, q), mix(-4.6, -6.2, q), mix(0.30, -0.70, q)), (mix(0.02, 0.14, q), 0.4, mix(0.10, -1.05, q)))
    return update


# ---------- 11. what was left ----------
def s11(D):
    reset_scene(exposure=0.10)
    world((0.10, 0.13, 0.28), (0.66, 0.27, 0.10), (0.24, 0.22, 0.32), 0.50)
    trench_ground(4.2)
    wall = tx.masonry()
    plank = wood("gate", (0.06, 0.03, 0.014), (0.17, 0.09, 0.04), 2, 0.7)
    GY = 10.0
    for e, s in gate_wall(GY, wall, plank):
        e.rotation_euler = (0, 0, s * -1.75)
    town(GY + 6, GY + 30, 14)
    rnd = random.Random(3)
    for two, y, v in planks(4.0, halves=True):
        for s, e in zip((-1, 1), two):
            e.rotation_euler = (0.25 * v[1], s * -(1.0 + 0.2 * v[0]), 0.25 * v[2])
            e.location.z = -0.35 - 0.3 * abs(v[3])
    clod = simple("clod", (0.26, 0.155, 0.085), 0.95, 0, 0.6, 7)
    pebbles(150, (-4, 5), (0.03, 4), 3, clod, 0.05)
    pebbles(120, (-1.3, 1.3), (0.05, 3.8), 9, clod, 0.10, -DEEP + 0.03)
    sh = shield()
    sh.location, sh.rotation_euler = (2.42, 1.05, 0.40), (-0.50, 0.10, 0.16)
    bk = box((0.75, 0.5, 0.46), (2.55, 1.52, 0.22), wall, 0.04, rot=(0, 0, 0.3))
    box((0.5, 0.4, 0.34), (3.15, 1.30, 0.16), wall, 0.04, rot=(0.1, 0, -0.4))
    sp = spear()
    sp.location, sp.rotation_euler = (1.95, 0.40, 0.03), (0, 1.54, 0.25)
    smoke = [(puffs(9, 60 + i, (0.13, 0.105, 0.10), 0.55, 1.5), pos) for i, pos in enumerate(((-4.6, GY + 9, 4.0), (5.2, GY + 11, 4.5), (0.6, GY + 16, 4.0)))]
    fires, flames = [], []
    fm = [flame_mat(f"blaze{i}", c_, k_) for i, (c_, k_) in enumerate((((1.0, 0.10, 0.005), 0.9), ((1.0, 0.18, 0.01), 0.9), ((1.0, 0.30, 0.03), 0.9)))]
    for i, (pos, sz) in enumerate((((-0.55, GY + 8.5, 0.0), 1.0), ((1.6, GY + 11, 0.0), 1.2), ((-1.7, GY + 13, 2.6), 1.2))):
        fires.append(point((pos[0], pos[1] - 0.6, pos[2] + 1.2), 170, (1.0, 0.34, 0.07), 0.5))
        for k in range(16):
            j = k % 3
            o = lathe([(0.0, 0.0), (0.16, 0.10), (0.20, 0.28), (0.13, 0.55), (0.05, 0.82), (0.0, 1.0)], fm[j], 12)
            w_ = rnd.uniform(-0.75, 0.75) * sz * (1 - 0.3 * j)
            o.location = (pos[0] + w_, pos[1] - 0.12 * j + rnd.uniform(-0.2, 0.2), pos[2])
            flames.append((o, sz * (1.35 - 0.33 * j) * (1.15 - abs(w_) / sz), rnd.uniform(0, 9)))
        for k in range(9):
            box((rnd.uniform(0.7, 1.5), 0.10, 0.10), (pos[0] + rnd.uniform(-0.3, 0.3), pos[1] + rnd.uniform(-0.3, 0.3), pos[2] + 0.12 + 0.03 * k), simple("char", (0.02, 0.014, 0.010), 0.9) if k == 0 else bpy.data.materials["char"], rot=(0, rnd.uniform(-0.3, 0.3), rnd.uniform(0, 3)))
    emb = specks(70, [(-2.5, 4.5), (0.2, 9), (0.0, 5.0)], 0.010, glow("ember", (1.0, 0.30, 0.04), 5), 8)
    sunlight(3.2, (1.0, 0.50, 0.24), (1.25, 0.0, 0.62), 0.03)
    area((0.4, -2.6, 2.4), (2.4, 1.0, 0.4), 1.2, 75, (1.0, 0.72, 0.46))
    area((-3.5, -3.0, 3.0), (0, 1, 0), 2.5, 70, (0.55, 0.62, 1.0))
    cam = camera(42)

    def update(t, p):
        for mv, pos in smoke:
            mv(t + 20, pos, life=6.0, spread=(1.3, 1.0, 0.8), rise=1.5, loop=True)
        for i, l in enumerate(fires):
            l.data.energy = 170 * (1 + 0.18 * math.sin(t * 9 + i * 2) + 0.10 * math.sin(t * 17 + i))
        for o, h, ph in flames:
            o.scale = (h * (0.8 + 0.12 * math.sin(t * 7 + ph)), h * 0.8, h * (1.0 + 0.28 * math.sin(t * 11 + ph) + 0.16 * math.sin(t * 19 + ph * 2)))
            o.rotation_euler = (0, 0.16 * math.sin(t * 6 + ph), ph)
        emb(t, (0.25, 0, 0.55), 0.12)
        q = ease(t, 2.3, D + 0.3)
        a = ease(t, 0, 2.6)
        near = (mix(1.85, 2.15, a), mix(-1.55, -1.85, a), mix(0.75, 0.80, a))
        aim(cam, mix(near, (1.45, -7.4, 2.7), q), mix((2.42, 1.05, 0.24), (0.98, 3.0, 0.62), q))
    return update


SCENES = {k: v for k, v in globals().items() if len(k) in (2, 3) and k[0] == "s" and k[1:].isdigit()}


def render(name, D, frames, out, fps=30, ext="PNG"):
    """Draw the given frame numbers of one scene into a folder."""
    import time
    FOG.clear()
    update = SCENES[name](D)
    for m in bpy.data.materials:
        m.cycles.emission_sampling = "NONE"
    s = bpy.context.scene
    s.render.image_settings.file_format = ext
    Path(out).mkdir(parents=True, exist_ok=True)
    for f in frames:
        t0 = time.time()
        t = f / fps
        update(t, min(1.0, t / D))
        s.cycles.seed = f
        s.render.filepath = str(Path(out) / f"{name}_{f:05}.{ext.lower()}")
        bpy.ops.render.render(write_still=True)
        print(f"FRAME {name} {f} {time.time() - t0:.1f}s", flush=True)
