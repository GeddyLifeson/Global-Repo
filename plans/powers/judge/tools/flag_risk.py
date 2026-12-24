#!/usr/bin/env python3
"""Free local check: list judged rows in out/ that match a known kind of error. Reads only; changes nothing.

  flag_risk.py [OUT.jsonl]    one flagged item per line: shard, row, kind of risk, item, quote, sentence around it
"""
import collections, glob, gzip, json, os, re, sys
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sq = lambda s: re.sub(r'\s+', ' ', s or '').strip()
FLY = re.compile(r'\b(fl(?:y|ies|ew|own|ying|ight|yer|ier)\w*|air ?borne|aerial\w*|soar\w*|hover\w*|jet\w*|levitat\w*|aloft|glid\w*|midair|mid-air|in(?:to)? the (?:air|sk(?:y|ies))|swoop\w*|propel\w*|takes? wing|took wing|rocket\w*|aircraft|helicopter|airship)', re.I)
NEG = re.compile(r"\b(not|never|no longer|cannot|can't|couldn't|wouldn't|unable|without|lost (?:his|her|its|their)|incapable)\b", re.I)
PART = re.compile(r'\b(physical|magic\w*|fire|frost|cold|ice|heat|poison\w*|disease\w*|lightning|electric\w*|shock|holy|shadow|nature|arcane|acid|sleep|charm\w*|fear|stun\w*|silence\w*|paraly\w*|psychic|mental|mind|necrotic|radiant|sound|sonic|bullets?|melee|ranged|missiles?|normal weapons|non-?magical|nonmagical|crowd|knockback|interrupt\w*|taunt\w*|curses?|bleed\w*|petrif\w*|toxins?|gas|water|wind|earth|ether|only be (?:hurt|harmed|killed|damaged)|except|unless|until|almost|nearly|virtually|partial\w*|resist\w*|\d+ ?%)\b', re.I)
ALL = re.compile(r'\b(invulnerab\w*|invincib\w*|indestructib\w*|impervious|(?:immune|immunity) to (?:all|any|damage|harm|attacks?))\b', re.I)
GUN = r'sword|longsword|shortsword|greatsword|dagger|knife|knives|axe|battleaxe|mace|hammer|warhammer|spear|lance|halberd|staff|wand|bow|longbow|crossbow|pistol|rifle|shotgun|gun|revolver|musket|blaster|launcher|bazooka|panzerschreck|grenades?|whip|scythe|shield|katana|rapier|scimitar|club|flail|trident|armou?r|cannon|machine gun|submachine gun|sniper rifle|heavy armor|blade|claymore|flamethrower|bayonet|turret'
WEAP = re.compile(rf'^(?:[\w\'-]+ ){{0,3}}(?:{GUN})s?$', re.I)
TRAIT = re.compile(r'\b(magic|soul|spirit|spectral|ice|fire|energy|light|shadow|lightning|bone|ether|arm|hand|wrist|retractable|summon\w*|conjur\w*|throw\w*|arc|void|plasma|laser|blood|dual|breaker|master|finger|chest|shoulder|mouth|built-in|integrated)\b', re.I)
PRO = re.compile(r"\b(he|she|it|they|him|her|them|his|hers|its|their|who|whose|whom|himself|herself|itself|i|my|me)\b", re.I)
def sentence(t, q):
    a = t.find(q)
    if a < 0: return ''
    s = max(t.rfind(x, 0, a) for x in ('. ', '! ', '? ', '== ')); e = min([x for x in (t.find(y, a + len(q)) for y in ('. ', '! ', '? ', ' ==')) if x >= 0] or [len(t)])
    return t[s + 2 if s >= 0 else 0:e + 1]
def risks(d, t):
    if d['b'] == 2:
        import judge, validate
        if d['m'] > 1 and not (re.search(judge.SCALE + validate.SCALE2, d['q'], re.I) or re.search(r'\d', d['q'])): yield 'gear_scale', f"{d['k']}:{d['m']}", d['q'], sentence(t, sq(d['q']))
        return
    if d['b'] != 1: return
    names = {w.lower() for w in re.findall(r'[\w\'-]{3,}', f"{d['n']} {d['t']}")}
    for p in d['p']:
        q = sq(p['q']); s = sentence(t, q)
        if p['id'] == 'invulnerability' and (not ALL.search(q) or PART.search(q)): yield 'invuln_partial', p['id'], q, s
        if p['id'] == 'flight' and (not FLY.search(q) or NEG.search(q)): yield 'flight_weak', p['id'], q, s
        words = {w.lower() for w in re.findall(r"[\w'-]{3,}", s)}
        if not re.search(r'[a-z]{2,} [a-z]{2,} [a-z]{2,}', s): continue
        m = re.match(r"(?:The |Then |When |After |As |While |However,? )?([A-Z][\w'-]+)", s); w = m[1].lower() if m else ''
        other = w and not any(w.startswith(n[:5]) or n.startswith(w[:5]) for n in names) and not PRO.fullmatch(w)
        if other and not (words & names) and not PRO.search(s): yield 'subject_other', p['id'], q, s
        elif re.search(r'\b(?:grants?|gives?|gave|allow(?:s|ed)?|teach(?:es)?|taught) (?:the )?(?:player|party|you|user|wearer|wielder|allies|others)\b', s, re.I): yield 'subject_other', p['id'], q, s
    for x in d['x']:
        if WEAP.match(x.strip()) and not TRAIT.search(x): yield 'weapon_tag', x, '', ''
def shards():
    for f in sorted(glob.glob(f'{J}/out/shard_*.out.jsonl'), key=lambda p: int(re.search(r'(\d+)\.out', p)[1])):
        n = int(re.search(r'(\d+)\.out', f)[1]); P = json.load(gzip.open(f'{J}/cache/shard_{n}.pages.json.gz', 'rt', encoding='utf-8')) if os.path.exists(f'{J}/cache/shard_{n}.pages.json.gz') else {}
        yield n, f, [json.loads(l) for l in open(f, encoding='utf-8')], P
if __name__ == '__main__':
    out = []
    for n, f, rows, P in shards():
        for i, d in enumerate(rows):
            for k, item, q, s in risks(d, sq(P.get(d.get('u') or '', ''))): out.append(dict(shard=n, row=i, risk=k, name=d['n'], item=item, quote=q, sentence=s[:400]))
    if len(sys.argv) > 1:
        with open(sys.argv[1], 'w', encoding='utf-8', newline='\n') as g: g.writelines(json.dumps(o, ensure_ascii=False) + '\n' for o in out)
    print(collections.Counter(o['risk'] for o in out))
