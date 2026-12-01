import assert from "node:assert/strict";
import { readFileSync,writeFileSync } from "node:fs";
import { createMembershipEngine,STATUS,scopeKey,INDEX_POLICY_20261202 } from "../semantic-stage-4.6/engine.mjs";
const input=JSON.parse(readFileSync(process.argv[2],"utf8"));
const all=["working","frequencyPending","excluded","deferred"].flatMap(bucket=>input[bucket].map(row=>({row,bucket})));
assert.equal(all.length,151);
assert.equal(new Set(all.map(({row})=>scopeKey(row.scope))).size,151);
const stats={},rows=[];
for(const {row,bucket} of all){
 const make=membershipPolicy=>createMembershipEngine({identityLookup:()=>row.identity,correspondenceLookup:()=>row.correspondence,semanticGraph:{query:()=>row.semantic??{status:"unresolved",evidence:[]}},frequencyLookup:()=>row.frequency?.verifier==="stage4.7"?row.frequency:undefined,membershipPolicy});
 const prior=make("stage46-legacy").evaluate(row.scope),next=make(INDEX_POLICY_20261202).evaluate(row.scope);
 const old=prior.linguisticStatus===STATUS.admissible?"eligible":prior.status===STATUS.negative?"excluded":"unresolved";
 const cur=next.linguisticStatus===STATUS.admissible?"eligible":next.status===STATUS.negative?"excluded":"unresolved";
 if(prior.reasons.includes("documented_correspondence_exclusion"))assert.equal(cur,"excluded");
 if(old==="eligible")assert.equal(cur,"eligible");
 if(old!==cur)assert.ok(next.gates?.historicalMorphology&&next.gates?.nonDeformed&&next.gates?.sense);
 stats[old+" -> "+cur]=(stats[old+" -> "+cur]??0)+1;
 rows.push({id:scopeKey(row.scope),bucket,lemma:row.scope.lemma,element:row.scope.elementId,language:row.scope.language,previous:old,current:cur,archivedStatus:row.status,priorReplayStatus:prior.status,newReplayStatus:next.status,previousReasons:prior.reasons,newReasons:next.reasons,semantic:row.semantic?.status??null,changed:old!==cur});
}
const changed=rows.filter(x=>x.changed);
const receipt={schema:"stage64-policy-replay/1",policy:INDEX_POLICY_20261202,records:rows.length,transitions:stats,changes:changed,archivedVsLegacyStatusDifferences:rows.filter(x=>x.archivedStatus!==x.priorReplayStatus).length,newCanonicalMemberships:0,productionChanged:false,independentMetrics:false,scope:"replay of archived documented inputs; no reassignment of owner decisions, heads or frequencies"};
writeFileSync(process.argv[3],JSON.stringify({receipt,rows},null,2)+"\n");
console.log("POLICY_REPLAY "+JSON.stringify(receipt));
