#!/usr/bin/env python3
"""Replay strictly localized PED and German historical stem-vowel documentary roles."""
import tarfile, subprocess, unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v102_exact_ped_and_stem_vowel_roles'
OLD100={'less':'3ec732ab006b22b7ebb897858c02388a2f9fbf7c63d2bcf45cc20f344e4f4a19',
        'cond':'3767beb18cad59394615ab3d58c4d9151612d71760c11e26b0149b53c4649958'}
BASE={'less':'1e8177df810878c8498c21bd00cc7fdc5e02301543fd623d726474d4d639df8f',
      'cond':'45e8f76bc0555f309a98f5bdce1e5d51b36339f256be7a2085431aa449001926'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
 'v100-ped-positive.jsonl':('441e8c23c5271fc41b58b513242810d8bd0c39ed87d8d87382df6bc02ee04b95',2,'en-ped-v102','v100'),
 'de-bindevokal-slot1-exact.jsonl':('da0d92764fffa3e42d050bb37e619a373eb7c7cffaba221136c7ee089c08b468',1,'de-voc-v102','v100')}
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
 ranks={v:rank_rows(v)for v in ('v100','v101')}
 now={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']):x for x in map(json.loads,ranks['v101'][1])}
 typed=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
 th=digest(typed)
 require(th=='5af5b09cdbaaebd1223035bb8e5b37399dd7cae51f622ee3c637dd8013393a28','frozen physical source census drift')
 keys={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'])for x,_,_,_ in rows}
 typed_positions={}
 for i,b in enumerate(gzip.open(typed,'rb'),1):
  x=json.loads(b);s=x['model'],x['reference'],x['rank_ordinal']
  if x['lane']==lane and s in keys:typed_positions[s]=(i,sha(b),x['source_readings'])
 lookup={x['base_scope']['line'] for x,*_ in rows if 'base_scope' in x}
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
   if directory=='en-ped-v102':
    m,r,k=x['model'],x['reference'],x['rank_ordinal'];word,pos=r.split('\t')
    key=x['reading_key'];a=now[m,r,k]
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'],'broad evidence payload not supported')
    pa=[g for g in a['proof_links']if g['reading_key']==key]
    if x['classification']=='already_linked':
     require(pa,'skipped PORT proof is no longer in the old ledger')
     continue
    require(not pa,'exact PED reading already reviewed')
    i,rh,px=typed_positions[(m,r,k)]
    matched=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
      (x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],key,x['glosses'],x['literal_formation'])]
    require(len(matched)==1 and not matched[0]['existing_proof_links'],'exact current English physical reading changed')
    ww=x['exact_rank_witnesses'];require(len(ww)==2 and {g['rank_table']for g in ww}==MIRRORS,'two immutable typed rank mirrors missing')
    for g in ww:
     t=g['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(g['database_sha256']==OLD100[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][g['ordinal']])==
           (g['pool_sha256'],g['rank_sha256'],g['row']),'immutable V100 ranking drift')
    require(x['active_base_memberships'] and len(x['active_base_memberships'])<=3,'exact PED historical base set changed')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,s0,w0=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
     require((sha(pp.encode()),s0,w0)==(ph,si,w),'active PED base scope changed')
    for g in x.get('sources',[])+x.get('shared_historical_branch_sources',[]):
     if 'member' in g:
      require(g['library_archive_sha256']==gp,'frozen printed source edition mismatch')
      p1=n/directory/'source'/g['extract_name']
      require(digest(p1)==g['extract_sha256'],'printed exact grad article bytes changed')
      if g['member'] not in GC:
       with tarfile.open(G,'r:xz') as ar:GC[g['member']]=ar.extractfile(g['member']).read()
      m0=GC[g['member']];b0=p1.read_bytes();require(sha(m0)==g['member_sha256'] and m0[g['byte_offset']:g['byte_offset']+len(b0)]==b0,'original grad article physical byte drift')
      if 'definition_ordinal' in g:
       dr=list(re.finditer(rb'<def>(.*?)</def>',b0,re.S|re.I))[g['definition_ordinal']]
       require(sha(dr[1])==g['definition_sha256'],'original printed definition scope drift')
      else:
       literal=normalized(re.sub(rb'<[^>]+>',b' ',b0).decode('latin1'))
       require(normalized(g['locator'])in literal,'original early foot-related lexical source marker missing')
     else:check_sources([dict(path='source/'+g['extract_name'],sha256=g['extract_sha256'],markers=[g['locator']])],directory)
    c=x['classification'];require(c in {'same_first_event_exact_independent_source_reading','hold'},'unknown reading role')
    if not c.startswith('same'):c='hold_'+c
    require((m,r,key) not in output,'duplicate candidate reading')
    output[m,r,key]=dict(lane=lane,language='en',word=word,pos=pos,classification=c,
       frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
    continue
   m,r,k=x['model'],x['ref'],x['rank_ordinal'];word,pos=r.split('\t')
   require(directory=='de-voc-v102' and r=='Bindevokal\tnoun' and m=='stage643:model:voc:de:latin-pivot:uocalis','only one exact underlying German stem-vowel scope may be replayed')
   q=x['exact_recorded_source_locus'];h,lines=ranks[version];b=lines[q['line']-1];rr=json.loads(b);a=now[m,r,k]
   require(q['export_sha256']==h and q['row_sha256']in {sha(b),sha(b.rstrip(b'\n'))} and rr==a and
        x['exact_recorded_pool_sha256']==a['pool_sha256'] and x['prior_exact_source_anchor'] in a['proof_links'],'current exact German compound and prior scope changed')
   i,rh,px=typed_positions[(m,r,k)];wr=x['physical_coverage_anchor'];v=x['physical_source_reading'];sk=v['slot']
   require((i,rh,th)==(wr['line'],wr['row_sha256'],wr['export_sha256']) and v in px and sk['slot']==1 and not v['existing_proof_links'] and
        'Stammvokal' in ' '.join(sk['glosses']),'exact German stem vowel physical source position drift')
   key=x['direct_reading_key'];require(key==f"{v['source_edition']}:{v['physical_line']}:1" and not any(g['reading_key']==key for g in a['proof_links']),'German exact stem-vowel role already reviewed')
   loc=n/directory/x['source_receipt_path'];require(digest(loc)==x['source_receipt_sha256'],'German indexed authority scope receipt changed')
   sp=x['source_pin'];require(len(sp)==3 and sp[0]['marker']=='lateinisch vocalis (littera)' and
     sp[1]['exact_marker']=='‚Bindevokal‘ entspricht zunächst dem Stammvokal des Grundworts' and
     sp[2]['exact_marker']=='Vokal eines Wortstammes, welcher bei Umlaut oder Ablaut wechselt' and all('not raw HTML' in q['mode']for q in sp[1:]),
     'index-only source treated as raw original or exact stem vowel scope drift')
   check_sources([dict(path=sp[0]['path'],sha256=sp[0]['raw_sha256'],markers=[sp[0]['marker']])],directory)
   c='documented_exact_original_alternating_stem_vowel_only'
   require((m,r,key) not in output,'duplicate candidate reading')
   output[m,r,key]=dict(lane=lane,language=a['language'],word=word,pos=pos,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==3,'wrong exact reviewed scope count')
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
