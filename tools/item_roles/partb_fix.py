# Puts the blocks that partb_scan.py found untagged into a mineable tag, so the right tool gets a drop from them.
# python partb_fix.py jarset.json <pack>/kubejs partb.json
import fnmatch, json, os, re, sys, zipfile
import blockprops, measure, partb_scan

# read by the scan as needing a tool, but not so: the mark came from a book, scene or advancement class that
# names the block, or the block is a technical one. Stellaris and the last three are on claude/mod-data-restore.
NOT_SO = ('create:*', 'titanium:*', 'occultism:*', 'stellaris:*', 'diaithirforcefield:*', 'diaithirstoragenet:*',
          'diaithirupgrades:*', 'energizedpower:*cable', 'energizedpower:powered_lamp', 'ecologics:azalea_flower',
          'ecologics:*sapling', 'ecologics:coconut_seedling', 'twilightforest:rope', 'eternal_starlight:flowglaze',
          'chisel:*torch_*')
NAMED = {'dimdoors:driftwood_wood': 'axe', 'betternether:agave': 'hoe'}
# these jars build every block of their table.json on the properties of stone
TABLE_MODS = ('diaithirbuildcraft2', 'diaithircreatureutils', 'diaithircropgenes', 'diaithirfarmkitchen')


def tool_for(path):
    """The tool a player would try first, from the name, for a block that was given stone's properties."""
    if re.search(r'stone|brick|ore(_|$)|iron|gold|copper|metal|steel|glass|lamp|obsidian|andesite|granite|diorite|'
                 r'deepslate|prismarine|quartz|terracotta|concrete', path):
        return 'pickaxe'
    if re.search(r'oak|spruce|birch|jungle|acacia|mangrove|cherry|bamboo|crimson|warped|plank|log|wood', path):
        return 'axe'
    if re.search(r'dirt|sand|gravel|clay|snow|mud(_|$)|soul', path):
        return 'shovel'
    return 'pickaxe'


def manifests(jarset, vanilla):
    """{block: tool} for the blocks registered from a list inside the jar."""
    out = {}
    for name, path in jarset.items():
        for _, z in measure.zips(path) if name.startswith('diaithir') else ():
            names = set(z.namelist())
            for mod in TABLE_MODS:
                if f'data/{mod}/table.json' in names:
                    for b in json.loads(z.read(f'data/{mod}/table.json')):
                        if b['kind'] != 'item':
                            out[f'{mod}:{b["id"]}'] = tool_for(b['id'])
                    if mod == 'diaithirfarmkitchen':
                        out[f'{mod}:reaper'] = 'pickaxe'
            if 'data/diaithir_planets/planet_flora.json' in names:
                for b in json.loads(z.read('data/diaithir_planets/planet_flora.json')):
                    if b['kind'] == 'ore':
                        out['diaithir_planets:' + b['id']] = 'pickaxe'
            if 'data/theaurorian/aurorian.json' in names:
                blocks = {b['id']: b for b in json.loads(z.read('data/theaurorian/aurorian.json'))['blocks']}
                for i, b in blocks.items():
                    seen = [b]
                    while seen[-1]['copy'].startswith('theaurorian:'):
                        seen.append(blocks[seen[-1]['copy'].split(':')[1]])
                    source = seen[-1]['copy'].split(':')[1].upper()
                    # an unbreakable block, or a copy of one, has no drop to lose
                    if 'tool' in vanilla.get(source, ()) and not any(s.get('unbreakable') for s in seen):
                        out['theaurorian:' + i] = 'pickaxe'
    return out


def main():
    jarset = json.load(open(sys.argv[1]))['jars']
    data = os.path.join(sys.argv[2], 'data', 'minecraft', 'tags', 'block', 'mineable')
    found = {i: NAMED.get(i, 'pickaxe') for r in json.load(open(sys.argv[3])).values() for i in r['need_tool_untagged']
             if not any(fnmatch.fnmatch(i, p) for p in NOT_SO)}
    found.update(manifests(jarset, blockprops.vanilla_blocks(jarset['vanilla'])))
    counts = {}
    for tool in partb_scan.TOOLS:
        mine = sorted(i for i, t in found.items() if t == tool)
        if not mine:
            continue
        path = os.path.join(data, tool + '.json')
        tag = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {'replace': False, 'values': []}
        have = {v if isinstance(v, str) else v['id'] for v in tag['values']}
        # not required: a name that turns out to be unregistered must not take the whole tag down with it
        tag['values'] += [{'id': i, 'required': False} for i in mine if i not in have]
        with open(path, 'w', encoding='utf-8', newline='\n') as h:
            values = ',\n'.join('    ' + json.dumps(v) for v in tag['values'])
            h.write('{\n  "replace": %s,\n  "values": [\n%s\n  ]\n}\n' % (json.dumps(tag['replace']), values))
        counts[tool] = len(mine)
    per = {}
    for i in found:
        per[i.split(':')[0]] = per.get(i.split(':')[0], 0) + 1
    print('tagged by tool', counts)
    print('tagged by namespace', dict(sorted(per.items())))


if __name__ == '__main__':
    assert tool_for('oak_planks_cube') == 'axe' and tool_for('sandstone_slab') == 'pickaxe'
    assert tool_for('end_stone_bricks') == 'pickaxe' and tool_for('dirt_cube') == 'shovel'
    main()
