import assert from "node:assert/strict";
import {letters,formalCandidates} from "./search.mjs";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
const text=x=>typeof x==="string"&&x.length>0;
const langs=new Set(["en","de","fr","es","it","ru"]);
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const paradigm=new Set(["present_stem","supine_stem","other_derived_stem"]);
const normalizeStem=s=>s.normalize("NFD").replace(/[\u0304\u0306]/gu,"").normalize("NFC");

export function createProjectionSearch(data,graph,meta){
 assert.equal(data.schema,"interal-stage44-search-projections/1");
 const sources=new Map(data.sources.map(s=>[s.id,s]));
 const families=new Map(meta.rows.map(f=>[f.familyId,f]));
 const nodes=new Map(graph.nodes.map(n=>[n.id,n]));
 const graphEvidence=new Set(graph.evidence.map(e=>e.id));
 const stemProposals=new Map();
 function add(familyId,p){
  assert.ok(families.has(familyId)&&text(p.form)&&/^\p{L}+$/u.test(p.form));
  const rows=stemProposals.get(familyId)??[];
  rows.push(p);stemProposals.set(familyId,rows);
 }
 for(const edge of graph.edges.filter(e=>e.type==="normative_anchor"&&e.status==="proven")){
  const element=nodes.get(edge.from);
  const family=meta.rows.find(f=>f.form===element?.form&&f.reportedKind==="root");
  if(!family)continue;
  // Exact normative identity is required; the earlier graph uses the 4.1 ID
  // while the archival family metadata retains the 1.1 ID.
  const allowed={ag:"root:interal:ager:act",aud:"root:interal:audir:hear"};
  if(allowed[family.form]!==element.id&&family.elementId!==element.id)continue;
  for(const s of graph.edges.filter(e=>e.from===edge.to&&e.status==="proven"&&e.direction==="base_to_result"&&paradigm.has(e.type))){
   const stem=nodes.get(s.to);
   assert.ok(stem?.kind==="stem"&&stem.language===nodes.get(edge.to).language);
   const evidence=[...new Set([...edge.evidence,...s.evidence])];
   assert.ok(evidence.every(e=>graphEvidence.has(e)));
   add(family.familyId,{form:normalizeStem(stem.form),originalForm:stem.form,sourceLanguage:stem.language,
    channel:"documented_historical_stem",type:s.type,graphEdges:[edge.id,s.id],evidence});
  }
 }
 for(const h of data.historical){
  assert.equal(families.get(h.familyId)?.form,h.normativeForm);
  assert.ok(paradigm.has(h.type)&&text(h.lemma)&&h.principalPart===h.form+h.suffix&&h.suffix==="um");
  assert.ok(h.evidence.length&&h.evidence.every(e=>sources.has(e)));
  add(h.familyId,{form:h.form,sourceLanguage:h.language,channel:"documented_historical_stem",
    type:h.type,lemma:h.lemma,principalPart:h.principalPart,evidence:h.evidence});
 }
 const script=data.crossScript;
 assert.equal(script.language,"ru");
 assert.ok(script.evidence.length&&script.evidence.every(e=>sources.has(e)));
 for(const [a,values] of Object.entries(script.letters)){
  assert.match(a,/^[a-z]$/);assert.ok(Array.isArray(values)&&values.length&&values.every(x=>/^\p{Script=Cyrillic}+$/u.test(x)));
 }
 function projectedKeys(form){
  let out=[""];
  for(const a of letters(form.toLowerCase())){
   const choices=script.letters[a];if(!choices)return [];
   out=out.flatMap(p=>choices.map(c=>p+c));
  }
  return [...new Set(out)].sort(cmp);
 }
 function exactHits(form,word,language){
  const a=letters(form),b=letters(word),lower=x=>x.toLocaleLowerCase(language);
  const offsets=[0];for(const c of b)offsets.push(offsets.at(-1)+Array.from(c).length);
  const out=[];
  for(let i=0;i+a.length<=b.length;i++){
   const part=b.slice(i,i+a.length);
   if(a.every((c,j)=>lower(c)===lower(part[j])))out.push({form:part.join(""),span:[offsets[i],offsets[i+a.length]]});
  }
  return out;
 }
 return function search({familyId,language,word}){
  const f=families.get(familyId);
  assert.ok(f&&langs.has(language)&&text(word));
  const base={form:f.form,channel:"normative",evidence:[]};
  const proposed=stemProposals.get(familyId)??[];
  const result=formalCandidates(f.form,word,language);
  for(const p of proposed){
   if(p.form===f.form)continue;
   for(const hit of exactHits(p.form,word,language)){
    result.push({...hit,channel:p.channel,projection:p,establishesCorrespondence:false,establishesMembership:false});
   }
  }
  if(language===script.language){
   for(const p of [base,...proposed]){
    for(const k of projectedKeys(p.form)){
     for(const hit of exactHits(k,word,language)){
      result.push({...hit,channel:"cross_script_key",projection:{...p,key:k,evidence:[...new Set([...p.evidence,...script.evidence])]},
        establishesCorrespondence:false,establishesMembership:false});
     }
    }
   }
  }
  return [...new Map(result.map(r=>[stable(r),r])).values()].map(r=>({...r,establishesCorrespondence:false,establishesMembership:false}));
 };
}
