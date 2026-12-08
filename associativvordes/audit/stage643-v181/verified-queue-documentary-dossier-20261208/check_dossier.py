"""Validate post-recovery documentary candidates without writing the primary index."""
import argparse, collections, gzip, hashlib, json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('queue',type=Path)
p.add_argument('overlap',type=Path)
p.add_argument('inputs',type=Path,nargs='+')
a=p.parse_args()
H=lambda b:hashlib.sha256(b).hexdigest()
sha='b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae'
need=lambda x,m: None if x else (_ for _ in ()).throw(ValueError(m))
need(H(a.queue.read_bytes())==sha,'wrong primary queue')
q=[json.loads(l) for l in gzip.open(a.queue,'rt')]
def ident(x):
 return x['family'],x['census_key'],tuple(x.get('source') or x['slot']['source'])
index={ident(x):x for x in q}
need(len(index)==len(q)==551,'primary scope uniqueness')
cross=json.loads(a.overlap.read_text())
need(cross['primary_exact_count']==551 and not cross['errors'] and cross['conditional_unique_exact_keys']==0 and cross['archive_previous_exact_positives_still_present']==0,'recovery/overlap audit incomplete')
out=[]; seen=set();counts=collections.Counter()
for f in a.inputs:
 src=f.read_bytes()
 if f.suffix=='.gz':src=gzip.decompress(src)
 for x in json.loads(src):
  k=ident(x); need(k in index and k not in seen,'missing or duplicated scope')
  r=index[k]; seen.add(k)
  need(r['reference']==x['reference'] and r['slot']['glosses']==x.get('glosses',x.get('source_gloss')),'frozen exact gloss mismatch')
  need(r['slot']['status']=='undecided' and not r['slot'].get('holds') and not x.get('admission') and not x.get('canonical_changes') and not x.get('frequency_changed'),'invalid mutation or held source')
  urls=x.get('urls') or x.get('sources')
  need(urls and all(isinstance(u,str) and u.startswith('https://') for u in urls),'missing documentary links')
  proposed=x.get('model',x.get('proposed_model'))
  s=x.get('status',x.get('suggested_disposition'))
  if s in ('propose_documentary_route_only','documented_formation_admission_separate'):
   need(proposed and proposed.startswith('stage643:model:'+r['family'].split(':')[-1]+':'+r['language']+':'),'unexpected destination model')
  counts[(r['language'],s)]+=1
  out.append(dict(language=r['language'],census_key=x['census_key'],source=x['source'],
      reference=r['reference'],status=s,proposed_model=proposed))
out.sort(key=lambda r:(r['language'],r['census_key'],r['source'][2],str(r['source'][-1])))
print(json.dumps(dict(queue_sha256=sha,exact_primary_scopes=len(index),cross_lane_sources_verified=cross['sources_audited'],cross_lane_exact_scope_matches=0,
    dispositions=[dict(language=l,status=s,count=n) for (l,s),n in sorted(counts.items())],
    input_sha256={f.name:H(f.read_bytes()) for f in a.inputs},candidate_count=len(out),state='documentary_dossier_no_database_mutation',primary_scope_count_after=len(index),rows=out),sort_keys=True,ensure_ascii=False))
