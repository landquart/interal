#!/usr/bin/env python3
"""Append-only scoped evidence proposals. Never alters frozen search or archive labels."""
import collections as C,gzip,json,pathlib as P,sqlite3,unicodedata as U
R=P.Path(__file__).parent; O=R/'final'
# Explicit review of particular readings, not a rule for another word or language.
# Historical locators point to the original source editions, never to inferred evidence.
review={
1215:('eligible_proposal','fakt','manufactura ← manus + factura; factura explicitly from the supine stem fact- of facio. German fakt preserves fact via c/k spelling.', [('ru',130244),('ru',145574)]),
495:('eligible_proposal','skript','manuscriptum ← manū scrīptus; scribo has scriptum in its paradigm. German skript preserves script with k.', [('ru',416133)]),
9967:('eligible_proposal','rekt','correctus ← corrigere ← cum + regere; correctum is documented; German rekt retains rect with k.', [('ru',774559)]),
11443:('eligible_proposal','tang','Tangente ← tangens ← tangere; tango article connects the verb to *tag-, tang- documented.', [('ru',51149)]),
11444:('eligible_proposal','tang','Tangente + -ial explicitly documented; Tangente ← tangens ← tangere; tango article connects it to *tag-.', [('ru',51149)]),
11447:('eligible_proposal','takt','tactilis ← tactum of tangere; tango connects to *tag- and documents the alternant; German k for c.', [('ru',51149)]),
11457:('eligible_proposal','tact','tactus ← tangere ← *tag- explicitly documented; tact retained.', [('ru',51149)]),
11474:('eligible_proposal','tang','Adjective tangente ← present participle tangens ← tangere ← *tag-; tang retained.', [('ru',51149)]),
11488:('eligible_proposal','tang','tangentialis ← tangens ← tangere ← *tag-; Cyrillic танг retains the documented stem.', [('ru',51149)]),
11490:('eligible_proposal','takt','tactilis ← tactus ← tangere ← *tag-; Cyrillic такт retains the documented stem.', [('ru',51149)]),
11491:('eligible_proposal','takt','Source explicitly traces musical такт via German Takt or French tact to tactus ← tangere ← *tag-; form retained. Vasmer attribution is not independent confirmation.', [('ru',51149)]),
11494:('eligible_proposal','takt','Suffixal derivative of тактильный; source gives the whole tactilis ← tactus ← tangere ← *tag- chain.', [('ru',51149)]),
4502:('eligible_proposal','frakt','French fraction ← fractio ← frangere, fractum explicitly stated. Fragmentum is also documented from frangere; German frakt preserves fract with k.', [('ru',571669),('ru',431870),('de',242452)]),
10835:('eligible_proposal','solv','Italian solvente ← solvens ← solvere; solvo paradigm gives solvere and solutum. Solv- is the verb stem.', [('ru',151027)]),
6141:('eligible_proposal','lok','allocatio ← ad + locare, loco explicitly derived from locus. German lok retains loc with k.', [('ru',120629)]),
6758:('eligible_proposal','liumen','lumen explicitly given, nominative lumen and genitive luminis in the same paradigm. Cyrillic люмен retains the nominative variant.', [('ru',83474)]),
6759:('eligible_proposal','liumin','The article gives lumen + phoreo; luminis documents lumin-. Cyrillic люмин retains the oblique stem.', [('ru',83474)]),
5740:('unresolved','just','iustitia ← iustus ← ius, with iuris documented. Exact boundary of just-/jus- in the national correspondence requires adjudication.', [('de',775936),('de',844195),('ru',418685)]),
5772:('unresolved','just','Source confirms justitia ← justus ← ius, iuris in the paradigm. Exact boundary of just-/jus- requires adjudication.', [('ru',418685)]),
10118:('eligible_proposal','rump','corrumpere ← cum + rumpere. rumpo paradigm explicitly contains rumpere and rupi. Cyrillic румп retains the documented stem.', [('ru',149052)]),
10115:('eligible_proposal','rump','Derivative of коррумпировать; source repeats corrumpere ← cum + rumpere. Cyrillic румп retained.', [('ru',149052)]),
11742:('eligible_proposal','temp','Italian tempo ← tempus; tempus and temporis are forms of one lexeme; Cyrillic темп preserves temp.', [('ru',553706)]),
3210:('eligible_proposal','kret','concretus ← concrescere ← cum + crescere. cresco and concresco paradigms document cretum and concretum; German kret retains cret with k.', [('ru',608467),('ru',608473),('ru',608479)]),
3213:('eligible_proposal','kret','konkret + -isier explicitly stated; konkret ← concretus ← concrescere ← cum + crescere; cretum and concretum documented.', [('ru',608467),('ru',608473),('ru',608479)]),
4296:('eligible_proposal','flekt','reflectere ← re- + flectere; flecto paradigm documents flexum. German flekt preserves flect with k.', [('ru',623024),('ru',699706)]),
4297:('eligible_proposal','flekt','Derivative of reflektieren explicitly stated; reflectere ← re- + flectere; flexum documented in the flecto paradigm.', [('ru',623024),('ru',699706)])}
needed={tuple(k) for _,_,_,ks in review.values() for k in ks};hist={}
for line in gzip.open(R/'unresolved-final/historical-articles.jsonl.gz','rt'):
 a=json.loads(line);k=(a['edition'],a['line'])
 if k in needed:hist[k]=a
assert needed==set(hist)
# Other exact readings cited explicitly for two-step chains.
allrows=[json.loads(line) for line in open(R/'unresolved-final/worklist.jsonl')];lookup={int(x['id'].rsplit(':',1)[-1]):x for x in allrows};assert set(review)<=set(lookup)
def exact(a):return [x for x in a['dictionary_articles'] if any(x['edition']==y['edition'] and x['line']==y['line'] for y in a['exact_reading_articles'])]
extra={11444:11443,3213:3210,4297:4296}
def useful(t):return any(s.strip() and '??' not in s and 'нуждается в доработке' not in s and 'unvollständig' not in s.lower() for s in t)
d=sqlite3.connect((O/'retrieval-final.sqlite').resolve().as_uri()+'?mode=ro&immutable=1',uri=True);stats=C.Counter();left=C.Counter();carrier=C.Counter();examples=[]
with gzip.open(O/'evidence-review.jsonl.gz','wt',encoding='utf-8') as out,gzip.open(O/'remaining-development.jsonl.gz','wt',encoding='utf-8') as rem:
 for a in allrows:
  i=int(a['id'].rsplit(':',1)[-1]);retrieved=bool(d.execute('select 1 from proposal where query=? and language=? and word=?',(a['query'],a['language'],a['word'])).fetchone());e=exact(a);e=[x for x in e if useful(x.get('etymology_texts',[]))];r=dict(a,retrieved_frozen=retrieved,review_status='unresolved',scope='specific family, lexeme and sense; no canonical promotion',evidence_review='automated_triage_only')
  if i in review:
   status,form,reason,keys=review[i];assert e;
   if not any(sum(a['gloss'] in s for s in x['glosses'])==1 for x in e):status='unresolved';reason+=' Exact gloss is not unique in reopened article; no positive proposal.'
   r.update(review_status=status,proposed_correspondence=form,reason=reason,historical_source_records=[hist[k] for k in keys],evidence_review='assistant_scoped_documentary_review',national_source_records=e+(exact(lookup[extra[i]]) if i in extra else []));examples.append(dict(id=a['id'],family=a['family'],language=a['language'],word=a['word'],gloss=a['gloss'],status=status,form=form,reason=reason,retrieved_frozen=retrieved))
  elif e:r['reason']='Exact reading and source etymology present; specific relation and non-deformation not both adjudicated.'
  elif a['exact_reading_articles']:r['reason']='Exact reading, no substantive etymological text verified; incomplete or missing fields.'
  elif a['dictionary_articles']:r['reason']='Dictionary article exists; exact reading or etymological evidence not established.'
  elif a['native_nodes']:r['reason']='Native nodes or relation path present; exact sense and non-deformation still require evidence.'
  elif a['glemm_locators']:r['reason']='GLeMM morphology only; not sufficient to establish historical relation.'
  else:r['reason']='No exact carrier located in checked sources; absence is not a negative decision.'
  stats[(r['review_status'],r['evidence_review'])]+=1;out.write(json.dumps(r,ensure_ascii=False)+'\n')
  if not retrieved:
   left[r['review_status']]+=1;carrier[a['state']]+=1;rem.write(json.dumps(r,ensure_ascii=False)+'\n')
assert sum(left.values())==816
receipt=dict(schema='stage64-scoped-evidence-review/1',records=len(allrows),states={'|'.join(k):v for k,v in stats.items()},remaining=dict(left),remaining_source_states=dict(carrier),individual_reviews=len(examples),examples=examples,new_canonical_memberships=0,reference_changed=False,control_used_for_tuning=False)
(O/'evidence-review.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print({k:v for k,v in receipt.items() if k!='examples'})
