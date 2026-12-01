// Query only fixed normative metadata and pre-existing development search seeds.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import crypto from 'node:crypto';
import { once } from 'node:events';
import { buildSearchForm } from '../js/search-normalizer.js';
import { familyBucket } from '../js/family-index-loader.js';
const root=process.argv[2],out=process.argv[3],source=JSON.parse(fs.readFileSync(process.argv[4],'utf8'));
const langs=['de','en','es','fr','it','ru'];
const normalize=x=>buildSearchForm(x).replace(/[^a-z0-9]/g,'');
const read=f=>JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(root,f))));
const queries=new Map(source.queries.map(q=>[q[0],q]));
const seedByAlias=new Map();
for(const [q,channel,lang,word,proof] of source.seeds){
 const alias=normalize(word);if(!alias)continue;
 if(!queries.has(q))throw Error("foreign query");
 const a=seedByAlias.get(alias)??[];a.push({q,channel,lang,word,proof,alias});seedByAlias.set(alias,a);
}
const groups=new Map();
const aliasReceipts=[];
let prev=-1,table;
for(const alias of [...seedByAlias.keys()].sort((a,b)=>familyBucket(a).localeCompare(familyBucket(b))||a.localeCompare(b))){
 const bucket=familyBucket(alias);if(bucket!==prev){table=read('aliases/'+bucket+'.json.gz');prev=bucket;}
 const ids=table[alias]??[];if(!Array.isArray(ids))throw Error("alias array");
 // Preserve every stored target. No runtime fan-out cap, no curated short-circuit.
 for(const fid of ids)for(const seed of seedByAlias.get(alias)){
  const a=groups.get(fid)??[];a.push(seed);groups.set(fid,a);
 }
 aliasReceipts.push({alias,bucket,targets:ids});
}
fs.mkdirSync(out,{recursive:true});
const stream=fs.createWriteStream(path.join(out,'legacy-routes.jsonl.gz'));
const gzip=zlib.createGzip();gzip.pipe(stream);
let rows=0,memberRecords=0,empty=0;const bylang={},familyReceipts=[];
const fids=[...groups.keys()].sort((a,b)=>familyBucket(a).localeCompare(familyBucket(b))||a.localeCompare(b));
for(const l of langs){
 let bucket=null,families,members;
 for(const fid of fids){
  const b=familyBucket(fid);
  if(b!==bucket){families=read('families/'+b+'.json.gz');members=read('members/'+l+'/'+b+'.json.gz');bucket=b;}
  const family=families[fid];
  const targets=groups.get(fid).filter(s=>!langs.includes(s.lang)||s.lang===l);
  if(!targets.length)continue;
  if(!family){familyReceipts.push({family:fid,language:l,status:'missing_family',targets});continue;}
  const records=members[fid]??[];if(!Array.isArray(records))throw Error("invalid member list");
  familyReceipts.push({family:fid,language:l,source_family:family,member_count:records.length,targets});
  if(!records.length)empty++;
  for(const [slot,record] of records.entries()){
   memberRecords++;
   if(!record.word||typeof record.word!=='string')continue;
   const obj={language:l,family:fid,bucket:b,slot,record,query_ids:[...new Set(targets.map(s=>s.q))].sort(),source_status:family.review_status??null};
   const line=JSON.stringify(obj)+'\n';if(!gzip.write(line))await once(gzip,'drain');
   rows+=obj.query_ids.length;bylang[l]=(bylang[l]??0)+obj.query_ids.length;
  }
 }
}
gzip.end();await once(stream,'finish');
fs.writeFileSync(path.join(out,'alias-routes.json'),JSON.stringify(aliasReceipts));
fs.writeFileSync(path.join(out,'family-routes.json'),JSON.stringify(familyReceipts));
fs.writeFileSync(path.join(out,'receipt.json'),JSON.stringify({schema:'v5-unbounded-retrieval/1',source_tree:'c7f59a4d41919e65838f8f2ecce4fe08a6d7786f',query_count:queries.size,aliases:seedByAlias.size,legacy_family_targets:groups.size,member_records:memberRecords,query_routes:rows,empty,bylang,new_memberships:0,policy:'retrieval only; historic exclusions and blocks retained as metadata'},null,2));
console.log(JSON.stringify({aliases:seedByAlias.size,groups:groups.size,memberRecords,rows}));
