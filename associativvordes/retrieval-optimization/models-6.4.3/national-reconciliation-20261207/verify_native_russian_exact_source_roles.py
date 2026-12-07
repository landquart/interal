#!/usr/bin/env python3
"""Verify the independently published original Russian-native lexical scopes, not a POS alias."""
import argparse,gzip,hashlib,json
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text
from reconcile_national_formation import canon,digest,require
EXPECTED='98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'
PINS={'frozen-and-guard-rows.json':'b884c220d6c50b2d67508ea7c59740ca4b662632c4914e3774228ad65e81acdf',
      'ru-static-generic-native-source-handoff.json':'4d76b61521954364d1d75f32055e206c7388cfc20d1abd2ac664b1b7c5755089'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(n,name):
 p=n/name;require(digest(p)==PINS[name],'independent handoff packet changed');return json.loads(p.read_bytes())
def run(native,proof,sources,out):
 require(digest(native)==EXPECTED,'approved original Russian-native source edition changed')
 pkt=load(proof,'ru-static-generic-native-source-handoff.json')
 pr=load(proof,'frozen-and-guard-rows.json')
 require(pkt['pinned_input_sha256']==PINS['frozen-and-guard-rows.json'] and
  pkt['scope_only'] and not any(pkt[k]for k in ('rank_changes','membership_changes','frequency_changes','production_changes')),'native lexical proof scope expanded')
 want={p['line']:(w,p)for w,p in pr['native'].items()};require(set(want)=={208963,295303,295304,953699},'required original native positions drift')
 readings={}
 for i,b in enumerate(gzip.open(native,'rb'),1):
  if i not in want:continue
  name,v=want[i];x=json.loads(b)
  require((x['word'],x['pos'],sha(b))==(name,v['pos'],v['raw_line_sha256'])and
   [z['glosses']for z in x['senses']]==[z['glosses']for z in v['slots']],'exact frozen Russian source reading changed')
  readings[name]=x
  if i==max(want):break
 require(len(readings)==4 and pr['native_sha256']==EXPECTED,'native exact readings not all located')
 nu,=pkt['new_evidence']; gr=[x for x in nu['scope_proof']['publication_witnesses'] if x.get('fixture_sha256')];g,=gr
 a=sources/'gramota-adj.html';b=sources/'gramota-manevrennyy.html'
 require(digest(a)==g['fixture_sha256'] and digest(b)==pkt['additional_manevrennyy']['fixture_sha256'],'independent dictionary source bytes changed')
 def check(f,groups):
  axs=text(f)
  require(all(any(any(normalized(x) in a for a in axs)for x in vals)for vals in groups),'original exact dictionary witness was not retained: '+str(f))
 check(a,[['Статичный','Стати́чный'],['художественный образ'],['поза','позе']])
 check(b,[['Манёвр'],['маневровый'],['тепловоз'],['(3 зн.)']])
 keys=[]
 for w,p in (('статический',1),('манёвренный',0),('манёвренный',2)):
  v=pr['native'][w]
  q=v['slots'][p]
  keys.append(dict(word=w,pos=v['pos'],frozen_edition_sha256=EXPECTED,source_line=v['line'],line_sha256=v['raw_line_sha256'],
    slot=p,glosses=q['glosses'],exact_scope=f'{EXPECTED}:{v["line"]}:{p}',direct_model_status='same_greek_pivot_scope_documented_no_admission'if w=='статический'else 'exact_immediate_parent_scope_only_historical_branch_held'))
 require(keys[0]['exact_scope']==nu['native_reading_key'] and keys[0]['line_sha256']==nu['native_raw_line_sha256'],'proof wrong native scope anchor')
 out.write_text(canon(dict(verified_exact_source_scope=keys,input_proof_sha256=PINS,
    no_model_admission_rank_or_frequency_mutation=True,first_event_unproven_for_manevrenny=True))+'\n')
 print(digest(out))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('native','proof','sources','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.native,a.proof,a.sources,a.out)
