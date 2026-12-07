#!/usr/bin/env python3
"""Read-only closure of recorded competitor queues, not global family certification."""
import argparse,collections,json,math,sqlite3,unicodedata
from pathlib import Path
from full_scan import canon,sha,gzwrite,scan_source,recalc,check
from resolve_head_ipm import require
PIN='e70392d1ec9e36fecada4ebe255df354d5eb798d38ed9748a2c706945231fd10'
TABLES=('stage643_model_rank','stage643_working_rank')
def key(s):return unicodedata.normalize('NFC',s.strip().lower())
def cap(w,o):
 rows=o['exact_rows']+o['variant_rows']
 if any(key(x[1])==key(w) for x in rows):
  require(len({x[0] for x in rows})==len(rows),'duplicated source rank');return math.fsum(x[2] for x in rows)
 return o['IPM'][1]
def strictly_above(low,uppers):return all(low>u for u in uppers)
def classify(r,external,internal):
 w=r['documented_representative'];p=r['possible_documented_representatives'];old=r['strict_representative_within_documented_and_recorded_residual_pool'];pool={x['lexeme']:x['F'] for x in r['documented_candidates']}
 q=[]
 for name,u in r['open_external_competitors']:
  x=external[r['language'],name.split('\t',1)[0]];q.append(['external',name,u,min(u,x['F_upper'])])
 for scope,u in r['open_internal_competitors']:
  x=internal.get(scope);q.append(['internal',scope,u,min(u,x) if x is not None else u])
 for kind,ref,u in r['open_prior_competitors']:q.append(['prior:'+kind,ref,u,u])
 floor=pool[w][0] if w else max((v[0] for v in pool.values()),default=0)
 holds=[x for x in q if x[-1]>=floor]
 status='no_confirmed_candidate' if not p else 'documented_intervals_overlap' if not w else 'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck'] else 'recorded_competitor_not_strictly_bounded' if holds else 'unique_in_documented_and_current_recorded_pool'
 return {'model':r['model'],'family':r['family'],'language':r['language'],'documented_representative':w,'possible_documented_representatives':p,'representative_F_lower':floor if w else None,'prior_strict_representative':old,'status':status,'strict_recorded_representative':w if status=='unique_in_documented_and_current_recorded_pool' else None,'recorded_competitors':q,'unbounded_or_overlapping_recorded_competitors':holds,'coverage_complete':False,'global_certified':False}
def run(base,raw,out):
 require(sha(base)==PIN,'input lock');out.mkdir(exist_ok=False);c=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);cfg={i:json.loads(p)['lock'] for i,p in c.execute('select id,payload from ipm_source order by id')};words=collections.defaultdict(set);ranks={}
 for tab in TABLES:
  ranks[tab]=[json.loads(p) for p, in c.execute('select payload from '+tab+' order by model')]
  for r in ranks[tab]:
   for name,u in r['open_external_competitors']:words[r['language']].add(name.split('\t',1)[0])
 bylang=collections.defaultdict(dict);scans={};source_rows=0
 for s,v in cfg.items():
  l=v['language'];bylang[l][s]=v;scans[s]=scan_source(v,raw/s,words[l]);source_rows+=v['records'];print('verified',s,v['records'],flush=True)
 require(len(cfg)==23 and source_rows==8250110,'source roster')
 ex={}
 for l,ws in sorted(words.items()):
  for w in sorted(ws):
   obs={s:scans[s][w] for s in bylang[l]};ipm={s:[0,cap(w,o)] for s,o in obs.items()};f,_=recalc(bylang[l],ipm);ex[l,w]={'language':l,'word':w,'IPM':ipm,'F_upper':f[1],'observations':obs}
 internal={scope:u for scope,u in c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id')}
 results={};statuses={}
 for tab,rs in ranks.items():
  rr=[classify(r,ex,internal) for r in rs];results[tab]=rr;stats=collections.Counter(x['status'] for x in rr);stats['prior_certificate_not_reproduced']=sum(bool(x['prior_strict_representative']) and not x['strict_recorded_representative'] for x in rr);stats['new_current_recorded_certificate']=sum(bool(x['strict_recorded_representative']) and not x['prior_strict_representative'] for x in rr);statuses[tab]=dict(stats);gzwrite(out/(tab+'.jsonl.gz'),rr)
 gzwrite(out/'external-spelling-bounds.jsonl.gz',(x for _,x in sorted(ex.items())));c.close();require(sha(base)==PIN,'input changed');r={'schema':'stage643-current-recorded-pool-recheck/1','input_index_sha256':PIN,'source_count':len(cfg),'source_rows':source_rows,'distinct_external_spellings':len(ex),'statuses':statuses,'source_locks':{s:v['sha256'] for s,v in cfg.items()},'global_certified':0,'stage_completed':False,'production_changed':False,'output_hashes':{p.name:sha(p) for p in sorted(out.iterdir())}};(out/'receipt.json').write_text(canon(r)+'\n');return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.raw,a.out)))
