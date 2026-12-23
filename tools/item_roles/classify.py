# classify.py: split the strict orphans into "explained" (with the proof) and "needs a role".
import json, re
import javarefs
from measure import zips

TECH = re.compile(r'debug|creative_|_creative|preview|(^|_)icon($|_)|dummy|advancement|(^|_)marker|^jei_|(^|_)test(_|$)')
WALL = re.compile(r'_(wall_sign|wall_hanging_sign|wall_fan|wall_torch|wall_banner|plant)$')
PLACED = re.compile(r'spawner|portal|dungeon_core|barrier|teleporter|structure_|boss_room|fog_wall|temporary|_seal(_|$)|'
                    r'dungeon_controller|_placer$|missing_content|jigsaw|inaccessible|invisible_')
ADDON = {'addon_only': 'only recipe needs an add-on mod the pack does not have', 'removed_by_pack': 'recipe switched off by a pack override'}


class Jars:
    """Lazy per-jar lookups: files, class string constants."""
    def __init__(self, jarset):
        self.paths, self._z, self._strs = jarset, {}, {}

    def zips(self, key):
        if key not in self._z:
            self._z[key] = list(zips(self.paths[key]))
        return self._z[key]

    def read(self, key, name):
        for _, z in self.zips(key):
            try:
                return z.read(name)
            except KeyError:
                pass
        return None

    def strings(self, key):
        if key not in self._strs:
            s = set()
            for _, z in self.zips(key):
                for n in z.namelist():
                    if n.endswith('.class'):
                        try:
                            s.update(javarefs.parse(z.read(n))[1])
                        except (ValueError, KeyError, IndexError, TypeError):
                            pass
            self._strs[key] = s
        return self._strs[key]


def fluid_ids(parsed):
    fluids = set()
    for (ns, kind, path), (src, j) in parsed.items():
        if kind in ('recipe', 'recipes'):
            t = json.dumps(j)
            fluids.update(re.findall(r'"(?:fluid|id|FluidName)"\s*:\s*"([a-z0-9_.-]+:[a-z0-9_./-]+)"', t))
            fluids.update('#' + f for f in re.findall(r'"(?:tag|fluid_tag|fluid)"\s*:\s*"#?(c:[a-z0-9_./-]+)"', t))
    return fluids


def classify(m, java, jarset, parsed, keep_open):
    """{id: (class, proof)} for explained ids; ids not in the result need a role."""
    jars, out, fluids = Jars(jarset), {}, fluid_ids(parsed)
    for i in m['strict']:
        if i in keep_open:
            continue
        ns, p = i.split(':', 1)
        u, name, key = m['use'][i], m['lang'].get(i), m['items'][i]
        model = jars.read(key, f'assets/{ns}/items/{p}.json') or b''
        base = WALL.sub('', p)
        if i in java:
            out[i] = ('java', java[i])
        elif 'other_data' in u:
            out[i] = ('data', u['other_data'])
        elif 'addon_only' in u or 'removed_by_pack' in u:
            k = 'removed_by_pack' if 'removed_by_pack' in u else 'addon_only'
            out[i] = (k, f'{ADDON[k]}: {u[k]}')
        elif re.search(r'spawn_?egg|^spawn_', p) or (name and 'spawn egg' in name.lower()):
            out[i] = ('creative', 'spawn egg: creative and command item')
        elif TECH.search(p):
            out[i] = ('technical', 'debug, creative or display-only id')
        elif name is None and p not in jars.strings(key) and i not in jars.strings(key):
            out[i] = ('variant', 'item model only: no English name and not a registry string in any class of its jar')
        elif name is None and b'minecraft:item/barrier' in model:
            out[i] = ('unported', 'registered stub: no English name and drawn as the barrier item')
        elif WALL.search(p) and (f'{ns}:{base}' in m['items'] or ('_wall_' in p and f'{ns}:{p.replace("_wall_", "_")}' in m['items'])):
            out[i] = ('block_state', 'placed form of another item of the same name, not held in survival')
        elif p.endswith('_bucket') or p.startswith(('bucket_', 'bottle_')):
            stem = re.sub(r'_bucket$|^bucket_|^bottle_', '', p)
            hit = [f for f in (f'{ns}:{stem}', f'{ns}:{stem}_still', f'{ns}:still_{stem}', f'{ns}:source_{stem}', f'{ns}:{stem}_fluid',
                               f'#c:{stem}', f'#c:{stem.replace("molten_", "")}') if f in fluids]
            lang_raw = jars.read(key, f'assets/{ns}/lang/en_us.json') or b''
            if hit:
                out[i] = ('filled', f'filled in game: fluid {hit[0]} is used by pack recipes')
            elif f'"entity.{ns}.{stem}"'.encode() in lang_raw:
                out[i] = ('filled', f'caught in the field: entity {ns}:{stem}')
        elif PLACED.search(p):
            loot = jars.read(key, f'data/{ns}/loot_table/blocks/{p}.json')
            if loot is None or b'"name"' not in loot:
                out[i] = ('worldgen', 'placed by the mod and drops nothing: no block loot entry')
    return out
