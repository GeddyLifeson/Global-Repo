#!/usr/bin/env python3
"""Apply reviewed corrections to out/ and validate every changed shard against the cached pages.

  api_correct.py VERDICT.jsonl...    lines {"id": "shard:row:power", "v": keep|fix|drop|review, "q": quote for fix}
Also, by rule: a gear scale above 1 whose quote states no scale becomes 1 ("no scale stated"), and a tag that is only a
plain weapon name is removed. `rv` on a row lists what still needs a person. Every change goes to corrections.jsonl with the old value.
"""
import collections, json, os, re, sys
import flag_risk as F, judge, validate, pages
PLAIN = re.compile(r"^(?:(?:two-handed|one-handed|bastard|short|long|great|broad|battle|sniper|assault|machine|submachine|combat|sword and) ?)?"
                   r"(?:sword|longsword|shortsword|greatsword|dagger|knife|axe|battleaxe|mace|warhammer|spear|lance|halberd|staff|bow|longbow|shortbow|crossbow|pistol|rifle|shotgun|gun|revolver|musket|blaster|bazooka|panzerschreck|grenade|katana|rapier|scimitar|club|flail|trident|armou?r|heavy armou?r|shield|grenade launcher|rocket launcher|missile launcher)s?$", re.I)
V = {}
for p in sys.argv[1:]:
    for l in open(p, encoding='utf-8'):
        if l.strip(): d = json.loads(l); V[d['id']] = d
log, count, bad = [], collections.Counter(), []
for n, f, rows, P in F.shards():
    ch = []
    for i, d in enumerate(rows):
        t = F.sq(P.get(d.get('u') or '', '')); note = lambda what, old, new: ch.append(dict(shard=n, row=i, id=d['id'], what=what, old=old, new=new))
        if d['b'] == 2:
            for k, item, q, s in F.risks(d, t): note('gear_scale', d['m'], 1); d['m'] = 1
        if d['b'] != 1: continue
        for x in list(d['x']):
            if PLAIN.match(x.strip()): d['x'].remove(x); note('weapon_tag', x, None)
        for p in list(d['p']):
            v = V.get(f"{n}:{i}:{p['id']}")
            if not v or v['v'] == 'keep': continue
            if v['v'] == 'fix':
                q = F.sq(v['q'])
                if len(q) >= 15 and q in t: note('new_quote', p['q'], q); p['q'] = q; continue
                v = dict(v, v='review')
            if v['v'] == 'drop': d['p'].remove(p); note('power_removed', p, None)
            else: d.setdefault('rv', []).append(p['id']); note('review', p['id'], 'marked'); p['c'] = 'l'
        if not d['p'] and not d['x'] and not d.get('z'): d['z'] = 'none stated: no ability left after quote review'
    if not ch: continue
    mp = f.replace('.out.jsonl', '.meta.json'); meta = json.load(open(mp)); meta['powers'] = sum(len(r.get('p', [])) for r in rows)
    json.dump(meta, open(mp + '.new', 'w'))
    with open(f + '.new', 'w', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
    pages.text = lambda u, P=P: P.get(u, '')
    err = validate.check(n, f + '.new', mp + '.new')
    if err: bad.append((n, err[:2])); os.remove(f + '.new'); os.remove(mp + '.new'); continue
    os.replace(f + '.new', f); os.replace(mp + '.new', mp); log += ch; count.update(c['what'] for c in ch)
with open(f'{F.J}/corrections.jsonl', 'a', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(c, ensure_ascii=False) + '\n' for c in log)
print(dict(count), 'verdicts', len(V), 'shards that failed and kept old data', len(bad), bad[:5])
