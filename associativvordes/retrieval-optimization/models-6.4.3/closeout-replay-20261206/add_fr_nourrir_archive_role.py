"""Append one exact archive-safe derivative-rank role; all catalogue rows stay."""
import gzip, hashlib, itertools, json, sqlite3, sys
from pathlib import Path
src,owner,index,queue,diagnose,oldgate,out=map(Path,sys.argv[1:])
def h(b):return hashlib.sha256(b).hexdigest()
def c(q):return json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def rows(p):
    with gzip.open(p,'rt') as f:return list(map(json.loads,f))
def pin(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
i='et11:membership:8369'
d,=[r for r in rows(diagnose) if r['scope']==i]
p=d['pinned_source']
assert pin(src)==p['source_edition_sha256']=='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
with gzip.open(src,'rb') as f:
    raw=next(itertools.islice(f,p['original_line']-1,p['original_line']))
assert (h(raw),h(raw.rstrip(b'\r\n')))==(p['raw_sha256'],p['trimmed_raw_sha256'])
j=json.loads(raw)
assert (j['word'],j['lang_code'],j['pos'])==('nourrir','fr','verb')
assert j['senses'][0]['glosses']==p['sense_slots']['0']==['Sustenter, servir d’aliment.']
a=sqlite3.connect(owner.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
b=sqlite3.connect(index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
e=json.loads(a.execute('select payload from archival_diagnostic where id=?',(i,)).fetchone()[0])
assert h(c(e).encode())==d['exact_identity_payload_sha256']
assert (e['id'],e['word'],e['lexeme_id'],e['sense_id'],e['language'],e['family_id'],e['gloss'],e['locator'])==(i,d['word'],d['lexical_identity'],d['sense'],d['language'],d['family'],d['archive_gloss'],d['archive_locator'])
assert e['status']=='working_included' and e['source_status']=='confirmed' and e['effective_state']=='derivative_working_only'
assert not any(b.execute(q,(i,)).fetchone() for q in ('select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?','select 1 from residual where protected=1 and id=?'))
assert not b.execute('select 1 from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(e['lexeme_id'],)).fetchone()
for q in ('select 1 from owner_decision o join owner_entry a on a.id=o.entry_id where o.status=\'excluded\' and a.language=\'fr\' and a.word=\'nourrir\'',):
    assert not a.execute(q).fetchone()
q,=[r for r in rows(queue) if r['id']==i]
assert not q['protected'] and q['authority']=='previous_admitted_archive_scope' and (q['word'],q['family'],q['lexeme'])==(e['word'],e['family_id'],e['lexeme_id'])
base=json.loads(gzip.decompress(oldgate.read_bytes()))
assert base['schema']=='stage643-inherited-role-methodology-review/1' and base['rank_only_eligible']==38
role=dict(scope=i,word=q['word'],language='fr',family=q['family'],lexeme=q['lexeme'],sense=e['sense_id'],pos='verb',
   reason='archived_direct_phonological_inheritance',pinned_role='inherited_base_no_lexical_first_formative',
   authority=q['authority'],archive_identity_payload_sha256=h(c(e).encode()),archive_locus=e['locator'],archive_gloss=e['gloss'],
   source_edition_sha256=p['source_edition_sha256'],source_locus=['fr',p['source_edition_sha256'],p['original_line'],p['raw_sha256'],0],
   publisher=d['publisher'],second_publisher='https://www.cnrtl.fr/etymologie/nourrir',
   remove_derivative_competition=True,preserves_membership=True,preserve_membership=True,model_assignment=None,direct_A_bypass_asserted=False,
   review_note='Exact feeding sense of the inherited verb, Latin nutrire. Regular sound change is not a separate lexical formative; this does not change admissibility, membership, frequency, any other sense or production.')
base['schema']='stage643-inherited-role-methodology-review/2';base['rank_only_eligible']=39
base['reason_counts'][role['reason']]=1;base['input_role_counts'][role['pinned_role']]+=1
base['exact_scope_reviews'].append(role);base['exact_scope_reviews'].sort(key=lambda r:r['scope'])
raw=(json.dumps(base,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
out.write_bytes(gzip.compress(raw,mtime=0));print(h(raw),pin(out))
