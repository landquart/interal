"""Compare frozen JavaScript selection with independent Decimal arithmetic on controls, not on test labels."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json,subprocess,sys

JS=r"""
import {pathToFileURL} from 'node:url';
import {join} from 'node:path';
const root=process.argv[1];
const url=x=>pathToFileURL(join(root,x));
const tx=await import(url('model-stage-4.8/selection-controls.mjs'));
const st=await import(url('experiments-stage-5.4/selection.mjs'));
const ff=await import(url('frequency-stage-4.7/scoring.mjs'));
let state=298765991;
function g(n){state=(Math.imul(state,1664525)+1013904223)>>>0;return state%n;}
const rows=[];
for(let x=0;x<256;x++){
 const models=[];
 for(let i=0;i<2+g(11);i++){
  const members=[];
  for(let j=0;j<1+g(4);j++){
   const f=g(101),fh=f+g(101-f),a=g(101),ah=a+g(101-a);
   members.push({scope:{familyId:'fixture:f',elementId:'fixture:e',language:'en',lemma:'fixture-'+i+'-'+j,
      lexemeId:'member:'+i+':'+j,senseId:'sense:'+i+':'+j,nationalForm:'fixture'},
      frequency:{interval:[f,fh]},association:{A:[a,ah]}});
  }
  models.push({id:'case:'+i,members});
 }
 const affix=x%2===0,complete=x%3===0;
 const a=st.rankBounded(models,{limit:5,completeInventory:complete,mode:'bounded',affix});
 const b=st.rankBounded(models,{limit:5,completeInventory:complete,mode:'exhaustive',affix});
 rows.push({models,a,b,affix,complete});
}
const affixTrace=[];
for(const probe of tx.selectionControls())if(probe.kind==='affix'){
 const target=probe.registry.samples[0].selection.map(x=>{
    const q=probe.rows.find(r=>r.scope.lemma===x.lemma)||probe.rows.find(r=>x.scope.includes(r.scope.lexemeId));
    return {scope:q.scope,modelId:x.modelId,workingMembership:true,membership:'confirmed',correspondence:'admissible',frequency:q.frequency};
 });
 affixTrace.push({target,actual:ff.affixSupport(tx.sources,target),sources:tx.sources});
}
process.stdout.write(JSON.stringify({rows,rootAffixFPoint:tx.oracleTrace(),affixTrace}));
"""
def run(w,repo):
    r=subprocess.run(["node","--input-type=module","-e",JS,str(repo.resolve())],capture_output=True)
    if r.returncode:raise RuntimeError(r.stderr.decode()[:1200])
    j=json.loads(r.stdout)
    sys.path.insert(0,str(repo/"evaluation-stage-3.3"))
    import reference as oracle
    done=Counter()
    for o in j["rows"]:
        expected={}
        for m in o["models"]:
            candidates=[{"id":str(i),"F":r["frequency"]["interval"],"membership":"confirmed"} for i,r in enumerate(m["members"])]
            ix=oracle.possible_representatives(candidates,complete=o["complete"])["possible"]
            v=[m["members"][int(i)] for i in ix]
            scores=[tuple(map(Decimal,r["frequency"]["interval"])) if o["affix"] else oracle.p_bounds(r["frequency"]["interval"],r["association"]["A"]) for r in v]
            expected[m["id"]]=(min(x[0] for x in scores),max(x[1] for x in scores))
        expected_top=sorted(i for i,x in expected.items() if sum(y[0]>x[1] for y in expected.values())<5)
        if o["a"]["possible"]!=expected_top or o["b"]["possible"]!=expected_top:
            raise ValueError("differing top-5 bounds under actual F→P implementation")
        for q in o["b"]["evaluated"]:
            if any(abs(Decimal(str(a))-b)>Decimal("1e-12") for a,b in zip(q["score"],expected[q["id"]])):
                raise ValueError("independent root P interval or affix F interval differs")
        if o["a"]["stopped"]:
            h=o["a"]["stopProof"]
            if not o["complete"] or not oracle.can_stop(remaining_complete=h["remaining_complete"],remaining_upper_F=h["remaining_upper_F"],retained_lower_P=h["retained_lower_P"]):
                raise ValueError("unsafe early pruning or unverified model completeness")
            done["valid_early_prunes"]+=1
        done["interval_control_scenarios"]+=1
    for a in j["rootAffixFPoint"]["top_model_controls"]:
        answer=oracle.top_models_point(a["candidates"],route=a["route"])
        if not oracle.valid_top_set(a["chosen"],answer):raise ValueError("wrong root/affix top logic")
        done["published_root_affix_fixture_sets"]+=1
    for r in j["affixTrace"]:
        conf={x["id"]:x["category"] for x in r["sources"]}
        s=[dict(lemma_id=x["scope"]["lexemeId"],model_id=x["modelId"],membership="confirmed",correspondence="admissible",
                observations={o["sourceId"]:dict(state="ambiguous",lo=o["ipm"][0],hi=o["ipm"][1]) for o in x["frequency"]["observations"]})
            for x in r["target"]]
        f=oracle.affix_frequency(conf,s)["F"]
        if any(abs(Decimal(str(a))-b)>Decimal("1e-12") for a,b in zip(r["actual"]["interval"],f)):
            raise ValueError("affix P/A ordering or source-first summing regression")
        done["aggregate_affix_original_source_order_controls"]+=1
    result=dict(verifications=dict(done),true_open_stage643_models_not_assigned_A_or_P=True,synthetic_and_existing_fixture_only=True,
                published_gold_test_not_used=True,production_changed=False,test_trace_sha256=sha256(json.dumps(j,sort_keys=True,separators=(",",":")).encode()).hexdigest())
    (w/"stage643-F-before-P-and-affix-control-receipt.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(result,flush=True)
from collections import Counter
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.repo)
