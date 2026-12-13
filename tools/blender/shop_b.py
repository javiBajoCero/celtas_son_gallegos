"""POPULARES storefront for the Celt castle: a real ground-floor shop set into the right wall."""
import sys; sys.path.insert(0, '/home/claude/blender')
from bkit import *
import pickle, slp
s = reset(); C = to_srgb
K = Kit(F=(1, 0, 0), R=(0, 1, 0))      # here F = out of the wall (down-right on screen), R = along the wall (up-right)
P = K.P
BLUE = (0, 92, 168)
M = {
 'plaster': tex_mat('plaster', 'noise', C((214, 208, 196)), C((188, 182, 170)), rough=0.8, scale=12, grime=0.5, streaks=0.4),
 'granite': tex_mat('granite', 'noise', C((150, 146, 140)), C((118, 114, 108)), rough=0.8, scale=40, grime=0.5, streaks=0),
 'frame':   tex_mat('frame', 'flat', C((60, 62, 66)), rough=0.35, metal=0.7, grime=0.2, streaks=0),
 'inside':  tex_mat('inside', 'brick', C((120, 96, 72)), C((96, 76, 56)), rough=0.5, scale=10, grime=0.3, streaks=0, mortar=C((150, 120, 90))),
 'glass':   tex_mat('glass', 'flat', C((60, 80, 96)), rough=0.08, metal=0.3, grime=0.1, streaks=0),
 'blue':    tex_mat('blue', 'flat', C(BLUE), rough=0.4, grime=0.2, streaks=0),
 'pc':      mat('pc', C((40, 90, 230)), rough=0.4),
}
M['fascia'] = img_mat('fascia', text_img('/tmp/pop.png', 1000, 150, ['POPULARES'], BLUE, (255, 255, 255), pad=0.02), rough=0.4)
M['poster'] = img_mat('poster', text_img('/tmp/poster.png', 200, 260, ['VOTA', 'POR', 'GALICIA'], (250, 250, 250), BLUE), rough=0.6)
Lw, Hh, D = 1.9, 0.9, 0.1
def B(f, r, z, sf, sr, sz, m): return K.box(f, r, z, sf, sr, sz, m)
B(-D / 2, Lw / 2, Hh / 2, D, Lw, Hh, M['plaster'])                      # shop body against the castle wall
B(0.01, Lw / 2, 0.035, 0.08, Lw + 0.04, 0.07, M['granite'])             # granite plinth / step
B(0.005, Lw / 2, Hh - 0.14, 0.04, Lw, 0.26, M['blue'])                   # fascia board
K.face_plane(0.032, Lw / 2, Hh - 0.14, Lw * 0.97, 0.24, M['fascia'], side='F', off=0.0)
B(0.03, Lw / 2, Hh - 0.285, 0.07, Lw + 0.02, 0.025, M['pc'])             # player-colour trim under the fascia
# glazing: two big windows and a glass door, lit from inside
for (r0, r1, door) in ((0.08, 0.78, False), (0.86, 1.12, True), (1.2, 1.82, False)):
    w = r1 - r0; c = (r0 + r1) / 2; z0 = 0.08 if door else 0.16; z1 = Hh - 0.3
    B(0.003, c, (z0 + z1) / 2, 0.006, w, z1 - z0, M['inside'])
    for rr in (r0, r1): B(0.01, rr, (z0 + z1) / 2, 0.03, 0.025, z1 - z0, M['frame'])
    B(0.01, c, z1, 0.03, w, 0.025, M['frame']); B(0.01, c, z0, 0.03, w, 0.025, M['frame'])
    if not door:
        B(0.01, c, (z0 + z1) / 2, 0.03, 0.015, z1 - z0, M['frame'])
        K.face_plane(-0.008, r0 + w * 0.25, (z0 + z1) / 2, 0.15, 0.2, M['poster'], side='F', off=0.0)
bevel_all(0.006)
aoe_light(s, 4.0)
W_PX, H_PX, SS = 160, 120, 4
s.cycles.samples = 40
camera(s, W_PX, H_PX, SS, ox=0.25, oy=0.85)
render('/tmp/shop.png'); grade('/tmp/shop.png'); pc_pass('/tmp/shop_pc.png', {'pc'})
f = to_frame('/tmp/shop.png', '/tmp/shop_pc.png', None, SS, (int(W_PX * 0.25), int(H_PX * 0.85)))
pickle.dump(f, open('/tmp/shop.pkl', 'wb')); print('shop', f.width, f.height, f.hotspot)
