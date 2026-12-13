"""Planeadora (Fire Ship) and Planeadora de Arousa (Fast Fire Ship): Galician narcolancha / RIB loaded with
white fardos, outboard motors, fuel drums in player colour. 9 angles (south -> north via west)."""
import sys; sys.path.insert(0, '/home/claude/blender')
from bkit import *
import pickle, slp
fast = len(sys.argv) > 1 and sys.argv[1] == 'fast'
s = reset(); C = to_srgb
M = {
 'rubber': tex_mat('rubber', 'noise', C((82, 86, 94)), C((62, 66, 74)), rough=0.55, scale=12, grime=0.4, streaks=0.15),
 'deck':   tex_mat('deck', 'brick', C((70, 72, 78)), C((60, 62, 68)), rough=0.8, scale=25, grime=0.5, streaks=0, mortar=C((40, 40, 44))),
 'hull':   tex_mat('hull', 'noise', C((226, 228, 230)), C((196, 198, 202)), rough=0.35, scale=8, grime=0.5, streaks=0.4),
 'bale':   tex_mat('bale', 'noise', C((240, 240, 234)), C((214, 212, 204)), rough=0.45, scale=26, grime=0.6, streaks=0),
 'tape':   tex_mat('tape', 'flat', C((150, 120, 70)), rough=0.5, grime=0.3, streaks=0),
 'motor':  tex_mat('motor', 'flat', C((26, 26, 28)), rough=0.25, metal=0.2, grime=0.2, streaks=0),
 'mtop':   tex_mat('mtop', 'flat', C((236, 236, 236)), rough=0.3, grime=0.2, streaks=0),
 'steel':  tex_mat('steel', 'noise', C((200, 202, 208)), C((160, 162, 170)), rough=0.3, metal=0.9, scale=20, grime=0.2, streaks=0),
 'foam':   tex_mat('foam', 'noise', C((250, 252, 255)), C((200, 220, 230)), rough=0.9, scale=18, grime=0, streaks=0, ao=False),
 'pc':     mat('pc', C((40, 90, 230)), rough=0.35),
}
L = 2.0 if fast else 1.8; Wd = 0.62 if fast else 0.56; tube = 0.12
root = bpy.data.objects.new('root', None); s.collection.objects.link(root)
parts = []
def keep(o): o.parent = root; parts.append(o); return o
def tube_curve(pts, rad, m):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rad; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = bpy.data.objects.new('t', cu); s.collection.objects.link(o); cu.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object; bpy.ops.object.shade_smooth(); o['nobevel'] = 1
    return keep(o)
# boat local frame: +x = bow, +y = port, z up; waterline z = 0
def U_shape(off, z, n=14):
    hw = Wd / 2 - tube + off; pts = [(-L / 2, hw, z), (L / 2 - Wd * 0.55, hw, z)]
    for i in range(1, n):
        a = math.pi / 2 - math.pi * i / n
        pts.append((L / 2 - Wd * 0.55 + (Wd * 0.55) * math.cos(a), hw * math.sin(a), z + 0.03 * math.cos(a)))
    pts += [(L / 2 - Wd * 0.55, -hw, z), (-L / 2, -hw, z)]
    return pts
tube_curve(U_shape(0, tube + 0.02), tube, M['rubber'])
tube_curve(U_shape(tube * 0.92, tube + 0.04), 0.032, M['pc'])        # player-colour rub strake on the tubes
for sd in (1, -1):                                                     # tube end cones at the stern
    o = bpy.ops.mesh.primitive_cone_add(vertices=14, radius1=tube, radius2=tube * 0.5, depth=0.1, location=(-L / 2 - 0.05, sd * (Wd / 2 - tube), tube + 0.02))
    o = bpy.context.object; o.rotation_euler = (0, -math.pi / 2, 0); o.data.materials.append(M['rubber']); keep(o)
# white GRP hull showing above the water + deck
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.08, 0, 0.05)); h = bpy.context.object
h.scale = (L * 0.9, Wd - 2 * tube + 0.06, 0.1); h.data.materials.append(M['hull']); keep(h)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.1, 0, 0.105)); d = bpy.context.object
d.scale = (L * 0.86, Wd - 2 * tube, 0.01); d.data.materials.append(M['deck']); keep(d)
# cargo: fardos stacked mid-ship, tied with tape
rng = random.Random(3 if fast else 1)
nx = 6 if fast else 5
for lz in range(3 if fast else 3):
    for i in range(nx - lz):
        for j in range(2):
            x = -L / 2 + 0.42 + i * 0.2 + lz * 0.1 + rng.uniform(-0.02, 0.02); y = -0.1 + j * 0.2 + rng.uniform(-0.02, 0.02)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 0.16 + lz * 0.11)); b = bpy.context.object
            b.scale = (0.19, 0.18, 0.1); b.rotation_euler = (0, 0, rng.uniform(-0.15, 0.15)); b.data.materials.append(M['bale']); keep(b)
            bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, 0.16 + lz * 0.11)); t = bpy.context.object
            t.scale = (0.03, 0.185, 0.105); t.rotation_euler = b.rotation_euler; t.data.materials.append(M['tape']); keep(t)
# fuel drums (player colour) at the bow
for k in range(3 if fast else 2):
    for j in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=0.07, depth=0.2, location=(L / 2 - 0.55 - k * 0.15, j * 0.1, 0.21)); o = bpy.context.object
        o.data.materials.append(M['pc']); bpy.ops.object.shade_smooth(); keep(o)
# pilot console with a little steering wheel
bpy.ops.mesh.primitive_cube_add(size=1, location=(-L / 2 + 0.25, 0, 0.2)); c = bpy.context.object
c.scale = (0.14, 0.22, 0.2); c.data.materials.append(M['hull']); keep(c)
bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.01, location=(-L / 2 + 0.32, 0, 0.33)); w = bpy.context.object
w.rotation_euler = (0, math.radians(60), 0); w.data.materials.append(M['motor']); keep(w)
if fast:   # stainless arch with lights over the console
    for j in (-1, 1): keep(bpy.data.objects[bpy.context.object.name]) if False else None
    for j in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.015, depth=0.4, location=(-L / 2 + 0.25, j * 0.2, 0.32)); keep(bpy.context.object).data.materials.append(M['steel'])
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.015, depth=0.4, location=(-L / 2 + 0.25, 0, 0.52)); o = bpy.context.object
    o.rotation_euler = (math.pi / 2, 0, 0); o.data.materials.append(M['steel']); keep(o)
# outboard motors on the transom
nm = 4 if fast else 3
for k in range(nm):
    y = (k - (nm - 1) / 2) * 0.15
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-L / 2 - 0.12, y, 0.27)); m_ = bpy.context.object
    m_.scale = (0.2, 0.11, 0.2); m_.data.materials.append(M['motor']); keep(m_)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-L / 2 - 0.13, y, 0.38)); t_ = bpy.context.object
    t_.scale = (0.18, 0.1, 0.03); t_.data.materials.append(M['mtop']); keep(t_)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-L / 2 - 0.1, y, 0.1)); l_ = bpy.context.object
    l_.scale = (0.06, 0.04, 0.2); l_.data.materials.append(M['motor']); keep(l_)
# foam: churned water right behind the motors
for k in range(10):
    x = -L / 2 - 0.22 - k * 0.045; spread = 0.05 + k * 0.022
    for j in range(3):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.07 - k * 0.004, location=(x, (j - 1) * spread + rng.uniform(-0.03, 0.03), 0.0)); o = bpy.context.object
        o.scale = (1.3, 1.2, 0.22); o.data.materials.append(M['foam']); o['nobevel'] = 1; keep(o)
bevel_all(0.012)
aoe_light(s, 4.0)
W_PX, H_PX, SS = 230, 190, 4
frames = []
camera(s, W_PX, H_PX, SS, ox=0.5, oy=0.58)
for k in range(9):
    root.rotation_euler = (0, 0, math.radians(-45 - 22.5 * k))
    tag = '/tmp/nb%d' % k
    render(tag + '.png'); grade(tag + '.png'); pc_pass(tag + '_pc.png', {'pc'}); shadow_pass(tag + '_sh.png', size=6)
    frames.append(to_frame(tag + '.png', tag + '_pc.png', tag + '_sh.png', SS, (W_PX // 2, int(H_PX * 0.58))))
    print('angle', k, flush=True)
sid = 30122 if fast else 30121
slp.SLP(frames, comment=b'Planeadora').save('/home/claude/blender/out/%d.slp' % sid); print('saved', sid)
