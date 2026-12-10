"""Exact nominal-base formation in the German trade adjective."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v324_national_formation_scope_overlay'})=='9dce74f9c85a81d0bd3d54ab0031c9b904f41353cc525ce0bcec9a054715d39a'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v324_effective_scope_formation'
out=[]
def base(cid,k,raw,gloss,xh,ref,up=None):
 x,h=p(T,'id=?',(cid,));s=x['slots'][k]
 assert h==xh and x['reference']==ref and s['source']==raw and s['glosses']==gloss
 assert s['status']=='undecided' and not s['holds'] and not s.get('model')
 old,m=c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()
 if up:
  z=json.loads(old)
  assert hashlib.sha256(old.encode()).hexdigest()==up and m is None and z['disposition'] in ('bounded_formation_subreading_only','prior_evidence_rejoined_bounded_formation_subreading_only') and z['source']==raw and z['reference']==ref
 else: assert (old,m)==(None,None)
 return dict(census_id=cid,census_sha256=h,source=raw,view_slot=k,raw_glosses=gloss,
     family=x['family'],language=x['language'],reference=ref,locks=[lock(T,'id=?',(cid,))],
     membership_admitted=False,frequency_changed=False,rank_changed=False,
     whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True)
def positive(row,j,m,key,msha,asha):
 row['locks'] += [lock('model','id=?',(m,)),lock('membership','id=?',(key,))]
 assert [x[3] for x in row['locks'][-2:]]==[msha,asha]
 assert c.execute('SELECT model_id FROM binding WHERE membership_id=?',(key,)).fetchone()==(m,)
 out.append(dict(row,proposed_model=m,disposition='exact_formation_documented_admission_separate',proof=j))
cid='04a1b2103e16d9755b30fd7d68996c32ea2ddf2811212a268b3c5b804c5a2192'
z,zh=p(T,'id=?',(cid,));s,=z['slots']
assert zh=='47775b93a19ec363500f6485122df5300eb7e5cca55b6eb6df35ec38d721f670'
r,rh=p('stage643_v286_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,0))
assert rh=='a6dd181b273817527fcb489b0344d42bbc03b1aacda73a1ec940547c52bd68a6'
row=base(cid,0,s['source'],['auf die Einfuhr von Waren ausgerichtet'],zh,'importorientiert\tadj',rh)
m='stage643:model:port:de:prefix:direction:in';a='et11:membership:9254'
old=r['proof']
assert old['prior_role']['classification']=='compound_base_and_exact_scope_observed'
assert old['anchor_is_semantic_base'] and old['active_anchor']['name']=='Import'
assert r['proposed_model']==m
for t,q,k,h in r['locks']:
    assert p(t,q,k)[1]==h
    if t not in (T,'model','membership'): row['locks'].append(lock(t,q,k))
row['locks'].append(lock('stage643_v286_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,0)))
for t,eq in old['rank_records'].items():
    j,h=p('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m))
    assert h==eq['pool_SHA']
    assert [v for v in j['recorded_competitors'] if v[1]==row['reference']]==eq['physical_entries']
    row['locks'].append(lock('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m)))
positive(row,dict(
    prior_bounded_overlay_SHA=rh,
    original_native_formation='existing exact Import noun + productive German nominal-base second constituent -orientiert; first root-relative formative in- stays within the Import lineage',
    documentation=[
      {'source':'https://www.duden.de/rechtschreibung/_orientiert','locator':'word-formation article -orientiert',
       'support':'Duden explicitly identifies this construction as formed with a noun to express orientation toward it; the article gives the exact opposite exportorientiert.'},
      {'source':'https://shop.duden.de/media/7b/7a/8f/1687342158/Leseprobe_9783411912513_Duden_%E2%80%93_Das_Bedeutungsw%C3%B6rterbuch.pdf#page=24','locator':'Duden published word-formation inventory',
       'support':'The same second element is independently registered as a Wortbildungselement, not a reconstruction from spelling.'},
      {'source':'https://www.econstor.eu/bitstream/10419/140936/1/SH_13-1.pdf','locator':'Kronenberg and Többen, 2013, printed p.208',
       'support':'Under the same typology, exportorientiert is paired with foreign sales/no imports, and importorientiert is defined by a demand for foreign goods and no exports.'},
      {'source':'https://www.gtai.de/de/trade/vereinigte-arabische-emirate-wirtschaft/medizintechnik',
       'locator':'original German trade market report',
       'support':'Predicative stark importorientiert in the tangible medical goods market is explained via those goods being imported, not computing/data imports.'}],
    boundary='Synchronically documented exact native formation; does not claim an earliest coined token, place, or direction of an international calque. No transfer from the other source lexical sense, no point frequency.',
    old_rank_comparator_preserved=True),
    m,a,'3bdbd8fa99b32ebfb68b9fcbee8894eb91454465b549070af44db15df3a0bdab','1b40a5e5eb3a99f2c3c2e48a939046df5c905ab65e6426cc80fabcce50bc4db0')
assert len(out)==1
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':104,'de':34}
print(json.dumps(dict(exact_count=1,scope_overlays=out,canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':104,'de':33},
 dependencies=replay('dependencies.py',V),en_holds=[],de_holds=[],
 archived_roles=replay('archived_role_triage.py',V)),ensure_ascii=False,sort_keys=True,indent=2))
