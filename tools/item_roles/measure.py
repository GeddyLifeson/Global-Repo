# measure.py: read the pack jars plus kubejs and list every item with how it is used.
# Strict orphan: no recipe, loot (beyond its own self-drop), trade, tag or server/startup script names it.
# python measure.py jarset.json <pack>/kubejs <audit_orphans.csv> out.json
import csv, io, json, os, re, sys, zipfile

ID = re.compile(r'^#?[a-z0-9_.-]+:[a-z0-9_./-]+$')
DATA = re.compile(r'^data/([^/]+)/([^/]+)/(.+)\.json$')
OUT_KEYS = re.compile(r'result|output|byproduct|secondary', re.I)
# data folders that place or describe things but do not use an item
PLACEMENT = {'advancement', 'advancements', 'worldgen', 'structure', 'structures', 'dimension', 'dimension_type',
             'damage_type', 'lang', 'font', 'particles', 'sounds'}
# listing every item in the age or price table is not a use
NOT_A_USE = ('tech_ages_data.js',)
# A jar can ship an item model for an id no class registers, so these were each checked in the classes.
UNREGISTERED = re.compile('|'.join((
    r'industrialforegoing:(\w+_black_hole_(unit|tank)|black_hole_controller|energy_field_addon|fortune_addon|leaf_shearing|'
    r'redstone_inverted|book_manual|artificial_dye)',
    r'(archers|paladins|rogues|wizards):spell_(book|scroll)/\w+',
    r'aquaculture:(quartz|glowstone|soul_sand|obsidian|double_obsidian|obsidian_note)_hook',
    r'extendedae:(emc_interface_upgrade|emc_io_bus_upgrade|ex_emc_(export|import)_bus_part|ex_emc_interface(_part)?)',
    r'wu:(ancient_leather_shield|ancient_stone_knive|atrils_(arid|frozen|slime)_rune)',
    r'kattersstructures:(the_beast_within|the_soul_siphon|the_staff_of_ages|weather_shaper)',
    r'apothic_enchanting:infused_endshelf', r'pointblank:railriser', r'mysticalagriculture:mystical_seeds',
    r'rftoolsutility:computer_module', r'structurize:blockbarreldeco_(onside|standing)')))
# the listed item is not the price of the result: a miner wears out over many rolls, an ore infusion costs essences
NOT_CONSUMED = ('occultism:miner', 'mysticalagriculture:ore_infusion')
REGISTRY_TAG = re.compile(r'(items?|blocks?)/')
# data that lists items (prices, masses, ranges, guide pages) without giving or taking them
NOT_A_USE_DATA = ('economy/prices', 'economy/derived_prices', 'economy/tech_ages', 'economy/gates', 'economy/drink_value',
                  'codex/', 'library/', 'progression/graph', 'vs_mass', 'earth_ranges', 'museumexhibits', 'patchouli_books',
                  'modonomicon', 'puffish_skills', '/realms')


def strings(x, out=False):
    """(string, is_output) for every id-shaped string in a recipe."""
    if isinstance(x, str):
        if ID.match(x):
            yield x, out
    elif isinstance(x, list):
        for v in x:
            yield from strings(v, out)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k in ('type', 'neoforge:conditions', 'conditions', 'category', 'group'):
                continue
            o = out or bool(OUT_KEYS.search(k))
            if k == 'tag' and isinstance(v, str):
                yield '#' + v.lstrip('#'), o
                continue
            if ID.match(k):
                yield k, o
            yield from strings(v, o)


def loot_names(x):
    if isinstance(x, dict):
        t = x.get('type', '')
        if isinstance(t, str) and isinstance(x.get('name'), str):
            if t.endswith(':item') or t == 'item':
                yield x['name']
            elif t.endswith(':tag') or t == 'tag':
                yield '#' + x['name']
        if x.get('function', '').endswith(('set_item', 'smelt_item')) and isinstance(x.get('item'), str):
            yield x['item']
        for v in x.values():
            yield from loot_names(v)
    elif isinstance(x, list):
        for v in x:
            yield from loot_names(v)


def zips(path):
    """A jar and every jar nested in it."""
    stack = [(os.path.basename(path), zipfile.ZipFile(path))]
    while stack:
        name, z = stack.pop()
        yield name, z
        for n in z.namelist():
            if n.startswith('META-INF/jarjar/') and n.endswith('.jar'):
                stack.append((n.rsplit('/', 1)[1], zipfile.ZipFile(io.BytesIO(z.read(n)))))


def merge_tag(files):
    """One item or block tag from every pack's copy, lowest first, as the game stacks them."""
    values, src = [], files[0][0]
    name = lambda v: v if isinstance(v, str) else v.get('id', '')
    for src, raw in files:
        j = json.loads(raw.decode('utf-8-sig'), strict=False)
        if j.get('replace'):
            values = []
        drop = {name(v) for v in j.get('remove', [])}
        values = [v for v in values + j.get('values', []) if name(v) not in drop]
    return src, {'values': values}


def load(jarset, kubejs):
    items, blocks, lang, modids, data = {}, set(), {}, {'minecraft', 'neoforge', 'c'}, {}
    tag_files = {}
    for key, path in jarset.items():
        for jar, z in zips(path):
            for n in z.namelist():
                if n.endswith('mods.toml') and n.startswith('META-INF/'):
                    t = z.read(n).decode('utf-8', 'replace')
                    for block in re.split(r'^\s*\[\[', t, flags=re.M):
                        if block.startswith('mods]]'):
                            m = re.search(r'^\s*modId\s*=\s*["\']([^"\']+)', block, re.M)
                            if m:
                                modids.add(m[1])
                elif n.startswith('assets/') and n.endswith('.json'):
                    p = n[:-5].split('/', 3)
                    if len(p) < 3:
                        continue
                    if p[2] == 'items' and len(p) == 4 and not UNREGISTERED.fullmatch(p[1] + ':' + p[3]):
                        items.setdefault(p[1] + ':' + p[3], key)
                    elif p[2] == 'blockstates' and len(p) == 4:
                        blocks.add(p[1] + ':' + p[3])
                    elif p[2] == 'lang' and len(p) == 4 and p[3] == 'en_us':
                        try:
                            d = json.loads(z.read(n).decode('utf-8-sig'), strict=False)
                        except ValueError:
                            continue
                        for k, v in d.items():
                            m = re.match(r'^(?:item|block)\.([a-z0-9_-]+)\.([a-z0-9_./-]+)$', k)
                            if m and isinstance(v, str):
                                lang.setdefault(m[1] + ':' + m[2], v)
                elif n.startswith('data/'):
                    m = DATA.match(n)
                    if m and m[2] == 'tags' and REGISTRY_TAG.match(m[3]):
                        tag_files.setdefault((m[1], m[2], m[3]), []).append((jar, z.read(n)))
                    elif m:
                        data.setdefault((m[1], m[2], m[3]), (jar, z.read(n)))
    shadowed = {}
    root = os.path.join(kubejs, 'data')
    for dp, _, fs in os.walk(root):
        for f in fs:
            rel = 'data/' + os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')
            m = DATA.match(rel)
            # a tag that only says which tool mines a block is not a use, and would hide the mods' own tag here
            if m and not (m[2] == 'tags' and re.match(r'block/(mineable/|needs_)', m[3])):
                k = (m[1], m[2], m[3])
                if m[2] == 'tags' and REGISTRY_TAG.match(m[3]):
                    tag_files.setdefault(k, []).append(('kubejs/' + rel, open(os.path.join(dp, f), 'rb').read()))
                    continue
                if k in data and m[2] == 'recipe':
                    shadowed[k] = data[k]
                data[k] = ('kubejs/' + rel, open(os.path.join(dp, f), 'rb').read())
    parsed = {}
    for k, (src, raw) in data.items():
        try:
            parsed[k] = (src, json.loads(raw.decode('utf-8-sig'), strict=False))
        except ValueError:
            pass
    for k, files in tag_files.items():
        try:
            parsed[k] = merge_tag(files)
        except ValueError as e:
            sys.exit(f'bad tag {k}: {e}')
    for k, (src, raw) in shadowed.items():
        try:
            parsed[(k[0], 'shadowed_recipe', k[2])] = (src, json.loads(raw.decode('utf-8-sig'), strict=False))
        except ValueError:
            pass
    return items, blocks, lang, modids, parsed


def disabled(j, modids):
    """True when a top-level condition names a mod the pack does not have, or is always false."""
    for c in (j.get('neoforge:conditions') or []) if isinstance(j, dict) else []:
        t = c.get('type', '')
        if t.endswith('mod_loaded') and c.get('modid') not in modids:
            return True
        if t.endswith(':false'):
            return True
    return False


def analyse(items, parsed, modids, scripts):
    use = {i: {} for i in items}   # id -> {kind: first evidence}
    tags = {}
    for (ns, kind, path), (src, j) in parsed.items():
        if kind == 'tags' and path.split('/')[0] in ('item', 'items', 'block', 'blocks') and isinstance(j, dict):
            reg, name = path.split('/', 1)
            vals = [v if isinstance(v, str) else v.get('id', '') for v in j.get('values', [])]
            # a tag that only says which tool mines a block is not a use
            if reg.startswith('block') and re.match(r'mineable/|needs_', name):
                continue
            tags.setdefault(('item' if reg.startswith('item') else 'block', ns + ':' + name), []).extend(vals)

    def members(tag, seen):
        for v in tags.get(('item', tag), []):
            if v.startswith('#'):
                if v[1:] not in seen:
                    seen.add(v[1:])
                    yield from members(v[1:], seen)
            else:
                yield v

    def hit(ref, kind, ev):
        for i in (members(ref[1:], set()) if ref.startswith('#') else (ref,)):
            if i in use:
                use[i].setdefault(kind, ev)

    for (reg, tag), vals in tags.items():
        for v in vals:
            if v in use:
                use[v].setdefault('tag' if reg == 'item' else 'block_tag', f'#{tag}')
    for (ns, kind, path), (src, j) in parsed.items():
        ev = f'{src}:data/{ns}/{kind}/{path}.json' if not src.startswith('kubejs/') else src
        if kind == 'tags':
            continue
        if kind == 'shadowed_recipe' or (kind == 'recipe' and disabled(j, modids)):
            # a recipe that exists but never loads: by a pack override, or by a missing add-on mod
            over = parsed.get((ns, 'recipe', path), ('',))[0]
            if kind == 'recipe' and over.startswith('kubejs/'):
                continue
            why = over if kind == 'shadowed_recipe' else ev
            if kind == 'recipe' or (over.startswith('kubejs/') and disabled(parsed[(ns, 'recipe', path)][1], modids)):
                for s, out in strings(j):
                    if out:
                        hit(s, 'removed_by_pack' if kind == 'shadowed_recipe' else 'addon_only', why)
            continue
        if disabled(j, modids):
            continue
        if kind in ('recipe', 'recipes'):
            for s, out in strings(j):
                hit(s, 'made' if out else 'ingredient', ev)
        elif kind in ('loot_table', 'loot_tables'):
            own = ns + ':' + path[7:] if path.startswith('blocks/') else None
            for s in loot_names(j):
                if s != own:
                    hit(s, 'loot', ev)
        elif kind == 'loot_modifiers' or path.startswith('loot_modifiers'):
            for s, _ in strings(j):
                hit(s, 'loot', ev)
        elif kind in ('villager_trade', 'trade_set') or f'{kind}/{path}'.startswith(('economy/vendors', 'economy/goods')):
            for s, _ in strings(j):
                hit(s, 'trade', ev)
        # our own biome modifiers name placed features, which share their ids with the ore blocks
        elif (kind not in PLACEMENT and not any(x in f'{kind}/{path}' for x in NOT_A_USE_DATA)
              and not (src.startswith('kubejs/') and path.startswith('biome_modifier/'))):
            for s, _ in strings(j):
                if s in use:
                    use[s].setdefault('other_data', ev)
    for name, text in scripts:
        for m in set(re.findall(r'[a-z0-9_.-]+:[a-z0-9_./-]+', text)):
            if m in use:
                use[m].setdefault('script', name)
    return use


def scripts_of(kubejs):
    for d in ('server_scripts', 'startup_scripts'):
        for dp, _, fs in os.walk(os.path.join(kubejs, d)):
            for f in fs:
                if f.endswith('.js') and f not in NOT_A_USE:
                    p = os.path.join(dp, f)
                    yield os.path.relpath(p, kubejs).replace(os.sep, '/'), open(p, encoding='utf-8', errors='replace').read()


STRICT_EXCLUDES = ('made', 'ingredient', 'loot', 'trade', 'tag', 'block_tag', 'script')


def measure(jarset, kubejs):
    items, blocks, lang, modids, parsed = load(jarset, kubejs)
    use = analyse(items, parsed, modids, list(scripts_of(kubejs)))
    return items, blocks, lang, modids, parsed, use


if __name__ == '__main__':
    jarset, kubejs, audit, out = sys.argv[1:5]
    items, blocks, lang, modids, parsed, use = measure(json.load(open(jarset))['jars'], kubejs)
    have = {i.split(':')[0] for i in items}
    # mods whose jar is not on this machine keep the audit's verdict
    unread = [r['id'] for r in csv.DictReader(open(audit)) if r['id'].split(':')[0] not in have]
    strict = sorted(i for i in items if not any(k in use[i] for k in STRICT_EXCLUDES))
    json.dump({'items': items, 'blocks': sorted(blocks), 'lang': lang, 'modids': sorted(modids), 'use': use,
               'strict': strict, 'unread': sorted(unread)}, open(out, 'w'))
    print('items', len(items), 'no recipe/loot/trade', sum(1 for i in items if not set(use[i]) & {'made', 'ingredient', 'loot', 'trade'}),
          'strict', len(strict), 'audit ids in unread jars', len(unread))
    loose = [i for i in items if not set(use[i]) & {'made', 'ingredient', 'loot', 'trade', 'tag', 'script'}]
    print('strict if block tags do not count', len(loose))
    old = {r['id'] for r in csv.DictReader(open(audit))}
    print('audit orphans still strict', len(old & set(loose)), 'audit orphans now covered', len(old & set(items) - set(loose)),
          'audit ids absent from jars', len(old - set(items)), 'new strict', len(set(loose) - old))
    print('boss strict', sum(1 for i in loose if i.startswith('diaithirbosses:')))
