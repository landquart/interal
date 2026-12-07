#!/usr/bin/env python3
"""Replay strictly localized TEND and SIGNAL documentary roles."""
import tarfile, subprocess, unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v97_exact_tend_signal_and_proposition'
OLD95={'less':'2900641ebf42750636524538f170384edfaf9e301db8e1f945d364ff96aa69cf',
       'cond':'45172744bd0456aa48e276c50c7f5c2898202b26287b523c96f5379c93109ee1'}
BASE={'less':'e9176f79398dba2085f165f3bc4e013f22841ca386f56141684c41d3cca3c4fa',
      'cond':'8f73a8f239ffb22f8d79e5c8afe5d5a55bdea05cd4f09f34552a729d62e54cfa'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
 'v95-tend-positive.jsonl':('2519cb1469b4060e80a87662794c067597eea82f860e1e3710232aa1744d33e3',6,'en-tend-v97','v95'),
 'de-signal-exact.jsonl':('de7c69101f2e295e17c1f1288a8874ee6ad315f7435937cc5ab923213c25e74d',6,'de-signal-v97','v95'),
 'en-proposition-v95-exact-roles.jsonl':('0bef129edc75c34d841c1381c2530707c80925110bacc5fe0e986991c7f94282',5,'en-proposition-v97','v95')}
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
 rows=[]
 for name,(ds,num,directory,version) in PACK.items():
  p=proof/name;require(digest(p)==ds,'immutable proof packet changed')
  v=[x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]
  require(len(v)==num,'wrong evidence packet count')
  rows.extend((x,name,directory,version)for x in v)
 def rank_rows(version):
  p=n/f'active-handoff-{version}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  return digest(p),gzip.open(p,'rb').readlines()
 ranks={v:rank_rows(v)for v in ('v95','v96')}
 now={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']):x for x in map(json.loads,ranks['v96'][1])}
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
   if directory=='en-tend-v97':
    m,r,k=x['model'],x['reference'],x['rank_ordinal'];word,pos=r.split('\t')
    key=x['reading_key'];a=now[m,r,k]
    require(x['scope_only'] and x['no_rank_frequency_membership_or_whole_head_change'] and not any(g['reading_key']==key for g in a['proof_links']),'reviewed or unguarded English reading')
    i,rh,px=typed_positions[(m,r,k)]
    matched=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
      (x['physical_line'],x['source_edition'],x['raw_sha256'],x['slot'],key,x['glosses'],x['literal_formation'])]
    require(len(matched)==1 and not matched[0]['existing_proof_links'],'exact current English physical reading changed')
    ww=x['exact_rank_witnesses'];require(len(ww)==2 and {g['rank_table']for g in ww}==MIRRORS,'two immutable typed rank mirrors missing')
    for g in ww:
     t=g['rank_table'];pv,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     require(g['database_sha256']==OLD95[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][g['ordinal']])==
           (g['pool_sha256'],g['rank_sha256'],g['row']),'immutable V95 ranking drift')
    require(len(x['active_base_memberships'])==3,'full TEND historical base set changed')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,s0,w0=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
     require((sha(pp.encode()),s0,w0)==(ph,si,w),'active TEND base scope changed')
    for g in x['sources']+x['shared_historical_branch_sources']:
     check_sources([dict(path='source/'+g['extract_name'],sha256=g['extract_sha256'],markers=[g['locator']])],directory)
    c=x['classification'];require(c in {'same_first_event_exact_independent_source_reading','preserve_distinct_reading_no_transfer'},'unknown reading role')
    if not c.startswith('same'):c='hold_'+c
    require((m,r,key) not in output,'duplicate candidate reading')
    output[m,r,key]=dict(lane=lane,language='en',word=word,pos=pos,classification=c,
       frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
    continue
   m,r,k=x['model'],x.get('ref',x.get('reference')),x['rank_ordinal'];word,pos=r.split('\t')
   q=x['exact_recorded_source_locus'];h,lines=ranks[version];b=lines[q['line']-1];rr=json.loads(b);a=now[m,r,k]
   require(q['file_sha256']==h and q['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and all(rr[t]==a[t]for t in ('lane','model','ref','kind','rank_ordinal','pool_sha256','current_F_upper')) and
           a['kind']=='external' and a['lane']==lane and a['prior_occurrences']==rr['prior_occurrences'] and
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
   if directory=='de-signal-v97':
    wr=x['physical_coverage_anchor'];v=x['physical_source_reading'];key=x['direct_reading_key']
    require((i,rh,th)==(wr['line'],wr['raw_sha256'],wr['source_sha256']) and not a['proof_links'] and not a['prior_occurrences'],'current exact German SIGNAL queue appeared at another stage')
    if v is not None:
     sk=v['slot']
     require(v in px and sk['slot']==0 and not v['existing_proof_links'] and key==f"{v['source_edition']}:{v['physical_line']}:0",'German physical SIGNAL source position drift')
    else:
     require(not px and key.startswith('de-primary:') and key.endswith(':'+word+':0'),'do not fabricate a physical dictionary slot for the authorial SIGNAL example')
    c='documented_exact_original_native_signal_role'
    for q in x['source_pin']:
     if 'path' in q:check_sources([q],directory)
     else:
      local=n/directory/q['capture_path']
      require(digest(local)==q['capture_sha256'] and all(z in local.read_text()for z in q['editorial_markers']),'indexed Spektrum author context drift')
   elif directory=='en-proposition-v97':
    key=x['source_sense'];c=x['classification']
    require(x['no_rank_admission_or_frequency_changes'] and x['other_readings_remain_open'] and not any(g['reading_key']==key for g in a['proof_links']),'exact PON role already reviewed or expanded')
    if x.get('independent_external_original'):
     require(r=='counterproposition\tnoun' and x['source_line']is None and x['source_slot']is None and x['reading_key']==key and key.startswith('external-original:') and c.startswith('hold_'),'do not identify an independently attested assertion as a different original dictionary sense')
    else:
     exact=[v for v in px if (v['physical_line'],v['source_edition'],v['raw_sha256'],v['slot']['slot'],v['slot']['id'],v['slot']['glosses'],v['formation_literal'])==
                             (x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],key,x['exact_gloss'],x['source_etymology'])]
     require(len(exact)==1 and not exact[0]['existing_proof_links'],'exact current PON source reading drift')
    check_sources(x['sources'],directory)
    w0=x['mathematical_witness_priority_only']
    require(w0['cannot_outrank_this_witness'] and w0['retained_in_pool'] and w0['no_global_certification'] and w0['external_upper_F']==a['current_F_upper']<w0['lower_F'] and
     db.execute('select 1 from binding b join membership m on m.id=b.membership_id where m.lexeme_id=? and b.model_id=? and b.F_lower=? and b.typed_frequency=1',
        (w0['admitted_exact_witness'],m,w0['lower_F'])).fetchone(),'scope-specific PON witness is no longer dominant')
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
 require(len(output)==17,'wrong exact reviewed scope count')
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
