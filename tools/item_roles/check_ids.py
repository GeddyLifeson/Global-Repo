# check_ids.py: every id named by the pack's own loot tables, vanilla-type recipes, block tags and chest structures
# must resolve. python check_ids.py jarset.json <pack>/kubejs <neoforge universal jar> <git ref>
# Exit 1 on a failure in a file changed since <git ref>; failures in untouched files are listed but do not fail.
import collections, json, os, subprocess, sys, zipfile
import measure, nbt
from common import PROPS, alternatives

VANILLA_TYPES = {'crafting_shaped', 'crafting_shapeless', 'crafting_transmute', 'smelting', 'blasting', 'smoking',
                 'campfire_cooking', 'stonecutting', 'smithing_transform'}


def all_item_tags(jarset, kubejs):
    """Every jar's values of each item tag, merged: the game merges them, tag_table sees only one file."""
    tags = collections.defaultdict(set)

    def take(name, raw):
        p = name.split('/')
        if len(p) > 4 and p[0] == 'data' and p[2] == 'tags' and p[3] == 'item' and name.endswith('.json'):
            tags[p[1] + ':' + '/'.join(p[4:])[:-5]].update(
                v if isinstance(v, str) else v['id'] for v in json.loads(raw.decode('utf-8-sig'), strict=False)['values'])

    for path in jarset.values():
        for _, z in measure.zips(path):
            for n in z.namelist():
                if n.startswith('data/') and '/tags/item/' in n:
                    take(n, z.read(n))
    for dp, _, fs in os.walk(os.path.join(kubejs, 'data')):
        for f in fs:
            full = os.path.join(dp, f)
            with open(full, 'rb') as h:
                take(os.path.relpath(full, kubejs).replace(os.sep, '/'), h.read())
    return tags


def main(jarset_path, kubejs, neoforge, since):
    jarset = json.load(open(jarset_path))['jars']
    jarset['neoforge'] = neoforge
    git = lambda *a: subprocess.run(['git', '-C', kubejs, *a], capture_output=True, text=True, check=True).stdout.split('\n')
    changed = {n[len('data/'):] for n in git('diff', '--name-only', '--relative', since, '--', 'data')
               + git('ls-files', '--others', '--exclude-standard', '--', 'data') if n}
    items, blocks, lang, modids, parsed, _ = measure.measure(jarset, kubejs)
    items = set(items)
    blocks = set(blocks)
    kinds = {}
    for (ns, kind, path), (_, j) in parsed.items():
        if ns == 'diaithir_overworld_biomes' and kind == 'realms':
            # the manifest is what gets registered; an asset file alone is not an item
            ids = {f'{path}:{b["id"]}': b for b in j['blocks']}
            kinds.update({i: b['kind'] for i, b in ids.items()})
            own = set(ids) | {f'{path}:{i}' for i in j['items']} | {f'{path}:{g["id"]}' for g in j['gear']}
            items = {i for i in items if not i.startswith(path + ':')} | (own - {i for i in ids if ids[i]['kind'] == 'portal'})
            blocks |= set(ids)
    tags = all_item_tags(jarset, kubejs)
    block_tags = {f'{ns}:{path.split("/", 1)[1]}' for ns, kind, path in parsed
                  if kind == 'tags' and path.split('/')[0] == 'block'}
    tables = {f'{ns}:{path}' for ns, kind, path in parsed if kind == 'loot_table'}
    root = os.path.join(kubejs, 'data')
    bad, seen = [], collections.Counter()

    def need(ok, where, what):
        if not ok:
            bad.append(f'{where}: {what}')

    def item(ref, where):
        if isinstance(ref, str) and ref.startswith('#'):
            need(alternatives(ref, tags), where, f'empty or unknown item tag {ref}')
        elif isinstance(ref, str):
            need(ref in items, where, f'unknown item {ref}')
        elif isinstance(ref, list):
            for r in ref:
                item(r, where)
        elif isinstance(ref, dict):
            item(ref.get('id') or ref.get('item') or ('#' + ref['tag'] if 'tag' in ref else
                 ref.get('ingredient') or ref.get('items') or ref.get('children')), where)

    def loot(x, where):
        if isinstance(x, list):
            for v in x:
                loot(v, where)
        if not isinstance(x, dict):
            return
        kind = str(x.get('type', '')).split(':')[-1]
        if kind == 'item' and 'name' in x:
            item(x['name'], where)
        cond = str(x.get('condition', '')).split(':')[-1]
        if cond == 'block_state_property' or cond == 'location_check' and 'block' in x.get('predicate', {}):
            p = x['predicate']['block'] if cond == 'location_check' else x
            block, state = p.get('block') or p.get('blocks'), p.get('properties') or p.get('state') or {}
            need(block in blocks, where, f'unknown block {block}')
            if block in kinds:
                need(set(state) <= PROPS.get(kinds[block], set()), where, f'{block} has no state {sorted(state)}')
        if cond == 'match_tool':
            item(x['predicate'].get('items', []), where)
            need('enchantments' not in x['predicate'], where, 'pre-1.21 tool predicate')
        for v in x.values():
            loot(v, where)

    for dp, _, fs in os.walk(root):
        for f in fs:
            path = os.path.join(dp, f)
            rel = os.path.relpath(path, root).replace(os.sep, '/')
            ns, kind, rest = (rel.split('/', 2) + ['', ''])[:3]
            if f.endswith('.nbt') and kind == 'structure':
                seen['structures'] += 1
                for b in nbt.load(open(path, 'rb').read())[1]['blocks'][1][1]:
                    ref = b.get('nbt', (10, {}))[1].get('LootTable')
                    if ref:
                        seen['chests'] += 1
                        t_ns, _, t = ref[1].partition(':')
                        need(f'{t_ns}:{t}' in tables, rel, f'no loot table {ref[1]}')
                continue
            if not f.endswith('.json') or kind not in ('loot_table', 'recipe', 'tags'):
                continue
            with open(path, encoding='utf-8-sig') as h:
                try:
                    j = json.load(h)
                except ValueError as e:
                    bad.append(f'{rel}: {e}')
                    continue
            if measure.disabled(j, modids):
                seen['disabled by condition'] += 1
                continue
            if kind == 'loot_table':
                seen['loot tables'] += 1
                if rest.startswith('blocks/'):
                    need(f'{ns}:{rest[7:-5]}' in blocks, rel, 'table for an unknown block')
                loot(j, rel)
            elif kind == 'recipe':
                if str(j.get('type', '')).split(':')[-1] not in VANILLA_TYPES or j['type'].split(':')[0] not in ('minecraft', j['type']):
                    seen['recipes of a mod type, not checked'] += 1
                    continue
                seen['recipes'] += 1
                for k, v in j.get('key', {}).items():
                    item(v, rel)
                for k in ('ingredient', 'ingredients', 'template', 'base', 'addition', 'input', 'material', 'result'):
                    if k in j:
                        item(j[k], rel)
            elif rest.startswith('block/'):
                seen['block tags'] += 1
                for v in j.get('values', []):
                    v, required = (v['id'], v.get('required', True)) if isinstance(v, dict) else (v, True)
                    if required and not v.startswith('#c:') and not v.startswith('#minecraft:'):
                        need(v[1:] in block_tags if v.startswith('#') else v in blocks, rel, f'unknown block {v}')
    new = [line for line in bad if line.split(': ')[0] in changed]
    old = [line for line in bad if line not in new]
    print('checked', dict(seen), '| files changed since', since, len(changed))
    print('unresolved in untouched files:', len(old), dict(collections.Counter(line.split('/')[0] for line in old)))
    for line in new[:60]:
        print('   ', line)
    print('unresolved in changed files:', len(new))
    return 1 if new else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:5]))
