#!/usr/bin/env python3
"""Write api_judge.py results into out/ in the shard format, then validate against the cached pages.

  api_export.py retry TAG    judge the redo rows one at a time and store them with the rest
  api_export.py write TAG    rewrite out/shard_N.out.jsonl and .meta.json for every collected shard that validates
A shard that fails validation keeps its old files and is listed in api/TAG/rejected.json.
"""
import collections, glob, gzip, json, os, re, sys
import api_judge as A, validate, pages, judge

J = A.J
def summary(text):
    """First sentence of the page: the format needs one and the page's own words cannot be wrong."""
    t = A.squash(text); m = re.match(r'.{20,240}?[.!?](?=\s|$)', t); return m[0] if m else t[:200]

def scaled(m, q):
    """validate.py refuses m of 7 or more unless the quote itself states a scale."""
    return m if m < 7 or re.search(judge.SCALE + validate.SCALE2, q, re.I) or re.search(r'\d', q) else 6

def row(r, s, text, new, old):
    if not s.get('url'):
        return old if old else {'id': r['id'], 'b': 0, 'z': 'no source page: resolver found none'}
    if new is None: return old
    base = {'id': r['id'], 'u': s['url'], 't': s['title']}
    if new['kind'] in ('other', 'junk'): return {'id': r['id'], 'b': 0, 'u': s['url'], 't': s['title']}
    if new['kind'] != 'being':
        q = A.squash(new['gear_quote'])
        if len(q) < 15 or q not in A.squash(text): return old
        return {**base, 'b': 2, 'k': new['kind'], 'n': new['name'] or s['title'], 'm': scaled(new['gear_m'], q), 'q': q, 'c': 'm', 'p': [], 's': summary(text)}
    p = [{'id': x['id'], 'm': scaled(x['m'], x['quote']), 'q': A.squash(x['quote']), 'c': x['conf']} for x in new['powers']]
    p = list({x['id']: x for x in sorted(p, key=lambda x: x['m'])}.values()); x = new['tags']; z = ''
    if not p and not x and old and old['b'] == 1: p, x = old.get('p', []), old.get('x', [])
    if not p and not x: z = 'none stated: ' + A.squash(new['why'])
    return {**base, 'b': 1, 'n': new['name'] or s['title'], 'p': p, 'x': x, 'f': [], 'z': z, 'st': 'game', 's': summary(text), 'fq': new['feat']}

def one(tag, n):
    o, mp = f'{J}/out/shard_{n}.out.jsonl', f'{J}/out/shard_{n}.meta.json'
    R, S = A.jl(f'{J}/batches/shard_{n}.jsonl'), A.jl(f'{J}/batches/shard_{n}.src.jsonl')
    P = json.load(gzip.open(f'{J}/cache/shard_{n}.pages.json.gz', 'rt', encoding='utf-8'))
    N = json.load(open(f'{J}/api/{tag}/shard_{n}.json', encoding='utf-8')); O = A.jl(o) if os.path.exists(o) else [None] * len(R)
    out = [row(r, s, P.get(s.get('url') or '', ''), N.get(f'{n}:{i}'), O[i]) for i, (r, s) in enumerate(zip(R, S))]
    gaps = [i for i, r in enumerate(out) if r is None]
    if gaps: return n, [[i, 'no judgment'] for i in gaps]
    meta = {'rows': len(out), 'beings': sum(r['b'] == 1 for r in out), 'gear': sum(r['b'] == 2 for r in out),
            'powers': sum(len(r.get('p', [])) for r in out), 'feats': sum(len(r.get('f', [])) for r in out)}
    json.dump(meta, open(mp + '.new', 'w'))
    with open(o + '.new', 'w', encoding='utf-8', newline='\n') as f: f.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in out)
    pages.text = lambda u: P.get(u, '')
    err = validate.check(n, o + '.new', mp + '.new')
    if err: os.remove(o + '.new'); os.remove(mp + '.new'); return n, err
    os.replace(o + '.new', o); os.replace(mp + '.new', mp); return n, []

def write(tag):
    from concurrent.futures import ProcessPoolExecutor
    ns = sorted(int(re.search(r'shard_(\d+)', p)[1]) for p in glob.glob(f'{J}/api/{tag}/shard_*.json')); rej = {}
    with ProcessPoolExecutor(4) as ex:
        for n, e in ex.map(one, [tag] * len(ns), ns, chunksize=8):
            if e: rej[n] = e
    json.dump(rej, open(f'{J}/api/{tag}/rejected.json', 'w'), indent=0)
    why = collections.Counter(re.sub(r"[\d'\"].*", '', m) for e in rej.values() for _, m in e)
    print('written', len(ns) - len(rej), 'rejected', len(rej), why.most_common(12))

def retry(tag, model='claude-haiku-5-5', effort='high'):
    d = f'{J}/api/{tag}'; by = collections.defaultdict(list)
    redo = json.load(open(f'{d}/redo.json'))
    for n in json.load(open(f'{d}/shards.json')):  # pages added to the cache after submit
        have = json.load(open(f'{d}/shard_{n}.json', encoding='utf-8')) if os.path.exists(f'{d}/shard_{n}.json') else {}
        redo += [r['key'] for r in A.shard(n, True) if r['key'] not in have]
    for k in dict.fromkeys(redo): by[k.split(':')[0]].append(k)
    rows = [r for n, ks in by.items() for r in A.shard(n, True) if r['key'] in set(ks)]
    res, use = A.run(rows, model, effort, workers=20)
    for n in by:
        p = f'{d}/shard_{n}.json'; r = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
        for k in by[n]:
            if k in res and (k not in r or res[k]['badq'] <= r[k]['badq']): r[k] = res[k]
        json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(rows), 'rows', use)

if __name__ == '__main__': {'retry': retry, 'write': write}[sys.argv[1]](sys.argv[2])
