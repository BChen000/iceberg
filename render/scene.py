import os
import math, sys, time
import numpy as np
import bpy
from mathutils import Vector

PCT = int(sys.argv[1]) if len(sys.argv) > 1 else 25
SPP = int(sys.argv[2]) if len(sys.argv) > 2 else 24
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
D = 214.0
SUN = Vector((-0.55, -0.45, 0.70)).normalized()
t0 = time.time()

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def sock(sockets, ident):
    for s in sockets:
        if s.identifier == ident:
            return s
    return sockets[ident]

class G:
    def __init__(self, nt):
        self.nt = nt
        self.nt.nodes.clear()
    def n(self, typ, **kw):
        node = self.nt.nodes.new(typ)
        for k, v in kw.items():
            setattr(node, k, v)
        return node
    def link(self, a, b):
        self.nt.links.new(a, b)
    def val(self, x):
        if isinstance(x, (int, float)):
            node = self.n("ShaderNodeValue")
            node.outputs[0].default_value = float(x)
            return node.outputs[0]
        return x
    def m(self, op, a, b=None, clamp=False):
        node = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, x in enumerate([a, b]):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                node.inputs[i].default_value = float(x)
            else:
                self.link(x, node.inputs[i])
        return node.outputs[0]
    def ramp(self, fac, stops, interp="LINEAR"):
        node = self.n("ShaderNodeValToRGB")
        cr = node.color_ramp
        cr.interpolation = interp
        while len(cr.elements) > 1:
            cr.elements.remove(cr.elements[-1])
        cr.elements[0].position = stops[0][0]
        cr.elements[0].color = (*stops[0][1], 1)
        for p, c in stops[1:]:
            e = cr.elements.new(p)
            e.color = (*c, 1)
        self.link(fac, node.inputs["Fac"])
        return node.outputs["Color"]
    def mixc(self, fac, a, b):
        node = self.n("ShaderNodeMix", data_type="RGBA")
        for ident, x in [("Factor_Float", fac), ("A_Color", a), ("B_Color", b)]:
            s = sock(node.inputs, ident)
            if isinstance(x, (int, float)):
                s.default_value = float(x)
            elif isinstance(x, tuple):
                s.default_value = (*x, 1)
            else:
                self.link(x, s)
        return sock(node.outputs, "Result_Color")
    def mixs(self, fac, a, b):
        node = self.n("ShaderNodeMixShader")
        if isinstance(fac, (int, float)):
            node.inputs[0].default_value = fac
        else:
            self.link(fac, node.inputs[0])
        self.link(a, node.inputs[1])
        self.link(b, node.inputs[2])
        return node.outputs[0]
    def emis(self, color, strength=1.0):
        node = self.n("ShaderNodeEmission")
        if isinstance(color, tuple):
            node.inputs["Color"].default_value = (*color, 1)
        else:
            self.link(color, node.inputs["Color"])
        node.inputs["Strength"].default_value = strength
        return node.outputs[0]
    def mapping(self, vec, scale=(1, 1, 1), loc=(0, 0, 0)):
        node = self.n("ShaderNodeMapping")
        self.link(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Location"].default_value = loc
        return node.outputs[0]
    def noise(self, vec, scale, detail=4.0, rough=0.5, distortion=0.0):
        node = self.n("ShaderNodeTexNoise")
        self.link(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Detail"].default_value = detail
        node.inputs["Roughness"].default_value = rough
        node.inputs["Distortion"].default_value = distortion
        return node
    def voronoi(self, vec, scale, feature="F1", rand=1.0):
        node = self.n("ShaderNodeTexVoronoi", feature=feature)
        self.link(vec, node.inputs["Vector"])
        node.inputs["Scale"].default_value = scale
        node.inputs["Randomness"].default_value = rand
        return node
    def sep(self, vec):
        node = self.n("ShaderNodeSeparateXYZ")
        self.link(vec, node.inputs[0])
        return node.outputs
    def bump(self, height, strength, distance, normal=None):
        node = self.n("ShaderNodeBump")
        node.inputs["Strength"].default_value = strength
        node.inputs["Distance"].default_value = distance
        self.link(height, node.inputs["Height"])
        if normal is not None:
            self.link(normal, node.inputs["Normal"])
        return node.outputs["Normal"]

WATER = [(0.0, (0.085, 0.34, 0.50)), (0.10, (0.05, 0.235, 0.39)), (0.28, (0.016, 0.09, 0.20)),
         (0.50, (0.004, 0.026, 0.07)), (0.75, (0.0008, 0.006, 0.02)), (1.0, (0.0002, 0.0012, 0.005))]
WATER_SPAN = 72.0

def ice_material():
    mat = bpy.data.materials.new("Ice")
    mat.use_nodes = True
    g = G(mat.node_tree)
    out = g.n("ShaderNodeOutputMaterial")
    geo = g.n("ShaderNodeNewGeometry")
    tc = g.n("ShaderNodeTexCoord")
    cam = g.n("ShaderNodeCameraData")
    pos = g.sep(geo.outputs["Position"])
    z = pos[2]
    nrm = g.sep(geo.outputs["Normal"])
    above = g.m("GREATER_THAN", z, 0.0)
    below = g.m("SUBTRACT", 1.0, above)
    depth = g.m("MAXIMUM", g.m("MULTIPLY", z, -1.0), 0.0)
    ob = tc.outputs["Object"]

    streak = g.noise(g.mapping(ob, scale=(1.5, 1.5, 0.11)), 1.0, 6.0, 0.62)
    tipcol = g.ramp(streak.outputs["Fac"], [(0.30, (0.86, 0.92, 0.97)), (0.52, (0.78, 0.87, 0.95)), (0.72, (0.50, 0.70, 0.88))])
    blotch = g.noise(ob, 0.09, 3.0, 0.5)
    tipcol = g.mixc(g.m("MULTIPLY", g.m("SUBTRACT", blotch.outputs["Fac"], 0.45, True), 1.4, True), tipcol, (0.56, 0.76, 0.90))
    snowbreak = g.noise(ob, 0.7, 5.0, 0.6)
    snow = g.m("MULTIPLY", g.m("ADD", nrm[2], g.m("MULTIPLY", g.m("SUBTRACT", snowbreak.outputs["Fac"], 0.5), 0.5)), 1.0)
    snow = g.m("MULTIPLY", g.m("SUBTRACT", snow, 0.52), 4.0, True)
    tipcol = g.mixc(snow, tipcol, (0.95, 0.97, 1.0))
    notch = g.m("MULTIPLY", above, g.m("EXPONENT", g.m("MULTIPLY", z, -1.6)))
    tipcol = g.mixc(g.m("MULTIPLY", notch, 0.75), tipcol, (0.30, 0.62, 0.78))
    fine = g.noise(ob, 2.6, 8.0, 0.55)
    crack = g.voronoi(g.mapping(ob, scale=(1, 1, 0.35)), 0.55, "DISTANCE_TO_EDGE")
    crackh = g.m("MINIMUM", g.m("MULTIPLY", crack.outputs["Distance"], 6.0), 1.0)
    tiph = g.m("ADD", g.m("MULTIPLY", fine.outputs["Fac"], 0.6), g.m("MULTIPLY", crackh, 0.25))
    tipn = g.bump(tiph, 0.22, 0.6)
    tip = g.n("ShaderNodeBsdfPrincipled", subsurface_method="BURLEY")
    g.link(tipcol, tip.inputs["Base Color"])
    g.link(g.m("ADD", 0.30, g.m("MULTIPLY", snow, 0.45)), tip.inputs["Roughness"])
    tip.inputs["IOR"].default_value = 1.31
    tip.inputs["Subsurface Weight"].default_value = 0.35
    tip.inputs["Subsurface Radius"].default_value = (0.35, 0.65, 1.0)
    tip.inputs["Subsurface Scale"].default_value = 0.8
    g.link(tipn, tip.inputs["Normal"])

    sc1 = g.voronoi(ob, 0.22, "SMOOTH_F1")
    sc2 = g.voronoi(g.mapping(ob, loc=(3.1, 7.7, 1.3)), 0.85, "F1")
    sch = g.m("ADD", g.m("POWER", sc1.outputs["Distance"], 1.6), g.m("MULTIPLY", g.m("POWER", sc2.outputs["Distance"], 1.6), 0.12))
    bodyn = g.bump(sch, 0.45, 1.2)
    vein = g.noise(g.mapping(ob, scale=(0.6, 0.6, 1.4)), 0.12, 5.0, 0.6)
    bodycol = g.ramp(vein.outputs["Fac"], [(0.34, (0.10, 0.36, 0.55)), (0.50, (0.20, 0.55, 0.72)), (0.66, (0.40, 0.73, 0.86))])
    warp = g.noise(ob, 0.18, 2.0, 0.5)
    cv = g.n("ShaderNodeVectorMath", operation="ADD")
    g.link(g.mapping(ob, scale=(0.55, 0.55, 0.08)), cv.inputs[0])
    g.link(warp.outputs["Color"], cv.inputs[1])
    caus = g.voronoi(cv.outputs[0], 1.0, "DISTANCE_TO_EDGE")
    causl = g.m("SUBTRACT", 1.0, g.m("MULTIPLY", caus.outputs["Distance"], 14.0), True)
    causf = g.m("MULTIPLY", g.m("MULTIPLY", causl, below), g.m("EXPONENT", g.m("MULTIPLY", depth, -0.42)))
    bodycol = g.mixc(g.m("MULTIPLY", g.m("MULTIPLY", causf, g.m("ADD", 0.35, warp.outputs["Fac"])), 0.22), bodycol, (0.80, 0.96, 1.0))
    body = g.n("ShaderNodeBsdfPrincipled", subsurface_method="BURLEY")
    g.link(bodycol, body.inputs["Base Color"])
    body.inputs["Roughness"].default_value = 0.30
    body.inputs["IOR"].default_value = 1.31
    body.inputs["Subsurface Weight"].default_value = 0.5
    body.inputs["Subsurface Radius"].default_value = (0.25, 0.7, 1.0)
    body.inputs["Subsurface Scale"].default_value = 1.0
    g.link(bodyn, body.inputs["Normal"])

    bsdf = g.mixs(above, body.outputs[0], tip.outputs[0])
    atten = g.m("EXPONENT", g.m("MULTIPLY", depth, -0.042))
    lit = g.mixs(g.m("SUBTRACT", 1.0, atten), bsdf, g.emis((0, 0, 0), 0.0))
    wcol = g.ramp(g.m("DIVIDE", depth, WATER_SPAN, True), WATER)
    fogd = g.m("SUBTRACT", 1.0, g.m("MULTIPLY", 0.80, g.m("EXPONENT", g.m("MULTIPLY", depth, -0.024))))
    dist = cam.outputs["View Distance"]
    far = g.m("MAXIMUM", g.m("SUBTRACT", dist, 320.0), 0.0)
    fogx = g.m("SUBTRACT", 1.0, g.m("EXPONENT", g.m("MULTIPLY", far, -0.006)))
    fog = g.m("SUBTRACT", 1.0, g.m("MULTIPLY", g.m("SUBTRACT", 1.0, fogd), g.m("SUBTRACT", 1.0, fogx)))
    fog = g.m("MULTIPLY", fog, below)
    s2 = g.mixs(fog, lit, g.emis(wcol, 1.0))
    haze = g.m("MULTIPLY", above, g.m("SUBTRACT", 1.0, g.m("EXPONENT", g.m("MULTIPLY", far, -0.0007))))
    s3 = g.mixs(haze, s2, g.emis((0.74, 0.83, 0.93), 1.0))
    tr = g.n("ShaderNodeBsdfTransparent")
    hide = g.m("MULTIPLY", below, g.m("GREATER_THAN", dist, 500.0))
    s4 = g.mixs(hide, s3, tr.outputs[0])
    g.link(s4, out.inputs["Surface"])
    return mat

def world():
    w = bpy.data.worlds.new("World")
    w.use_nodes = True
    scene.world = w
    g = G(w.node_tree)
    out = g.n("ShaderNodeOutputWorld")
    bg = g.n("ShaderNodeBackground")
    tc = g.n("ShaderNodeTexCoord")
    lp = g.n("ShaderNodeLightPath")
    d = tc.outputs["Generated"]
    dx, dy, dz = g.sep(d)
    horiz = g.m("SQRT", g.m("ADD", g.m("MULTIPLY", dx, dx), g.m("MULTIPLY", dy, dy)))
    sky = g.m("GREATER_THAN", dz, 0.0)
    t = g.m("DIVIDE", dz, 0.112, True)
    skycol = g.ramp(t, [(0.0, (0.80, 0.87, 0.95)), (0.12, (0.66, 0.79, 0.93)), (0.45, (0.27, 0.47, 0.85)), (1.0, (0.075, 0.20, 0.62))])
    cl = g.noise(g.mapping(d, scale=(3.2, 3.2, 42.0), loc=(0.3, 0.1, 0.0)), 1.0, 7.0, 0.62, 0.5)
    clm = g.ramp(cl.outputs["Fac"], [(0.50, (0, 0, 0)), (0.74, (1, 1, 1))])
    clsep = g.sep(clm)
    clmask = g.m("MULTIPLY", clsep[0], g.m("MULTIPLY", g.m("DIVIDE", dz, 0.018, True), 0.85))
    skycol = g.mixc(clmask, skycol, (0.93, 0.95, 0.98))
    vis = g.n("ShaderNodeVectorMath", operation="DOT_PRODUCT")
    g.link(d, vis.inputs[0])
    vis.inputs[1].default_value = tuple(Vector((-0.22, 0.965, 0.14)).normalized())
    dp = g.m("MAXIMUM", vis.outputs["Value"], 0.0)
    glow = g.m("ADD", g.m("MULTIPLY", g.m("POWER", dp, 900.0), 6.0), g.m("MULTIPLY", g.m("POWER", dp, 60.0), 0.35))
    skycol = g.mixc(g.m("MINIMUM", glow, 1.0), skycol, (1.0, 0.95, 0.86))
    sub = g.m("DIVIDE", g.m("MULTIPLY", g.m("MULTIPLY", dz, -1.0), D), g.m("MAXIMUM", horiz, 0.001))
    wcol = g.ramp(g.m("DIVIDE", sub, WATER_SPAN, True), WATER)
    camcol = g.mixc(sky, wcol, skycol)
    litcol = g.mixc(sky, (0.006, 0.025, 0.045), (0.30, 0.44, 0.66))
    col = g.mixc(lp.outputs["Is Camera Ray"], litcol, camcol)
    g.link(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    g.link(bg.outputs[0], out.inputs["Surface"])

d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "iceberg_mesh.npz"))
verts, faces = d["verts"].astype(np.float64), d["faces"]
me = bpy.data.meshes.new("Iceberg")
me.from_pydata(verts.tolist(), [], faces.tolist())
me.update()
me.shade_smooth()
ice = ice_material()
me.materials.append(ice)
berg = bpy.data.objects.new("Iceberg", me)
scene.collection.objects.link(berg)
berg.scale = (1.0, 1.0, 1.0)
berg.location = (0.9, 0.0, 0.0)

for name, loc, sc, rz in [("FarA", (96.0, 760.0, 0.0), 0.26, 1.9), ("FarB", (-153.0, 1350.0, 0.0), 0.34, 4.1), ("FarC", (232.0, 1900.0, 0.0), 0.30, 0.7)]:
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.scale = (sc * 1.25, sc, sc * 0.8)
    o.rotation_euler = (0, 0, rz)
    scene.collection.objects.link(o)

world()
sun = bpy.data.lights.new("Sun", "SUN")
sun.energy = 4.2
sun.angle = math.radians(1.2)
sun.color = (1.0, 0.97, 0.92)
so = bpy.data.objects.new("Sun", sun)
so.rotation_euler = SUN.to_track_quat("Z", "Y").to_euler()
scene.collection.objects.link(so)

camd = bpy.data.cameras.new("Cam")
camd.lens = 70
camd.sensor_fit = "VERTICAL"
camd.sensor_height = 36
camd.shift_y = -0.3
camd.clip_start = 1
camd.clip_end = 6000
co = bpy.data.objects.new("Cam", camd)
co.location = (0, -D, 0)
co.rotation_euler = (math.radians(90), 0, 0)
scene.collection.objects.link(co)
scene.camera = co

r = scene.render
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 964, 2200, PCT
r.threads_mode = "FIXED"
r.threads = 2
r.film_transparent = False
cy = scene.cycles
cy.device = "CPU"
cy.samples = SPP
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 6
cy.diffuse_bounces = 2
cy.glossy_bounces = 2
cy.transmission_bounces = 4
cy.volume_bounces = 0
cy.caustics_reflective = False
cy.caustics_refractive = False
r.image_settings.file_format = "OPEN_EXR"
r.image_settings.color_depth = "16"
r.filepath = OUT + "_beauty.exr"
print("setup", round(time.time() - t0, 1), flush=True)
bpy.ops.render.render(write_still=True)
print("beauty", round(time.time() - t0, 1), flush=True)

white = bpy.data.materials.new("Mask")
white.use_nodes = True
gm = G(white.node_tree)
mo = gm.n("ShaderNodeOutputMaterial")
gm.link(gm.emis((1, 1, 1), 1.0), mo.inputs["Surface"])
bpy.context.view_layer.material_override = white
for nm in ("FarA", "FarB", "FarC"):
    bpy.data.objects[nm].hide_render = True
scene.world = None
cy.samples = 8
cy.use_adaptive_sampling = False
cy.use_denoising = False
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "BW"
r.image_settings.color_depth = "8"
r.filepath = OUT + "_mask.png"
bpy.ops.render.render(write_still=True)
print("mask", round(time.time() - t0, 1), flush=True)
