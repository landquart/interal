function thresholdExperiment(){
const N=10000000, M=[21,91,401,1601], logfact=[0];for(let i=1;i<=2000;i++)logfact[i]=logfact[i-1]+Math.log(i);
const choose=(n,k)=>k<0||k>n?-Infinity:logfact[n]-logfact[k]-logfact[n-k];
function pmf(M,K,m,x){return Math.exp(choose(K,x)+choose(M-K,m-x)-choose(M,m))}
function tail(M,K,m,x,right){let lo=Math.max(0,m-(M-K)),hi=Math.min(m,K);let a=right?Math.max(x,lo):lo,b=right?hi:Math.min(x,hi);let p=0;for(let i=a;i<=b;i++)p+=pmf(M,K,m,i);return Math.min(1,p)}
function bounds(M,m,x,alpha){if(m===M)return[x,x];if(m===0)return[0,M];let low=x,high=M-m+x;let l=low,r=high;while(l<r){let k=Math.floor((l+r)/2);if(tail(M,k,m,x,true)>=alpha/2)r=k;else l=k+1}let lower=l;l=low;r=high;while(l<r){let k=Math.ceil((l+r)/2);if(tail(M,k,m,x,false)>=alpha/2)l=k;else r=k-1}return[lower,l]}
let minCoverage=1,exactTests=0;for(let M=2;M<=12;M++)for(let m=1;m<=M;m++)for(let K=0;K<=M;K++){let coverage=0;for(let x=Math.max(0,m-(M-K));x<=Math.min(m,K);x++){let [a,b]=bounds(M,m,x,.05);if(a<=K&&K<=b)coverage+=pmf(M,K,m,x)}minCoverage=Math.min(minCoverage,coverage);exactTests++}
let seed=20261208;function random(){seed=(seed+0x9e3779b9)>>>0;let z=seed;z=Math.imul(z^(z>>>16),0x21f0aaad);z=Math.imul(z^(z>>>15),0x735a2d97);return (z^(z>>>15))>>>0}
function uniform(k){let r,limit=Math.floor(4294967296/k)*k;do{r=random()}while(r>=limit);return r%k}
function perm(M,K){let a=Array.from({length:M},(_,i)=>+(i<K));for(let i=M-1;i>0;i--){let j=uniform(i+1);[a[i],a[j]]=[a[j],a[i]]}return a}
const rates=[.05,.1,.2,.4,.8,1];
let results={};for(let [pos,t] of [["VERB",.5],["NOUN",3]]){let threshold=Math.round(t*N/1e6),summary={cases:0,wrong:0,unresolved_final:0,all_look_noncoverage:0,early_stop:0,sampled_occurrences:0,total_candidate_occurrences:0,looks:Array.from({length:rates.length},()=>({stops:0,wrong:0}))};
for(let delta of [-2,-1,0,1,2])for(let rep=0;rep<60;rep++){let K=threshold+delta;let strata=[0,0,0,0];for(let i=0;i<K;i++){let j=uniform(M.length);if(strata[j]>=M[j]){i--;continue}strata[j]++}let pop=M.map((m,i)=>perm(m,strata[i])),truth=K>=threshold;summary.cases++;summary.total_candidate_occurrences+=M.reduce((a,b)=>a+b,0);let stop=false,noncoverage=false;
for(let [j,rate] of rates.entries()){let lo=0,hi=0,sampled=0;for(let [i,m] of M.entries()){let q=Math.min(m,Math.ceil(rate*m)),x=pop[i].slice(0,q).reduce((a,b)=>a+b,0),[a,b]=bounds(m,q,x,.05/((j+1)*(j+2)*M.length));lo+=a;hi+=b;sampled+=q}if(lo>K||hi<K)noncoverage=true;let decision=lo>=threshold?true:hi<threshold?false:null;if(decision!==null){stop=true;summary.looks[j].stops++;summary.looks[j].wrong+=+(decision!==truth);summary.wrong+=+(decision!==truth);summary.early_stop+=+(j<rates.length-1);summary.sampled_occurrences+=sampled;break}}
summary.all_look_noncoverage+=+noncoverage;if(!stop)summary.unresolved_final++}
summary.sample_fraction=summary.sampled_occurrences/summary.total_candidate_occurrences;results[pos]=summary}
return {schema:"interal-rare-threshold-synthetic/1",scope:"controlled synthetic finite populations, not actual corpus frequencies; complete candidate form inventory assumed; two target lexeme IDs and competing identities including same-POS possible; gold truth exactly known",N,form_counts:M,rates,alpha_spending:"0.05/(j*(j+1)), j begins at 1, divided by number of strata, two-sided exact hypergeometric tails; complete sample deterministic",exact_coverage_check:{cases:exactTests,min_coverage:minCoverage},results}}
console.log(JSON.stringify(thresholdExperiment(),null,2));
