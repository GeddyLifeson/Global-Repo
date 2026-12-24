# partb_scan.py: blocks in our diaithir jars that need a tool but sit in no mineable tag, and blocks with no loot table.
# python partb_scan.py jarset.json <pack>/kubejs out.json
import collections, io, json, os, sys, zipfile
import blockprops, measure

# another branch owns these, or has already written their data
LEFT_OUT = ('kaleidoscope_tavern', 'rftoolsbase', 'rftoolsbuilder', 'rftoolspower', 'rftoolsutility')
TOOLS = ('pickaxe', 'axe', 'shovel', 'hoe')


def scan(jarset_path, kubejs):
    jarset = json.load(open(jarset_path))['jars']
    blocks, loot, tags, where = collections.defaultdict(set), set(), collections.defaultdict(set), {}

    def take(n, read, jar):
        p = n.split('/')
        if not n.endswith('.json'):
            return
        if len(p) == 4 and p[0] == 'assets' and p[2] == 'blockstates' and jar:
            blocks[p[1]].add(p[3][:-5])
            where.setdefault(p[1], jar)
        elif len(p) > 4 and p[0] == 'data' and p[2] == 'loot_table' and p[3] == 'blocks':
            loot.add(p[1] + ':' + '/'.join(p[4:])[:-5])
        elif len(p) > 4 and p[0] == 'data' and p[2] == 'tags' and p[3] == 'block':
            tags[p[1] + ':' + '/'.join(p[4:])[:-5]].update(
                v if isinstance(v, str) else v['id'] for v in json.loads(read().decode('utf-8-sig'), strict=False)['values'])

    ours = {}
    for name, path in jarset.items():
        mine = name.startswith('diaithir')
        ours.update({name: path} if mine else {})
        for _, z in measure.zips(path):
            for n in z.namelist():
                take(n, lambda: z.read(n), name if mine else None)
    for dp, _, fs in os.walk(os.path.join(kubejs, 'data')):
        for f in fs:
            full = os.path.join(dp, f)
            with open(full, 'rb') as h:
                take('data/' + os.path.relpath(full, os.path.join(kubejs, 'data')).replace(os.sep, '/'), h.read, None)

    def members(t, seen):
        for v in tags.get(t, ()):
            if not v.startswith('#'):
                yield v
            elif v[1:] not in seen:
                seen.add(v[1:])
                yield from members(v[1:], seen)

    mineable = {b for t in TOOLS for b in members('minecraft:mineable/' + t, set())}
    vanilla = blockprops.vanilla_blocks(jarset['vanilla'])
    marks = collections.defaultdict(set)   # 'ns:path' -> marks
    named = set()
    for name, path in sorted(ours.items()):
        spaces = [ns for ns, jar in where.items() if jar == name and ns != 'minecraft']
        if not spaces:
            continue
        ix = blockprops.Index([path], vanilla)
        regs = ix.registrations(set().union(*[blocks[ns] for ns in spaces]))
        by_class = collections.defaultdict(set)
        for (block, cls) in regs:
            by_class[cls].add(block)
        for (block, cls), m in regs.items():
            # the class belongs to the namespace that owns most of the names it lists, among those that have this one
            package = cls.split('/')
            ns = max((n for n in spaces if block in blocks[n]),
                     key=lambda n: (len(by_class[cls] & blocks[n]), any(part.replace('_', '') == n.replace('_', '')
                                                                       for part in package)))
            marks[ns + ':' + block] |= m
            named.add(ns + ':' + block)
    # realm manifests register from json: the material says which vanilla block the properties come from
    for name, path in ours.items():
        for _, z in measure.zips(path):
            for n in z.namelist():
                if n.startswith('data/diaithir_overworld_biomes/realms/'):
                    j = json.loads(z.read(n))
                    for b in j['blocks']:
                        i = f'{j["modid"]}:{b["id"]}'
                        named.add(i)
                        marks[i] = {'tool'} if b['mat'] in ('stone', 'metal', 'ore') else set()
    out = {}
    for ns in sorted(blocks):
        if ns == 'minecraft' or ns in LEFT_OUT:
            continue
        ids = sorted(ns + ':' + b for b in blocks[ns])
        out[ns] = {'jar': where[ns], 'blocks': len(ids),
                   'read': sum(i in named for i in ids),
                   'need_tool_untagged': [i for i in ids if 'tool' in marks.get(i, ()) and i not in mineable],
                   'unread_untagged': [i for i in ids if i not in named and i not in mineable],
                   'no_loot': [i for i in ids if i not in loot],
                   'no_loot_on_purpose': [i for i in ids if i not in loot and 'noloot' in marks.get(i, ())]}
    return out


if __name__ == '__main__':
    out = scan(sys.argv[1], sys.argv[2])
    json.dump(out, open(sys.argv[3], 'w'), indent=1)
    print(f'{"namespace":28}{"blocks":>7}{"read":>7}{"tool,untagged":>15}{"unread,untagged":>17}{"no loot":>9}{"on purpose":>11}')
    total = collections.Counter()
    for ns, r in out.items():
        row = [r['blocks'], r['read'], len(r['need_tool_untagged']), len(r['unread_untagged']), len(r['no_loot']),
               len(r['no_loot_on_purpose'])]
        total.update(dict(enumerate(row)))
        if any(row[2:]):
            print(f'{ns:28}' + ''.join(f'{v:>{w}}' for v, w in zip(row, (7, 7, 15, 17, 9, 11))))
    print(f'{"total":28}' + ''.join(f'{total[k]:>{w}}' for k, w in enumerate((7, 7, 15, 17, 9, 11))))
