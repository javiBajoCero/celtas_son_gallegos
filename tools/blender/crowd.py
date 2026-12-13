import sys, pickle, random, math
sys.path.insert(0, '/home/claude/repo/tools'); sys.path.insert(0, '/home/claude/work')
import slp
from galego import render
f = pickle.load(open('/tmp/orq_frame.pkl', 'rb'))
G = '/mnt/user-data/uploads/Age2HD/resources/_common/drs/graphics/'
vil = [slp.SLP.load(G + '%d.slp' % n) for n in (1479, 1388)]
def mirror(fr):
    return fr.width, fr.height, (fr.width - 1 - fr.hotspot[0], fr.hotspot[1]), [r[::-1] for r in fr.pixels]
def scr(x, y):   # world (tile units, origin = footprint centre) -> frame px
    return int(round(f.hotspot[0] + 48 * (x + y))), int(round(f.hotspot[1] + 24 * (x - y)))
rng = random.Random(7)
spots = []
for i in range(120):
    # crowd in front of the stage: F=(0,-1) so front is negative y; spread along x
    x = rng.uniform(-2.0, 1.5); y = -rng.uniform(0.35, 2.1)
    if any((x - a) ** 2 + (y - b) ** 2 < 0.09 for a, b in spots): continue
    if (abs(x + 2.3) < 0.35 and abs(y + 1.9) < 0.35) or (abs(x - 0.9) < 0.35 and abs(y + 1.9) < 0.35): continue
    spots.append((x, y))
from PIL import Image, ImageDraw
pts = []
for X in (1.88, 2.48):
    for Y in (-2.2, 0.45):
        for Z in (0, 0.85):
            px_, py_ = scr(X, Y); pts.append((px_, py_ - Z * 58.8))
import numpy as np
hull = Image.new('1', (f.width, f.height)); dh = ImageDraw.Draw(hull)
from itertools import combinations
for a_, b_, c_ in combinations(pts, 3): dh.polygon([a_, b_, c_], fill=1)
hull = np.array(hull)
spots.sort(key=lambda p: p[0] - p[1])   # back to front
for x, y in spots:
    s = rng.choice(vil); blk = rng.choice((3, 4)); fr = s.frames[blk * 15 + rng.randrange(15)]
    w, h, (hx, hy), px = mirror(fr)       # mirrored NW/N -> faces up-right, towards the stage
    cx, cy = scr(x, y)
    if any(hull[Y_, X_] for yy in range(h) for xx in range(w) if isinstance(px[yy][xx], int)
           for X_, Y_ in [(cx - hx + xx, cy - hy + yy)] if 0 <= X_ < f.width and 0 <= Y_ < f.height): continue
    for yy in range(h):
        for xx in range(w):
            v = px[yy][xx]
            if v is None or (isinstance(v, tuple) and str(v[0]).startswith('ol')): continue
            X, Y = cx - hx + xx, cy - hy + yy
            if 0 <= X < f.width and 0 <= Y < f.height:
                if v == ('sh',) or (isinstance(v, tuple) and v[0] == 'sh'):
                    if f.pixels[Y][X] is None or f.pixels[Y][X] == ('sh',): f.pixels[Y][X] = ('sh',)
                    continue
                f.pixels[Y][X] = v
# the band on the stage deck (z = 0.42 tiles up), facing the crowd (south-west, not mirrored)
for x, y in ((-1.2, 1.0), (0.3, 1.25), (1.0, 0.95)):
    s_ = vil[0]; fr = s_.frames[1 * 15 + rng.randrange(15)]
    cx, cy = scr(x, y); cy -= int(0.42 * 58.8)
    for yy in range(fr.height):
        for xx in range(fr.width):
            v = fr.pixels[yy][xx]
            if v is None or v == ('sh',) or (isinstance(v, tuple) and str(v[0]).startswith('ol')): continue
            X, Y = cx - fr.hotspot[0] + xx, cy - fr.hotspot[1] + yy
            if 0 <= X < f.width and 0 <= Y < f.height: f.pixels[Y][X] = v
print(len(spots), 'people')
slp.SLP([f], comment=b'Orquesta Panorama').save('/home/claude/work/m/30185_blender.slp')
render(f, 2).save('/tmp/orq_crowd.png')
