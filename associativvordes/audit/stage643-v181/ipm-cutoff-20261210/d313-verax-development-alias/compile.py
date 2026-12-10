"""Shared ST/TEND/VEN and German formative branches."""
import hashlib,json,sqlite3,sys,subprocess
from pathlib import Path
src=Path(sys.argv[1]);e=Path(__file__).parent/'evidence'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import logical_hash
# Artifacts generated on distinct SQLite builds need not have identical page layouts.
# Verify the full logical parent, not a local-only file fingerprint.
assert logical_hash(c, {'stage643_v312_national_formation_scope_overlay'})=='f8c29c42088eede87774af50cd7473e068200ffbfa89d34c163abd5c6d210354'
def p(t,w,args):
 x,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
 return json.loads(x),hashlib.sha256(x.encode()).hexdigest()
def lock(t,w,args):return [t,w,list(args),p(t,w,args)[1]]
def replay(loc,*args):return json.loads(subprocess.check_output([sys.executable,str(e/loc),str(src),*map(str,args)]))
source=replay('ver.py')
a=source['exact_orthographic_alias']['alias']; b=source['exact_orthographic_alias']['rank_preferred_key']
assert a=='stage643:model:ver:en:latin-pivot:uerax' and b=='stage643:model:ver:en:latin-pivot:verax'
assert source['old_model_equal'] and not source['owner_history_exact_matches'] and source['do_not_delete_ids']
assert not source['rank_recalculation_needed'] and not source['strict_or_global_representative_promoted']
for t in ('owner_model_resolution','stage643_owner_postroot_model_split','stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
 assert not c.execute('SELECT 1 FROM '+t+' WHERE instr(payload,?)>0 OR instr(payload,?)>0',(a,b)).fetchall()
p0,h0=p('direct_model_review','scope=?',('et11:membership:12425',))
assert p0['protected'] and p0['preferred_model']==b
assert not c.execute("SELECT id FROM membership WHERE id='et11:membership:12425'").fetchall()
counts=dict(c.execute("SELECT language,count(*) FROM model WHERE language IN ('en','de','ru') GROUP BY language"))
assert counts=={'de':613,'en':916,'ru':460}
q=replay('prioritize.py','stage643_v312_effective_scope_formation')
assert q['exact_unresolved_scope_counts']=={'en':108,'de':48}
r=dict(aliases=[dict(alias=a,canonical=b,relation='same_proven_root_relative_formative_exact_orthography',
    proof=source,protected_exact_review_SHA=h0,locks=[lock('model','id=?',(a,)),lock('model','id=?',(b,)),
     lock('membership','id=?',('et11:membership:12419',)),lock('membership','id=?',('et11:membership:12420',)),lock('direct_model_review','scope=?',('et11:membership:12425',))])],
 native_queue_before=q['exact_unresolved_scope_counts'],native_queue_after=q['exact_unresolved_scope_counts'],
 national_registry_key_counts=counts,national_effective_group_counts=dict(counts,en=915),
 rank_rows_recomputed=0,reasons=['Both existing comparison projections already use the preferred key and exactly the same two candidates with unresolved intervals.'],
 canonical_membership_changes=0,canonical_models_changed=0,frequency_changed=False,global_certified=False,production_changed=False)
print(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2))
