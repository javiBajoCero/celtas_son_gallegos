"""Reader for the civilization/unit part of AoE2 HD (VER 5.7) data files."""
import struct

class R:
    def __init__(s, d, p=0): s.d=d; s.p=p
    def u(s, fmt):
        v=struct.unpack_from('<'+fmt, s.d, s.p); s.p+=struct.calcsize('<'+fmt); return v if len(v)>1 else v[0]
    def b(s,n): v=s.d[s.p:s.p+n]; s.p+=n; return v

def read_unit(r):
    u={'_start':r.p}
    u['type']=r.u('b'); nl=r.u('H'); u['id']=r.u('h'); u['lang_name']=r.u('H'); u['lang_create']=r.u('H')
    u['class']=r.u('h'); u['standing_off']=r.p; u['standing']=r.u('2h'); u['dying']=r.u('h'); u['undead']=r.u('h'); r.u('b')
    u['hp']=r.u('h'); u['los']=r.u('f'); u['garrison']=r.u('b'); r.u('3f')
    u['train_sound']=r.u('h'); u['damage_sound']=r.u('h'); u['dead_unit']=r.u('h')
    r.u('b'); r.u('b'); u['icon']=r.u('h'); r.u('b'); r.u('h'); u['enabled']=r.u('b'); r.u('b')
    r.u('2h'); r.u('2h'); r.u('2f'); r.u('b'); r.u('b'); r.u('h'); r.u('b')
    u['res_capacity_off']=r.p; u['resource_capacity']=r.u('h'); r.u('f'); r.u('b'); r.u('b'); r.u('b'); r.u('b'); r.u('b')
    r.u('f'); r.u('b'); u['lang_help_off']=r.p; u['lang_help']=r.u('i'); r.u('i'); r.u('i'); r.u('b'); r.u('b'); r.u('b'); r.u('b')
    r.u('b'); r.u('b'); r.u('b'); r.u('B'); u['civ']=r.u('b'); r.u('h'); r.u('b'); r.u('B'); r.u('3f')
    u['storages']=[r.u('hfb') for _ in range(3)]
    n=r.u('b'); u['damage_graphics']=[]
    for _ in range(n):
        off=r.p; g=r.u('hbbb'); u['damage_graphics'].append((off,)+g)
    u['selection_sound_off']=r.p; u['selection_sound']=r.u('h'); u['dying_sound']=r.u('h'); r.u('b'); r.u('b')
    u['name']=r.b(nl).split(b'\0')[0].decode('latin-1')
    u['copy_off']=r.p; u['copy_id']=r.u('h'); u['base_id']=r.u('h')
    t=u['type']
    if t==20 or t>=25: u['speed_off']=r.p; u['speed']=r.u('f')
    if t>=30:
        u['walking_off']=r.p; u['walking']=r.u('2h'); r.u('f'); r.u('b'); r.u('h'); r.u('b'); r.u('f'); r.u('b'); r.u('5f')
    if t>=40:
        r.u('h'); r.u('f'); u['work_rate_off']=r.p; u['work_rate']=r.u('f'); r.u('2h'); r.u('b')
        u['attack_sound_off']=r.p; u['attack_sound']=r.u('h'); u['move_sound_off']=r.p; u['move_sound']=r.u('h'); r.u('b')
    if t>=50:
        r.u('h'); n=r.u('H'); u['attacks_off']=r.p; u['attacks']=[r.u('2h') for _ in range(n)]
        n=r.u('H'); u['armours_off']=r.p; u['armours']=[r.u('2h') for _ in range(n)]
        r.u('h'); r.u('3f'); u['projectile_off']=r.p; u['projectile']=r.u('h'); r.u('h'); r.u('b'); r.u('h'); r.u('3f'); r.u('b'); r.u('2f')
        u['attack_off']=r.p; u['attack_graphic']=r.u('h'); r.u('h'); r.u('h'); r.u('2f')
    if t==60:
        r.u('5b'); r.u('f')
    if t>=70:
        u['costs_off']=r.p; u['costs']=[r.u('3h') for _ in range(3)]; u['train_time']=r.u('h'); u['train_location']=r.u('h'); r.u('b')
        r.u('2f'); r.u('b'); r.u('b'); u['garrison_graphic']=r.u('i'); r.u('f'); r.u('b'); r.u('3f'); r.u('i')
        u['special_graphic']=r.u('i'); r.u('b'); r.u('h')
    if t==80:
        u['construction_graphic_off']=r.p
        u['construction_graphic']=r.u('h'); u['snow_graphic']=r.u('h'); r.u('b'); r.u('h'); r.u('b')
        u['stack_unit']=r.u('h'); r.u('h'); r.u('h'); u['tech']=r.u('h'); r.u('b')
        u['annexes']=[r.u('h2f') for _ in range(4)]; u['head_unit']=r.u('h'); u['transform_unit']=r.u('h')
        r.u('h'); u['construction_sound_off']=r.p; u['construction_sound']=r.u('h'); r.u('b'); r.u('2f'); r.u('h'); r.u('6b')
    u['_end']=r.p
    return u

def read_civ(r):
    c={'_start':r.p}
    c['player_type']=r.u('b'); c['name']=r.b(20).split(b'\0')[0].decode('latin-1')
    nres=r.u('H'); c['tech_tree']=r.u('h'); c['team_bonus']=r.u('h'); r.u(f'{nres}f')
    c['icon_set']=r.u('b'); nu=r.u('H'); ptrs=r.u(f'{nu}i') if nu else ()
    if nu==1: ptrs=(ptrs,)
    c['units']={}
    for i,p in enumerate(ptrs):
        if p: c['units'][i]=read_unit(r)
    c['_end']=r.p
    return c

def read_civs(d, gaia_name_offset):
    # civ count int16 sits right before Gaia's player_type byte
    p=gaia_name_offset-1
    n=struct.unpack_from('<h',d,p-2)[0]
    r=R(d,p); civs=[read_civ(r) for _ in range(n)]
    return civs, r.p

def read_head(d):
    """Parse VER, terrain restrictions, player colours, sounds and graphics."""
    r=R(d,8)
    ntr=r.u('h'); used=r.u('h')
    r.u(f'{ntr}i'); r.u(f'{ntr}i')
    for _ in range(ntr):
        r.u(f'{used}f'); r.b(16*used)
    npc=r.u('h'); r.b(36*npc)
    ns=r.u('h'); sounds={}
    for _ in range(ns):
        sid=r.u('h'); r.u('h'); ni=r.u('h'); r.u('i'); items=[]
        for _ in range(ni):
            fn=r.b(13).split(b'\0')[0].decode('latin-1'); rid=r.u('i'); prob=r.u('h'); civ=r.u('h'); r.u('h')
            items.append((fn,rid,prob,civ))
        sounds[sid]=items
    ng_off=r.p; ng=r.u('h'); ptrs_off=r.p; ptrs=r.u(f'{ng}i'); graphics={}
    for i,p in enumerate(ptrs):
        if not p: continue
        g={'_start':r.p}
        g['name']=r.b(21).split(b'\0')[0].decode('latin-1'); g['file']=r.b(13).split(b'\0')[0].decode('latin-1')
        g['slp_off']=r.p; g['slp']=r.u('i'); r.u('b'); r.u('b'); g['layer']=r.u('b'); r.u('b'); r.u('b'); r.u('b')
        r.u('4h'); nd=r.u('h'); g['sound']=r.u('h'); asu=r.u('b'); g['frames']=r.u('H'); g['angles']=r.u('H')
        r.u('f'); r.u('f'); r.u('f'); r.u('b'); g['id_off']=r.p; g['id']=r.u('h'); r.u('b'); r.u('b')
        g['deltas_off']=r.p
        g['deltas']=[r.u('hhihhhh') for _ in range(nd)]
        if asu: r.b(12*g['angles'])
        g['_end']=r.p
        graphics[g['id']]=g
    head={'ng_off':ng_off,'ng':ng,'ptrs_off':ptrs_off,'graphics_end':r.p}
    return sounds, graphics, r.p, head

def read_research(r):
    t={'_start':r.p}
    t['req']=list(r.u('6h')); t['costs']=[r.u('hhb') for _ in range(3)]
    t['req_count']=r.u('h'); t['civ']=r.u('h'); t['full_tech']=r.u('h'); t['location']=r.u('h')
    t['lang_name']=r.u('H'); t['lang_desc']=r.u('H'); t['time']=r.u('h'); t['effect']=r.u('h')
    t['type']=r.u('h'); t['icon']=r.u('h'); t['button']=r.u('b'); t['lang_help']=r.u('i'); t['lang_tree']=r.u('i')
    t['hotkey']=r.u('i'); nl=r.u('H'); t['name']=r.b(nl).split(b'\0')[0].decode('latin-1')
    t['_end']=r.p
    return t

def read_researches(d, p):
    r=R(d,p); n=r.u('H'); return [read_research(r) for _ in range(n)], r.p

def _valid_effect_at(d, pos):
    if pos < 0: return None
    nm = d[pos:pos+31].split(b'\0')[0]
    if not all(32 <= c < 127 for c in nm): return None
    cnt = struct.unpack_from('<h', d, pos+31)[0]
    return cnt if 0 <= cnt <= 600 else None

def _clean_name(d, p):
    raw = d[p:p+31]; nm = raw.split(b'\0')[0]
    return len(nm) < 31 and all(c >= 32 for c in nm)

def find_effects(d, anchor, anchor_index, lo=0):
    """Brute force: find the effect-list start q so that parsing anchor_index effects forward from q
    lands exactly on anchor (and the count before q is larger than anchor_index)."""
    unpack = struct.unpack_from
    for q in range(anchor - 33 * anchor_index, max(lo, anchor - 33 * anchor_index - 11 * 600 * anchor_index), -1):
        total = unpack('<h', d, q - 2)[0]
        if total <= anchor_index or total > 5000:
            continue
        p = q; ok = True
        for i in range(anchor_index):
            n = unpack('<h', d, p + 31)[0]
            if n < 0 or n > 600:
                ok = False; break
            p += 33 + 11 * n
            if p > anchor:
                ok = False; break
        if ok and p == anchor:
            first = q; break
    else:
        raise ValueError('effects list not found')
    total = unpack('<h', d, first - 2)[0]
    effects = []; r = R(d, first)
    for i in range(total):
        e = {'_start': r.p, 'name': r.b(31).split(b'\0')[0].decode('latin-1')}
        n = r.u('h'); e['cmds'] = [r.u('bhhhf') for _ in range(n)]; e['_end'] = r.p
        effects.append(e)
    return first - 2, effects, r.p

def locate_effects(d, lo, hi, n_units):
    """Find the effect list between lo and hi. HD 5.7 layout: int32 count, then count effects
    (name[31], int16 n, n * 11-byte commands), immediately followed by the unit-header count
    (int32 == number of unit slots). Returns (count_offset, effects, end_offset)."""
    unpack = struct.unpack_from
    target = struct.pack('<i', n_units)
    for q in range(lo, hi):
        total = unpack('<i', d, q)[0]
        if total < 100 or total > 5000:
            continue
        p = q + 4; ok = True
        for i in range(total):
            if p + 33 > hi: ok = False; break
            n = unpack('<h', d, p + 31)[0]
            if n < 0 or n > 5000: ok = False; break
            p += 33 + 11 * n
        if ok and d[p:p+4] == target:
            effects = []; r = R(d, q + 4)
            for i in range(total):
                e = {'_start': r.p, 'name': r.b(31).split(b'\0')[0].decode('latin-1')}
                n = r.u('h'); e['cmds'] = [list(r.u('bhhhf')) for _ in range(n)]; e['_end'] = r.p
                effects.append(e)
            return q, effects, r.p
    raise ValueError('effects list not found')

def effects_of(d, head):
    gaia = d.find(b'Gaia\x00', head['graphics_end'])
    civs, _ = read_civs(d, gaia)
    nslots = max(max(c['units']) for c in civs) + 1
    return locate_effects(d, head['graphics_end'], gaia, nslots)

TASK_SIZE = 59   # HD 5.7 / TC task record

def read_unit_headers(d, p):
    """int32 count, then per unit: int8 exists [, int16 task count, tasks]. Returns (list of (start,end,exists), end)."""
    n = struct.unpack_from('<i', d, p)[0]; q = p + 4; out = []
    for i in range(n):
        st = q; ex = d[q]; q += 1
        if ex:
            nt = struct.unpack_from('<h', d, q)[0]; q += 2 + TASK_SIZE * nt
        out.append((st, q, ex))
    return out, q

def layout(d):
    """Offsets of every section we edit."""
    s, gr, _, head = read_head(d)
    eff_off, effects, eff_end = effects_of(d, head)
    headers, hdr_end = read_unit_headers(d, eff_end)
    gaia = d.find(b'Gaia\x00', head['graphics_end'])
    civ_count_off = gaia - 3
    civs, civ_end = read_civs(d, gaia)
    researches, res_end = read_researches(d, civ_end)
    return dict(head=head, gr=gr, eff_off=eff_off, effects=effects, eff_end=eff_end, headers=headers,
                hdr_end=hdr_end, civ_count_off=civ_count_off, civs=civs, civ_end=civ_end,
                researches=researches, res_end=res_end)
