"""Write a noncanonical, append-only documentary V181 review, not a SQLite update."""
import argparse,collections,gzip,hashlib,io,json
from pathlib import Path
EXPECTED='b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae'
READY={
 'documented_formation_admission_separate':'documentary_formation_only',
 'propose_documentary_route_only':'documentary_formation_only',
 'documented_nonmembership_of_exact_external_scope_only':'documentary_distinct_etymon_only'}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(c,m):
 if not c:raise ValueError(m)
def j(d):return json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def out_gzip(path,rows):
 raw=''.join(j(x)+'\n' for x in rows).encode()
 buf=io.BytesIO()
 with gzip.GzipFile(fileobj=buf,mode="wb",mtime=0,compresslevel=9) as f:f.write(raw)
 pack=buf.getvalue()
 path.write_bytes(pack)
 return sha(pack)
def keyof(row):
 source=row.get('source') or row['slot']['source']
 return row['family'],row['census_key'],tuple(source)
def run(queue,inputs,dst):
 packed=queue.read_bytes()
 need(sha(packed)==EXPECTED,'wrong V181 baseline')
 q=[json.loads(line) for line in gzip.decompress(packed).splitlines()]
 by_id={keyof(row):row for row in q}
 need(len(by_id)==len(q)==551,'primary scope uniqueness')
 seen=set(); applied={}; hold={}
 for f in inputs:
  for x in json.loads(gzip.decompress(f.read_bytes())):
   id=keyof(x)
   need(id in by_id and id not in seen,'unknown or duplicate exact scope')
   seen.add(id)
   r=by_id[id]; z=r['slot']; gloss=x.get('glosses',x.get('source_gloss'))
   need(r['reference']==x['reference'] and z['glosses']==gloss,'exact scope gloss')
   need(not x.get('admission') and not x.get('canonical_changes') and not x.get('frequency_changed'),'forbidden admission or canonical mutation')
   urls=x.get('urls') or x.get('sources')
   need(urls and all(u.startswith('https://') for u in urls),'missing documentary links')
   s=x.get('status',x.get('suggested_disposition'))
   model=x.get('model',x.get('proposed_model'))
   if s not in READY:
    hold[id]=s
    continue
   need(z['status']=='undecided' and not z.get('holds'),'protected or determined scope')
   if READY[s]=='documentary_formation_only':
    need(isinstance(model,str) and model.startswith(f"stage643:model:{r['family'].split(':')[-1]}:{r['language']}:"),'invalid proposed model route')
   if READY[s]=='documentary_distinct_etymon_only':
    need(model is None,'unexpected admitted alternate model')
   applied[id]=dict(census_key=r['census_key'],source=z['source'],family=r['family'],language=r['language'],reference=r['reference'],source_gloss=gloss,
     evidence_status=READY[s],formation_model_reference=model,source_urls=urls,proof_summary=x.get('evidence') or x.get('route'),
     source_ready_input_sha256=sha(j(x).encode()),canonical_membership_changed=False,frequency_changed=False,ranking_changed=False,
     active_model_id_revalidated=False)
 remain=[r for r in q if keyof(r) not in applied]
 need(len(remain)+len(applied)==len(q) and hold.keys().isdisjoint(applied),'partition mismatch')
 dst.mkdir(exist_ok=False)
 psha=out_gzip(dst/'reviewed-proofs.jsonl.gz',[applied[keyof(r)] for r in q if keyof(r) in applied])
 rsha=out_gzip(dst/'documentary-remaining.jsonl.gz',remain)
 totals=collections.Counter((p['language'],p['evidence_status']) for p in applied.values())
 receipt=dict(canonical_changes=False,base_queue_sha256=EXPECTED,base_count=len(q),
     documentary_proofs_sha256=psha,documentary_remaining_sha256=rsha,
     review_count=len(applied),review_count_by_language_and_status=[dict(language=l,status=s,count=n) for (l,s),n in sorted(totals.items())],
     remaining_count=len(remain),remaining_by_language=dict(sorted(collections.Counter(r['language'] for r in remain).items())),
     explicit_holds_preserved=len(hold), input_sha256={f.name:sha(f.read_bytes()) for f in inputs})
 (dst/'receipt.json').write_text(j(receipt)+'\n')
 print(j(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--queue',type=Path,required=True)
 p.add_argument('--out',type=Path,required=True)
 p.add_argument('inputs',type=Path,nargs='+')
 a=p.parse_args()
 run(a.queue,a.inputs,a.out)
