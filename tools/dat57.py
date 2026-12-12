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
    u['selection_sound']=r.u('h'); u['dying_sound']=r.u('h'); r.u('b'); r.u('b')
    u['name']=r.b(nl).split(b'\0')[0].decode('latin-1')
    u['copy_id']=r.u('h'); u['base_id']=r.u('h')
    t=u['type']
    if t==20 or t>=25: u['speed']=r.u('f')
    if t>=30:
        u['walking_off']=r.p; u['walking']=r.u('2h'); r.u('f'); r.u('b'); r.u('h'); r.u('b'); r.u('f'); r.u('b'); r.u('5f')
    if t>=40:
        r.u('h'); r.u('f'); u['work_rate_off']=r.p; u['work_rate']=r.u('f'); r.u('2h'); r.u('b')
        u['attack_sound']=r.u('h'); u['move_sound']=r.u('h'); r.u('b')
    if t>=50:
        r.u('h'); n=r.u('H'); r.u(f'{2*n}h') if n else None; n=r.u('H'); r.u(f'{2*n}h') if n else None
        r.u('h'); r.u('3f'); r.u('h'); r.u('h'); r.u('b'); r.u('h'); r.u('3f'); r.u('b'); r.u('2f')
        u['attack_graphic']=r.u('h'); r.u('h'); r.u('h'); r.u('2f')
    if t==60:
        r.u('5b'); r.u('f')
    if t>=70:
        u['costs']=[r.u('3h') for _ in range(3)]; u['train_time']=r.u('h'); u['train_location']=r.u('h'); r.u('b')
        r.u('2f'); r.u('b'); r.u('b'); u['garrison_graphic']=r.u('i'); r.u('f'); r.u('b'); r.u('3f'); r.u('i')
        u['special_graphic']=r.u('i'); r.u('b'); r.u('h')
    if t==80:
        u['construction_graphic_off']=r.p
        u['construction_graphic']=r.u('h'); u['snow_graphic']=r.u('h'); r.u('b'); r.u('h'); r.u('b')
        u['stack_unit']=r.u('h'); r.u('h'); r.u('h'); u['tech']=r.u('h'); r.u('b')
        u['annexes']=[r.u('h2f') for _ in range(4)]; u['head_unit']=r.u('h'); u['transform_unit']=r.u('h')
        r.u('h'); u['construction_sound']=r.u('h'); r.u('b'); r.u('2f'); r.u('h'); r.u('6b')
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
