"""Render suitman-style Bodies (caps / ellipsoids / boxes, 1 world unit = 1 game pixel) with Blender Cycles.
Detail colours come from a per-unit colour function evaluated at every vertex (vertex colours),
player colour from a per-vertex mask. Two renders per frame: beauty (+ shadow catcher) and a mask pass."""
import sys; sys.path.insert(0, '/home/claude/work'); sys.path.insert(0, '/home/claude/repo/tools')
import bpy, bmesh, math, numpy as np
from mathutils import Matrix, Vector
import slp
from galego import near, PAL

ALPHA = math.radians(30)
W_ = np.array([0, -math.cos(ALPHA), -math.sin(ALPHA)])
E1 = np.array([1.0, 0, 0]); E2 = np.array([0, -math.sin(ALPHA), math.cos(ALPHA)])
LIGHT = np.array([0.5, 0.3, 0.9]); LIGHT /= np.linalg.norm(LIGHT)
SS = 4
PC_RGB = (0.03, 0.10, 0.75)

def srgb2lin(c): return tuple((x / 255) ** 2.2 for x in c)

class Scene:
    def __init__(self, samples=20):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s = self.s = bpy.context.scene
        s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples
        s.cycles.use_denoising = True; s.render.film_transparent = True
        s.view_settings.view_transform = 'Standard'; s.render.use_persistent_data = True
        s.cycles.max_bounces = 4
        s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
        bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.6, 0.68, 0.85, 1); bg.inputs[1].default_value = 0.75
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = 4.6; l.angle = math.radians(4); l.color = (1.0, 0.95, 0.86)
        o = bpy.data.objects.new('sun', l); s.collection.objects.link(o)
        o.rotation_euler = Vector(tuple(-LIGHT)).to_track_quat('-Z', 'Y').to_euler()
        cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'; cam.clip_end = 2000
        self.cam = bpy.data.objects.new('cam', cam); s.collection.objects.link(self.cam); s.camera = self.cam
        self.cam.rotation_euler = Matrix((Vector(-E1), Vector(E2), Vector(-W_))).transposed().to_euler()
        bpy.ops.mesh.primitive_plane_add(size=110, location=(-25, 10, 0)); self.catcher = bpy.context.object
        self.catcher.is_shadow_catcher = True
        # materials: one beauty material driven by vertex colours, one mask material
        self.mat = bpy.data.materials.new('vc'); self.mat.use_nodes = True
        nt = self.mat.node_tree; N, L = nt.nodes, nt.links; p = N['Principled BSDF']
        a = N.new('ShaderNodeVertexColor'); a.layer_name = 'col'
        pm = N.new('ShaderNodeVertexColor'); pm.layer_name = 'pcm'
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        L.new(pm.outputs['Color'], mx.inputs['Factor']); L.new(a.outputs['Color'], mx.inputs[6]); mx.inputs[7].default_value = (*PC_RGB, 1)
        ao = N.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = 3.0; ao.samples = 6
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.6; L.new(ao.outputs['AO'], mr.inputs['Value'])
        mul = N.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1
        cc = N.new('ShaderNodeCombineColor'); [L.new(mr.outputs[0], cc.inputs[i]) for i in range(3)]
        L.new(mx.outputs[2], mul.inputs[6]); L.new(cc.outputs[0], mul.inputs[7]); L.new(mul.outputs[2], p.inputs['Base Color'])
        # roughness from vertex colour alpha (shiny bits: glasses, chain, shoes)
        L.new(a.outputs['Alpha'], p.inputs['Roughness'])
        self.mask = bpy.data.materials.new('mask'); self.mask.use_nodes = True
        nt = self.mask.node_tree; N, L = nt.nodes, nt.links
        for n in list(N):
            if n.type != 'OUTPUT_MATERIAL': N.remove(n)
        em = N.new('ShaderNodeEmission'); pm = N.new('ShaderNodeVertexColor'); pm.layer_name = 'pcm'
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.4; L.new(pm.outputs['Color'], mr.inputs['Value'])
        L.new(mr.outputs[0], em.inputs['Strength']); em.inputs['Color'].default_value = (1, 1, 1, 1)
        L.new(em.outputs[0], N['Material Output'].inputs['Surface'])
        self.objs = []
        self.sh_off, self.sh_rx, self.sh_ry = 4, 10.0, 4.0

    def set_view(self, W, H, ox, oy):
        s = self.s; s.render.resolution_x = W * SS; s.render.resolution_y = H * SS
        self.cam.data.ortho_scale = max(W, H)
        self.cam.data.sensor_fit = 'HORIZONTAL' if W >= H else 'VERTICAL'
        c = (W / 2 - ox) * E1 + (oy - H / 2) * E2
        self.cam.location = tuple(c - 300 * W_)

    def clear(self):
        for o in self.objs: bpy.data.objects.remove(o, do_unlink=True)
        for m in list(bpy.data.meshes):
            if m.users == 0: bpy.data.meshes.remove(m)
        self.objs = []

    def build(self, b, colfn, rough):
        bm = bmesh.new(); bm.verts.layers.string.new('part')
        for pr in b.prims:
            kind = pr[0]
            if kind == 'cap':
                _, A, B, r, part = pr
                d = B - A; L = float(np.linalg.norm(d))
                seg, hr = 16, 5
                cuts = max(1, int(L / 1.5))
                prof = []   # (z, radius) along the local axis
                for i in range(hr, 0, -1):
                    t = math.pi / 2 * i / hr; prof.append((-r * math.sin(t), r * math.cos(t)))
                for i in range(cuts + 1): prof.append((L * i / cuts, r))
                for i in range(1, hr + 1):
                    t = math.pi / 2 * i / hr; prof.append((L + r * math.sin(t), r * math.cos(t)))
                q = Vector(tuple(d / (L + 1e-9))).to_track_quat('Z', 'Y').to_matrix()
                Av = Vector(tuple(A))
                bot = bm.verts.new(Av + q @ Vector((0, 0, -r))); top = bm.verts.new(Av + q @ Vector((0, 0, L + r)))
                rings = []
                for z, rr in prof:
                    rings.append([bm.verts.new(Av + q @ Vector((rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg), z))) for k in range(seg)])
                for k in range(seg):
                    k2 = (k + 1) % seg
                    bm.faces.new((bot, rings[0][k2], rings[0][k]))
                    bm.faces.new((top, rings[-1][k], rings[-1][k2]))
                    for i in range(len(rings) - 1):
                        bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
                allv = [bot, top] + [v for rg in rings for v in rg]
                self._tag(bm, allv, part)
            elif kind == 'ell':
                _, C, ax, rad, part = pr
                g = bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=16, radius=1.0)['verts']
                M3 = Matrix([list(ax[0] * rad[0]), list(ax[1] * rad[1]), list(ax[2] * rad[2])]).transposed()
                M_ = Matrix.Translation(Vector(tuple(C))) @ M3.to_4x4()
                bmesh.ops.transform(bm, matrix=M_, verts=g); self._tag(bm, g, part)
            elif kind == 'box':
                _, C, ax, hs, part = pr
                g = bmesh.ops.create_cube(bm, size=2.0)['verts']
                M3 = Matrix([list(ax[0] * hs[0]), list(ax[1] * hs[1]), list(ax[2] * hs[2])]).transposed()
                bmesh.ops.transform(bm, matrix=Matrix.Translation(Vector(tuple(C))) @ M3.to_4x4(), verts=g); self._tag(bm, g, part)
        # vertex colours
        col = bm.loops.layers.color.new('col'); pcm = bm.loops.layers.color.new('pcm')
        partl = bm.verts.layers.string.get('part')
        cache = {}
        for f in bm.faces:
            for lp in f.loops:
                v = lp.vert
                if v.index not in cache:
                    part = v[partl].decode()
                    c = colfn(b, part, np.array(v.co))
                    rg = rough.get(part, 0.6)
                    cache[v.index] = ((1, 1, 1, rg), (1, 1, 1, 1)) if c == 'pc' else ((*srgb2lin(c), rg), (0, 0, 0, 1))
                lp[col], lp[pcm] = cache[v.index]
        me = bpy.data.meshes.new('u'); bm.to_mesh(me); bm.free()
        for poly in me.polygons: poly.use_smooth = True
        o = bpy.data.objects.new('u', me); self.s.collection.objects.link(o); o.data.materials.append(self.mat)
        self.objs.append(o)

    def _tag(self, bm, verts, part):
        layer = bm.verts.layers.string.get('part') or bm.verts.layers.string.new('part')
        bm.verts.index_update()
        for v in verts: v[layer] = part.encode()

    def render(self, path):
        self.s.render.filepath = path; self.s.render.image_settings.file_format = 'PNG'; self.s.render.image_settings.color_mode = 'RGBA'
        bpy.ops.render.render(write_still=True)

    def frame(self, b, colfn, rough, W, H, ox, oy, shadow=True, outline=0.62, tmp=None):
        tmp = tmp or '/tmp/u%d' % __import__('os').getpid()
        from PIL import Image
        self.clear(); self.build(b, colfn, rough); self.set_view(W, H, ox, oy)
        self.catcher.hide_render = True
        for o in self.objs: o.material_slots[0].material = self.mat
        self.s.cycles.samples = 10; self.s.cycles.use_denoising = False
        self.render(tmp + '_b.png')
        self.catcher.hide_render = True
        for o in self.objs: o.material_slots[0].material = self.mask
        self.s.cycles.samples = 1; self.s.cycles.use_denoising = False
        self.render(tmp + '_m.png')
        bt = np.asarray(Image.open(tmp + '_b.png').convert('RGBA')).astype(np.float32)
        mk = np.asarray(Image.open(tmp + '_m.png').convert('RGBA')).astype(np.float32)
        bt, mk = bt[:, ::-1], mk[:, ::-1]   # the old ray tracer's view is mirrored; match it
        blk = lambda a: a.reshape(H, SS, W, SS, -1).mean(axis=(1, 3))
        cov = blk(mk[..., 3:4] / 255)[..., 0]
        pcv = blk((mk[..., :1] / 255) * (mk[..., 3:4] / 255))[..., 0] / np.maximum(cov, 1e-6)
        objm = (mk[..., 3:4] / 255)
        prem = blk(bt[..., :3] * objm); rgb = prem / np.maximum(cov[..., None], 1e-6)
        shad = blk((bt[..., 3:4] / 255) * (1 - objm))[..., 0]
        # sharpen like hand-cleaned sprites
        import cv2
        rgb = np.clip(rgb + (rgb - cv2.GaussianBlur(rgb, (0, 0), 0.7)) * 0.5, 0, 255)
        px = [[None] * W for _ in range(H)]
        for y in range(H):
            for x in range(W):
                if cov[y, x] >= 0.45:
                    c = rgb[y, x]
                    if pcv[y, x] > 0.75:
                        L = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
                        px[y][x] = ('pc', int(np.clip(round(7.2 - L * 9), 1, 7)))
                    else:
                        px[y][x] = near(tuple(c))
                elif shadow and ((x - ox + self.sh_off) / self.sh_rx) ** 2 + ((y - oy) / self.sh_ry) ** 2 <= 1:
                    px[y][x] = ('sh',)   # compact AoE-style blob shadow under the feet, thrown slightly left
        if outline:
            solid = [[isinstance(v, int) or (isinstance(v, tuple) and v[0] == 'pc') for v in row] for row in px]
            for y in range(H):
                for x in range(W):
                    v = px[y][x]
                    if isinstance(v, int) and any(not (0 <= y + dy < H and 0 <= x + dx < W) or not solid[y + dy][x + dx] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        px[y][x] = near(tuple(c * outline for c in PAL[v]))
        rows = [y for y in range(H) if any(v is not None for v in px[y])]
        cols = [x for x in range(W) if any(px[y][x] is not None for y in range(H))]
        y0, y1, x0, x1 = rows[0], rows[-1], cols[0], cols[-1]
        return slp.Frame(x1 - x0 + 1, y1 - y0 + 1, (ox - x0, oy - y0), [r[x0:x1 + 1] for r in px[y0:y1 + 1]], 0)
