"""Upgrade the exact native scope of German Themavokal."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v322_national_formation_scope_overlay'})=='da69e865c6f5c245e079ae9a56477e59c7ab0e5b0a3f3341c641674659685a07'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v322_effective_scope_formation'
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
cid='0b8a646323598d0ba1f77ebdeb550b24374271de78827c673a81a3d228285f55'
z,zh=p(T,'id=?',(cid,));s,=z['slots']
assert zh=='0e48e4002c61260932f961b35d4bd3f6580d55b8dc4e84b36b63c94d122f2e63'
row=base(cid,0,s['source'],['Vokal, mit dem die Wortwurzel von Adjektiven, Substantiven und Verben zum Wortstamm erweitert wird'],zh,
 'Themavokal\tnoun','b077bffdc71ad88b24553900ee1539b86946398c68104d300eb42b8a0af75566')
m='stage643:model:voc:de:latin-pivot:uocalis';a='et11:membership:12683'
r,rh=p('stage643_v286_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,0))
assert rh=='b077bffdc71ad88b24553900ee1539b86946398c68104d300eb42b8a0af75566'
assert r['proposed_model']==m and r['reference']==row['reference']
row['locks'].append(lock('stage643_v286_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,0)))
source_proof=r['proof']
assert any('Thema und Vokal' in v for v in source_proof['source_etymology'])
positive(row,dict(
    scope=source_proof['new_exact_registry_scope_restricted_to_definition'],
    earlier_verbal_evidence_preserved=True,
    prior_bounded_overlay_SHA=rh,
    source_formation=source_proof['source_etymology'],
    first_lexical_formation='Latin uocalis/vocalis -alis retained through phonetic Vokal; later German Thema does not replace the first formative',
    semantic_roles={
     'root_to_stem_general':{'source':'https://brockhaus.de/ecs/enzy/article/themavokal','evidence':'The encyclopedia defines it generally by formation of a stem from a word root, then distinguishes the particularly common verbal use.'},
     'verb':{'source':'https://www.duden.de/rechtschreibung/Themavokal','evidence':'Duden defines the vowel in verbal formation between stem and ending.'},
     'noun':{'source':'https://ids-pub.bsz-bw.de/frontdoor/deliver/index/docId/1534/file/Hoberg_Das_Genus_des_Substantivs_2004.pdf#page=45','evidence':'Hoberg p. 45 identifies final -a in Spanish luna as the theme vowel by which the stem is extended.'},
     'adjective':{'source':'https://www.ids-mannheim.de/fileadmin/gra/texte/wi1.pdf#page=11','evidence':'Wiese describes Latin declension-class theme vowels and distinguishes their particular function in adjectives.'}},
    intentionally_excluded=['unrelated phonetic vowel sense','independent vocal-singing sense','reassigning frequency or POS by analogy']),
    m,a,'b42b23913d24b47646650375ffbc4d1947c3c92bca6b66b7163ad8aa68669168','2e4d86a89270d2e8141ed1981b1abd533c77d673aa15d1a5338f7b218fe76ad5')
fac_path=e/'fac-source-proof.json'
assert hashlib.sha256(fac_path.read_bytes()).hexdigest()=='4eaf25ed228846703d5cebdbae5c5295b1325b44b3ddc13f4ce8674310b17751'
fac=json.loads(fac_path.read_bytes())
assert not any(fac[k] for k in ('admission_changes','frequency_changes','shared_db_writes'))
for j in fac['cases'].values():
    assert not j['canonically_admitted'] and j['supporting_correspondence']['two_sense_exact_source']
    a1=j['existing_model_anchor']
    for k1,raw,gloss in zip(j['new_full_formation_slots'],j['source_readings'],j['source_glosses'],strict=True):
        row1=base(j['census'],k1,raw,gloss,j['census_SHA'],j['reference'])
        for mod,mp in j['rank_records_preserved'].items():
            for proj,rp in mp.items():
                assert not rp.get('absent_projection')
                val,hh=p('stage643_current_recorded_pool','rank_table=? AND model=?',(proj,mod))
                assert hh==rp['SHA']
                assert [v for v in val['recorded_competitors'] if v[1]==j['reference']]==rp['exact_held_entries']
                row1['locks'].append(lock('stage643_current_recorded_pool','rank_table=? AND model=?',(proj,mod)))
        positive(row1,j,j['proposed_model'],a1['scope'],j['model_SHA'],a1['SHA'])
assert len(out)==len({(r['census_id'],r['view_slot']) for r in out})==3
g=json.loads((e/'scrib-gates.json').read_bytes())
for m0,h0 in g['active_models'].items():
    assert p('model','id=?',(m0,))[1]==h0
for r0 in g['rows'].values():
    w0,h0=p(T,'id=?',(r0['census'],)); assert h0==r0['census_SHA']
    for slot0 in r0['slots']:
        assert w0['slots'][slot0]['status']=='undecided'
        assert c.execute(f'SELECT exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(r0['census'],slot0)).fetchone()==(None,)
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':105,'de':37}
print(json.dumps(dict(exact_count=3,scope_overlays=out,canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':105,'de':34},
 dependencies=replay('dependencies.py',V),en_holds=[],de_holds=dict(scrib=g,fac=fac['comparison_drafts']),
 archived_roles=replay('archived_role_triage.py',V)),ensure_ascii=False,sort_keys=True,indent=2))
