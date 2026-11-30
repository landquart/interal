// Explicit editorial bridge for the locked 4.3 development graph.
// A lexeme-level graph node is not automatically proof for every homonymous sense.
// Source: experimental-stage-3.2/reviewed-cases.json, et32:case:007;
// historical-analysis-stage-4.3/reviewed-graph.json, en-act / la-agere.
// These are local editorial IDs, not inferred global 4.2 canonical IDs.
export const reviewedHistoricalBindings=Object.freeze([Object.freeze({
  rowId:"en-act",elementId:"root:interal:ager:act",language:"en",lemma:"act",
  lexemeId:"dictionary:en:act:deed",senseId:"dictionary:en:act:deed:reading",
  gloss:"Something done, deed",anchor:"la-agere",target:"en-act",
  developmentId:"et32:case:007"
})]);

export function checkHistoricalScope(row,node,bindings) {
  if(!node||node.language!==row.language||node.form!==row.lemma)
    throw Error("Stage 4.3 scope mismatch");
  // A genuinely sense-scoped graph node may carry an explicit exact identity.
  if(node.kind==="sense"&&node.lexemeId===row.lexemeId&&
     (node.senseId??node.id)===row.senseId) return;
  const matches=bindings.filter(b=>b.rowId===row.id&&
    ["elementId","language","lemma","lexemeId","senseId","gloss"].every(k=>b[k]===row[k])&&
    b.anchor===row.stage43.anchor&&b.target===row.stage43.target&&
    typeof b.developmentId==="string"&&b.developmentId.length>0&&b.developmentId===row.development);
  if(matches.length!==1) throw Error("Stage 4.3 historical reading binding missing or ambiguous");
}
