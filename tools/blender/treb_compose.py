import sys, pickle, math, numpy as np
sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, '/home/claude/work'); sys.path.insert(0, '/home/claude/repo/tools')
import slp
from suitman import Body
from unit_blender import Scene
kiosk = pickle.load(open('/tmp/kiosk.pkl', 'rb'))
def paste_on(f, k, dx, dy):
    W, H = k.width, k.height; ox, oy = k.hotspot
    x0 = f.hotspot[0] + dx - ox; y0 = f.hotspot[1] + dy - oy
    left = max(0, -x0); top = max(0, -y0); right = max(0, x0 + W - f.width); bot = max(0, y0 + H - f.height)
    nw, nh = f.width + left + right, f.height + top + bot
    Pp = [[None] * nw for _ in range(nh)]
    for y in range(f.height): Pp[y + top][left:left + f.width] = f.pixels[y]
    x0 += left; y0 += top
    for y in range(H):
        for x in range(W):
            v = k.pixels[y][x]
            if v is None: continue
            t = Pp[y0 + y][x0 + x]
            if v == ('sh',):
                if t is None: Pp[y0 + y][x0 + x] = v     # shadow only on empty ground
                continue
            Pp[y0 + y][x0 + x] = v
    hx, hy = f.hotspot[0] + left, f.hotspot[1] + top
    rows = [y for y in range(nh) if any(v is not None for v in Pp[y])]
    cols = [x for x in range(nw) if any(Pp[y][x] is not None for y in range(nh))]
    ya, yb, xa, xb = rows[0], rows[-1], cols[0], cols[-1]
    return slp.Frame(xb - xa + 1, yb - ya + 1, (hx - xa, hy - ya), [r[xa:xb + 1] for r in Pp[ya:yb + 1]], f.properties)
G = '/mnt/user-data/uploads/Age2HD/resources/_common/drs/graphics/'
DX, DY = -74, 30
for src, dst in ((1244, 30211), (1237, 30212), (1241, 30213)):
    s = slp.SLP.load(G + f'{src}.slp')
    s.frames = [paste_on(f, kiosk, DX, DY) for f in s.frames]
    s.save(f'/home/claude/blender/out/{dst}.slp'); print(dst, len(s.frames))
# spinning octopus projectile, 10 frames
def octo(k, n=10):
    b = Body(); ang = 2 * math.pi * k / n
    ax = [np.array([math.cos(ang), 0, math.sin(ang)]), np.array([0, 1.0, 0]), np.array([-math.sin(ang), 0, math.cos(ang)])]
    Cc = np.array([0, 0, 22.0])
    b.ell(Cc, ax, [5.0, 5.0, 6.0], 'head')
    for t in range(8):
        a = t * 2 * math.pi / 8; d = ax[0] * math.cos(a) + ax[1] * math.sin(a)
        mid = Cc - ax[2] * 5 + d * 5.0 + ax[2] * 1.5 * math.sin(a * 3 + ang)
        b.cap(Cc - ax[2] * 3 + d * 3.0, mid, 1.6, 'arm'); b.cap(mid, mid + d * 3.5 - ax[2] * 2.5, 1.1, 'arm')
    b.f = np.array([0, 1.0, 0]); b.r = np.array([1.0, 0, 0])
    return b
def col(b, pt, P):
    if pt == 'arm': return (226, 104, 96) if (int((P[0] + P[1] + P[2]) * 0.9) % 2) else (200, 70, 72)
    return (190, 48, 60)
S = Scene(10)
fr = [S.frame(octo(k), col, {'head': 0.35, 'arm': 0.4}, 60, 60, 30, 52, shadow=False, outline=0.6) for k in range(10)]
for f in fr: f.hotspot = (f.hotspot[0], f.hotspot[1] - 22)   # hotspot at the octopus centre, like the old projectile
slp.SLP(fr, comment=b'pulpo').save('/home/claude/blender/out/30215.slp'); print('octo', [(f.width, f.height, f.hotspot) for f in fr[:2]])
