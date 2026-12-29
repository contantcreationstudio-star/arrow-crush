"""Builds one floating-island world as a light low-poly model.
  blender -b --factory-startup -P make_island.py -- meadow|bay|jungle OUTDIR
ALWAYS set BLENDER_USER_RESOURCES to an empty temp folder first: with factory settings Blender
thinks no add-on is enabled and deletes the user's shared add-on libraries (Chitra's uharfbuzz).
Writes OUTDIR/<name>.glb and a check render OUTDIR/<name>.png.
Object names tell the game what to do:  s07_tree = wakes up at level 7 of the world,
spin_ = turns, bob_ = floats up and down.  Things without a prefix are always there."""
import os, sys
if not os.environ.get("BLENDER_USER_RESOURCES"): sys.exit("Set BLENDER_USER_RESOURCES to a temp folder first (see top of file)")
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
NAME, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
R = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
COL = bpy.context.scene.collection
TAU = math.tau
_m = {}

def lin(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]

def mat(h, glow=0.0, alpha=1.0, rough=.75):
    k = (h, glow, alpha)
    if k in _m: return _m[k]
    m = bpy.data.materials.new(h + ('g' if glow else '')); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(h), 1); b.inputs['Roughness'].default_value = rough
    if glow:
        b.inputs['Emission Color'].default_value = (*lin(h), 1); b.inputs['Emission Strength'].default_value = glow
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
    _m[k] = m; return m

class Part:
    """Collects simple shapes into one mesh object."""
    def __init__(s, name, at=(0, 0, 0), rot=0.0, scale=1.0):
        s.name, s.bm, s.mats = name, bmesh.new(), []
        s.world = Matrix.Translation(at) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(scale, 4)
    def _paint(s, verts, m, smooth):
        if m not in s.mats: s.mats.append(m)
        i = s.mats.index(m)
        for f in {f for v in verts for f in v.link_faces}: f.material_index = i; f.smooth = smooth
        return verts
    def _tf(s, at, rot, sc):
        sc = (sc,) * 3 if isinstance(sc, (int, float)) else sc
        e = Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
        return Matrix.Translation(at) @ e @ Matrix.Diagonal((*sc, 1))
    def ball(s, at, r, m, sub=2, rot=(0, 0, 0), smooth=True):
        return s._paint(bmesh.ops.create_icosphere(s.bm, subdivisions=sub, radius=1, matrix=s._tf(at, rot, r))['verts'], m, smooth)
    def cone(s, at, r1, r2, h, m, n=12, rot=(0, 0, 0), smooth=False, sc=1):
        """Base centre at `at`, growing along its own up axis."""
        M = s._tf(at, rot, sc) @ Matrix.Translation((0, 0, h / 2))
        return s._paint(bmesh.ops.create_cone(s.bm, cap_ends=True, segments=n, radius1=r1, radius2=r2, depth=h, matrix=M)['verts'], m, smooth)
    def box(s, at, size, m, rot=(0, 0, 0)):
        return s._paint(bmesh.ops.create_cube(s.bm, size=1, matrix=s._tf(at, rot, size))['verts'], m, False)
    def tube(s, pts, radii, m, n=8, bands=None):
        rings = []
        for i, p in enumerate(pts):
            p = Vector(p); d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            a = d.cross(Vector((0, 0, 1)));  a = a.normalized() if a.length > .01 else Vector((1, 0, 0))
            b = a.cross(d).normalized()
            rings.append([s.bm.verts.new(p + (a * math.cos(TAU * k / n) + b * math.sin(TAU * k / n)) * radii[i]) for k in range(n)])
        for i in range(len(rings) - 1):
            mm = bands[i % len(bands)] if bands else m
            if mm not in s.mats: s.mats.append(mm)
            for k in range(n):
                f = s.bm.faces.new((rings[i][k], rings[i][(k + 1) % n], rings[i + 1][(k + 1) % n], rings[i + 1][k]))
                f.smooth = True; f.material_index = s.mats.index(mm)
    def leaf(s, at, yaw, length, width, droop, m, lift=.35, seg=5):
        """A folded, drooping leaf (palms, bananas)."""
        if m not in s.mats: s.mats.append(m)
        d = Vector((math.cos(yaw), math.sin(yaw), 0)); side = Vector((-d.y, d.x, 0)); prev = None
        for i in range(seg + 1):
            t = i / seg; c = Vector(at) + d * length * t + Vector((0, 0, lift * length * t - droop * length * t * t))
            w = width * math.sin(math.pi * min(.12 + t * .88, 1)) ** .7 if i < seg else 0.01
            row = [s.bm.verts.new(c - side * w - Vector((0, 0, w * .45))), s.bm.verts.new(c), s.bm.verts.new(c + side * w - Vector((0, 0, w * .45)))]
            if prev:
                for k in (0, 1):
                    f = s.bm.faces.new((prev[k], prev[k + 1], row[k + 1], row[k])); f.material_index = s.mats.index(m)
            prev = row
    def done(s, bevel=0.0):
        bmesh.ops.recalc_face_normals(s.bm, faces=s.bm.faces)
        me = bpy.data.meshes.new(s.name); s.bm.to_mesh(me); s.bm.free()
        for m in s.mats: me.materials.append(m)
        o = bpy.data.objects.new(s.name, me); o.matrix_world = s.world; COL.objects.link(o)
        if bevel:
            b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = .7
        return o

def ground(rings, seed, n=36, wob=.09):
    """The floating rock: rings of (height, radius, colour of the band above it), top first."""
    rr = random.Random(seed); ph = [rr.uniform(0, TAU) for _ in range(3)]
    p = Part('island'); rows = []
    for i, (z, r, _) in enumerate(rings):
        row = []
        for k in range(n):
            a = TAU * k / n
            w = 1 + wob * (math.sin(a * 2 + ph[0]) * .5 + math.sin(a * 3 + ph[1]) * .5 + math.sin(a * 5 + ph[2]) * .3)
            j = rr.uniform(-.10, .10) if i > 2 else 0
            row.append(p.bm.verts.new((math.cos(a) * r * (w + j), math.sin(a) * r * (w + j), z + (rr.uniform(-.14, .14) if i > 2 else 0))))
        rows.append(row)
    def face(vs, c):
        m = mat(c)
        if m not in p.mats: p.mats.append(m)
        f = p.bm.faces.new(vs); f.material_index = p.mats.index(m)
    face(rows[0], rings[0][2])
    for i in range(1, len(rows)):
        for k in range(n): face((rows[i - 1][k], rows[i][k], rows[i][(k + 1) % n], rows[i - 1][(k + 1) % n]), rings[i][2])
    face(rows[-1], rings[-1][2])
    return p.done()

def rocks(cols, k=6):
    for i in range(k):
        a = TAU * i / k + .4; p = Part('bob_rock%d' % i, (math.cos(a) * R.uniform(2.3, 3.3), math.sin(a) * R.uniform(2.3, 3.3), R.uniform(-2.6, -1.4)))
        s = R.uniform(.12, .3); p.ball((0, 0, 0), (s, s * .8, s * 1.2), mat(cols[i % len(cols)]), 1, smooth=False); p.done()

def clouds(seed=1):
    rr = random.Random(seed)
    for i, (a, d, z, s) in enumerate([(3.6, 3.7, -1.0, .62), (5.9, 3.9, -.7, .7), (1.2, 3.9, -.9, .6), (4.8, 3.3, -2.3, .5)]):
        p = Part('bob_cloud%d' % i, (math.cos(a) * d, math.sin(a) * d, z), 0, s)
        for x, y, h, r in ((-.75, 0, 0, .45), (-.2, .1, .2, .62), (.45, 0, .1, .52), (.95, .05, -.05, .34)): p.ball((x, y, h), (r, r * .85, r * .8), mat('#ffffff'), 2)
        p.done()

def fall(at, yaw, h, w, stage, c='#7dd3fc'):
    p = Part(stage + 'waterfall', at, yaw)
    p.box((-.35, 0, .02), (.8, w, .06), mat(c, .15)); p.box((.09, 0, -h / 2 + .05), (.1, w, h), mat(c, .15))
    for i in range(3): p.box((.15, w * (i - 1) * .3, -h * (.3 + .17 * i)), (.03, w * .1, h * .42), mat('#f0f9ff', .4))
    for i in range(5): p.ball((.1 + R.uniform(-.1, .15), R.uniform(-w / 2, w / 2), -h), R.uniform(.09, .17), mat('#f0f9ff', .2), 1)
    p.done()

def puffy(name, at, s=1.0, c=('#4caf3a', '#6bcb45', '#8ddc55')):
    p = Part(name, at, R.uniform(0, 6), s); p.cone((0, 0, -.05), .11, .07, .55, mat('#8a5a34'), 7)
    p.ball((0, 0, .85), (.46, .46, .44), mat(c[0])); p.ball((.2, .1, 1.1), .32, mat(c[1])); p.ball((-.18, -.1, 1.18), .3, mat(c[2])); p.done()

def palm(name, at, h=1.5, lean=.4, yaw=0.0, c=('#2fa84f', '#43c463'), s=1.0):
    p = Part(name, at, yaw, s); pts = [(lean * (i / 7) ** 1.7, 0, h * i / 7) for i in range(8)]
    p.tube(pts, [.12 - .008 * i for i in range(8)], mat('#a9743f'), 7, [mat('#a9743f'), mat('#c08a4f')])
    for i in range(8): p.leaf(pts[-1], TAU * i / 8 + .2, .95, .17, .85 + .12 * (i % 2), mat(c[i % 2]))
    for i in range(3): p.ball((pts[-1][0] + .11 * math.cos(i * 2.1), .11 * math.sin(i * 2.1), h - .1), .085, mat('#7a4a26'), 1)
    p.done()

def meadow():
    ground([(0, 2.95, '#7ed957'), (-.1, 3.08, '#7ed957'), (-.34, 3.02, '#5cbf3f'), (-.4, 2.82, '#b9814f'), (-1.0, 2.5, '#a86f42'), (-1.7, 1.8, '#8f5b38'), (-2.4, 1.05, '#774a30'), (-3.1, .25, '#5f3a28')], 3)
    p = Part('hill', (-.75, .9, 0)); p.ball((0, 0, -.1), (1.35, 1.2, .72), mat('#93e265'), 3); p.done()
    p = Part('path')
    for i in range(11):
        t = i / 10; p.cone((.2 + 1.0 * math.sin(t * 3.2) - .5 * t, -2.35 + 2.5 * t, -.012 + .004 * (i % 3)), .24 - .06 * t, .22 - .06 * t, .05, mat('#f3d9a0'), 9)
    p.done()
    # windmill
    p = Part('s09_mill', (-.75, .9, .55)); p.cone((0, 0, 0), .58, .4, 1.35, mat('#fff7e8'), 10); p.cone((0, 0, 1.33), .52, .03, .55, mat('#e8504a'), 10)
    p.cone((0, 0, 0), .63, .6, .14, mat('#c9b79c'), 10); p.box((.05, -.55, .3), (.26, .1, .52), mat('#8a5a34')); p.ball((.05, -.46, .95), (.13, .06, .13), mat('#ffd86b', 1.2), 1); p.done(.02)
    p = Part('spin_s12_blades', (-.75, .32, 1.72)); p.cone((0, .1, 0), .09, .09, .22, mat('#8a5a34'), 8, (math.pi / 2, 0, 0))
    for i in range(4):
        a = i * TAU / 4 + .4; d = Vector((math.cos(a), 0, math.sin(a)))
        p.box(d * .55, (1.0, .04, .05), mat('#8a5a34'), (0, -a, 0)); p.box(d * .66 + Vector((-d.z, 0, d.x)) * .12, (.74, .025, .24), mat('#fffdf5'), (0, -a, 0))
    p.done()
    fall((2.86, -.75, 0), -.25, 1.7, .5, 's07_'); p = Part('s06_pond', (1.75, -.45, .0)); p.cone((0, 0, 0), .95, .93, .05, mat('#fff1c9'), 20, sc=(1, .72, 1)); p.cone((0, 0, .02), .84, .84, .05, mat('#5cc8f5', .12), 20, sc=(1, .7, 1))
    for x, y in ((.2, .2), (-.35, -.1)): p.cone((x, y, .07), .13, .13, .015, mat('#4caf3a'), 8)
    p.ball((.2, .2, .13), .055, mat('#ff8fc0'), 1); p.done()
    for i, (x, y, s) in enumerate([(-2.2, .3, .95), (-2.0, 1.45, 1.1), (.75, 1.95, 1.15), (1.65, 1.5, .95), (2.35, .7, .8), (-2.25, -.75, .75), (.1, 2.35, .85)]): puffy('s%02d_tree%d' % (1 + i, i), (x, y, 0), s)
    # target
    p = Part('s15_target', (-1.35, -1.35, 0), .35)
    for x in (-.28, .28): p.cone((x, .1, 0), .045, .035, .95, mat('#a9743f'), 6, (.12, 0, 0))
    for i, c in enumerate(('#ffffff', '#ef4444', '#ffffff', '#ef4444', '#fbbf24')): p.cone((0, -.02 - .028 * i, .78), .5 - .1 * i, .5 - .1 * i, .06, mat(c), 20, (math.pi / 2, 0, 0))
    p.cone((.05, -.75, .85), .022, .022, .7, mat('#8a5a34'), 6, (-math.pi / 2, 0, 0)); p.box((.05, -.72, .85), (.16, .18, .02), mat('#3b82f6')); p.box((.05, -.72, .85), (.02, .18, .16), mat('#3b82f6')); p.done()
    for i, (x, y, r) in enumerate([(.95, .55, .5), (.35, .95, 2.4)]):
        p = Part('s%02d_sheep%d' % (11 + i * 3, i), (x, y, 0), r, .85)
        for d in ((0, 0, .32), (.16, .06, .36), (-.16, -.05, .35), (0, .1, .45), (0, -.12, .4)): p.ball(d, .19, mat('#ffffff'), 1)
        p.ball((.36, 0, .42), (.13, .1, .12), mat('#4b3b46'), 1)
        for a in (-1, 1):
            for b in (-1, 1): p.cone((a * .14, b * .09, 0), .035, .035, .22, mat('#4b3b46'), 5)
        p.done()
    p = Part('s04_flowers')
    for i in range(34):
        a, d = R.uniform(0, TAU), R.uniform(1.5, 2.75); x, y = math.cos(a) * d, math.sin(a) * d
        if (x - 1.75) ** 2 + (y + .45) ** 2 < 1.1: continue
        p.cone((x, y, 0), .014, .014, .16, mat('#3f9b34'), 4); p.ball((x, y, .19), (.075, .075, .05), mat(R.choice(('#ff6fa8', '#ffd23f', '#ffffff', '#a78bfa', '#ff8a4c'))), 1)
    p.done()
    p = Part('s10_fence')
    for i in range(9):
        a = 3.75 + i * .13; x, y = math.cos(a) * 2.72, math.sin(a) * 2.72
        p.box((x, y, .16), (.07, .07, .36), mat('#fff7e8'), (0, 0, a))
        if i < 8:
            b = a + .065
            for z in (.13, .26): p.box((math.cos(b) * 2.71, math.sin(b) * 2.71, z), (.03, .36, .05), mat('#fff7e8'), (0, 0, b))
    p.done(); rocks(('#a86f42', '#7ed957')); clouds()

def bay():
    ground([(-.12, 3.0, '#38c6ea'), (-.16, 3.1, '#7fe3f5'), (-.36, 3.05, '#2aa9d8'), (-.42, 2.85, '#e9c98d'), (-1.0, 2.5, '#d6ac6d'), (-1.7, 1.8, '#b98a55'), (-2.4, 1.05, '#96694a'), (-3.1, .25, '#75503f')], 5)
    p = Part('beach'); p.cone((-.3, .55, -.13), 1.98, 1.9, .05, mat('#c9f6fb', .1), 26, sc=(1.05, .92, 1)); p.ball((-.3, .55, -.12), (1.85, 1.6, .36), mat('#ffe2a3'), 3); p.ball((-.75, 1.0, .0), (.95, .8, .48), mat('#86d86a'), 3); p.done()
    # lighthouse
    p = Part('s09_lighthouse', (-.8, 1.0, .4))
    p.cone((0, 0, -.1), .62, .55, .24, mat('#b8a99a'), 12); rs = [.45, .41, .37, .33, .29, .26]
    for i in range(5): p.cone((0, 0, .12 + i * .38), rs[i], rs[i + 1], .385, mat('#ef4b4b' if i % 2 == 0 else '#ffffff'), 14)
    p.cone((0, 0, 2.02), .4, .4, .08, mat('#4a5568'), 14); p.cone((0, 0, 2.1), .2, .2, .3, mat('#fff3a8', 3.0), 10); p.cone((0, 0, 2.4), .33, .03, .32, mat('#ef4b4b'), 12); p.ball((0, 0, 2.74), .05, mat('#fbbf24'), 1)
    p.box((.1, -.42, .32), (.22, .1, .4), mat('#6b4a2e')); p.done(.012)
    p = Part('spin_s14_beam', (-.8, 1.0, 2.62)); beam = mat('#fff6b8', 1.0, .28)
    for r in (0, math.pi): p.cone((0, 0, 0), .07, .42, 1.9, beam, 12, (0, math.pi / 2, r))
    p.done()
    palm('s02_palm0', (.75, 1.15, .15), 1.45, .4, -.5); palm('s05_palm1', (-1.75, .15, .05), 1.2, .45, 2.9); palm('s07_palm2', (.35, 1.75, .1), 1.15, .3, .9)
    # pier
    p = Part('s04_pier', (.35, -.62, .1), -.35)
    for i in range(9): p.box((0, -.16 * i, 0), (.5, .13, .05), mat('#c28a52' if i % 2 else '#b07a45'))
    for i in (1, 4, 8):
        for x in (-.24, .24): p.cone((x, -.16 * i, -.3), .045, .045, .5, mat('#7a5232'), 6)
    p.done()
    p = Part('bob_s08_boat', (1.75, -1.25, -.08), .5); hull = p.cone((0, 0, 0), .2, .34, .28, mat('#ef4b4b'), 10, sc=(2.0, 1, 1)); p.cone((0, 0, .26), .35, .35, .05, mat('#ffffff'), 10, sc=(2.0, 1, 1))
    p.cone((0, 0, .28), .035, .025, 1.35, mat('#8a5a34'), 6)
    for v in (((.06, 0, .45), (.06, 0, 1.6), (.72, 0, .5)), ((-.06, 0, .5), (-.06, 0, 1.4), (-.55, 0, .55))):
        for off in (-.012, .012):
            f = p.bm.faces.new([p.bm.verts.new(Vector(a) + Vector((0, off, 0))) for a in v]); m = mat('#ffffff'); 
            if m not in p.mats: p.mats.append(m)
            f.material_index = p.mats.index(m)
    p.box((.12, 0, 1.68), (.2, .015, .11), mat('#fbbf24')); p.done()
    # umbrella + towel
    p = Part('s06_umbrella', (.7, .1, .16), .3); p.cone((0, 0, 0), .025, .025, .95, mat('#ffffff'), 6, (.18, 0, 0))
    for i in range(8):
        a = TAU * i / 8; b = TAU * (i + 1) / 8; m = mat('#ff6fa8' if i % 2 else '#ffffff')
        if m not in p.mats: p.mats.append(m)
        T = Matrix.Translation((0, -.17, .92)) @ Matrix.Rotation(.18, 4, 'X')
        f = p.bm.faces.new([p.bm.verts.new(T @ Vector(v)) for v in ((0, 0, .22), (.55 * math.cos(a), .55 * math.sin(a), -.05), (.55 * math.cos(b), .55 * math.sin(b), -.05))]); f.material_index = p.mats.index(m)
    p.box((.5, -.1, .02), (.36, .7, .03), mat('#8b5cf6')); p.done()
    # whale
    p = Part('bob_s16_whale', (-1.75, -1.55, -.1), -.35); p.ball((0, 0, .08), (.62, .4, .38), mat('#3f7fd6'), 3); p.ball((.1, 0, -.02), (.55, .36, .3), mat('#dbeafe'), 3)
    p.tube([(-.45, 0, .12), (-.75, 0, .28), (-.92, 0, .52)], [.2, .1, .05], mat('#3f7fd6'))
    for k in (-1, 1): p.ball((-.98, k * .16, .6), (.12, .2, .05), mat('#3f7fd6'), 2); p.ball((.42, k * .27, .17), .05, mat('#1e293b'), 1)
    for i in range(6): p.ball((.1 + .1 * math.cos(i * 1.05) * (i > 0), .1 * math.sin(i * 1.05) * (i > 0), .62 + .12 * (i == 0)), .06, mat('#e0f7ff', .5), 1)
    p.cone((.1, 0, .4), .03, .05, .25, mat('#e0f7ff', .5), 6); p.done()
    p = Part('s03_shore')
    for x, y, c in ((.95, -.35, '#ff7a59'), (-1.1, -.45, '#fbbf24'), (-.35, -.6, '#ff7a59')):
        for i in range(5): p.cone((x, y, .1), .05, .012, .15, mat(c), 5, (0, math.pi / 2, TAU * i / 5))
    for x, y, s in ((2.35, .9, .25), (2.1, 1.25, .16), (-2.45, .7, .2), (-.2, -2.5, .16)): p.ball((x, y, -.08), (s, s * .85, s * .9), mat('#8d99a8'), 1, smooth=False)
    p.done()
    for i in range(9):
        a = R.uniform(0, TAU); d = R.uniform(1.5, 3.3); p = Part('bob_s18_bubble%d' % i, (math.cos(a) * d, math.sin(a) * d, R.uniform(.7, 2.5))); r = R.uniform(.09, .2)
        p.ball((0, 0, 0), r, mat('#bff3ff', .25, .42, .1), 2); p.ball((-r * .4, -r * .6, r * .45), r * .2, mat('#ffffff', 1), 1); p.done()
    fall((2.98, -.2, -.12), -.05, 1.8, .7, 's11_', '#5fd3f2'); fall((-1.0, -2.84, -.12), -1.9, 1.5, .5, 's13_', '#5fd3f2')
    rocks(('#d6ac6d', '#b98a55')); clouds()

def jungle():
    ground([(0, 2.95, '#3fa34d'), (-.1, 3.08, '#3fa34d'), (-.36, 3.0, '#2c7d3c'), (-.42, 2.82, '#7b6a55'), (-1.0, 2.5, '#6a5a4a'), (-1.7, 1.8, '#574a40'), (-2.4, 1.05, '#463c36'), (-3.1, .25, '#372f2c')], 9)
    st = ('#c9bb93', '#b9aa80', '#d5c8a2'); cx, cy = -.1, .75
    p = Part('s05_temple', (cx, cy, 0))
    for i in range(4): p.box((0, 0, .2 + i * .4), (2.1 - i * .42, 1.9 - i * .4, .4), mat(st[i % 2])); p.box((0, 0, .39 + i * .4), (2.18 - i * .42, 1.98 - i * .4, .07), mat('#6fae4f' if i % 2 == 0 else st[2]))
    for i in range(8): p.box((0, -1.25 + i * .105, .1 + i * .19), (.56, .2, .2), mat(st[2]))
    for x in (-.35, .35): p.box((x, -.86, .72), (.12, .85, .16), mat(st[1]), (1.07, 0, 0))
    p.box((0, .05, 1.92), (.72, .62, .62), mat(st[0])); p.box((0, .05, 2.28), (.9, .8, .12), mat(st[2])); p.box((0, .05, 2.4), (.6, .5, .14), mat('#6fae4f'))
    p.box((0, -.27, 1.86), (.32, .05, .46), mat('#2b2320')); p.done(.02)
    p = Part('s10_glow', (cx, cy, 0)); p.box((0, -.3, 1.84), (.24, .03, .4), mat('#ffb52e', 3)); p.ball((0, .05, 2.62), .15, mat('#ffd23f', 1.5), 1, smooth=False); p.done()
    # the giant snake: round the temple and up to the front
    pts, rad = [], []; N = 76
    for i in range(N):
        t = i / (N - 1); a = -2.2 + t * TAU * 1.55; r = 1.72 - .42 * t; z = .2 + 1.55 * t ** 1.25
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r * .95, z)); rad.append(.05 + .2 * min(1, t * 3.2))
    e = Vector(pts[-1]); tgt = Vector((cx + .95, cy - 1.55, 2.05)); d0 = Vector(pts[-1]) - Vector(pts[-2]); d0 = d0.normalized()
    for i in range(1, 11):
        t = i / 10; q = e * (1 - t) ** 2 + (e + d0 * .9 + Vector((0, 0, .5))) * 2 * t * (1 - t) + tgt * t * t; pts.append(tuple(q)); rad.append(.25 - .03 * t)
    g1, g2, y1 = mat('#8fd32f'), mat('#5fae1f'), mat('#ffd23f')
    p = Part('s20_snake'); p.tube(pts, rad, g1, 10, [g1, g1, g1, y1, g2, g2, g2, y1])
    h = Vector(pts[-1]); f = (h - Vector(pts[-3])).normalized(); f = Vector((f.x, f.y, 0)).normalized() if abs(f.x) + abs(f.y) > .1 else Vector((0, -1, 0)); f = (f + Vector((-.15, -1.0, 0))).normalized(); yaw = math.atan2(f.y, f.x); sd = Vector((-f.y, f.x, 0)); up = Vector((0, 0, 1))
    p.ball(h + f * .16 + up * .06, (.44, .36, .29), g1, 3, (0, 0, yaw)); p.ball(h + f * .4, (.27, .27, .17), g1, 2, (0, 0, yaw)); p.ball(h + f * .3 - up * .1, (.34, .27, .15), mat('#fff3b8'), 2, (0, 0, yaw))
    for k in (-1, 1):
        q = h + f * .3 + sd * k * .21 + up * .25; p.ball(q, .13, mat('#ffffff'), 2); p.ball(q + f * .085 + sd * k * .02, .075, mat('#1e1b2e'), 2); p.ball(q + f * .14 + up * .04, .025, mat('#ffffff', 1), 1)
    for k in (-1, 1): p.box(h + f * .78 + sd * k * .05 - up * .06, (.2, .03, .02), mat('#ef3b5b'), (0, 0, yaw + k * .35))
    p.box(h + f * .63 - up * .05, (.24, .045, .02), mat('#ef3b5b'), (0, 0, yaw)); p.done()
    def tall(name, at, h, s=1.0):
        p = Part(name, at, R.uniform(0, 6), s); p.cone((0, 0, -.05), .17, .1, h, mat('#6e4a30'), 7)
        for i in range(4): p.cone((.1 * math.cos(i * 1.6), .1 * math.sin(i * 1.6), -.04), .1, .02, .4, mat('#5d3d28'), 5, (.35 * math.sin(i * 1.6), .35 * math.cos(i * 1.6), 0))
        for x, y, z, r, c in ((0, 0, h, .62, '#1f7a3a'), (.4, .15, h - .15, .42, '#2c9447'), (-.38, .1, h - .1, .44, '#2c9447'), (.05, -.3, h + .12, .4, '#3fb257')): p.ball((x, y, z), (r, r, r * .55), mat(c))
        for i in range(4): p.cone((.42 * math.cos(i * 1.7), .42 * math.sin(i * 1.7), h - .75), .015, .02, .65, mat('#4fae4a'), 4)
        p.done()
    tall('s02_tree0', (-2.15, .75, 0), 1.9); tall('s06_tree1', (1.95, 1.2, 0), 2.15); tall('s08_tree2', (.9, 2.3, 0), 1.9, .9); tall('s12_tree3', (-1.4, 2.05, 0), 2.2, .95)
    for i, (x, y, s) in enumerate([(-2.25, -.75, 1), (-1.55, -1.75, .85), (2.35, .15, .9), (.95, -2.2, .75), (-2.6, .2, .7)]):
        p = Part('s%02d_leaves%d' % (1 + i * 2, i), (x, y, 0), R.uniform(0, 6), s)
        for k in range(7): p.leaf((0, 0, .02), TAU * k / 7, .8, .17, .75, mat(('#38b04f', '#57cf5f', '#239141')[k % 3]), 1.05)
        if i % 2 == 0: p.cone((0, 0, 0), .02, .02, .5, mat('#239141'), 4); p.ball((0, 0, .56), (.1, .1, .13), mat(('#ff5d8f', '#ff8a3c', '#c56bff')[i // 2]), 1)
        p.done()
    p = Part('s07_shrooms')
    for x, y, s in ((-.95, -1.95, 1), (-.72, -2.15, .65), (1.75, -.95, .9), (2.0, -.8, .6)):
        p.cone((x, y, 0), .06 * s, .05 * s, .26 * s, mat('#fff3df'), 7); p.ball((x, y, .27 * s), (.2 * s, .2 * s, .13 * s), mat('#e8443f'), 2)
        for k in range(4): p.ball((x + .12 * s * math.cos(k * 1.6), y + .12 * s * math.sin(k * 1.6), .35 * s), .032 * s, mat('#ffffff'), 1)
    p.done()
    for i, x in enumerate((-.62, .62)):
        p = Part('s%02d_torch%d' % (13 + i * 2, i), (cx + x, -.75, 0)); p.cone((0, 0, 0), .05, .06, .75, mat('#5d3d28'), 6); p.cone((0, 0, .72), .11, .13, .1, mat('#8d7b5c'), 8); p.cone((0, 0, .8), .1, 0, .34, mat('#ff9a2e', 3), 6); p.cone((0, 0, .82), .05, 0, .2, mat('#ffe27a', 4), 5); p.done()
    p = Part('path')
    for i in range(7): p.cone((cx + .16 * math.sin(i * 1.4), -.85 - i * .29, -.012 + .004 * (i % 3)), .24, .22, .05, mat('#cbbd96'), 7)
    p.done()
    p = Part('s09_stream', (2.1, -1.35, 0), -.55); p.cone((-.25, 0, 0), .62, .6, .04, mat('#2f8f45'), 18, sc=(1.2, .75, 1)); p.cone((-.25, 0, .015), .52, .52, .05, mat('#35c4c9', .15), 18, sc=(1.25, .72, 1)); p.done()
    fall((2.42, -1.62, 0), -.58, 1.7, .5, 's11_', '#4fd6d8'); rocks(('#6a5a4a', '#3fa34d')); clouds()

{'meadow': meadow, 'bay': bay, 'jungle': jungle}[NAME]()
dg = bpy.context.evaluated_depsgraph_get(); tris = 0
for o in COL.objects:
    me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles)
bpy.ops.export_scene.gltf(filepath=f'{OUT}/{NAME}.glb', export_format='GLB', export_apply=True, export_yup=True)
import os; print('ISLAND', NAME, 'triangles', tris, 'parts', len(COL.objects), 'KB', os.path.getsize(f'{OUT}/{NAME}.glb') // 1024)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.threads_mode = 'FIXED'; sc.render.threads = 4
sc.render.resolution_x = sc.render.resolution_y = 620; sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#8f86e8'), 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75
L = bpy.data.lights.new('sun', 'SUN'); L.energy = 3.2; L.angle = .12; L.color = (1, .94, .84); lo = bpy.data.objects.new('sun', L); lo.rotation_euler = (.75, .15, -.6); COL.objects.link(lo)
c = bpy.data.cameras.new('c'); c.lens = 62; co = bpy.data.objects.new('c', c); co.location = (0, -14.5, 7.6); COL.objects.link(co); sc.camera = co
co.rotation_euler = (Vector((0, 0, -.1)) - co.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = f'{OUT}/{NAME}.png'; bpy.ops.render.render(write_still=True)
