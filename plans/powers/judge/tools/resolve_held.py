#!/usr/bin/env python3
"""Source pages for the held shards (api/v2/rejected.json): rows with no src url, or one that fails pages.match.
  resolve_held.py find STATE.json    look every held row up on its wiki (resumable, one request at a time); writes nothing in the repo
  resolve_held.py more STATE.json    second look (hub links, bracketed names, rivals of content-only matches)
  resolve_held.py apply STATE.json   write batches/shard_N.src.jsonl, add the new pages to cache/, write the SRCEDIT tsv
A page is accepted only if pages.match passes on its text AND it is named by the lead (or repeats nearly all of it)."""
import collections, difflib, glob, gzip, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pages
J = os.path.join(HERE, '..')
TSV = 'SRCEDIT_held_2026-12-24.tsv'
pages._PK = {'': ''}  # never load all packed caches: about 60 MB of gzip in memory

class Refused(BaseException): pass  # BaseException so that pages.ptext's "except Exception" cannot swallow a refusal
UA = {'User-Agent': 'JudgeSourceResolver/1.0'}
LAST, PATH, REFUSED = {}, {}, {}
def api(host, params):
    if host in REFUSED: raise Refused(host)
    q = urllib.parse.urlencode({**params, 'format': 'json', 'formatversion': 2})
    err, limited = None, False
    for path in [PATH[host]] if host in PATH else ['/api.php', '/w/api.php', '/mediawiki/api.php']:
        for k in range(3):
            time.sleep(max(0, LAST.get(host, 0) + 1.0 - time.time()))
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request(f'https://{host}{path}?{q}', headers=UA), timeout=40))
                PATH[host] = path; return d
            except urllib.error.HTTPError as e:
                err = e
                if e.code == 404: break
                if e.code in (401, 403, 451) or (e.code == 429 and limited):
                    REFUSED[host] = f'HTTP {e.code}'; print('REFUSED', host, e.code, flush=True); raise Refused(host)
                if e.code == 429: limited = True; time.sleep(90)
                else: time.sleep(5 * (k + 1))
            except Exception as e:
                err = e; time.sleep(5 * (k + 1))
            finally:
                LAST[host] = time.time()
    raise err
pages.api = api

def jl(p): return [json.loads(l) for l in open(p, encoding='utf-8')]
def cache_of(n):
    f = f'{J}/cache/shard_{n}.pages.json.gz'
    return json.load(gzip.open(f, 'rt', encoding='utf-8')) if os.path.exists(f) else {}
def held():
    """[(shard, row index, row, src row)] for every row that blocks a held shard."""
    for n in sorted(map(int, json.load(open(f'{J}/api/v2/rejected.json')))):
        P = None
        for i, (r, s) in enumerate(zip(jl(f'{J}/batches/shard_{n}.jsonl'), jl(f'{J}/batches/shard_{n}.src.jsonl'))):
            assert r['id'] == s['id']
            if s['url']:
                P = cache_of(n) if P is None else P
                if P.get(s['url']) and pages.match(r['text'], P[s['url']]): continue
                if re.match(r'\s*\{\{', r['text']): continue
            yield n, i, r, s

def lead(t): return re.sub(r'__[A-Z]+__', ' ', html.unescape(t)).strip()
def words(s): return re.findall(r'[0-9a-z]+', s.lower())
GALLERY = re.compile(r'\s*(\[\[)?(File:|Image:|https?://|\S+\.(jpe?g|png|gif|svg)\b)', re.I)
VERB = r' (?:is|was|are|were|can|drops?|may|periodically|sells?|will|has|have|does|technically)\b'
JOIN = {'of', 'the', 'and', 'de', 'la', 'le', 'on', 'in', 'to', 'for', 'a', 'an', 'von', 'van', 'del'}
def names(t):
    """Likely page titles named by the start of the lead."""
    l = lead(t)
    if GALLERY.match(l): return [x for x in dict.fromkeys(re.findall(r'link=([^|\]]{3,60})', l))][:4]
    par = re.match(r'\(([^()]{0,80})\)', l)  # "(, Master's Field) is a ...": the name sits in the brackets
    out = [x.strip() for x in par[1].split(',')] if par else []
    out.append(re.split(VERB + '|, |\n', l, maxsplit=1)[0])
    out.append(re.split(r' \(', out[-1])[0])
    run = []
    for w in l.split()[:10]:
        if w[:1].isupper() or w[:1].isdigit() or w.lower() in JOIN or w.startswith(("'", '"', '(')): run.append(w)
        else: break
    while run and run[-1].lower() in JOIN: run.pop()
    out.append(' '.join(run))
    out += [re.sub(r'^(?:The|A|An) ', '', x) for x in out] + pages.cands(l)
    return [x for x in dict.fromkeys(c.strip(' .:;,*"') for c in out) if 2 < len(x) <= 90 and not re.search(r'[\[\]{}|#<>\n]', x)][:8]

def named(t, title):
    """The lead starts with the page's title (plural allowed) and the name does not run on into more capitalised words."""
    l = re.sub(r'^\W*(?:(?:The|A|An) )?', '', lead(t))
    base = words(re.sub(r'^(?:The|A|An) ', '', pages.noparen(title)))
    if not base: return False
    m = re.match(r'\W*' + r'\W*'.join(map(re.escape, base)) + r'(?:e?s)?(?![0-9A-Za-z])', l, re.I)
    if not m: return False
    rest = l[m.end():]
    q, p = re.match(r'\s*\(([^()]*)\)', rest), re.search(r'\(([^()]*)\)\s*$', title)
    if q and p and words(q[1]) != words(p[1]): return False  # "(25 player)" lead on the "(10 player)" page
    return not re.match(r' [A-Z0-9]', rest)
def score(t, T):
    a, b = words(lead(t))[:60], words(T)[:250]
    return sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()) / max(1, len(a))

def mentioned(t, title):
    return f" {' '.join(words(pages.noparen(title)))}" in ' ' + ' '.join(words(lead(t)[:200]))
def caps_present(t, T):
    """Every capitalised word and number of the lead (past a leading caption fragment) is on the page: stops templated sibling pages ("Greataxe" lead, "Katana" page)."""
    l = lead(t)
    if ']]' in l[:400] and '[[' not in l.split(']]')[0]: l = l.split(']]', 1)[1]
    l = re.sub(r'https?://\S+', ' ', l)
    return not set(words(' '.join(re.findall(r"\b(?:[A-Z][A-Za-z']{2,}|\d+)\b", l[:400])))) - set(words(T))
def judge_page(text, title, T):
    """(accepted, strength, why-not) for one candidate page text."""
    sc, nm = score(text, T), named(text, title)
    strong = sc >= 0.85 and len(words(lead(text))) >= 10 and caps_present(text, T)
    ok = pages.match(text, T)
    if ok and re.search(r'disambiguation page|may refer to|can refer to', T[:700], re.I) and sc < 0.9: return False, sc, 'disambiguation page'
    if ok and nm and sc >= 0.6: return True, sc + 1, ''
    if ok and strong: return True, sc + 0.5 if mentioned(text, title) else 0.99 * sc, ''  # below 1: nothing names the page, so it must be the only one
    if not ok and (nm or strong) and sc >= 0.6:
        if pages.match(lead(text), T): return False, sc, 'fails pages.match only because of __NOTOC__ or an HTML entity in the batch lead'
        return False, sc, 'page found but fails pages.match'
    if ok: return False, sc, f'passes pages.match but not named by the lead and only {sc:.0%} of its words match'
    return False, 0, ''

def wikitexts(h, titles):
    """{asked title: (final title, plain text as the batch pipeline makes it)} for up to any number of titles, 20 per request."""
    got = {}
    for s in range(0, len(titles), 20):
        ch = titles[s:s + 20]; mp = {}; raw = {}; cont = {}
        while True:
            d = api(h, {'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main', 'redirects': 1, 'titles': '|'.join(ch), **cont})
            q = d.get('query', {})
            for x in q.get('normalized', []) + q.get('redirects', []): mp[x['from']] = x['to']
            for p in q.get('pages', []):
                if p.get('revisions'): raw[p['title']] = p['revisions'][0]['slots']['main']['content']
            cont = d.get('continue')
            if not cont: break
        for t in ch:
            f = t
            for _ in range(3): f = mp.get(f, f)
            if f in raw: got[t] = (f, pages.wiki2txt(raw[f])[:12000])
    return got
EXT = {}
def extracts(h):
    if h not in EXT: EXT[h] = 'extracts' not in str(api(h, {'action': 'query', 'prop': 'extracts', 'explaintext': 1, 'titles': 'Main Page'}).get('warnings', ''))
    return EXT[h]
def page_text(h, title, wt, text, title_named):
    """The text to judge and cache: the extract where the wiki has TextExtracts, else cleaned wikitext, else rendered HTML."""
    if extracts(h):
        d = api(h, {'action': 'query', 'prop': 'extracts', 'explaintext': 1, 'titles': title})
        return (d['query']['pages'][0].get('extract', '') or '')[:12000]
    if pages.match(text, wt) or not title_named: return wt
    r = pages.ptext(h, title)[1][:12000]
    return r if pages.match(text, r) else wt

def evaluate(h, rows, cand, res):
    """Fetch each row's candidate titles on host h and record accepted pages and near misses in res."""
    W = wikitexts(h, sorted({c for k in rows for c in cand[k]}))
    for k, (r, s) in rows.items():
        seen = set()
        for c in cand[k]:
            if c not in W or W[c][0] in seen: continue
            title, wt = W[c]; seen.add(title); T = wt
            ok, st, why = judge_page(r['text'], title, T)
            nm = named(r['text'], title)
            if ok or why or nm:
                T = page_text(h, title, wt, r['text'], nm)
                ok, st, why = judge_page(r['text'], title, T)
            if ok: res[k]['hits'].append([st, h, title, T])
            elif why: res[k]['near'].append([st, h, title, why])

def queries(t):
    l = lead(t)
    if GALLERY.match(l): l = re.sub(r'\[\[[^\]]*\]\]|\S+\.(?:jpe?g|png|gif|svg)\S*', ' ', l, flags=re.I)
    w = re.sub(r'["\[\]{}|*=]', ' ', l).split()
    if len(w) < 4: return names(t)[:1]
    mid = max(0, len(w) // 2 - 4)
    out = names(t)[:1] if not GALLERY.match(lead(t)) else []
    out += ['"%s"' % ' '.join(w[:8]), ' '.join(w[:14]), '"%s"' % ' '.join(w[mid:mid + 8])]
    return [q[:280] for q in dict.fromkeys(out)]

def find(state):
    res = json.load(open(state, encoding='utf-8')) if os.path.exists(state) else {}
    by = collections.defaultdict(dict)
    for n, i, r, s in held(): by[n][f'{n}:{i}'] = (r, s)
    for n, rows in by.items():
        todo = {k: v for k, v in rows.items() if k not in res or res[k].get('errors')}
        if not todo: continue
        for k in todo: res[k] = {'hits': [], 'near': [], 'errors': []}
        wikis = collections.defaultdict(dict)
        for k, (r, s) in todo.items(): wikis[r['id'].rsplit('|', 1)[0]][k] = (r, s)
        for w, wr in wikis.items():
            hosts = pages.HOSTS.get(w, [])
            for h in hosts:  # pass 1: titles named by the lead, batched
                try: evaluate(h, wr, {k: names(r['text']) for k, (r, s) in wr.items()}, res)
                except (Exception, Refused) as e:
                    for k in wr: res[k]['errors'].append(f'{h}: {REFUSED.get(h) or type(e).__name__}')
            for k, (r, s) in wr.items():  # pass 2: full-text search for the rest
                if res[k]['hits']: continue
                for h in hosts:
                    try:
                        for new in search(h, r):
                            if new:
                                evaluate(h, {k: (r, s)}, {k: new}, res)
                                if res[k]['hits']: break
                    except (Exception, Refused) as e:
                        res[k]['errors'].append(f'{h}: {REFUSED.get(h) or type(e).__name__}')
                    if res[k]['hits']: break
        json.dump(res, open(state, 'w', encoding='utf-8'), ensure_ascii=False)
        print(f'shard {n}: {sum(bool(res[k]["hits"]) for k in rows)}/{len(rows)} found, errors {sum(bool(res[k]["errors"]) for k in rows)}', flush=True)
    print('find done; refused:', REFUSED)

def rescore(r, e):
    """Re-apply the current acceptance rule to the stored page texts."""
    hits = []
    for _, h, title, T in e['hits']:
        ok, st, why = judge_page(r['text'], title, T)
        if ok: hits.append([st, h, title, T])
        elif why: e['near'].append([st, h, title, why])
    e['hits'] = hits
    return e

# pages that list the pages a name-less lead can belong to
HUBS = {'www.xenoserieswiki.org': ['Xenosaga THE ANIMATION Original Soundtrack', 'Xenosaga Original Soundtrack', 'A Missing Year', 'Xeno-pittan']}
def search(h, r, limit=8):
    found = []
    for q in queries(r['text']):
        d = api(h, {'action': 'query', 'list': 'search', 'srsearch': q, 'srlimit': limit, 'srnamespace': 0})
        yield [x['title'] for x in d['query']['search'] if x['title'] not in found]
        found += [x['title'] for x in d['query']['search']]
def more(state):
    """Second look: hub-page links for the unresolved, bracketed names, and a wide search for rivals of every page accepted on content alone."""
    res = json.load(open(state, encoding='utf-8'))
    rows = {f'{n}:{i}': (r, s) for n, i, r, s in held()}
    for k, (r, s) in rows.items(): rescore(r, res[k])
    for h, hubs in HUBS.items():
        wr = {k: v for k, v in rows.items() if not res[k]['hits'] and h in pages.HOSTS.get(v[0]['id'].rsplit('|', 1)[0], [])}
        titles = []
        for hub in hubs:
            d = api(h, {'action': 'query', 'prop': 'links', 'titles': hub, 'redirects': 1, 'pllimit': 500, 'plnamespace': 0})
            titles += [x['title'] for x in d['query']['pages'][0].get('links', [])]
        if wr: evaluate(h, wr, {k: list(dict.fromkeys(titles)) for k in wr}, res)
        print('hubs', h, sum(bool(res[k]['hits']) for k in wr), '/', len(wr), flush=True)
    paren = {k: v for k, v in rows.items() if not res[k]['hits'] and lead(v[0]['text']).startswith('(')}
    rivals = {k: v for k, v in rows.items() if res[k]['hits'] and max(x[0] for x in res[k]['hits']) < 1}
    print('bracket rows', len(paren), 'content-only rows', len(rivals), flush=True)
    for k, (r, s) in [*paren.items(), *rivals.items()]:
        for h in pages.HOSTS.get(r['id'].rsplit('|', 1)[0], []):
            try:
                if k in paren: evaluate(h, {k: (r, s)}, {k: names(r['text'])}, res)
                for new in search(h, r, 20):
                    if new: evaluate(h, {k: (r, s)}, {k: new}, res)
            except (Exception, Refused) as e:
                if k in rivals: res[k]['errors'].append(f'{h}: {REFUSED.get(h) or type(e).__name__}'); res[k]['hits'] = []  # rivals unchecked: do not accept
    json.dump(res, open(state, 'w', encoding='utf-8'), ensure_ascii=False)
    print('more done; refused:', REFUSED)

def pick(r, hits, same_lead):
    """(hit, '') or (None, reason). Highest strength wins; two different titles that tie on one host are ambiguous."""
    best = max(h[0] for h in hits)
    top = [h for h in hits if h[0] > best - 0.03]
    for h in top:
        rivals = {x[2] for x in top if x[1] == h[1] and x[2] != h[2] and x[3] != h[3]}
        if not rivals: break
    else: return None, f'ambiguous: {" / ".join(sorted({x[2] for x in top})[:3])}'
    if h[0] < 1:  # accepted on content alone (lead has no name)
        if same_lead > 1: return None, f'name stripped and {same_lead} held rows have the identical lead'
        if len({x[2] for x in hits}) > 1: return None, f'ambiguous: {" / ".join(sorted({x[2] for x in hits})[:3])}'
    return h, ''

def why_none(r, e):
    if e['near']:
        st, h, title, why = max(e['near'], key=lambda x: x[0])
        return f'{why} (closest: {title} on {h})'
    if e['errors']: return 'request failed: ' + '; '.join(sorted(set(e['errors'])))
    if GALLERY.match(lead(r['text'])): return 'lead is image/gallery markup, no page passes the lead match'
    if not names(r['text']): return 'name stripped from the lead, search found no matching page'
    return 'no page by that name or text passes the lead match'

def apply(state):
    res = json.load(open(state, encoding='utf-8'))
    H = list(held()); assert all(f'{n}:{i}' in res for n, i, _, _ in H), 'find is not finished'
    same = collections.Counter(r['text'] for _, _, r, _ in H)
    chosen, report = {}, []
    for n, i, r, s in H:
        e = rescore(r, res[f'{n}:{i}'])
        hit, why = pick(r, e['hits'], same[r['text']]) if e['hits'] else (None, why_none(r, e))
        o = f'{J}/out/shard_{n}.out.jsonl'  # a url already judged (a logged SRCEDIT kept in out/) wins while it still passes
        u = jl(o)[i].get('u') if os.path.exists(o) else ''
        kept = next((h for h in e['hits'] if u and urllib.parse.unquote(u) == f'https://{h[1]}/wiki/' + h[2].replace(' ', '_')), None)
        hit = kept or hit
        if hit:
            _, h, title, T = hit
            chosen[n, i] = (r, s, title, u if kept else f'https://{h}/wiki/' + urllib.parse.quote(title.replace(' ', '_')), T)  # validate.py compares u exactly
        else: report.append({'shard': n, 'row': i, 'id': r['id'], 'reason': why, 'old': s['url']})
    urls = {c[3] for c in chosen.values()}; old = {}  # a url already cached keeps its cached text: pages.text() merges all caches
    for f in sorted(glob.glob(f'{J}/cache/*.pages.json.gz')):
        d = json.load(gzip.open(f, 'rt', encoding='utf-8'))
        for u in urls & d.keys():
            if d[u]: old.setdefault(u, set()).add(d[u])
    for k in list(chosen):
        r, s, title, u, T = chosen[k]
        if u in old and not all(pages.match(r['text'], x) for x in old[u]):
            report.append({'shard': k[0], 'row': k[1], 'id': r['id'], 'reason': f'url already cached with text that fails the lead match ({title})', 'old': s['url']}); del chosen[k]
        elif u in old: chosen[k] = (r, s, title, u, sorted(old[u])[-1])
    drop = {(x['shard'], x['row']) for x in report if x['old']}  # a wrong page is worse than none
    for n in sorted({n for n, _ in chosen} | {n for n, _ in drop}):
        p = f'{J}/batches/shard_{n}.src.jsonl'
        L = open(p, 'rb').read().split(b'\n'); P = cache_of(n); new = dict(P)
        for i, line in enumerate(L):
            if (n, i) in chosen: r, s, title, u, T = chosen[n, i]; new[u] = T
            elif (n, i) in drop: title = u = ''; r = {'id': json.loads(line)['id']}
            else: continue
            L[i] = json.dumps({'id': r['id'], 'title': title, 'url': u}, ensure_ascii=False).encode() + (b'\r' if line.endswith(b'\r') else b'')
        open(p, 'wb').write(b'\n'.join(L))
        if new != P:
            with open(f'{J}/cache/shard_{n}.pages.json.gz', 'wb') as f: f.write(gzip.compress(json.dumps(new, ensure_ascii=False).encode(), mtime=0))
    with open(f'{J}/{TSV}', 'w', encoding='utf-8', newline='\n') as f:
        f.write('shard\trow\told\tnew\n')
        for (n, i), c in sorted(chosen.items()): f.write(f'{n}\t{i}\t{c[1]["url"] or "(blank)"}\t{c[3]}\n')
        for x in report:
            if x['old']: f.write(f'{x["shard"]}\t{x["row"]}\t{x["old"]}\t(blank)\n')
    with open(f'{J}/UNRESOLVED_held_2026-12-24.tsv', 'w', encoding='utf-8', newline='\n') as f:
        f.write('shard\trow\tid\treason\n')
        for x in sorted(report, key=lambda x: (x['shard'], x['row'])): f.write(f'{x["shard"]}\t{x["row"]}\t{x["id"]}\t{x["reason"]}\n')
    print('resolved', len(chosen), 'unresolved', len(report))

if __name__ == '__main__': {'find': find, 'more': more, 'apply': apply}[sys.argv[1]](sys.argv[2])
