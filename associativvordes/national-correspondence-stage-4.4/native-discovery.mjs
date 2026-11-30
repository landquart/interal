import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {digest} from "../historical-analysis-stage-4.3/graph.mjs";

const langs=new Set(["en","de","fr","es","it","ru"]);
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const typed=new Set(["inh","bor","der(p)","der(s)"]);
const ambiguous=new Set(["der","cmpd+bor"]);
const lockedBytes=readFileSync(new URL("../lexical-identity-stage-4.2/corpus-lock.json",import.meta.url));
const lock=JSON.parse(lockedBytes).etymdb;
const lockedDigest=createHash("sha256").update(lockedBytes).digest("hex");

export function openNativeSource(path){
  const db=new DatabaseSync(path,{readOnly:true});
  try{
    const receipt=JSON.parse(db.prepare("SELECT value FROM metadata WHERE key='receipt'").get().value);
    assert.equal(receipt.version,"stage42-corpus-index-v1");
    assert.equal(receipt.sourceLockSha256,lockedDigest);
    assert.equal(receipt.sources.etymdb.status,"verified");
    assert.equal(receipt.sources.etymdb.physical,lock.expectedValues);
    assert.equal(receipt.sources.etymdb.relationRows,lock.expectedRelations);
    const value=db.prepare("SELECT native_id,language,physical,raw FROM native_values WHERE native_id=?");
    const outgoing=db.prepare("SELECT physical,kind,child,parent FROM relations WHERE parent=? UNION SELECT r.physical,r.kind,r.child,r.parent FROM parent_groups g JOIN relations r ON r.parent=g.group_id WHERE g.parent=? ORDER BY physical");
    const member=db.prepare("SELECT parent FROM parent_groups WHERE group_id=? ORDER BY slot");
    const node=r=>{
      const raw=JSON.parse(r.raw);
      return {id:r.native_id,language:r.language,form:raw[3],discriminant:raw[2],gloss:raw.slice(4).join("\t")||null,
        locator:{line:r.physical,artifactSha256:lock.files["etymdb_values.csv"].sha256},rawSHA256:digest(raw)};
    };
    return {fingerprint:digest({lock:lockedDigest,corpus:receipt.logicalObservationSHA256}),
      sourceRevision:lock.revision,close:()=>db.close(),
      node:id=>{const r=value.get(id);if(!r)throw Error("Unknown exact native ID "+id);return node(r)},
      outgoing:id=>outgoing.all(id,id).map(r=>({line:r.physical,kind:r.kind,child:r.child,
        parents:r.parent.startsWith("-")?member.all(r.parent).map(x=>x.parent):[r.parent],
        group:r.parent.startsWith("-")?r.parent:null,locator:{line:r.physical,
          artifactSha256:lock.files["etymdb_links_info.csv"].sha256}})),
      findAnchors:queries=>{
        const out=new Map(queries.map(q=>[stable([q.language,q.form]),[]]));
        const languages=[...new Set(queries.map(q=>q.language))];
        if(!languages.length)return [];
        const sql="SELECT native_id,language,physical,raw FROM native_values WHERE language IN ("+languages.map(()=>"?").join(",")+") ORDER BY native_id";
        for(const row of db.prepare(sql).iterate(...languages)){
          const raw=JSON.parse(row.raw);
          const list=out.get(stable([row.language,raw[3]]));
          if(list)list.push(node(row));
        }
        return queries.map(q=>({...q,candidates:out.get(stable([q.language,q.form])),
          status:"candidate_anchors_only",establishesNormativeAnchor:false}));
      }};
  }catch(e){db.close();throw e}
}

// Source-claim discovery traverses directed published rows without declaring
// them proven. Unspecified and grouped origins remain explicitly ambiguous.
// Cognacy is retained as a contrast only. All predecessor edges are retained,
// including cycles, so no shortest-path choice silently discards evidence.
export function discoverNative(reader,anchorId,{maxStates=Infinity,checkpoint=null}={}){
  if(typeof anchorId!=="string"||!anchorId.length||maxStates!==Infinity&&(!Number.isSafeInteger(maxStates)||maxStates<1))throw Error("Invalid native discovery request");
  const nodes=new Map(),edges=new Map(),processed=new Set(),pending=[];
  if(checkpoint){
    const {sha256,...state}=checkpoint;
    if(sha256!==digest(state)||state.sourceFingerprint!==reader.fingerprint||state.anchorId!==anchorId)throw Error("Invalid source discovery checkpoint");
    for(const n of state.nodes)nodes.set(n.id,n);
    for(const e of state.edges)edges.set(stable([e.traversalParent,e.line]),e);
    for(const id of state.processed)processed.add(id);
    pending.push(...state.frontier);
  }else{
    nodes.set(anchorId,reader.node(anchorId));pending.push(anchorId);
  }
  let cursor=0,steps=0;
  while(cursor<pending.length&&steps<maxStates){
    const parent=pending[cursor++];
    if(processed.has(parent))continue;
    processed.add(parent);steps++;
    for(const row of reader.outgoing(parent)){
      if(!row.parents.includes(parent))throw Error("Source row not scoped to traversal parent");
      const channel=typed.has(row.kind)&&row.parents.length===1?"typed_candidate":
        ambiguous.has(row.kind)||typed.has(row.kind)?"ambiguous_candidate":"nontraversable";
      const e={...row,traversalParent:parent,channel,establishesPath:false,establishesMembership:false};
      edges.set(stable([parent,row.line]),e);
      if(channel==="nontraversable")continue;
      if(!nodes.has(row.child)){nodes.set(row.child,reader.node(row.child));pending.push(row.child)}
    }
  }
  const frontier=pending.slice(cursor);
  const state={sourceFingerprint:reader.fingerprint,anchorId,nodes:[...nodes.values()].sort((a,b)=>cmp(a.id,b.id)),
    edges:[...edges.values()].sort((a,b)=>a.line-b.line||cmp(a.traversalParent,b.traversalParent)),
    processed:[...processed].sort(cmp),frontier};
  const candidates=state.nodes.filter(n=>n.id!==anchorId&&langs.has(n.language)).map(n=>({...n,status:"requires_review",
    establishesCorrespondence:false,establishesMembership:false}));
  return {anchorId,exhaustive:frontier.length===0,candidates,nodes:state.nodes,edges:state.edges,
    processed:processed.size,checkpoint:{...state,sha256:digest(state)},establishesCorrespondence:false};
}
const anchorForms={ag:["ine-pro","*ag-","la","agere"],anim:["la","anima"],aud:["la","audire"],civ:["la","civis"],
  dent:["la","dens"],ferr:["la","ferrum"],flu:["la","fluere"],form:["la","forma"],liber:["la","liber"],
  manu:["la","manus"],mor:["la","mors"],pan:["la","panis"],ped:["la","pes"],regul:["la","regula"],
  sal:["la","sal"],son:["la","sonus"],tag:["ine-pro","*tag-","la","tangere"],voc:["la","vox"]};

export function replayNativeSource(path){
  const reader=openNativeSource(path);
  try{
    const ann=JSON.parse(readFileSync(new URL("documentary-annotations.json",import.meta.url),"utf8"));
    const queries=ann.familyMetadata.rows.flatMap(f=>{
      const forms=anchorForms[f.form];assert.ok(forms&&forms.length%2===0);
      return Array.from({length:forms.length/2},(_,i)=>({familyId:f.familyId,elementId:f.elementId,normativeForm:f.form,
        language:forms[2*i],form:forms[2*i+1]}));
    });
    const anchors=reader.findAnchors(queries);
    const uniqueIds=[...new Set(anchors.flatMap(q=>q.candidates.map(c=>c.id)))].sort(cmp);
    const results=uniqueIds.map(id=>discoverNative(reader,id));
    assert.ok(results.every(r=>r.exhaustive&&r.candidates.every(x=>!x.establishesCorrespondence)));
    const graphResults=results.map(({checkpoint,...r})=>r);
    const byId=new Map(results.map(r=>[r.anchorId,r]));
    const families=ann.familyMetadata.rows.map(f=>{
      const choices=anchors.filter(a=>a.familyId===f.familyId);
      const ids=[...new Set(choices.flatMap(a=>a.candidates.map(c=>c.id)))].sort(cmp);
      const candidates=new Map();
      for(const id of ids)for(const c of byId.get(id).candidates)candidates.set(c.id,c);
      const byLanguage=Object.fromEntries([...langs].map(lang=>[lang,[...candidates.values()].filter(x=>x.language===lang).length]));
      return {familyId:f.familyId,elementId:f.elementId,anchorIds:ids,
        distinctCandidateNativeIds:candidates.size,byLanguage,
        status:ids.length?"unreviewed_anchor_candidates":"no_exact_source_anchor"};
    });
    const contrasts=["6058","168328"].map(id=>discoverNative(reader,id));
    assert.ok(contrasts[0].nodes.some(n=>n.id==="18061"));
    assert.ok(contrasts[1].nodes.some(n=>n.id==="26497"));
    return {schema:"interal-stage44-native-discovery/1",scope:"18 open development families; exact EtymDB anchor proposals only",
      source:{name:"EtymDB 2.1",revision:reader.sourceRevision,fingerprint:reader.fingerprint,
        license:"CC BY-SA 4.0",attribution:"Camille Fourrier and Benoît Sagot, EtymDB; https://github.com/clefourrier/EtymDB"},
      summary:{families:families.length,withExactAnchorCandidates:families.filter(f=>f.anchorIds.length).length,
        proposedAnchors:uniqueIds.length,distinctCandidateNativeIds:new Set(results.flatMap(r=>r.candidates.map(c=>c.id))).size,
        graphEdges:results.reduce((n,r)=>n+r.edges.length,0),allExhaustive:results.every(r=>r.exhaustive),automaticallyConfirmed:0},
      families,anchors,graphs:graphResults,contrasts:contrasts.map(({checkpoint,...r})=>r),
      productionChanged:false,independentTestUsed:false};
  }finally{reader.close()}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url){
  const result=replayNativeSource(process.argv[2]);
  const content=JSON.stringify(result,null,2)+"\n";
  writeFileSync(process.argv[3],content,{flag:"wx"});
  console.log("native discovery "+JSON.stringify({summary:result.summary,families:result.families,
    source:result.source,reportSHA256:createHash("sha256").update(content).digest("hex")}));
}
