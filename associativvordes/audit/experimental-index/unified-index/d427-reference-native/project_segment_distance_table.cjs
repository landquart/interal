/* Exact segment comparisons from the project's published, pinned calculator; not a new phonetic scale. */
const fs=require('fs'),vm=require('vm'),crypto=require('crypto');
const [file,input,out]=process.argv.slice(2),src=fs.readFileSync(file);
if(crypto.createHash('sha256').update(src).digest('hex')!=='af9c6ff0e8b5c4538700cd7c62c80d689454ba6dffc3621c0e483eb00690c46d')throw Error('unknown distance scale: re-verify against methodology');
const v={};vm.createContext(v);vm.runInContext(src.toString('utf8'),v);
const spec=JSON.parse(fs.readFileSync(input)),O={};
for(const x of spec.observed_sounds){
 O[x]={};for(const y of spec.candidate_sounds){const z=v.ALINE.segmentDistance(x,y);O[x][y]=Number.isFinite(z)?String(z):null;}
 if(!Object.values(O[x]).some(a=>a!==null))throw Error('no comparable target segment: '+x)
}
fs.writeFileSync(out,JSON.stringify(O)+'\n');
