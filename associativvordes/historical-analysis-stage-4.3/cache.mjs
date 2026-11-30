import {linkSync,mkdirSync,mkdtempSync,readFileSync,rmSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {compileGraph} from "./graph.mjs";
import {stable} from "../lexical-identity-stage-4.2/identity.mjs";

export function cacheSnapshot(directory,graph) {
  mkdirSync(directory,{recursive:true});
  const path=join(directory,graph.fingerprint+".json");
  const payload=stable(graph.snapshot())+"\n";
  const scratch=mkdtempSync(join(directory,".historical-partial-"));
  const candidate=join(scratch,"snapshot.json");
  try {
    writeFileSync(candidate,payload,{flag:"wx"});
    try {linkSync(candidate,path);} catch (error) {
      if (error.code!=="EEXIST"||readFileSync(path,"utf8")!==payload) throw error;
    }
  } finally {rmSync(scratch,{recursive:true,force:true});}
  return path;
}

export function loadSnapshot(path,fingerprint) {
  const graph=compileGraph(JSON.parse(readFileSync(path,"utf8")));
  if (graph.fingerprint!==fingerprint) throw Error("Invalid cached graph digest");
  return graph;
}
