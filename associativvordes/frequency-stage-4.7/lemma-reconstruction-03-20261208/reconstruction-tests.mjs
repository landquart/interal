export function runTests(api,lock,legacyLookup,scoreSources){
const {buildReconstruction,finiteBounds,thresholdDecision,normalizeSourceObservation,lexemeKey}=api;const H='a'.repeat(64),P={sha256:H,locator:'fixture:1',description:'synthetic evidence'};
let tests=[];function test(name,fn){try{fn();tests.push({name,pass:true})}catch(e){tests.push({name,pass:false,error:String(e)})}}
function eq(a,b){if(JSON.stringify(a)!==JSON.stringify(b))throw Error(JSON.stringify({actual:a,expected:b}))}
function near(a,b){if(Math.abs(a-b)>1e-9)throw Error(a+' != '+b)}
function throws(f){let yes=false;try{f()}catch{yes=true}if(!yes)throw Error('expected exception')}
const mk=(s,l,p,id)=>({language:s.language,lemma:l,pos:p,lexemeId:id});
const mkPkg=(s,ids,rows,extra={})=>({schema:'lemma-reconstruction/1',sourceId:s.id,sourceSHA256:s.sha256,language:s.language,originalSHA256:H,originalVersion:'fixture-v1',originalURL:'fixture:synthetic',denominator:10000000,denominatorProof:P,tokenizationProof:P,partitionUnit:'count',identities:ids,completeLexemes:ids.map(x=>({lexemeId:x.lexemeId,proof:P})),rows,...extra});
const row=(id,kind,rest)=>({massId:id,originalRowId:id,kind,proof:P,...rest});
const native=(id,l,count)=>row(id,'native_count',{lexemeId:l,count,identityProof:P});
const surf=(id,count,candidates,rest={})=>row(id,'surface_count',{form:id,count,candidates,candidateProof:P,...rest});
const s=lock.sources[0],a=mk(s,'lead','NOUN','a'),b=mk(s,'lead','NOUN','b'),c=mk(s,'lead','VERB','c');
test('NFC only',()=>{eq(lexemeKey(mk(s,'cafe\u0301','NOUN','z')),lexemeKey(mk(s,'café','NOUN','z')));if(lexemeKey(mk(s,'Café','NOUN','z'))===lexemeKey(mk(s,'café','NOUN','z')))throw Error('case merged')});
test('native exact count; full denominator not cleaned total',()=>{let x=buildReconstruction(s,mkPkg(s,[a],[native('r','a',31)]));eq(x.lookup(a).ipm,[3.1,3.1]);eq(x.lookup(a).reconstructionStatus,'exact');eq(x.receipt.unobservedCount,9999969)});
test('same-POS homonyms not duplicated',()=>{let x=buildReconstruction(s,mkPkg(s,[a,b,c],[surf('lead',40,['a','b','c'],{allocations:[{lexemeId:'a',count:10,proof:P},{lexemeId:'b',count:11,proof:P},{lexemeId:'c',count:19,proof:P}]})]));eq([a,b,c].map(q=>x.lookup(q).ipm),[[1,1],[1.1,1.1],[1.9,1.9]])});
test('unresolved aggregate never exact for each homonym',()=>{let x=buildReconstruction(s,mkPkg(s,[a,b],[surf('lead',40,['a','b'])]));eq([a,b].map(q=>x.lookup(q).ipm),[[0,4],[0,4]]);eq(x.lookup(a).reconstructionStatus,'bounded');eq(x.receipt.unallocatedObservedCount,40)});
test('absence with incomplete inventory unknown',()=>{let x=buildReconstruction(s,mkPkg(s,[a],[],{completeLexemes:[]}));eq(x.lookup(a).ipm,[0,null])});
test('proven exhaustive zero',()=>{let x=buildReconstruction(s,mkPkg(s,[a],[]));eq(x.lookup(a).ipm,[0,0]);eq(x.lookup(a).reconstructionStatus,'exact')});
test('partial inventory positive but no finite upper',()=>{let x=buildReconstruction(s,mkPkg(s,[a],[native('r','a',10)],{completeLexemes:[]}));eq(x.lookup(a).ipm,[1,null])});
test('documented censorship',()=>{let x=buildReconstruction(s,mkPkg(s,[a],[],{completeLexemes:[],censoredLexemes:[{lexemeId:'a',upperCount:4,proof:P}]}));eq(x.lookup(a).ipm,[0,.4])});
test('source unavailable',()=>eq(buildReconstruction(s,null).lookup(a).ipm,[0,null]));
test('semantic query without POS resolves only by authoritative stable identity',()=>{let x=buildReconstruction(s,mkPkg(s,[a],[native('r','a',5)]));let {pos,...q}=a;eq(x.lookup(q).ipm,[.5,.5]);eq(x.lookup({...q,lexemeId:'missing'}).ipm,[0,null]);eq(x.lookup({...q,lemma:'wrong'}).ipm,[0,null])});
test('wrong lexeme identity',()=>eq(buildReconstruction(s,mkPkg(s,[a],[native('r','a',5)])).lookup({...a,pos:'VERB'}).ipm,[0,null]));
test('orthographic case not merged',()=>eq(buildReconstruction(s,mkPkg(s,[a],[native('r','a',5)])).lookup({...a,lemma:'Lead'}).ipm,[0,null]));
test('accent not merged',()=>eq(buildReconstruction(s,mkPkg(s,[a],[native('r','a',5)])).lookup({...a,lemma:'léad'}).ipm,[0,null]));
test('overallocated form rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a,b],[surf('lead',10,['a','b'],{allocations:[{lexemeId:'a',count:10,proof:P},{lexemeId:'b',count:10,proof:P}]})]))));
test('repeated identical native mass deduplicated',()=>{let r=native('r','a',4);eq(buildReconstruction(s,mkPkg(s,[a],[r,r])).lookup(a).ipm,[.4,.4])});
test('conflicting duplicate mass rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[native('r','a',4),native('r','a',5)]))));
test('duplicated original row rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[native('r','a',4),{...native('s','a',4),originalRowId:'r'}]))));
test('negative count rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[native('r','a',-1)]))));
test('count exceeds N rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a,b],[native('r','a',6000000),native('s','b',6000000)]))));
test('missing denominator rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[],{denominator:null}))));
test('stale source rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[],{sourceSHA256:'b'.repeat(64)}))));
test('unproved candidate mapping rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[{...surf('lead',4,['a']),candidateProof:null}]))));
test('normalized original rounded frequency',()=>{let r=row('r','native_ipm',{lexemeId:'a',ipm:3.2,roundingHalfWidth:.0005,identityProof:P});let x=buildReconstruction(s,mkPkg(s,[a],[r],{partitionUnit:'ipm'})).lookup(a);eq(x.reconstructionStatus,'bounded');near(x.ipm[0],3.1995);near(x.ipm[1],3.2005);eq(x.countBounds,null)});
test('normalized totals excessive rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a,b],[row('r','native_ipm',{lexemeId:'a',ipm:600000,roundingHalfWidth:0,identityProof:P}),row('s','native_ipm',{lexemeId:'b',ipm:600000,roundingHalfWidth:0,identityProof:P})],{partitionUnit:'ipm'}))));
const sample=(pop,labels,alpha=.05)=>({population:pop,originalSHA256:H,design:'srs_without_replacement',alpha,proof:P,observations:labels.map((lexemeId,i)=>({occurrenceId:'o'+i,lexemeId,proof:P}))});
test('sample estimate separate from logical bounds',()=>{let x=buildReconstruction(s,mkPkg(s,[a,b],[surf('lead',100,['a','b'],{sample:sample(100,['a','a','b','b','b','b','b','b','b','b'])})]));let r=x.lookup(a);eq(r.ipm,[.2,9.2]);eq(r.reconstructionStatus,'estimated');near(r.estimate.pointIpm,2);eq(r.estimate.acceptedForProduction,false);if(r.estimate.confidenceIntervalIpm[0]<r.ipm[0]||r.estimate.confidenceIntervalIpm[1]>r.ipm[1])throw Error('CI outside logical');eq(x.receipt.unallocatedObservedCount,90)});
test('sample unknown labels not reassigned',()=>{let x=buildReconstruction(s,mkPkg(s,[a,b],[surf('lead',10,['a','b'],{sample:sample(10,['a',null,'b'])})]));eq(x.lookup(a).ipm,[.1,.9]);eq(x.lookup(a).estimate,null)});
test('sample census exact',()=>{let x=buildReconstruction(s,mkPkg(s,[a,b],[surf('lead',3,['a','b'],{sample:sample(3,['a','b','b'])})]));eq(x.lookup(b).ipm,[.2,.2]);eq(x.lookup(b).reconstructionStatus,'exact')});
test('cross-corpus sample rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[surf('lead',10,['a'],{sample:{...sample(10,['a']),originalSHA256:'b'.repeat(64)}})]))));
test('duplicate sample occurrence rejected',()=>{let v=sample(10,['a','a']);v.observations[1].occurrenceId=v.observations[0].occurrenceId;throws(()=>buildReconstruction(s,mkPkg(s,[a],[surf('lead',10,['a'],{sample:v})])))});
test('alpha budget rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[surf('lead',10,['a'],{sample:sample(10,['a'],.04)}),surf('leads',10,['a'],{sample:{...sample(10,['a'],.04),observations:[{occurrenceId:'unique2',lexemeId:'a',proof:P}]}})]))));
test('duplicate occurrence across pools rejected',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[surf('lead',10,['a'],{sample:sample(10,['a'],.02)}),surf('leads',10,['a'],{sample:sample(10,['a'],.02)})]))));
test('published normalized frequency with undocumented N preserves null denominator',()=>{let r=row('r','native_ipm',{lexemeId:'a',ipm:3.2,roundingHalfWidth:.0005,identityProof:P});let x=buildReconstruction(s,mkPkg(s,[a],[r],{partitionUnit:'ipm',denominator:null})).lookup(a);eq(x.denominator,null);eq(x.countBounds,null);near(x.ipm[0],3.1995)});
test('hypergeometric census and zero sample',()=>{eq(finiteBounds(10,10,3,.05).bounds,[3,3]);eq(finiteBounds(10,0,0,.05).bounds,[0,10])});
test('hypergeom exhaustive finite coverage',()=>{function choose(n,k){if(k<0||k>n)return 0;let p=1;for(let i=1;i<=k;i++)p*= (n-i+1)/i;return p}for(let N=2;N<=14;N++)for(let m=1;m<=N;m++)for(let K=0;K<=N;K++){let cov=0;for(let x=Math.max(0,m-(N-K));x<=Math.min(m,K);x++){let [lo,hi]=finiteBounds(N,m,x,.05).bounds;if(lo<=K&&K<=hi)cov+=choose(K,x)*choose(N-K,m-x)/choose(N,m)}if(cov<.95-1e-10)throw Error('coverage '+[N,m,K,cov])}});
test('large samples bounded fallback',()=>{let b=finiteBounds(100000,5000,100,.05);eq(b.method,'hoeffding_without_replacement');if(b.bounds[0]<100||b.bounds[1]>95100)throw Error('logical bounds')});
test('invalid sample rejected',()=>throws(()=>finiteBounds(2,3,1,.05)));
test('threshold equality and unknown',()=>{eq(thresholdDecision([3,3],3),'pass');eq(thresholdDecision([0,2.999999],3),'fail');eq(thresholdDecision([0,null],3),'undetermined');eq(thresholdDecision([0,.5],.5),'undetermined')});
test('deterministic row reorder',()=>{let r=[native('a','a',5),native('b','a',7)];eq(buildReconstruction(s,mkPkg(s,[a],r)).lookup(a),buildReconstruction(s,mkPkg(s,[a],r.reverse())).lookup(a))});
test('censored observed contradiction',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[native('r','a',5)],{completeLexemes:[],censoredLexemes:[{lexemeId:'a',upperCount:4,proof:P}]}))));
test('partition complete declaration checked',()=>throws(()=>buildReconstruction(s,mkPkg(s,[a],[native('r','a',5)],{partitionComplete:true,partitionProof:P}))));
const pilots=[];const words={en:['lead','VERB'],de:['Band','NOUN'],fr:['suis','VERB'],es:['signar','VERB'],it:['sale','NOUN'],ru:['замок','NOUN']};
for(let src of lock.sources){let [w,p]=words[src.language],q=mk(src,w,p,'test-'+src.language);test('source fixture '+src.id,()=>{let r=buildReconstruction(src,mkPkg(src,[q],[native('r',q.lexemeId,5)])).lookup(q);eq(r.ipm,[.5,.5]);eq(normalizeSourceObservation(src,r).status,'positive');let u=buildReconstruction(src,null).lookup(q);eq(u.ipm,[0,null]);pilots.push({sourceId:src.id,fixture:r.ipm,originalWithoutEvidence:u.ipm})})}
for(let [lang,w,p] of [['es','signar','VERB'],['es','pugna','NOUN'],['es','pugnar','VERB'],['it','sale','NOUN']]){let src=lock.sources.find(x=>x.language===lang),q=mk(src,w,p,w);test('real case missing evidence '+w,()=>eq(buildReconstruction(src,null).lookup(q).ipm,[0,null]))}
if(scoreSources){for(let lang of Object.keys(words)){let ss=lock.sources.filter(s=>s.language===lang);test('actual scoring integration '+lang,()=>{let obs=ss.map(s=>normalizeSourceObservation(s,buildReconstruction(s,null).lookup(mk(s,'word','NOUN','id'))));let result=scoreSources(ss,obs);eq(result.weightedIpm,[0,null]);near(result.interval[0],0);near(result.interval[1],100)})}}
let stats={},ids=[],rs=[];for(let i=0;i<20000;i++){ids.push(mk(s,'w'+i,'NOUN','id'+i));rs.push(native('r'+i,'id'+i,1))}
let t=Date.now(),idx=buildReconstruction(s,mkPkg(s,ids,rs,{denominator:10000000}),stats),buildMs=Date.now()-t;
let queries=ids.slice(0,2000);t=Date.now();for(let q of queries)idx.lookup(q);let indexedMs=Date.now()-t;
let oldRows=rs.map((r,i)=>({rank:String(i+1),spelling:ids[i].lemma,ipm:.1}));let legacyMs=null,legacyStats={};if(legacyLookup){let scan=legacyLookup(oldRows,{mode:'scan',stats:legacyStats});t=Date.now();for(let q of queries)scan([q.lemma]);legacyMs=Date.now()-t}
test('batch indexed lookup visits only requested rows',()=>eq(stats.visited,queries.length));
return {tests,pilots,performance:{rows:rs.length,queries:queries.length,buildMs,indexedMs,legacyScanMs:legacyMs,legacyStats,indexStats:stats,scope:'synthetic 20000 source records, 2000 unique lookups; prior legacy scan path; not end-to-end import benchmark'},passed:tests.filter(t=>t.pass).length,failed:tests.filter(t=>!t.pass).length}
}
