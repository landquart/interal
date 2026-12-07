#!/usr/bin/env python3
"""Replay strictly localized English STATUS and English/German LIBER documentary roles."""
import tarfile, subprocess, unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v103_exact_state_redeliver_and_liefern'
OLD101={'less':'1e8177df810878c8498c21bd00cc7fdc5e02301543fd623d726474d4d639df8f',
        'cond':'45e8f76bc0555f309a98f5bdce1e5d51b36339f256be7a2085431aa449001926'}
BASE={'less':'4341fb7e7535e6091eaae0d97f537788f6cd0ece9a50e0a1bfc6203a1e3fa403',
      'cond':'49d6cdb27b2273654766be0d3d635489a21b0eecd1f0e64bb619dc5514deeb36'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
 'v101-state-positive.jsonl':('25ed5cf1f6c57a9136b70dbf4ac5e451d62ac4292a8216c0f7337e701d60fa95',5,'en-state-v103','v101'),
 'de-liefern-new-exact-documentary.jsonl':('82a92b8afd08fa562d5b33859f1a60f28439195b38b383863ba57bd01df28141',3,'de-liefern-v103','v101'),
 'en-liber-v100-redeliver-exact-roles.jsonl':('86617da6d02eac8c6e26cc5c1b721e28569f4d98b5013d5716b86efb73bc7096',3,'en-liber-v102','v100')}
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def normalized(s):
 return ' '.join(unicodedata.normalize('NFC', unescape(s)).split()).casefold()
def text(p):
 b=p.read_bytes()
 try: s=b.decode('utf-8')
 except UnicodeDecodeError:
  require(p.suffix=='.html','unexpected non-UTF8 exact non-HTML source: '+p.name)
  s=b.decode('cp1252')
 if p.suffix!='.html':return (normalized(s),)
 return tuple(normalized(re.sub(r'<[^>]+>',j,s))for j in ('',' '))
def run(n,proof,archive,prev,out,lane):
 base=BASE[lane]
 require(not out.exists() and digest(prev)==base and digest(archive)==ARCH,'immutable release source drift')
 G=n/'v91-bulk-exact'/'gcide-0.54.tar.xz'
 gp=digest(G);require(gp=='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42','wrong original dictionary edition')
 GC={}
 def cide(q):
  mem=q['member']
  if mem not in GC:
   with tarfile.open(G,'r:xz') as ar:GC[mem]=ar.extractfile(mem).read()
  b=GC[mem];offset=q['byte_offset'];after=re.search(rb'<ent>',b[offset+1:],re.I)
  stop=q.get('byte_stop',offset+1+after.start()if after else len(b));bb=b[offset:stop]
  if 'member_sha256' in q:require(sha(b)==q['member_sha256'],'original GCIDE source member drift')
  d=list(re.finditer(rb'<def>(.*?)</def>',bb,re.S|re.I))[q['definition_ordinal']]
  require(sha(bb)==q['block_sha256'] and sha(d[1])==q['definition_sha256'],'exact GCIDE physical definition drift')
  if 'definition_byte_offset' in q:require(offset+d.start(1)==q['definition_byte_offset'],'GCIDE byte definition offset drift')
 rows=[]
 for name,(ds,num,directory,version) in PACK.items():
  p=proof/name;require(digest(p)==ds,'immutable proof packet changed')
  v=[x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]
  require(len(v)==(num[lane]if isinstance(num,dict)else num),'wrong evidence packet count')
  rows.extend((x,name,directory,version)for x in v)
 def rank_rows(version):
  p=n/f'active-handoff-{version}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  return digest(p),gzip.open(p,'rb').readlines()
 ranks={v:rank_rows(v)for v in ('v100','v101','v102')}
 now={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']):x for x in map(json.loads,ranks['v102'][1])}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 th=digest(typed)
 require(th=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','frozen physical source census drift')
 keys={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'])for x,_,_,_ in rows}
 typed_positions={}
 for i,b in enumerate(gzip.open(typed,'rb'),1):
  x=json.loads(b);s=x['model'],x['reference'],x['rank_ordinal']
  if x['lane']==lane and s in keys:typed_positions[s]=(i,sha(b),x['source_readings'])
 lookup={x['base_scope']['line'] for x,*_ in rows if 'line' in x.get('base_scope',{})}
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
   if directory=='en-state-v103':
    m,r,k=x['model'],x['reference'],x['rank_ordinal'];word,pos=r.split('\t')
    key=x['reading_key'];a=now[m,r,k]
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'broad evidence payload not supported')
    pa=[g for g in a['proof_links']if g['reading_key']==key]
    if x['classification']=='already_linked':
     require(pa,'skipped PORT proof is no longer in the old ledger')
     continue
    require(not pa,'exact English STATUS reading already reviewed')
    i,rh,px=typed_positions[(m,r,k)]
    matched=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
      (x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],key,x['glosses'],x['literal_formation'])]
    require(len(matched)==1 and not matched[0]['existing_proof_links'],'exact current English physical reading changed')
    ww=x['exact_rank_witnesses'];require(len(ww)==2 and {g['rank_table']for g in ww}==MIRRORS,'two immutable typed rank mirrors missing')
    for g in ww:
     t=g['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(g['database_sha256']==OLD101[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][g['ordinal']])==
           (g['pool_sha256'],g['rank_sha256'],g['row']),'immutable V101 ranking drift')
    require(x['active_base_memberships'] and len(x['active_base_memberships'])<=3,'exact STATUS historical base set changed')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,s0,w0=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
     require((sha(pp.encode()),s0,w0)==(ph,si,w),'active ALTER base scope changed')
    for g in x.get('sources',[])+x.get('shared_historical_branch_sources',[]):
     if 'member' in g:
      require(g['library_archive_sha256']==gp,'frozen printed source edition mismatch')
      p1=n/directory/'source'/g['extract_name']
      require(digest(p1)==g['extract_sha256'],'printed exact grad article bytes changed')
      if g['member'] not in GC:
       with tarfile.open(G,'r:xz') as ar:GC[g['member']]=ar.extractfile(g['member']).read()
      m0=GC[g['member']];b0=p1.read_bytes();require(sha(m0)==g['member_sha256'] and m0[g['byte_offset']:g['byte_offset']+len(b0)]==b0,'original grad article physical byte drift')
      dr=list(re.finditer(rb'<def>(.*?)</def>',b0,re.S|re.I))[g['definition_ordinal']]
      require(sha(dr[1])==g['definition_sha256'],'original grad printed def scope drift')
     else:
      marker=g['locator']
      if g.get('acquisition')=='publisher_text_excerpt_not_original_bytes':
       prefix='Published original article, text view L59: '
       require(g['extract_name']=='microstate.capture.txt' and not g['original_sha256'] and marker.startswith(prefix),'do not present captured source text as original bytes')
       marker=marker.removeprefix(prefix)
      check_sources([dict(path='source/'+g['extract_name'],sha256=g['extract_sha256'],markers=[marker])],directory)
    c=x['classification'];require(c in {'same_first_event_exact_independent_source_reading','hold'},'unknown reading role')
    if not c.startswith('same'):c='hold_'+c
    require((m,r,key) not in output,'duplicate candidate reading')
    output[m,r,key]=dict(lane=lane,language='en',word=word,pos=pos,classification=c,
       frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
    continue
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'];word,pos=r.split('\t')
   q=x['exact_recorded_source_locus'];h,lines=ranks[version];b=lines[q['line']-1];rr=json.loads(b);a=now[m,r,k]
   require(q.get('file_sha256',q.get('export_sha256'))==h and q['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and all(rr[t]==a[t]for t in ('lane','model','ref','kind','rank_ordinal','pool_sha256','current_F_upper')) and
           a['kind']=='external' and a['lane']==lane and a['prior_occurrences']==rr['prior_occurrences'] and
           x['exact_recorded_pool_sha256']==a['pool_sha256'],'current exact comparator drift')
   for t in ('stage643_model_rank','stage643_working_rank'):
    p,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
    stored=json.loads(p)['recorded_competitors'];v0=['external',r,a['old_F_upper'],a['current_F_upper']]
    if t=='stage643_model_rank':
     require(sha(p.encode())==a['pool_sha256'] and stored[k]==v0,'current primary exact ranking drift')
    else:
     require(stored.count(v0)==1,'current working mirror comparison missing or nonunique: '+r)
   z=x['base_scope']
   if 'line' in z:
    bb=L[z['line']];k0=json.loads(bb)
    p,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.sense_id=? and t.model_id=?',(z['id'],m)).fetchone()
    require((z['id'],z['gloss'],z['gloss'])==(k0['id'],k0['gloss'],json.loads(p)['gloss']) and z.get('raw_sha256',z.get('raw_line_sha256')) in {sha(bb),sha(bb.rstrip(b'\n'))},'active exact historical model anchor changed')
   else:
    p,si,w=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(z['scope'],m)).fetchone()
    p0=json.loads(p)
    require((sha(p.encode()),si,w,p0.get('gloss'),p0.get('documented_first_component'))==(z['membership_payload_sha256'],z['sense'],z['word'],z['gloss'],z['first']),'exact German live formation witness changed')
   i,rh,px=typed_positions[(m,r,k)]
   if directory=='de-liefern-v103':
    wr=x['physical_coverage_anchor'];v=x['physical_source_reading'];key=x['direct_reading_key'];sk=v['slot']
    require((i,rh,th)==(wr['line'],wr['row_sha256'],wr['export_sha256']) and v in px and sk['slot'] in (1,4,5) and
      not v['existing_proof_links'] and x['prior_exact_source_anchor'] in a['proof_links'] and x['no_nondeformation_inferred'] and
      key==f"{v['source_edition']}:{v['physical_line']}:{sk['slot']}",'exact German liefern subreading or earlier protected hold drift')
    c='hold_earliest_formation_documented_form_admissibility_unresolved'
    for q in x['source_pin']:
     check_sources([dict(path=q['path'],sha256=q['raw_sha256'],markers=q['markers'])],directory)
   elif directory=='en-liber-v102':
    key=x['source_sense'];c=x['classification']
    require(x['no_rank_admission_or_frequency_changes'] and x['other_readings_remain_open'] and not any(g['reading_key']==key for g in a['proof_links']),'exact redeliver role already reviewed or expanded')
    exact=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
                             (x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],key,x['exact_gloss'],x['source_etymology'])]
    require(len(exact)==1 and not exact[0]['existing_proof_links'],'exact current redeliver source reading drift')
    require(x['protected_prior_unchanged']==a['proof_links'],'previous known redelivery reading changed')
    check_sources(x['sources'],directory)
    if x.get('approved_original_archive'):cide(x['approved_original_archive'])
    w0=x['mathematical_witness_priority_only']
    require(w0['retained_in_pool'] and w0['no_global_certification'] and w0['external_upper_F']==a['current_F_upper'] and
     w0['cannot_outrank_this_witness']==(w0['external_upper_F']<w0['lower_F']) and
     db.execute('select 1 from binding b join membership m on m.id=b.membership_id where m.lexeme_id=? and b.model_id=? and b.F_lower=?',
        (w0['admitted_exact_witness'],m,w0['lower_F'])).fetchone(),'scope-specific redelivery frequency witness changed')
   else:raise ValueError('unknown reviewer source branch')
   require((m,r,key) not in output,'duplicate candidate reading')
   output[m,r,key]=dict(lane=lane,language=a['language'],word=word,pos=pos,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==11,'wrong exact reviewed scope count')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
