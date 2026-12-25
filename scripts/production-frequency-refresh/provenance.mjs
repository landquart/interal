import fs from 'node:fs';
import {repositoryTreeMetadata} from '../lib/associative-repository-materialization.mjs';
const p='associativvordes/family-index-v5',f=p+'/repository-provenance.json',d=JSON.parse(fs.readFileSync(f));const old=d.tree_content_sha256;
Object.assign(d,await repositoryTreeMetadata(p));d.frequency_refresh={profile_version:'30-r1',previous_tree:old,structure_unchanged:true,receipt:'../search-index/frequency-refresh.json'};
fs.writeFileSync(f,JSON.stringify(d,null,2)+'\n');
