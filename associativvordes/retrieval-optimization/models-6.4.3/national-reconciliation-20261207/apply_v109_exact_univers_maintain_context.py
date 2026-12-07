#!/usr/bin/env python3
"""Replay independent docs and exact current scope links for three historical stem cohorts."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v109_exact_univers_maintain_context'
BASE={'less':'66a96d38c507fdf1bbcb0771d62d0397ad877a409cd479d189c1bc016d812dba',
      'cond':'dad774e0fd05040e9eeba0ab4397b2dcf11c42d35dcc9dbc529fce2e23739df3'}
V107={'less':'241663b46420807fe12c02192697c0c45b4685a985bcaa478a292e970b1465a1',
      'cond':'abce3c4b3ceb5deac35c72453f1bfe4119a78e1971e46e67e9ee8d9a135ff6a6'}
PACK={
 'en-univers-v109':('v107-univers-positive.jsonl','20292249af80c97f0f509e5e34ff2ccb833a9c64181027c22f74acb05a10511b',4,10),
 'en-maintain-v109':('en-maintain-v107-exact-roles.jsonl','447f99d9aa6d9b9c85838639300653f44f4c3dd6aecab9366e1c5b76fe11f3b8',1,5),
 'de-typed-batch-v110':('de-kontext-new-exact.jsonl','70add8df555e65fd72644c52ad3e12cc7cb690c0c80ca1f4af13738032414d52',3,3)}
sha=lambda b:hashlib.sha256(b).hexdigest()
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 rows=[]
 for directory,(name,d,a,b) in PACK.items():
  p=proof/name;require(digest(p)==d,'exact review packet changed')
  rr=[x for x in map(json.loads,p.read_bytes().splitlines()) if x['lane']==lane]
  require(len(rr)==(a if lane=='less'else b),'exact review packet multiplicity')
  rows.extend((directory,x)for x in rr)
 ans={}; asset={}; sources={}; members={}
 def raw(p,q):
  if p not in sources:sources[p]=digest(p)
  require(sources[p]==q,'source byte digest drift: '+str(p))
 def read(p,o):
  if p not in asset:asset[p]=(digest(p),gzip.open(p,'rb').readlines())
  hh,lines=asset[p];b=lines[o['line']-1]
  require(o.get('export_sha256',o.get('file_sha256'))==hh and o['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))},'independently pinned source locator moved')
  return json.loads(b)
 def marker(p,d,markers):
  raw(p,d)
  samples=text(p)
  if p.suffix=='.html':
   from html.parser import HTMLParser
   class Page(HTMLParser):
    def __init__(self):super().__init__(convert_charrefs=True);self.a=[]
    def handle_data(self,d):self.a.append(d)
   pp=Page();pp.feed(p.read_text(encoding='utf-8'));samples=(*samples,normalized(' '.join(pp.a)),normalized(''.join(pp.a)))
  require(all(any(normalized(s) in v for v in samples) for s in markers),'exact source locus moved '+str(p)+' '+repr(markers))
 def gmember(m,h):
  if m not in members:
   g=n/'v91-bulk-exact/gcide-0.54.tar.xz';raw(g,GC)
   with tarfile.open(g,'r:xz')as a:members[m]=a.extractfile(m).read()
  b=members[m];require(sha(b)==h,'GCIDE member SHA drift');return b
 h7=n/f'active-handoff-v107/{lane}'
 h8=n/f'active-handoff-v108/{lane}'
 rank7=h7/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank8=h8/f'{lane}-exact-recorded-competition.jsonl.gz'
 q8={(a['model'],a['ref'],a['rank_ordinal']):a for a in map(json.loads,gzip.open(rank8,'rb'))if a['kind']=='external'}
 cv=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 raw(cv,'5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28')
 loc={(a['model'],a['reference'],a['rank_ordinal']):a for a in map(json.loads,gzip.open(cv,'rb'))if a['lane']==lane}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db,zipfile.ZipFile(archive)as ar:
  lines=ar.read('database/senses.jsonl').splitlines(keepends=True)
  def base(m,mid):
   return db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
  def exact_current(m,r,k,a):
   pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   require(sha(pp.encode())==a['pool_sha256'] and json.loads(pp)['recorded_competitors'][k]==['external',r,a['old_F_upper'],a['current_F_upper']],'current exact ranking witness drift')
  for directory,x in rows:
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'];word,pos=r.split('\t');now=q8[m,r,k]
   exact_current(m,r,k,now)
   if directory=='en-univers-v109':
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'unlicensed broad scope')
    us=(x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],x['reading_key'],x['glosses'],x['literal_formation'])
    rr=x['exact_rank_witnesses'];require(len(rr)==2 and {g['rank_table']for g in rr}==MIRRORS,'two immutable exact rank mirrors required')
    for z in rr:
     t=z['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(z['database_sha256']==V107[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][z['ordinal']])==
         (z['pool_sha256'],z['rank_sha256'],z['row']),'immutable universus exact mirrors changed')
    require(x['active_base_memberships'],'no documented active universus anchor')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,zs,zz=base(m,mid);require((sha(pp.encode()),zs,zz)==(ph,si,w),'universus base differs')
    for s in x['sources']+x['shared_historical_branch_sources']:
     p=n/directory/'source'/s['extract_name']
     if 'member' in s:
      b=gmember(s['member'],s['member_sha256']); z=p.read_bytes();off=s['byte_offset']
      require(s['library_archive_sha256']==GC and sha(z)==s['extract_sha256'] and z==b[off:off+len(z)],'exact Webster physical article drift')
      defs=re.findall(rb'<def>(.*?)</def>',z,re.S|re.I);require(sha(defs[s['definition_ordinal']])==s['definition_sha256'],'exact Webster physical definition drift')
     elif s.get('acquisition')=='publisher_text_excerpt_not_original_bytes':
      pref='Original OER article, publisher text capture: '
      require(s['original_sha256'] is None and s['locator'].startswith(pref),'text witness cannot impersonate original bytes')
      marker(p,s['extract_sha256'],[s['locator'].removeprefix(pref)])
     else:
      if s['physical_page']:
       og=p.with_name(p.name.removesuffix('.page.txt'));raw(og,s['original_sha256']);pg=s['physical_page']
       actual=[subprocess.check_output(['pdftotext','-f',str(pg),'-l',str(pg),opt,str(og),'-'])for opt in ('-layout','-raw')]
       require(p.read_bytes() in actual,'exact rendered printed page drift')
      else:require(s['original_sha256']==s['extract_sha256'],'printed HTML provenance')
      marker(p,s['extract_sha256'],[s['locator']])
    cls=x['classification'];la='en'
   elif directory=='en-maintain-v109':
    old=read(rank7,x['exact_recorded_source_locus'])
    require(old==now and old['proof_links']==x['protected_prior_unchanged'] and x['exact_recorded_pool_sha256']==now['pool_sha256'] and
        x['no_rank_admission_or_frequency_changes'] and x['no_new_positive_typed_F_witness'] and x['other_readings_remain_open'],'exact MANU/TEN proof scope changed')
    us=(x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],x['source_sense'],x['exact_gloss'],x['source_etymology'])
    a=x['base_scope'];bb=lines[a['archive_sense_line']-1];bp,si,_=base(m,a['live_scope'])
    require(si==a['id'] and a['archive_sense_line_sha256'] in {sha(bb),sha(bb.rstrip(b'\n'))} and
        json.loads(bb)['gloss']==json.loads(bp)['gloss']==a['gloss'],'exact MANU/TEN active archive evidence changed')
    for s in x['sources']:
     if 'member' in s:
      b=gmember(s['member'],s['member_sha256'])[s['byte_offset']:s['byte_stop']]
      require(s['archive_sha256']==GC and sha(b)==s['block_sha256'],'approved Webster section changed')
      for tag,lab in ((b'ety','etymology_sha256_list'),(b'def','definition_sha256_list')):
       require([sha(z)for z in re.findall(rb'<'+tag+rb'>(.*?)</'+tag+rb'>',b,re.S)]==s[lab],'exact Webster scope changed')
     else:marker(n/directory/s['path'],s['body_sha256'],s['markers'])
    cls=x['classification'];la='en'
   else:
    old=read(rank7,x['exact_recorded_source_locus'])
    require(old==now and old['proof_links']==x['local_previous_role'] and now['pool_sha256']==x['exact_recorded_pool_sha256'] and
        x['no_admission_frequency_rank_mutation'],'same-context rank/proof context changed')
    known=read(cv,x['physical_coverage_anchor'])
    require(known==loc[m,r,k] and x['physical_source_reading'] in known['source_readings'],'exact original German slot mismatch')
    z=x['physical_source_reading'];key=x['direct_reading_key']
    require(key==f"{z['source_edition']}:{z['physical_line']}:{z['slot']['slot']}" and z['slot']['id'] is None,'unlicensed source key')
    us=(z['physical_line'],z['source_edition'],z['raw_sha256'],z['slot']['slot'],key,z['slot']['glosses'],z['formation_literal'])
    b=read(h7/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz',x['base_scope_current_locus'])
    require(any(t['model']==m and t['scope']==x['base_scope'] for t in b['live_scopes']) and base(m,x['base_scope']),'active exact German parent mismatch')
    for s in x['source_pin']:
     p=n/directory/s['path'];raw(p,s['raw_sha256'])
     if 'pdf_pages' in s:
      a,b=s['pdf_pages']
      bb=subprocess.check_output(['pdftotext','-layout','-f',str(a),'-l',str(b),str(p),'-'])
      tf=subprocess.check_output(['pdftotext','-layout',str(p),'-'])
      require(sha(tf)==s['text_sha256'] and all(z in bb for z in (b'Definition 6.6',b'Definition 6.8',b'kontextsensitiv',b'kontextfrei')),
              'printed formal-language distinction source changed')
     else:marker(p,s['raw_sha256'],s['markers'])
    cls=x['status'];la='de'
   key=us[4]
   matches=[v for v in loc[m,r,k]['source_readings']if
           (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id']or f"{v['source_edition']}:{v['physical_line']}:{v['slot']['slot']}",v['slot']['glosses'],v['formation_literal'])==us]
   if lane=='less' and r=='universalist\tnoun' and key=='en-universalist-en-noun-MIO1i3-J':
    oldproof=[g for g in now['proof_links']if g['reading_key']==key]
    require(len(matches)==1 and oldproof==matches[0]['existing_proof_links'] and
      len(oldproof)==1 and oldproof[0]['source_proof_sha256']=='0a0c226c0552f52cf4ae5aecc6ef731a7b3675ddc39898d2ccc1ffae32414934',
      'pre-existing less universalist proof not pinned')
    continue  # independent corroboration, never a new documentary slot
   require(len(matches)==1 and not matches[0]['existing_proof_links'] and not any(g['reading_key']==key for g in now['proof_links'])
    and not matches[0]['slot']['form_of'] and not matches[0]['slot']['alt_of'],'inexact or double-counted source scope')
   require((m,r,key) not in ans,'duplicate scope')
   ans[m,r,key]=dict(lane=lane,language=la,word=word,pos=pos,classification=cls,
     rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)=={'less':7,'cond':18}[lane],'exact scope count, excluding confirmed less duplicate')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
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
