"""
vigo_tech.py - adds the Celt-only technology "Vigo en Navidad" to an AoE2 HD (VER 5.7) data file.

What it adds
  * 9 new unit slots: lit-up copies of the Town Center annex pieces (Feudal, Castle, Imperial).
    Every civ gets plain copies (unused); only the Celts' copies use the Christmas-light sprites.
  * Research "Vigo en Navidad" at the Town Center (Celts only, Feudal Age, costs gold):
      - Trade Carts and Trade Cogs +20% speed, market fee x0.8   (=> commerce +20%)
  * 3 hidden auto-researched techs (one per age) that switch the Town Center to its lit version
    once Vigo en Navidad is researched - also after aging up later.
  * The Celts' normal Town Center goes back to the original (no lights until researched).
"""
import struct
import dat57

ANNEX = {'F': (614, 615, 616), 'C': (481, 482, 483), 'I': (611, 612, 613)}
AGE_TECH = {'F': 101, 'C': 102, 'I': 103}          # Feudal / Castle / Imperial age researches
BASE = (618, 619, 620)                              # annex base units (upgrades are keyed on these)
ALL_ANNEX = BASE + ANNEX['F'] + ANNEX['C'] + ANNEX['I']


def research_bytes(req, costs, civ, location, lang_name, lang_desc, time, effect, icon, button,
                   lang_help, lang_tree, name, full_tech=0, rtype=0, hotkey=-1, req_count=None):
    req = list(req) + [-1] * (6 - len(req))
    if req_count is None:
        req_count = sum(1 for r in req if r >= 0)
    costs = list(costs) + [(-1, 0, 0)] * (3 - len(costs))
    nm = name.encode('latin-1') + b'\0'
    b = struct.pack('<6h', *req)
    for t, a, f in costs:
        b += struct.pack('<hhb', t, a, f)
    b += struct.pack('<hhhhHHhhhhbiii', req_count, civ, full_tech, location, lang_name, lang_desc,
                     time, effect, rtype, icon, button, lang_help, lang_tree, hotkey)
    b += struct.pack('<H', len(nm)) + nm
    return b


def effect_bytes(name, cmds):
    b = name.encode('latin-1')[:30].ljust(31, b'\0') + struct.pack('<h', len(cmds))
    for c in cmds:
        b += struct.pack('<bhhhf', *c)
    return b


def add_vigo(raw, orig_raw, cfg, log=print, civ_name='Celts'):
    L = dat57.layout(raw)
    L0 = dat57.layout(orig_raw)
    civs, civs0 = L['civs'], L0['civs']
    ci = next(i for i, c in enumerate(civs) if c['name'] == civ_name)
    celt, celt0 = civs[ci], civs0[ci]
    nslots = len(L['headers'])
    extra = [u for u in (463, 464, 465, 82) if u in cfg.get('lit_graphics', {})]   # houses + castle
    order = [u for k in 'FCI' for u in ANNEX[k]] + extra
    new_id = {src: nslots + i for i, src in enumerate(order)}
    lit_graphic = {src: celt['units'][src]['standing'][0] for src in order}
    lit_graphic.update({u: cfg['lit_graphics'][u] for u in extra})
    buf = bytearray(raw)

    # 1. Celt annexes go back to their ORIGINAL (unlit) graphics
    for uid in ALL_ANNEX:
        u = celt['units'][uid]
        struct.pack_into('<h', buf, u['standing_off'], celt0['units'][uid]['standing'][0])

    # 2. new unit records for every civ (copies of its own annex units)
    def unit_copy(civ, src, celt_lit):
        u = civ['units'][src]
        rec = bytearray(buf[u['_start']:u['_end']])
        nid = new_id[src]
        struct.pack_into('<h', rec, 3, nid)                                  # id
        struct.pack_into('<hh', rec, u['copy_off'] - u['_start'], nid, nid)  # copy id, base id
        if celt_lit:
            struct.pack_into('<h', rec, u['standing_off'] - u['_start'], lit_graphic[src])
        else:
            pass  # keeps the civ's normal graphic (already in buf)
        return bytes(rec)

    civ_blobs = []
    for i, civ in enumerate(civs):
        start = civ['_start']
        # civ header up to the unit count
        p = start + 1 + 20
        nres = struct.unpack_from('<H', buf, p)[0]
        p_units_count = p + 2 + 2 + 2 + 4 * nres + 1
        nu = struct.unpack_from('<H', buf, p_units_count)[0]
        assert nu == nslots, (civ['name'], nu, nslots)
        ptr_start = p_units_count + 2
        ptr_end = ptr_start + 4 * nu
        units_end = civ['_end']
        extra_recs = b''.join(unit_copy(civ, src, i == ci) for src in order)
        blob = (bytes(buf[start:p_units_count]) + struct.pack('<H', nu + len(order))
                + bytes(buf[ptr_start:ptr_end]) + struct.pack('<i', 1) * len(order)
                + bytes(buf[ptr_end:units_end]) + extra_recs)
        civ_blobs.append(blob)

    # 3. unit headers: copy the (task-less) headers of the source annex units
    hdr_extra = b''.join(bytes(buf[L['headers'][src][0]:L['headers'][src][1]]) for src in order)

    # 4. effects
    n_eff = len(L['effects'])
    e_vigo, e_age = n_eff, {k: n_eff + 1 + j for j, k in enumerate('FCI')}
    eff_extra = effect_bytes('Vigo en Navidad', [
        (5, -1, 19, 5, 1.2),     # trade carts +20% speed
        (5, -1, 2, 5, 1.2),      # trade cogs  +20% speed
        (6, 78, -1, -1, 0.8),    # market trade fee x0.8
    ] + ([(3, 82, new_id[82], -1, 0.0)] if 82 in new_id else []))     # castle lights up
    house_of = {'F': 463, 'C': 464, 'I': 465}
    for k in 'FCI':
        cmds = [(3, b, new_id[s], -1, 0.0) for b, s in zip(BASE, ANNEX[k])]
        if house_of[k] in new_id:
            cmds.append((3, 70, new_id[house_of[k]], -1, 0.0))        # houses of this age light up
        eff_extra += effect_bytes(f'Vigo luces {k}', cmds)

    # 5. researches
    n_res = len(L['researches'])
    r_vigo = n_res
    res_extra = research_bytes([cfg.get('requires_age', 101)], [(3, cfg.get('gold', 400), 1)], ci, 109,
                               cfg['name_id'], cfg['desc_id'], cfg.get('time', 45), e_vigo,
                               cfg.get('icon', 58), cfg.get('button', 9),
                               cfg['name_id'] + 100000, cfg['name_id'] + 150000, 'Vigo en Navidad')
    for k in 'FCI':
        res_extra += research_bytes([r_vigo, AGE_TECH[k]], [], ci, -1, 0, 0, 0, e_age[k], -1, 0, 0, 0,
                                    f'Vigo luces {k}')

    # 6. assemble
    eff_count_off, eff_end = L['eff_off'], L['eff_end']
    out = (bytes(buf[:eff_count_off]) + struct.pack('<i', n_eff + 4)
           + bytes(buf[eff_count_off + 4:eff_end]) + eff_extra
           + struct.pack('<i', nslots + len(order)) + bytes(buf[eff_end + 4:L['hdr_end']]) + hdr_extra
           + bytes(buf[L['civ_count_off']:L['civ_count_off'] + 2]) + b''.join(civ_blobs)
           + struct.pack('<H', n_res + 4) + bytes(buf[L['civ_end'] + 2:L['res_end']]) + res_extra
           + bytes(buf[L['res_end']:]))
    log(f'   Vigo en Navidad: research {r_vigo}, effects {e_vigo}-{e_vigo + 3}, new units {nslots}-{nslots + len(order) - 1} (TC pieces + {extra})')

    # 7. verify
    V = dat57.layout(out)
    assert len(V['effects']) == n_eff + 4 and len(V['researches']) == n_res + 4
    assert len(V['headers']) == nslots + len(order)
    assert out[V['res_end']:] == raw[L['res_end']:], 'data after the researches changed'
    vc = V['civs'][ci]
    gr = V['gr']
    for src in order:
        assert vc['units'][new_id[src]]['standing'][0] == lit_graphic[src]
    for uid in ALL_ANNEX:
        assert vc['units'][uid]['standing'][0] == celt0['units'][uid]['standing'][0]
    for i, c in enumerate(V['civs']):
        if i != ci:
            for src in order:
                assert c['units'][new_id[src]]['standing'] == c['units'][src]['standing']
    t = V['researches'][r_vigo]
    assert t['name'] == 'Vigo en Navidad' and t['civ'] == ci and t['location'] == 109
    return out
