import sqlite3,json,sys,hashlib,collections,math
from pathlib import Path
D,*receipts=map(Path,sys.argv[1:])
C=sqlite3.connect(D.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def near(a,b):return len(a)==len(b) and all(math.isclose(x,y,abs_tol=1e-10,rel_tol=0) for x,y in zip(a,b))
def sha(b):return hashlib.sha256(b).hexdigest()
labels=('D234','D235','D238'); keys=('legacy_model_frequency_disagreements','model_payload_holds','structural_payload_holds')
hold={tuple(r[:2]):s for p,s,k in zip(receipts,labels,keys) for r in json.loads(p.read_bytes())[k]}
out=[]; counters=collections.Counter()
bind=collections.defaultdict(list)
for model,lex,sc,s,fam,lang,w,a,b,t in C.execute('SELECT b.model_id,m.lexeme_id,m.id,m.sense_id,m.family,m.language,l.word,b.F_lower,b.F_upper,b.typed_frequency FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity l ON l.id=m.lexeme_id'):
 bind[model,lex].append((sc,s,fam,lang,w,a,b,bool(t)))
freq={i:(a,b,json.loads(p)) for i,a,b,p in C.execute('SELECT id,F_lower,F_upper,payload FROM ipm_lexeme')}
projs={t:{m:(json.loads(p),sha(p.encode())) for m,p in C.execute(f'SELECT model,payload FROM {t}')} for t in ('stage643_model_rank','stage643_working_rank')}
for m,fam,lang,p0 in C.execute('SELECT id,family,language,payload FROM model'):
 mobj=json.loads(p0)
 for r in mobj.get('candidates',[]):
  i=r['lexeme'];k=(m,i); v=bind.get(k,[]); f=freq.get(i); F=r['F']; T=r['exact_lexeme_frequency']
  if not v or not f:counters['archival_without_current_binding']+=1; continue
  new=list(f[:2]); typ=f[2]['typed_frequency']; counters['exact_model_candidate_live_binding']+=1
  if near(F,new) and T==typ:
   if k in hold:out.append(dict(stage=hold[k],model=m,lexeme=i,disposition='already_equal'))
   continue
  counters['stale_or_historical_difference']+=1
  expected=({s[0] for s in v},{s[1] for s in v},{(s[2],s[3],s[4],s[7]) for s in v})
  gate=({(v0[0],v0[1]) for v0 in v}==set(zip(r.get('scopes',[]),r.get('senses',[]),strict=True))) and expected==(set(r.get('scopes',[])),set(r.get('senses',[])),{(fam,lang,r['word'],typ)}) and all(near(s[5:7],new) for s in v)
  live=[]
  for t,P in projs.items():
   q=P.get(m)
   if q:
    candidates=[x for x in q[0]['documented_candidates'] if x['lexeme']==i]
    if len(candidates)==1 and candidates[0]['word']==r['word'] and candidates[0]['typed_frequency']==typ and near(candidates[0]['F'],new):live.append([t,q[1]])
  contained=new[0]>=F[0]-1e-10 and new[1]<=F[1]+1e-10
  counters['strictly_safe_targeted_candidate_mirror']+=gate and len(live)==2 and not f[2].get('conflicts') and contained and (not T or typ)
  if k not in hold:continue
  out.append(dict(stage=hold[k],model=m,lexeme=i,word=r['word'],scopes=r.get('scopes'),senses=r.get('senses'),old_F=F,new_F=new,old_typed=T,new_typed=typ,model_payload_sha256=sha(p0.encode()),exact_model_binding_identity=gate,both_projection_pins=live,monotone_interval=contained,no_conflicts=not f[2].get('conflicts'),safe_mirror_only=bool(gate and len(live)==2 and not f[2].get('conflicts') and contained and (not T or typ)),legacy_has_working=mobj.get('working_representative') is not None,legacy_evidence_fields=list(mobj)))
missing=set(hold)-{(r['model'],r['lexeme']) for r in out};print(json.dumps(dict(counts=counters,holds=out,missing=sorted(missing),input_receipt_hashes={p.name+':'+s:sha(p.read_bytes()) for p,s in zip(receipts,labels)}),ensure_ascii=False,indent=2,sort_keys=True))
