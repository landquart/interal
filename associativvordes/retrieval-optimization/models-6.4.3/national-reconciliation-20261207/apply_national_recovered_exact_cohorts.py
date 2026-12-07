#!/usr/bin/env python3
"""Replay SHA-pinned national documentary cohorts without widening identity."""
import argparse,base64,gzip,json,re,os,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from collections import Counter
from pathlib import Path
from html import unescape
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
 if 'cohorts' in v:
  spec=v['cohorts']
  opts={'institutional','scoped','material','legacy-en','legacy-context','de-typed'}
  used=set()
  for f in spec:
   require(set(f)=={'name','class','schema','tag'} and
           f['name'] in v['inputs'] and f['name'] not in used and f['schema'] in opts and
           re.fullmatch(r'[a-z_]+',f['tag']) is not None and
           (f['class'] is None and f['schema'] in {'scoped','de-typed'} or
            bool(f['class']) and re.fullmatch(r'(?:hold|documented_exact)_[a-z_]+',f['class']) is not None),
           'unknown or unpinned reviewed cohort schema')
   used.add(f['name'])
  for family in ('printed_bases','frozen_bases','legacy_sources'):
   n=v.get(family)
   require(n is None or n in v['inputs'] and n not in used,'unpinned parent batch')
   if n:used.add(n)
  require(used==set(v['inputs']),'unconsumed review packet')
 return v
def flat(s):return ' '.join(s.split())
def load_printed_members(g,names):
 # The immutable xz tar can serve all requested members in one forward pass.
 require(all(re.fullmatch(r'gcide-0[.]54/CIDE[.][A-Z]',k) for k in names),'invalid GCIDE witness path')
 left=set(names); found={}
 if not left:return found
 with tarfile.open(g,'r|xz') as ar:
  for t in ar:
   if t.name not in left:continue
   require(t.isfile() and 0<t.size<15_000_000,'invalid pinned dictionary member')
   b=ar.extractfile(t).read()
   require(len(b)==t.size,'truncated dictionary member')
   found[t.name]=(sha(b),b)
   left.remove(t.name)
   if not left:break
 require(not left,'missing pinned dictionary members')
 return found
def go(root,prev,out,lane,config,expected_pin):
 v=checked_manifest(root,config,expected_pin); T=v['table']; BASE=v['base']; load_export=v['export']
 h=root/'national'; p=h/v['folder']; c=h/'sealed-source-cache/en-physical-rows.jsonl.gz'; g=h/'v44-proof/gcide-0.54.tar.xz'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(root/'et11.zip')==ARCH and digest(c)==CACHES['en'] and digest(g)==GC,'input drift')
 en={x['line']:x for x in load(c)}
 origin={sha(canon(x).encode()):x for x in load(root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz') if x['language']=='en'}
 outrows={}; seen=Counter()
 packets={n:list(load(p/n)) for n in v['inputs']}
 requests=set()
 for rows in packets.values():
  for q in rows:
   if 'member' in q and 'records' in q:requests.add(q['member'])
   if q.get('lane')!=lane:continue
   requests.update(w['member'] for w in q.get('independent_base_proof',[]) if 'member' in w)
 links={}; members=load_printed_members(g,requests); files={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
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
   require(k in members,'dictionary member not requested by exact evidence')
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
  def declared(k,fallback):
   return v.get(k) if 'cohorts' in v else fallback
  def optional(f):
   return packets[f] if f is not None else []
  for z in optional(declared('printed_bases','change-printed-bases.jsonl.gz')):
   mb=member(z)
   for q in z['records']:
    b=q['raw_latin1'].encode('latin1')
    require(sha(b)==q['record_sha256'] and b in mb,'independent printed base record drift')
    pW[q['record_sha256']]=(z['member'],z['member_sha256'],q['start_line'],q['end_line'])
  bases={}
  for z in optional(declared('frozen_bases','change-frozen-bases.jsonl.gz')):
   raw=z['raw'].encode()+bytes([10]); a=json.loads(raw); k=z['line']
   require(sha(raw)==z['raw_sha256'] and a['word']==z['word'] and a['pos']==z['pos'] and k not in bases,'printed exact base source changed')
   bases[k]=(z,a)
  legacy_docs={}
  for y in optional(declared('legacy_sources',None)):
   b=base64.b64decode(y['raw_base64'],validate=True);z=json.loads(b);k0=(y['language'],y['line'])
   require(sha(b)==y['raw_sha256'] and y['archive_sha256'] in
      {'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99','e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520',
       '86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'} and z['lang_code']==y['language'],'physical legacy archive row drift')
   require(k0 not in legacy_docs,'duplicate original coordinate in archive witnesses')
   legacy_docs[k0]=(y,z)
  def apply_legacy_article(lang,i,s,h,ed,w,pv,si,g):
   row,z=legacy_docs[lang,i];t=z['senses'][s]
   require(row['raw_sha256']==h and row['archive_sha256']==ed and
           (z['word'],z['pos'],t.get('id'),t.get('glosses'))==(w,pv,si,g) and
           not t.get('form_of') and not t.get('alt_of'),'legacy article spelling/reading unavailable: '+w)
   return z,t
  def numbered_components(article,entries):
   all0=article.get('etymology_templates',[])
   for i,lang,base,relation,element in entries:
    require(type(i) is int and 0<=i<len(all0) and all0[i].get('args'),'nonphysical structured formation locator')
    fields=all0[i]['args']
    bare=lambda t:t.split('<',1)[0].strip().casefold()
    names={bare(v) for k,v in fields.items() if k.isdigit() and isinstance(v,str)}
    require(bare(base) in names and bool(relation) and re.fullmatch(r'[a-z-]+',lang),'reviewed source parent no longer visible in original template: '+str(base))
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
  # Backwards compatibility only for the already-published V48 manifest.
  spec=v.get('cohorts')
  if spec is None:
   require(v['folder']=='v48-proof','new batch requires explicit schema manifest')
   spec=[dict(name=fn,**{'class':cl},tag=tag,schema=k) for fn,cl,tag,k in [
     ('institution-roles.jsonl.gz','documented_exact_institutional_source_scope','institution','institutional'),
     ('institution-holds.jsonl.gz','hold_exact_institutional_contrast','institution_hold','institutional'),
     ('change-roles.jsonl.gz','documented_exact_material_or_process_source_scope','change','material'),
     ('change-holds.jsonl.gz','hold_exact_material_or_process_uncertainty','change_hold','material'),
     ('branch-holds.jsonl.gz','hold_exact_material_or_process_alternate_branch','branch_hold','material'),
     ('root-cohort.jsonl.gz',None,'root','scoped'),
     ('de-roles.jsonl.gz',None,'de','de-typed')]]
  for n in spec:
   fn,cl,tag,k=(n[x] for x in ('name','class','tag','schema'))
   if k=='de-typed':continue
   for q in packets[fn]:
    if q['lane']!=lane:continue
    if k in {'legacy-en','legacy-context'}:
     a,s=apply_legacy_article('en',q['source_line'],q['source_slot'],q['source_row_sha256'],q['source_edition'],
          q['word'],q['pos'],q['source_sense'],q['source_glosses'])
     stable=(q.get('does_not_join_bare_POS_or_sense_to_typed') and not q.get('bare_row_changed')) if k=='legacy-en' else q['original_typed_rank_link']['does_not_join_bare_POS_or_sense_to_typed']
     require(stable and flat(q['literal_formation']) in flat(a.get('etymology_text','')),'legacy bare and typed rank identities were conflated')
    elif k=='material' and q.get('recovered_material_must_use_original'):
     u=q['recovered_carrier_check']; z=q['typed_rank_attachment']
     require(u['not_joined_bare'] and not q['bare_row_changed'] and
        (u['rank_ordinal'],u['rank_pool_sha256'],u['old_source_record_sha256'])==(z['rank_ordinal'],z['pool_sha256'],q['physical_hash']),
        'recovered physical and independent typed rank boundaries diverged')
     a,s=apply_legacy_article('en',q['source_line'],q['source_slot'],q['physical_hash'],q['source_edition'],
          q['word'],q['pos'],q['source_sense'],q['source_glosses'])
     require(flat(q['literal_formation']) in flat(a.get('etymology_text','')) and u['numbered_template_positions'],
       'exact recovered source contains no numbered formation')
     numbered_components(a,u['numbered_template_positions'])
    else:
     z=en[q['source_line']]; b=base64.b64decode(z['raw_base64'],validate=True);a=json.loads(b);s=a['senses'][q['source_slot']]
     require(sha(b)==z['raw_sha256']==q.get('source_row_sha256',q.get('physical_hash')) and z['source_sha256']==q['source_edition'] and
            (a['lang_code'],a['word'],a['pos'],s.get('id'),s.get('glosses'))==('en',q['word'],q['pos'],q['source_sense'],q['source_glosses']) and
            flat(q['literal_formation']) in flat(a.get('etymology_text','')), 'frozen English exact reading/formation drift: '+q['word'])
    m=q['model'];ref=q['word']+'\t'+q['pos']
    if k=='institutional':
     x=origin[q['queue_record_sha256']];k0,=q['latest_pool_witnesses']
     require((x['model'],x['reference'],x['kind'])==(m,ref,'external') and k0['ref']==ref and q['target_model']==m,
             'old institutional queue scope differs')
     pool(q,k0['rank_ordinal'],k0['pool_sha256'],ref)
     for y in q['independent_base_proof']:independent(y)
     status=cl
    elif k=='legacy-context':
     r0=q['original_typed_rank_link']
     require((q['typed_rank_ordinal'],q['typed_rank_pool_sha256'],q['rank_record_sha256'],m,ref)==
             (r0['rank_ordinal'],r0['rank_pool_sha256'],r0['rank_record_sha256'],r0['model'],r0['reference']),
             'old reviewed typed route became another reading')
     pool(q,q['typed_rank_ordinal'],q['typed_rank_pool_sha256'],ref,r0['raw_typed_rank_row'])
     slots=[v for u in r0['original_historical_source_loci'] if u['line']==q['source_line'] and u['raw_sha256']==q['source_row_sha256'] for v in u['dictionary_slots'] if
            v['slot']==q['source_slot'] and v.get('sense')==q['source_sense']]
     require(bool(slots),'reviewed old documented reading lost exact coordinates')
     for z in slots:numbered_components(a,z['numbered_template_positions'])
     for y in q['independent_base_proof']:independent(y)
     status=cl
    elif k=='scoped':
     pool(q,q['pool_ordinal'],q['pool_sha256'],ref,q['pool_record'])
     for y in q['independent_base_proof']:independent(y)
     status='documented_exact_saving_root_source_scope' if q['scope_positive'] else 'hold_exact_saving_root_contrast'
    else:
     if k=='legacy-en':
      pool(q,q['rank_ordinal'],q['rank_pool_sha256'],ref,q['raw_typed_rank_row'])
      require(bool(q['numbered_template_positions']) and re.fullmatch(r'[0-9a-f]{64}',q['bare_source_context_link_sha256']),
              'historical source passage lacks exact numbered scope')
      numbered_components(a,q['numbered_template_positions'])
     else:
      v0=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
      p0=json.loads(v0); matches=[row for row in p0['recorded_competitors'] if row[:2]==[q['affected_rank'],ref]]
      require(len(matches)==1 and [p0['representative_F_lower'],matches[0][-1]]==q['guarded_current_F'],'exact normalized rank bound drift')
      if z:=q.get('typed_rank_attachment',q.get('v56_typed_rank_attachment')):
       require(q['no_whole_word_or_POS_change'] and not q['bare_row_changed'],'historical bare/typed identities must remain separate')
       pool(q,z['rank_ordinal'],z['pool_sha256'],ref,z['exact_typed_rank_row'])
      for y in q.get('primary_specialist_locators',[]):independent(y)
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
     for z in [*q.get('printed_base_inventory',[]),*([q['printed_witness']] if q.get('printed_witness') else [])]:
      require(pW[z['record_sha256']]==(z['member'],z['member_sha256'],z['start_line'],z['end_line']),
             'chosen printed lexical branch no longer exact')
     status=cl
    put(q,q['source_sense'] or f'line:{q["source_line"]}:slot:{q["source_slot"]}',status,tag)
  for q,tag in ((q,n['tag']) for n in spec if n['schema']=='de-typed' for q in packets[n['name']]):
   if q['lane']!=lane:continue
   m=q['model'];ref=q['exact_typed_reference'];j=q['rank_recorded_ordinal']
   y=loc(q['exact_recorded_source_locus'],lane);v=q['active_exact_model_scope']; w=loc(v['locus'],lane)
   allow=q.get('accepted_prior_structural_hold_exact_scope')
   if allow:
    require(q['word']=='intervallisch' and allow['table']=='stage643_v33_exact_national_native_scoped_population'
       and allow['classification']=='documentary_role_hold:structural_role_confirmed_only'
       and q['earliest_possible_attestation_or_exclusive_direction_not_inferred'] and q['no_approved_candidate_F_receipt_in_current_export'],
       'existing owner, positive, or unresolved scope may not be overridden')
    p0,=db.execute('select payload from stage643_v33_exact_national_native_scoped_population where model=? and reference=? and reading=?',
                  (m,ref,allow['reading_key'])).fetchone()
    require(sha(p0.encode())==allow['source_proof_sha256'],'original structural hold changed')
   require((y['model'],y['ref'],y['kind'],y['rank_ordinal'],y['pool_sha256'])==(m,ref,'external',j,q['exact_recorded_pool_sha256'])
           and y['proof_links']==([allow] if allow else []) and ref==q['word']+'\t'+q['pos'] and w['word']==v['word'] and
           any(z=={k:v[k] for k in ('scope','sense','model')} for z in w['live_scopes']),'German rank/active export mismatch')
   pool(q,j,q['exact_recorded_pool_sha256'],ref)
   anchor(m,v['scope'],v['sense'],v['word'])
   if z:=q.get('archived_sense_witness'):
    require(z['file_in_archive']=='database/senses.jsonl' and z['sense']==v['sense'] and z['word']==v['word'],'archival sense source scope drift')
    with zipfile.ZipFile(root/'et11.zip') as ar:
     raw=next(x for i,x in enumerate(ar.open('database/senses.jsonl'),1) if i==z['row'])
    jj=json.loads(raw)
    require(sha(raw)==z['row_sha256'] and jj['id']==z['sense'] and z['gloss'] in canon(jj),
            'archival physical exact reference did not replay')
   for z in q.get('physical_legacy_article_witnesses',[]):
    a0,t0=apply_legacy_article('de',z['archive_line'],z['dictionary_slot'],z['raw_sha256'],z['archive_sha256'],
                        q['word'],q['pos'],z['exact_dictionary_scope'],z['glosses'])
    require(flat(z['raw_explicit_formation']) in flat(a0.get('etymology_text','')) and bool(z['numbered_template_positions']),
            'exact German recovered morphological relation not observed')
    numbered_components(a0,z['numbered_template_positions'])
   for x in q['sources']:
    f=doc(x['raw_file'],x['raw_sha256'])
    if x.get('rendered_page_sha256'):
     with tempfile.TemporaryDirectory() as o:
      op=Path(o)/'p'
      subprocess.run(['pdftoppm','-r','170','-f','1','-l','1','-singlefile','-png',str(f),str(op)],check=True,capture_output=True)
      img=op.with_suffix('.png');require(digest(img)==x['rendered_page_sha256'],'original scanned page render drift')
      b=subprocess.run(['tesseract',str(img),'stdout','-l','eng','--psm','3'],check=True,capture_output=True).stdout
      require(sha(b)==x['layout_sha256'],'original scanned page OCR drift')
    elif audit:=x.get('ocr_replay'):
     require(audit['page']==1 and audit['dpi']==150 and audit['ocr']=='tesseract PAGE.png stdout (default eng)',
             'unexpected OCR provenance')
     with tempfile.TemporaryDirectory() as o:
      op=Path(o)/'p'
      subprocess.run(['pdftoppm','-f','1','-l','1','-r','150','-singlefile','-png',str(f),str(op)],check=True,capture_output=True)
      img=op.with_suffix('.png'); require(digest(img)==audit['png_sha256'],'published scan pixel check drift')
      b=subprocess.run(['tesseract',str(img),'stdout'],check=True,capture_output=True).stdout
      require(sha(b)==x['layout_sha256'],'original scan OCR drift')
    elif x.get('layout_sha256'):
     b=subprocess.run(['pdftotext','-layout',str(f),'-'],check=True,capture_output=True).stdout
     require(sha(b)==x['layout_sha256'],'German PDF layout drift')
    else:b=f.read_bytes()
    enc=x.get('source_text_encoding','utf-8')
    require(enc in {'utf-8','latin-1'},'unexpected original text decoding')
    s=b.decode(enc,errors='replace').splitlines()[x['text_line']-1]
    require(x['exact_marker'] in s or x['exact_marker'] in plain(s) or x['exact_marker'] in unescape(re.sub(r'<[^>]*>','',s)),'published German POS/head marker not replayed: '+x['exact_marker'])
   put(q,'de-primary:'+sha(canon(q['sources']).encode()),'documented_exact_typed_german_source_scope',tag)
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
