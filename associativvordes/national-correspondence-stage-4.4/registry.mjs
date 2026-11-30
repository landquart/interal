import {compileGraph,correspondencePacket,digest} from "../historical-analysis-stage-4.3/graph.mjs";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";
import {formalCandidates,letters} from "./search.mjs";
import {checkHistoricalScope,reviewedHistoricalBindings} from "./historical-scope.mjs";
import {createHistoricalDiscovery} from "./historical-discovery.mjs";
import {deriveAlignment} from "./documented-alignment.mjs";

export const CONTROL_LANGUAGES=Object.freeze(["en","de","fr","es","it","ru"]);
const languages=new Set(CONTROL_LANGUAGES);
const roles={root:["base","component"],preposition:["base","prefix","component"],affix:["prefix","suffix"]};
const changes=new Set(["vowel_alternation","vowel_loss","vowel_insertion","consonant_change","cluster_change",
  "orthography","supine","derived_stem","grammar","gemination","degemination","prothesis"]);
const vowel=s=>/^[aeiouyаеёиоуыэюя]$/iu.test(s.normalize("NFD").replace(/\p{M}/gu,""));
const consonant=s=>/^\p{L}\p{M}*$/u.test(s)&&!vowel(s);
const text=s=>typeof s==="string"&&s.trim().length>0;
const scope=r=>stable([r.elementId,r.language,r.lexemeId,r.senseId]);
const segmentText=(stem,span)=>Array.from(stem.normalize("NFC")).slice(...span).join("");

function index(rows,name) {
  const result=new Map();
  for(const row of rows) {
    if(!text(row.id)||result.has(row.id)) throw Error("Duplicate or invalid "+name);
    result.set(row.id,row);
  }
  return result;
}
function evidenceRefs(refs,sources) {
  if (!Array.isArray(refs)||!refs.length||refs.some(ref=>!sources.has(ref))) throw Error("Missing documented evidence");
}

function alignment(from,to,ops,sources,exception,deformation=false) {
  if (!Array.isArray(ops)||!ops.length) return {locality:null,structure:null,reflexes:[]};
  let f="",t="",locality=true,structure=true;
  const reflexes=[];
  for (const op of ops) {
    const [type,before,after,ref,pairs]=op;
    if(typeof before!=="string"||typeof after!=="string"||(!before&&!after)) throw Error("Invalid alignment segment");
    const left=letters(before),right=letters(after);
    if(type==="retain") {
      if(before!==after) throw Error("Unequal retained segment");
      left.forEach((x,i)=>{if(consonant(x)) reflexes.push([letters(f).length+i,letters(t).length+i]);});
    } else {
      if(!(changes.has(type)||type==="erosion"&&deformation)||before===after) throw Error("Invalid documented change");
      evidenceRefs([ref],sources);
      const documentedCluster=["cluster_change","supine","derived_stem","orthography"].includes(type);
      const literalLocal=Math.max(left.length,right.length)<=1||
        documentedCluster&&left.length>0&&right.length>0&&[...left,...right].every(consonant)||
        type==="gemination"&&left.length===1&&right.length===2&&right.every(x=>x===left[0])||
        type==="degemination"&&left.length===2&&right.length===1&&left.every(x=>x===right[0])&&consonant(right[0]);
      locality &&= type!=="erosion"&&(literalLocal || (type==="grammar"&&exception!==undefined));
      if(type==="vowel_loss"&&!(left.length===1&&vowel(left[0])&&!right.length)||
         ["vowel_insertion","prothesis"].includes(type)&&!(!left.length&&right.length===1&&vowel(right[0]))||
         type==="vowel_alternation"&&!(left.length===1&&right.length===1&&[...left,...right].every(vowel))||
         type==="consonant_change"&&!(left.length===1&&right.length===1&&[...left,...right].every(consonant))) {
        throw Error("Operation type disagrees with segments");
      }
      let prev=[-1,-1];
      for(const pair of pairs??[]) {
        const [i,j]=pair;
        if(!Number.isSafeInteger(i)||!Number.isSafeInteger(j)||i<=prev[0]||(type==="degemination"?j<prev[1]:j<=prev[1])||
           !left[i]||!right[j]||!consonant(left[i])||!consonant(right[j])) throw Error("Invalid consonant reflex");
        reflexes.push([letters(f).length+i,letters(t).length+j]);
        prev=pair;
      }
      if(type==="degemination"&&!(left.length===2&&right.length===1&&left.every(x=>x===right[0])&&consonant(right[0]))) throw Error("Invalid degemination");
      structure &&= left.every((x,i)=>!consonant(x)||(pairs??[]).some(p=>p[0]===i));
    }
    f+=before;t+=after;
  }
  if(f!==from||t!==to) throw Error("Alignment does not reproduce both forms");
  return {locality,structure,reflexes};
}

function buildGraph(base,document,sources,elements,historicalBindings) {
  const nodes=new Map(base.nodes.map(n=>[n.id,n]));
  const edges=[...base.edges],analyses=[...(base.analyses??[])];
  const evidence=[...base.evidence,...[...sources.values()].map(s=>{
    const raw={url:s.url,summary:s.summary};
    return {id:s.id,source:s.name,version:s.version,locator:s.locator,raw,sha256:digest(raw),authority:"documentary"};
  })];
  for(const e of elements.values()) {
    if(nodes.has(e.id)&&nodes.get(e.id).form!==e.form) throw Error("Normative ID form mismatch");
    if(!nodes.has(e.id)) nodes.set(e.id,{id:e.id,kind:"element",language:"interal",form:e.form,branch:e.id});
  }
  const reviewed={reviewer:"Stage 4.4 documentary review",rationale:"Exact form and reading as recorded in the evidence register."};
  for(const row of document.rows) {
    const branch=nodes.get(row.elementId).branch;
    for(const [i,h] of (row.history??[]).entries()) {
      if(!text(h.form)||!text(h.language)) throw Error("Invalid history node");
      const id=row.id+":history:"+i;
      nodes.set(id,{id,language:h.language,form:h.form,kind:h.kind??"lexeme",branch});
      const from=i===0?row.elementId:row.id+":history:"+(i-1);
      evidenceRefs(h.evidence,sources);
      edges.push({id:row.id+":edge:"+i,from,to:id,type:i===0?"normative_anchor":h.relation,
        direction:i===0?"undirected":"base_to_result",status:"proven",evidence:h.evidence,review:reviewed,
        ...(h.componentRole?{componentRole:h.componentRole}:{})});
    }
    if(row.stage43) {
      const n=nodes.get(row.stage43.target);
      checkHistoricalScope(row,n,historicalBindings);
    } else {
      const id=row.id+":target";
      const targetBranch=row.contrastHistory?.branch??branch;
      if(row.contrastHistory&&row.history?.length) throw Error("Competing branch cannot receive a normative route");
      nodes.set(id,{id,kind:"sense",language:row.language,form:row.lemma,branch:targetBranch,
        lexemeId:row.lexemeId,gloss:row.gloss,...(row.identityScoped===true?{senseId:row.senseId}:{})});
      if(row.contrastHistory){
        const h=row.contrastHistory;
        if(![h.branch,h.form,h.language].every(text)||h.branch===branch) throw Error("Invalid distinct branch");
        evidenceRefs(h.evidence,sources);
        const contrastId=row.id+":contrast-ancestor";
        nodes.set(contrastId,{id:contrastId,kind:"etymon",language:h.language,form:h.form,branch:targetBranch});
        edges.push({id:row.id+":contrast-edge",from:contrastId,to:id,type:"attested_ancestry",direction:"base_to_result",status:"proven",evidence:h.evidence,review:reviewed});
      }
      if(row.history?.length) {
        evidenceRefs(row.routeEvidence,sources);
        edges.push({id:row.id+":last",from:row.id+":history:"+(row.history.length-1),to:id,type:row.routeType,
          direction:"base_to_result",status:"proven",review:reviewed,evidence:row.routeEvidence});
      }
    }
    if(row.parts) {
      evidenceRefs(row.morphology,sources);
      let offset=0;
      const segments=row.parts.map(([role,form])=>{
        const start=offset;offset+=Array.from(form).length;
        return {role,form,span:[start,offset]};
      });
      analyses.push({id:row.id+":boundary",node:row.stage43?.target??row.id+":target",
        mode:row.boundaryMode??"synchronous",status:"proven",segments,evidence:row.morphology,review:reviewed});
    }
  }
  return compileGraph({nodes:[...nodes.values()],edges,evidence,analyses});
}

export function createRegistry(input,baseGraph,{historicalBindings=reviewedHistoricalBindings}={}) {
  if(!Array.isArray(historicalBindings)) throw Error("Invalid historical reading bindings");
  const data=structuredClone(input);
  const elements=index(data.elements,"element"),sources=index(data.sources,"source"),rows=index(data.rows,"record");
  const byScope=new Map(), exceptions=index(data.exceptions??[],"exception");
  for(const source of sources.values()) if(![source.name,source.version,source.locator,source.url,source.summary].every(text)) throw Error("Incomplete source");
  for(const e of elements.values()) if(!Object.hasOwn(roles,e.kind)||!text(e.form)||(e.kind!=="root"&&!text(e.function))) throw Error("Invalid element");
  for(const row of rows.values()) {
    if(!elements.has(row.elementId)||!languages.has(row.language)||![row.lexemeId,row.senseId,row.lemma,row.gloss,row.nationalForm].every(text)) {
      throw Error("Incomplete correspondence scope");
    }
    const key=scope(row),list=byScope.get(key)??[];
    if(list.some(x=>x.nationalForm===row.nationalForm)) throw Error("Duplicate scoped national form");
    list.push(row);byScope.set(key,list);
    if(row.span&&(!Array.isArray(row.span)||row.span.length!==2||!row.span.every(Number.isSafeInteger)||
       row.span[0]<0||row.span[1]<=row.span[0]||row.span[1]>Array.from(row.lemma.normalize("NFC")).length||
       segmentText(row.lemma,row.span)!==(row.surface??row.nationalForm))) throw Error("Span does not locate reviewed surface");
    if(row.morphology) evidenceRefs(row.morphology,sources);
    const scopedOperationSources=new Set([...(row.morphology??[]),...(row.routeEvidence??[]),
      ...(row.history??[]).flatMap(h=>h.evidence??[]),...(row.contrastHistory?.evidence??[]),
      ...(row.exclusion?.evidence??[]),...(row.deformationEvidence?.evidence??[]),
      ...(row.functional?.evidence??[]),...(exceptions.get(row.exception)?.evidence??[])]);
    for(const op of (row.operations??[]).concat(row.realization??[])){
      if(op[0]!=="retain"&&!scopedOperationSources.has(op[3]))
        throw Error("Operation evidence must belong to this reviewed reading");
    }
    for(const [field,operationField,from,to,phase] of [["operationEvidence","operations",elements.get(row.elementId).form,row.nationalForm,"normative"],["surfaceOperationEvidence","realization",row.nationalForm,row.surface??row.nationalForm,"surface"]]){
      if(row[field]===undefined)continue;
      if(row[operationField]!==undefined)throw Error("Cannot combine supplied and discovered alignment");
      const permitted=new Set([...(row.morphology??[]),...(row.routeEvidence??[]),...(row.history??[]).flatMap(h=>h.evidence??[]),...(row.contrastHistory?.evidence??[])]);
      const result=deriveAlignment({from,to,assertions:row[field],scope:row,sourceIds:[...permitted].filter(id=>sources.has(id)),phase});
      (row.alignmentDiscovery??={})[phase]=result;
      if(result.status==="unique")row[operationField]=result.alignments[0];
      else if(row.reviewState!=="contradictory")row.reviewState="incomplete";
    }
    if(row.candidateEvidence!==undefined)evidenceRefs(row.candidateEvidence,sources);
    if(row.branchEvidence!==undefined){
      const b=row.branchEvidence;
      if(!row.contrastHistory||b.scope!==key||!text(b.rationale)||b.separateMorphologicalBase!==true||
        row.stage43||row.history?.length) throw Error("Distinct branch evidence must be scoped to a reviewed contrast");
      evidenceRefs(b.evidence,sources);
      if(!b.evidence.every(id=>row.contrastHistory.evidence.includes(id)))throw Error("Distinct branch evidence must support the contrast");
    }
    if(row.deformationEvidence!==undefined){
      const d=row.deformationEvidence;
      if(d.absenceOfLocalizableReflex!==true||!text(d.rationale)||!text(d.scope)||d.scope!==key)
        throw Error("Deformation evidence must describe the absence of a localizable reflex in the exact reading");
      evidenceRefs(d.evidence,sources);
    }
    if(row.exclusion) {
      if(!["deformed","accidental","different_branch"].includes(row.exclusion.kind)||!text(row.exclusion.reason)) throw Error("Invalid exclusion");
      evidenceRefs(row.exclusion.evidence,sources);
    }
    if(row.functional) evidenceRefs(row.functional.evidence,sources);
  }
  for(const e of exceptions.values()) {
    const row=rows.get(e.rowId);
    if(!row||e.elementId!==row.elementId||e.scope!==scope(row)||e.nationalForm!==row.nationalForm||!text(e.reason)) throw Error("Exception scope mismatch");
    evidenceRefs(e.evidence,sources);
  }
  const graph=buildGraph(baseGraph,data,sources,elements,historicalBindings);
  const relationships=index(graph.relations(),"historical relation");
  const decisions=new Map();
  function evaluate(row) {
    const element=elements.get(row.elementId);
    const exception=row.exception===undefined?undefined:exceptions.get(row.exception);
    if(row.exception&&exception?.rowId!==row.id) throw Error("Exception belongs to another reading");
    const historical=row.stage43||row.history?.length?correspondencePacket(graph,{element:row.elementId,
      anchor:row.stage43?.anchor??row.id+":history:0",target:row.stage43?.target??row.id+":target"}):null;
    const paradigm=(row.paradigmRelations??[]).map(id=>{
      const relation=relationships.get(id);
      if(!relation||relation.from!==historical?.entry.to||relation.status!=="proven"||
         !["present_stem","supine_stem","other_derived_stem"].includes(relation.type)) {
        throw Error("Paradigm evidence must come from the reviewed historical anchor");
      }
      return relation;
    });
    const a=alignment(element.form,row.nationalForm,row.operations,sources,exception,row.exclusion?.kind==="deformed"||row.deformationEvidence!==undefined);
    const realized=row.surface===undefined||row.surface===row.nationalForm ? {locality:true,structure:true}
      :alignment(row.nationalForm,row.surface,row.realization,sources,exception);
    const localized=Boolean(row.span&&(historical?.analyses??graph.analysis(row.id+":target")).some(x=>
      x.status==="proven"&&["synchronous","localized_correspondence"].includes(x.mode)&&x.segments.some(s=>roles[element.kind].includes(s.role)&&
        s.span?.[0]===row.span[0]&&s.span?.[1]===row.span[1]&&s.form===(row.surface??row.nationalForm))));
    const functional=row.functional ? row.functional.nationalFunction===element.function : null;
    const functionalRequired=element.kind!=="root";
    const combine=(a,b)=>a===null||b===null?null:a&&b;
    const checks={locality:combine(a.locality,realized.locality),structuralPreservation:combine(a.structure,realized.structure),
      morphology:Boolean(historical?.status==="requires_4_4"&&row.morphology?.length),localizable:localized,functional};
    const documentedDeformation=Boolean(row.deformationEvidence&&historical?.status==="requires_4_4"&&historical.route.paths.length&&
      checks.morphology&&!localized&&a.structure===false&&row.operations?.some(op=>op[0]==="erosion"));
    let status,reason;
    if(row.reviewState==="contradictory"||historical?.alternatives.some(x=>x.status==="contradictory")) {
      status="unresolved";reason="conflicting_evidence";
    } else if(row.reviewState==="incomplete") {
      status="unresolved";reason=!checks.morphology?"documented_morphological_route_missing":!localized?"morphological_boundary_missing":
        functionalRequired&&functional!==true?"different_or_unproven_function":
        checks.locality!==true||checks.structuralPreservation!==true?"documented_local_alignment_missing":"review_incomplete";
    } else if(row.branchEvidence&&!row.exclusion) {
      const contrast=graph.paths({from:row.id+":contrast-ancestor",to:row.id+":target"});
      if(contrast.status==="proven_path"&&contrast.exhaustive&&!historical?.route.paths.length){
        status="different_branch";reason="documented_distinct_morphological_base";
      }else{status="unresolved";reason="contrast_route_incomplete";}
    } else if(row.deformationEvidence&&documentedDeformation&&!row.exclusion) {
      status="deformed";reason="documented_structural_erosion_without_localizable_reflex";
    } else if(row.deformationEvidence&&!documentedDeformation&&!row.exclusion) {
      status="unresolved";reason="deformation_evidence_requires_consistent_route_and_structural_loss";
    } else if(row.exclusion) {
      if(row.exclusion.kind==="deformed"&&(!historical?.route.paths.length||localized||a.structure!==false)) {
        throw Error("Deformation requires a retained historical route and documented loss of consonant support");
      }
      status=row.exclusion.kind;reason=row.exclusion.reason;
    } else if(checks.locality===true&&checks.structuralPreservation===true&&checks.morphology&&localized&&(!functionalRequired||functional===true)) {
      status="confirmed";reason="documented_finite_correspondence";
    } else {
      status=row.reviewState==="incomplete"?"unresolved":"unsupported";
      reason=!checks.morphology?"documented_morphological_route_missing":!localized?"morphological_boundary_missing":
        functionalRequired&&functional!==true?"different_or_unproven_function":"documented_local_alignment_missing";
    }
    const evidence=[...new Set([...(row.morphology??[]),...(row.exclusion?.evidence??[]),
      ...(row.functional?.evidence??[]),...(exception?.evidence??[]),...(row.deformationEvidence?.evidence??[]),...(row.branchEvidence?.evidence??[]),...(row.candidateEvidence??[]),
      ...(row.operationEvidence??[]).concat(row.surfaceOperationEvidence??[]).map(o=>o.evidenceId),
      ...(row.operations??[]).concat(row.realization??[]).filter(o=>o[3]).map(o=>o[3])])].sort().map(k=>sources.get(k));
    return {id:row.id,elementId:element.id,normativeForm:element.form,kind:element.kind,
      language:row.language,lexemeId:row.lexemeId,senseId:row.senseId,lemma:row.lemma,gloss:row.gloss,
      nationalForm:row.nationalForm,surface:row.surface??row.nationalForm,span:row.span??null,
      transformations:row.operations??[],surfaceRealization:row.realization??[],reflexes:a.reflexes,
      ...(row.alignmentDiscovery?{alignmentDiscovery:row.alignmentDiscovery}:{}),
      historical,...(row.contrastHistory?{contrastHistory:{...row.contrastHistory,route:graph.paths({from:row.id+":contrast-ancestor",to:row.id+":target"})}}:{}),paradigm,paradigmEvidence:graph.evidence([...new Set(paradigm.flatMap(e=>e.evidence))].sort()),
      checks,exception:exception??null,evidence,status,reason,
      ...(row.deformationEvidence?{deformationEvidence:row.deformationEvidence}:{}),...(row.branchEvidence?{branchEvidence:row.branchEvidence}:{}),establishesMembership:false};
  }
  for(const row of rows.values()) decisions.set(row.id,evaluate(row));
  const validScope=request=>[request.elementId,request.language,request.lexemeId,request.senseId].every(text);
  const get=request=>{
    const row=validScope(request)?(byScope.get(scope(request))??[]).find(row=>row.nationalForm===request.nationalForm):undefined;
    if(!row||request.lemma!==undefined&&request.lemma!==row.lemma||
       request.span!==undefined&&stable(request.span)!==stable(row.span??null)) return {status:"unsupported",reason:"unreviewed_exact_scope",establishesMembership:false};
    return structuredClone(decisions.get(row.id));
  };
  function discover(request) {
    const element=elements.get(request.elementId);
    if(!element||!languages.has(request.language)||!text(request.lemma)) throw Error("Invalid candidate request");
    const detailed=validScope(request)?byScope.get(scope(request))??[]:[];
    const documented=detailed.filter(r=>r.lemma===request.lemma)
      .filter(r=>decisions.get(r.id).status==="confirmed").map(r=>({...get(r),channel:"documented"}));
    const form=element.kind==="affix"?element.form.replace(/^-|-$/g,""):element.form;
    return {formal:formalCandidates(form,request.lemma,request.language),documented};
  }
  const grouped=()=>({confirmed:[...decisions.values()].filter(r=>r.status==="confirmed"),
    rejected:[...decisions.values()].filter(r=>["deformed","accidental","different_branch"].includes(r.status)),
    pending:[...decisions.values()].filter(r=>["unsupported","unresolved"].includes(r.status))});
  return {get,discover,discoverHistorical:createHistoricalDiscovery(graph),snapshot:()=>structuredClone(grouped()),graphFingerprint:graph.fingerprint,
    registryFingerprint:digest({graph:graph.fingerprint,data}),historicalBindingFingerprint:digest(historicalBindings)};
}

export {scope};
