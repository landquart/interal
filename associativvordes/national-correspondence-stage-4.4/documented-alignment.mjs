import {letters} from "./search.mjs";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";

const validText=x=>typeof x==="string"&&x.trim().length>0;
const scopes=["elementId","language","lexemeId","senseId","nationalForm"];
const code=(a,b)=>a<b?-1:a>b?1:0;

// Find every complete alignment supported by exact retained graphemes and reviewed
// local transformations. No edit distance, automatic letter replacement or
// permission propagation. Assertions are trusted editorial facts, not raw claims.
export function deriveAlignment({from,to,assertions,scope,sourceIds,phase="normative"}){
  if(!validText(from)||!validText(to)||!Array.isArray(assertions)||!scopes.every(k=>validText(scope[k])))
    throw Error("Incomplete alignment request");
  const sourceSet=new Set(sourceIds);
  const a=letters(from),b=letters(to),seen=new Set();
  const atoms=assertions.map(x=>{
    if(!x||!scopes.every(k=>x.scope?.[k]===scope[k])||x.phase!==phase||
       !validText(x.type)||x.type==="retain"||typeof x.before!=="string"||typeof x.after!=="string"||
       !validText(x.context)||!validText(x.evidenceId)||!sourceSet.has(x.evidenceId)||
       !["sound","cluster","grammar"].includes(x.unit)||!Array.isArray(x.reflexes)||
       (!x.before&&!x.after)||x.before===x.after)
      throw Error("Unscoped or undocumented alignment assertion");
    if(x.at!==undefined&&(!Array.isArray(x.at)||x.at.length!==2||!x.at.every(v=>Number.isSafeInteger(v)&&v>=0)))throw Error("Invalid operation position");
    const id=stable([x.type,x.before,x.after,x.evidenceId,x.reflexes,x.at??null]);
    if(seen.has(id))throw Error("Duplicate operation assertion");seen.add(id);
    return {...x,left:letters(x.before),right:letters(x.after)};
  });
  const matches=(word,i,part)=>i+part.length<=word.length&&part.every((x,j)=>word[i+j]===x);
  const memo=new Map();
  function walk(i,j){
    const key=i+":"+j;if(memo.has(key))return memo.get(key);
    if(i===a.length&&j===b.length)return [[]];
    const out=[];
    if(i<a.length&&j<b.length&&a[i]===b[j]){
      for(const tail of walk(i+1,j+1))out.push([["retain",a[i],b[j]],...tail]);
    }
    for(const x of atoms){
      if(x.at&&(x.at[0]!==i||x.at[1]!==j))continue;
      if(matches(a,i,x.left)&&matches(b,j,x.right)){
        for(const tail of walk(i+x.left.length,j+x.right.length))
          out.push([[x.type,x.before,x.after,x.evidenceId,x.reflexes],...tail]);
      }
    }
    const unique=new Map(out.map(ops=>{
      const merged=[];
      for(const op of ops){
        if(op[0]==="retain"&&merged.at(-1)?.[0]==="retain"){
          merged.at(-1)[1]+=op[1];merged.at(-1)[2]+=op[2];
        }else merged.push([...op]);
      }
      return [stable(merged),merged];
    }));
    const result=[...unique.entries()].sort((x,y)=>code(x[0],y[0])).map(x=>x[1]);
    memo.set(key,result);return result;
  }
  const alignments=walk(0,0);
  return {status:alignments.length===1?"unique":alignments.length?"ambiguous":"unsupported",alignments};
}
