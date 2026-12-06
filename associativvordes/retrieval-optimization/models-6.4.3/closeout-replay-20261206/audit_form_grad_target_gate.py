#!/usr/bin/env python3
"""Read-only scoped A target worklist. Dictionary semantics are not project approval."""
import collections as C
from decimal import Decimal
import gzip, hashlib, json, sqlite3, sys
from pathlib import Path
from xml.etree import ElementTree as X
from zipfile import ZipFile
w,o,method,archive,out=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
F={
 'index':(w/'index.sqlite','3a55ae3b6cd0e3e95997d4ccb0139117570b0931476677662ecd6129944ec5d4'),
 'rank':(w/'rank/model-audit.jsonl.gz','83c6b4a888d47db696fd24d2fa1d583be36c3c8c9d9a77d41421275560f89699'),
 'plan':(w/'association-readiness.json','7f056723c8afece1261ce30fa0f56875bf7eec6cc99d15475610cd0f5f3f2617'),
 'owner':(o,'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'),
 'method':(method,'b782d8a69c2da4e6f763ba15e02a619f2cf11d54b1e22d1265a48e277ed842ea'),
 'archive_doc':(archive,'2592c8ebe8a20c49756bf07d0c823baf67458dad8de406f0304be1ca6177e7da')
}
assert all(sha(p)==s for p,s in F.values())
def paras(p):
  ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
  with ZipFile(p) as z:r=X.fromstring(z.read('word/document.xml'))
  return [''.join(t.text or '' for t in s.findall('.//w:t',ns)) for s in r.findall('.//w:p',ns)]
m,h=paras(method),paras(archive)
assert 'formar (формировать)' in m[2620] and 'formar — formate, forma' in m[2603]
assert 'form — форма, формировать' in h[475] and 'grad — шаг, ступень' in h[531]
assert 'Базовые формы: форма' in h[482] and 'Базовые формы: grade' in h[535] and 'Базовые формы: grado' in h[537] and 'Базовые формы: градус' in h[538]
wants={
 ('form','ru'): (482,'4474',[{
  'target':'форма: внешнее очертание предмета','cue':'форма','POS':'noun','direct_scope':'et11:membership:4474',
  'direct_status':'strong_documented_candidate_not_a_current_slot_specific_ruling','source':'https://gramota.ru/meta/forma'
 },{
  'target':'придавать чему-либо форму','cue':'формировать','POS':'verb','project_candidate_word':'formar',
  'direct_scope':None,'direct_status':'plausible_exact_verb_in_dictionary_no_current_index_ruling',
  'source':'https://gramota.ru/poisk?query=%D1%84%D0%BE%D1%80%D0%BC%D0%B8%D1%80%D0%BE%D0%B2%D0%B0%D1%82%D1%8C',
  'project_verbatim_locus':'methodology word/document.xml numbered paragraph 2620; grammar book lexical pairing, not index A target choice'
 }]),
 ('grad','fr'): (535,'4963',[
  {'target':'шаг при ходьбе','cue':'pas','POS':'noun','direct_status':'cue_equivalence_only_not_grade_or_grad_family_membership','source':'https://www.dictionnaire-academie.fr/article/A9P0803'},
  {'target':'ступень лестницы','cue':'marche','POS':'noun','direct_status':'cue_equivalence_only_not_grade_or_grad_family_membership','source':'https://www.dictionnaire-academie.fr/article/A9M1053'},
  {'target':'ступень иерархии/ранг','cue':'grade','POS':'noun','direct_scope':'et11:membership:4963',
   'direct_status':'dictionary_support_for_hierarchy_only_pending_normative_target_and_ruling','source':'https://www.dictionnaire-academie.fr/article/A9G1152','source_division':'modern numbered sense 1; geometric sense 2 and Latin source gloss not substituted'}
 ]),
 ('grad','it'): (537,'4990',[
  {'target':'шаг при ходьбе','cue':'passo','POS':'noun','direct_status':'cue_equivalence_only_not_grado_or_grad_family_membership','source':'https://www.treccani.it/vocabolario/passo2/'},
  {'target':'ступень лестницы','cue':'gradino','POS':'noun','direct_status':'independent_lexicalized_diminutive_not_plain_grado; grado_physical_reading_is_antiquated','source':'https://www.treccani.it/vocabolario/gradino/'},
  {'target':'ступень уровня/развития','cue':'grado','POS':'noun','direct_scope':'et11:membership:4990',
   'direct_status':'dictionary_support_for_abstract_level_only_pending_normative_target_and_ruling','source':'https://www.treccani.it/vocabolario/grado1/','source_division':'modern grade/level senses and archived progression reading; antique literal use distinct'}
 ]),
 ('grad','ru'): (538,'5004',[
  {'target':'шаг при ходьбе','cue':'шаг','POS':'noun','direct_status':'do_not_use_gradus_as_direct_in_this_sense','source':'https://gramota.ru/poisk?query=%D1%88%D0%B0%D0%B3'},
  {'target':'ступень лестницы','cue':'ступень','POS':'noun','direct_status':'cue_only_not_modern_gradus;_separate_physical_slot','source':'https://gramota.ru/poisk?query=%D1%81%D1%82%D1%83%D0%BF%D0%B5%D0%BD%D1%8C'},
  {'target':'ступень развития','cue':'ступень','POS':'noun','direct_status':'cue_only_no_direct_ruling;_even_shared_spelling_cannot_merge_with_physical_slot','source':'https://gramota.ru/poisk?query=%D1%81%D1%82%D1%83%D0%BF%D0%B5%D0%BD%D1%8C'},
  {'target':'градус как единица измерения','cue':'градус','POS':'noun','direct_scope':'et11:membership:5004',
   'direct_status':'documented_comparison_but_outside_current_archive_target; historical_uses_no_modern_slot_transfer',
   'source':'https://gramota.ru/poisk?mode=slovari&query=%D0%93%D1%80%D0%B0%D0%B4%D1%83%D1%81%D0%BE%D0%B2&simple=0'}
 ])
}
b=sqlite3.connect(o.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
plan=json.loads(F['plan'][0].read_bytes())
assert plan['index_sha256']==F['index'][1] and plan['rank_sha256']==F['rank'][1]
rs=C.defaultdict(list)
with gzip.open(F['rank'][0],'rt') as f:
 for r in map(json.loads,f): rs[(r['family'],r['language'])].append(r)
items=[]
for p in plan['optimistic_first_pruning_wave']:
 fam,lang=p['family'],p['language']; form=fam.split(':')[-1]; para,num,variants=wants[form,lang]
 aid='et11:membership:'+num
 direct=p['direct_base_candidates']
 assert len(direct)==1 and direct[0]['scope']==aid
 lang2,fam2,role,status,sense,pay=b.execute("SELECT language,family,role,status,sense_id,payload FROM archival_diagnostic WHERE id=?",(aid,)).fetchone()
 assert (lang2,fam2,role,status)==(lang,fam,'base','base_classification_only')
 ap=json.loads(pay)
 assert sense==ap['sense_id'] and ap['gloss']==direct[0]['gloss']
 target=b.execute('SELECT meaning FROM query_metadata WHERE id=?',(fam.replace(':family:',':element:'),)).fetchone()[0]
 assert target==p['archive_target_meaning']
 scope={x['model']:x for x in rs[fam,lang] if x['documented_lexemes']}
 cuts=[]; seed=p['seed_candidates']
 for x in p['potential_cutoffs']:
  fc=Decimal(str(x['F_upper'])); assert fc==Decimal(str(scope[x['model']]['finite_F'][1]))
  strict={}
  for y in seed:
   fl=Decimal(str(y['F'][0])); n=int(fc*100//fl)+1
   assert n==x['sufficient_A_lower_per_seed'][y['pair_id']]
   assert Decimal(n)*fl/100>fc and Decimal(n-1)*fl/100<=fc
   strict[y['readings'][0]['word']]=n
  cuts.append(dict(model=x['model'],F_upper=x['F_upper'],minimum_paired_A_lower_each_seed=strict,satisfied_now=False))
 items.append(dict(family=fam,language=lang,archive_label=target,archive_project_doc_locator=f'word/document.xml paragraph {para} (0-based)',
     exact_archival_base_scope={**direct[0],'sense_id':sense,'source_row_locator':ap['locator'],'owner_acceptance_for_chosen_current_target':False},
     target_candidates=variants,approved_unique_target_found=False,approved_normative_direct_status_found=False,
     active_model_count=len(scope),possible_finite_top5_candidates=sum(x['finite_top_five']['possible_top5'] for x in scope.values()),
     current_admitted_finite_leaders=sum(bool(x['admitted_finite_winner']) for x in scope.values()),
     selected_seed_count=len(seed),maximum_prunes_after_prerequisites=len(cuts),strict_conditional_thresholds=cuts,
     A_called=False,rank_updated=False))
assert len(items)==4
d={'schema':'stage643.association.two_family_semantic_gate.v1','input_sha256':{k:v[1] for k,v in F.items()},
   'scope_counts':{k:sum(r[k] for r in items) for k in ('active_model_count','possible_finite_top5_candidates','selected_seed_count','maximum_prunes_after_prerequisites')},
   'path_if_direct_positive':'By methodology p510/593, do not use that language as derivative-only support for this target. This changes classification, not a deletion of records.',
   'if_multiple_target_slots_authorized':'Freeze each separately before ranking; do not make a union prompt.',
   'if_direct_negative':'Use lexical target cue only once exact target is approved; true unavailable SWOW must stay unavailable.',
   'approved_direct_changes_made':0,'ranks_changed':0,'model_calls':0,'cells':items}
out.write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(sha(out),d['scope_counts'])
for r in items:print(r['family'],r['language'],r['active_model_count'],r['maximum_prunes_after_prerequisites'])
