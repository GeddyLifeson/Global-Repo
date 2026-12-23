# common.py: Ages, crafting-grid clashes and world mentions, shared by gen.py and validate.py.
import collections, csv, json, os, re, zlib
from measure import zips, disabled

ORDER = ['TELLING', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'RODOS']
# one cheap item per Age, used to hold a recipe back to the Age of what it makes
ANCHOR = {1: 'minecraft:flint', 2: 'minecraft:brick', 3: 'minecraft:iron_ingot', 4: 'minecraft:ender_pearl',
          5: 'minecraft:comparator', 6: 'energizedpower:basic_circuit', 7: 'ae2:logic_processor'}


class Ages:
    """Age index of an item: the pack's table, then the F11 rows, then namespace defaults, else Age I."""
    def __init__(self, repo, kubejs):
        s = open(os.path.join(kubejs, 'server_scripts/diaithir/tech_ages_data.js'), encoding='utf-8').read()
        self.t = json.loads(re.search(r'const TECH_AGES = (\{.*?\});?\s*\n', s, re.S)[1])
        self.rows = {}
        for f in ('FOLDED_ASSIGNED', 'NOAGE_ASSIGNED'):
            with open(os.path.join(repo, 'data/ages', f + '.csv'), encoding='utf-8') as h:
                self.rows.update({r['item']: r['age'] for r in csv.DictReader(h)})
        self.defaults = json.load(open(os.path.join(repo, 'data/ages/NAMESPACE_DEFAULTS.json'), encoding='utf-8'))['namespaces']

    def name(self, i):
        ns = i.split(':')[0]
        return (self.t['items'].get(i) or self.rows.get(i) or self.t['namespaces'].get(ns) or self.defaults.get(ns) or 'I')

    def of(self, i):
        return max(1, ORDER.index(self.name(i).upper().replace('FUTURE', 'VIII')))


def tag_table(parsed):
    tags = collections.defaultdict(set)
    for (ns, kind, path), (_, j) in parsed.items():
        if kind == 'tags' and path.split('/')[0] in ('item', 'items'):
            tags[ns + ':' + path.split('/', 1)[1]].update(v if isinstance(v, str) else v.get('id', '') for v in j.get('values', []))
    # NeoForge adds these common tags to vanilla recipes; its jar is not read here
    for tag, vals in {'c:rods/wooden': ['minecraft:stick'], 'c:ingots/iron': ['minecraft:iron_ingot'],
                      'c:ingots/gold': ['minecraft:gold_ingot'], 'c:nuggets/iron': ['minecraft:iron_nugget'],
                      'c:strings': ['minecraft:string'], 'c:leathers': ['minecraft:leather'], 'c:cobblestones': ['minecraft:cobblestone'],
                      'c:stones': ['minecraft:stone'], 'c:chests/wooden': ['minecraft:chest'], 'c:gems/diamond': ['minecraft:diamond'],
                      'c:dusts/redstone': ['minecraft:redstone'], 'c:dusts/glowstone': ['minecraft:glowstone_dust']}.items():
        tags[tag].update(vals)
    return tags


def alternatives(x, tags, seen=()):
    """The set of item ids one recipe ingredient accepts."""
    if isinstance(x, str):
        if x.startswith('#'):
            if x in seen:
                return set()
            return set().union(*[alternatives(v, tags, seen + (x,)) for v in tags.get(x[1:], ())] or [set()])
        return {x}
    if isinstance(x, list):
        return set().union(*[alternatives(v, tags, seen) for v in x] or [set()])
    if isinstance(x, dict):
        if 'item' in x or 'id' in x:
            return {x.get('item') or x.get('id')}
        if 'tag' in x:
            return alternatives('#' + x['tag'], tags, seen)
        return alternatives(x.get('ingredient') or x.get('items') or x.get('children') or [], tags, seen)
    return set()


def trim(cells):
    rows = [r for r in range(len(cells)) if any(cells[r])]
    cols = [c for c in range(len(cells[0])) if any(r[c] for r in cells)] if cells else []
    return tuple(tuple(cells[r][c] for c in cols) for r in rows)


class Grid:
    """What the crafting grid and the furnace already answer to."""
    def __init__(self, parsed):
        self.tags = tag_table(parsed)
        self.less = collections.defaultdict(list)    # slot count -> [alternative sets]
        self.shape = collections.defaultdict(list)   # (h, w) -> [grid of sets]
        self.smelted = set()
        for (ns, kind, path), (_, j) in parsed.items():
            if kind != 'recipe' or not isinstance(j, dict) or disabled(j, {'minecraft', 'neoforge', 'c', ns}):
                continue
            t = str(j.get('type', '')).replace('minecraft:', '')
            if t == 'crafting_shapeless':
                slots = [alternatives(x, self.tags) for x in j.get('ingredients', [])]
                self.less[len(slots)].append(slots)
            elif t == 'crafting_shaped' and j.get('pattern'):
                key = {k: alternatives(v, self.tags) for k, v in j.get('key', {}).items()}
                w = max(map(len, j['pattern']))
                g = trim([[key.get(c) for c in row.ljust(w)] for row in j['pattern']])
                if g:
                    self.shape[(len(g), len(g[0]))].append(g)
                    slots = [c for row in g for c in row if c]
                    self.less[len(slots)].append(slots)
            elif t == 'smelting':
                self.smelted.update(alternatives(j.get('ingredient'), self.tags))

    @staticmethod
    def _matches(ins, slots):
        """Can every given item take its own slot?"""
        owner = {}

        def place(k, seen):
            for s, alt in enumerate(slots):
                if ins[k] in alt and s not in seen:
                    seen.add(s)
                    if s not in owner or place(owner[s], seen):
                        owner[s] = k
                        return True
            return False

        return all(place(k, set()) for k in range(len(ins)))

    def clash_shapeless(self, ins):
        return any(self._matches(ins, slots) for slots in self.less[len(ins)])

    def add_shapeless(self, ins):
        self.less[len(ins)].append([{x} for x in ins])

    def _cells(self, pattern, key):
        w = max(map(len, pattern))
        return trim([[key.get(c) for c in row.ljust(w)] for row in pattern])

    def clash_shaped(self, pattern, key):
        g = self._cells(pattern, key)
        for other in self.shape[(len(g), len(g[0]))]:
            for o in (other, tuple(r[::-1] for r in other)):
                if all((a is None) == (b is None) and (a is None or a in b) for r, s in zip(g, o) for a, b in zip(r, s)):
                    return True
        return False

    def add_shaped(self, pattern, key):
        g = self._cells(pattern, key)
        g = tuple(tuple({c} if c else None for c in r) for r in g)
        self.shape[(len(g), len(g[0]))].append(g)
        slots = [c for r in g for c in r if c]
        self.less[len(slots)].append(slots)


def mentioned_in_world(jarset, kubejs, wanted):
    """Ids named by any worldgen, structure or dimension file: the world itself puts them down."""
    found, rx = set(), re.compile(rb'[a-z0-9_.-]+:[a-z0-9_./-]+')
    where = re.compile(r'^data/[^/]+/(worldgen|structure|structures|dimension)/')

    def take(raw):
        if raw[:2] == b'\x1f\x8b':
            raw = zlib.decompressobj(31).decompress(raw)  # ignores bytes after the first gzip member
        found.update(m.decode() for m in rx.findall(raw))

    for path in jarset.values():
        for _, z in zips(path):
            for n in z.namelist():
                if where.match(n) and n.endswith(('.json', '.nbt')):
                    take(z.read(n))
    for dp, _, fs in os.walk(os.path.join(kubejs, 'data')):
        if re.search(r'[\\/](worldgen|structure|dimension)([\\/]|$)', dp):
            for f in fs:
                with open(os.path.join(dp, f), 'rb') as h:
                    take(h.read())
    return found & wanted


def loot_names_of(parsed, i):
    from measure import loot_names
    ns, p = i.split(':', 1)
    j = parsed.get((ns, 'loot_table', 'blocks/' + p))
    return set(loot_names(j[1])) if j else set()
