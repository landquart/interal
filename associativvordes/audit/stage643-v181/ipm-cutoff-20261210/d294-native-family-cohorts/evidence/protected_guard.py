import hashlib, json, sqlite3, sys
from pathlib import Path
KEY="et11:membership:1127"
LEX="et11:lexeme:1127"
MODEL="stage643:model:fac:en:latin-pivot:facticius"
AUDIT="7df401ae502a1b033bade3b3b6b8cfff6687d354d18ff46a878ca3c1ab3f6df4"
DB="immutable_parent_with_locked_owner_provenance"
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
p=Path(sys.argv[1]).resolve()
c=sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True)
def row(t,col,key):
  a=c.execute(f"select * from {t} where {col}=?",(key,)).fetchall()
  assert len(a)==1,(t,key,len(a))
  return a[0]
rows=c.execute("""select m.id from membership m left join binding b on m.id=b.membership_id
                  where m.language in ('en','de','ru') and b.membership_id is null order by m.id""").fetchall()
assert rows==[(KEY,)]
m=row('membership','id',KEY)
assert m[1:5]==(LEX,"et11:sense:1127","et11:family:fac","en")
s=json.loads(m[-1])
assert s['documented_model']==MODEL and s['base_status']=='derivative_working_only'
d=s['source']['dictionary']
assert (d['word'],d['pos'],d['line'],d['senses'][0]['glosses'])==('fetish','noun',168671,[s['gloss']])
assert s['source']['literal_or_reviewed_sense_slots']==[0]
_,r,protected=row('residual','id',KEY)
assert protected==1
_,model,b,q,n=row('suspended_experimental_binding','scope',KEY)
assert model==MODEL
_,j=row('stage643_owner_scope_reapplication','id',KEY)
jv=json.loads(j)
nv=json.loads(n)
assert nv==jv['note']
assert nv['reason']=='exact preexisting owner exclusion of correspondence'
assert nv['source_audit_sha256']==json.loads(r)['source_audit_sha256']==json.loads(q)['proof_sha256']==AUDIT
assert nv['automatic_reopening'] is False and nv['keep_archived_membership_and_frequency'] is True
assert nv['status']==json.loads(r)['status']=='protected_owner_exclusion_applied_to_experiment'
assert json.loads(b)==[KEY,MODEL,15.413293143840026,15.413293143840026,1]
assert row('binding','membership_id','et11:membership:1116')[1]==MODEL
assert [x[0] for x in c.execute('select membership_id from binding where model_id=? order by membership_id',(MODEL,))]==['et11:membership:1116']
rank={}
for t in ('stage643_model_rank','stage643_working_rank'):
  _,rr=row(t,'model',MODEL)
  pp=json.loads(rr)
  assert [i['lexeme'] for i in pp['documented_candidates']]==['et11:lexeme:1116']
  assert pp['documented_representative']=='et11:lexeme:1116' and pp['global_certified'] is False
  assert pp['strict_representative_within_documented_and_recorded_residual_pool'] is None
  rank[t]={'authoritative_payload_sha256':digest(rr),'current_recorded_pool_status':pp['current_recorded_pool_status'],
           'documented_candidate':pp['documented_candidates'][0],'remaining_exact_external_comparisons':pp['open_external_competitors']}
out={'checkpoint_sha256':DB,'exact_scope':KEY,'lexeme':LEX,'sense':m[2],'gloss':s['gloss'],
     'historical_model':MODEL,'documented_first_component':s['documented_first_component'],
     'historical_chain':s['source']['archive_formal_chain'],'historical_source':{i:d[i] for i in ('line','pos','raw_sha256','source_sha256')},
     'historical_suspended_F':json.loads(b)[2:4], 'archived_source_observation_count':c.execute('select count(*) from stage643_membership_ipm where scope=?',(KEY,)).fetchone()[0],
     'membership_sha256':digest(m[-1]),'exact_owner_journal_sha256':digest(j),'protected_residual_sha256':digest(r),
     'suspended_row_json_sha256':[digest(i) for i in (b,q,n)],'exact_owner_decision':nv,'current_ranks':rank,
     'eligible_for_working_binding_restoration':False,'count_as_ordinary_pending_national_binding':False,
     'classification':'preserve_archived_scope_only; no automatic reopening, no active binding, no model/rank/frequency mutation',
     'owner_audit_pointer_note':'SHA is recorded in prior exact decision provenance; no assertion that original audit bytes were recovered'}
assert out['archived_source_observation_count']==4
print(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2))
