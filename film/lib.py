"""Small Blender toolkit: materials, gears, lathe shapes, fog, lights. Everything is built from code."""
import math, random
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector, Euler, noise

TAU = math.tau
FONT = str(Path(__file__).resolve().parent.parent / "assets" / "FiraSans-Medium.ttf")


def reset(samples=32, scale=100, exposure=0.0, look="AgX - Medium High Contrast"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = "CPU", samples, True, 0.03
    c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
    c.denoising_input_passes, c.denoising_prefilter, c.denoising_quality = "RGB_ALBEDO_NORMAL", "FAST", "BALANCED"
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 3, 1, 3, 1
    c.transparent_max_bounces, c.caustics_reflective, c.caustics_refractive = 24, False, False
    c.sample_clamp_indirect, c.seed = 4.0, 7
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1080, 1920, scale
    s.view_settings.view_transform = "AgX"
    try:
        s.view_settings.look = look
    except TypeError:
        pass
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.compression = 15
    return s


# ---------- nodes ----------
class N:
    """Thin helper to write node trees in a few lines."""
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def __call__(self, kind, _in=None, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (_in or {}).items():
            sock = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, sock)
            else:
                sock.default_value = v
        return n

    def math(self, op, a, b=0.0, c=None):
        n = self.t.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def ramp(self, fac, stops, mode="LINEAR"):
        n = self("ShaderNodeValToRGB", {"Fac": fac})
        n.color_ramp.interpolation = mode
        e = n.color_ramp.elements
        while len(e) < len(stops):
            e.new(0.5)
        for el, (p, col) in zip(e, stops):
            el.position, el.color = p, (*col, 1) if len(col) == 3 else col
        return n.outputs["Color"]

    def noise(self, scale, detail=4, rough=0.55, vec=None, w=None):
        n = self("ShaderNodeTexNoise", {"Scale": scale, "Detail": detail, "Roughness": rough})
        if w is not None:
            n.noise_dimensions = "4D"
            n.inputs["W"].default_value = w
        if vec is not None:
            self.t.links.new(vec, n.inputs["Vector"])
        return n


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, N(m.node_tree)


FOG = {}          # set by underwater scenes: density and the two background colours


def finish(m, n, shader):
    """Connect a shader to the output, through distance fog when the scene has it."""
    if FOG:
        cam = n("ShaderNodeCameraData")
        fac = n.math("SUBTRACT", 1.0, n.math("EXPONENT", n.math("MULTIPLY", cam.outputs["View Distance"], -FOG["k"])))
        shader = n("ShaderNodeMixShader", {0: fac, 1: shader, 2: n("ShaderNodeEmission", {"Color": fog_colour(n)}).outputs[0]}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": shader})
    return m


def fog_colour(n):
    win = n("ShaderNodeTexCoord").outputs["Window"]
    y = n("ShaderNodeSeparateXYZ", {0: win}).outputs["Y"]
    return n.ramp(y, FOG["stops"], "EASE")


def bronze(name="bronze", base=(0.78, 0.43, 0.16), rough=0.24, patina=0.0, scratches=0.25):
    m, n = new_mat(name)
    obj = n("ShaderNodeTexCoord").outputs["Object"]
    big = n.noise(2.3, 3, 0.6, obj).outputs["Fac"]
    fine = n.noise(38, 1, 0.6, obj).outputs["Fac"]
    brushed = n.noise(1.0, 0, 0.5, n("ShaderNodeMapping", {"Vector": obj, "Scale": (6, 6, 160)}).outputs[0]).outputs["Fac"]
    dark = tuple(c * 0.38 for c in base)
    col = n.ramp(big, [(0.30, dark), (0.52, base), (0.75, tuple(min(1, c * 1.18) for c in base))])
    r = n.math("ADD", rough - 0.10, n.math("MULTIPLY", big, 0.28))
    r = n.math("ADD", r, n.math("MULTIPLY", fine, 0.10))
    h = n.math("ADD", n.math("MULTIPLY", fine, 0.5), n.math("MULTIPLY", brushed, 0.5))
    bump = n("ShaderNodeBump", {"Strength": scratches, "Distance": 0.01, "Height": h}).outputs[0]
    p = n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Metallic": 1.0, "Roughness": r, "Normal": bump}).outputs[0]
    if patina > 0:
        mask = n.ramp(n.noise(5, 8, 0.7, obj).outputs["Fac"], [(0.62 - patina * 0.4, (0, 0, 0)), (0.72 - patina * 0.4, (1, 1, 1))])
        green = n.ramp(fine, [(0.3, (0.03, 0.13, 0.10)), (0.7, (0.16, 0.36, 0.27))])
        g = n("ShaderNodeBsdfPrincipled", {"Base Color": green, "Roughness": 0.85}).outputs[0]
        p = n("ShaderNodeMixShader", {0: mask, 1: p, 2: g}).outputs[0]
    return finish(m, n, p)


def simple(name, color, rough=0.6, metal=0.0, bump=0.0, scale=12, vary=0.25, emit=None, strength=0.0):
    m, n = new_mat(name)
    obj = n("ShaderNodeTexCoord").outputs["Object"]
    f = n.noise(scale, 3, 0.6, obj).outputs["Fac"]
    col = n.ramp(f, [(0.25, tuple(c * (1 - vary) for c in color)), (0.75, tuple(min(1, c * (1 + vary)) for c in color))])
    q = {"Base Color": col, "Roughness": rough, "Metallic": metal}
    if bump:
        q["Normal"] = n("ShaderNodeBump", {"Strength": bump, "Distance": 0.03, "Height": f}).outputs[0]
    if emit:
        q["Emission Color"], q["Emission Strength"] = (*emit, 1), strength
    return finish(m, n, n("ShaderNodeBsdfPrincipled", q).outputs[0])


def wood(name="wood", a=(0.10, 0.045, 0.02), b=(0.26, 0.125, 0.055), axis=2, rough=0.5):
    m, n = new_mat(name)
    obj = n("ShaderNodeTexCoord").outputs["Object"]
    sc = [9.0, 9.0, 9.0]
    sc[axis] = 0.7
    v = n("ShaderNodeMapping", {"Vector": obj, "Scale": sc}).outputs[0]
    f = n.noise(1.6, 4, 0.65, v).outputs["Fac"]
    col = n.ramp(f, [(0.32, a), (0.66, b)])
    bump = n("ShaderNodeBump", {"Strength": 0.35, "Distance": 0.02, "Height": f}).outputs[0]
    return finish(m, n, n("ShaderNodeBsdfPrincipled", {"Base Color": col, "Roughness": rough, "Normal": bump}).outputs[0])


def glow(name, color, strength):
    m, n = new_mat(name)
    n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeEmission", {"Color": (*color, 1), "Strength": strength}).outputs[0]})
    return m


def xray(name, color, strength=1.0, edge=2.2, base=0.03):
    """See-through material that only lights up at its edges."""
    m, n = new_mat(name)
    f = n("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]
    f = n.math("ADD", base, n.math("POWER", f, edge))
    e = n("ShaderNodeEmission", {"Color": (*color, 1), "Strength": n.math("MULTIPLY", f, strength)}).outputs[0]
    n("ShaderNodeOutputMaterial", {"Surface": n("ShaderNodeAddShader", {0: e, 1: n("ShaderNodeBsdfTransparent").outputs[0]}).outputs[0]})
    return m


def world(top=(0.02, 0.03, 0.06), bottom=(0.01, 0.008, 0.006), light=(0.10, 0.12, 0.18), strength=1.0):
    """Camera sees a quiet gradient; reflections see a slightly brighter room."""
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    n = N(w.node_tree)
    y = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Window"]}).outputs["Y"]
    cam = n("ShaderNodeBackground", {"Color": n.ramp(y, FOG["stops"] if FOG else [(0.0, bottom), (1.0, top)], "EASE")}).outputs[0]
    z = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeTexCoord").outputs["Generated"]}).outputs["Z"]
    room = n.ramp(n.math("ADD", n.math("MULTIPLY", z, 0.5), 0.5), [(0.25, tuple(c * 0.12 for c in light)), (0.9, light)])
    amb = n("ShaderNodeBackground", {"Color": room, "Strength": strength}).outputs[0]
    n("ShaderNodeOutputWorld", {"Surface": n("ShaderNodeMixShader",
      {0: n("ShaderNodeLightPath").outputs["Is Camera Ray"], 1: amb, 2: cam}).outputs[0]})


# ---------- objects ----------
def link(ob, mat=None, parent=None):
    bpy.context.collection.objects.link(ob)
    if mat:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    if parent:
        ob.parent = parent
    return ob


def empty(name="e", loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    return link(o, parent=parent)


def mesh(name, verts, faces, mat=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.shade_smooth()
    return link(bpy.data.objects.new(name, me), mat, parent)


def from_bm(bm, name, mat=None, smooth=False, parent=None):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.shade_smooth()
    return link(bpy.data.objects.new(name, me), mat, parent)


def box(size, loc=(0, 0, 0), mat=None, bevel=0.0, parent=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1)))
    o = from_bm(bm, "box", mat, parent=parent)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 2
    return o


def cyl(r, depth, loc=(0, 0, 0), mat=None, seg=48, r2=None, rot=(0, 0, 0), parent=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = from_bm(bm, "cyl", mat, True, parent)
    o.location, o.rotation_euler = loc, rot
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def ball(r, loc=(0, 0, 0), mat=None, seg=48, scale=(1, 1, 1), parent=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    o = from_bm(bm, "ball", mat, True, parent)
    o.location, o.scale = loc, scale
    return o


def torus(R, r, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), seg=96, sides=14, parent=None):
    vs, fs = [], []
    for i in range(seg):
        a = TAU * i / seg
        for j in range(sides):
            b = TAU * j / sides
            vs.append(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            fs.append((i * sides + j, ((i + 1) % seg) * sides + j, ((i + 1) % seg) * sides + (j + 1) % sides, i * sides + (j + 1) % sides))
    o = mesh("torus", vs, fs, mat, True, parent)
    o.location, o.rotation_euler = loc, rot
    return o


def ring(r0, r1, depth, loc=(0, 0, 0), mat=None, seg=160, parent=None, bevel=0.004):
    """Flat annulus, axis Z."""
    vs, fs = [], []
    for i in range(seg):
        a = TAU * i / seg
        c, s = math.cos(a), math.sin(a)
        vs += [(r0 * c, r0 * s, 0), (r1 * c, r1 * s, 0), (r1 * c, r1 * s, depth), (r0 * c, r0 * s, depth)]
        j = (i + 1) % seg
        for k in range(4):
            fs.append((i * 4 + k, i * 4 + (k + 1) % 4, j * 4 + (k + 1) % 4, j * 4 + k))
    o = mesh("ring", vs, [f[::-1] for f in fs], mat, True, parent)
    o.data.set_sharp_from_angle(angle=math.radians(40))
    o.location = loc
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 2, "ANGLE"
    return o


def lathe(profile, mat=None, seg=56, parent=None, close=False):
    vs, fs, k = [], [], len(profile)
    for i in range(seg):
        a = TAU * i / seg
        vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
        j = (i + 1) % seg
        fs += [(i * k + q, j * k + q, j * k + q + 1, i * k + q + 1) for q in range(k - 1)]
    return mesh("lathe", vs, fs, mat, True, parent)


def tube(points, r, mat=None, parent=None, cyclic=False, res=3, taper=None):
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = "3D", r, res, True
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for i, (p, q) in enumerate(zip(sp.points, points)):
        p.co = (*q, 1)
        if taper:
            p.radius = taper[i]
    sp.use_cyclic_u = cyclic
    sp.use_smooth = True
    return link(bpy.data.objects.new("tube", cu), mat, parent)


def text(body, size, loc=(0, 0, 0), mat=None, rot=(0, 0, 0), parent=None, depth=0.002, align="CENTER"):
    cu = bpy.data.curves.new("text", "FONT")
    cu.font = bpy.data.fonts.get("Fira Sans Medium") or bpy.data.fonts.load(FONT, check_existing=True)
    cu.body, cu.size, cu.extrude, cu.align_x, cu.align_y = body, size, depth, align, "CENTER"
    cu.resolution_u = 3
    o = link(bpy.data.objects.new("text", cu), mat, parent)
    o.location, o.rotation_euler = loc, rot
    return o


def gear(teeth, module=0.05, thick=0.07, spokes=4, mat=None, parent=None, hub=None, rim=None, bore=True, solid=False):
    """Gear with the straight triangular teeth of the original, axis Z, tooth 0 on +X. Returns object, pitch radius."""
    r = teeth * module / 2
    tip, root = r + module * 0.62, r - module * 0.78
    rim = rim or max(root - max(0.055, r * 0.13), root * 0.55)
    hub = hub or max(0.05, r * 0.16)
    n = teeth * 2
    out = [((tip if i % 2 == 0 else root) * math.cos(TAU * i / n), (tip if i % 2 == 0 else root) * math.sin(TAU * i / n)) for i in range(n)]
    vs, fs = [], []

    def band(outer, inner):
        base, m = len(vs), len(outer)
        for z in (-thick / 2, thick / 2):
            vs.extend([(x, y, z) for x, y in outer] + [(x, y, z) for x, y in inner])
        for i in range(m):
            j = (i + 1) % m
            a, b, c, d = base + i, base + j, base + m + j, base + m + i
            fs.extend([(d, c, b, a), (a + 2 * m, b + 2 * m, c + 2 * m, d + 2 * m), (a, b, b + 2 * m, a + 2 * m), (c, d, d + 2 * m, c + 2 * m)])

    circle = lambda rad, m: [(rad * math.cos(TAU * i / m), rad * math.sin(TAU * i / m)) for i in range(m)]
    if solid:
        rim = 0.03
    band(out, circle(rim, n))
    if not solid:
        band(circle(hub, 48), circle(hub * 0.42, 48))
        wd = max(0.035, r * 0.13)
        for s in range(spokes):
            a = TAU * s / spokes + 0.12
            ca, sa = math.cos(a), math.sin(a)
            q = [(hub * 0.8, -wd * 0.62), (rim + 0.01, -wd * 0.42), (rim + 0.01, wd * 0.42), (hub * 0.8, wd * 0.62)]
            b0, t = len(vs), thick * 0.46
            for z in (-t, t):
                vs.extend([(x * ca - y * sa, x * sa + y * ca, z) for x, y in q])
            fs.extend([(b0 + 3, b0 + 2, b0 + 1, b0), (b0 + 4, b0 + 5, b0 + 6, b0 + 7)])
            fs.extend([(b0 + i, b0 + (i + 1) % 4, b0 + 4 + (i + 1) % 4, b0 + 4 + i) for i in range(4)])
    o = mesh("gear", vs, fs, mat, False, parent)
    b = o.modifiers.new("b", "BEVEL")
    b.width, b.segments, b.limit_method, b.angle_limit = min(0.008, module * 0.12), 2, "ANGLE", math.radians(50)
    return o, r


def mesh_phase(phi_a, na, nb, theta):
    """Rotation of gear b so that its teeth sit in the gaps of gear a, b lying in direction theta from a."""
    fa = (theta - phi_a) * na / TAU
    return theta + math.pi - TAU * (0.5 - fa) / nb


def area(loc, target, size, power, color=(1, 1, 1), size_y=None):
    d = bpy.data.lights.new("a", "AREA")
    d.energy, d.color, d.size = power, color, size
    if size_y:
        d.shape, d.size_y = "RECTANGLE", size_y
    o = link(bpy.data.objects.new("a", d))
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


def point(loc, power, color=(1, 1, 1), radius=0.05):
    d = bpy.data.lights.new("p", "POINT")
    d.energy, d.color, d.shadow_soft_size = power, color, radius
    o = link(bpy.data.objects.new("p", d))
    o.location = loc
    return o


def camera(lens=45, fstop=None):
    d = bpy.data.cameras.new("cam")
    d.lens, d.sensor_fit, d.sensor_width = lens, "VERTICAL", 36
    d.sensor_height = 36
    if fstop:
        d.dof.use_dof, d.dof.aperture_fstop = True, fstop
    o = link(bpy.data.objects.new("cam", d))
    bpy.context.scene.camera = o
    return o


def aim(cam, loc, target, focus=None, roll=0.0):
    loc, target = Vector(loc), Vector(target)
    q = (target - loc).to_track_quat("-Z", "Y")
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = q @ Euler((0, 0, roll)).to_quaternion()
    if cam.data.dof.use_dof:
        cam.data.dof.focus_distance = (Vector(focus if focus is not None else target) - loc).length


def ease(x, a=0.0, b=1.0):
    x = min(1, max(0, (x - a) / (b - a)))
    return x * x * (3 - 2 * x)


def mix(a, b, t):
    if isinstance(a, (int, float)):
        return a + (b - a) * t
    return Vector(a).lerp(Vector(b), t)


def specks(count, area_box, size, mat, seed=1):
    """Floating dust or sparks. Returns an update function."""
    rnd = random.Random(seed)
    items = []
    for _ in range(count):
        o = ball(size * rnd.uniform(0.4, 1.3), (0, 0, 0), mat, 8)
        o.visible_shadow = False
        items.append((o, [rnd.uniform(*r) for r in area_box], [rnd.uniform(-1, 1) for _ in range(3)], rnd.uniform(0, 9)))

    def move(t, drift=(0, 0, 0.1), wobble=0.05):
        for o, p, v, ph in items:
            q = []
            for k in range(3):
                lo, hi = area_box[k]
                x = p[k] + drift[k] * t * (1 + 0.4 * v[k]) + wobble * math.sin(t * (0.7 + 0.3 * abs(v[k])) + ph + k)
                q.append(lo + (x - lo) % (hi - lo))
            o.location = q
    return move
