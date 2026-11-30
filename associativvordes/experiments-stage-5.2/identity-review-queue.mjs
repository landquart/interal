// Discover documentary identity-review tasks, not new normative IDs or memberships.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {collectInputs} from '../integration-stage-4.9/inputs.mjs';
import {createRootClassifier} from '../root-selection-stage-4.1/classifier.mjs';
import {STATUS,scopeKey} from '../semantic-stage-4.6/engine.mjs';
import {atomic} from '../experiments-stage-5.1/experiment.mjs';
import {prunedPaths} from './search.mjs';

const catalogue=JSON.parse(readFileSync(new URL('../root-selection-stage-4.1/catalogue.json',import.meta.url)));
const classify=createRootClassifier(catalogue);
const {plans,linguistic,bindings,classifier}=await collectInputs();
const normalized=x=>x.normalize('NFC').trim().toLowerCase();
const byForm=new Map();
for(const entry of catalogue.entries){
 const r=classify({kind:'word',form:entry.form,sourceId:entry.sourceId});
 if(!r.normativeForm)continue;
 const key=normalized(r.normativeForm);
 byForm.set(key,[...(byForm.get(key)??[]),r]);
}
const roots=plans.map(p=>{
 if(p.kind!=='root')return {elementId:p.elementId,kind:p.kind,form:p.form,state:'grammatical_route',candidates:[]};
 const exact=classify({kind:'normative_root',form:p.form,rootId:p.elementId});
 const alternatives=byForm.get(normalized(p.form))??[];
 const candidates=alternatives.map(r=>({catalogueRootId:r.rootId,sourceWord:r.sourceWord,normativeForm:r.normativeForm,
   lexicalType:r.lexicalType,status:r.status,glossExactlyMatches:normalized(r.sourceWord.gloss)===normalized(p.meaning),
   screens:r.screens??null,evidence:r.evidence,historicalRoute:r.historicalRoute}));
 return {elementId:p.elementId,familyId:p.familyId,kind:p.kind,form:p.form,meaning:p.meaning,
   exact, state:exact.rootId?'catalogue_scope_resolved':candidates.length?'identity_crosswalk_review_required':'source_word_or_declaration_unestablished',
   candidates,automaticallyBound:false};
});
const graph=classifier.graph,paths=prunedPaths(graph);
const nodes=graph.snapshot().nodes,byId=new Map(nodes.map(n=>[n.id,n]));
const documentaryRoutes=(from,to)=>{
 if(from===to)return null;
 const r=paths({from,to});
 if(!r.exhaustive||!r.paths.length||!r.paths.every(p=>p.derivations.length))return null;
 const ids=[...new Set(r.paths.flatMap(p=>p.evidence))].sort(),evidence=graph.evidence(ids);
 if(!evidence.length||evidence.some(e=>e?.authority!=='documentary'))return null;
 return {paths:r.paths,evidence};
};
const bindingMap=new Map();
for(const b of bindings)bindingMap.set(b.scope,[...(bindingMap.get(b.scope)??[]),...b.routes]);
const heads=linguistic.filter(r=>r.linguisticStatus===STATUS.admissible).map(r=>{
 const s=r.scope,key=scopeKey(s),targets=[...new Set((bindingMap.get(key)??[]).map(b=>b.target))];
 const candidates=[];
 for(const target of targets){
  const node=byId.get(target);
  assert.ok(node&&node.form===s.lemma&&node.language===s.language);
  for(const candidate of nodes){
   if(candidate.language!==s.language||!['lexeme','head'].includes(candidate.kind))continue;
   const proof=documentaryRoutes(candidate.id,target);
   if(proof)candidates.push({target,headNode:candidate.id,form:candidate.form,branch:candidate.branch,...proof,status:'head_sense_review_required'});
  }
 }
 return {scope:s,existingHead:r.lexicalHead??null,targets,candidates,automaticallyBound:false};
});
const counts=rows=>Object.fromEntries([...new Set(rows)].sort().map(k=>[k,rows.filter(x=>x===k).length]));
const report={schema:'interal-stage52-identity-review-queue/1',roots,heads,
 metrics:{rootStates:counts(roots.map(r=>r.state)),rootCandidates:roots.reduce((n,r)=>n+r.candidates.length,0),
   exactGlossProposals:roots.reduce((n,r)=>n+r.candidates.filter(c=>c.glossExactlyMatches).length,0),
   eligibleHeadScopes:heads.length,existingHeads:heads.filter(r=>r.existingHead).length,
   missingHeadScopesWithDocumentaryProposals:heads.filter(r=>!r.existingHead&&r.candidates.length).length,
   headProposals:heads.reduce((n,r)=>n+r.candidates.length,0)},
 limitations:['Exact form or gloss is a proposal, not proof of identity across namespaces.',
  'A documentary route may suggest a lexical head; it does not identify a national head sense or justify membership.'],
 independentTestUsed:false,productionChanged:false};
assert.equal(heads.filter(r=>r.existingHead).length,8);
atomic(process.argv[2],report);console.log(JSON.stringify(report.metrics));
