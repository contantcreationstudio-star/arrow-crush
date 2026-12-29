"""Play Store images: one lit 3D stage per idea (Blender 5.x, Cycles). The game screens are real captures.
blender -b --factory-startup -P render_store.py -- <captures dir> <out dir> <scale %> <samples> <what: 1..8 | feature>
Always run with BLENDER_USER_RESOURCES pointing at an empty temp folder."""
import bpy, sys, os, math, json, random
from mathutils import Vector
CAP, OUT, SCALE, SAMPLES, WHAT = sys.argv[sys.argv.index("--") + 1:][:5]
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ART = json.load(open(ROOT + "/data/level_art.txt", encoding="utf8"))
SCREEN = 1.0
PW, PH = 10.8, 19.2          # one screenshot in units (100 px = 1)
random.seed(4)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FONT = bpy.data.fonts.load(ROOT + "/theme/fonts/LuckiestGuy-Regular.ttf")

def lin(h):
    h = h.lstrip("#")
    return tuple(((v / 12.92) if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1,)

_mats = {}
def mat(name, color, metal=0.0, rough=0.25, coat=0.6, emit=0.0):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    if emit:
        b.inputs["Emission Color"].default_value = lin(color); b.inputs["Emission Strength"].default_value = emit
    _mats[name] = m
    return m
GOLD = mat("gold", "#ffbe45", 1.0, 0.27, 0.2, 0.07)
GOLD_TXT = mat("goldtxt", "#ffb80f", 0.35, 0.3, 0.5, 0.2)
WHITE = mat("white", "#fbf9ff", 0.0, 0.3, 0.4, 0.12)
BLACK = mat("black", "#08070d", 0.0, 0.2, 0.8)
def plastic(c): return mat("p" + c, c, 0.0, 0.2, 1.0, 0.06)

def add(data, name, m=None, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    o = bpy.data.objects.new(name, data); sc.collection.objects.link(o)
    if m: o.data.materials.append(m)
    o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3; o.parent = parent
    return o
def empty(loc, rot=(0, 0, 0), scale=1.0):
    e = bpy.data.objects.new("grp", None); sc.collection.objects.link(e)
    e.location = loc; e.rotation_euler = rot; e.scale = (scale,) * 3
    return e

def rr(w, h, r, n=14):
    pts = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts
def slab(pts, depth, bevel, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, res=4):
    c = bpy.data.curves.new("slab", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"
    s = c.splines.new("POLY"); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (q[0], q[1], 0, 1)
    s.use_cyclic_u = True
    c.extrude = depth; c.bevel_depth = bevel; c.bevel_resolution = res; c.offset = -bevel
    return add(c, "slab", m, parent, loc, rot, scale)
def face(pts, img, parent, z, w, h, alpha=False):
    me = bpy.data.meshes.new("face"); me.from_pydata([(x, y, 0) for x, y in pts], [], [range(len(pts))])
    uv = me.uv_layers.new()
    for l in me.loops:
        x, y = pts[l.vertex_index]; uv.data[l.index].uv = (x / w + .5, y / h + .5)
    m = bpy.data.materials.new("img"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(img, check_existing=True); t.interpolation = "Cubic"
    e = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(t.outputs[0], e.inputs[0]); e.inputs[1].default_value = SCREEN
    if alpha:
        mx = nt.nodes.new("ShaderNodeMixShader"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(t.outputs[1], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
    else: nt.links.new(e.outputs[0], o.inputs[0])
    return add(me, "face", m, parent, (0, 0, z))

SW, SH = 6.7, 6.7 * 2280 / 1080
def phone(img, loc, rot=(0, 0, 0), scale=1.0):
    g = empty(loc, [math.radians(a) for a in rot], scale)
    slab(rr(SW + .62, SH + .62, 1.02), .24, .12, GOLD, g, res=6)
    slab(rr(SW + .40, SH + .40, .92), .02, .02, BLACK, g, (0, 0, .345))
    face(rr(SW, SH, .74), CAP + "/" + img, g, .40, SW, SH)
    for y, l in ((3.2, 1.3), (1.2, .8)): slab(rr(.12, l, .05), .1, .03, GOLD, g, (SW/2 + .36, y, 0))
    return g

def fillet(pts, r, n=8):
    out = [Vector(pts[0])]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        a, b, c = Vector(a), Vector(b), Vector(c); u = (a - b).normalized(); v = (c - b).normalized()
        p, q = b + u * r, b + v * r
        for i in range(n + 1):
            t = i / n; out.append((1-t)**2 * p + 2*t*(1-t) * b + t*t * q)
    return out + [Vector(pts[-1])]
def arrow(pts, color, loc, rot=(0, 0, 0), scale=1.0, r=.3, m=None):
    """Glossy game arrow: a round tube with bends and a chunky head."""
    m = m or plastic(color); g = empty(loc, [math.radians(a) for a in rot], scale)
    path = fillet([tuple(p) + (0,) if len(p) == 2 else p for p in pts], .55)
    c = bpy.data.curves.new("tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 8; c.use_fill_caps = True
    s = c.splines.new("POLY"); s.points.add(len(path) - 1)
    for p, q in zip(s.points, path): p.co = (*q, 1)
    s.use_smooth = True
    add(c, "tube", m, g)
    ball(path[0], r, m, g)
    d = (path[-1] - path[-2]).normalized(); ang = math.atan2(d.y, d.x); k = r / .3
    slab([(1.0*k, 0), (.93*k, .1*k), (-.12*k, .74*k), (-.28*k, .62*k), (-.1*k, 0), (-.28*k, -.62*k), (-.12*k, -.74*k), (.93*k, -.1*k)], .14*k, .13*k, m, g, path[-1], (0, 0, ang), res=6)
    return g
_sphere = {}
def ball(loc, r, m, parent=None, sz=1.0):
    if m.name not in _sphere:
        import bmesh
        me = bpy.data.meshes.new("ball"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1); bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        me.materials.append(m); _sphere[m.name] = me
    o = add(_sphere[m.name], "ball", None, parent, loc, (0, 0, 0), r); o.scale.y *= sz
    return o

_cube = {}
def voxel(level, loc, rot, size, depth=1.0):
    """The level's picture in glossy bricks (same cells and colours as in the game)."""
    a = ART[str(level)]; w, h = a["w"], a["h"]; g = empty(loc, [math.radians(x) for x in rot], size / max(w, h))
    for i, ch in enumerate(a["g"]):
        if ch == ".": continue
        col = a["c"][int(ch)]
        if col not in _cube:
            bpy.ops.mesh.primitive_cube_add(size=.96); o = bpy.context.object
            b = o.modifiers.new("b", "BEVEL"); b.width = .16; b.segments = 3
            o.data.materials.append(plastic("#" + col)); bpy.ops.object.shade_smooth(); bpy.ops.object.modifier_apply(modifier="b")
            _cube[col] = o.data; bpy.data.objects.remove(o)
        o = add(_cube[col], "vox", None, g, (i % w - w/2 + .5, h/2 - .5 - i // w, 0)); o.scale.z = 1.6 * depth
    for x, y, r in a["e"]:
        ball((x - w/2, h/2 - y, .8 * depth), r * .95, BLACK, g); ball((x - w/2 - r*.3, h/2 - y + r*.32, .8*depth + r*.8), r * .28, WHITE, g)
    return g
def star(loc, size, rot=(0, 0, 0)):
    p = [((1 if i % 2 == 0 else .52) * math.cos(math.radians(90 + 36*i)), (1 if i % 2 == 0 else .52) * math.sin(math.radians(90 + 36*i))) for i in range(10)]
    return slab(p, .14, .13, GOLD, None, loc, [math.radians(a) for a in rot], size, 6)
def coin(loc, size, rot):
    g = empty(loc, [math.radians(a) for a in rot], size)
    slab(rr(2, 2, .999, 20), .1, .08, GOLD, g); slab(rr(1.5, 1.5, .749, 20), .02, .02, mat("gold2", "#e08a12", 1, .3), g, (0, 0, .19))
    p = [((.5 if i % 2 == 0 else .25) * math.cos(math.radians(90 + 36*i)), (.5 if i % 2 == 0 else .25) * math.sin(math.radians(90 + 36*i))) for i in range(10)]
    slab(p, .05, .04, GOLD, g, (0, 0, .25)); return g
def balloon(loc, c, s):
    o = ball(loc, s, plastic(c)); o.scale = (s, s * 1.2, s); ball((loc[0], loc[1] - s * 1.25, loc[2]), s * .16, plastic(c))

def text(s, y, x, width, m, size=1.62, z=1.2, align="CENTER"):
    c = bpy.data.curves.new("txt", "FONT"); c.body = s; c.font = FONT; c.size = size; c.align_x = align; c.align_y = "CENTER"
    c.extrude = .1 * size; c.bevel_depth = .014 * size; c.bevel_resolution = 3; c.space_character = 1.07
    o = add(c, "txt", m, None, (x, y, z)); bpy.context.view_layer.update()
    if o.dimensions.x > width: c.size *= width / o.dimensions.x
    # A dark, wider copy behind keeps the letters readable on any colour.
    d = c.copy(); d.materials.clear(); d.extrude = .05; d.offset = .035 * size; d.bevel_depth = .01
    add(d, "txtback", mat("ink", "#1a0733", 0, .5, .2), None, (x + .02 * size, y - .05 * size, z - .2 * size))
    return o


def glow(name, c, k):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = lin(c); e.inputs[1].default_value = k
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); _mats[name] = m
    return m
def area(loc, target, size, power, color="#ffffff", size_y=None):
    l = bpy.data.lights.new("a", "AREA"); l.shape = "RECTANGLE" if size_y else "DISK"; l.size = size; l.energy = power; l.color = lin(color)[:3]
    if size_y: l.size_y = size_y
    o = add(l, "a"); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False
    return o
def spot(loc, target, angle, power, color, soft=.4):
    l = bpy.data.lights.new("s", "SPOT"); l.spot_size = math.radians(angle); l.spot_blend = .5; l.energy = power; l.color = lin(color)[:3]; l.shadow_soft_size = soft
    o = add(l, "s"); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
def point(loc, power, color, r=.3):
    l = bpy.data.lights.new("p", "POINT"); l.energy = power; l.color = lin(color)[:3]; l.shadow_soft_size = r; o = add(l, "p"); o.location = loc; o.visible_camera = False

def arch(w, top, bottom=-14, n=40, cx=0):
    r = w / 2; cy_ = top - r
    return [(cx - r, bottom)] + [(cx - r * math.cos(math.pi * i / n), cy_ + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(cx + r, bottom)]
def tube(pts, r, m, z, closed=False):
    c = bpy.data.curves.new("tube", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 6
    s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = closed; s.use_smooth = True
    for p, q in zip(s.points, pts): p.co = (q[0], q[1], z, 1)
    add(c, "tube", m)
def arch_wall(w, top, z, m, half=22, cx=0):
    """A wall with an arched opening, edged in gold."""
    c = bpy.data.curves.new("wall", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"; c.extrude = .35
    for pts in ([(-half, -14), (half, -14), (half, 26), (-half, 26)], [(x, y + (.01 if y == -14 else 0)) for x, y in arch(w, top, cx=cx)]):
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, pts): p.co = (*q, 0, 1)
    add(c, "wall", m, None, (0, 0, z)); tube(arch(w, top, cx=cx), .13, GOLD, z + .38)
def disc(x, y, z, r, h, m):
    """A flat round step standing on the floor (top at y)."""
    o = slab(rr(r * 2, r * 2, r * .999, 40), h / 2, .06, m, None, (x, y - h / 2, z), (math.radians(-90), 0, 0)); return o
def hoop(x, y, z, r, th, m):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=th, major_segments=160, minor_segments=14, location=(x, y, z), rotation=(math.radians(90), 0, 0))
    bpy.context.object.data.materials.append(m); bpy.ops.object.shade_smooth()

FLOOR = -8.75
def stage(base, dark, neon, rim_l, rim_r, cx=0, w=10.1, top=5.75, ped=4.6, left=True):
    """Two arched walls with hidden neon between them, a mirror floor, a lit podium, haze."""
    m1 = mat("w1", base, 0, .7, 0); m2 = mat("w2", dark, 0, .5, .2); fl = mat("floor", dark, .25, .12, 1.0)
    arch_wall(w, top, -3.2, m1, cx=cx); arch_wall(w * .84, top - .75, -6.4, m2, cx=cx)
    bpy.ops.mesh.primitive_plane_add(size=80, location=(cx, 0, -10.5)); bpy.context.object.data.materials.append(mat("w3", base, 0, .6, .1))
    bpy.ops.mesh.primitive_plane_add(size=90, location=(cx, FLOOR, 0), rotation=(math.radians(-90), 0, 0)); bpy.context.object.data.materials.append(fl)
    n = glow("neon", neon, 9.0)
    tube(arch(w + .7, top + .35, cx=cx), .11, n, -4.0); tube(arch(w * .84 + .7, top - .4, cx=cx), .11, n, -7.2)
    disc(cx, FLOOR + .75, .6, ped, .7, mat("ped", base, 0, .25, 1.0)); hoop(cx, FLOOR + .72, .6, ped, .07, GOLD); hoop(cx, FLOOR + .06, .6, ped + .16, .07, n)
    # Light: big warm key, soft fill, two strong coloured rims from behind, beams through the haze.
    area((cx - 7, 9, 17), (cx, -3, 2), 6, 950, "#fff0dc"); area((cx + 9, 1, 15), (cx, -3, 2), 7, 300, "#dfe6ff")
    area((cx, 3, 34), (cx, -3, 3), 15, 2300, "#fff6ea"); area((cx, -7, 15), (cx, -6, 3), 7, 260, "#ffffff")   # what the gold and the props in front reflect
    area((cx, 9.5, 9), (cx, 7.2, 1), 9, 430, "#ffffff", 2.5)
    if left: area((cx - 9.5, 1, -1.5), (cx, -2, 1), 2.2, 1900, rim_l, 12)
    area((cx + 9.5, 1, -1.5), (cx, -2, 1), 2.2, 1900, rim_r, 12)
    for dx in (-5, 5): spot((cx + dx, 17, -8.6), (cx - dx * .35, -10, -8.6), 17, 30000, neon)
    for dx in (-1, 1): spot((cx + dx * 8.5, 13, -1.7), (cx - dx * 2.5, -9, -1.7), 13, 30000, rim_l if dx < 0 else rim_r, .25)
    area((cx, -4, -8), (cx, 0, -10.5), 5, 500, neon)
    v = bpy.data.materials.new("haze"); v.use_nodes = True; nt = v.node_tree; nt.nodes.clear()
    vs = nt.nodes.new("ShaderNodeVolumeScatter"); vs.inputs["Density"].default_value = .02; vs.inputs["Anisotropy"].default_value = .3
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(vs.outputs[0], o.inputs["Volume"])
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, 3, -5.7)); bpy.context.object.scale = (60, 40, 9.4); bpy.context.object.data.materials.append(v)
    for i in range(40):   # gold dust in the air behind the phone, out of focus
        ball((cx + random.uniform(-6, 6), random.uniform(-7, 5.4), random.uniform(-9, -2.2)), random.uniform(.03, .085), glow("dust", "#ffd98a", 6))

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree
hd = [os.path.join(d, f) for d, _, fs in os.walk(bpy.utils.system_resource("DATAFILES")) for f in fs if f == "studio.exr"]
if hd:
    e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(hd[0]); nt.links.new(e.outputs[0], nt.nodes["Background"].inputs[0])
nt.nodes["Background"].inputs[1].default_value = .4

sc.render.engine = "CYCLES"; cy = sc.cycles; cy.samples = int(SAMPLES); cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 7; cy.volume_bounces = 0; cy.sample_clamp_indirect = 4
pr = bpy.context.preferences.addons["cycles"].preferences
for t in ("OPTIX", "CUDA"):
    try:
        pr.compute_device_type = t; pr.get_devices()
        for d in pr.devices: d.use = d.type == t
        cy.device = "GPU"; break
    except Exception as ex: print(t, ex)
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.render.resolution_percentage = int(SCALE)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam

def shoot(name, wpx, hpx, uh, dist=46.0, rise=3.0):
    """Straight-on lens from a little above (shifted, so uprights stay upright), focus on the phone."""
    c = cam.data; c.clip_end = 300; uw = uh * wpx / hpx; big = max(uw, uh)
    c.sensor_fit = "AUTO"; c.sensor_width = 36; c.lens = 36 * dist / big
    cam.location = (0, rise, dist); c.shift_y = -rise / big
    c.dof.use_dof = True; c.dof.focus_distance = dist - 2.4; c.dof.aperture_fstop = c.lens / 1000 / .55
    sc.render.resolution_x = wpx; sc.render.resolution_y = hpx
    sc.render.filepath = OUT + "/" + name; bpy.ops.render.render(write_still=True); print("DONE", name, flush=True)

R, G_, B, Y, P, T, O, K = "#ef2f4b", "#19b765", "#2583f5", "#ffc021", "#8b45f0", "#12b5c9", "#ff8a1f", "#ff5fb4"
L = [(0, 0), (0, 1.7), (1.9, 1.7)]; S_ = [(0, 0), (1.5, 0), (1.5, 1.6), (3.1, 1.6)]; I = [(0, 0), (2.3, 0)]; U = [(0, 0), (0, -1.8), (1.6, -1.8), (1.6, 0)]
TOP = FLOOR + .75            # the podium's top
def titles(a, b, s1=1.75, s2=1.95):
    text(a, 8.2, 0, 9.3, WHITE, s1, 1.0); text(b, 6.45, 0, 9.3, GOLD_TXT, s2, 1.0)
def stand(img, x=0, scale=.86, rot=(0, 8, 0), z=0): return phone(img, (x, TOP + (SH + .62) / 2 * scale, z), rot, scale)
def confetti(n, x, y, z, cs=(R, G_, B, Y, P, K)):
    for i in range(n):
        side = random.choice((-1, 1)) * random.uniform(3.0, 5.4)   # beside the phone, not over its buttons
        slab(rr(.34, .2, .04), .015, .01, plastic(cs[i % len(cs)]), None, (side, random.uniform(*y), random.uniform(*z)), [random.uniform(0, 6) for _ in "abc"], random.uniform(.7, 1.3), 1)
def card(level, loc, rot, size, frame):
    """A map tile come to life: the picture in bricks on a white card."""
    g = empty(loc, [math.radians(a) for a in rot], size)
    slab(rr(2.5, 2.6, .42), .1, .07, plastic(frame), g); slab(rr(2.1, 2.2, .3), .03, .03, mat("card", "#f7f3ff", 0, .35, .5), g, (0, 0, .17))
    v = voxel(level, (0, 0, .28), (0, 0, 0), 1.75, .8); v.parent = g
def lathe(profile, m, loc, scale):
    import bmesh
    me = bpy.data.meshes.new("lathe"); bm = bmesh.new(); vs = [bm.verts.new((x, y, 0)) for x, y in profile]
    es = [bm.edges.new(p) for p in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, axis=(0, 1, 0), cent=(0, 0, 0), dvec=(0, 0, 0), angle=math.tau, steps=72, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = add(me, "lathe", m, None, loc, (0, 0, 0), scale); s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 2; return o
def trophy(loc, k):
    lathe([(.001, 0), (.95, 0), (.95, .22), (.6, .34), (.24, .55), (.2, 1.1), (.42, 1.35), (.95, 1.75), (1.22, 2.5), (1.3, 3.3), (1.36, 3.4), (1.28, 3.46), (1.16, 3.35), (1.05, 2.5), (.001, 1.75)], GOLD, loc, k)
    for sgn in (-1, 1):
        c = bpy.data.curves.new("h", "CURVE"); c.dimensions = "3D"; c.bevel_depth = .11 * k; c.bevel_resolution = 8
        s = c.splines.new("BEZIER"); s.bezier_points.add(3)
        for p, q in zip(s.bezier_points, ((1.24, 3.1), (1.95, 3.0), (1.8, 2.2), (1.0, 1.8))):
            p.co = (loc[0] + sgn * q[0] * k, loc[1] + q[1] * k, loc[2]); p.handle_left_type = p.handle_right_type = "AUTO"
        add(c, "h", GOLD)
    st = star((loc[0], loc[1] + 2.65 * k, loc[2] + 1.22 * k), .5 * k, (-8, 0, 0)); st.data.materials.clear(); st.data.materials.append(WHITE)

if WHAT == "1":      # the picture walks out of the phone
    stage("#4a17b0", "#1c0a5c", "#b14dff", "#4d7dff", "#ff4fd8")
    titles("ARROWS THAT", "DRAW PICTURES!"); stand("owl_1.png", .75, .85, (0, -9, 0))
    voxel(225, (-2.55, TOP + 1.95, 4.0), (0, 14, 0), 3.7, 2.2)
    arrow(S_, R, (-5.0, -1.6, 2.4), (10, 24, 24), .72); arrow(L, Y, (-4.7, 1.7, 1.6), (0, 24, 12), .72); arrow(I, B, (2.9, 3.4, 2.6), (0, -30, 24), .8); arrow(U, G_, (3.4, -4.6, 3.4), (-8, -24, -10), .8)
elif WHAT == "2":    # two arrows meet in front of the phone
    stage("#a0125c", "#3d0633", "#ff7a2e", "#ff3d6e", "#ffb03d")
    titles("TAP & CRUSH", "SAME COLOURS!"); stand("bomb_t3_2.png", 0, .86, (0, 0, 0))
    c = (0, -5.9, 4.0)
    arrow([(0, 0), (3.0, 0)], B, (-4.75, -6.5, 4.0), (0, 22, 9), 1.15, .42); arrow([(0, 0), (3.0, 0)], B, (4.75, -5.2, 4.0), (0, -22, 189), 1.15, .42)
    sp = [((1.0 if i % 2 == 0 else .45) * math.cos(i * math.pi / 11), (1.0 if i % 2 == 0 else .45) * math.sin(i * math.pi / 11)) for i in range(22)]
    slab(sp, .08, .05, plastic("#ff3a6b"), None, (c[0], c[1], 3.6), (0, 0, .1), 1.75); slab(sp, .1, .05, plastic(Y), None, (c[0], c[1], 4.0), (0, 0, .25), 1.2); slab(sp, .1, .05, glow("hot", "#fff4c8", 1.6), None, (c[0], c[1], 4.4), (0, 0, .1), .68)
    point((0, -5.9, 5.6), 420, "#ffb35c", .5)
    for i in range(70):
        a = random.uniform(0, math.tau); d = random.uniform(1.5, 5.0) ** 1.0
        slab([(-.5, -.3), (.5, -.2), (.1, .5)], .1, .06, plastic(random.choice((B, "#7fc0ff", B, Y))), None, (c[0] + d * math.cos(a), c[1] + d * math.sin(a) * .62, 4 + random.uniform(-1, 3.5)), [random.uniform(0, 6) for _ in "abc"], random.uniform(.12, .4), 2)
    balloon((-4.3, 3.4, 1.4), R, .75); balloon((4.35, 2.6, 1.8), P, .9); balloon((4.6, 4.6, -.6), Y, .5); balloon((-4.6, .7, .2), T, .5)
elif WHAT == "3":    # the prize
    stage("#1550c4", "#071c5e", "#38c6ff", "#3d8bff", "#c04dff")
    titles("WIN A PICTURE", "EVERY LEVEL!"); stand("pizza_win.png", -.75, .85, (0, 9, 0))
    voxel(282, (2.6, TOP + 2.0, 4.0), (0, -16, 0), 3.9, 2.4)
    for x, y, s_, z in ((-4.55, 3.6, .85, 2), (4.25, 2.5, 1.05, 1.6), (4.55, 4.7, .5, 0), (-4.6, -3.4, .55, 2.6)): star((x, y, z), s_, (6, 20 if x < 0 else -24, 14 if x < 0 else -14))
    star((-3.1, TOP + 1.0, 4.4), 1.0, (-6, 14, 8)); confetti(60, (-5.4, 5.4), (-6, 5.2), (1.6, 6))
elif WHAT == "4":    # map tiles fly out of the phone
    stage("#067a58", "#02352f", "#3dffb0", "#2fe0c0", "#ffd24d")
    titles("FILL YOUR", "PICTURE MAP!"); stand("map_2.png", 0, .85, (0, 0, 0))
    for lv, x, y, z, ry, rz, s_, f in ((6, -3.9, 3.3, 1.2, 28, 14, .78, R), (18, 3.85, 2.9, 1.6, -28, -12, .86, G_), (15, -3.85, -.5, 2.4, 26, -8, .9, K), (3, 3.85, -1.0, 2.8, -26, 9, .92, B),
                                       (225, -3.35, -5.0, 4.2, 20, 9, 1.05, P), (282, 3.3, -5.4, 4.4, -20, -9, 1.1, O)): card(lv, (x, y, z), (4, ry, rz), s_, f)
elif WHAT == "5":    # five modes, held like a hand of cards
    stage("#2b2a8f", "#0b0a38", "#6d7bff", "#ffb84d", "#7a5cff")
    titles("GO DARK!", "5 SCREEN MODES")
    for i, n in enumerate(("m_light", "m_cream", "m_dark", "lotus", "m_midnight")):
        k = (0, 1, 2, 3, 4)[i] - 2; a = math.radians(-10.5 * k); r = 9.6
        phone(n + "_1.png", (r * -math.sin(a) * .98, -11.1 + r * math.cos(a), 2.2 - abs(k) * 1.15), (0, 0, -10.5 * k), .6 if k == 0 else .56)
    voxel(13, (-2.75, TOP + 1.25, 4.6), (0, 16, 0), 2.5, 1.6); voxel(80, (2.75, TOP + 1.25, 4.6), (0, -16, 0), 2.5, 1.6); point((-3.6, -6.2, 7.5), 160, "#ffc861"); point((3.6, -6.2, 7.5), 130, "#8fa8ff")
elif WHAT == "6":    # the same level, thin and bold, over a real slider
    stage("#a5122f", "#3a0418", "#ff5a4d", "#ff9d3d", "#ff3d8b")
    titles("THIN OR BOLD?", "YOU CHOOSE!")
    phone("thin_1.png", (-2.5, .2, .2), (0, 9, 0), .62); phone("bold_1.png", (2.5, .2, .2), (0, -9, 0), .62)
    slab(rr(8.4, .62, .3), .12, .08, mat("track", "#2a0713", 0, .3, 1), None, (0, -6.75, 4.0)); slab(rr(6.2, .4, .19), .1, .06, glow("fill", "#27e07a", 1.0), None, (-1.0, -6.75, 4.16))
    ball((2.1, -6.75, 4.4), .72, WHITE); hoop(2.1, -6.75, 4.4, .74, .05, GOLD); bpy.context.object.rotation_euler = (0, 0, 0)
    arrow([(0, 0), (1.5, 0)], T, (-4.2, -5.5, 4.2), (0, 14, 0), .95, .11); arrow([(0, 0), (1.5, 0)], Y, (-1.4, -5.45, 4.2), (0, 0, 0), .95, .26); arrow([(0, 0), (1.5, 0)], R, (1.6, -5.35, 4.2), (0, -12, 0), .9, .5)
elif WHAT == "7":    # worlds on their own little podiums
    stage("#3b1fb5", "#120a52", "#5ea2ff", "#ff5fb4", "#38c6ff")
    titles("25 WORLDS", "500 LEVELS"); stand("home.png", 0, .82, (0, 0, 0), -.6)
    for n, x, y, z, s_, c in ((13, -3.0, TOP + .3, 3.4, 2.9, K), (25, 3.0, TOP + .3, 3.4, 3.0, P), (12, -4.0, -3.6, .8, 2.5, T), (4, 4.0, -3.6, .8, 2.5, O), (10, 4.0, .6, .2, 2.5, B), (2, -4.0, .6, .2, 2.5, R)):
        disc(x, y + .02, z, s_ * .42, .34, plastic(c)); hoop(x, y, z, s_ * .42, .045, GOLD)
        g = empty((x, y + s_ * .53, z), (0, 0, 0)); h = s_ / 2; face([(-h, -h * 1.1), (h, -h * 1.1), (h, h * 1.1), (-h, h * 1.1)], ROOT + "/icons/fx/world_%02d.png" % n, g, 0, s_, s_ * 1.1, True)
elif WHAT == "8":    # come back every day
    stage("#b35409", "#421402", "#ffb23d", "#ffcf5a", "#ff5a3d")
    titles("A NEW MAZE", "EVERY DAY!"); stand("daily.png", .7, .85, (0, -8, 0))
    trophy((-2.55, TOP, 3.9), 1.0)
    for i in range(6): coin((2.9 + .05 * (i % 3), TOP + .2 + i * .3, 3.6 + .06 * (i % 2)), .8, (-88, 0, 0))
    coin((1.35, TOP + .8, 4.6), .75, (-12, -14, 12))
    for x, y, z, s_, r in ((-4.1, 3.6, 1.4, .8, (14, 34, 10)), (4.3, 3.0, 1.8, .8, (20, -36, 0)), (-4.0, .4, 2.6, .65, (-24, 30, 0)), (4.3, -.8, 3.0, .7, (-18, -40, 0)), (-3.4, 1.9, 3.8, .45, (40, 20, 0)), (4.0, -3.4, 3.6, .5, (30, 26, 0))): coin((x, y, z), s_, r)
if WHAT in "12345678":
    names = ["Pictures", "Crush", "Win", "Album", "Modes", "Thickness", "Worlds", "Daily"]
    shoot("phone_%02d-%s_1080x1920.png" % (int(WHAT), names[int(WHAT) - 1]), 1080, 1920, PH)
else:
    FLOOR = -4.6; TOP = -4.6 + .75
    stage("#4a17b0", "#1c0a5c", "#ff4fd8", "#4d7dff", "#ff7ad9", cx=5.0, w=9.6, top=4.55, ped=4.6, left=False)
    area((-8, 6, 13), (-5, 0, 0), 6, 1300, "#fff0dc"); area((-14, -3, 4), (-6, 0, 0), 5, 500, "#8f6bff"); spot((-9, 9, -1.7), (-3, -7, -1.7), 16, 24000, "#ff4fd8")
    text("ARROW", 2.55, -5.0, 9.0, WHITE, 3.6); text("CRUSH", -.35, -5.0, 9.0, GOLD_TXT, 3.6); text("500 PICTURE PUZZLES", -2.8, -5.0, 9.2, WHITE, 1.3)
    phone("map_2.png", (7.9, -.35, -1.2), (0, -14, -9), .52); phone("pizza_win.png", (2.2, -.35, -1.2), (0, 14, 9), .52); phone("owl_1.png", (5.05, .35, 1.0), (0, 0, 0), .585)
    voxel(225, (1.75, -2.5, 4.0), (0, 14, 0), 3.0, 2.2); voxel(18, (8.35, -2.75, 4.0), (0, -18, 0), 2.7, 2.2)
    star((9.5, 3.7, 1.6), .6, (0, -20, -16)); star((-9.5, 3.95, 1), .45, (0, 20, 14)); star((.35, 3.9, 1), .5, (0, 20, 14))
    arrow(I, R, (-9.6, -4.05, 1.2), (0, 14, 4), .72); arrow(I, G_, (-6.4, -4.05, 1.2), (0, 14, 4), .72); arrow(I, B, (-3.2, -4.05, 1.2), (0, 14, 4), .72)
    shoot("feature_graphic_2048x1000.png", 2048, 1000, 10.0, 46, 1.6)
