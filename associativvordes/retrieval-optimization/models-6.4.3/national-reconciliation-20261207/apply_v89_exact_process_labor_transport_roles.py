#!/usr/bin/env python3
"""Replay strictly localized English PROCESS and German LABOR/TRANSPORT documentary roles."""
import subprocess, unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v89_exact_process_labor_transport_roles'
BASE={'less':'c38c0c14f8df1de3868cc2d618e7b1b98b3e88789b95ad8d9c3b1161d4afc984',
      'cond':'a7320ecd50d76ac76562b35b6730e3b12b99030c7bd20fd5a55409728427060f'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
 'process-roles.jsonl':('4cc18a78e156beef4023e4b45e8362c72fdda64b7de94d42e70efa164bbb1b47',8,'en-next-b','v87'),
 'labor-transport-roles.jsonl':('b5e142130cef3989cf452c3cb3f756198dd0d0a41af83bb7252d765fb013f65b',5,'de-after-motor','v87'),
 'labor-transport-tail-roles.jsonl':('8e7aa688219241992359a6c47f9fd138572eb94cf7788e02da3d94f2500606b3',2,'de-next-transport-tail','v88'),
 'labormassstab-original-only.jsonl':('e50d89aa6a25371d70f5bc3e8d1d54ae4d5938f9c051f712fc39474a4eb990fd',1,'de-next-transport-tail','v88')}
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def normalized(s):
 return ' '.join(unicodedata.normalize('NFC', unescape(s)).split()).casefold()
def text(p):
 b=p.read_bytes()
 try: s=b.decode('utf-8')
 except UnicodeDecodeError:
  require(p.name=='Motorblock.html','unexpected non-UTF8 exact source')
  s=b.decode('cp1252')
 if p.suffix!='.html':return (normalized(s),)
 return tuple(normalized(re.sub(r'<[^>]+>',j,s))for j in ('',' '))
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'immutable release source drift')
 rows=[]
 for name,(ds,num,directory,version) in PACK.items():
  p=proof/name;require(digest(p)==ds,'immutable proof packet changed')
  v=[x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]
  require(len(v)==num,'wrong evidence packet count')
  rows.extend((x,name,directory,version)for x in v)
 def rank_rows(version):
  p=n/f'active-handoff-{version}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  return digest(p),gzip.open(p,'rb').readlines()
 ranks={v:rank_rows(v)for v in ('v87','v88')}
 now={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,ranks['v88'][1])}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 th=digest(typed)
 require(th=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','frozen physical source census drift')
 keys={(x['model'],x['ref'],x['rank_ordinal'])for x,_,_,_ in rows}
 typed_positions={}
 for i,b in enumerate(gzip.open(typed,'rb'),1):
  x=json.loads(b);s=x['model'],x['reference'],x['rank_ordinal']
  if x['lane']==lane and s in keys:typed_positions[s]=(i,sha(b),x['source_readings'])
 lookup={x['base_scope']['line'] for x,*_ in rows}
 with zipfile.ZipFile(archive) as ar:
  L={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i in lookup}
 assets={}; output={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def check_sources(vals,directory):
   for q in vals:
    local=(n/directory/q['path']).resolve()
    require(local.is_relative_to(n.resolve()) and digest(local)==q['sha256'],'source exact bytes changed')
    if local not in assets:
     if local.suffix=='.pdf':
      page=q.get('physical_page',q.get('page'));require(isinstance(page,int) and page>0,'original PDF page missing')
      a0=subprocess.check_output(['pdftotext','-f',str(page),'-l',str(page),'-layout',str(local),'-']).decode('utf-8')
      assets[local]=(normalized(a0.replace('\u00ad','')),)
     else:assets[local]=text(local)
    markers=q.get('markers',[q['marker']] if 'marker' in q else []);require(markers and all(any(normalized(t) in a for a in assets[local])for t in markers),'source exact locus changed: '+str(local)+str(markers))
  for x,name,directory,version in rows:
   m,r,k=x['model'],x['ref'],x['rank_ordinal'];word,pos=r.split('\t')
   q=x['exact_recorded_source_locus'];h,lines=ranks[version];b=lines[q['line']-1];rr=json.loads(b);a=now[m,r,k]
   require(q['file_sha256']==h and q['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and all(rr[t]==a[t]for t in ('lane','model','ref','kind','rank_ordinal','pool_sha256','current_F_upper')) and
           a['kind']=='external' and a['lane']==lane and not a['prior_occurrences'] and not a['proof_links'] and
           x['exact_recorded_pool_sha256']==a['pool_sha256'],'current exact comparator drift')
   for t in ('stage643_model_rank','stage643_working_rank'):
    p,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
    stored=json.loads(p)['recorded_competitors'];v0=['external',r,a['old_F_upper'],a['current_F_upper']]
    if t=='stage643_model_rank':
     require(sha(p.encode())==a['pool_sha256'] and stored[k]==v0,'current primary exact ranking drift')
    else:
     require(stored.count(v0)==1,'current working mirror comparison missing or nonunique: '+r)
   z=x['base_scope'];bb=L[z['line']];k0=json.loads(bb)
   p,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.sense_id=? and t.model_id=?',(z['id'],m)).fetchone()
   require((z['id'],z['gloss'],z['gloss'])==(k0['id'],k0['gloss'],json.loads(p)['gloss']) and z.get('raw_sha256',z.get('raw_line_sha256')) in {sha(bb),sha(bb.rstrip(b'\n'))},'active exact historical model anchor changed')
   i,rh,px=typed_positions[(m,r,k)]
   if directory=='en-next-b':
    require(x['no_rank_admission_or_frequency_changes'] and x['other_readings_remain_open'] and x['language']=='en','bad English scope')
    exact=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
                           (x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],x['source_sense'],x['exact_gloss'],x['source_etymology'])]
    require(len(exact)==1 and not exact[0]['existing_proof_links'],'English independent physical scope mismatch')
    key=x['source_sense'];c=x['classification'];check_sources(x['sources'],directory)
   elif name=='labormassstab-original-only.jsonl':
    require(word=='Labormaßstab' and not px and 'physical_coverage_anchor' not in x,'invented dictionary identity for original citation')
    key=x['direct_reading_key'];c='documented_exact_original_native_lab_scale_only'
    check_sources(x['source_pin'],directory)
   else:
    wr=x['physical_coverage_anchor'];v=x['physical_source_reading'];sk=v['slot']
    require((i,rh,th)==(wr['line'],wr['raw_sha256'],wr['source_sha256']) and v in px and sk['slot']==0 and not v['existing_proof_links'],'German physical source position drift')
    key=x['direct_reading_key'];require(key==f"{v['source_edition']}:{v['physical_line']}:{sk['slot']}",'exact source key mismatch')
    c='documented_exact_original_native_documentary_role'
    check_sources(x['source_pin'],directory)
   require((m,r,key) not in output,'duplicate candidate reading')
   output[m,r,key]=dict(lane=lane,language=a['language'],word=word,pos=pos,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==16,'wrong exact reviewed scope count')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
