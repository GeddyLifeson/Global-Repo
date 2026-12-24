#!/usr/bin/env python3
"""Fetch the pages that have a resolved url but no text in cache/, and add them to the cache. Existing text is never changed."""
import collections, glob, gzip, json, os, re, time
from concurrent.futures import ThreadPoolExecutor
import api_judge as A, pages
want = collections.defaultdict(list)
for p in glob.glob(f'{A.J}/cache/shard_*.pages.json.gz'):
    n = re.search(r'shard_(\d+)', p)[1]; P = json.load(gzip.open(p, 'rt', encoding='utf-8'))
    for s in A.jl(f'{A.J}/batches/shard_{n}.src.jsonl'):
        if s.get('url') and not P.get(s['url']): want[s['url']].append(n)
def get(u):
    try: return u, pages.text(u) or ''
    except Exception as e: return u, ''
t = time.time()
with ThreadPoolExecutor(4) as ex: got = dict(ex.map(get, want))
add = collections.defaultdict(dict)
for u, x in got.items():
    if x:
        for n in want[u]: add[n][u] = x
for n, d in add.items():
    p = f'{A.J}/cache/shard_{n}.pages.json.gz'; P = json.load(gzip.open(p, 'rt', encoding='utf-8')); P.update(d)
    with gzip.open(p + '.new', 'wt', encoding='utf-8') as f: json.dump(P, f, ensure_ascii=False)
    os.replace(p + '.new', p)
print('urls wanted', len(want), 'fetched', sum(map(bool, got.values())), 'shards updated', len(add), f'{time.time() - t:.0f}s')
print('still empty', [u for u, x in got.items() if not x][:12])
