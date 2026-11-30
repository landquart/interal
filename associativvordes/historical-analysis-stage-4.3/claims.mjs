import {stable,id} from "../lexical-identity-stage-4.2/identity.mjs";
import {digest} from "./graph.mjs";

const lexicalOrigins = {
  der:"origin_unspecified", "der(p)":"derivation", "der(s)":"derivation",
  inh:"inheritance", bor:"borrowing", cog:"cognacy", "cmpd+bor":"composition",
};
const wikiTypes = {
  bor:"borrowing", "bor+":"borrowing", lbor:"borrowing", slbor:"borrowing", inh:"inheritance",
  der:"origin_unspecified", derived:"origin_unspecified", etymon:"origin_unspecified",
  compound:"composition", com:"composition", confix:"composition", affix:"derivation", af:"derivation",
  prefix:"derivation", suffix:"derivation", "back-form":"derivation", "back-formation":"derivation",
  doublet:"cognacy", cognate:"cognacy", cogn:"cognacy", "possibly derived from":"hypothetical_cognacy",
  "alternative form of":"orthographic_correspondence", "alt form":"orthographic_correspondence",
  "alternative etymology":"alternative_etymology", "form of":"inflection", "inflection of":"inflection",
};
const morphTypes = {direct_derivation:"derivation",compounding:"composition",
  morphological_relatedness:"morphological_relatedness",inflection:"inflection"};

function sourceRecord(source,version,locator,raw,lineage=null) {
  const sha256=digest(raw);
  return {id:id("stage43-source",source,version,locator,sha256),source,version,locator,raw,sha256,
    lineage,authority:"source_claim"};
}
function claim(e,slot,rawType,type,participants,direction) {
  return {id:id("stage43-claim",e.id,slot),evidence:e.id,locator:slot,rawType:rawType??null,
    type:type??"origin_unspecified",participants,direction,status:"source_claim",
    requiresSenseAlignment:true,establishesPath:false};
}

export function etymdbClaim(raw,version) {
  const evidence=sourceRecord("EtymDB",version,raw.locator,raw,"Wiktionary");
  const direction=raw.type==="cog"?"undirected":raw.type==="cmpd+bor"?"complex_published_group":"published_parent_to_child";
  return {evidence,claims:[claim(evidence,"relation",raw.type,lexicalOrigins[raw.type],
    {child:raw.child.nativeId,parents:raw.parents.map(x=>x.nativeId),group:raw.group?.nativeId??null},direction)]};
}

export function wikiClaims(observation) {
  const {raw,revision,locator}=observation;
  const evidence=sourceRecord("Wiktextract",revision,locator,raw,"Wiktionary");
  const claims=(raw.etymology_templates??[]).map((t,i)=>{
    const type=wikiTypes[t.name];
    // Source wording and all named/positional args remain on the evidence. The sense of
    // a referenced article must be resolved before even an explicit direction is usable.
    const direction=["bor","bor+","lbor","slbor","inh","prefix","suffix","back-form","back-formation"].includes(t.name)
      ?"template_base_to_result":type==="cognacy"?"undirected":"unknown";
    return claim(evidence,"etymology_templates:"+i,t.name,type,{article:observation.recordId,args:t.args??{}},direction);
  });
  for (const [i,s] of (raw.senses??[]).entries()) {
    for (const [j,form] of (s.form_of??[]).entries()) claims.push(claim(evidence,`senses:${i}:form_of:${j}`,
      "form_of","inflection",{article:observation.recordId,form},"reported_base_to_form"));
    for (const [j,form] of (s.alt_of??[]).entries()) claims.push(claim(evidence,`senses:${i}:alt_of:${j}`,
      "alt_of","orthographic_correspondence",{article:observation.recordId,form},"unknown"));
  }
  for (const [i,item] of (raw.derived??[]).entries()) claims.push(claim(evidence,"derived:"+i,"derived",
    "origin_unspecified",{article:observation.recordId,item},"unknown"));
  for (const [i,item] of (raw.forms??[]).entries()) claims.push(claim(evidence,"forms:"+i,"listed_form",
    "origin_unspecified",{article:observation.recordId,item},"unknown"));
  if (raw.etymology_text!==undefined||raw.etymology_texts!==undefined||raw.etymology_links!==undefined) {
    claims.push(claim(evidence,"etymology_context","etymology_context",null,{article:observation.recordId},"unknown"));
  }
  return {evidence,claims};
}

export function vasmerClaims(observation) {
  const evidence=sourceRecord("Vasmer",observation.revision,observation.locator,observation.raw,"Vasmer digital edition");
  return {evidence,claims:[claim(evidence,"article","article_context",null,{article:observation.recordId},"unknown")]};
}

export function morphologyClaims(record) {
  const b=record.body;
  if (!b?.normalized || b.establishes_membership!==false) throw Error("Invalid morphology source envelope");
  const evidence=sourceRecord(b.source,b.revision,{artifact:b.artifact,row:b.raw_locator},record,
    b.normalized.claims.map(x=>x.lineage??null));
  const claims=b.normalized.claims.map((c,i)=>claim(evidence,"claims:"+i,c.type,morphTypes[c.type],
    {participants:c.participants??null,sources:c.sources??null,target:c.target??null,
      primaryParent:c.primary_parent??null,parameters:c.parameters??null},
    c.direction==="directed"?(c.sources&&c.target?"published_sources_to_target":"published_participants_order"):c.direction??"unknown"));
  if (b.normalized.inflection) claims.push(claim(evidence,"inflection","inflection","inflection",
    b.normalized.inflection,"reported_base_to_form"));
  return {evidence,claims};
}

export function mergeClaims(groups) {
  const evidence=new Map(), claims=new Map();
  for (const g of groups) {
    evidence.set(g.evidence.id,g.evidence);
    for (const c of g.claims) {
      const old=claims.get(c.id);
      if (old&&stable(old)!==stable(c)) throw Error("Conflicting immutable source claim");
      claims.set(c.id,c);
    }
  }
  function sorted(map) {return [...map.values()].sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:0);}
  return {evidence:sorted(evidence),claims:sorted(claims)};
}

// Import a source edge only after a reviewer has bound both native IDs to exact
// scoped nodes. Multi-parent and untyped claims need separate adjudication.
export function bindReviewedEtymDB(group,binding,documentary) {
  const [raw,...others]=group.claims;
  if (!raw||others.length||group.evidence.source!=="EtymDB"||
      !["inheritance","borrowing","derivation"].includes(raw.type)||
      raw.direction!=="published_parent_to_child"||
      raw.participants.parents.length!==1||raw.participants.parents[0]!==binding.parentNativeId||
      raw.participants.child!==binding.childNativeId||group.evidence.locator.line!==binding.physicalLine||
      documentary.authority!=="documentary") throw Error("Source binding does not match the reviewed native record");
  return {id:binding.id,from:binding.from,to:binding.to,type:raw.type,direction:"base_to_result",status:"proven",
    evidence:[group.evidence.id,documentary.id],review:binding.review,
    sourceClaimId:raw.id,nativeEndpoints:{parent:binding.parentNativeId,child:binding.childNativeId}};
}
