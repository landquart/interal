"""Group exact V181 external scopes by documented formation without admitting them."""
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

PINS={
 'queue':'b69f404f1654ba6546c42507e1fa65c6e17c3fc26e10e2dbdbdcd913b45f7015',
 'batch':'5672f9ec2f27969ba6a2b22a9184f12d6ff91c51edff7d101587e06f1b89bb50',
 'stable':'9aeb0ed93da9116c48fb5c4248ac9c29f16251476cdd9f04efd96cd146bf124d',
 'unstable':'2173c1b269a8567e921a000a6dfa55da4a7b175082d71b3d6c0040008ab8df07',
 'method':'2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c',
 'db':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad'}
EXPECTED='549c1eea0f47bc1431159dc9153918e7290232c2bafc7098fc01b51bba8d333a'
RULES={
 'register_en_st_stabulum':{
  'expected':{(44482,0),(307646,0),(307646,1),(297276,0),(625252,0),(574818,0),(578411,0),(129947,0)},
  'root':'ST','first_significant_formative':'-bulum',
  'route':['stāre','stabulum','Old French estable','English stable (animal lodging)'],
  'rationale':'The noun is derived with -bulum before borrowing or later English derivation; the English suffix/prefix/compound does not automatically replace that first formative. Do not mix with adjective stable < stabilis, -bilis.',
  'source_urls':['https://dcc.dickinson.edu/es/grammar/latin/derivation-nouns','https://upload.wikimedia.org/wikipedia/commons/3/32/Grammar_of_the_Latin_language%3B_%28IA_grammeroflatinla00schm%29.pdf#page=170','https://wehd.com/88/Stable_sb1.html','https://wehd.com/88/Stable_v2.html'],
  'archived_models':8,'exclude_aliases':['stage643:model:st:en:latin-pivot:stabilis']},
 'register_de_pon_praepositio':{
  'expected':{(10807,0),(10807,1)},
  'root':'PON','first_significant_formative':'prae-','subsequent_formative':'-tiō',
  'route':['pōnere','praepōnere','praepositiō','Präposition'],
  'rationale':'Prae- is present in the documented producing verb before nominal formation. Retain the later -tiō and the pos- stem reflex in the analysis; they are not grounds for making the prae-prefixed predecessor the unprefixed Position or the pro-prefixed Proposition.',
  'source_urls':['https://www.duden.de/rechtschreibung/Praeposition','https://grammis.ids-mannheim.de/terminologie/206','https://grammis.ids-mannheim.de/terminologie/1906','https://elibrary.narr.digital/xibrary/10.24053-9783823305125'],
  'archived_models':7,'exclude_aliases':['stage643:model:pon:de:latin-pivot:positio','stage643:model:pon:de:prefix:forward:pro']}
}

def check(ok, msg):
    if not ok: raise ValueError(msg)
def dump(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(b):
    return hashlib.sha256(b).hexdigest()
def pin(path,label):
    with path.open('rb') as f: value=hashlib.file_digest(f,'sha256').hexdigest()
    check(value==PINS[label], 'wrong '+label)
def scope(x):
    return tuple(x['scope_key'][2][1:3])
def build(queue,batch,stable,unstable,method,db,output):
    for k,p in zip(PINS,(queue,batch,stable,unstable,method,db),strict=True): pin(p,k)
    lines=queue.read_bytes().splitlines(keepends=True)
    prior=b''.join(l for l in lines if scope(json.loads(l)) not in {(11264,0),(551377,0)})
    check(digest(prior)==EXPECTED, 'wrong D156 projection')
    rows=[json.loads(l) for l in prior.splitlines()]
    saved={dump(r['scope_key']):r for r in rows}
    updates={dump(r['scope_key']):r for p in (stable,unstable) for r in map(json.loads,p.read_bytes().splitlines())}
    check({scope(x) for x in updates.values()}=={(44482,0),(297276,0)}, 'unexpected prior source gates')
    new_batches=[]
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True) as con:
        con.execute('PRAGMA query_only=ON')
        for b in json.loads(batch.read_bytes()):
            name=b['dependency_batch']
            if name not in RULES: continue
            rule=RULES[name]
            targets=[saved[dump(k)] for k in b['exact_keys']]
            check({scope(r) for r in targets}==rule['expected'] and len(targets)==len(rule['expected']), 'partial exact applicability')
            registry=dict(con.execute('SELECT id,payload FROM model WHERE family=? AND language=? ORDER BY id',(b['family'],b['language'])))
            check(len(registry)==rule['archived_models'] and set(rule['exclude_aliases'])<=registry.keys(), 'registry controls missing')
            for payload in registry.values():
                for cand in json.loads(payload)['candidates']:
                    check(cand['word'].casefold() not in {r['reference'].split('\t')[0].casefold() for r in targets if scope(r)!=(44482,0)}, 'candidate registered; re-evaluate')
            descriptor={'family':b['family'],'language':b['language'],'route':rule['route'],'first_significant_formative':rule['first_significant_formative']}
            candidate='research-only:'+digest(dump(descriptor).encode())
            details=[]
            for row in targets:
                check(not row['counted_as_resolved'] and row['pending_registry_dependency']==name, 'inconsistent current gate')
                prior_evidence=updates.get(dump(row['scope_key']),{}).get('evidence',[])
                details.append({'scope_key':row['scope_key'],'reference':row['reference'],'source_evidence_refs':prior_evidence,
                   'draft_formation_id':candidate,'canonical_membership_id':None,'canonical_model_id':None,
                   'frequency_interval':None,'verified_membership':False,'counts_as_resolved':False})
            new_batches.append(descriptor|{k:v for k,v in rule.items() if k not in ('expected','archived_models')}|
                    {'dependency_batch':name,'draft_formation_id':candidate,'disposition':'documented_formation_route_only_not_admitted',
                   'not_a_registry_write':True,'exact_scopes':details,'existing_model_ids_checked':sorted(registry),'next_gate':'Restore the full exact identity ledger, validate membership and protected statuses, then apply only in the experimental registry.'})
    check(len(new_batches)==2 and sum(len(b['exact_scopes']) for b in new_batches)==10,'unexpected batch')
    check(Counter(r['language'] for r in rows)=={'en':37,'de':7},'remaining count changed')
    check(output.resolve() not in {x.resolve() for x in (queue,batch,stable,unstable,method,db)},'potential input overwrite')
    output.write_text(json.dumps({'existing_residual_queue_sha256':EXPECTED,'new_documentary_formation_proposals':new_batches,'open':44,
                     'counted_as_resolved':0,'registry_mutations':0,'membership_mutations':0,'frequency_mutations':0,
                     'input_sha256':PINS},ensure_ascii=False,sort_keys=True,indent=2)+'\n')
if __name__=='__main__': build(*map(Path,sys.argv[1:]))
