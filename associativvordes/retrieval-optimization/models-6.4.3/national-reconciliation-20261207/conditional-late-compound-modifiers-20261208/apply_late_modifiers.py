"""Scoped proofs of later modifiers of two independently established full nouns."""
import argparse,collections,gzip,hashlib,json,re,shutil,sqlite3
from pathlib import Path
import apply_exact_suffix as common
from apply_exact_suffix import H,J,ro,req,sha
T='stage643_conditional_exact_late_compound_modifiers_20261208'
B='de17a9f15d947dc71aa2b38438568de5b84c306a1ed3bf88d7785fe3bac5449c'
Q='fb34bd690f812ea9c7b52a18f70e912aa60202c20f4fea86a910181c3617e6a4'
M={'currency':('75ddabdb9b0e58f2230679663e5782fede5d65b35780f6675850c5170e1d7a93','stage643:model:curr:en:latin-pivot:currentia','-entia', 'Borrowed from Medieval Latin currentia'),
   'sensor':('5f4cd577cd10a7042d52088bae6b2aadc419a325e97a095818a39fdd952ef09d','stage643:model:sent:en:latin-pivot:sensor','-tor:agent','+ -tor')}
def formation(ety,mod,base):
 lines=[line.strip() for line in ety.splitlines() if line.strip().startswith('From ')]
 return len(lines)==1 and bool(re.fullmatch(r'From '+re.escape(mod)+r'(?: \([^\n]*?\))? \+ '+re.escape(base)+r'\.',lines[0]))
def build(base,queue):
 req(sha(base)==B and sha(queue)==Q,'wrong experimental base or queue')
 P=Path(__file__).parent
 D=json.loads((P/'decisions.json').read_text());A=json.loads((P/'source-articles.json').read_text())
 with gzip.open(queue,'rt')as f:R=[x for x in map(json.loads,f) if x['reference'] in D]
 req(len(R)==len(D),'nonunique reviewed scope')
 out={}; held={}
 with sqlite3.connect(ro(base),uri=True)as c:
  arc=collections.defaultdict(list);live=collections.defaultdict(list)
  for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
   for old,raw in c.execute('select legacy_model,payload from '+t):
    x=json.loads(raw)
    if x.get('lane')!='cond' or x['legacy_model_survives']:continue
    q=json.loads(x['original_rank']['stage643_model_rank'][1])
    for rec in q['recorded_competitors']:
     if rec[0]=='external':arc[q['language'],q['family'],rec[1]].append((old,rec))
  for rt in ('stage643_model_rank','stage643_working_rank'):
   for m, raw in c.execute('select model,payload from stage643_current_recorded_pool where rank_table=?',(rt,)):
    q=json.loads(raw)
    for rec in q['recorded_competitors']:
     if rec[0]=='external':live[rt,q['language'],q['family'],rec[1]].append((m,rec))
  for x in R:
   ref=x['reference'];src=x['source'];mod,word,n,rawid,note=D[ref]; p=A[str(n)]
   digest,model,first,pre=M[word];mid='et11:membership:'+rawid
   m=json.loads(c.execute('select payload from membership where id=?',(mid,)).fetchone()[0]);m_id=c.execute('select model_id from binding where membership_id=?',(mid,)).fetchone()[0]
   req(H(m)==digest and (m_id,m['language'],m['family'],m['word'],m['documented_first_component'])==(model,'en',x['family'],word,first),'parent binding drift')
   req(p['word']==word and p['pos']=='noun' and pre in p['etymology'],'pinned parent historical formation missing')
   d=A[str(src[1])]; req((d['source_edition'],d['slot'],d['raw_sha256'],d['source_sense_id'])==(src[0],src[2],src[3],src[4]),'wrong exact child physical slot')
   req(d['word']+'\t'+d['pos']==ref and formation(d['etymology'],mod,word),'not one explicit late modifier')
   data=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(x['census_key'],)).fetchone()[0])
   req((data['language'],data['family'],data['reference'])==('en',x['family'],ref) and x['source_kind']=='primary','typed census mismatch')
   slots=data['slots'];b=slots[0] if len(slots)==1 else {}
   if data['supplementary_slots'] or data['all_prior_source_roles'] or b!=x['slot'] or b.get('status')!='undecided' or b.get('holds'):
    held[ref]='not a single new exact source scope';continue
   if any(v not in (None, model) for v in (b.get('model'),b.get('v156_structural_model'),(b.get('conditional_formation') or {}).get('model'))):
    held[ref]='conflicting historical model';continue
   if arc['en',x['family'],ref]:
    held[ref]='old rank pool must be reconciled separately';continue
   r1,r2=[live[rt,'en',x['family'],ref] for rt in ('stage643_model_rank','stage643_working_rank')]
   if r1!=r2 or len(r1)!=1 or r1[0][0]!=model:
    held[ref]='current rank model needs an exact scope transfer';continue
   k=H(['en',x['family'],ref,src])
   out[k]=dict(census_key=x['census_key'],source=src,source_kind=x['source_kind'],family=x['family'],language='en',reference=ref,model=model,first_component=first,
     original_slot_sha256=H(b),parent=dict(membership=mid,sense=m['sense'],lexeme=m['lexeme'],source=[p['source_edition'],n,p['raw_sha256']],binding_payload_sha256=digest),
     attaching_element=mod,formation=next(line for line in d['etymology'].splitlines() if formation(line,mod,word)),interpretation=note,
     kind='explicit_later_modifier_outside_entire_established_noun',status='documented_formation_admission_separate',membership_admitted=False,frequency_changed=False,rank_changed=False)
 return out,held
def main():
 p=argparse.ArgumentParser()
 for n in ('base','queue','output','audit'):p.add_argument('--'+n,type=Path,required=n in ('base','queue'))
 a=p.parse_args(); e,h=build(a.base,a.queue)
 if a.output:
  req(e and not a.output.exists(),'no supported proof or output exists');temp=a.output.with_suffix('.tmp');req(not temp.exists(),'stale temp')
  shutil.copyfile(a.base,temp)
  try:
   with sqlite3.connect(temp) as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v)) for k,v in sorted(e.items())])
   temp.replace(a.output)
  finally:temp.unlink(missing_ok=True)
 n=None
 if a.audit:
  common.T=T;n=common.audit(a.base,a.audit,e)
 print(J(dict(baseline_sha256=B,proofs=e,held=h,tables_audited=n,output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))
if __name__=='__main__':main()
