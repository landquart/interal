"""Upgrade the exact Berber technical scope of English absolute state."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v323_national_formation_scope_overlay'})=='54a121b1c7a68dc8a05ab6bd2c76f502da347abc84ce31411032ef1d59c7b9f6'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v323_effective_scope_formation'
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
cid='f9006f71fe38f87a7dc673194a7e705c7350af71bd740fb4bfa969ede3c25aa4'
z,zh=p(T,'id=?',(cid,));s=z['slots'][5]
assert zh=='e9a50647c5fdccda5f7d2fce4cc770c40b1a2a94453fed0cdab199cebc4c9d67'
r,rh=p('stage643_v287_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,5))
assert rh=='373e46362b1243f8b4363c0e96480c14a08fa66a7c54d8f5ce390d0d0d49e27d'
row=base(cid,5,s['source'],s['glosses'],zh,'absolute state\tnoun',rh)
m='stage643:model:solu:en:latin-pivot:absolutus';a='et11:membership:10826'
assert r['proposed_model']==m and r['reference']==row['reference']
for tab,condition,keys,h0 in r['locks']:
    assert p(tab,condition,keys)[1]==h0
    if tab not in (T,'model','membership'): row['locks'].append(lock(tab,condition,keys))
row['locks'].append(lock('stage643_v287_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,5)))
st,sth=p(T,'id=?',('d4fb0f7f97de78ce68d87bdc2b3679ab06eae68ee12db662e16a29ca4915bab2',))
assert st['family']!='et11:family:solu' and st['slots'][5]['source']==s['source'] and st['slots'][5]['status']=='prior_exact_scope_hold'
row['locks'].append(lock(T,'id=?',('d4fb0f7f97de78ce68d87bdc2b3679ab06eae68ee12db662e16a29ca4915bab2',)))
positive(row,dict(
    prior_bounded_overlay_SHA=rh,
    retained_donor_route='previously documented absolute + state, absolute through the exact owner-authorized absolutus model only',
    original_component='absolute in its unconditioned/unmarked contrast, not the separate STATE root slot',
    direct_evidence=[
      {'source':'https://llacan.cnrs.fr/pers/mettouchi/pub/stuf-Absolute-Annexed-2014-00051.pdf#page=5','locus':'Mettouchi 2014 p51 §3.2',
        'test':'The term absolute state itself and citation form are explicit; the study distinguishes each documented use.'},
      {'source':'https://ndl.ethernet.edu.et/bitstream/123456789/8087/1/151.pdf.pdf#page=555','locus':'Afroasiatic Languages, comparative case section',
        'test':'The authors explicitly call the free state the absolute state; topicalized pre-verbal nominals, equative predicate and object are each attested while Northern, Tuareg and other distinctions remain.'},
      {'source':'https://onlinelibrary.wiley.com/doi/abs/10.1111/stul.12217','locus':'Introduction and original Kabyle data',
        'test':'For major studied Berber varieties ordinary VSO and topicalized-subject SVO are distinguished.'},
      {'source':'https://www.benjamins.com/catalog/tsl.91.08met','locus':'Mettouchi and Fleisch, Taqbaylit and Tashelhit',
        'test':'Authors independently document variation and challenge strict VSO. Thus default is not an all-variety claim.'},
      {'source':'https://benjamins.com/catalog/cilt.339.02sat','locus':'Satzinger comparative alignment study',
        'test':'Berber nominative-absolutive is compared with, not equated to, ergative-absolutive alignment.'}],
    gloss_limit='Whole archive usage in state-distinguishing Berber varieties; not universality across Berber, not that every subject is unmarked, not that Berber is ergative, and no analogy transfer into other senses.'),
    m,a,'379c44d5e7cd3bb060532519e28e5301647fa48c4b921b849317cc74123160dd','457312909d5521840ff993abbde213f1c22fe0c1bf167d63327650d810e64598')
assert len(out)==1
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':105,'de':34}
print(json.dumps(dict(exact_count=1,scope_overlays=out,canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':104,'de':34},
 dependencies=replay('dependencies.py',V),en_holds=[],de_holds=[],
 archived_roles=replay('archived_role_triage.py',V)),ensure_ascii=False,sort_keys=True,indent=2))
