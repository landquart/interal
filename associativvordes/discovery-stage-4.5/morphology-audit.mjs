import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {buildPlans} from "./plan.mjs";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
const [sourcePath,formalPath,output]=process.argv.slice(2);
const db=new DatabaseSync(sourcePath,{readOnly:true}),formal=new DatabaseSync(formalPath,{readOnly:true});
const receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
assert.equal(receipt.schema,"interal-stage45-morphology-db/1");
assert.equal(receipt.inventory.length,23);assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTestUsed,false);
const {plans,reviewEvaluator}=buildPlans(),find=db.prepare("SELECT id FROM words WHERE language=? AND lemma=?");
const outgoing=db.prepare("SELECT r.*,w.lemma target_lemma,w.language target_language,o.raw_sha FROM relations r JOIN words w ON w.id=r.target_word JOIN occurrences o ON o.artifact=r.artifact AND o.physical=r.physical AND o.word_id=r.target_word WHERE r.source_word=? ORDER BY r.artifact,r.physical,r.slot");
const incoming=db.prepare("SELECT r.*,w.lemma target_lemma,w.language target_language,o.raw_sha FROM relations r JOIN words w ON w.id=r.source_word JOIN occurrences o ON o.artifact=r.artifact AND o.physical=r.physical AND o.word_id=r.source_word WHERE r.target_word=? ORDER BY r.artifact,r.physical,r.slot");
const has=formal.prepare("SELECT 1 FROM paths WHERE element=? AND word_id=? LIMIT 1");
const paths=[],unique=new Set(),newWords=new Set(),counts={},seeds=[];
for(const p of plans)for(const s of p.reviewedSeeds){
 const q=s.query;const d=reviewEvaluator(q);assert.equal(d.status,"confirmed");
 const w=find.get(q.language,q.lemma.normalize("NFC"));seeds.push({elementId:p.elementId,language:q.language,lemma:q.lemma,sourceWordId:w?.id??null,reviewedScope:q});
 if(!w)continue;
 for(const [stmt,orientation] of [[outgoing,"published_source_to_target"],[incoming,"reverse_lookup_only"]])for(const e of stmt.all(w.id)){
  if(!["direct_derivation","compounding","conversion","univerbisation","orthographic_variant"].includes(e.type))continue;
  const targetId=orientation==="published_source_to_target"?e.target_word:e.source_word;
  const target={elementId:p.elementId,language:e.target_language,lemma:e.target_lemma,wordId:targetId};
  const key=stable([p.elementId,targetId]);unique.add(key);if(!has.get(p.elementId,targetId))newWords.add(key);
  const a=receipt.inventory.find(x=>x.id===e.artifact);assert.ok(a);
  const locator={artifact:e.artifact,revision:a.revision,artifactSha256:a.sha256,line:e.physical,rawSHA256:e.raw_sha,slot:e.slot};
  paths.push({sourceScope:q,sourceWordId:w.id,target,locator,type:e.type,direction:e.direction,orientation,parameters:JSON.parse(e.parameters),nativeEndpoints:[e.source_native,e.target_native],status:"source_claim_requires_sense_alignment",establishesMembership:false,establishesCorrespondence:false});
  counts[a.source]=(counts[a.source]??0)+1;
 }
}
const distinct=[...new Map(paths.map(p=>[stable(p),p])).values()];
const result={schema:"interal-stage45-morphology-branch-proposals/1",scope:"complete locked morphology inventory; one-hop relation proposals from exact previously reviewed search seeds; no unreviewed relation promoted or traversed recursively",sourceFingerprint:receipt.fingerprint,seeds,paths:distinct,counts,candidateWords:unique.size,additionalToFormal:newWords.size,productionChanged:false,independentTestUsed:false,automaticallyPromoted:0};
const content=JSON.stringify(result,null,2)+"\n";writeFileSync(output,content,{flag:"wx"});db.close();formal.close();
console.log("stage45 morphology branches "+JSON.stringify({seedScopes:seeds.length,attestedSeedScopes:seeds.filter(s=>s.sourceWordId!==null).length,paths:distinct.length,candidateWords:unique.size,additionalToFormal:newWords.size,counts,reportSHA256:createHash("sha256").update(content).digest("hex")}));
