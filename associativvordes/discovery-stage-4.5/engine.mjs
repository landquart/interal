import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {stable,normalize} from "../lexical-identity-stage-4.2/identity.mjs";
import {letters,approximateLimit,formalCandidates} from "../national-correspondence-stage-4.4/search.mjs";
export const LANGS=Object.freeze(["en","de","fr","es","it","ru"]);
export const digest=x=>createHash("sha256").update(stable(x)).digest("hex");
export const cmp=(a,b)=>a<b?-1:a>b?1:0;
const text=x=>typeof x==="string"&&x.trim().length>0;
const wordKey=(language,lemma)=>stable([language,lemma.normalize("NFC")]);
const validForm=x=>text(x)&&/^\p{L}[\p{L}\p{M}]*$/u.test(x);
// Pigeonhole prefilter: at most k edits can damage k of k+1 disjoint
// nonempty blocks. This is a necessary condition, not an acceptance rule.
export function blocks(form,language,mode){
 const units=letters(form).map(c=>c.toLocaleLowerCase(language));
 const k=mode==="approximate"?(approximateLimit(units.length)??0):0;
 return Array.from({length:k+1},(_,i)=>units.slice(Math.floor(i*units.length/(k+1)),Math.floor((i+1)*units.length/(k+1))).join(""));
}
const units=s=>{const n=s.normalize("NFC");return /^[\p{Script=Latin}\p{Script=Cyrillic}0-9 _.,'"-]+$/u.test(n)&&!/\p{M}/u.test(n)?Array.from(n):letters(n)};
const letter=/^\p{L}\p{M}*$/u;
function editDistance(a,b,start,len,k){
 if(k===0){if(a.length!==len)return 1;for(let i=0;i<len;i++)if(a[i]!==b[start+i])return 1;return 0}
 if(k===1){
  if(len===a.length){let d=0;for(let i=0;i<len;i++)if(a[i]!==b[start+i]&&++d>1)return d;return d}
  let i=0,j=0,d=0;
  while(i<a.length&&j<len){if(a[i]===b[start+j]){i++;j++;continue}if(++d>1)return d;if(a.length>len)i++;else j++}
  return d+(a.length-i)+(len-j);
 }
 let prev=Array.from({length:len+1},(_,i)=>i),row=new Array(len+1);
 for(let i=1;i<=a.length;i++){
  row[0]=i;let minimum=row[0];
  for(let j=1;j<=len;j++){row[j]=Math.min(prev[j]+1,row[j-1]+1,prev[j-1]+Number(a[i-1]!==b[start+j-1]));minimum=Math.min(minimum,row[j])}
  if(minimum>k)return k+1;[prev,row]=[row,prev];
 }
 return prev[len];
}
export function compileMatcher(form,language,mode){
 const a=units(form).map(c=>c.toLocaleLowerCase(language)),n=a.length,k=mode==="approximate"?(approximateLimit(n)??0):0;
 const pre=blocks(form,language,mode);
 return word=>{
  if(mode==="approximate"&&k===0)return [];
  const target=units(word),b=target.map(c=>c.toLocaleLowerCase(language)),joined=b.join("");
  if(!pre.some(v=>joined.includes(v)))return [];
  const off=[0],bad=[0];for(const u of target){off.push(off.at(-1)+Array.from(u).length);bad.push(bad.at(-1)+Number(!letter.test(u)))}
  const out=[];
  for(let i=0;i<target.length;i++)for(let len=Math.max(1,n-k);len<=n+k&&i+len<=target.length;len++){
   if(bad[i+len]!==bad[i])continue;
   const d=editDistance(a,b,i,len,k);
   if(d<=k&&(mode==="exact"?d===0:d>0))out.push({form:target.slice(i,i+len).join(""),span:[off[i],off[i+len]],distance:d,channel:d===0?"exact_search":"approximate_search",establishesCorrespondence:false});
  }
  return out;
 };
}
export function matches(form,word,language,mode){return compileMatcher(form,language,mode)(word)}
const scopeKey=t=>stable(t.kind==="form"?[t.kind,t.language,t.form,t.mode]:t.kind==="graph"?[t.kind,t.nodeId]:[t.kind,t.language,t.lemma]);
function mergeOrigin(map,origin){map.set(stable(origin),origin)}
function validateRecord(r){
 assert.ok(text(r.id)&&text(r.source)&&text(r.revision)&&r.locator!=null&&LANGS.includes(r.language)&&text(r.lemma));
 assert.ok(!r.establishesMembership&&!r.establishesCorrespondence);
 if(r.ipm!==undefined)assert.ok(Number.isFinite(r.ipm)&&r.ipm>=0&&r.frequencyScope==="source_lemma_unallocated");
 if(r.senseIds!==undefined)assert.ok(Array.isArray(r.senseIds)&&r.lexemeId);
 return r;
}
export function makeMemorySource(records,relations=[]){
 const byWord=new Map(),edges=new Map(),byId=new Map();
 for(const r of records){validateRecord(r);assert.ok(!byId.has(r.id));byId.set(r.id,r);const k=wordKey(r.language,r.lemma),v=byWord.get(k)??[];v.push(r);byWord.set(k,v)}
 for(const e of relations){
  assert.ok(byId.has(e.from)&&byId.has(e.to)&&text(e.id)&&e.locator!=null);
  const a=byId.get(e.from),k=wordKey(a.language,a.lemma),v=edges.get(k)??[];
  v.push({...e,target:byId.get(e.to)});edges.set(k,v);
 }
 return {fingerprint:digest({records,relations}),inventory:[],*search(language,form,mode){
  const matcher=compileMatcher(form,language,mode);
  for(const rows of byWord.values()){const {lemma,language:l}=rows[0];if(l!==language)continue;
   const hits=matcher(lemma);if(hits.length)yield {lemma,hits};}
 },lookup(language,lemma){return byWord.get(wordKey(language,lemma))??[]},
 neighbors(language,lemma){return edges.get(wordKey(language,lemma))??[]}};
}
const traversable=new Set(["derivation","composition","borrowing","inheritance","attested_ancestry","present_stem","supine_stem","other_derived_stem","phonetic_change","morphological_alternation","orthographic_correspondence"]);
export function graphProvider(doc){
 const nodes=new Map(doc.nodes.map(n=>[n.id,n])),edges=new Map(),evidence=new Map(doc.evidence.map(e=>[e.id,e]));
 for(const e of doc.edges){
  const a=nodes.get(e.from),b=nodes.get(e.to);assert.ok(a&&b&&e.evidence.every(x=>evidence.has(x)));
  if(e.status!=="proven"||!e.review?.rationale||!e.evidence.some(x=>evidence.get(x).authority==="documentary")||
   e.direction!=="base_to_result"||!traversable.has(e.type)||e.transition?.kind==="boundary"||
   (a.branch!==b.branch&&e.transition?.kind!=="continues"))continue;
  const list=edges.get(e.from)??[];list.push(e);edges.set(e.from,list);
 }
 return {fingerprint:digest(doc),node:id=>nodes.get(id),outgoing:id=>edges.get(id)??[]};
}
// One finite family run. Words are retrieval buckets, NOT lexical identities.
// A path is a DAG/predecessor edge, not an enumeration of infinitely many
// walks in cyclic graphs. Every observation and incoming edge is retained.
export function discoverFamily({plan,source,graph,modelCache=[],reviewedSeeds=[],reviewEvaluator,checkpoint,maxTasks=Infinity}){
 assert.ok(text(plan.elementId)&&text(plan.form)&&text(plan.meaning));
 assert.ok(maxTasks===Infinity||Number.isSafeInteger(maxTasks)&&maxTasks>0);
 const signature=digest({plan,source:source.fingerprint,graph:graph?.fingerprint??null,modelCache,reviewedSeeds});
 const tasks=new Map(),queue=[],done=new Set(),candidates=new Map(),paths=new Map(),formCache=new Map(),rejections=new Map();
 let searched=0,lookups=0,neighbors=0,graphEdges=0,cacheHits=0;
 function enqueue(t,origin){
  assert.ok(["form","graph","related","model","native"].includes(t.kind));
  if(t.kind==="form")assert.ok(LANGS.includes(t.language)&&validForm(t.form)&&["exact","approximate"].includes(t.mode));
  else if(t.kind==="graph")assert.ok(graph?.node(t.nodeId));
  else assert.ok(LANGS.includes(t.language)&&text(t.lemma));
  const k=scopeKey(t);
  if(!tasks.has(k)){tasks.set(k,{...t,key:k,origins:new Map()});queue.push(k)}
  mergeOrigin(tasks.get(k).origins,origin);
  return k;
 }
 function recordPath(p){const k=digest(p);paths.set(k,{id:k,...p});return k}
 function candidate(language,lemma,path,extra=[]){
  const k=wordKey(language,lemma);
  let c=candidates.get(k);
  if(!c){
   lookups++;
   c={id:digest([plan.elementId,language,lemma.normalize("NFC")]),language,lemma:lemma.normalize("NFC"),
    observations:new Map(),paths:new Set(),status:"requires_membership_review",establishesCorrespondence:false,establishesMembership:false};
   candidates.set(k,c);
   for(const r of source.lookup(language,lemma))c.observations.set(r.id,validateRecord(r));
  }
  for(const r of extra){validateRecord(r);const old=c.observations.get(r.id);if(old)assert.equal(stable(old),stable(r));c.observations.set(r.id,r)}
  c.paths.add(path);return c;
 }
 function snapshot(){
  return {signature,tasks:[...tasks.values()].map(({origins,...t})=>({...t,origins:[...origins.values()]})),queue:[...queue],done:[...done],
   candidates:[...candidates.values()].map(({observations,paths,...c})=>({...c,observations:[...observations.values()],paths:[...paths]})),
   paths:[...paths.values()],rejections:[...rejections.values()],stats:{searched,lookups,neighbors,graphEdges,cacheHits}};
 }
 if(checkpoint){
  const {sha256,...s}=checkpoint;assert.equal(digest(s),sha256);assert.equal(s.signature,signature);
  for(const {origins,...t} of s.tasks)tasks.set(t.key,{...t,origins:new Map(origins.map(o=>[stable(o),o]))});
  queue.push(...s.queue);for(const k of s.done)done.add(k);
  for(const {observations,paths,...c} of s.candidates)candidates.set(wordKey(c.language,c.lemma),{...c,observations:new Map(observations.map(r=>[r.id,r])),paths:new Set(paths)});
  for(const p of s.paths)paths.set(p.id,p);for(const r of s.rejections)rejections.set(stable(r),r);
  ({searched,lookups,neighbors,graphEdges,cacheHits}=s.stats);
 }else{
  for(const language of LANGS)for(const mode of ["exact","approximate"]){
   if(mode==="approximate"&&approximateLimit(letters(plan.form).length)===null)continue;
   enqueue({kind:"form",language,form:plan.form,mode},{channel:mode==="exact"?"exact_formal":"approximate_formal",normative:true});
  }
  for(const k of plan.keys??[])enqueue({kind:"form",language:k.language,form:k.form,mode:"exact"},k.origin);
  for(const s of plan.graphSeeds??[])enqueue({kind:"graph",nodeId:s.nodeId},s.origin);
  for(const s of plan.nativeCandidates??[])enqueue({kind:"native",language:s.language,lemma:s.lemma},s.origin);
  for(const s of reviewedSeeds){
   const d=reviewEvaluator?.(s.query);
   assert.ok(d?.status==="confirmed"&&d.lexemeId===s.query.lexemeId&&d.senseId===s.query.senseId&&d.elementId===plan.elementId&&d.nationalForm===s.query.nationalForm);
   assert.ok(validForm(s.form)&&d.decisions?.some(x=>x.status==="confirmed"&&x.checks?.localizable&&(x.surface??x.nationalForm)===s.form));
   enqueue({kind:"form",language:s.query.language,form:s.form,mode:"exact"},{channel:"confirmed_allomorph",review:d.decisions.map(x=>x.id),scope:s.query});
   enqueue({kind:"related",language:s.query.language,lemma:s.query.lemma},{channel:"morphological",scope:s.query,review:d.decisions.map(x=>x.id)});
  }
  for(const m of modelCache){
   assert.equal(m.elementId,plan.elementId);assert.ok(LANGS.includes(m.language)&&text(m.model)&&text(m.prompt)&&text(m.rawResponse)&&m.configuration&&Array.isArray(m.proposals));
   for(const lemma of m.proposals)enqueue({kind:"model",language:m.language,lemma},{channel:"language_model",cacheId:digest(m),model:m.model});
  }
 }
 let steps=0;
 // queue length can grow; no derivational depth limit.
 for(let cursor=0;cursor<queue.length&&steps<maxTasks;cursor++){
  const k=queue[cursor];if(done.has(k))continue;const t=tasks.get(k);steps++;
  if(t.kind==="form"){
   searched++;
   const cacheKey=stable([source.fingerprint,t.language,t.form,t.mode]);
   let rows=formCache.get(cacheKey);
   if(rows)cacheHits++;else{rows=[...source.search(t.language,t.form,t.mode)];formCache.set(cacheKey,rows)}
   for(const hit of rows){
    const path=recordPath({kind:"formal",task:k,language:t.language,lemma:hit.lemma,hits:hit.hits});
    candidate(t.language,hit.lemma,path);
   }
  }else if(t.kind==="graph"){
   const n=graph.node(t.nodeId);
   if(LANGS.includes(n.language)&&["lexeme","sense","affix","head"].includes(n.kind)){
    const path=recordPath({kind:"reviewed_graph_target",task:k,nodeId:n.id,language:n.language,lemma:n.form});
    candidate(n.language,n.form,path);
   }
   for(const e of graph.outgoing(n.id)){
    graphEdges++;
    const next=enqueue({kind:"graph",nodeId:e.to},{channel:e.type==="derivation"||e.type==="composition"?"derivational":"etymological",predecessor:k,edgeId:e.id,evidence:e.evidence,type:e.type});
    recordPath({kind:"reviewed_graph_edge",fromTask:k,toTask:next,edgeId:e.id});
   }
  }else if(t.kind==="related"){
   neighbors++;
   // Published morphology rows are suggestions only. Never recurse through
   // unreviewed neighbors or infer a direction from their shared stems.
   for(const e of source.neighbors(t.language,t.lemma)){
    assert.ok(e.target&&e.locator!=null&&text(e.id));
    const r=validateRecord(e.target);
    const path=recordPath({kind:"morphology_source_claim",task:k,relationId:e.id,locator:e.locator,type:e.type??"unspecified",direction:e.direction??"unknown",language:r.language,lemma:r.lemma});
    candidate(r.language,r.lemma,path,[r]);
   }
  }else{
   const records=source.lookup(t.language,t.lemma);
   const path=recordPath({kind:t.kind==="model"?"model_proposal":"native_etymological_proposal",task:k,language:t.language,lemma:t.lemma});
   const c=candidate(t.language,t.lemma,path,records);
   if(t.kind==="model"){
    const dictionary=[...c.observations.values()].some(r=>r.kind==="dictionary"),corpus=[...c.observations.values()].some(r=>r.kind==="corpus"||r.kind==="frequency");
    const result={task:k,language:t.language,lemma:t.lemma,dictionary,corpus,status:dictionary&&corpus?"attested_in_dictionary_and_corpus_inventory":"verification_incomplete"};
    c.modelVerification=result;
    if(!dictionary||!corpus)rejections.set(stable(result),result);
   }
  }
  done.add(k);
 }
 const state=snapshot(),exhaustive=queue.every(k=>done.has(k));
 // Origins are materialized at the end so a late edge to an already
 // processed state is not lost.
 return {schema:"interal-stage45-family-discovery/1",elementId:plan.elementId,familyId:plan.familyId??null,
   sourceFingerprint:source.fingerprint,scope:"finite source inventory; no automatic membership",
   exhaustive,processed:done.size,frontier:queue.filter(k=>!done.has(k)),tasks:state.tasks,
   candidates:state.candidates,paths:state.paths,unresolvedProposals:state.rejections,stats:state.stats,
   productionChanged:false,independentTestUsed:false,checkpoint:exhaustive?null:{...state,sha256:digest(state)}};
}
