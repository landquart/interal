import {normalize} from "./identity.mjs";
const LANGS=new Set(["en","de","fr","es","it","ru"]);
function pinned(lock,locator){if(!lock||typeof lock.revision!=="string"||!lock.revision||! /^[0-9a-f]{64}$/.test(lock.sha256)||!Number.isSafeInteger(locator)||locator<1)throw Error("pinned artifact and row locator required");return {artifactSha256:lock.sha256,line:locator}}
export function wiktextract(row,lock,line){
 const locator=pinned(lock,line);if(!LANGS.has(row.lang_code))return null;if(typeof row.word!=="string"||!row.word.trim())throw Error("invalid word");
 const sourceSenses=(row.senses??[]).map((s,i)=>({locator:"sense:"+i,nativeKey:s.id??s.sense_id??s.senseid??null,definition:s.glosses??s.raw_glosses??null,resolution:"source_claim",raw:s}));const isForm=s=>Array.isArray(s.raw.form_of)&&s.raw.form_of.length>0||(s.raw.tags??[]).includes("form-of");const formSlots=sourceSenses.filter(isForm),senses=sourceSenses.filter(s=>!isForm(s));const formOnly=sourceSenses.length>0&&formSlots.length===sourceSenses.length;
 // form-of/alt-of is an unreviewed source claim, never an inflection decision.
 return {recordId:String(line),role:"article",observationKind:formOnly?"form_only":"lexical_candidate",formTargets:formSlots.map(s=>({locator:s.locator,targets:s.raw.form_of??[],tags:s.raw.tags??[]})),source:"Wiktextract",resource:lock.sha256,revision:lock.revision,language:row.lang_code,original:row.word,lemma:row.word,pos:row.pos??null,sourceIdentified:false,branchKey:row.etymology_number??null,branchDescription:row.etymology_texts??row.etymology_text??null,senses,forms:(row.forms??[]).filter(f=>typeof f.form==="string"&&f.form.trim()).map((f,i)=>({...f,locator:i})),claims:[{kind:"dictionary_claims",etymology_links:row.etymology_links??[],etymology_templates:row.etymology_templates??[],derived:row.derived??[],senseRelations:sourceSenses.map(s=>({locator:s.locator,formOf:s.raw.form_of??[],altOf:s.raw.alt_of??[]}))}],sourceLineage:[{dependency:"Wiktionary",exactRowDependency:null}],raw:row,locator};
}
export function etymdb(row,lock,line){
 const locator=pinned(lock,line);if(!Array.isArray(row)||row.length<5)throw Error("invalid EtymDB value row");const [native,language,discriminant,form,...gloss]=row;if(!LANGS.has(language))return null;
 return {recordId:String(line),role:"value",source:"EtymDB",resource:lock.sha256,revision:lock.revision,language,original:form,lemma:form,pos:null,nativeLexemeKey:native,sourceIdentified:false,branchKey:discriminant,definition:gloss.join("\t")||null,definitionLanguage:"en",definitionKind:"translation",raw:row,locator,sourceLineage:[{dependency:"Wiktionary",exactRowDependency:null}],claims:[{kind:"value_id",native,discriminant}]};
}
export function vasmer(row,lock,line){
 const locator=pinned(lock,line);if(!row||typeof row.word!=="string"||!row.word.trim()||typeof row.pages!=="string")throw Error("invalid Vasmer article");
 return {recordId:String(line),role:"article",source:"Vasmer",resource:lock.sha256,revision:lock.revision,language:"ru",original:row.word,lemma:row.word,pos:null,sourceIdentified:false,branchDescription:row.origin??null,raw:row,locator:{...locator,pages:row.pages},sourceLineage:[{dependency:"Vasmer digital edition"}],claims:[{kind:"article_context",formsText:row.forms??null,general:row.general??null,editorial:row.editorial??null,trubachev:row.trubachev??null}]};
}
