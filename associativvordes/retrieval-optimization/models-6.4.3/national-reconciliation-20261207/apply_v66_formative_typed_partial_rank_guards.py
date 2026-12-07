#!/usr/bin/env python3
"""Cut only three fully scoped typed English comparators disproven by their source-wide formation."""
import argparse,collections,gzip,json,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from apply_reviewed_exact_compounds_and_source_rejoins import load,ARCH
from apply_v44_parent_reading_disambiguation import sha,plain
from reconcile_national_formation import canon,digest,require
J='stage643:model:jac:en:prefix:forward:pro'
V='stage643:model:vert:en:prefix:together:con'
T='stage643_v66_exact_typed_formative_rank_guards'
TABLES={'stage643_model_rank','stage643_working_rank'}
P='9eb33637379d53e163e5f37e7a91a786c066e7086f950f35fc97ef3a151d7337'
I='5e5f24da8d06806105e2ecfb8e1377b398f845668c95284ad5cc3f1369ed72c3'
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
TARGET={('convo','noun'):(V,2,14),('convo','verb'):(V,3,14),('retroject','verb'):(J,7,8)}
W={k[0] for k in TARGET}
def actual_rows(raw):
 require(digest(raw)==ED,'full published English lexicon SHA drift')
 needle=re.compile(rb'"word"\s*:\s*"(?:convo|retroject)"',re.I)
 seen={}
 with gzip.open(raw,'rb') as f:
  for i,s in enumerate(f,1):
   if not needle.search(s):continue
   j=json.loads(s)
   if j['lang_code']!='en' or j['word'].casefold() not in W:continue
   k=j['word'].casefold(),j['pos']
   require(k not in seen,'multiple physical etymologies for current exact comparator')
   seen[k]=(i,sha(s.rstrip(b'\r\n')),j)
 require(set(seen)==set(TARGET),'source-wide English lexical inventory changed')
 return seen
def run(root,proof,prev,out,lane,base,original,verified=None):
 pin=proof/'v64-exact-typed-formative-wrong-model-guards.jsonl'; i0=proof/'full-original-inventory.json'
 require(not out.exists() and digest(prev)==base and digest(pin)==P and digest(i0)==I and digest(root/'et11.zip')==ARCH,'immutable release input drift')
 census=json.loads(i0.read_bytes()); ar=census['archive_subset']
 require(census['lexicon_sha256']==ED and census['lexicon_size_bytes']==original.stat().st_size and not any(ar.values()),'positive archive risk')
 if verified is not None:
  verify=json.loads(verified.read_bytes())
  require(verify['full_source_sha256']==digest(original)==ED and verify['whole_inventory_sha256']==I,
      'existing full-checked evidence receipt belongs to a different edition')
  seen={(x[0],x[1]):(x[2],x[3],x[4]) for x in verify['rows']}
  require(set(seen)==set(TARGET),'source-wide immutable inventory differs')
 else:seen=actual_rows(original)
 for x in census['full_dictionary_inventory']:
  got=seen[x['head'],x['POS']]
  require(got==(x['line'],x['raw_sha256'],x['raw_json']),'physical whole original scope changed')
  s,=x['raw_json']['senses']
  require(not s.get('form_of') and not s.get('alt_of'),'another lexical form role exists')
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for b in ar.open('database/lexemes.jsonl'):
   z=json.loads(b)
   require(z['language']!='en' or all(y.casefold() not in W for y in (z.get('lookup_forms')or[])+[z['original_spelling']]),'archival protected scope exists')
 cases=collections.defaultdict(list);checked=set();used=set()
 export=root/'national'/'active-handoff-v64'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 env=dict(((x['model'],x['ref']),x) for x in load(export) if x['kind']=='external' and x['ref'] in {n+'\t'+p for n,p in TARGET})
 for q in load(pin):
  if q['lane']!=lane:continue
  n,pos=q['word'],q['pos']; k=n,pos
  m,ord0,_=TARGET[k]; ref=n+'\t'+pos
  require(k not in used and m==q['model']==q['wrong_model'] and ref==q['ref'] and
     q['no_alternate_first_formative_supports_target_model'] and q['no_automatic_membership_or_family_exclusion'] and
     not any(q[x]for x in ('rank_changed','frequency_changed','membership_changed','global_certificate')),
     'wrong model scope widened')
  i,source,d=seen[k];s,=d['senses']
  require((q['source_line'],q['source_row_sha256'],q['source_sense'],q['source_glosses'],q['source_slot'])==(i,source,s.get('id'),s.get('glosses'),0)
      and q['literal_etymology']==d['etymology_text'] and q['original_dictionary_sha256']==ED and q['frozen_inventory_receipt_sha256']==I
      and q['exact_rank']==env[m,ref] and env[m,ref]['rank_ordinal']==ord0 and digest(export)==q['exact_v64_rank_stream_sha256'],
      'exact typed, physical or previously verified payload differs')
  for a in q['authorities']:
   key=canon(a)
   if key in checked:continue
   f=proof/'source'/a['source_file']
   require(f.name==a['source_file'] and digest(f)==a['source_original_sha256'],'original authority changed')
   if p:=a.get('physical_page'):
    b=subprocess.check_output(['pdftotext','-layout','-f',str(p),'-l',str(p),str(f),'-']).decode(errors='replace')
   else:b=f.read_text(errors='replace')
   s=plain(b)
   require(all(v.casefold() in s.casefold() for v in a['verified_locators']),'printed original marker missing')
   checked.add(key)
  cases[m].append(q);used.add(k)
 require(used==set(TARGET),'all reviewed exact projections must be checked')
 mods={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for w in W:
   require(not db.execute("select 1 from lexical_identity where language='en' and lower(word)=lower(?)",(w,)).fetchone(),'indexed lexical identity collision prevented')
   for t in ('residual','intake_identity','owner_model_resolution','direct_model_review','stage643_owner_scope_reapplication','stage643_national_residual_reconciliation'):
    require(not db.execute('select 1 from '+t+' where instr(lower(payload),lower(?)) limit 1',(w,)).fetchone(),'protected or unresolved owner candidate')
  for m,L in cases.items():
   for t in sorted(TABLES):
    pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
    rp=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
    p,r=json.loads(pp),json.loads(rp)
    remain_first=p['recorded_competitors']; rows=[];tuples=[]; ords=[]
    for q in L:
     a=q['rank_table_witnesses'][t];i=a['rank_ordinal']; row=a['exact_typed_rank_row']; ref=q['ref']
     require(sha(pp.encode())==a['current_pool_sha256'] and sha(rp.encode())==a['current_rank_sha256']
          and remain_first[i]==row and row[:2]==['external',ref] and remain_first.count(row)==1
          and r['open_external_competitors'].count(a['original_rank_external_tuple'])==1 and a['original_rank_external_tuple']==row[1:3]
          and a['unchanged_no_locally_certified_leader'],'current comparator or profile changed')
     rows.append(row); tuples.append(row[1:3]);ords.append(i)
    floor=p['representative_F_lower']
    keep=[z for z in remain_first if z not in rows]
    require(floor is None and not any(p[k] for k in ('coverage_complete','global_certified','strict_recorded_representative','documented_representative'))
      and p['status']==r['current_recorded_pool_status'] and len(keep)==(14 if m==V else 8)
      and all(x in remain_first for x in p['unbounded_or_overlapping_recorded_competitors']),
      'no-incumbent math changed')
    prior_flagged=p['unbounded_or_overlapping_recorded_competitors']
    p['recorded_competitors']=keep
    p['unbounded_or_overlapping_recorded_competitors']=[z for z in prior_flagged if z not in rows]
    r['open_external_competitors']=[z for z in r['open_external_competitors'] if z not in tuples]
    a=dict(lane=lane,language='en',rank_table=t,model=m,exact_removed_comparison_rows=rows,exact_removed_ordinals=ords,
           prior_pool_sha256=sha(pp.encode()),prior_rank_sha256=sha(rp.encode()),remaining_comparisons=len(keep),remaining_historically_flagged=len(p['unbounded_or_overlapping_recorded_competitors']),
           pure_rank_only=True,global_certified=False,source_packet_sha256=P)
    mods[t,m]=(p,r,a)
 out.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for (t,m),(p,r,a) in sorted(mods.items()):
    db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),m,t))
    db.execute('insert into '+T+' values (?,?,?)',(t,m,canon(a)))
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=base,output_sha256=digest(out),exact_typed_comparisons_removed=3,
             strict_or_global_certification_added=False,member_or_frequency_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out','original'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--verified-census',type=Path)
 p.add_argument('--lane',choices=('less','cond'),required=True);p.add_argument('--base-hash',required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.base_hash,a.original,a.verified_census)))
