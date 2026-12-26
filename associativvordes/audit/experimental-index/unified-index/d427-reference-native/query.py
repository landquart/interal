"""D427. Inspect the reference structure, or construct a scoped candidate page without promoting it."""
import sys,sqlite3,json
from chains import ro,candidate
def reviewed(db,f,l,target):
 d=ro(db);d.row_factory=sqlite3.Row
 def rows(q,*a):return [dict(x) for x in d.execute(q,a)]
 hit=rows("select * from national_reading_set where family=? and language=? and target=?",f,l,target)
 primary=rows("select id,word,lexeme,sense,kind,is_primary,word_pos,confirmed_full_scopes from family_readings where family=? and language=? and target=? and kind='primary' order by id",f,l,target) if d.execute("select 1 from sqlite_master where name='family_readings'").fetchone() else []
 members=rows('select * from national_reading_member where family=? and language=? and target=? order by id',f,l,target) if hit else []
 notes=rows('select * from source_independence_note where family=? and language=?',f,l) if hit else []
 scoped=rows("select * from derivative_proof_not_new_model_binding where family=? and l=? and target=? order by role,ref,sense",f,l,target)
 return dict(declared_set=hit,members=members,primary=primary,derivative_readings_separate_from_model_binding=scoped,nonindependent_evidence=notes,all_counts_are_not_associativity_scores=True)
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
