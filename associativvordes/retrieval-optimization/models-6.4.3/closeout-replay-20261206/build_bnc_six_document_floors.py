"""Recompute six conservative linked-document BNC lexical floors from pinned raw inputs."""
import gzip, hashlib, sys, json, collections as C, lzma
from pathlib import Path
from automatic_frequency import dbread,recalc,intersect,digest
from replay_bnc_spacy_lookups import round_ipm
from decimal import Decimal as E,ROUND_DOWN
D,I0,raw,lk,docs,nf=map(Path,sys.argv[1:]); a=dbread(I0)
W=dict(question=('SUBST',24591),local=('ADJ',17192),station=('SUBST',28080),tradition=('SUBST',46627),extension=('SUBST',34547),intention=('SUBST',46969))
SID='en/bnc-clean2.lemmatized_spacy_ipm6.json'; XML='5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'
AP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
pins={'bnc-gcide-priority-contributor-replay':'341c57d64506aa3c8a3d107ae7d77314b8306c2031b0e572df70be8af19c7459','bnc-exact-independent-document-control-links':'6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0'}
def pkt(k):
    b=gzip.decompress((D/(k+'.jsonl.gz')).read_bytes())
    assert hashlib.sha256(b).hexdigest()==json.loads((D/(k+'-receipt.json')).read_text())['output_sha256']==pins[k]
    return list(map(json.loads,b.splitlines()))
Q={q['word']:q for q in pkt(next(iter(pins))) if q['word'] in W}; assert set(Q)==set(W)
Z=pkt(list(pins)[1]); K={q['legacy_length_not_identity']:q for q in Z if q['raw_has_two_independent_control_matches'] and sum(map(len,q['matched_controls']))==sum(map(len,q['controls_both_sources_nonzero_or_present']))}
assert len(K)==674 and len({q['document'] for q in K.values()})==674
hashes=[digest(k) for k in (raw,lk,docs,nf)]
assert hashes==['5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05','c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040','4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99']
L=json.loads(gzip.decompress(lk.read_bytes())); R=C.defaultdict(list)
for i,t in enumerate(raw.open(),1):
    w,n,*_=t.rstrip().split('\t'); k=L.get(w,w)
    if k in W:R[k].append([i,w,int(n)])
forms={w:{t[1] for t in R[w]} for w in W}; want=set.union(*forms.values()); J=C.defaultdict(list)
for n,b in enumerate(lzma.open(docs),1):
    f,c,d=b.split(); f=f.decode(); d=int(d)
    if f in want and d in K:J[d,f].append((n,int(c)))
N={}; lookup={v[1]:k for k,v in W.items()}
for n,b in enumerate(gzip.open(nf,'rb'),1):
    if n in lookup:
        w=lookup[n]; q=json.loads(b); assert (q['word'],q['lang_code'],q['pos'])==(w,'en','noun' if W[w][0]=='SUBST' else 'adj')
        N[w]={'line':n,'sha256':hashlib.sha256(b).hexdigest(),'gloss':q['senses'][0]['glosses']}
    if n==max(lookup):break
sources={i:json.loads(p)['lock'] for i,p in a.execute("select id,payload from ipm_source where language='en'")}; assert sources[SID]['sha256']==AP
out=[]
for w,(pos,_) in sorted(W.items()):
    q=Q[w]; total=E(q['printed_IPM']); assert R[w]==q['original_raw_contributors'] and round_ipm(sum(s[-1] for s in R[w]))==total
    matches=a.execute("select id,payload from ipm_lexeme where language='en' and lower(word)=lower(?)",(w,)).fetchall(); assert len(matches)==1
    le,v=matches[0]; v=json.loads(v); assert not v['conflicts']
    rows=a.execute("select m.id,m.sense_id,m.family,b.model_id,m.payload from membership m join binding b on m.id=b.membership_id where m.lexeme_id=?",(le,)).fetchall(); assert len(rows)==1
    ms,se,fa,mo,ar=rows[0]; assert not a.execute('select 1 from residual where id=?',(ms,)).fetchone(); assert E(str(v['IPM'][SID][1]))==total
    found=[]
    for d,h in K.items():
        for f in sorted(forms[w]):
            s=h['target_strata'].get(f,[]); k=sum(n for x,y,n in s if (x,y)==(w,pos))
            if not k:continue
            rr=J[d,f]; assert len(rr)==1 and rr[0][1]==sum(t[-1] for t in s) and rr[0][1]>=k
            found.append([h['document'],f,rr[0][0],rr[0][1],k])
    exclusions=[z for z in q['selected_wordform_tokens'] if z[0]==pos and z[2].casefold() in forms[w] and (not z[1] or z[1]=='NP0' or '-' in z[1])]
    assert len({(f[0],f[1]) for f in found})==len({f[2] for f in found})==len(found)
    for _,f,k in R[w]:assert sum(t[3] for t in found if t[1]==f)<=k
    confirmed=sum(t[-1] for t in found)-sum(t[-1] for t in exclusions)
    lo=float((E(confirmed)*1000000/E(95796123)).quantize(E('.000001'),rounding=ROUND_DOWN))
    before=v['IPM'][SID]; assert before[0]<lo<before[1]
    new=v['IPM'].copy(); new[SID]=[lo,before[1]]; F,_=recalc(sources,new)
    for _,r in v['legacy_F_constraints']:F=intersect(F,r)
    out.append(dict(word=w,language='en',lexeme=le,membership_scope=ms,sense_locator=se,family=fa,model=mo,scope='verified_lexeme_not_sense',sense_IPM_certified=False,outside_horizon_changed=False,source=SID,source_sha256=AP,document_ledger_sha256=hashes[2],official_XML_archive_sha256=XML,prior_IPM=before,IPM=new[SID],before_F=v['F'],after_F=F,native=N[w],archive_gloss=json.loads(ar)['gloss'],raw_contributors=R[w],safe_loci=sorted(found),source_pos=pos,global_exclusion_budget=exclusions,strict_lower_bound_typed_count=confirmed))
assert [r['strict_lower_bound_typed_count'] for r in out]==[259,233,2139,2472,588,423]
print(json.dumps(dict(schema='stage643-bnc-linked-doc-lexical-floors/1',reference_index=digest(I0),pins=pins,source_hashes=hashes,rows=out),sort_keys=True,ensure_ascii=False))
