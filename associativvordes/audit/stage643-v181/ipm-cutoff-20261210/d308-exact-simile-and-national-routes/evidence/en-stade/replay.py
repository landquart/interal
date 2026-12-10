"""Immutable ST exact source contrast, documentary registry gap only (never membership/rank)."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
db='1ca444d00cba94ec2c597212cb899422feac5a2f811f0a10d55ec5ef85bc7dbd'
native='3adf1f2f9b0e07f103d0e770bff0c960f54bf4ec48e1e38e3274f4581a737a56'
assert sha(d/'native.json')==native
n=json.loads((d/'native.json').read_bytes()); a=n['articles']
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True);q.execute('pragma query_only=ON')
v='stage643_v307_effective_scope_formation';t='stage643_v181_reconciled_census'
family='et11:family:st'; ref='stade\tnoun'; lang='en'; prefix='stage643:model:st:en:'
m={}
for mid,mp in q.execute('select id,payload from model where id like ? order by id',(prefix+'%',)):
 assert q.execute('select count(*) from binding where model_id=?',(mid,)).fetchone()[0]>0
 m[mid]=h(mp)
assert tuple(m)==tuple(prefix+x for x in ('greek-pivot:statikos','latin-pivot:instans','latin-pivot:stabilis','latin-pivot:stantia','latin-pivot:statio','latin-pivot:status','latin-pivot:substantia','prefix:together:con'))
pr={
(126071,0):{'documented_national_carrier':'Middle Dutch stat, oblique/dative stade','analysis':'Original Caxton 1481 exact at stade in the king-held court scene; matching Dutch 1479 prose same clause literally te stade. NED explicitly calls this rare head chief town and derives it from Dutch stad, Middle Dutch stat with inflected stade. Neither phrase reflects Latin stadium/status or Old English shore; deeper Germanic *standing ancestry is deliberately not excluded.','locators':['https://reynard.ipsissima-verba.org/editions/the-history-of-reynard-the-fox-arber-1878.pdf#page=26','https://www.dbnl.org/tekst/_rei001hlog01_01/_rei001hlog01_01_0002.php','https://wehd.com/88/Stade3.html']},
(126073,0):{'documented_national_carrier':'Old English stæþ/stæþe shore/landing place (native historical branch)','analysis':'Original nineteenth-century Halliwell prints Kennett exact common noun stage/wharf usage at Lith/Kent and Hastings and derives it from Saxon stath; explicit Latin littus/statio navium there is a meaning translation, not a derivational donor. Original Sussex provincial dictionary explicitly means shore/station for ships. County archaeology documents the local medieval Esteda and landing place continuity; verifies meaning, not species of harbor or proper-place-only frequency. Existing statio Latin branch cannot be substituted; common deeper standing ancestry not excluded.','locators':['https://upload.wikimedia.org/wikipedia/commons/9/91/A_dictionary_of_archaic_and_provincial_words_-_obsolete_phrases%2C_proverbs%2C_and_ancient_customs%2C_from_the_fourteenth_century_%28IA_dictionaryofarch02hall%29.pdf#page=317','https://gredos.usal.es/bitstream/handle/10366/125647/SC_William_Durrant_Copper_Glossary_of_the_Provincialisms_Used_in_the_County_of_Sussex_1853.pdf?isAllowed=y&sequence=2#page=66','https://www.westsussex.gov.uk/media/1728/hastings_eus_report_maps.pdf#page=15','https://wehd.com/88/Staithe_sb.html']}
}
hold={
 (126069,2):'Journey stage is historically documented together with stadium, exact earlier published work; no active stadium registry key, no Latin status reassignment.',
 (126069,3):'Disease stage is historically documented together with stadium, exact earlier published work; no active stadium registry key, no Latin status reassignment; later French same term does not prove direction.',
 (126069,4):'Glaciology frozen specific substage does not follow historical general measure automatically; prior minimum proof remains.',
 (126072,0):'NED records a textile name in a 1714 register with explicitly questioned place-name origin; mere place trade cannot settle frozen exact origin. Preserve.'
}
res=[];ret=[];peers=[]
for cid,j,org,ov,em,es,c in q.execute('select v.census_id,v.source_slot,v.original_slot,v.development_overlay,v.exact_whole_slot_model,v.exact_whole_slot_status,t.payload from '+v+' v join '+t+' t on v.census_id=t.id where v.reference=? and json_extract(t.payload,\'$.family\')=? and json_extract(t.payload,\'$.language\')=?',(ref,family,lang)):
 z=json.loads(org); l,i=z['source'][1:3]; s=a[str(l)]; k=s['senses'][i]
 assert [n['source_sha256'],l,i,s['source_sha256'],k['id']]==z['source'] and z['glosses']==k['glosses']
 key=(l,i)
 d0=dict(census_id=cid,census_sha256=h(c),source_slot=j,source_tuple=z['source'],reference=ref,source_glosses=z['glosses'],source_status=es,source_model=em)
 if key in pr or key in hold:
  assert (es,em,ov)==('undecided',None,None)
  assert z['status']=='undecided' and not z['holds']
 if key in pr:
  res.append(dict(d0,**pr[key],native_historical_carrier=s['etymology'],disposition='documented_distinct_historical_route_registry_unresolved',not_whole_head_exclusion=True,active_exact_model=None))
 elif key in hold:ret.append(dict(d0,reason=hold[key]))
 else:peers.append(d0)
assert len(res)==2 and len(ret)==4 and len(peers)==4
assert {(x['source_tuple'][1],x['source_tuple'][2],x['source_status']) for x in peers}=={(126069,0,'prior_exact_scope_hold'),(126069,1,'prior_exact_scope_hold'),(126070,0,'documented_formation_admission_separate'),(126070,1,'documented_formation_admission_separate')}
print(json.dumps(dict(parent_logical_SHA=db,native_SHA=native,active_ST_EN_registry_model_payload_shas=m,distinct_registered_scope_contrasts=res,retained_unresolved=ret,unchanged_exact_peers=peers,membership_changes=0,rank_changes=0,frequency_changes=0,new_model_registrations=0,whole_family_exclusions=0,whole_membership_admission=False),sort_keys=True,ensure_ascii=False,indent=2))
