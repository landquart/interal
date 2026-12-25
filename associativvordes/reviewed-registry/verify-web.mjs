import fs from 'node:fs';import assert from 'node:assert/strict';import {reviewed,markWitness} from './review.js';
const path=process.argv[2]||new URL('./data/',import.meta.url).pathname;
const read=k=>JSON.parse(fs.readFileSync(path+'/'+k+'.json'));const m=read('manifest'),all=new Set();let leads=0,weak=0;
for(const l of m.languages){for(const cell of Object.values(read(l))){leads+=cell.c.length;for(const [id] of cell.r){assert(!all.has(id));all.add(id)}}weak+=read(l+'.weak').length}
assert.equal(all.size,8188);assert.equal(leads,328);assert.equal(weak,4329);
assert(reviewed(read('en'),'et11:family:regul').associative.some(x=>x[1]==='regulation'));
assert(reviewed(read('ru'),'et11:family:loc').p.some(x=>x[1]==='локализовать'&&x[3]==='rejected'));
const cell={r:[['demo']],p:[],c:[],n:[],status:'primary_complete'};assert.deepEqual(reviewed({f:cell},'f').structural,cell.r);assert.deepEqual(reviewed({f:cell},'f').associative,[]);
const entry={lemma_id:'lemma:f3ad2a05474953e578c3',components:[{surface:'red',canonical_candidate:'red',evidence:[{type:'compound_morphology',source:'candidate_index'},{type:'manual_override'}]}]};
const marked=markWitness(read('en.weak'),'surface:en:red',entry);assert(marked.components[0].evidence[0].reading_qualification);assert(!marked.components[0].evidence[1].reading_qualification);assert(!entry.components[0].evidence[0].reading_qualification);console.log('reviewed interface: 8188 real IDs, 328 visible leads, 4329 path qualifiers, positive and negative controls pass');
