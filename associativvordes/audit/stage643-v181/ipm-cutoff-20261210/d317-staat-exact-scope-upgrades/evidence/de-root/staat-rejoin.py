"""One shared German registered donor, two upgraded historical semantic scopes."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
db=sqlite3.connect(src.as_uri()+'?mode=ro&immutable=1',uri=True);db.execute('pragma query_only=ON')
def H(x):return hashlib.sha256(x.encode()).hexdigest()
raw=json.loads((d/'staat-native.json').read_text())
M='stage643:model:st:de:latin-pivot:status'
key='et11:membership:11155'
m,=db.execute('select payload from model where id=?',(M,)).fetchone()
a,=db.execute('select payload from membership where id=?',(key,)).fetchone()
p=json.loads(a)
assert p['word']=='Staat' and p['documented_model']==M and db.execute('select model_id from binding where membership_id=?',(key,)).fetchone()==(M,)
arg={
895710:('Kleinstaat','Independent specialist research documents ordinary and scholarly relative-smallness use including specifically small territorial area, while bpb distinguishes this from the independent demographic criterion. This proves the frozen exact territorial reading as a possible reading, not an exclusive definition. The existing native klein + Staat route keeps the registered status donor.',
 ['https://s3.eu-central-1.amazonaws.com/ext-linst-c5-web-liechtenstein-institut.li-2019/2115/7435/2123/LIAP_42_A_neu.pdf#page=15','https://www.bpb.de/kurz-knapp/lexika/politiklexikon/17708/kleinstaat/']),
441001:('Nachtwächterstaat','Nozick original in published English/German course extract explicitly lists the frozen protective examples and enforcement of contracts. German official dictionary restricts the meaning to the classical basic protective state, confirming the exclusion of a distinct welfare function; redistribution discussed as an effect does not alter the listed functions. The existing native Nachtwächter + Staat route keeps the registered status donor.',
 ['https://www.rechtsphilosophie.ch/1974_Nozik_Utopia.pdf#page=1','https://www.duden.de/rechtschreibung/Nachtwaechterstaat']),
407245:('Industriestaat','Duden and bpb attest industrial economic dominance, but do not by themselves prove the complete frozen qualifier that it is specifically a highly developed state with a modern industry. Preserve distinct broader uses and the earlier bounded overlay.',
 ['https://www.duden.de/rechtschreibung/Industriestaat','https://www.bpb.de/kurz-knapp/lexika/lexikon-der-wirtschaft/19722/industriestaat/']),
}
t='stage643_v181_reconciled_census'; V='stage643_v315_effective_scope_formation'
out={};hold={}
for n in raw['records']:
 j,k=n['source'][1:3]; w,an,urls=arg[j];ref=n['reference']; assert ref==w+'\tnoun'
 u,=db.execute('select payload from '+t+' where id=?',(n['census'],)).fetchone();v=json.loads(u);s=v['slots'][n['view_slot']]
 assert v['family']=='et11:family:st' and v['reference']==ref and s['status']=='undecided' and not s['holds'] and s['source']==n['source'] and s['glosses']==n['gloss']
 ov,mid= db.execute('select development_overlay,exact_whole_slot_model from '+V+' where census_id=? and source_slot=?',(n['census'],n['view_slot'])).fetchone()
 z=json.loads(ov)
 assert mid is None and z['disposition']=='prior_evidence_rejoined_bounded_formation_subreading_only' and z['source']==n['source'] and z['proposed_model']==M and z['raw_glosses']==n['gloss']
 q=dict(reference=ref,census=n['census'],census_SHA=H(u),source_readings=[s['source']],source_glosses=[s['glosses']],new_full_formation_slots=[n['view_slot']] if j!=407245 else [],
  proposed_model=M,model_SHA=H(m),existing_model_anchor={'scope':key,'sense':p['sense'],'name':p['word'],'gloss':p['gloss'],'SHA':H(a)},
  canonically_admitted=False,analysis=an,source_links=urls,prior_archived_roles=v['all_prior_source_roles'],prior_bounded_overlay_SHA=H(ov),prior_overlay_status=z['disposition'])
 (out if j!=407245 else hold)[w]=q
assert len(out)==2 and len(hold)==1
print(json.dumps(dict(cases=out,comparison_drafts=hold,admission_changes=0,frequency_changes=0,shared_db_writes=0),ensure_ascii=False,sort_keys=True,indent=2))
