// Derive offsets only when a reviewed relation specifies the actual surface
// affixes and the surface can be reconstructed without editing its base.
export function surfaceFromDerivation(graph,edgeId) {
  const e=graph.relations().find(edge=>edge.id===edgeId);
  if (e?.type!=="derivation"||!e.pathEligible) return {status:"unresolved",segments:[]};
  if (!e.surfaceAffixes) return {status:"historical_or_unsegmented",segments:[],evidence:e.evidence};
  const nodes=new Map(graph.snapshot().nodes.map(n=>[n.id,n]));
  const {prefixes=[],suffixes=[]}=e.surfaceAffixes;
  const parts=[
    ...prefixes.map(form=>({role:"prefix",form})),{role:"base",form:nodes.get(e.from).form},
    ...suffixes.map(form=>({role:"suffix",form}))
  ].map(p=>({...p,form:p.form.normalize("NFC")}));
  if (parts.map(p=>p.form).join("")!==nodes.get(e.to).form.normalize("NFC")) {
    return {status:"historical_or_unsegmented",segments:[],evidence:e.evidence};
  }
  let offset=0;
  const segments=parts.map(p=>{
    const start=offset;
    offset+=Array.from(p.form).length;
    return {...p,span:[start,offset]};
  });
  return {status:"documented_surface",segments,evidence:e.evidence};
}
