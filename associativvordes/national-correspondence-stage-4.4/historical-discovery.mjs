import {correspondencePacket} from "../historical-analysis-stage-4.3/graph.mjs";

const languages=new Set(["en","de","fr","es","it","ru"]);
const kinds=new Set(["lexeme","sense","affix"]);
const nonempty=s=>typeof s==="string"&&s.trim().length>0;
const canonical=s=>s.normalize("NFC");

// Independent discovery channel: graph edges generate candidates, never permissions.
// Querying a spelling retrieves every distinct graph target of that spelling.
export function createHistoricalDiscovery(graph) {
  const snapshot=graph.snapshot(),nodes=new Map(snapshot.nodes.map(n=>[n.id,n]));
  const anchors=new Map(),byLanguage=new Map();
  for(const relation of graph.relations()){
    if(relation.type!=="normative_anchor"||relation.status!=="proven") continue;
    const set=anchors.get(relation.from)??new Set();
    set.add(relation.to);anchors.set(relation.from,set);
  }
  for(const node of snapshot.nodes){
    if(!languages.has(node.language)||!kinds.has(node.kind)) continue;
    const list=byLanguage.get(node.language)??[];
    list.push(node);byLanguage.set(node.language,list);
  }
  return function discover({elementId,language,lemma,targetId,lexemeId,senseId,maxStates=Infinity}){
    if(nodes.get(elementId)?.kind!=="element"||!languages.has(language)||
      (lemma!==undefined&&!nonempty(lemma))||(targetId!==undefined&&!nonempty(targetId))||
      ((lexemeId!==undefined||senseId!==undefined)&&(!nonempty(lexemeId)||!nonempty(senseId)))||
      (maxStates!==Infinity&&(!Number.isSafeInteger(maxStates)||maxStates<1))) throw Error("Invalid historical candidate query");
    const targets=(byLanguage.get(language)??[]).filter(n=>
      (targetId===undefined||n.id===targetId)&&(lemma===undefined||canonical(n.form)===canonical(lemma)));
    const candidates=[],unresolved=[];
    let exhaustive=true,attempted=0;
    for(const target of targets){
      for(const anchor of anchors.get(elementId)??[]){
        if(anchor===target.id) continue;
        const packet=correspondencePacket(graph,{element:elementId,anchor,target:target.id,maxStates});
        attempted++;
        if(!packet.route.exhaustive) exhaustive=false;
        const exactScope=target.kind==="sense"&&nonempty(senseId)&&target.lexemeId===lexemeId&&
          (target.senseId??target.id)===senseId;
        const candidate={elementId,language,lemma:target.form,targetId:target.id,anchorId:anchor,
          scope:exactScope?"exact_graph_sense":target.kind==="sense"?"unbound_graph_sense":"lexeme_or_affix_only",
          packet,possibleBoundaries:packet.analyses.filter(a=>["synchronous","localized_correspondence"].includes(a.mode)&&a.status==="proven"),
          status:"requires_review",establishesCorrespondence:false,establishesMembership:false};
        if(packet.status==="requires_4_4") candidates.push(candidate);
        else if(!packet.route.exhaustive||packet.alternatives.length||targetId!==undefined) unresolved.push(candidate);
      }
    }
    return {elementId,language,graphFingerprint:graph.fingerprint,attempted,exhaustive,
      hasDocumentedAnchor:anchors.has(elementId),candidates,unresolved,establishesMembership:false};
  };
}
