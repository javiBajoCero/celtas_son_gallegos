"""Pulpo chiringuito next to the Celt trebuchet + spinning octopus projectile, rendered in Blender."""
import sys; sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, '/home/claude/work')
from bkit import *
import pickle, slp, copy
s = reset(); K = Kit(); P = K.P; F, R = K.F, K.R; C = to_srgb
M = {
 'pole':   tex_mat('pole', 'wave', C((122, 86, 50)), C((88, 60, 32)), rough=0.85, scale=3, grime=0.4, streaks=0.2),
 'thatch': tex_mat('thatch', 'wave', C((198, 172, 112)), C((142, 116, 70)), rough=1.0, scale=26, grime=0.6, streaks=0.4),
 'wood':   tex_mat('wood', 'brick', C((150, 100, 56)), C((128, 84, 46)), rough=0.8, scale=14, grime=0.5, streaks=0.2, mortar=C((70, 46, 24))),
 'top':    tex_mat('top', 'wave', C((196, 158, 108)), C((170, 132, 86)), rough=0.7, scale=5, grime=0.4, streaks=0),
 'pot':    tex_mat('pot', 'noise', C((210, 116, 56)), C((170, 84, 36)), rough=0.3, metal=0.9, scale=14, grime=0.4, streaks=0.2),
 'octo':   tex_mat('octo', 'noise', C((200, 56, 66)), C((160, 36, 50)), rough=0.4, scale=30, grime=0.4, streaks=0),
 'plate':  tex_mat('plate', 'wave', C((206, 166, 112)), C((176, 136, 86)), rough=0.6, scale=4, grime=0.3, streaks=0),
 'skin':   tex_mat('skin', 'flat', C((224, 174, 140)), rough=0.6, grime=0.3, streaks=0),
 'dress':  tex_mat('dress', 'flat', C((40, 40, 50)), rough=0.8, grime=0.3, streaks=0),
 'apron':  tex_mat('apron', 'flat', C((240, 240, 236)), rough=0.8, grime=0.3, streaks=0),
 'scarf':  tex_mat('scarf', 'flat', C((200, 30, 40)), rough=0.8, grime=0.3, streaks=0),
 'steam':  mat('steam', C((240, 240, 240)), rough=1, emit=C((230, 230, 230)), emit_strength=0.6),
 'fire':   mat('fire', C((255, 140, 30)), emit=C((255, 120, 20)), emit_strength=6),
 'barrel': tex_mat('barrel', 'brick', C((120, 78, 42)), C((104, 66, 34)), rough=0.8, scale=18, grime=0.5, streaks=0.2, mortar=C((50, 34, 20))),
 'pc':     mat('pc', C((40, 90, 230)), rough=0.5),
}
M['sign'] = img_mat('sign', text_img('/tmp/pulpo.png', 500, 140, ['PULPO Á FEIRA'], (246, 238, 214), (170, 30, 40)), rough=0.7)
SC = 0.62   # overall size in tiles
def p(f, r, z): return P(f * SC, r * SC, z * SC)
for a in (-0.45, 0.45):
    for b in (-0.4, 0.4): K.cyl(p(a, b, 0), p(a, b, 1.15), 0.025, M['pole'], 8)
K.hiproof(0, 0, 1.12 * SC, 1.05 * SC, 0.95 * SC, 0.36 * SC, M['thatch'], over=0.08)
# counter on the front side (faces the viewer, down-left): player colour front panel, wooden top
K.box(0.58 * SC, 0, 0.22 * SC, 0.16 * SC, 0.95 * SC, 0.44 * SC, M['wood'])
K.box(0.67 * SC, 0, 0.22 * SC, 0.01, 0.85 * SC, 0.3 * SC, M['pc'])
K.box(0.58 * SC, 0, 0.455 * SC, 0.24 * SC, 1.02 * SC, 0.03 * SC, M['top'])
K.face_plane(0.0, 0, 1.03 * SC, 0.95 * SC, 0.2 * SC, M['sign'], side='F', off=0.66 * SC)
# copper pot on a fire with octopus tentacles poking out, steam rising
pot = p(0.62, -0.78, 0)
K.cyl(pot, pot + U * 0.1, 0.12, M['fire'], 10)
K.cyl(pot + U * 0.08, pot + U * 0.3, 0.13, M['pot'], 18)
for k in range(5):
    a = k * 2 * math.pi / 5; d = F * math.cos(a) + R * math.sin(a)
    K.cyl(pot + U * 0.28 + d * 0.04, pot + U * 0.4 + d * 0.1, 0.018, M['octo'], 6)
for k in range(3): K.sph(pot + U * (0.48 + k * 0.12) + R * (k - 1) * 0.03, 0.05 + k * 0.015, M['steam'], 10)
# plates of pulpo on the counter
for r_ in (-0.15, 0.2):
    c = p(0.58, r_, 0.48); K.cyl(c, c + U * 0.012, 0.06, M['plate'], 16)
    for k in range(5): K.sph(c + U * 0.02 + F * 0.02 * math.cos(k) + R * 0.025 * math.sin(k * 2), 0.016, M['octo'], 6)
# the pulpeira behind the counter
c = p(0.2, 0.1, 0)
K.cyl(c, c + U * 0.26, 0.07, M['dress'], 12)
K.cyl(c + U * 0.12 + F * 0.03, c + U * 0.27 + F * 0.03, 0.055, M['apron'], 12)
K.sph(c + U * 0.33, 0.045, M['skin']); K.sph(c + U * 0.36, 0.05, M['scarf'], 12, 1, 1, 0.55)
for sd in (-1, 1): K.cyl(c + U * 0.25 + R * 0.06 * sd, c + U * 0.2 + R * 0.1 * sd + F * 0.12, 0.018, M['skin'], 6)
# barrel of Ribeiro wine at the side
b0 = p(0.15, 0.62, 0); K.cyl(b0, b0 + U * 0.2, 0.08, M['barrel'], 16)
bevel_all(0.008)
aoe_light(s, 4.0)
W_PX, H_PX, SS = 120, 120, 4
camera(s, W_PX, H_PX, SS, ox=0.5, oy=0.72)
render('/tmp/ch.png'); grade('/tmp/ch.png'); pc_pass('/tmp/ch_pc.png', {'pc'}); shadow_pass('/tmp/ch_sh.png', size=3)
kiosk = to_frame('/tmp/ch.png', '/tmp/ch_pc.png', '/tmp/ch_sh.png', SS, (W_PX // 2, int(H_PX * 0.72)))
pickle.dump(kiosk, open('/tmp/kiosk.pkl', 'wb')); print('kiosk', kiosk.width, kiosk.height, kiosk.hotspot)
