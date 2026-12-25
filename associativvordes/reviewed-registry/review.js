// Isolated reviewed overlay; neither mutates nor expands a v5 family.
export function reviewed(db, family) {
  const cell=db[family]??{status:'element_unreviewed',r:[],p:[],c:[],n:[]};
  const barred=['primary_complete','no_associative_support','conflict'].includes(cell.status);
  return {...cell,associative:barred?[]:cell.r,structural:cell.r};
}
export function markWitness(pairs, family, entry) {
  if(!pairs.some(([f,id])=>f===family&&id===entry.lemma_id))return entry;
  return {...entry,components:(entry.components||[]).map(c=>({...c,evidence:(c.evidence||[]).map(e=>
    e.type==='compound_morphology'&&e.source==='candidate_index'&&family==='surface:'+family.split(':')[1]+':'+c.surface&&c.canonical_candidate===c.surface
      ? {...e,reading_qualification:'weak_for_documented_inflection',other_readings_unchanged:true} : e)}))};
}
