#!/usr/bin/env python3
"""Items whose title names a weapon or armor piece and whose page says how a player gets them, but which were judged b0, become gear.

  fix_gear.py          count and show examples
  fix_gear.py apply    write, validate each changed shard, log old rows to corrections.jsonl
Scale is 1 (none stated). Mounts, pets, toys, tokens, recipes, sets, appearances and non-equippable items stay b0.
"""
import collections, json, os, random, re, sys
import flag_risk as F, validate, pages
from api_export import summary
W = r'swords?|longsword|shortsword|greatsword|broadsword|blade|slicer|dagger|knife|dirk|kris|axe|greataxe|battleaxe|hatchet|mace|hammer|warhammer|maul|spear|polearm|halberd|glaive|scythe|staff|greatstaff|wand|bow|longbow|shortbow|crossbow|rifle|shotgun|pistol|scimitar|rapier|claymore|cutlass'
A = r'helm|helmet|hood|cowl|hat|cap|mantle|pauldrons?|spaulders|shoulder(?:pads|guards|plates)|shoulders|robes?|tunic|vest|jerkin|chestplate|chestguard|breastplate|chestpiece|hauberk|cuirass|gloves|gauntlets|handguards|handwraps|grips|mitts|belt|girdle|waistguard|waistband|sash|cinch|leggings|legguards|legplates|legwraps|pants|trousers|breeches|kilt|greaves|boots|treads|sabatons|footwraps|footguards|footpads|sandals|slippers|bracers|wristguards|wristwraps|armguards|vambraces|cloak|cape|drape|greatcloak|shield|buckler|bulwark|visor|faceguard|headguard|headpiece|epaulets'
T = {'weapon': re.compile(rf'\b(?:{W})$', re.I), 'armor': re.compile(rf'\b(?:{A})$', re.I)}
GET = re.compile(r'\b(drops? (?:from|off|in|by)|dropped by|(?:is|are|was|were) sold by|quest rewards?|(?:is|are|was|were|would be) (?:created|crafted|made) (?:with|by)|rewards? (?:from|for)|rewarded (?:from|by)|world drop|looted from|leather\w* armor|cloth armor|mail armor|plate armor|Dungeon Set|purchased from)\b', re.I)
NOT = re.compile(r'\b(mounts?|pets?|toy|token|recipe|teaches|non-equippable|unequippable|quest item|quest object|objective|appearance|ensemble|glyph|spell|ability|talent|buff|debuff|achievement|npc|vendor who|located (?:in|at|on|near)|battle pet|illusion|inn|tavern|shop|zone|subzone|mission|consumable|reagent|trade good|bag|container|used (?:to|in|for)|required for|provided (?:for|by)|gives? (?:a|the) quest|starts?)\b', re.I)
TITLE = re.compile(r'^(?:Design|Pattern|Plans|Recipe|Formula|Schematic|Technique|Ensemble|Arsenal|Glyph|Book|Tome|Contract|Set|Illusion)\b.*:|\bof the .* set$', re.I)
def gear(d, t):
    if d['b'] or not d.get('u') or not d.get('t'): return None
    title = re.sub(r' \([^)]*\)$', '', d['t'])
    if TITLE.search(title): return None
    kind = next((k for k, r in T.items() if r.search(title)), None); body = re.sub(r'^(?:__NOTOC__|\w{2,9}) (?=[A-Z])', '', t) if t.startswith('__') else t
    q = re.split(r'(?<=[.!?]) (?=[A-Z=])| ==', body)[0].strip()
    head = q.lower().replace('the ', '', 1) if q.lower().startswith('the ') else q.lower()
    if not kind or not (15 <= len(q)) or not GET.search(q) or NOT.search(q.replace(title, '')) or title.lower()[:12] not in head[:len(title) + 25] : return None
    q = q[:200].rsplit(' ', 1)[0] if len(q) > 200 else q
    return {'id': d['id'], 'u': d['u'], 't': d['t'], 'b': 2, 'k': kind, 'n': title, 'm': 1, 'q': q, 'c': 'm', 'p': [], 's': summary(t)}
if __name__ == '__main__':
    apply, C, ex, bad, log = 'apply' in sys.argv, collections.Counter(), [], [], []
    for n, f, rows, P in F.shards():
        ch = []
        for i, d in enumerate(rows):
            g = gear(d, F.sq(P.get(d.get('u') or '', '')))
            if g: ch.append(dict(shard=n, row=i, id=d['id'], what='other_to_gear', old=d, new=g['k'])); rows[i] = g; ex.append((n, i, g['k'], g['t'], g['q'][:120]))
        if not ch: continue
        if apply:
            mp = f.replace('.out.jsonl', '.meta.json'); meta = json.load(open(mp)); meta['gear'] = sum(r['b'] == 2 for r in rows)
            json.dump(meta, open(mp + '.new', 'w'))
            with open(f + '.new', 'w', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(r, ensure_ascii=False) + '\n' for r in rows)
            pages.text = lambda u, P=P: P.get(u, '')
            err = validate.check(n, f + '.new', mp + '.new')
            if err: bad.append((n, err[0])); os.remove(f + '.new'); os.remove(mp + '.new'); continue
            os.replace(f + '.new', f); os.replace(mp + '.new', mp); log += ch
        C.update(c['new'] for c in ch)
    if log:
        with open(f'{F.J}/corrections.jsonl', 'a', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(c, ensure_ascii=False) + '\n' for c in log)
    print(dict(C), 'applied' if apply else 'found', 'failed shards', bad[:6])
    if not apply:
        random.seed(11); [print(x) for x in random.sample(ex, 45)]
