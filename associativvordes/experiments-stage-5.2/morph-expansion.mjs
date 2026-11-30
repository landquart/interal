// Re-use the exact morphology source inventory. The only new seeds are
// scope-specific confirmed national correspondences from 4.9, never guesses.
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync,writeFileSync} from 'node:fs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {scopeKey} from '../semantic-stage-4.6/engine.mjs';
import {stable} from '../lexical-identity-stage-4.2/identity.mjs';
import {atomic} from '../experiments-stage-5.1/experiment.mjs';

const [database,previous,formal,out]=process.argv.slice(2);
const db=new DatabaseSync(database,{readOnly:true}),fdb=new DatabaseSync(formal,{readOnly:true});
const receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
const old=JSON.parse(readFileSync(previous)),formalReceipt=JSON.parse(fdb.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
assert.equal(receipt.fingerprint,old.sourceFingerprint);
assert.equal(receipt.fingerprint,formalReceipt.sourceFingerprint);
assert.equal(receipt.inventory.length,23);
assert.equal(receipt.independentTestUsed,false);
const artifacts=new Map(receipt.inventory.map(a=>[a.id,a]));
const {linguistic,plans,review}=await collectInputs();
const planIds=new Set(plans.map(p=>p.elementId)),byElement=new Map(plans.map(p=>[p.elementId,p]));
const find=db.prepare('SELECT id FROM words WHERE language=? AND lemma=?');
const outgoing=db.prepare("SELECT r.*,w.lemma target_lemma,w.language target_language,o.raw_sha FROM relations r JOIN words w ON w.id=r.target_word JOIN occurrences o ON o.artifact=r.artifact AND o.physical=r.physical AND o.word_id=r.target_word WHERE r.source_word=? ORDER BY r.artifact,r.physical,r.slot");
const incoming=db.prepare("SELECT r.*,w.lemma target_lemma,w.language target_language,o.raw_sha FROM relations r JOIN words w ON w.id=r.source_word JOIN occurrences o ON o.artifact=r.artifact AND o.physical=r.physical AND o.word_id=r.target_word WHERE r.target_word=? ORDER BY r.artifact,r.physical,r.slot");
const permitted=new Set(['direct_derivation','compounding','conversion','univerbisation','orthographic_variant']);
const seeds=new Map(old.seeds.map(x=>{const p=byElement.get(x.elementId);assert.ok(p);const q={...x.reviewedScope,familyId:p.familyId,...(p.unregisteredScopeId?{unregisteredScopeId:p.unregisteredScopeId}:{})};return [scopeKey(q),{...x,stage:'4.5'}]}));
for(const row of linguistic){
 const q=row.scope,d=row.correspondence;
 if(d?.status!=='confirmed'||!d.decisions?.some(x=>x.status==='confirmed'&&x.checks?.localizable))continue;
 const id=scopeKey(q);
 if(!seeds.has(id))seeds.set(id,{elementId:q.elementId,language:q.language,lemma:q.lemma,reviewedScope:q,sourceWordId:find.get(q.language,q.lemma.normalize('NFC'))?.id??null,stage:'4.9',reviews:d.decisions.map(x=>x.id)});
}
const paths=new Map();
for(const p of old.paths)paths.set(stable(p),p);
const originCount=paths.size;
for(const seed of seeds.values()){
 if(seed.stage!=='4.9'||seed.sourceWordId===null)continue;
 assert.ok(planIds.has(seed.elementId));
 const q=seed.reviewedScope;
 for(const [stmt,orientation] of [[outgoing,'published_source_to_target'],[incoming,'reverse_lookup_only']])
 for(const e of stmt.all(seed.sourceWordId)){
  if(!permitted.has(e.type))continue;
  const a=artifacts.get(e.artifact);assert.ok(a);
  const target={elementId:q.elementId,language:e.target_language,lemma:e.target_lemma,wordId:orientation==='published_source_to_target'?e.target_word:e.source_word};
  const p={sourceScope:q,sourceWordId:seed.sourceWordId,target,
   locator:{artifact:e.artifact,revision:a.revision,artifactSha256:a.sha256,line:e.physical,rawSHA256:e.raw_sha,slot:e.slot},
   type:e.type,direction:e.direction,orientation,parameters:JSON.parse(e.parameters),nativeEndpoints:[e.source_native,e.target_native],
   status:'source_claim_requires_sense_alignment',establishesMembership:false,establishesCorrespondence:false};
  paths.set(stable(p),p);
 }
}
const all=[...paths.values()],key=p=>stable([p.target.elementId,p.target.language,p.target.lemma.normalize('NFC')]);
const oldKeys=new Set(old.paths.map(key)),newKeys=new Set(all.map(key));
const forward=new Set(all.filter(p=>p.orientation==='published_source_to_target').map(key)),reverse=new Set(all.filter(p=>p.orientation==='reverse_lookup_only').map(key));
const positives=review.cases.filter(r=>r.reference==='confirmed');
const target=r=>stable([r.query.elementId,r.language,r.lemma.normalize('NFC')]);
const has=fdb.prepare('SELECT 1 FROM paths WHERE element=? AND word_id=? LIMIT 1');
const added=[...newKeys].filter(k=>!oldKeys.has(k));
const additionalToFormal=new Set(all.filter(p=>!has.get(p.target.elementId,p.target.wordId)).map(key));
const report={schema:'interal-stage52-morphology-expansion/1',sourceFingerprint:receipt.fingerprint,
  sourceInventory:receipt.inventory,oldSeedScopes:old.seeds.length,allSeedScopes:seeds.size,
  attestedSeedScopes:[...seeds.values()].filter(r=>r.sourceWordId!==null).length,
  oldPathCount:originCount,newPathCount:all.length,oldCandidates:oldKeys.size,newCandidates:newKeys.size,
  additionalToFormal:additionalToFormal.size,addedCandidates:added.length,
  forwardCandidates:forward.size,reverseCandidates:reverse.size,reverseOnly:[...reverse].filter(k=>!forward.has(k)).length,
  knownPositiveOld:positives.filter(r=>oldKeys.has(target(r))).length,
  knownPositiveNew:positives.filter(r=>newKeys.has(target(r))).length,
  knownPositiveForward:positives.filter(r=>forward.has(target(r))).length,
  byLanguage:Object.fromEntries(['en','de','fr','es','it','ru'].map(l=>[l,{old:[...oldKeys].filter(k=>JSON.parse(k)[1]===l).length,new:[...newKeys].filter(k=>JSON.parse(k)[1]===l).length,added:added.filter(k=>JSON.parse(k)[1]===l).length}])),
  bySource:Object.fromEntries([...artifacts.keys()].map(s=>[s,new Set(all.filter(p=>p.locator.artifact===s).map(key)).size])),
  seeds:[...seeds.values()],paths:all,automaticallyPromoted:0,independentTestUsed:false,productionChanged:false,
  limitations:['Same spelling in the morphology inventory is retrieval, not source-native identity alignment.',
    'No recursive traversal through unreviewed claims; rerun when a new scoped correspondence is documented.']};
assert.ok([...oldKeys].every(k=>newKeys.has(k)));
atomic(out,report);
db.close();fdb.close();
console.log(JSON.stringify({...report,paths:undefined,seeds:undefined,sourceInventory:undefined},null,2));
