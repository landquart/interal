import collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
w=Path('interal643-work'); rp=w/'replay-142'
p=Path('interal643-final/associativvordes/retrieval-optimization/models-6.4.3/closeout-replay-20261206')
method=Path('review-inputs/Методология_Интераля_обновлённое_содержание(1).docx')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
 with gzip.open(p,'rt') as f:return list(map(json.loads,f))
rec=json.loads((rp/'rank/receipt.json').read_text())
assert rec['inputs']['index']==sha(rp/'index.sqlite') and rec['inputs']['queue']==sha(rp/'remaining.jsonl.gz')
c=sqlite3.connect((rp/'index.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
q={x['id']:x for x in rows(rp/'remaining.jsonl.gz')}
work={x['scope']:x for x in rows(rp/'plan/work.jsonl.gz')}
pin=dict(re.findall(r"'([^']+base-role\.jsonl\.gz)':'([0-9a-f]{64})'",(p/'plan_remaining_closeout.py').read_text()))
files=re.findall(r'--base-role "\$pack/([^"]+)"',(p.parent/'replay_stage643_closeout.sh').read_text())
assert len(files)==11 and all(sha(p/f)==pin[f] for f in files)
R={
 'criar':('direct_inheritance_or_grammatical_theme','Creare > criar; present/infinitive morphology does not create separate lexemes, and exact frozen slots preserve all verb meanings.'),
 'fierro':('phonological_or_orthographic_variant','Ferrum > fierro, same inherited noun route as the variant hierro; metonymic senses do not show added lexical formative.'),
 'ánima':('same_category_base_and_semantic_extension','Anima > ánima as a noun; named senses are lexical semantic specializations of the same head, not evidence for a new first formative.'),
 'fundo':('same_category_base_and_semantic_extension','Fundus > fundo noun estate and farm types, not homographic verbal inflection or adjective.'),
 'grato':('same_category_base_and_semantic_extension','Gratus adjective > grato adjective in both senses; no transfer to noun grado.'),
 'vero':('same_category_base_and_semantic_extension','Verus > vero true/authentic adjective, not the varius homonym or verdadero as its own derived form.'),
 'óculo':('same_category_base_and_semantic_extension','Oculus > óculo noun with shape analogy in architecture; not the literal eye target and not a direct-equivalence bypass.'),
 'tisser':('direct_inheritance_or_grammatical_theme','Texere > tistre > tissir > tisser; TLFi confirms class analogy, not independently formed lexical item.'),
 'locus':('same_category_base_and_semantic_extension','Locus > locus noun with exact scientific sense, no attested additional formative.'),
 'donar':('owner_defined_base_boundary','Exact owner-family don boundary is donare; French donation owner evidence uses first -atio after donare. Do not copy da or suppress other donar senses.'),
 'facer':('phonological_or_orthographic_variant','Facere > facer in old Spanish, same verb base, not an endorsement of all hacer correspondences.'),
 'rene':('direct_inheritance_or_grammatical_theme','Ren > rene exact kidney noun; historic source and pinned recipient agree.'),
 'símil':('same_category_base_and_semantic_extension','Exact adjective from similis; the nominal rhetoric reading and possible prior Latin substantivation are deliberately outside this class.'),
 'alma':('phonological_or_orthographic_variant','Alma¹ is inherited from anima as noun with sound change; rank-only ruling does not reconsider old admission or root deformation.'),
 'grado':('hold_lexical_conversion_not_excluded','Grado² masculine abstract noun from adjectival gratus, not degree grado¹. No overt suffix does not exclude historical lexical substantivation/conversion or an inherited nominalized intermediate.') }
data=[]; omitted=[]; seen=set()
for f in files:
 for a in rows(p/f):
  i=a['scope']; assert i not in seen; seen.add(i)
  role=a.get('documentary_role',a.get('diagnostic_role'))
  if role not in ('inherited_base_no_lexical_first_formative','inherited_base_no_overt_lexical_first_formative'):
   omitted.append(role);continue
  x=q[i]; z=json.loads(c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0])
  loc=a.get('exact_authorized_scope_locus',a.get('exact_locus'))
  assert loc in z['source_loci'] and [x['family'],x['word'],x['lexeme']]==[a['family'],z['word'],a['lexeme']]
  assert (z['family'],z['lexeme_id'],z['sense_id'])==(a['family'],a['lexeme'],a['sense'])
  assert x['authority']=='fixed_642_intake' and not x['protected'] and work[i]['blocker']=='base_role_proven_model_gate_not_changed'
  assert a['preserves_membership'] and a['model_assignment'] is None
  assert not c.execute('select 1 from binding where membership_id=?',(i,)).fetchone()
  assert not c.execute('select 1 from membership m join binding b on b.membership_id=m.id where m.family=? and m.language=? and m.lexeme_id=?',(a['family'],x['language'],a['lexeme'])).fetchone()
  reason,note=R[z['word']]
  data.append(dict(scope=i,family=a['family'],language=x['language'],lexeme=a['lexeme'],sense=a['sense'],word=z['word'],pos=z['pos'],pinned_role=role,evidence_packet=f,evidence_packet_sha256=pin[f],source_locus=loc,publisher=a.get('publisher'),reason=reason,review_note=note,remove_derivative_competition=not reason.startswith('hold_'),preserve_membership=True,direct_A_bypass_asserted=False))
assert (len(data),len(omitted),sum(x['remove_derivative_competition'] for x in data))==(39,10,38)
out=dict(schema='stage643-inherited-role-methodology-review/1',source_hashes=dict(replay_index=rec['inputs']['index'],replay_queue=rec['inputs']['queue'],methodology=sha(method)),methodology_paragraphs=[260,261,262,263,266,267,268,269,270],reason_counts=collections.Counter(x['reason'] for x in data),input_role_counts=collections.Counter(x['pinned_role'] for x in data),outside_assignment_unchanged=collections.Counter(omitted),membership_changes=0,model_binding_changes=0,global_completeness_claim=False,direct_A_bypass_count=0,rank_only_eligible=38,continue_rank_competition=1,exact_scope_reviews=sorted(data,key=lambda d:d['scope']))
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
