"""Noncanonical documentary branch proposal. No admissions or rank data are written."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1])
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
q='stage643_v181_reconciled_census'
family='et11:family:fac'; cid='dd27b706231354a36a3629dcfd5cce66824c0cc217951294196aa3c3405c8058'
ref='effective\tadj'
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw,=c.execute('select payload from '+q+' where id=?',(cid,)).fetchone()
v=json.loads(raw)
assert (v['family'],v['reference'],v['whole_typed_model'])==(family,ref,None)
owner=[]
for rs,h in c.execute("select revision,payload from stage643_owner_postroot_batch_model_split_history where legacy_model='stage643:model:fac:en:prefix:out:ex'"):
 a=json.loads(h);assert a['authority']=='user_direct_correction'
 owner.append({'revision':rs,'SHA':H(h),'exact_scope_assignments':{k:x['new_model'] for k,x in a['exact_owner_rows'].items()}})
assert len(owner)==1 and owner[0]['revision']==138 and set(owner[0]['exact_scope_assignments'])=={'et11:membership:1108','et11:membership:1109','et11:membership:1110'}
assert not c.execute("select 1 from model where language='en' and family=? and lower(id) like '%effectivus%'",(family,)).fetchone()
cross={}
for m,l,p in c.execute("select id,language,payload from model where family=? and language in ('de','ru') and lower(id) like '%effectivus%' order by language",(family,)):
 cross[l]={'model':m,'SHA':H(p)}
assert set(cross)=={'de','ru'}
prior,=v['all_prior_source_roles']
lock,=c.execute("select payload from "+prior['table']+" where model=? and reference=? and reading=?",(prior['model'],ref,prior['key'])).fetchone()
assert H(lock)==prior['sha256'] and prior['scope_only']
points={
 0:('documented_head_and_ordinary_sense','Intended result is the primary dictionary sense; native scope independently retained.'),
 1:('documented_head_and_ordinary_sense','The dictionary explicitly identifies desired or decisive effect.'),
 2:('documented_head_and_ordinary_sense','Ready for use or service is separately printed. Existing V56 source-scoped evidence must remain on historical ID until explicitly migrated.'),
 3:('documented_head_and_ordinary_sense','Operative, in effect is separately printed.'),
 4:('exact_specialist_usage_unverified','Do not transfer the ordinary adjective to a mathematical definition; obtain the source convention for coefficients.'),
 5:('exact_specialist_usage_unverified','Need independent source for the group-action sense; validate the exact quantified definition before any proposal.'),
 6:('exact_specialist_usage_unverified','Need a source confirming both explanatory approximation and the exact narrower frozen statement.'),
}
rows=[]
for i,slot in enumerate(v['slots']):
 assert slot['source'][1:3]==[44349,i] and slot['status']=='undecided' and not slot['holds']
 ev=c.execute('select exact_whole_slot_model,exact_whole_slot_status from stage643_v304_effective_scope_formation where census_id=? and source_slot=?',(cid,i)).fetchone()
 assert ev==(None,'undecided')
 s,reason=points[i]
 rows.append(dict(exact_source=slot['source'],view_slot=i,gloss=slot['glosses'],status=s,reason=reason))
result=dict(schema='interal-national-effectivus-development-proposal/1',family=family,census_id=cid,census_payload_sha256=H(raw),
 proposed_documentary_pivot='Latin effectivus',registry_identifier=None,admission=None,frequency=None,rank_changes=0, production_changed=False,
 source_accounts=['English effective directly from Latin effectivus (Oxford).','French effectif directly from Latin effectivus (TLFi); any historical French bridge converges on the same admissible carrier if demonstrated.','Effectus is a formally related carrier but is not automatic authority for treating the English adjective as formed on its confirmed English noun.'],
 model_neighbours_other_languages_are_controls_only=cross,owner_exact_models_unchanged=owner,
 prior_pointer=prior,possible_documentary_scopes=rows,
 source_links=['https://www.oxfordlearnersdictionaries.com/definition/english/effective','https://www.cnrtl.fr/etymologie/effectif','https://www.merriam-webster.com/dictionary/effective','https://www.ahdictionary.com/word/search.html?q=effective'],
 merge_condition='Verify national model identity and exact admissibility under current methodology; no guessed model ID, no copied IPM, no automatic rank change.')
print(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2))
