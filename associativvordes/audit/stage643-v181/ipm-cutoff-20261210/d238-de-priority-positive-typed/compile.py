"""Combine independent exact D237 scope qualifiers with authenticated dlex-db typed rows."""
import argparse,collections,hashlib,json,math,sqlite3
from decimal import Decimal as D, ROUND_FLOOR
from pathlib import Path
C='de/dlexdb.lemma.cleaned_ipm6.json'
DEN=122322977
DICT='3017cbe687bba0ae813d7cfb60e61280903215e81a902d5d5a1fb083cdb47818'
APPROVED='250342bb0f61447f955253ae2d7941c6507c0bbd81d449ff3f08e49ffc701cd4'
OUT=('stage643_model_rank','stage643_working_rank')
POOL='stage643_current_recorded_pool'
SCOPE={
 'Uniform':{'tags':{'nn'},'surfaces':{'Uniform','Uniformen','Uniforms'}},
 'Interdependenz':{'tags':{'nn'},'surfaces':{'Interdependenz','Interdependenzen'}},
 'heterodox':{'tags':{'adja','adjd'},'surfaces':{'heterodox','heterodoxe','heterodoxem','heterodoxen','heterodoxer','heterodoxes'}}
}
N={'Uniform':245,'Interdependenz':175,'heterodox':66}
def ck(c,m):
 if not c:raise ValueError(m)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def J(z):return json.dumps(z,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def freq(cfg,src):
 weights={'normative':.3,'subtitles':.3,'web':.3,'mixed':.1};g=collections.defaultdict(list)
 for k,v in sorted(src.items()):g[cfg[k]].append(v)
 total=math.fsum(weights[k] for k in g)
 bag={}
 for k,vv in sorted(g.items()):
  w=weights[k]/total
  m=[None if any(v[j] is None for v in vv) else math.fsum(v[j] for v in vv)/len(vv) for j in (0,1)]
  f=[100. if v is None else min(100.,100.*math.log10(1+v)/math.log10(301)) for v in m]
  bag[k]=dict(mean_IPM=m,F=f,weight=w)
 return [min(100.,math.fsum(x['weight']*x['F'][j] for x in bag.values())) for j in (0,1)],bag
def compile(base,selector,dict_p,lem,pos):
 a,b,q=map(lambda p:json.loads(p.read_bytes()),(lem,pos,dict_p))
 ck(sha(dict_p)==DICT and a['selector_sha256']==sha(selector)==b['selector_sha256'],'independent selector pins')
 ck(a['sha256']=='62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2' and a['rows']==1818746,'full source lemma preimage')
 ck(b['sha256']=='af283aec1c8c7e2953e4db389d014dfd438211ed7216bd8cfb58ad6b547fae37' and b['bytes']==4582863509 and b['rows']==2732349 and b['crc32']=='0x4a166c25','full source POS preimage')
 db=sqlite3.connect(base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 ck(db.execute('select sha256 from ipm_source where id=?',(C,)).fetchone()==(APPROVED,),'approved list source pin')
 cfg=dict(db.execute("select id,category from ipm_source where language='de'"))
 out=[];held=[]
 for s in q['ready']:
  w=s['word'];i=s['id']
  if w not in SCOPE:continue
  limit=SCOPE[w]; raw=b['records'].get(w,[]); lemr=a['records'].get(w)
  ck(s['exact_source_head']==w and len(s['scopes'])==1,'one exact named use')
  if not raw or not lemr:held.append([i,w,'literal_native_attestation_not_confirmed']);continue
  if len({r[0] for r in raw})!=len(raw) or any(r[3]<=0 or abs(float(r[4])-r[3]*1e6/DEN)>1e-6 for r in raw) or sum(r[3] for r in raw)!=lemr['count']:
   held.append([i,w,'POS strata do not reproduce the original exact lemma mass']);continue
  rr=[x for x in raw if x[1] in limit['surfaces'] and x[2] in limit['tags']]
  count=sum(r[3] for r in rr)
  if not count:held.append([i,w,'no limited positive exact native typed observations']);continue
  pl=float((D(count)*1_000_000/D(DEN)).quantize(D('.000001'),rounding=ROUND_FLOOR))
  d=s['scopes'][0];m=d['model'];scope=d['scope'];sense=d['sense']
  p,=db.execute('select payload from membership where id=? and sense_id=? and lexeme_id=?',(scope,sense,i)).fetchone()
  ck(hashlib.sha256(p.encode()).hexdigest()==d['payload_sha256'],'exact archive member unchanged')
  o=db.execute('select F_lower,F_upper,typed_frequency from binding where membership_id=? and model_id=?',(scope,m)).fetchone();ck(o and o[-1]==0,'exact binding untyped')
  sb={sid:[l,h] for sid,l,h in db.execute('select source_id,ipm_lower,ipm_upper from ipm_lexeme_source where lexeme_id=?',(i,))}
  l,h=sb[C]
  if l!=0 or not h or not 0<pl<=h:held.append([i,w,'does not narrow current approved source interval']);continue
  of,ca=freq(cfg,sb);ck(all(abs(a-b)<1e-10 for a,b in zip(of,o)),'current F replay')
  sa={**sb,C:[pl,h]};nf,na=freq(cfg,sa)
  ck(nf[0]>of[0] and abs(nf[1]-of[1])<1e-10,'narrow lower only')
  ranks={}
  for t in OUT:
   r,=db.execute(f'SELECT payload FROM {t} WHERE model=?',(m,)).fetchone()
   p,=db.execute(f'SELECT payload FROM {POOL} WHERE rank_table=? AND model=?',(t,m)).fetchone()
   ap,=db.execute("select payload from stage643_original_cap_model_disposition where rank_table=? and model=?",(t,m)).fetchone()
   a0,b0,g=map(json.loads,(r,p,ap))
   ck(not a0['global_certified'] and not b0['global_certified'] and not a0['coverage_complete'] and not b0['coverage_complete'],'pagination scope vs overall index')
   live={x['lexeme'] for x in a0['documented_candidates']}
   old={x['lexeme'] for x in g['documented_candidates']}
   if live!=old or b0['recorded_competitors']!=g['recorded_competitors']:
    archival_exact=False
   else:archival_exact=not a0['new_or_changed_model_competitor_coverage_requires_recheck'] and not g['coverage_recheck_required']
   alt=max((x['F'][1] for x in a0['documented_candidates'] if x['lexeme']!=i),default=0)
   ext=max((x[-1] for x in b0['unbounded_or_overlapping_recorded_competitors']),default=0)
   ranks[t]=dict(rank_sha256=hashlib.sha256(r.encode()).hexdigest(),pool_sha256=hashlib.sha256(p.encode()).hexdigest(),
    archive_sha256=hashlib.sha256(ap.encode()).hexdigest(),archive_roster_matched=archival_exact,comparison_max_documented_upper=alt,comparison_max_recorded_upper=ext,
    strict_scoped_certification_possible=archival_exact and nf[0]>max(ext,alt) and b0['strict_recorded_representative'] is None)
  out.append(dict(id=i,word=w,scope=scope,sense=sense,model=m,source=C,accepted_count=count,min_count=N[w],
    positive_only_whole_native_lexical=True,sense_point=False,source_interval=sa[C],old_source=sb,source_after=sa,
    old_F=of,F=nf,categories=na,raw_lemma=lemr,all_original_typed_rows=raw,accepted_rows=rr,
    dictionary_authority=s,ranks=ranks))
 ck(len(out)+len(held)==3,'disposition of three exact candidates')
 return dict(records=sorted(out,key=lambda r:r['word']),held=held,source_pins=dict(approved=APPROVED,lemma=a['sha256'],typed=b['sha256'],qualifiers=DICT,
    selector=sha(selector),lemma_extract=sha(lem),typed_extract=sha(pos)),coverage_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','selector','qualifiers','lemma','typed'):p.add_argument(k,type=Path)
 a=p.parse_args()
 print(J(compile(a.base,a.selector,a.qualifiers,a.lemma,a.typed)))
