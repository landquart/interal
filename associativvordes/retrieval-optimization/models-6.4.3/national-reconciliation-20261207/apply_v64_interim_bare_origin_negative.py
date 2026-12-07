#!/usr/bin/env python3
"""Reject only two legacy model envelopes with exclusively disproved named origins."""
import argparse,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain
from reconcile_national_formation import canon,digest,require
TARGET='stage643:model:inter:de:latin-pivot:intervallum'
WORD='Interim'
TABLE='stage643_v64_interim_exact_prior_origin_rank_guards'
CENSUS='6969d777a70eb045c96abb805cc34161a1ba2772608f91c5a012cf621908e635'
TS={'stage643_model_rank','stage643_working_rank'}
PS=('residual','owner_model_resolution','direct_model_review','stage643_owner_scope_reapplication','stage643_national_residual_reconciliation')
def run(root,proof,prev,out,lane,base,expected):
 f=proof/'v62-interim-origin-only-negative-proof.jsonl'; c=proof/'whole-head-census-de.jsonl'
 require(digest(f)==expected and digest(c)==CENSUS and digest(root/'et11.zip')==ARCH
        and not out.exists() and digest(prev)==base,'immutable origin scope input drift')
 q,=[x for x in load(f) if x['lane']==lane]
 require(q['word']==WORD and q['model']==TARGET and q['source_slots']==[0,1] and q['untitled_no_POS_or_sense_assigned_to_bare_old_origins']
         and not any(q[k] for k in ('membership_or_frequency_changes','global_certificate','actual_changes_made')),
         'scope might assign otherwise unidentified POS/sense')
 x,=[x for x in load(c) if x['word'].casefold()==WORD.casefold()]
 a=x['raw']; d=q['physical_original']
 require((a['lang_code'],a['word'],a['pos'],a['etymology_texts'])==('de',WORD,'noun',d['original_etymology'])
         and len(a['senses'])==2 and [s['glosses']for s in a['senses']]==d['exact_glosses']
         and all(not (s.get('form_of') or s.get('alt_of')) for s in a['senses'])
         and (d['line'],d['raw_sha256'],d['dictionary_sha256'],d['full_census_sha256'])==(x['line'],x['raw_sha256'],x['edition'],CENSUS),
         'whole-head dictionary source slot or etymology drift')
 for v in q['primary_authorities']:
  path=proof/'source'/v['source_file']
  require(path.name==v['source_file'] and digest(path)==v['original_sha256'],'published etymological source checksum')
  text=plain(path.read_text(errors='replace'))
  require(all(s.casefold() in text.casefold() for s in v['verified_locators']),'actual exact publisher words did not reproduce')
 stream=root/'pos'/f'queue-{lane}'/'remaining-recorded-competitors.jsonl.gz'
 prior,=[r for r in load(stream) if r['model']==TARGET and r['kind']=='prior:newer_open']
 require(digest(stream)==q['original_legacy_queue_sha256'] and q['original_legacy_envelope']==prior and
    prior['language']=='de' and prior['reference'] is None and prior['possible_origins']==[dict(has_ledger=False,ordinal=i,origin_model=TARGET,scope=None,word=WORD)for i in range(2)],
    'original archived envelope has another compatible origin')
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for row in ar.open('database/lexemes.jsonl'):
   z=json.loads(row)
   require(z['language']!='de' or not any(y.casefold()==WORD.casefold() for y in (z.get('lookup_forms')or[])+[z['original_spelling']]),'archival membership scope exists')
 updates={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  require(not db.execute("select 1 from lexical_identity where language='de' and lower(word)=lower(?)",(WORD,)).fetchone(),'owner now controls a newly admitted scope')
  for t in PS:
   require(not db.execute('select 1 from '+t+' where instr(lower(payload),lower(?)) limit 1',(WORD,)).fetchone(),'protected or residual origin exists: '+t)
  # This model has no alternate engine alias; check its actual raw frontier, not an inferred spelling join.
  j,=db.execute('select payload from model where id=? and language=? and family=?',(TARGET,'de','et11:family:inter')).fetchone()
  old=(json.loads(j).get('prior_frontier') or {}).get('newer_open',[])
  require(len(old)==2 and [(r.get('word'),r.get('reason'),r.get('scope'))for r in old]==[(WORD,'newer_spelling',None),(WORD,'newer_documentary_support',None)]
      and q['raw_compatible_origin_positions']==[dict(source_model=TARGET,ordinal=i,raw_origin=r,source_model_payload_sha256=sha(j.encode()))for i,r in enumerate(old)],
      'the underlying model records do not permit an exclusive negative')
  require({q['table']for q in q['direct_replayable_pool_locators']}==TS,'missing live rank projection')
  for v in q['direct_replayable_pool_locators']:
   t=v['table']
   rp=db.execute('select payload from '+t+' where model=?',(TARGET,)).fetchone()[0]
   pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(TARGET,t)).fetchone()[0]
   r,p=json.loads(rp),json.loads(pp)
   cut=v['pool_ordinals']; oldrows=v['pool_rows']; records=p['recorded_competitors']
   require(sha(rp.encode())==v['rank_sha256'] and sha(pp.encode())==v['pool_sha256']
        and cut==[1,2]==[i for i,R in enumerate(records) if R[0]=='prior:newer_open' and R[1] is None]
        and [records[i]for i in cut]==oldrows==[['prior:newer_open',None,prior['F_upper'],prior['F_upper']]]*2,
        'same-valued selected model comparison changed')
   require(all(all(z.get('scope')==row[1] and z.get('upper_F',100)>=row[-1] for z in old) for row in oldrows),
        'underlying origin filters no longer replay')
   rest=[y for i,y in enumerate(records) if i not in cut]; floor=p['representative_F_lower']
   require(rest==v['retained_rank_competitors'] and len(rest)==1 and rest[0][1]=='intervallisch\tadj'
      and rest[0][-1]>=floor==v['incumbent_F_lower'] and p['status']==r['current_recorded_pool_status']==v['old_status']==v['rank_status_if_scoped_origin_only_approved']
      and not any(p[k] for k in ('coverage_complete','global_certified','strict_recorded_representative'))
      and r['open_prior_competitors']==[['newer_open',None,prior['F_upper']]]*2,'other withheld comparison or certification would be changed')
   r['open_prior_competitors']=[]
   p['recorded_competitors']=rest; p['unbounded_or_overlapping_recorded_competitors']=rest
   audit=dict(lane=lane,language='de',word=WORD,model=TARGET,rank_table=t,exact_removed_comparison_rows=oldrows,
              original_model_payload_sha256=sha(j.encode()),evidence_sha256=expected,no_membership_freq_or_coverage_change=True,
              untyped_bare_origins_preserved_as_provenance_only=True,strict_certification_added=False)
   updates[t]=(r,p,audit)
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+TABLE+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for t,(r,p,a) in updates.items():
    db.execute('update '+t+' set payload=? where model=?',(canon(r),TARGET))
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),TARGET,t))
    db.execute('insert into '+TABLE+' values (?,?,?)',(t,TARGET,canon(a)))
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),exact_removed_bare_envelopes=2,remaining_overlap=1,strict_certification_added=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 for k in ('base-hash','proof-sha256'):p.add_argument('--'+k,required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.base_hash,a.proof_sha256)))
