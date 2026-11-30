// Check every cached proposal against actual source observations. Spelling
// attestation is not a lexical or sense identity decision.
import assert from "node:assert/strict";
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {DatabaseSync} from "node:sqlite";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
const [dbPath,modelPath,outPath]=process.argv.slice(2);
const db=new DatabaseSync(dbPath,{readOnly:true}),receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value),bytes=readFileSync(modelPath),models=JSON.parse(bytes);
assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTestUsed,false);
assert.equal(models.length,144);assert.equal(new Set(models.map(m=>stable([m.elementId,m.language]))).size,144);
const q=db.prepare("SELECT payload FROM records WHERE language=? AND lemma=? ORDER BY id");
const folded=db.prepare("SELECT r.payload FROM words w JOIN records r ON r.language=w.language AND r.lemma=w.lemma WHERE w.language=? AND w.search_key=? ORDER BY r.id");
const rows=[];
for(const m of models)for(const proposal of m.proposals){
 const records=q.all(m.language,proposal.normalize("NFC")).map(x=>JSON.parse(x.payload));
 const fallback=records.length?[]:folded.all(m.language,proposal.normalize("NFC").toLocaleLowerCase(m.language)).map(x=>JSON.parse(x.payload));
 const attestations=[...records,...fallback].map(r=>({id:r.id,source:r.source,kind:r.kind,lemma:r.lemma,revision:r.revision,locator:r.locator,...(r.ipm===undefined?{}:{ipm:r.ipm,frequencyScope:r.frequencyScope})}));
 rows.push({elementId:m.elementId,language:m.language,lemma:proposal,exactAttestations:records.length,attestations,hasCorpusFrequency:attestations.some(a=>a.kind==="frequency"),status:"source_spelling_attestation_only",establishesMembership:false});
}
const out={schema:"interal-stage45-model-frequency-audit/1",modelCacheSHA256:createHash("sha256").update(bytes).digest("hex"),sourceFingerprint:receipt.fingerprint,rows,productionChanged:false,independentTestUsed:false};
const content=JSON.stringify(out,null,2)+"\n";writeFileSync(outPath,content,{flag:"wx"});db.close();
console.log("stage45 model frequency "+JSON.stringify({queries:rows.length,attested:rows.filter(r=>r.hasCorpusFrequency).length,missing:rows.filter(r=>!r.hasCorpusFrequency).map(r=>[r.elementId,r.language,r.lemma]),reportSHA256:createHash("sha256").update(content).digest("hex")}));
