#!/usr/bin/env python3
"""Replay exact LUMIN native analogies and preserve SENT semantic uncertainty."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v105_exact_lumin_and_sent'
BASE={'less':'ad2f5c26f491b721848fcf7690017ae6f07686f9f9eda57bc65a0e8426cf46f5',
      'cond':'e6179ef59b4adca4d4b2ba7615453129670c49468f8c26b0748e65936a2af73d'}
FILES={'v104-lumin-positive.jsonl':'e9ae691344bbc488e0df88e339926d0ebcb20fe920f0735b33e305057ae6ba82',
       'en-sent-v103-insentient-exact-roles.jsonl':'18646e18c4ff8a2cdc10ea6270395b2def68ecd0c895426aeda3d517e951ad3f'}
sha=lambda s:hashlib.sha256(s).hexdigest()
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 pair=[]
 for name,want in FILES.items():
  p=proof/name;require(digest(p)==want,'review packet changed')
  pair.append([x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane])
 l,s=pair
 require(len(l)==3 and len(s)==1,'packet counts')
 sr,=s
 g=n/'v91-bulk-exact/gcide-0.54.tar.xz'; cr=sr['approved_original_archive_contrast']
 require(digest(g)==cr['archive_sha256'],'prior approved GCIDE changed')
 with tarfile.open(g,'r:xz') as ar:
  member=ar.extractfile(cr['member']).read(); b=member[cr['byte_offset']:cr['byte_stop']]
  require(sha(member)==cr['member_sha256'] and sha(b)==cr['block_sha256'] and [sha(x)for x in re.findall(rb'<def>(.*?)</def>',b,re.S)]==cr['definition_sha256_list'],'GCIDE exact literal contrast changed')
 old=n/f'active-handoff-v103/{lane}/{lane}-exact-recorded-competition.jsonl.gz'
 q=sr['exact_recorded_source_locus']; require(digest(old)==q['file_sha256'],'old exact comparator file')
 rb=gzip.open(old,'rb').readlines()[q['line']-1]; require(sha(rb)==q['row_sha256'],'old exact comparator row')
 now=n/f'active-handoff-v104/{lane}/{lane}-exact-recorded-competition.jsonl.gz'
 cmp={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,gzip.open(now,'rb'))}
 keys={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']) for x in l+s}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 require(digest(typed)=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','frozen physical source census drift')
 coords={}
 for a in map(json.loads,gzip.open(typed,'rb')):
  k=a['model'],a['reference'],a['rank_ordinal']
  if a['lane']==lane and k in keys: coords[k]=a['source_readings']
 ans={}; asset={}
 def marker(p,d,markers):
  require(digest(p)==d,'source hash drift '+str(p))
  if p not in asset:asset[p]=text(p)
  require(all(any(normalized(m) in t for t in asset[p])for m in markers),'exact source locus moved '+str(p))
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def base_scope(mid,sid,w,d,m):
   v=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
   require(v is not None and (sha(v[0].encode()),v[1],v[2])==(d,sid,w),'exact active base membership drift')
  for x in l+s:
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']
   w,p=r.split('\t'); ar=cmp[m,r,k]
   require(ar['kind']=='external','nonexternal proof not admissible')
   if x is sr:
    v=x['base_scope']; line=v['line']
    with zipfile.ZipFile(archive) as az:
     o=next(b0 for j,b0 in enumerate(az.open('database/senses.jsonl'),1) if j==line)
    p0,=db.execute('select m.payload from membership m join binding b on b.membership_id=m.id where m.id=? and m.sense_id=? and b.model_id=?',(v['live_scope'],v['id'],m)).fetchone()
    require(sha(o)==v['raw_line_sha256'] and json.loads(o)['gloss']==json.loads(p0)['gloss']==v['gloss'],'exact sentient base scope changed')
    require(json.loads(rb)==ar and ar['proof_links']==x['protected_prior_unchanged'] and ar['pool_sha256']==x['exact_recorded_pool_sha256'],'exact SENT competitors drift')
    require(x['no_rank_admission_or_frequency_changes'] and x['no_new_positive_typed_F_witness'] and x['other_readings_remain_open'] and x['classification'].startswith('hold_') and x['literary_locus']['secondary_source_bytes_not_retrieved'],'figurative evidence expanded')
    us=(x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],x['source_sense'],x['exact_gloss'],x['source_etymology'])
    for z in x['sources']:marker(n/'en-sent-v105'/z['path'],z['sha256'],z['markers'])
   else:
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'LUMIN proof expanded')
    us=(x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],x['reading_key'],x['glosses'],x['literal_formation'])
    rr=x['exact_rank_witnesses'];require(len(rr)==2 and {g['rank_table']for g in rr}==MIRRORS,'missing rank mirror')
    for z in rr:
     t=z['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(z['database_sha256']==BASE[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][z['ordinal']])==(z['pool_sha256'],z['rank_sha256'],z['row']),'exact LUMIN ranking drift')
    require(len(x['active_base_memberships']) in (1,2),'exact LUMIN anchors absent')
    for mid,si,w0,ds in x['active_base_memberships']:base_scope(mid,si,w0,ds,m)
    for z in x['sources']+x['shared_historical_branch_sources']:
     p1=n/'en-lumin-v105/source'/z['extract_name']
     if z['physical_page']:
      og=p1.with_name(p1.name.removesuffix('.page.txt'))
      require(digest(og)==z['original_sha256'],'printed original SHA changed')
      f=z['physical_page']; ss=[subprocess.check_output(['pdftotext','-f',str(f),'-l',str(f),mode,str(og),'-']) for mode in ('-layout','-raw')]
      require(p1.read_bytes() in ss,'physical PDF extraction differs: '+str(og))
     else:require(digest(p1)==z['original_sha256'],'original HTML SHA changed')
     marker(p1,z['extract_sha256'],[z['locator']])
   key=us[4]
   crs=[v for v in coords[m,r,k] if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==us]
   require(len(crs)==1 and not crs[0]['existing_proof_links'] and not any(g['reading_key']==key for g in ar['proof_links']),'replayed or inexact source reading')
   require((m,r,key) not in ans,'duplicate proof')
   ans[m,r,key]=dict(lane=lane,language='en',word=w,pos=p,classification=x['classification'],frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  tables={t[0]for t in db.execute('select name from sqlite_schema')}
  for t in set(TABLES)&tables:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)==4,'exact per-lane count expected')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(ans.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(ans),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
