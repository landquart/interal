import assert from "node:assert/strict";
import {rankAlignments,alignmentFeatures} from "./alignment.mjs";
const left={language:"en",lemma:"bank",pos:"NOUN",definition:"financial institution",definitionLanguage:"en",lineage:["Wiktionary"]};
const rows=[{...left,id:"a",definition:"river edge"},{...left,id:"b",definition:"financial institution"},{...left,id:"c",definitionLanguage:null},{...left,id:"d",lemma:"banks",pos:"VERB",definition:"financial institution"}];
assert.equal(rankAlignments(left,rows,"hybrid")[0].id,"b");
assert.equal(rankAlignments(left,rows,"context")[0].rank,1);
assert.equal(rankAlignments(left,rows,"formal").filter(x=>x.rank===1).length,3);
assert.deepEqual(rankAlignments(left,rows,"hybrid"),rankAlignments(left,[...rows].reverse(),"hybrid"));
assert.equal(alignmentFeatures(left,rows[2]).glossExact,null);
assert.deepEqual(alignmentFeatures(left,rows[1]).sharedLineage,["Wiktionary"]);
assert.ok(rankAlignments(left,rows).every(x=>x.status==="candidate_only"&&!x.establishesIdentity&&!x.establishesMembership));
assert.throws(()=>alignmentFeatures(left,{...rows[0],language:"fr"}),/cross-language/);
console.log("alignment candidates: passed");
const close={language:"fr",lemma:"fermer",pos:"VERB",definition:"close",definitionLanguage:"en"};const missing={...close,id:"missing",definition:null,pos:null};const translation={...close,id:"known",definition:"close, shut",pos:null,definitionKind:"translation"};assert.equal(rankAlignments(close,[missing,translation],"context")[0].id,"known");assert.equal(rankAlignments(close,[missing,translation],"hybrid")[0].id,"known");assert.equal(alignmentFeatures(close,{...translation,definition:"fermer"}).glossOverlap,null);

const acid={language:"en",lemma:"formic",pos:"ADJ",definition:"of ants",definitionLanguage:"en",branch:"formica",branchLanguage:"la"};const unrelated={...acid,id:"unrelated",definition:"prairie hawk",branch:null,pos:null};const compatible={...acid,id:"compatible",definition:null,pos:null};assert.equal(rankAlignments(acid,[unrelated,compatible],"hybrid")[0].id,"compatible");assert.equal(rankAlignments(acid,[unrelated,compatible],"context").filter(r=>r.rank===1).length,2);
