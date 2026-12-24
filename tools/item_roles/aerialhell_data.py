# aerialhell_data.py: port Aerial Hell's loot tables and vanilla-type recipes onto our placeholder port.
# python aerialhell_data.py jarset.json <pack>/kubejs <AerialHell checkout>
# Upstream: github.com/nicochart/AerialHell, branch 26.1.2_NeoForge, CC-BY-NC-SA-4.0. Its json is read, nothing is run.
# Writes kubejs/data/aerialhell/{loot_table,recipe,structure,tags}. The boss tables gen.py writes are left alone.
import collections, glob, json, os, re, sys
import measure, nbt
from common import PROPS, Grid, alternatives, tag_table

JARSET, KUBEJS, UP = sys.argv[1:4]
UPDATA = os.path.join(UP, 'src/main/resources/data/aerialhell')
OUT = os.path.join(KUBEJS, 'data', 'aerialhell')
BOSSES = {'chained_god', 'lilith', 'lunatic_priest', 'mud_cycle_mage'}
# plain blocks on this port (no container or screen), so nothing should be crafted into them or through them
DEAD = re.compile(r'aerialhell:(\w+_(chest|barrel|crafting_table|composter)|stellar_furnace|freezer|oscillator|'
                  r'(broken_)?(weak|high_power)_(light|shadow)_reactor)')
# upstream leaves the drop uncapped: a block must not give back more pieces than it is crafted from
CAPS = {'giant_ganoderma_applanatum_block': 9}
jarset = json.load(open(JARSET))['jars']
items, blocks, lang, modids, parsed, use = measure.measure(jarset, KUBEJS)
jar = next(z for path in jarset.values() for _, z in measure.zips(path)
           if 'data/diaithir_overworld_biomes/realms/aerialhell.json' in z.namelist())
realm = json.loads(jar.read('data/diaithir_overworld_biomes/realms/aerialhell.json'))
BLOCK = {'aerialhell:' + b['id']: b for b in realm['blocks']}
ITEMS = {b for b, v in BLOCK.items() if v['kind'] != 'portal'}
ITEMS |= {'aerialhell:' + i for i in realm['items']} | {'aerialhell:' + g['id'] for g in realm['gear']}
ITEMS |= {i for i in items if not i.startswith('aerialhell:')}
TOOL_MATS = {'stone', 'metal', 'ore'}  # RealmRegistrar copies these from blocks that need the right tool

# what a block that cannot hold a state counts as: a grown crop, a vine with berries, one layer, the lower half
STATE = {'age': '7', 'berries': 'true', 'layers': '1', 'half': 'lower'}
SKIP = object()


def condition(c):
    """The condition as our blocks can evaluate it, or True / False when the block has no such state."""
    kind = c['condition'].split(':')[-1]
    if kind in ('block_state_property', 'location_check'):
        p = c['predicate']['block'] if kind == 'location_check' else c
        block = p.get('block') or p.get('blocks')
        state = p.get('properties') or p.get('state') or {}
        has = PROPS.get(BLOCK[block]['kind'], set()) if block in BLOCK else set()
        if state and not set(state) <= has:
            return True if kind == 'location_check' else all(STATE.get(k) == v for k, v in state.items())
        return c
    if kind == 'inverted':
        t = condition(c['term'])
        return (not t) if isinstance(t, bool) else dict(c, term=t)
    if kind in ('any_of', 'all_of'):
        hit = kind == 'any_of'
        terms = [condition(t) for t in c['terms']]
        if any(t is hit for t in terms):
            return hit
        terms = [t for t in terms if not isinstance(t, bool)]
        return dict(c, terms=terms) if terms else not hit
    if kind == 'match_tool' and 'enchantments' in c.get('predicate', {}):
        # upstream's pre-1.21 form: the game ignores the unknown key and every tool would match
        pred = dict(c['predicate'])
        pred['predicates'] = {'minecraft:enchantments': pred.pop('enchantments')}
        return dict(c, predicate=pred)
    return c


def unknown(x):
    """Any reference to an Aerial Hell thing the port does not register."""
    if isinstance(x, str):
        return x.startswith('aerialhell:') and x not in BLOCK and x not in ITEMS
    if isinstance(x, list):
        return any(map(unknown, x))
    return isinstance(x, dict) and any(unknown(v) for k, v in x.items() if k != 'random_sequence')


def node(e):
    """A pool or entry without what the port cannot load; SKIP when nothing is left of it."""
    conds = [condition(c) for c in e.get('conditions', [])]
    if any(c is False for c in conds) or unknown([c for c in conds if not isinstance(c, bool)]):
        return SKIP
    e = dict(e)
    e.pop('conditions', None)
    if any(not isinstance(c, bool) for c in conds):
        e['conditions'] = [c for c in conds if not isinstance(c, bool)]
    for key in ('entries', 'children'):
        if key in e:
            e[key] = [n for n in map(node, e[key]) if n is not SKIP]
            if not e[key]:
                return SKIP
    if e.get('type', '').endswith('alternatives'):
        # the game flags anything after a child without conditions as unreachable
        first = next((i for i, c in enumerate(e['children']) if not c.get('conditions')), len(e['children']))
        e['children'] = e['children'][:first + 1]
    if e.get('type', '').split(':')[-1] in ('item', 'tag') and e['name'] not in ITEMS and e['type'].endswith('item'):
        return SKIP
    if e.get('type') == 'minecraft:tag' and e['name'].startswith('aerialhell:'):
        return SKIP   # the jar ships no such tag
    if 'functions' in e:
        e['functions'] = [f for f in e['functions'] if not unknown(f)]
    return e


def table(up):
    pools = [n for n in map(node, up.get('pools', [])) if n is not SKIP]
    return dict(up, pools=pools) if pools else None


def only_self(t, block):
    """A table that says no more than the jar's own: the block drops itself."""
    if len(t['pools']) != 1 or len(t['pools'][0]['entries']) != 1:
        return False
    pool, e = t['pools'][0], t['pools'][0]['entries'][0]
    said = [c['condition'] for c in pool.get('conditions', []) + e.get('conditions', [])]
    return e.get('name') == block and all(c.endswith('survives_explosion') for c in said) and not any(
        not f['function'].endswith('explosion_decay') for f in e.get('functions', []))


def write(rel, obj):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as h:
        json.dump(obj, h, indent=2)
        h.write('\n')


def read(path):
    with open(path, encoding='utf-8') as h:
        return json.load(h)


skipped = collections.defaultdict(list)
count = collections.Counter()

for block, spec in sorted(BLOCK.items()):
    name = block.split(':')[1]
    path = os.path.join(UPDATA, 'loot_table/blocks', name + '.json')
    if not os.path.exists(path):
        skipped['no upstream table'].append(name)
        continue
    t = table(read(path))
    # upstream caps some drops before the Fortune bonus, which lets Fortune pass the cap
    for e in (c for p in (t or {}).get('pools', []) for x in p['entries'] for c in x.get('children', [x])):
        names = [f['function'].split(':')[-1] for f in e.get('functions', [])]
        if 'limit_count' in names and 'apply_bonus' in names and names.index('limit_count') < names.index('apply_bonus'):
            e['functions'].insert(names.index('apply_bonus'), e['functions'].pop(names.index('limit_count')))
    if t and name in CAPS:
        for e in (c for p in t['pools'] for x in p['entries'] for c in x.get('children', [x])):
            fns = e.get('functions', [])
            if any(f['function'].endswith('apply_bonus') for f in fns):
                at = next((k for k, f in enumerate(fns) if f['function'].endswith('explosion_decay')), len(fns))
                fns.insert(at, {'function': 'minecraft:limit_count', 'limit': {'max': CAPS[name]}})
    if not t:
        skipped['nothing registered to drop'].append(name)
    elif only_self(t, block):
        count['same as jar'] += 1
    elif spec['mat'] in TOOL_MATS and 'shears' in json.dumps(t) and 'table_bonus' not in json.dumps(t) \
            and 'silk_touch' not in json.dumps(t):
        skipped['needs shears, but the placeholder block needs a pickaxe'].append(name)
    elif name == 'stellar_wheat':
        # grown wheat drops itself and seeds; a placeholder block that cannot grow would hand out seeds forever
        skipped['would duplicate seeds'].append(name)
    else:
        write(f'loot_table/blocks/{name}.json', t)
        count['block tables'] += 1

for path in sorted(glob.glob(os.path.join(UPDATA, 'loot_table/entities/*.json'))):
    name = os.path.basename(path)[:-5]
    if name in BOSSES:
        continue
    t = table(read(path))
    if t:
        write(f'loot_table/entities/{name}.json', t)
        count['mob tables'] += 1
    else:
        skipped['nothing registered to drop'].append(name)

# chests: the jar's structures are placeholder cubes with no chest, so put one on the floor per upstream table
BOAT = ['floating_boat/' + os.path.basename(p)[:-5]
        for p in sorted(glob.glob(os.path.join(UPDATA, 'loot_table/chests/floating_boat/*.json')))]
CHESTS = {
    'stellar_stone_bricks_tower': ['stellar_stone_bricks_tower_chest'],
    'shadow_pine_tower': ['shadow_pine_tower_chest'],
    'copper_pine_cottage': ['copper_pine_cottage_loot'],
    'lapis_robinia_hut': ['lapis_robinia_hut_chest'],
    'mud_dungeon': ['mud_dungeon_chest', 'mud_dungeon_treasure'],
    'lunatic_temple': ['lunatic_chest', 'lunatic_treasure'],
    'golden_nether_prison': ['golden_nether_chest', 'golden_nether_treasure'],
    'shadow_catacombs': ['shadow_chest', 'shadow_treasure'],
    'upside_down_pyramid': ['pyramid_chest', 'pyramid_treasure'],
    'cloud_abandonned_portal': ['aerial_hell_abandonned_portal_chest'],
    'ground_abandonned_portal': ['aerial_hell_abandonned_portal_chest'],
    'overworld_abandonned_portal': ['overworld_abandonned_portal_chest'],
    'slippery_sand_ocean_abandonned_structure': ['paper_farm_chest'],
    'floating_boat': BOAT,
}
for structure, tables in CHESTS.items():
    wanted = []
    for name in tables:
        t = table(read(os.path.join(UPDATA, f'loot_table/chests/{name}.json')))
        if t:
            write(f'loot_table/chests/{name}.json', t)
            wanted.append('aerialhell:chests/' + name)
    count['chests placed'] += len(wanted)
    data = nbt.add_chests(jar.read(f'data/aerialhell/structure/{structure}.nbt'), wanted)
    os.makedirs(os.path.join(OUT, 'structure'), exist_ok=True)
    with open(os.path.join(OUT, 'structure', structure + '.nbt'), 'wb') as h:
        h.write(data)
count['chest tables'] = len(glob.glob(os.path.join(OUT, 'loot_table/chests/**/*.json'), recursive=True))

# item tags upstream recipes use and the jar lacks
wood = [b for b, v in BLOCK.items() if v['mat'] == 'wood']
TAGS = {'aerialhell_planks': [b for b in wood if b.endswith('_planks') and 'chiseled_' not in b],
        'aerialhell_wooden_slabs': [b for b in wood if BLOCK[b]['kind'] == 'slab'],
        'shadow_log': [b for b in BLOCK if b.split(':')[1] in ('shadow_pine_log', 'shadow_pine_wood',
                       'stripped_shadow_pine_log', 'stripped_shadow_pine_wood')],
        'stellar_portal_frame_ore': ['aerialhell:stellar_portal_frame_ore']}
tags = tag_table(parsed)
for name, values in TAGS.items():
    if not tags.get('aerialhell:' + name):
        write(f'tags/item/{name}.json', {'values': sorted(values)})
        tags['aerialhell:' + name].update(values)

# recipes: vanilla types only (the freezer and oscillator have no working block here)
grid = Grid({k: v for k, v in parsed.items() if k[0] != 'diaithir_roles'})
have = {(ns, path) for ns, kind, path in parsed if kind == 'recipe'}
cuts = {(j.get('ingredient') if isinstance(j.get('ingredient'), str) else None, j['result']['id'])
        for (ns, kind, path), (_, j) in parsed.items()
        if kind == 'recipe' and isinstance(j, dict) and str(j.get('type', '')).endswith('stonecutting')}
for path in sorted(glob.glob(os.path.join(UPDATA, 'recipe/*.json'))):
    name, j = os.path.basename(path)[:-5], read(path)
    kind = j['type'].split(':')
    if ('aerialhell', name) in have:
        continue
    if any(DEAD.fullmatch(v) for v, _ in measure.strings(j)):
        skipped['makes or uses a block that does nothing on this port'].append(name)
        continue
    if kind[0] != 'minecraft':
        skipped['freezer or oscillator recipe'].append(name)
        continue
    kind = kind[1]
    ins = list(j.get('key', {}).values()) or j.get('ingredients') or [
        j[k] for k in ('ingredient', 'template', 'base', 'addition') if k in j]
    out = j['result']['id']
    if out.startswith('aerialhell:overheated_'):
        skipped['only the freezer takes what it makes'].append(name)
        continue
    if out not in ITEMS or not all(alternatives(i, tags) and alternatives(i, tags) <= ITEMS for i in ins):
        skipped['recipe uses an id the port does not register'].append(name)
        continue
    slots = [alternatives(i, tags) for i in ins]
    key = {k: alternatives(v, tags) for k, v in j.get('key', {}).items()}
    if (kind == 'crafting_shaped' and grid.clash_shaped(j['pattern'], key)
            or kind == 'crafting_shapeless' and grid.clash_shapeless(slots)
            or kind == 'smelting' and slots[0] & grid.smelted
            or kind == 'stonecutting' and (ins[0], out) in cuts):
        skipped['another recipe already takes that input'].append(name)
        continue
    if kind == 'crafting_shaped':
        grid.add_shaped(j['pattern'], key)
    elif kind == 'crafting_shapeless':
        grid.add_shapeless(slots)
    elif kind == 'smelting':
        grid.smelted |= slots[0]
    write(f'recipe/{name}.json', j)
    count['recipes'] += 1

# upstream finishes these ores in the freezer or oscillator: with neither here, the ore's drop smelts to the material
SMELT = {'raw_ruby': 'ruby', 'ruby_ore': 'ruby', 'raw_volucite': 'volucite_shard', 'raw_azurite_crystal': 'azurite_crystal'}
for i, o in SMELT.items():
    write(f'recipe/{o}_from_{i}_smelting.json', {'type': 'minecraft:smelting', 'category': 'misc',
          'ingredient': 'aerialhell:' + i, 'result': {'id': 'aerialhell:' + o}, 'experience': 0.7, 'cookingtime': 200})
    count['recipes'] += 1

print(dict(count))
for why, names in sorted(skipped.items()):
    print(f'{why}: {len(names)}:', ' '.join(names))
