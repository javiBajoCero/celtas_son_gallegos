"""Guardia Civil casa-cuartel (Celt barracks), 3x3 tiles. age 1/2/3 = feudal / castle / imperial."""
import sys; sys.path.insert(0, '/home/claude/blender')
from bkit import *
import pickle
age = int(sys.argv[1]) if len(sys.argv) > 1 else 3
rng = random.Random(4)
s = reset(); K = Kit(); P = K.P; F, R = K.F, K.R
C = to_srgb
M = {
 'yard':   tex_mat('yard', 'brick', C((168, 162, 150)), C((150, 144, 132)), rough=0.9, scale=5, grime=0.5, streaks=0, mortar=C((110, 104, 96))),
 'dirt':   tex_mat('dirt', 'noise', C((128, 104, 70)), C((98, 78, 52)), rough=1, scale=14, grime=0.3, streaks=0),
 'wall':   tex_mat('wall', 'noise', C((234, 220, 186)), C((214, 198, 160)), rough=0.85, scale=9, grime=0.55, streaks=0.4),
 'ochre':  tex_mat('ochre', 'noise', C((206, 150, 70)), C((182, 128, 56)), rough=0.85, scale=9, grime=0.5, streaks=0.3),
 'plinth': tex_mat('plinth', 'brick', C((128, 120, 110)), C((106, 98, 90)), rough=0.9, scale=7, grime=0.6, streaks=0.2, mortar=C((70, 64, 58))),
 'tile':   tex_mat('tile', 'brick', C((176, 78, 46)), C((146, 60, 36)), rough=0.75, scale=11, grime=0.5, streaks=0.2, mortar=C((90, 36, 22))),
 'glass':  tex_mat('glass', 'flat', C((30, 38, 48)), rough=0.3, metal=0.1, grime=0.2, streaks=0),
 'shut':   tex_mat('shut', 'brick', C((34, 92, 52)), C((30, 82, 46)), rough=0.6, scale=40, grime=0.4, streaks=0.2, mortar=C((18, 50, 28))),
 'iron':   tex_mat('iron', 'flat', C((30, 32, 30)), rough=0.5, metal=0.6, grime=0.2, streaks=0),
 'wood':   tex_mat('wood', 'wave', C((112, 72, 40)), C((76, 46, 24)), rough=0.8, scale=4, grime=0.4, streaks=0.2),
 'steel':  tex_mat('steel', 'noise', C((196, 198, 204)), C((160, 162, 170)), rough=0.35, metal=0.8, scale=20, grime=0.3, streaks=0.2),
 'bale':   tex_mat('bale', 'noise', C((236, 234, 226)), C((208, 204, 194)), rough=0.5, scale=30, grime=0.5, streaks=0),
 'hash':   tex_mat('hash', 'noise', C((150, 110, 66)), C((120, 86, 50)), rough=0.6, scale=30, grime=0.5, streaks=0),
 'leaf':   tex_mat('leaf', 'noise', C((64, 112, 40)), C((30, 66, 22)), rough=0.9, scale=25, grime=0.7, streaks=0),
 'pallet': tex_mat('pallet', 'wave', C((176, 140, 90)), C((140, 106, 64)), rough=0.9, scale=6, grime=0.5, streaks=0),
 'pc':     mat('pc', C((40, 90, 230)), rough=0.4),
 'carw':   tex_mat('carw', 'flat', C((244, 244, 244)), rough=0.25, metal=0.2, grime=0.25, streaks=0),
 'carg':   tex_mat('carg', 'flat', C((20, 110, 60)), rough=0.3, metal=0.2, grime=0.2, streaks=0),
 'tyre':   tex_mat('tyre', 'flat', C((22, 22, 24)), rough=0.9, grime=0.2, streaks=0),
 'blue':   mat('blue', C((60, 120, 255)), emit=C((60, 140, 255)), emit_strength=5),
 'lamp':   mat('lamp', C((255, 236, 180)), emit=C((255, 236, 180)), emit_strength=3),
}
M['sign'] = img_mat('sign', text_img('/tmp/gc_sign.png', 900, 140, ['GUARDIA CIVIL'], (236, 224, 192), (16, 84, 44), font=FONT_SERIF, pad=0.02), rough=0.8)
M['motto'] = img_mat('motto', text_img('/tmp/gc_motto.png', 800, 120, ['TODO POR LA PATRIA'], (236, 224, 192), (40, 36, 30), font=FONT_SERIF), rough=0.8)
M['flag'] = img_mat('flag', flag_img('/tmp/es.png', [(1, (198, 11, 30)), (2, (255, 196, 0)), (1, (198, 11, 30))]), rough=0.9)
M['gcdoor'] = img_mat('gcdoor', text_img('/tmp/gc_car.png', 600, 120, ['GUARDIA CIVIL'], (20, 110, 60), (250, 250, 250)), rough=0.3)

# ground: paved yard with a broken edge
K.patch(1.55, 0.0, M['dirt'], 0.3, size=2.0)
K.patch(1.35, 0.012, M['yard'], 0.22, size=2.0, seed=5)

# main building: two storeys, L-shaped (front block + side wing)
BF, BR = -0.55, -0.15          # centre of the main block
SF_, SR_ = 1.6, 2.2; H1 = 0.62; NFL = 2
K.box(BF, BR, 0.07, SF_ + 0.04, SR_ + 0.04, 0.14, M['plinth'])
K.box(BF, BR, 0.14 + H1 * NFL / 2, SF_, SR_, H1 * NFL, M['wall'])
ztop = 0.14 + H1 * NFL
K.box(BF, BR, 0.14 + H1, SF_ + 0.03, SR_ + 0.03, 0.05, M['ochre'])            # floor band
K.box(BF, BR, ztop - 0.03, SF_ + 0.05, SR_ + 0.05, 0.07, M['ochre'])            # cornice
for (df, dr) in ((1, 1), (1, -1), (-1, 1), (-1, -1)):                           # ochre corner quoins
    for k in range(7):
        w = 0.14 if k % 2 == 0 else 0.1
        K.box(BF + df * (SF_ / 2 - 0.035), BR + dr * (SR_ / 2 - w / 2 + 0.01), 0.2 + k * 0.17, 0.08, w, 0.13, M['ochre'])
K.box(BF, BR, ztop + 0.03, SF_ + 0.02, SR_ + 0.02, 0.03, M['pc'])            # player-colour eave band
K.hiproof(BF, BR, ztop + 0.05, SF_, SR_, 0.62, M['tile'], over=0.12)
# front face windows (face F at f = BF + SF_/2) and right face windows
ff = BF + SF_ / 2; rf = BR + SR_ / 2
def window(face, u, z, w=0.26, h=0.36, balcony=False):
    if face == 'F':
        K.box(ff + 0.004, u, z, 0.01, w + 0.06, h + 0.06, M['ochre'])
        K.box(ff + 0.012, u, z, 0.01, w, h, M['glass'])
        for sd in (-1, 1): K.box(ff + 0.03, u + sd * (w / 2 + 0.07), z, 0.02, 0.13, h, M['shut'])
        if balcony:
            K.box(ff + 0.13, u, z - h / 2 - 0.03, 0.26, w + 0.2, 0.04, M['plinth'])
            for k in range(9): K.cyl(P(ff + 0.24, u - (w + 0.16) / 2 + k * (w + 0.16) / 8, z - h / 2), P(ff + 0.24, u - (w + 0.16) / 2 + k * (w + 0.16) / 8, z - h / 2 + 0.18), 0.008, M['iron'], 5)
            K.box(ff + 0.24, u, z - h / 2 + 0.18, 0.02, w + 0.18, 0.015, M['iron'])
    else:
        K.box(u, rf + 0.004, z, w + 0.06, 0.01, h + 0.06, M['ochre'])
        K.box(u, rf + 0.012, z, w, 0.01, h, M['glass'])
        for sd in (-1, 1): K.box(u + sd * (w / 2 + 0.07), rf + 0.03, z, 0.13, 0.02, h, M['shut'])
        K.box(u, rf + 0.06, z - h / 2 - 0.02, w + 0.1, 0.1, 0.03, M['plinth'])
for u in (BR - 0.75, BR + 0.75):
    window('F', u, 0.14 + H1 * 0.55)
for u in (BR - 0.75, BR, BR + 0.75):
    window('F', u, 0.14 + H1 * 1.5)
for u in (BF - 0.45, BF + 0.35):
    window('R', u, 0.14 + H1 * 0.55); window('R', u, 0.14 + H1 * 1.5)
# entrance: door with stone frame, sign, motto, lamp
K.box(ff + 0.02, BR, 0.14 + 0.25, 0.04, 0.46, 0.52, M['plinth'])
K.box(ff + 0.035, BR, 0.14 + 0.23, 0.02, 0.34, 0.46, M['wood'])
K.box(ff + 0.05, BR, 0.1, 0.24, 0.5, 0.04, M['plinth'])          # step
K.face_plane(ff + 0.022, BR, 0.14 + H1 + 0.05, 1.6, 0.2, M['sign'])
for sd in (-1, 1): K.sph(P(ff + 0.08, BR + sd * 0.3, 0.14 + 0.5), 0.035, M['lamp'])
# flag on the balcony
pole_a = P(ff + 0.02, BR - 0.98, 0.14 + H1 + 0.45); pole_b = pole_a + (F * 0.35 + U * 0.6)
K.cyl(pole_a, pole_b, 0.012, M['steel'], 6)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=12, y_subdivisions=4, size=1, location=(0, 0, 0)); fl = bpy.context.object
for v in fl.data.vertices:
    x = v.co.x + 0.5; v.co = Vector((x * 0.55, 0, (v.co.y) * 0.36)) + Vector((0, 0.04 * math.sin(x * 7) * x, 0))
fl.location = pole_b - U * 0.2; fl.rotation_euler = Matrix((R, F, U)).transposed().to_euler()
fl.rotation_euler.z += math.radians(-35); fl.data.materials.append(M['flag']); fl['nobevel'] = 1
bpy.ops.object.shade_smooth()
# rear wing (stable/garage), lower, behind on the right
K.box(BF - 0.3, BR + 1.3 + 0.2, 0.14 + 0.32, 1.0, 0.55, 0.64, M['wall'])
K.box(BF - 0.3, BR + 1.3 + 0.2, 0.07, 1.04, 0.59, 0.14, M['plinth'])
K.hiproof(BF - 0.3, BR + 1.5, 0.78, 1.0, 0.55, 0.3, M['tile'], over=0.08)
K.box(BF - 0.05, BR + 1.5 + 0.28, 0.4, 0.5, 0.02, 0.48, M['shut'])   # garage door
# perimeter: low wall with green railing along the front edge, gate posts
for (a, b) in ((-1.35, -0.35), (0.35, 1.35)):
    c = (a + b) / 2
    K.box(1.18, c, 0.1, 0.1, b - a, 0.2, M['wall'])
    K.box(1.18, c, 0.205, 0.12, b - a + 0.02, 0.02, M['ochre'])
    n = int((b - a) / 0.08)
    for k in range(n + 1): K.cyl(P(1.18, a + k * (b - a) / n, 0.21), P(1.18, a + k * (b - a) / n, 0.42), 0.007, M['shut'], 5)
    K.box(1.18, c, 0.42, 0.02, b - a, 0.02, M['shut'])
for r_ in (-0.35, 0.35): K.box(1.18, r_, 0.25, 0.14, 0.14, 0.5, M['ochre'])
# seized fardos on a pallet by the door (the 'polvo' joke)
def pallet(f, r, rows=2, kind='bale'):
    K.box(f, r, 0.05, 0.42, 0.42, 0.06, M['pallet'])
    for lz in range(rows):
        for i in range(2):
            for j in range(2):
                K.box(f - 0.1 + i * 0.2, r - 0.1 + j * 0.2, 0.13 + lz * 0.1, 0.19, 0.19, 0.09, M[kind if (i + j + lz) % 3 else 'hash'])
pallet(0.5, -1.05, 2)
if age >= 2:   # sentry box (garita) at the gate + barrier
    K.box(0.95, -0.66, 0.3, 0.3, 0.3, 0.6, M['wall'])
    K.box(0.95, -0.66, 0.62, 0.36, 0.36, 0.05, M['shut'])
    K.box(1.105, -0.66, 0.38, 0.01, 0.2, 0.18, M['glass'])
    K.box(1.18, 0.0, 0.32, 0.04, 0.7, 0.04, M['carw'])
    for k in range(4): K.box(1.18, -0.28 + k * 0.18, 0.32, 0.045, 0.08, 0.045, M['pc'])
    pallet(0.48, -0.55, 3)
if age >= 3:   # patrol car: white with green band, blue lights
    cf, cr = 0.72, 0.78
    K_F, K_R = K.F, K.R; K.F, K.R = K_R, K_F * -1   # car parked along the facade, nose to the right
    cf, cr = cr, -cf
    K.box(cf, cr, 0.17, 0.82, 0.36, 0.2, M['carw'])
    K.box(cf - 0.05, cr, 0.33, 0.45, 0.32, 0.14, M['glass'])
    K.box(cf - 0.05, cr, 0.405, 0.42, 0.3, 0.02, M['carw'])
    K.box(cf, cr + 0.181, 0.19, 0.8, 0.005, 0.06, M['carg'])
    K.box(cf, cr - 0.181, 0.19, 0.8, 0.005, 0.06, M['carg'])
    K.box(cf + 0.411, cr, 0.17, 0.005, 0.34, 0.06, M['carg'])
    K.box(cf - 0.05, cr, 0.425, 0.08, 0.24, 0.03, M['blue'])
    for df in (-0.25, 0.25):
        for dr in (-0.17, 0.17): K.cyl(P(cf + df, cr + dr - 0.03, 0.08), P(cf + df, cr + dr + 0.03, 0.08), 0.08, M['tyre'], 14)
    for dr in (-0.12, 0.12): K.box(cf + 0.41, cr + dr, 0.2, 0.01, 0.06, 0.03, M['lamp'])
    K.F, K.R = K_F, K_R
# greenery
for (f_, r_, sz) in ((-1.25, -1.3, 0.2), (1.25, 1.3, 0.14), (-1.3, 0.9, 0.16), (0.2, -1.35, 0.13), (1.2, -1.25, 0.16)):
    K.bush(P(f_, r_, sz * 0.4), sz, M['leaf'])
bevel_all(0.015)
aoe_light(s, 4.0)
W_PX, H_PX, SS = 330, 330, 3
fr = finish(W_PX, H_PX, SS, 0.62, '/tmp/cu%d' % age, ['pc'])
pickle.dump(fr, open('/tmp/cu%d.pkl' % age, 'wb')); print('frame', fr.width, fr.height, fr.hotspot)
