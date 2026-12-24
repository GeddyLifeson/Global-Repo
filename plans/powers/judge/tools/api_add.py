#!/usr/bin/env python3
"""Add powers that a second look found, and validate every changed shard against the cached pages.

  api_add.py ADD.jsonl    lines {"shard": n, "row": i, "id": power, "m": 1-10, "q": quote, "c": h|m}
A power the row has already is skipped. A shard that fails validation keeps its old data. Every change goes to corrections.jsonl.
"""
import collections, json, os, sys
import flag_risk as F, pages, validate
A = collections.defaultdict(list)
for l in open(sys.argv[1], encoding='utf-8'):
    d = json.loads(l); A[d['shard']].append(d)
log, bad, dup = [], [], 0
for n, f, rows, P in F.shards():
    if n not in A: continue
    ch = []
    for a in A.pop(n):
        d = rows[a['row']]
        if d['b'] != 1 or any(p['id'] == a['id'] for p in d['p']): dup += 1; continue
        p = {k: a[k] for k in ('id', 'm', 'q', 'c')}
        d['p'].append(p); d.pop('z', None); ch.append(dict(shard=n, row=a['row'], id=d['id'], what='power_added', old=None, new=p))
    if not ch: continue
    mp = f.replace('.out.jsonl', '.meta.json'); meta = json.load(open(mp)); meta['powers'] = sum(len(r.get('p', [])) for r in rows)
    json.dump(meta, open(mp + '.new', 'w'))
    with open(f + '.new', 'w', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    pages.text = lambda u, P=P: P.get(u, '')
    err = validate.check(n, f + '.new', mp + '.new')
    if err: bad.append((n, err[:2])); os.remove(f + '.new'); os.remove(mp + '.new'); continue
    os.replace(f + '.new', f); os.replace(mp + '.new', mp); log += ch
with open(f'{F.J}/corrections.jsonl', 'a', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(c, ensure_ascii=False) + '\n' for c in log)
print('added', len(log), 'skipped', dup, 'shards not found', sorted(A), 'shards that failed and kept old data', len(bad), bad)
