#!/usr/bin/env python3
"""Replay numbered Latin time model exclusion of the two exact anatomical adjective roles."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tarfile,tempfile,zipfile
from pathlib import Path
from reconcile_national_formation import canon,digest,require
from apply_reviewed_exact_compounds_and_source_rejoins import ARCH
from apply_v44_parent_reading_disambiguation import GC,plain
T='stage643_v78_exact_time_branch_rank_guards'
M='stage643:model:tempor:en:latin-pivot:temporalis'
TS=('stage643_model_rank','stage643_working_rank')
BASE={'less':'cc25f46909190cf96a7889faa2b122970a87f392a3a5526e8b82f82fcb50bc90',
      'cond':'6815a40fb1b3e525386ebda8edbc47e910939b83d598cf5aa2cb1954ecd81b50'}
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
P='3bf3d826954cca31060e95656e62d0062c8180a7f83ed432ded6e5b815bd9e45'
I='a12dcfd1656f23651909b0a058ebbf3cf505425db37b5a8f4338b93ff07ca7cf'
G='ef852d9bb7fe5bfbfe18e125e48220a17a4a9ddb98753fd3f6750b52d1786327'
O='v76-v78-exact-anatomic-time-branch-rank-guards.jsonl'
W={'basotemporal','frontotemporal'}
N=W|{'abtemporal','extratemporal'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def scan(raw):
 require(digest(raw)==ED,'full frozen English edition drift')
 found=[]
 pattern=re.compile(rb'"word"\s*:\s*"(' +b'|'.join(w.encode() for w in sorted(N))+rb')"',re.I)
 with gzip.open(raw,'rb') as f:
  for i,b in enumerate(f,1):
   if not pattern.search(b):continue
   j=json.loads(b)
   if j['lang_code']=='en' and j['word'].casefold() in N:
    found.append(dict(line=i,raw_sha256=sha(b.rstrip(b'\r\n')),raw_json=j))
 require({x['raw_json']['word'].casefold() for x in found}==N,'required native head inventory incomplete')
 return found
def run(root,proof,prev,out,lane,original,extra,receipt=None):
 h=root/'national'; f=proof/O; a=proof/'full-original-inventory.json'; g=proof/'v76-two-typed-temporal-branch-audit.json'
 require(not out.exists() and digest(prev)==BASE[lane] and digest(f)==P and digest(a)==I and digest(g)==G and digest(root/'et11.zip')==ARCH
    and digest(original)==ED,'immutable release input changed')
 got=scan(original) if receipt is None else list(map(json.loads,receipt.read_bytes().splitlines()))
 raw=json.loads(a.read_bytes()); ints=[{k:x[k] for k in ('line','raw_sha256','raw_json')}for x in raw['full_dictionary_inventory'] if x['head'].casefold() in W]
 require([x for x in got if x['raw_json']['word'].casefold() in W]==ints and raw['lexicon_sha256']==ED,'frozen anatomical and time controls not reproduced')
 evidence=[x for x in map(json.loads,f.read_bytes().splitlines()) if x['lane']==lane]
 require(len(evidence)==2 and {q['rank_table'] for q in evidence}==set(TS),'rank mirrors changed')
 checked=json.loads(g.read_bytes()); ga=checked['lanes'][lane]; require(checked['archive_sha256']==ARCH,'archive versions changed')
 with zipfile.ZipFile(root/'et11.zip') as ar:
  for n,a0 in checked['archive_exact_literal_coverage'].items():
   checksum=hashlib.sha256()
   for b in ar.open(n):
    checksum.update(b); require(not any(w.encode() in b.lower() for w in W),'archived owner or model scope collision')
   require(checksum.hexdigest()==a0['sha256'] and not a0['literal_hits'],'exact immutable archive census changed')
 common=evidence[0]; require(all(q['proof_of_exact_old_model_time_constraint']==common['proof_of_exact_old_model_time_constraint'] for q in evidence),'two mirrors not same model proof')
 for z in common['proof_of_exact_old_model_time_constraint']:
  n=z['original_named_graph_file']; q=extra/n
  require(n in {'multilingual-shared-numbered-ancestor-histories.jsonl.gz','classical-numbered-ancestor-roles.jsonl.gz'} and digest(q)==z['artifact_sha256'],'old approved graph drift')
  rows=[json.loads(b) for b in gzip.open(q,'rb') if sha(b.rstrip(b'\n'))==z['record_sha256']]
  require(rows==[z['proof']] and rows[0]['stable_model']==M and rows[0]['reference'][-1][-1]==['I'],'numbered time branch was not originally pinned')
 pa=h/'v44-proof/gcide-0.54.tar.xz'
 require(digest(pa)==GC,'printed dictionary source changed')
 with tarfile.open(pa,'r|xz') as ar:
  for a0 in ar:
   if a0.name=='gcide-0.54/CIDE.T': text=ar.extractfile(a0).read();break
  else:raise ValueError('printed dictionary T missing')
 for z in common['independent_printed_anatomy_vs_time']:
  b=text[z['offset']:z['end']]
  require(z['archive_sha256']==GC and z['member_sha256']==sha(text) and z['source_record_sha256']==sha(b) and
      z['verified_source_locator'] in plain(b.decode('latin1')),'printed anatomical/time contrast changed')
 old=h/'v36-proof/exact-technical.jsonl'; ol={sha(b):json.loads(b) for b in old.read_bytes().splitlines()}
 for z in common['sole_native_scopes']:
  a0,=[x for x in got if x['raw_json']['word']==z['word']]; j=a0['raw_json']; s,=j['senses']
  require(z['word'] in W and (a0['line'],a0['raw_sha256'],j['pos'],s['id'],s['glosses'],j['etymology_text'])==
    (z['source_line'],z['source_row_sha256'],'adj',z['source_sense'],z['source_glosses'],z['literal_formation']) and not any(s.get(k) for k in ('form_of','alt_of')),
    'whole frozen typed warning drift')
  for v in z['preserved_v36_historical_relatedness_and_clinical_proof']:
   s0=ol[v['proof_sha256']];require(s0['word']==z['word'] and s0['source_sense']==z['source_sense'] and
    s0['specialist_sources']==v['source_urls'],'old scoped evidence not present')
 mods={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  for n,ss in ga['audited_protected_tables'].items():
   require(n.isidentifier() and not ss,'reviewed policy collision')
   for w in W:
    require(not db.execute('select 1 from '+n+' where instr(lower(payload),?) limit 1',(w,)).fetchone(),'owner or protected surface found')
  for w in W:require(not db.execute("select 1 from lexical_identity where language='en' and lower(word)=?",(w,)).fetchone(),'already indexed identity')
  for v in ga['verified_active_time_anchors']:
   b,=db.execute('select m.payload from membership m join binding t on m.id=t.membership_id where m.id=? and m.sense_id=? and t.model_id=?',
       (v['id'],v['sense'],M)).fetchone()
   require(sha(b.encode())==v['hash'] and json.loads(b)==v['record'],'time anchor changed unexpectedly')
  for q in evidence:
   t=q['rank_table']; z=q['exact_local_rank']; require(q['model']==M and z==ga['rank_tables'][t] and all(q[k] for k in
       ('no_bare_scope_changed','no_root_family_exclusion','does_not_define_or_admit_new_anatomic_model','no_frequency_membership_or_binding_write')),
       'reviewed proof widened unexpectedly')
   rp,=db.execute('select payload from '+t+' where model=?',(M,)).fetchone(); pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()
   r=json.loads(rp);p=json.loads(pp); L=p['recorded_competitors']; inds=z['source_ordinals']; D=[L[i] for i in inds]
   require(sha(rp.encode())==z['model_rank_sha256'] and sha(pp.encode())==z['comparison_pool_sha256'] and D==z['source_rows'] and
       {tuple(v[:2]) for v in D}=={('external',w+'\tadj')for w in W} and all(L.count(v)==1 and r['open_external_competitors'].count(v[1:3])==1 for v in D)
       and L[z['retained_bare']['ordinal']]==z['retained_bare']['row'] and not p['coverage_complete'] and not p['global_certified']
       and p['status']==r['current_recorded_pool_status']==z['representative_status_before']==z['representative_status_after'] and p['status']=='documented_intervals_overlap',
       'reviewed exact model rank preimage differs')
   keep=[v for v in L if v not in D]; over=[v for v in p['unbounded_or_overlapping_recorded_competitors'] if v not in D]
   require(keep==z['other_local_candidates'] and over==z['other_overlaps'] and len(over)==z['overlap_after'] and
       not p['documented_representative'] and not p['strict_recorded_representative'],'new inappropriate consensus or candidate status')
   p['recorded_competitors']=keep;p['unbounded_or_overlapping_recorded_competitors']=over
   r['open_external_competitors']=[v for v in r['open_external_competitors'] if v not in [w[1:3] for w in D]]
   mods[t]=p,r,dict(lane=lane,language='en',rank_table=t,model=M,pure_rank_only=True,global_certified=False,
       exact_removed_comparison_rows=D,exact_removed_ordinals=inds,remaining_comparisons=len(keep),remaining_historically_flagged=len(over),
       source_packet_sha256=P,guard_packet_sha256=G)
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
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),exact_typed_comparisons_removed=2,
             strict_or_global_certification_added=False,member_or_frequency_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('root','proof','prev','out','original','extra'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--verified-census',type=Path);p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.root,a.proof,a.prev,a.out,a.lane,a.original,a.extra,a.verified_census)))
