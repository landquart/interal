import test from "node:test";
import assert from "node:assert/strict";
import {parseCorpus,searchCorpus} from "./corpus-audit.mjs";
const src={id:"fixture",language:"en",revision:"fixture",gitBlob:"fixture"};
test("corpus token and lemma identities remain distinct; no invented lemmas from multiword/empty rows",()=>{
 const text="# sent_id = 1\n1\tacted\tact\tVERB\t_\t_\t0\troot\t_\t_\n2\tstructures\tstructure\tNOUN\t_\t_\t1\tobj\t_\t_\n3-4\txx\t_\t_\t_\t_\t_\t_\t_\t_\n3\tfoo\t_\tNOUN\t_\t_\t1\tobj\t_\t_\n4\t.\t.\tPUNCT\t_\t_\t1\tpunct\t_\t_\n4.1\tghost\tghost\tNOUN\t_\t_\t_\t_\t_\t_\n\n";
 const p=parseCorpus(Buffer.from(text),src);assert.equal(p.rows.length,2);assert.equal(p.counts.sentences,1);assert.equal(p.counts.noLemma,1);assert.equal(p.counts.multiwordRows,1);assert.equal(p.counts.emptyNodes,1);
 const r=searchCorpus(src,p,[{elementId:"ag",form:"ag",keys:[{language:"en",form:"act",channel:"historical_stem",origin:"fixture"}]},{elementId:"struct",form:"struct",keys:[]}],[{elementId:"ag",language:"en",proposals:["act","acted","unknown"]}]);
 assert.equal(r.candidates.length,2);assert.equal(r.modelChecks.filter(x=>x.observations.length).length,1);assert.equal(r.candidates[0].lemma,"act");assert.equal(r.candidates[0].observations[0].surface,"acted");assert.ok(r.candidates.every(x=>!x.establishesMembership));
});
