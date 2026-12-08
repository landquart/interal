"""Retire three exact FAC rank-only surfaces; retain prior held reading and all frequency bytes."""
import argparse,copy,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
import root_rank as rank
from root_scope import H,J,ro,req,sha
BASE='0428ed11369055b93674896f513bd51855136a156e200fc5547a542fc5795faa'
QUEUE='c7822fdf293c197d8e3f4c3b2b0841ddd192815bb470c512c7a8f9e431d3cba3'
T='stage643_conditional_exact_fetish_noun_rank_boundaries_20261208'
MODEL='stage643:model:fac:en:latin-pivot:facticius'
FAM='et11:family:fac'
PARENT='et11:membership:1127'
HOLD='7b70ec25667bac4fe72c0f009c8e459e079f1d12e9a11e24285b17a779db1c83'
HEADS={'fetishism':('6fec45af3a714f34c292597cf5dd952b7fe04dd6d94d5cfcfa8b90ee07ba7145','-ism',3),'fetishist':('ae8f21cb774bf7361428c554d7a07703a46ae6b835512b090acfe22c4e5e850d','-ist',2),'fetishization':('5b67ed872a67050d570b874cdc6d124061e7ddeb131329f04c9430a275b99210','-ization',1)}
def verify_article(a,z,suffix,n):
 req(a['pos']=='noun' and a['language']=='en' and a['etymology'].splitlines()[-1]==f"From fetish + {suffix}.",'immediate route differs')
 req(len(a['senses'])==len(z['slots'])==n and not z['supplementary_slots'],'incomplete exact sense coverage')
 for i,(s,x) in enumerate(zip(a['senses'],z['slots'])):
  req(x['source']==[a['edition'],a['line'],i,a['raw_sha256'],s['id']] and x['glosses']==s['glosses'],'scope drift')
  req(not x['proofs'] and not x.get('model') and not x['form_of'] and not x['alt_of'],'preserve earlier proof or special role')
 return z['slots']
def build(base,queue,inputs,refresh):
 req((sha(base),sha(queue))==(BASE,QUEUE),'wrong stage baseline')
 raw=json.loads(inputs.read_text());a={v['word']:v for v in raw}
 req(len(raw)==len(a)==3 and set(a)==set(HEADS),'wrong source packet')
 with gzip.open(queue,'rt')as f:q=list(map(json.loads,f))
 req(len(q)==12 and not any(x['reference'].split('\t')[0] in HEADS for x in q),'wrong queue extent or unaccounted current scope')
 refs=[x+'\tnoun' for x in HEADS];hit=[];out={}; originals={}
 with sqlite3.connect(ro(base),uri=True)as c:
  req(not c.execute('select 1 from binding where membership_id=?',(PARENT,)).fetchone(),'owner exclusion was superseded')
  (s,)=c.execute('select reason from suspended_experimental_binding where scope=? and model_id=?',(PARENT,MODEL)).fetchone()
  req(json.loads(s)['status']=='protected_owner_exclusion_applied_to_experiment','owner exclusion not current')
  rs,arc=rank.scope.rankmaps(c)
  for word,(key,suffix,n) in HEADS.items():
   ref=word+'\tnoun';k=('en',FAM,ref)
   req(not arc[k] and all(rs[t][k]==[MODEL] for t in rank.RANK),'unexpected comparison multiplicity')
   req(not c.execute("select 1 from membership where family=? and language='en' and lower(json_extract(payload,'$.word'))=?",(FAM,word)).fetchone(),'canonical scope is protected')
   (p,)=c.execute('select payload from stage643_v163_reconciled_census where id=?',(key,)).fetchone();z=json.loads(p)
   req((z['family'],z['language'],z['reference'])==(FAM,'en',ref),'wrong census identity')
   slots=verify_article(a[word],z,suffix,n)
   prior=z['all_prior_source_roles']
   if word=='fetishization':
    req(len(prior)==1 and prior[0]['sha256']==HOLD and prior[0]['scope_only'] and prior[0]['classification']=='hold_exact_original_reading_or_first_formative','unexpected protected reading')
    (p,)=c.execute('select payload from stage643_v80_exact_linguistic_batch_en_and_de where model=? and reference=? and reading=?',(MODEL,ref,prior[0]['key'])).fetchone()
    req(hashlib.sha256(p.encode()).hexdigest()==HOLD and len(slots[0]['holds'])==1 and slots[0]['holds'][0]['sha256']==HOLD,'prior hold payload drift')
   else:req(not prior and all(not x['holds'] and x['status']=='undecided' for x in slots),'unexpected prior role')
   for i,x in enumerate(slots):
    src=x['source'];k2=H(['en',FAM,ref,src])
    hit.append((k2,dict(census_key=key,reference=ref,source=src,source_slot_sha256=H(x),derivation='fetish + '+suffix,kind='documented_negative_root_scope_only',prior_hold_unchanged=prior,model=None,membership_changed=False,frequency_changed=False,rank_changed=i==0,owner_parent_scope=PARENT,prior_exact_verb_proof_table='stage643_conditional_exact_fetishize_root_scope_20261208')))
  req(c.execute('select count(*) from stage643_conditional_exact_fetishize_root_scope_20261208').fetchone()[0]==3,'missing preceding root proof')
  for t in rank.RANK:
   (r,)=c.execute('select payload from '+t+' where model=?',(MODEL,)).fetchone()
   (p,)=c.execute('select payload from '+rank.POOL+' where rank_table=? and model=?',(t,MODEL)).fetchone()
   r,p=json.loads(r),json.loads(p)
   removed=[x for x in p['recorded_competitors'] if x[0]=='external' and x[1] in refs]
   req(len(removed)==3 and all(not x.get('coverage_complete') and not x.get('global_certified') for x in (r,p)),'lost exact three or an existing certificate')
   originals[t]=dict(observations=removed,documented=p.get('documented_representative'),strict=p.get('strict_recorded_representative'))
   for x in removed:
    req(r['open_external_competitors'].count(x[1:3])==1,'rank mirror mismatch')
    p['recorded_competitors'].remove(x);r['open_external_competitors'].remove(x[1:3])
   refresh(r,p)
   req((p.get('documented_representative'),p.get('strict_recorded_representative'))==(originals[t]['documented'],originals[t]['strict']),'unexpected representative change')
   out[t,MODEL]=(J(r),J(p))
 req(originals[rank.RANK[0]]==originals[rank.RANK[1]] and len(hit)==len(dict(hit))==6,'mirror or source conservation')
 return sorted(hit),out,originals
def main():
 cli=argparse.ArgumentParser()
 for a in ('base','queue','input','v163-script'):cli.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit'):cli.add_argument('--'+a,type=Path)
 a=cli.parse_args();h,x,o=build(a.base,a.queue,a.input,rank.load_refresh(a.v163_script))
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(not tmp.exists() and not a.out.exists(),'existing output')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v)) for k,v in h])
    for (t,m),(r,p) in sorted(x.items()):
     req(c.execute('update '+t+' set payload=? where model=?',(r,m)).rowcount==1,'missing mirror')
     req(c.execute('update '+rank.POOL+' set payload=? where rank_table=? and model=?',(p,t,m)).rowcount==1,'missing pool')
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 rank.T=T
 print(J(dict(scope_count=len(h),proofs=dict(h),remaining=12,queue_unchanged=True,original_rank_observations_retained=o,representative_changes={},original_tables_validated=rank.audit(a.base,a.audit,h,x) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
