"""Prioritize typed original corpus evidence without treating optimistic bounds as observed."""
from pathlib import Path
import math,collections,sqlite3,json,sys
D=sqlite3.connect(Path(sys.argv[1]).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
s=json.loads(Path(sys.argv[2]).read_bytes());lem=json.loads(Path(sys.argv[3]).read_bytes())['records']
SRC='de/dlexdb.lemma.cleaned_ipm6.json'; W=dict(normative=.3,subtitles=.3,web=.3,mixed=.1)
def F(cfg,src):
 g=collections.defaultdict(list)
 for k,v in src.items():g[cfg[k]].append(v)
 return sum(W[k]/sum(W[a] for a in g)*min(100,100*math.log1p(sum(v)/len(v))/math.log(301)) for k,v in g.items())
cfg=dict(D.execute("select id,category from ipm_source where language='de'"))
R={m:json.loads(p) for m,p in D.execute("select model,payload from stage643_working_rank where model like '%:de:%'")}
Q={m:json.loads(p) for m,p in D.execute("select model,payload from stage643_current_recorded_pool where rank_table='stage643_working_rank' and json_extract(payload,'$.language')='de'")}
out=[]
for z in s['records']:
 i,w=z['id'],z['word']
 if w not in lem or not lem[w]['count']:continue
 src=dict((j,v) for j,v in D.execute('select source_id,ipm_lower from ipm_lexeme_source where lexeme_id=?',(i,)))
 old=F(cfg,src);src[SRC]=min(z['upper'],lem[w]['count']*1000000/122322977)
 bound=F(cfg,src)
 if bound<=old:continue
 for m in z['model_scopes']:
  mr=R[m['model']]; q=Q[m['model']]
  altmax=max((x['F'][1] for x in mr['documented_candidates'] if x['lexeme']!=i),default=0)
  ext=max((x[-1] for x in q['unbounded_or_overlapping_recorded_competitors']),default=0)
  if q['strict_recorded_representative']:kind='already_scoped_representative'
  elif bound<=altmax:kind='lexical_only_documented_overlap'
  elif q['status']=='coverage_recheck_required' or mr['new_or_changed_model_competitor_coverage_requires_recheck']:kind='potential_coverage_recheck'
  elif ext>=bound:kind='potential_documented_only'
  else:kind='potential_scoped_competitor_resolution'
  out.append(dict(i=i,word=w,model=m['model'],source_count_all_POS=lem[w]['count'],source_count_cannot_assume_typed=True,optimistic_F=bound,live_other_doc_upper=altmax,live_recorded_eff_upper=ext,kind=kind))
print(json.dumps(dict(records=sorted(out,key=lambda a:(a['kind'],-a['optimistic_F'],a['i'],a['model'])),classes=dict(collections.Counter(x['kind'] for x in out))),ensure_ascii=False,sort_keys=True,separators=(',',':')))
