import fs from 'node:fs';import path from 'node:path';
import {bucketName,STATIC_MAX_ENTRY_BLOCKS,STATIC_MAX_CANDIDATE_IDS} from '../../associativvordes/js/candidate-static-search.js';
import {exactAnchoredLookups} from '../../associativvordes/js/affix-boundary-index.js';
import {specialRootVariants} from '../../associativvordes/js/root-matcher.js';
const [base,manifestFile,lang,root]=process.argv.slice(2),json=f=>JSON.parse(fs.readFileSync(f)),manifest=json(manifestFile),m=manifest.languages?.[lang]??manifest;
let ids=new Set();
for(const v of [root,...specialRootVariants(lang,root)]){
 let intersect=null;
 for(const {key,length} of exactAnchoredLookups(v)){
  const p=m.postings[length],b=bucketName(key,p.bucket_count);let x=0;
  const vals=new Set((p.buckets.includes(b)?json(path.join(base,p.template.replace('{bucket}',b)))[key]||[]:[]).map(n=>x+=n));
  intersect=intersect===null?vals:new Set([...intersect].filter(id=>vals.has(id)));
 }
 for(const id of intersect||[])ids.add(id);
}
const rows=[],blocks=new Map();for(const id of [...ids].sort((a,b)=>a-b)){
 const b=m.entry_blocks.find(b=>b.first_id<=id&&id<b.first_id+b.entries);if(!blocks.has(b.file))blocks.set(b.file,json(path.join(base,b.file)));rows.push([id,blocks.get(b.file).entries[id-b.first_id]]);
}
if(blocks.size<=STATIC_MAX_ENTRY_BLOCKS||rows.length>STATIC_MAX_CANDIDATE_IDS||rows.length>m.block_size)throw Error('Not eligible for a single-block pack');
const file=path.join(base,lang,'query-packs',root+'.json');fs.mkdirSync(path.dirname(file),{recursive:true});fs.writeFileSync(file,JSON.stringify(rows)+'\n');console.log(lang,root,rows.length,blocks.size,'=> one block');
