"""Reproduce the exact VAC banquet void root-deformation determination without changing the index."""
import hashlib, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
from apply_bounds import J,logical_hash,sha
ROOT=Path(__file__).parent
K='stage643_v181_reconciled_census'
OLD='stage643_v393_effective_scope_formation'
OLDTAB='stage643_v393_national_formation_scope_overlay'
NEW='stage643_v394_national_formation_scope_overlay'
VIEW='stage643_v394_effective_scope_formation'
CID='26096cab2d6b5dd4b7832212e0af58b84e178a90bbf8dbab4783e298abeace26'
CENSUS='51afb8477e52796c65d0428c722f670d4c6a2c4158a9ae195c5e6a4897fad170'
BASE_LOG='d1e0b8c4a9775a8d7532895fbd8c95c11cf962b2e9dfe680a7aec021fe9b7c6d'
BASE_BIN={'e44b924b6a537384bef20b3cf681b648add36515f58e0f0a7c3c2de9f69f7453','e7fce7a03610b35f37f2f45ac20fcce9035672d3fe9c4c10e1572b8ec4d1d145'}
DISP='documented_deformed_root_from_target_family'
REF='void\tnoun'
MODEL='stage643:model:vac:en:latin-pivot:vacuus'
def dig(s):return hashlib.sha256(s.encode()).hexdigest()
def count(db,view):
 return json.loads(subprocess.check_output([sys.executable,str(ROOT/'census.py'),str(db),view]))['exact_unresolved_scope_counts']
def get(d,t,k):
 return d.execute(f'SELECT payload FROM {t} WHERE id=?',(k,)).fetchone()[0]
def run(base,out):
 assert sha(base) in BASE_BIN and count(base,OLD)=={'en':30,'de':7}
 out.mkdir()
 tmp=out/'partial.sqlite'
 shutil.copyfile(base,tmp)
 with sqlite3.connect(tmp.resolve().as_uri(),uri=True) as c:
  c.execute('PRAGMA foreign_keys=ON')
  c.execute('ATTACH DATABASE ? AS orig',(base.resolve().as_uri()+'?mode=ro&immutable=1',))
  assert logical_hash(c,{OLDTAB})==BASE_LOG
  original=get(c,K,CID)
  assert dig(original)==CENSUS
  scope=json.loads(original)
  a=scope['slots'][11]
  assert (scope['reference'],scope['family'],scope['language'])==(REF,'et11:family:vac','en')
  assert a['source'][1:3]==[11264,0] and not a['holds']
  assert a['glosses']==['A voidee.']
  assert a['source'][3]=='cc319e66e5cf48c317ccccf2e5d617f76dc8ce2f081c78208d49d3f2b87d9e08'
  assert dig(get(c,'membership','et11:membership:12298'))=='9b38a31a05259b1cc234d3cb47000b05c75d411a382fdd712d8a95e233a7242a'
  exact=c.execute(f'WITH b AS MATERIALIZED(SELECT * FROM {OLD}) SELECT development_overlay,exact_whole_slot_model,exact_whole_slot_status FROM b WHERE census_id=? AND source_slot=11',(CID,)).fetchone()
  prior, model, status=exact
  assert model is None and status=='undecided'
  prior_check=json.loads(prior)
  assert prior_check['disposition']=='documented_historical_scope_boundary' and prior_check['source']==a['source']
  sibling=c.execute(f'WITH b AS MATERIALIZED(SELECT * FROM {OLD}) SELECT source_slot,exact_whole_slot_status FROM b WHERE census_id=? AND source_slot!=11 ORDER BY source_slot',(CID,)).fetchall()
  assert sibling==[(i,'prior_exact_scope_hold') for i in range(11)]
  rk={}
  for table in ('stage643_model_rank','stage643_working_rank'):
   raw=c.execute(f'SELECT payload FROM {table} WHERE model=?',(MODEL,)).fetchone()[0]
   p=json.loads(raw);lo=p['frequency_bounds'][0];hi=dict(p['open_external_competitors'])[REF]
   assert (hi,lo)==(42.813299052165405,6.518020865179184) and hi>lo
   rk[table]=dict(cap=hi,floor=lo,payload_sha256=dig(raw))
  roster=sorted(json.loads(p)['word'] for (p,) in c.execute("SELECT payload FROM membership WHERE family='et11:family:vac' AND language='en'"))
  assert roster==['evacuate','evacuation','evacuee','vacancy','vacant','vacation','vacationer','vacuity','vacuous','vacuum']
  sources=json.loads((ROOT/'sources.json').read_text())
  assert len(sources)>=3 and all(s[0].startswith('https://') for s in sources)
  proof=dict(disposition=DISP,census_id=CID,census_sha256=CENSUS,source=a['source'],view_slot=11,exact_gloss=a['glosses'],family=scope['family'],reference=REF,sources=sources,prior_overlay_sha256=dig(prior),prior_overlay=prior_check,analysis='Court banquet void is a shortened form of voidee; the French branch is historically related to vacuus. Thomsen models the dorsal consonant as vocalized into a diphthong; this is a historical reflex, not a consonantal reflex in a recognizable modern root group. In this exact English reading /vɔɪd/ keeps v-, but the /d/ comes from the donor stem vider beyond the Latin vac- consonantal skeleton and the dorsal is recoverable only from earlier forms. All ten approved English VAC controls visibly retain vac. Methodology, p.35, distinguishes discernible preserved root consonants from changes recoverable only from an earlier etymon. The negative development disposition is exact to the recorded banquet sense, not a new exclusion of any sibling or a frequency pruning.',recorded_rank_for_context_only=rk,attested_canonical_anchor='et11:membership:12298',canonical_changes=False,index_write=False,rank_changes=False,frequencies_changed=False)
  c.execute(f'CREATE TABLE {NEW}(census_id TEXT NOT NULL REFERENCES {K}(id),source_slot INTEGER NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(census_id,source_slot)) WITHOUT ROWID')
  c.execute(f'INSERT INTO {NEW} VALUES (?,11,?)',(CID,J(proof)))
  c.execute(f"""CREATE VIEW {VIEW} AS WITH prior AS MATERIALIZED (SELECT * FROM {OLD})
  SELECT c.census_id,c.source_slot,c.reference,c.original_slot,COALESCE(p.payload,c.development_overlay) AS development_overlay,
         c.exact_whole_slot_model,CASE WHEN p.payload IS NOT NULL THEN '{DISP}' ELSE c.exact_whole_slot_status END AS exact_whole_slot_status
  FROM prior c LEFT JOIN {NEW} p ON p.census_id=c.census_id AND p.source_slot=c.source_slot""")
  c.commit()
  tables=sorted(x for (x,) in c.execute("SELECT name FROM orig.sqlite_master WHERE type='table'"))
  for t in tables:
   for u,v in (('main','orig'),('orig','main')):
    assert c.execute(f'SELECT 1 FROM (SELECT * FROM {u}."{t}" EXCEPT SELECT * FROM {v}."{t}") LIMIT 1').fetchone() is None,t
  assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
  assert not c.execute('pragma foreign_key_check').fetchall()
  delta=c.execute(f"""WITH n AS MATERIALIZED(SELECT * FROM {VIEW}),o AS MATERIALIZED(SELECT * FROM {OLD})
  SELECT n.census_id,n.source_slot,n.exact_whole_slot_status,n.exact_whole_slot_model FROM n JOIN o USING(census_id,source_slot)
  WHERE n.development_overlay IS NOT o.development_overlay OR n.exact_whole_slot_model IS NOT o.exact_whole_slot_model OR n.exact_whole_slot_status IS NOT o.exact_whole_slot_status""").fetchall()
  assert delta==[(CID,11,DISP,None)]
  logic=logical_hash(c,{NEW})
 after=count(tmp,VIEW);assert after=={'en':29,'de':7}
 dst=out/'D394N.sqlite';os.replace(tmp,dst)
 receipt=dict(parent_logical_sha256=BASE_LOG,logical_sha256=logic,physical_sha256=sha(dst),open_by_language=after,resolved_whole_scopes=1,canonical_membership_changes=0,rank_changes=0,source_interval_changes=0,development_models_added=[],production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok',proof=proof)
 for name in ('integration-receipt.json','parent.json'):(out/name).write_text(J(receipt)+'\n')
 print(J(receipt))
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]))
