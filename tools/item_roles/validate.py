# validate.py: check the generated role recipes and count what is still orphaned.
# python validate.py jarset.json <pack>/kubejs <plans dir>   (exit 1 on any failure)
import collections, csv, glob, json, os, sys
import measure
from common import Ages, Grid, NOT_ITEMS, alternatives, tag_table

JARSET, KUBEJS, PLANS = sys.argv[1:4]
OUT = os.path.join(KUBEJS, 'data', 'diaithir_roles', 'recipe')
STATION = {'minecraft:crafting_shapeless': 'minecraft:crafting_table', 'minecraft:crafting_shaped': 'minecraft:crafting_table',
           'minecraft:smelting': 'minecraft:furnace', 'minecraft:stonecutting': 'minecraft:stonecutter'}
jarset = json.load(open(JARSET))['jars']
items, blocks, lang, modids, parsed, use = measure.measure(jarset, KUBEJS)
ages = Ages(os.path.dirname(os.path.abspath(PLANS)), KUBEJS, jarset)
tags = tag_table(parsed)
errors = collections.defaultdict(list)

new = {}
for dp, _, fs in os.walk(OUT):
    for f in fs:
        path = os.path.join(dp, f)
        ns, _, rest = os.path.relpath(path, OUT).replace('\\', '/')[:-5].partition('/')
        try:
            with open(path, encoding='utf-8') as h:
                new[f'{ns}:{rest}'] = json.load(h)
        except ValueError as e:
            errors['json'].append(f'{path}: {e}')


def parts(j):
    """(ingredient ids with counts, output id, output count) of a role recipe."""
    if j['type'] == 'minecraft:crafting_shaped':
        need = collections.Counter(j['key'][c] for row in j['pattern'] for c in row if c != ' ')
    else:
        need = collections.Counter(j['ingredients'] if 'ingredients' in j else [j['ingredient']])
    return need, j['result']['id'], j['result'].get('count', 1)


for target, j in new.items():
    if j.get('type') not in STATION:
        errors['type'].append(f'{target}: {j.get("type")}')
        continue
    need, out, _ = parts(j)
    missing = [i for i in [*need, out, target] if i not in items or NOT_ITEMS.fullmatch(i)]
    if missing:
        errors['missing id'].append(f'{target}: {missing}')
        continue
    top, got = max(ages.of(i) for i in need), ages.of(out)
    if got > top:
        errors['age'].append(f'{target}: {out} is Age {got} but needs only Age {top}')
    if out == target and (top > got or ages.of(STATION[j['type']]) > got):
        errors['age'].append(f'{target}: Age {got} item needs Age {max(top, ages.of(STATION[j["type"]]))}')
    if out != target and target not in need:
        errors['role'].append(f'{target}: recipe neither makes nor consumes it')

# entity loot tables: every item known, and no boss drops a trophy of an earlier Age than its own
tables = 0
for ns in ('aerialhell', 'stellaris'):
    folder = os.path.join(KUBEJS, 'data', ns, 'loot_table', 'entities')
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        try:
            with open(os.path.join(folder, f), encoding='utf-8') as h:
                names = set(measure.loot_names(json.load(h)))
        except ValueError as e:
            errors['json'].append(f'{f}: {e}')
            continue
        tables += any(n.endswith('_trophy') for n in names)
        for n in names - set(items) - {'#' + t for t in tags if tags[t]}:
            errors['missing id'].append(f'{ns}/{f}: {n}')
        for n in names:
            if n in items and n.endswith('_trophy') and ages.of(n) < ages.of(ns + ':' + f[:-5] + '_spawn_egg'):
                errors['age'].append(f'{ns}/{f}: drops {n} of an earlier Age')

# clashes: nothing already in the pack, and no two new recipes, may answer to the same grid or furnace input
grid = Grid({k: v for k, v in parsed.items() if k[0] != 'diaithir_roles'})
for target, j in sorted(new.items()):
    if j['type'] == 'minecraft:crafting_shapeless':
        if grid.clash_shapeless(j['ingredients']):
            errors['clash'].append(target)
        grid.add_shapeless(j['ingredients'])
    elif j['type'] == 'minecraft:crafting_shaped':
        if grid.clash_shaped(j['pattern'], j['key']):
            errors['clash'].append(target)
        grid.add_shaped(j['pattern'], j['key'])
    elif j['type'] == 'minecraft:smelting':
        if j['ingredient'] in grid.smelted:
            errors['clash'].append(target)
        grid.smelted.add(j['ingredient'])


def stacks(x):
    """[(accepted ids, count)] for any recipe's input or output field, modded layouts included."""
    if x is None:
        return []
    if isinstance(x, str):
        return [(alternatives(x, tags), 1)]
    if isinstance(x, list):
        return [s for v in x for s in stacks(v)]
    if isinstance(x, dict):
        n = x.get('count', x.get('amount', 1))
        n = n if isinstance(n, int) and n > 0 else 1
        inner = x.get('id') or x.get('item') or ('#' + x['tag'] if isinstance(x.get('tag'), str) else None)
        if isinstance(inner, str):
            return [(alternatives(inner, tags), n)]
        return [(s, n * c) for s, c in stacks(x.get('ingredient') or x.get('stack') or x.get('children'))]
    return []


def edges(j):
    """input id -> output id with the most output one unit of that input can give."""
    if 'pattern' in j and 'key' in j:
        cells = collections.Counter(c for row in j['pattern'] for c in row if c != ' ')
        ins = [(alternatives(j['key'][c], tags), n) for c, n in cells.items() if c in j['key']]
    else:
        ins = stacks(j.get('ingredients') or j.get('ingredient') or j.get('input') or j.get('inputs'))
    total = collections.Counter()
    for ids, n in ins:
        for i in ids:
            total[i] += n
    for ids, m in stacks(j.get('result') or j.get('results') or j.get('output') or j.get('outputs')):
        for o in ids:
            # an input that is also the result is a catalyst: only what it adds comes from the other inputs
            made = m - total.get(o, 0)
            for i, n in total.items():
                if i != o and made > 0:
                    yield i, o, made / n


graph = collections.defaultdict(dict)
for (ns, kind, path), (_, j) in parsed.items():
    if (kind == 'recipe' and isinstance(j, dict) and j.get('type') not in measure.NOT_CONSUMED
            and not measure.disabled(j, modids | {'minecraft', 'neoforge', 'c', ns})):
        for i, o, r in edges(j):
            if r > graph[i].get(o, 0):
                graph[i][o] = r


def best(start, goal, depth=8):
    """Largest amount of goal that one start can become within depth recipes."""
    seen, frontier, top = {start: 1.0}, {start: 1.0}, 0.0
    for _ in range(depth):
        step = {}
        for a, amount in frontier.items():
            for b, r in graph.get(a, {}).items():
                v = amount * r
                if b == goal:
                    top = max(top, v)
                if v > seen.get(b, 0) * 1.0001 and v > 1e-4:
                    seen[b] = step[b] = v
        frontier = step
    return top


for target, j in new.items():
    need, out, n = parts(j)
    for i, c in need.items():
        gain = n / c * best(out, i)
        if gain > 1.0001:
            errors['gain loop'].append(f'{target}: {i} -> {out} -> {i} returns x{gain:.2f}')

# Aerial Hell's ores, tool tags and portal parts are hand-written under kubejs/data: every reference must resolve
realms = {path: j for (ns, kind, path), (_, j) in parsed.items() if ns == 'diaithir_overworld_biomes' and kind == 'realms'}
registered = lambda i: (any(b['id'] == i.split(':')[1] for b in realms[i.split(':')[0]]['blocks'])
                        if i.split(':')[0] in realms else i in blocks)


def data(kind, ref, folder):
    ns, _, path = ref.partition(':')
    hit = parsed.get((ns, kind, f'{folder}/{path}'))
    if not hit:
        errors['worldgen'].append(f'{ref}: no {folder}')
    return hit and hit[1]


ores, features = set(), 0
for (ns, kind, path), (src, j) in parsed.items():
    if not (kind == 'neoforge' and path.startswith('biome_modifier/') and src.startswith('kubejs/')
            and j['type'] == 'neoforge:add_features'):
        continue
    if j['biomes'].startswith('#') and not j['biomes'].startswith('#minecraft:'):
        data('tags', j['biomes'][1:], 'worldgen/biome')
    for ref in [j['features']] if isinstance(j['features'], str) else j['features']:
        features += 1
        placed = data('worldgen', ref, 'placed_feature')
        found = placed and data('worldgen', placed['feature'], 'configured_feature')
        for t in (found or {}).get('config', {}).get('targets', []):
            for block in filter(None, (t['state']['Name'], t['target'].get('block'))):
                if not registered(block):
                    errors['worldgen'].append(f'{ref}: {block} is not a registered block')
            ores.add(t['state']['Name'])

hell = realms['aerialhell']['blocks']
errors['worldgen'] += [f'aerialhell:{b["id"]}: nothing generates it' for b in hell
                       if b['id'].endswith('_ore') and 'aerialhell:' + b['id'] not in ores]
tagged = {}
for f in glob.glob(os.path.join(KUBEJS, 'data', 'minecraft', 'tags', 'block', 'mineable', '*.json')):
    with open(f, encoding='utf-8') as h:
        tagged[os.path.basename(f)[:-5]] = {v if isinstance(v, str) else v['id'] for v in json.load(h)['values']}
picked = tagged['pickaxe']
need = {'aerialhell:' + b['id'] for b in hell if b['mat'] in ('stone', 'metal', 'ore')}
errors['worldgen'] += [f'{i}: drops nothing, not in mineable/pickaxe' for i in sorted(need - picked)]
errors['worldgen'] += [f'mineable/{t}: {i} is not a registered block'
                       for t, ids in tagged.items() for i in sorted(ids) if not registered(i)]

# the overridden noise settings are the mod's own, minus the bedrock roof
key = 'data/aerialhell/worldgen/noise_settings/aerial_hell.json'
original = next(json.loads(z.read(key)) for path in jarset.values() for _, z in measure.zips(path) if key in z.namelist())
rules = original['surface_rule']['sequence']
rules[:] = [r for r in rules if 'minecraft:bedrock_roof' not in json.dumps(r)]
if parsed['aerialhell', 'worldgen', 'noise_settings/aerial_hell'][1] != original:
    errors['worldgen'].append('noise_settings/aerial_hell differs from the mod beyond the bedrock roof: redo the override')

# Aerial Hell's recipes under kubejs: known ids, and no grid or furnace input that another recipe already takes
mine = {k: j for k, (src, j) in parsed.items() if k[1] == 'recipe' and src.startswith('kubejs/data/aerialhell/')}
grid = Grid({k: v for k, v in parsed.items() if k not in mine})
# the best ratio other recipes already give: a copy of one of them adds no new loop
known = collections.Counter()
for k, (_, j) in parsed.items():
    if k[1] == 'recipe' and k not in mine and isinstance(j, dict):
        for i, o, r in edges(j):
            known[i, o] = max(known[i, o], r)
for (ns, _, path), j in sorted(mine.items()):
    ins = list(j['key'].values()) if 'key' in j else j.get('ingredients') or [
        j[k] for k in ('ingredient', 'template', 'base', 'addition') if k in j]
    bad = [i for i in [*ins, j['result']['id']] if not alternatives(i, tags) or not alternatives(i, tags) <= set(items)]
    if bad:
        errors['worldgen'].append(f'{ns}:{path}: unknown {bad}')
        continue
    slots = [alternatives(i, tags) for i in ins]
    if j['type'] == 'minecraft:crafting_shaped':
        key = {k: alternatives(v, tags) for k, v in j['key'].items()}
        if grid.clash_shaped(j['pattern'], key):
            errors['clash'].append(f'{ns}:{path}')
        grid.add_shaped(j['pattern'], key)
    elif j['type'] == 'minecraft:crafting_shapeless':
        if grid.clash_shapeless(slots):
            errors['clash'].append(f'{ns}:{path}')
        grid.add_shapeless(slots)
    elif j['type'] == 'minecraft:smelting':
        if slots[0] & grid.smelted:
            errors['clash'].append(f'{ns}:{path}')
        grid.smelted |= slots[0]
    elif j['type'] not in ('minecraft:blasting', 'minecraft:stonecutting', 'minecraft:smithing_transform'):
        errors['type'].append(f'{ns}:{path}: {j["type"]}')
    need = collections.Counter(j['key'][c] for row in j['pattern'] for c in row if c != ' ') if 'pattern' in j else \
        collections.Counter(i for i in ins if isinstance(i, str))
    for i, c in need.items():
        if isinstance(i, str) and not i.startswith('#') and i != j['result']['id']:
            gain = j['result'].get('count', 1) / c * best(j['result']['id'], i)
            if gain > 1.0001 and j['result'].get('count', 1) / c > known[i, j['result']['id']] * 1.0001:
                errors['gain loop'].append(f'{ns}:{path}: {i} returns x{gain:.2f}')
print('hand-written features', features, '| ore blocks generated', len(ores), '| hand-written recipes', len(mine))

with open(os.path.join(PLANS, 'ITEM_ROLES_CLOSE.csv'), encoding='utf-8', newline='') as h:
    proof = {r['id']: r for r in csv.DictReader(h)}
strict = [i for i in items if not any(k in use[i] for k in measure.STRICT_EXCLUDES)]
unexplained = [i for i in strict if i not in proof or proof[i]['status'] in ('OPEN', 'role') or not proof[i]['role_or_proof']]
# "smelted from its ore" must be true: gen writes no recipe for an ore that a tag already counts as used
unexplained += [i for i, r in proof.items() if r['status'] == 'made' and 'made' not in use.get(i, {})]
boss = [i for i in strict if i.startswith('diaithirbosses:')]
boss_open = [i for i in unexplained if i.startswith('diaithirbosses:')]
if unexplained:
    errors['unexplained'] = unexplained

print('items', len(items), '| boss loot tables', tables, '| new recipes', len(new), '| types', dict(collections.Counter(j['type'].split(':')[1] for j in new.values())))
print('strict orphans', len(strict), '| with a proof of use', len(strict) - len(unexplained), '| unexplained', len(unexplained))
print('boss items', sum(1 for i in items if i.startswith('diaithirbosses:')), '| strict', len(boss), '| unexplained', len(boss_open))
for k in ('json', 'type', 'missing id', 'age', 'role', 'clash', 'gain loop', 'worldgen', 'unexplained'):
    print(f'{k}: {len(errors[k])}')
    for line in errors[k][:15]:
        print('   ', line)
sys.exit(1 if any(errors.values()) else 0)
