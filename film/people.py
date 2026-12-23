"""Figures that can be posed frame by frame: built from smooth rings, no outside models."""
import numpy as np
from lib import *


def ik(a, b, l1, l2, pole):
    """Elbow or knee for a two-part limb from a to b, and the reachable end point."""
    a, b = Vector(a), Vector(b)
    d = b - a
    L = max(1e-4, min(d.length, (l1 + l2) * 0.9995))
    u = d.normalized()
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
    h = math.sqrt(max(0.0, l1 * l1 - x * x))
    p = Vector(pole) - u * Vector(pole).dot(u)
    p.normalize()
    return a + u * x + p * h, a + u * L


class Loft:
    """Tube through elliptical rings whose vertices can be moved every frame."""
    def __init__(self, rings, seg, mat, parent, arc=None, name="loft", caps=True):
        self.k, self.seg, self.arc = rings, seg, arc
        fs = []
        for i in range(rings - 1):
            for j in range(seg - (1 if arc else 0)):
                q = (j + 1) % seg
                fs.append((i * seg + j, i * seg + q, (i + 1) * seg + q, (i + 1) * seg + j))
        if not arc and caps:
            fs += [tuple(range(seg))[::-1], tuple((rings - 1) * seg + j for j in range(seg))]
        self.o = mesh(name, [(0, 0, i * 1e-3) for i in range(rings * seg)], fs, mat, True, parent)
        a = np.linspace(*arc, seg) if arc else np.arange(seg) * TAU / seg
        self.c, self.s, self.a = np.cos(a)[None, :, None], np.sin(a)[None, :, None], a

    def set(self, centres, us, vs, folds=None):
        """centres, us, vs: one row per ring; us and vs already hold the radii."""
        P = np.asarray(centres, float)[:, None, :]
        U, V = np.asarray(us, float)[:, None, :], np.asarray(vs, float)[:, None, :]
        f = 1.0
        if folds is not None:
            f = 1 + np.asarray(folds)[:, None, None] * (np.sin(self.a * 9) + 0.6 * np.sin(self.a * 5 + 1.3))[None, :, None]
        co = P + (U * self.c + V * self.s) * f
        me = self.o.data
        me.vertices.foreach_set("co", co.reshape(-1).astype(np.float32))
        me.update()


def frame_rings(points, radii, flat=1.0):
    """Ring axes along a path, without twist."""
    pts = [Vector(p) for p in points]
    us, vs = [], []
    ref = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if ref is None:
            ref = Vector((1, 0, 0)) if abs(d.x) < 0.8 else Vector((0, 1, 0))
        u = (ref - d * ref.dot(d)).normalized()
        ref = u
        v = d.cross(u)
        us.append(u * radii[i])
        vs.append(v * radii[i] * flat)
    return pts, us, vs


LOOKS = {
    #            tunic                 sleeves  legs     trim                  hem  long sleeves
    "smith":   ((0.060, 0.155, 0.205), None, None, (0.55, 0.36, 0.14), 0.92, False),
    "greek":   ((0.62, 0.55, 0.43), None, None, (0.40, 0.090, 0.050), 0.90, False),
    "greek2":  ((0.17, 0.225, 0.085), None, None, (0.70, 0.52, 0.25), 0.90, False),
    "greek3":  ((0.16, 0.24, 0.30), None, None, (0.62, 0.50, 0.30), 0.90, False),
    "persian": ((0.52, 0.10, 0.055), (0.62, 0.38, 0.09), (0.12, 0.17, 0.28), (0.75, 0.50, 0.14), 1.05, True),
    "persian2": ((0.60, 0.36, 0.08), (0.42, 0.09, 0.05), (0.33, 0.07, 0.05), (0.20, 0.10, 0.05), 1.05, True),
    "persian3": ((0.16, 0.20, 0.36), (0.55, 0.32, 0.09), (0.45, 0.28, 0.10), (0.75, 0.50, 0.14), 1.05, True),
    "amasis":  ((0.30, 0.045, 0.16), (0.72, 0.47, 0.12), (0.30, 0.06, 0.09), (0.95, 0.66, 0.20), 1.10, True),
    "tommy":   ((0.21, 0.185, 0.095), (0.21, 0.185, 0.095), (0.20, 0.175, 0.09), (0.12, 0.075, 0.035), 0.30, True),
}


class Man:
    """Faces local -Y, about 1.75 tall. pose() places pelvis, hands and feet; elbows and knees follow."""
    def __init__(self, look="greek", seed=0, cloak=None, beard=True, hat=None, skin=None):
        self.look, self.root = look, empty("man")
        r, rnd = self.root, random.Random(seed)
        tunic, sleeves, legs, trim, self.hem, self.longs = LOOKS[look]
        tone = skin or rnd.choice([(0.42, 0.235, 0.140), (0.36, 0.195, 0.115), (0.46, 0.27, 0.165)])
        sk = simple("skin", tone, 0.55, 0, 0.08, 14, 0.10)
        cl = simple("cloth", tunic, 0.92, 0, 0.35, 34, 0.16)
        slv = simple("sleeve", sleeves, 0.92, 0, 0.35, 34, 0.16) if sleeves else sk
        lg = simple("legs", legs, 0.92, 0, 0.35, 30, 0.22) if legs else sk
        tr = simple("trim", trim, 0.7, 0, 0.2, 20, 0.15)
        lea = simple("leather", (0.10, 0.052, 0.026), 0.6, 0, 0.3, 16)
        hair = simple("hair", rnd.choice([(0.020, 0.013, 0.010), (0.045, 0.026, 0.015), (0.10, 0.085, 0.075) if seed % 7 == 5 else (0.028, 0.018, 0.012)]), 0.75, 0, 1.0, 40, 0.5)
        self.tunic = Loft(9, 40, cl, r, name="tunic")
        self.belt = Loft(4, 32, tr if look != "smith" else lea, r, name="belt", caps=False)
        self.hemband = Loft(3, 40, tr, r, name="hem", caps=False)
        self.arms = [Loft(9, 12, slv, r, name="arm") for _ in (0, 1)]
        self.short = None if self.longs else [Loft(5, 14, cl, r, name="short") for _ in (0, 1)]
        self.legs = [Loft(8, 14, lg, r, name="leg") for _ in (0, 1)]
        self.neck = Loft(3, 14, sk, r, name="neck")
        self.hands, self.feet = [], []
        for s in (-1, 1):
            h = empty("hand", parent=r)
            ball(0.047, (0, 0, -0.03), sk, 16, (0.62, 1.0, 1.15), h)
            tube([(0, -0.028, -0.02), (0.0, -0.058, -0.045), (0, -0.060, -0.075)], 0.012, sk, h, res=2)
            for q in range(4):
                y = -0.030 + 0.020 * q
                tube([(0, y, -0.055), (0.004, y, -0.092), (0.016, y, -0.112)], 0.0105, sk, h, res=2)
            self.hands.append(h)
            f = empty("foot", parent=r)
            ball(0.055, (0, -0.055, -0.035), lea if self.longs else sk, 16, (0.78, 2.1, 0.72), f)
            box((0.088, 0.25, 0.016), (0, -0.055, -0.076), lea, 0.006, f)
            if not self.longs:
                for y in (-0.10, -0.045):
                    torus(0.043, 0.007, (0, y, -0.030), lea, (math.pi / 2, 0, 0), 20, 6, f)
            self.feet.append(f)
        # head: centre of the skull at the origin
        h = self.head = empty("head", parent=r)
        ball(0.100, (0, 0, 0.012), sk, 32, (0.80, 0.97, 1.08), h)
        ball(0.066, (0, -0.030, -0.066), sk, 24, (0.92, 0.95, 0.92), h)
        ball(0.017, (0, -0.108, -0.022), sk, 14, (0.85, 1.0, 1.0), h)
        tube([(0, -0.092, 0.020), (0, -0.112, -0.018)], 0.010, sk, h, res=3)
        for s in (-1, 1):
            ball(0.022, (s * 0.080, 0.008, -0.010), sk, 12, (0.4, 0.8, 1.2), h)
            ball(0.0135, (s * 0.032, -0.0865, 0.006), simple("eyewhite", (0.55, 0.52, 0.47), 0.3), 12, (1.2, 0.6, 0.60), h)
            ball(0.0150, (s * 0.032, -0.0845, 0.0115), sk, 14, (1.2, 0.72, 0.62), h)
            ball(0.0068, (s * 0.032, -0.0935, 0.006), simple("iris", (0.02, 0.012, 0.008), 0.15), 10, (1, 0.6, 1), h)
            tube([(s * 0.012, -0.0975, 0.021), (s * 0.034, -0.0975, 0.028), (s * 0.056, -0.083, 0.021)], 0.0062, hair, h, res=2)
        if beard:
            ball(0.074, (0, -0.030, -0.078), hair, 28, (0.96, 1.0, 0.98), h)
            ball(0.050, (0, -0.052, -0.125), hair, 20, (0.85, 0.75, 1.15 if self.longs else 0.8), h)
            ball(0.045, (0, -0.088, -0.026), sk, 18, (0.92, 0.42, 0.42), h)
            tube([(-0.034, -0.083, -0.058), (0, -0.104, -0.047), (0.034, -0.083, -0.058)], 0.0085, hair, h, res=2)
            tube([(-0.016, -0.106, -0.063), (0.016, -0.106, -0.063)], 0.0055, simple("lip", (0.30, 0.12, 0.09), 0.5), h, res=2)
        else:
            tube([(-0.019, -0.088, -0.068), (0, -0.0945, -0.066), (0.019, -0.088, -0.068)], 0.0055, simple("lip", (0.30, 0.12, 0.09), 0.5), h, res=2)
        hat = hat or ("cap" if self.longs and look != "tommy" else "hair")
        if hat != "bald":
            ball(0.105, (0, 0.022, 0.034), hair, 30, (0.87, 0.96, 1.02), h)
        if hat == "hair":
            for i in range(34):                       # short curls
                a, e = i * 2.4, 0.15 + 1.25 * ((i * 0.618) % 1)
                p = Vector((0.088 * math.cos(a) * math.cos(e), 0.020 + 0.096 * math.sin(a) * math.cos(e), 0.040 + 0.100 * math.sin(e)))
                if p.y > -0.055 or p.z > 0.09:
                    ball(0.023, p, hair, 10, parent=h)
        if hat == "cap":                               # soft Persian cap with neck and cheek flaps
            felt = simple("felt", rnd.choice([(0.62, 0.42, 0.17), (0.50, 0.34, 0.17), (0.60, 0.46, 0.28)]), 0.95, 0, 0.4, 26, 0.18)
            ball(0.116, (0, 0.016, 0.060), felt, 32, (0.90, 1.0, 1.0), h)
            ball(0.060, (0, -0.030, 0.155), felt, 20, (0.9, 1.25, 0.75), h)
            flap = Loft(5, 20, felt, h, arc=(math.radians(-18), math.radians(198)))
            flap.set([(0, 0.012, 0.07), (0, 0.014, 0.00), (0, 0.018, -0.07), (0, 0.024, -0.14), (0, 0.040, -0.19)],
                     [(x, 0, 0) for x in (0.098, 0.099, 0.095, 0.105, 0.125)], [(0, y, 0) for y in (0.112, 0.110, 0.100, 0.100, 0.105)])
            flap.o.modifiers.new("s", "SOLIDIFY").thickness = 0.012
            torus(0.101, 0.010, (0, 0.006, 0.052), tr, (0.10, 0, 0), 36, 8, h).scale = (0.92, 1.04, 1)
        if hat == "helmet":                            # British steel helmet of the First World War
            st = simple("steel", (0.105, 0.115, 0.060), 0.62, 0.35, 0.5, 60, 0.12)
            o = lathe([(0.0, 0.092), (0.045, 0.088), (0.085, 0.066), (0.106, 0.030), (0.114, 0.004), (0.165, -0.014), (0.168, -0.019), (0.112, -0.004), (0.0, 0.05)], st, 48, h)
            o.location, o.scale = (0, 0.008, 0.068), (0.97, 1.10, 1)
        self.cloak = None
        if cloak:
            cm = simple("cloak", cloak, 0.93, 0, 0.35, 22, 0.16)
            self.cloak = Loft(9, 26, cm, r, arc=(math.radians(-30), math.radians(210)), name="cloak")
            self.cloak.o.modifiers.new("s", "SOLIDIFY").thickness = 0.014
        self.pose()

    def pose(self, pelvis=(0, 0, 0.94), lean=0.0, side=0.0, twist=0.0, lh=(0.28, -0.06, 0.80), rh=(-0.28, -0.06, 0.80),
             lf=(0.10, 0.0, 0.085), rf=(-0.10, 0.0, 0.085), look=(0.0, 0.0), roll=0.0, wind=0.0, toes=(0, 0), elbows=((0.6, 0.9, -0.3), (-0.6, 0.9, -0.3)),
             knees=((0.15, -1, 0.1), (-0.15, -1, 0.1)), grip=None):
        pelvis = Vector(pelvis)
        spine = Euler((lean, side, twist), "XYZ").to_matrix()          # positive lean bends towards -Y
        spine = Matrix.Rotation(twist, 3, "Z") @ Matrix.Rotation(side, 3, "Y") @ Matrix.Rotation(lean, 3, "X")
        half = Matrix.Rotation(twist * 0.5, 3, "Z") @ Matrix.Rotation(side * 0.5, 3, "Y") @ Matrix.Rotation(lean * 0.55, 3, "X")
        X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
        waist = pelvis + half @ Vector((0, 0, 0.17))
        chest = waist + spine @ Vector((0, 0.005, 0.19))
        top = waist + spine @ Vector((0, 0.010, 0.33))
        neck = waist + spine @ Vector((0, 0.002, 0.385))
        # legs
        ks = []
        for i, (s, foot, pole) in enumerate(((1, lf, knees[0]), (-1, rf, knees[1]))):
            hip = pelvis + half @ Vector((s * 0.092, 0, -0.03))
            k, e = ik(hip, foot, 0.425, 0.415, pole)
            ks.append(k)
            pts = [hip, hip.lerp(k, 0.4), hip.lerp(k, 0.82), k, k.lerp(e, 0.18), k.lerp(e, 0.40), k.lerp(e, 0.78), e]
            wide = 1.18 if self.longs else 1.0
            self.legs[i].set(*frame_rings(pts, [r * wide for r in (0.088, 0.080, 0.062, 0.056, 0.055, 0.057, 0.040, 0.036)]))
            f = self.feet[i]
            f.location = e
            f.rotation_euler = (toes[i], 0, 0)
        # arms
        for i, (s, hand, pole) in enumerate(((1, lh, elbows[0]), (-1, rh, elbows[1]))):
            sh = top + spine @ Vector((s * 0.160, 0, -0.045))
            inn = sh + spine @ Vector((-s * 0.050, 0, 0.022))
            k, e = ik(sh, hand, 0.285, 0.265, pole)
            pts = [inn, sh, sh.lerp(k, 0.3), sh.lerp(k, 0.8), k, k.lerp(e, 0.18), k.lerp(e, 0.40), k.lerp(e, 0.80), e]
            wide = 1.22 if self.longs else 1.0
            self.arms[i].set(*frame_rings(pts, [r * wide for r in (0.040, 0.055, 0.050, 0.042, 0.039, 0.041, 0.040, 0.028, 0.026)]))
            if self.short:
                q = [inn, sh, sh.lerp(k, 0.14), sh.lerp(k, 0.36), sh.lerp(k, 0.60)]
                self.short[i].set(*frame_rings(q, (0.046, 0.067, 0.070, 0.070, 0.076)))
            d = (e - k).normalized()
            h = self.hands[i]
            h.location = e
            q = (-d).to_track_quat("Z", "Y")
            if grip and grip[i] is not None:
                h.rotation_mode, h.rotation_euler = "XYZ", grip[i]
            else:
                h.rotation_mode, h.rotation_quaternion = "QUATERNION", q
            h.scale = (s, 1, 1)
        # tunic
        kc = (ks[0] + ks[1]) / 2
        down = (kc - pelvis)
        hemc = pelvis + down * self.hem + Vector((0, 0.02 + wind * 0.4, 0))
        ax = (half @ X).normalized()
        dn = down.normalized()
        fw = dn.cross(ax).normalized()
        spread = (ks[0] - ks[1])
        rx, ry = 0.158 + abs(spread.dot(ax)) * 0.5 * self.hem, 0.150 + abs(spread.dot(fw)) * 0.5 * self.hem
        sx, sy = spine @ X, spine @ Y
        hx, hy = half @ X, half @ Y
        cs = [neck + spine @ Vector((0, 0.004, -0.012)), top + spine @ Vector((0, 0, 0.018)), top + spine @ Vector((0, 0, -0.050)), chest, waist,
              pelvis + half @ Vector((0, 0, 0.06)), pelvis.lerp(hemc, 0.22), pelvis.lerp(hemc, 0.62), hemc]
        U = [sx * 0.058, sx * 0.112, sx * 0.176, sx * 0.178, (sx + hx) * 0.5 * 0.146, hx * 0.170, ax * (0.186 + max(0, rx - 0.158) * 0.42), ax * (0.192 + max(0, rx - 0.186) * 0.80), ax * rx]
        V = [sy * 0.056, sy * 0.076, sy * 0.108, sy * 0.128, (sy + hy) * 0.5 * 0.112, hy * 0.140, -fw * (0.155 + max(0, ry - 0.150) * 0.42), -fw * (0.165 + max(0, ry - 0.150) * 0.80), -fw * ry]
        self.tunic.set(cs, U, V, [0, 0, 0.004, 0.008, 0.012, 0.018, 0.030, 0.045, 0.060])
        self.hemband.set([pelvis.lerp(hemc, 0.93), pelvis.lerp(hemc, 0.965), pelvis.lerp(hemc, 1.004)], [ax * (rx * 0.985 + 0.004), ax * (rx + 0.005), ax * (rx + 0.006)],
                         [-fw * (ry * 0.985 + 0.004), -fw * (ry + 0.005), -fw * (ry + 0.006)], [0.057, 0.059, 0.060])
        wu, wv = (sx + hx).normalized(), (sy + hy).normalized()
        wz = (waist - pelvis).normalized()
        self.belt.set([waist - wz * 0.030, waist - wz * 0.026, waist + wz * 0.012, waist + wz * 0.016], [wu * r for r in (0.150, 0.160, 0.157, 0.146)],
                      [wv * r for r in (0.117, 0.127, 0.124, 0.113)])
        # head
        hd = Matrix.Rotation(twist + look[0], 3, "Z") @ Matrix.Rotation(side * 0.4 + roll, 3, "Y") @ Matrix.Rotation(lean * 0.35 + look[1], 3, "X")
        c = neck + spine @ Vector((0, -0.004, 0.035)) + hd @ Vector((0, -0.012, 0.115))
        self.neck.set([neck + spine @ Vector((0, 0.005, -0.06)), neck.lerp(c, 0.3), c + hd @ Vector((0, 0.015, -0.03))], [sx * 0.060, sx * 0.050, hd @ X * 0.052],
                      [sy * 0.055, sy * 0.050, hd @ Y * 0.052])
        self.head.location, self.head.rotation_euler = c, hd.to_euler()
        if self.cloak:
            low = Vector((pelvis.x, pelvis.y + 0.10 + wind, max(0.16, pelvis.z - 0.70)))
            hip = pelvis + half @ Vector((0, 0.055 + wind * 0.25, 0.0))
            ccs = [neck + spine @ Vector((0, 0.01, -0.035)), top + spine @ Vector((0, 0.005, 0.02)), top + spine @ Vector((0, 0.012, -0.06)), chest + sy * 0.02, waist + sy * 0.04,
                   hip, hip.lerp(low, 0.35), hip.lerp(low, 0.7), low]
            ru, rv = (0.085, 0.185, 0.222, 0.220, 0.215, 0.225, 0.24, 0.26, 0.275), (0.080, 0.100, 0.130, 0.150, 0.150, 0.165, 0.175, 0.185, 0.19)
            ex = [sx, sx, sx, sx, wu, hx, hx, hx, hx]
            ey = [sy, sy, sy, sy, wv, hy, Y, Y, Y]
            self.cloak.set(ccs, [u * r for u, r in zip(ex, ru)], [v * r for v, r in zip(ey, rv)], [0, 0, 0.01, 0.02, 0.03, 0.045, 0.06, 0.075, 0.085])
        self.joints = dict(top=top, neck=neck, chest=chest, waist=waist, head=c)
        return self

    def place(self, loc, yaw=0.0):
        self.root.location, self.root.rotation_euler = loc, (0, 0, yaw)
        return self

    def add(self, ob, at="root"):
        ob.parent = {"root": self.root, "lh": self.hands[0], "rh": self.hands[1], "head": self.head}[at]
        return ob


def stride(s, L=1.35, lift=0.10, phase=0.0, duty=0.58):
    """Foot position relative to the body after walking s metres: (forward, height, toe angle)."""
    u = (s / L + phase) % 1.0
    reach = duty * L / 2
    if u < duty:
        return mix(reach, -reach, u / duty), 0.0, 0.0
    q = (u - duty) / (1 - duty)
    return mix(-reach, reach, ease(q)), lift * math.sin(math.pi * q), 0.55 * math.sin(math.pi * q) * (1 - q)


def walk(man, s, L=1.30, lift=0.09, z=0.92, bob=0.018, on=1.0, **k):
    """Pose for a man who has walked s metres; on fades the step out when he stands still."""
    a, b = stride(s, L, lift, 0.0), stride(s, L, lift, 0.5)
    ph = TAU * s / L
    p = dict(pelvis=(0, 0, z + bob * math.cos(2 * ph) * on - 0.012 * on), lf=(0.095, -a[0] * on, 0.085 + a[1] * on), rf=(-0.095, -b[0] * on, 0.085 + b[1] * on),
             toes=(a[2] * on, b[2] * on))
    p.update({a: b for a, b in k.items() if b is not None})
    return man.pose(**p)


def run(man, ph, L=2.0, lean=0.30, **k):
    """One phase (0-1) of a run, for crowds."""
    out = []
    for q in (ph % 1, (ph + 0.5) % 1):
        if q < 0.38:
            out.append((mix(0.42, -0.48, q / 0.38), 0.0, 0.0))
        else:
            w = (q - 0.38) / 0.62
            out.append((mix(-0.48, 0.42, ease(w)), 0.42 * math.sin(math.pi * w) ** 1.2, 0.9 * math.sin(math.pi * w) * (1 - w)))
    a, b = out
    c = math.cos(TAU * ph)
    p = dict(pelvis=(0, 0, 0.88 + 0.045 * math.cos(2 * TAU * ph + 0.6)), lean=lean, twist=0.16 * c, lf=(0.09, -a[0], 0.085 + a[1]), rf=(-0.09, -b[0], 0.085 + b[1]),
             toes=(a[2], b[2]), lh=(0.24, -0.20 + 0.26 * c, 1.12), rh=(-0.24, -0.20 - 0.26 * c, 1.12), wind=0.12, look=(0, -0.25))
    p.update(k)
    return man.pose(**p)


def bake(root, name="crowd"):
    """Everything under a root as one mesh, to be copied cheaply."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    inv = root.matrix_world.inverted()
    bm, mats = bmesh.new(), []
    for o in root.children_recursive:
        if o.type not in ("MESH", "CURVE") or o.hide_render:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        slot = {}
        for i, m in enumerate(me.materials):
            m = bpy.data.materials[m.name]
            if m not in mats:
                mats.append(m)
            slot[i] = mats.index(m)
        n0, v0 = len(bm.faces), len(bm.verts)
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bm.verts.ensure_lookup_table()
        M = inv @ ev.matrix_world
        for v in bm.verts[v0:]:
            v.co = M @ v.co
        for f in bm.faces[n0:]:
            f.material_index = slot.get(f.material_index, 0)
        ev.to_mesh_clear()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def drop(root):
    """Remove a figure that was only needed for baking."""
    for o in list(root.children_recursive) + [root]:
        bpy.data.objects.remove(o, do_unlink=True)


def inst(me, loc, yaw=0.0, s=1.0):
    o = link(bpy.data.objects.new(me.name, me))
    o.location, o.rotation_euler, o.scale = loc, (0, 0, yaw), (s, s, s)
    return o
