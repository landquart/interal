"""Measure ranked search impact of inherited/grammatical scope diagnostics without changing the catalog."""
import gzip,json,re,sys,tempfile
from pathlib import Path
from rank_closeout_frequency import compute,rows,dump,digest
db,freq,out=map(Path,sys.argv[1:]); here=Path(__file__).parent; root=here.parent
q=db/'remaining.jsonl.gz'
baseline=json.loads((db/'rank/receipt.json').read_text())
assert baseline['inputs']['index']==digest(db/'index.sqlite')
assert baseline['inputs']['queue']==digest(q)
manifest=(root/'replay_stage643_closeout.sh').read_text()
files=re.findall(r'--base-role "\$pack/([^"]+)"',manifest)
assert len(files)==len(set(files))
dx={r['scope']:r.get('documentary_role',r.get('diagnostic_role')) for f in files for r in rows(here/f)}
qrows=list(rows(q)); byid={r['id']:r for r in qrows}
work={r['scope']:r for r in rows(db/'plan/work.jsonl.gz')}
assert all(i in byid and work[i]['blocker']=='base_role_proven_model_gate_not_changed' and not byid[i]['protected']
           and byid[i]['authority']=='fixed_642_intake' for i in dx)
pbase=json.loads((here/'protected-aliases-1.json').read_text());oalias=list(rows(here/'exact-owner-archive-aliases.jsonl.gz'))
ma=json.loads((here/'reviewed-latin-model-aliases-1.json').read_text())
def unpack(x):
    if not isinstance(x,dict):return x
    for v in x.values():
        if isinstance(v,list):return v
    raise ValueError('alias payload')
docout=None
if 'documentary_outside' in baseline['inputs']:
    docout=db/'documentary-outside.jsonl.gz'
    assert digest(docout)==baseline['inputs']['documentary_outside']
docceil=None
if 'documentary_ceilings' in baseline['inputs']:
    docceil=here/'documentary-exact-spelling-ceilings.jsonl.gz'
    assert digest(docceil)==baseline['inputs']['documentary_ceilings']
extended=None
if 'extended_outside' in baseline['inputs']:
    extended=db/'extended-outside.jsonl.gz'
    assert digest(extended)==baseline['inputs']['extended_outside']
extended_ceil=None
if 'extended_ceilings' in baseline['inputs']:
    extended_ceil=db/'extended-ceilings.jsonl.gz'
    assert digest(extended_ceil)==baseline['inputs']['extended_ceilings']
inherited=None
already_gated=set(baseline.get('reviewed_inherited_base_non_derivative_scopes',[]))
if 'inherited_role_gate' in baseline['inputs']:
    inherited=here/'exact-inherited-role-methodology-review.json.gz'
    assert digest(inherited)==baseline['inputs']['inherited_role_gate']
orig={r['model']:r for r in rows(db/'rank/model-audit.jsonl.gz')}
sets={'only_documented_inherited_base_or_plain_participle':{i for i,r in dx.items() if r in (
       'inherited_base_no_lexical_first_formative','ordinary_grammatical_participle_no_lexical_first_formative','ordinary_grammatical_active_participle_no_lexical_first_formative','inherited_base_no_overt_lexical_first_formative')},
      'all_diagnostic_roles_including_lexicalized_uses':set(dx)}
stats={}
for label,keep in sets.items():
    keep=keep-already_gated
    with tempfile.TemporaryDirectory() as scratch:
        temp=Path(scratch)/'queue.jsonl.gz'
        dump(temp,[x for x in qrows if x['id'] not in keep])
        counts,r,_=compute(db/'index.sqlite',temp,freq,root/'cross-source-model-frontier-ranking.jsonl.gz',
                          protected_aliases=unpack(pbase),ordinary_aliases=oalias,model_aliases=unpack(ma),documentary_outside=docout,documentary_ceilings=docceil,extended_outside=extended,extended_ceilings=extended_ceil,inherited_gate=inherited)
    winners=[dict(model=x['model'],lexeme=x['admitted_finite_winner']) for x in r
             if x['admitted_finite_winner'] and not orig[x['model']]['admitted_finite_winner']]
    assert not any(x['global_certified'] for x in r)
    stats[label]={'hypothetically_ignored_scopes':len(keep),'counts':counts,'new_finite_admitted_leaders':winners}
d={'schema':'stage643-base-role-rank-sensitivity/1','hypothetical_only':True,'index_sha256':baseline['inputs']['index'],
   'unmodified_baseline_ranking_counts':baseline['counts'],'all_scenarios':stats,'membership_changes':0,'model_changes':0}
out.write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
