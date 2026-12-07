#!/usr/bin/env python3
"""Remove one exact inadmissible English rank comparison, not a lexeme."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from html import unescape
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH
M='stage643:model:vac:en:prefix:out:ex'
R='bakwit\tnoun'
T='stage643_v76_exact_bakwit_rank_guards'
BASE='eac0352f4d3ae16c9a45903611fbcfef7232640d832d19302a91518de5e15407'
E='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
P='8801c0f8938f86a727602db62c00b82df7324a80ddb60a9d9b4b3dd840c67976'
G='62a24673a9ac66a7f28c3e06fb3651ca8e46666e2a87d31e04634e14258d558e'
TS=('stage643_model_rank','stage643_working_rank')
sha=lambda b:hashlib.sha256(b).hexdigest()
def scan(raw):
 require(digest(raw)==E,'full pinned English edition drift')
 found=[]
 pattern=re.compile(rb'"word"\s*:\s*"bakwit"',re.I)
 with gzip.open(raw,'rb') as f:
  for i,b in enumerate(f,1):
   if not pattern.search(b):continue
   j=json.loads(b)
   if j['lang_code']=='en' and j['word'].casefold()=='bakwit':found.append((i,sha(b.rstrip(b'\r\n')),j))
 require(len(found)==1,'native frozen head no longer unique')
 i,s,j=found[0]
 return dict(line=i,raw_sha256=s,raw_json=j,full_source_sha256=E)
def run(root,proof,prev,out,original,receipt=None):
 pin=proof/'bakwit-pinned-source.jsonl'; guard=proof/'v74-bakwit-rank-audit.json'
 require(not out.exists() and digest(prev)==BASE and digest(pin)==P and digest(guard)==G and digest(root/'et11.zip')==ARCH,'immutable release input drift')
 z=json.loads(pin.read_bytes()); c=scan(original) if receipt is None else json.loads(receipt.read_bytes())
 require(c['full_source_sha256']==digest(original)==E and all(c[k]==z[k] for k in ('line','raw_sha256','raw_json')),'frozen English lexical head changed')
 j=z['raw_json']; s,=j['senses']
 require((j['word'],j['lang_code'],j['pos'],s.get('id'),s.get('glosses'))==
  ('bakwit','en','noun','en-bakwit-en-noun-UBv71ecP',['An evacuee.']) and not s.get('form_of') and not s.get('alt_of')
  and j['etymology_text']=='Borrowed from Cebuano bakwit, from English evacuate.'
  and not re.search('(?:vac|ex)',j['word'],re.I),'exact wrong-model proof no longer holds')
 q=json.loads(guard.read_bytes()); g=q['lanes']['less']; assert q['archive_sha256']==ARCH
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for n,a in q['archive_exact_literal_coverage'].items():
   h=hashlib.sha256()
   with ar.open(n) as f:
    for b in f:
     h.update(b); require(b'bakwit' not in b.lower(),'archival exclusion/protection conflict')
   require(h.hexdigest()==a['sha256'] and not a['literal_hits'],'exact immutable archive census changed')
 primary=proof/'v74-exact-bakwit-less-rank-guard.jsonl'
 require(digest(primary)=='256f2a44524b319adf0ccd2d55d134acf51068a6ed2de21001307daa4cebd462','corroborating original packet changed')
 authorities=list(map(json.loads,primary.read_bytes().splitlines()))
 require({x['rank_table'] for x in authorities}==set(TS) and all(x['primary_original_sources']==authorities[0]['primary_original_sources'] for x in authorities),
          'the two mirrors diverged in reviewed proof')
 needles={
   'forman.pdf':r'mag-bakwit.{0,30}evacuate.{0,12}fr[.] Eng[.] evacuate',
   'wolff.html':r'bakwit v \[A; b2c\].{0,180}?war refugee',
   'frontiers.html':r'bakwit\s*\(local parlance/Visayan slang for evacuee/s\)'}
 for a in authorities[0]['primary_original_sources']:
  n=a['filename']; p=proof/'source'/n
  require(n in needles and p.name==n and digest(p)==a['sha256'],'original corroborating capture changed')
  if page:=a['physical_page']:
   t=subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(p),'-']).decode()
  else:t=unescape(re.sub(r'<[^<>]*>',' ',p.read_text()))
  require(re.search(needles[n],' '.join(t.split()),re.I),'original corroborating marker missing: '+n)
 mods={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for t,a in g['audited_protected_tables'].items():
   require(t.isidentifier() and a==0 and not db.execute("select 1 from "+t+" where instr(lower(payload),'bakwit') limit 1").fetchone(),'owner or protected surface found')
  require(not db.execute("select 1 from lexical_identity where language='en' and lower(word)='bakwit'").fetchone(),'already indexed identity')
  a=g['verified_active_evacuate_anchor']; anchor,=db.execute('select m.payload from membership m join binding b on m.id=b.membership_id where m.id=? and m.sense_id=? and b.model_id=?',('et11:membership:12300',a['sense'],M)).fetchone()
  require(sha(anchor.encode())==a['hash'] and a['model']==M,'historical active anchor differs')
  ev=db.execute("select * from stage643_v67_exact_next_and_intervallisch_cohorts where model=? and reference=?",(M,R)).fetchall()
  require([sha(repr(v).encode()) for v in ev]==g['active_v67_evidence_records_sha256'],'prior exact documentary reading changed')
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
   audit=dict(lane='less',language='en',rank_table=t,model=M,exact_removed_comparison_rows=[row],exact_removed_ordinals=[0],
       prior_pool_sha256=sha(pp.encode()),prior_rank_sha256=sha(rp.encode()),remaining_comparisons=len(keep),
       remaining_historically_flagged=len(over),global_certified=False,pure_rank_only=True,
       source_packet_sha256=P,guard_packet_sha256=G,why='Independent modern borrowing role: the documented nominal spelling preserves neither the historical ex boundary nor the required vac root form.')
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
 return dict(lane='less',input_sha256=BASE,output_sha256=digest(out),exact_typed_comparisons_removed=1,
             strict_or_global_certification_added=False,member_or_frequency_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out','original'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--verified-census',type=Path)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.original,a.verified_census)))
