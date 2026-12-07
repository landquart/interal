#!/usr/bin/env python3
"""Replay audited independent EN legal/scientific and DE typed source loci without promotion."""
import argparse,base64,gzip,json,re,os,shutil,sqlite3,subprocess,tarfile,tempfile
from collections import Counter
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain,GC
from national_model_frequency_handoff import TABLES
T='stage643_v46_exact_specialist_legal_and_german_source_roles'
BASE={'less':'0da379e0501d51a48d33b37da4e74d568a4b44974d3b9f820d031cb80b618f62','cond':'f001758a37f814552aaab9d7f954859cf4521f2939de964c149d9df5686a9f8f'}
INPUTS={
'de-roles.jsonl.gz':'5bb702449d7bc9626821a9505fddb984aead1e683c30ab74dd649537c3ad85e9',
'legal-roles.jsonl.gz':'e69bf5ce3b0ba99d4ad87b3da9a473c021f6e2bdd8bc9508b2a568e543769a52',
'science-holds.jsonl.gz':'94e07bbbde4bef612d9d6c8ff47432c1f8d74cc082a71069154c19f5c881f2b5',
'science-independent-webster.jsonl.gz':'9dbff4017587bd2ee1ae2086e7de8aaa5e99f24975f3f469c6afc57b8dc2ff86',
'science-roles.jsonl.gz':'7d12ce60914db2e328f139c362ea6961fbc4ce52baccb61c32e8352489db0b6d'}
def flat(s):return ' '.join(s.split())
def go(root,prev,out,lane):
 h=root/'national'; p=h/'v46-proof'; c=h/'sealed-source-cache/en-physical-rows.jsonl.gz'; g=h/'v44-proof/gcide-0.54.tar.xz'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH and digest(c)==CACHES['en'] and digest(g)==GC,'input drift')
 for n,s in INPUTS.items():require(digest(p/n)==s,'reviewed truth packet changed: '+n)
 en={x['line']:x for x in load(c)}
 origin={sha(canon(x).encode()):x for x in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if x['language']=='en'}
 outrows={}; seen=Counter()
 links={}; members={}; files={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db,tarfile.open(g,'r:xz') as ar:
  tab={t for t, in db.execute('select name from sqlite_schema')}
  cols={t:[r[1] for r in db.execute('pragma table_info('+t+')')] for t in TABLES if t in tab}
  def pool(q,n,ph,ref,original=None):
   m=q['model']
   if m not in links:
    v0=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
    v=json.loads(v0);links[m]=(sha(v0.encode()),v)
   actual,v=links[m]; r=v['recorded_competitors'][n]
   require(ph==actual and v['language']==q.get('language','en') and r[:2]==['external',ref] and (original is None or r==original),'prior comparator drift: '+ref)
   return r
  def anchor(m,scope,sense,w,pin=None,first=None,gloss=None):
   v=db.execute('select b.model_id,m.sense_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(scope,)).fetchone()
   require(v and v[:2]==(m,sense),'independent current anchor model/sense mismatch: '+w)
   a=json.loads(v[2])
   require(a.get('word')==w and (pin is None or sha(v[2].encode())==pin) and
           (first is None or a.get('documented_first_component')==first) and (gloss is None or a.get('gloss')==gloss),'changed active anchor')
  def loc(q,n):
   f=h/'active-handoff-v42'/q['source_open_export']; k=f.name
   if k not in files:files[k]=(digest(f),gzip.open(f,'rb').read().splitlines())
   s,ls=files[k]; b=ls[q['jsonl_line']-1]; d=json.loads(b)
   require(s==q['export_sha256'] and sha(b)==q['row_sha256'],'V42 physical export drift')
   return d
  def member(q):
   k=q['member']
   if k not in members:
    b=ar.extractfile(k).read();members[k]=(sha(b),b)
   s,b=members[k];require(s==q['member_sha256'],'GCIDE edition entry drift');return b
  def doc(n,hsh):
   f=p/'source'/n
   require(f.name==n and n.startswith(hsh+'.') and digest(f)==hsh,'published physical file drift')
   return f
  def newer(m,ref,key):
   for t, names in cols.items():
    require(len(names)==4 and all(re.fullmatch(r'[a-z_]+',n) for n in names),'known proof schema changed')
    keys=' and '.join(n+'=?' for n in names[:3])
    z=db.execute('select 1 from '+t+' where '+keys,(m,ref,key)).fetchone()
    require(z is None,'prior exact reading already recorded: '+ref)
  for z in load(p/'science-independent-webster.jsonl.gz'):
   mb=member(z)
   for q in z['records']:
    b=q['raw_latin1'].encode('latin1')
    require(sha(b)==q['record_sha256'] and b in mb,'independent Webster record drift')
  def put(q,reading,status,sub):
   m=q['model'];w=q['word'];pos=q['pos'];ref=w+'\t'+pos
   require(all(not q.get(k,False) for k in ('frequency_changed','rank_changed','membership_admitted','whole_comparator_exclusion')) and q['lane']==lane,'would mutate a protected decision')
   require((m,ref,reading) not in outrows,'duplicate exact role')
   newer(m,ref,reading)
   outrows[m,ref,reading]=dict(lane=lane,language=q.get('language','en'),word=w,pos=pos,classification=status,rank_changed=False,
                              frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=q)
   seen[sub]+=1
  for fn,cl,tag in [('legal-roles.jsonl.gz','documented_exact_legal_source_scope','legal'),
                    ('science-roles.jsonl.gz','documented_exact_technical_source_scope','science'),
                    ('science-holds.jsonl.gz','hold_exact_technical_sense_contrast','hold')]:
   for q in load(p/fn):
    if q['lane']!=lane:continue
    z=en[q['source_line']]; b=base64.b64decode(z['raw_base64'],validate=True);a=json.loads(b);s=a['senses'][q['source_slot']]
    require(sha(b)==z['raw_sha256']==q['source_row_sha256'] and z['source_sha256']==q['source_edition'] and
           (a['lang_code'],a['word'],a['pos'],s.get('id'),s.get('glosses'))==('en',q['word'],q['pos'],q['source_sense'],q['source_glosses']) and
           flat(q['literal_formation']) in flat(a.get('etymology_text','')), 'frozen English exact reading/formation drift: '+q['word'])
    m=q['model'];ref=q['word']+'\t'+q['pos']
    if tag=='legal':
     x=origin[q['queue_record_sha256']]; k,=q['latest_pool_witnesses']
     require((x['model'],x['reference'],x['kind'])==(m,ref,'external') and k['ref']==ref and q['target_model']==m,
             'legal old queue scope differs')
     pool(q,k['rank_ordinal'],k['pool_sha256'],ref)
     for y in q['independent_base_proof']:
      if 'member' in y:
       d=member(y)[y['offset']:y['end']]
       require(sha(d)==y['source_record_sha256'] and y['verified_source_locator'].casefold() in plain(d.decode('latin1')).casefold(),'printed legal branch drift')
      else:
       f=doc(y['file'],y['sha256'])
       if y['pdf_physical_pages']:
        alltext=[]
        for i in y['pdf_physical_pages']:
         alltext.append(subprocess.run(['pdftotext','-f',str(i),'-l',str(i),str(f),'-'],check=True,capture_output=True,text=True).stdout)
        raw=flat(' '.join(alltext))
       else:raw=plain(f.read_text(errors='replace'))
       require(y['verified_source_locator'].casefold() in raw.casefold(),'official exact legal phrase missing')
    else:
     pool(q,q['pool_ordinal'],q['pool_sha256'],ref,q['pool_record'])
     if tag=='science':
      x=q['exact_active_model_witness']; anchor(m,x['scope'],x['sense'],x['word'],x['membership_payload_sha256'],x['first_component'],x['gloss'])
    put(q,q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',cl,tag)
  for q in load(p/'de-roles.jsonl.gz'):
   if q['lane']!=lane:continue
   m=q['model'];ref=q['exact_typed_reference'];j=q['rank_recorded_ordinal']
   y=loc(q['exact_recorded_source_locus'],lane);v=q['active_exact_model_scope']; w=loc(v['locus'],lane)
   require((y['model'],y['ref'],y['kind'],y['rank_ordinal'],y['pool_sha256'])==(m,ref,'external',j,q['exact_recorded_pool_sha256'])
           and not y['proof_links'] and ref==q['word']+'\t'+q['pos'] and w['word']==v['word'] and
           any(z=={k:v[k] for k in ('scope','sense','model')} for z in w['live_scopes']),'German rank/active export mismatch')
   pool(q,j,q['exact_recorded_pool_sha256'],ref)
   anchor(m,v['scope'],v['sense'],v['word'])
   for x in q['sources']:
    f=doc(x['raw_file'],x['raw_sha256'])
    if x['layout_sha256']:
     b=subprocess.run(['pdftotext','-layout',str(f),'-'],check=True,capture_output=True).stdout
     require(sha(b)==x['layout_sha256'],'German PDF layout drift')
    else:b=f.read_bytes()
    s=b.decode(errors='replace').splitlines()[x['text_line']-1]
    require(x['exact_marker'] in s or x['exact_marker'] in plain(s),'published German POS/head marker not replayed')
   put(q,'de-primary:'+sha(canon(q['sources']).encode()),'documented_exact_typed_german_source_scope','de')
 require(outrows,'no evidence')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values(?,?,?,?)',[(*k,canon(outrows[k])) for k in sorted(outrows)])
   db.commit()
   require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 print(canon(dict(lane=lane,by_batch=dict(seen),roles=len(outrows),input_sha256=BASE[lane],output_sha256=digest(out),rank_or_membership_changed=False)))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args();go(a.root,a.prev,a.out,a.lane)
