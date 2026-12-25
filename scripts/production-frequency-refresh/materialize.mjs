import fs from 'node:fs';import {gzipSync,gunzipSync} from 'node:zlib';import path from 'node:path';
const R=process.env.GITHUB_WORKSPACE||process.env.INTERAL_REPO,lang=process.argv[2],dir='staged/family-index-v5/members/'+lang;
const {hydrateFrequencyMember}=await import(R+'/scripts/production-frequency-refresh/hydrate.mjs');
for(const name of fs.readdirSync(dir).sort()){
 const p=path.join(dir,name),d=JSON.parse(gunzipSync(fs.readFileSync(p)));
 for(const [k,rs] of Object.entries(d))d[k]=rs.map(row=>{
  const x=hydrateFrequencyMember(row,lang);if(!Number.isInteger(x.frequency_entry_id)||!x.sources.length||!(x.frequency_interval.min<=x.frequency_interval.max))throw Error('invalid profile');
  return x;
 });
 const data=gzipSync(JSON.stringify(d),{level:6});if(data.length>=100*1024*1024)throw Error('Git blob too large');fs.writeFileSync(p,data);
}
