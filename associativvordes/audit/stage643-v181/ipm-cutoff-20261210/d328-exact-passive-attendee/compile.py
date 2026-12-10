"""Exact nominal derivative of the independently attested passive recipient reading."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v326_national_formation_scope_overlay'})=='344f48f5620f00fc6b52d0dd48ded4646a9efc58b2a47ae3605bebadc5e4df41'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
T='stage643_v181_reconciled_census'; V='stage643_v326_effective_scope_formation'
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
cid='847445763b55adf267a3f0db5dea0071542db636da581c70720d9f4d0719a751'
z,zh=p(T,'id=?',(cid,));s=z['slots'][1]
assert zh=='9533ce5d277ceb096c82b06aa92cdf2719c7d48d5538cd3e3d8a7fe04cfa3a57'
r,rh=p('stage643_v296_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,0))
assert rh=='087b44e40e785aa3c2c89789f57ba967a0a79978ee3ef0409a7ae17345b9640d'
n=json.loads((e/'attend-native.json').read_bytes());parts=n['articles']; donor=parts['7402'];article=parts['150152']
assert n['source_sha256']==s['source'][0]
assert [article['source_line'],article['source_sha256'],article['senses'][1]['id']]==[s['source'][1],s['source'][3],s['source'][4]]
assert article['senses'][1]['glosses']==s['glosses'] and article['etymology'].splitlines()[-1]=='From attend + -ee.'
assert 'to help or serve (someone), attend upon' in donor['etymology'].splitlines()[-1]
assert 'Latin attendere, adtendere' in donor['etymology'].splitlines()[-1]
refs=[(donor['source_line'],k,donor['source_sha256'],donor['senses'][k]['id'],donor['senses'][k]['glosses'][1]) for k in (0,1,5)]
assert refs[1][-1].startswith('To wait on (someone') and refs[2][-1]=='To look after (someone or something); to tend.'
row=base(cid,1,s['source'],['A person who is attended.'],zh,'attendee\tnoun')
m='stage643:model:tend:en:prefix:direction:ad';a='et11:membership:11852'
assert r['proposed_model']==m and r['reference']==row['reference']
assert c.execute(f'SELECT exact_whole_slot_model,exact_whole_slot_status FROM {V} WHERE census_id=? AND source_slot=0',(cid,)).fetchone()==(m,'documented_formation_admission_separate')
row['locks'].append(lock('stage643_v296_national_formation_scope_overlay','census_id=? AND source_slot=?',(cid,0)))
for t,eq in r['proof']['current_rank_receipts'].items():
    j,h=p('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m))
    assert h==eq['pool_SHA']
    assert [v for v in j['recorded_competitors'] if v[1]==row['reference']]==eq['current_same_spelling_edges']
    row['locks'].append(lock('stage643_current_recorded_pool','rank_table=? AND model=?',(t,m)))
positive(row,dict(
    documented_native_first_route='Latin ad- + tendere, Old French atendre, English attend in the transitive serving/waiting-on branch, native recipient -ee.',
    exact_source_attend_readings=refs,
    exact_scope_links=[
      {'source':'https://czasopisma.uni.lodz.pl/research/article/download/8196/8126/21094#page=24',
       'locator':'Luis González, Research in Language 5 (2007), DOI 10.2478/v10015-007-0002-6, pp.74–75',
       'support':'Original morphological research explicitly distinguishes an event-goer and a second lexical sense, the person helped by a clerk; analyzes the latter as the attended human recipient with -ee.'},
      {'source':'https://wehd.com/6/Attend_v.html','locator':'Murray New English Dictionary, shared French/Latin history, service and medical senses',
       'support':'Independent historical dictionary recovers the service/help branch of the same attend verb, not a homographic noun or a direct borrowing of a separately formed Latin noun.'}],
    boundary='One frozen passive recipient noun reading. The prior event-attendee slot and model entry are unchanged, and the head-level frequency and external edge are not copied as separate sense frequencies.',
    old_rank_comparator_preserved=True),
    m,a,'93f822f03df41ddc84d77633e8a536ca6be17242e6202615e697efe27d49263c','af6e084b60a4e873ce661405676eefc15ddb222c0cc0aea7e6ebe6335003ab9b')
assert len(out)==1
sim='267d32a7bf0940fd562b82f4235a50b39119a2f54553af5864f02ddd79bd6910'
sm,sh=p(T,'id=?',(sim,))
assert sh=='8c4af86306b5238082bee581bb927ca1cfe28f689f2d0983a250aa831f36b849'
assert sm['reference']=='assimilative\tadj' and sm['slots'][0]['source'][1:3]==[245244,0]
assert c.execute(f'SELECT exact_whole_slot_model,exact_whole_slot_status FROM {V} WHERE census_id=? AND source_slot=0',(sim,)).fetchone()==(None,'undecided')
sim_models=[x[0] for x in c.execute("SELECT id FROM model WHERE family='et11:family:simil' AND language='en' ORDER BY id")]
assert sim_models==['stage643:model:simil:en:latin-pivot:'+w for w in ('assimilatio','fac-simile','similaris','similitudo','simulo')]
assim_hold=dict(census_id=sim,census_sha=sh,source_scope=sm['slots'][0]['source'],model_assigned=False,
  primary_sources=[
    {'url':'https://upload.wikimedia.org/wikipedia/commons/a/ab/Regimen_sanitatis_%28IA_regimensanitatis1500arna%29.pdf#page=104','locator':'Latin incunable p104, virtutis assimilative','support':'Inflected feminine genitive assimilativae describes physiological assimilation, not an adverb or the grammatical comparison example.'},
    {'url':'https://histolf.ulb.be/index.php/textes/16-fragments?start=50','locator':'1514 French Regimen, folios 51–100, matching forte vertu assimilative passage','support':'Same commentary is rendered in pre-existing French with the cognate adjective in the exact same clause.'},
    {'url':'https://github.com/textcreationpartnership/A11336/blob/master/A11336.xml#L2467-L2471','locator':'Paynell 1528, British Library copy, STC 21596 / ESTC S104705, image 4944:97','support':'Original exact earliest English adjective in the corresponding clause. Title and TEI identify an English translation from Latin.'},
    {'url':'https://www.cnrtl.fr/etymologie/assimilatif','locator':'TLFi historical French derivation',
     'support':'Gives French assimilation plus -if rather than requiring borrowing from the Late Latin grammar attestation. The newly aligned medical use demonstrates pre-English physiological use in Medieval Latin without refuting possible French native derivation.'}],
  active_models=sim_models,result='Direct Latin source text and an available French joined adjective are both supported. Do not select one solely from the wording or transfer to a single registered simil model.')

q=replay('prioritize.py',V)
assert q['exact_unresolved_scope_counts']=={'en':104,'de':33}
print(json.dumps(dict(exact_count=1,scope_overlays=out,canonical_changes=False,
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after={'en':103,'de':33},
 dependencies=replay('dependencies.py',V),en_holds=[assim_hold],de_holds=[],
 archived_roles=replay('archived_role_triage.py',V)),ensure_ascii=False,sort_keys=True,indent=2))
