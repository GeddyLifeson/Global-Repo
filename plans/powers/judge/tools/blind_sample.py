"""Print a random blind sample (150 rows, 60 beings with powers) to score by hand. Change the seed for each new check."""
import os,sys,random,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import flag_risk as F
random.seed(550031); A=[];B=[];C=collections.Counter()
rnd=random.random
for n,f,rows,P in F.shards():
    for i,d in enumerate(rows):
        u=d.get('u')
        if not u or not P.get(u): continue
        C['b%d'%d['b']]+=1; C['powers']+=len(d.get('p',[])); C['marked']+=len(d.get('rv',[])); C['being_with_power']+=bool(d['b']==1 and d['p'])
        # reservoir sampling: keeps memory low
        for L,k,ok in ((A,150,True),(B,60,d['b']==1 and bool(d['p']))):
            if not ok: continue
            key=rnd()
            if len(L)<k: L.append((key,n,i,d,F.sq(P[u])))
            else:
                j=min(range(k),key=lambda q:L[q][0])
                if key>L[j][0]: L[j]=(key,n,i,d,F.sq(P[u]))
print(dict(C))
print('######## ROWS')
for c,(_,n,i,d,t) in enumerate(A,1):
    v='other' if d['b']==0 else f"{d['k']} m{d['m']}" if d['b']==2 else 'BEING P='+'; '.join(f"{p['id']}:{p['m']}<{p['q'][:110]}>" for p in d['p'])+' T='+','.join(d['x'])
    print(f"#{c} {n}:{i} {d['t']} => {v}\n   {t[:900 if d['b']==1 else 230]}")
print('######## POWERS')
for c,(_,n,i,d,t) in enumerate(B,1):
    print(f"#{c} {n}:{i} {d['t']} | {t[:90]}")
    for p in d['p']:
        q=F.sq(p['q']); a=t.find(q); print(f"   {p['id']}:{p['m']}{' (marked)' if p['id'] in d.get('rv',[]) else ''} {t[max(0,a-130):a]}[[{q}]]{t[a+len(q):a+len(q)+70]}")
