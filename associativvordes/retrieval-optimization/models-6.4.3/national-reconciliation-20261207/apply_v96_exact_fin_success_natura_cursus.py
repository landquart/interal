#!/usr/bin/env python3
"""Replay strictly localized FIN, SUCCESS, NATURA, and CURSUS documentary roles."""
import tarfile, subprocess, unicodedata, argparse,base64,gzip,hashlib,json,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v96_exact_fin_success_natura_and_cursus'
OLD93={'less':'5705911d9ce5b22b5b24c518394025f8f8494ab1fb1326f1c6254c45a134d336',
       'cond':'b2be227b97d1418af7a88c88489b65a5496061a9dca7b53ba8437813922c2542'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
 'v93-fin-positive.jsonl':('7f73f8b483986587fb661a271eab1faa71f847a68ac3ab6b880b3c48dcbfc5e4',5,'en-fin-next-v96','v93'),
 'v93-fin-hold.jsonl':('9934194790302f0fba19d19e456ff71761de95d253f60b5e8337c69420590ccd',1,'en-fin-next-v96','v93'),
 'en-success-v93-exact-roles.jsonl':('0a19c46202f4dad839f67734621a01ab4994e366b72ddc90795c453d2c302b8e',5,'en-success-next-v96','v93'),
 'de-natura-exact.jsonl':('95b62b5076f0755af68d6d2850a3e0696e74e19675e68c6d4bfb393be1690e15',2,'de-natura-v96','v94')}
NAT='dafeca317e39519f4b20e86c447737eb6989672ee60ad1225e8f017ce9187542'
RU='3596ab0524d9c294a896cf0a2f601b7076f0bb8f032e6ab47a65b1e0a6364fbd'
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def normalized(s):
 return ' '.join(unicodedata.normalize('NFC', unescape(s)).split()).casefold()
def text(p):
 b=p.read_bytes()
 try: s=b.decode('utf-8')
 except UnicodeDecodeError:
  require(p.name=='Motorblock.html','unexpected non-UTF8 exact source')
  s=b.decode('cp1252')
 if p.suffix!='.html':return (normalized(s),)
 return tuple(normalized(re.sub(r'<[^>]+>',j,s))for j in ('',' '))
def run(n,proof,archive,prev,out,lane):
 base=json.loads((n/'live-v95'/f'{lane}.repeat1.json').read_text())['output_sha256']
 require(not out.exists() and digest(prev)==base and digest(archive)==ARCH,'immutable release source drift')
 require(digest(proof/'raw-witness-pins.jsonl')==NAT and digest(proof/'ru-cursus-exact-positive-handoff.json')==RU,'original witness packets drift')
 natura={p['source_url']:p for p in map(json.loads,(proof/'raw-witness-pins.jsonl').read_bytes().splitlines())}
 ru=json.loads((proof/'ru-cursus-exact-positive-handoff.json').read_bytes())
 GC=n/'v91-bulk-exact'/'gcide-0.54.tar.xz'
 GCbytes={}
 rows=[]
 for name,(ds,num,directory,version) in PACK.items():
  p=proof/name;require(digest(p)==ds,'immutable proof packet changed')
  v=[x for x in map(json.loads,p.read_bytes().splitlines())if x['lane']==lane]
  require(len(v)==num,'wrong evidence packet count')
  rows.extend((x,name,directory,version)for x in v)
 def rank_rows(version):
  p=n/f'active-handoff-{version}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  return digest(p),gzip.open(p,'rb').readlines()
 ranks={v:rank_rows(v)for v in ('v93','v94','v95')}
 now={(x['model'],x.get('ref',x.get('reference')),x['rank_ordinal']):x for x in map(json.loads,ranks['v95'][1])}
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
   if directory=='en-fin-next-v96':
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
     require(g['database_sha256']==OLD93[lane] and (sha(pv.encode()),sha(rp.encode()),json.loads(pv)['recorded_competitors'][g['ordinal']])==
           (g['pool_sha256'],g['rank_sha256'],g['row']),'immutable V93 ranking drift')
    require(len(x['active_base_memberships'])==3,'full FIN historical base set changed')
    for mid,si,w,ph in x['active_base_memberships']:
     pp,s0,w0=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(mid,m)).fetchone()
     require((sha(pp.encode()),s0,w0)==(ph,si,w),'active FIN base scope changed')
    for g in x['sources']+x['shared_historical_branch_sources']:
     if 'extract_name' in g:check_sources([dict(path='source/'+g['extract_name'],sha256=g['extract_sha256'],markers=[g['locator']])],directory)
     else:
      require(digest(GC)==g['archive_sha256'],'original printed Webster archive changed')
      if g['member'] not in GCbytes:
       with tarfile.open(GC,'r:xz')as tar:b0=tar.extractfile(g['member']).read()
       require(sha(b0)==g['member_sha256'],'original printed December source member changed');GCbytes[g['member']]=b0
      b=GCbytes[g['member']][g['offset']:g['end']]
      q=' '.join(re.sub(rb'<[^>]+>',b' ',b).decode('latin1').split())
      require(sha(b)==g['raw_sha256'] and g['normalized_exact_locator'] in q,'exact contemporary printed FIN role missing')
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
   if directory=='de-natura-v96':
    wr=x['physical_coverage_anchor'];v=x['physical_source_reading'];sk=v['slot']
    require((i,rh,th)==(wr['line'],wr['raw_sha256'],wr['source_sha256']) and v in px and sk['slot']==(1 if word=='Naturkunde'else 0)
     and not v['existing_proof_links'],'German physical NATURA source position drift')
    key=x['direct_reading_key'];require(key==f"{v['source_edition']}:{v['physical_line']}:{sk['slot']}",'exact source key mismatch')
    c='documented_exact_original_native_natura_role'
    for q in x['source_pin']:
     t=natura[q['url']]
     check_sources([dict(path=t['path'],sha256=t['raw_sha256'],markers=t['marker'])],directory)
   elif directory=='en-success-next-v96':
    v=[b for b in px if (b['physical_line'],b['source_edition'],b['raw_sha256'],b['slot']['slot'],b['slot']['id'],b['slot']['glosses'],b['formation_literal'])==
      (x['source_line'],x['source_archive_sha256'],x['source_line_sha256'],x['source_slot'],x['source_sense'],x['exact_gloss'],x['source_etymology'])]
    require(len(v)==1 and not v[0]['existing_proof_links'] and x['no_rank_admission_or_frequency_changes'],'exact success role drift')
    key=x['source_sense'];c=x['classification'];check_sources(x['sources'],directory)
    w0=x['mathematical_witness_priority_only']
    require(w0['cannot_outrank_this_witness'] and w0['retained_in_pool'] and w0['no_global_certification'] and w0['external_upper_F']==a['current_F_upper']<w0['lower_F'] and
     db.execute('select 1 from binding b join membership m on m.id=b.membership_id where m.lexeme_id=? and b.model_id=? and b.F_lower=? and b.typed_frequency=1',
        (w0['admitted_exact_witness'],m,w0['lower_F'])).fetchone(),'scope-specific witness is no longer dominant')
   else:raise ValueError('unknown reviewer source branch')
   require((m,r,key) not in output,'duplicate candidate reading')
   output[m,r,key]=dict(lane=lane,language=a['language'],word=word,pos=pos,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  # These add corroborating original sources, not another assumed lexical
  # identity, and do not repurpose the old generic course reading.
  require(ru['affected_rank_or_membership_or_frequency_rows']==0 and ru['model']=='stage643:model:curr:ru:latin-pivot:cursus','exact Russian packet widened')
  rd=ru['guards'][lane]
  require(rd['file_sha256']==ranks['v93'][0],'old Russian export mismatch')
  for tag,e in ru['evidence'].items():
   if 'file' not in e:continue
   p=n/'ru-next-scope-v95'/e['file'];require(digest(p)==e['sha256'],'original Russian source bytes changed')
   if tag=='normative_current_course_cross_references':
    p1=p.parent/e['page_extracted']
    require(digest(p1)==e['extract_sha256'] and all(z.lower() in p1.read_text().lower()for z in ('cursus','курсовой','курс')),'exact Russian RAS source cross-references differ')
  for q in rd['comparisons']:
   old=q['row'];m=old['model'];r=old['ref'];w,p=r.split('\t')
   b=ranks['v93'][1][q['line']-1];a=now[m,r,old['rank_ordinal']]
   require(q['sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and json.loads(b)==old==a,'current exact Russian comparator drift')
   for t,g in rd['rank_guards'].items():
    pl,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
    rl,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    require((sha(pl.encode()),sha(rl.encode()))==(g['pool_sha256'],g['rank_sha256']),'exact Russian model or rank changed')
   h=ru['exact_frozen_pos_readings'][w]
   if w=='курсиха':
    y,=h; ss=y['senses']
    require(len(ss)==1 and ss[0]['glosses']==['girl student'] and y['pos']=='noun','specific girl student sense missing')
    rr=[('external-exact-academic-corpus:'+ru['evidence']['corpus_primary']['sha256'],ss[0])]
   elif w=='курсовой':
    y,=[k for k in h if k['source']!='ru.gz']
    require(y['pos']=='adj' and len(y['senses'])==4 and 'судна' in y['senses'][0]['glosses'][0] and 'годичная ступень обучения' in y['senses'][1]['glosses'][0],'locked Russian navy and student-course senses drift')
    rr=[(f"{y['source_sha256']}:{y['line']}:{j}",y['senses'][j])for j in (0,1)]
   else:raise ValueError('Russian scope drift')
   for key,scope in rr:
    require((m,r,key)not in output and not any(g['reading_key']==key for g in a['proof_links']),'duplicate frozen Russian scope')
    output[m,r,key]=dict(lane=lane,language='ru',word=w,pos=p,classification='documented_exact_original_cursus_role_only',
       frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,
       binding_authority_not_inferred=True,underlying_source=dict(evidence_sha256=RU,scope=scope,word_specific_disposition=ru['dispositions'][w],prior_rank_proof=old))
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==16,'wrong exact reviewed scope count')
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
