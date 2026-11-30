const graphemes = new Intl.Segmenter(undefined,{granularity:"grapheme"});
export const letters = (value) => [...graphemes.segment(value.normalize("NFC"))].map(x=>x.segment);

export function approximateLimit(length) {
  if (!Number.isSafeInteger(length)||length<0) throw Error("Invalid root length");
  if (length<4) return null;
  if (length<=5) return 1;
  if (length<=8) return 2;
  return Math.max(2,Math.floor(length/4));
}

export function distance(left,right) {
  let previous=Array.from({length:right.length+1},(_,i)=>i);
  for(const [i,l] of left.entries()) {
    const row=[i+1];
    for(const [j,r] of right.entries()) row.push(Math.min(previous[j+1]+1,row[j]+1,previous[j]+Number(l!==r)));
    previous=row;
  }
  return previous[right.length];
}

export function formalCandidates(root,word,language) {
  const source=letters(root), target=letters(word);
  if (!source.length || !source.every(x=>/^\p{L}\p{M}*$/u.test(x))) throw Error("Expected lexical element");
  const normalized=source.map(x=>x.toLocaleLowerCase(language));
  const limit=approximateLimit(source.length)??0;
  const codepoints=[0];
  for(const unit of target) codepoints.push(codepoints.at(-1)+Array.from(unit).length);
  const out=[];
  for(let start=0;start<target.length;start++) {
    for(let len=Math.max(1,source.length-limit);len<=source.length+limit&&start+len<=target.length;len++) {
      const part=target.slice(start,start+len);
      if (!part.every(x=>/^\p{L}\p{M}*$/u.test(x))) continue;
      const edits=distance(normalized,part.map(x=>x.toLocaleLowerCase(language)));
      if(edits<=limit) out.push({form:part.join(""),span:[codepoints[start],codepoints[start+len]],distance:edits,
        channel:edits===0?"exact_search":"approximate_search",establishesCorrespondence:false});
    }
  }
  return out;
}
