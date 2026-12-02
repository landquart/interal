#!/usr/bin/env python3
"""Finite scope batch review. Human/model proposals separated from evidence and authorization.
Run: python assemble_batch.py LING_DIR OWNER_JSON OUTPUT_DIR
No lexical memberships, canonical IDs, source data, or model scores are overwritten.
"""
import collections as C,csv,gzip,hashlib,json,pathlib as P,re,sys,unicodedata as U
L,owner_path,O=map(P.Path,sys.argv[1:]);O.mkdir(parents=True,exist_ok=True)
def load(p):return json.loads(p.read_text())
def stream(p):
 with (gzip.open(p,'rt') if str(p).endswith('.gz') else p.open()) as f:
  for l in f:yield json.loads(l)
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def norm(s):return ''.join(c for c in U.normalize('NFD',s.casefold()) if not U.combining(c))
def short(i):return int(i.rsplit(':',1)[1])
def word_tokens(s):return set(re.findall(r'[^\W\d_]+',norm(s),re.UNICODE))
def substantive(t):return bool(t and t.strip()) and not re.fullmatch(r'(?:из|от|происходит от)\s*\?+[.\s]*',t.strip(),re.I) and not re.search(r'etimologia mancante|шаблон:этимология|\[term\?\]',t,re.I)
def read_notes(name):
 return [x.rstrip('\n').split('|') for x in (O/name).open() if x.strip() and not x.startswith('#')]
P0=L/'boundary-replay';receipt=load(P0/'receipt.json')
for n,h in receipt['sha256'].items():assert sha(P0/n)==h,n
S={short(x['id']):x for x in load(P0/'remaining-scopes.json')};assert len(S)==654
A={short(x['id']):x for x in stream(L/'chain-audit/source-scope-audit.jsonl')}
W={short(x['id']):x for x in stream(L/'64_resume/unresolved-final/worklist.jsonl')}
anchors=load(L/'chain-audit/historical-anchors.json');prior=load(P0/'decisions.json');old_base=load(P0/'base-classification.json');old_q={short(x['id']):x for x in load(P0/'owner-disputes.json')}
owner=load(owner_path);owner_keys={(d['family_id'],e['lexeme_id'],e['sense_id']) for e in owner['entries'] for d in e['decisions']};prior_keys={(d['family_id'],d['lexeme_id'],d['sense_id']) for d in prior};owner_base={x['id'] for x in owner['base_variants']};assert not any((s['family'],s['lexeme_id'],s['sense_id']) in owner_keys|prior_keys for s in S.values())
branches={};group_index={}
for f,c,ids,reason,terms in read_notes('branch-review.txt'):
 n=tuple(map(int,ids.split()));g='batch-branch:'+digest([f,n])[:20];group_index[g]={'family':f,'initial_recommendation':c,'scope_ids':[S[i]['id'] for i in n],'analysis':reason,'retrieval_terms':terms}
 for i in n:
  assert i not in branches and S[i]['family'].rsplit(':',1)[1]==f,(i,f);branches[i]=g
assert set(branches)==set(S)
# Individual source-backed proposals reviewed in this batch (not canonical decisions).
manual={}
for ids,reason,locs in read_notes('verified-review.txt'):
 for t in ids.split():
  i,_,form=t.partition(':');i=int(i);assert i not in manual and i in S;manual[i]={'reason':reason.strip(),'form':form or None,'pinned_intermediate_locators':[tuple([v.split(':')[0],int(v.split(':')[1])]) for v in locs.strip().split(',') if v]}
questions={};qindex={}
for code,ids,question,recommendation in read_notes('owner-questions.txt'):
 qindex[code]={'question':question,'recommendation':recommendation,'scope_ids':[]}
 for i in map(int,ids.split()):assert i in S and i not in questions;questions[i]=code
assert set(old_q)<=set(questions)
# Load actual source objects; each locator must bind to the original row, not just its gloss.
E=dict(load(P0/'sources.json'));new_ids=set()
def evidence(kind,data):
 e=kind+':'+digest(data)
 if e not in E:E[e]={'kind':kind,**data};new_ids.add(e)
 return e
curr={};current_by=C.defaultdict(list);pcur=L/'current-source/target-records.jsonl.gz'
for r in stream(pcur):
 if r['status']!='captured':continue
 for z in r['articles']:
  key=(r['edition'],r['language'],r['word'],r['page_sha256'],z['line'],z['raw_sha256']);curr[key]=(r,z);current_by[(r['language'],r['word'])].append((r,z))
def cur_ev(q,s):
 key=(q['edition'],q['language'],q['word'],q['page_sha256'],q['article_line'],q['article_raw_sha256']);r,z=curr[key];assert r['word']==s['word'] and r['language']==s['language'] and z['article']['pos']==s['pos']
 return evidence('batch_current_reading',{'location':{k:v for k,v in q.items() if k!='source_paths'},'article':z['article']})
D={};head=C.defaultdict(list);local=C.defaultdict(list);morph=C.defaultdict(list);native=C.defaultdict(list)
paths=[L/'64_resume/unresolved-final/historical-articles.jsonl.gz']+[L/'donor-recovery'/(e+'-donors.jsonl.gz') for e in ['de','ru']]
for p in paths:
 for r in stream(p):
  k=(r['edition'],r['line']);D[k]=r
  z=r['article'];head[norm(z['word'])].append(k)
for r in stream(L/'64_resume/unresolved-final/dictionary-missing.jsonl.gz'):
 for sid in r['scope_ids']:local[short(sid)].append(r)
for r in stream(L/'64_resume/unresolved-final/morphology-missing.jsonl.gz'):
 for sid in r['scope_ids']:morph[short(sid)].append(r)
for r in stream(L/'64_resume/unresolved-final/native-missing-paths.jsonl.gz'):native[short(r['scope'])].append(r)
def pin_ev(k):return evidence('batch_pinned_intermediate',D[k])
for k in head:head[k]=sorted(set(head[k]))
# Preserve source-supported base/role changes separately from membership decisions.
role_reviews={4001:('base','Historical continuation of exsistere, not a separate formation model.'),8545:('base','Direct historical continuation of pax; owner previously explicitly distinguished base variants.'),6964:('lexical_plural','The exact article states plural of mémoire; memoir genre sense lexicalized, no plural derivation model.'),11259:('lexical_adjective','Exact source documents lexical adjective from stringere/strictus; do not assign a participial inflection model.'),12033:('lexical_noun','Exact sense is fabric, lexicalized participle of tessere; no membership confirmation while boundary unresolved.'),7012:('derivative','Exact article documents medir + -ción, lexical measurement noun; med is inherited metiri branch.'),7006:('lexical_noun','Exact source documents medir + -ida, lexical noun; target-base classification must be settled separately.'),11721:('base','Exact musical sense from Italian tempo; exclude homonymous shortening of temporisation.'),5303:('base','Hériter directly continues hereditare as the base inheritance verb; no additional derivative model for inheritance of the word.'),5313:('base_proposal','Ereditare continues hereditare; exact POS present but exact gloss requires source binding.'),5291:('base_proposal','Inherit continues inhereditare; inherited verb, not an independent suffix model.'),5314:('base_proposal','Erede directly continues heredem (noun heir), role relative to target element needs care.'),11230:('derivative_proposal','Strictly explicitly strict + -ly, not an inherited historical base variant; exact sense needs binding.'),4007:('derivative','Exact source gives coesistenza from coesistere, noun lexical derivation.')}
# Complete proof gates: explicit, individually checked exact statements, not all manually reasoned paths.
# Remaining proposals may be linguistically probable; additional bridge or boundary evidence is required.
strong=set(map(int,'''712 3729 4514 4988 4975 4994 5001 5278 5434 5623 5644 5642 731 8613 8623 8624 305 9735 9723 10007 10095 10106 10235 521 507 531 10687 11023 11014 11031 11035 11253 11264 11486 11758 12206 12215 12213 12333 2883 2890 2893 5626 10410 10411 10434 8621 1937 1933 1946 1947'''.split()))
# Scope-specific corrections: these are proposals, not changes to canonical corresponding IDs.
strong &= set(manual)
rows=[];model_rows=[];qrows=[];count=C.Counter();gaps=C.Counter()
for i,s in sorted(S.items()):
 a=A[i];w=W[i];g=group_index[branches[i]];family=g['family'];m=manual.get(i);initial=g['initial_recommendation'];exact=[];other=[];hist=[];formation=[];native_refs=[]
 for q in a['same_pos_readings']:
  ev=cur_ev(q,s)
  if len(q['sense_slots'])==1:exact.append(ev)
  else:other.append(ev)
 old_exact={(v['edition'],v['line'],v['raw_sha256']) for v in w['exact_reading_articles']}
 for z in local[i]:
  ev=evidence('batch_pinned_national_reading',z);k=z['edition'],z['line'],z['raw_sha256']
  if k in old_exact:
   assert z['word']==s['word'] and z['language']==s['language'] and z['pos']==s['pos'];exact.append(ev)
  else:other.append(ev)
 if family in anchors:hist.append(evidence('batch_pinned_anchor',anchors[family]))
 if m:
  for k in m['pinned_intermediate_locators']:hist.append(pin_ev(k))
 # Retrieve complete lexical-head records for the terms explicitly named in the group analysis.
 # This is an evidence dossier, not an automatic etymological path or a similarity decision.
 terms=word_tokens(g['analysis']+' '+g['retrieval_terms']+' '+(m['reason'] if m else ''))
 for q in a['same_pos_readings']:
  terms |= word_tokens(q['etymology_text'] or '')
  for p in q['source_paths']:
   terms|={norm(n['term']) for n in p['path']}
 for k in sorted(terms):
  # Whole historical/donor words only; retain homonyms and possible contradictory rows.
  for loc in head.get(k,[]):
   z=D[loc]['article']
   if z['lang_code'] in ('la','grc','fro','enm','xno','frm','la-lat','la-med') or norm(z['word']) in word_tokens(g['analysis']):hist.append(pin_ev(loc))
 # Known earlier exact dispute evidence retained unchanged.
 if i in old_q:hist+=old_q[i]['evidence_ids']
 for z in morph[i]:formation.append(evidence('batch_glemm_record',z))
 for z in native[i]:native_refs.append(evidence('batch_native_typed_edge',z))
 exact=sorted(set(exact));other=sorted(set(other));hist=sorted(set(hist));formation=sorted(set(formation));native_refs=sorted(set(native_refs));assert set(exact+other+hist+formation+native_refs)<=E.keys()
 current_etym=[q['etymology_text'] for q in a['exact_current_readings'] if substantive(q.get('etymology_text'))]
 identity=bool(exact);etym=bool(current_etym or any(substantive(t) for z in local[i] if (z['edition'],z['line'],z['raw_sha256']) in old_exact for t in z['etymology_texts']))
 role,role_reason=role_reviews.get(i,(s['role'],None));form=(m.get('form') if m else None) or s['working_correspondence'];
 if s['id'] in owner_base:
  status='owner_base_preserved';role='base';role_reason='Existing owner base-variant classification retained verbatim; not a new question.'
 elif i in questions:
  # The manually selected question list contains exact historical paths. A missing exact
  # reading is still an evidence gap, never a question delegated to owner.
  code=questions[i]
  if identity and etym:
   status='owner_boundary_question';qindex[code]['scope_ids'].append(s['id'])
  else:status='evidence_gap'
 elif i in role_reviews and identity and (etym or i in (8545,6964)) and role in ('base','lexical_plural','lexical_adjective','lexical_noun','base_proposal'):
  status='role_review_only'
 elif i in strong and identity and etym and (s['role']=='derivative' or role=='derivative'):
  status='documentary_inclusion_proposal'
 elif i in manual and identity and etym:
  status='reviewed_inclusion_hypothesis'
 else:status='evidence_gap'
 # Preserve reason and uncertainty for every scope; don't promote a short-form root by slicing a word.
 if status=='evidence_gap':
  if not identity:gap='exact_lexical_reading_not_bound'
  elif not etym:gap='exact_reading_without_substantive_etymology'
  elif initial in ('D','T'):gap='historical_chain_or_boundary_not_verified'
  elif initial in ('B','R','X'):gap='lexical_role_or_exclusion_not_verified'
  else:gap='complete_etymological_chain_or_national_boundary_not_verified'
 elif status=='reviewed_inclusion_hypothesis':gap='additional_bridge_or_boundary_check_required'
 elif status=='owner_boundary_question':gap='nondeformation_or_family_boundary_decision'
 else:gap=None
 # Avoid claiming the proposed form is validated when the actual national form differs.
 # Old Cyrillic transliteration is kept only as archival correspondence.
 if s['language']!='ru' and form and norm(form) not in norm(s['word']):
  if status=='documentary_inclusion_proposal':status='reviewed_inclusion_hypothesis';gap='national_form_not_bound'
 r={'scope_id':s['id'],'family_id':s['family'],'language':s['language'],'word':s['word'],'pos':s['pos'],'gloss':s['gloss'],'lexeme_id':s['lexeme_id'],'sense_id':s['sense_id'],'archival_role':s['role'],'proposed_role':role,'role_reason':role_reason,'archival_correspondence':s['working_correspondence'],'proposed_correspondence':form,'working_model_id':w['working_model_id'],'model_validated':False,'model_representative_selected':False,'branch_id':branches[i],'batch_recommendation':initial,'linguistic_analysis':g['analysis'],'individual_review':m['reason'] if m else None,'status':status,'remaining_gate':gap,'exact_reading_refs':exact,'other_reading_refs':other,'historical_witness_refs':hist,'morphology_refs':formation,'native_typed_edge_refs':native_refs,'archive_evidence':w['archive_evidence'],'source_errors':a['source_errors'],'explicit_paths':a['documentary_paths'],'owner_question':questions.get(i) if status=='owner_boundary_question' else None,'membership_decision':'unchanged_unresolved','canonical_membership_id':None,'scientific_label':None,'production_changed':False}
 r['review_id']='stage64:batch-review:'+digest(r);rows.append(r);count[status]+=1
 if gap:gaps[gap]+=1
 if status=='owner_boundary_question':qrows.append(r)
 if s['role']=='derivative' or role in ('derivative','derivative_proposal','lexical_noun','lexical_adjective'):model_rows.append({'scope_id':s['id'],'review_id':r['review_id'],'archival_model_id':w['working_model_id'],'state':'requires_first_formation_validation','member_eligibility':status,'note':'No new model or representative approved; grammatical forms alone do not form new models.'})
assert len(rows)==len(S) and len({r['scope_id'] for r in rows})==654
assert not any(r['membership_decision']!='unchanged_unresolved' for r in rows)
assert {r['scope_id'] for r in qrows}=={sid for q in qindex.values() for sid in q['scope_ids']}
assert set(old_q)<= {short(r['scope_id']) for r in qrows},'Prior disputed readings must be preserved'
# Deterministic serialized review; raw evidence included in compressed artifact.
(O/'scope-review.jsonl').write_text(''.join(canon(r)+'\n' for r in rows))
(O/'evidence-records.jsonl.gz').write_bytes(gzip.compress((''.join(canon({'evidence_id':k,**v})+'\n' for k,v in sorted(E.items()))).encode(),mtime=0))
dump(O/'branch-analysis.json',group_index);dump(O/'owner-questions.json',qindex);dump(O/'model-review-queue.json',model_rows)
dump(O/'prior-decisions-unchanged.json',prior);dump(O/'prior-base-classifications-unchanged.json',old_base);dump(O/'owner-decisions-unchanged.json',owner)
with (O/'all-654.tsv').open('w',encoding='utf-8-sig',newline='') as f:
 writer=csv.writer(f,delimiter='\t');writer.writerow(['ID','Семья','Язык','Слово','Часть речи','Значение','Исходная роль','Предложенная роль','Исходное соответствие','Предложенное соответствие','Статус проверки','Оставшийся критерий','Анализ происхождения','Индивидуальная проверка','Источники точного значения','Исторические свидетельства','Модель (архивная)'])
 for r in rows:writer.writerow([r['scope_id'],r['family_id'],r['language'],r['word'],r['pos'],r['gloss'],r['archival_role'],r['proposed_role'],r['archival_correspondence'],r['proposed_correspondence'],r['status'],r['remaining_gate'],r['linguistic_analysis'],r['individual_review'] or '', '; '.join(r['exact_reading_refs']),'; '.join(r['historical_witness_refs']),r['working_model_id']])
with (O/'owner-boundaries.tsv').open('w',encoding='utf-8-sig',newline='') as f:
 writer=csv.writer(f,delimiter='\t');writer.writerow(['Группа','Семья','Язык','Слово','Значение','ID','Вопрос','Предложение','Решение владельца','Источники'])
 for r in sorted(qrows,key=lambda x:(x['owner_question'],x['language'],x['word'])):
  q=qindex[r['owner_question']];writer.writerow([r['owner_question'],r['family_id'],r['language'],r['word'],r['gloss'],r['scope_id'],q['question'],q['recommendation'],'','; '.join(r['exact_reading_refs']+r['historical_witness_refs'])])
with (O/'owner-boundary-groups.tsv').open('w',encoding='utf-8-sig',newline='') as f:
 writer=csv.writer(f,delimiter='\t');writer.writerow(['Группа','Слова и языки','Вопрос','Предложение','Решение владельца'])
 for k,v in sorted(qindex.items()):
  if v['scope_ids']:writer.writerow([k,'; '.join(r['language']+': '+r['word'] for r in qrows if r['owner_question']==k),v['question'],v['recommendation'],''])
inputs=[P0/'receipt.json',P0/'remaining-scopes.json',P0/'decisions.json',P0/'base-classification.json',P0/'sources.json',P0/'owner-disputes.json',owner_path,L/'chain-audit/source-scope-audit.jsonl',L/'chain-audit/historical-anchors.json',pcur,L/'64_resume/unresolved-final/worklist.jsonl',*paths,*[L/'64_resume/unresolved-final'/x for x in ['dictionary-missing.jsonl.gz','morphology-missing.jsonl.gz','native-missing-paths.jsonl.gz']]]
source_pins={str(p.relative_to(L)) if p.is_relative_to(L) else 'owner-decisions-published.json':sha(p) for p in inputs}
outputs=['scope-review.jsonl','evidence-records.jsonl.gz','branch-analysis.json','owner-questions.json','model-review-queue.json','prior-decisions-unchanged.json','prior-base-classifications-unchanged.json','owner-decisions-unchanged.json','all-654.tsv','owner-boundaries.tsv','owner-boundary-groups.tsv','branch-review.txt','verified-review.txt','owner-questions.txt','assemble_batch.py']
rec={'schema':'stage64-finite-scope-batch-review/1','reviewed_scope_records':len(rows),'families':len({r['family_id'] for r in rows}),'branches':len(group_index),'status_counts':dict(count),'gate_counts':dict(gaps),'exact_reading_bound':sum(bool(r['exact_reading_refs']) for r in rows),'individual_proposals_reviewed':len(manual),'owner_question_groups':sum(bool(q['scope_ids']) for q in qindex.values()),'prior_disputes_preserved':len(old_q),'new_evidence_records':len(new_ids),'prior_evidence_records_preserved':len(E)-len(new_ids),'prior_decisions_preserved':len(prior),'prior_base_classifications_preserved':len(old_base),'owner_decisions_preserved':sum(len(e['decisions']) for e in owner['entries']),'new_canonical_memberships':0,'new_model_representatives':0,'stage64_complete':False,'independent_holdout_available':False,'production_changed':False,'source_pins':source_pins,'output_pins':{n:sha(O/n) for n in outputs}}
dump(O/'batch-receipt.json',rec);print(json.dumps({k:v for k,v in rec.items() if not k.endswith('_pins')},ensure_ascii=False,indent=2))
