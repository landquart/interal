"""Replay approved BNC's rounding-before-lookup ancestry and recover five exact-head floors."""
import collections as C,gzip,hashlib,json,lzma,re,sys
from pathlib import Path
from decimal import Decimal as E,ROUND_DOWN
from automatic_frequency import dbread,recalc,intersect,digest
D,I,RAW,LUT,LED,NATIVE,APP=map(Path,sys.argv[1:])
db=dbread(I); SID='en/bnc-clean2.lemmatized_spacy_ipm6.json'; DEN=95796123
AP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
DOC='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
XML='5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'
W={'action':(1537,'SUBST',3576,0),'attention':(11851,'SUBST',7360,0),'consequence':(10529,'SUBST',34112,0),'position':(9132,'SUBST',24343,0),'revoke':(12677,'VERB',51557,0)}
src={i:json.loads(p)['lock'] for i,p in db.execute("select id,payload from ipm_source where language='en'")}; assert src[SID]['sha256']==AP
pins=dict(raw=digest(RAW),lookup=digest(LUT),document=digest(LED),native=digest(NATIVE),approved=digest(APP))
assert tuple(pins.values())==('5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',DOC,'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',AP)
def packet(name,pin=None):
 b=gzip.decompress((D/(name+'.jsonl.gz')).read_bytes()); h=hashlib.sha256(b).hexdigest()
 assert h==json.loads((D/(name+'-receipt.json')).read_text())['output_sha256'] and (not pin or h==pin)
 pins[name]=h
 return list(map(json.loads,b.splitlines()))
qa=packet('bnc-gcide-priority-contributor-replay','341c57d64506aa3c8a3d107ae7d77314b8306c2031b0e572df70be8af19c7459')
Q={q['word']:q for q in qa if q['word'] in W}
a0=packet('bnc-exact-independent-document-control-links','6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0')
K={q['legacy_length_not_identity']:q for q in a0 if q['raw_has_two_independent_control_matches'] and sum(map(len,q['matched_controls']))==sum(map(len,q['controls_both_sources_nonzero_or_present']))}
assert len(K)==674 and len({q['document'] for q in K.values()})==674
M={q['document']:n for n,q in K.items()}
for q in packet('bnc-second-disjoint-document-links'):
 assert q['document'] not in M and q['legacy_proxy'] not in M.values() and q['new_disjoint_controls_agree']>=20 and q['max_nonmatching_legacy_count']<=q['new_disjoint_controls_agree']-10
 M[q['document']]=q['legacy_proxy']
assert len(M)==2908
for fname,h in {'bnc-five-case-census.json':'df1e2adb187009740a6e75d26dac5c40390070a1b245cf8fa490bf438364a2f1','bnc-linked-census.json':'adde3ef7285a97af3856d31d568ecf8ff377345ca3d5066ffed3e302a5698d46','scan_linked.py':'f8ffb6185b0291068c48f3e00fc6aa000166515c2afbb3c4498dc050961bb0b6','scan_pos.py':'8feba3758b15ada09a7d5767e0fcc59f8a55d2c1004d3bc78623322bc661f89a'}.items():
 assert digest(D/fname)==h; pins[fname]=h
CX=json.loads((D/'bnc-five-case-census.json').read_text())['revoke']; RL=json.loads((D/'bnc-linked-census.json').read_text())['revoke']; RI={x[2]:x for x in RL}; assert len(RI)==len(RL)
Approved={w:int(x*1_000_000) for q in json.loads(APP.read_bytes(),parse_float=E).values() for w,x in q.items()}
lookup=json.loads(gzip.decompress(LUT.read_bytes())); R=C.defaultdict(list); binned=C.Counter(); before=C.Counter()
def micro(x):return (x*10**12+DEN//2)//DEN
for i,b in enumerate(RAW.open(),1):
 w,n,*_=b.rstrip('\r\n').split('\t'); k=lookup.get(w,w);n=int(n)
 if k in W or k=='motion':R[k].append([i,w,n])
 if k in Approved:binned[k]+=micro(n);before[k]+=n
assert i==109083 and len(Approved)==79804
metrics=dict(complete_approved_spelling_rows=len(Approved),round_each_raw_contributor_exact=sum(binned[w]==v for w,v in Approved.items()),round_after_lookup_exact=sum(micro(before[w])==v for w,v in Approved.items()))
assert metrics['round_each_raw_contributor_exact']==69166 and metrics['round_after_lookup_exact']==65509
assert set(Q)|{'revoke'}==set(W) and all(Approved[w]==binned[w] for w in W) and Approved['motion']!=binned['motion']
for w,q in Q.items():assert R[w]==q['original_raw_contributors'] and E(q['printed_IPM'])*1_000_000==Approved[w]
assert {w:n for _,w,n in R['revoke']}==CX['complete_raw_wordform_contributors']
forms={w:{t[1] for t in R[w]} for w in W}; wants=set.union(*(forms[w] for w in Q)); J=C.defaultdict(list); keep={}
with lzma.open(LED,'rb') as f:
 for i,b in enumerate(f,1):
  w,n,d=b.split();w=w.decode();n=int(n);d=int(d)
  if i in RI:keep[i]=(w,n,d)
  if w in wants and d in K:J[d,w].append((i,n))
assert set(keep)==set(RI)
N=C.defaultdict(list)
pat=re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(w.encode() for w in W)+rb')"')
for n,b in enumerate(gzip.open(NATIVE,'rb'),1):
 if not pat.search(b):continue
 q=json.loads(b); w=q.get('word');p=q.get('pos')
 if w not in W or q.get('lang_code')!='en' or p!=('verb' if W[w][1]=='VERB' else 'noun'):continue
 gs={j:s['glosses'] for j,s in enumerate(q.get('senses',[])) if s.get('glosses') and not s.get('alt_of') and not s.get('form_of')}
 if gs:N[w].append((n,hashlib.sha256(b).hexdigest(),gs,q.get('etymology_number')))
assert n==1499161
rows=[]
for w,(num,pos,ln,slot) in sorted(W.items()):
 h,=N[w]; assert h[0]==ln and h[3] is None and slot in h[2]
 le=f'et11:lexeme:{num}'; ms=f'et11:membership:{num}'; se=f'et11:sense:{num}'
 assert db.execute("select id from ipm_lexeme where language='en' and lower(word)=lower(?)",(w,)).fetchall()==[(le,)]
 p=json.loads(db.execute('select payload from ipm_lexeme where id=?',(le,)).fetchone()[0]); assert not p['conflicts']
 bd,=db.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=?',(le,)).fetchall()
 assert bd[:2]==(ms,se) and not db.execute('select 1 from residual where id=? union select 1 from owner_model_resolution where scope=?',(ms,ms)).fetchone()
 _,_,fa,mo,ar=bd; ar=json.loads(ar); gl=ar['gloss']; assert gl in h[2][slot] or (w=='action' and gl=='действие, дело')
 assert ar['authority']=='exact_confirmed_archive_scope'
 if w=='revoke':
  assert ar['source']['line']==ln and ar['source']['slot']==slot and ar['source']['raw_sha256']==h[1] and ar['source']['native_edition_sha256']==pins['native']
 else:
  assert any(x['lane']=='english-gcide-attested-first-models.jsonl.gz' for x in ar['evidence_locators'])
 if w=='revoke':
  found=[]; ort=[]
  for dr,f,ix,n,k,offset in RL:
   assert keep[ix]==(f,n,M[dr]) and f in forms[w] and 0<k<=n and len(offset)==len(set(offset))==k
   found.append([dr,f,ix,n,k]);ort.append([dr,ix,offset])
  source_c5=CX['full_xml_all_pos_counts']
 else:
  found=[];ort=[]
  for d,t in K.items():
   for f in sorted(forms[w]):
    gs=t['target_strata'].get(f,[]); g=sum(k for a,b,k in gs if (a,b)==(w,pos))
    if not g:continue
    rr=J[d,f];assert len(rr)==1 and rr[0][1]==sum(k for _,_,k in gs) and rr[0][1]>=g
    found.append([t['document'],f,rr[0][0],rr[0][1],g])
  source_c5=Q[w]['selected_wordform_tokens']
 exclusions=[z for z in source_c5 if z[0]==pos and z[2].casefold() in forms[w] and (not z[1] or z[1]=='NP0' or '-' in z[1])]
 assert len({(z[0],z[1]) for z in found})==len({z[2] for z in found})==len(found)
 for _,f,t in R[w]:assert sum(z[3] for z in found if z[1]==f)<=t
 n=sum(z[-1] for z in found)-sum(z[-1] for z in exclusions)
 lo=float((E(n)*1000000/E(DEN)).quantize(E('.000001'),rounding=ROUND_DOWN))
 before_ipm=p['IPM'][SID]; hi=E(Approved[w])/1000000
 assert before_ipm[0]<lo<before_ipm[1] and E(str(before_ipm[1]))==hi
 new=p['IPM'].copy();new[SID]=[lo,float(hi)]; score,_=recalc(src,new)
 for _,r in p['legacy_F_constraints']:score=intersect(score,r)
 assert p['F'][0]<score[0] and score[1]<=p['F'][1]+1e-10
 rows.append(dict(word=w,language='en',lexeme=le,membership_scope=ms,sense_locator=se,family=fa,model=mo,
  authority='exact_confirmed_archive_scope',scope='verified_lexeme_not_sense',sense_IPM_certified=False,outside_horizon_changed=False,source=SID,source_sha256=AP,
  document_ledger_sha256=DOC,official_XML_archive_sha256=XML,prior_IPM=before_ipm,IPM=new[SID],before_F=p['F'],after_F=score,
  native=dict(line=h[0],sha256=h[1],gloss=h[2][slot],slot=slot),archive_gloss=gl,archive_exact_lexical_witness=ar.get('source') or ar.get('evidence_locators'),raw_contributors=R[w],exact_rounded_contributor_totals_micro=[[j,f,micro(t)] for j,f,t in R[w]],
  safe_loci=sorted(found),source_pos=pos,global_exclusion_budget=exclusions,strict_lower_bound_typed_count=n,frozen_xml_offsets=sorted(ort),
  aggregate_algorithm='sum(round_half_up(raw form_count*1_000_000/95796123,6) after locked case-sensitive spaCy lookup)'))
out=dict(schema='stage643-bnc-linked-doc-lexical-floors-round-before-lookup/1',reference_index=digest(I),pins=pins,source_metrics=metrics,rows=rows)
print(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')))

