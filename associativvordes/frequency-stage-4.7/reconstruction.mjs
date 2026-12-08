// Stage 03: evidence-conserving reconstruction, independent of IO/scoring.
// The caller must verify original bytes and evidence receipts before constructing a package.
export const METHOD_VERSION = 'lemma-reconstruction/1';
const ok=(b,m)=>{if(!b)throw Error(m)};
const str=x=>typeof x==='string'&&x.trim().length>0;
const int=x=>Number.isSafeInteger(x)&&x>=0;
const num=x=>Number.isFinite(x)&&x>=0;
const hash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x);
export const nfc=s=>{ok(str(s),'empty identity');return s.normalize('NFC')};
export const lexemeKey=x=>JSON.stringify([nfc(x.language),nfc(x.lemma),nfc(x.pos),nfc(x.lexemeId)]);
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const scale=(v,N)=>v===null?null:v*1e6/N;
export function thresholdDecision([lo,hi],t){ok(num(t)&&t>0,'threshold');return lo>=t?'pass':hi!==null&&hi<t?'fail':'undetermined'}
export function logChoose(N,k){if(k<0||k>N)return -Infinity;k=Math.min(k,N-k);let s=0;for(let j=1;j<=k;j++)s+=Math.log(N-k+j)-Math.log(j);return s}
function hyperTail(N,K,m,x,right){let l=Math.max(0,m-(N-K)),h=Math.min(m,K);let a=right?Math.max(l,x):l,b=right?h:Math.min(h,x);if(a>b)return 0;let lp=logChoose(K,a)+logChoose(N-K,m-a)-logChoose(N,m),max=lp,sum=1;for(let j=a;j<b;j++){lp+=Math.log(K-j)+Math.log(m-j)-Math.log(j+1)-Math.log(N-K-m+j+1);if(lp>max){sum=sum*Math.exp(max-lp)+1;max=lp}else sum+=Math.exp(lp-max)}return Math.min(1,Math.exp(max)*sum)}
export function finiteBounds(N,m,x,alpha){ok(int(N)&&int(m)&&int(x)&&x<=m&&m<=N&&alpha>0&&alpha<1,'invalid sample');if(m===N)return {bounds:[x,x],method:'census'};if(m===0)return {bounds:[0,N],method:'logical'};if(m>2000){let e=Math.sqrt(Math.log(2/alpha)/(2*m));return {bounds:[Math.max(x,Math.ceil(N*(x/m-e)-1e-8)),Math.min(N-m+x,Math.floor(N*(x/m+e)+1e-8))],method:'hoeffding_without_replacement'}}let l=x,r=N-m+x;while(l<r){let k=l+Math.floor((r-l)/2);if(hyperTail(N,k,m,x,true)>=alpha/2-1e-12)r=k;else l=k+1}let lo=l;l=x;r=N-m+x;while(l<r){let k=l+Math.ceil((r-l)/2);if(hyperTail(N,k,m,x,false)>=alpha/2-1e-12)l=k;else r=k-1}return {bounds:[lo,l],method:'hypergeometric_inversion'}}
function proof(x){ok(x&&str(x.locator)&&str(x.description)&&hash(x.sha256),'missing evidence receipt');return x}
function checkIdentity(x,lang){ok(x&&x.language===lang&&str(x.lemma)&&str(x.pos)&&str(x.lexemeId),'invalid lexeme identity');return lexemeKey(x)}
function normalizedRows(rows){const seen=new Map();for(let row of rows){ok(str(row.massId),'missing mass id');let canonical=JSON.stringify(row);if(seen.has(row.massId)){ok(seen.get(row.massId)===canonical,'conflicting repeated mass');continue}seen.set(row.massId,canonical); }return [...seen.values()].map(s=>JSON.parse(s)).sort((a,b)=>cmp(a.massId,b.massId))}
export function buildReconstruction(source,pkg,stats={}){
  ok(source&&str(source.id)&&hash(source.sha256)&&str(source.language),'source lock identity');
  if(!pkg)return {receipt:{sourceId:source.id,availability:'unavailable',reason:'original_evidence_package_missing',methodVersion:METHOD_VERSION},lookup:()=>unknown('original_evidence_package_missing')};
  ok(pkg.schema===METHOD_VERSION&&pkg.sourceId===source.id&&pkg.sourceSHA256===source.sha256&&pkg.language===source.language,'stale/mismatched package');
  ok(hash(pkg.originalSHA256)&&str(pkg.originalVersion)&&str(pkg.originalURL),'original provenance');
  proof(pkg.denominatorProof);proof(pkg.tokenizationProof); // denominatorProof may document published normalization when denominator is unknown
  const N=pkg.denominator;
  ok((int(N)&&N>0)||(N===null&&pkg.partitionUnit==='ipm'),'invalid original denominator');
  const ids=new Map(),idByStable=new Map();
  for(let x of pkg.identities??[]){let k=checkIdentity(x,source.language);ok(!ids.has(k)&&!idByStable.has(x.lexemeId),'duplicate identity');ids.set(k,x);idByStable.set(x.lexemeId,k)}
  const complete=new Map();
  for(let item of pkg.completeLexemes??[]){ok(idByStable.has(item.lexemeId)&&!complete.has(item.lexemeId),'bad completeness claim');complete.set(item.lexemeId,proof(item.proof))}
  const cutoff=new Map();
  for(let item of pkg.censoredLexemes??[]){ok(idByStable.has(item.lexemeId)&&!cutoff.has(item.lexemeId)&&!complete.has(item.lexemeId)&&int(N)&&num(item.upperCount)&&item.upperCount<=N,'bad censorship claim');cutoff.set(item.lexemeId,{upperCount:item.upperCount,proof:proof(item.proof)})}
  const index=new Map(),mass=new Set(),origRows=new Set(),globalSampleOccurrences=new Set();let total=0,unknownMass=0,alphaUsed=0,normalizedMass=0,roundedMass=0;let rows=0;
  const put=(id,v)=>{if(!index.has(id))index.set(id,[]);index.get(id).push(v)};
  for(let row of normalizedRows(pkg.rows??[])){
    ok(!mass.has(row.massId),'duplicate mass');mass.add(row.massId);rows++;proof(row.proof);
    ok(['native_count','native_ipm','aggregate_ipm','surface_count','aggregate_count'].includes(row.kind),'invalid row type');
    ok(str(row.originalRowId)&&!origRows.has(row.originalRowId),'duplicate original row');origRows.add(row.originalRowId);
    if(row.kind==='native_ipm'||row.kind==='aggregate_ipm'){
      ok(num(row.ipm)&&row.ipm<=1e6&&num(row.roundingHalfWidth)&&row.roundingHalfWidth<=1e6,'invalid normalized frequency');if(row.kind==='native_ipm'){ok(idByStable.has(row.lexemeId),'unmapped native identity');proof(row.identityProof)}else{ok(Array.isArray(row.candidates)&&new Set(row.candidates).size===row.candidates.length&&row.candidates.every(id=>idByStable.has(id)),'invalid candidates');if(row.candidates.length)proof(row.candidateProof)}
      ok(pkg.partitionUnit==='ipm','mixed partition units');
      let lo=Math.max(0,row.ipm-row.roundingHalfWidth),hi=Math.min(1e6,row.ipm+row.roundingHalfWidth);
      normalizedMass+=row.ipm;roundedMass+=row.roundingHalfWidth;
      // Even published zero/rounded numbers retain original precision; no invented count.
      for(let id of row.kind==='native_ipm'?[row.lexemeId]:row.candidates)put(id,{massId:row.massId,logical:[row.kind==='native_ipm'?lo:0,hi],point:null,ci:null,unit:'ipm',proof:row.proof,kind:row.kind,rawIpm:row.ipm,roundingHalfWidth:row.roundingHalfWidth});
      continue;
    }
    ok(pkg.partitionUnit==='count','mixed partition units');ok(int(row.count)&&row.count<=N,'invalid original count');total+=row.count;
    if(row.kind==='native_count'){
      ok(idByStable.has(row.lexemeId),'unmapped native identity');proof(row.identityProof);
      put(row.lexemeId,{massId:row.massId,logical:[row.count,row.count],point:row.count,ci:null,unit:'count',proof:row.proof,kind:row.kind});
      continue;
    }
    if(row.kind==='surface_count')nfc(row.form);
    let candidates=row.candidates??[];ok(Array.isArray(candidates)&&new Set(candidates).size===candidates.length&&candidates.every(id=>idByStable.has(id)),'invalid candidates');
    if(row.candidateProof)proof(row.candidateProof);
    if(candidates.length)ok(row.candidateProof,'unproved candidate mapping');
    const known=new Map();let allocated=0;
    for(let a of row.allocations??[]){ok(candidates.includes(a.lexemeId)&&!known.has(a.lexemeId)&&int(a.count),'invalid allocation');proof(a.proof);known.set(a.lexemeId,a.count);allocated+=a.count}
    ok(allocated<=row.count,'double allocation');
    const sample=row.sample;let samples=new Map(),m=0;
    if(sample){
      // Sampling is on the unallocated remainder only, not the entire pool.
      ok(sample.population===row.count-allocated&&sample.originalSHA256===pkg.originalSHA256&&sample.design==='srs_without_replacement','invalid sampling frame');proof(sample.proof);
      ok(Array.isArray(sample.observations),'invalid observations');let seen=new Set();
      for(let ob of sample.observations){ok(str(ob.occurrenceId)&&!seen.has(ob.occurrenceId),'duplicate sampled occurrence');seen.add(ob.occurrenceId);ok(!globalSampleOccurrences.has(ob.occurrenceId),'sample occurrence assigned across multiple pools');globalSampleOccurrences.add(ob.occurrenceId);ok(ob.lexemeId===null||candidates.includes(ob.lexemeId),'unknown sampled identity');proof(ob.proof);samples.set(ob.lexemeId,(samples.get(ob.lexemeId)??0)+1)}
      m=seen.size;ok(m>0&&m<=sample.population,'sample size');
      ok(sample.alpha>0&&sample.alpha<1,'invalid sample alpha');alphaUsed+=sample.alpha;
    }
    const residual=row.count-allocated-m;
    // Unclassified sample labels remain unallocated; do not make a false absence.
    const unlabeled=samples.get(null)??0;
    unknownMass+=residual+unlabeled;
    for(let id of candidates){let k=known.get(id)??0,x=samples.get(id)??0;
      let lo=k+x,hi=k+x+residual+unlabeled,point=null,ci=null;
      if(sample&&unlabeled===0&&row.candidateProof){
        const alpha=sample.alpha/Math.max(1,candidates.length),f=finiteBounds(sample.population,m,x,alpha);
        point=k+sample.population*x/m;ci={bounds:f.bounds.map(v=>v+k),alpha,method:f.method,sampleSize:m,population:sample.population};
      }
      put(id,{massId:row.massId,logical:[lo,hi],point,ci,unit:'count',kind:row.kind,proof:row.proof,known:k,sampled:x,sampleSize:m});
    }
  }
  ok(['count','ipm'].includes(pkg.partitionUnit),'invalid partition unit');
  ok(pkg.partitionUnit!=='count'||total<=N,'counts exceed source denominator');
  ok(pkg.partitionUnit!=='ipm'||normalizedMass-roundedMass<=1e6+1e-8,'normalized partition exceeds full mass');
  ok(alphaUsed<=.05+1e-12,'source alpha budget exceeded');
  if(pkg.partitionComplete===true){proof(pkg.partitionProof);ok(pkg.partitionUnit==='count'?total===N:Math.abs(normalizedMass-1e6)<=roundedMass+1e-8,'incomplete declared partition')}
  // If a target is censored, observed rows conflict with the certified absence.
  for(let id of cutoff.keys())ok(!index.has(id),'censored target has observed mass');
  stats.rows=(stats.rows??0)+rows;stats.indexedLexemes=(stats.indexedLexemes??0)+index.size;
  function lookup(query){
    stats.queries=(stats.queries??0)+1;
    ok(query&&query.language===source.language&&str(query.lexemeId)&&str(query.lemma),'invalid query identity');const id=query.lexemeId;const mapped=idByStable.get(id);if(!mapped)return unknown('identity_not_mapped');const knownIdentity=ids.get(mapped);const k=checkIdentity({...query,pos:query.pos??knownIdentity.pos},source.language);if(k!==mapped)return unknown('identity_not_mapped');
    const entries=index.get(id)??[];stats.visited=(stats.visited??0)+entries.length;
    const all=complete.has(id),cens=cutoff.get(id);
    if(cens)return record('bounded',[0,scale(cens.upperCount,N)],{reason:'documented_censoring',completeness:'censored',evidence:[cens.proof],denominator:N});
    if(!entries.length&&!all)return unknown('form_inventory_or_coverage_unknown');
    let lo=0,hi=0,rawLo=0,rawHi=0,point=0,cl=0,ch=0,hasStat=false,pointValid=true,ciValid=true,alpha=0;
    for(let e of entries){let f=e.unit==='count'?v=>scale(v,N):v=>v;lo+=f(e.logical[0]);hi+=f(e.logical[1]);if(e.unit==='count'){rawLo+=e.logical[0];rawHi+=e.logical[1]}if(e.logical[0]===e.logical[1]){point+=f(e.logical[0]);cl+=f(e.logical[0]);ch+=f(e.logical[1])}else if(e.ci){hasStat=true;point+=f(e.point);cl+=f(e.ci.bounds[0]);ch+=f(e.ci.bounds[1]);alpha+=e.ci.alpha}else{pointValid=false;ciValid=false}}
    hi=all?Math.min(1e6,hi):null;
    if(pkg.partitionUnit==='count'){lo=scale(rawLo,N);hi=all?scale(Math.min(N,rawHi),N):null}const logical=[lo,hi];ok(hi===null||lo<=hi+1e-8,'invalid total range');
    const exact=all&&entries.every(e=>e.logical[0]===e.logical[1]);
    // Statistical estimates are research candidates; logical interval alone goes to scoreSources.
    const estimate=all&&hasStat&&pointValid&&ciValid?{pointIpm:point,confidenceIntervalIpm:[Math.max(lo,cl),Math.min(hi,ch)],confidenceAtLeast:1-alpha,acceptedForProduction:false}:null;
    const status=exact?'exact':estimate?'estimated':hi!==null||lo>0?'bounded':'unknown';
    return record(status,logical,{denominator:N,countBounds:pkg.partitionUnit==='count'?[rawLo,hi===null?null:Math.min(N,rawHi)]:null,completeness:all?'verified_target_inventory':'unknown',reason:all?'documented_target_inventory':'missing_target_completeness',estimate,evidence:entries,completenessProof:complete.get(id)??null,positiveProven:lo>0,originalSHA256:pkg.originalSHA256,originalVersion:pkg.originalVersion,originalURL:pkg.originalURL,identityKey:k});
  }
  return {receipt:{sourceId:source.id,sourceSHA256:source.sha256,availability:'verified_package',originalSHA256:pkg.originalSHA256,methodVersion:METHOD_VERSION,denominator:N,rows,partitionUnit:pkg.partitionUnit,observedCount:pkg.partitionUnit==='count'?total:null,unallocatedObservedCount:pkg.partitionUnit==='count'?unknownMass:null,unobservedCount:pkg.partitionUnit==='count'?N-total:null,alphaUsed,completeTargets:complete.size,censoredTargets:cutoff.size},lookup}
}
function record(reconstructionStatus,ipm,extra={}){return {reconstructionStatus,ipm,estimate:null,evidence:[],positiveProven:false,completeness:'unknown',...extra}}
function unknown(reason){return record('unknown',[0,null],{reason})}
export function normalizeSourceObservation(source,result){
  return {sourceId:source.id,sourceSHA256:source.sha256,category:source.category,coverage:source.coverage,cutoffIpm:source.cutoffIpm,methodVersion:METHOD_VERSION,...result,status:result.positiveProven?'positive':result.reconstructionStatus==='exact'&&result.ipm[1]===0?'observed_zero':result.reconstructionStatus==='unknown'?'coverage_unknown':'identity_unresolved',matches:[]}
}
