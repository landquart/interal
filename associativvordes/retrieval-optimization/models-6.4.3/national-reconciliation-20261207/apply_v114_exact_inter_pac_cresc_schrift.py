#!/usr/bin/env python3
"""Replay exact INTER/RUP, FAC adverb, CRESC and native SCHRIFT source scopes."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v114_exact_inter_pac_cresc_schrift'
BASE={'less':'3653f3623c02353a7d41db603dc895d1f077ef3b577ac5a5d285db6898a9440f',
      'cond':'7344907c6e588a59a3531afa2d5c05e1c48faa14c03d0aafba1826d6fe110afd'}
V112={'less':'310008de796209702028bbe399488ed137bd1d73714874ddf06645530ecb36cc',
      'cond':'c1ce8c4cebe767e3b399a79766bab29c599c3934b3b1fe957ca4ebfbb977f9bc'}
PACK=(
 ('en-inter-rup-v114','v112-inter-rup-positive.jsonl','0d68fc4048467459f473727bb1ebcd2b6c5034aa1ca0081b277fae66148d705e',0,6),
 ('en-pac-beat-v114','en-pac-beat-v112-exact-roles.jsonl','9e81a18ac151f8302f6f62bbc26943950733c2a47eaa0f4ec98e68117de4f585',0,3),
 ('de-schrift-v114','de-umschrift-fresh-three-slots.jsonl','bfad7fcd00d6b44e01bae656228d92cdd15cbf58b4f1b2f04e6d3a2b7cbe7405',3,3),
 ('en-cresc-v114','en-cresc-v114-new-exact-scopes.jsonl','bb80d97757770a8683967062f3ee9a18c0b08821a059fcd92200dedcce793888',1,4))
sha=lambda b:hashlib.sha256(b).hexdigest()
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 rows=[]
 for directory,name,d,a,b in PACK:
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
 h7=n/f'active-handoff-v112/{lane}'
 h8=n/f'active-handoff-v113/{lane}'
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
   m,r,k=x['model'],x.get('ref',x.get('reference',x.get('rank_lock',{}).get('ref'))),x.get('rank_ordinal',x.get('rank_lock',{}).get('rank_ordinal'));word,pos=r.split('\t');now=q8[m,r,k]
   exact_current(m,r,k,now)
   if directory=='en-inter-rup-v114':
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'unlicensed broad scope')
    us=(x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],x['reading_key'],x['glosses'],x['literal_formation'])
    rr=x['exact_rank_witnesses'];require(len(rr)==2 and {g['rank_table']for g in rr}==MIRRORS,'two immutable exact rank mirrors required')
    for z in rr:
     t=z['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(z['database_sha256']==V112[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][z['ordinal']])==
         (z['pool_sha256'],z['rank_sha256'],z['row']),'immutable universus exact mirrors changed')
    require(x['active_base_memberships'],'no documented active universus anchor')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,zs,zz=base(m,mid);require((sha(pp.encode()),zs,zz)==(ph,si,w),'universus base differs')
    for s in x['sources']+x['shared_historical_branch_sources']:
     p=n/directory/'source'/s['extract_name']
     if 'member' in s:
      b=gmember(s['member'],s['member_sha256']); z=p.read_bytes();off=s['byte_offset']
      require(s['library_archive_sha256']==GC and sha(z)==s['extract_sha256'] and z==b[off:off+len(z)],'exact Webster physical article drift')
      if 'definition_ordinal'in s:
       defs=re.findall(rb'<def>(.*?)</def>',z,re.S|re.I);require(sha(defs[s['definition_ordinal']])==s['definition_sha256'],'exact Webster physical definition drift')
      else:
       es=re.findall(rb'<ety>(.*?)</ety>',z,re.S|re.I)
       require(any(sha(y)==s['etymology_sha256'] for y in es),'exact Webster physical etymology drift')
     elif s.get('acquisition')=='publisher_text_excerpt_not_original_bytes':
      require(s['original_sha256'] is None and s['extract_name'] in {'hansard.capture.txt','museum.capture.txt'},'text witness cannot impersonate original bytes')
      marker(p,s['extract_sha256'],[s['locator']])
     else:
      if s.get('physical_page'):
       og=p.with_suffix('.pdf');raw(og,s['original_sha256']);pg=s['physical_page']
       actual=[subprocess.check_output(['pdftotext','-f',str(pg),'-l',str(pg),opt,str(og),'-'])for opt in ('-layout','-raw')]
       require(p.read_bytes() in actual or any(normalized(s['locator']) in normalized(v.decode()) for v in actual),'exact rendered printed page drift')
      else:require(s['original_sha256']==s['extract_sha256'],'printed HTML provenance')
      marker(p,s['extract_sha256'],[s['locator']])
    cls=x['classification'];la='en'
   elif directory=='en-pac-beat-v114':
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
       if lab in s:require([sha(z)for z in re.findall(rb'<'+tag+rb'>(.*?)</'+tag+rb'>',b,re.S)]==s[lab],'exact Webster scope changed')
     else:
      p=n/directory/s['path']
      if 'pdf_file_page' in s:
       raw(p,s['body_sha256']);pg=s['pdf_file_page']
       bb=subprocess.check_output(['pdftotext','-layout','-f',str(pg),'-l',str(pg),str(p),'-'])
       require(sha(bb)==s['text_layout_sha256'] and normalized(s['marker']) in normalized(bb.decode()),'UCL physical citation drift')
      else:marker(p,s['body_sha256'],s['markers'])
    w=x['approved_independent_same_model_witness']
    vx,=db.execute('select m.lexeme_id from membership m join binding t on t.membership_id=m.id where m.id=? and t.model_id=?',(w['scope'],m)).fetchone()
    rp,=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()
    j1,=[v for v in json.loads(rp)['documented_candidates']if v['lexeme']==vx]
    require(j1['F'][0]==w['F_lower'] and now['current_F_upper']==x['current_F_upper']<w['F_lower'] and
            w['strict_order_only'],'exact independent GRAD frequency witness drift')
    cls=x['classification'];la='en'
   elif directory=='en-cresc-v114':
    require(x['rank_lock']==now and x['prior_proof_links_preserved']==now['proof_links'] and
       x['old_prior_links_preserved']==now['prior_occurrences'] and x['archive_sha256']==ARCH and
       x['no_rank_no_frequency_no_admission_no_merge'],'FORM exact ranking context changed')
    for s in x['webster_loci']:
     p=n/directory/s['file'];raw(p,s['raw_sha256']);b=gmember(s['member'],s['member_sha256']);off=s['offset0']
     require(s['archive_sha256']==GC and len(p.read_bytes())==s['length'] and p.read_bytes()==b[off:off+s['length']],'FORM original Webster exact article moved')
    for k0 in ('active_anchor_scope_not_replaced','active_sense_not_replaced'):
     s=x[k0];b=ar.read(s['member']);bb=b.splitlines(keepends=True)[s['line1']-1]
     require(sha(b)==s['member_sha256'] and s['line_sha256'] in {sha(bb),sha(bb.rstrip(b'\n'))} and json.loads(bb)==s['record'],'FORM exact anchor archived ID changed')
    bpa,si,_=base(m,x['active_anchor_scope_not_replaced']['record']['id'])
    require(si==x['active_sense_not_replaced']['record']['id'] and json.loads(bpa)['gloss']==x['active_sense_not_replaced']['record']['gloss'],
       'exact active FORM base unavailable')
    for s in x['independent_public']:
     p=n/directory/s['file'];raw(p,s['sha256']);require(p.stat().st_size==s['size'],'raw publisher source length drift')
    for role in x['exact_roles']:
     f=role['native_head'];p=n/directory/f['file'];raw(p,f['raw_sha256']);jb=json.loads(p.read_bytes())
     require((jb['word'],jb['pos'],jb.get('etymology_text'))==(word,pos,f['etymology']),'FORM exact native source lexical identity drift')
     for z in role['exact_frozen_slots']:
      ss=jb['senses'][z['slot']];key=z['id']
      require((ss['id'],ss['glosses'])==(z['id'],z['glosses']),'exact native FORM definition drift')
      match=[v for v in loc[m,r,k]['source_readings']if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'])==
        (f['line'],'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',f['raw_sha256'],z['slot'],key,z['glosses'])]
      require(len(match)==1 and not ss.get('alt_of') and not ss.get('form_of'),'FORM physical role not a single original typed reading')
      old=[g for g in now['proof_links']if g['reading_key']==key]
      if lane=='less' and r=='concretize\tverb':
       known={
        'en-concretize-en-verb-kbCd4QAB':'a8e211cc88154e9d81ac8fe77f75188a249f9e510ada0e1d721044aae78266dc',
        'en-concretize-en-verb-y34UIdBj':'af97af01cdec392ffc35e898ceff0667981466b7f616d355ee2b1f8b4582db7b'}
       require(len(old)==1 and old==match[0]['existing_proof_links'] and old[0]['source_proof_sha256']==known[key],
            'existing earlier exact concretize role drift')
       continue
      require(not old and not match[0]['existing_proof_links'] and (m,r,key) not in ans,'scope twice credited')
      ans[m,r,key]=dict(lane=lane,language='en',word=word,pos=pos,classification=role['classification'],
          rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,
          underlying_source=x,verified_exact_role=role)
    continue
   else:
    old=read(rank7,x['exact_recorded_source_locus'])
    require(old==now and now['pool_sha256']==x['exact_recorded_pool_sha256'] and
        x['no_admission_frequency_rank_mutation'],'same-context rank/proof context changed')
    known=read(cv,x['physical_coverage_anchor'])
    require(known==loc[m,r,k] and ('physical_source_reading' not in x or x['physical_source_reading'] in known['source_readings']),'exact original German slot mismatch')
    original_only='physical_source_reading' not in x
    if not original_only:
     z=x['physical_source_reading'];key=x['direct_reading_key']
     require(key==f"{z['source_edition']}:{z['physical_line']}:{z['slot']['slot']}" and z['slot']['id'] is None,'unlicensed source key')
     us=(z['physical_line'],z['source_edition'],z['raw_sha256'],z['slot']['slot'],key,z['slot']['glosses'],z['formation_literal'])
    else:
     require(x['status']=='exact_original_publisher_only_no_frozen_physical_locus' and not known['source_readings'] and word in {'Salatsauce','Salatteller'},
       'only original evidence, no frozen lemma adapted')
    b=read(h7/f'{lane}-approved-lexeme-frequency-intervals.jsonl.gz',x['base_scope_current_locus'])
    require(any(t['model']==m and t['scope']==x['base_scope'] for t in b['live_scopes']) and base(m,x['base_scope']),'active exact German parent mismatch')
    for s in x['source_pin']:
     p=n/directory/s['path'];raw(p,s['raw_sha256'])
     if s.get('physical_page'):
      pg=s['physical_page'];bb=subprocess.check_output(['pdftotext','-layout','-f',str(pg),'-l',str(pg),str(p),'-'])
      require(sha(bb)==s['text_sha256'] and all(normalized(z) in normalized(bb.decode())for z in s['markers']),'original cookbook physical lexical locus changed')
      key='de-original-only:'+s['text_sha256']+':'+word
     else:marker(p,s['raw_sha256'],s['markers'])
    cls=x['status'];la='de'
    if original_only:
     require(not any(g['reading_key']==key for g in now['proof_links']) and (m,r,key) not in ans,'duplicate original-only lexical witness')
     ans[m,r,key]=dict(lane=lane,language=la,word=word,pos=pos,classification=cls,
         rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,
         underlying_source=x,physical_original_not_frozen_scope=True)
     continue
   key=us[4]
   matches=[v for v in loc[m,r,k]['source_readings']if
           (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id']or f"{v['source_edition']}:{v['physical_line']}:{v['slot']['slot']}",v['slot']['glosses'],v['formation_literal'])==us]
   require(len(matches)==1 and not matches[0]['existing_proof_links'] and not any(g['reading_key']==key for g in now['proof_links'])
    and not matches[0]['slot']['form_of'] and not matches[0]['slot']['alt_of'],'inexact or double-counted source scope')
   require((m,r,key) not in ans,'duplicate scope')
   ans[m,r,key]=dict(lane=lane,language=la,word=word,pos=pos,classification=cls,
     rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)=={'less':3,'cond':17}[lane],'exact FORM slots plus exact independent cohorts, not rank head counts')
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
