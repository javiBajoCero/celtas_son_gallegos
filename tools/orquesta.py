import sys; sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, '/home/claude/work')
import bpy, math, numpy as np, random
from mathutils import Vector, Matrix
from aoe_render import *
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
def make_tex(path, w, h, lines, top, bot, fg=(255, 240, 90), fg2=(255, 255, 255), stars=True):
    img = Image.new('RGB', (w, h)); d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / (h - 1); d.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    if stars:
        rng = random.Random(2)
        for _ in range(60):
            x, y = rng.randrange(w), rng.randrange(h); r = rng.choice((2, 3, 4))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255))
    y = h * 0.12
    for i, (txt, sz) in enumerate(lines):
        f = ImageFont.truetype(FONT, sz); tw = d.textlength(txt, font=f)
        for dx, dy in ((-3, 3), (3, 3)): d.text(((w - tw) / 2 + dx, y + dy), txt, font=f, fill=(20, 0, 40))
        d.text(((w - tw) / 2, y), txt, font=f, fill=fg if i == 0 else fg2); y += sz * 1.12
    img.save(path); return bpy.data.images.load(path)

s = reset()
s.cycles.samples = 40
F = Vector((0, -1, 0))     # stage faces down-left, along the tile grid like AoE buildings
R = Vector((1, 0, 0))
U = Vector((0, 0, 1))
def P(f, r, z): return F * f + R * r + U * z
def rot_to(obj, f=F, r=R):
    m = Matrix((r, f, U)).transposed(); obj.rotation_euler = m.to_euler()

def box(name, f, r, z, sf, sr, sz, m):
    bpy.ops.mesh.primitive_cube_add(size=1, location=P(f, r, z)); o = bpy.context.object; o.name = name
    o.scale = (sr, sf, sz); rot_to(o); o.data.materials.append(m); return o
def cyl(name, a, b, rad, m, verts=12):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(m); return o
def sph(loc, rad, m, seg=10):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=6, radius=rad, location=loc); o = bpy.context.object; o.data.materials.append(m)
    bpy.ops.object.shade_smooth(); return o
def plane(name, center, f, r, w, h, m):
    """vertical plane facing direction f (normal), width along r"""
    bpy.ops.mesh.primitive_plane_add(size=1, location=center); o = bpy.context.object; o.name = name
    o.scale = (w, h, 1)
    m3 = Matrix((r, U, f)).transposed(); o.rotation_euler = m3.to_euler(); o.data.materials.append(m); return o

M = {
 'pave': mat('pave', to_srgb((150, 138, 118)), rough=0.9, noise=0.45, noise_scale=30),
 'stage': mat('stage', to_srgb((34, 34, 38)), rough=0.5, noise=0.2, noise_scale=40),
 'metal': mat('metal', to_srgb((190, 192, 198)), rough=0.3, metal=0.9),
 'dark': mat('dark', to_srgb((22, 22, 26)), rough=0.4),
 'pc': mat('pc', to_srgb((40, 90, 230)), rough=0.3, emit=to_srgb((40, 90, 230)), emit_strength=1.5),
 'white': mat('white', to_srgb((240, 240, 244)), rough=0.35),
 'tyre': mat('tyre', to_srgb((20, 20, 22)), rough=0.8),
 'glass': mat('glass', to_srgb((40, 60, 80)), rough=0.1, metal=0.3),
 'cab': mat('cab', to_srgb((120, 20, 120)), rough=0.3, metal=0.4),
 'wood': mat('wood', to_srgb((130, 90, 50)), rough=0.8, noise=0.4, noise_scale=20),
}
for nm, c in (('l0', (255, 40, 40)), ('l1', (40, 120, 255)), ('l2', (40, 230, 90)), ('l3', (255, 220, 40)), ('l4', (255, 60, 220)), ('l5', (255, 255, 230))):
    M[nm] = mat(nm, to_srgb(c), emit=to_srgb(c), emit_strength=6)
scr = make_tex('/tmp/scr.png', 900, 480, [('ORQUESTA', 170), ('PANORAMA', 180)], (30, 0, 110), (210, 0, 120))
M['screen'] = mat('screen', (1, 1, 1), emit=(1, 1, 1), emit_strength=2.2, image=scr)
side = make_tex('/tmp/side.png', 200, 600, [], (0, 140, 220), (160, 0, 200))
M['side'] = mat('side', (1, 1, 1), emit=(1, 1, 1), emit_strength=2.0, image=side)
liv = make_tex('/tmp/liv.png', 1200, 300, [('PANORAMA', 200)], (245, 245, 248), (245, 245, 248), fg=(70, 20, 120), stars=False)
M['livery'] = mat('livery', (1, 1, 1), rough=0.35, image=liv)

# ground: paved festival square
box('ground', 0, 0, 0.02, 4.9, 4.9, 0.04, M['pave'])
# --- stage truck, unfolded ---
SF = -1.25
box('platform', SF, -0.2, 0.22, 1.5, 3.8, 0.36, M['stage'])
box('ledband', SF + 0.755, -0.2, 0.32, 0.02, 3.8, 0.08, M['pc'])
box('stairs', SF + 0.85, 1.4, 0.12, 0.25, 0.5, 0.2, M['metal'])
# LED wall + side towers
plane('screen', P(SF - 0.62, -0.2, 0.42 + 0.85), F, R, 3.0, 1.7, M['screen'])
box('screenback', SF - 0.66, -0.2, 0.42 + 0.85, 0.06, 3.05, 1.75, M['dark'])
for rr in (-2.0, 2.0):
    plane('side', P(SF - 0.2, rr, 0.42 + 1.1), F, R, 0.42, 2.2, M['side'])
    box('sideback', SF - 0.24, rr, 0.42 + 1.1, 0.05, 0.46, 2.24, M['dark'])
# truss: a shallow box frame just in front of the screen, so no post crosses the LED wall
def truss(a, b, w=0.09):
    a, b = Vector(a), Vector(b); d = b - a
    vert = abs(d.z) > 0.1
    s1 = R if (vert or abs(d.dot(F)) > 0.1) else F
    s2 = F if vert else U
    for i_ in (-w, w):
        for j_ in (-w, w):
            cyl('tr', a + s1 * i_ + s2 * j_, b + s1 * i_ + s2 * j_, 0.018, M['metal'], 6)
    n = max(1, int(d.length / 0.25))
    for i in range(n):
        p0 = a + d * (i / n); p1 = a + d * ((i + 1) / n)
        cyl('tl', p0 - s1 * w + s2 * w, p1 + s1 * w + s2 * w, 0.012, M['metal'], 5)
TOP = 3.0
FB, FF = SF - 0.75, SF - 0.3
corners = [P(FB, -2.4, 0), P(FB, 2.4, 0), P(FF, -2.4, 0), P(FF, 2.4, 0)]
for c in corners: truss(c + U * 0.4, c + U * TOP)
for a, b in ((0, 1), (2, 3), (0, 2), (1, 3)): truss(corners[a] + U * TOP, corners[b] + U * TOP)
for i in range(15):
    rr = -2.2 + i * 0.315
    p = P(FF, rr, TOP - 0.2)
    cyl('head', p + U * 0.08, p - U * 0.08, 0.07, M['dark'], 10)
    sph(p - U * 0.1 + F * 0.05, 0.06, M[f'l{i % 6}'])
for i in range(11):
    sph(P(FB, -2.1 + i * 0.42, TOP - 0.18), 0.06, M[f'l{(i + 3) % 6}'])
# hanging line-array speakers outside the screen edges
for rr in (-2.75, 2.75):
    for k in range(6):
        box('spk', FF, rr, TOP - 0.3 - k * 0.2, 0.3, 0.32, 0.18, M['dark'])
for rr in (-1.9, 1.5):
    box('sub', SF + 0.45, rr, 0.55, 0.35, 0.4, 0.3, M['dark'])
# band gear: drum riser and keyboard
box('riser', SF - 0.25, -0.2, 0.5, 0.5, 0.9, 0.16, M['stage'])
for k, rr in enumerate((-0.45, 0.05)):
    cyl('drum', P(SF - 0.25, rr, 0.58), P(SF - 0.25, rr, 0.75), 0.12, M['l%d' % (k * 3)], 14)
box('keys', SF + 0.15, 0.9, 0.62, 0.18, 0.6, 0.06, M['dark'])
# --- one PANORAMA truck, parked front-right, low enough to keep the screen clear ---
rr, f0 = 2.18, 0.9
box('trailer', f0 - 0.35, rr, 0.5, 2.0, 0.55, 0.62, M['white'])
plane('liv', P(f0 - 0.35, rr + 0.281, 0.52), R, -F, 1.9, 0.5, M['livery'])
box('cab', f0 + 0.95, rr, 0.42, 0.5, 0.55, 0.54, M['cab'])
box('wind', f0 + 1.21, rr, 0.56, 0.02, 0.48, 0.22, M['glass'])
for ff in (-1.15, -0.85, 0.4, 1.0):
    for side_ in (-0.26, 0.26):
        cyl('wheel', P(f0 + ff, rr + side_ - 0.05, 0.12), P(f0 + ff, rr + side_ + 0.05, 0.12), 0.12, M['tyre'], 14)
# --- festival poles + strings of bulbs over the square ---
poles = [P(1.9, -2.3, 0), P(1.9, 0.9, 0), P(-0.2, -2.3, 0)]
for p in poles: cyl('pole', p, p + U * 2.0, 0.035, M['wood'], 8)
def garland(a, b, n=18, sag=0.35):
    for i in range(n + 1):
        t = i / n; q = a + (b - a) * t - U * sag * 4 * t * (1 - t)
        sph(q, 0.045, M[f'l{i % 6}'], 8)
        if i < n:
            q2 = a + (b - a) * ((i + 1) / n) - U * sag * 4 * ((i + 1) / n) * (1 - (i + 1) / n)
            cyl('wire', q, q2, 0.006, M['dark'], 4)
garland(poles[0] + U * 2.0, poles[1] + U * 2.0)
garland(poles[0] + U * 2.0, corners[2] + U * 2.4)
garland(poles[1] + U * 2.0, corners[3] + U * 2.4)
garland(poles[2] + U * 2.0, corners[2] + U * 2.0, 10, 0.2)

W_PX, H_PX, SS = 520, 470, 3
camera(s, W_PX, H_PX, SS, ox=0.5, oy=0.66)
sun(s, 3.5)
render('/tmp/orq.png'); pc_pass('/tmp/orq_pc.png', {'pc'}); shadow_pass('/tmp/orq_sh.png')
f = to_frame('/tmp/orq.png', '/tmp/orq_pc.png', '/tmp/orq_sh.png', SS, (W_PX // 2, int(H_PX * 0.66)))
import pickle; pickle.dump(f, open('/tmp/orq_frame.pkl', 'wb'))
print('frame', f.width, f.height, f.hotspot)
