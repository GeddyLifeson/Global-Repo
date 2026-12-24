# index_add.py: list the files gen.py and noloot.py wrote, and Aerial Hell's hand-written data, in the packwiz index.
# Every other entry is kept.
# The pack's tools/integrity/refresh_index.py drops files that are not on disk, so it cannot run on a sparse checkout.
# python index_add.py <pack dir>
import hashlib, os, re, sys

pack = sys.argv[1]
# every file under these is on disk, so their entries are rebuilt from the folder
PREFIX = ('kubejs/data/diaithir_roles/', 'kubejs/data/aerialhell/', 'kubejs/data/minecraft/tags/block/')
TABLES = ['kubejs/data/%s/loot_table/entities/%s.json' % t for t in
          [('aerialhell', b) for b in ('chained_god', 'lilith', 'lunatic_priest', 'mud_cycle_mage')]
          + [('stellaris', b) for b in ('heart_of_luna', 'star_crawler_boss')]]
data = os.path.join(pack, 'kubejs', 'data')
PREFIX += tuple(f'kubejs/data/{ns}/loot_table/blocks/' for ns in os.listdir(data)
                if ns != 'aerialhell' and os.path.isdir(os.path.join(data, ns, 'loot_table', 'blocks')))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

with open(os.path.join(pack, 'index.toml'), encoding='utf-8', newline='') as h:
    head, *blocks = h.read().split('[[files]]\n')
key = lambda b: re.search(r'^file = "(.*)"$', b, re.M)[1]
entries = {key(b): b.rstrip('\n') + '\n' for b in blocks if not key(b).startswith(PREFIX)}
made = [os.path.relpath(os.path.join(dp, f), pack).replace('\\', '/') for root in PREFIX
        for dp, _, fs in os.walk(os.path.join(pack, root)) for f in fs]
for rel in made + TABLES:
    entries[rel] = f'file = "{rel}"\nhash = "{sha(os.path.join(pack, rel))}"\n'
with open(os.path.join(pack, 'index.toml'), 'w', encoding='utf-8', newline='\n') as h:
    h.write(head + '\n'.join('[[files]]\n' + entries[k] for k in sorted(entries)))

toml = os.path.join(pack, 'pack.toml')
text = open(toml, encoding='utf-8').read()
text = re.sub(r'(file = "index\.toml"\nhash-format = "sha256"\nhash = ")[0-9a-f]+', r'\g<1>' + sha(os.path.join(pack, 'index.toml')), text)
with open(toml, 'w', encoding='utf-8', newline='\n') as h:
    h.write(text)
print('indexed', len(set(made + TABLES)), 'files; index entries', len(entries))
