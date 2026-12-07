#!/usr/bin/env python3
"""Replay reviewed exact typed English roles from the independently recovered source pack."""
import argparse,base64,gzip,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from build_recovered_typed_handoff import get
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_v44_parent_reading_disambiguation import plain
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
BASEFILES={
'exact-en-v74-roles.jsonl':('038d34cb5a320ad82c6b9f13abc2f87502635849cfc2931c2e03f1e7187115f1','documented_exact'),
'en-v74-alternate-branch-holds.jsonl':('2acc084319d81dbbe0953e07f1183a679b5c37f138d80256b8af78f5466728ec','hold_exact_alternate'),
'en-v74-uncertainty-holds.jsonl':('857d8d92e67c164621c19f8ff01c3bd7ab69bf2a2d831130cc8b46d207c407d8','hold_exact_reading_unresolved'),
'exact-en-v74-formative-guards.jsonl':('cac5f25833e8364b00765164de7675efedee266094de92caa0f37adf021f1efd','hold_exact_other_root_reading_only')}
P='85b989094fac1737a27a785e459674aa7e29533b875f86351a40b5f5ff7c0aff'
D='f85cd678755ca5012e83d94d0d2af9f98bf6fddfe2b329016e95f79555c8773b'

E='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
T='stage643_v74_exact_full_original_source_cohorts'
def run(root,proof,prev,out,lane,base):
 h=root/'national'
 raw=h/'v73-complete-literal-piece-old/physical-bare-lookup-only.jsonl.gz'
 rank=h/'active-handoff-v72'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 require(not out.exists() and digest(prev)==base and digest(raw)==P and digest(root/'et11.zip')==ARCH,'immutable release input drift')
 rd=digest(rank)
 original={sh:q for q,sh in get(raw)}
 comp={sh:q for q,sh in get(rank)}
 seen={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  tables={t for t, in db.execute('select name from sqlite_schema')}
  from national_model_frequency_handoff import TABLES
  ledgers=[t for t in TABLES if t in tables]
  tup={}
  for n,(lock,cl) in BASEFILES.items():
   f=proof/n;require(digest(f)==lock,'exact reviewed source batch drift')
   for z in load(f):
    if z['lane']!=lane:continue
    word,pos,m=z['word'],z['pos'],z['model'];ref=word+'\t'+pos
    require(ref==z['reference'] and z['no_bare_identity'] and z['no_family_membership_or_frequency_mutation'] and z['no_rank_mutation'],
            'a reviewer tried to widen the active typed role')
    q=comp[z['exact_typed_rank_row_sha256']];require(rd==z['rank_view_sha256'] and
       (q['language'],q['lane'],q['model'],q['ref'],q['rank_ordinal'],q['pool_sha256'],q['kind'],q['proof_links'])==
       ('en',lane,m,ref,z['rank_ordinal'],z['rank_pool_sha256'],'external',[]),'active typed comparator changed')
    if m not in tup:
     j,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
     tup[m]=(sha(j.encode()),json.loads(j))
    ph,p=tup[m]; x=p['recorded_competitors'][q['rank_ordinal']]
    require(ph==q['pool_sha256'] and x==['external',ref,q['old_F_upper'],q['current_F_upper']],'source scope moves across rank table')
    a=original[z['source_record_locator_sha256']];b=base64.b64decode(a['raw_base64'],validate=True);j=json.loads(b);s=j['senses'][z['source_slot']]
    formation=j.get('etymology_text','')
    allowed={formation}
    if formation.startswith('Etymology tree\n'):allowed.add(formation.rsplit('\n',1)[-1])
    require(sha(b)==z['source_hash']==a['raw_sha256'] and a['edition']==z['source_edition']==E and
       (a['line'],j['lang_code'],j['word'],j['pos'],s.get('id'),s.get('glosses'))==
       (z['source_line'],'en',word,pos,z['source_sense'],z['source_glosses']) and z['exact_literal_formation'] in allowed,
       'current independent typed role not physically attested')
    if z.get('primary_lexical_locators'):
     require(word in ('premental','postmental'),'newly unexpected external anatomical context')
     sources={'www.ahdictionary.com':('mental-ahd-indexed.txt','5771f3b0ea1670a8827b26ec9cd9a2843187dbb4cf045454311100c5c7e0be53'),
        'repository.si.edu':('mentum-smithsonian-indexed.txt','3676868812921ec0fc7db011292e5192831c99602f48519089944b1e9e905348')}
     for p0 in z['primary_lexical_locators']:
      n0,h0=sources[p0['url'].split('/')[2]]
      require(digest(proof/'source'/n0)==h0,'anatomical word-history excerpt drift')
    require(z['anchors'],'no live exact archival anchor')
    for a0 in z['anchors']:
     row=db.execute('select m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=? and m.sense_id=?',
                    (a0['membership'],a0['sense'])).fetchone()
     require(row is not None and row[1]==m and sha(row[0].encode())==a0['archive_payload_sha256'],'live active typed gloss payload drift')
     v=json.loads(row[0])
     # The conditional full export omits the display gloss for this exact
     # stable archived lexical entry; current source hash above pins its payload.
     omitted=(lane=='cond' and a0['membership']=='et11:membership:12808' and word=='revolverman' and a0['gloss'] is None)
     require((v['word'],v['documented_first_component'])==(a0['word'],a0['first'])
         and (v['gloss']==a0['gloss'] or omitted and isinstance(v['gloss'],str) and v['gloss']),
         'active base or first formative changed')
    k=(m,ref,z['source_sense'] or f'line:{z["source_line"]}:slot:{z["source_slot"]}')
    require(k not in seen,'another reviewer independently reviewed the same typed scope')
    for t in ledgers:
     cols=[x[1] for x in db.execute('pragma table_info('+t+')')]
     require(len(cols)==4 and all(c.isidentifier() for c in cols),'unrecognized evidence table shape')
     require(not db.execute('select 1 from '+t+' where '+' and '.join(c+'=?'for c in cols[:3]),k).fetchone(),'scope already documented')
    seen[k]=dict(lane=lane,language='en',word=word,pos=pos,classification=cl+'_recovered_independent_source_scope',rank_changed=False,
         frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=z)
  if lane=='cond':
   f=proof/'v74-de-exact-cond-role.jsonl'
   require(digest(f)==D,'German exact cond-only packet drift')
   z,=load(f);m=z['model'];ref=z['ref'];t=z['source_physical_locus']
   require(z['lane']==lane and ref=='mobilmachen\tverb' and m=='stage643:model:mov:de:latin-pivot:movibilis'
      and z['no_admission_or_rank_change'] and t['original_source_slot']==0 and t['packed_archive_sha256']==P,
      'conditional transfer scope widened')
   r0=comp[z['exact_rank_row_sha256']]
   require(rd==z['exact_rank_stream_sha256'] and
      (r0['language'],r0['model'],r0['ref'],r0['pool_sha256'],r0['rank_ordinal'],r0['proof_links'])==
      ('de',m,ref,z['exact_recorded_pool_sha256'],z['rank_ordinal'],[]),'exact cond active comparator changed')
   pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
   p=json.loads(pp); require(sha(pp.encode())==r0['pool_sha256'] and p['recorded_competitors'][r0['rank_ordinal']]==
      ['external',ref,r0['old_F_upper'],r0['current_F_upper']],'conditional candidate no longer independently typed')
   o=original[t['source_record_locator_sha256']];b=base64.b64decode(o['raw_base64'],validate=True);a=json.loads(b)
   require(o['line']==t['physical_line'] and sha(b)==t['source_row_sha256']==o['raw_sha256'] and
      (a['lang_code'],a['word'],a['pos'])==('de','mobilmachen','verb') and
      o['edition']==t['form_source'] and o['original_sense_coordinates']==t['source_senses'],
      'physical original German slot drift')
   b0=z['active_witness']; active,=db.execute("select m.payload from membership m join binding t on t.membership_id=m.id where m.sense_id=? and t.model_id=?",(b0['id'],m)).fetchone()
   require(json.loads(active)['gloss']==b0['gloss'],'German candidate no longer matches exact active anchor')
   with zipfile.ZipFile(root/'et11.zip') as ar:
    ar0=next(x for i,x in enumerate(ar.open(b0['path_in_archive']),1) if i==b0['row'])
    require(sha(ar0)==b0['row_sha256'] and json.loads(ar0)['id']==b0['id'],'original active sense offset changed')
   prevsrc=z['earlier_independent_less_proof']; f=proof/'exact-v50-de-handoff-roles.jsonl'
   require(digest(f)==prevsrc['sha256'],'older independent publication fixture changed')
   q0=next(x for i,x in enumerate(f.read_bytes().splitlines(keepends=True),1) if i==prevsrc['line'])
   require(prevsrc['row_sha256'] in {sha(q0),sha(q0.rstrip(b'\n'))} and json.loads(q0)['word']=='mobilmachen','only documented earlier original authorized')
   for k in prevsrc['sources']:
    f=proof/'source'/Path(k['raw_file']).name
    line=f.read_text(errors='replace').splitlines()[k['text_line']-1]
    require(digest(f)==k['raw_sha256'] and (k['exact_marker'] in line or k['exact_marker'] in plain(line)),'independent German lexicography marker drift')
   key=m,ref,f'line:{t["physical_line"]}:slot:0'
   seen[key]=dict(lane=lane,language='de',word='mobilmachen',pos='verb',classification='documented_exact_conditional_historical_source_scope',
                 membership_admitted=False,frequency_changed=False,rank_changed=False,other_readings_remain_open=True,underlying_source=z)
 require(len(seen)>0,'incomplete reviewed exact source batch')
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(v))for k,v in sorted(seen.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),roles=len(seen),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True);p.add_argument('--base-hash',required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.base_hash)))
