import sys, time, math, numpy as np
sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, '/home/claude/work'); sys.path.insert(0, '/home/claude/repo/tools')
from unit_blender import Scene
import slp
import suitman, hurzos, gaitero

def _find(b, part, kind=None):
    return next((pr for pr in b.prims if pr[4] == part and (kind is None or pr[0] == kind)), None)

# ---------------- Feijoo ----------------
def col_feijoo(b, pt, P):
    C = suitman.COL
    if pt == 'head':
        h = _find(b, 'head', 'ell'); q = P - h[1]; ax = h[2]
        lat, fw, upc = q @ ax[0], q @ ax[1], q @ ax[2]
        col = C['skin']
        if upc > 2.6 or fw < -1.5 or (upc > 1.0 and abs(lat) > 3.6) or (abs(lat) > 4.2 and fw < 1.0): col = C['hair']
        if fw > 3.0:
            for s in (1, -1):
                dd = math.hypot(lat - 2.0 * s, (upc - 0.6) * 1.2)
                if dd < 1.7: col = C['glass'] if dd > 0.9 else C['lens']
            if abs(lat) < 0.6 and abs(upc - 0.8) < 0.5: col = C['glass']
            if upc < -2.6 and abs(lat) < 1.6 and fw > 3.8: col = (150, 90, 80)
        if 0.5 < fw <= 3.0 and abs(upc - 0.6) < 0.5 and abs(lat) > 3.0: col = C['glass']
        return col
    if pt == 'suit':
        t = next((pr for pr in b.prims if pr[0] == 'ell' and pr[4] == 'suit' and pr[3][2] > 9), None)
        if t is not None:
            q = P - t[1]; ax = t[2]; lat, fw, upc = q @ ax[0], q @ ax[1], q @ ax[2]
            if fw > 2.0 and 0.5 < upc < 10.5 and abs(lat) < max(0.0, (upc - 0.5) * 0.42):
                return 'pc' if abs(lat) < 1.0 and upc < 8.8 else C['shirt']
        return C['suit']
    return C.get(pt, C['skin'])
R_FEIJOO = {'suit': 0.55, 'shirt': 0.5, 'shoe': 0.25, 'glass': 0.2, 'lens': 0.1, 'hair': 0.7, 'skin': 0.55, 'nose': 0.5, 'head': 0.55, 'tie': 0.4}

# ---------------- Hurzos ----------------
def col_hurzos(b, pt, P):
    C = hurzos.COL; col = C.get(pt, C['skin'])
    if pt == 'head':
        h = _find(b, 'head'); q = P - h[1]; lat, fw, upc = q @ h[2][0], q @ h[2][1], q @ h[2][2]
        col = C['skin']
        if upc > 2.2 or (fw < -1.0 and upc > -2.5): col = C['hair']
        if upc < -1.2 and fw > 0.5: col = C['hair']
        if fw > 3.4 and abs(upc - 0.6) < 0.6 and 1.0 < abs(lat) < 2.8: col = (20, 16, 14)
        if fw > 4.2 and abs(lat) < 1.0 and -0.8 < upc < 0.6: col = (200, 140, 110)
    elif pt == 'uarm_r':
        a = _find(b, 'uarm_r'); A, B = a[1], a[2]; t = np.clip((P - A) @ (B - A) / ((B - A) @ (B - A)), 0, 1)
        col = C['skin']
        if 0.25 < t < 0.8:
            seg = int(t * 14)
            if seg % 2 == 0 or abs((P - A)[2] % 2.2) < 0.7: col = C['ink']
    if pt in ('cat', 'cathead', 'cattail'):
        col = (226, 136, 52)
        if (P[0] * 0.7 + P[1] * 0.5 + P[2]) % 3.6 < 1.1 and pt != 'cathead': col = (170, 84, 26)
        if pt == 'cathead':
            q = P - _find(b, 'cathead')[1]; fw = q @ b.f
            if fw > 2.2 and abs(q[2] - 0.4) < 1.0 and 0.6 < abs(q @ b.r) < 2.4: col = (60, 160, 50)
            if fw > 3.0 and abs(q @ b.r) < 0.6 and q[2] < 0.2: col = (230, 130, 140)
    return col
R_HURZOS = {'skin': 0.45, 'head': 0.5, 'uarm_r': 0.45, 'shoe': 0.5, 'chain': 0.15, 'shorts': 0.55, 'cat': 0.9, 'cathead': 0.9, 'cattail': 0.9}

# ---------------- Gaiteiro ----------------
def col_gaiteiro(b, pt, P):
    C = gaitero.COL; col = C.get(pt, C['skin'])
    if pt == 'head':
        h = _find(b, 'head'); q = P - h[1]; lat, fw, upc = q @ h[2][0], q @ h[2][1], q @ h[2][2]
        col = C['skin']
        if fw < -1.5 and upc > -2.5: col = C['hair']
        if fw > 3.3 and abs(upc - 0.6) < 0.6 and 0.9 < abs(lat) < 2.6: col = (24, 18, 14)
        if fw > 3.6 and upc < -2.4 and abs(lat) < 1.4: col = (150, 90, 80)
    return col
R_GAITEIRO = {'bag': 0.85, 'wood': 0.35, 'ivory': 0.3, 'hat': 0.7, 'trim': 0.6, 'shoe': 0.25, 'gold': 0.15, 'vest': 0.75}

def run(which, only=None):
    S = Scene(samples=20)
    t0 = time.time()
    if which == 'feijoo':
        po, cf, rg, dims, name = suitman.pose, col_feijoo, R_FEIJOO, (150, 130, 75, 100), b'Feijoo'
        sets = {30061: [(dict(idle=k / 6), True) for k in range(6)], 30062: [(dict(walk=k / 10), True) for k in range(10)],
                30063: [(dict(fall=min(1.0, (k + 1) / 8) ** 1.6), k < 6) for k in range(10)], 30064: [(dict(fall=1.0), False)] * 5}
    elif which in ('hurzos', 'elite'):
        el = which == 'elite'
        po = lambda a, **kw: hurzos.pose(a, elite=el, **kw); cf, rg, dims, name = col_hurzos, R_HURZOS, (170, 160, 85, 128), b'Hurzos'
        S.sh_off, S.sh_rx, S.sh_ry = 5, 13.0, 5.0
        base = 30171 if el else 30161
        sets = {base: [(dict(idle=k / 8), True) for k in range(8)], base + 1: [(dict(walk=k / 12), True) for k in range(12)],
                base + 2: [(dict(punch=k / 12), True) for k in range(12)],
                base + 3: [(dict(fall=min(1.0, (k + 1) / 8) ** 1.6), k < 6) for k in range(10)]}
        if not el: sets[30165] = [(dict(fall=1.0), False)] * 5
    elif which == 'gaiteiro':
        po, cf, rg, dims, name = gaitero.pose, col_gaiteiro, R_GAITEIRO, (150, 140, 75, 108), b'Gaiteiro'
        sets = {30201: [(dict(idle=k / 6), True) for k in range(6)], 30202: [(dict(walk=k / 10), True) for k in range(10)],
                30203: [(dict(play=k / 10), True) for k in range(10)], 30204: [(dict(fall=min(1.0, (k + 1) / 8) ** 1.6), k < 6) for k in range(10)],
                30205: [(dict(fall=1.0), False)] * 5, 30206: [(dict(relic=True), True)], 30207: [(dict(walk=k / 10, relic=True), True) for k in range(10)]}
    for sid, spec in sets.items():
        if only and sid not in only: continue
        frames = []
        for a in range(5):
            cache = {}
            for kw, sh in spec:
                key = (repr(sorted(kw.items())), sh)
                if key not in cache: cache[key] = S.frame(po(a, **kw), cf, rg, *dims, shadow=sh)
                frames.append(cache[key])
        slp.SLP(frames, comment=name).save(f'/home/claude/blender/out/{sid}.slp')
        print(sid, len(frames), 'frames', round(time.time() - t0), 's', flush=True)

if __name__ == '__main__':
    run(sys.argv[1], [int(x) for x in sys.argv[2:]] or None)
