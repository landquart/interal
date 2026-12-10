"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='f8c29c42088eede87774af50cd7473e068200ffbfa89d34c163abd5c6d210354'
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v312_effective_scope_formation'
pref='stage643:model:ver:en:latin-pivot:'
A,B=[pref+x for x in ('verax','uerax')]
T='stage643_owner_postroot_batch_model_split_history'
ua=[]
marks={A,B,'et11:membership:12419','et11:membership:12420','et11:membership:12425','verax','uerax','veracious','veracity'}
def mentions(x):
 if isinstance(x,str):return x in marks
 if isinstance(x,list):return any(map(mentions,x))
 if isinstance(x,dict):return any(map(mentions,x)) or any(map(mentions,x.values()))
 return False
for rv,l,payload in q.execute('select * from '+T+' order by revision,legacy_model'):
 if mentions(l) or mentions(json.loads(payload)):ua.append(dict(revision=rv,model=l,sha=h(payload)))
assert ua==[],ua
models={}
for m in (A,B):
 p,=q.execute('select payload from model where id=?',(m,)).fetchone()
 models[m]={'SHA':h(p),'payload_before':json.loads(p)}
M=[]
for ix,expected in [(12419,A),(12420,B)]:
 k=f'et11:membership:{ix}'
 payload,=q.execute('select payload from membership where id=?',(k,)).fetchone()
 p=json.loads(payload)
 b,=q.execute('select model_id,F_lower,F_upper,typed_frequency from binding where membership_id=?',(k,)).fetchall()
 assert p['documented_model']==b[0]==expected and b[3]==1
 M.append(dict(scope=k,scope_sha=h(payload),word=p['word'],gloss=p['gloss'],sense=p['sense'],lexeme=p['lexeme'],old_model=p['old_model'],model=expected,typed_F=list(b[1:3])))
assert M[0]['old_model']==M[1]['old_model']
assert q.execute('select 1 from membership where id=?',('et11:membership:12425',)).fetchone() is None
r={}
for t in ('stage643_model_rank','stage643_working_rank'):
 (a,),=q.execute('select payload from '+t+' where model in (?,?)',(A,B)).fetchall()
 (b,),=q.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,A)).fetchall()
 assert q.execute('select 1 from stage643_current_recorded_pool where rank_table=? and model=?',(t,B)).fetchone() is None
 j=json.loads(b); assert not j['global_certified'] and not j['coverage_complete']
 assert j['possible_documented_representatives']==[m['lexeme'] for m in M]
 assert len(j['recorded_competitors'])==3 and j['recorded_competitors']==j['unbounded_or_overlapping_recorded_competitors']
 assert not j['strict_recorded_representative'] and not j['documented_representative']
 outcomes=[]
 ext=max(min(e[-2:]) for e in j['recorded_competitors'])
 for i,m in enumerate(M):
  hard=m['typed_F'][0]>max(ext,M[1-i]['typed_F'][1])
  outcomes.append(dict(candidate=m['lexeme'],typed_F=m['typed_F'],documented_opponent_max=M[1-i]['typed_F'][1],archived_opponent_max=ext,strictly_dominates=hard))
 assert not any(x['strictly_dominates'] for x in outcomes)
 r[t]={'live_rank_SHA':h(a),'current_recorded_pool_SHA':h(b),'outcomes':outcomes,'archived_coverage_complete':False,'recorded_competitors':j['recorded_competitors']}
urls=['https://ahdictionary.com/word/search.html?q=veracity','https://ahdictionary.com/word/search.html?q=veracious','https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n50496/','https://upload.wikimedia.org/wikipedia/commons/d/dd/Allen_and_Greenough%27s_New_Latin_grammar_for_schools_and_colleges%2C_founded_on_comparative_grammar%3B_%28IA_allengreenoughsn00alleiala%29.pdf#page=19','https://1828.mshaffer.com/d/word/veracity']
print(json.dumps(dict(parent_logical_SHA=pin,owner_history_exact_matches=ua,old_model_equal=True,exact_orthographic_alias=dict(alias=B,rank_preferred_key=A,normalized_donor='vērāx (uērāx in consonantal-u orthography)',first_formative='-ax',no_generic_u_v_fold=True,prove_note='AHD gives English veracity via medieval Latin veracitas from vērāx; veracious from identical vērāx. Lewis & Short Latin n50496 derives this adjective from vērus; original Allen and Greenough describes v as consonantal u. The English noun and adjective remain distinct lexemes and senses with the same first relative event, no clipping or equality of modern words claimed.',primary_locators=urls),source_model_receipts=models,raw_memberships=M,projections=r,alias_dedup_only=True,rank_recalculation_needed=False,strict_or_global_representative_promoted=False,do_not_delete_ids=True,source_frequencies_unchanged=True,do_not_claim_other_model_aliases=True),sort_keys=True,ensure_ascii=False,indent=2))
