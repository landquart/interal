"""Pin exact generic deliverer formation; retain distinct rescue and shared rank."""
import argparse,gzip,hashlib,itertools,json,shutil,sqlite3
from pathlib import Path
BASE='a78163b661630558ea237f080124ea4ada13dd6cffb5288330f9ed7a3722809d'
QUEUE='099af8b36d494e81b8c7692af36b03757534b817a6269a240423ab5e8dcba328'
T='stage643_conditional_exact_agent_deliverer_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with open(p,'rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def req(ok,s):
 if not ok:raise ValueError(s)
def ro(p):return Path(p).resolve().as_uri()+'?immutable=1'
def exact(d):
 a=d['parent'];r=d['root_variant']
 return (d['reference'],a['word'],a['pos'],d['suffix'],d['source_equation'],d['scope_gloss'],d['other_scope_gloss'])==('deliverer\tnoun','deliver','verb','-er','From deliver + -er.',['One who delivers.'],['One who brings deliverance.']) and a['word'].endswith(r) and r=='liver' and d['source'][2]==0 and d['other_source'][2]==1 and d['source'][3]==d['other_source'][3]
def build(base,queue,inputs):
 req((sha(base),sha(queue))==(BASE,QUEUE),'not the exact preceding conditional baseline')
 q=list(map(json.loads,gzip.open(queue,'rt')));req(len(q)==19,'queue extent drift')
 d=json.loads(inputs.read_text());req(exact(d),'not the exact separate agentive scope')
 hits=[x for x in q if x['reference']==d['reference']];req(len(hits)==2,'missing companion nominal scope')
 a,b=sorted(hits,key=lambda x:x['source'][2])
 req((a['source'],a['census_key'],a['family'],a['slot']['glosses'],b['source'],b['slot']['glosses'])==(d['source'],d['census_key'],d['family'],d['scope_gloss'],d['other_source'],d['other_scope_gloss']),'changed exact gloss or id')
 req(all(x['source_kind']=='primary' and x['slot']['status']=='undecided' and not x['slot'].get('proofs') and not x['slot'].get('holds') for x in (a,b)),'changed protections')
 req(len(d['corpus_witnesses'])==4 and {o['doc'] for o in d['corpus_witnesses']}=={'A32','A66','G05','EFN'},'corpus witnesses incomplete')
 req(all((o['source_tag']['hw'],o['source_tag']['pos'])==('deliverer','SUBST') for o in d['corpus_witnesses']),'corpus witness is not the noun')
 with sqlite3.connect(ro(base),uri=True)as c:
  raw,model=c.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(d['earlier_membership'],)).fetchone()
  j=json.loads(raw);req((H(j),j['word'],j['family'],model,j['documented_first_component'])==(d['earlier_payload_sha256'],'deliver','et11:family:liber',d['shared_recorded_model'],'de-'),'active earlier base drift')
  req(not c.execute("select 1 from membership where family=? and language='en' and json_extract(payload,'$.word')='deliverer'",(d['family'],)).fetchone(),'would affect membership')
  z=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(a['census_key'],)).fetchone()[0]);req(len(z['slots'])==2 and all(z['slots'].count(x['slot'])==1 for x in (a,b)),'stored scopes not exact')
  R=[]
  for t in ('stage643_model_rank','stage643_working_rank'):
   p=json.loads(c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,model)).fetchone()[0]);R.append([v for v in p['recorded_competitors'] if v[:2]==['external',d['reference']]])
  req(len(R[0])==1 and R[0]==R[1],'shared spelling comparator has drifted')
 h=dict(d,kind='documented_distinct_exact_native_suffix_formation',status='external_only_formation_defined_not_admitted',retains_shared_comparison=True,prior_record=R[0][0],membership_changed=False,frequency_changed=False,rank_changed=False,methodology_sha256='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c')
 return {H(['en',a['family'],a['reference'],a['source']]):h},[x for x in q if x is not a]
def audit(base,out,data):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def sc(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=sc('anchor'),sc('main');req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   n+=1;cols=c.execute(f'pragma anchor.table_info("{t}")').fetchall();order=','.join(str(i+1) for i in range(len(cols)))
   sql='select * from {}."'+t+'" order by '+order
   req(all(a==b for a,b in itertools.zip_longest(c.execute(sql.format('anchor')),c.execute(sql.format('main')))),'original table changed: '+t)
  req(dict(c.execute('select * from '+T))=={k:J(v) for k,v in data.items()},'wrong scope output')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
def main():
 p=argparse.ArgumentParser()
 for a in ('base','queue','input'):p.add_argument('--'+a,type=Path,required=True)
 for a in ('out','audit','remainder'):p.add_argument('--'+a,type=Path)
 a=p.parse_args();h,q=build(a.base,a.queue,a.input)
 if a.out:
  tmp=a.out.with_suffix('.tmp');req(not a.out.exists() and not tmp.exists(),'stale destination')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp)as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v))for k,v in h.items()])
   tmp.replace(a.out)
  finally:tmp.unlink(missing_ok=True)
 if a.remainder:a.remainder.write_bytes(gzip.compress(''.join(J(x)+'\n'for x in q).encode(),9,mtime=0))
 print(J(dict(scope_count=len(h),proofs=h,remaining=len(q),original_tables_validated=audit(a.base,a.audit,h) if a.audit else None,target_sha256=sha(a.out or a.audit) if a.out or a.audit else None)))
if __name__=='__main__':main()
