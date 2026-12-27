"""Reviewed alternative senses and national references for additional R19 targets. Do not equate 'has a close spelling' with accepted meaning."""
import json,gzip,sqlite3,pathlib,urllib.parse,sys
from r21_index_review import H,L,values,calc_form,digest
from r24_lex_cases import CASES
RU={
'06384708-n':None,'06568978-n':'513-N-149732','07997703-n':'120138-N-140085','08324514-n':'7689-N-107522','06168855-n':None,'14708720-n':'2499-N-111923','05868954-n':'107390-N-158057','05772667-n':None,'05765415-n':None,'08375526-n':None,'06057539-n':None,'06514093-n':None,'06156752-n':None}
EXCEPT={
 ('06156752-n','de'):'Duden explicitly labels the science-of-history sense of Historie outdated. Do not count as a modern witness.',
 ('06514093-n','de'):'Duden gives either history/world affairs or a sometimes invented story; the proposed slot does not alone identify the written true historical account.',
 ('05765415-n','*'):'The R19 gloss is the action of representing by symbols. A noun naming one sign does not establish this action.',
 ('05245906-n','ru'):'MAS sweat-pore sense narrower than every external bodily opening; no automatic equivalence.',
 ('05245906-n','es'):'Keep separate the specific skin/sweat opening and a general material pore. Do not use this unresolved fit as a vote.',
 ('05245906-n','de'):'Broad opening (including non-body surfaces), even though skin is an example. Do not use this unresolved fit as a vote.',
 ('06724559-n','de'):'Distinguish paradoxical assertion with an apparent contradiction from a formally self-contradictory assertion; DE held out.',
 ('06724559-n','it'):'Do not assume the rhetoric/merely surprising sense establishes the precise logical scope without a national disambiguation.',
 ('07155661-n','*'):'PWN combines group speech, dialect and accent in one set; a regional language variety is not the entirety of the supplied generic group-usage target. A narrower reset of target was not authorized here.',
 ('08375526-n','ru'):'Russian linked lexical concept лоббизм is an activity, not the group; do not count that as a group vote.',
 ('05772667-n','ru'):'No specific checked national slot for this mental act; not required for five other countries.',
 ('06168855-n','ru'):'The checked native RuWordNet etymology page labels an individual word origin, not exactly the discipline.',
 ('06514093-n','ru'):'Same-form lexical history not sufficient here; no validated national address for the distinct historical-account scope.',
 ('06156752-n','ru'):'Same-form lexical history not sufficient here; no validated national address for this discipline in this pass.',
 ('06384708-n','ru'):'RuWordNet стих links poetic work, not the individual verse line; no vote.',
 ('06057539-n','ru'):'Current crosswalk not enough to distinguish the discipline from the structure of a body. Do not count the Russian form in this pass.'}
def run(out):
 prior=json.loads(gzip.decompress((H/'r21-routes.json.gz').read_bytes()));db=sqlite3.connect('file:'+str(H/'ruwordnet.db')+'?mode=ro',uri=True);results={}
 for s,(anchor,words,judgment) in CASES.items():
  rs={}; origin=prior['target_reviews'][s];assert 'adjudication' not in origin
  for l,w in zip(L,words.split('|')):
   vs=values(s,l);slot=vs.index(w) if w in vs else None
   reason=EXCEPT.get((s,l),EXCEPT.get((s,'*')));source=None
   if slot is not None:source={'en':'PWN30:','fr':'OMW14-FR:','es':'OMW14-ES:','it':'OMW14-IT:','de':'OdeNet1.4-CILI-PWN30:','ru':'RuWordNet-ILI-PWN30:'}[l]+s
   elif l=='de':source='https://www.duden.de/rechtschreibung/'+urllib.parse.quote(w)
   elif l=='es':source='https://dle.rae.es/'+urllib.parse.quote(w)
   elif l=='fr':source='https://www.cnrtl.fr/definition/'+urllib.parse.quote(w)
   elif l=='ru' and RU.get(s):
    rid=RU[s];assert db.execute('select lemma from sense where id=?',(rid,)).fetchone()==(w.upper(),);source='RuWordNet:'+rid
   if not source and not reason:raise ValueError((s,l,w))
   if s in ('06156752-n','06514093-n') and l=='de':source='https://www.duden.de/rechtschreibung/Historie'
   if s=='05765415-n' and l=='ru':source=None
   status='checked_this_specific_reading' if not reason else 'not_counted_for_this_sense'
   fv=calc_form(anchor,w);rs[l]=dict(form=w,source=source,source_slot=slot,semantic_verdict=status,reason_not_counted=reason,form_pass=fv['passed'],D=fv['D'],L=fv['L'],counted=not reason and fv['passed'])
  hits=sum(x['counted'] for x in rs.values());decision='type3_procedure_passed_for_this_target_form' if hits>=5 else 'no_route_acceptance_from_this_test'
  if s=='06136258-n':assert 'psychologia'==anchor;decision='existing_methodology_word_section100_also_type3_test' if hits>=5 else 'existing_methodology_word_section100_do_not_create'
  results[s]=dict(reference=anchor,is_normative_spelling_decision=False,scope=judgment,pos='noun',languages=rs,verified_language_count=hits,disposition=decision)
 done={s for s,v in results.items() if v['disposition']!='no_route_acceptance_from_this_test'}
 left=[p for p in prior['pairs'] if p['current_disposition']=='individual_source_sense_review_outstanding' and not(p['source_language']=='la' and p['source_form']=='pīlum' and p['target']=='05254795-n')]
 affected=[p for p in left if p['target'] in done]
 other=[p for p in prior['pairs'] if p['target'] in done]
 assert len(left)==241
 r={'r24':results,'stage_summary':{'checked_target_meanings':len(results),'languages_checked':len(results)*6,'lexical_routes_proved':len(done),'failed_or_deferred_narrow_scope_targets':len(results)-len(done),'all_R19_pairs_covered_by_this_route':len(other),'newly_routed_among_previously_241':len(affected),'previously_unseen_R19_pairs_left':len(left)-len(affected)},'constraints':'No primary noun/verb frequency gate is applied to type 3. Alternative word-type eligibility is not a judgement against a different sense or a deletion of a reference family. Apparent matches are not counted where sense evidence conflicts.'}
 pathlib.Path(out).write_text(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=1)+'\n');print(r['stage_summary']);print('not accepted',[(s,v['reference'],v['verified_language_count']) for s,v in results.items() if v['disposition']=='no_route_acceptance_from_this_test'])
if __name__=='__main__':run(sys.argv[1])
