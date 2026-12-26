"""D427. Inspect the reference structure, or construct a scoped candidate page without promoting it."""
import sys,sqlite3,json
from chains import ro,candidate
def reviewed(db,f,l,target,scope=None):
 d=ro(db);d.row_factory=sqlite3.Row
 def rows(q,*a):return [dict(x) for x in d.execute(q,a)]
 hit=rows("select * from national_reading_set where family=? and language=? and target=?",f,l,target)
 primary=rows("select id,word,lexeme,sense,kind,is_primary,word_pos,confirmed_full_scopes from family_readings where family=? and language=? and target=? and kind='primary' order by id",f,l,target) if d.execute("select 1 from sqlite_master where name='family_readings'").fetchone() else []
 members=rows('select * from national_reading_member where family=? and language=? and target=? order by id',f,l,target) if hit else []
 notes=rows('select * from source_independence_note where family=? and language=?',f,l) if hit else []
 scoped=rows("select * from derivative_proof_not_new_model_binding where family=? and l=? and target=? order by role,ref,sense",f,l,target)
 cand=(rows("select p.* from family_primary_candidates p join family f on p.family=f.id where p.family=? and p.language=? and f.target=? order by p.word,p.id",f,l,target) if d.execute("select 1 from sqlite_master where name='family_primary_candidates'").fetchone() else [])
 traces=(rows("select t.member,t.role,t.source,t.locator from step1_reading_trace t join entry e on t.member=e.id join model m on m.id=e.model join family f on f.id=m.family where m.family=? and m.language=? and f.target=? order by t.member,t.role,t.locator",f,l,target) if d.execute("select 1 from sqlite_master where name='step1_reading_trace'").fetchone() else [])
 excluded=bool(scope and rows("select 1 from current_national_v2 v join family f on f.id=v.family where v.family=? and v.language=? and f.target=? and v.scope=?",f,l,target,scope))
 return dict(selected_scope=scope,action='exclude_associative_search_for_this_exact_primary_scope' if excluded else 'admit_associative_search_only',excluded_means_no_deletion=True,unconfirmed_primary_candidates=cand,step1_reading_provenance=traces,declared_set=hit,members=members,primary=primary,derivative_readings_separate_from_model_binding=scoped,nonindependent_evidence=notes,all_counts_are_not_associativity_scores=True)
if __name__=='__main__':
 cmd,*a=sys.argv[1:]
 if cmd=='reviewed':out=reviewed(*a)
 elif cmd=='candidate':
  out=candidate(*a[:4],*(int(x) for x in a[4:]))
  for r in out['rows']:
   # A searchable address is not a protected entry.id nor a qualified D423 model.
   r.update(model=None,lexeme=None,first_component=None,chain=None)
 else:raise ValueError('reviewed|candidate')
 print(json.dumps(out,ensure_ascii=False))
