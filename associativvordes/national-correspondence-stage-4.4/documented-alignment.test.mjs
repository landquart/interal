import test from "node:test";
import assert from "node:assert/strict";
import {deriveAlignment} from "./documented-alignment.mjs";
const scope={elementId:"fixture:root",language:"en",lexemeId:"fixture:lexeme",senseId:"fixture:sense",nationalForm:"a"};
const assertion={type:"vowel_loss",before:"a",after:"",scope,phase:"normative",evidenceId:"fixture:source",
  context:"synthetic alignment contract only",unit:"sound",reflexes:[]};
const req={from:"aa",to:"a",scope,sourceIds:["fixture:source"],assertions:[assertion]};
test("alignment uses reviewed operations without arbitrary ambiguity resolution",()=>{
  const result=deriveAlignment(req);
  assert.equal(result.status,"ambiguous");assert.equal(result.alignments.length,2);
  assert.equal(deriveAlignment({...req,assertions:[{...assertion,at:[1,1]}]}).status,"unique");
  assert.equal(deriveAlignment({...req,assertions:[]}).status,"unsupported");
});
test("scope and documentary evidence must match the request",()=>{
  assert.throws(()=>deriveAlignment({...req,scope:{...scope,senseId:"other"}}),/Unscoped/);
  assert.throws(()=>deriveAlignment({...req,sourceIds:[]}),/Unscoped/);
  assert.throws(()=>deriveAlignment({...req,assertions:[{...assertion,context:""}]}),/Unscoped/);
});
test("literal identity does not require approximate search or a change assertion",()=>{
  assert.deepEqual(deriveAlignment({...req,from:"a",to:"a",assertions:[]}),
    {status:"unique",alignments:[[["retain","a","a"]]]});
});
