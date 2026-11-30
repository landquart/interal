const segmenter=new Intl.Segmenter(undefined,{granularity:"grapheme"});
export const letters=s=>[...segmenter.segment(s.normalize("NFC"))].map(x=>x.segment);
export function approximateLimit(n){if(!Number.isSafeInteger(n)||n<0)throw Error("Invalid root length");return n<4?null:n<=5?1:n<=8?2:Math.max(2,Math.floor(n/4))}
export function blocks(form,language,mode){
 const u=letters(form).map(c=>c.toLocaleLowerCase(language)),k=mode==="approximate"?(approximateLimit(u.length)??0):0;
 return Array.from({length:k+1},(_,i)=>u.slice(Math.floor(i*u.length/(k+1)),Math.floor((i+1)*u.length/(k+1))).join(""));
}
const units=s=>{const n=s.normalize("NFC");return /^[\p{Script=Latin}\p{Script=Cyrillic}0-9 _.,'"-]+$/u.test(n)&&!/\p{M}/u.test(n)?Array.from(n):letters(n)};
const letter=/^\p{L}\p{M}*$/u;
function editDistance(a,b,start,len,k){
 if(k===0){if(a.length!==len)return 1;for(let i=0;i<len;i++)if(a[i]!==b[start+i])return 1;return 0}
 if(k===1){
  if(len===a.length){let d=0;for(let i=0;i<len;i++)if(a[i]!==b[start+i]&&++d>1)return d;return d}
  let i=0,j=0,d=0;
  while(i<a.length&&j<len){if(a[i]===b[start+j]){i++;j++;continue}if(++d>1)return d;if(a.length>len)i++;else j++}
  return d+(a.length-i)+(len-j);
 }
 let prev=Array.from({length:len+1},(_,i)=>i),row=new Array(len+1);
 for(let i=1;i<=a.length;i++){
  row[0]=i;let minimum=row[0];
  for(let j=1;j<=len;j++){row[j]=Math.min(prev[j]+1,row[j-1]+1,prev[j-1]+Number(a[i-1]!==b[start+j-1]));minimum=Math.min(minimum,row[j])}
  if(minimum>k)return k+1;[prev,row]=[row,prev];
 }
 return prev[len];
}
export function compileMatcher(form,language,mode){
 const a=units(form).map(c=>c.toLocaleLowerCase(language)),n=a.length,k=mode==="approximate"?(approximateLimit(n)??0):0;
 const pre=blocks(form,language,mode);
 return word=>{
  if(mode==="approximate"&&k===0)return [];
  const target=units(word),b=target.map(c=>c.toLocaleLowerCase(language)),joined=b.join("");
  if(!pre.some(v=>joined.includes(v)))return [];
  const off=[0],bad=[0];for(const u of target){off.push(off.at(-1)+Array.from(u).length);bad.push(bad.at(-1)+Number(!letter.test(u)))}
  const out=[];
  for(let i=0;i<target.length;i++)for(let len=Math.max(1,n-k);len<=n+k&&i+len<=target.length;len++){
   if(bad[i+len]!==bad[i])continue;
   const d=editDistance(a,b,i,len,k);
   if(d<=k&&(mode==="exact"?d===0:d>0))out.push({form:target.slice(i,i+len).join(""),span:[off[i],off[i+len]],distance:d,channel:d===0?"exact_search":"approximate_search",establishesCorrespondence:false});
  }
  return out;
 };
}
export const matches=(form,word,language,mode)=>compileMatcher(form,language,mode)(word);
