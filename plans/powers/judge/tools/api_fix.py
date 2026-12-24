"""Apply reviewed corrections and validate every changed shard against the cached pages.

  api_fix.py FIX.jsonl    lines {"shard": n, "row": i, "drop": power, "z": reason if no power is left} or {"shard": n, "row": i, "not_a_being": true}
A shard that fails validation keeps its old data. Every change goes to corrections.jsonl.
"""
import collections, json, os, sys
import flag_risk as F, pages, validate
A = collections.defaultdict(list)
for l in open(sys.argv[1], encoding='utf-8'):
    d = json.loads(l); A[d['shard']].append(d)
log, bad, absent = [], [], []
for n, f, rows, P in F.shards():
    ch = []
    for a in A.pop(n, []):
        d = rows[a['row']]; old = json.loads(json.dumps(d))
        if a.get('not_a_being') and d['b'] == 1:
            rows[a['row']] = {k: d[k] for k in ('id', 'u', 't') if k in d} | {'b': 0}
            ch.append(dict(shard=n, row=a['row'], id=d['id'], what='not_a_being', old=old, new=rows[a['row']])); continue
        gone = [p for p in d.get('p', []) if p['id'] == a.get('drop')]
        if not gone: absent.append((n, a['row'])); continue
        d['p'] = [p for p in d['p'] if p['id'] != a['drop']]
        if not d['p'] and not d.get('tags'): d['z'] = a['z']
        ch.append(dict(shard=n, row=a['row'], id=d['id'], what='power_removed', old=gone[0], new=None))
    if not ch: continue
    mp = f.replace('.out.jsonl', '.meta.json'); meta = json.load(open(mp))
    meta['powers'] = sum(len(r.get('p', [])) for r in rows); meta['beings'] = sum(r['b'] == 1 for r in rows)
    json.dump(meta, open(mp + '.new', 'w'))
    with open(f + '.new', 'w', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    pages.text = lambda u, P=P: P.get(u, '')
    err = validate.check(n, f + '.new', mp + '.new')
    if err: bad.append((n, err[:3])); os.remove(f + '.new'); os.remove(mp + '.new'); continue
    os.replace(f + '.new', f); os.replace(mp + '.new', mp); log += ch
with open(f'{F.J}/corrections.jsonl', 'a', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(c, ensure_ascii=False) + '\n' for c in log)
print('changed', len(log), 'not present', absent, 'shards not found', sorted(A), 'failed and kept old data', bad)
sys.exit(bool(bad or absent or A))
