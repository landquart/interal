"""One exact prior comparison is structurally ineligible, not zero frequency."""
import hashlib,json,sqlite3,subprocess,sys
from pathlib import Path
p=Path(__file__).parent/'evidence'; dbfile,apps=map(Path,sys.argv[1:])
db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def get(t,w,args,pin=None):
 a,=db.execute('select payload from '+t+' where '+w,args).fetchone()
 h=hashlib.sha256(a.encode()).hexdigest()
 if pin:assert h==pin,(t,w,args,pin,h)
 return json.loads(a),[t,w,list(args),h]
a=json.loads(subprocess.check_output([sys.executable,str(p/'procure.py'),str(dbfile),str(p/'native.json.gz'),str(p/'bnc-split.json.gz'),str(p/'uk-split.json.gz'),str(apps)]))
assert a['no_database_writes'] and not a['rows'] and len(a['holds'])==len(a['conditional_structure_only'])==2
m='stage643:model:cur:en:prefix:forward:pro';Q='stage643_current_recorded_pool';V='stage643_v181_reconciled_census'
t0='stage643_v34_exact_deformation_rank_guard'
core,cl=get('membership','id=?',('et11:membership:3331',),'61c8c92c207229ac6ba69e48dd8b566cecab603a70641c2fa786eef4fdabf602')
assert core['documented_model']==m and core['word']=='procure' and core['documented_first_component']=='pro-' and core['authority']=='exact_confirmed_archive_scope'
assert db.execute("select model_id from binding where membership_id='et11:membership:3331'").fetchone()==(m,)
assert not db.execute("select m.id from membership m join lexical_identity l on l.id=m.lexeme_id where m.family='et11:family:cur' and m.language='en' and lower(l.word)='proxy'").fetchall()
assert not db.execute("select id from "+V+" where json_extract(payload,'$.language')='en' and json_extract(payload,'$.family')='et11:family:cur' and (json_extract(payload,'$.reference')='proxy' or json_extract(payload,'$.reference') LIKE 'proxy'||char(9)||'%')").fetchall()
R=[]
for x,y in zip(a['conditional_structure_only'],a['holds'],strict=True):
 t=x['rank_table'];assert t==y['rank_table'] and x['model']==y['model']==m
 z,zl=get(Q,'rank_table=? AND model=?',(t,m),x['live_q_sha256'])
 assert z['recorded_competitors']==x['full_recorded_roster']==y['full_recorded_roster']
 assert z['unbounded_or_overlapping_recorded_competitors']==z['recorded_competitors']
 past,pl=get(t0,'rank_table=? AND model=?',(t,'stage643:model:anim:en:-ation:process'))
 assert ['external','suitmation',66.66666666666667,66.66666666666667] in past['exact_removed_comparison_rows']
 ll=[cl,pl]
 for k,h in sorted(x['archived'].items()):ll.append(get(k,'rank_table=? AND model=?',(t,m),h)[1])
 for ref,k in sorted(x['sources'].items()):
  if 'census_sha256' in k:
   ll.append(get(V,"json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')='et11:family:cur' AND json_extract(payload,'$.reference')=?",(ref,),k['census_sha256'])[1])
 r=x['guard']; assert r['exact_ref']=='proxy' and r['receipt_keeps_edge']
 assert [row['line'] for row in r['all_checked_pos_and_senses']]==[45264,45265,45266,45267]
 assert [row['pos'] for row in r['all_checked_pos_and_senses']]==['adj','noun','verb','noun']
 edge,=[e for e in z['recorded_competitors'] if e[1]=='proxy']
 assert edge[-1]==y['maximum_possible_F']==29.482798411722143 and edge[-1]>x['F_lower']
 new=[e[:3]+[x['sources'][e[1]]['effective_F_without_structural_guard']] for e in z['recorded_competitors'] if e!=edge]
 mx=max(e[-1] for e in new);assert mx==x['maximum_possible_F']<x['F_lower']
 guard={'original_edge_preserved':edge,'original_F_upper_not_a_zero':edge[-1],'exact_experimental_comparison_only':True,'membership_or_lexeme_removed':False,
        'methodology':'29 November, §§503–509: root-supporting consonants or their distinguishable reflexes must remain; significantly lost structure is not an allowed vowel change.',
        'pinned_owner_method_document_sha256':'b782d8a69c2da4e6f763ba15e02a619f2cf11d54b1e22d1265a48e277ed842ea',
        'recorded_scope_proof':'Whole bare article inventory. In the linked senses, the documented remainder has a /k/ inside /ks/ but no distinguishable reflex of the root /r/. The initial /r/ belongs to the independently documented pro- prefix. The remaining head comes from a distinct proximity clipping. The original source intervals and dictionary senses are neither reinterpreted nor transferred.',
        'underlying_exact_guard_evidence':r}
 R.append(dict(rank_table=t,model=m,winner=x['winner'],F=x['F'],live_rank_sha256=x['live_rank_sha256'],live_q_sha256=x['live_q_sha256'],live_edges=x['full_recorded_roster'],held_edges=z['unbounded_or_overlapping_recorded_competitors'],new_edges=new,maximum_possible_F=mx,archive_locks=ll,recorded_only=True,coverage_complete=False,global_certified=False,structural_rank_only_guard=guard,proof={'comparisons_original_and_conservative':x['sources'],'without_structural_guard_F_upper':edge[-1],'source_points_written':False}))
print(json.dumps(dict(records=R,recorded_only=True),ensure_ascii=False,sort_keys=True,indent=2))
