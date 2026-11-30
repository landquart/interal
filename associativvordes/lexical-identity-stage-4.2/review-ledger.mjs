import {DatabaseSync} from "node:sqlite";
import {mkdirSync,realpathSync,existsSync} from "node:fs";
import {dirname,resolve,relative,isAbsolute,sep} from "node:path";
import {build,stable,id} from "./identity.mjs";
import {sha256} from "./persistence.mjs";
const cmp=(a,b)=>a<b?-1:a>b?1:0;
const canonical=a=>a.map(x=>JSON.parse(stable(x))).sort((a,b)=>cmp(stable(a),stable(b)));
const payloadId=o=>id("observation",o.source,o.resource,o.revision,o.language,o.recordId,o.role);
const collections={observations:payloadId,decisions:x=>x.id,heads:x=>x.id,relations:x=>x.id};
function checkedPath(path,repo){const p=resolve(path),base=realpathSync(repo);mkdirSync(dirname(p),{recursive:true});const real=resolve(realpathSync(dirname(p)),p.split(sep).pop()),rel=relative(base,real);if(!rel||(!rel.startsWith(".."+sep)&&rel!==".."&&!isAbsolute(rel)))throw Error("review ledger inside checkout");if(existsSync(real)&&realpathSync(real)!==real)throw Error("symlink ledger");return real}
export function openLedger(path,repo=process.cwd()){
 const db=new DatabaseSync(checkedPath(path,repo));db.exec("PRAGMA journal_mode=WAL;PRAGMA synchronous=FULL;PRAGMA foreign_keys=ON;CREATE TABLE IF NOT EXISTS commits(seq INTEGER PRIMARY KEY,hash TEXT UNIQUE,parent TEXT,payload TEXT NOT NULL);CREATE TABLE IF NOT EXISTS objects(kind TEXT,id TEXT,hash TEXT,payload TEXT NOT NULL,seq INTEGER REFERENCES commits(seq),PRIMARY KEY(kind,id));");
 const head=()=>{const row=db.prepare("SELECT seq,hash FROM commits ORDER BY seq DESC LIMIT 1").get();return row?{seq:row.seq,hash:row.hash}:{seq:0,hash:null}};
 const materialize=(seq=head().seq)=>{const out={};for(const kind of Object.keys(collections))out[kind]=db.prepare("SELECT payload FROM objects WHERE kind=? AND seq<=? ORDER BY id").all(kind,seq).map(x=>JSON.parse(x.payload));return out};
 function verify(){
  let parent=null,seq=0;const objects=new Map();
  for(const row of db.prepare("SELECT * FROM commits ORDER BY seq").iterate()){
   if(row.seq!==++seq||row.parent!==parent||sha256(stable([parent,JSON.parse(row.payload)]))!==row.hash)throw Error("ledger chain corrupt");
   for(const [kind,key,hash] of JSON.parse(row.payload)){const k=stable([kind,key]);if(objects.has(k))throw Error("duplicate ledger object");objects.set(k,{hash,seq})}parent=row.hash;
  }
  for(const row of db.prepare("SELECT * FROM objects").iterate()){const k=stable([row.kind,row.id]),o=objects.get(k);if(!o||o.seq!==row.seq||o.hash!==row.hash||sha256(row.payload)!==row.hash)throw Error("ledger object corrupt");objects.delete(k)}
  if(objects.size)throw Error("missing ledger objects");return {seq,hash:parent}
 }
 function append(batch,expectedParent){
  db.exec("BEGIN IMMEDIATE");
  try{
   const prev=head();if(expectedParent!==prev.hash)throw Error("stale ledger head");
   for(const kind of Object.keys(batch))if(!Object.hasOwn(collections,kind))throw Error("unknown collection");
   const additions=[],current=materialize(prev.seq);
   for(const [kind,keyFn] of Object.entries(collections)){
    const index=new Map(current[kind].map(o=>[keyFn(o),stable(o)]));
    for(const o of canonical(batch[kind]??[])){const key=keyFn(o),data=stable(o);if(typeof key!=="string"||!key)throw Error("missing object identity");if(index.has(key)){if(index.get(key)!==data)throw Error("immutable review collision");continue}index.set(key,data);current[kind].push(o);additions.push({kind,key,data,hash:sha256(data)})}
   }
   if(!additions.length){db.exec("COMMIT");return prev}
   // All objects and decisions must pass the same scoped validation as the in-memory registry.
   build(current.observations,current.decisions,current.heads,current.relations);
   additions.sort((a,b)=>cmp(stable([a.kind,a.key]),stable([b.kind,b.key])));
   const manifest=additions.map(x=>[x.kind,x.key,x.hash]),hash=sha256(stable([prev.hash,manifest])),seq=prev.seq+1;
   db.prepare("INSERT INTO commits VALUES(?,?,?,?)").run(seq,hash,prev.hash,stable(manifest));
   const put=db.prepare("INSERT INTO objects VALUES(?,?,?,?,?)");for(const a of additions)put.run(a.kind,a.key,a.hash,a.data,seq);
   db.exec("COMMIT");return {seq,hash};
  }catch(e){db.exec("ROLLBACK");throw e}
 }
 function snapshot(seq=head().seq){if(!Number.isSafeInteger(seq)||seq<0||seq>head().seq)throw Error("unknown ledger version");const p=materialize(seq);return {inputs:p,registry:build(p.observations,p.decisions,p.heads,p.relations)}}
 try{verify()}catch(e){db.close();throw e}
 return {head,verify,append,snapshot,close:()=>db.close()};
}
