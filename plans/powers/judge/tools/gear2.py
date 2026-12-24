#!/usr/bin/env python3
"""Second local gear pass, for errors the blind sample of 2026-12-23 showed. Runs after fix_gear.py.

  gear2.py            count and show examples
  gear2.py apply      write, validate each changed shard, log old rows to corrections.jsonl
Three rules:
  up     a single wearable or weapon piece judged b0 becomes gear: more item names (rings, cuffs, cords), and pieces
         that the page calls "an appearance unlocked through" (the judge was split on those: 2,265 gear, 1,493 not)
  down   rows that fix_gear.py promoted go back when the page shows only a quest object, or the "cap" is a mushroom
"""
import collections, json, os, random, re, sys
import flag_risk as F, validate, pages, fix_gear as G
MORE = {'armor': r'cuffs|bindings|wraps|ring|band|signet|loop|cord|necklace|pendant|choker|amulet|shroud|raiment|gown|dress|shirt|jacket|coat|crown|circlet|mask|goggles|skirt|warboots|stompers|skullcap|girth|waistwrap|collar|tabard|vestments',
        'weapon': r'sabre|saber|katana|gun|blaster|carbine|javelin|flail|cleaver|reaver|cudgel|gavel'}
T = {k: re.compile(rf'\b(?:{v})$', re.I) for k, v in MORE.items()}
SET = re.compile(r'\b(?:set|sets|collection of|consists of|pieces)\b', re.I)
LOOK = re.compile(r'^(?:\w{2,9} )?(.{3,80}?) is an appearance unlocked through')
QUEST = re.compile(r'== (?:As a quest objective|Objective of) ==')
SHROOM = re.compile(r'mushroom|lashroom|fungal|glowglow', re.I)
def kind(title):
    for t in (G.T, T):
        for k, r in t.items():
            if r.search(title): return k
def row(d, t, k, title, q):
    return {'id': d['id'], 'u': d['u'], 't': d['t'], 'b': 2, 'k': k, 'n': title, 'm': 1, 'q': q[:200].rsplit(' ', 1)[0] if len(q) > 200 else q, 'c': 'm', 'p': [], 's': d.get('s') or G.summary(t)}
def up(d, t):
    if d['b'] or not d.get('u') or not d.get('t') or not t: return None
    title = re.sub(r' \([^)]*\)$', '', d['t']); k = kind(title)
    if not k or G.TITLE.search(title) or QUEST.search(t) or SHROOM.search(title): return None
    q = re.split(r'(?<=[.!?]) (?=[A-Z=])| ==', t)[0].strip()
    if len(q) < 15 or title.lower() not in q.lower(): return None
    if LOOK.search(t): return row(d, t, k, title, q)
    if T[k].search(title) and G.GET.search(q) and not G.NOT.search(q.replace(title, '')) and not SET.search(q): return row(d, t, k, title, q)
def down(d, t, promoted):
    if not promoted or d['b'] != 2: return False
    return bool(SHROOM.search(d['t']) and re.search(r'\bcap$', d['t'], re.I)) or bool(QUEST.search(t) and not re.search(r'== Source ==|Dungeon Set|taught by|sold by|tier \d', t, re.I))
if __name__ == '__main__':
    apply, C, ex, bad, log, old = 'apply' in sys.argv, collections.Counter(), [], [], [], {}
    for l in open(f'{F.J}/corrections.jsonl', encoding='utf-8'):
        c = json.loads(l)
        if c['what'] == 'other_to_gear': old[c['shard'], c['row']] = c['old']
    for n, f, rows, P in F.shards():
        ch = []
        for i, d in enumerate(rows):
            if d['b'] == 1: continue
            if d['b'] == 2 and (n, i) not in old: continue
            t = F.sq(P.get(d.get('u') or '', ''))
            if down(d, t, (n, i) in old): new, what = old[n, i], 'gear_to_other'
            else:
                new, what = up(d, t), 'other_to_gear2'
                if not new: continue
            ch.append(dict(shard=n, row=i, id=d['id'], what=what, old=d, new=new.get('k'))); rows[i] = new; ex.append((what, n, i, new.get('k'), d['t'], t[:130]))
        if not ch: continue
        if apply:
            mp = f.replace('.out.jsonl', '.meta.json'); meta = json.load(open(mp)); meta['gear'] = sum(r['b'] == 2 for r in rows)
            json.dump(meta, open(mp + '.new', 'w'))
            with open(f + '.new', 'w', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
            pages.text = lambda u, P=P: P.get(u, '')
            err = validate.check(n, f + '.new', mp + '.new')
            if err: bad.append((n, err[0])); os.remove(f + '.new'); os.remove(mp + '.new'); continue
            os.replace(f + '.new', f); os.replace(mp + '.new', mp); log += ch
        C.update(c['what'] + ':' + str(c['new']) for c in ch)
    if log:
        with open(f'{F.J}/corrections.jsonl', 'a', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(c, ensure_ascii=False) + '\n' for c in log)
    print(dict(C), 'applied' if apply else 'found', 'failed shards', len(bad), bad[:6])
    if not apply:
        random.seed(12)
        for w in ('gear_to_other', 'other_to_gear2'): [print(x) for x in random.sample([e for e in ex if e[0] == w], min(40, sum(e[0] == w for e in ex)))]
