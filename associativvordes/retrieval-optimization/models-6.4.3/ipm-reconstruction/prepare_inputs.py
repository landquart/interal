#!/usr/bin/env python3
"""Build target and dictionary inputs for the source-locked V181 frequency replay."""
import argparse,collections,gzip,hashlib,json,sqlite3,zipfile
from pathlib import Path
def sha(p):
 with open(p,"rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def require(b,msg):
 if not b:raise ValueError(msg)
ARTIFACTS={'en':15888429424,'es':15887999011,'de':15888987561,'ru':15889247612,'it':15889828879,'fr':15890127675}
PINS={'en':'5ff2c072f8099f2d2ce484bd6957bf179f046d2ad37bc36555edf8bb84cb5291','es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80','fr':'33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'}
# French SHA below is the actual full source lock.
PINS['fr']='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
def read_heads(folder,wanted):
 import base64
 heads=collections.defaultdict(lambda:collections.defaultdict(list));locks={};forms=collections.defaultdict(set)
 for ed,aid in sorted(ARTIFACTS.items()):
  p=folder/f'github-actions-artifact-{aid}.zip'
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));pin=r['source_sha256'];require(r['edition']==ed and r['status']=='complete_edition_scan' and r['original_pin_match'] and pin==r['expected_original_sha256'],'dictionary lock');require(pin==PINS[ed],'prior source pin '+ed)
   h=hashlib.sha256();n=exact=last=0
   with z.open('records.jsonl.gz') as gz,gzip.GzipFile(fileobj=gz) as fp:
    for line in fp:
     h.update(line);n+=1;x=json.loads(line);exact+=x['exact_target_head'];require(x['edition']==ed and x['source_sha256']==pin and x['line']>last and x['line']<=r['counts']['lines'],'source locator');last=x['line'];raw=base64.b64decode(x['raw_base64'],validate=True);require(hashlib.sha256(raw).hexdigest()==x['raw_sha256'],'raw line hash');d=json.loads(raw);l,w=x['language'],x['word'];require(d['word']==w and d['lang_code']==l,'head identity')
     if w in wanted.get(l,set()):
      senses=d.get('senses',[]);alt=lambda s:bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'});nlex=sum(bool(s.get('glosses') or s.get('raw_glosses')) and not alt(s) for s in senses)
      heads[l,w][ed].append({'edition':ed,'source_sha256':pin,'line':x['line'],'raw_sha256':x['raw_sha256'],'artifact':aid,'exact_target':x['exact_target_head'],'pos':d['pos'],'lexical':nlex,'senses':len(senses),'form_or_alias_senses':sum(alt(s) for s in senses),'etymology_number':d.get('etymology_number'),'etymology_present':bool(d.get('etymology_text') or d.get('etymology_texts')),'entry_is_form_or_alias':bool(set(d.get('tags',[]))&{'form-of','alt-of'})})
     if l in wanted:
      for f in d.get('forms',[]):
       v=f.get('form');tags=set(f.get('tags',[]))
       if v in wanted[l] and v!=w and tags&{'plural','singular','past','present','participle','gerund','infinitive','comparative','superlative','first-person','second-person','third-person','feminine','masculine','dative','genitive','accusative','instrumental','nominative','locative','vocative','imperative'} and not tags&{'romanization','table-tags'}:forms[l,v].add(w)
   require(h.hexdigest()==r['record_output_sha256'] and n==r['counts']['records'] and exact==r['counts']['exact_target'],'dictionary output census')
   locks[ed]={'artifact':aid,'artifact_sha256':sha(p),'source_sha256':pin,'record_output_sha256':h.hexdigest(),'record_count':n,'exact_target_records':exact,'source_line_count':r['counts']['lines'],'target_pin':r['target_pin'],'source_role':r['source_role'],'source_url':r['source_url'],'license':r['license']}
   print('verified dictionary',ed,n,flush=True)
 return heads,forms,locks

if __name__=="__main__":
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("--base",type=Path,required=True);p.add_argument("--artifacts",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
 require(sha(a.base)=="79d722a6206626f1e1b0ede9cea15f09fe8540ab27a557366f1b5e65b088a0ff","base lock")
 wanted=collections.defaultdict(set)
 with sqlite3.connect(a.base.resolve().as_uri()+"?mode=ro",uri=True) as db:
  for l,w in db.execute("select language,word from ipm_lexeme order by id"):wanted[l].add(w)
 wanted["es"].add("signar")
 a.out.mkdir(parents=True,exist_ok=True)
 (a.out/"targets.json").write_text(json.dumps({l:sorted(ws) for l,ws in wanted.items()},ensure_ascii=False))
 heads,forms,locks=read_heads(a.artifacts,wanted)
 payload={"heads":[[l,w,x] for (l,w),x in heads.items()],"competing_forms":[[l,w,sorted(x)] for (l,w),x in forms.items()],"locks":locks}
 (a.out/"head-inventory.json").write_text(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",",":")))
