"""Rejoin two exact archive roles with present donor authorities and independent full usage."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'subkontinent-native.json').read_text())
R={
247227:('Subkontinent','ten','latin-pivot:continens',11774,129,
 'Duden directly derives Subkontinent from sub- plus geographic Kontinent, and that noun from Latin terra continens, from the present participle of continere. Lewis & Short records terra and substantivized continental land under continuance in the same participial lemma. The active German model names this exact first Latin participial -ens, not the geographical meaning of its distinct German physiological anchor. The older scoped bare-con comparator is left intact; no transfer of the physiological meaning, member, or frequency.',
 ['https://www.duden.de/rechtschreibung/Subkontinent','https://www.duden.de/rechtschreibung/Kontinent','https://alatius.com/ls/index.php?l=continentibus'])
}

t='stage643_v181_reconciled_census'; V='stage643_v314_effective_scope_formation'
out={}
for n in raw['records']:
 j,k=n['source'][1:3]
 w,f,route,aid,revision,an,urls=R[j]
 ref=n['reference']; assert ref.split('\t')[0]==w
 u,=db.execute('select payload from '+t+' where id=?',(n['census'],)).fetchone()
 v=json.loads(u); s=v['slots'][n['view_slot']]
 assert v['family']=='et11:family:'+f and v['reference']==ref and s['status']=='undecided' and not s['holds'] and s['source']==n['source'] and s['glosses']==n['gloss']
 assert db.execute('select development_overlay,exact_whole_slot_model from '+V+' where census_id=? and source_slot=?',(n['census'],n['view_slot'])).fetchone()==(None,None)
 key=f'et11:membership:{aid}'; mid=f'stage643:model:{f}:de:{route}'; ar,=v['all_prior_source_roles']
 p,=db.execute('select payload from '+ar['table']+' where model=? and reference=? and reading=?',(ar['model'],ref,ar['key'])).fetchone()
 assert H(p)==ar['sha256'] and ar['scope_only']
 m,=db.execute('select payload from model where id=?',(mid,)).fetchone()
 a,=db.execute('select payload from membership where id=?',(key,)).fetchone()
 h=json.loads(a)
 assert h['documented_model']==mid and db.execute('select model_id from binding where membership_id=?',(key,)).fetchone()==(mid,)
 p2,=db.execute('select payload from stage643_owner_postroot_batch_model_split_history where legacy_model=? and revision=?',(ar['model'],revision)).fetchone()
 h2=json.loads(p2);assert h2['authority']=='user_direct_correction' and h2['exact_owner_rows'][key]['new_model']==mid
 out[w]=dict(reference=ref,census=n['census'],census_SHA=H(u),source_readings=[s['source']],source_glosses=[s['glosses']],new_full_formation_slots=[n['view_slot']],
    proposed_model=mid,model_SHA=H(m),existing_model_anchor={'scope':key,'sense':h['sense'],'name':h['word'],'gloss':h['gloss'],'SHA':H(a)},
    canonically_admitted=False,analysis=an,source_links=urls,prior_archived_role=ar,
    prior_owner_route={'revision':revision,'SHA':H(p2),'legacy_model':ar['model'],'note':'Current active donor identity only; no earlier comparison moved.'})
assert len(out)==1
print(json.dumps(dict(cases=out,comparison_drafts={},admission_changes=0,frequency_changes=0,shared_db_writes=0),ensure_ascii=False,sort_keys=True,indent=2))
