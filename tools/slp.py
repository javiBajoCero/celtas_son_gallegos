"""
slp.py - read and write Age of Empires II HD sprite files (SLP version 2.0N).

Pixel values inside a decoded frame:
    None            transparent
    int 0..255      normal palette colour
    ('pc', n)       player colour, n = 0..7 (shade inside the player's colour band)
    ('sh',)         shadow (drawn as translucent black by the game)
    ('ol1',)        outline 1 (player colour outline seen through buildings)
    ('ol2',)        outline 2 (black outline seen through buildings)

Only needs Pillow for the image helpers.
"""
import os
import struct

PLAYER_COLOR = 'pc'
SHADOW = ('sh',)
OUTLINE1 = ('ol1',)
OUTLINE2 = ('ol2',)

# Key colours for editing in programs without transparency (e.g. MS Paint)
KEY_TRANSPARENT = bytes((255, 0, 255))
KEY_SHADOW = bytes((128, 0, 128))


class SLPError(Exception):
    pass


class Frame:
    def __init__(self, width, height, hotspot=(0, 0), pixels=None, properties=0x18):
        self.width = width
        self.height = height
        self.hotspot = tuple(hotspot)
        self.properties = properties
        self.pixels = pixels if pixels is not None else [[None] * width for _ in range(height)]


class SLP:
    def __init__(self, frames=None, version=b'2.0N', comment=b'ArtDesk 1.00 SLP Writer'):
        self.frames = frames or []
        self.version = version
        self.comment = comment

    # ------------------------------------------------------------------ read
    @classmethod
    def load(cls, path):
        with open(path, 'rb') as f:
            return cls.from_bytes(f.read())

    @classmethod
    def from_bytes(cls, d):
        if len(d) < 32:
            raise SLPError('File too small to be an SLP')
        version = d[:4]
        if version not in (b'2.0N', b'2.0P'):
            raise SLPError(f'Unsupported SLP version {version!r} (only 2.0N is supported)')
        n = struct.unpack_from('<i', d, 4)[0]
        comment = d[8:32].split(b'\x00')[0]
        frames = []
        for i in range(n):
            cmd, outl, _pal, props, w, h, hx, hy = struct.unpack_from('<IIIIiiii', d, 32 + i * 32)
            frames.append(_decode_frame(d, cmd, outl, props, w, h, hx, hy))
        return cls(frames, version, comment)

    # ----------------------------------------------------------------- write
    def to_bytes(self):
        n = len(self.frames)
        out = bytearray()
        out += b'2.0N'
        out += struct.pack('<i', n)
        out += self.comment[:23].ljust(24, b'\x00')
        info_pos = len(out)
        out += b'\x00' * (32 * n)
        for i, fr in enumerate(self.frames):
            outline_off = len(out)
            rows = [_encode_row(row) for row in fr.pixels]
            for left, right, _ in rows:
                out += struct.pack('<HH', left, right)
            cmd_off = len(out)
            out += b'\x00' * (4 * fr.height)
            for y, (_l, _r, data) in enumerate(rows):
                struct.pack_into('<I', out, cmd_off + 4 * y, len(out))
                out += data
            struct.pack_into('<IIIIiiii', out, info_pos + 32 * i, cmd_off, outline_off, 0,
                             fr.properties, fr.width, fr.height, fr.hotspot[0], fr.hotspot[1])
        return bytes(out)

    def save(self, path):
        data = self.to_bytes()
        with open(path, 'wb') as f:
            f.write(data)


def _decode_frame(d, cmd, outl, props, w, h, hx, hy):
    pixels = []
    for y in range(h):
        row = [None] * w
        pixels.append(row)
        left, right = struct.unpack_from('<HH', d, outl + 4 * y)
        if left == 0x8000 or right == 0x8000:
            continue
        p = struct.unpack_from('<I', d, cmd + 4 * y)[0]
        x = left
        while True:
            b = d[p]
            p += 1
            lo2 = b & 0x03
            lo4 = b & 0x0F
            if lo4 == 0x0F:                    # end of row
                break
            if lo2 == 0:                       # lesser block copy
                c = b >> 2
                row[x:x + c] = d[p:p + c]
                p += c
                x += c
            elif lo2 == 1:                     # lesser skip
                x += b >> 2
            elif lo4 == 0x02:                  # greater block copy
                c = ((b & 0xF0) << 4) | d[p]
                p += 1
                row[x:x + c] = d[p:p + c]
                p += c
                x += c
            elif lo4 == 0x03:                  # greater skip
                x += ((b & 0xF0) << 4) | d[p]
                p += 1
            elif lo4 in (0x06, 0x07, 0x0A, 0x0B):
                c = b >> 4
                if c == 0:
                    c = d[p]
                    p += 1
                if lo4 == 0x06:                # player colour copy
                    for k in range(c):
                        row[x + k] = (PLAYER_COLOR, d[p + k] % 16)
                    p += c
                elif lo4 == 0x07:              # fill
                    v = d[p]
                    p += 1
                    for k in range(c):
                        row[x + k] = v
                elif lo4 == 0x0A:              # player colour fill
                    v = d[p]
                    p += 1
                    for k in range(c):
                        row[x + k] = (PLAYER_COLOR, v % 16)
                else:                          # shadow
                    for k in range(c):
                        row[x + k] = SHADOW
                x += c
            elif lo4 == 0x0E:                  # extended commands
                sub = b >> 4
                if sub == 4:
                    row[x] = OUTLINE1; x += 1
                elif sub == 6:
                    row[x] = OUTLINE2; x += 1
                elif sub in (5, 7):
                    c = d[p]
                    p += 1
                    for k in range(c):
                        row[x + k] = OUTLINE1 if sub == 5 else OUTLINE2
                    x += c
                # 0x0E, 0x1E, 0x2E, 0x3E are render hints with no pixels
            else:
                raise SLPError(f'Unknown SLP command 0x{b:02X}')
            if x > w:
                raise SLPError('Row overflow while decoding (corrupt file?)')
    return Frame(w, h, (hx, hy), pixels, props)


def _kind(v):
    if v is None:
        return 'skip'
    if isinstance(v, int):
        return 'color'
    return v[0]


def _encode_row(row):
    w = len(row)
    first = next((i for i, v in enumerate(row) if v is not None), None)
    if first is None:
        return 0x8000, 0x8000, b'\x0F'
    last = max(i for i, v in enumerate(row) if v is not None)
    out = bytearray()
    x = first
    while x <= last:
        k = _kind(row[x])
        end = x
        while end <= last and _kind(row[end]) == k:
            end += 1
        run = row[x:end]
        if k == 'skip':
            _emit_skip(out, len(run))
        elif k == 'color':
            _emit_colors(out, run)
        elif k == PLAYER_COLOR:
            _emit_counted(out, 0x06, len(run), bytes(v[1] for v in run))
        elif k == 'sh':
            _emit_counted(out, 0x0B, len(run), b'')
        elif k in ('ol1', 'ol2'):
            single, fill = (0x4E, 0x5E) if k == 'ol1' else (0x6E, 0x7E)
            n = len(run)
            while n > 0:
                if n == 1:
                    out.append(single); n = 0
                else:
                    c = min(n, 255); out += bytes((fill, c)); n -= c
        x = end
    out.append(0x0F)
    return first, w - 1 - last, bytes(out)


def _emit_skip(out, n):
    while n > 0:
        if n < 64:
            out.append((n << 2) | 0x01); n = 0
        else:
            c = min(n, 4095)
            out += bytes((0x03 | ((c >> 8) << 4), c & 0xFF)); n -= c


def _emit_counted(out, cmd, n, data):
    """Commands 0x06/0x07/0x0A/0x0B: count in high nibble or next byte."""
    pos = 0
    while n > 0:
        c = min(n, 255)
        if c < 16:
            out.append((c << 4) | cmd)
        else:
            out += bytes((cmd, c))
        if cmd == 0x06:
            out += data[pos:pos + c]
        pos += c
        n -= c


def _emit_colors(out, run):
    i = 0
    n = len(run)
    lit_start = 0
    def flush_literal(a, b):
        while a < b:
            c = min(b - a, 4095)
            if c < 64:
                out.append(c << 2)
            else:
                out.extend((0x02 | ((c >> 8) << 4), c & 0xFF))
            out.extend(run[a:a + c])
            a += c
    while i < n:
        j = i
        while j < n and run[j] == run[i]:
            j += 1
        if j - i >= 4:                         # use a fill for long single-colour runs
            flush_literal(lit_start, i)
            m = j - i
            while m > 0:
                c = min(m, 255)
                if c < 16:
                    out.append((c << 4) | 0x07)
                else:
                    out += bytes((0x07, c))
                out.append(run[i])
                m -= c
            lit_start = j
        i = j
    flush_literal(lit_start, n)


# ---------------------------------------------------------------- palettes
def load_palette(path):
    """Load a JASC-PAL palette (AoE2 HD: resources/_common/drs/interface/50500.bina)."""
    with open(path, 'r', encoding='latin-1') as f:
        lines = [l.strip() for l in f.read().splitlines() if l.strip()]
    if not lines or lines[0] != 'JASC-PAL':
        raise SLPError(f'{path} is not a JASC-PAL palette')
    n = int(lines[2])
    pal = [tuple(int(v) for v in l.split()[:3]) for l in lines[3:3 + n]]
    while len(pal) < 256:
        pal.append((0, 0, 0))
    return pal


def grayscale_palette():
    return [(i, i, i) for i in range(256)]


def player_index(shade, player):
    """Palette index of player-colour shade (0..7) for player 1..8."""
    return 16 * player + (shade & 0x07)


# ---------------------------------------------------------- Pillow helpers
def frame_to_image(frame, palette, player=1, shadow_alpha=110, show_outline=False):
    from PIL import Image
    w, h = frame.width, frame.height
    buf = bytearray(w * h * 4)
    for y, row in enumerate(frame.pixels):
        base = y * w * 4
        for x, v in enumerate(row):
            if v is None:
                continue
            o = base + x * 4
            if isinstance(v, int):
                r, g, b = palette[v]; a = 255
            elif v[0] == PLAYER_COLOR:
                r, g, b = palette[player_index(v[1], player)]; a = 255
            elif v[0] == 'sh':
                r, g, b, a = 0, 0, 0, shadow_alpha
            else:
                if not show_outline:
                    continue
                r, g, b = (palette[player_index(0, player)] if v[0] == 'ol1' else (0, 0, 0)); a = 160
            buf[o:o + 4] = bytes((r, g, b, a))
    return Image.frombytes('RGBA', (w, h), bytes(buf))


def frame_to_keyed_image(frame, palette, player=1):
    """Opaque RGB image: transparent = magenta, shadow = purple. Good for MS Paint."""
    from PIL import Image
    img = frame_to_image(frame, palette, player, shadow_alpha=255)
    out = Image.new('RGB', img.size, tuple(KEY_TRANSPARENT))
    sh = Image.new('RGB', img.size, tuple(KEY_SHADOW))
    a = img.getchannel('A')
    shadow_mask = Image.new('L', img.size, 0)
    sm = shadow_mask.load()
    for y, row in enumerate(frame.pixels):
        for x, v in enumerate(row):
            if v == SHADOW:
                sm[x, y] = 255
    out.paste(img.convert('RGB'), (0, 0), a)
    out.paste(sh, (0, 0), shadow_mask)
    return out


def image_to_frame(img, palette, hotspot=None, player_colors=True, shadows=True):
    """
    Convert an RGBA image into a Frame using the game palette.
      - alpha 0 or magenta 255,0,255  -> transparent
      - purple 128,0,128              -> shadow
      - alpha < 200 and dark pixel    -> shadow
      - colours closest to player-1 blue (palette 16..23) -> player colour
    """
    from PIL import Image
    img = img.convert('RGBA')
    w, h = img.size
    pc_band = set(range(16, 24))
    allowed = [i for i in range(256) if player_colors or i not in pc_band]
    pal_img = Image.new('P', (1, 1))
    flat = []
    for i in allowed:
        flat += palette[i]
    flat += list(palette[allowed[0]]) * (256 - len(allowed))
    pal_img.putpalette(flat)
    q = img.convert('RGB').quantize(palette=pal_img, dither=Image.Dither.NONE)
    qd = q.tobytes()
    ad = img.getchannel('A').tobytes()
    rgb = img.convert('RGB').tobytes()
    pixels = []
    for y in range(h):
        row = []
        for x in range(w):
            i = y * w + x
            a = ad[i]
            if a == 0:
                row.append(None); continue
            key = rgb[3 * i:3 * i + 3]
            if key == KEY_TRANSPARENT:
                row.append(None); continue
            if key == KEY_SHADOW:
                row.append(SHADOW if shadows else None); continue
            if a < 200:
                r, g, b = rgb[3 * i:3 * i + 3]
                if shadows and max(r, g, b) < 60:
                    row.append(SHADOW); continue
                if a < 128:
                    row.append(None); continue
            idx = allowed[qd[i]] if qd[i] < len(allowed) else allowed[0]
            if idx in pc_band:
                row.append((PLAYER_COLOR, idx - 16))
            else:
                row.append(idx)
        pixels.append(row)
    if hotspot is None:
        hotspot = (w // 2, h - 1)
    return Frame(w, h, hotspot, pixels)


if __name__ == '__main__':
    import sys
    for path in sys.argv[1:]:
        s = SLP.load(path)
        print(os.path.basename(path), s.version.decode(), len(s.frames), 'frames')
        for i, f in enumerate(s.frames[:10]):
            print(f'  #{i}: {f.width}x{f.height} hotspot={f.hotspot}')
