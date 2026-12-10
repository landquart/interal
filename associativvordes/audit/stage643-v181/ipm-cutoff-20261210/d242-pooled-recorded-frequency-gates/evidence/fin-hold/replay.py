"""Read-only FIN exact documentary routing and D182 policy gap."""
import hashlib,json,math,sqlite3,sys
from pathlib import Path
src,prior,bnc,other,approved,dictpath=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
def J(p):return json.loads(p.read_bytes())
assert sha(src)=='b3d55e6c72548c8e49c4fcc035aaf54c1970a59d5a1152deb4c08672d90421b0'
assert sha(approved)=='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
c.execute('pragma query_only=ON')
def p(t,q,arg):
 r,=c.execute('select payload from '+t+' where '+q,arg)
 return Jstr(r[0]),H(r[0])
Jstr=json.loads
FIN='stage643:model:fin:en:latin-pivot:definitio'; DE='stage643:model:fin:en:prefix:limit:de'; IV='stage643:model:fin:en:latin-pivot:definitivus'
k,=[m for m in J(prior)['models'] if m['model']==FIN]
f=k['F_lower']
scans=J(bnc)|J(other)
assert scans['definitionless']=={} and scans['definabilit']=={'indefinability':2} and scans['definement']=={} and scans['definitiveness']=={'definitiveness':3}
hits=[[i,w,v] for i,d in J(approved).items() for w,v in d.items() if 'definitionless' in w.casefold().replace('-','')]
assert not hits
dicts=J(dictpath)
spec={'definability\tnoun':(DE,DE,4208,'From define + -ability.',1),'definement\tnoun':(DE,DE,4208,'From define + -ment.',2),'definitiveness\tnoun':(None,IV,4215,'From definitive + -ness.',1),'definitionless\tadj':(None,None,4209,'From definition + -less.',2)}
assert {r[1] for r in k['all_exact_archive_edges'] if r[0]=='external' and r[-1]>=f}==set(spec)
details={}
for ref,(v181,route,ancestor,edge,n) in spec.items():
 row,=c.execute("select id,payload from stage643_v181_reconciled_census where json_extract(payload,'$.reference')=?",(ref,))
 oid,raw=row
 d=Jstr(raw); assert d['v181_whole_typed_model']==v181 and len(d['slots'])==n and not d['supplementary_slots']
 for ix,s in enumerate(d['slots']):
  s0=s['source'];h,=[x for x in dicts if x['line']==s0[1] and x['sha256']==s0[3] and x['pos']==ref.split('\t')[-1] and x['word']==ref.split('\t')[0]]
  assert s0[2]==ix and s0[4]==h['senses'][ix]['id'] and edge in h['etymology_text']
 mid=f'et11:membership:{ancestor}'; expected=route or FIN
 assert c.execute('select model_id from binding where membership_id=?',(mid,)).fetchall()==[(expected,)]
 details[ref]=dict(census_id=oid,census_sha256=H(raw),ancestor_membership=mid,ancestor_live_model=expected,positive_formation=edge,
  recorded_alternate_model_scope=route,route_for_ranking_only=bool(route),authenticated_slots=[s['source'] for s in d['slots']],
  admission_or_other_reading_changed=False,archived_F_upper=[r[-1] for r in k['all_exact_archive_edges'] if r[1]==ref][0])
assert not c.execute("select id from ipm_lexeme where language='en' and lower(word) in ('definitionless','definition-less')").fetchall()
h,=[x for x in dicts if x['word']=='definitionless']
assert h['forms'] is None and all('not-comparable' in s['tags'] for s in h['senses'])
projections=[]
for z in k['projection_rows']:
 t=z['rank_table']
 R,Rsha=p(t,'model=?',(FIN,)); Q,Qsha=p('stage643_current_recorded_pool','rank_table=? and model=?',(t,FIN))
 assert Rsha==z['rank_sha256'] and Qsha==z['pool_sha256'] and Q['representative_F_lower']==f and Q['status']=='coverage_recheck_required' and not Q['coverage_complete'] and not Q['global_certified']
 for a,pins in k['archived_layers'].items():
  _,ph=p(a,'rank_table=? and model=?',(t,DE));assert ph==pins[t]
 A,Asha=p('stage643_original_cap_model_disposition','rank_table=? and model=?',(t,DE))
 q,=[r for r in A['external_blocker_source_intervals'] if r['candidate']=='definitionless\tadj']
 assert q['F_upper']==66.66666666666667 and sorted(q['nonpoint_sources'].values(),key=str).count([0,None])==2
 projections.append(dict(table=t,rank_sha256=Rsha,pool_sha256=Qsha,old_archive_sha256=Asha,old_definitionless_intervals=q,retained_F_lower=f))
ceiling=math.expm1((3*f-100)*math.log(301)/100)
print(json.dumps(dict(schema='interal-fin-d241-recorded-route-policy-hold/1',DB_writes=0,proposed_rank_changes=0,global_certified=False,coverage_complete=False,
 model=FIN,projections=projections,documented_upper_archive=details,frequency=dict(no_approved_normalized_definitionless_matches=hits,raw_envelope=scans['definitionless'],source_IPM_unchanged=True,necessary_single_BNC_IPM_upper_strictly_less_than_with_unknown_web=ceiling,denominator=95796123),D182=dict(unimorph_blob='25e25f5eb3d7f9c8bb706a3f5ab6d5fa89cd7dec',wikiforms_blob='2345a4f4eec7ea69722d2441bd17c57e6664f3e7',
  canonical_frequency_scope=False,has_explicit_english_adj_comparative_and_superlative=False,non_comparability_exception_exists_in_replayed_d182=False,
  exact_frozen_heading_not_comparable=True,proof_inherited=False,disposition='Keep the old BNC and F upper unchanged. The source census yields an absence for normalized recorded strings, not a D182-certified lemma/sense allocation.')),ensure_ascii=False,sort_keys=True,indent=2))
