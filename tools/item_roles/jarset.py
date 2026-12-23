# jarset.py: write the jar list the other scripts read, from jars already on this machine (downloads nothing).
# python jarset.py <pack dir> <vanilla client jar> out.json <folder with jars>...
# Folders are searched in order; a pw.toml whose exact file is absent takes the newest-named jar of the same mod.
import glob, json, os, re, sys, tomllib

pack, vanilla, out, *folders = sys.argv[1:]
have = {}
for folder in [os.path.join(pack, 'mods'), *folders]:
    for path in glob.glob(os.path.join(folder, '*.jar')):
        have.setdefault(os.path.basename(path), path.replace('\\', '/'))
# the index names committed jars even where a sparse checkout left them out
with open(os.path.join(pack, 'index.toml'), 'rb') as h:
    wanted = [os.path.basename(f['file']) for f in tomllib.load(h)['files'] if re.fullmatch(r'mods/[^/]+\.jar', f['file'])]
for meta in glob.glob(os.path.join(pack, 'mods', '*.pw.toml')):
    with open(meta, 'rb') as h:
        wanted.append(tomllib.load(h)['filename'])
stem = lambda n: re.split(r'[-_ ][0-9]', n, maxsplit=1)[0].lower()
jars, other = {'vanilla': vanilla}, {}
for name in wanted:
    near = sorted(n for n in have if stem(n) == stem(name))
    pick = name if name in have else (near[-1] if near else None)
    if pick:
        jars[name] = have[pick]
    if pick != name:
        other[name] = pick
with open(out, 'w', encoding='utf-8') as h:
    json.dump({'jars': jars, 'substitutes': other}, h, indent=1)
print('jars', len(jars), '| stand-in versions', sum(v is not None for v in other.values()),
      '| missing', sorted(k for k, v in other.items() if v is None))
