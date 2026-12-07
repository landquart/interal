#!/usr/bin/env python3
"""Preserve two precisely documented exceptions to whole-head rank elimination."""
import argparse,gzip,hashlib,json,os,shutil,sqlite3,subprocess,tempfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_v91_exact_estate_predate_and_staat_roles import text,normalized
from national_model_frequency_handoff import TABLES
T='stage643_v95_exact_clipping_and_scribal_counterexamples'
P={'dono-v91-exact-variant-hold.jsonl':'be1f67be2f62f0d6b5c485236eec76a3d4e47f2a759ed2b833f33e8509a625df',
   'verschreibung-do-not-retire.jsonl':'81a07332a051917eac6f6a605038efde9fe7f7da23e0bca6512a03264913c973',
   'verschreibung-excerpt-receipt.json':'e1bd4031e0dfe19cfb19a7fe0af054176cec75e43c30207e629c4fe3bc48c689'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def run(n,proof,prev,out,lane):
 base=json.loads((n/'live-v94'/f'{lane}.repeat1.json').read_text())['output_sha256']
 require(not out.exists() and digest(prev)==base and all(digest(proof/f)==h for f,h in P.items()),'immutable source inputs changed')
 dd,=[x for x in map(json.loads,(proof/'dono-v91-exact-variant-hold.jsonl').read_bytes().splitlines())if x['lane']==lane and x['rank_table']=='stage643_model_rank']
 vv,=[x for x in map(json.loads,(proof/'verschreibung-do-not-retire.jsonl').read_bytes().splitlines())if x['exact_rank_preimage']['lane']==lane]
 s=json.loads((proof/'verschreibung-excerpt-receipt.json').read_bytes())
 require(dd['no_membership_frequency_or_db_change'] and dd['preserve_bare_anonymous_owner_and_other_languages'] and
   vv['not_a_rank_mutation'] and vv['not_frequency_proof'] and vv['not_lexeme_admission'] and vv['physical_source_slot'] is None and
   s['capture_mode'].endswith('no raw HTML digest claimed') and vv['historical_and_current_original_excerpt_receipt_sha256']==P['verschreibung-excerpt-receipt.json'] and
   'gemachte fehler' in s['dictionary']['marker'] and 'des Verfassernamens' in s['current_author']['marker'],'negative evidence cannot be generalized beyond source scope')
 def ranks(v):
  p=n/f'active-handoff-v{v}'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
  return digest(p),gzip.open(p,'rb').readlines()
 h0,lines0=ranks(91);h1,lines1=ranks(94)
 current={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,lines1)}
 z0=dd['exact_locators'];z1=vv['exact_rank_anchor']
 def loc(h,i,d):
  b=lines0[i-1]
  require(h==h0 and d in {sha(b),sha(b.rstrip(b'\n'))},'original typed comparison export drift')
  q=json.loads(b);q1=current[q['model'],q['ref'],q['rank_ordinal']]
  require(q==q1,'held/blocked typed comparison has changed')
  return q
 a0=loc(z0['handoff_file_sha256'],z0['handoff_line'],z0['handoff_raw_sha256'])
 a1=loc(z1['export_sha256'],z1['line'],z1['raw_sha256'])
 require(a0['ref']==dd['ref']=='dono\tnoun' and a1==vv['exact_rank_preimage'] and a1['ref']=='Verschreibung\tnoun' and
   len(a1['proof_links'])==2 and all(v['classification']=='wrong_model_for_exact_dictionary_reading'for v in a1['proof_links']),'two earlier exact German senses must remain distinct')
 for q in dd['source_list']:
  p=n/'en-next-b-v92'/q['path'];require(digest(p)==q['sha256'],'original printed clipping source bytes changed')
  if p.suffix=='.pdf':
   b=subprocess.check_output(['pdftotext','-f',str(q['page']),'-l',str(q['page']),'-layout',str(p),'-']).decode('utf-8')
   variants=(normalized(b.replace('\u00ad','')),)
  else: variants=text(p)
  require(any(normalized(q['marker']) in k for k in variants),'independent clipping locus missing from exact source')
 en='en';de='de'
 prior=[x for x in a0['proof_links']if x['reading_key']==z0['exact_source_sense']]
 require((lane=='cond' and not prior) or (lane=='less' and len(prior)==1 and
   prior[0]['table']=='stage643_v73_exact_final_small_typed_cohorts' and prior[0]['classification']=='hold_exact_short_national_exact_source_limit'),'old DONO exact source hold changed')
 z=a0['model'],a0['ref'],'supplementary-independent-clipping:'+P['dono-v91-exact-variant-hold.jsonl']
 w=a1['model'],a1['ref'],'external-excerpt:'+P['verschreibung-excerpt-receipt.json']
 output={}
 for a,k,b,c in ((a0,z,dd,dd['classification']),(a1,w,vv,'hold_original_scribal_error_reading_blocks_whole_head_exclusion')):
  ww,pp=a['ref'].split('\t')
  require(not any(g['reading_key']==k[-1]for g in a['proof_links']),'exact reading already reviewed')
  output[k]=dict(lane=lane,language=a['language'],word=ww,pos=pp,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=b)
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  bb=dd['active_base_scope'];q0,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.id=? and m.sense_id=? and t.model_id=?',(bb['scope'],bb['sense'],a0['model'])).fetchone()
  require(sha(q0.encode())==bb['membership_payload_sha256'],'active donation donor anchor changed')
  ranks={'stage643_model_rank','stage643_working_rank'}
  for a in (a0,a1):
   for t in ranks:
    p,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(a['model'],t)).fetchone()
    v=['external',a['ref'],a['old_F_upper'],a['current_F_upper']]
    require(json.loads(p)['recorded_competitors'].count(v)==1 and (t!='stage643_model_rank' or sha(p.encode())==a['pool_sha256']),'exact live rank scope no longer held')
  live=set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}
  for t in live:
   cc=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cc)==4 and all(s.isidentifier()for s in cc),'unknown prior proof schema')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cc[:3]),k).fetchone(),'scope reprocessed')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.prev,a.out,a.lane)))
