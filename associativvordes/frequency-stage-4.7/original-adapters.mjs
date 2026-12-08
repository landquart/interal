// Explicit recipe, original-byte provenance, no guessing of corpus column meanings.
export const ADAPTER_VERSION='original-adapters/1';
const ok=(b,m)=>{if(!b)throw Error(m)};
const norm=s=>{ok(typeof s==='string','nonstring field');return s.normalize('NFC')};
const num=(v,comma=false)=>{v=String(v).trim();if(comma)v=v.replace(',','.');ok(/^\d+(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(v),'invalid numeric field '+v);let n=Number(v);ok(Number.isFinite(n)&&n>=0,'invalid numeric field');return n};
export function splitDelimited(line,separator){
  if(separator==='space')return line.trim().split(/\s+/);
  ok(typeof separator==='string'&&separator.length===1,'invalid separator');let out=[],field='',quoted=false,closed=false;
  for(let i=0;i<line.length;i++){let ch=line[i];if(quoted){if(ch==='"'&&line[i+1]==='"'){field+='"';i++}else if(ch==='"'){quoted=false;closed=true}else field+=ch}
    else if(ch===separator){out.push(field);field='';closed=false}
    else if(ch==='"'&&!field&&!closed){quoted=true}
    else{ok(!closed,'text after closing quote');field+=ch}}
  ok(!quoted,'multiline/unclosed quoted record unsupported; convert losslessly with documented adapter');out.push(field);return out;
}
function proof(p){ok(p&&typeof p.locator==='string'&&typeof p.description==='string'&&/^[a-f0-9]{64}$/.test(p.sha256),'missing mapping proof');return p}
function lookupKey(fields,columns){return JSON.stringify(columns.map(c=>norm(String(fields[c]??''))))}
function mappingIndex(mappings){const m=new Map();for(let x of mappings??[]){ok(Array.isArray(x.key)&&!m.has(JSON.stringify(x.key.map(norm))),'duplicate mapping');proof(x.proof);m.set(JSON.stringify(x.key.map(norm)),x)}return m}
export function makeTableAdapter(recipe){
  ok(['surface_count','native_count','native_ipm','aggregate_count','aggregate_ipm'].includes(recipe.kind),'invalid recipe kind');
  ok(Array.isArray(recipe.keyColumns)&&recipe.keyColumns.length>0&&recipe.valueColumn!==undefined,'explicit column mapping required');proof(recipe.formatProof);
  const isIpm=recipe.kind.endsWith('_ipm');let generated=recipe.formInventory?compileFormInventory(recipe.formInventory,recipe.inventoryProof):[];if(generated.length)ok(recipe.kind==='surface_count'&&recipe.keyColumns.length===1,'form inventory requires single exact form key');const map=mappingIndex(generated);for(let [key,m] of mappingIndex(recipe.mappings)){if(map.has(key)){let prior=map.get(key);ok((m.candidates??[]).every(x=>prior.candidates.includes(x))&&prior.candidates.every(x=>(m.candidates??[]).includes(x)),'explicit mapping conflicts with generated competition');map.set(key,{...prior,...m})}else map.set(key,m)}const seenGroups=new Map(),rows=[];
  if(isIpm)ok(Number.isFinite(recipe.roundingHalfWidth)&&recipe.roundingHalfWidth>=0,'rounding precision required');
  let headers=null,unknown=0,unknownWidth=0,accepted=0,rawRows=0,duplicates=0,mapped=0;
  function accept(raw,lineNumber){
    let line=raw.replace(/^\uFEFF/,'').replace(/\r$/,'');if(!line.trim()||(recipe.commentPrefix&&line.startsWith(recipe.commentPrefix)))return;
    if(recipe.skipLines&&lineNumber<=recipe.skipLines)return;
    let a=splitDelimited(line,recipe.separator);
    if(recipe.header&&!headers){headers=a;ok(new Set(headers).size===headers.length,'duplicate column names');return}
    const fields=headers?Object.fromEntries(headers.map((h,i)=>[h,a[i]])):a;
    if(headers)ok(a.length===headers.length,'column count mismatch at '+lineNumber);
    for(let k of [...recipe.keyColumns,recipe.valueColumn])ok(Object.hasOwn(fields,k)&&fields[k]!==undefined,'missing column at '+lineNumber);
    let value=num(fields[recipe.valueColumn],recipe.decimalComma===true);if(!isIpm)ok(Number.isSafeInteger(value),'noninteger original count');else ok(value<=1e6,'IPM > one million');
    rawRows++;let key=lookupKey(fields,recipe.keyColumns),m=map.get(key);
    // Repeated native lemma totals may be collapsed only by an explicit documented group.
    // A group proof must explain why all rows are repeated views of one mass.
    let repeat=m?.repeatGroup;
    if(repeat){proof(m.repeatProof);ok(typeof repeat==='string'&&repeat.length,'empty repeat group');if(seenGroups.has(repeat)){let prior=seenGroups.get(repeat);ok(prior.value===value&&prior.key===key,'conflicting repeated mass');duplicates++;return}seenGroups.set(repeat,{value,key})}
    accepted++;
    if(!m){unknown+=value;if(isIpm)unknownWidth+=recipe.roundingHalfWidth;return}
    mapped++;
    const id=repeat?'group:'+repeat:'line:'+lineNumber;
    let base={massId:id,originalRowId:id,proof:m.proof,kind:recipe.kind};
    if(isIpm){base.ipm=value;base.roundingHalfWidth=recipe.roundingHalfWidth;if(m.lexemeId){base.kind='native_ipm';base.lexemeId=m.lexemeId;base.identityProof=proof(m.identityProof)}else{base.kind='aggregate_ipm';base.candidates=m.candidates??[];base.candidateProof=m.proof}}
    else{base.count=value;if(recipe.kind==='native_count'&&m.lexemeId){base.lexemeId=m.lexemeId;base.identityProof=proof(m.identityProof)}else{base.kind=recipe.kind==='surface_count'?'surface_count':'aggregate_count';if(base.kind==='surface_count')base.form=norm(String(fields[recipe.keyColumns[0]]));base.candidates=m.candidates??[];base.candidateProof=m.proof;base.candidateProofs=m.candidateProofs??[];base.allocations=m.allocations??[];if(m.samplesByOriginalRow?.[id])base.sample=m.samplesByOriginalRow[id]}}
    rows.push(base);
  }
  function finish(){if(recipe.header)ok(headers,'missing header');if(unknown>0||unknownWidth>0)rows.push(isIpm?{massId:'unmapped',originalRowId:'unmapped',kind:'aggregate_ipm',ipm:unknown,roundingHalfWidth:unknownWidth,candidates:[],proof:recipe.formatProof}:{massId:'unmapped',originalRowId:'unmapped',kind:'aggregate_count',count:unknown,candidates:[],proof:recipe.formatProof});
    return {rows,receipt:{rawRows,accepted,mapped,duplicates,unmappedMass:unknown,partitionUnit:isIpm?'ipm':'count'}}}
  return {accept,finish};
}
export function makeConlluAdapter(recipe){
  proof(recipe.formatProof);ok(Array.isArray(recipe.excludedUPOS)&&Array.isArray(recipe.keyColumns)&&recipe.keyColumns.length,'explicit tokenization and identity key required');
  ok(recipe.keyColumns.every(x=>['FORM','LEMMA','UPOS','XPOS','FEATS','MISC'].includes(x)),'unsupported key field');
  const map=mappingIndex(recipe.mappings),groups=new Map();let total=0,unmapped=0,rawTokens=0;
  function accept(raw,lineNumber){let line=raw.replace(/\r$/,'');if(!line||line.startsWith('#'))return;let a=line.split('\t');ok(a.length===10,'bad CoNLL-U line '+lineNumber);if(!/^\d+$/.test(a[0])){ok(/^\d+[-.]\d+$/.test(a[0]),'invalid token id');return}rawTokens++;if(recipe.excludedUPOS.includes(a[3]))return;total++;let key=lookupKey({FORM:a[1],LEMMA:a[2],UPOS:a[3],XPOS:a[4],FEATS:a[5],MISC:a[9]},recipe.keyColumns),m=map.get(key);if(!m){unmapped++;return}let e=groups.get(key)??{m,count:0};e.count++;groups.set(key,e)}
  function finish(){let rows=[];for(let [key,{m,count}] of [...groups.entries()].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0)){let base={massId:'tag:'+key,originalRowId:'tag:'+key,count,proof:m.proof};if(m.lexemeId)rows.push({...base,kind:'native_count',lexemeId:m.lexemeId,identityProof:proof(m.identityProof)});else rows.push({...base,kind:'aggregate_count',candidates:m.candidates??[],candidateProof:m.proof})}
    if(unmapped)rows.push({massId:'unmapped',originalRowId:'unmapped',kind:'aggregate_count',count:unmapped,candidates:[],proof:recipe.formatProof});
    return {rows,receipt:{rawTokens,accepted:total,unmappedMass:unmapped,partitionUnit:'count'}}}
  return {accept,finish};
}
export function makeOriginalAdapter(recipe){return recipe.format==='conllu'?makeConlluAdapter(recipe):recipe.format==='table'?makeTableAdapter(recipe):(()=>{throw Error('unsupported/unverified original format')})()}

// Forms are expanded only from an explicitly documented paradigm or form list.
// The caller supplies all competing dictionary identities, not just target lexemes.
export function compileFormInventory(entries,inventoryProof){
  proof(inventoryProof);const forms=new Map(),seen=new Set();
  for(let entry of entries){ok(typeof entry.lexemeId==='string'&&entry.lexemeId.length&&!seen.has(entry.lexemeId),'duplicate/missing form inventory lexeme');seen.add(entry.lexemeId);proof(entry.proof);
    let list=(entry.forms??[]).map(norm);
    for(let paradigm of entry.paradigms??[]){proof(paradigm.proof);ok(typeof paradigm.stem==='string'&&Array.isArray(paradigm.affixes),'invalid paradigm');for(let affix of paradigm.affixes){ok(typeof affix.prefix==='string'&&typeof affix.suffix==='string','invalid affix');list.push(norm(affix.prefix+paradigm.stem+affix.suffix))}}
    for(let variant of entry.variants??[]){proof(variant.proof);list.push(norm(variant.form))}
    for(let f of new Set(list)){ok(f.length>0,'empty form');let e=forms.get(f)??{key:[f],candidates:[],proof:inventoryProof,candidateProofs:[]};e.candidates.push(entry.lexemeId);e.candidateProofs.push(entry.proof);forms.set(f,e)}
  }
  return [...forms.values()].sort((a,b)=>a.key[0]<b.key[0]?-1:a.key[0]>b.key[0]?1:0).map(e=>({...e,candidates:e.candidates.sort()}))
}
export function makeContextSampler({sourceSHA256,seed,requests,frameProof}){
  proof(frameProof);ok(/^[a-f0-9]{64}$/.test(sourceSHA256)&&Number.isSafeInteger(seed)&&seed>=0&&seed<=4294967295,'invalid source or seed');
  let state=seed>>>0;
  function random(){state=(state+0x9e3779b9)>>>0;let z=state;z=Math.imul(z^(z>>>16),0x21f0aaad);z=Math.imul(z^(z>>>15),0x735a2d97);return (z^(z>>>15))>>>0}
  function uniform(n){ok(n>0&&n<=4294967296,'sampling population exceeds PRNG range');let r,limit=Math.floor(4294967296/n)*n;do{r=random()}while(r>=limit);return r%n}
  let map=new Map(),occurrences=new Set();
  for(let r of requests){let f=norm(r.form);ok(!map.has(f)&&Number.isSafeInteger(r.population)&&r.population>=0&&Number.isSafeInteger(r.sampleSize)&&r.sampleSize>=0&&r.sampleSize<=r.population,'invalid sample request');map.set(f,{...r,form:f,seen:0,records:[]})}
  function accept(ob){ok(ob.sourceSHA256===sourceSHA256&&typeof ob.occurrenceId==='string'&&ob.occurrenceId.length,'invalid occurrence provenance');let r=map.get(norm(ob.form));if(!r)return;ok(!occurrences.has(ob.occurrenceId),'duplicate candidate occurrence');occurrences.add(ob.occurrenceId);r.seen++;if(r.records.length<r.sampleSize)r.records.push(ob);else{let j=uniform(r.seen);if(j<r.sampleSize)r.records[j]=ob}}
  function finish(){return [...map.values()].map(r=>{ok(r.seen===r.population,'context frame count mismatch for '+r.form);return {form:r.form,population:r.population,sampleSize:r.records.length,sourceSHA256,seed,design:'srs_without_replacement',frameProof,selected:r.records.sort((a,b)=>a.occurrenceId<b.occurrenceId?-1:a.occurrenceId>b.occurrenceId?1:0),annotationRequired:true}})}
  return {accept,finish};
}
