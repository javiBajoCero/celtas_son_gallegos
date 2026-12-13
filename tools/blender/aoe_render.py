"""Blender -> AoE2 sprite pipeline.
World units: 1 = one map tile. Camera: orthographic, azimuth 45 deg, elevation 30 deg, so one tile
is 96 px wide and 48 px tall on screen, like the game. Rendered at SS x size, then area-averaged down
and quantised to the game palette. Separate passes give the player-colour mask and the ground shadow."""
import bpy, math, numpy as np, sys
sys.path.insert(0, '/home/claude/work')
from galego import slp, PAL, near

PX_PER_UNIT = 96 / math.sqrt(2)          # screen px per world unit along the camera's x axis

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
    s.cycles.samples = 48; s.cycles.use_denoising = True
    s.render.film_transparent = True
    s.view_settings.view_transform = 'Standard'
    s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
    bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.75, 0.8, 0.9, 1); bg.inputs[1].default_value = 0.55
    return s

def camera(s, w_px, h_px, ss, center=(0, 0, 0), ox=0.5, oy=0.5):
    """orthographic AoE camera covering w_px x h_px game pixels; (ox,oy) = where the world origin lands (fraction)"""
    cam = bpy.data.cameras.new('cam'); cam.type = 'ORTHO'
    cam.ortho_scale = w_px / PX_PER_UNIT
    obj = bpy.data.objects.new('cam', cam); s.collection.objects.link(obj); s.camera = obj
    el = math.radians(30); az = math.radians(45)
    # camera looks from the south-east-ish corner (screen "down" = +x+y world diagonal)
    d = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    obj.rotation_euler = (math.pi / 2 - el, 0, az)
    s.render.resolution_x = w_px * ss; s.render.resolution_y = h_px * ss
    cam.sensor_fit = 'HORIZONTAL'
    # vertical extent in world units along screen up = h/w * ortho_scale; shift so origin is at (ox, oy)
    cam.shift_x = (0.5 - ox); cam.shift_y = (oy - 0.5) * h_px / w_px
    obj.location = tuple(np.array(center) + d * 50)
    return obj

def sun(s, energy=3.2):
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = energy; l.angle = math.radians(6)
    o = bpy.data.objects.new('sun', l); s.collection.objects.link(o)
    # AoE2: lit from the right, shadows fall to the upper-left
    o.rotation_euler = (math.radians(50), 0, math.radians(45 + 70))
    return o

def mat(name, color, rough=0.6, metal=0.0, emit=None, emit_strength=4.0, noise=0.0, noise_scale=8.0, image=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; p = nt.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    if noise:
        tex = nt.nodes.new('ShaderNodeTexNoise'); tex.inputs['Scale'].default_value = noise_scale; tex.inputs['Detail'].default_value = 6
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = noise
        mix.inputs[6].default_value = (*color, 1); mix.inputs[7].default_value = (color[0] * 0.55, color[1] * 0.55, color[2] * 0.55, 1)
        nt.links.new(tex.outputs['Fac'], mix.inputs['Factor']) if False else None
        ramp = nt.nodes.new('ShaderNodeMapRange'); nt.links.new(tex.outputs['Fac'], ramp.inputs['Value'])
        ramp.inputs['From Min'].default_value = 0.3; ramp.inputs['From Max'].default_value = 0.7; ramp.inputs['To Max'].default_value = noise
        nt.links.new(ramp.outputs['Result'], mix.inputs['Factor'])
        nt.links.new(mix.outputs[2], p.inputs['Base Color'])
    if image is not None:
        it = nt.nodes.new('ShaderNodeTexImage'); it.image = image
        nt.links.new(it.outputs['Color'], p.inputs['Base Color'])
        if emit is not None:
            nt.links.new(it.outputs['Color'], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = emit_strength
    elif emit is not None:
        p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = emit_strength
    m['pc'] = 0
    return m

def to_srgb(c): return tuple(((x / 255) ** 2.2) for x in c)

def render(path):
    s = bpy.context.scene; s.render.filepath = path; s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    bpy.ops.render.render(write_still=True)

def pc_pass(path, pc_mats):
    """render again with player-colour materials as pure white emission and everything else black"""
    s = bpy.context.scene
    saved = {}
    black = bpy.data.materials.new('blk'); black.use_nodes = True
    bn = black.node_tree.nodes['Principled BSDF']; bn.inputs['Base Color'].default_value = (0, 0, 0, 1); bn.inputs['Roughness'].default_value = 1
    white = bpy.data.materials.new('wht'); white.use_nodes = True
    wn = white.node_tree.nodes['Principled BSDF']; wn.inputs['Base Color'].default_value = (0, 0, 0, 1)
    wn.inputs['Emission Color'].default_value = (1, 1, 1, 1); wn.inputs['Emission Strength'].default_value = 1
    for o in s.objects:
        if o.type != 'MESH': continue
        saved[o.name] = [sl.material for sl in o.material_slots]
        for sl in o.material_slots:
            sl.material = white if (sl.material and sl.material.name in pc_mats) else black
    samples = s.cycles.samples; s.cycles.samples = 4; s.cycles.use_denoising = False
    render(path)
    s.cycles.samples = samples; s.cycles.use_denoising = True
    for o in s.objects:
        if o.name in saved:
            for sl, m in zip(o.material_slots, saved[o.name]): sl.material = m

def shadow_pass(path, ground_z=0.0, size=12):
    """shadow catcher plane at ground level: alpha = shadow strength"""
    s = bpy.context.scene
    hidden = []
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, ground_z + 0.001)); pl = bpy.context.object
    pl.is_shadow_catcher = True
    for o in s.objects:
        if o.type == 'MESH' and o != pl:
            o.visible_camera = False; hidden.append(o)
    samples = s.cycles.samples; s.cycles.samples = 16
    render(path)
    s.cycles.samples = samples
    for o in hidden: o.visible_camera = True
    bpy.data.objects.remove(pl)

def to_frame(beauty, pcmask, shadow, ss, hotspot):
    """downscale + quantise. hotspot = (x,y) in final pixels"""
    from PIL import Image
    im = np.asarray(Image.open(beauty).convert('RGBA')).astype(float)
    H, W = im.shape[0] // ss, im.shape[1] // ss
    blk = lambda a: a[:H * ss, :W * ss].reshape(H, ss, W, ss, -1).mean(axis=(1, 3))
    a = im[..., 3:4] / 255
    prem = blk(im[..., :3] * a); alpha = blk(a)[..., 0]
    rgb = prem / np.maximum(alpha[..., None], 1e-6)
    rgb = sharpen_frame_rgb(rgb, alpha)
    pcm = blk(np.asarray(Image.open(pcmask).convert('RGBA')).astype(float)[..., :1] / 255)[..., 0]
    sh = blk(np.asarray(Image.open(shadow).convert('RGBA')).astype(float)[..., 3:4] / 255)[..., 0] if shadow else np.zeros((H, W))
    px = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            if alpha[y, x] >= 0.5:
                c = rgb[y, x]
                if pcm[y, x] > 0.5:
                    L = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
                    px[y][x] = ('pc', int(np.clip(round(7 - L * 7.5), 0, 7)))
                else:
                    px[y][x] = near(tuple(c))
            elif sh[y, x] > 0.35:
                px[y][x] = ('sh',)
    rows = [y for y in range(H) if any(v is not None for v in px[y])]
    cols = [x for x in range(W) if any(px[y][x] is not None for y in range(H))]
    y0, y1, x0, x1 = rows[0], rows[-1], cols[0], cols[-1]
    return slp.Frame(x1 - x0 + 1, y1 - y0 + 1, (hotspot[0] - x0, hotspot[1] - y0), [r[x0:x1 + 1] for r in px[y0:y1 + 1]], 0)

# ---------------- AoE2 look: textured, weathered materials ----------------
def _nodes(m):
    nt = m.node_tree; return nt, nt.nodes, nt.links, nt.nodes['Principled BSDF']

def tex_mat(name, kind, c1, c2=None, rough=0.7, metal=0.0, scale=6.0, grime=0.5, streaks=0.35, mortar=None, ao=True):
    """kind: 'brick' (cobbles/blocks/planks), 'noise', 'wave' (wood grain), 'flat'.
    Every material gets AO darkening in crevices + vertical dirt streaks, the weathered AoE2 look."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt, N, L, p = _nodes(m)
    c2 = c2 or tuple(x * 0.7 for x in c1)
    tc = N.new('ShaderNodeTexCoord')
    if kind == 'brick':
        t = N.new('ShaderNodeTexBrick'); L.new(tc.outputs['Object'], t.inputs['Vector'])
        t.inputs['Color1'].default_value = (*c1, 1); t.inputs['Color2'].default_value = (*c2, 1)
        t.inputs['Mortar'].default_value = (*(mortar or tuple(x * 0.35 for x in c2)), 1)
        t.inputs['Scale'].default_value = scale; t.inputs['Mortar Size'].default_value = 0.025
        t.inputs['Brick Width'].default_value = 0.5; t.inputs['Row Height'].default_value = 0.25
        base = t.outputs['Color']
        bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
        L.new(t.outputs['Fac'], inv.inputs[1]); L.new(inv.outputs[0], bump.inputs['Height']); L.new(bump.outputs['Normal'], p.inputs['Normal'])
    elif kind == 'wave':
        t = N.new('ShaderNodeTexWave'); L.new(tc.outputs['Object'], t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale; t.inputs['Distortion'].default_value = 6; t.inputs['Detail'].default_value = 4
        r = N.new('ShaderNodeMix'); r.data_type = 'RGBA'; L.new(t.outputs['Fac'], r.inputs['Factor'])
        r.inputs[6].default_value = (*c1, 1); r.inputs[7].default_value = (*c2, 1); base = r.outputs[2]
    elif kind == 'noise':
        t = N.new('ShaderNodeTexNoise'); L.new(tc.outputs['Object'], t.inputs['Vector'])
        t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 8
        r = N.new('ShaderNodeMix'); r.data_type = 'RGBA'; L.new(t.outputs['Fac'], r.inputs['Factor'])
        r.inputs[6].default_value = (*c1, 1); r.inputs[7].default_value = (*c2, 1); base = r.outputs[2]
    else:
        rgb = N.new('ShaderNodeRGB'); rgb.outputs[0].default_value = (*c1, 1); base = rgb.outputs[0]
    col = base
    if streaks:
        # vertical dirt streaks: noise stretched along Z
        mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (14, 14, 1.2)
        L.new(tc.outputs['Object'], mp.inputs['Vector'])
        sn = N.new('ShaderNodeTexNoise'); sn.inputs['Detail'].default_value = 3; L.new(mp.outputs[0], sn.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.45; mr.inputs['From Max'].default_value = 0.75
        mr.inputs['To Max'].default_value = streaks; L.new(sn.outputs['Fac'], mr.inputs['Value'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        L.new(mr.outputs[0], mx.inputs['Factor']); L.new(col, mx.inputs[6]); mx.inputs[7].default_value = (0.35, 0.3, 0.25, 1); col = mx.outputs[2]
    if ao and grime:
        a = N.new('ShaderNodeAmbientOcclusion'); a.inputs['Distance'].default_value = 0.35; a.samples = 8
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.0
        mr.inputs['To Min'].default_value = 1 - grime; mr.inputs['To Max'].default_value = 1.0
        L.new(a.outputs['AO'], mr.inputs['Value'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        c3 = N.new('ShaderNodeCombineColor'); [L.new(mr.outputs[0], c3.inputs[i]) for i in range(3)]
        L.new(col, mx.inputs[6]); L.new(c3.outputs[0], mx.inputs[7]); col = mx.outputs[2]
    L.new(col, p.inputs['Base Color'])
    p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
    return m

def bevel_all(width=0.025, segments=2):
    for o in bpy.context.scene.objects:
        if o.type == 'MESH' and len(o.data.polygons) <= 6 and 'nobevel' not in o:
            md = o.modifiers.new('bev', 'BEVEL'); md.width = width; md.segments = segments; md.limit_method = 'ANGLE'
            md.use_clamp_overlap = True

def aoe_light(s, sun_energy=4.0):
    """warm low sun from the right (shadows fall up-left) + cool sky fill, like the AoE2 renders"""
    bg = s.world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.55, 0.65, 0.85, 1); bg.inputs[1].default_value = 0.7
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = sun_energy; l.angle = math.radians(3); l.color = (1.0, 0.93, 0.8)
    o = bpy.data.objects.new('sun', l); s.collection.objects.link(o)
    o.rotation_euler = (math.radians(48), 0, math.radians(45 + 70))
    return o

def grade(beauty_path):
    """AoE2 renders are contrasty, warm and crisp: S-curve + warm shift + unsharp after downscale is done in to_frame"""
    from PIL import Image
    im = np.asarray(Image.open(beauty_path).convert('RGBA')).astype(np.float32)
    rgb = im[..., :3] / 255
    rgb = np.clip((rgb - 0.5) * 1.15 + 0.5, 0, 1)                    # contrast
    rgb = rgb * np.array([1.04, 1.0, 0.93])                           # warm
    lum = rgb.mean(axis=2, keepdims=True); rgb = lum + (rgb - lum) * 0.92  # tame neon slightly
    im[..., :3] = np.clip(rgb, 0, 1) * 255
    Image.fromarray(im.astype(np.uint8)).save(beauty_path)

def sharpen_frame_rgb(rgb, alpha, amount=0.6):
    """unsharp mask on the downscaled image so details pop like hand-cleaned AoE sprites"""
    import cv2
    a = (alpha[..., None] > 0.01)
    blur = cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 0.8)
    out = rgb + (rgb - blur) * amount
    return np.where(a, np.clip(out, 0, 255), rgb)
