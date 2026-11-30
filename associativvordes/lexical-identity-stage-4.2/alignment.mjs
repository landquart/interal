import {normalize,pos,stable} from "./identity.mjs";
const texts=x=>Array.isArray(x)?x.filter(t=>typeof t==="string"&&t.trim()):typeof x==="string"&&x.trim()?[x]:[];
const clean=x=>x.normalize("NFC").toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu," ").trim().replace(/ +/g," ");
const tokens=x=>new Set(clean(x).split(" ").filter(Boolean));
function overlap(a,b){const x=tokens(a),y=tokens(b);if(!x.size||!y.size)return null;let hit=0;for(const t of x)if(y.has(t))hit++;return hit/(x.size+y.size-hit)}
function context(left,right){if(!left.definitionLanguage||left.definitionLanguage!==right.definitionLanguage)return {exact:null,tokenOverlap:null};const usable=x=>texts(x.definition).filter(g=>x.definitionKind!=="translation"||clean(g)!==clean(x.lemma));const a=usable(left),b=usable(right);if(!a.length||!b.length)return {exact:null,tokenOverlap:null};const pairs=a.flatMap(x=>b.map(y=>({exact:clean(x)===clean(y),overlap:overlap(x,y)})));return {exact:pairs.some(x=>x.exact),tokenOverlap:Math.max(...pairs.map(x=>x.overlap??0))}}
const strCompare=(a,b)=>a<b?-1:a>b?1:0;
const known=x=>x==null?0:x===true?1:x===false?-1:x;
export function alignmentFeatures(left,right){
 if(left.language!==right.language)throw Error("cross-language identity proposal");
 const a=normalize(left.language,left.lemma),b=normalize(right.language,right.lemma),lp=pos(left.pos).upos,rp=pos(right.pos).upos;
 const p=lp&&rp?lp===rp:null;const gloss=context(left,right);
 const aBranch=texts(left.branch),bBranch=texts(right.branch);
 const branch=left.branchLanguage&&left.branchLanguage===right.branchLanguage&&aBranch.length&&bBranch.length?Math.max(...aBranch.flatMap(x=>bBranch.map(y=>overlap(x,y)??0))):null;
 const sharedMorphology=(left.morphology??[]).filter(x=>(right.morphology??[]).some(y=>stable(x)===stable(y)));
 const aRefs=left.dictionaryRefs??[],bRefs=right.dictionaryRefs??[];
 const exactRefs=aRefs.filter(x=>x.source&&x.revision&&x.entryId&&(bRefs.some(y=>stable(x)===stable(y))));
 const aLineage=left.lineage??[],bLineage=right.lineage??[];
 const sharedLineage=[...new Set(aLineage.filter(x=>bLineage.includes(x)))].sort();
 return {canonical:a.canonical===b.canonical,caseInsensitive:a.exact===b.exact,searchOverlap:a.keys.some(k=>b.keys.includes(k)),pos:p,glossExact:gloss.exact,glossOverlap:gloss.tokenOverlap,branchOverlap:branch,sharedMorphology,exactDictionaryRefs:exactRefs,sharedLineage,independence:"not_established"};
}
export function rankAlignments(left,rights,method="hybrid"){
 if(!["formal","context","dictionary","hybrid"].includes(method))throw Error("unknown method");
 const result=rights.filter(r=>r.language===left.language).map(r=>{
  const f=alignmentFeatures(left,r);
  const vectors={formal:[+f.canonical,+f.caseInsensitive,+f.searchOverlap],context:[+(f.glossExact===true),f.glossOverlap??-1,known(f.pos)],dictionary:[f.exactDictionaryRefs.length,known(f.pos),f.branchOverlap??-1,f.sharedMorphology.length],hybrid:[f.exactDictionaryRefs.length,known(f.pos),+(f.glossExact===true),f.glossOverlap??-1,f.branchOverlap??-1,f.sharedMorphology.length,+f.canonical,+f.caseInsensitive,+f.searchOverlap]};
  return {id:r.id,features:f,rankVector:vectors[method],status:"candidate_only",establishesIdentity:false,establishesMembership:false};
 });
 const order=(a,b)=>{for(let i=0;i<a.rankVector.length;i++)if(a.rankVector[i]!==b.rankVector[i])return b.rankVector[i]-a.rankVector[i];return strCompare(a.id,b.id)};
 result.sort(order);let rank=0,prev=null;return result.map((r,i)=>{if(prev===null||stable(prev)!==stable(r.rankVector))rank=i+1;prev=r.rankVector;return {...r,rank}})
}
