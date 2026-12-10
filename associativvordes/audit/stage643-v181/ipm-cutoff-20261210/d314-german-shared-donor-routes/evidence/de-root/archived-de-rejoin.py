"""Rejoin two exact archive roles with present donor authorities and independent full usage."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True)
db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'native-de.json').read_text())
R={
568047:('Konterrevolution','volu','latin-pivot:revolutio',12820,128,
 'ZDL publishes the precise collective forces and activity sense and the borrowing from French contre-révolution, formed on révolution. Duden independently gives the collective reading. The retained prior exact record had the old bare re- carrier; owner revision 128 moves exact Revolution donor to the active revolutio nominal. Neither the old external comparator nor procedures are changed.',
 ['https://www.zdl.org/wb/wortgeschichten/Konterrevolution','https://www.duden.de/rechtschreibung/Konterrevolution','https://www.cnrtl.fr/etymologie/r%C3%A9volution']),
381292:('propositional','pon','latin-pivot:propositio',9159,130,
 'Duden directly defines the adjective relative to the logically relevant third sense of Proposition, not the proposals or rhetorical sense. Original German philosophy text explicitly uses the adjective for knowledge expressed by a dass-clause, and the formal proposition/expression is the retained earlier nominal carrier. Owner revision 130 moves exact Proposition to propositio; the old document’s bare pro- comparison is not copied. This is a lexical observation, not an endorsement of any exact theory of justified belief.',
 ['https://www.duden.de/rechtschreibung/propositional','https://www.duden.de/rechtschreibung/Proposition','https://www.utzverlag.de/assets/pdf/40662les.pdf#page=34'])
}
t='stage643_v181_reconciled_census'; V='stage643_v313_effective_scope_formation'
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
assert len(out)==2
print(json.dumps(dict(cases=out,comparison_drafts={},admission_changes=0,frequency_changes=0,shared_db_writes=0),ensure_ascii=False,sort_keys=True,indent=2))
