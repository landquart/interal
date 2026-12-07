#!/usr/bin/env python3
"""Replay exact tied source leads without identifying untyped records or admitting new words."""
import argparse,base64,gzip,hashlib,json,math,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from html.parser import HTMLParser
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH,CACHES
from apply_v44_parent_reading_disambiguation import GC,plain
from apply_national_recovered_exact_cohorts import load_printed_members
T='stage643_v85_exact_de_native_morphology_tail'
BASE={'less': '516e9be89bb2fdaf546ee4574f47b4e4bdef4d035f063749825799f1b273fd7f', 'cond': 'e59b8939fdde67db1ec0701b16e62db25869954abd01ff48c65bf8ef85b9a6d0'}
POS={'Lokalelement':'noun','Irregularisierung':'noun','irregularisieren':'verb','Mikromobil':'noun','mikromobil':'adj','Transportierer':'noun'}
PACK=('v85-de-six-audit.jsonl','d00c52572fa7e1555a60b45701eecf428e269fba544229d6e5f3465901244a04')
sha=lambda b:hashlib.sha256(b).hexdigest()
class Text(HTMLParser):
 def handle_data(self,d):self.a.append(d)
def go(root,proof,prev,out,lane):
 h=root/'national'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH,'immutable release source drift')
 f=proof/PACK[0]
 require(digest(f)==PACK[1],'reviewed exact input drift')
 de=[x for x in map(json.loads,f.read_bytes().splitlines()) if x['lane']==lane]
 require(len(de)==6 and {x['word'] for x in de}==set(POS),'scope coverage changed')
 rank=h/'active-handoff-v83'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank83=h/'active-handoff-v84'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rlines=gzip.open(rank,'rb').readlines(); rh=digest(rank)
 now={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,gzip.open(rank83,'rb'))}
 scope_lines={x['base_scope']['line'] for x in de}
 with zipfile.ZipFile(root/'et11.zip') as ar:
  archive={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i in scope_lines}
 result={}; physical={}
 def html(key,p):
  if key not in physical:
   t=Text();t.a=[];t.feed(p.read_text(errors='replace'));physical[key]=' '.join(' '.join(t.a).split())
  return physical[key]
 def put(x,l,m,w,p,k,c):
  r=w+'\t'+p; a=m,r,k
  require(a not in result,'duplicate slot in reviewed queue')
  result[a]=dict(lane=lane,language=l,word=w,pos=p,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def base(id0,m):
   q,=db.execute('select m.payload from membership m join binding t on m.id=t.membership_id where m.sense_id=? and t.model_id=?',(id0,m)).fetchone()
   return q
  def pool(t,m):
   q,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
   return q,json.loads(q)['recorded_competitors']
  for x in de:
   m=x['model'];w=x['word'];ref=x['ref'];a=x['base_scope'];z=x['exact_recorded_source_locus'];b=rlines[z['line']-1];rr=json.loads(b)
   pos=POS[w]
   require(ref==w+'\t'+pos and z['file_sha256']==rh and z['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and
     (rr['model'],rr['ref'],rr['lane'],rr['rank_ordinal'],rr['proof_links'])==(m,ref,lane,x['rank_ordinal'],[]) and x['status'] in {'new_exact_documentary_model_role_only','exact_lexical_locus_donor_hold','exact_attested_alternate_sense_not_formal_exclusion','separate_adjective_unestablished'}
         and now[m,ref,x['rank_ordinal']]==rr,'current exact German role changed')
   p,L=pool('stage643_model_rank',m); require(sha(p.encode())==rr['pool_sha256']==x['exact_recorded_pool_sha256'] and
       L[x['rank_ordinal']]==['external',ref,rr['old_F_upper'],rr['current_F_upper']],'German live index comparator drift')
   b=archive[a['line']];j=json.loads(b)
   require(a['raw_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and (j['id'],j['gloss'])==(a['id'],a['gloss']) and json.loads(base(a['id'],m))['gloss']==a['gloss'],
       'German exact archived/live base diverged')
   if d:=x.get('legacy_locus'):
    old=h/'v51-reused-legacy-provenance/legacy-grouped-external-source-records.jsonl.gz'
    with gzip.open(old,'rb') as f0:
     b=next(v for i,v in enumerate(f0,1) if i==d['pack_line'])
    j=json.loads(b);n=Path(d['path']).name
    p=proof/'source-de'/n;v=base64.b64decode(j['raw_base64'],validate=True);j0=json.loads(v)
    require(sha(b)==d['pack_row_sha256'] and (j['archive_sha256'],j['line'])==(d['pinned_archive_sha256'],d['physical_line']) and
        v==p.read_bytes() and sha(v)==d['whole_sha256'] and j0['senses'][d['slot']]['glosses']==[d['gloss']],
        'older original label or source slot drift')
   for d in x['sources']:
    n=Path(d['path']).name;p=proof/'source-de'/n;require(d['path']=='source/'+n and digest(p)==d['sha256'],'German original evidence changed')
    if 'layout_path' in d:
     m0=re.fullmatch(r'pdftotext -layout -f ([1-9][0-9]*) -l ([1-9][0-9]*)',d['replay'])
     require(m0 is not None,'unknown physical source layout operation')
     b0=subprocess.check_output(['pdftotext','-layout','-f',m0[1],'-l',m0[2],str(p),'-'])
     p0=proof/'source-de'/Path(d['layout_path']).name
     require(b0==p0.read_bytes() and sha(b0)==d['layout_sha256'],'original PDF layout bytes drift')
     texts=b0.decode().splitlines()
     require(any(d['marker'] in texts[i-1] for i in d['lines']),'original physical PDF marker missing')
    elif d['mode']=='raw_original_html':
     require(all(v in html(('de',n),p) for v in d['markers']),'German dictionary original marker missing')
    else:
     require(d['mode']=='indexed_text_of_original_or_named_dictionary' and d['marker'] in p.read_text().splitlines()[d['line']-1],
       'explicit indexed primary evidence citation changed')
   k='external-original:'+sha(canon([w,pos,x['sources'][0]['sha256'],a['id']]).encode())
   c='documented_exact_original_donor_first_event' if x['status']=='new_exact_documentary_model_role_only' else 'hold_'+x['status']
   put(x,'de',m,w,pos,k,c)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in result:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(result.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(result),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(go(a.root,a.proof,a.prev,a.out,a.lane)))
