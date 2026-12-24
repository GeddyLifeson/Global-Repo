# sources.py: which role recipes need a material that nothing in the pack gives out yet, and why.
# python sources.py jarset.json <pack>/kubejs
# A source is: vanilla, placed by worldgen or a structure, a boss or elite drop, loot, trade or a recipe.
# Not modelled: whether the player can reach the dimension, or has the tool a block needs.
import collections, json, os, re, sys
import measure
from common import alternatives, mentioned_in_world, tag_table

jarset = json.load(open(sys.argv[1]))['jars']
KUBEJS = sys.argv[2]
items, blocks, lang, modids, parsed, _ = measure.measure(jarset, KUBEJS)
tags = tag_table(parsed)

have = {i for i in items if i.startswith('minecraft:')} | mentioned_in_world(jarset, KUBEJS, set(items))
# drops made from code, so no loot table names them: elite tokens, each boss's loot and trophy, rush rewards
for path in jarset.values():
    for _, z in measure.zips(path):
        for n in z.namelist():
            if re.fullmatch(r'data/[^/]+/(elites|rush|boss/[^/]+)\.json', n):
                j = json.loads(z.read(n))
                have |= {j['token']['item']} if 'token' in j else set()
                have |= {d['item'] for d in j.get('loot', []) + j.get('rewards', [])}
                if '/boss/' in n:
                    have.add(f"{n.split('/')[1]}:{j['id']}_trophy")

recipes, loot, roles = [], [], []
for (ns, kind, path), (_, j) in parsed.items():
    if not isinstance(j, dict) or measure.disabled(j, modids):
        continue
    if kind in ('recipe', 'recipes'):
        ins, outs = [], set()

        def walk(x, out=False):
            if isinstance(x, str):
                if measure.ID.match(x):
                    outs.add(x) if out else ins.append(x)
            elif isinstance(x, list):
                for v in x:
                    walk(v, out)
            elif isinstance(x, dict):
                for k, v in x.items():
                    if k in ('type', 'neoforge:conditions', 'conditions', 'category', 'group'):
                        continue
                    o = out or bool(measure.OUT_KEYS.search(k))
                    if k == 'tag' and isinstance(v, str):
                        outs.add('#' + v.lstrip('#')) if o else ins.append('#' + v.lstrip('#'))
                    else:
                        walk(v, o)

        walk(j)
        recipes.append((ins, outs))
        if ns == 'diaithir_roles':
            roles.append((path.replace('/', ':', 1), ins, j['result']['id']))
    elif kind.startswith('loot') or kind in ('villager_trade', 'trade_set'):
        own = ns + ':' + path[7:] if path.startswith('blocks/') else None
        loot += [(own, n) for n in measure.loot_names(j) if n != own]


def ok(i):
    if i.startswith('#'):
        found = alternatives(i, tags)
        return not found or any(a in have for a in found)
    return i in have or i not in items


while True:
    before = len(have)
    for ins, outs in recipes:
        if all(ok(i) for i in ins):
            have |= outs
    have |= {n for own, n in loot if own is None or own in have}
    if len(have) == before:
        break

made, dropped = collections.defaultdict(list), collections.defaultdict(list)
for ins, outs in recipes:
    for o in outs:
        made[o].append(sorted({i for i in ins if not ok(i)}))
for own, n in loot:
    dropped[n].append(own)


def cause(i):
    if made[i]:
        return 'its recipe needs ' + ', '.join(min(made[i], key=len))
    if dropped[i]:
        return 'only drops from ' + ', '.join(sorted(set(dropped[i]))[:3])
    return 'no recipe, drop, trade or world placement'


# "make" recipes craft their own item; "use up" recipes turn their own item into something else
blocked = []
for kind, group in (('make', [(i, ins) for i, ins, out in roles if i == out]),
                    ('use up', [(i, ins) for i, ins, out in roles if i != out])):
    dead = [(i, [x for x in ins if not ok(x)]) for i, ins in group]
    dead = [(i, miss) for i, miss in dead if miss]
    print(f'{kind} recipes {len(group)} | needing a material with no source {len(dead)}',
          dict(collections.Counter(i.split(':')[0] for i, _ in dead).most_common()))
    blocked += dead
count = collections.Counter(i for _, miss in blocked for i in set(miss))
seen = set()
queue = [i for i, _ in count.most_common()]
while queue:
    i = queue.pop(0)
    if i in seen:
        continue
    seen.add(i)
    print(f'{count[i] or "-":>4}  {i}: {cause(i)}')
    if made[i]:
        queue += min(made[i], key=len)
