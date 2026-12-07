#!/usr/bin/env python3
"""Independent exact raw/archive/current-line validation of the recovered physical SON slots."""
import argparse,gzip,hashlib,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
sha=lambda b:hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
P='70ac212f6f22fd2eabd80cc8e1b94e73f1d6ad2578b41b616dda049ad87faf50'
Q='64075c3c17d923a4b535d0aabb3663ed6d00e2747cfbd911e5699b59311c3417'
ARCH='e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520'
LIMIT={95001,98599,161934}
def run(n,src,out):
 d=n/'de-v139-postroot'; pp=d/'v139-de-son-existing-child.json'
 require(digest(pp)==P and digest(src)==ARCH,'authoritative variant edition or packet drift')
 p=json.loads(pp.read_text())
 keyed={}
 with gzip.open(src,'rb')as a:
  for i,b in enumerate(a,1):
   if i in LIMIT:keyed[i]=b
   if i==max(LIMIT):break
 require(set(keyed)==LIMIT,'missing exact older source locus')
 result={}
 for l,x in p['lanes'].items():
  pr=d/f'{l}-proofs.jsonl';require(digest(pr)==Q,'proof rows drift')
  rr={r['active_source_scope']:(r,sha(b.rstrip(b'\r\n')))for b in pr.open('rb')if(r:=json.loads(b))}
  h=n/f'active-handoff-v138/{l}'; meta=json.loads((h/f'{l}-receipt.json').read_text())
  require(meta['database_sha256']==p['expected_v138_db_sha256'][l],'independent current SQLite lane mismatch')
  f=h/f'{l}-approved-lexeme-frequency-intervals.jsonl.gz'
  require(digest(f)=={q['file']:q['sha256']for q in meta['outputs']}[f.name],'scope export changed')
  f0={r['lexeme']:r for r in map(json.loads,gzip.open(f,'rb'))if r['language']=='de'}
  for z in x:
   r,j=rr[z['scope']]
   require(j==z['proof_sha256'] and r['active_source_sense']==z['sense'] and r['active_target_scope']==z['target_anchor_scope']=='et11:membership:10908' and
    r['active_target_sense']==z['target_anchor_sense'] and r['target_active_gloss']=='резонанс системы' and r['frequency_and_admission_unchanged'],'source or active physical reading changed')
   lang,ar,line,ha,s=r['exact_source_locus'];body=keyed[line];a=json.loads(body);w=a['senses'][s]
   require(lang=='de' and ar==ARCH and ha==sha(body)==r['exact_source_raw_sha256_including_newline'] and body==(d/r['exact_source_line_file']).read_bytes(),'raw pin or preserved newline differs')
   require(body.endswith(b'\n') and a['word']==z['word'] and a['pos']=='noun' and w['glosses']==[r['exact_source_gloss']] and
      r['exact_native_compound_template']in a['etymology_templates'] and r['exact_native_compound_template']['name']=='compound' and
      'Resonanz'in r['exact_native_compound_template']['args'].values() and not(w.get('form_of')or w.get('alt_of')),'literal physical compound documentary scope mismatched')
   q=f0[z['lexeme']];require(q['F']==z['expected_F'] and dict(scope=z['scope'],sense=z['sense'],model=z['old_model'])in q['live_scopes'],'exact source rank/active identity drift')
   require(digest(d/r['primary_recipient_etymology']['file'])==r['primary_recipient_etymology']['raw_sha256'],'published historical evidence file drift')
   a=r['prior_exact_technical_anchor_proof'];require(a['sha256'] in {sha(b.strip()) for b in (n/'v126-proof/less-final-proofs.jsonl').open('rb') if json.loads(b).get('scope')=='et11:membership:10908'},'established independent physical anchor proof drift')
  require(len(x)==len(rr)==3,'all exact recovered scopes not present')
  result[l]=dict(retrieved_bytes_verified=len(x),pinned_V138_SHA256=p['expected_v138_db_sha256'][l])
 r=dict(lanes=result,archive_sha256=ARCH,older_raw_row_pin_includes_newline=True,not_membership_or_frequency_mutation=True)
 out.write_text(canon(r)+'\n');print(canon(r))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','source','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.root,a.source,a.out)
