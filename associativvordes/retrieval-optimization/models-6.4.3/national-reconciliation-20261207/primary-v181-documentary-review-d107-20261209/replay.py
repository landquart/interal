#!/usr/bin/env python3
"""Replay one exact documentary model link without canonical registry writes."""
import argparse,collections,hashlib,importlib.util,json,sqlite3
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
p=argparse.ArgumentParser()
for n in ('checkpoint','registry','methodology','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins={'validator.py':'22ac1db9c2ebf141066733c312ef7a8b9d86ce262790329bc5f3fc6cf9db7384',
      'cumulative85.jsonl':'3dbfadd144e7002040c2ed7dab7e63cae59bd90021aae5a462ddd7f339060987',
      'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad',
      'methodology':'2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'}
for n,h in pins.items():
    path=getattr(a,n) if n in ('registry','methodology') else a.checkpoint/n
    if sha(path)!=h:raise ValueError(n)
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(a.methodology) as z: doc=ET.fromstring(z.read('word/document.xml'))
def para(n):return ''.join(t.text or '' for t in doc.findall('.//w:p',ns)[n].findall('.//w:t',ns))
assert 'существенная часть корня' in para(505) and 'первый значимый словообразовательный элемент' in para(511)
def enc(x):return ''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for r in x).encode()
sp=importlib.util.spec_from_file_location('pinned_v181_validator',a.checkpoint/'validator.py')
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
sourced=dict(model='stage643:model:da:de:latin-pivot:data',scope='et11:membership:3412',word='Daten',
             formative='-t-:lexicalized_participle',family='et11:family:da',language='de')
reg=sqlite3.connect(a.registry.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
payload,=reg.execute('select payload from membership where id=?',(sourced['scope'],)).fetchone()
anc=json.loads(payload)
model,=reg.execute('select payload from model where id=?',(sourced['model'],)).fetchone()
mod=json.loads(model)
assert anc['word']==sourced['word'] and anc['family']==sourced['family'] and anc['language']==sourced['language']
assert anc['documented_model']==sourced['model'] and anc['documented_first_component']==sourced['formative']
assert any(sourced['scope'] in c['scopes'] for c in mod['candidates'])
assert not any(c['word']=='Datei' for c in mod['candidates'])
reg.close()
q=a.checkpoint/'remaining.jsonl.gz'
d1=a.checkpoint/'d1.gz'; d2=a.checkpoint/'d2.jsonl'; old=a.checkpoint/'cumulative85.jsonl'
a.output.mkdir(exist_ok=False)
v.main(q,d1,d2,old,a.output/'baseline')
before=json.loads((a.output/'baseline/receipt.json').read_bytes())
assert before['cumulative_documentary_scopes']==499 and before['residual_jsonl_sha256']=='e06f204667acec60e16abe5b08197260ad89d7183e361ce2b9831c9dc4cc1adb'
known={v.indexkey(x) for x in v.load(d1)+[r for r in v.load(d2) if r['research_status']=='documented_model_reference']+v.load(old)}
case,=[row for row in v.load(q) if row['slot']['source'][1:3]==[70832,0] and row['family']==sourced['family']]
k=v.indexkey(case)
assert k not in known and case['slot']['status']=='undecided' and not case['slot']['holds']
assert case['reference']=='Datei\tnoun' and case['slot']['glosses']==['auf einem Datenträger gespeicherte und durch einen Namen identifizierte Daten']
assert case['language']==sourced['language']
proof={x:case[x] for x in ('family','census_key','reference','language')}
proof.update(source=case['slot']['source'],canonical_changes=False,
    anchor_membership=sourced['scope'],anchor_payload_sha256=hashlib.sha256(payload.encode()).hexdigest(),
    anchor_model_payload_sha256=hashlib.sha256(model.encode()).hexdigest(),anchor_reference=sourced['word'],
    model_reference=sourced['model'], documented_first_component=sourced['formative'],
    evidence_status='documentary_formation_only',
    route='Duden 1977 places Datei with Daten formed by analogy to Kartei; Busch/Stenschke explicitly identify the bound stem Dat and derivational -ei. The DFWB at p.48 independently attests the exact digitally stored collection sense and semantic relation. The clipped material is the post-stem plural -en, not the studied DA root or its first Latin participial -t-. Nov29 §§ national correspondence and first formative do not require preserving an entire inflected donor. Existing exact Daten membership 3412 uses -t- lexicalized participle; German -ei comes after it in this demonstrable chain. This corrects the former whole-Daten/intact-compound requirement and does not propose a new -ei class relative to DA. No canonical lexeme, membership, model or frequency mutation.',
    source_urls=['https://ru.djvu.online/file/QuUyUs1QnWsw4','https://e-learning.tsu.ge/pluginfile.php/310050/mod_resource/content/3/S.%2076-92.%20%20Busch.pdf#page=12',
                 'https://api.pageplace.de/preview/DT0400.9783110801484_A19958925/preview-9783110801484_A19958925.pdf#page=60'])
delta=enc([proof]); (a.output/'d107-proof-extension.jsonl').write_bytes(delta)
joined=a.output/'cumulative107.jsonl'; joined.write_bytes(old.read_bytes()+delta)
v.main(q,d1,d2,joined,a.output/'verified')
after=json.loads((a.output/'verified/receipt.json').read_bytes())
assert after['cumulative_documentary_scopes']==500 and after['residual_by_language']=={'en':44,'de':7}
remainder=[x for x in v.load(q) if v.indexkey(x) not in known|{k}]
assert len(remainder)==51 and hashlib.sha256(enc(remainder)).hexdigest()==after['residual_jsonl_sha256']
(a.output/'remaining-receipt.json').write_bytes(enc([dict(after,
    linked_existing_models=473, distinct_etymons=27,
    methodology_locked_sha256=pins['methodology'], baseline_receipt=before,
    owner_protected_changes=False, representatives_changed=False, numeric_transfer=False)]))
print('Accepted a documentary existing-model reference; no canonical changes')
