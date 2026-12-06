"""Append exact admitted readings for added leaders; refuses any previous leader drift."""
import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
prev,latest,owner,census,first_addendum,out=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def rank(path):
 rec=json.loads((path/'rank/receipt.json').read_text())
 assert rec['inputs']['index']==sha(path/'index.sqlite')
 assert rec['output_sha256']['model-audit.jsonl.gz']==sha(path/'rank/model-audit.jsonl.gz')
 return {v['model']:v['admitted_finite_winner'] for v in read(path/'rank/model-audit.jsonl.gz') if v['admitted_finite_winner']}
earlier=rank(prev);latest_l=rank(latest)
assert len(earlier)==832 and all(latest_l.get(k)==v for k,v in earlier.items())
if census.is_dir(): raw=b''.join(z.read_bytes() for z in sorted(census.glob('replay157-association-input-census.jsonl.gz.part-*')))
else:raw=census.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='96d7ff4273d43bdbf85ec293c5f27e196f6cf7600087ecd51e3f157455e1b7cf'
assert sha(first_addendum)=='25eb1b0366ad2f0c2ac4873fe21d25c4a63dd026264d47de998bd31a2eeaa191'
prior=list(map(json.loads,gzip.decompress(raw).splitlines()))+json.loads(first_addendum.read_text())['rows']
assert len(prior)==832 and {y['model']:y['lexeme_id'] for y in prior}==earlier
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
b=db(latest/'index.sqlite');o=db(owner); result=[]; held=[]
for m,i in sorted(latest_l.items()):
 if m in earlier: continue
 hit=b.execute('select m.id,m.sense_id,m.family,m.language,l.word,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.lexeme_id=? and b.model_id=? and b.typed_frequency=1',(i,m)).fetchall()
 if len(hit)!=1: held.append(dict(model=m,lexeme=i,reason='not unique exact model and membership'));continue
 mid,s,f,l,w,_,z=hit[0];z=json.loads(z)
 arc=o.execute('select payload from archival_diagnostic where id=?',(mid,)).fetchone()
 if not arc: held.append(dict(model=m,lexeme=i,reason='exact source reading not located in this audit'));continue
 a=json.loads(arc[0])
 proof=z.get('proof',{})
 gloss_matched=z.get('gloss')==a.get('gloss')
 if not gloss_matched and z.get('authority')=='reviewed_exact_recipient_reuse_v1':
    h=hashlib.sha256(json.dumps(a,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    gloss_matched=h==z.get('exact_identity_payload_sha256') and proof.get('archive_gloss')==a.get('gloss') and proof.get('exact_authorized_scope_locus')==a.get('locator')
 if not a.get('gloss') or (a['id'],a['sense_id'],a['family_id'],a['language'],a['word'],a['lexeme_id'])!=(mid,s,f,l,w,i) or not gloss_matched:
    held.append(dict(model=m,lexeme=i,reason='exact sense or archive gloss changed'));continue
 result.append(dict(model=m,membership=mid,sense=s,family=f,language=l,word=w,lexeme=i,gloss=a['gloss'],original_archive=a['locator'],source_evidence=a['evidence_ids'],external_calls=0,scoring_done=False))
x=dict(schema="stage643-incremental-exact-derivative-readings/1",previous_leader_count=len(earlier),latest_leader_count=len(latest_l),
       previous_index=sha(prev/'index.sqlite'),latest_index=sha(latest/'index.sqlite'),latest_rank=sha(latest/'rank/model-audit.jsonl.gz'),
       old_exact_glosses=len(prior),new_exact_glosses=len(result),now_exact_glosses=len(prior)+len(result),new_unresolved=held,rows=result,
       no_new_target_proofs_or_scoring=True)
out.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
