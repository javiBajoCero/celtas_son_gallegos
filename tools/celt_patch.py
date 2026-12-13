"""
celt_patch.py - give the CELTS (and only the Celts) their own building graphics.

How it works
  Every civ has its own copy of every unit/building in the game's data file
  (empires2_x1_p1.dat for the base game, empires2_x2_p1.dat with the expansions).
  Most Celt buildings share their sprites with the Britons, French and Spanish.
  This script:
    1. reads the ORIGINAL data files from your game folder (never changes them),
    2. for each building listed in celt_graphics.json, copies its graphic entry,
       pointing the copy at a NEW sprite number (e.g. 30001.slp),
    3. points only the Celts' building at that copy,
    4. writes the patched data files into this repo: resources/_common/dat/
  install_mod.bat then copies them into the game (backing up the originals).

Run:  python celt_patch.py            (finds the game like the installer does)
      python celt_patch.py "D:\\Steam\\steamapps\\common\\Age2HD"
"""
import json
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dat57  # noqa: E402

TOOLS = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(TOOLS)
CONFIG = os.path.join(TOOLS, 'celt_graphics.json')
OUT_DIR = os.path.join(REPO, 'resources', '_common', 'dat')
DAT_FILES = ['empires2_x1_p1.dat', 'empires2_x2_p1.dat']
CIV = 'Celts'


def find_game():
    if len(sys.argv) > 1:
        return sys.argv[1]
    try:
        from slp_studio import find_game_folder  # same detection as SLP Studio
        return find_game_folder()
    except Exception:
        return None


LIT_GRAPHICS = {}      # unit id -> graphic id of its Vigo-lights version (filled by patch())

def patch(raw, changes, log, sound_specs=()):
    """changes: {unit_id: new_slp} or {unit_id: {"slp":..., "frames":..., "sequence":...}}.
    frames/sequence are optional: e.g. sequence=6 with several frames makes the game pick a random
    look (houses). Walls do NOT support this: their frames are the wall directions."""
    opts = {u: (v if isinstance(v, dict) else {'slp': v}) for u, v in changes.items()}
    changes = {u: int(o.get('slp', 0)) for u, o in opts.items()}
    _s, gr, _e, head = dat57.read_head(raw)
    gaia = raw.find(b'Gaia\x00', head['graphics_end'])
    civs, civ_end = dat57.read_civs(raw, gaia)
    civ = next((c for c in civs if c['name'] == CIV), None)
    if civ is None:
        raise SystemExit(f'{CIV} not found in data file')

    buf = bytearray(raw)
    next_id = head['ng']
    clones = {}          # (source graphic id, new slp) -> new graphic id
    new_records = []
    def clone(uid, src, new_slp):
        nonlocal next_id
        key = (src, new_slp)
        if key not in clones:
            g = gr[src]
            rec = bytearray(raw[g['_start']:g['_end']])
            name = ('C' + g['name'])[:20].encode('latin-1').ljust(21, b'\0')
            rec[0:21] = name
            struct.pack_into('<i', rec, g['slp_off'] - g['_start'], new_slp)
            struct.pack_into('<h', rec, g['id_off'] - g['_start'], next_id)
            o = opts[uid]
            if 'frames' in o:     # frames per angle (uint16, 17 bytes before the id)
                struct.pack_into('<H', rec, g['id_off'] - g['_start'] - 17, int(o['frames']))
            if 'sequence' in o:   # sequence type flags (byte just before the id)
                rec[g['id_off'] - g['_start'] - 1] = int(o['sequence'])
            clones[key] = next_id
            new_records.append(bytes(rec))
            log(f'   graphic {src} ({g["name"]}, {g["slp"]}.slp) -> copy {next_id} using {new_slp}.slp')
            next_id += 1
        return clones[key]

    def build(src, slp=None, deltas=None, tag=None):
        """New graphic record copied from graphic src, optionally with another sprite and/or
        a rebuilt delta list [(graphic id, delta template tuple)]."""
        nonlocal next_id
        key = ('build', src, slp, tuple(d[0] for d in deltas) if deltas is not None else None, tag)
        if key in clones:
            return clones[key]
        g = gr[src]
        rec = bytearray(raw[g['_start']:g['_end']])
        rec[0:21] = ('C' + g['name'])[:20].encode('latin-1').ljust(21, b'\0')
        if slp is not None:
            struct.pack_into('<i', rec, g['slp_off'] - g['_start'], slp)
        struct.pack_into('<h', rec, g['id_off'] - g['_start'], next_id)
        if deltas is not None:
            d0 = g['deltas_off'] - g['_start']
            head, tail = rec[:d0], rec[d0 + 16 * len(g['deltas']):]
            struct.pack_into('<h', head, 52, len(deltas))           # delta count
            body = b''.join(struct.pack('<hhihhhh', gid, 0, 0, t[3], t[4], t[5], 0) for gid, t in deltas)
            rec = head + body + tail
        clones[key] = next_id
        new_records.append(bytes(rec))
        next_id += 1
        return clones[key]

    civ0_standing = {uid: u['standing'][0] for uid, u in civ['units'].items()}
    stack = []
    def composite(src, spec):
        """spec: replace {old slp: new slp}, drop [slps], self_to_delta bool."""
        g = gr[src]
        rep = {int(k): int(v) for k, v in spec.get('replace', {}).items()}
        drop = set(int(x) for x in spec.get('drop', []))
        deltas = []
        for t in g['deltas']:
            gid = t[0]
            if gid == -1:
                if spec.get('self_to_delta'):
                    own = rep.get(g['slp'], g['slp'])
                    deltas.append((build(src, slp=own, deltas=[], tag='self'), t))
                else:
                    deltas.append((-1, t))
                continue
            if gid not in gr:
                deltas.append((gid, t)); continue
            sub = gr[gid]
            if sub['deltas'] and gid != src and gid not in stack and len(stack) < 4:   # piece made of pieces
                stack.append(src); nid = composite(gid, spec); stack.pop()
                deltas.append((nid, t)); continue
            if sub['slp'] in drop:
                continue
            if sub['slp'] in rep:
                deltas.append((build(gid, slp=rep[sub['slp']]), t))
            else:
                deltas.append((gid, t))
        own = -1 if spec.get('self_to_delta') else rep.get(g['slp'], None)
        return build(src, slp=own, deltas=deltas, tag='parent')

    for uid, new_slp in changes.items():
        u = civ['units'].get(uid)
        if u is None:
            log(f'   unit {uid} not in this data file - skipped')
            continue
        o = opts[uid]
        src = u['standing'][0]
        if src in gr and new_slp > 0 and 'delta_slp' not in o and 'standing' not in o.get('composite', {}):
            struct.pack_into('<h', buf, u['standing_off'], clone(uid, src, new_slp))
            log(f'   Celt unit {uid} {u["name"]}: standing graphic {src} -> {clones[(src, new_slp)]}')
        if 'delta_slp' in o and src in gr:
            # composite graphic (e.g. docks): copy it and swap only the listed pieces
            g = gr[src]
            key = ('parent', src, new_slp, tuple(sorted(o['delta_slp'].items())))
            if key not in clones:
                rec = bytearray(raw[g['_start']:g['_end']])
                rec[0:21] = ('C' + g['name'])[:20].encode('latin-1').ljust(21, b'\0')
                if new_slp > 0:          # the composite's own sprite changes too
                    struct.pack_into('<i', rec, g['slp_off'] - g['_start'], new_slp)
                struct.pack_into('<h', rec, g['id_off'] - g['_start'], next_id)
                clones[key] = next_id
                next_id += 1
                for i, dl in enumerate(g['deltas']):
                    sub = dl[0]
                    if sub in gr and str(gr[sub]['slp']) in o['delta_slp']:
                        nid = clone(uid, sub, int(o['delta_slp'][str(gr[sub]['slp'])]))
                        struct.pack_into('<h', rec, g['deltas_off'] - g['_start'] + 16 * i, nid)
                        log(f'   graphic {src} ({g["name"]}): piece {sub} ({gr[sub]["slp"]}.slp) -> {nid}')
                new_records.append(bytes(rec))
            struct.pack_into('<h', buf, u['standing_off'], clones[key])
            log(f'   Celt unit {uid} {u["name"]}: standing graphic {src} -> {clones[key]}')
        if 'walking_slp' in o and 'walking_off' in u and u['walking'][0] in gr:
            w = u['walking'][0]
            struct.pack_into('<h', buf, u['walking_off'], clone(uid, w, int(o['walking_slp'])))
            log(f'   Celt unit {uid} {u["name"]}: walking graphic {w} -> {clones[(w, int(o["walking_slp"]))]}')
        if 'dying_slp' in o and u['dying'] in gr:      # dying graphic sits right after the 2 standing ids
            dg = u['dying']
            struct.pack_into('<h', buf, u['standing_off'] + 4, clone(uid, dg, int(o['dying_slp'])))
            log(f'   Celt unit {uid} {u["name"]}: dying graphic {dg} -> {clones[(dg, int(o["dying_slp"]))]}')
        for slot, spec in o.get('composite', {}).items():
            if slot == 'standing':
                off, gid = u['standing_off'], u['standing'][0]
            elif slot == 'walking':
                off, gid = u.get('walking_off'), u.get('walking', (-1,))[0]
            elif slot == 'attack':
                off, gid = u.get('attack_off'), u.get('attack_graphic', -1)
            else:
                continue
            if off is None or gid not in gr:
                continue
            nid = composite(gid, spec)
            struct.pack_into('<h', buf, off, nid)
            log(f'   Celt unit {uid} {u["name"]}: {slot} graphic {gid} -> {nid} (rebuilt pieces)')
        if 'attack_slp' in o and u.get('attack_off') and u.get('attack_graphic', -1) in gr:
            ag = u['attack_graphic']
            struct.pack_into('<h', buf, u['attack_off'], clone(uid, ag, int(o['attack_slp'])))
            log(f'   Celt unit {uid} {u["name"]}: attack graphic {ag} -> {clones[(ag, int(o["attack_slp"]))]}')
        if 'hp' in o:
            struct.pack_into('<h', buf, u['_start'] + 20, int(o['hp']))
            log(f'   Celt unit {uid}: hit points {u["hp"]} -> {o["hp"]}')
        if 'speed' in o and 'speed_off' in u:
            struct.pack_into('<f', buf, u['speed_off'], float(o['speed']))
            log(f'   Celt unit {uid}: speed {u["speed"]:.2f} -> {o["speed"]}')
        if 'attack' in o and 'attacks_off' in u:
            for i, (cls, amt) in enumerate(u['attacks']):
                if str(cls) in o['attack']:
                    struct.pack_into('<hh', buf, u['attacks_off'] + 4 * i, cls, int(o['attack'][str(cls)]))
            log(f'   Celt unit {uid}: attack {u["attacks"]} -> {o["attack"]}')
        if 'work_rate' in o and 'work_rate_off' in u:
            struct.pack_into('<f', buf, u['work_rate_off'], float(o['work_rate']))
            log(f'   Celt unit {uid} {u["name"]}: work rate {u["work_rate"]:.2f} -> {o["work_rate"]}')
        if 'cost' in o and 'costs_off' in u:
            for i, (res, amt, flag) in enumerate(u['costs']):
                if str(res) in o['cost']:
                    struct.pack_into('<hhh', buf, u['costs_off'] + 6 * i, res, int(o['cost'][str(res)]), flag)
            log(f'   Celt unit {uid} {u["name"]}: cost {u["costs"]} -> {o["cost"]}')
        if 'vigo_lit_slp' in o:          # extra graphic for the Vigo en Navidad lit version of this unit
            src = u['standing'][0] if u['standing'][0] in gr else None
            src = civ0_standing.get(uid, src)
            if src in gr:
                lit_slp = int(o['vigo_lit_slp'])
                if gr[src]['deltas']:
                    drop = o.get('composite', {}).get('standing', {}).get('drop', []) if isinstance(o.get('composite', {}).get('standing'), dict) else []
                    LIT_GRAPHICS[uid] = composite(src, {'replace': {str(gr[src]['slp']): lit_slp}, 'drop': drop, 'self_to_delta': True})
                else:
                    LIT_GRAPHICS[uid] = clone(uid, src, lit_slp)
                log(f'   Celt unit {uid}: Vigo-lights graphic {LIT_GRAPHICS[uid]} ({lit_slp}.slp)')
        if 'name_id' in o:      # language string ids (see celt_strings.json)
            struct.pack_into('<H', buf, u['_start'] + 5, int(o['name_id']))
            log(f'   Celt unit {uid}: name string {u["lang_name"]} -> {o["name_id"]}')
        if 'create_id' in o:
            struct.pack_into('<H', buf, u['_start'] + 7, int(o['create_id']))

    # graphics that play a sound (e.g. burning buildings' fire): Celt units get copies that play
    # the Celt-only sound added later by sound_patch.add_celt_sounds (ids = old sound count + index)
    n_sounds = max(_s) + 1 if _s else 0
    def resound(gid, old, new, depth=0):
        nonlocal next_id
        key = ('snd', gid, new)
        if key in clones:
            return clones[key]
        g = gr[gid]
        subs = []
        for i, t in enumerate(g['deltas']):
            d = t[0]
            nd = resound(d, old, new, depth + 1) if (d in gr and d != gid and depth < 4) else d
            subs.append(nd)
        if g.get('sound') != old and subs == [t[0] for t in g['deltas']]:
            clones[key] = gid
            return gid
        rec = bytearray(buf[g['_start']:g['_end']])
        struct.pack_into('<h', rec, g['id_off'] - g['_start'], next_id)
        if g.get('sound') == old:
            struct.pack_into('<h', rec, 54, new)
        for i, nd in enumerate(subs):
            struct.pack_into('<h', rec, g['deltas_off'] - g['_start'] + 16 * i, nd)
        clones[key] = next_id
        new_records.append(bytes(rec))
        next_id += 1
        return clones[key]
    for k, sp in enumerate(sound_specs):
        if sp.get('field') != 'damage_graphics':
            continue
        new_sid = n_sounds + k
        hit = 0
        for uid, u in civ['units'].items():
            for dg in u.get('damage_graphics', []):
                off, gid = dg[0], dg[1]
                if gid in gr:
                    ng_ = resound(gid, sp['from_sound'], new_sid)
                    if ng_ != gid:
                        struct.pack_into('<h', buf, off, ng_); hit += 1
        log(f'   {hit} Celt damage/fire graphics now play sound {new_sid} (was {sp["from_sound"]})')

    n_new = len(new_records)
    ng = head['ng']
    p_end = head['ptrs_off'] + 4 * ng
    out = (bytes(buf[:head['ng_off']]) + struct.pack('<h', ng + n_new)
           + bytes(buf[head['ptrs_off']:p_end]) + struct.pack('<i', 1) * n_new
           + bytes(buf[p_end:head['graphics_end']]) + b''.join(new_records)
           + bytes(buf[head['graphics_end']:]))
    # verify: everything parses, the tail is untouched, and the Celts point at the new sprites
    _s2, gr2, _e2, head2 = dat57.read_head(out)
    civs2, civ_end2 = dat57.read_civs(out, out.find(b'Gaia\x00', head2['graphics_end']))
    shift = len(out) - len(raw)
    assert out[civ_end2:] == raw[civ_end:], 'data after the civilizations changed!'
    assert civ_end2 - civ_end == shift
    c2 = next(c for c in civs2 if c['name'] == CIV)
    for uid, new_slp in changes.items():
        o = opts[uid]
        if 'delta_slp' in o and uid in c2['units']:
            pieces = [gr2[d[0]]['slp'] for d in gr2[c2['units'][uid]['standing'][0]]['deltas'] if d[0] in gr2]
            assert all(int(v) in pieces for v in o['delta_slp'].values()), f'unit {uid} pieces not patched'
        if new_slp > 0 and uid in c2['units'] and c2['units'][uid]['standing'][0] in gr2:
            assert gr2[c2['units'][uid]['standing'][0]]['slp'] == new_slp, f'unit {uid} not patched'
    for other in civs2:
        if other['name'] != CIV:
            for uid in changes:
                if uid in other['units']:
                    assert other['units'][uid]['standing'][0] < ng, f'{other["name"]} was changed!'
                    assert other['units'][uid].get('walking', (0,))[0] < ng, f'{other["name"]} was changed!'
    return out


def main():
    cfg = json.load(open(CONFIG, encoding='utf-8'))
    keys = ('slp', 'frames', 'sequence', 'walking_slp', 'dying_slp', 'attack_slp', 'hp', 'speed', 'attack', 'work_rate', 'cost', 'vigo_lit_slp', 'name_id', 'create_id', 'delta_slp', 'composite')
    changes = {int(k): {kk: vv for kk, vv in v.items() if kk in keys}
               for k, v in list(cfg['buildings'].items()) + list(cfg.get('units', {}).items())}
    for o in changes.values():          # "@name" = a shared spec defined at the top level of the json
        for slot, sp in o.get('composite', {}).items():
            if isinstance(sp, str) and sp.startswith('@'):
                o['composite'][slot] = cfg[sp[1:]]
    game = find_game()
    if not game or not os.path.isdir(game):
        raise SystemExit('Game folder not found. Run:  python celt_patch.py "path\\to\\Age2HD"')
    os.makedirs(OUT_DIR, exist_ok=True)
    for name in DAT_FILES:
        src = os.path.join(game, 'resources', '_common', 'dat', name)
        backup = os.path.join(REPO, 'backup_original', 'resources', '_common', 'dat', name)
        if os.path.isfile(backup):
            src = backup          # the game copy may already be the patched one
        if not os.path.isfile(src):
            print(f'{name}: not found, skipped')
            continue
        print(f'{name}  (from {src})')
        raw = zlib.decompress(open(src, 'rb').read(), -15)
        if raw.find(b'CMRKT') != -1 and src != backup:
            raise SystemExit(f'{src} already looks patched. Restore the original game files first.')
        out = patch(raw, changes, print, cfg.get('sounds', []))
        if cfg.get('vigo', {}).get('enabled'):
            import vigo_tech
            out = vigo_tech.add_vigo(out, raw, dict(cfg['vigo'], lit_graphics=dict(LIT_GRAPHICS)), print)
        if cfg.get('voices'):
            import sound_patch
            out = sound_patch.add_voices(out, cfg['voices'], print)
        if cfg.get('sounds'):
            import sound_patch
            out = sound_patch.add_celt_sounds(out, cfg['sounds'], print)
        co = zlib.compressobj(9, zlib.DEFLATED, -15)
        data = co.compress(out) + co.flush()
        with open(os.path.join(OUT_DIR, name), 'wb') as f:
            f.write(data)
        print(f'   written {os.path.join(OUT_DIR, name)}  ({len(data)} bytes)')
    print('Done. Run install_mod.bat to put it in the game.')


if __name__ == '__main__':
    main()
