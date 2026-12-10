"""Reproduce the acceptance and evidence checks without rebuilding unchanged SQLite data."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]).resolve();t=Path(__file__).parent
sys.path.insert(0,str(t.parent))
from apply_bounds import logical_hash
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True);db.execute('pragma query_only=ON')
V='stage643_v315_effective_scope_formation'
DNA='a42cf321b01821388d8e82967529b27c6582cf6cde707ebffa16d48319435ab3'
assert logical_hash(db,{'stage643_v315_national_formation_scope_overlay'})==DNA
def go(p,*args):
 return json.loads(subprocess.check_output([sys.executable,str(t/p),str(src),*[str(x) for x in args]]))
def H(x):return hashlib.sha256(x.encode()).hexdigest()
A=go('acceptance_audit.py',V,t/'evidence'/'prioritize.py')
S=go('evidence/de-scrib/replay.py',t/'evidence/de-scrib/native.json')
old=go('evidence/en-ocul/replay.py')
a,=old['formation_only_rows']
assert a['reference']=='inoculation\tnoun' and a['source_tuple'][1:3]==[35035,4]
r,=db.execute('select payload from stage643_v181_reconciled_census where id=?',(a['census_id'],)).fetchone()
v=json.loads(r)
z=v['slots'][2];assert z['source'][1:3]==[35035,2] and z['status']=='undecided'
assert db.execute("SELECT exact_whole_slot_model FROM "+V+" WHERE census_id=? AND source_slot=2",(a['census_id'],)).fetchone()==(None,)
assert not db.execute("SELECT 1 FROM model WHERE language='en' AND family='et11:family:ocul' AND id LIKE '%inoculat%tio%'").fetchall()
ocr=dict(
  full_published_nonbiological_semantic_attestation=a,
  separate_historical_botanical_lexical_scope={'source':z['source'],'gloss':z['glosses'],'census_SHA':H(r),'source_status_kept':'undecided'},
  historical_gate='Century Dictionary p.3109 gives the Middle English noun as a Latin inoculatio borrowing and cites early gardening senses. The causative medical or metaphorical extensions do not erase the earlier recorded nominal postroot formation. Preserve the existing literal scope and the modern metaphor evidence, but do not use semantic evidence alone to declare the exact earlier formative already represented by the registered bare in- model.',
  locators=['https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=131','https://1828.mshaffer.com/d/word/inoculation'],
  canonical_model_changes=0,formation_proofs_applied=0)
print(json.dumps(dict(parent_logical_SHA=DNA,acceptance=A,german_shared_scrib_gates=S,english_named_scope_and_history=ocr,native_scope_changes=0,rank_changes=0,sqlite_changes=0,stage_complete=False),sort_keys=True,ensure_ascii=False,indent=2))
