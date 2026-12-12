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
