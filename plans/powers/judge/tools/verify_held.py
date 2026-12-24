#!/usr/bin/env python3
"""Offline proof for the held-shard source fixes: every url changed against BASE passes pages.match, and prints the per-shard table.
  verify_held.py [BASE=origin/main] [--table OUT.md]     exit 1 on any failure"""
import collections, csv, glob, gzip, json, os, re, subprocess, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pages
J = os.path.join(HERE, '..')
a = sys.argv[1:]
table = a.pop(a.index('--table') + 1) if '--table' in a else None
a = [x for x in a if x != '--table']
base = a[0] if a else 'origin/main'
git = lambda *c: subprocess.run(['git', '-C', J, *c], capture_output=True, encoding='utf-8', check=True).stdout
lines = lambda s: [json.loads(l) for l in s.split('\n') if l.strip()]
def read(p): return open(p, encoding='utf-8').read()

shards = sorted(map(int, json.load(open(f'{J}/api/v2/rejected.json'))))
changed, fail = {}, []
for n in shards:
    R = lines(read(f'{J}/batches/shard_{n}.jsonl'))
    new = lines(read(f'{J}/batches/shard_{n}.src.jsonl'))
    old = lines(git('show', f'{base}:./batches/shard_{n}.src.jsonl'))
    if [x['id'] for x in new] != [x['id'] for x in old] or len(new) != len(R): fail.append(f'shard {n}: row ids or order changed')
    for i, (r, o, s) in enumerate(zip(R, old, new)):
        if o != s: changed[n, i] = (r, o, s)

urls = {s['url'] for _, _, s in changed.values() if s['url']}
texts = collections.defaultdict(set)  # every cached variant of each new url must pass, whichever one pages.text() picks up
for f in sorted(glob.glob(f'{J}/cache/*.pages.json.gz')):
    d = json.load(gzip.open(f, 'rt', encoding='utf-8'))
    for u in urls & d.keys(): texts[u].add(d[u])
passed = 0
for (n, i), (r, o, s) in changed.items():
    if not s['url']: continue
    T = texts.get(s['url'])
    if T and all(pages.match(r['text'], t) for t in T) and urllib.parse.unquote(s['url']).endswith('/wiki/' + s['title'].replace(' ', '_')): passed += 1
    else: fail.append(f'shard {n} row {i}: {s["url"]} ' + ('has no cached text' if not T else 'fails pages.match or title/url differ'))

def held_before(n):
    """Rows blocking the shard at BASE: blank url, or a url whose cached text fails the lead match."""
    R = lines(read(f'{J}/batches/shard_{n}.jsonl')); old = lines(git('show', f'{base}:./batches/shard_{n}.src.jsonl'))
    f = f'{J}/cache/shard_{n}.pages.json.gz'
    P = json.load(gzip.open(f, 'rt', encoding='utf-8')) if os.path.exists(f) else {}
    return len(R), {i for i, (r, s) in enumerate(zip(R, old)) if not s['url'] or not (P.get(s['url']) and pages.match(r['text'], P[s['url']]) or re.match(r'\s*\{\{', r['text']))}

why = collections.defaultdict(collections.Counter); reason_total = collections.Counter()
for x in csv.DictReader(open(f'{J}/UNRESOLVED_held_2026-12-24.tsv', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE):
    k = re.sub(r' \(closest:.*|: .*| and only \d+% .*', '', x['reason']); why[int(x['shard'])][k] += 1; reason_total[k] += 1
rows, T = [], collections.Counter()
full, under_cap = [], []
for n in shards:
    size, H = held_before(n)
    res = sum(1 for i in H if (n, i) in changed and changed[n, i][2]['url'])
    left = len(H) - res
    if sum(why[n].values()) != left: fail.append(f'shard {n}: {left} unresolved rows but {sum(why[n].values())} listed in the tsv')
    T['held'] += len(H); T['resolved'] += res; T['unresolved'] += left
    if not left: full.append(n)
    elif left <= max(1, size // 50): under_cap.append(n)
    rows.append(f'| {n} | {len(H)} | {res} | {left} | ' + '; '.join(f'{c} {k}' for k, c in why[n].most_common()) + ' |')
stray = git('diff', '--name-only', base, '--', 'out').split()
if stray: fail.append(f'out/ files changed: {stray[:5]}')
if table:
    open(table, 'w', encoding='utf-8', newline='\n').write('\n'.join(['| shard | held rows | resolved | unresolved | why unresolved |', '|---|---|---|---|---|', *rows,
        f'| **total ({len(shards)})** | **{T["held"]}** | **{T["resolved"]}** | **{T["unresolved"]}** | |']) + '\n')
print(f'shards {len(shards)}: held rows {T["held"]}, resolved {T["resolved"]}, unresolved {T["unresolved"]}')
print(f'changed src rows {len(changed)}: {passed} new urls pass pages.match on every cached text, {sum(not s["url"] for _, _, s in changed.values())} blanked')
for k, c in reason_total.most_common(): print(f'  unresolved: {c} {k}')
print(f'all rows resolved ({len(full)}): {" ".join(map(str, full))}')
print(f'not all resolved but within the 2% cap ({len(under_cap)}): {" ".join(map(str, under_cap))}')
print(f'still over the cap ({len(shards) - len(full) - len(under_cap)}): {" ".join(str(n) for n in shards if n not in full and n not in under_cap)}')
for f in fail[:40]: print('FAIL', f)
print('FAIL' if fail else 'PASS', len(fail), 'problems')
sys.exit(1 if fail else 0)
