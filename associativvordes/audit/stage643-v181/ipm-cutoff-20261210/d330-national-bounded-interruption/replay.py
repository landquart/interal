"""Add one tightly bounded documentary subreading without changing any old table, rank or membership."""
import argparse, hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,logical_hash,sha
PARENT='1299156f6004787ed7badacb525080ee9c1029766d2bfe4e3ba1d94c96045f7e'
PHYSICAL='721cb3f6e1b85b77f2c88e9dc239b2394114ca1f4665e789fff3ad7bb9e379cf'
K='stage643_v181_reconciled_census'
OLD='stage643_v328_effective_scope_formation'
OLDTAB='stage643_v328_national_formation_scope_overlay'
NEW='stage643_v330_national_formation_scope_overlay'
V='stage643_v330_effective_scope_formation'
D='documented_formation_admission_separate'
RULE='bounded_formation_subreading_only'
RUP='stage643:model:rup:en:latin-pivot:interruptio'
RIVAL='stage643:model:rup:en:prefix:between:inter'
CURRENT=Path(__file__).resolve().parent
SPECS=(
 ('self-interruption','noun','2d49dd2ae1202965ad901572a35547b876f10d9c8a4c44461913f8bccb9c6ea6','2cea7e34c6468c1bb1c96ff12dcae32f2b669900243fe436072f1eca18d043e8',1314183),
 ('expositive','adj','7c304a34fe505909efb2e996d1dda1ea9940ce64c427b68f7467be2078be530f','ff26bbbeec4b0485eef61a37825104a18c93a11f72bb684bc2d082053d6b37d7',275031),
 ('reflectron','noun','9e1aa3063a74fee2e4ffe6999485ef5e260d58c9605c8f0fe0ea66bcd8de8a0a','a60072ac912238130120f056ebc0e0c7e5075067e9f5e3495e713f69b1984947',309127),
 ('detainer','noun','0e5c0dfed635ab9a93e53a77d58b991c6d788d93fd691713ff153f977a9b4175','6ddafb7c0da3edade62d5fa15a7cf95c240577f3ff0bb063adf4a37593d1af5c',322321))
INTER='b363179e96603f7352ecf9b4e5c3b9cc28e93e37dbfa913487c81014f9aafe63'
def h(v):return hashlib.sha256(v.encode()).hexdigest()
def get(db,t,k):
 data,=db.execute(f'SELECT payload FROM {t} WHERE id=?',(k,)).fetchone()
 return data
def by_view(db,v,c,i):
 return db.execute(f'SELECT development_overlay,exact_whole_slot_model,exact_whole_slot_status FROM {v} WHERE census_id=? AND source_slot=?',(c,i)).fetchone()
def counts(path,v):
 q=json.loads(subprocess.check_output([sys.executable,str(CURRENT/'census.py'),str(path),v]))
 return q['exact_unresolved_scope_counts']
def make_packet(db):
 s=json.loads((CURRENT/'loci.json').read_text(encoding='utf-8'));packet=[]
 for name,pos,cid,expect,rid in SPECS:
  raw=get(db,K,cid); j=json.loads(raw); a=j['slots'][0]
  assert h(raw)==expect and j['reference']==name+'\t'+pos
  assert a['source'][1:3]==[rid,0] and not a['holds']
  assert by_view(db,OLD,cid,0)==(None,None,'undecided')
  packet.append(dict(s[name],census_id=cid,census_sha256=expect,view_slot=0,
    reference=j['reference'],source=a['source'],raw_glosses=a['glosses'],
    membership_admitted=False,frequency_changed=False,rank_changed=False,
    development_only=True,whole_head_formation_claimed=False,other_slots_unchanged=True))
 shared=json.loads(get(db,K,INTER))['slots'][0]
 assert shared['source']==packet[0]['source'] and by_view(db,OLD,INTER,0)==(None,'stage643:model:inter:en:latin-pivot:interrumpo',D)
 assert by_view(db,OLD,SPECS[-1][2],1)==(None,'stage643:model:ten:en:prefix:away:de',D)
 assert not db.execute("select 1 from model where language='en' and family='et11:family:pon' and id like '%expositivus%'").fetchone()
 for model,mid,msha,bsha in [
  (RUP,'et11:membership:10060','3aeebe757bab22ef78f8cd7172db1c08e7689e5ef5bf5c5c5019d4657b8a34db','f5a20644bfc229f3ddbd1b2c3eb9b200a87ceb50d48b8ecc0aebc67aa9f5bdb9'),
  (RIVAL,'et11:membership:10059','c519e2977446d025c700c8085eeb49cae18b257990230e5ae17642e9cf1c8f3a','763e364463123b4da00f51633985effbee2db717d30e6e6c7754449d2a7d44c8')]:
  assert h(get(db,'model',model))==msha and h(get(db,'membership',mid))==bsha
  assert db.execute('select model_id from binding where membership_id=?',(mid,)).fetchone()==(model,)
 row=packet.pop(0)
 row.update(disposition=RULE,proposed_model=RUP,
    proof=dict(alternative_model=RIVAL,whole_scope_open=True,old_rank_comparator_preserved=True))
 return row,packet
def run(base,out):
 assert sha(base)==PHYSICAL,'unverified D328 parent'
 q=counts(base,OLD); assert q=={'en':103,'de':33}
 out.mkdir()
 idx=out/'D330N.sqlite'
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as db:
  db.execute('pragma foreign_keys=on')
  db.execute('attach database ? as orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(db,{OLDTAB})==PARENT
  row,holds=make_packet(db)
  db.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL,source_scope TEXT NOT NULL,source_slot INT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_scope),FOREIGN KEY(census_id) REFERENCES {K}(id)) WITHOUT ROWID')
  db.execute(f'INSERT INTO {NEW} VALUES (?,?,?,?)',(row['census_id'],':'.join(map(str,row['source'][:4])),0,J(row)))
  db.execute(f"""CREATE VIEW {V} AS
   SELECT c.census_id,c.source_slot,c.reference,c.original_slot,
          COALESCE(p.payload,c.development_overlay) AS development_overlay,
          c.exact_whole_slot_model,c.exact_whole_slot_status
   FROM {OLD} c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  db.commit()
  tables=[x for (x,) in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' order by name")]
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert not db.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone(),('old table drift',t)
  assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
  assert by_view(db,V,row['census_id'],0)==(J(row),None,'undecided')
  assert by_view(db,V,INTER,0)==by_view(db,OLD,INTER,0)
  assert db.execute(f'SELECT count(*) FROM {V} WHERE development_overlay IS NOT NULL AND exact_whole_slot_model IS NOT NULL').fetchone()==(313,)
  logic=logical_hash(db,{NEW})
 after=counts(tmp,V);assert q==after
 os.replace(tmp,idx)
 receipt=dict(parent_logical_sha256=PARENT,logical_sha256=logic,
    physical_sha256=sha(idx),canonical_membership_changes=0,rank_changes=0,
    source_interval_changes=0,production_changed=False,global_certified=False,complete=False,
    exact_atomic_overlays=1,resolved_whole_scopes=0,open_by_language=after,
    changed_tables={NEW:1},new_views=[V],integrity_check='ok',foreign_key_check='ok',
    bounded_overlay=row,parallel_holds=holds)
 for x in ('integration-receipt.json','parent.json'):(out/x).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('database',type=Path);p.add_argument('out',type=Path)
 args=p.parse_args()
 run(args.database,args.out)
