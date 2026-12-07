#!/usr/bin/env python3
"""Replay reviewed exact typed English roles from the independently recovered source pack."""
import argparse,base64,gzip,json,os,shutil,sqlite3,tempfile
from pathlib import Path
from build_recovered_typed_handoff import get
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
BASEFILES={
'exact-en-recovered-roles.jsonl':('a5b78755324422e9cce1d8baab5391adca46fbb04543015b34096756b51c370f','documented_exact'),
'en-recovered-alternate-branch-holds.jsonl':('9057dd47c0d2769fffdfa00f452c178e057312f87fc2631b1b93a5a40b5391dd','hold_exact_alternate'),
'en-recovered-uncertainty-holds.jsonl':('56d4de9c96bccd2e2644563a182c4702ecd35ee1095fafe4405ae664929697cf','hold_exact_reading_unresolved'),
'exact-en-recovered-formative-guards.jsonl':('85e4989a759aa391059068ae33537d8956cdd9fdfbc7b760f54b35a207c2fde4','hold_exact_other_root_reading_only')}
P='2ec577a456195633b8dd11edb3e1096ba66fbcf1fa829893d6d89ce57c5f93ce'
E='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
T='stage643_v71_exact_recovered_typed_source_cohorts'
def run(root,proof,prev,out,lane,base):
 h=root/'national'
 raw=h/'v70-bare-new-physical/physical-bare-lookup-only.jsonl.gz'
 rank=h/'active-handoff-v69'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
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
