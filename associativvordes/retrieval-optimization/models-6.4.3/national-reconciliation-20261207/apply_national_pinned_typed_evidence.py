#!/usr/bin/env python3
"""Replay SHA-pinned national documentary cohorts without widening identity."""
import argparse,base64,gzip,json,re,os,shutil,sqlite3,subprocess,tarfile,tempfile
from collections import Counter
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import load,CACHES,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain,GC
from national_model_frequency_handoff import TABLES
def checked_manifest(root,config,expected_pin):
 require(digest(config)==expected_pin,'reviewed cycle manifest hash drift')
 v=json.loads(config.read_bytes())
 for k in ('folder','table','export'):
  require(re.fullmatch(r'[A-Za-z0-9_-]+',v[k]) is not None,'invalid scoped manifest key')
 require(v['table'].startswith('stage643_') and v['folder'].startswith('v') and v['export'].startswith('active-handoff-v'),'unexpected artifact scope')
 for n,sha256 in v['inputs'].items():
  require(re.fullmatch(r'[a-z0-9-]+[.]jsonl[.]gz',n) is not None and digest(root/'national'/v['folder']/n)==sha256,'reviewed input packet drift: '+n)
 return v
def flat(s):return ' '.join(s.split())
def go(root,prev,out,lane,config,expected_pin):
 v=checked_manifest(root,config,expected_pin); T=v['table']; BASE=v['base']; load_export=v['export']
 h=root/'national'; p=h/v['folder']; c=h/'sealed-source-cache/en-physical-rows.jsonl.gz'; g=h/'v44-proof/gcide-0.54.tar.xz'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH and digest(c)==CACHES['en'] and digest(g)==GC,'input drift')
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
   f=h/load_export/lane/q['source_open_export']; k=f.name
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
  pW={}
  for z in load(p/'change-printed-bases.jsonl.gz'):
   mb=member(z)
   for q in z['records']:
    b=q['raw_latin1'].encode('latin1')
    require(sha(b)==q['record_sha256'] and b in mb,'independent printed base record drift')
    pW[q['record_sha256']]=(z['member'],z['member_sha256'],q['start_line'],q['end_line'])
  bases={}
  for z in load(p/'change-frozen-bases.jsonl.gz'):
   raw=z['raw'].encode()+bytes([10]); a=json.loads(raw); k=z['line']
   require(sha(raw)==z['raw_sha256'] and a['word']==z['word'] and a['pos']==z['pos'] and k not in bases,'printed exact base source changed')
   bases[k]=(z,a)
  def put(q,reading,status,sub):
   m=q['model'];w=q['word'];pos=q['pos'];ref=w+'\t'+pos
   require(all(not q.get(k,False) for k in ('frequency_changed','rank_changed','membership_admitted','whole_comparator_exclusion')) and q['lane']==lane,'would mutate a protected decision')
   require((m,ref,reading) not in outrows,'duplicate exact role')
   newer(m,ref,reading)
   outrows[m,ref,reading]=dict(lane=lane,language=q.get('language','en'),word=w,pos=pos,classification=status,rank_changed=False,
                              frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=q)
   seen[sub]+=1
  checked_source=set()
  def independent(y):
   ky=canon(y)
   if ky in checked_source:return
   if 'member' in y:
    d=member(y)[y['offset']:y['end']]
    require(sha(d)==y['source_record_sha256'] and y['verified_source_locator'].casefold() in plain(d.decode('latin1')).casefold(),'printed witness drift')
   else:
    f=doc(y['file'],y['sha256'])
    if y.get('pdf_physical_pages'):
     if y.get('full_layout_sha256'):
      b=subprocess.run(['pdftotext','-layout',str(f),'-'],check=True,capture_output=True).stdout
      require(sha(b)==y['full_layout_sha256'],'original PDF layout text drift')
      pages=b.decode().split('\f');raw=plain(' '.join(pages[i-1] for i in y['pdf_physical_pages']))
     else:
      raw=flat(' '.join(subprocess.run(['pdftotext','-f',str(i),'-l',str(i),str(f),'-'],check=True,capture_output=True,text=True).stdout for i in y['pdf_physical_pages']))
    else:raw=plain(f.read_text(errors='replace'))
    require(y['verified_source_locator'].casefold() in raw.casefold(),'official exact phrase missing: '+y['verified_source_locator'])
   checked_source.add(ky)
  for fn,cl,tag in [
     ('institution-roles.jsonl.gz','documented_exact_institutional_source_scope','institution'),
     ('institution-holds.jsonl.gz','hold_exact_institutional_contrast','institution_hold'),
     ('change-roles.jsonl.gz','documented_exact_material_or_process_source_scope','change'),
     ('change-holds.jsonl.gz','hold_exact_material_or_process_uncertainty','change_hold'),
     ('branch-holds.jsonl.gz','hold_exact_material_or_process_alternate_branch','branch_hold'),
     ('root-cohort.jsonl.gz',None,'root')]:
   for q in load(p/fn):
    if q['lane']!=lane:continue
    z=en[q['source_line']]; b=base64.b64decode(z['raw_base64'],validate=True);a=json.loads(b);s=a['senses'][q['source_slot']]
    require(sha(b)==z['raw_sha256']==q.get('source_row_sha256',q.get('physical_hash')) and z['source_sha256']==q['source_edition'] and
           (a['lang_code'],a['word'],a['pos'],s.get('id'),s.get('glosses'))==('en',q['word'],q['pos'],q['source_sense'],q['source_glosses']) and
           flat(q['literal_formation']) in flat(a.get('etymology_text','')), 'frozen English exact reading/formation drift: '+q['word'])
    m=q['model'];ref=q['word']+'\t'+q['pos']
    if tag.startswith('institution'):
     x=origin[q['queue_record_sha256']];k,=q['latest_pool_witnesses']
     require((x['model'],x['reference'],x['kind'])==(m,ref,'external') and k['ref']==ref and q['target_model']==m,
             'old institutional queue scope differs')
     pool(q,k['rank_ordinal'],k['pool_sha256'],ref)
     for y in q['independent_base_proof']:independent(y)
     status=cl
    elif tag=='root':
     pool(q,q['pool_ordinal'],q['pool_sha256'],ref,q['pool_record'])
     for y in q['independent_base_proof']:independent(y)
     status='documented_exact_saving_root_source_scope' if q['scope_positive'] else 'hold_exact_saving_root_contrast'
    else:
     v=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
     p0=json.loads(v); matches=[row for row in p0['recorded_competitors'] if row[:2]==[q['affected_rank'],ref]]
     require(len(matches)==1 and [p0['representative_F_lower'],matches[0][-1]]==q['guarded_current_F'],'exact change rank bound drift')
     for z in q['base_anchors']:
      anchor(m,z['id'],z['sense'],z['word'],z['sha256'],z['first'],z['gloss'])
     for z in q.get('frozen_base_head_inventory',[]):
      y,t=bases[z['line']]
      inventory=[{k:i.get(k) for k in ('glosses','id','tags')} for i in t['senses']]
      require((t['word'],t['pos'],inventory,y['raw_sha256'])==(z['word'],z['pos'],z['senses'],z['raw_sha256']),
              'exact material or process parent inventory drift')
     for z in q.get('frozen_base_readings',[]):
      y,t=bases[z['line']];u=t['senses'][z['slot']]
      require((t['word'],t['pos'],u.get('id'),u.get('glosses'),y['raw_sha256'])==
              (z['word'],z['pos'],z['id'],z['glosses'],z['raw_sha256']),'exact change frozen parent sense drift')
     if z:=q.get('printed_witness'):
      require(pW[z['record_sha256']]==(z['member'],z['member_sha256'],z['start_line'],z['end_line']),
             'chosen printed lexical branch no longer exact')
     status=cl
    put(q,q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',status,tag)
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
    if x.get('rendered_page_sha256'):
     with tempfile.TemporaryDirectory() as o:
      op=Path(o)/'p'
      subprocess.run(['pdftoppm','-r','170','-f','1','-l','1','-singlefile','-png',str(f),str(op)],check=True,capture_output=True)
      img=op.with_suffix('.png');require(digest(img)==x['rendered_page_sha256'],'original scanned page render drift')
      b=subprocess.run(['tesseract',str(img),'stdout','-l','eng','--psm','3'],check=True,capture_output=True).stdout
      require(sha(b)==x['layout_sha256'],'original scanned page OCR drift')
    elif x['layout_sha256']:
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
 p.add_argument('--lane',choices=('less','cond'),required=True)
 p.add_argument('--config',type=Path,required=True);p.add_argument('--expected-config-sha256',required=True)
 a=p.parse_args();go(a.root,a.prev,a.out,a.lane,a.config,a.expected_config_sha256)
