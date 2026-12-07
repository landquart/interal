#!/usr/bin/env python3
"""Replay four independent exact historical source groups with strictly scoped proof."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v111_exact_factor_state_and_national_proofs'
BASE={'less':'84cfbcbbd1f7917bed1d886c8fd107210c6b61f1cc18361a02eb6b7f2206ffb1',
      'cond':'c2367f0cfd24344c8ca84204cd8d9c5a9a7f1c9eb535ffcfb01678f462cc934e'}
V108={'less':'66a96d38c507fdf1bbcb0771d62d0397ad877a409cd479d189c1bc016d812dba',
      'cond':'dad774e0fd05040e9eeba0ab4397b2dcf11c42d35dcc9dbc529fce2e23739df3'}
PACK={
 'en-factor-v111':('v108-factor-positive.jsonl','116858f29e6d944e5362a3ffaf4a4c8df6a1d85e09d572cfd0e3398bdf01548a',5,8),
 'en-agg-v111':('en-aggression-v108-exact-roles.jsonl','fda1fddbf6ef5075a35239e8508b374a4e6bda7ed88cf272a13dfbd20aaa0fe7',0,8),
 'de-staat-v111':('de-fresh-staat-physical.jsonl','9386d57743c4b5a8c4829f9f2b5f37721ad2cbdee637503d552e35074852e0de',5,5),
 'en-anim-v111':('en-anim-v111-exact-scopes.jsonl','d0c231b59ff03c7ecb828d71e0b8aa256a6531777589f8b3963d89ef66a2b2af',2,2)}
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
 h7=n/f'active-handoff-v108/{lane}'
 h8=n/f'active-handoff-v110/{lane}'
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
   if directory=='en-factor-v111':
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'unlicensed broad scope')
    us=(x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],x['reading_key'],x['glosses'],x['literal_formation'])
    rr=x['exact_rank_witnesses'];require(len(rr)==2 and {g['rank_table']for g in rr}==MIRRORS,'two immutable exact rank mirrors required')
    for z in rr:
     t=z['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(z['database_sha256']==V108[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][z['ordinal']])==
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
      require(s['original_sha256'] is None and s['extract_name']=='cwi.capture.txt','text witness cannot impersonate original bytes')
      marker(p,s['extract_sha256'],[s['locator']])
     else:
      if s['physical_page']:
       og=p.with_suffix('.pdf');raw(og,s['original_sha256']);pg=s['physical_page']
       actual=[subprocess.check_output(['pdftotext','-f',str(pg),'-l',str(pg),opt,str(og),'-'])for opt in ('-layout','-raw')]
       require(p.read_bytes() in actual or any(normalized(s['locator']) in normalized(v.decode()) for v in actual),'exact rendered printed page drift')
      else:require(s['original_sha256']==s['extract_sha256'],'printed HTML provenance')
      marker(p,s['extract_sha256'],[s['locator']])
    cls=x['classification'];la='en'
   elif directory=='en-agg-v111':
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
     else:marker(n/directory/s['path'],s['body_sha256'],s['markers'])
    w=x['approved_independent_same_model_witness']
    vx,=db.execute('select m.lexeme_id from membership m join binding t on t.membership_id=m.id where m.id=? and t.model_id=?',(w['scope'],m)).fetchone()
    rp,=db.execute('select payload from stage643_model_rank where model=?',(m,)).fetchone()
    j1,=[v for v in json.loads(rp)['documented_candidates']if v['lexeme']==vx]
    require(j1['F'][0]==w['F_lower'] and now['current_F_upper']==x['current_F_upper']<w['F_lower'] and
            w['strict_order_only'],'exact independent GRAD frequency witness drift')
    cls=x['classification'];la='en'
   elif directory=='en-anim-v111':
    require(x['rank_lock']==now and x['prior_proof_links_preserved']==now['proof_links'] and
       x['old_prior_links_preserved']==now['prior_occurrences'] and x['archive_sha256']==ARCH and
       x['no_membership_rank_frequency_mutation'] and x['proof_is_scoped_not_suitmation_reopened'],'ANIM exact ranking context changed')
    f=x['original_frozen_target'];p=n/directory/f['file'];raw(p,f['raw_sha256']);jb=json.loads(p.read_bytes())
    s=x['source_slot'];slot=jb['senses'][s['slot']]
    require((jb['word'],jb['pos'],jb.get('etymology_text'),slot['id'],slot['glosses'])==(word,pos,f['etymology'],s['id'],s['glosses']),
       'ANIM exact frozen source drift')
    us=(f['line'],'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99',f['raw_sha256'],s['slot'],s['id'],s['glosses'],f['etymology'])
    for s in x['gcide']:
     p=n/directory/s['file'];raw(p,s['raw_sha256']);b=gmember(s['member'],s['member_sha256']);off=s['offset0']
     require(s['archive_sha256']==GC and len(p.read_bytes())==s['length'] and p.read_bytes()==b[off:off+s['length']],'ANIM physical original article SHA changed')
    for s in x['same_root_roles_remain_distinct'].values():
     b=ar.read(s['member']);br=b.splitlines(keepends=True)[s['line1']-1]
     require(sha(b)==s['member_sha256'] and s['line_sha256'] in {sha(br),sha(br.rstrip(b'\n'))} and json.loads(br)==s['record'],'distinct archived ANIM role altered')
    require(base(m,'et11:membership:1780') and not base(m,'et11:membership:1784'),'process and agent suddenly merged')
    for s in x['independent_original_public']:
     p=n/directory/s['file'];raw(p,s['sha256']);require(p.stat().st_size==s['size'],'original public text length mismatch')
     if s['url'].endswith('#page=185'):
      ss=subprocess.check_output(['pdftotext','-layout','-f','185','-l','185',str(p),'-'])
      require(b'aptitude to a reanimation' in ss,'exact Hall original source page changed')
    cls=x['status'];la='en'
   else:
    old=read(rank7,x['exact_recorded_source_locus'])
    require(old==now and old['proof_links']==x.get('local_previous_role',[]) and now['pool_sha256']==x['exact_recorded_pool_sha256'] and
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
   if directory=='en-anim-v111' and lane=='less':
    oldproof=[g for g in now['proof_links']if g['reading_key']==key]
    expect={'disanimation':'7ff0990eb0f6b8c0ba988c9251a89f8d203e1d77fcf127822bf084ef06902f95',
            'reanimation':'a025fd232bb848f0013e97e7a3ac9406eb4deffd4e5c63d9a3c7aa9e29d71de6'}
    require(len(matches)==1 and oldproof==matches[0]['existing_proof_links'] and
      len(oldproof)==1 and oldproof[0]['source_proof_sha256']==expect[word],'pre-existing staged ANIM proof not pinned')
    continue  # preserve already-known less proof; not another release position
   require(len(matches)==1 and not matches[0]['existing_proof_links'] and not any(g['reading_key']==key for g in now['proof_links'])
    and not matches[0]['slot']['form_of'] and not matches[0]['slot']['alt_of'],'inexact or double-counted source scope')
   require((m,r,key) not in ans,'duplicate scope')
   ans[m,r,key]=dict(lane=lane,language=la,word=word,pos=pos,classification=cls,
     rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)=={'less':10,'cond':23}[lane],'exclude two previously exact less ANIM source slots')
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
