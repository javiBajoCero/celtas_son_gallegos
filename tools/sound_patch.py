"""Adds Celt-only voice lines to existing selection sounds.

A sound record holds many items, each tagged with a civ; the game only picks among the
items whose civ matches the player (Celts = 13), weighted by probability. So adding an
item with civ 13 changes Celt villagers only.

The wav file must live in resources/_common/drs/sounds/<resource_id>.wav
(16-bit mono PCM, like the game's own files)."""
import struct
import dat57

ITEM = 23  # filename[13] + resource id i + probability h + civ h + unknown h


def add_voices(raw, voices, log=print):
    """voices: list of {sound, file, resource_id, chance, civ}. chance = % of clicks."""
    buf = bytearray(raw)
    # walk the sound table by hand to get record offsets
    r = dat57.R(raw, 8)
    ntr = r.u('h'); used = r.u('h')
    r.u(f'{ntr}i'); r.u(f'{ntr}i')
    for _ in range(ntr):
        r.u(f'{used}f'); r.b(16 * used)
    npc = r.u('h'); r.b(36 * npc)
    ns = r.u('h'); recs = {}
    for _ in range(ns):
        start = r.p
        sid = r.u('h'); r.u('h'); ni = r.u('h'); r.u('i')
        items_off = r.p
        items = []
        for k in range(ni):
            off = r.p
            r.b(13); rid = r.u('i'); prob = r.u('h'); civ = r.u('h'); r.u('h')
            items.append((off, rid, prob, civ))
        recs[sid] = (start, items_off, ni, items)
    # apply from the end of the file backwards so offsets stay valid
    for v in sorted(voices, key=lambda v: -recs[v['sound']][0]):
        start, items_off, ni, items = recs[v['sound']]
        civ = v.get('civ', 13); chance = v['chance']
        mine = [it for it in items if it[3] == civ]
        if any(it[1] == v['resource_id'] for it in mine):
            continue
        total = sum(it[2] for it in mine) or 100
        # rescale the civ's existing lines so the new one gets `chance` percent
        for off, rid, prob, c in mine:
            struct.pack_into('<h', buf, off + 17, max(1, round(prob * (100 - chance) / total)))
        last = struct.unpack_from('<h', buf, mine[0][0] + 21)[0] if mine else -1
        new = (v['file'].encode('latin-1')[:12].ljust(13, b'\0')
               + struct.pack('<ihhh', v['resource_id'], chance, civ, last))
        end = items_off + ni * ITEM
        buf[end:end] = new
        struct.pack_into('<h', buf, start + 4, ni + 1)
        log(f'   sound {v["sound"]}: + {v["file"]} ({v["resource_id"]}.wav) {chance}% for civ {civ}')
    return bytes(buf)


def add_celt_sounds(raw, specs, log=print):
    """specs: list of {from_sound, file, resource_id, field, civ_name}.
    Adds a NEW sound (copy of from_sound's settings, one item = the custom wav) at the end of the
    sound table and points that civ's units that used from_sound in `field` at it. Other civs keep
    the original sound."""
    buf = bytearray(raw)
    L = dat57.layout(bytes(buf))
    # unit fields first (they sit after the sound table, so do it before inserting bytes)
    r = dat57.R(raw, 8)
    ntr = r.u('h'); used = r.u('h')
    r.u(f'{ntr}i'); r.u(f'{ntr}i')
    for _ in range(ntr):
        r.u(f'{used}f'); r.b(16 * used)
    npc = r.u('h'); r.b(36 * npc)
    ns_off = r.p; ns = r.u('h'); recs = {}
    for _ in range(ns):
        start = r.p; sid = r.u('h'); delay = r.u('h'); ni = r.u('h'); cache = r.u('i')
        r.b(ITEM * ni); recs[sid] = (start, delay, cache)
    end_of_sounds = r.p
    new_recs = b''
    for k, sp in enumerate(specs):
        new_id = ns + k
        civ = next(c for c in L['civs'] if c['name'] == sp.get('civ_name', 'Celts'))
        hit = 0
        if sp['field'] != 'damage_graphics':        # graphics were already repointed by celt_patch
            only = set(sp.get('units', [])) or None
            for uid, u in civ['units'].items():
                if only and uid not in only: continue
                if u.get(sp['field']) == sp['from_sound'] and (sp['field'] + '_off') in u:
                    struct.pack_into('<h', buf, u[sp['field'] + '_off'], new_id); hit += 1
        _, delay, cache = recs[sp['from_sound']]
        items = sp.get('items') or [{'file': sp['file'], 'resource_id': sp['resource_id'], 'chance': 100}]
        new_recs += struct.pack('<hhhi', new_id, delay, len(items), cache)
        for it in items:
            new_recs += it['file'].encode('latin-1')[:12].ljust(13, b'\0') + struct.pack('<ihhh', it['resource_id'], it['chance'], -1, -1)
        sp = dict(sp, resource_id='/'.join(str(i['resource_id']) for i in items))
        log(f'   new sound {new_id} = {sp["resource_id"]}.wav, used by {hit} {sp.get("civ_name","Celts")} units ({sp["field"]}, was {sp["from_sound"]})')
    buf[end_of_sounds:end_of_sounds] = new_recs
    struct.pack_into('<h', buf, ns_off, ns + len(specs))
    return bytes(buf)
