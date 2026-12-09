"""Independent recovery of original source observations; no V181 identity inference."""
import ast,base64,collections,concurrent.futures,gzip,hashlib,io,json,sys,unicodedata,zipfile
from pathlib import Path
repo,artifacts,out=map(Path,sys.argv[1:4]);sys.path.insert(0,str(repo/'ipm-reconstruction'))
from scan_sources import scan,sha,canon
from prepare_inputs import ARTIFACTS,PINS
# Fresh output only: never trust an existing report without an independent lock.
out.mkdir(parents=True,exist_ok=False)
targets={l:set() for l in ('de','en','es','fr','it','ru')}
plan=repo/'stage643-frequency-evidence-target-plan.jsonl.gz'
assert sha(plan)=='d4b33aeec992b0be205050fd4fac8a4e9402817cc61e6382f03c4a993dbb9435'
for line in gzip.open(plan,'rt'):
 r=json.loads(line);targets[r['language']].add(r['word'])
p=repo/'national-reconciliation-20261207/v163/replay_package.py'
assert sha(p)=='0cc3a17b0af094b54de1dd2e3fe5faf1f48b10433ab16d1459096200239c4523'
m=ast.parse(p.read_text()); x=next(ast.literal_eval(n.value) for n in m.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAYLOAD' for t in n.targets))
with zipfile.ZipFile(io.BytesIO(base64.b64decode(x))) as z:
 for l,words in json.loads(z.read('v163/targets.json')).items():targets[l].update(words)
locks={}
for ed,aid in sorted(ARTIFACTS.items()):
 with zipfile.ZipFile(artifacts/f'github-actions-artifact-{aid}.zip') as z:
  r=json.loads(z.read('receipt.json'));assert r['edition']==ed and r['status']=='complete_edition_scan' and r['original_pin_match'] and r['source_sha256']==PINS[ed]==r['expected_original_sha256']
  h=hashlib.sha256();n=exact=last=0
  with z.open('records.jsonl.gz') as gz,gzip.GzipFile(fileobj=gz) as fp:
   for line in fp:
    h.update(line);n+=1;x=json.loads(line);exact+=x['exact_target_head'];assert x['edition']==ed and x['source_sha256']==PINS[ed] and last<x['line']<=r['counts']['lines'];last=x['line'];raw=base64.b64decode(x['raw_base64'],validate=True);assert hashlib.sha256(raw).hexdigest()==x['raw_sha256'];d=json.loads(raw);assert d['word']==x['word'] and d['lang_code']==x['language']
    if x['exact_target_head'] and x['language'] in targets:targets[x['language']].add(x['word'])
  assert h.hexdigest()==r['record_output_sha256'] and n==r['counts']['records'] and exact==r['counts']['exact_target']
  locks[ed]={'id':aid,'records':n,'sha256':h.hexdigest()}
targets={l:sorted({unicodedata.normalize('NFC',w) for w in words}) for l,words in targets.items()}; (out/'targets.json').write_text(canon(targets));assert sha(out/'targets.json')=='e4bfff52f5fa1d61d5b6a8c620cde0e0aedcdc46bb2fb81b6b4727bc7d914c35'
print({l:len(w) for l,w in targets.items()},flush=True)
manifest=repo/'ipm-reconstruction/source-manifest.json';assert sha(manifest)=='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
specs=json.loads(manifest.read_text())
# Linux fork; run with Python 3.11/3.12 without -O.
import multiprocessing
with concurrent.futures.ProcessPoolExecutor(max_workers=4,mp_context=multiprocessing.get_context('fork')) as pool:
 fs={pool.submit(scan,s,v,targets,artifacts,out):s for s,v in sorted(specs.items())}
 for f in concurrent.futures.as_completed(fs):f.result()
receipt={'schema':'independent-source-observations-v1','canonical_v181_restored':False,'targets_by_language':{l:len(w) for l,w in targets.items()},'targets_sha256':sha(out/'targets.json'),'inputs':{'plan':sha(plan),'v163_wrapper':sha(p),'source_manifest':sha(manifest),'dictionaries':locks},'sources':{},'missing_original':['de/deu_lemma_rank_word_ipm_corrected.json'],'lexical_or_sense_ipm_imputed':0}
for s in sorted(specs):
 f=out/(s.replace('/','__')+'.json');r=json.loads(f.read_text());receipt['sources'][s]={'sha256':sha(f),'original_sha256':specs[s]['sha256'],'parsed_rows':r['totals']['parsed_rows'],'exact_heads':r['exact_matched_words'],'targets':r['exact_target_words'],'raw_matching_rows':sum(map(len,r['heads'].values())),'published_ipm_rows':sum(x[3]=='publisher_ipm' for rows in r['heads'].values() for x in rows),'casefold_only_heads':r['casefold_only_words']}
(out/'receipt.json').write_text(canon(receipt)); print('COMPLETE',sum(x['parsed_rows'] for x in receipt['sources'].values()),flush=True)
