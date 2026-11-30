import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {stable,id,normalize} from "../lexical-identity-stage-4.2/identity.mjs";
import {blocks,compileMatcher,digest} from "./engine.mjs";
const rev="provided snapshot, date unknown",gRev="395020177a96a81177582fb59664509ff015f934";
const wPins={ru:"98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da",de:"3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe"};
const none={establishesCorrespondence:false,establishesMembership:false};
export function openExternalSource(path){
 const db=new DatabaseSync(path,{readOnly:true}),receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
 const {fingerprint,...body}=receipt;
 assert.equal(receipt.schema,"interal-stage45-external-source-db/1");assert.equal(digest(body),fingerprint);
 assert.equal(receipt.productionChanged,false);assert.equal(receipt.independentTestUsed,false);
 const inventory=new Map(receipt.inventory.map(r=>[r.id,r]));
 for(const [edition,pin] of Object.entries(wPins))if(inventory.has("Wiktextract:"+edition))assert.equal(inventory.get("Wiktextract:"+edition).sha256,pin);
 const gl=[...inventory.values()].filter(r=>r.source==="GLeMM");if(gl.length){assert.equal(gl.length,12);assert.equal(gl.reduce((n,r)=>n+r.records,0),2802615);assert.ok(gl.every(r=>r.archiveSHA256==="192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40"))}
 const word=db.prepare("SELECT id,language,lemma FROM words WHERE language=? AND lemma=?");
 const wr=db.prepare("SELECT edition,physical,raw_sha,payload FROM wiki WHERE word_id=? ORDER BY edition,physical");
 const pairSelect="SELECT g.*,l.language,l.lemma left_word,r.lemma right_word FROM glemm g JOIN words l ON l.id=g.left_id JOIN words r ON r.id=g.right_id ";
 const left=db.prepare(pairSelect+"WHERE g.left_id=? ORDER BY artifact,physical"),right=db.prepare(pairSelect+"WHERE g.right_id=? ORDER BY artifact,physical");
 function wikiRecord(row,w){
  const payload=JSON.parse(row.payload),pin=wPins[row.edition],revision=row.edition==="ru"?rev:"German extraction; dump date unknown",ns=["Wiktextract",pin,revision,w.language];
  const reading=payload.readings.filter(s=>!s.formOf.length&&!s.tags.includes("form-of")),formOnly=payload.readings.length>0&&reading.length===0;
  const lexemeId=formOnly?null:id("lexeme",...ns,String(row.physical),"article"),counts=new Map();
  for(const s of reading){const k=stable(s.nativeKey);counts.set(k,(counts.get(k)??0)+1)}
  const senses=reading.map(s=>({...s,senseId:counts.get(stable(s.nativeKey))===1?id("sense",lexemeId,s.nativeKey):id("sense",lexemeId,s.nativeKey,"sense:"+s.slot)}));
  const locator={artifactSha256:pin,line:row.physical,rawSHA256:row.raw_sha};
  const record={id:id("observation",...ns,String(row.physical),"article"),recordId:id("record",...ns,String(row.physical)),source:"Wiktextract:"+row.edition,revision,kind:"dictionary",language:w.language,lemma:w.lemma,locator,
   pos:payload.pos,definitionLanguage:row.edition,formOnly,lineage:"Wiktionary",...(!formOnly?{lexemeId,senseIds:senses.map(s=>s.senseId),senses}:{}),etymologyText:payload.etymologyText,etymologyTemplates:payload.etymologyTemplates,etymologyLinks:payload.etymologyLinks,derived:payload.derived,related:payload.related,formOf:payload.readings.filter(s=>s.formOf.length||s.tags.includes("form-of")),...none};
  const examples=payload.examples.map(e=>({id:digest([record.id,"example",e.slot,e.example]),source:record.source+":dictionary_examples",revision,kind:"corpus",language:w.language,lemma:w.lemma,locator:{...locator,senseSlot:e.slot,exampleSlot:e.example},text:e.text,reference:e.source,corpusScope:"dictionary_example_headword_occurrence",lineage:"Wiktionary",...none}));
  return {record,examples};
 }
 function morph(row,side){
  const a=inventory.get(row.artifact),role=side===0?"left":"right",lemma=side===0?row.left_word:row.right_word;
  const evidenceId="evidence:"+digest([row.artifact,gRev,a.sha256,null,row.physical,row.raw_sha,"isolated-morphology-import/1.0.2"]);
  const ns=["GLeMM","2.0",gRev,row.language];
  return {id:id("observation",...ns,evidenceId,String(side)),recordId:id("record",...ns,evidenceId),
   lexemeId:id("lexeme",...ns,evidenceId,String(side)),existingLexemeId:"lexeme:"+digest(["GLeMM","2.0",gRev,row.language,[row.raw_sha,role]]),
   source:"GLeMM:"+row.artifact,revision:gRev,kind:"morphology",language:row.language,lemma,
   locator:{artifact:row.artifact,line:row.physical,rawSHA256:row.raw_sha,artifactSha256:a.sha256,role,evidenceId},
   pos:side===0?row.pos1:row.pos2,parameters:JSON.parse(row.parameters),lineage:a.lineage,...none};
 }
 function lookup(language,lemma){
  const w=word.get(language,lemma.normalize("NFC"));if(!w)return [];
  const result=[];
  for(const row of wr.all(w.id)){const {record,examples}=wikiRecord(row,w);result.push(record,...examples)}
  for(const row of left.all(w.id))result.push(morph(row,0));
  for(const row of right.all(w.id))result.push(morph(row,1));
  return result;
 }
 return {receipt,fingerprint,inventory:receipt.inventory,close:()=>db.close(),lookup,*search(language,form,mode){
  const b=blocks(form,language,mode),where=b.map(()=>"(instr(search_key,?)>0)").join(" OR ")+" OR instr(lemma,'Σ')>0",matcher=compileMatcher(form,language,mode);
  for(const {lemma} of db.prepare("SELECT lemma FROM words WHERE language=? AND ("+where+") ORDER BY lemma").iterate(language,...b)){
   const hits=matcher(lemma);if(hits.length)yield {lemma,hits};
  }
 },neighbors(language,lemma){
  const w=word.get(language,lemma.normalize("NFC"));if(!w)return [];
  const out=[];
  for(const [statement,side] of [[left,1],[right,0]])for(const row of statement.all(w.id)){
   const target=morph(row,side);
   out.push({id:digest([target.locator.evidenceId,side]),locator:target.locator,target,type:"morphological_relatedness",direction:"unknown",sourceScope:"same_written_word_unreviewed_reading"});
  }
  for(const row of wr.all(w.id)){
   const {record}=wikiRecord(row,w);
   for(const [field,items] of [["derived",record.derived],["related",record.related]])for(const [i,t] of items.entries()){
    if(typeof t.word!=="string"||!t.word.trim())continue;
    const locator={...record.locator,field,slot:i,sourceReadingId:record.lexemeId??null},rid=digest([record.id,field,i]);
    const target={id:rid,source:record.source,revision:record.revision,kind:"morphology",language,lemma:t.word,locator,lineage:"Wiktionary",sourceClaim:t,...none};
    out.push({id:rid,locator,target,type:field==="derived"?"reported_derivation":"reported_relatedness",direction:"unknown"});
   }
  }
  return out;
 }};
}
