#!/usr/bin/env python3
"""Remove one exact inadmissible English rank comparison, not a lexeme."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from html import unescape
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH
M='stage643:model:inter:en:latin-pivot:interpolo'
R='extrapolate\tverb'
T='stage643_v81_exact_extrapolate_rank_guards'
BASE={'less':'eda6cb503b0211e0e6f99bbab87a60cdea7672b661e8ceab16152e42f4479bef','cond':'2a0a0e4139f417706e3320f88a33d0e5b7cbd49c1120c65d7d08d7787bc98e3a'}
E='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
P='5db9a19ccd8bc863369a8205f1fc817973628bc3956e5a85dd839fe3fb13c5b2'
G='52a7cc53273635eec10a9521c5112579bcc51fcc0e25598ff326a37c8bcc3b40'
A='3298b38fe7554be65fc29bc5dab2c3005b12fbb86b4a4a596bf895343f1d13f6'
TS=('stage643_model_rank','stage643_working_rank')
sha=lambda b:hashlib.sha256(b).hexdigest()
def scan(raw):
 require(digest(raw)==E,'full pinned English edition drift')
 found=[]
 pattern=re.compile(rb'"word"\s*:\s*"extrapolate"',re.I)
 with gzip.open(raw,'rb') as f:
  for i,b in enumerate(f,1):
   if not pattern.search(b):continue
   j=json.loads(b)
   if j['lang_code']=='en' and j['word'].casefold()=='extrapolate':found.append((i,sha(b.rstrip(b'\r\n')),j))
 require(len(found)==1,'native frozen head no longer unique')
 i,s,j=found[0]
 return dict(line=i,raw_sha256=s,raw_json=j,full_source_sha256=E)
def run(root,proof,prev,out,lane,original,receipt=None):
 pin=proof/'full-original-inventory.json'; guard=proof/'v79-extrapolate-rank-audit.json'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(pin)==P and digest(guard)==G and digest(root/'et11.zip')==ARCH,'immutable release input drift')
 z=json.loads(pin.read_bytes()); c=scan(original) if receipt is None else json.loads(receipt.read_bytes())
 j,=[a for a in z['full_dictionary_inventory'] if a['lang']=='en']
 require(c['full_source_sha256']==digest(original)==E and all(c[k]==j[k] for k in ('line','raw_sha256','raw_json')),'frozen English lexical head changed')
 j=j['raw_json']; ss=j['senses']
 require((j['word'],j['lang_code'],j['pos'])==('extrapolate','en','verb') and len(ss)==2 and not any(s.get('form_of') or s.get('alt_of') for s in ss)
       and j['etymology_text'].endswith('From extra- + (inter)polate.') and 'inter' not in j['word'],
       'exact typed formative replacement is not uniform')
 q=json.loads(guard.read_bytes()); g=q['lanes'][lane]; require(q['archive_sha256']==ARCH,'archive versions changed')
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for n,a in q['archive_exact_literal_coverage'].items():
   h=hashlib.sha256()
   with ar.open(n) as f:
    for b in f:
     h.update(b); require(b'extrapolate' not in b.lower(),'archival exclusion/protection conflict')
   require(h.hexdigest()==a['sha256'] and not a['literal_hits'],'exact immutable archive census changed')
 primary=proof/'v79-v80-exact-extrapolate-inter-rank-guard.jsonl'
 require(digest(primary)==A,'reviewed whole-head contrast changed')
 authorities=[x for x in map(json.loads,primary.read_bytes().splitlines()) if x['lane']==lane]
 require({x['rank_table'] for x in authorities}==set(TS) and len(authorities)==2,'two mirrors not reviewed')
 source=authorities[0]['independent_printed_source']; b=proof/source['file']
 html=unescape(re.sub(r'<[^<>]*>',' ',b.read_text()))
 require(source['locator']=='EXTRA- + (INTER)POLATE' and digest(b)==source['sha256'] and source['locator'] in ' '.join(html.split()) and
    all(z['independent_printed_source']==source and z['no_lexical_or_bare_rank_changes'] and
        z['no_other_model_frequencies_or_membership_claims'] for z in authorities),'original authority or scope drift')
 for z in authorities:
  s=z['frozen_one_whole_head_all_slots']
  require(s['line']==c['line'] and s['source_row_sha256']==c['raw_sha256'] and s['literal_formation']==j['etymology_text'] and
     s['senses']==[dict(slot=i,id=v['id'],glosses=v['glosses']) for i,v in enumerate(ss)],'whole original head scope changed')
 mods={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for t,a in g['audited_protected_tables'].items():
   require(t.isidentifier() and a==0 and not db.execute("select 1 from "+t+" where instr(lower(payload),'extrapolate') limit 1").fetchone(),'owner or protected surface found')
  require(not db.execute("select 1 from lexical_identity where language='en' and lower(word)='extrapolate'").fetchone(),'already indexed identity')
  a=g['verified_active_interpolate_anchor']; anchor,=db.execute('select m.payload from membership m join binding b on m.id=b.membership_id where m.id=? and m.sense_id=? and b.model_id=?',('et11:membership:340',a['sense'],M)).fetchone()
  require(sha(anchor.encode())==a['hash'] and a['model']==M,'historical active anchor differs')
  ev=db.execute("select * from stage643_v79_exact_reused_english_reading_cohorts where model=? and reference=?",(M,R)).fetchall()
  require([sha(repr(v).encode()) for v in ev]==g['active_v79_evidence_records_sha256'],'prior exact documentary reading changed')
  for t in TS:
   a=g['rank_tables'][t]; pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()
   rp,=db.execute('select payload from '+t+' where model=?',(M,)).fetchone()
   p,r=json.loads(pp),json.loads(rp); row=a['source_record']; old=p['recorded_competitors']; f=p['representative_F_lower']
   require(sha(pp.encode())==a['comparison_pool_sha256'] and sha(rp.encode())==a['model_rank_sha256'] and a['source_ordinal']==0 and old[0]==row
      and row[:2]==['external',R] and old.count(row)==1 and row[3]>=f==a['incumbent_F_lower'] and not r['open_prior_competitors']
      and not p['coverage_complete'] and not p['global_certified'] and p['strict_recorded_representative'] is None
      and r['open_external_competitors'].count(row[1:3])==1 and p['unbounded_or_overlapping_recorded_competitors']==[x for x in old if x[3]>=f],
      'exact ranked pool is not the reviewed candidate')
   keep=[x for x in old if x!=row];over=[x for x in keep if x[3]>=f]
   require(keep==a['other_local_candidates'] and over==a['other_overlaps'] and over
      and p['status']==r['current_recorded_pool_status']==a['representative_status_before']==a['representative_status_after'],'strict bound status changed')
   p['recorded_competitors']=keep
   p['unbounded_or_overlapping_recorded_competitors']=over
   r['open_external_competitors']=[x for x in r['open_external_competitors'] if x!=row[1:3]]
   audit=dict(lane=lane,language='en',rank_table=t,model=M,exact_removed_comparison_rows=[row],exact_removed_ordinals=[0],
       prior_pool_sha256=sha(pp.encode()),prior_rank_sha256=sha(rp.encode()),remaining_comparisons=len(keep),
       remaining_historically_flagged=len(over),global_certified=False,pure_rank_only=True,
       source_packet_sha256=P,guard_packet_sha256=G,why='The complete typed verb inventory and printed dictionary document replacement of inter- by extra-; no other model or bare comparator is involved.')
   mods[t]=(p,r,audit)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for t,(p,r,a) in sorted(mods.items()):
    db.execute('update '+t+' set payload=? where model=?',(canon(r),M))
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),M,t))
    db.execute('insert into '+T+' values (?,?,?)',(t,M,canon(a)))
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),exact_typed_comparisons_removed=1,
             strict_or_global_certification_added=False,member_or_frequency_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out','original'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--verified-census',type=Path);p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.original,a.verified_census)))
