#!/usr/bin/env python3
"""Verify finite batch review and append explicit reading bindings. No canonical promotion."""
import collections as C,csv,gzip,hashlib,json,pathlib as P,sys,unicodedata as U
B,L,O=map(P.Path,sys.argv[1:]);O.mkdir(parents=True,exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
def norm(x):return U.normalize('NFC',x).casefold()
def short(x):return int(x.rsplit(':',1)[1])
receipt=json.loads((B/'batch-receipt.json').read_text())
for n,h in receipt['output_pins'].items():assert sha(B/n)==h,n
for n,h in receipt['source_pins'].items():
 p=L/n if n!='owner-decisions-published.json' else L.parent/'closure64/publish'/n
 assert sha(p)==h,n
R={short(x['scope_id']):x for x in map(json.loads,(B/'scope-review.jsonl').open())};assert len(R)==654
E={x['evidence_id']:x for x in map(json.loads,gzip.open(B/'evidence-records.jsonl.gz','rt'))}
assert len(E)==8008
for x in R.values():
 for k in ('exact_reading_refs','other_reading_refs','historical_witness_refs','morphology_refs','native_typed_edge_refs'):
  assert all(r in E for r in x[k]),(x['scope_id'],k)
 assert x['membership_decision']=='unchanged_unresolved'
# Explicit review of translations and source sense slots. Index in other_reading_refs
# refers to pinned, deterministic JSONL; each article's language/POS/spelling and
# exact nonempty definition slot are checked below. Multiple slots remain distinct.
# Status: proposal = documented candidate for working membership; reading = identity
# recovered, but no final historical/nondeformation assertion. No gold/production changes.
notes={
 9:(0,[0],'man','proposal','manicula < manus + diminutive suffix; the handcuff reading is explicit.',[]),
 15:(1,[0],'mani','proposal','Roman unit sense, not the separate weight sense; manipulus is explicitly analyzed from manus and pleo.',[]),
 16:(0,[0],'mani','proposal','Manual operation; back-formation from manipulation. The latter is documented from manipulus, and maniple source names manus.',[35,15]),
 30:(0,[0],'man','proposal','Quadrumanous: four opposable-digit limbs. Source identifies quattuor + manus, or Quadrumana + -ous.',[]),
 35:(0,[0,1],'mani','proposal','Manual manipulation and skillful manual treatment; manipulation < manipule < manipulus; maniple source documents manus.',[15]),
 36:(0,[0,1],'mani','proposal','Two distinct senses: person and device, both from manipulate + -or. Keep separate source slots, do not claim new canonical sense IDs.',[16,35,15]),
 7:(0,[0],'man','proposal','Liberate from another\'s authority; emancipatus < emancipo < mancipo < manceps. Spanish emancipación and Italian emancipare record manus/manu capere.',[90,106]),
 57:(1,[1],'man','proposal','Transitive freeing from dependence; German etymology explicitly gives French émanciper < Latin emancipare, bridge to manus documented in 90 and 106.',[75,90,106]),
 58:(1,[0],'man','proposal','Freedom from social/personal dependence; French émancipation < Latin emancipatio, chain to manus explicit in 90.',[76,90]),
 75:(1,[0],'man','proposal','Liberate; source explicitly gives Latin emancipare, manus component documented by 106.',[106]),
 76:(0,[2],'man','proposal','Release from constraints; Latin emancipatio with explicit bridge to manus in 90.',[90]),
 78:(1,[2],'mani','proposal','Vehicle maneuver sense; source gives mano + obra; separate article gives linking -i-. Locked mano record explicitly continues manus.',[]),
 87:(0,[0],'mani','proposal','To maneuver; source explicitly maniobra + -ar, mano + obra; exact compound reading 78.',[78]),
 89:(1,[0],'man','proposal','Free from another\'s authority; direct emancipare/mancipo/manceps path, manus explicitly given in 90 and 106.',[90,106]),
 90:(0,[0],'man','proposal','Act/effect of emancipating; source names ex + mancipo, manceps < manus + capio.',[]),
 95:(0,[0],'mani','proposal','Manual processing; source explicitly derives from manipulus, manus relation independently attested in maniple.',[15]),
 99:(1,[0],'mani','proposal','Manual preparation of material; manipolazione from manipolare < manipulus < manus.',[95,15]),
 100:(0,[0],'mani','proposal','Adjectival reading che manipola; from manipolare. Separate from noun actor reading.',[95,15]),
 106:(0,[0],'man','proposal','Liberate; source explicitly gives mancipare from manu capere.',[]),
 107:(0,[0],'man','proposal','Liberation from constraint; emancipatio / emancipare, same source chain 106.',[106,90]),
 199:(1,[0],'regl','proposal','Reglement is a list of rules; German article gives French règlement; TLFi confirms régler + -ment, règle < regula. Do not retain -ment as part of correspondence.',[]),
 206:(0,[0],'regl','proposal','Subject to rules; Reglement + -ier, French influence; base chain recorded in 199.',[199]),
 225:(1,[0],'regl','proposal','Establish rules; source explicitly lists regula > reglar > reglamento + -ar. Distinct from regulation target meaning assessment.',[]),
 247:(0,[0],'регл','proposal','Set of rules, official charter; French règlement, TLFi chain to regula. Russian регл- retained, -амент not counted as root.',[]),
 1931:(0,[0],'arché','reading','Spanish Arqueología and French definition correspond, Greek arkhaiologia stated; exact combining-form boundary still subject to root analysis.',[]),
 1942:(1,[1],'arca','proposal','Primigenio/primordial corresponds to di ciò che era all’origine. The source explicitly derives arcaico from Greek arkhaios.',[]),
 1945:(0,[0],'arche','reading','Archaeologist reading, source gives Byzantine arkhaiologos. Need complete Greek combining-form boundary proof.',[]),
 4501:(0,[0],'frakt','proposal','Bone fracture; German source explicitly gives fractura from frangere, fractum. Not Fraktur typeface sense.',[]),
 4519:(1,[2],'fract','proposal','Bone fracture; Spanish source definition, English etymology tree explicitly derives fractura from frango. Preserve separate source locators.',[]),
 4529:(0,[0],'fratt','proposal','Bone fracture; Italian article explicitly gives fractura from fractus; ct > tt, cf. German fracture source 4501.',[4501]),
 4997:(0,[0],'gress','proposal','Progress, advancement; Italian article explicitly progressus < progredi. Historical grad/gress relation recorded in congress source.',[5002]),
 5002:(0,[0],'gress','proposal','Assembly, congress; article explicitly congressus < congredi < con + gradi.',[]),
 5357:(0,[0],'etero','proposal','Heterodox adjective; article expressly gives Greek heterodoxos, hetero + doxa.',[]),
 11449:(1,[0],'takt','proposal','Intact adjective; German source explicitly intactus < in- + tactus (tangere).',[]),
 11469:(1,[0],'tact','proposal','Not touched; Spanish definition, English tree gives intactus < in- + tactus < tango.',[]),
 11912:(1,[0],'tes','proposal','Lexical adjective stretched/tense; tensus participle of tendere, explicitly given. No separate inflection model assigned.',[]),
 13042:(1,[0],'pan','proposal','To coat with breadcrumbs; explicit em- + pan + -izar.',[]),
 13054:(0,[0],'pan','proposal','To bread; source gives pane + -are, corresponding Latin panis through Italian pane.',[]),
 13069:(1,[0],'pan','proposal','Siena cake, source gives pane + forte; explicit composition.',[]),
 13120:(0,[0],'carn','proposal','Carnitine; French source explicitly derives from Latin carne and -ine; the chemical reading is matched.',[]),
 13220:(0,[0],'ren','proposal','Situated above kidney; supra + renal, other same-word article explicitly traces renal to Latin renalis < ren.',[]),
}
external={
 'it-nominalization':{'url':'https://www.treccani.it/vocabolario/sione-zione/','publisher':'Treccani','accessed':'2026-12-02','finding':'Italian -zione/-sione trace to Latin -tio/-sio, historically containing final t/s of participial stem plus -io.'},
 'it-z':{'url':'https://accademiadellacrusca.it/it/consulenza/presenza-di-doppia-zeta-di-fronte-a-i--vocale/193','publisher':'Accademia della Crusca','accessed':'2026-12-02','finding':'Learned Latin -tie/-tia/-tio, -ctie/-ctia/-ctio and -ptie/-ptia/-ptio correspond to Italian single written z before i+vowel despite geminate affricate pronunciation.'},
 'reglement':{'url':'https://www.cnrtl.fr/etymologie/r%C3%A8glement','publisher':'TLFi','accessed':'2026-12-02','finding':'règlement derives from régler with -ment; rule/ordinance senses historically attested.'},
 'regler':{'url':'https://www.cnrtl.fr/etymologie/r%C3%A9gler','publisher':'TLFi','accessed':'2026-12-02','finding':'régler derives from règle with verbal ending -er.'},
 'regle':{'url':'https://www.cnrtl.fr/etymologie/r%C3%A8gle','publisher':'TLFi','accessed':'2026-12-02','finding':'règle borrowed from Classical Latin regula; historical forms include riule and reille.'},
 'manipolo':{'url':'https://www.treccani.it/vocabolario/manipolo/','publisher':'Treccani','accessed':'2026-12-02','finding':'manipolo from Latin manipulus, derived from manus.'},
 'manipolare':{'url':'https://www.treccani.it/vocabolario/manipolare_%28Sinonimi-e-Contrari%29/','publisher':'Treccani','accessed':'2026-12-02','finding':'Verb manipolare derives from Latin manipulus in medieval sense of a handful of medicinal herbs; manual handling sense attested.'},
}
# External statements are paraphrases, not claimed raw-page snapshots; hash the exact statements.
for k,v in external.items():v['statement_sha256']=hashlib.sha256(canon(v).encode()).hexdigest()
D={}
for i,(idx,slots,form,kind,reason,bridges) in notes.items():
 x=R[i];assert x['remaining_gate']=='exact_lexical_reading_not_bound',i
 ref=x['other_reading_refs'][idx];z=E[ref];a=z['article'];assert z['kind']=='batch_current_reading' and a['lang_code']==x['language'] and a['pos']==x['pos'] and norm(a['word'])==norm(x['word']),i
 assert all(0<=s<len(a['senses']) and a['senses'][s].get('glosses') for s in slots),i
 assert norm(form) in norm(x['word']),i
 D[i]={'scope_id':x['scope_id'],'review_id':x['review_id'],'family_id':x['family_id'],'language':x['language'],'word':x['word'],'pos':x['pos'],'archival_gloss':x['gloss'],'lexeme_id':x['lexeme_id'],'sense_id':x['sense_id'],'source_ref':ref,'source_slots':slots,'source_glosses':[a['senses'][s]['glosses'] for s in slots],'proposed_correspondence':form,'reason':reason,'status':'documentary_inclusion_proposal' if kind=='proposal' else 'reading_bound_requires_chain','bridge_scope_ids':[R[j]['scope_id'] for j in bridges],'model_validated':False,'canonical_changed':False,'gold_changed':False}
 if i in (199,206,247):D[i]['external_witnesses']=['reglement','regler','regle']
 if i in (15,16,35,36,95,99,100):D[i]['external_witnesses']=['manipolo','manipolare']
for i,x in D.items():x['bridge_source_refs']=[D[short(j)]['source_ref'] for j in x['bridge_scope_ids']];x['historical_witness_refs']=R[i]['historical_witness_refs'];x['decision_sha256']=hashlib.sha256(canon(x).encode()).hexdigest()
# Do not reinterpret a historical fused affricate as a bare prefix of the word.
Q=json.loads((B/'owner-questions.json').read_text());qrows=[x for x in R.values() if x['owner_question']]
assert len(qrows)==87 and len(Q)==24
revised={
 'Q05':('fract → fraz','Ит. frazione, rifrazione, infrazione: лат. -ctio перешло в -zio; z отражает слияние исторических согласных. Допустима ли форма fraz-?','Рассматривать fraz-, отдельно от fratt-. Не исключать по искусственному усечению до fra-.'),
 'Q07':('iect → iez','Ит. iniezione, obiezione: лат. -ctio перешло в -zio. Допустима ли форма iez-?','Проверять iez-, не отбрасывать z автоматически вместе с суффиксом.'),
 'Q10':('rect → rez','Лат. directio/erectio → ит. direzione/erezione; ct+i → z. Допустимо ли rez- для reg-?','Не считать rezion- самостоятельным корнем; оценить историческое слияние.'),
 'Q11':('rupt → ruz','Лат. -ruptio → ит. -ruzione; pt+i → z. Допустимо ли ruz- для rup-?','Не исключать только по предполагаемой остаточной форме ru-.'),
 'Q12':('script → scriz','Лат. -scriptio → ит. -scrizione; pt+i → z. Указанные значения имеют происхождение от scribere.','Рекомендую принять историческое соответствие scriz-, если такая ассимиляция допустима.'),
 'Q13':('sect → sez','Лат. sectio → ит. sezione, ct+i → z. Допустимо ли sez- для sec-?','Решение о конкретных лексемах; не выделять sezion- как корень sec.'),
 'Q15':('spect → spez','Лат. inspectio → ит. ispezione; ct+i → z. Допустимо ли spez- для spec-?','Не исключать только по усечению до spe-.'),
 'Q16':('strict → striz','Лат. restrictio/constrictio → ит. restrizione/costrizione; ct+i → z. Допустимо ли striz- для strig-?','Оценить отдельно от документированной stritt-.'),
 'Q19':('tract → traz','Лат. трактовые образования на -ctio → ит. -trazione. Допустимо ли traz- для trah-?','Не выделять trazion- как корень; оценить исторически слитую форму.'),
 'Q21':('dict → diz','Лат. образования от dictio → ит. -dizione; ct+i → z. Допустимо ли diz- для dic-?','Оценить отдельно от dett-; не отбрасывать z автоматически.'),
 'Q22':('tent → tenz','Лат. intentio от intendere → ит. intenzione; t+i → z. Допустимо ли tenz- для tend-?','Не переносить в семью ten- по написанию.'),
 'Q23':('posit → posiz','Лат. oppositio от opponere → ит. opposizione; t+i → z. Допустимо ли posiz- для pon-?','Историческая граница документирована; не переносить решение об испанской форме автоматически.'),
 'Q24':('rupt → rot','Исп. rotura ← лат. ruptura; rot- перед -ura. Допустима ли форма rot-?','Рекомендую включить по документированному историческому соответствию; решение по банкротство не переносить автоматически.'),
}
for k,(form,question,recommendation) in revised.items():Q[k].update(revised_correspondence=form,revised_question=question,revised_recommendation=recommendation,additional_sources=['it-nominalization','it-z'] if k!='Q24' else [])
# Preserve original grouped proposals. Revised questions are not owner decisions.
dump(O/'owner-questions-reviewed.json',Q);dump(O/'reading-bindings.json',list(D.values()));dump(O/'external-source-statements.json',external)
with (O/'owner-review.tsv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['Группа','Семья','Язык','Слово','Значение (архив)','ID','Соответствие для проверки','Историческая причина','Предложение','Решение владельца'])
 for x in sorted(qrows,key=lambda x:(x['owner_question'],x['language'],x['word'])):
  q=Q[x['owner_question']];w.writerow([x['owner_question'],x['family_id'].rsplit(':',1)[1],x['language'],x['word'],x['gloss'],x['scope_id'],q.get('revised_correspondence',x['proposed_correspondence']),q.get('revised_question',q['question']),q.get('revised_recommendation',q['recommendation']),''])
with (O/'owner-review-groups.tsv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter='\t');w.writerow(['Группа','Семья','Слова','Вопрос','Рекомендация','Решение'])
 for k,q in sorted(Q.items()):
  xs=[x for x in qrows if x['owner_question']==k];w.writerow([k,xs[0]['family_id'].rsplit(':',1)[1],'; '.join(x['language']+': '+x['word'] for x in xs),q.get('revised_question',q['question']),q.get('revised_recommendation',q['recommendation']),''])
# Unified finite review ledger, original and revised statuses preserved.
with (O/'review-ledger.jsonl').open('w') as f:
 for i,x in R.items():
  row=dict(x);row['previous_batch_status']=x['status'];row['additional_reading_binding']=D.get(i)
  if i in D:row['status']=D[i]['status'];row['remaining_gate']='documentary_proposal_requires_final_audit' if D[i]['status']=='documentary_inclusion_proposal' else 'historical_chain_or_boundary_not_verified';row['proposed_correspondence']=D[i]['proposed_correspondence']
  if x['owner_question'] in revised:row['revised_owner_question']=Q[x['owner_question']]
  f.write(canon(row)+'\n')
final=list(map(json.loads,(O/'review-ledger.jsonl').open()));assert len(final)==len(R) and all(x['membership_decision']=='unchanged_unresolved' for x in final)
rec={'schema':'stage64-batch-handoff-audit/1','reviewed_records':len(R),'previous_batch_receipt_sha256':sha(B/'batch-receipt.json'),'source_and_output_pins_verified':len(receipt['source_pins'])+len(receipt['output_pins']),'evidence_records':len(E),'new_reading_bindings':len(D),'new_documentary_proposals':sum(x['status']=='documentary_inclusion_proposal' for x in D.values()),'status_counts':dict(C.Counter(x['status'] for x in final)),'owner_question_records':len(qrows),'owner_question_groups':len(Q),'revised_boundary_groups':len(revised),'new_canonical_memberships':0,'scientific_acceptance':False,'stage64_complete':False,'production_changed':False,'test_scope':'pin verification, evidence ref integrity, explicit source-slot binding, exact census, no canonical/gold mutation','files':{p.name:sha(p) for p in O.iterdir() if p.is_file()}}
dump(O/'receipt.json',rec);print(json.dumps(rec,ensure_ascii=False,indent=2))
