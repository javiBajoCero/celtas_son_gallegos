"""Shared modelling helpers for AoE2-style buildings in Blender (1 unit = 1 tile)."""
import sys; sys.path.insert(0, '/home/claude/blender'); sys.path.insert(0, '/home/claude/work')
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
from aoe_render import *
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf'
FONT_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
U = Vector((0, 0, 1))

class Kit:
    def __init__(self, F=(0, -1, 0), R=(1, 0, 0)):
        self.F = Vector(F).normalized(); self.R = Vector(R).normalized()
    def P(self, f, r, z): return self.F * f + self.R * r + U * z
    def _rot(self, o, F=None, R=None):
        F = F or self.F; R = R or self.R
        o.rotation_euler = Matrix((R, F, U)).transposed().to_euler()
    def fin(self, o):
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return o
    def box(self, f, r, z, sf, sr, sz, m, rot=0.0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=self.P(f, r, z)); o = bpy.context.object
        o.scale = (sr, sf, sz)
        if rot:
            F = Matrix.Rotation(rot, 3, 'Z') @ self.F; R = Matrix.Rotation(rot, 3, 'Z') @ self.R; self._rot(o, F, R)
        else: self._rot(o)
        o.data.materials.append(m); return self.fin(o)
    def cyl(self, a, b, rad, m, verts=12, smooth=True):
        a, b = Vector(a), Vector(b); d = b - a
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=rad, depth=d.length, location=(a + b) / 2)
        o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(m)
        if smooth and verts >= 10: bpy.ops.object.shade_smooth()
        return o
    def sph(self, loc, rad, m, seg=12, sx=1, sy=1, sz=1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(4, seg // 2), radius=rad, location=loc); o = bpy.context.object
        o.scale = (sx, sy, sz); o.data.materials.append(m); bpy.ops.object.shade_smooth(); o['nobevel'] = 1; return o
    def plane(self, center, nrm, right, w, h, m):
        """vertical/any plane: normal nrm, width along right, height along nrm x right"""
        nrm = Vector(nrm).normalized(); right = Vector(right).normalized(); up = nrm.cross(right)
        bpy.ops.mesh.primitive_plane_add(size=1, location=center); o = bpy.context.object
        o.scale = (w, h, 1); o.rotation_euler = Matrix((right, -up if False else up, nrm)).transposed().to_euler()
        o.data.materials.append(m); o['nobevel'] = 1; return self.fin(o)
    def face_plane(self, f, r, z, w, h, m, side='F', off=0.006):
        """decal on a building face: side 'F' (front, faces down-left) or 'R' (right side, faces down-right)"""
        if side == 'F': return self.plane(self.P(f + off, r, z), self.F, self.R, w, h, m)
        return self.plane(self.P(f, r + off, z), self.R, -self.F, w, h, m)
    def hiproof(self, f, r, z, sf, sr, h, m, over=0.08):
        """hip roof over a rectangle sf x sr (along F, R) starting at height z"""
        a, b = sf / 2 + over, sr / 2 + over
        ridge = max(0.0, b - a) if b > a else 0.0
        bm = bmesh.new()
        c = self.P(f, r, z)
        def V(df, dr, dz): return bm.verts.new(c + self.F * df + self.R * dr + U * dz)
        q = [V(-a, -b, 0), V(a, -b, 0), V(a, b, 0), V(-a, b, 0)]
        if b >= a: t1, t2 = V(0, -(b - a), h), V(0, b - a, h)
        else: t1, t2 = V(-(a - b), 0, h), V(a - b, 0, h)
        if b >= a:
            bm.faces.new((q[0], q[1], t1)); bm.faces.new((q[2], q[3], t2))
            bm.faces.new((q[1], q[2], t2, t1)); bm.faces.new((q[3], q[0], t1, t2))
        else:
            bm.faces.new((q[1], q[2], t2)); bm.faces.new((q[3], q[0], t1))
            bm.faces.new((q[0], q[1], t2, t1)); bm.faces.new((q[2], q[3], t1, t2))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('roof'); bm.to_mesh(me); o = bpy.data.objects.new('roof', me)
        bpy.context.scene.collection.objects.link(o); me.materials.append(m)
        sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.05; o['nobevel'] = 1
        return o
    def patch(self, limit, z, m, jitter, size=2.0, seed=3):
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=size)
        kill = [fc for fc in bm.faces if (lambda c: max(abs(c.x), abs(c.y)) + jitter * noise.noise(c * 1.7 + Vector((seed, 1, z * 50)))
                                           + 0.06 * noise.noise(c * 6) > limit)(fc.calc_center_median())]
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        me = bpy.data.meshes.new('g'); bm.to_mesh(me); o = bpy.data.objects.new('g', me); bpy.context.scene.collection.objects.link(o)
        o.location.z = z; me.materials.append(m); o['nobevel'] = 1; return o
    def bush(self, loc, size, m, squash=0.75):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=size, location=loc); o = bpy.context.object
        for v in o.data.vertices:
            v.co *= 1 + 0.35 * noise.noise(v.co * 6 + Vector(loc) * 3); v.co.z *= squash
        o.data.materials.append(m); bpy.ops.object.shade_smooth(); o['nobevel'] = 1; return o

def text_img(path, w, h, lines, bg, fg, font=FONT, border=None, pad=0.08):
    img = Image.new('RGB', (w, h), bg); d = ImageDraw.Draw(img)
    if border: d.rectangle([4, 4, w - 5, h - 5], outline=border, width=max(3, h // 25))
    n = len(lines); lh = h * (1 - 2 * pad) / n
    for i, t in enumerate(lines):
        sz = int(lh * 0.82); f = ImageFont.truetype(font, sz)
        while d.textlength(t, font=f) > w * 0.92 and sz > 6: sz -= 2; f = ImageFont.truetype(font, sz)
        tw = d.textlength(t, font=f); d.text(((w - tw) / 2, h * pad + i * lh + (lh - sz) / 2 - sz * 0.1), t, font=f, fill=fg)
    img.save(path); return bpy.data.images.load(path)

def flag_img(path, stripes, w=300, h=200):
    img = Image.new('RGB', (w, h)); d = ImageDraw.Draw(img); y = 0; tot = sum(s for s, _ in stripes)
    for s, c in stripes:
        hh = h * s / tot; d.rectangle([0, y, w, y + hh], fill=c); y += hh
    img.save(path); return bpy.data.images.load(path)

def img_mat(name, img, rough=0.6, emit=0.0):
    m = mat(name, (1, 1, 1), rough=rough, emit=(1, 1, 1) if emit else None, emit_strength=emit, image=img); return m

def finish(W_PX, H_PX, SS, oy, out_png, pc_names, ss_shadow=True, samples=40, extra_post=None):
    s = bpy.context.scene; s.cycles.samples = samples
    camera(s, W_PX, H_PX, SS, ox=0.5, oy=oy)
    render(out_png + '.png'); grade(out_png + '.png')
    pc_pass(out_png + '_pc.png', set(pc_names))
    shadow_pass(out_png + '_sh.png', size=14) if ss_shadow else None
    return to_frame(out_png + '.png', out_png + '_pc.png', out_png + '_sh.png' if ss_shadow else None, SS, (W_PX // 2, int(H_PX * oy)))
