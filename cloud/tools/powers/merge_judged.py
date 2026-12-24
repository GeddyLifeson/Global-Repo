# S6980 Merges validated S6975 judge results (shard/PC outputs) into BEING_POWER_EVIDENCE.tsv, BEING_POWERS.tsv and GEAR_SCALE.tsv via PANSCRIPTUM_MASTER source links.
"""python3 merge_judged.py OUT_DIR RESULT.jsonl[.gz] ...   (reads/rewrites OUT_DIR/BEING_POWER_EVIDENCE.tsv, BEING_POWERS.tsv; writes GEAR_SCALE.tsv, JUDGED_RESULTS.jsonl)
Pages are validated again against their input text (shard files / queue). A being with judged powers replaces its old rows; a being judged with no powers keeps the old rows.
Kind templates (S6981, OUT_DIR/KIND_TEMPLATES.tsv, KIND_MAP.tsv): a being whose kind is detected (x tag, definition in its lead, or kind word in its name) also gets its kind's powers that its own page does not state (evidence 'template@kind@scope', confidence low). Page-stated powers keep their page value; a template-only being keeps its old rows and gains the missing template ids.
Duplicate page ids: the later result file wins. Join: master.source_wiki + source_lead_idx == page id."""
import json, sys, os, csv, gzip, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import judge_pages as jp, kind_templates as kt
out, files = sys.argv[1], sys.argv[2:]
# S6985 fold gate: shards from plans/powers/judge/out must pass validate.py (re-fetches pages, re-computes c3m maths) or nothing is merged.
JT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../plans/powers/judge/tools')
sys.path.insert(0, JT)
import re as _re
gated = set()
for f in list(files):
    m = _re.search(r'judge/out/shard_(\d+)\.out\.jsonl$', f.replace(os.sep, '/'))
    if m:
        import validate
        er = validate.check(int(m.group(1)))
        if er: sys.exit(f'REJECTED shard {m.group(1)}: {len(er)} problems, first: row {er[0][0]} {er[0][1]}')
        gated.add(f)
R = os.environ.get('PLANS_ROOT', '/mnt/project-files/plans')
text = {}
_repo = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../plans/powers')
for f in glob.glob(f'{R}/powers/judge/inthread/shard_??.jsonl') + glob.glob(f'{R}/powers/judge/inthread/shard_???.jsonl') + [b for b in glob.glob(f'{_repo}/judge/batches/shard_*.jsonl') if not b.endswith('.src.jsonl')] + glob.glob(f'{_repo}/pcrun/priority.jsonl.gz'):
    for l in (gzip.open(f, 'rt', encoding='utf-8') if f.endswith('.gz') else open(f, encoding='utf-8')):
        d = json.loads(l); text[d['id']] = d['text']
ids = {r['id'] for r in jp.pool_rows()}
res, bad = {}, 0
for f in files:
    for l in (gzip.open(f, 'rt', encoding='utf-8') if f.endswith('.gz') else open(f, encoding='utf-8')):
        d = json.loads(l)
        if d['id'] not in text or 'error' in d: bad += 1; continue
        # Gated shards quote the full page, which validate.py already checked; jp.validate only knows the lead, so give it those quotes too.
        src = '\n'.join([text[d['id']], d.get('q') or ''] + [p.get('q') or '' for p in d.get('p') or []]) if f in gated else text[d['id']]
        v, why = jp.validate(src, dict(d), ids)
        if v is None: bad += 1; continue
        res[d['id']] = {'id': d['id'], **v}
print('pages', len(res), 'rejected', bad)
key = {}
for r in csv.DictReader(open(f'{R}/PANSCRIPTUM_MASTER.tsv', encoding='utf-8'), delimiter='\t'):
    if r['source_wiki']: key[f"{r['source_wiki']}|{r['source_lead_idx']}"] = r['id']
new = collections.defaultdict(dict)
gear = []
for pid, d in res.items():
    if d['b'] == 2:
        w, i = pid.split('|'); gear.append([w, i, d['k'], d['n'], d['m'], d['q'], d['c']])
    if d['b'] in (1, 2) and d['p'] and pid in key:
        for p in d['p']:
            cur = new[key[pid]].get(p['id'])
            if not cur or p['m'] > cur['m']: new[key[pid]][p['id']] = p
tpl, kmap, tfill = kt.read_templates(out), kt.load_map(out), collections.defaultdict(dict)
for pid, d in res.items():
    if d['b'] != 1 or pid not in key: continue
    for kind, _ in kt.detect(kmap, text[pid], d['n'], d['x']):
        for pw, (m, rule, src) in kt.template_for(tpl, kind, pid.split('|')[0]).items():
            if pw not in {p['id'] for p in d['p']}: tfill[key[pid]].setdefault(pw, {'id': pw, 'm': m, 'q': f'kind template {rule}; example page {src}', 'c': 'l', 't': 'template@' + rule})
print('beings with judged powers linked', len(new), 'gear rows', len(gear))
with open(f'{out}/BEING_POWER_EVIDENCE.tsv', encoding='utf-8') as f: ev = [l.rstrip('\n').split('\t') for l in f]
ev = [r for r in ev if r[0] not in new and not r[3].startswith('template@')]
have = {(r[0], r[1]) for r in ev}
for k, ps in new.items():
    for p in ps.values(): ev.append([k, p['id'], str(p['m']), 'judge@S6975', {'h': 'high', 'm': 'medium', 'l': 'low'}[p['c']], p['q'].replace('\t', ' ')])
for k, ps in tfill.items():
    for pw, p in ps.items():
        if (k, pw) not in have and pw not in new.get(k, {}):
            ev.append([k, pw, str(p['m']), p['t'], 'low', p['q'].replace('\t', ' ')])
            if k in new: new[k][pw] = p
hdr, rest = ev[0], ev[1:]
with open(f'{out}/BEING_POWER_EVIDENCE.tsv', 'w', encoding='utf-8', newline='') as f:
    f.write('\t'.join(hdr) + '\n'); f.writelines('\t'.join(r) + '\n' for r in rest)
with open(f'{out}/BEING_POWERS.tsv', encoding='utf-8') as f: bp = [l.rstrip('\n').split('\t') for l in f]
d0 = {r[0]: r for r in bp[1:]}
for k, ps in tfill.items():
    if k not in new:
        cur = {a.split(':')[0]: a for a in d0.get(k, [k, '', ''])[1].split(',') if a}
        for pw, p in ps.items(): cur.setdefault(pw, f"{pw}:{p['m']}")
        d0[k] = [k, ','.join(cur.values()), '']
for k, ps in new.items(): d0[k] = [k, ','.join(f"{p['id']}:{p['m']}" for p in sorted(ps.values(), key=lambda p: -p['m'])), '']
with open(f'{out}/BEING_POWERS.tsv', 'w', encoding='utf-8', newline='') as f:
    f.write('\t'.join(bp[0]) + '\n'); f.writelines('\t'.join(r) + '\n' for r in d0.values())
with open(f'{out}/GEAR_SCALE.tsv', 'w', encoding='utf-8', newline='') as f:
    f.write('source_wiki\tlead_idx\tkind\tname\tmagnitude\tquote\tconfidence\n'); f.writelines('\t'.join(map(str, r)) + '\n' for r in gear)
with open(f'{out}/JUDGED_RESULTS.jsonl', 'w', encoding='utf-8') as f:
    f.writelines(json.dumps(d, ensure_ascii=False) + '\n' for d in res.values())
