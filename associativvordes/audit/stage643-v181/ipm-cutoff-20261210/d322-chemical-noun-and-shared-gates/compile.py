"""Exact nominal formation with parallel continuation gates."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v321_national_formation_scope_overlay'})=='35b528a38f36c75c106e8c02361ac4b2cf4bb969052093fe88989755e15fcde3'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v321_effective_scope_formation'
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
cid='816d521afb1c5e8eb5e68f09131014bd3eaf33ef51532ddc8443a7acc3078f4c'
z,zh=p(T,'id=?',(cid,));s,=z['slots']
assert zh=='d793c12a614bb390ef05666f285c3b74607b35a9f97cb28049f874faf0383201'
row=base(cid,0,s['source'],['The action of a chemoattractant'],zh,'chemoattraction\tnoun')
m='stage643:model:trah:en:latin-pivot:attractio'; a='et11:membership:12142'
cf=s['conditional_formation']; donor,=cf['anchors']
assert cf['model']==m and donor['scope']==a and donor['word']=='attraction'
assert cf['literal']['expansion'].endswith('From chemo- + attraction.')
assert cf['source_parent_glosses'][0]==['The tendency to attract.']
assert z['whole_typed_model'] is None
positive(row,dict(
    source_primary=[{'url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC2113049/',
       'locator':'1984, pp. 2204–2214, title and introduction distinguish attraction from taxis',
       'support':'Original research uses chemoattraction explicitly for attraction induced by an external chemical.'},
      {'url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC2064204/',
       'locator':'Introduction; authors explicitly define chemoattraction',
       'support':'Directed movement toward a chemical; the substance is independently termed a chemoattractant.'},
      {'url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC8217010/',
       'locator':'Results, Bioassay Reveals Chemical Mediated Attraction',
       'support':'Authors explicitly label chemical-mediated attraction as chemoattraction in the same context.'}],
    lexical_source=s['source'],literal_formation='chemo- + attraction',native_scope='chemical attractant causes attraction, not social/linguistic or count sense',
    first_donor_scope=cf['source_parent'][0],formation='Latin attractio > French attraction > English attraction > chemoattraction',
    first_formative='conserve existing attractio branch, including documented ad- and inherited -tio before native modification',
    prior_D241_conservative_comparison_preserved=True, exact_IPM_not_inferred=True),
    m,a,'a7bcedca83386d54809d2634f2807ce6d73e93196d650f5cc08f63e95ead1fa9','b0af30fb2f62423ab7fa27abd5f14f7c5fbccad99427636f7d5e824d8c039ec2')
assert len(out)==1
gate=json.loads((e/'source-holds.json').read_bytes())
for r in gate['sal']:
    ze,hh=p(T,'id=?',(r['census'],)); assert hh==r['census_SHA']
    si=ze['slots'][r['slot']]
    assert si['source']==r['source'] and si['glosses']==r['reading'] and si['status']=='undecided'
    assert c.execute(f'SELECT exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(r['census'],r['slot'])).fetchone()==(None,)
ta,th=p(T,'id=?',(gate['tangentiality']['census'],))
assert th==gate['tangentiality']['census_sha']
assert ta['slots'][0]['status']=='prior_exact_scope_hold' and ta['slots'][1]['status']=='undecided'
q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':106,'de':37}
print(json.dumps(dict(exact_count=1,scope_overlays=out,canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':105,'de':37},
 dependencies=replay('dependencies.py',V),en_holds=[gate['tangentiality']],de_holds=gate['sal'],
 archived_roles=replay('archived_role_triage.py',V)),ensure_ascii=False,sort_keys=True,indent=2))
