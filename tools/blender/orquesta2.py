import sys; sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, '/home/claude/work')
import bpy, bmesh, math, numpy as np, random
from mathutils import Vector, Matrix, noise
from aoe_render import *
from PIL import Image, ImageDraw, ImageFont
rng = random.Random(5)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
def make_tex(path, w, h, lines, top, bot, fg=(255, 236, 110), fg2=(255, 255, 255), stars=True, grid=True):
    img = Image.new('RGB', (w, h)); d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1); d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    if stars:
        r_ = random.Random(2)
        for _ in range(50):
            x, y = r_.randrange(w), r_.randrange(h); r = r_.choice((3, 4, 5))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 220))
    y = h * 0.1
    for i, (txt, sz) in enumerate(lines):
        f = ImageFont.truetype(FONT, sz); tw = d.textlength(txt, font=f)
        d.text(((w - tw) / 2 + 5, y + 6), txt, font=f, fill=(25, 0, 45))
        d.text(((w - tw) / 2, y), txt, font=f, fill=fg if i == 0 else fg2); y += sz * 1.1
    if grid:   # LED panel seams
        for x in range(0, w, w // 6): d.line([(x, 0), (x, h)], fill=(10, 0, 20), width=3)
        for y in range(0, h, h // 3): d.line([(0, y), (w, y)], fill=(10, 0, 20), width=3)
    img.save(path); return bpy.data.images.load(path)

s = reset(); s.cycles.samples = 48
F = Vector((0, -1, 0)); R = Vector((1, 0, 0)); U = Vector((0, 0, 1))
def P(f, r, z): return F * f + R * r + U * z
def rot_to(obj): obj.rotation_euler = Matrix((R, F, U)).transposed().to_euler()
def fin(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
def box(f, r, z, sf, sr, sz, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=P(f, r, z)); o = bpy.context.object
    o.scale = (sr, sf, sz); rot_to(o); o.data.materials.append(m); return fin(o)
def cyl(a, b, rad, m, verts=12):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(m)
    if verts >= 10: bpy.ops.object.shade_smooth()
    return o
def sph(loc, rad, m, seg=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=6, radius=rad, location=loc); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def plane(center, f, r, w, h, m):
    bpy.ops.mesh.primitive_plane_add(size=1, location=center); o = bpy.context.object
    o.scale = (w, h, 1); o.rotation_euler = Matrix((r, U, f)).transposed().to_euler(); o.data.materials.append(m); return fin(o)

C = to_srgb
M = {
 'cobble': tex_mat('cobble', 'brick', C((150, 140, 120)), C((118, 108, 92)), rough=0.9, scale=9, grime=0.6, streaks=0, mortar=C((70, 62, 50))),
 'dirt':   tex_mat('dirt', 'noise', C((128, 100, 66)), C((96, 74, 48)), rough=1, scale=14, grime=0.3, streaks=0),
 'deck':   tex_mat('deck', 'brick', C((92, 66, 44)), C((70, 50, 34)), rough=0.8, scale=7, grime=0.5, streaks=0, mortar=C((30, 22, 16))),
 'skirt':  tex_mat('skirt', 'noise', C((30, 28, 34)), C((18, 16, 20)), rough=1, scale=40, grime=0.3, streaks=0.2),
 'steel':  tex_mat('steel', 'noise', C((200, 200, 205)), C((150, 150, 158)), rough=0.35, metal=0.85, scale=20, grime=0.4, streaks=0.3),
 'darkm':  tex_mat('darkm', 'noise', C((44, 44, 50)), C((28, 28, 32)), rough=0.5, metal=0.3, scale=30, grime=0.5, streaks=0.3),
 'grille': tex_mat('grille', 'brick', C((40, 40, 44)), C((32, 32, 36)), rough=0.8, scale=60, grime=0.3, streaks=0, mortar=C((12, 12, 14))),
 'roof':   tex_mat('roof', 'noise', C((70, 72, 78)), C((50, 52, 58)), rough=0.6, metal=0.4, scale=8, grime=0.6, streaks=0.4),
 'white':  tex_mat('white', 'noise', C((236, 234, 226)), C((210, 206, 196)), rough=0.35, scale=6, grime=0.5, streaks=0.45),
 'cab':    tex_mat('cab', 'noise', C((128, 24, 118)), C((100, 18, 92)), rough=0.3, metal=0.4, scale=6, grime=0.5, streaks=0.35),
 'tyre':   tex_mat('tyre', 'flat', C((24, 24, 26)), rough=0.9, grime=0.3, streaks=0),
 'chrome': tex_mat('chrome', 'flat', C((210, 210, 215)), rough=0.15, metal=1.0, grime=0.2, streaks=0),
 'wood':   tex_mat('wood', 'wave', C((128, 90, 52)), C((86, 58, 32)), rough=0.85, scale=3, grime=0.4, streaks=0.2),
 'leaf':   tex_mat('leaf', 'noise', C((64, 112, 40)), C((30, 66, 22)), rough=0.9, scale=25, grime=0.7, streaks=0),
 'glass':  mat('glass', C((50, 70, 90)), rough=0.08, metal=0.5),
 'pc':     mat('pc', C((40, 90, 230)), rough=0.3, emit=C((40, 90, 230)), emit_strength=1.2),
 'head':   mat('head', C((255, 240, 190)), emit=C((255, 240, 190)), emit_strength=5),
}
for nm, c in (('l0', (255, 50, 40)), ('l1', (60, 130, 255)), ('l2', (60, 230, 100)), ('l3', (255, 210, 60)), ('l4', (255, 80, 210)), ('l5', (255, 245, 215))):
    M[nm] = mat(nm, C(c), emit=C(c), emit_strength=6)
M['screen'] = mat('screen', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.8,
                  image=make_tex('/tmp/scr.png', 900, 480, [('ORQUESTA', 165), ('PANORAMA', 175)], (40, 0, 120), (200, 0, 110)))
M['side'] = mat('side', (1, 1, 1), emit=(1, 1, 1), emit_strength=1.6,
                image=make_tex('/tmp/side.png', 200, 600, [], (0, 130, 210), (150, 0, 190)))
M['livery'] = mat('livery', (1, 1, 1), rough=0.35,
                  image=make_tex('/tmp/liv.png', 1200, 300, [('PANORAMA', 200)], (238, 236, 228), (226, 222, 212), fg=(90, 20, 120), stars=False, grid=False))

# ---------- ground: cobbled square with a broken, organic edge and a dirt fringe ----------
def patch(limit, z, m, jitter):
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=70, y_segments=70, size=2.75)
    kill = [fc for fc in bm.faces if (lambda c: max(abs(c.x), abs(c.y)) + jitter * noise.noise(c * 1.7 + Vector((3, 1, z * 50)))
                                       + 0.08 * noise.noise(c * 6) > limit)(fc.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    me = bpy.data.meshes.new('g'); bm.to_mesh(me); o = bpy.data.objects.new('g', me); s.collection.objects.link(o)
    o.location.z = z; me.materials.append(m); return o
patch(2.55, 0.0, M['dirt'], 0.35)
patch(2.25, 0.012, M['cobble'], 0.3)

# ---------- stage ----------
SF = -1.2
box(SF, -0.2, 0.40, 1.5, 3.8, 0.04, M['deck'])
box(SF, -0.2, 0.19, 1.5, 3.8, 0.38, M['skirt'])
box(SF + 0.751, -0.2, 0.33, 0.02, 3.8, 0.06, M['pc'])
for k in range(4): box(SF + 0.85 + k * 0.1, 1.45, 0.05 + k * 0.1, 0.1, 0.5, 0.1 + k * 0.2, M['steel'])
plane(P(SF - 0.62, -0.2, 0.42 + 0.85), F, R, 3.0, 1.7, M['screen'])
box(SF - 0.67, -0.2, 0.42 + 0.85, 0.08, 3.08, 1.78, M['darkm'])
for rr in (-2.0, 2.0):
    plane(P(SF - 0.2, rr, 0.42 + 1.1), F, R, 0.42, 2.2, M['side'])
    box(SF - 0.25, rr, 0.42 + 1.1, 0.07, 0.48, 2.26, M['darkm'])
# truss: chunkier tubes, fewer diagonals so it reads at sprite size
def truss(a, b, w=0.1):
    a, b = Vector(a), Vector(b); d = b - a; vert = abs(d.z) > 0.1
    s1 = R if (vert or abs(d.dot(F)) > 0.1) else F; s2 = F if vert else U
    for i_ in (-w, w):
        for j_ in (-w, w): cyl(a + s1 * i_ + s2 * j_, b + s1 * i_ + s2 * j_, 0.026, M['steel'], 8)
    n = max(1, int(d.length / 0.4))
    for i in range(n):
        p0 = a + d * (i / n); p1 = a + d * ((i + 1) / n)
        cyl(p0 - s1 * w + s2 * w, p1 + s1 * w + s2 * w, 0.016, M['steel'], 6)
TOP = 3.0; FB, FF = SF - 0.75, SF - 0.3
corners = [P(FB, -2.4, 0), P(FB, 2.4, 0), P(FF, -2.4, 0), P(FF, 2.4, 0)]
for c in corners:
    truss(c + U * 0.42, c + U * TOP)
    box(-(c.y) if False else 0, 0, 0, 0, 0, 0, M['steel']) if False else None
for c in corners:   # base plates on the deck/ground
    bpy.ops.mesh.primitive_cube_add(size=1, location=c + U * 0.03); o = bpy.context.object; o.scale = (0.32, 0.32, 0.06); o.data.materials.append(M['darkm']); fin(o)
for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)): truss(corners[a] + U * TOP, corners[b] + U * TOP)
# roof canopy: gives the stage the solid mass AoE buildings have; player-colour fascia at the front
box((FB + FF) / 2 + 0.1, 0, TOP + 0.2, 1.4, 5.4, 0.12, M['roof'])
box(FF + 0.62, 0, TOP + 0.2, 0.05, 5.4, 0.2, M['pc'])
for i in range(8): box((FB + FF) / 2 + 0.1, -2.4 + i * 0.68, TOP + 0.28, 1.35, 0.06, 0.06, M['darkm'])
# moving heads hanging under the front truss
for i in range(14):
    rr = -2.15 + i * 0.33; p = P(FF, rr, TOP - 0.17)
    box(FF, rr, TOP - 0.14, 0.1, 0.16, 0.05, M['darkm'])
    cyl(p + U * 0.02, p - U * 0.12, 0.06, M['darkm'], 12)
    sph(p - U * 0.13 + F * 0.03, 0.052, M[f'l{i % 6}'])
for i in range(11): sph(P(FB, -2.1 + i * 0.42, TOP - 0.18), 0.06, M[f'l{(i + 3) % 6}'])
for rr in (-2.78, 2.78):
    for k in range(6):
        o = box(FF, rr, TOP - 0.3 - k * 0.2, 0.3, 0.34, 0.18, M['darkm'])
        plane(P(FF + 0.151, rr, TOP - 0.3 - k * 0.2), F, R, 0.3, 0.14, M['grille'])
for rr in (-1.9, 1.5):
    box(SF + 0.45, rr, 0.58, 0.35, 0.42, 0.32, M['darkm'])
    plane(P(SF + 0.626, rr, 0.58), F, R, 0.36, 0.26, M['grille'])
# band gear
box(SF - 0.25, -0.2, 0.5, 0.5, 0.9, 0.16, M['deck'])
for k, rr in enumerate((-0.45, 0.05)):
    cyl(P(SF - 0.25, rr, 0.58), P(SF - 0.25, rr, 0.74), 0.11, M['l%d' % (k * 3)], 16)
    cyl(P(SF - 0.25, rr, 0.745), P(SF - 0.25, rr, 0.75), 0.112, M['chrome'], 16)
box(SF + 0.15, 0.9, 0.62, 0.16, 0.6, 0.05, M['darkm'])
for rr in (0.7, 1.1): cyl(P(SF + 0.15, rr, 0.42), P(SF + 0.15, rr, 0.6), 0.012, M['chrome'], 6)

# ---------- PANORAMA truck ----------
rr, f0 = 2.18, 0.9
box(f0 - 0.35, rr, 0.52, 2.0, 0.55, 0.62, M['white'])
plane(P(f0 - 0.35, rr + 0.281, 0.54), R, -F, 1.9, 0.5, M['livery'])
box(f0 - 0.35, rr, 0.19, 2.0, 0.5, 0.06, M['darkm'])
box(f0 + 0.95, rr, 0.44, 0.5, 0.55, 0.56, M['cab'])
box(f0 + 0.72, rr, 0.78, 0.22, 0.5, 0.14, M['cab'])   # roof spoiler
box(f0 + 1.21, rr, 0.6, 0.02, 0.48, 0.22, M['glass'])
box(f0 + 1.21, rr, 0.33, 0.03, 0.4, 0.12, M['chrome'])  # grille
box(f0 + 1.23, rr, 0.18, 0.06, 0.56, 0.06, M['darkm'])  # bumper
for sd in (-0.2, 0.2): box(f0 + 1.215, rr + sd, 0.26, 0.02, 0.08, 0.05, M['head'])
box(f0 + 1.0, rr + 0.278, 0.6, 0.3, 0.005, 0.18, M['glass'])  # side window
for ff in (-1.15, -0.87, 0.35, 1.0):
    for sd in (-0.26, 0.26):
        cyl(P(f0 + ff, rr + sd - 0.05, 0.12), P(f0 + ff, rr + sd + 0.05, 0.12), 0.12, M['tyre'], 16)
        cyl(P(f0 + ff, rr + sd + (0.051 if sd > 0 else -0.051), 0.12), P(f0 + ff, rr + sd + (0.056 if sd > 0 else -0.056), 0.12), 0.06, M['chrome'], 12)

# ---------- fair poles with garlands ----------
poles = [P(1.9, -2.3, 0), P(1.9, 0.9, 0), P(-0.2, -2.3, 0)]
for p in poles: cyl(p, p + U * 2.0, 0.04, M['wood'], 8)
def garland(a, b, n=16, sag=0.35):
    for i in range(n + 1):
        t = i / n; q = a + (b - a) * t - U * sag * 4 * t * (1 - t); sph(q, 0.05, M[f'l{i % 6}'], 8)
        if i < n:
            t2 = (i + 1) / n; cyl(q, a + (b - a) * t2 - U * sag * 4 * t2 * (1 - t2), 0.007, M['darkm'], 4)
garland(poles[0] + U * 2.0, poles[1] + U * 2.0)
garland(poles[0] + U * 2.0, corners[2] + U * 2.4)
garland(poles[1] + U * 2.0, corners[3] + U * 2.4)
garland(poles[2] + U * 2.0, corners[2] + U * 2.0, 10, 0.2)

# ---------- greenery: bushes and weeds around the edges, the AoE2 'ivy at the base' feel ----------
def bush(loc, size):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=size, location=loc); o = bpy.context.object
    for v in o.data.vertices:
        v.co *= 1 + 0.35 * noise.noise(v.co * 6 + Vector(loc) * 3)
        v.co.z *= 0.75
    o.data.materials.append(M['leaf']); bpy.ops.object.shade_smooth(); o['nobevel'] = 1
for (f_, r_, sz) in ((-2.3, -2.55, 0.28), (-2.35, -1.9, 0.18), (-2.45, 2.55, 0.25), (-1.4, 2.6, 0.16), (2.3, -2.4, 0.22),
                     (1.95, 1.25, 0.15), (-0.1, -2.55, 0.17), (0.9, -2.5, 0.2), (2.4, -0.6, 0.12)):
    bush(P(f_, r_, sz * 0.4), sz)
for i in range(40):   # small weeds in the cobble edge
    f_, r_ = rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5)
    if max(abs(f_), abs(r_)) < 2.05: continue
    bush(P(f_, r_, 0.02), rng.uniform(0.05, 0.09))

bevel_all(0.022)
W_PX, H_PX, SS = 540, 470, 3
camera(s, W_PX, H_PX, SS, ox=0.5, oy=0.68)
aoe_light(s, 4.2)
render('/tmp/orq.png'); grade('/tmp/orq.png')
pc_pass('/tmp/orq_pc.png', {'pc'}); shadow_pass('/tmp/orq_sh.png', size=14)
f = to_frame('/tmp/orq.png', '/tmp/orq_pc.png', '/tmp/orq_sh.png', SS, (W_PX // 2, int(H_PX * 0.68)))
import pickle; pickle.dump(f, open('/tmp/orq_frame.pkl', 'wb'))
print('frame', f.width, f.height, f.hotspot)
