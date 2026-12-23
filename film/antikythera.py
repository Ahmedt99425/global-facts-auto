"""3D scenes for scripts/003-antikythera-3d.json. Each scene function returns update(t, p): seconds and 0-1 progress."""
import math, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib import *

ZODIAC = "ΚΡΙΟΣ ΤΑΥΡΟΣ ΔΙΔΥΜΟΙ ΚΑΡΚΙΝΟΣ ΛΕΩΝ ΠΑΡΘΕΝΟΣ ΧΗΛΑΙ ΣΚΟΡΠΙΟΣ ΤΟΞΟΤΗΣ ΑΙΓΟΚΕΡΩΣ ΥΔΡΟΧΟΟΣ ΙΧΘΥΕΣ".split()
MONTHS = "ΘΩΘ ΦΑΩΦΙ ΑΘΥΡ ΧΟΙΑΚ ΤΥΒΙ ΜΕΧΕΙΡ ΦΑΜΕΝΩΘ ΦΑΡΜΟΥΘΙ ΠΑΧΩΝ ΠΑΥΝΙ ΕΠΕΙΦ ΜΕΣΟΡΗ".split()
STARS = ["ΥΑΔΕΣ ΔΥΟΝΤΑΙ ΕΣΠΕΡΙΑΙ", "ΤΑΥΡΟΣ ΑΡΧΕΤΑΙ ΕΠΙΤΕΛΛΕΙΝ", "ΛΥΡΑ ΕΠΙΤΕΛΛΕΙ ΕΣΠΕΡΙΑ", "ΠΛΕΙΑΣ ΕΠΙΤΕΛΛΕΙ ΕΩΙΑ",
         "ΥΑΣ ΕΠΙΤΕΛΛΕΙ ΕΩΙΑ", "ΔΙΔΥΜΟΙ ΑΡΧΟΝΤΑΙ ΕΠΙΤΕΛΛΕΙΝ", "ΑΕΤΟΣ ΕΠΙΤΕΛΛΕΙ ΕΣΠΕΡΙΟΣ", "ΑΡΚΤΟΥΡΟΣ ΔΥΝΕΙ ΕΩΙΟΣ"]
WARM, COOL = (1.0, 0.72, 0.42), (0.45, 0.65, 1.0)


def ticks(r0, r1, count, z, mat, parent, width=0.0022, every=0, long=0.0):
    vs, fs = [], []
    for i in range(count):
        a = TAU * i / count
        rr = r1 + (long if every and i % every == 0 else 0)
        ca, sa, b = math.cos(a), math.sin(a), len(vs)
        vs += [(x * ca - y * sa, x * sa + y * ca, z) for x, y in ((r0, -width), (rr, -width), (rr, width), (r0, width))]
        fs.append((b, b + 1, b + 2, b + 3))
    return mesh("ticks", vs, fs, mat, parent=parent)


def arc_words(words, r, size, z, mat, parent, start=0.0):
    """Words read clockwise around a ring, one per sector."""
    step = TAU / len(words)
    for i, w in enumerate(words):
        mid = math.pi / 2 - start - (i + 0.5) * step
        gap = size * 0.80 / r
        for j, ch in enumerate(w):
            a = mid - (j - (len(w) - 1) / 2) * gap
            text(ch, size, (r * math.cos(a), r * math.sin(a), z), mat, (0, 0, a - math.pi / 2), parent, 0.0008)


def machine(parent=None, detail=True, polished=True):
    """The complete device as published reconstructions show it. Front faces local +Z, up is local +Y."""
    root = empty("machine", parent=parent)
    br = bronze("plate", (0.72, 0.40, 0.16), 0.30, 0.0, 0.18)
    light = bronze("ringmetal", (0.86, 0.55, 0.24), 0.22, 0.0, 0.12)
    dark = bronze("darkmetal", (0.25, 0.13, 0.06), 0.42)
    ink = simple("ink", (0.035, 0.018, 0.010), 0.7)
    gold = bronze("gold", (1.0, 0.68, 0.22), 0.14, 0.0, 0.05)
    wd = wood("case", axis=1)
    for x in (-0.86, 0.86):
        box((0.10, 3.40, 0.90), (x, 0, 0), wd, 0.015, root)
    for y in (-1.65, 1.65):
        box((1.82, 0.10, 0.90), (0, y, 0), wood("caseh", axis=0), 0.015, root)
    box((1.62, 3.20, 0.03), (0, 0, 0.40), br, 0.006, root)
    box((1.62, 3.20, 0.03), (0, 0, -0.40), br, 0.006, root)
    for x in (-0.76, 0.76):
        for y in (-1.55, 1.55):
            ball(0.028, (x, y, 0.418), light, 16, (1, 1, 0.5), root)
    ring(0.665, 0.775, 0.024, (0, 0, 0.415), light, parent=root)
    ring(0.535, 0.655, 0.030, (0, 0, 0.415), br, parent=root)
    cyl(0.53, 0.012, (0, 0, 0.418), dark, 128, parent=root)
    for r in (0.20, 0.30, 0.41):
        ring(r, r + 0.006, 0.010, (0, 0, 0.424), light, parent=root, bevel=0)
    if detail:
        ticks(0.632, 0.655, 360, 0.4462, ink, root, 0.0011, 30, 0.0)
        ticks(0.665, 0.690, 354, 0.4402, ink, root, 0.0011)
        ticks(0.535, 0.655, 12, 0.4464, ink, root, 0.0025)
        ticks(0.665, 0.775, 12, 0.4404, ink, root, 0.0025)
        arc_words(ZODIAC, 0.588, 0.050, 0.4466, ink, root)
        arc_words(MONTHS, 0.732, 0.050, 0.4406, ink, root)
        for k, s in enumerate(STARS):
            y = (1.40 - k * 0.135) if k < 4 else (-1.0 - (k - 4) * 0.135)
            text(s, 0.082, (0, y, 0.4165), ink, parent=root, depth=0.0006)
        for y in (1.47, 0.90, -0.90, -1.50):
            box((1.44, 0.006, 0.002), (0, y, 0.4165), ink, parent=root)
    # pointers
    sun = empty("sun", (0, 0, 0.445), root)
    box((0.62, 0.012, 0.006), (0.31, 0, 0), light, 0.002, sun)
    ball(0.052, (0.47, 0, 0.03), gold, 32, parent=sun)
    moon = empty("moon", (0, 0, 0.470), root)
    box((0.60, 0.014, 0.006), (0.30, 0, 0), light, 0.002, moon)
    mb = empty("moonball", (0.355, 0, 0.035), moon)
    m, n = new_mat("halfmoon")
    x = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Object"]}).outputs["X"]
    c = n.ramp(n.math("ADD", 0.5, n.math("MULTIPLY", x, 60)), [(0.45, (0.012, 0.012, 0.016)), (0.55, (0.86, 0.86, 0.83))])
    finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": 0.35}).outputs[0])
    ball(0.050, (0, 0, 0), m, 32, parent=mb)
    ball(0.075, (0, 0, 0.47), light, 32, (1, 1, 0.55), root)
    # handle on the right-hand side
    crank = empty("crank", (0.91, 0, 0), root)
    cyl(0.045, 0.22, (0.08, 0, 0), light, rot=(0, math.pi / 2, 0), parent=crank)
    cyl(0.12, 0.03, (0.05, 0, 0), light, rot=(0, math.pi / 2, 0), parent=crank, bevel=0.006)
    box((0.045, 0.42, 0.07), (0.19, 0.18, 0), light, 0.012, crank)
    cyl(0.040, 0.24, (0.32, 0.35, 0), wood("knob", axis=0), rot=(0, math.pi / 2, 0), parent=crank, bevel=0.012)

    def pose(sun_deg, moon_deg, turn=0.0):
        s, q = math.radians(90 - sun_deg), math.radians(90 - moon_deg)
        sun.rotation_euler, moon.rotation_euler = (0, 0, s), (0, 0, q)
        mb.rotation_euler = (0, 0, s - q)          # lit half always looks towards the Sun
        crank.rotation_euler = (turn, 0, 0)
    pose(0, 90)
    return root, pose


def stand(root, loc=(0, 0, 0), yaw=0.0):
    root.rotation_euler = (math.pi / 2, 0, yaw)
    root.location = loc


def lump(mat, parent=None, seed=3, size=(1.05, 0.90, 0.24), sub=6):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1)
    for v in bm.verts:
        p = v.co.normalized()
        flat = 1 / max(1e-4, (abs(p.x) ** 3 + abs(p.y) ** 3 + abs(p.z) ** 3) ** (1 / 3))
        q = p * mix(1.0, flat, 0.55)
        big = noise.fractal(p * 1.7 + Vector((seed, 0, 0)), 1.0, 2.0, 5)
        fine = noise.fractal(p * 7.0 + Vector((0, seed, 0)), 0.9, 2.1, 5)
        q *= 1 + 0.17 * big
        v.co = Vector((q.x * size[0], q.y * size[1], q.z * size[2] + 0.055 * fine))
    return from_bm(bm, "lump", mat, True, parent)


def corroded(name="corroded"):
    m, n = new_mat(name)
    obj = n("ShaderNodeTexCoord").outputs["Object"]
    a = n.noise(3.2, 6, 0.68, obj).outputs["Fac"]
    b = n.noise(14, 4, 0.7, obj).outputs["Fac"]
    col = n.ramp(a, [(0.30, (0.020, 0.040, 0.030)), (0.44, (0.055, 0.150, 0.110)), (0.55, (0.150, 0.300, 0.220)),
                     (0.64, (0.200, 0.135, 0.070)), (0.78, (0.330, 0.330, 0.250))])
    bump = n("ShaderNodeBump", {"Strength": 0.9, "Distance": 0.035, "Height": n.math("ADD", a, n.math("MULTIPLY", b, 0.7))}).outputs[0]
    return finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.72, "Metallic": 0.15, "Normal": bump}).outputs[0])


# ---------- 1. golden gears ----------
def s1(D):
    reset_scene(exposure=0.15)
    world((0.020, 0.012, 0.008), (0.006, 0.004, 0.003), (0.16, 0.10, 0.06), 0.8)
    m1, m2, m3 = bronze("g1", (0.86, 0.50, 0.18), 0.22), bronze("g2", (0.74, 0.40, 0.15), 0.28), bronze("g3", (0.95, 0.62, 0.26), 0.20)
    steel = bronze("axle", (0.55, 0.30, 0.12), 0.35)
    M = 0.062
    G = {}

    def put(key, teeth, z, mat, frm=None, deg=0.0, spokes=4, same=None):
        g, r = gear(teeth, M, 0.10, spokes, mat)
        if frm:
            f = G[frm]
            th = math.radians(deg)
            loc = f["loc"] + Vector((math.cos(th), math.sin(th), 0)) * (f["r"] + r)
            ph, w = mesh_phase(f["ph"], f["n"], teeth, th), -f["w"] * f["n"] / teeth
        elif same:
            loc, ph, w = G[same]["loc"].copy(), 0.0, G[same]["w"]
            loc.z = z
        else:
            loc, ph, w = Vector((0, 0, z)), 0.0, 0.30
        g.location = loc
        G[key] = dict(o=g, r=r, n=teeth, loc=loc, ph=ph, w=w)
        cyl(max(0.05, r * 0.07), 0.55, (loc.x, loc.y, loc.z), steel, 32, bevel=0.008)

    put("a", 64, 0, m1)
    put("b", 38, 0, m2, "a", 52)
    put("c", 24, 0, m3, "b", 118, 3)
    put("d", 48, 0, m2, "a", -58)
    put("e", 53, 0, m1, "b", 12)
    put("p", 24, 0.20, m3, same="a", spokes=3)
    put("q", 57, 0.20, m1, "p", 168)
    put("r", 32, 0.20, m3, "p", -20, 4)
    put("s", 30, 0, m1, "d", -120)
    box((14, 14, 0.1), (0, 0, -0.42), bronze("back", (0.16, 0.085, 0.04), 0.5))
    area((-3.5, 3.5, 4.0), (0, 0.5, 0), 1.2, 520, WARM, 5)
    area((4.5, -1.5, 2.2), (0.5, 0, 0), 0.8, 260, (1.0, 0.50, 0.20), 5)
    rim = area((2.5, 6.0, 1.6), (0, 0, 0), 4.0, 300, COOL, 0.6)
    sp = specks(46, [(-3, 4), (-3, 4), (0.3, 3.0)], 0.011, glow("spark", (1.0, 0.45, 0.10), 26), 4)
    cam = camera(50, 0.19)

    def update(t, p):
        for g in G.values():
            g["o"].rotation_euler[2] = g["ph"] + g["w"] * t
        sp(t, (0.12, 0.10, 0.22), 0.10)
        q = ease(p)
        aim(cam, mix((-1.9, -3.3, 2.1), (1.5, -2.9, 4.9), q), mix((-0.10, 0.10, 0.10), (0.35, 0.55, 0.0), q),
            mix((0.0, -0.35, 0.22), (0.3, 0.3, 0.1), q), mix(-0.10, 0.05, q))
    return update


# ---------- 2. the sponge diver ----------
def amphora(mat, parent=None):
    r = empty("amphora", parent=parent)
    prof = [(0.0, 0.0), (0.055, 0.03), (0.075, 0.12), (0.17, 0.32), (0.245, 0.62), (0.262, 0.86), (0.235, 1.04), (0.150, 1.16),
            (0.092, 1.25), (0.082, 1.46), (0.112, 1.52), (0.112, 1.58), (0.070, 1.58), (0.060, 1.30), (0.0, 1.2)]
    lathe(prof, mat, 40, r)
    for s in (-1, 1):
        tube([(s * 0.085, 0, 1.45), (s * 0.19, 0, 1.47), (s * 0.245, 0, 1.38), (s * 0.245, 0, 1.18), (s * 0.215, 0, 1.06)], 0.026, mat, r)
    return r


def diver():
    root = empty("diver")
    suit = simple("canvas", (0.46, 0.27, 0.12), 0.85, 0, 0.5, 9, 0.3)
    copper = bronze("copper", (0.86, 0.42, 0.20), 0.26, 0.22)
    brass = bronze("brass", (0.90, 0.62, 0.26), 0.25)
    lead = simple("lead", (0.10, 0.10, 0.10), 0.6, 0.6, 0.3)
    # body from a skinned skeleton: feet at z=0, about 1.9 tall
    P = {"hip": (0, 0, 0.98), "waist": (0, 0, 1.15), "chest": (0, 0, 1.40), "neck": (0, 0, 1.56),
         "ls": (0.21, 0, 1.47), "le": (0.40, -0.10, 1.24), "lw": (0.47, -0.36, 1.17), "lh": (0.48, -0.46, 1.16),
         "rs": (-0.21, 0, 1.47), "re": (-0.43, -0.02, 1.28), "rw": (-0.60, -0.20, 1.36), "rh": (-0.66, -0.28, 1.40),
         "lu": (0.12, 0, 0.92), "lk": (0.17, -0.14, 0.54), "lf": (0.16, 0.05, 0.14),
         "ru": (-0.12, 0, 0.92), "rk": (-0.17, -0.05, 0.52), "rf": (-0.19, 0.10, 0.13)}
    R = {"hip": 0.19, "waist": 0.185, "chest": 0.205, "neck": 0.15, "ls": 0.115, "le": 0.092, "lw": 0.070, "lh": 0.055, "rs": 0.115,
         "re": 0.092, "rw": 0.070, "rh": 0.055, "lu": 0.135, "lk": 0.112, "lf": 0.09, "ru": 0.135, "rk": 0.112, "rf": 0.09}
    E_ = [("hip", "waist"), ("waist", "chest"), ("chest", "neck"), ("chest", "ls"), ("ls", "le"), ("le", "lw"), ("lw", "lh"),
          ("chest", "rs"), ("rs", "re"), ("re", "rw"), ("rw", "rh"), ("hip", "lu"), ("lu", "lk"), ("lk", "lf"), ("hip", "ru"), ("ru", "rk"), ("rk", "rf")]
    keys = list(P)
    me = bpy.data.meshes.new("body")
    me.from_pydata([P[k] for k in keys], [(keys.index(a), keys.index(b)) for a, b in E_], [])
    body = link(bpy.data.objects.new("body", me), parent=root)
    sk = body.modifiers.new("skin", "SKIN")
    sk.use_smooth_shade = True
    for i, k in enumerate(keys):
        me.skin_vertices[0].data[i].radius = (R[k], R[k])
    me.skin_vertices[0].data[0].use_root = True
    sub = body.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 3
    tex = bpy.data.textures.new("folds", "CLOUDS")
    tex.noise_scale = 0.13
    dp = body.modifiers.new("folds", "DISPLACE")
    dp.texture, dp.strength, dp.mid_level = tex, 0.045, 0.5
    me.materials.append(suit)
    for k in ("lh", "rh"):
        ball(0.062, P[k], simple("skin" + k, (0.36, 0.20, 0.13), 0.6), 24, (0.85, 1.1, 0.75), root)
    for k in ("lw", "rw"):
        torus(0.062, 0.016, P[k], lead, (1.2, 0.3, 0), 32, 10, root)
    for k in ("lf", "rf"):
        x, y, z = P[k]
        box((0.15, 0.36, 0.07), (x, y - 0.07, 0.045), lead, 0.02, root)
        ball(0.085, (x, y - 0.06, 0.12), simple("boot" + k, (0.13, 0.07, 0.04), 0.6), 24, (0.95, 1.7, 0.8), root)
    # breastplate, helmet, windows
    ball(0.275, (0, -0.005, 1.49), copper, 40, (1.05, 0.86, 0.42), root)
    torus(0.150, 0.022, (0, 0, 1.605), brass, parent=root)
    for a in range(12):
        an = TAU * a / 12
        ball(0.016, (0.262 * math.cos(an), 0.214 * math.sin(an) - 0.005, 1.525), brass, 12, parent=root)
    helm = empty("helmet", (0, 0, 1.78), root)
    ball(0.190, (0, 0, 0), copper, 56, (1, 1, 1.04), helm)
    glass, gn = new_mat("glass")
    finish(glass, gn, gn("ShaderNodeBsdfPrincipled", {"Base Color": (0.015, 0.03, 0.035, 1), "Roughness": 0.06, "Metallic": 0.3}).outputs[0])
    for az, el, rad in ((-90, 0, 0.075), (-18, 2, 0.060), (-162, 2, 0.060), (-90, 52, 0.045)):
        h = empty("w", (0, 0, 0), helm)
        h.rotation_euler = (0, math.radians(90 - el), math.radians(az))
        cyl(rad, 0.03, (0, 0, 0.183), glass, 40, parent=h)
        torus(rad + 0.004, 0.013, (0, 0, 0.196), brass, seg=48, sides=12, parent=h)
        if rad > 0.05:
            for q in (-0.5, 0, 0.5):
                cyl(0.004, rad * 1.8, (q * rad, 0, 0.212), brass, 8, rot=(math.pi / 2, 0, 0), parent=h)
    cyl(0.026, 0.08, (0.10, 0.17, 0.07), brass, 20, rot=(math.pi / 2.4, 0, 0), parent=helm)
    box((0.17, 0.05, 0.13), (0, -0.215, 1.30), lead, 0.02, root)
    # lifeline and air hose up to the boat
    hose = simple("hose", (0.09, 0.05, 0.035), 0.55)
    tube([(0.10, 0.25, 1.86), (0.13, 0.42, 1.98), (0.12, 0.50, 2.4), (0.05, 0.55, 3.6), (0.10, 0.65, 6), (0.3, 0.9, 12)], 0.020, hose, root)
    tube([(-0.05, 0.10, 1.55), (-0.10, 0.26, 1.9), (-0.10, 0.34, 2.6), (-0.16, 0.45, 5), (-0.2, 0.8, 12)], 0.011, simple("rope", (0.40, 0.32, 0.2), 0.9), root)
    return root


def shafts(count, seed, colour=(0.45, 0.85, 0.85), strength=0.10, spread=7, y=(1, 8), top=10):
    """Soft light beams from the surface."""
    m, n = new_mat("shaft")
    g = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Generated"]})
    x = n.math("SUBTRACT", 1.0, n.math("ABSOLUTE", n.math("SUBTRACT", n.math("MULTIPLY", g.outputs["X"], 2.0), 1.0)))
    a = n.math("MULTIPLY", n.math("POWER", x, 1.6), n.math("POWER", g.outputs["Z"], 1.3))
    a = n.math("MULTIPLY", a, n("ShaderNodeObjectInfo").outputs["Alpha"])
    e = n("ShaderNodeEmission", {"Color": (*colour, 1), "Strength": n.math("MULTIPLY", a, strength)}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeAddShader", {0: e, 1: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
    rnd, out = random.Random(seed), []
    for _ in range(count):
        w0, w1 = rnd.uniform(0.1, 0.35), rnd.uniform(0.5, 1.3)
        o = mesh("shaft", [(-w1, 0, 0), (w1, 0, 0), (w0, 0, top), (-w0, 0, top)], [(0, 1, 2, 3)], m)
        o.location = (rnd.uniform(-spread, spread) * 0.5, rnd.uniform(*y), -0.5)
        o.rotation_euler = (0, rnd.uniform(0.10, 0.34), 0)
        for a_ in ("visible_shadow", "visible_diffuse", "visible_glossy"):
            setattr(o, a_, False)
        out.append((o, rnd.uniform(0, 9), rnd.uniform(0.4, 1.0)))

    def move(t):
        for o, ph, s in out:
            o.color = (1, 1, 1, s * (0.65 + 0.35 * math.sin(t * 1.1 + ph)))
    return move


def caustic_sand():
    m, n = new_mat("sand")
    g = n("ShaderNodeNewGeometry").outputs["Position"]
    f = n.noise(1.4, 4, 0.65, g).outputs["Fac"]
    base = n.ramp(f, [(0.3, (0.13, 0.115, 0.075)), (0.7, (0.31, 0.27, 0.17))])
    v = n("ShaderNodeTexNoise", {"Vector": g, "Scale": 1.25, "Detail": 1.0, "Distortion": 0.6}, noise_dimensions="4D")
    ridge = n.math("SUBTRACT", 1.0, n.math("ABSOLUTE", n.math("SUBTRACT", n.math("MULTIPLY", v.outputs["Fac"], 2.0), 1.0)))
    c = n.math("ADD", 0.45, n.math("MULTIPLY", n.math("POWER", ridge, 14.0), 1.5))
    col = n("ShaderNodeVectorMath", {0: base, "Scale": c}, operation="SCALE").outputs[0]
    bump = n("ShaderNodeBump", {"Strength": 0.6, "Distance": 0.06, "Height": n.noise(9, 3, 0.6, g).outputs["Fac"]}).outputs[0]
    finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.95, "Normal": bump}).outputs[0])
    return m, v


def bubbles(count, src, seed, rise=0.75, life=5.0, size=0.028):
    m, n = new_mat("bubble")
    f = n("ShaderNodeLayerWeight", {"Blend": 0.35}).outputs["Facing"]
    s = n("ShaderNodeMixShader", {0: n.math("POWER", f, 1.5), 1: n("ShaderNodeBsdfTransparent").outputs[0],
                                  2: n("ShaderNodeEmission", {"Color": (0.65, 0.95, 0.95, 1), "Strength": 0.75}).outputs[0]}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": s})
    rnd, items = random.Random(seed), []
    for i in range(count):
        o = ball(size * rnd.uniform(0.25, 1.25), (0, 0, 0), m, 14)
        o.visible_shadow = False
        items.append((o, rnd.uniform(0, life), rnd.uniform(0, TAU), rnd.uniform(0.75, 1.25), i // 9))

    def move(t):
        for o, off, ph, sp, burst in items:
            age = (t + off) % life
            born = t - age
            x, y, z = src(born)
            sprd = 0.05 + 0.13 * age
            o.location = (x + sprd * math.sin(ph + age * 2.6), y + sprd * math.cos(ph * 1.7 + age * 2.1), z + rise * sp * age)
            k = min(1, age * 5) * (1 + 0.12 * age)
            o.scale = (k, k, k * (0.8 + 0.15 * math.sin(age * 9 + ph)))
    return move


SEA = [(0.0, (0.004, 0.022, 0.028)), (0.45, (0.010, 0.070, 0.085)), (0.80, (0.035, 0.200, 0.220)), (1.0, (0.120, 0.430, 0.430))]


def seabed(seed=5):
    n_ = 150
    vs, fs = [], []
    for j in range(n_ + 1):
        for i in range(n_ + 1):
            x, y = (i / n_ - 0.5) * 26, (j / n_) * 26 - 7
            p = Vector((x * 0.33, y * 0.33, seed))
            z = 0.42 * noise.fractal(p, 1.0, 2.0, 5) + 0.02 * math.sin(y * 7 + 2 * math.sin(x))
            vs.append((x, y, z * min(1, 0.35 + (abs(x) + abs(y)) * 0.12) - 0.05))
            if i < n_ and j < n_:
                a = j * (n_ + 1) + i
                fs.append((a, a + 1, a + n_ + 2, a + n_ + 1))
    mat, v = caustic_sand()
    return mesh("seabed", vs, fs, mat, True), v


def s2(D):
    FOG.update(k=0.105, stops=SEA)
    reset_scene(exposure=0.25)
    world(light=(0.05, 0.22, 0.24), strength=0.9)
    _, caustic = seabed()
    clay = [simple(f"clay{i}", c, 0.85, 0, 0.7, 7, 0.45) for i, c in enumerate([(0.36, 0.19, 0.11), (0.28, 0.20, 0.13), (0.24, 0.23, 0.16)])]
    rnd = random.Random(11)
    spots = [(-1.05, 0.5, 1.45, 0.4), (-0.45, 1.05, 1.52, 1.9), (0.95, 0.7, 1.40, -0.7), (1.35, 1.5, 1.60, 0.3), (-1.7, 1.6, 1.5, 2.6),
             (0.35, 1.9, 1.38, -2.4), (-0.75, 2.4, 0.35, 0.5), (0.85, 2.7, 1.5, 1.2), (-2.2, 2.9, 1.45, 0.2), (1.95, 2.8, 0.5, 2.0),
             (0.15, 3.4, 1.5, 0.9), (-1.2, 3.7, 1.4, -1.0), (0.55, -0.35, 1.5, 2.2), (-1.35, -0.4, 1.55, -0.4)]
    for i, (x, y, tilt, yaw) in enumerate(spots):
        a = amphora(clay[i % 3])
        s = rnd.uniform(0.72, 0.95)
        a.scale = (s, s, s)
        a.location = (x, y, 0.12 if tilt > 1 else -0.15)
        a.rotation_euler = (tilt, 0, yaw)
    old = wood("rotten", (0.030, 0.028, 0.020), (0.11, 0.10, 0.065), 2, 0.9)
    for i in range(9):          # ribs of the hull, half buried
        y = 1.2 + i * 0.62
        for s in (-1, 1):
            pts = [(s * (0.5 + 1.75 * math.sin(k / 9 * 1.45)), y + 0.05 * math.sin(i * 3 + k), -0.55 + 2.0 * (1 - math.cos(k / 9 * 1.5)) * (0.75 + 0.25 * math.sin(i * 2.1))) for k in range(10)]
            tube(pts, 0.095, old, res=2, taper=[1.0 - 0.05 * k for k in range(10)])
    d = diver()
    d.rotation_euler = (0, 0, 0.42)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy, sun.color, sun.angle = 4.6, (0.55, 0.95, 0.90), 0.12
    so = link(bpy.data.objects.new("sun", sun))
    so.rotation_euler = (0.35, 0.30, 0)
    area((-2.6, -3.2, 3.0), (0, -0.5, 1.6), 1.2, 230, (1.0, 0.80, 0.58))
    area((2.6, 1.8, 2.8), (0, 0, 1.5), 1.2, 110, (0.35, 0.9, 1.0))
    beams = shafts(11, 8)
    motes = specks(90, [(-2.4, 2.4), (-3.2, 3.5), (0, 4.5)], 0.009, glow("mote", (0.45, 0.85, 0.8), 0.7), 9)
    fish_m = simple("fish", (0.32, 0.42, 0.42), 0.35, 0.4)
    fish = []
    for i in range(16):
        f = empty("fish")
        ball(0.06, (0, 0, 0), fish_m, 16, (0.28, 1.5, 0.55), f)
        mesh("tail", [(0, 0.08, 0), (0, 0.17, 0.05), (0, 0.17, -0.05)], [(0, 1, 2)], fish_m, parent=f)
        fish.append((f, rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5), rnd.uniform(-0.35, 0.35), rnd.uniform(0, 6)))
    path = lambda t: mix(2.35, 0.10, ease(t / D, -0.25, 0.92))
    at = lambda t: (0.16 + 0.05 * math.sin(t * 0.9), -0.45, path(t) + 1.86)
    bub = bubbles(80, at, 3)
    cam = camera(38)

    def update(t, p):
        z = path(t)
        d.location = (0.0 + 0.05 * math.sin(t * 0.9), -0.55, z)
        d.rotation_euler = (0.10 * math.sin(t * 1.1) - 0.05, 0.05 * math.sin(t * 0.8 + 1), 0.42 - 0.25 * p)
        beams(t); motes(t, (0.05, 0.0, 0.05), 0.08); bub(t)
        caustic.inputs["W"].default_value = t * 0.55
        for f, a, b, c, ph in fish:
            f.location = (-2.4 + 0.62 * t + a, 2.6 + b, 2.5 + c + 0.08 * math.sin(t * 2 + ph))
            f.rotation_euler = (0, 0, math.pi / 2 + 0.25 * math.sin(t * 9 + ph))
        q = ease(p)
        aim(cam, mix((-0.95, -5.0, 2.35), (0.75, -4.3, 1.35), q), (0.02, 0.2, mix(2.55, 1.02, q)))
    return update


# ---------- 3. the lump on the museum table ----------
def s3(D):
    reset_scene(exposure=0.35)
    world((0.018, 0.014, 0.012), (0.010, 0.007, 0.005), (0.10, 0.085, 0.07), 0.5)
    c = corroded()
    root = empty("fragment", (0, 0, 0.30))
    lump(c, root)
    g, r = gear(56, 0.0245, 0.09, 4, c, root, rim=0.52)
    g.location, g.rotation_euler = (-0.05, 0.02, 0.232), (0.035, -0.05, 0.3)
    tex = bpy.data.textures.new("erode", "CLOUDS")
    tex.noise_scale = 0.09
    for o in (g,):
        sb = o.modifiers.new("s", "SUBSURF")
        sb.subdivision_type, sb.levels, sb.render_levels = "SIMPLE", 2, 2
        dm = o.modifiers.new("d", "DISPLACE")
        dm.texture, dm.strength, dm.mid_level = tex, 0.05, 0.62
    root.rotation_euler = (0.05, -0.03, -0.25)
    for i, (x, y, s) in enumerate(((1.45, 0.55, 0.26), (-1.40, -0.62, 0.20), (1.25, -0.75, 0.15), (-1.25, 0.95, 0.24))):
        f = lump(c, None, 9 + i * 4, (1, 0.8, 0.5), 5)
        f.scale, f.location, f.rotation_euler = (s, s, s), (x, y, s * 0.42), (0.1, 0, i * 1.3)
    box((9, 7, 0.2), (0, 0, -0.10), wood("table", (0.055, 0.022, 0.010), (0.16, 0.070, 0.030), 0, 0.35), 0.02)
    paper = simple("paper", (0.62, 0.54, 0.40), 0.9, 0, 0.15, 5, 0.08)
    box((1.9, 1.35, 0.006), (0.35, 0.12, 0.004), paper, rot=(0, 0, 0.12))
    box((1.2, 1.7, 0.006), (-1.35, 0.35, 0.010), paper, rot=(0, 0, -0.22))
    brass = bronze("brass", (0.90, 0.62, 0.26), 0.2)
    mag = empty("mag", (0.98, -1.30, 0.06))
    mag.rotation_euler = (0, 0, -0.9)
    torus(0.34, 0.035, (0, 0, 0), brass, parent=mag)
    cyl(0.045, 0.75, (0.74, 0, 0), wood("handle", axis=2), rot=(0, math.pi / 2, 0), parent=mag, bevel=0.01)
    # shelves far behind, only as soft shapes
    for i in range(3):
        box((8, 0.3, 0.08), (0, 5.2, 0.6 + i * 1.3), wood("shelf", axis=0))
        for j in range(9):
            o = amphora(simple("pot", (0.30, 0.17, 0.10), 0.8))
            o.location, o.scale = (-3.6 + j * 0.9 + 0.2 * math.sin(i * 5 + j * 7), 5.2, 0.64 + i * 1.3), (0.5, 0.5, 0.5)
    key = area((-3, -0.6, 0.9), (0, 0, 0.3), 0.35, 150, (1.0, 0.80, 0.55), 0.35)
    fill = area((1.5, -3.0, 3.6), (0, 0, 0), 2.5, 34, (0.60, 0.75, 1.0))
    area((0, 4.0, 3.5), (0, 5.2, 1.5), 2.5, 60, WARM)
    dust = specks(60, [(-1.6, 1.6), (-2.4, 2.2), (0.35, 2.6)], 0.0055, glow("dust", (1.0, 0.8, 0.55), 1.6), 6)
    cam = camera(50, 0.22)

    def update(t, p):
        q = ease(p, 0.22, 0.86)                                          # the lamp swings low and wakes the gear up
        pos = mix((-1.9, -2.3, 1.7), (-1.55, 0.95, 0.95), q)
        key.data.energy = mix(75, 135, q)
        key.location = pos
        key.rotation_euler = (Vector((0, 0, 0.35)) - pos).to_track_quat("-Z", "Y").to_euler()
        dust(t, (0.03, 0.02, 0.03), 0.05)
        c = ease(p, 0.05, 0.95)
        aim(cam, mix((-1.3, -4.3, 0.78), (0.10, -2.05, 3.35), c), mix((0, 0, 0.42), (-0.02, 0.02, 0.36), c), mix((0, -0.75, 0.35), (0, -0.1, 0.48), c), mix(0.03, 0.0, c))
    return update


# ---------- 4. X-ray ----------
def s4(D):
    reset_scene(exposure=0.0, look="AgX - High Contrast")
    world((0.004, 0.012, 0.030), (0.001, 0.003, 0.010), (0, 0, 0), 0)
    root = empty("x")
    skin = lump(xray("shell", (0.10, 0.42, 1.0), 0.75, 2.4, 0.012), root, 3, (1.25, 1.45, 0.40))
    m, n = new_mat("xgear")
    f = n("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    info = n("ShaderNodeObjectInfo")
    st = n.math("MULTIPLY", n.math("ADD", 0.045, n.math("POWER", f, 1.3)), n.math("MULTIPLY", info.outputs["Alpha"], 1.5))
    e = n("ShaderNodeEmission", {"Color": info.outputs["Color"], "Strength": st}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeAddShader", {0: e, 1: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
    rnd, gears = random.Random(21), []
    teeth = [223, 64, 38, 48, 24, 127, 32, 96, 50, 50, 50, 50, 27, 53, 223, 53, 15, 60, 15, 60, 54, 53, 30, 54, 20, 60, 15, 60, 48, 63]
    for i, k in enumerate(teeth):                         # 30 wheels, drawn from the published tooth counts
        g, r = gear(min(k, 110), 0.0128 if k < 111 else 0.0122, 0.05, 4, m, root, solid=False)
        if i == 0:
            loc = (0, 0.10, 0.0)
        else:
            a, d = i * 2.399, 0.16 + 0.150 * math.sqrt(i)
            loc = (d * math.cos(a) * 0.86, d * math.sin(a) * 1.12, -0.24 + 0.48 * ((i * 7) % 30) / 29)
        g.location = loc
        gears.append((g, i, rnd.uniform(0.25, 0.7) * (-1 if i % 2 else 1), rnd.uniform(0, 6)))
    pm, pn = new_mat("plane")
    gc = pn("ShaderNodeSeparateXYZ", {0: pn("ShaderNodeTexCoord").outputs["Generated"]})
    edge = pn.math("SUBTRACT", 1.0, pn.math("ABSOLUTE", pn.math("SUBTRACT", pn.math("MULTIPLY", gc.outputs["X"], 2.0), 1.0)))
    pe = pn("ShaderNodeEmission", {"Color": (0.25, 0.75, 1, 1), "Strength": pn.math("MULTIPLY", edge, 0.16)}).outputs[0]
    pn("ShaderNodeOutputMaterial", {"Surface": pn("ShaderNodeAddShader", {0: pe, 1: pn("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
    scan = mesh("scan", [(-2, -1, 0), (2, -1, 0), (2, 1, 0), (-2, 1, 0)], [(0, 1, 2, 3)], pm)
    line = box((3.4, 0.012, 0.012), (0, 0, 0), glow("line", (0.45, 0.88, 1.0), 9))
    dust = specks(70, [(-1.8, 1.8), (-1.5, 1.5), (-2.6, 2.6)], 0.006, glow("d", (0.2, 0.55, 1.0), 2.0), 2)
    cam = camera(50)

    def update(t, p):
        root.rotation_euler = (math.pi / 2, 0, mix(-0.62, 0.50, p))
        front = mix(1.75, -1.75, ease(p, 0.02, 0.72))
        scan.location = line.location = (0, 0, front)
        scan.scale = (1, 1, 1)
        scan.rotation_euler = (0, 0, 0)
        hide = 1 if p < 0.74 else 0
        scan.hide_render = line.hide_render = not hide
        for g, i, w, ph in gears:
            on = ease((g.location.y - front) * 3.0 + 0.2)
            hot = max(0.0, 1 - abs(g.location.y - front) * 2.6) if hide else 0.0
            g.color = (1.0, mix(0.34, 0.78, hot), mix(0.05, 0.45, hot), on * (0.62 + 1.3 * hot + 0.25 * ease(p, 0.7, 0.95)))
            g.rotation_euler = (0, 0, ph + w * t * ease(p, 0.35, 0.9))
        dust(t, (0.02, 0, 0.06), 0.05)
        aim(cam, mix((0, -6.9, 0.35), (0, -5.7, 0.0), ease(p)), (0, 0, 0.0))
    return update


# ---------- 5 and 9. the working machine ----------
def studio(power=1.0):
    area((-3.2, -4.2, 3.4), (0, 0, 0), 1.3, 330 * power, WARM, 4.2)
    area((3.8, -3.0, 0.8), (0, 0, 0), 0.7, 170 * power, (1.0, 0.55, 0.25), 4.5)
    area((1.5, 3.6, 3.0), (0, 0, 0.4), 3.0, 260 * power, COOL, 1.0)
    area((0, -5.5, -2.8), (0, 0, 0), 3.0, 60 * power, (1.0, 0.7, 0.45), 1.0)


def stars(count=420, seed=2, dist=30):
    rnd, vs, fs = random.Random(seed), [], []
    for _ in range(count):
        x, z, s = rnd.uniform(-17, 17), rnd.uniform(-22, 24), 0.018 * rnd.choice((1, 1, 1, 1.6, 2.4))
        b = len(vs)
        vs += [(x - s, dist, z), (x, dist, z - s), (x + s, dist, z), (x, dist, z + s)]
        fs.append((b, b + 1, b + 2, b + 3))
    return mesh("stars", vs, fs, glow("star", (0.85, 0.90, 1.0), 2.6))


def s5(D):
    reset_scene(exposure=0.2)
    world((0.010, 0.016, 0.040), (0.004, 0.004, 0.008), (0.10, 0.10, 0.13), 0.9)
    root, pose = machine()
    stand(root)
    stars()
    studio()
    sp = specks(34, [(-1.8, 1.8), (-2.6, 0.2), (-2.2, 2.4)], 0.008, glow("spark", (1.0, 0.55, 0.18), 12), 5)
    cam = camera(50, 0.16)

    def update(t, p):
        w = t + 0.4 * math.sin(t * 0.0)
        pose(20 + 13.0 * w, 300 + 13.0 * 13.37 * w, turn=2.7 * w)     # the Moon laps the Sun, 13.4 turns to one
        sp(t, (0.04, 0, 0.12), 0.05)
        q = ease(p)
        aim(cam, mix((2.9, -4.7, 0.9), (0.45, -4.0, 0.35), q), mix((0.18, 0, 0.0), (0.04, 0, -0.05), q), mix((0.3, -0.45, 0), (0, -0.45, 0), q))
    return update


def s9(D):
    reset_scene(exposure=0.2)
    world((0.012, 0.016, 0.040), (0.004, 0.004, 0.008), (0.10, 0.10, 0.14), 0.9)
    root, pose = machine()
    stand(root)
    stars(seed=7)
    studio(0.9)
    sweep = area((-2, -3, 0), (0, 0, 0), 0.25, 60, (1.0, 0.9, 0.7), 2.5)
    sp = specks(30, [(-1.4, 1.4), (-2.6, -0.5), (-1.6, 1.8)], 0.006, glow("spark", (1.0, 0.55, 0.18), 12), 8)
    cam = camera(62, 0.12)
    target = 270.0                                       # start of Capricorn: the winter solstice

    def update(t, p):
        q = ease(p, 0.0, 0.66)
        pose(target + 64 * (1 - q), target + 2 + 64 * 9.0 * (1 - q), turn=-9.0 * (1 - q))    # wound back to a new Moon
        a = mix(-0.9, 0.9, p)
        sweep.location = (3.0 * math.sin(a), -3.0, 0.8)
        sweep.rotation_euler = (Vector((0, 0, 0)) - sweep.location).to_track_quat("-Z", "Y").to_euler()
        sp(t, (0.03, 0, 0.09), 0.04)
        c = ease(p)
        aim(cam, mix((-1.5, -4.6, 0.7), (-0.32, -2.55, 0.10), c), mix((0, 0, 0.0), (-0.20, 0, 0.04), c), mix((0, -0.45, 0), (-0.35, -0.47, 0), c))
    return update


# ---------- 6. two gears that drive the Moon ----------
def moon_ball(r, loc, parent=None):
    m, n = new_mat("moon")
    obj = n("ShaderNodeTexCoord").outputs["Object"]
    a = n.noise(1.7 / r, 6, 0.6, obj).outputs["Fac"]
    v = n("ShaderNodeTexVoronoi", {"Vector": obj, "Scale": 3.6 / r}).outputs["Distance"]
    col = n.ramp(a, [(0.36, (0.13, 0.13, 0.135)), (0.60, (0.50, 0.49, 0.47))])
    h = n.math("ADD", n.math("MULTIPLY", a, 0.5), n.math("MINIMUM", n.math("MULTIPLY", v, 1.6), 0.5))
    b = n("ShaderNodeBump", {"Strength": 0.55, "Distance": r * 0.10, "Height": h}).outputs[0]
    finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": 0.95, "Normal": b}).outputs[0])
    return ball(r, loc, m, 72, parent=parent)


def s6(D):
    reset_scene(exposure=0.2)
    world((0.008, 0.014, 0.038), (0.005, 0.004, 0.006), (0.11, 0.11, 0.15), 0.9)
    rig = empty("rig", (0, 0, -0.78))
    rig.rotation_euler = (math.radians(58), 0, 0)
    off, R = 0.17, 0.66
    lower, r = gear(50, 0.046, 0.10, 4, bronze("k1", (0.68, 0.36, 0.14), 0.28), rig, solid=True)
    lower.location = (0, 0, 0)
    pin = cyl(0.050, 0.44, (R, 0, 0.21), glow("pin", (1.0, 0.42, 0.08), 7.0), 32, parent=lower, bevel=0.01)
    top = bronze("k2", (0.92, 0.58, 0.24), 0.20)
    upper, r2 = gear(50, 0.046, 0.08, 3, top, rig, rim=0.96)
    upper.location = (off, 0, 0.24)
    slot = empty("slot", (0, 0, 0), upper)
    for s in (-1, 1):
        box((0.56, 0.055, 0.10), (R, s * 0.082, 0), top, 0.012, slot)
        box((0.10, 0.22, 0.10), (R + s * 0.30, 0, 0), top, 0.012, slot)
    box((0.30, 0.10, 0.08), (0.22, 0, 0), top, 0.01, slot)
    cyl(0.055, 0.9, (0, 0, 0.0), top, 32, parent=rig)
    cyl(0.055, 0.5, (off, 0, 0.30), top, 32, parent=rig, bevel=0.01)
    driver, rd = gear(32, 0.046, 0.10, 4, bronze("k0", (0.80, 0.46, 0.18), 0.25), rig)
    driver.location = (-(r + rd) * math.cos(0.5), (r + rd) * math.sin(0.5), 0)
    # the Moon on its path: beads mark equal steps of time
    sky = empty("sky", (0, 0.9, 1.16))
    sky.rotation_euler = (math.radians(66), 0, 0)
    torus(1.02, 0.006, (0, 0, 0), glow("path", (0.40, 0.55, 0.95), 0.9), seg=160, sides=8, parent=sky)
    ball(0.17, (0, 0, 0), simple("earth", (0.05, 0.16, 0.36), 0.5, 0, 0.2, 9, 0.6), 48, parent=sky)
    orbit = empty("orbit", (0, 0, 0), sky)
    luna = moon_ball(0.20, (1.02, 0, 0), orbit)
    ang = lambda a: math.atan2(R * math.sin(a), R * math.cos(a) - off)
    speed, a0 = TAU / 4.3, 2.2
    beads = []
    for i in range(20):
        a = TAU * i / 20
        b = ang(a)
        o = ball(0.026, (1.02 * math.cos(b), 1.02 * math.sin(b), 0), glow("bead", (1.0, 0.62, 0.22), 3.2), 16, parent=sky)
        beads.append((o, a))
    stars(seed=4)
    area((-3.2, -3.6, 3.2), (0, 0, -0.6), 1.2, 330, WARM, 4)
    area((3.6, -2.4, 0.4), (0, 0, -0.6), 0.8, 170, (1.0, 0.55, 0.25), 4)
    area((-3.0, 0.2, 2.2), (0, 0.9, 1.2), 0.6, 230, (1.0, 0.95, 0.85))
    area((1.5, 3.4, 1.6), (0, 0, -0.6), 3, 200, COOL, 1)
    cam = camera(46)

    def update(t, p):
        a = a0 + speed * t
        lower.rotation_euler[2] = a
        driver.rotation_euler[2] = mesh_phase(a, 50, 32, math.pi - 0.5)
        b = ang(a)
        upper.rotation_euler[2] = b
        orbit.rotation_euler[2] = b
        luna.rotation_euler[2] = -0.4 * b
        for o, q in beads:
            seen = ((a - q) % TAU) / TAU
            k = 1.25 - 0.75 * seen if a - a0 > ((q - a0) % TAU) else 0.25
            o.scale = (k, k, k)
        c = ease(p)
        aim(cam, mix((-1.1, -6.3, 1.5), (1.0, -5.7, 1.25), c), (0, 0, mix(0.12, 0.10, c)))
    return update


# ---------- 7. the eclipse spiral ----------
def s7(D):
    reset_scene(exposure=0.15)
    world((0.006, 0.010, 0.030), (0.004, 0.003, 0.004), (0.09, 0.09, 0.13), 0.9)
    base = empty("back", (0, 0, -0.62))
    base.rotation_euler = (math.radians(62), 0, 0)
    plate = bronze("plate", (0.60, 0.32, 0.13), 0.30, 0, 0.18)
    light = bronze("light", (0.92, 0.60, 0.27), 0.20)
    ink = simple("ink", (0.03, 0.016, 0.010), 0.7)
    box((2.9, 2.9, 0.06), (0, 0, -0.03), plate, 0.02, base)
    turns, cells, r_in, r_out = 4, 223, 0.52, 1.28
    band = (r_out - r_in) / turns
    rad = lambda c: r_in + band * (c / cells * turns)
    ang = lambda c: math.pi / 2 - TAU * turns * c / cells
    raised = 0.012
    pts = [(rad(c) * math.cos(ang(c)), rad(c) * math.sin(ang(c)), raised) for c in [i / 4 for i in range(cells * 4 + 1)]]
    tube(pts, 0.012, light, base, res=2)
    tail = [(rad(c) * math.cos(ang(c)), rad(c) * math.sin(ang(c)), raised) for c in [cells + i / 4 for i in range(224)]]
    tube(tail, 0.012, light, base, res=2)
    vs, fs = [], []
    for c in range(cells):
        a, r0 = ang(c), rad(c) + 0.012
        ca, sa, b = math.cos(a), math.sin(a), len(vs)
        vs += [(x * ca - y * sa, x * sa + y * ca, 0.004) for x, y in ((r0, -0.003), (r0 + band - 0.024, -0.003), (r0 + band - 0.024, 0.003), (r0, 0.003))]
        fs.append((b, b + 1, b + 2, b + 3))
    mesh("cells", vs, fs, ink, parent=base)
    # months six apart, now and then five: the rhythm of eclipse seasons
    marks, c = [], 2
    while c < cells:
        marks.append(c)
        c += 5 if len(marks) % 7 == 0 else 6
    gm, gn = new_mat("mark")
    info = gn("ShaderNodeObjectInfo")
    lit = gn("ShaderNodeEmission", {"Color": (1.0, 0.24, 0.02, 1), "Strength": gn.math("MULTIPLY", info.outputs["Alpha"], 1.9)}).outputs[0]
    gn("ShaderNodeOutputMaterial", {"Surface": gn("ShaderNodeAddShader", {0: lit, 1: gn("ShaderNodeBsdfDiffuse", {"Color": (0.05, 0.03, 0.02, 1)}).outputs[0]}).outputs[0]})
    glyphs = []
    for c in marks:
        q = []
        for k in range(5):
            a = ang(c + 0.12 + 0.76 * k / 4)
            q.append((a, rad(c + 0.12 + 0.76 * k / 4)))
        v = [((r + 0.024) * math.cos(a), (r + 0.024) * math.sin(a), 0.006) for a, r in q] + [((r + band - 0.024) * math.cos(a), (r + band - 0.024) * math.sin(a), 0.006) for a, r in q]
        o = mesh("glyph", v, [(i, i + 5, i + 6, i + 1) for i in range(4)], gm, parent=base)
        glyphs.append((o, c))
    arm = empty("arm", (0, 0, 0.055), base)
    box((1.34, 0.022, 0.016), (0.67, 0, 0), light, 0.004, arm)
    cyl(0.075, 0.07, (0, 0, 0), light, 48, parent=arm, bevel=0.012)
    rider = cyl(0.030, 0.085, (0, 0, -0.012), light, 24, parent=arm, bevel=0.006)
    # eclipse above
    sky = Vector((0, 7.5, 2.75))
    cm, cn = new_mat("corona")
    o = cn("ShaderNodeTexCoord").outputs["Object"]
    xyz = cn("ShaderNodeSeparateXYZ", {0: o})
    rr = cn("ShaderNodeVectorMath", {0: o}, operation="LENGTH").outputs["Value"]
    direction = cn("ShaderNodeVectorMath", {0: o}, operation="NORMALIZE").outputs[0]
    rays = cn.noise(2.6, 5, 0.62, direction).outputs["Fac"]
    fall = cn.math("POWER", cn.math("DIVIDE", 1.0, cn.math("MAXIMUM", rr, 0.2)), cn.math("ADD", 2.6, cn.math("MULTIPLY", rays, 3.6)))
    cut = cn.math("SUBTRACT", 1.0, cn("ShaderNodeMapRange", {"Value": rr, "From Min": 2.2, "From Max": 3.9}).outputs[0])
    ce = cn("ShaderNodeEmission", {"Color": (0.86, 0.90, 1.0, 1), "Strength": cn.math("MULTIPLY", cn.math("MULTIPLY", fall, cut), 1.25)})
    cn("ShaderNodeOutputMaterial", {"Surface": cn("ShaderNodeAddShader", {0: ce.outputs[0], 1: cn("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
    corona = mesh("corona", [(-4, 0, -4), (4, 0, -4), (4, 0, 4), (-4, 0, 4)], [(0, 1, 2, 3)], cm)
    corona.location = sky
    disc = cyl(0.985, 0.01, sky + Vector((0, -0.05, 0)), glow("sun", (1.0, 0.62, 0.22), 5), 96, rot=(math.pi / 2, 0, 0))
    moon = cyl(1.02, 0.01, sky + Vector((0, -0.12, 0)), glow("newmoon", (0.0015, 0.002, 0.005), 1), 96, rot=(math.pi / 2, 0, 0))
    stars(seed=9)
    area((-3, -3, 3.4), (0, 0, -0.6), 1.2, 330, WARM, 4)
    area((3.4, -2.6, 0.6), (0, 0, -0.6), 0.8, 160, (1.0, 0.5, 0.22), 4)
    back = area((0, 5.5, 3.0), (0, 0, -0.5), 2.2, 260, (0.75, 0.85, 1.0))
    cam = camera(40)

    def update(t, p):
        cur = mix(150, cells - 9, ease(p, -0.05, 0.86))
        a, r = ang(cur), rad(cur) + band / 2
        arm.rotation_euler = (0, 0, a)
        rider.location[0] = r
        for g, c in glyphs:
            passed = cur - c
            k = 0.05 + 0.95 * max(0.0, 1 - passed / 26) if passed > 0 else 0.0
            g.color = (1, 1, 1, k)
        cover = ease(p, 0.30, 0.80)
        moon.location[0] = sky.x + mix(-2.3, 0.0, cover)
        moon.location[2] = sky.z + mix(0.9, 0.0, cover)
        total = ease(p, 0.76, 0.84)
        corona.hide_render = total <= 0.01
        corona.scale = (mix(0.8, 1, total),) * 3
        disc.hide_render = total >= 0.999
        back.data.energy = mix(420, 200, cover)
        c = ease(p, 0.05, 0.95)
        aim(cam, mix((-0.5, -3.7, 1.9), (0.15, -6.2, 0.55), c), mix((0, 0, -0.55), (0, 0, 0.42), c))
    return update


# ---------- 8. lost at sea ----------
def s8(D):
    FOG.update(k=0.115, stops=[(0.0, (0.0015, 0.006, 0.011)), (0.5, (0.004, 0.026, 0.040)), (0.85, (0.018, 0.110, 0.135)), (1.0, (0.060, 0.270, 0.300))])
    reset_scene(exposure=0.4)
    world(light=(0.03, 0.13, 0.16), strength=0.9)
    root, pose = machine()
    beams = shafts(9, 5, (0.40, 0.80, 0.90), 0.11, 6, (1.5, 7), 9)
    key = area((-1.4, -1.8, 5.0), (0, 0, 0), 1.6, 420, (0.65, 0.98, 1.0))
    side = area((3.0, 1.5, 1.5), (0, 0, 0), 1.0, 90, (0.35, 0.85, 1.0), 3)
    low = area((-2.6, -3.6, -0.6), (0, 0, 0), 1.2, 60, (0.9, 0.75, 0.55))
    fall = lambda t: 1.75 - 3.3 * ease(t / D, -0.35, 1.25)
    bub = bubbles(120, lambda t: (0.1 * math.sin(t * 3), 0.0, fall(t) + 0.9), 6, 0.95, 4.0, 0.034)
    motes = specks(90, [(-2.2, 2.2), (-3.0, 3.0), (-3.4, 3.8)], 0.009, glow("mote", (0.35, 0.75, 0.8), 0.5), 12)
    pose(35, 160, 0.4)
    cam = camera(40)

    def update(t, p):
        root.location = (0.12 * math.sin(t * 0.7), 0, fall(t))
        root.rotation_euler = (math.pi / 2 - 0.35 + 0.42 * p, 0.32 * math.sin(t * 0.55 + 0.4), -0.55 + 0.95 * p)
        slow = 1 - math.exp(-1.1 * t)
        pose(35 + 14 * slow, 160 + 120 * slow, 0.4 + 1.2 * slow)       # the pointers run down and stop
        dim = mix(1.0, 0.22, ease(p, 0.40, 1.0))
        key.data.energy, side.data.energy, low.data.energy = 420 * dim, 90 * dim, 60 * dim
        beams(t); bub(t); motes(t, (0.03, 0, 0.32), 0.06)
        aim(cam, (mix(-0.5, 0.4, p), -7.4, mix(0.75, 0.25, p)), (0, 0, mix(0.60, -0.10, ease(p))))
    return update


# ---------- 10. the unknown maker ----------
def s10(D):
    reset_scene(exposure=0.3)
    world((0.010, 0.006, 0.004), (0.004, 0.002, 0.001), (0.05, 0.035, 0.03), 0.5)
    box((9, 6, 0.2), (0, 0.6, -0.10), wood("bench", (0.05, 0.020, 0.009), (0.19, 0.085, 0.036), 0, 0.5), 0.02)
    box((12, 0.2, 7), (0, 3.4, 2.5), simple("wall", (0.20, 0.13, 0.085), 0.95, 0, 0.8, 1.6, 0.35))
    root, pose = machine()
    root.scale = (0.62, 0.62, 0.62)
    stand(root, (0.52, 1.05, 1.06), -0.30)
    pose(270, 272, 0.8)
    M = [bronze("a", (0.86, 0.50, 0.18), 0.22), bronze("b", (0.74, 0.40, 0.15), 0.28), bronze("c", (0.95, 0.62, 0.26), 0.2)]
    for i, (k, x, y, z, tilt) in enumerate(((44, -0.62, -0.72, 0.035, 0.0), (24, 0.12, -1.02, 0.035, 0.0), (32, -0.20, -0.58, 0.085, 0.06),
                                            (18, 0.62, -0.72, 0.035, 0.0), (15, -0.98, -0.18, 0.035, 0.0), (27, 0.98, -0.28, 0.035, 0.0))):
        g, _ = gear(k, 0.024, 0.05, 4, M[i % 3])
        g.location, g.rotation_euler = (x, y, z), (tilt, 0, i)
    iron = simple("iron", (0.16, 0.14, 0.13), 0.42, 0.8)
    for x, y, a, ln in ((-0.15, -1.45, 0.5, 0.9), (0.75, -1.25, -0.6, 0.7)):            # files
        box((ln, 0.07, 0.02), (x, y, 0.012), iron, 0.004, rot=(0, 0, a))
        cyl(0.035, 0.3, (x - (ln / 2 + 0.13) * math.cos(a), y - (ln / 2 + 0.13) * math.sin(a), 0.036), wood("grip", axis=2), rot=(0, math.pi / 2, a))
    clay = simple("lamp", (0.34, 0.17, 0.09), 0.8, 0, 0.3)
    lamp = empty("lamp", (-0.80, 0.30, 0.0))
    lathe([(0.0, 0.0), (0.17, 0.0), (0.24, 0.07), (0.25, 0.13), (0.17, 0.19), (0.09, 0.195), (0.07, 0.17), (0.0, 0.17)], clay, 48, lamp)
    tube([(0.17, 0, 0.10), (0.28, 0, 0.11), (0.36, 0, 0.15)], 0.055, clay, lamp, taper=[1.4, 1.0, 0.8])
    torus(0.09, 0.02, (-0.29, 0, 0.12), clay, (math.pi / 2, 0, 0), 32, 10, lamp)
    fm, fn = new_mat("flame")
    z = fn("ShaderNodeSeparateXYZ", {0: fn("ShaderNodeTexCoord").outputs["Generated"]}).outputs["Z"]
    fn("ShaderNodeOutputMaterial", {"Surface": fn("ShaderNodeEmission", {"Color": fn.ramp(z, [(0.0, (0.25, 0.30, 1.0)), (0.18, (1.0, 0.55, 0.16)), (0.6, (1.0, 0.72, 0.28)), (1.0, (1.0, 0.35, 0.06))]), "Strength": 16.0}).outputs[0]})
    flame = lathe([(0.0, 0.0), (0.024, 0.02), (0.034, 0.055), (0.026, 0.11), (0.010, 0.17), (0.0, 0.20)], fm, 24, lamp)
    flame.location, flame.visible_shadow = (0.37, 0, 0.17), False
    fire = point((-0.43, 0.24, 0.40), 24, (1.0, 0.52, 0.20), 0.05)
    area((3.4, -2.4, 3.4), (0.3, 0, 0.5), 1.5, 90, (0.45, 0.60, 1.0))
    sp = specks(40, [(-1.8, 1.8), (-2.0, 2.0), (0.2, 3.0)], 0.006, glow("spark", (1.0, 0.5, 0.15), 10), 3)
    cam = camera(48, 0.22)

    def update(t, p):
        fl = 1 + 0.16 * math.sin(t * 11.3) + 0.10 * math.sin(t * 17.9 + 1) + 0.08 * math.sin(t * 29 + 2)
        fire.data.energy = 24 * fl
        fire.location = (-0.43 + 0.012 * math.sin(t * 9), 0.24, 0.40 + 0.015 * math.sin(t * 13))
        flame.scale = (1, 1, 0.92 + 0.16 * fl * math.sin(t * 7) * 0.4 + 0.1)
        flame.rotation_euler = (0, 0.10 * math.sin(t * 6.1), 0)
        sp(t, (0.05, 0, 0.10), 0.05)
        q = ease(p)
        aim(cam, mix((-0.35, -5.2, 2.3), (-0.45, -3.0, 1.35), q), mix((0.05, 0.3, 0.95), (-0.12, -0.2, 0.42), q), mix((0.4, 0.4, 1.0), (-0.45, -0.7, 0.05), q))
    return update


SCENES = {f.__name__: f for f in (s1, s2, s3, s4, s5, s6, s7, s8, s9, s10)}
OPT = {"samples": 32, "scale": 100}


def reset_scene(exposure=0.0, **k):
    return reset(OPT["samples"], OPT["scale"], exposure, **k)


def render(name, D, frames, out, fps=30, ext="PNG"):
    """Draw the given frame numbers of one scene into a folder."""
    import time
    FOG.clear()
    update = SCENES[name](D)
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
