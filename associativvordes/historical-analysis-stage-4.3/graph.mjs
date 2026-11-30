import {createHash} from "node:crypto";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";

export const VERSION = "interal-historical-evidence/1";
export const TYPES = Object.freeze([
  "derivation","borrowing","inheritance","attested_ancestry","composition","morphological_alternation","phonetic_change",
  "orthographic_correspondence","present_stem","supine_stem","other_derived_stem","inflection",
  "cognacy","hypothetical_cognacy","alternative_etymology","origin_unspecified","normative_anchor","morphological_relatedness"
]);
const inactive = new Set(["inflection","cognacy","hypothetical_cognacy","alternative_etymology","origin_unspecified","normative_anchor","morphological_relatedness"]);
const historicallyDirected = new Set(["derivation","borrowing","inheritance","attested_ancestry","composition","phonetic_change",
  "present_stem","supine_stem","other_derived_stem","inflection"]);
const stemTypes = new Set(["present_stem","supine_stem","other_derived_stem"]);
const stateSet = new Set(["proven","hypothesized","contradictory","unknown"]);
const nodeKinds = new Set(["lexeme","sense","stem","etymon","head","element","form","affix"]);
const order = (a,b) => a<b?-1:a>b?1:0;
const sorted = rows => [...rows].sort((a,b)=>order(a.id,b.id));
const nonempty = s => typeof s==="string"&&s.trim()!=="";
export const digest = value => createHash("sha256").update(stable(value)).digest("hex");

function index(rows, label) {
  const map = new Map();
  for (const row of rows) {
    if (!nonempty(row.id) || map.has(row.id)) throw Error("Invalid or duplicate "+label+" ID");
    map.set(row.id,row);
  }
  return map;
}

function checkEvidence(ids,evidence) {
  if (!Array.isArray(ids) || !ids.length || new Set(ids).size!==ids.length || ids.some(id=>!evidence.has(id))) {
    throw Error("Missing, duplicate or unknown evidence");
  }
}

function checkAnalysis(a, nodes, evidence) {
  const word = nodes.get(a.node);
  if (!word || !["synchronous","historical","localized_correspondence"].includes(a.mode) || !stateSet.has(a.status) ||
      !Array.isArray(a.segments) || !a.segments.length) throw Error("Invalid analysis");
  checkEvidence(a.evidence,evidence);
  if (a.status==="proven" && !reviewed(a,evidence)) throw Error("Proven analysis requires review");
  const letters = Array.from(word.form.normalize("NFC"));
  let last=0;
  for (const s of a.segments) {
    if (!["base","prefix","suffix","component","ending","linker","unresolved"].includes(s.role) ||
        !nonempty(s.form) || (s.node && !nodes.has(s.node))) throw Error("Invalid segment");
    if(s.role==="unresolved"&&a.mode!=="localized_correspondence") throw Error("Unclassified material requires localized correspondence mode");
    if (s.span===null) {
      if (a.mode!=="historical") throw Error("Unanchored synchronous segment");
      continue;
    }
    if (!Array.isArray(s.span) || s.span.length!==2 ||
        !s.span.every(Number.isSafeInteger)) throw Error("Invalid segment span");
    const [start,end]=s.span;
    if (start<last || end<=start || end>letters.length ||
        (a.mode!=="historical"&&start!==last) ||
        letters.slice(start,end).join("")!==s.form.normalize("NFC")) throw Error("Segment does not match surface");
    last=end;
  }
  if (a.mode!=="historical"&&last!==letters.length) throw Error("Incomplete synchronous analysis");
}

function reviewed(row,evidence) {
  return nonempty(row.review?.reviewer) && nonempty(row.review?.rationale) &&
    row.evidence.some(id=>evidence.get(id).authority==="documentary");
}

function checkTransition(edge,from,to) {
  const t=edge.transition;
  if (!t) return;
  if (t.from!==from.branch || t.to!==to.branch || !["continues","boundary"].includes(t.kind) ||
      !nonempty(t.reason)) throw Error("Invalid branch transition "+edge.id);
}

function blocks(edge,from,to) {
  return inactive.has(edge.type) || edge.direction!=="base_to_result" ||
    edge.transition?.kind==="boundary" ||
    (from.branch!==to.branch && edge.transition?.kind!=="continues");
}

/**
 * The document is a versioned source+review snapshot. Source claims are stored but need review
 * before they become proof edges. Queries accept exact entity IDs only.
 */
export function compileGraph(input) {
  const doc = structuredClone(input);
  const policyVersion=VERSION;
  const nodeRows=sorted(doc.nodes), evidenceRows=sorted(doc.evidence), edgeRows=sorted(doc.edges);
  const analysisRows=sorted(doc.analyses??[]);
  const nodes=index(nodeRows,"node"), evidence=index(evidenceRows,"evidence");
  index(edgeRows,"edge");
  index(analysisRows,"analysis");
  for (const n of nodeRows) {
    if (!nonempty(n.form)||!nonempty(n.language)||!nonempty(n.branch)||!nodeKinds.has(n.kind) ||
        (n.kind==="sense"&&(!nonempty(n.lexemeId)||!nonempty(n.gloss)))) throw Error("Incomplete node "+n.id);
  }
  for (const e of evidenceRows) {
    if (!nonempty(e.source)||!nonempty(e.version)||e.locator==null||
        !["documentary","source_claim","hypothesis"].includes(e.authority)||
        !/^[a-f0-9]{64}$/.test(e.sha256??"")) throw Error("Incomplete evidence "+e.id);
    if (e.raw!==undefined&&digest(e.raw)!==e.sha256) throw Error("Evidence digest mismatch "+e.id);
  }
  const exclusive=new Map();
  const opposites=new Set();
  const orientation=new Set();
  for (const edge of edgeRows) {
    const from=nodes.get(edge.from),to=nodes.get(edge.to);
    if (!from||!to||edge.from===edge.to||!TYPES.includes(edge.type)||!stateSet.has(edge.status) ||
        !["base_to_result","undirected","unknown"].includes(edge.direction)) throw Error("Invalid edge "+edge.id);
    checkEvidence(edge.evidence,evidence);
    if (edge.status==="proven"&&!reviewed(edge,evidence)) throw Error("Proven edge requires documentary review");
    if (edge.status==="proven"&&historicallyDirected.has(edge.type)&&edge.direction!=="base_to_result") throw Error("Proven path edge requires direction");
    if (edge.type==="normative_anchor"&&(from.kind!=="element"||to.kind==="element")) throw Error("Invalid normative anchor");
    if (stemTypes.has(edge.type)&&to.kind!=="stem") throw Error("Stem relationship needs a stem target");
    if (edge.type==="inflection"&&edge.status==="proven"&&to.kind!=="form") throw Error("Inflection needs a form target");
    if (edge.type==="composition"&&edge.status==="proven"&&!nonempty(edge.componentRole)) throw Error("Composition needs a named component role");
    if (edge.surfaceAffixes!==undefined) {
      const {prefixes=[],suffixes=[]}=edge.surfaceAffixes??{};
      if (edge.type!=="derivation"||!Array.isArray(prefixes)||!Array.isArray(suffixes)||
          !prefixes.length&&!suffixes.length||![...prefixes,...suffixes].every(nonempty)) {
        throw Error("Invalid documented surface affixes");
      }
    }
    checkTransition(edge,from,to);
    if (edge.alternativeGroup && ["proven","contradictory"].includes(edge.status)) {
      const alternatives=exclusive.get(edge.alternativeGroup)??new Set();
      alternatives.add(stable([edge.from,edge.to,edge.type,edge.direction]));
      exclusive.set(edge.alternativeGroup,alternatives);
    }
    if (edge.status==="contradictory") opposites.add(stable([edge.from,edge.to,edge.type]));
    if (edge.status==="proven"&&edge.direction==="base_to_result") orientation.add(stable([edge.from,edge.to,edge.type]));
  }
  for (const a of analysisRows) checkAnalysis(a,nodes,evidence);
  const active = new Map(), reviewQueue=new Map();
  const relations = edgeRows.map(edge=>{
    const from=nodes.get(edge.from),to=nodes.get(edge.to);
    const conflict=edge.status==="contradictory" ||
      (edge.alternativeGroup&&exclusive.get(edge.alternativeGroup)?.size>1) ||
      opposites.has(stable([edge.from,edge.to,edge.type])) ||
      (edge.direction==="base_to_result"&&orientation.has(stable([edge.to,edge.from,edge.type])));
    const status=conflict?"contradictory":edge.status;
    const result={...edge,status,reportedStatus:edge.status,pathEligible:status==="proven"&&!blocks(edge,from,to)};
    const map=result.pathEligible?active:reviewQueue;
    const rows=map.get(edge.from)??[];
    rows.push(result);
    map.set(edge.from,rows);
    return result;
  });
  const snapshot={version:policyVersion,nodes:nodeRows,evidence:evidenceRows,edges:edgeRows,analyses:analysisRows};
  const fingerprint=digest(snapshot);
  const cache=new Map();

  function paths({from,to,maxStates=Infinity}) {
    if (!nodes.has(from)||!nodes.has(to)||from===to ||
        (maxStates!==Infinity&&(!Number.isSafeInteger(maxStates)||maxStates<1))) throw Error("Invalid path request");
    const key=stable([from,to,maxStates===Infinity?null:maxStates]);
    if (cache.has(key)) return structuredClone(cache.get(key));
    const stack=[{node:from,visited:new Set([from]),edges:[]}], found=[];
    let explored=0;
    while (stack.length&&explored<maxStates) {
      const state=stack.pop();
      explored++;
      if (state.node===to) {
        const steps=state.edges;
        found.push({steps:steps.map(e=>e.id),evidence:[...new Set(steps.flatMap(e=>e.evidence))].sort(),
          derivations:steps.filter(e=>["derivation","composition"].includes(e.type)).map(e=>({id:e.id,formation:e.formation??null}))});
        continue;
      }
      for (const step of [...(active.get(state.node)??[])].reverse()) {
        if (state.visited.has(step.to)) continue;
        stack.push({node:step.to,visited:new Set([...state.visited,step.to]),edges:[...state.edges,step]});
      }
    }
    const partial=stack.length>0;
    const result={from,to,status:found.length?"proven_path":partial?"partial":"unresolved",exhaustive:!partial,
      explored,paths:found.sort((a,b)=>order(stable(a.steps),stable(b.steps))),
      establishesCorrespondence:false,establishesMembership:false};
    cache.set(key,result);
    return structuredClone(result);
  }

  return {
    fingerprint,
    snapshot:()=>structuredClone(snapshot),
    relations:()=>structuredClone(relations),
    analysis:node=>structuredClone(analysisRows.filter(a=>a.node===node)),
    evidence:ids=>structuredClone(ids.map(id=>evidence.get(id)??null)),
    alternatives:node=>structuredClone(reviewQueue.get(node)??[]),
    paths
  };
}

/** Pass an exact form/sense search result to 4.4 without choosing a national correspondence. */
export function correspondencePacket(graph,{element,anchor,target,maxStates=Infinity}) {
  const nodes=new Map(graph.snapshot().nodes.map(n=>[n.id,n]));
  const normative=nodes.get(element),local=nodes.get(target);
  if (normative?.kind!=="element"||!local) throw Error("Invalid correspondence endpoints");
  const relationshipRows=graph.relations();
  const anchors=relationshipRows.filter(e=>e.type==="normative_anchor"&&e.status==="proven"&&e.from===element&&e.to===anchor);
  const entry={from:element,to:anchor,paths:anchors.map(e=>({steps:[e.id],evidence:e.evidence})),
    status:anchors.length?"attested_anchor":"unresolved"};
  const route=graph.paths({from:anchor,to:target,maxStates});
  const proofIds=new Set([...entry.paths,...route.paths].flatMap(p=>p.steps));
  const relations=relationshipRows.filter(e=>proofIds.has(e.id));
  const pathNodes=new Set([anchor,target,...relations.flatMap(e=>[e.from,e.to])]);
  const alternatives=relationshipRows.filter(e=>!e.pathEligible&&!proofIds.has(e.id)&&pathNodes.has(e.from)&&
    ["hypothesized","contradictory","unknown"].includes(e.status));
  const evidenceIds=[...new Set([...relations,...alternatives].flatMap(e=>e.evidence))].sort();
  return {version:VERSION,element:normative,target:local,entry,route,relations,alternatives,analyses:graph.analysis(target),
    evidence:graph.evidence(evidenceIds),status:entry.paths.length&&route.paths.length?"requires_4_4":"unresolved",
    establishesMembership:false};
}
