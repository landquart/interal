import {normalize} from "../lexical-identity-stage-4.2/identity.mjs";

// Attach a 4.2 identity only by exact IDs. Similar spellings and old routes do not
// decide which sense the historical analysis describes.
export function scopeIdentity(registry,node,{lexemeId,senseId}) {
  const snapshot=registry.snapshot();
  const lexeme=snapshot.lexemes.find(x=>x.id===lexemeId);
  const sense=snapshot.senses.find(x=>x.id===senseId);
  const lemma=snapshot.lemmas.find(x=>x.id===lexeme?.lemmaId);
  if (!lexeme||sense?.lexemeId!==lexeme.id||lexeme.language!==node.language||
      normalize(node.language,node.form).canonical!==lemma?.canonical) throw Error("Exact lexical scope mismatch");
  return {lexemeId,senseId,heads:registry.heads(lexemeId,senseId).filter(x=>x.status==="confirmed")};
}
